---
name: cv-sent
description: Give the command that records an application as sent: /cv-sent NAME
disable-model-invocation: true
---

# Record a send (the user runs it)

This record change is only for the user to run: a hook refuses it from the agent, so this skill only prepares the command. Never run it, and never put it in a code block (the app adds a Run button to those, and a click would run it unseen).

1. The name is `$ARGUMENTS`. If it is empty, run `uv run src/apply.py --status` (add `~/.local/bin` to PATH if `uv` is not found) and offer the "ready to send" ones; ask which.
2. Reply with one line saying what the command does: it moves the files from `personal/output/ready/NAME` to `personal/archive/sent/`, saves the date and the files, sets the status to applied and a follow-up a week later.
3. Then the command in plain text on its own line, with the name filled in: `uv run src/apply.py --sent NAME`
4. Nothing else.
