---
name: cv-log
description: Log an event on an application (interview, email, call, note): /cv-log NAME EVENT TEXT
disable-model-invocation: true
---

# Log an event

1. Read `$ARGUMENTS` as: application name, event type (interview, email, call, note, offer, rejected, withdrawn or similar), then the text. If the name or event is missing or unclear, run `uv run src/apply.py --list` (add `~/.local/bin` to PATH if `uv` is not found) and ask once.
2. Run `uv run src/apply.py --log NAME --event EVENT --text "TEXT"`. Add `--date YYYY-MM-DD` only if the user gave a date other than today.
3. Say in one line what was recorded (the command prints it). Nothing else.
