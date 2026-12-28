---
name: cv-unlog
description: Remove a wrong event from an application: /cv-unlog NAME
disable-model-invocation: true
---

# Remove a wrong event

1. The name is `$ARGUMENTS` (and a number if given). Run `uv run src/apply.py --unlog NAME` (add `~/.local/bin` to PATH if `uv` is not found) without a number: it lists the events with their numbers.
2. Show the events and ask which number to remove, unless the user already named it.
3. Run `uv run src/apply.py --unlog NAME --number N`. Say in one line what was removed.
