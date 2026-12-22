---
name: cv-scrap
description: Give the command that removes an application completely: /cv-scrap NAME
disable-model-invocation: true
---

# Scrap an application (the user runs it)

This record change is only for the user to run: a hook refuses it from the agent, so this skill only prepares the command. Never run it, and never put it in a code block (the app adds a Run button to those, and a click would run it unseen).

1. The name is `$ARGUMENTS`. If it is empty, run `uv run src/apply.py --status` (add `~/.local/bin` to PATH if `uv` is not found) and offer the applications not sent yet (`--status` shows them); ask which.
2. Reply with one line saying what the command does: it lists the record and every file that would go and removes nothing; the user runs it again with `--yes` to delete. A sent application is refused.
3. Then the command in plain text on its own line, with the name filled in: `uv run src/apply.py --scrap NAME`
4. Nothing else.
