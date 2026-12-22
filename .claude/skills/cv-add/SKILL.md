---
name: cv-add
description: Record an application sent without files from this tool: /cv-add COMPANY ROLE LINK
disable-model-invocation: true
---

# Add an application sent without this tool's files

1. Read `$ARGUMENTS` for company, role, the ad link, and optionally the language (a code from `languages` in `personal/config.yaml`), the date and a comment. If the company, role or link is missing, ask once.
2. Make the name `company_role-words` in lowercase with hyphens (for example `sogeti_machine-learning-engineer`). Strip tracking parameters from the link (`refid`, `eid`, `trackingId`, `utm_*`, `from`).
3. Run `uv run src/apply.py --add NAME --company "Company" --role "Role" --link "LINK"` (add `~/.local/bin` to PATH if `uv` is not found), with `--lang`, `--date` and `--comment` only when given.
4. Say in one line what was recorded. It is a full entry of its own: never add it as a note on another application.
