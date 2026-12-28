"""The applicant's settings (personal/config.yaml), the name used in file names, and the placeholder check.

Placeholders look like __NAME__ (two underscores, capitals, two underscores). The starting files in src/seeds/ (copied to personal/ by init) and the
neutral letter (letters/skeleton.yaml, copied to personal/skeleton.yaml by init) use them for every value that belongs to one person.
`src/setup.py set NAME=value` fills them, `src/setup.py status` lists what is still open, and
apply.py refuses to build while a placeholder remains in the profile or the letter wording.
"""
import copy, re
import unicodedata
import yaml

from paths import CONFIG, NOTES, PROFILE, SKELETON, STYLE

PLACEHOLDER = re.compile(r"__[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*__")
LANG_CODE = re.compile(r"[a-z]{2,3}")      # a language code such as en, sv, fi, de
SECTIONS = ("summary", "experience", "education", "projects", "skills", "langs", "extras")
EN_TITLES = dict(summary="Profile", experience="Experience", education="Education", projects="Projects",
                 skills="Skills", langs="Languages", extras="Additional")
EN_RULES = {"first_person": ["I", "my"], "and_word": "and"}

BANNED_WORDS = ["unparalleled", "i read the job listing", "gpa", "todo", "[", "]", ";",
                "learn the field", "quick learner", "eager to learn", "personal development",
                "talent-dense", "fast-paced", "cutting-edge", "world-class", "passionate", "innovative", "synergy", "leverage"]
# key: (default, where the default comes from, what it means, validator)
_num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
_margin = lambda v: (_num(v) and 1.0 <= v <= 4.0) or (isinstance(v, list) and len(v) == 2 and all(_num(x) and 1.0 <= x <= 4.0 for x in v))
_pair = lambda v: isinstance(v, list) and len(v) == 2 and all(isinstance(x, int) and x > 0 for x in v) and v[0] < v[1]
RULE_TABLE = {
    "bullet_words": (30, "tool default", "most words in one CV bullet. Harvard: a phrase, not a full sentence. There is no minimum. An old [min, max] pair still works and only its max is used", lambda v: (isinstance(v, int) and not isinstance(v, bool) and 5 <= v <= 60) or _pair(v)),
    "cv_first_person": (False, "Harvard", "true allows I, we, my in CV bullets. Harvard: no personal pronouns on a CV", lambda v: isinstance(v, bool)),
    "cv_font_range": ([10, 12], "tool default", "allowed CV and letter font sizes, [smallest, largest] points", _pair),
    "cv_margin_cm": ([1.5, 1.0], "tool default", "CV margins in cm: one number for all round, or [left and right, top and bottom]. The default keeps a CV on one page", _margin),
    "letter_margin_cm": (2.5, "tool default", "letter margin all round, in cm", lambda v: _num(v) and 1.0 <= v <= 4.0),
    "letter_max_words": (400, "tool default", "most words in a letter. Harvard: no more than one page, and the build checks that too", lambda v: isinstance(v, int) and 150 <= v <= 600),
    "letter_first_person_share": (0.34, "tool default", "largest share of letter sentences that may start with I or my. Harvard: do not overuse I", lambda v: _num(v) and 0.1 <= v <= 0.8),
    "ad_quote_words": (4, "tool default", "this many words in a row copied from the ad count as quoting it back", lambda v: isinstance(v, int) and 3 <= v <= 10),
    "banned_words": (BANNED_WORDS, "tool default", "words and phrases no letter slot may contain. Harvard: no flowery language or slang", lambda v: isinstance(v, list) and all(isinstance(x, str) and x for x in v)),
}
RULES = {k: v[0] for k, v in RULE_TABLE.items()}

DEFAULTS = {
    "rules": RULES,
    "languages": ["en"],       # letter and CV languages. English is built in; any other language code is a custom language
    "section_titles": {},      # CV section titles per custom language (English is built in)
    "language_rules": {},      # per custom language: first_person (words for I and my) and and_word, used by the letter checks
    "paper": "a4",             # a4 or letter
    "cv_font_size": 10,        # 10 to 12 points
    "letter_font_size": 11,    # the letter's font size in points (10 to 12); empty means the same as cv_font_size
    "photo": False,            # a photo on every CV (personal/documents/photo/headshot.jpg)
    "always_skills": [],       # skills listed on every CV, exactly as in profile.yaml
    "wider_field": "",         # how the applicant's field reads after "a broad understanding of" in the letter; empty leaves the clause out
    "ai_skills": [],           # skills that count as AI items (at most 2 per CV unless the role is an AI role)
    "min_per_rubric": 3,       # every skills line shows at least this many items
    "employers": [],           # names that may appear in only one experience paragraph of a letter
    "lead": {                  # optional rules for the experience that leads the letter. Leave empty for none
        "entry": "",           # id of the profile.yaml entry that leads (usually the current job)
        "employer": "",        # must appear in the first experience paragraph
        "keywords": [],        # the first paragraph mentions at least one of these
        "bullets": [],         # [min, max] number of cv_bullets to pick for that entry
        "role_focus": [],      # [{role_contains: "...", first_sentence_keywords: [...], first_bullet: "<bullet id>"}]
    },
}


def settings():
    """config.yaml on top of the defaults. A missing file means the defaults."""
    given = (yaml.safe_load(CONFIG.read_text(encoding="utf-8")) if CONFIG.exists() else None) or {}
    merged = {**copy.deepcopy(DEFAULTS), **given}
    merged["lead"] = {**DEFAULTS["lead"], **(given.get("lead") or {})}
    merged["rules"] = {**copy.deepcopy(RULES), **(given.get("rules") or {})}
    merged["section_titles"] = {"en": dict(EN_TITLES), **(given.get("section_titles") or {})}
    merged["language_rules"] = {"en": dict(EN_RULES), **(given.get("language_rules") or {})}
    return merged


def lang_suffix():
    """Matches the _<language> ending of a file name stem."""
    return re.compile("_(" + "|".join(re.escape(l) for l in settings()["languages"]) + ")$")


def applicant_name():
    return str(yaml.safe_load(PROFILE.read_text(encoding="utf-8"))["personal"]["name"]).strip()


def file_prefix():
    """The name in output file names: 'Jane Doe' becomes Jane_Doe (plain ASCII, no spaces)."""
    plain = unicodedata.normalize("NFKD", applicant_name()).encode("ascii", "ignore").decode()
    return "_".join(re.findall(r"[A-Za-z0-9]+", plain)) or "Applicant"


def unresolved(*paths):
    """[(path, line number, placeholder)] for every placeholder still in the given files.
    Comments are skipped, and so is a language section of the letter wording that config.yaml does not use."""
    found, languages = [], settings()["languages"]
    for path in paths:
        if not path.exists():
            continue
        skipping = False
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            top = re.match(r"([a-z]+):", line)
            if path == SKELETON and top:
                skipping = bool(LANG_CODE.fullmatch(top.group(1))) and top.group(1) not in languages
            if not skipping and not line.lstrip().startswith("#"):
                found += [(path, n, m) for m in PLACEHOLDER.findall(line)]
    return found


def completeness():
    """What the profile still lacks for a build, as a list of sentences."""
    if not PROFILE.exists():
        return ["profile.yaml does not exist"]
    p, cfg, gaps = yaml.safe_load(PROFILE.read_text(encoding="utf-8")) or {}, settings(), []
    if not (p.get("personal") or {}).get("name"):
        gaps.append(f"Your name is empty in profile.yaml (personal: name), so the CV and letter have no name on them. Add it there, or run /cv-personalize.")
    if not any(p.get(k) for k in ("experience", "education", "projects")):
        gaps.append(f"profile.yaml has no experience, education or projects, so the CV body is empty. Hand your old CVs to /cv-personalize, or add entries in profile.yaml.")
    if not p.get("skills"):
        gaps.append(f"profile.yaml has no skills, so the CV has no skills section. Add skill lines in profile.yaml, or run /cv-personalize.")
    if not p.get("headline"):
        gaps.append(f"profile.yaml has no headline for any track. The headline is the line under your name, one for each kind of job you apply for. Add them under headline: in profile.yaml, or run /cv-personalize.")
    for lang in cfg["languages"]:
        for key in ("summary", "languages"):
            if not (p.get(key) or {}).get(lang):
                gaps.append(f"profile.yaml {key} has no {lang} text, so that part of the {lang} CV is blank. Write it in profile.yaml, or run /cv-personalize.")
    return gaps


def depth():
    """[(ok, sentence)]: how thorough the personalization is. Targets are in docs/PERSONALIZE_GUIDE.md. Never blocks a build."""
    if not PROFILE.exists():
        return []
    p, cfg, out = yaml.safe_load(PROFILE.read_text(encoding="utf-8")) or {}, settings(), []
    entries = [e for key in ("experience", "education", "projects") for e in p.get(key) or []]
    bullets = [b for e in entries for b in e.get("bullets") or [] if not b.get("hold")]
    main = (p.get("experience") or entries or [{}])[0]
    n_main = len([b for b in main.get("bullets") or [] if not b.get("hold")])
    out.append((n_main >= 5, f"Your main job has {n_main} bullet(s), enough for the CV to choose the best ones for each ad." if n_main >= 5 else f"Your main job has only {n_main} bullet(s). A CV shows the best 4 to 6 for each ad, so it needs about 5 or more to choose from. Add bullets for what you did there in profile.yaml, or tell /cv-personalize about the work."))
    if bullets:
        with_number = sum(bool(re.search(r"\d", b.get(cfg["languages"][0], ""))) for b in bullets)
        out.append((with_number >= len(bullets) / 4, f"{with_number} of your {len(bullets)} bullets say how big or how much." if with_number >= len(bullets) / 4 else f"Only {with_number} of your {len(bullets)} bullets say how big or how much (a number, a percentage, a count, a size). A bullet with a scale reads stronger, for example the number of users, the amount of data or the time saved. Add one where you have a true figure. Never add an estimate you cannot back up."))
    from paths import preset_for
    unranked = [k for k in (p.get("headline") or {}) if not any(k_t in (b.get("rank") or {}) or k_t in (b.get("tracks") or []) for key in ("experience", "education", "projects") for e in p.get(key) or [] for b in e.get("bullets") or [] for k_t in [(preset_for(k) or {}).get("track", k)])]
    out.append((not unranked, "Every track in use has bullets ranked for it." if not unranked else f"No bullet is ranked for the track(s) {', '.join(unranked)}, so those CVs fall back on the order in profile.yaml. Give the bullets a rank for each track in profile.yaml, for example rank: {{{unranked[0]}: 1}}, best first."))
    notes = NOTES.read_text(encoding="utf-8") if NOTES.exists() else ""
    items = len(re.findall(r"^### \d+\. ", notes, re.M))
    out.append((items >= 3, f"CAREER_NOTES.md describes {items} pieces of work." if items >= 3 else f"CAREER_NOTES.md describes only {items} piece(s) of work in numbered sections (### 1. ...). The agent builds bullets and letters from them. Describe each main piece of work in its own numbered section, with what you did and what is still unknown."))
    style = STYLE.read_text(encoding="utf-8") if STYLE.exists() else ""
    rules = len(re.findall(r"^\s*- No:", style, re.M))
    out.append((rules >= 6, f"STYLE.md has {rules} rules with a No and Yes example." if rules >= 6 else f"STYLE.md has only {rules} rule(s) with a No and Yes example. The agent follows these examples when it writes. Add one each time you correct a document."))
    left = unresolved(SKELETON)
    from paths import DEFAULT_SKELETON
    paras = lambda f: (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("en", {}).get("paragraphs")
    same = SKELETON.exists() and DEFAULT_SKELETON.exists() and paras(SKELETON) == paras(DEFAULT_SKELETON)
    out.append((not same, "The English letter sentences are written from your profile." if not same else "The English letter wording is still the neutral default, so it says nothing about you. Run `uv run src/setup.py letter` to write the sentences about you from your profile."))
    out.append((not left, "The letter wording has no open placeholders." if not left else f"The letter wording still has {len(left)} open placeholder(s) (text like __NAME__). Fill them with `uv run src/setup.py set NAME=value`."))
    out.append((bool(cfg["always_skills"]), "Skills are set to show on every CV." if cfg["always_skills"] else "No skills are set to show on every CV (always_skills in config.yaml). Pick the few that suit almost every ad: `uv run src/setup.py always \"X,Y\"`."))
    return out


def readiness():
    """Warnings about an unfinished setup, as sentences. [] when everything is done. Never blocks anything:
    an application can be built at any stage, and the warnings say what it may be missing."""
    from intake import check   # imported here: intake imports this module
    warnings = []
    open_ = unresolved(PROFILE, SKELETON)
    if open_:
        names = sorted({m.strip("_") for _, _, m in open_})
        warnings.append(f"{len(open_)} placeholder(s) are still open ({', '.join(names)}). Text such as __{names[0]}__ will show in the documents until you fill it: `uv run src/setup.py set {names[0]}=your value`, or run /cv-personalize.")
    warnings += [f"{g}" for g in completeness()]
    problems = check()
    shown = 8
    warnings += [f"{p}" for p in problems[:shown]]
    if len(problems) > shown:
        warnings.append(f"and {len(problems) - shown} more problem(s) like these: `uv run src/setup.py check` lists all of them")
    warnings += [f"{text}" for ok, text in depth() if not ok]
    return warnings


def warning_block(warnings):
    return "\n".join(["", "WARNING: the setup has problems, so this application may have gaps or placeholder text:",
                      *[f"  - {w}" for w in warnings],
                      "Building goes on. To fix these, edit personal/profile.yaml or personal/config.yaml, or run /cv-personalize and it will ask or fix them. `uv run src/setup.py status` lists everything.", ""])
