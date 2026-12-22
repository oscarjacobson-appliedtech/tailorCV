# Folder structure

Where everything lives, who writes it, and whether git tracks it. The first steps are in [GETTING_STARTED.md](GETTING_STARTED.md), the rules in [AGENT_GUIDE.md](AGENT_GUIDE.md) and the commands in [USAGE.md](USAGE.md).

The repo has two halves:

- **The tool** (`src/`, `layouts/`, `tracks/`, `letters/`, `docs/`, `tests/`, `.claude/` and the files in the root): the same for everyone. It contains nothing about any person and is never edited when you personalize.
- **`personal/`**: everything about one applicant. It ships as empty folders (a `.gitkeep` in each). Everything else inside it is **git-ignored**, so no personal detail is ever committed. `/cv-init` creates the five starting files (`profile.yaml`, `CAREER_NOTES.md`, `STYLE.md`, `voice.yaml`, `config.yaml`) from `src/seeds/`.

Marks: **edit** means you or the agent change it by hand. **code** means only the tool writes it, never edit it by hand. **generated** means it is rebuilt from other files. **never edit** means originals.

```
<repo>/
├── README.md                 overview and first steps                             edit
├── CHANGELOG.md              what changed in the tool, newest first               edit
├── TODO.md                   what is left to do on the tool                       edit
├── CLAUDE.md                 instructions Claude Code reads when it works for an applicant   edit
├── CONTRIBUTING.md           how to change the tool itself                        edit
├── pyproject.toml            Python packages, pinned                              edit
├── uv.lock                   exact versions, made by `uv sync`                    code
├── .python-version           Python version for uv                                edit
├── .gitignore                ignores the contents of personal/, PDFs, images      edit
├── .venv/                    the Python environment, made by `uv sync`            generated
│
├── docs/
│   ├── GETTING_STARTED.md    what to do first: init, personalize, first application
│   ├── USAGE.md              commands and file formats
│   ├── AGENT_GUIDE.md        workflow, quality checks and hard rules for the agent
│   ├── PERSONALIZE_GUIDE.md  what a good profile, notes, letter wording, keywords and tracks look like
│   ├── STYLE.md              how the text must sound (general rules, and where each default comes from)
│   └── FOLDER_STRUCTURE.md   this file
│
├── .claude/                  Claude Code configuration (must stay in the repo root)
│   ├── settings.json         registers the hooks
│   ├── hooks/guard.py        hooks that enforce the required steps
│   └── skills/<name>/SKILL.md  the chat commands: cv-init, cv-personalize, cv-reset, cv, cv-help and the record commands
│
├── src/                      the code
│   ├── setup.py              init, status, set, letter, keywords, rules, track, reset (behind /cv-init, /cv-personalize, /cv-reset)
│   ├── intake.py             the fixed steps of /cv-personalize: linkedin, intake, voice, note, gaps, check, finish (questions and answer only for --refine)
│   ├── config.py             reads personal/config.yaml, the rule defaults, placeholder check, warnings
│   ├── ranking.py            picks bullets and skills per job ad from the keyword lists
│   ├── apply.py              checks, builds and publishes an application; runs the record commands
│   ├── tracking.py           registry, send packs, sent records, event log, report, views
│   ├── build.py              renders CVs and letters to PDF
│   ├── serve.py              the local-only web server for reports and the tracker board
│   ├── seeds/                the five starting files that /cv-init copies into personal/ (never edited)
│   ├── action_verbs.txt      the action verb list the gaps report checks bullets against (from the Harvard guides)
│   └── paths.py              where everything lives (the one place that knows)
│
├── layouts/                  the LaTeX layouts; the content comes from personal/
│   ├── cv.tex.j2             CV layout
│   └── cover_letter.tex.j2   letter layout
│
├── tracks/                   starter layouts for a kind of job: section order, bullet count, toggles
│   └── <starter>.yaml        default, data-science, data-engineering, data-science-pipelines, consulting, statistics, finance. Layout only, no keywords. Yours are made in personal/tracks/
│
├── letters/
│   ├── skeleton.yaml         the neutral letter wording with slots. Never edited: /cv-init copies it to personal/skeleton.yaml
│   └── EXAMPLE_*.yaml        what a generated letter file looks like
│
├── tests/                    checks of the tool, each in a temporary data folder: uv run python -m unittest discover -s tests
│
└── personal/                 everything about the applicant
    ├── profile.yaml          all CV facts: jobs, degrees, projects, bullets, skills, headlines   edit (created by /cv-init)
    ├── CAREER_NOTES.md       the fuller story, cautions and open questions        edit (created by /cv-init)
    ├── STYLE.md              the applicant's own style rules, measured voice and logged rule changes   edit (created by /cv-init)
    ├── config.yaml           languages, paper, font size, photo, rules, keywords, always-listed skills, lead rules   created and written by /cv-init
    ├── voice.yaml            the measured sentence length (created by /cv-init)         code, written by `setup.py voice`
    ├── skeleton.yaml         the applicant's letter wording, copied by /cv-init, then written by `setup.py letter` and /cv-personalize   code
    ├── GAPS.md               what is still missing, from the last `setup.py gaps` (a report, not a to-do)   code
    ├── answers.md            answers to the questions of --refine, word for word   code, written by `setup.py answer`
    │
    ├── inbox/                files just handed over, sorted by `setup.py intake`
    ├── intake/               the extracted text of those files (ID numbers removed), INDEX.yaml and notes.txt   code
    │
    ├── applications/
    │   ├── <name>.yaml       the application: slots, details, review (and optional cv_skills, cv_bullets)   edit
    │   ├── <name>.ad.txt     the saved job ad, link on the first line             edit
    │   ├── <name>.notes.md   contacts, deadline, how to apply, requirements       code
    │   ├── registry.yaml     the job search record: versions, status, events      code
    │   └── versions/         the application and ad behind each published version code
    ├── tracks/               one preset per kind of job you apply for: layout, keywords, always-show skills, wider field   code, made by `setup.py track`
    ├── variants/             <name>.yaml: the CV preset of each application, with the bullets and skills picked for its ad   code
    ├── letters/              <name>_<lang>.yaml: the letter of each application   code
    │
    ├── output/               everything the tool builds
    │   ├── in_progress/      draft PDFs, DRAFT_ prefix, never overwritten (_v2, _v3)
    │   ├── latest/           the newest draft PDFs of each application             generated
    │   ├── ready/<name>/     send packs waiting to be sent (made by --pack)
    │   ├── reports/          the report page made after each publish               generated
    │   ├── registry.html     the tracker board (made by --view)                    generated
    │   └── build/            test builds and .tex/.log files, plus the small stamps the hooks need
    │
    ├── archive/
    │   ├── cover_letters/    earlier letters                                       never edit
    │   ├── cv_versions/      earlier CVs                                           never edit
    │   └── sent/<date>_<name>/   each sent application, made by --sent             code
    │
    ├── documents/
    │   ├── photo/            headshot.jpg, used when a CV shows a photo            never edit
    │   └── transcripts/      transcripts and certificates (may contain a national ID number)  never edit
    └── reference/            other reference material                              never edit
```

## Another location

To keep `personal/` somewhere else (another disk, a synced folder), set the environment variable `CV_DATA_DIR` to that folder. The tool uses it instead. The Claude Code hooks expect the default `personal/` inside the repo, so use the default when working through Claude Code.

## What the tool reads and writes

Paths are inside `personal/`, except the shipped track presets (`tracks/`) and the neutral letter wording (`letters/skeleton.yaml`).

| Step | Reads | Writes |
| --- | --- | --- |
| `/cv-init` | `letters/skeleton.yaml`, `personal/` | the missing folders of `personal/`, `config.yaml`, `skeleton.yaml`, your name into them |
| `/cv-personalize` | `inbox/` and whatever the applicant hands over | `intake/`, `voice.yaml`, `GAPS.md`, `answers.md` (--refine only), `profile.yaml`, `CAREER_NOTES.md`, `STYLE.md`, `config.yaml`, `skeleton.yaml`, `tracks/`, sorted files in `archive/`, `documents/`, `reference/` |
| `/cv` makes an application | `profile.yaml`, `CAREER_NOTES.md`, `skeleton.yaml`, `STYLE.md` | `applications/<name>.yaml`, `.ad.txt` |
| `apply.py <file> --check` | the application file, the ad, `config.yaml`, the track preset | `applications/<name>.notes.md`, `variants/<name>.yaml`, `letters/<name>_<lang>.yaml`, a test build in `output/build/` |
| `apply.py <file>` (publish) | the same, plus the review | `output/in_progress/`, `output/latest/`, `applications/versions/`, `applications/registry.yaml`, `output/reports/` |
| `apply.py --pack <name>` | the registry and the published files | `output/ready/<name>/` |
| `apply.py --sent <name>` | the pack | `applications/registry.yaml`, `archive/sent/<date>_<name>/` |
| `--log`, `--mark` | `applications/registry.yaml` | `applications/registry.yaml` |
| `--list`, `--view`, `--report` | `applications/registry.yaml` | the terminal, `output/registry.html`, `output/reports/` |
| `/cv-reset` | all of `personal/` and `tracks/` | a backup `personal.backup-<time>/`, then `personal/` set up again and deleted starters restored from git |

Deleting a starter track (`setup.py track NAME --delete`) removes its file from `tracks/`. In a git checkout `git checkout -- tracks/NAME.yaml` brings it back.

## What has to stay in the root

- `.claude/` and `CLAUDE.md`: Claude Code only looks for its settings, hooks, skills and instructions in the repo root.
- `pyproject.toml`, `uv.lock`, `.python-version` and `.venv/`: `uv` looks for them there.
- `README.md` and `CHANGELOG.md`: where people and GitHub expect them.
