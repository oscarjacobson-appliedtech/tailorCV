"""Where things live. The tool (src/, layouts/, tracks/, letters/) is public; everything personal lives in the data folder.

The data folder is `personal/` in the repository root, or the folder named by the environment variable CV_DATA_DIR.
It holds the applicant's profile, career notes, settings, applications, record, documents, archive and output.
`/cv-init` (`src/setup.py init`) sets it up in place: the blank profile.yaml, CAREER_NOTES.md and STYLE.md ship in the repo
The folders of personal/ are committed (empty, with .gitkeep files) and everything inside them is git-ignored.
"""
import os
from pathlib import Path

SRC = Path(__file__).resolve().parent        # src/: the code
ROOT = SRC.parent
LAYOUTS = ROOT / "layouts"                   # the LaTeX layouts of the CV and the letter
TRACKS = ROOT / "tracks"                     # starter track presets; the applicant's own are in personal/tracks/
DATA = Path(os.environ.get("CV_DATA_DIR") or ROOT / "personal").resolve()

CONFIG = DATA / "config.yaml"                # settings: languages, paper size, always-listed skills, lead rules
PROFILE = DATA / "profile.yaml"              # every fact on the CV
NOTES = DATA / "CAREER_NOTES.md"             # fuller list of work to draw on
STYLE = DATA / "STYLE.md"                    # the applicant's own style rules (docs/STYLE.md holds the general ones)
SEEDS = SRC / "seeds"   # the blank starting files of personal/: init copies each one that is missing, nothing here is ever edited
DEFAULT_SKELETON = ROOT / "letters" / "skeleton.yaml"   # the neutral wording that ships with the tool: never edited, only copied by init
SKELETON = DATA / "skeleton.yaml"   # the applicant's own copy, made by init: the fixed letter wording with named slots
APPLICATIONS = DATA / "applications"         # <name>.yaml, .ad.txt, .notes.md, registry.yaml, versions/
VARIANTS = DATA / "variants"                 # the CV preset of each application (the track presets are in tracks/)
LETTERS = DATA / "letters"                   # the letter of each application
OUTPUT = DATA / "output"
ARCHIVE = DATA / "archive"
INBOX = DATA / "inbox"                       # unsorted files and notes the applicant hands over
PHOTO = DATA / "documents" / "photo" / "headshot.jpg"
MY_TRACKS = DATA / "tracks"                  # the applicant's track presets, made by setup.py track (one per kind of job)


def track_path(name):
    """personal/tracks/<name>.yaml, else the default in tracks/."""
    mine = MY_TRACKS / f"{name}.yaml"
    return mine if mine.exists() else TRACKS / f"{name}.yaml"


def preset_for(key):
    """The track preset (a dict) whose file name or track: value is key. The applicant's own come first."""
    import yaml
    for folder in (MY_TRACKS, TRACKS):
        for f in sorted(folder.glob("*.yaml")) if folder.exists() else []:
            v = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
            if key in (f.stem, v.get("track")):
                return v
    return None


def track_keys():
    """Every key a profile may use in headline: : the preset names and the track: value inside each preset."""
    keys = set(track_names())
    for folder in (TRACKS, MY_TRACKS):
        for f in folder.glob("*.yaml") if folder.exists() else []:
            try:
                keys.add(str((__import__("yaml").safe_load(f.read_text(encoding="utf-8")) or {}).get("track", "")))
            except Exception:
                pass
    return keys - {""}


def track_names():
    return sorted({p.stem for folder in (TRACKS, MY_TRACKS) if folder.exists() for p in folder.glob("*.yaml") if "_" not in p.stem})
