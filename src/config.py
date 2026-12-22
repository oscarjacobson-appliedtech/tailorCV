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
    "bullet_words": ([8, 30], "tool default", "words in one CV bullet, [min, max]. Harvard: a phrase, not a full sentence", _pair),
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
    "stop_words": [],          # words the keyword suggestions skip (filler in your language): setup.py keywords --exclude a,b
    "wider_field": "",         # how the applicant's field reads after "a broad understanding of" in the letter; empty leaves the clause out
    "keywords": [],            # general keywords: terms the ads in the applicant's field use, on top of every skill item in profile.yaml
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
        gaps.append("personal.name is empty")
    if not any(p.get(k) for k in ("experience", "education", "projects")):
        gaps.append("no experience, education or projects yet")
    if not p.get("skills"):
        gaps.append("no skills yet")
    if not p.get("headline"):
        gaps.append("no headline yet (one per track you will use)")
    for lang in cfg["languages"]:
        for key in ("summary", "languages"):
            if not (p.get(key) or {}).get(lang):
                gaps.append(f"{key}.{lang} is empty")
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
    out.append((n_main >= 5, f"main job has {n_main} bullet(s) (target: 5 or more)"))
    if bullets:
        with_number = sum(bool(re.search(r"\d", b.get(cfg["languages"][0], ""))) for b in bullets)
        out.append((with_number >= len(bullets) / 4, f"{with_number} of {len(bullets)} bullets give a number or scale (target: a quarter or more)"))
    out.append((len(cfg["keywords"]) >= 5, f"{len(cfg['keywords'])} general keyword(s) in config.yaml (target: 5 or more, on top of the skill items)"))
    from paths import preset_for
    short = [k for k in (p.get("headline") or {}) if len((preset_for(k) or {}).get("keywords") or []) < 3]
    out.append((not short, "every track in use has 3 or more keywords" if not short else f"track(s) with fewer than 3 keywords: {', '.join(short)}"))
    notes = NOTES.read_text(encoding="utf-8") if NOTES.exists() else ""
    items = len(re.findall(r"^### \d+\. ", notes, re.M))
    out.append((items >= 3, f"CAREER_NOTES.md has {items} numbered work item(s) (target: one per main piece of work, at least 3)"))
    style = STYLE.read_text(encoding="utf-8") if STYLE.exists() else ""
    rules = len(re.findall(r"^\s*- No:", style, re.M))
    out.append((rules >= 6, f"STYLE.md has {rules} rule(s) with a No and Yes example (target: 6 or more)"))
    left = unresolved(SKELETON)
    from paths import DEFAULT_SKELETON
    paras = lambda f: (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("en", {}).get("paragraphs")
    same = SKELETON.exists() and DEFAULT_SKELETON.exists() and paras(SKELETON) == paras(DEFAULT_SKELETON)
    out.append((not same, "the English letter sentences are written from the profile" if not same else "the English letter wording is still the neutral default: run setup.py letter"))
    out.append((not left, "the letter wording has no open placeholders" if not left else f"the letter wording still has {len(left)} open placeholder(s)"))
    out.append((bool(cfg["always_skills"]), "always_skills is set" if cfg["always_skills"] else "always_skills is empty (skills listed on every CV)"))
    return out


def readiness():
    """Warnings about an unfinished setup, as sentences. [] when everything is done. Never blocks anything:
    an application can be built at any stage, and the warnings say what it may be missing."""
    from intake import check   # imported here: intake imports this module
    warnings = []
    open_ = unresolved(PROFILE, SKELETON)
    if open_:
        names = sorted({m.strip("_") for _, _, m in open_})
        warnings.append(f"{len(open_)} placeholder(s) are still open ({', '.join(names)}): text such as __{names[0]}__ can appear in the documents")
    warnings += [f"the profile is not complete: {g}" for g in completeness()]
    problems = check()
    if problems:
        warnings.append(f"{len(problems)} personalization check(s) fail, for example: {problems[0]}")
    thin = [text for ok, text in depth() if not ok]
    if thin:
        warnings.append(f"{len(thin)} depth target(s) not met, for example: {thin[0]}")
    return warnings


def warning_block(warnings):
    return "\n".join(["", "WARNING: the setup is not finished, so this application may have gaps or placeholder text:",
                      *[f"  - {w}" for w in warnings],
                      "Building goes on. Finish with /cv-init and /cv-personalize (docs/GETTING_STARTED.md); `uv run src/setup.py status` lists everything.", ""])
