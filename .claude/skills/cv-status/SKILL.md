---
name: cv-status
description: Show every application that is not sent yet (ready to send, not packed, needs attention). Use when the user types /cv-status or asks what is waiting to be sent.
disable-model-invocation: true
---

# Status of unsent applications

1. Run `uv run src/apply.py --status` (add `~/.local/bin` to PATH if `uv` is not found). Run nothing else: no build, no `--pack`, no `--sent`.
2. Show the result in your reply as markdown tables, one per group the command printed, not as a code block. Every table ends with a "Next step" column giving both ways to do it, the skill and the terminal command, each in inline code:
   - **Ready to send:** company, role, version. Next step: `/cv-sent NAME` or the `--sent` command printed for it (for after they have sent it).
   - **Not packed yet:** company, role, latest version. Next step: `/cv-pack NAME` or the `--pack` command printed for it.
   - **Needs attention:** company, role, version, the reason printed. Next step: what the reason says (for a stale pack: remove the folder, then `/cv-pack NAME` or the `--pack` command).
   NAME is the application name printed at the end of each row. Leave out a group that is empty. If the command says "nothing", say that in one line. Never put these commands in a code block.
3. Add nothing else: no advice, no offer to commit.
