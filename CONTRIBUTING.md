# Contributing

For people changing the tool itself (`src/`, `layouts/`, `tracks/`, `letters/`, `docs/`, `tests/`, `.claude/`). Using the tool is described in [README.md](README.md) and [docs/GETTING_STARTED.md](docs/GETTING_STARTED.md).

## Nothing personal in the tool
Everything about one person lives in `personal/`. It ships in the repo as empty folders (a `.gitkeep` in each), and git ignores everything else in it. The five starting files (`profile.yaml`, `CAREER_NOTES.md`, `STYLE.md`, `voice.yaml`, `config.yaml`) are kept in `src/seeds/`, and `/cv-init` copies each one that is missing into `personal/`. Nothing in `src/seeds/` is ever edited by personalization. Never write a name, employer, school, contact detail or example from a real applicant into `src/`, `layouts/`, `tracks/`, `letters/`, `docs/`, `tests/` or `.claude/`. Values that belong to a person are `__PLACEHOLDERS__` in the blank files, filled by `src/setup.py set`.

Nothing in the tool is tuned to one field either. A starter track is a layout, a letter sentence about the applicant is written from their profile, and keywords come from their own material. If a default only makes sense for one kind of applicant, it belongs in that applicant's `personal/`, not in the shipped files.

## Personalization never edits the tool
`letters/skeleton.yaml` and `tracks/` are shipped defaults. `/cv-init` copies the skeleton to `personal/skeleton.yaml`, and personalization writes only inside `personal/`. The one exception is deleting a starter track, which the applicant confirms.

## Leave as little as possible to the agent
When adding or changing a step, put it in `src/apply.py`, `tracking.py`, `setup.py`, `intake.py`, `ranking.py` or `build.py`: saving files, naming, formats, required fields and checks are code, not instructions. Instructions (skills, guides) are only for what needs judgment, and whatever the agent decides there is checked by code where it can be. Building is never blocked by an unfinished setup: it only warns.

## Rules and their defaults
The writing and layout rules are in `src/config.py` (`RULE_TABLE`), each with its source: the Harvard OCS resume and cover letter guides, or a tool default. A rule that suits every applicant gets its default there and its explanation in `docs/STYLE.md`. A rule that suits one applicant belongs in that applicant's `personal/config.yaml` or `personal/STYLE.md`.

## Before sending a change
- Run the tests: `uv run python -m unittest discover -s tests`. They use temporary data folders and fail if a shipped file changes. The build tests need a LaTeX engine and are skipped without one.
- For a manual run, use a scratch data folder (`CV_DATA_DIR=/some/empty/folder`), never real applicant data, and run `uv run src/setup.py init` with it set, which creates the starting files there.
- Search the changed files for names, employers and contact details.
- Update the docs that describe what you changed: `README.md`, `docs/`, the skills in `.claude/skills/` and `CHANGELOG.md`.
