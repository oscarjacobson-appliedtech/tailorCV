---
name: cv-personalize
description: Second step. Fill the profile, career notes, letter wording, ranks, tracks and style rules from the user's own material (old CVs, letters, transcripts, links, or notes in chat). The sequence is fixed and checked by code. Safe to run again to add a new job, a new degree or new preferences. Use when the user types /cv-personalize or says something new about their work history.
---

# Personalize the tool

Every CV and letter is built only from `personal/`, so its depth and voice decide the quality of every application. The steps below are fixed, and the commands do the parts that must not vary: sorting and reading files, measuring the voice, writing the letter sentences, reporting what is missing, and judging whether the result is valid. Your job is the drafting between them. Do not skip, reorder or replace a command, and do not invent a question or a rule the commands did not give. A plain run never interviews the user: the only questions are the two about tracks in step 8, and the refine questions in step 12 when the user typed `--refine` or asks to be asked.

Run `uv run src/setup.py ...` (add `~/.local/bin` to PATH if `uv` is not found). `docs/PERSONALIZE_GUIDE.md` has the standard for each file: read it before step 6. Nothing here blocks the user from building applications earlier: they only get warnings.

## 1. Where things stand
`setup.py status`. If `personal/` has no `config.yaml` content, send the user to `/cv-init`. If the profile already has content, this is an update run: ask what changed, then do the steps for that material only. Keep existing ids stable and never duplicate entries.

## 2. Get the material
Remind the user once: only hand over what they are comfortable sharing, because the coding agent reads everything they give it (README, "Read this before you share anything"). Then say that any form helps, that at least one file is required (the intake command fails without one), and offer all of these at once:
- **Files**: old CVs, old cover letters, a LinkedIn PDF, transcripts or certificates, a photo. PDF, .docx and text files are read. Offer these ways, the user picks: (1) a file dialog, which you open by running `uv run src/setup.py intake --pick` (use `--sort-only` in /cv-init), (2) they type or paste the path of a file or folder and you run `uv run src/setup.py intake PATH` (the originals are copied, never moved), (3) they attach the file in the chat and you copy it, (4) they drop it in `personal/inbox/` themselves.
- **Paste**: text of a CV, letter or bio. Save each paste as its own `.txt` file in `personal/inbox/` (a letter's name contains `letter`, a CV's contains `cv`).
- **Links**: fetch the page and save its text as a `.txt` file in `personal/inbox/`. If it needs a sign-in, ask the user to export or paste it.
- **LinkedIn**: ask once, in the same message: "Do you want to use your LinkedIn profile as a source?" Do nothing about LinkedIn unless they say yes. If yes, ask for the link and say what you will do with it before you do it. LinkedIn usually needs a sign-in, so the better way is their own data export (LinkedIn, Settings, Data privacy, Get a copy of your data, the larger archive): ask for the path of the downloaded .zip and run `setup.py linkedin <path>`, which reads only the career files of it on their computer. Open or fetch a LinkedIn page only after they gave you the link and said yes to that. Never search for their profile, guess a link or sign in for them. Their LinkedIn address for the CV header goes in with `setup.py set LINKEDIN="..."`, also only from what they tell you.

Old letters decide the voice and old CVs decide the facts: ask for at least one of each.

## 3. Intake (mandatory, first)
`setup.py intake`. It sorts the files, extracts the text to `personal/intake/` with ID numbers removed, and says what is missing. If it fails because no file was handed over, ask for one and run it again: do not draft anything without a file. Then read every file in `personal/intake/` (never the originals).
- A photo found: ask once whether CVs should show it, and if yes run `setup.py init --photo`. Never ask when no photo was handed over.
- Ask once whether there are more files of the kinds it says are missing (a letter, a CV, transcripts). If they add some, run `setup.py intake` again.
- Files it could not read (scans, images): read them yourself and keep what they say with `setup.py note "..."`.

## 4. Voice (mandatory)
`setup.py voice`. It measures the old letters, writes the measured voice into `personal/STYLE.md` and `voice.yaml`, sets the greeting and closing in `skeleton.yaml`, and sets the letter length and "I" limits in `config.yaml`. `apply.py` enforces the sentence length it finds. Do not edit the measured block. With no letter, run `setup.py voice --none`.

## 5. Placeholders
`setup.py set KEY="..." ...` for every open placeholder that the files answer (`setup.py status` lists them).

## 6. Draft the files
Following `docs/PERSONALIZE_GUIDE.md`, from the intake text only:
1. `personal/profile.yaml`: entries with ids and dates, bullets (each with an id; no ranks, the ad decides), skills groups, a headline per track, the summary, languages.
2. `personal/CAREER_NOTES.md`: the seed's headings, numbered work items with `Missing:` lines.
3. `personal/STYLE.md`: rules with No and Yes examples from the user's real sentences.
4. `personal/config.yaml`: `ai_skills`, `employers`, `lead`.
5. For every custom language (any language but English in `languages:`): the 7 `section_titles`, the `language_rules` (`first_person`, `and_word`), the `personal/skeleton.yaml` section for it rewritten in that language from the old letters in it, and its text next to every `en:` text in `profile.yaml`. Write natural text in the language, not a word-for-word copy. `setup.py check` rejects any of these still left as the English copy.

A number in a bullet must come from an intake file, a note or a recorded answer: `setup.py check` rejects any other. Anything the user told you in chat goes in once with `setup.py note "their words"` before you use it.

## 7. Ranks
No keyword list decides a CV. For each ad the agent picks the bullets of every job, and the ranks below are only the applicant's general preference per track. A bullet in `profile.yaml` carries a rank per track: `rank: {ds: 1, cons: 3}`. A track shows the bullets ranked for it, in rank order, at most `max_bullets_per_entry` per job (and at most `max_prio`, default 3, for the older `tracks: [...]` with `prio: N` form). A bullet ranked only for other tracks is left out. A skills line carries its own `rank`, and a line without one for the track is not shown. For the lead job, the agent picks the bullets per ad (`cv_bullets`), and it writes the skills line (`cv_skills`), from the ad, `personal/CAREER_NOTES.md` and the written bullets.
1. Give every bullet in `profile.yaml` a `rank: {track: n}` for each track it belongs in, and every skills line a rank per track, from the applicant's own old CVs and `CAREER_NOTES.md`. Never invent a priority.
2. Keep the track's `max_bullets_per_entry` (3 to 8).

## 8. Tracks
A track is one kind of job the user applies for. Create only what their files point to.
1. `setup.py track --suggest` lists the kinds of job found in their files, each with a ready command. Ask the user, in one message, about every one it found ("create this track: yes or no"). Create only the ones they confirm, with its command. A starter layout in `tracks/` can be copied with `--from STARTER`, and `--first education` fits a student CV.
2. Give each track a `--wider-field "the wider field of ..."` (how their own material names the field) and a headline in `profile.yaml`. A track may also get `--always-skills "X,Y"`.
3. `setup.py track` lists what exists. Ask the user, in one message, which of the listed presets they want deleted, and run `setup.py track NAME --delete` for each they name. Never create or delete a track without their answer. `track OLD --rename NEW` renames one of theirs everywhere.
4. On a repeat run, list the tracks first and tell the user which you add, change or delete, and why.

## 9. Letter wording and rules
1. `setup.py letter` writes the letter sentences that state facts about the applicant from `profile.yaml`, and leaves out what the profile cannot back up. Never type those sentences by hand. Rerun it whenever the profile changes.
2. `setup.py rules` lists the writing rules and where each default comes from (Harvard guides or tool default). For each one the files contradict, run `setup.py rules KEY=VALUE --reason "<which file or fact>"`. Never edit the `rules:` block by hand.

## 10. Gaps (mandatory, once)
`setup.py gaps` writes `personal/GAPS.md` and lists what is missing. Do not ask the user about those things. You report them in step 11.

## 11. Check, finish and report (mandatory)
1. `setup.py check`: fix every problem it lists, and repeat until it passes. A bullet whose number cannot be sourced gets `hold: true`, or the number is removed.
2. `setup.py finish`. A hook stops you from ending your turn while it fails.
3. Test every track in use for one page and margins, in each language: `uv run src/build.py cv --variant <track> --lang en --check`. Fix warnings by trimming bullets.
4. Compare what you built with "What a finished setup looks like" and "The choices a setup holds, and where the information comes from" in `docs/PERSONALIZE_GUIDE.md`. Run `setup.py status` and tell the user in a few lines what the profile now holds, which `Depth` lines are still thin and why, what is on hold, and the gaps from `personal/GAPS.md`, most useful first, as an offer. They can add any of it now or later, or run `/cv-personalize --refine` to be asked. Say that `/cv <job link or ad file>` makes the first application.

## 12. Refine (only with `--refine`, or when the user asks to be asked)
Skip this unless the user typed `/cv-personalize --refine` or asked to be interviewed. Then, after step 6, run `setup.py questions`. Ask the user exactly the questions it prints, in one message, and tell them they may skip any. Record each reply word for word with `setup.py answer ID "the reply"` (or `--skip`). Update the files with what they said, then run `questions` again. Repeat until it prints `No further questions.`, or the user stops. Then run steps 9 to 11 again.

## Rules
- Everything personal goes in `personal/`. Never write the user's name or details into `src/`, `layouts/`, `tracks/`, `letters/`, `docs/` or `.claude/`. The one change outside `personal/` is deleting a starter in `tracks/`, which the user confirms.
- Never invent a fact, number, tool, date or trait. No generic filler.
- Never copy a national ID number or a grade anywhere.
- Never open, fetch or search LinkedIn, or any other personal profile page, unless the user gave you the link in this conversation and said yes to your asking.
