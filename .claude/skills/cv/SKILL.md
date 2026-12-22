---
name: cv
description: Tailor the user's CV and cover letter to a job application and build the PDFs. Use when the user shares a job ad or job link, asks to apply for a role, adapt or update the CV, write a cover letter (personligt brev), or sign off a draft.
context: fork
---

# Tailor CV and cover letter

All paths are relative to the repository root (`${CLAUDE_PROJECT_DIR}`). Run the tool with `uv run` (after `uv sync`), for example `uv run src/apply.py <file>`.

This is a strict pipeline. Do the steps in order and skip none. The CV and letter skeletons are fixed: you fill one small application file, and `src/apply.py` builds and checks everything. Never write or edit CV presets, letter YAMLs or PDFs yourself, never call `build.py` directly, and never edit `profile.yaml`, `apply.py` or `skeleton.yaml` during an application (changing them is `/cv-personalize` or feedback, below).

## Steps

0. **Check the setup.** Run `uv run src/setup.py status`. If the data folder is missing, stop and tell the user to run `/cv-init` and then `/cv-personalize` (see `docs/GETTING_STARTED.md`). If it only shows open placeholders, a thin profile or failing checks, carry on: building is never blocked. `apply.py` prints a WARNING block listing what is unfinished. Repeat that block to the user in your report, in their words, and say which of its items could show up in this application (for example a placeholder in the letter).
1. **Read** `docs/AGENT_GUIDE.md`, `docs/STYLE.md`, `personal/STYLE.md`, `personal/CAREER_NOTES.md`, `personal/profile.yaml` and `personal/skeleton.yaml`.
2. **Get the ad** (pasted text, file or link). If it cannot be read, stop and say so. Do not write from memory or from an earlier application.
3. **Save the full ad text**, with its link as the first line, to `personal/applications/<company>_<role-words>.ad.txt`, then **write the application file** `personal/applications/<company>_<role-words>.yaml`, new from the ad, without reading earlier applications:

   ```yaml
   company: "..."
   role: "..."
   lang: en              # the ad's language, one of the languages in personal/config.yaml
   track: <name>         # one of the user's tracks (setup.py track lists them): the kind of job this ad is. apply.py prints how well the ad fits each track
   slots:                # word limits are in personal/skeleton.yaml. Only the slots that file lists for the language
     why_company: "..."  # personal: something the user did, enjoyed or is like, tied to the company. Never ad phrases
     skills: "..."       # completes the skills sentence of personal/skeleton.yaml, e.g. "Experience in ... is what I bring to this role"
     experience:         # a list, one fuller paragraph per experience (2 to 4), most relevant first
       - "..."           # continues the experience lead-in of personal/skeleton.yaml
       - "..."           # a paragraph of its own
     field: "..."        # ends the closing sentence of personal/skeleton.yaml ("... putting to work in {field}")
   details:              # every key, null or [] if the ad does not say. apply.py checks it and writes the .notes.md
     link: "..."
     deadline: null
     start: null
     location: "..."     # and remote policy
     how_to_apply: null
     attach: null
     reference: null
     contacts: []        # - {name: "...", role: "...", email: "...", phone: null}
     requirements: []    # language, work permit, clearance, tests, interview steps, salary, form questions
   # cv_skills: []      # optional: extra skills from profile.yaml to add. The tool already picks bullets and skills from the ad and the keyword lists
   # cv_bullets:         # optional: choose and order existing bullet ids per entry, e.g. acme: [dashboards, forecasting]
   ```

   Facts come only from `profile.yaml` and `personal/CAREER_NOTES.md`. Leave out anything unconfirmed or client internal. Do not ask questions.
4. **Build:** from the repository root, `uv run src/apply.py personal/applications/<file>.yaml --check`. If it prints `REJECTED`, fix the application file and rerun. Never work around a check.
5. **Polish, once.** Read both PDFs in `personal/output/build/` as the recruiter for this ad, then check every slot against `docs/STYLE.md`. Check that each slot reads naturally inside its fixed sentence, nothing repeats, no claim is bigger than its source and the most relevant bullets are on the CV. Change only the application file and rerun step 4. Then add the review to the application file and publish once by running the same command without `--check`. `apply.py` refuses to publish without both.

   ```yaml
   review:               # the ad's main requirements, at least 3
     - ad: "..."         # copied from the ad
       shown_by: "..."   # copied from the built CV or letter, or null if not covered
   ```
6. **Report** only after the publishing run of `apply.py` printed `OK`. `apply.py` has written the report page (`personal/output/reports/`) and a hook opens it on the user's screen: you cannot skip it. Tell them in a few lines what is on it: the `why_company` text to check, what is not covered, contacts and deadline. Give links to both PDFs (markdown link with the full path in angle brackets, plus the plain path) and to the report page (the `Open it at` address `apply.py` printed). If a hook says the page could not be opened, run `apply.py --report <name>` and give them that address. Describe only what you built now: no list of changes compared with earlier drafts. End the report with the two commands `apply.py` printed under "To apply", exactly as printed and each in its own `bash` code block: first `--pack <name>` (copies the CV and letter into the send folder), then `--sent <name>` (records it after the user has sent it). Never run either yourself unless the user asks for the pack.

## Other requests

Feedback on a document: first build it into the tool (`personal/STYLE.md` for the user's own taste, `personal/skeleton.yaml` for fixed wording, `docs/STYLE.md` or `apply.py` only for rules that hold for everyone), then apply it and rerun step 4. This overrides the ban on editing those files during an application.

Editing a draft: change its application file, rerun step 4 and publish. `apply.py` saves it as a new version.

Sending: only when the user asks, run `uv run src/apply.py --pack <name>` (add `--version N` if they name one) and give them the pack folder and the printed `INFO.md`. They review and send the application themself. Never run `--sent`: they confirm a send themself. When they tell you about an interview, reply or rejection, record it with `--log` or `--mark`. `--list` and `--view` show the record.

After `--status`, `--pack`, `--scrap`, `--undo-sent` or a publish, run `--status` and show the user the list in your reply as a markdown table (company, role, version, state, and the `--pack` command for the ones not packed yet). Do not leave it to the terminal output or a hook message: they read your reply.

## Hard rules

- Never invent facts, numbers, tools or dates.
- Never edit or delete anything in `personal/archive/`, `personal/documents/` or `personal/reference/`.
- Transcripts and some old letters contain a national ID number (personnummer, SSN): never copy it anywhere.
- Never state a GPA or grade average.
- When the user tells you something new about themself, add it to `personal/CAREER_NOTES.md`.
- Do not send or submit an application, and never run `apply.py --sent`. the user does that.
