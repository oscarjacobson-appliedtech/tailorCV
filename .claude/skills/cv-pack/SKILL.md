---
name: cv-pack
description: Copy an application's CV and letter into a folder to send from: /cv-pack NAME (without a name it lists the choices)
disable-model-invocation: true
---

# Make the send pack

1. The name is `$ARGUMENTS`. If it is empty, run `uv run src/apply.py --status` (add `~/.local/bin` to PATH if `uv` is not found), show the list and ask which one. Never pick one yourself: the user may not have reviewed it yet.
2. Run `uv run src/apply.py --pack NAME`. Add `--version N` only if the user named a version.
3. If it refuses because `personal/output/ready/NAME` exists, tell the user to remove that folder themself (`rm -r personal/output/ready/NAME`) and run the skill again. Never delete it yourself.
4. Show the printed `INFO.md` (what to attach, where to apply) briefly, then run `uv run src/apply.py --status` and show the list as tables: ready to send (company, role, version), not packed yet (company, role, latest, `--pack` command), needs attention (company, role, version, reason). Leave out empty groups.
5. End with the command for recording the send, in plain text (no code block): `uv run src/apply.py --sent NAME`. Never run it.
