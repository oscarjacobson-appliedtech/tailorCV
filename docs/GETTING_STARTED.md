# Getting started

You have just cloned this repo. It contains the tool and nothing about you. This page takes you from there to your first application. Everything you enter stays in the `personal/` folder on your computer, and git never sees it.

Nothing here is a gate: you can build an application at any point, and the tool then warns about what is still unfinished (open placeholders, a thin profile, failing checks). The steps below are the order that gives the best result.

## 0. Before you start

**Only hand over what you are comfortable sharing.** The tool stores everything in `personal/` on your computer and sends nothing anywhere, but the coding agent you run it with reads every file and message you give it, and that text goes to the company behind the model. Leave out national ID numbers, grades, home address, health or family details and anything confidential. The README has the full note.

You need:

- [Claude Code](https://claude.com/claude-code), started in this folder (`claude`).
- [uv](https://docs.astral.sh/uv/getting-started/installation/).
- A LaTeX engine on your PATH: [tectonic](https://tectonic-typesetting.org/install.html), or TeX Live / MiKTeX with `pdflatex`. Check with `tectonic --version` or `pdflatex --version`.
- Material about your work history, in any form: old CVs, old cover letters, a LinkedIn profile PDF or your LinkedIn data export (the agent asks first, and never opens LinkedIn without your yes), transcripts or certificates, a photo if your CVs show one, links, or a text file you write with your history. Old letters decide how you sound and old CVs decide the facts, so hand over at least one of each if you can.

## 1. Install the packages (once)

```bash
uv sync
```

## 2. `/cv-init`: your name and languages

Type `/cv-init`. It asks for:

| Setting | Choices | What it changes |
|---|---|---|
| Full name | as it should stand on the CV | the CV header and every file name (`Jane_Doe_CV_...pdf`) |
| Second language | none, or any language code (`sv`, `de`, `fi`, ...) | English is built in. A second language lets each application be in either language. It is a custom language: its section titles, word rules and letter wording are written during personalization from your own material |

It then asks once for files and facts, which are optional at this point. You can choose them in a file dialog (`uv run src/setup.py intake --pick --sort-only`), give the path of a file or folder (`... intake PATH`), attach them in the chat, or copy them into `personal/inbox/` yourself. The originals are copied and never moved. If you hand anything over it sorts the files and reads them, and it does not start personalization.

What init does in `personal/`: creates the missing folders, writes `config.yaml` (languages, paper size, font size, photo, and the writing and layout rules with the source of each default), copies the neutral letter wording to `skeleton.yaml`, creates the starting files (`profile.yaml`, `CAREER_NOTES.md`, `STYLE.md`, `voice.yaml`) and fills your name into them. It never overwrites or deletes anything, so you can run it again whenever you want to change a setting.

Paper size, CV font size and photo are not asked. They default to `a4`, 10 pt and no photo, and you change them any time in `personal/config.yaml` (`paper`: `a4` or `letter`, `cv_font_size`: 10 to 12, `photo`: `true` or `false`) or with `/cv-init` and `--paper`, `--font-size` or `--photo`. If you hand over a photo, personalization asks whether your CVs should show it.

The same in a terminal: `uv run src/setup.py init --name "Jane Doe" --languages en --paper a4`.

## 3. `/cv-personalize`: your history, your voice, your kinds of job

This is the step that makes the tool yours. It requires at least one file: it stops if nothing has been handed over. It runs a fixed sequence, and the commands that do the steps are code, so the result does not depend on which model runs it:

| Step | What happens | What it writes in `personal/` |
|---|---|---|
| 1. Intake | sorts your files, reads them (PDF, .docx, text), removes national ID numbers | files into `archive/`, `documents/`, `reference/`; their text into `intake/`; `intake/INDEX.yaml` |
| 2. Voice | measures how you write from your old letters: sentence length, paragraphs, greeting, closing, how often you start with "I" | `voice.yaml`, a measured block in `STYLE.md`, greeting and closing in `skeleton.yaml`, and the letter length and "I" limits in `config.yaml` |
| 3. Your facts | drafts the profile and notes from your files, and keeps what you tell it in chat word for word | `profile.yaml` (jobs, degrees, projects, bullets, skills, headlines), `CAREER_NOTES.md`, `STYLE.md`, `intake/notes.txt` |
| 4. Letter wording | writes the letter sentences that state facts about you from your profile, and leaves out any clause the profile cannot back up | `skeleton.yaml` |
| 5. Keywords | lists the words that recur in your own material, you and the agent choose which describe your field | `keywords` and `always_skills` in `config.yaml` |
| 6. Tracks | finds the kinds of job your files point to, asks you which to create (yes or no for each), and asks which of the starter presets to delete | `personal/tracks/<name>.yaml`, and a headline per track in `profile.yaml` |
| 7. Rules | revises the default writing rules where your material contradicts them, each change with a reason | `config.yaml`, a log in `STYLE.md` |
| 8. Report | writes what is missing, never as a list of questions | `GAPS.md` |
| 9. Check | every hard rule must pass: valid ids and dates, bullet length, no "I" in bullets, every number traceable to your files or notes, every keyword traceable to your material | nothing, it passes or lists the problems |

It never invents a number, tool, date or trait: anything not in your material is listed as a gap. If you want to be asked about the gaps, run `/cv-personalize --refine`, which asks a few questions at a time and lets you skip any. Without `--refine` you are only asked the two track questions.

For a second language, step 3 and 4 also write that language's section titles, letter wording and word rules, and `check` fails while any of them is still an English copy.

Run `/cv-personalize` again whenever something changes: a new job, a degree, a new kind of role. It adds and does not duplicate or overwrite what you confirmed.

Check progress any time with `uv run src/setup.py status`. It shows the settings, open placeholders, and "Depth" lines (how thorough the setup is). Depth never blocks a build, but every thin line means weaker applications. The method for each file is in [PERSONALIZE_GUIDE.md](PERSONALIZE_GUIDE.md).

## 4. Make your first application

```
/cv https://example.com/jobs/123
```

You can also give a file with the ad text. The tool saves the ad, picks the bullets and skills that match it, fills the letter slots (why this company, skills, experience, what you will work in), builds both PDFs and opens a report page. Read it, ask for changes, then:

```
/cv-pack <name>        copies the CV and letter into personal/output/ready/<name>/
```

You send it yourself. Then record it with the command `/cv-sent <name>` prints, which only you run. [USAGE.md](USAGE.md) has the routine and the file formats.

After your first few applications, run `uv run src/setup.py keywords --learn` to see which words in your saved ads none of your keyword lists covers, and add the ones that matter.

## Changing things later

| You want to | Do this |
|---|---|
| Add a job, degree or project | tell the agent, or hand over a file, and run `/cv-personalize` |
| Give feedback on a CV or letter | tell the agent. It goes into your settings (`STYLE.md`, `skeleton.yaml`, `profile.yaml`, or a rule) and the application is rebuilt, so the next one is right too |
| Add, rename or delete a track | `uv run src/setup.py track` lists them. `track NAME`, `track OLD --rename NEW`, `track NAME --delete` |
| Change a writing rule | `uv run src/setup.py rules KEY=VALUE --reason "why"` |
| Change paper, font or photo | `config.yaml`, or `/cv-init` with `--paper`, `--font-size`, `--photo` |
| Start over | `/cv-reset`, which prints a command for you to run and confirm |

## If something goes wrong

- **"No LaTeX engine"**: install tectonic or pdflatex and make sure it is on your PATH, then rerun.
- **A warning block about the setup**: that is the tool telling you what is unfinished. `uv run src/setup.py status` lists it, and `personal/GAPS.md` has the details.
- **`REJECTED, nothing published`**: a check failed and the message says which. Change the application file or your settings and rerun. Never work around a check.
- **A placeholder like `__NAME__` in a document**: it is still open. `uv run src/setup.py status` lists each with what it means, and `uv run src/setup.py set KEY=VALUE` fills it everywhere.
