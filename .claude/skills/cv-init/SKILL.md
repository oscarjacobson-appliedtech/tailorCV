---
name: cv-init
description: First step. Create the personal data folder and choose name and an optional second language (paper size, font size and photo default and can be edited). Use when the user types /cv-init, starts with this tool for the first time, or wants to change those settings later.
---

# Set up the data folder

Everything personal lives in `personal/`: its folders are in the repo, and git ignores everything inside them. This skill sets it up in place, creating the starting files (profile, career notes, style, voice, config) from `src/seeds/` when they are missing, and writes `personal/config.yaml`. It can run any number of times: it only adds what is missing and changes the settings you pass. The work is done by `src/setup.py`; you only gather the choices.

## Steps

1. Run `uv run src/setup.py status` (add `~/.local/bin` to PATH if `uv` is not found). It shows whether `personal/` exists, the current settings and which tools are installed.
2. Ask the user, in one message, for what is not already set (skip anything they gave in the command):
   - **Full name**, exactly as it should stand on the CV and in file names.
   - **A second language**, optional. English is built in and is the default. If they also write CVs and letters in another language, take its code (`sv`, `de`, `fi`, ...) and pass `--languages en,<code>`; each application then picks one of the two. If they do not use English at all, pass only the code. Any language other than English is a custom language: `/cv-personalize` derives its section titles, letter wording and word rules from their own material.
3. Run `uv run src/setup.py init --name "NAME"` (add `--languages en,<code>` for a second language) with their answers. Do not ask about paper, font size or a photo: they default to `a4`, 10 pt and no photo. Pass `--paper letter` or `--font-size 11` only if the user already said so. It prints what it created.
4. If it lists a missing tool, tell the user how to install it (the links are in its output). This never stops the setup: the settings are saved either way, and only building a PDF needs a LaTeX engine.
5. Tell the user in one line that paper (`a4` or `letter`), font size (10 to 12) and photo default to `a4`, 10 pt and no photo, and can be changed any time in `personal/config.yaml` (`paper`, `cv_font_size`, `photo`) or by running `/cv-init` again with `--paper`, `--font-size` or `--photo`. A photo is asked about only if one is handed over, in `/cv-personalize`.
6. Remind them once that they should only hand over what they are comfortable sharing, because the coding agent reads everything they give it (README, "Read this before you share anything"). Then ask for material, once, in one message. Everything is optional and any form works: old CVs, old cover letters, a LinkedIn PDF, transcripts or certificates, a photo, links, or facts typed in chat. Tell them they can skip this and do it any time, since `/cv-personalize` asks again.
   - Files: Offer these ways, the user picks: (1) a file dialog, which you open by running `uv run src/setup.py intake --pick` (use `--sort-only` in /cv-init), (2) they type or paste the path of a file or folder and you run `uv run src/setup.py intake PATH` (the originals are copied, never moved), (3) they attach the file in the chat and you copy it, (4) they drop it in `personal/inbox/` themselves.
   - Pasted text: save each paste as its own `.txt` file in `personal/inbox/` (a letter's name contains `letter`, a CV's contains `cv`).
   - Facts they type in chat: `uv run src/setup.py note "their words"`.
   - Links: fetch the page and save its text as a `.txt` file in `personal/inbox/`. If it needs a sign-in, ask them to export or paste it.
7. If anything is in the inbox, run `uv run src/setup.py intake --sort-only`. It sorts the files into `archive/`, `documents/` and `reference/` and extracts their text. It does not start the personalization. If they gave nothing, skip this step: that is fine.
8. Say in two lines what was created and sorted, and that the next step is `/cv-personalize`, which fills the profile, notes and style from it. Do not start personalizing unless the user asks.

## Rules

- Never overwrite or delete anything in `personal/`. `init` only adds.
- Never put the user's name or any detail into the tool's own files (`src/`, `layouts/`, `tracks/`, `docs/`, `.claude/`). Personal values go in `personal/` only.
- To start over from nothing, the user types `/cv-reset`.
