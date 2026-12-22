---
name: cv-undo-sent
description: Give the command that undoes a recorded send: /cv-undo-sent NAME
disable-model-invocation: true
---

# Undo a recorded send (the user runs it)

This record change is only for the user to run: a hook refuses it from the agent, so this skill only prepares the command. Never run it, and never put it in a code block (the app adds a Run button to those, and a click would run it unseen).

1. The name is `$ARGUMENTS`. If it is empty, run `uv run src/apply.py --status` (add `~/.local/bin` to PATH if `uv` is not found) and offer the applications recorded as sent (`--list` shows them); ask which.
2. Reply with one line saying what the command does: it moves the files back from `personal/archive/sent/` to `personal/output/ready/NAME`, clears the applied date, follow-up and "sent" event, and makes the entry a draft again.
3. Then the command in plain text on its own line, with the name filled in: `uv run src/apply.py --undo-sent NAME`
4. Nothing else.
