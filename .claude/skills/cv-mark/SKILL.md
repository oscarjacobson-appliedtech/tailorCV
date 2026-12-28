---
name: cv-mark
description: Change status, follow-up date or comment of an application: /cv-mark NAME ...
disable-model-invocation: true
---

# Change status, follow-up or comment

1. Read `$ARGUMENTS` as: application name, then any of a status (drafted, interview, offer, rejected, withdrawn; never applied, that is set only by recording a send), a follow-up date (`none` clears it) and a comment. If the name is missing or nothing to change is given, run `uv run src/apply.py --list` (add `~/.local/bin` to PATH if `uv` is not found) and ask once.
2. Run `uv run src/apply.py --mark NAME` with `--status`, `--follow-up` and `--comment` as given.
3. Say in one line what changed (the command prints it). Nothing else.
