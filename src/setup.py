#!/usr/bin/env python
"""Set up, personalize and reset the data folder (personal/). Behind /cv-init, /cv-personalize and /cv-reset.

  python src/setup.py init [--name N] [--languages en,fi] [--paper a4|letter] [--font-size 10|11|12] [--photo|--no-photo]
        Creates the missing folders of personal/ and writes config.yaml. Creates the starting files from src/seeds/ when they are missing. Safe to run again: it only adds
        what is missing and changes the settings you give. Checks that uv and a LaTeX engine are installed.
  python src/setup.py rules [KEY=VALUE --reason "..."] | track [NAME ...] | intake | voice | note "text" | gaps | check | finish   (--refine only: questions | answer ID "text")
        The mandated steps of /cv-personalize (see src/intake.py). Nothing here blocks building an application:
        apply.py only warns while the setup is unfinished.
  python src/setup.py status
        What is still open: placeholders, empty profile sections, missing files, source material handed over.
  python src/setup.py set KEY=VALUE [KEY=VALUE ...]
        Fills every __KEY__ placeholder in the profile, the letter wording and the notes. Safe to run again.
  python src/setup.py reset [--yes] [--no-backup]
        Deletes the data folder and the letter wording, and sets the folder up again, empty. Lists what goes, makes a backup and asks you
        to type RESET. Only the applicant runs this: a hook refuses the agent.
"""
import argparse, copy, datetime, json, re, shutil, subprocess, sys, textwrap
from pathlib import Path
import yaml

from config import LANG_CODE, RULES, RULE_TABLE, completeness, depth, settings, unresolved
import intake as material_of
from paths import ARCHIVE, CONFIG, DATA, DEFAULT_SKELETON, INBOX, MY_TRACKS, NOTES, PROFILE, ROOT, SEEDS, SKELETON, STYLE, TRACKS, preset_for, track_keys, track_names

TEXT_FILES = [PROFILE, SKELETON, NOTES, STYLE]
SOURCE_FOLDERS = {"inbox": INBOX, "old CVs": ARCHIVE / "cv_versions", "old cover letters": ARCHIVE / "cover_letters",
                  "transcripts and certificates": DATA / "documents" / "transcripts", "photo": DATA / "documents" / "photo",
                  "reference material": DATA / "reference"}

# What each placeholder stands for. A placeholder not listed here is described by its line in the file.
DESCRIPTIONS = {
    "NAME": "full name as it should stand on the CV and in file names",
    "LOCATION": "city and country shown under the name",
    "EMAIL": "contact email",
    "PHONE": "contact phone number, with country code",
    "LINKEDIN": "LinkedIn address, or empty for none",
    "GITHUB": "GitHub (or portfolio) address, or empty for none",
}


def describe(key):
    if key in DESCRIPTIONS:
        return DESCRIPTIONS[key]
    return "see the line"


def say(*lines):
    print("\n".join(lines))


def tools():
    """(label, found) for what the tool needs besides Python packages."""
    latex = shutil.which("tectonic") or shutil.which("pdflatex")
    return [("uv", bool(shutil.which("uv"))), (f"LaTeX engine ({Path(latex).name})" if latex else "LaTeX engine (tectonic or pdflatex)", bool(latex))]


def write_config(cfg):
    DATA.mkdir(parents=True, exist_ok=True)
    lead = cfg["lead"]
    CONFIG.write_text(f"""# Settings for this applicant. Edit by hand or let /cv-personalize change them.
languages: {json.dumps(cfg['languages'])}      # language codes of the CVs and letters. English is built in; any other code is a custom language
paper: {cfg['paper']}                 # a4 or letter
cv_font_size: {cfg['cv_font_size']}           # 10 to 12 points; larger fits less on one page
letter_font_size: {cfg['letter_font_size'] if cfg['letter_font_size'] else 'null'}        # 10 to 12 points; null means the same as cv_font_size
photo: {str(cfg['photo']).lower()}              # a photo on every CV: add documents/photo/headshot.jpg first

# Custom languages (anything but English): the CV section titles and the words the letter checks need. /cv-personalize fills these in.
section_titles:
{textwrap.indent(yaml.safe_dump({k: v for k, v in cfg['section_titles'].items() if k != 'en'}, allow_unicode=True, sort_keys=False).replace('{}', '').rstrip(), '  ') if len(cfg['section_titles']) > 1 else '  {}'}
language_rules:   # first_person: the words for "I" and "my". and_word: the word for "and"
{textwrap.indent(yaml.safe_dump({k: v for k, v in cfg['language_rules'].items() if k != 'en'}, allow_unicode=True, sort_keys=False).rstrip(), '  ') if len(cfg['language_rules']) > 1 else '  {}'}

# Skills listed on every CV, written exactly as in profile.yaml. Keep it to the few that suit almost every ad.
always_skills: {json.dumps(cfg['always_skills'], ensure_ascii=False)}
# General keywords: terms the ads in your field use (tools, methods, kinds of work). Every skill item in profile.yaml counts as one too.
# An ad decides which of them matter, and a CV shows the bullets and skills that match. See: setup.py keywords
keywords: {json.dumps(cfg['keywords'], ensure_ascii=False)}
# How your field reads after "a broad understanding of" in the letter, e.g. "the wider field of nursing". Empty leaves that clause out. See: setup.py letter
wider_field: {json.dumps(cfg['wider_field'], ensure_ascii=False)}
# Words the keyword suggestions skip, such as filler in your language. Add with: setup.py keywords --exclude a,b
stop_words: {json.dumps(cfg['stop_words'], ensure_ascii=False)}
# Skills that count as AI items: at most 2 of them per CV unless the role is an AI role.
ai_skills: {json.dumps(cfg['ai_skills'], ensure_ascii=False)}
min_per_rubric: {cfg['min_per_rubric']}        # every skills line shows at least this many items

# Writing and layout rules. "Harvard" marks defaults taken from the Harvard OCS resume and cover letter guides; the rest are tool defaults.
# /cv-personalize revises them from your own material with: setup.py rules KEY=VALUE --reason "..." (every change is logged in STYLE.md).
rules:
{chr(10).join(f"  {k}: {json.dumps(cfg['rules'][k], ensure_ascii=False)}   # {RULE_TABLE[k][1]}: {RULE_TABLE[k][2]}" for k in RULE_TABLE)}

# Employer names that may appear in only one experience paragraph of a letter.
employers: {json.dumps(cfg['employers'], ensure_ascii=False)}

# Optional rules for the experience that leads the letter (usually the current job). Empty means no rule.
lead:
  entry: {json.dumps(lead['entry'])}          # id of the profile.yaml entry, e.g. your current job
  employer: {json.dumps(lead['employer'])}       # must be named in the first experience paragraph
  keywords: {json.dumps(lead['keywords'], ensure_ascii=False)}       # the first paragraph mentions at least one of these
  bullets: {json.dumps(lead['bullets'])}        # [min, max] bullets to pick for that entry, e.g. [4, 6]
  role_focus: {json.dumps(lead['role_focus'], ensure_ascii=False)}    # [{{role_contains: "scien", first_sentence_keywords: ["models"], first_bullet: "models"}}]
""", encoding="utf-8")


STRUCTURE = ["applications", "applications/versions", "tracks", "archive/cover_letters", "archive/cv_versions", "archive/sent", "documents/photo",
             "documents/transcripts", "inbox", "intake", "letters", "output/build", "output/in_progress", "output/latest", "output/ready",
             "output/reports", "reference", "variants"]   # the folders of personal/, each kept in git by a .gitkeep file
SEED_FILES = [PROFILE, NOTES, STYLE, material_of.VOICE, CONFIG]   # created blank by init from src/seeds/, from then on the applicant's own


def prepare():
    """Set up in place: create the missing folders of personal/ and the applicant's own copy of the letter wording."""
    for folder in STRUCTURE:
        (DATA / folder).mkdir(parents=True, exist_ok=True)
        keep = DATA / folder / ".gitkeep"
        if not keep.exists():
            keep.touch()
    for target in SEED_FILES:
        if not target.exists():
            shutil.copy(SEEDS / target.name, target)   # never overwrites what the applicant has written
    if not SKELETON.exists():
        shutil.copy(DEFAULT_SKELETON, SKELETON)   # the shipped letters/skeleton.yaml is never edited


def add_languages(cfg):
    """Everything a language other than English needs, started as a copy of the English version for /cv-personalize to translate.
    Adds what is missing and never overwrites."""
    custom = [l for l in cfg["languages"] if l != "en"]
    for lang in custom:
        cfg["section_titles"].setdefault(lang, dict(cfg["section_titles"]["en"]))
        cfg["language_rules"].setdefault(lang, {"first_person": [], "and_word": ""})
    if custom and SKELETON.exists():
        sk = yaml.safe_load(SKELETON.read_text(encoding="utf-8")) or {}
        added = [l for l in custom if l not in sk and "en" in sk]
        for lang in added:
            sk[lang] = copy.deepcopy(sk["en"])
        if added:
            header = "".join(l + "\n" for l in SKELETON.read_text(encoding="utf-8").splitlines() if l.startswith("#")) + "\n"
            SKELETON.write_text(header + yaml.safe_dump(sk, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    if custom and PROFILE.exists():   # a line per custom language under each English placeholder line, to be translated
        lines = PROFILE.read_text(encoding="utf-8").split("\n")
        out = []
        for i, line in enumerate(lines):
            out.append(line)
            m = re.match(r'^(\s*)en:\s*("?__[A-Z0-9_]+__"?)\s*$', line)
            if m:
                for lang in custom:
                    if not any(x.startswith(f"{m.group(1)}{lang}:") for x in lines[i + 1:i + 1 + len(custom) + 1]):
                        out.append(f"{m.group(1)}{lang}: {m.group(2)}")
        PROFILE.write_text("\n".join(out), encoding="utf-8")


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def replace(keys, text, quote):
    for key, value in keys.items():
        text = text.replace(f"__{key}__", json.dumps(value, ensure_ascii=False)[1:-1] if quote else value)
    return text


def fill(pairs):
    """Replace every __KEY__ in the text files of the data folder. Returns {key: number of places}."""
    counts = {k: 0 for k in pairs}
    for path in TEXT_FILES:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for key in pairs:
            counts[key] += text.count(f"__{key}__")
        new = replace(pairs, text, quote=path.suffix == ".yaml")
        if new != text:
            if path.suffix == ".yaml":
                yaml.safe_load(new)   # a value must never break the file
            path.write_text(new, encoding="utf-8")
    return counts


def counts_of(folder):
    return sum(1 for f in folder.rglob("*") if f.is_file() and f.name != ".gitkeep") if folder.exists() else 0


def status():
    say(f"Data folder: {DATA}")
    if not DATA.exists():
        say("Not set up yet. Run /cv-init (uv run src/setup.py init --name \"Your Name\").")
        return 1
    cfg = settings()
    say(f"Settings: languages {','.join(cfg['languages'])} / paper {cfg['paper']} / font {cfg['cv_font_size']}pt / photo {'yes' if cfg['photo'] else 'no'}")
    say("Tools: " + ", ".join(f"{label} {'ok' if ok else 'MISSING'}" for label, ok in tools()))
    open_ = unresolved(*TEXT_FILES)
    say("", f"Open placeholders: {len(open_)}")
    for key in sorted({m.strip('_') for _, _, m in open_}):
        where = [f"{p.name}:{n}" for p, n, m in open_ if m.strip("_") == key]
        say(f"  {key}: {describe(key)} ({', '.join(where[:4])}{', ...' if len(where) > 4 else ''})")
    gaps = completeness()
    say("", "Profile: " + ("complete" if not gaps else "not complete"))
    say(*[f"  - {g}" for g in gaps])
    say("", "Depth (targets in docs/PERSONALIZE_GUIDE.md, never blocks a build):")
    say(*[f"  {'ok  ' if ok else 'thin'} {text}" for ok, text in depth()])
    say("", "Source material handed over:")
    say(*[f"  {label}: {counts_of(folder)} file(s) in {folder.relative_to(DATA)}" for label, folder in SOURCE_FOLDERS.items()])
    made = [f for f in (DATA / "applications").glob("*.yaml") if f.stem != "registry"]
    say(f"  applications so far: {len(made)}")
    ready = not open_ and not gaps and all(ok for _, ok in tools())
    say("", "Ready to build applications: " + ("yes" if ready else "no. Run /cv-personalize to finish the setup."))
    return 0 if ready else 1


def init(a):
    languages = [l.strip().lower() for l in a.languages.split(",") if l.strip()] if a.languages else None
    if a.languages and (not languages or not all(LANG_CODE.fullmatch(l) for l in languages)):
        sys.exit(f"--languages is a comma separated list of language codes such as en or en,sv or fi, got {a.languages}")
    first = not DATA.exists()
    cfg = settings()
    for key, value in (("languages", languages), ("paper", a.paper), ("cv_font_size", a.font_size), ("photo", a.photo)):
        if value is not None:
            cfg[key] = value
    prepare()
    add_languages(cfg)
    write_config(cfg)
    if a.name:
        fill({"NAME": a.name})
    say(f"{'Set up' if first else 'Updated'} {DATA}",
        f"Settings: languages {','.join(cfg['languages'])} / paper {cfg['paper']} / font {cfg['cv_font_size']}pt / photo {'yes' if cfg['photo'] else 'no'}",
        f"Paper and font size are defaults. Change them any time in {CONFIG} (paper, cv_font_size) or with: init --paper letter --font-size 11")
    custom = [l for l in cfg["languages"] if l != "en"]
    if custom:
        say("", f"Custom language(s): {', '.join(custom)}. English is built in; for these, /cv-personalize translates the CV section titles, the letter wording and the word rules from your own material.")
    missing = [label for label, ok in tools() if not ok]
    if missing:
        say("", "Still to install: " + ", ".join(missing),
            "  uv: https://docs.astral.sh/uv/getting-started/installation/",
            "  LaTeX: tectonic (https://tectonic-typesetting.org/install.html) or TeX Live / MiKTeX with pdflatex, on the PATH")
    say("", f"If you have old CVs, cover letters, transcripts or a photo, drop them in {INBOX} now (optional), then: uv run src/setup.py intake --sort-only",
        "Next: /cv-personalize (or: uv run src/setup.py status)")


def set_values(a):
    pairs = {}
    for item in a.pairs:
        key, sep, value = item.partition("=")
        key = key.strip().strip("_")
        if not sep or not re.fullmatch(r"[A-Z][A-Z0-9_]*", key):
            sys.exit(f"Use KEY=VALUE with KEY in capitals, got '{item}'")
        pairs[key] = value
    if not DATA.exists():
        sys.exit("No data folder yet. Run: uv run src/setup.py init")
    for key, n in fill(pairs).items():
        say(f"{key}: {n} place(s) filled" if n else f"{key}: no placeholder __{key}__ found (already filled, or not in this seed)")


def years(entries):
    """Whole months covered by the dates of the entries."""
    now = datetime.date.today()
    total = 0
    for e in entries:
        d = e.get("dates") or {}
        try:
            y, m = map(int, str(d["start"]).split("-"))
            end = now if str(d.get("end")) == "present" else datetime.date(*map(int, str(d["end"]).split("-")), 1)
        except (KeyError, ValueError, TypeError):
            continue
        total += max((end.year - y) * 12 + end.month - m, 0)
    return total


def compose_en(p, cfg):
    """The sentences of the English letter that state facts about the applicant, built from profile.yaml alone.
    A clause the profile cannot back up is left out. Returns the paragraph list and the facts it used."""
    text = lambda x: ((x or {}).get("en") if isinstance(x, dict) else x) or ""
    exp, edu = p.get("experience") or [], p.get("education") or []
    now = datetime.date.today().strftime("%Y-%m")
    school = edu[0] if edu and text(edu[0].get("role")) and text(edu[0].get("org")) else None
    done = bool(school) and str((school.get("dates") or {}).get("end", "present")) not in ("present",) and str(school["dates"]["end"]) <= now
    job = next((e for e in exp if str((e.get("dates") or {}).get("end")) == "present" and text(e.get("role")) and text(e.get("org"))), None)
    # Harvard: do not overuse "I". The sentences below start with something other than I or my, so the letter stays under the first-person limit.
    clauses = []
    if school:
        clauses.append(f"{'Holding' if done else 'Studying for'} {text(school['role'])} {'from' if done else 'at'} {text(school['org'])}")
    if job:
        clauses.append(f"{'now working' if clauses else 'Working'} as {text(job['role'])} at {text(job['org'])}")
    opening = " and ".join(clauses) + ", I am applying for the {role} position." if clauses else "I am applying for the {role} position."
    have = "professional experience" if exp else "education" if school else ""
    interest = ("This position aligns very well with my " + have + " and my plans for the future" if have else "This position interests me very much") + ". {why_company}"
    months = years(exp)
    skills = f"{'Extensive experience' if months >= 36 else 'Experience'} in " + "{skills} is what I bring to this role{wider}."
    employers = list(dict.fromkeys(text(e.get("org")) for e in exp if text(e.get("org"))))
    breadth = f"Past employers include {', '.join(employers[:-1])} and {employers[-1]}." if len(employers) >= 2 else ""
    what = " and ".join(x for x in ("education" if school else "", "professional background" if exp else "") if x)
    closing = (f"{what.capitalize()} {'have' if ' and ' in what else 'has'} given me a broad set of tools, which I look forward to putting to work in " if what else "I look forward to putting my skills to work in ") + "{field}."
    thanks = "Thank you for your time and consideration. I would welcome the chance to talk about how I can contribute."
    paragraphs = [opening, interest, skills, "Specifically for this role, my experience is in {experience}", *([breadth] if breadth else []), closing, thanks]
    return paragraphs, dict(degree=bool(school), job=bool(job), months=months, employers=len(employers), wider_field=bool(cfg.get("wider_field") or any((preset_for(k) or {}).get("wider_field") for k in (p.get("headline") or {}))))


def letter_cmd(a):
    """Write the English letter sentences that state facts about the applicant from profile.yaml, so no claim is typed by hand or assumed."""
    if not PROFILE.exists() or not SKELETON.exists():
        sys.exit("No data folder yet. Run: uv run src/setup.py init")
    cfg = settings()
    if a.wider_field is not None:
        cfg["wider_field"] = a.wider_field.strip()
        write_config(cfg)
    p = yaml.safe_load(PROFILE.read_text(encoding="utf-8")) or {}
    sk = yaml.safe_load(SKELETON.read_text(encoding="utf-8")) or {}
    if "en" not in sk:
        sys.exit("personal/skeleton.yaml has no en: section")
    paragraphs, used = compose_en(p, cfg)
    sk["en"]["paragraphs"] = paragraphs
    sk["en"]["wider_clause"] = ", backed by a broad understanding of {wider_field}"   # used when the track or config.yaml gives a wider_field; leave {wider} out of a paragraph to drop it
    header = "".join(l + "\n" for l in SKELETON.read_text(encoding="utf-8").splitlines() if l.startswith("#")) + "\n"
    SKELETON.write_text(header + yaml.safe_dump(sk, allow_unicode=True, sort_keys=False, width=1000), encoding="utf-8")
    left = [n for n, ok in (("a degree (education entry with role and org)", used["degree"]), ("a current job (experience entry ending in present)", used["job"]),
                            ("two or more employers", used["employers"] >= 2), ("the wider field: setup.py track NAME --wider-field \"the wider field of ...\" (or setup.py letter --wider-field for all tracks)", used["wider_field"])) if not ok]
    say(f"Wrote the English letter wording from profile.yaml ({len(paragraphs)} paragraphs, about {used['months'] // 12} year(s) of experience).",
        *(["Left out, because the profile does not state them: " + "; ".join(left)] if left else []),
        "Custom languages: their sections are written by /cv-personalize from the same facts.")


def keywords_cmd(a):
    """The keyword lists that decide, per ad, what a CV shows: general keywords, always-show skills and (see `track`) the track lists."""
    cfg = settings()
    p, items = profile_items()
    split = lambda s: [x.strip() for x in s.split(",") if x.strip()]
    if a.suggest:
        found = material_of.suggest()
        if not found:
            sys.exit("Nothing to suggest yet: hand over old CVs, letters or ads first (/cv-personalize), then run this again.")
        say("Terms that recur in your own material (mentions): " + ", ".join(f"{w} ({n})" for w, n in found), "",
            "Pick the ones that name what your field asks for in ads (methods, tools, kinds of work), not your name, employers or filler:",
            "  setup.py keywords --add a,b,c")
        return
    if a.exclude:
        cfg["stop_words"] = sorted({*cfg["stop_words"], *[w.lower() for w in split(a.exclude)]})
        write_config(cfg)
        return say(f"Skipped from now on: {', '.join(split(a.exclude))}. Run setup.py keywords --suggest again.")
    if a.learn is not None:
        ads, found = material_of.learn(a.learn or None)
        if not ads:
            sys.exit("No saved ads yet (personal/applications/*.ad.txt). Build an application first, or give an ad file: setup.py keywords --learn FILE")
        say(f"Terms in {len(ads)} ad(s) that none of your keyword lists, skill items or track keywords matches (mentions): " + (", ".join(f"{w} ({n})" for w, n in found) or "none, the lists cover the ads"), "",
            "Ask the user which of them name what the job asks for, and add those: setup.py keywords --add a,b,c   (or: setup.py track NAME --keywords ... for one kind of job)",
            "Filler words: setup.py keywords --exclude a,b")
        return
    if a.add or a.remove or a.always is not None:
        if not DATA.exists():
            sys.exit("No data folder yet. Run: uv run src/setup.py init")
        kw = cfg["keywords"]
        bad = material_of.untraced(split(a.add or ""))
        if bad:
            sys.exit(f"Not in your material, so not added: {', '.join(bad)}. Keywords come from your own files, notes and ads. See: setup.py keywords --suggest")
        for term in split(a.add or ""):
            if term.lower() not in [k.lower() for k in kw]:
                kw.append(term)
        drop = {t.lower() for t in split(a.remove or "")}
        cfg["keywords"] = [k for k in kw if k.lower() not in drop]
        if a.always is not None:
            always = split(a.always)
            unknown = [i for i in always if items and i not in items]
            if unknown:
                sys.exit(f"always_skills must be skill items of profile.yaml, not {unknown}")
            cfg["always_skills"] = always
        write_config(cfg)
    say(f"General keywords ({len(cfg['keywords'])}, plus the {len(items)} skill item(s) of profile.yaml, which count too): {', '.join(cfg['keywords']) or 'none'}",
        f"Always shown on every CV: {', '.join(cfg['always_skills']) or 'none'}", "",
        "Per track: setup.py track (keywords and always-show skills of each).",
        "Add terms: setup.py keywords --add a,b,c   Remove: --remove a   Always show: --always \"Python,SQL\"")


def rules_cmd(a):
    """Show the writing and layout rules, or change some. A change needs a reason and is logged in STYLE.md."""
    cfg = settings()
    if not a.pairs:
        for key, (default, source, meaning, _) in RULE_TABLE.items():
            now = cfg["rules"][key]
            say(f"{key} = {json.dumps(now, ensure_ascii=False)}" + ("" if now == default else f"   (default {json.dumps(default, ensure_ascii=False)})"), f"    [{source}] {meaning}")
        return
    if not a.reason or len(a.reason.split()) < 3:
        sys.exit("--reason is required: say in a few words which file or fact the new value comes from.")
    if not DATA.exists():
        sys.exit("No data folder yet. Run: uv run src/setup.py init")
    changes = {}
    for item in a.pairs:
        key, sep, raw = item.partition("=")
        if not sep or key not in RULE_TABLE:
            sys.exit(f"Use KEY=VALUE with KEY one of: {', '.join(RULE_TABLE)}")
        value = yaml.safe_load(raw)
        if not RULE_TABLE[key][3](value):
            sys.exit(f"{key}: {value!r} is not allowed. {RULE_TABLE[key][2]}")
        changes[key] = value
    cfg["rules"].update(changes)
    write_config(cfg)
    log = "".join(f"- {datetime.date.today()}: {k} = {json.dumps(v, ensure_ascii=False)}. Reason: {a.reason}\n" for k, v in changes.items())
    text = STYLE.read_text(encoding="utf-8") if STYLE.exists() else "# Your style rules\n"
    if "## Rule changes" not in text:
        text = text.rstrip() + "\n\n## Rule changes\nSet by `setup.py rules` from the applicant's own material. The defaults are in config.yaml.\n\n"
    STYLE.write_text(text.rstrip() + "\n" + log, encoding="utf-8")
    say(*[f"{k} = {json.dumps(v, ensure_ascii=False)} (default {json.dumps(RULES[k], ensure_ascii=False)})" for k, v in changes.items()], "Logged in STYLE.md.")


def profile_items():
    p = (yaml.safe_load(PROFILE.read_text(encoding="utf-8")) if PROFILE.exists() else None) or {}
    return p, {i for s in p.get("skills") or [] for i in s.get("items") or []}


def track_uses(name):
    """Where a track is still used: its headline in profile.yaml and the applications."""
    p, _ = profile_items()
    apps = [f.stem for f in (DATA / "applications").glob("*.yaml") if f.name != "registry.yaml" and (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("track") == name]
    return {"headline": name in (p.get("headline") or {}), "applications": apps}


def track_list():
    for folder, label in ((MY_TRACKS, "yours"), (TRACKS, "starter")):
        for f in sorted(folder.glob("*.yaml")) if folder.exists() else []:
            v = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
            used = track_uses(v.get("track", f.stem)) if label == "yours" else None
            say(f"{f.stem}  [{label}]  key {v.get('track')}, {v.get('max_bullets_per_entry')} bullets per job, {'summary' if v.get('show_summary') else 'no summary'}, sections: {', '.join(v.get('section_order', []))}"
                + f"\n    keywords: {', '.join(v.get('keywords') or []) or 'none'}; always show: {', '.join(v.get('always_skills') or []) or 'none'}"
                + (f"\n    used by: {'its headline, ' if used['headline'] else ''}{len(used['applications'])} application(s)" if used else ""))
    say("", "Add or change: setup.py track NAME [--from STARTER] [--first education|experience] [--bullets N] [--summary|--no-summary]. Keywords and always-show skills: setup.py track NAME --keywords a,b,c --always-skills X,Y. Delete one of yours: setup.py track NAME --delete")


def track_suggest():
    """The kinds of job the applicant's own files point to, each with a ready command."""
    found = material_of.candidate_tracks()
    if not found:
        sys.exit("No kinds of job to suggest yet: hand over old CVs (their headline line says it), or save a job ad, then run this again.")
    p, _ = profile_items()
    first = "" if p.get("experience") else " --first education"
    say("Kinds of job your own files point to. Keep the ones you apply for, ignore the rest:", "")
    for title, where, terms in found:
        slug = ""
        for word in re.sub(r"[^a-z0-9]+", " ", title.lower()).split():
            if len((slug + "-" + word).strip("-")) <= 24:
                slug = (slug + "-" + word).strip("-")
        say(f"- {title}   ({'; '.join(where[:3])})",
            f"    uv run src/setup.py track {slug}{first}" + (f" --keywords \"{','.join(terms)}\"" if terms else ""))
    say("", "Then give each kept track a headline in profile.yaml (headline: <name>:). Tracks you do not apply for are never created.")


def track_cmd(a):
    """List, add, change or delete track presets. A track is one kind of job the applicant applies for; its name is the key in headline: in profile.yaml."""
    if a.suggest:
        return track_suggest()
    if a.rename:
        return track_rename(a.name, a.rename) if a.name else sys.exit("Say which track to rename: setup.py track OLD --rename NEW")
    if not a.name:
        return track_list()
    if not re.fullmatch(r"[a-z0-9-]{2,24}", a.name):
        sys.exit("A track name is 2 to 24 lower case letters, digits or hyphens, for example data-analyst.")
    if not DATA.exists():
        sys.exit("No data folder yet. Run: uv run src/setup.py init")
    mine = MY_TRACKS / f"{a.name}.yaml"
    if a.delete:
        starter = (TRACKS / f"{a.name}.yaml").exists()
        if not mine.exists() and not starter:
            sys.exit(f"There is no track {a.name}.")
        used = track_uses(a.name)
        left = (["its headline in profile.yaml"] if used["headline"] else []) + ([f"applications: {', '.join(used['applications'])}"] if used["applications"] else [])
        if left:
            sys.exit(f"Not deleted: {a.name} is still used by " + "; ".join(left) + ". Remove or move those first, then delete it.")
        (mine if mine.exists() else TRACKS / f"{a.name}.yaml").unlink()
        return say(f"Track {a.name} deleted." + ("" if mine.exists() or not git("rev-parse", "--git-dir").returncode == 0 else f" It was a starter: `git checkout -- tracks/{a.name}.yaml` brings it back."))
    base = (yaml.safe_load(mine.read_text(encoding="utf-8")) if mine.exists() else None) or {}
    if a.start_from:
        source = TRACKS / f"{a.start_from}.yaml"
        if not source.exists():
            sys.exit(f"No starter preset {a.start_from}. Starters: {', '.join(p.stem for p in sorted(TRACKS.glob('*.yaml')))}")
        starter = yaml.safe_load(source.read_text(encoding="utf-8"))
        base = {**base, "section_order": starter["section_order"], "max_bullets_per_entry": starter["max_bullets_per_entry"], "show_summary": starter.get("show_summary", True)}
    if a.first:
        base["section_order"] = ["summary", "education", "experience", "projects", "skills"] if a.first == "education" else ["summary", "experience", "projects", "education", "skills"]
    if a.bullets:
        base["max_bullets_per_entry"] = a.bullets
    if a.summary is not None:
        base["show_summary"] = a.summary
    if a.keywords is not None:
        base["keywords"] = [k.strip() for k in a.keywords.split(",") if k.strip()]
        bad = material_of.untraced(base["keywords"])
        if bad:
            sys.exit(f"Not in your material, so not saved: {', '.join(bad)}. Use terms from your files, notes and the ads of this kind of job (setup.py keywords --suggest).")
    if a.wider_field is not None:
        base["wider_field"] = a.wider_field.strip()
    if a.always_skills is not None:
        base["always_skills"] = [k.strip() for k in a.always_skills.split(",") if k.strip()]
        _, known = profile_items()
        unknown = [i for i in base["always_skills"] if known and i not in known]
        if unknown:
            sys.exit(f"always_skills must be skill items of profile.yaml, not {unknown}")
    changed = mine.exists()
    base.setdefault("section_order", ["summary", "experience", "projects", "education", "skills"])
    base.setdefault("max_bullets_per_entry", 5)
    base.setdefault("show_summary", True)
    MY_TRACKS.mkdir(parents=True, exist_ok=True)
    if changed:   # only the values you passed change: other fields, hand edits and comments stay
        text = mine.read_text(encoding="utf-8")
        given = {"section_order": (a.first or a.start_from) and "[" + ", ".join(base["section_order"]) + "]",
                 "max_bullets_per_entry": (a.bullets or a.start_from) and str(base["max_bullets_per_entry"]),
                 "show_summary": (a.summary is not None or a.start_from) and str(base["show_summary"]).lower(),
                 "keywords": a.keywords is not None and json.dumps(base.get("keywords") or [], ensure_ascii=False),
                 "always_skills": a.always_skills is not None and json.dumps(base.get("always_skills") or [], ensure_ascii=False),
                 "wider_field": a.wider_field is not None and json.dumps(base.get("wider_field") or "", ensure_ascii=False)}
        for key, value in given.items():
            if value:
                text = set_line(text, key, value)
        mine.write_text(text, encoding="utf-8")
    else:
        mine.write_text(f"""# Track preset: {a.name}. Made by setup.py track. Edit freely: `setup.py track {a.name}` changes only the values you pass.
track: {a.name}
headline: {a.name}          # key into profile.yaml headline
max_bullets_per_entry: {base['max_bullets_per_entry']}   # at most N bullets for one job or project; the ad and the page decide how many each gets
keywords: {json.dumps(base.get('keywords') or [], ensure_ascii=False)}   # terms that signal this kind of job in an ad (they count double). A term matches words that start with it
always_skills: {json.dumps(base.get('always_skills') or [], ensure_ascii=False)}   # skills shown on every CV of this track
wider_field: {json.dumps(base.get('wider_field') or '', ensure_ascii=False)}   # the letter's "a broad understanding of ..." for this kind of job; empty uses config.yaml wider_field
show_summary: {str(base['show_summary']).lower()}
show_photo: false
show_extras: false
section_order: [{', '.join(base['section_order'])}]   # Harvard: headings in order of importance
""", encoding="utf-8")
    say(f"Track {a.name} {'changed' if changed else 'saved'} in personal/tracks/{a.name}.yaml.",
        *([] if changed else [f"Now add a headline for it in profile.yaml (headline: {a.name}:) and list its keywords: setup.py track {a.name} --keywords a,b,c"]))


def set_line(text, key, value):
    """Set `key: value` in a yaml text, keeping the line's comment and everything else. Adds the line when the key is missing."""
    pattern = re.compile(rf"^({re.escape(key)}:[ \t]*)([^#\n]*?)([ \t]*#.*)?$", re.M)
    if pattern.search(text):
        return pattern.sub(lambda m: f"{m.group(1)}{value}{m.group(3) or ''}", text, count=1)
    return text.rstrip("\n") + f"\n{key}: {value}\n"


def track_rename(old, new):
    """Rename one of your tracks everywhere it is used: the preset file, its headline in profile.yaml, and your applications."""
    if not re.fullmatch(r"[a-z0-9-]{2,24}", new):
        sys.exit("A track name is 2 to 24 lower case letters, digits or hyphens, for example data-analyst.")
    src, dst = MY_TRACKS / f"{old}.yaml", MY_TRACKS / f"{new}.yaml"
    if not src.exists():
        sys.exit(f"{old} is not one of your tracks" + (f" (a starter: make your own with: setup.py track {new} --from {old})." if (TRACKS / f"{old}.yaml").exists() else "."))
    if dst.exists() or (TRACKS / f"{new}.yaml").exists() or new in track_keys():
        sys.exit(f"A track called {new} already exists.")
    text = src.read_text(encoding="utf-8")
    text = set_line(set_line(text, "track", new), "headline", new)
    src.unlink()
    dst.write_text(text, encoding="utf-8")
    done = [f"personal/tracks/{new}.yaml"]
    if PROFILE.exists():   # the key under headline:
        lines, inside, hit = PROFILE.read_text(encoding="utf-8").split("\n"), False, False
        for i, line in enumerate(lines):
            if re.match(r"^headline:", line):
                inside = True
            elif inside and re.match(r"^\S", line):
                inside = False
            elif inside and re.match(rf"^(\s+){re.escape(old)}:(\s*(#.*)?)$", line):
                lines[i] = re.sub(rf"^(\s+){re.escape(old)}:", rf"\g<1>{new}:", line)
                hit = True
        if hit:
            PROFILE.write_text("\n".join(lines), encoding="utf-8")
            done.append("its headline in profile.yaml")
    apps = [f for f in (DATA / "applications").glob("*.yaml") if f.name != "registry.yaml" and (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("track") == old] if (DATA / "applications").exists() else []
    for f in apps:
        f.write_text(set_line(f.read_text(encoding="utf-8"), "track", new), encoding="utf-8")
    if apps:
        done.append(f"{len(apps)} application file(s)")
    say(f"Track {old} renamed to {new}: " + ", ".join(done) + ".")


def reset(a):
    if DATA in (ROOT, Path.home(), Path("/")) or not DATA.exists():
        sys.exit(f"Nothing to reset, or not safe to delete: {DATA}")
    files = [f for f in DATA.rglob("*") if f.is_file()]
    top = sorted(p.name for p in DATA.iterdir())
    say("This deletes the whole data folder (your letter wording included) and sets it up again, empty:", f"  {DATA}",
        f"  {len(files)} file(s) in: {', '.join(top)}", "")
    backup = DATA.parent / f"{DATA.name}.backup-{datetime.datetime.now():%Y%m%d-%H%M%S}"
    say("A backup is made first: " + (str(backup) if not a.no_backup else "NO BACKUP (--no-backup)"), "")
    if not a.yes:
        if not sys.stdin.isatty():
            sys.exit("Not confirmed. Run this in your own terminal and type RESET when asked, or pass --yes.")
        if input("Type RESET to go ahead: ").strip() != "RESET":
            sys.exit("Cancelled. Nothing was changed.")
    if not a.no_backup:
        shutil.copytree(DATA, backup)
        say(f"Backup: {backup}")
    shutil.rmtree(DATA)
    if git("rev-parse", "--git-dir").returncode == 0:   # a starter track you deleted comes back
        git("checkout", "HEAD", "--", "tracks")
    else:
        say("This folder is not a git repository, so deleted starter tracks are not restored.")
    init(argparse.Namespace(name=None, languages=None, paper=None, font_size=None, photo=None))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--name")
    i.add_argument("--languages", help="comma separated language codes, default en. Any other code (sv, fi, de, ...) is a custom language, e.g. en,sv")
    i.add_argument("--paper", choices=["a4", "letter"])
    i.add_argument("--font-size", dest="font_size", type=int, choices=[10, 11, 12])
    i.add_argument("--photo", dest="photo", action="store_true", default=None)
    i.add_argument("--no-photo", dest="photo", action="store_false")
    sub.add_parser("status")
    ik = sub.add_parser("intake", help="sort the files in inbox/ and extract their text")
    ik.add_argument("paths", nargs="*", help="files or folders on your computer to copy into inbox/ first (the originals stay where they are)")
    ik.add_argument("--pick", action="store_true", help="open a file dialog to choose the files")
    ik.add_argument("--sort-only", action="store_true", help="used by /cv-init: sort and read, but do not start the personalization")
    v = sub.add_parser("voice", help="measure the applicant's writing from their old letters")
    v.add_argument("--none", action="store_true", help="continue without a letter")
    n = sub.add_parser("note", help="keep information the applicant gave in chat, word for word")
    n.add_argument("text")
    ln = sub.add_parser("linkedin", help="read your own LinkedIn data export (a .zip or folder on your computer) into inbox/. Never opens linkedin.com")
    ln.add_argument("path")
    sub.add_parser("gaps", help="one report of what is missing (never asks, never blocks)")
    sub.add_parser("questions", help="only for /cv-personalize --refine: the next open questions, in a fixed order")
    an = sub.add_parser("answer", help="record an answer word for word")
    an.add_argument("id")
    an.add_argument("text", nargs="?", default="")
    an.add_argument("--skip", action="store_true")
    sub.add_parser("check", help="the hard rules for the profile, notes, letter wording and style")
    sub.add_parser("finish", help="passes when check passes (open placeholders are reported, not blocking)")
    lt = sub.add_parser("letter", help="write the letter sentences that state facts about the applicant from profile.yaml")
    lt.add_argument("--wider-field", dest="wider_field", help="how your field reads after 'a broad understanding of', e.g. 'the wider field of nursing'")
    kw = sub.add_parser("keywords", help="the keyword lists that decide, per ad, what a CV shows")
    kw.add_argument("--suggest", action="store_true", help="list the terms that recur in your own material")
    kw.add_argument("--learn", nargs="*", metavar="AD_FILE", help="list the terms of your saved ads (or the given ad files) that no keyword list matches")
    kw.add_argument("--exclude", help="comma separated filler words the suggestions skip from now on")
    kw.add_argument("--add", help="comma separated general keywords to add (each must appear in your material)")
    kw.add_argument("--remove", help="comma separated general keywords to remove")
    kw.add_argument("--always", help="comma separated skill items shown on every CV (replaces the list)")
    ru = sub.add_parser("rules", help="show the writing and layout rules, or change some with a reason")
    ru.add_argument("pairs", nargs="*", metavar="KEY=VALUE")
    ru.add_argument("--reason", default="")
    tr = sub.add_parser("track", help="list tracks, or add, change or delete one (a track is one kind of job you apply for)")
    tr.add_argument("name", nargs="?", help="omit to list the tracks")
    tr.add_argument("--first", choices=["experience", "education"], help="which section comes first (Harvard: most important first)")
    tr.add_argument("--bullets", type=int, choices=range(3, 9), help="most bullets per job or project")
    tr.add_argument("--summary", dest="summary", action="store_true", default=None)
    tr.add_argument("--no-summary", dest="summary", action="store_false")
    tr.add_argument("--keywords", help="comma separated terms that signal this kind of job in an ad (replaces the list)")
    tr.add_argument("--wider-field", dest="wider_field", help="how this kind of job's field reads after 'a broad understanding of' in the letter, e.g. 'the wider field of data engineering'")
    tr.add_argument("--always-skills", dest="always_skills", help="comma separated skill items shown on every CV of this track (replaces the list)")
    tr.add_argument("--rename", metavar="NEW", help="rename one of your tracks everywhere it is used (preset, headline in profile.yaml, applications)")
    tr.add_argument("--suggest", action="store_true", help="list the kinds of job your own files point to, each with a ready command")
    tr.add_argument("--delete", action="store_true", help="delete one of your tracks (yours or a starter; refused while it is still used)")
    tr.add_argument("--from", dest="start_from", metavar="STARTER", help="copy the layout of a starter preset in tracks/ (data-science, data-engineering, consulting, statistics, finance)")
    s = sub.add_parser("set")
    s.add_argument("pairs", nargs="+", metavar="KEY=VALUE")
    r = sub.add_parser("reset")
    r.add_argument("--yes", action="store_true", help="skip the question (the agent may not use this)")
    r.add_argument("--no-backup", action="store_true")
    a = ap.parse_args()
    import intake as I

    def check(_):
        errors = I.check()
        say(*(["Check passed."] if not errors else [f"{len(errors)} problem(s):", *[f"  - {e}" for e in errors[:40]]]))
        return 1 if errors else 0
    sys.exit({"init": init, "status": lambda _: status(), "set": set_values, "reset": reset, "intake": lambda x: I.intake(x.sort_only, x.paths, x.pick),
              "voice": lambda x: I.voice(x.none), "note": lambda x: I.note(x.text), "gaps": lambda _: I.gaps(), "linkedin": lambda x: I.linkedin(x.path), "questions": lambda _: I.questions(), "answer": lambda x: I.answer(x.id, x.text, x.skip),
              "keywords": keywords_cmd, "letter": letter_cmd, "rules": rules_cmd, "track": track_cmd, "check": check, "finish": lambda _: I.finish()}[a.cmd](a) or 0)


if __name__ == "__main__":
    main()
