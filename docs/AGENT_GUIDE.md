# Agent guide: tailoring a CV and cover letter

## Layout
- `personal/profile.yaml`: ALL facts (English, and each custom language when chosen). Single source of truth. `personal/config.yaml`: languages, paper, font, the writing rules, always-listed skills, lead rules.
- `personal/CAREER_NOTES.md`: fuller list of the applicant's work, phrasing options per track, cautions and open questions. Read it before tailoring.
- `personal/skeleton.yaml`: the applicant's own fixed cover letter wording with named slots (a copy of the neutral `letters/skeleton.yaml`, made by init). `personal/STYLE.md`: the applicant's own style rules.
- `personal/tracks/*.yaml` (made by `setup.py track`): one preset per kind of job the applicant applies for: section order, bullets per job, photo and summary toggles, the track's always-show skills and wider field. The starters in `tracks/` are layouts only, never edited. The preset of each application is generated into `personal/variants/`. The writing and layout rules are in `personal/config.yaml` under `rules:`.
- `layouts/cv.tex.j2`, `cover_letter.tex.j2`: layout only. Do not put content here.
- `personal/applications/`: one small file per application. `src/apply.py`: the only way to build one.
- `src/build.py`: renders to `personal/output/`. Run everything with `uv run` (deps in `pyproject.toml`, installed with `uv sync`). Needs a LaTeX engine (`tectonic` or `pdflatex`).
- `personal/archive/`, `personal/documents/`, `personal/reference/`: originals. Never delete or edit. Transcripts and some old letters contain a national ID number: never copy it into any output.
- `personal/inbox/`: files the applicant has just handed over, before `/cv-personalize` sorts them.

## Before anything else
Run `uv run src/setup.py status`. If the data folder does not exist, the applicant runs `/cv-init` and `/cv-personalize`. If it exists but is unfinished (open `__PLACEHOLDER__`s, a thin profile, failing checks), building still works: `apply.py` prints a WARNING block and the report page shows it. Pass those warnings on to the applicant. See [GETTING_STARTED.md](GETTING_STARTED.md).

## Tailoring an application
One path only, defined in the `cv` skill: write `personal/applications/<company>_<role-words>.yaml`, then run `uv run src/apply.py <that file> --check`, then without `--check` after the review. The CV comes from a track preset (bullets may only be chosen and ordered by id, and only the skills relevant to the ad are listed) and the letter from `letters/skeleton.yaml` (only its slots are filled). Files that apply.py generates are never edited or used as a starting point. Only the applicant decides on changes to the skeleton.

After changing `build.py`, the layouts or `profile.yaml`, rebuild every track preset with `build.py ... --check` and confirm no page-count or past-the-margin warning.

## Quality checks

CV
- Five or six bullets for the main job, ordered by the ad's responsibilities. Present tense for ongoing duties, past for finished work.
- After merging or rewording, compare each bullet with its source so no claim grew, and reread for repeated words. Each bullet starts an interview question the applicant must be able to finish.
- Headline and summary claims need a visible bullet. End the summary on the strongest fact.
- Show "present" only for a role confirmed as ongoing. An older CV is not confirmation. With the end unknown, give the start only and ask.
- An aim is not a result: word an unmeasured goal as the aim ("designed to").
- Give outcomes where the sources have them, and put stated signs of standing out (a first, a role stepped up to, independent work) on the CV.
- When cutting for space, cut padding (training syllabus, long coursework and skill lists) before evidence, and check that what the ad asks for most stays.
- After layout edits, check the page and the plain-text extraction (`pdftotext`).

Letter
- Follow `docs/STYLE.md` and `personal/STYLE.md`. The skeleton's wording and order are the applicant's and stay as they are.
- State only confirmed location and availability. Private reasons in the notes never go in.
- Do not hold up a draft to ask questions: leave out what is unknown and list gaps in the reply.

## Hard rules
- `personal/applications/registry.yaml` is written only by `apply.py` (`--mark` sets status and applied date when the applicant says so). Never edit it by hand.
- `.claude/hooks/guard.py` enforces the path in Claude Code: a bare `/cv` with no link, file or ad text is refused, required reading before `apply.py`, reading both test PDFs before publishing, no direct `build.py` publishing, no hand edits of generated files, no finishing with an unpublished application. After a publish, a hook opens the report page (`personal/output/reports/`) on the applicant's screen.
- Feedback from the applicant on a document is a change to the tool, not a hand edit of one application: put it into `personal/STYLE.md`, `personal/skeleton.yaml`, `personal/profile.yaml`, or (for a rule that suits everyone) `docs/STYLE.md` and `apply.py`, so it holds next time, then rebuild. Do not ask whether to.
- A bullet with `hold: true` in `profile.yaml` is waiting for the applicant's OK and is never shown. Remove the flag only when they say so.
- When sources disagree: what the applicant says now, then an up-to-date LinkedIn export (if its date is newer than the latest CV), then the newest CV, then older material in `personal/archive/`.
- No invented facts, numbers, tools or dates. Anything unconfirmed must be asked of the applicant.
- Never state a GPA or grade average (`apply.py` rejects it).
- Keep what the applicant marked as client-internal or confidential out of every document.
- Before building, check the CV and letter against "Open questions" and every caution in `personal/CAREER_NOTES.md`. This includes bullets a preset pulls in automatically and text reused from an earlier draft.
- Never write personal details into `src/`, `layouts/`, `tracks/`, `docs/` or `.claude/`. They belong in `personal/`.

## Output naming (enforced by build.py)
- Every build is written to `personal/output/in_progress/` and always carries a `DRAFT_` prefix. Published PDFs are never overwritten: an application is identified by its file name, and using the same name again gives `_v2`, `_v3`. The newest version is marked latest in the registry and copied to `personal/output/latest/<name>/`.
- Sending is the applicant's. On their command (`apply.py --pack <name>`) the code makes `personal/output/ready/<name>/` with clean file names and `INFO.md`. When they have sent it, they run `apply.py --sent <name>`, which records it and moves the pack to `personal/archive/sent/`. Agents run `--pack` only when asked and never run `--sent` (a hook blocks it).
- Name a letter file `<company>_<role-words>_<lang>.yaml`; the output name is derived from it, together with the applicant's name from the profile.
- `.tex/.aux/.log` go to `personal/output/build/`. Agents never hand-name or hand-move files in `personal/output/`.

## Job search record
- `personal/applications/registry.yaml` holds one entry per application: versions and their files, status (drafted, applied, interview, offer, rejected, withdrawn), applied and follow-up dates, the sent version with checksums, events and a comment. Only `src/tracking.py` writes it, through `apply.py` (`--pack`, `--sent`, `--log`, `--mark`). Never edit it or `personal/archive/sent/` by hand.
- When the applicant tells you about an event (interview, rejection, a reply), record it with `--log`, and `--mark` for status or follow-up. `--list` and `--view` show the record.
- For other job search facts that do not fit, use the event log with a free event type, or ask before adding a field to `tracking.py`.

## What a CV shows
- The CV comes first, then the letter. Decide the track, the bullets of every job and the skills line from the ad, then write the letter from the ad and from what that CV shows. The letter never claims what the CV and the profile leave out.
- A bullet in `profile.yaml` carries a rank per track: `rank: {ds: 1, cons: 3}`. A track shows the bullets ranked for it, in rank order, at most `max_bullets_per_entry` per job (and at most `max_prio`, default 3, for the older `tracks: [...]` with `prio: N` form). A bullet ranked only for other tracks is left out. A skills line carries its own `rank`, and a line without one for the track is not shown. For every ad the agent decides the order: it reads the ad against `personal/CAREER_NOTES.md` and the written bullets and writes `cv_bullets` for every job in `profile.yaml` that has bullets (experience, education and projects), the ids to show in the order that fits this ad. The ranks in `profile.yaml` are only the applicant's general preference for a track: they apply to a job the agent left out of `cv_bullets`, and break ties. It writes the skills line (`cv_skills`) the same way. The CV must be one page: the build counts the pages of the PDF, and `apply.py` leaves out the lowest ranked bullets until it fits (the cap per job first, then the ends of `cv_bullets`). Add a new achievement as a bullet with its ranks and mirror it in `personal/CAREER_NOTES.md`.

## Skills (chat commands)
- Setup: `/cv-init`, `/cv-personalize` (repeatable), `/cv-reset` (needs the applicant's confirmation and runs only in their own terminal).
- Applications: `/cv`, `/cv-status`, `/cv-pack`, `/cv-list`, `/cv-view`, `/cv-log`, `/cv-mark`, `/cv-add`, `/cv-unlog`, `/cv-help` (the list of all commands). Each is in `.claude/skills/<name>/SKILL.md`, runs one command and shows the result. `/cv-sent`, `/cv-undo-sent`, `/cv-scrap` and `/cv-reset` only print the command for the applicant to run.
