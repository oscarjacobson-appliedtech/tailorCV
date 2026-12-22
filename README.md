# tailorCV

tailorCV builds a one-page CV and a one-page cover letter for each job ad you apply to, from your own facts and your own wording, and keeps a record of your job search. It works in English and, if you like, a second language. You review and send every application yourself.

It runs inside [Claude Code](https://claude.com/claude-code). Chat commands (`/cv-init`, `/cv-personalize`, `/cv`, ...) do the drafting. Code does everything that can be checked: no invented numbers, no text copied from the ad, one page, no filler words, and the agent picks the bullets and skills for each ad, and the code applies your ranks and fits one page. Nothing about you is ever stored in the tool itself: your data stays in the `personal/` folder on your computer.

## Read this before you share anything

**Only hand over information you are comfortable sharing with the world.** This repo and its code do not store, send, read or analyze your information anywhere: everything stays in the `personal/` folder on your computer. But the coding agent you run it with (Claude Code, or any other agent or model you use) reads every file and message you give it, and that text is sent to the company behind the model. Assume it can be seen by people at that company, kept under that company's terms, and possibly used as that company's policies allow. Check the privacy terms of the agent you use.

So leave out what you would not want others to read: national ID numbers, grades, home address, health or family details, confidential client or employer information, and anything you are bound not to share. The tool removes ID numbers from the text it extracts, but it does not stop you from handing over a file that contains one, and the agent can read the original. A CV only needs what you would put on a CV. If a fact is not in your files, the tool leaves it out instead of guessing, so sharing less is always possible.

## What you need

- [Claude Code](https://claude.com/claude-code), opened in this folder.
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs Python and the packages.
- A LaTeX engine on your PATH to make PDFs: [tectonic](https://tectonic-typesetting.org/install.html) (a single download) or TeX Live / MiKTeX (`pdflatex`).
- Something to learn from: at least one old CV, cover letter, LinkedIn PDF or text file about your work history. More is better.

## Start here

```bash
git clone <this repo's address> tailorcv
cd tailorcv
uv sync
claude
```

Then, in the chat, in this order (the details are in [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md)):

1. **`/cv-init`**: your name and, if you want one, a second language. Sets up your `personal/` folder.
2. **`/cv-personalize`**: hand over your old CVs, letters and notes. It builds your profile, career notes, letter wording, style rules, the ranks of your bullets and the kinds of job (tracks) you apply for. Run it again whenever something changes.
3. **`/cv <job link or ad file>`**: your first application.

Nothing stops you from trying `/cv` before setup is finished. The tool warns about everything that is missing, so you know what the result lacks.

## What a day with it looks like

```
/cv <job link or ad file>        the application is built as drafts, and a report page opens
(you read the report and ask for changes)
/cv-pack <name>                  the files to send, plus a checklist, in personal/output/ready/<name>/
(you send it yourself)
/cv-sent <name>                  prints the command that records it. You run it
/cv-log <name> interview ...     later events: interview, rejection, follow-up date
/cv-status, /cv-list, /cv-view   where every application stands
```

`/cv-help` lists every command. The terminal commands and file formats are in [docs/USAGE.md](docs/USAGE.md).

## How it decides what goes on a CV

Your bullets carry a rank per track (a track is one kind of job, such as data science or nursing education). A track shows the bullets ranked for it, best first, up to its limit per job. For each ad the agent chooses the track, then picks and orders the bullets of every job and writes the skills line by comparing the ad with your career notes and your written bullets. Your ranks are only your general preference for that kind of job: the ad decides. The code does the rest and fits it to one page by leaving out the lowest ranked bullets first.

Every CV and letter is one page: the layout is fixed by the tool (10 pt CV, 11 pt letter, 1.5 cm side and 1.0 cm top and bottom margins on the CV) and the build refuses a second page. It fits the CV for you: the bullets are spread over your jobs by how well they match the ad, and as many are shown as fit the page. The wording rules (bullets that start with a verb and have no "I", a letter of opening, middle and closing) start from the Harvard Office of Career Services guides and are revised from your own material. They are listed with their sources in [docs/STYLE.md](docs/STYLE.md), and every one can be changed with a logged reason: `uv run src/setup.py rules`.

## Where things are

| Path | What it is |
| --- | --- |
| `personal/` | Everything about you: profile, career notes, style, settings, applications, record, documents, output. Its folders ship in the repo, its contents are git-ignored |
| `docs/` | [GETTING_STARTED](docs/GETTING_STARTED.md), [USAGE](docs/USAGE.md), [PERSONALIZE_GUIDE](docs/PERSONALIZE_GUIDE.md), [STYLE](docs/STYLE.md), [AGENT_GUIDE](docs/AGENT_GUIDE.md), [FOLDER_STRUCTURE](docs/FOLDER_STRUCTURE.md) |
| `src/` | The code: `setup.py` (init, personalization commands), `intake.py` (reading your files, voice, checks), `apply.py` (builds and publishes an application), `build.py` (LaTeX), `tracking.py` (the record) |
| `tracks/` | Starter layouts for a kind of job. Yours are made in `personal/tracks/` |
| `letters/skeleton.yaml` | The neutral letter wording. Never edited: `/cv-init` copies it to `personal/skeleton.yaml` |
| `layouts/` | The CV and letter LaTeX layouts |
| `.claude/` | The chat commands and the hooks that stop the agent from skipping required steps |
| `tests/` | Checks of the tool, run in temporary folders: `uv run python -m unittest discover -s tests` |

The full tree, with who writes each file, is in [docs/FOLDER_STRUCTURE.md](docs/FOLDER_STRUCTURE.md).

## Settings you can change

Paper size (`a4` or `letter`), CV font size (10 to 12 pt) and whether the CV shows a photo are in `personal/config.yaml`, or run `/cv-init` again with `--paper`, `--font-size` or `--photo`. The default is A4, 10 pt, no photo.

## Starting over

`/cv-reset` deletes `personal/` and returns to the empty setup, after you confirm in your own terminal. A backup copy is made first.

## Privacy

`personal/` contents, backups, PDFs, images and Word files are in `.gitignore`. Nothing in `personal/` except its empty folders is tracked by git. National ID numbers are removed from the text the tool extracts and are never copied into a document. Before you publish a fork, run `git status` and `git ls-files` and check for anything personal.

Changing the tool itself: see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Apache License 2.0, see [LICENSE](LICENSE).
