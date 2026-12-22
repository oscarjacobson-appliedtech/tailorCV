"""The mandated steps of /cv-personalize, in code, so the result does not depend on which model runs the skill.

  intake     sort the files in inbox/, extract their text (national ID numbers removed), classify them, write intake/INDEX.yaml
  voice      measure how the applicant writes from their old letters: sentence length, paragraphs, greeting and closing
  note       keep information the applicant gave in chat, word for word: numbers in the profile may trace back to it
  gaps       one report of what is missing (placeholders, end dates, numbers, ...). It never asks and never blocks
  questions  only for `/cv-personalize --refine`: the next open questions, in a fixed order, derived from what is missing
  answer     only for --refine: record an answer (or a skip) to a question, word for word
  check      the hard rules for the profile, the notes, the letter wording and the style file
  finish     passes when check passes. Open placeholders are reported as gaps, they do not block

The agent drafts the files. This module decides what is collected, what is asked, what counts as valid and when it is done.
"""
import datetime, json, os, re, statistics, sys, zipfile
from pathlib import Path
import yaml

from config import SECTIONS, settings, unresolved
from paths import ARCHIVE, CONFIG, DATA, INBOX, NOTES, PROFILE, SKELETON, STYLE, preset_for, track_keys

INTAKE = DATA / "intake"
INDEX = INTAKE / "INDEX.yaml"
ANSWERS = DATA / "answers.md"
GAPS = DATA / "GAPS.md"
VOICE = DATA / "voice.yaml"
MARKER = DATA / ".personalizing"
FOLDERS = {"cv": ARCHIVE / "cv_versions", "letter": ARCHIVE / "cover_letters", "transcript": DATA / "documents" / "transcripts",
           "photo": DATA / "documents" / "photo", "other": DATA / "reference"}
ID_NUMBER = re.compile(r"\b(?:\d{6}|\d{8})[-+ ]?\d{4}\b")   # national ID numbers (personnummer, SSN) never leave the original file
SENTENCE = re.compile(r"(?<=[.!?])\s+")
VOICE_BLOCK = ("<!-- measured-voice:start -->", "<!-- measured-voice:end -->")
NOTES_HEADINGS = ["## What to lead with per kind of job", "## Work items", "## Earlier jobs, projects and education", "## Skills pool",
                  "## Personal traits (for cover letters)", "## Motivation and story (for cover letters)", "## Preferences", "## Open questions"]
VERBS = set(w for w in (Path(__file__).parent / "action_verbs.txt").read_text(encoding="utf-8").split() if not w.startswith("#"))
CORE = [("current_role", "Current or latest role, employer and start date. Is it still ongoing?"),
        ("tracks", "Which kinds of job do you apply for? Each becomes a track, and every CV is tailored to one."),
        ("proud", "For your main job: the three things you are proudest of, and a number for each if you have one."),
        ("confidential", "Is anything confidential, unconfirmed or not to be named?"),
        ("motivation", "In one or two sentences: why do you do this work, and what do you want next?"),
        ("preferences", "Preferences: hybrid, remote, relocation, travel, notice period?"),
        ("traits", "Three words a colleague would use about you, each with a short example."),
        ("dislikes", "Anything you dislike about your old letters or CVs?")]


def say(*lines):
    print("\n".join(lines))


# ---- intake -------------------------------------------------------------------------------------------------------

def extract(path):
    """Plain text of a file, or None when code cannot read it (images, scans)."""
    suffix = path.suffix.lower()
    try:
        if suffix in (".txt", ".md", ".yaml", ".yml", ".csv", ".tex"):
            return path.read_text(encoding="utf-8", errors="replace")
        if suffix == ".pdf":
            from pypdf import PdfReader
            text = "\n\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
            return text if text.strip() else None
        if suffix == ".docx":
            with zipfile.ZipFile(path) as z:
                xml = z.read("word/document.xml").decode("utf-8", errors="replace")
            return re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", "\n", xml))
    except Exception:
        return None
    return None


def classify(path, text):
    """cv, letter, transcript, photo or other. Rules, not judgment."""
    name = path.name.lower()
    if path.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and not text:
        return "photo" if re.search(r"head|photo|portrait|foto|profile", name) else "other"
    if text is None:
        return "other"
    low, words = text.lower(), len(text.split())
    if re.search(r"transcript|degree certificate|certificate of|academic record|diploma supplement", low):
        return "transcript"
    letter = len(re.findall(r"\b(dear|hello|hi there|best regards|kind regards|sincerely|yours faithfully|yours sincerely)\b", low))
    cv = len(set(re.findall(r"\b(work experience|experience|education|skills|languages|employment|projects|summary|profile)\b", low)))
    if re.search(r"cover|letter", name) and words >= 60:
        return "letter"
    if re.search(r"\bcv\b|resume|resumé|curriculum", name):
        return "cv"
    if letter >= 2 and words >= 60 and letter >= cv:
        return "letter"
    return "cv" if cv >= 3 else "other"


def pick_files():
    """Open the computer's own file dialog and return the chosen paths ([] when the dialog cannot be shown or nothing was chosen)."""
    import shutil, subprocess
    commands = []
    if sys.platform == "darwin":
        commands.append(["osascript", "-e", 'set f to choose file with multiple selections allowed with prompt "Choose your old CVs, letters and other documents"\n'
                         'set out to ""\nrepeat with x in f\nset out to out & POSIX path of x & linefeed\nend repeat\nreturn out'])
    elif sys.platform.startswith("win"):
        commands.append(["powershell", "-NoProfile", "-Command", "Add-Type -AssemblyName System.Windows.Forms; $d = New-Object System.Windows.Forms.OpenFileDialog; "
                         "$d.Multiselect = $true; $d.Title = 'Choose your old CVs, letters and other documents'; if ($d.ShowDialog() -eq 'OK') { $d.FileNames -join [Environment]::NewLine }"])
    else:
        if shutil.which("zenity"):
            commands.append(["zenity", "--file-selection", "--multiple", "--separator=\n", "--title=Choose your old CVs, letters and other documents"])
        if shutil.which("kdialog"):
            commands.append(["kdialog", "--getopenfilename", str(Path.home()), "--multiple", "--separate-output", "--title", "Choose your old CVs, letters and other documents"])
    for command in commands:
        try:
            out = subprocess.run(command, capture_output=True, text=True, timeout=600).stdout
        except Exception:
            continue
        return [l.strip() for l in out.splitlines() if l.strip()]
    try:   # Python's own dialog, where tkinter is installed
        import tkinter
        from tkinter import filedialog
        root = tkinter.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        chosen = filedialog.askopenfilenames(title="Choose your old CVs, letters and other documents")
        root.destroy()
        return list(chosen)
    except Exception:
        return []


def add_files(paths):
    """Copy the files (or the files inside the folders) the applicant points at into inbox/. The originals are never moved or changed."""
    import shutil
    INBOX.mkdir(parents=True, exist_ok=True)
    added, missing = [], []
    for raw in paths:
        p = Path(raw).expanduser()
        if not p.exists():
            missing.append(str(raw))
            continue
        for f in ([x for x in sorted(p.rglob("*")) if x.is_file()] if p.is_dir() else [p]):
            target = INBOX / f.name
            n = 2
            while target.exists():
                target = INBOX / f"{f.stem}_{n}{f.suffix}"
                n += 1
            shutil.copy2(f, target)
            added.append(f.name)
    if missing:
        say("Not found, skipped: " + ", ".join(missing))
    return added


def intake(sort_only=False, paths=None, pick=False):
    chosen = list(paths or [])
    if pick:
        picked = pick_files()
        if not picked:
            say("No file dialog could be shown here (it needs zenity or kdialog on Linux). Give the path of each file instead: setup.py intake PATH [PATH ...]")
        chosen += picked
    if chosen:
        added = add_files(chosen)
        say(f"Copied {len(added)} file(s) into the inbox: {', '.join(added)}" if added else "No files were copied.")
    INTAKE.mkdir(parents=True, exist_ok=True)
    index = yaml.safe_load(INDEX.read_text(encoding="utf-8")) if INDEX.exists() else {}
    index = index or {}
    sources = [(f, None) for f in sorted(INBOX.rglob("*")) if f.is_file() and f.name != ".gitkeep"]
    for kind, folder in FOLDERS.items():   # files the applicant put straight into a folder are read too
        sources += [(f, kind) for f in sorted(folder.glob("*")) if f.is_file() and f.name != ".gitkeep" and f.name not in index]
    for path, known in sources:
        text = extract(path)
        kind = known or classify(path, text)
        target = FOLDERS[kind] / ("headshot.jpg" if kind == "photo" else path.name)
        if path != target:
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() and kind != "photo":
                target = target.with_name(f"{target.stem}_{datetime.date.today():%Y%m%d}{target.suffix}")
            path.rename(target)
        entry = {"kind": kind, "path": target.relative_to(DATA).as_posix(), "words": len((text or "").split()), "text": None}
        if text:
            safe = ID_NUMBER.sub("(ID number removed)", text)
            out = INTAKE / f"{kind}__{target.stem}.txt"
            out.write_text(safe, encoding="utf-8")
            entry["text"] = out.relative_to(DATA).as_posix()
        index[target.name] = entry
    INDEX.write_text(yaml.safe_dump(index, allow_unicode=True, sort_keys=True), encoding="utf-8")
    if not index and not sort_only:
        sys.exit("No files have been handed over. /cv-personalize needs at least one: an old CV, an old cover letter, a LinkedIn PDF, transcripts or a text file with your history. "
                 f"Put them in {INBOX} and run this again. Notes typed in chat do not replace a file: save them as a .txt file in the inbox.")
    if not sort_only:   # /cv-init only sorts: it must not start the personalization the hook then insists on finishing
        MARKER.write_text(datetime.datetime.now().isoformat(timespec="seconds"), encoding="utf-8")
    counts = {k: sum(1 for e in index.values() if e["kind"] == k) for k in FOLDERS}
    say(f"Intake: {len(index)} file(s) read ({', '.join(f'{n} {k}' for k, n in counts.items() if n)})." if index else "Intake: no files handed over yet.",
        "Extracted text is in personal/intake/ (read these, not the originals). ID numbers are removed from it.")
    if counts["photo"]:
        say("A photo was found (documents/photo/headshot.jpg). Ask the user once whether CVs should show it. Yes: `setup.py init --photo`. No: leave it, the default is no photo.")
    unreadable = [n for n, e in index.items() if e["text"] is None and e["kind"] != "photo"]
    if unreadable:
        say("Code could not read these (scans or images). Read them yourself and keep what they say with `setup.py note`: " + ", ".join(unreadable))
    other = [n for n, e in index.items() if e["kind"] == "other"]
    if other:
        say("Not recognised as a CV, letter, transcript or photo (kept in reference/): " + ", ".join(other),
            "If one of them is a CV, letter or transcript, rename it with cv, letter or transcript in the name and run `setup.py intake` again.")
    if not counts["letter"]:
        say("No cover letter found: carry on. Without one the voice is not measured (`setup.py voice --none` records that), and a letter is the first thing the final report suggests adding.")
    if not counts["cv"]:
        say("No CV found: carry on with what there is. An old CV or a LinkedIn export is the first thing the final report suggests adding.")
    say("", "Next: setup.py voice, then draft the files, then setup.py gaps, setup.py check, setup.py finish.")


# ---- voice --------------------------------------------------------------------------------------------------------

def language_of(text):
    """English, or the first custom language of config.yaml when the text does not read as English. One language configured: that one."""
    langs = settings()["languages"]
    words = re.findall(r"[^\W\d_]+", text.lower())
    custom = [l for l in langs if l != "en"]
    if len(langs) == 1 or not words:
        return langs[0]
    english = sum(w in {"and", "the", "that", "with", "for", "have", "is", "to", "of", "my", "in"} for w in words) / len(words) >= 0.08
    return "en" if english and "en" in langs or not custom else custom[0]


def AND_WORDS():
    words = {"and"} | {str(r.get("and_word") or "").lower() for r in settings()["language_rules"].values()}
    return r"\b(?:" + "|".join(re.escape(w) for w in sorted(words - {""})) + r")\b"


def analyse(text):
    lines = [l.strip() for l in text.splitlines()]
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    body = [p for p in paragraphs if len(p.split()) >= 12]
    sentences = [s for p in body for s in SENTENCE.split(" ".join(p.split())) if s]
    lengths = [len(s.split()) for s in sentences]
    greeting = next((l for l in lines if l), "")
    tail = [l for l in lines if l][-4:]
    closer = next((l for l in tail if re.fullmatch(r"(best|kind|warm) regards,?|sincerely,?|yours,?|best,?", l.lower())), "") \
        or next((l for l in reversed(tail[:-1]) if len(l.split()) <= 4 and l.endswith(",")), "")   # any language: the short line ending in a comma before the name
    lang = language_of(text)
    fp = ["i", "i'm", "i've", "my"] if lang == "en" else [w.lower() for w in (settings()["language_rules"].get(lang) or {}).get("first_person") or []]
    starts = sum(1 for s in sentences if s.split() and s.split()[0].strip(",.;:").lower() in fp)
    return {"first_share": starts / len(sentences) if sentences else 0, "language": lang, "words": len(text.split()), "paragraphs": len(body), "sentences": len(lengths),
            "mean": statistics.mean(lengths) if lengths else 0, "p90": sorted(lengths)[int(0.9 * (len(lengths) - 1))] if lengths else 0,
            "longest": max(lengths, default=0), "and_max": max((len(re.findall(AND_WORDS(), s.lower())) for s in sentences), default=0),
            "exclaim": text.count("!"), "greeting": greeting if len(greeting.split()) <= 4 and not greeting.lower().startswith("application") else "", "closing": closer}


def voice(none=False):
    letters = sorted(INTAKE.glob("letter__*.txt"))
    if not letters and not none:
        sys.exit("No letter in personal/intake/. Run `setup.py intake` after the user hands over an old letter, or `setup.py voice --none` to continue without one.")
    if not letters:
        VOICE.write_text(yaml.safe_dump({"letters": 0, "max_sentence_words": 30}), encoding="utf-8")
        say("Voice: no letter to measure. The general rules in docs/STYLE.md apply (sentences up to 30 words).")
        return
    reports = [analyse(p.read_text(encoding="utf-8")) for p in letters]
    mean = round(statistics.mean(r["mean"] for r in reports), 1)
    p90 = max(r["p90"] for r in reports)
    data = {"letters": len(reports), "sentence_mean": mean, "sentence_p90": p90, "sentence_longest": max(r["longest"] for r in reports),
            "paragraphs": round(statistics.median(r["paragraphs"] for r in reports)), "words": round(statistics.median(r["words"] for r in reports)),
            "and_per_sentence_max": max(r["and_max"] for r in reports), "exclamation_marks": max(r["exclaim"] for r in reports),
            "greeting": {r["language"]: r["greeting"] for r in reports if r["greeting"]}, "closing": {r["language"]: r["closing"] for r in reports if r["closing"]},
            "max_sentence_words": max(25, round(p90 * 1.3))}
    VOICE.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
    share, longest = max(r["first_share"] for r in reports), max(r["words"] for r in reports)
    derived = {"letter_first_person_share": min(0.6, max(0.2, round(share * 1.2 + 0.05, 2))), "letter_max_words": min(450, max(250, int(round(longest * 1.15, -1))))}
    if CONFIG.exists():   # the letter rules start from the applicant's own letters, within what Harvard allows (one page)
        from setup import write_config
        cfg = settings()
        cfg["rules"].update(derived)
        write_config(cfg)
    block = "\n".join([VOICE_BLOCK[0], "## Measured voice", f"Measured from {len(reports)} old letter(s) by `setup.py voice`. `apply.py` enforces the sentence length. Do not edit: run `setup.py voice` again after more letters.", "",
                       f"- Sentences average {mean} words, 90 percent are {p90} words or shorter, the longest is {data['sentence_longest']}. No sentence in a letter slot may pass {data['max_sentence_words']} words.",
                       f"- A letter has about {data['paragraphs']} paragraphs and {data['words']} words.",
                       f"- Rules set from these letters (config.yaml): letter_first_person_share {derived['letter_first_person_share']}, letter_max_words {derived['letter_max_words']}.",
                       f"- At most {data['and_per_sentence_max']} \"and\" in one sentence in the old letters.",
                       f"- Greeting: {', '.join(data['greeting'].values()) or 'not found'}. Closing: {', '.join(data['closing'].values()) or 'not found'}. Exclamation marks per letter: up to {data['exclamation_marks']}.", VOICE_BLOCK[1]])
    text = STYLE.read_text(encoding="utf-8") if STYLE.exists() else "# Your style rules\n"
    if VOICE_BLOCK[0] in text:
        text = re.sub(re.escape(VOICE_BLOCK[0]) + r".*?" + re.escape(VOICE_BLOCK[1]), lambda _: block, text, flags=re.S)
    else:
        text = text.rstrip() + "\n\n" + block + "\n"
    STYLE.write_text(text, encoding="utf-8")
    if SKELETON.exists():   # greeting and closing come from the old letters, not from the agent
        skeleton = yaml.safe_load(SKELETON.read_text(encoding="utf-8"))
        for lang in (l for l in settings()["languages"] if l in skeleton):
            for key in ("greeting", "closing"):
                found = data[key].get(lang)
                if found:
                    skeleton[lang][key] = found
        header = "".join(l + "\n" for l in SKELETON.read_text(encoding="utf-8").splitlines() if l.startswith("#")) + "\n"
        SKELETON.write_text(header + yaml.safe_dump(skeleton, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    say(f"Voice measured from {len(reports)} letter(s): sentences average {mean} words, limit {data['max_sentence_words']}. Written to voice.yaml and STYLE.md; greeting and closing set in skeleton.yaml.")


# ---- notes and gaps (the default: no interview) ---------------------------------------------------------------------

def note(text):
    """Information the applicant gave in chat, kept word for word next to the extracted files."""
    if not text.strip():
        sys.exit("Give the text to keep.")
    INTAKE.mkdir(parents=True, exist_ok=True)
    with (INTAKE / "notes.txt").open("a", encoding="utf-8") as f:
        f.write(f"[{datetime.date.today()}] {' '.join(text.split())}\n")
    say("Kept in personal/intake/notes.txt. Numbers in the profile may now come from it.")


def gaps():
    """One report of everything that is missing, written to personal/GAPS.md. Never asks, never blocks."""
    from setup import describe
    found, seen = [], set()
    for _, _, m in unresolved(PROFILE, SKELETON, NOTES, STYLE):
        key = m.strip("_")
        if key not in seen:
            seen.add(key)
            found.append(f"{key}: {describe(key)}")
    p = (yaml.safe_load(PROFILE.read_text(encoding="utf-8")) if PROFILE.exists() else None) or {}
    for e in (p.get("experience") or []) + (p.get("education") or []) + (p.get("projects") or []):
        if isinstance(e.get("dates"), dict) and not e["dates"].get("end"):
            found.append(f"End date of '{(e.get('org') or {}).get('en', e['id'])}' (YYYY-MM, or present)")
    main = (p.get("experience") or [{}])[0]
    for b in main.get("bullets") or []:
        if not b.get("hold") and not re.search(r"\d", str(b.get("en", ""))):
            found.append(f"A number, scale or result for: \"{b.get('en')}\"")
    primary = settings()["languages"][0]
    if primary == "en":
        for e in (p.get("experience") or []) + (p.get("education") or []) + (p.get("projects") or []):
            for b in e.get("bullets") or []:
                first = re.sub(r"[^a-z]", "", (str(b.get("en", "")).split() or [""])[0].lower())
                if first and not b.get("hold") and first not in VERBS and not first.endswith("ed"):
                    found.append(f"Bullet {b.get('id')} may not start with an action verb (Harvard): \"{b.get('en')}\"")
    notes = NOTES.read_text(encoding="utf-8") if NOTES.exists() else ""
    found += [m.strip() for m in re.findall(r"^- Missing: (.+)$", notes, re.M)]
    lines = ["# Gaps", "", "What is missing, from the last `setup.py gaps`. Nothing here blocks building a CV: the build only warns.",
             "Hand over more files, or tell the agent in chat. To be asked about these one batch at a time, run `/cv-personalize --refine`.", "",
             "## Missing", *([f"- {f}" for f in found] or ["- nothing found"]), "", "## Would add depth, if you have it", *[f"- {q}" for _, q in CORE], ""]
    GAPS.write_text("\n".join(lines), encoding="utf-8")
    say(f"{len(found)} gap(s) written to personal/GAPS.md.", *[f"  - {f}" for f in found[:12]], *(["  ..."] if len(found) > 12 else []),
        "", "This is a report, not a list of questions. Do not interview the user: tell them what is missing, that they can add it any time, and that `/cv-personalize --refine` asks about it.")


# ---- questions and answers (only for --refine) --------------------------------------------------------------------- ----------------------------------------------------------------------------------------

def answered():
    return set(re.findall(r"^## (\S+)", ANSWERS.read_text(encoding="utf-8"), re.M)) if ANSWERS.exists() else set()


def answer(qid, text, skip=False):
    if not skip and not text.strip():
        sys.exit("Give the answer word for word, or --skip.")
    stamp = f"{datetime.date.today()}"
    entry = f"\n## {qid}\n- {stamp}: " + ("skipped by the user" if skip else " ".join(text.split())) + "\n"
    ANSWERS.parent.mkdir(parents=True, exist_ok=True)
    ANSWERS.write_text((ANSWERS.read_text(encoding="utf-8") if ANSWERS.exists() else "# Answers, word for word\n\nNumbers and facts in the profile must trace back to these answers or to the files in intake/.\n") + entry, encoding="utf-8")
    say(f"Recorded {qid}.")


def open_questions():
    from setup import describe
    asked, out = answered(), []
    for _, _, m in unresolved(PROFILE, SKELETON, NOTES):
        key = m.strip("_")
        if f"ph:{key}" not in asked and f"ph:{key}" not in [q for q, _ in out]:
            out.append((f"ph:{key}", f"{key}: {describe(key)}"))
    out += [(i, t) for i, t in CORE]
    p = yaml.safe_load(PROFILE.read_text(encoding="utf-8")) if PROFILE.exists() else {}
    p = p or {}
    for e in (p.get("experience") or []) + (p.get("education") or []) + (p.get("projects") or []):
        if isinstance(e.get("dates"), dict) and not e["dates"].get("end"):
            out.append((f"end:{e['id']}", f"Has '{(e.get('org') or {}).get('en', e['id'])}' ended? Give the end date (YYYY-MM) or say it is ongoing."))
    main = ((p.get("experience") or [{}])[0])
    for b in main.get("bullets") or []:
        if not b.get("hold") and not re.search(r"\d", str(b.get("en", ""))):
            out.append((f"number:{b.get('id')}", f"Is there a number, scale or result for: \"{b.get('en')}\""))
    notes = NOTES.read_text(encoding="utf-8") if NOTES.exists() else ""
    for n, line in enumerate(re.findall(r"^- Missing: (.+)$", notes, re.M)[:12], 1):
        out.append((f"missing:{n}", line.strip()))
    return [(i, t) for i, t in out if i not in asked]


def questions():
    left = open_questions()
    for qid, text in left[:5]:
        say(f"[{qid}] {text}")
    say("", f"{max(len(left) - 5, 0)} more after these." if len(left) > 5 else "No further questions." if not left else "These are the last ones.",
        "Ask these exactly, one message. Record each reply with: setup.py answer ID \"the reply\" (or --skip). Then run questions again.")


# ---- hard rules ---------------------------------------------------------------------------------------------------

LINKEDIN_FILES = {   # the only files of a LinkedIn data export that are read. Messages, connections, ads data and the rest are never opened
    "Profile.csv": ("Profile", ["First Name", "Last Name", "Headline", "Summary", "Geo Location"]),
    "Positions.csv": ("Experience", ["Title", "Company Name", "Location", "Started On", "Finished On", "Description"]),
    "Education.csv": ("Education", ["Degree Name", "School Name", "Start Date", "End Date", "Notes", "Activities"]),
    "Projects.csv": ("Projects", ["Title", "Started On", "Finished On", "Description", "Url"]),
    "Skills.csv": ("Skills", ["Name"]),
    "Languages.csv": ("Languages", ["Name", "Proficiency"]),
    "Certifications.csv": ("Certifications", ["Name", "Authority", "Started On", "Finished On"]),
}


def linkedin(path):
    """Turn the applicant's own LinkedIn data export (the .zip they download, or its unpacked folder) into one text file in inbox/.
    Reads a file on their computer: no network, no sign-in. Only the profile, positions, education, projects, skills, languages and certifications are read."""
    import csv, io
    path = Path(path).expanduser()
    if str(path).lower().startswith(("http:", "https:")) or not path.exists():
        sys.exit("Give the path of your LinkedIn data export (the .zip you download, or the folder it unpacks to). This command reads a file on your computer and never opens linkedin.com. "
                 "To get it: LinkedIn, Settings, Data privacy, Get a copy of your data, choose the larger data archive.")
    def read(name):
        if path.is_dir():
            f = next((p for p in path.rglob(name)), None)
            return f.read_text(encoding="utf-8-sig", errors="replace") if f else None
        with zipfile.ZipFile(path) as z:
            hit = next((n for n in z.namelist() if n.split("/")[-1] == name), None)
            return z.read(hit).decode("utf-8-sig", errors="replace") if hit else None
    lines, found = [], []
    for name, (title, columns) in LINKEDIN_FILES.items():
        raw = read(name)
        if raw is None:
            continue
        rows = [r for r in csv.DictReader(io.StringIO(raw)) if any((v or "").strip() for v in r.values())]
        if not rows:
            continue
        found.append(name)
        lines += [title, ""] if title != "Profile" else []
        for r in rows:
            vals = [" ".join((r.get(c) or "").split()) for c in columns]
            if title == "Profile":
                lines += [" ".join(v for v in vals[:2] if v), *[v for v in vals[2:] if v], ""]
            elif title in ("Skills", "Languages"):
                lines.append(", ".join(v for v in vals if v) if title == "Languages" else vals[0])
            else:
                head = ", ".join(v for v in vals[:3] if v)
                dates = " to ".join(v for v in vals[3:5] if v) if title != "Education" else " to ".join(v for v in vals[2:4] if v)
                lines += [x for x in (head, dates, *[v for v in vals[5:] if v]) if x] + [""]
        if title in ("Skills", "Languages"):
            lines.append("")
    if not found:
        sys.exit(f"No LinkedIn data files found in {path}. Expected Positions.csv, Education.csv, Skills.csv and so on.")
    INBOX.mkdir(parents=True, exist_ok=True)
    out = INBOX / "linkedin_cv.txt"
    out.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    say(f"Read {', '.join(found)} from your LinkedIn export into {out.relative_to(DATA)}.",
        "Nothing else in the export was opened. Run `setup.py intake` to sort and read it with your other files.")


def material():
    """What the applicant has handed over or said, lower case: extracted files and notes (intake/), answers, saved ads, and the values in
    profile.yaml. Not CAREER_NOTES.md or the comments of any file: the agent writes those, so they prove nothing."""
    parts = [f.read_text(encoding="utf-8") for f in sorted(INTAKE.glob("*.txt"))] if INTAKE.exists() else []
    parts += [ANSWERS.read_text(encoding="utf-8")] if ANSWERS.exists() else []
    parts += [f.read_text(encoding="utf-8") for f in sorted((DATA / "applications").glob("*.ad.txt"))] if (DATA / "applications").exists() else []

    def values(x):
        if isinstance(x, dict):
            return [v for k, c in x.items() if k not in ("id", "track") for v in values(c)]
        if isinstance(x, list):
            return [v for c in x for v in values(c)]
        return [x] if isinstance(x, str) and "__" not in x else []
    prof = (yaml.safe_load(PROFILE.read_text(encoding="utf-8")) or {}) if PROFILE.exists() else {}
    parts += values({k: v for k, v in prof.items() if k in ("experience", "education", "projects", "skills", "summary", "headline")})
    return "\n".join(parts).lower()


def untraced(terms):
    """The terms that appear nowhere in the applicant's material. A keyword must come from it, never from the agent's own head."""
    from ranking import count
    text = material()
    return [t for t in terms if not count(t, text)]


STOP = set("""about above after again also among because been before being between both cannot could does doing down during each from further have having here into itself just more most much must other over same should some such than that their them then there these they this those through under until very were what when where which while will with within without would your you the and for are was has had not but can all any its our out use used using work worked working team teams year years new""".split())


def suggest(limit=30, text=None, extra_skip=(), min_n=2):
    """Terms that recur in the applicant's own material (single words and word pairs), most frequent first, with the number of mentions.
    Skipped: names and employers from profile.yaml, the stop_words of config.yaml, the English filler list, and in any language the words that make up
    more than 1.2 percent of all words (function words are that frequent in every language). A word is dropped when a longer form of it is kept
    (nurse, nurses) or when it only occurs inside one pair (patient safety)."""
    from collections import Counter
    p = yaml.safe_load(PROFILE.read_text(encoding="utf-8")) if PROFILE.exists() else {}
    skip = set(re.findall(r"[^\W\d_]{3,}", str((p or {}).get("personal", {}).get("name", "")).lower())) | set(extra_skip) | {w.lower() for w in settings()["stop_words"]}
    for key in ("experience", "education", "projects"):
        for e in (p or {}).get(key) or []:
            skip |= set(re.findall(r"[^\W\d_]{3,}", json.dumps(e.get("org", ""), ensure_ascii=False).lower()))
    body = (text if text is not None else material()).lower()
    tokens = re.findall(r"[^\W\d_]{3,}", body)
    freq = Counter(tokens)
    total = max(len(tokens), 1)
    common = {w for w, n in freq.items() if n / total > 0.012 and n >= 8} if total >= 200 else set()
    bad = STOP | skip | common
    words = Counter()
    for line in re.split(r"[\n.;:!?]", body):
        toks = re.findall(r"[^\W\d_]{3,}", line)
        for i, t in enumerate(toks):
            ok = len(t) >= 4 and t not in bad
            if ok:
                words[t] += 1
            if ok and i + 1 < len(toks) and len(toks[i + 1]) >= 4 and toks[i + 1] not in bad:
                words[f"{t} {toks[i + 1]}"] += 1
    kept = {w: n for w, n in words.items() if n >= min_n}
    singles = sorted(w for w in kept if " " not in w)   # word forms of one word (nurse, nurses; sjuksköterska, sjuksköterskor) become one stem
    cluster = []
    for w in [*singles, None]:
        if cluster and w is not None:
            stem = os.path.commonprefix([cluster[-1], w])
            if len(stem) >= max(5, min(len(cluster[-1]), len(w)) - 2):
                cluster.append(w)
                continue
        if len(cluster) > 1:
            stem = os.path.commonprefix(cluster)
            total = sum(kept.pop(x) for x in cluster)
            kept[stem] = total
        cluster = [w] if w is not None else []
    for pair in [w for w in kept if " " in w]:   # a word that only ever occurs inside one pair is the pair
        for part in pair.split():
            if part in kept and kept[part] <= kept[pair]:
                kept.pop(part)
    return sorted(kept.items(), key=lambda x: (-x[1], x[0]))[:limit]


def learn(files=None, limit=20):
    """Terms the saved ads use that none of the lists matches: [(term, mentions)]. The ads are the applicant's own material, so any of them may be added."""
    from ranking import count
    ads = [Path(f) for f in files] if files else (sorted((DATA / "applications").glob("*.ad.txt")) if (DATA / "applications").exists() else [])
    if not ads:
        return None, []
    text = "\n".join(f.read_text(encoding="utf-8") for f in ads)
    p = (yaml.safe_load(PROFILE.read_text(encoding="utf-8")) if PROFILE.exists() else None) or {}
    known = list(settings()["keywords"]) + [i for g in p.get("skills") or [] for i in g.get("items") or []]
    for t in track_keys():
        known += (preset_for(t) or {}).get("keywords") or []
    return ads, [(w, n) for w, n in suggest(limit * 3, text, min_n=2) if not any(count(k, w) for k in known)][:limit]


SECTION_WORDS = {"experience", "work experience", "education", "skills", "summary", "profile", "projects", "languages", "employment", "contact", "references"}


def candidate_tracks():
    """The kinds of job the applicant's own material points to: headline lines of old CVs, role titles in profile.yaml, titles of saved ads.
    [(title, [where it was found], [terms from the files that mention it])]. Code finds them, the applicant's files decide."""
    docs = {f.name: f.read_text(encoding="utf-8") for f in sorted(INTAKE.glob("*.txt"))} if INTAKE.exists() else {}
    ads = sorted((DATA / "applications").glob("*.ad.txt")) if (DATA / "applications").exists() else []
    docs.update({f.name: f.read_text(encoding="utf-8") for f in ads})
    found = {}

    def add(title, where):
        title = " ".join(str(title).split()).strip(" -|,:")
        if 1 <= len(title.split()) <= 7 and len(title) >= 4 and not re.search(r"[@\d/]|http|www", title):
            found.setdefault(title.lower(), [title, set()])[1].add(where)
    for name, text in docs.items():
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        if name.startswith("cv__"):
            for l in lines[1:2]:   # the line after the name is the headline
                if l.lower().strip(": ") not in SECTION_WORDS and len(l.split()) >= 2:
                    add(l, "headline of " + name)
        if name.endswith(".ad.txt") and lines:
            add(lines[0], "title of " + name)
    p = (yaml.safe_load(PROFILE.read_text(encoding="utf-8")) if PROFILE.exists() else None) or {}
    for e in p.get("experience") or []:
        role = (e.get("role") or {}).get("en") if isinstance(e.get("role"), dict) else e.get("role")
        if role:
            add(role, "role at " + str((e.get("org") or {}).get("en", e.get("id"))) if isinstance(e.get("org"), dict) else "a role in profile.yaml")
    out = []
    for key, (title, where) in found.items():
        words = [w for w in re.findall(r"[^\W\d_]{4,}", key) if w not in STOP]
        mine = "\n".join(t for t in docs.values() if any(w in t.lower() for w in words))
        terms = [w for w, _ in suggest(8, mine, set(re.findall(r"[a-z]{3,}", key)))] if mine else []
        out.append((title, sorted(where), terms))
    return out


def check():
    """Every rule the profile, notes, letter wording and style file must satisfy. Returns a list of error sentences."""
    if not PROFILE.exists():
        return ["profile.yaml does not exist: run /cv-init"]
    cfg, errors = settings(), []
    p = yaml.safe_load(PROFILE.read_text(encoding="utf-8")) or {}
    sources = " ".join((f.read_text(encoding="utf-8") for f in sorted(INTAKE.glob("*.txt"))) if INTAKE.exists() else []) + (ANSWERS.read_text(encoding="utf-8") if ANSWERS.exists() else "")
    tracks = set(p.get("headline") or {})
    errors += [f"track {t} has no preset: run `setup.py track {t}` (--first education for a student CV)" for t in sorted(tracks - track_keys())]
    lo_f, hi_f = cfg["rules"]["cv_font_range"]
    if cfg.get("letter_font_size") and not lo_f <= cfg["letter_font_size"] <= hi_f:
        errors.append(f"config.yaml letter_font_size {cfg['letter_font_size']} is outside the allowed {lo_f} to {hi_f} (rules.cv_font_range)")
    if not lo_f <= cfg["cv_font_size"] <= hi_f:
        errors.append(f"config.yaml cv_font_size {cfg['cv_font_size']} is outside the allowed {lo_f} to {hi_f} (rules.cv_font_range)")
    langs = cfg["languages"]
    ids = set()
    for key in ("experience", "education", "projects"):
        for e in p.get(key) or []:
            where = f"{key}.{e.get('id', '?')}"
            if not re.fullmatch(r"[a-z0-9-]+", str(e.get("id", ""))) or e["id"] in ids:
                errors.append(f"{where}: id must be unique, lower case letters, digits and hyphens")
            ids.add(e.get("id"))
            for field in ("org", "role", "place"):
                for lang in langs:
                    if not str((e.get(field) or {}).get(lang) if isinstance(e.get(field), dict) else e.get(field) or "").strip():
                        errors.append(f"{where}.{field}.{lang} is empty")
            d = e.get("dates") or {}
            if not re.fullmatch(r"\d{4}-\d{2}", str(d.get("start", ""))) or not re.fullmatch(r"present|\d{4}-\d{2}", str(d.get("end", ""))):
                errors.append(f"{where}.dates: start as YYYY-MM and end as YYYY-MM or present")
            if not e.get("bullets"):
                errors.append(f"{where}: no bullets")
            for b in e.get("bullets") or []:
                at = f"{where}.{b.get('id', '?')}"
                if not re.fullmatch(r"[a-z0-9-]+", str(b.get("id", ""))) or b["id"] in ids:
                    errors.append(f"{at}: bullet id must be unique, lower case letters, digits and hyphens")
                ids.add(b.get("id"))
                for lang in langs:
                    text = str(b.get(lang, "")).strip()
                    n = len(text.split())
                    lo, hi = cfg["rules"]["bullet_words"]
                    if lang == langs[0] and not lo <= n <= hi:
                        errors.append(f"{at}.{lang}: {n} words, a bullet is {lo} to {hi} (config.yaml rules.bullet_words)")
                    pronoun = r"\b(I|I'm|I've|we|We|my|My|our|Our|me)\b" if lang == "en" else (r"\b(" + "|".join(re.escape(w) for w in (cfg["language_rules"].get(lang) or {}).get("first_person") or ["\0"]) + r")\b")
                    if not cfg["rules"]["cv_first_person"] and re.search(pronoun, text, 0 if lang == "en" else re.I):
                        errors.append(f"{at}.{lang}: no personal pronouns in a CV bullet (Harvard): start with an action verb")
                    elif not text:
                        errors.append(f"{at}.{lang} is empty")
                    if ";" in text:
                        errors.append(f"{at}.{lang}: no semicolons")
                    if not b.get("hold"):
                        errors += [f"{at}.{lang}: the number '{x}' is in no handed-over file, note or answer" for x in dict.fromkeys(re.findall(r"\d+", text)) if not re.search(rf"(?<!\d){x}(?!\d)", sources)]
    for s in p.get("skills") or []:
        if not (s.get("items") and all(s.get("label", {}).get(l) for l in langs)):
            errors.append(f"skills group {s.get('label')}: needs a label per language and items")
        elif len(set(s["items"])) != len(s["items"]):
            errors.append(f"skills group {s['label'].get(langs[0])}: an item is listed twice")
    for t in sorted(tracks):
        for lang in langs:
            if not str((p["headline"][t] or {}).get(lang, "")).strip():
                errors.append(f"headline.{t}.{lang} is empty")
    skill_items = {i for s in p.get("skills") or [] for i in s.get("items") or []}
    errors += [f"config.yaml keywords: '{k}' appears nowhere in the applicant's material. Keywords come from their files, notes and ads: setup.py keywords --suggest" for k in untraced(cfg["keywords"])]
    if len(cfg["keywords"]) < 5:
        errors.append("config.yaml keywords: list at least 5 general terms that ads in the applicant's field use, on top of the skill items: setup.py keywords --add a,b,c")
    errors += [f"config.yaml always_skills: '{i}' is not a skill item in profile.yaml" for i in cfg["always_skills"] if skill_items and i not in skill_items]
    for t_ in sorted(tracks):
        preset = preset_for(t_) or {}
        if len(preset.get("keywords") or []) < 3:
            errors.append(f"track {t_}: list at least 3 keywords that signal this kind of job: setup.py track {t_} --keywords a,b,c")
        errors += [f"track {t_} keywords: '{k}' appears nowhere in the applicant's material (setup.py keywords --suggest shows what does)" for k in untraced(preset.get("keywords") or [])]
        errors += [f"track {t_} always_skills: '{i}' is not a skill item in profile.yaml" for i in preset.get("always_skills") or [] if skill_items and i not in skill_items]
    if SKELETON.exists():
        sk = yaml.safe_load(SKELETON.read_text(encoding="utf-8")) or {}
        for lang in langs:
            part = sk.get(lang)
            if not part:
                errors.append(f"skeleton.yaml has no section for {lang}")
                continue
            used = set(re.findall(r"\{(\w+)\}", " ".join(part.get("paragraphs", []))))
            wanted = set(part.get("slots", []))
            if not wanted <= used or not used <= wanted | {"role", "company", "wider"} or "experience" not in wanted:
                errors.append(f"skeleton.yaml {lang}: the {{slots}} in the paragraphs must match slots: {sorted(wanted)} (found {sorted(used)})")
            errors += [f"skeleton.yaml: no limit for the slot {s}" for s in wanted if s not in (sk.get("limits") or {})]
    notes = NOTES.read_text(encoding="utf-8") if NOTES.exists() else ""
    errors += [f"CAREER_NOTES.md: heading '{h}' is missing" for h in NOTES_HEADINGS if h not in notes]
    if not re.search(r"^### \d+\. ", notes, re.M):
        errors.append("CAREER_NOTES.md: at least one numbered work item (### 1. ...)")
    sk_all = (yaml.safe_load(SKELETON.read_text(encoding="utf-8")) if SKELETON.exists() else None) or {}
    for lang in (l for l in langs if l != "en"):
        titles = cfg["section_titles"].get(lang) or {}
        if not all(str(titles.get(k, "")).strip() for k in SECTIONS) or titles == cfg["section_titles"]["en"]:
            errors.append(f"config.yaml section_titles.{lang}: translate the {len(SECTIONS)} CV section titles (they are missing or still English)")
        rules = cfg["language_rules"].get(lang) or {}
        if not (rules.get("first_person") and str(rules.get("and_word") or "").strip()):
            errors.append(f"config.yaml language_rules.{lang}: give first_person (the words for I and my) and and_word (the word for and)")
        if "en" in sk_all and lang in sk_all and [sk_all[lang].get("role_line"), sk_all[lang].get("paragraphs")] == [sk_all["en"].get("role_line"), sk_all["en"].get("paragraphs")]:
            errors.append(f"personal/skeleton.yaml {lang}: still a copy of the English wording. Rewrite it in {lang} from the old letters")
    measured = (yaml.safe_load(VOICE.read_text(encoding="utf-8")) if VOICE.exists() else None) or {}
    if "letters" not in measured:
        errors.append("voice.yaml is blank: run setup.py voice (or voice --none when there is no letter)")
    if not (STYLE.exists() and VOICE_BLOCK[0] in STYLE.read_text(encoding="utf-8") or measured.get("letters") == 0):
        errors.append("STYLE.md has no measured voice block: run setup.py voice")
    return errors


def finish():
    errors = check()
    if errors:
        say(f"Not finished: {len(errors)} problem(s)", *[f"  - {e}" for e in errors[:25]], *(["  ..."] if len(errors) > 25 else []))
        sys.exit(1)
    MARKER.unlink(missing_ok=True)
    left = unresolved(PROFILE, SKELETON, NOTES, STYLE)
    say("Personalization passes every check." + (f" {len(left)} placeholder(s) are still open: building works and warns, and setup.py gaps lists them." if left else ""),
        "Run setup.py gaps and setup.py status, then tell the user what is thin or open.")
