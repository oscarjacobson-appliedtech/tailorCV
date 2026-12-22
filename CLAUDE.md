# tailorCV

This folder is a **tool** for tailoring CVs and cover letters. First-time setup is `/cv-init`, then `/cv-personalize` (see `docs/GETTING_STARTED.md`). Applications are made with `/cv <job link or ad file>`. The applicant sends them themself: `apply.py --pack` prepares the files on command, `--sent` (their command only) records it, and `registry.yaml` is the record of the job search. See `README.md` and `docs/USAGE.md`.

Read before doing anything with documents here:
- `docs/STYLE.md` and `personal/STYLE.md`: how the text must sound (general rules, then the applicant's own).
- `docs/AGENT_GUIDE.md`: workflow, quality checks, hard rules.
- `personal/CAREER_NOTES.md` and `personal/profile.yaml`: the only sources of facts.

## When the applicant gives feedback on a document
They are improving their own settings, not polishing one application.
1. Put the feedback into their settings: `personal/STYLE.md` (with a before and after example), `personal/skeleton.yaml`, `personal/profile.yaml`, or a rule with `uv run src/setup.py rules KEY=VALUE --reason "..."`. Do not ask whether to.
2. Do not hand-write replacement text into the application file to get a better PDF. Run the tool again (`/cv` with the saved ad in `personal/applications/*.ad.txt`) and check that the result now comes out right.
3. If the output still misses, adjust the settings again.

## Never
- Open, fetch or search the applicant's LinkedIn (or any other personal profile page) without asking first. Ask for the link, say what you will do with it, and wait for a yes. Their own data export is the better source: `setup.py linkedin <path>` reads it from their computer.
- Start from a generated application or an earlier draft.
- Build an application any other way than `src/apply.py`.
- Run `--sent`, `--undo-sent`, `--scrap` or a confirmed `setup.py reset`: the applicant does that.
