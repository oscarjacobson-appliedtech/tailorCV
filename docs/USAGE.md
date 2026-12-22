# Usage

How to use the tool day to day. **First time? Do [GETTING_STARTED.md](GETTING_STARTED.md) first** (`/cv-init`, then `/cv-personalize`). Layout is in [README.md](../README.md). In the terminal, `apply` below stands for `uv run src/apply.py` and `setup` for `uv run src/setup.py` (works on Windows, Linux and macOS after `uv sync`). Type `/cv-help` in the chat for the command list at any time.

## Set up once

```bash
uv sync
```

**A LaTeX engine is required.** `uv sync` does not install one, and without it no PDF can be built. Install `tectonic` (a single download) or TeX Live / MiKTeX (`pdflatex`) and make sure it is on your PATH. Check with `tectonic --version` or `pdflatex --version`.

## The routine

| Step | In the chat | In the terminal |
|---|---|---|
| 1. Make the application | `/cv <job link or ad file>` | |
| 2. Review the drafts | the report opens by itself; ask for changes in the chat | `apply --report <name>` shows it again |
| 3. Copy the CV and letter into a folder to send from (`personal/output/ready/<name>/`) | `/cv-pack <name>` | `apply --pack <name>` |
| 4. Send it yourself, by email or on the company's site, attaching the two PDFs | | |
| 5. Record it | `/cv-sent <name>` (prints the command) | `apply --sent <name>` |
| 6. Log what happens next | `/cv-log <name> interview Phone screen` | `apply --log <name> --event interview --text "Phone screen"` |
| 7. See where everything stands | `/cv-status`, `/cv-list`, `/cv-view` | `apply --status`, `apply --list`, `apply --view` |

`<name>` is `<company>_<role-words>`, shown in the `/cv` report and in `/cv-status`.

- **Step 1** builds a CV and a cover letter as drafts in `personal/output/in_progress/` and opens a report page: links to both PDFs, the "why this company" text to check, what the ad asks for and where your documents show it (gaps in red), contacts, deadline and how to apply. It is served from a small web server on your own computer (`http://127.0.0.1:8765`, started automatically). `apply --report <name>` rebuilds it and prints the address.
- **Step 2** is yours: check the wording in the report, the numbers and the "why this company" text, and that nothing the ad asks for is claimed without being in your documents. Feedback goes in the chat; every change is a new version (`_v2`, `_v3`), and nothing is sent or packed until you say so.
- **Step 3** copies the latest CV and letter into a new folder, `personal/output/ready/<name>/`, with plain file names (no `DRAFT_` or version number), plus an `INFO.md` checklist. It sends nothing: you attach those two PDFs yourself in step 4. It uses the latest version; add `--version N` for another. If the folder already exists it refuses: remove it yourself (`rm -r personal/output/ready/<name>`) and pack again.
- **Step 5** saves the date, the version and a checksum of both PDFs, sets the status to applied with a follow-up a week later, and moves the pack to `personal/archive/sent/<date>_<name>/`. Add `--date YYYY-MM-DD` if it went out on another day, `--follow-up YYYY-MM-DD` for another follow-up date, `--comment "..."` for a note.

## All commands

Setup (see [GETTING_STARTED.md](GETTING_STARTED.md)): `/cv-init` (name, languages, format), `/cv-personalize` (profile, letter wording, style: run it again whenever something changes), `/cv-reset` (back to the empty setup, only in your own terminal after you confirm). In the terminal: `setup init | status | set KEY=VALUE | intake | voice | letter | keywords | track | rules | gaps | check | finish | reset`. `setup keywords --learn` lists the words in your saved ads that no keyword list matches.

`--sent`, `--undo-sent` and `--scrap` are only for you to run: a hook refuses them from the agent, and their chat skills only print the command. Keep it that way. Everything else the chat skills run for you.

| Chat | Terminal | What it does |
|---|---|---|
| `/cv <link or ad file>` | | Tailors the CV and letter, builds the PDFs, opens the report |
| `/cv-status` | `apply --status` | Lists everything not sent yet (ready to send, not packed, needs attention) with the next step for each |
| `/cv-pack NAME` | `apply --pack NAME` | Copies the CV and letter into `personal/output/ready/NAME/` to send from. Sends nothing |
| `/cv-sent NAME` | `apply --sent NAME` | Records that you sent it |
| `/cv-undo-sent NAME` | `apply --undo-sent NAME` | Undoes a recorded send: files back to `output/ready/`, entry a draft again. Only while the status is still "applied" |
| `/cv-scrap NAME` | `apply --scrap NAME` | Lists everything that would go. Add `--yes` to delete the application completely. A sent application is refused: undo the send first |
| `/cv-log NAME EVENT TEXT` | `apply --log NAME --event EVENT --text "TEXT"` | Records an event. Interview, offer, rejected and withdrawn also set the status |
| `/cv-unlog NAME` | `apply --unlog NAME --number N` | Removes a wrong event (without a number it lists them) |
| `/cv-mark NAME ...` | `apply --mark NAME --status S --follow-up DATE --comment "..."` | Changes status (drafted, interview, offer, rejected, withdrawn), follow-up date (`none` clears it) or comment. "Applied" is set only by `--sent` |
| `/cv-add COMPANY ROLE LINK` | `apply --add NAME --company C --role R --link L` | Records an application you sent without this tool's files, as an entry of its own (add `--lang <code>`, `--date`, `--comment`) |
| `/cv-list` | `apply --list` | The whole record as a table, with warnings for an overdue follow-up or a sent PDF that changed |
| `/cv-view` | `apply --view` | Writes `personal/output/registry.html` and opens it in the browser (`--no-open` only writes it) |
| `/cv-help` | | This list |

The tracker board is rebuilt every time the registry changes. An open page checks for changes every 30 seconds and updates itself.

`apply --clean` empties `personal/output/build/` of test builds. It also runs by itself after every publish and `--sent`.

The record is `personal/applications/registry.yaml`. Only the tool writes it: do not edit it by hand.

## The application file

`/cv` writes this for you. You only need it to make an application by hand. Both files go in `personal/applications/` with the same name, in lower case: `<name>.ad.txt` (the full ad, its link as the first line) and `<name>.yaml`.

```yaml
company: "Example Corp"
role: "Data Engineer"
lang: en                  # a language from config.yaml
track: <name>   # one of your tracks (setup track lists them): the kind of job this ad is
slots:
  why_company: "..."
  skills: "..."
  experience:
    - "building forecasting models at Acme ..."
    - "During my master's thesis at Globex ..."
  field: "..."            # what you will put your skills to work in, e.g. "demand planning"
cv_skills: [Python, SQL, ...]        # optional extras, exactly as in profile.yaml: the tool picks skills and bullets from the ad
details:                             # every key, null or [] if the ad does not say
  link: "https://..."
  deadline: null
  start: null
  location: null
  how_to_apply: null
  attach: null
  reference: null
  contacts: []                       # name, role, email, phone (at least one of them)
  requirements: []
review:                              # at least 3 of the ad's requirements
  - ad: "..."                        # copied from the ad
    shown_by: "..."                  # copied from the built CV or letter, or null if not covered
```

Test build, read both PDFs in `personal/output/build/`, then publish:

```bash
uv run src/apply.py personal/applications/<name>.yaml --check
uv run src/apply.py personal/applications/<name>.yaml
```

Publishing is refused without a passing test build of the same application and a review whose quotes are found. Using the same name again makes the next version (`_v2`, `_v3`); the newest is marked `latest` in the registry. Every publish ends by printing the two commands to apply.

| Slot | Max words | Contents |
| --- | --- | --- |
| `why_company` | 60 | Why the applicant wants this job, in first person |
| `skills` | 20 | Skills relevant to the ad |
| `experience` | 60 per paragraph | 2 to 4 paragraphs, one per experience |
| `field` | 6 | What the skills will be put to work in, ending the closing sentence |

The most common reasons for a rejection: a link, contact or number that is not in the saved ad or in `profile.yaml`; four or more words in a row copied from the ad; a banned word such as "passionate" or "leverage"; "and" three times in one sentence; a letter over 400 words or a CV or letter over one page; no passing test build or valid review. The full set of checks is in `src/apply.py`, and the wording rules are in [STYLE.md](STYLE.md).

## Generated files

`apply.py` also writes a preset in `personal/variants/` (the bullets and skills picked for this ad, from your keyword lists) and a letter file in `personal/letters/`. Do not edit them: change the application file and run it again. During `--check` it prints the ad terms it matched, how well the ad fits each of your tracks (and a warning if another track fits better), and the ad terms none of your keyword lists matches.
