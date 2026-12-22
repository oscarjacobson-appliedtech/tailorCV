---
name: cv-reset
description: Delete all personal data and return to the neutral, empty setup. Only prepares the command: the user confirms and runs it. Use when the user types /cv-reset or wants to start over or hand the repo to someone else.
disable-model-invocation: true
---

# Reset to the neutral setup (the user confirms and runs it)

A reset deletes the whole data folder (`personal/`: profile, notes, letter wording, applications, the record, documents, output), and sets it up again, empty (starter tracks you deleted are restored from git when this is a repository). The agent cannot do it: a hook refuses the confirmed form of the command, and the script asks the user to type `RESET`. This skill only explains and prepares.

1. Run `uv run src/setup.py status` and tell the user in two or three lines what would be lost: how many applications, whether any are recorded as sent, how many documents.
2. Say that a backup copy is made first, next to the data folder (`personal.backup-<time>`), and that it is the only way back. The backup holds the same private data, so they should delete it when sure, and never commit it (it is git-ignored).
3. Ask the user to confirm in chat that they really want this. Do nothing more until they say yes.
4. After a yes, give the command in plain text on its own line, never in a code block (the app adds a Run button to code blocks, and a click would run it unseen), and tell them to run it in their own terminal and type `RESET` when asked:

   uv run src/setup.py reset

5. Never add a confirm flag to it, and never run it yourself. Afterwards the next step is `/cv-init`, then `/cv-personalize`.
