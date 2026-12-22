# Changelog

What changed in the tool, newest first.

## Unreleased

First public version.

**Setup**
- `/cv-init` (`setup.py init`): sets up `personal/` in place, writes `config.yaml` (name, languages, paper size, font size, photo) and copies the neutral letter wording to `personal/skeleton.yaml`. Safe to run again.
- `/cv-personalize`: a fixed sequence of commands in `src/setup.py` and `src/intake.py`, so the result does not depend on the model: `linkedin` (reads the applicant's own LinkedIn data export from a file on their computer, only the career files, never the network), `intake` (sorts and reads PDF, .docx and text files, removes national ID numbers, fails if nothing was handed over), `voice` (measures old letters), `note`, `letter`, `keywords`, `track`, `rules`, `gaps` (a report, never an interview), `check` and `finish` (hard rules). `--refine` asks questions with `questions` and `answer`. A hook stops the agent from ending its turn while personalization is unfinished.
- `/cv-reset`: deletes `personal/`, sets `personal/` up again from the seeds, restores deleted starter tracks from git when it is a repo, makes a backup, and asks the applicant to type RESET.
- `personal/` ships as empty folders kept by `.gitkeep`. `/cv-init` creates the five starting files (`profile.yaml`, `CAREER_NOTES.md`, `STYLE.md`, `voice.yaml`, `config.yaml`) from `src/seeds/`, so nothing in `personal/` is ever tracked by git. The shipped `letters/skeleton.yaml` and `tracks/` are never edited by personalization.

**What a CV shows**
- Decided per job ad, by code (`src/ranking.py`): the ad's words are matched against general keywords, keywords per track and always-show skills. No per-track ranks are stored. Every keyword must come from the applicant's own files, notes or ads (`setup.py keywords --suggest`, `--add`, `--learn`, `--exclude`).
- Every CV is one page. The bullets are spread over the jobs by how well they match the ad: each job keeps its best bullet, the rest go to the best matches anywhere (the more recent job wins a tie), up to `max_bullets_per_entry` for one job, and as many are shown as fit the page. The page is counted on the PDF itself, and a CV that cannot fit even one bullet per job is refused. A bullet outside the word limit is refused at build time too.
- Tracks are kinds of job, made from the applicant's files: `setup.py track --suggest` finds them, the agent asks yes or no for each, and `track NAME`, `--from STARTER`, `--rename`, `--delete`, `--keywords`, `--always-skills` and `--wider-field` maintain them. A change touches only the values given. The starter tracks in `tracks/` are layouts only.

**Letters and style**
- The letter sentences that state facts about the applicant (degree, current job, years of experience, employers, field) are written by `setup.py letter` from `profile.yaml`; a clause the profile cannot back up is left out. The field can differ per track.
- Writing and layout rules live in `config.yaml` under `rules:`, with the wording defaults from the Harvard OCS resume and cover letter guides (action verbs, no pronouns in bullets, opening, middle and closing). Layout values are tool defaults: CV margins 1.5 cm left and right and 1.0 cm top and bottom (or one number), CV font 10 pt, letter font 11 pt (`letter_font_size`), so each document fits one page. `setup.py rules KEY=VALUE --reason "..."` revises one and logs it in `STYLE.md`.
- Languages: English is built in. A second language of any code is a custom language with its own section titles, word rules and letter wording, written from the applicant's material. `check` fails while they are still English copies.

**Applications**
- `/cv`, `/cv-status`, `/cv-pack`, `/cv-list`, `/cv-view`, `/cv-log`, `/cv-mark`, `/cv-add`, `/cv-unlog`, `/cv-sent`, `/cv-undo-sent`, `/cv-scrap`, `/cv-help`, with a registry, send packs and a tracker board.
- Checks in code: a test build and a review before publishing, numbers must come from the profile or notes, no phrases copied from the ad, banned words, one page each, at most two "and" per sentence, sentence length and first-person limits from the applicant's own letters. Building is never blocked by an unfinished setup: it warns.

**Tests**
- `tests/` runs the tool in temporary data folders and checks that no shipped file changes: `uv run python -m unittest discover -s tests`.
