#!/usr/bin/env python
"""Claude Code hooks that keep an application on the required path (registered in .claude/settings.json).

  prompt (UserPromptSubmit): "/cv" must come with a job link, a file or the ad text; nothing starts without one
  read  (PostToolUse Read): remember which files this session has read
  pre   (PreToolUse):       no apply.py before the required reading, no direct builds, no hand edits of generated files,
                            and the agent never runs --sent, --undo-sent, --scrap or a confirmed reset (only the applicant does that)
  open  (PostToolUse Bash): after apply.py publishes, open the report page (served on 127.0.0.1) on the applicant's screen; after --status, --pack or a publish, also show the list of unsent applications
  stop  (Stop):             do not finish while an application is unpublished or its report was not opened
"""
import json, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from paths import APPLICATIONS, DATA, OUTPUT   # personal/ (or CV_DATA_DIR) holds everything personal
from intake import MARKER
BUILD = OUTPUT / "build"
REQUIRED = ["docs/AGENT_GUIDE.md", "docs/STYLE.md", "personal/STYLE.md", "personal/CAREER_NOTES.md", "personal/profile.yaml", "personal/skeleton.yaml"]
GENERATED = [r"personal/output/.*", r"personal/archive/sent/.*", r"personal/applications/registry\.yaml", r"personal/applications/versions/.*", r"personal/applications/.*\.notes\.md",
             r"personal/variants/.*\.yaml", r"personal/letters/.*\.yaml"]


def block(message):
    print(message, file=sys.stderr)
    sys.exit(2)


def relative(path):
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return None


def reads_file(data):
    return BUILD / f".reads-{re.sub(r'[^A-Za-z0-9-]', '', str(data.get('session_id', '')))}"


def read(data):
    name = relative(data.get("tool_input", {}).get("file_path", ""))
    if name:
        BUILD.mkdir(parents=True, exist_ok=True)
        with reads_file(data).open("a", encoding="utf-8") as log:
            log.write(name + "\n")


def pdfs(slug, lang):
    sys.path.insert(0, str(ROOT / "src"))
    from build import title_words
    from config import file_prefix
    return [f"personal/output/build/DRAFT_{file_prefix()}_{kind}_{title_words(slug)}_{lang.upper()}.pdf" for kind in ("CV", "Cover_Letter")]


def pre(data):
    tool_input = data.get("tool_input", {})
    if data.get("tool_name") in ("Write", "Edit"):
        name = relative(tool_input.get("file_path", ""))
        if name and any(re.fullmatch(p, name) for p in GENERATED):
            block(f"{name} is generated. Change the application file or the tool and run src/apply.py.")
        return
    for part in re.split(r"[;&|\n]+", tool_input.get("command", "")):
        if re.search(r"apply\.py[\"']?\s.*--((undo-)?sent|scrap)\b", part):
            block("Only the applicant records, undoes or scraps a send. Ask them to run it themself (also --undo-sent, --scrap):\n  uv run src/apply.py --sent <name>")
        if re.search(r"setup\.py[\"']?\s+reset\b", part) and re.search(r"--(yes|force)\b", part):
            block("A reset deletes the whole data folder. Only the applicant confirms it: print the command for them to run.\n  uv run src/setup.py reset")
        if re.search(r"build\.py[\"']?\s+(cv|letter)\b", part) and "--check" not in part:
            block("Do not publish with build.py. Applications are built with src/apply.py.")
        found = re.search(r"apply\.py[\"']?\s+(?:--check\s+)?[\"']?([^\"']+?\.yaml)", part)
        if not found:
            continue
        needed = [n for n in REQUIRED if (ROOT / n).exists()]   # a file that does not exist yet (setup not finished) is not required reading
        if "--check" not in part:   # publishing: the test build must have been looked at
            source = ROOT / found.group(1)
            lang = re.search(r"^lang:\s*(\w+)", source.read_text(encoding="utf-8") if source.exists() else "", re.M)
            needed += pdfs(source.stem, lang.group(1) if lang else "en")
        log = reads_file(data)
        seen = set(log.read_text(encoding="utf-8").splitlines()) if log.exists() else set()
        missing = [n for n in needed if n not in seen]
        if missing:
            block("Read these with the Read tool first, then run apply.py again:\n" + "\n".join(f"  - {ROOT / n}" for n in missing))


def launch(target):
    try:
        if sys.platform.startswith("win"):
            os.startfile(target)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", target],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False


def opened_marker(marker):
    return marker.with_suffix(".opened")


def unopened():
    return [m for m in BUILD.glob("*.report")
            if not opened_marker(m).exists() or opened_marker(m).stat().st_mtime < m.stat().st_mtime]


def show_staged(command):
    """After --status, --pack or a publish, show the applicant the list of unsent applications as a message from the hook, so they see it without the agent relaying it."""
    import contextlib, io
    if not re.search(r"apply\.py\S*\s+(--status|--pack|--scrap|--undo-sent|personal/applications/\S+\.yaml\s*$)", command.strip()):
        return
    sys.path.insert(0, str(ROOT / "src"))
    import tracking
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        tracking.staged()
    print(json.dumps({"systemMessage": out.getvalue().rstrip()}))


def open_report(data):
    command = data.get("tool_input", {}).get("command", "")
    if "apply.py" not in command or "--check" in command:
        return
    show_staged(command)
    for marker in unopened():
        target = marker.read_text(encoding="utf-8").strip()
        sys.path.insert(0, str(ROOT / "src"))
        import tracking
        if launch(tracking.url_of(target) or target):
            opened_marker(marker).write_text(target, encoding="utf-8")


RECENT_HOURS = 6   # an application file touched in this window counts as work of this session


def unpublished():
    """Application files changed recently that have no published version built from exactly this content.
    The data folder is not in git, so this looks at the files: the build stamp, or the copy kept in versions/."""
    import time
    sys.path.insert(0, str(ROOT / "src"))
    import apply
    result = []
    for source in sorted(APPLICATIONS.glob("*.yaml")):
        slug, ad = source.stem, APPLICATIONS / f"{source.stem}.ad.txt"
        if slug == "registry" or time.time() - source.stat().st_mtime > RECENT_HOURS * 3600:
            continue
        stamp = BUILD / f"{slug}.published"
        if stamp.exists() and ad.exists() and stamp.read_text(encoding="utf-8") == apply.fingerprint(apply.load(source), ad):
            continue
        copies = sorted((APPLICATIONS / "versions").glob(f"{slug}_*_v*.yaml"),
                        key=lambda c: int(re.search(r"_v(\d+)\.yaml$", c.name).group(1)))
        if copies and copies[-1].read_bytes() == source.read_bytes():
            continue
        result.append(slug)
    return result


def stop(data):
    if data.get("stop_hook_active"):   # block once, so a build that cannot succeed does not loop forever
        return
    if unopened():
        block("The report page could not be opened on the applicant's screen. Give them the address and tell them to open it: "
              "run `uv run src/apply.py --report <name>` and give them the 'Open it at' link.")
    if MARKER.exists():   # /cv-personalize started (setup.py intake) and has not passed setup.py finish
        from intake import check
        problems = check()
        if problems:
            block("The personalization is not finished. Fix these (put hold: true on a bullet whose number you cannot source), then run `uv run src/setup.py finish`:\n"
                  + "\n".join(f"  - {p}" for p in problems[:15]))
    open_slugs = unpublished()
    if open_slugs:
        block(f"Not published: {', '.join(open_slugs)}. Finish the /cv steps (apply.py --check, review, apply.py), "
              "or tell the applicant exactly which step could not be done and why.")


def prompt(data):
    text = str(data.get("prompt", "")).strip()
    m = re.match(r"/(?:cv:)?cv\b(.*)", text, re.S | re.I)
    if m and not m.group(1).strip():
        block("/cv needs the job ad: add a link, an ad file or the pasted ad text, for example /cv https://www.linkedin.com/jobs/view/123/")


if __name__ == "__main__":
    {"read": read, "pre": pre, "open": open_report, "stop": stop, "prompt": prompt}[sys.argv[1]](json.load(sys.stdin))
