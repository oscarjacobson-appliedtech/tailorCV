---
name: cv-help
description: List every CV tool command, as chat skill and as terminal command. Use when the user types /cv-help or asks what commands exist.
disable-model-invocation: true
---

# Help: all commands

Run nothing. Show exactly the tables below as markdown (not a code block), each command in inline code, then stop. No advice, no offers.

The terminal commands start with `uv run src/apply.py`, written `apply` below to keep the tables short; say that once above the tables.

**Set up** (first, see `docs/GETTING_STARTED.md`)

| Chat | Terminal | What it does |
|---|---|---|
| `/cv-init` | `setup init --name N --languages en --paper a4` | Creates `personal/` and sets name, languages, paper, font size and photo |
| `/cv-personalize` | `setup status`, `setup set KEY=VALUE` | Fills profile, notes, letter wording, keywords, tracks and style from your files, links and notes. Run again to add more, or with --refine to be asked questions |
| `/cv-reset` | `setup reset` | Deletes `personal/` and returns to the empty setup. You confirm and run it in your terminal |

In the terminal `setup` stands for `uv run src/setup.py`.

**Settings you can change in the terminal** (`setup` is `uv run src/setup.py`)

| Terminal | What it does |
|---|---|
| `setup track`, `setup track NAME ...`, `setup track OLD --rename NEW`, `setup track NAME --delete` | List, add or change, rename or delete a kind of job (a track) |
| `setup track --suggest` | The kinds of job your own files point to |
| `setup keywords --suggest`, `--add a,b`, `--always "X,Y"`, `--exclude a,b`, `--learn` | The keyword lists that decide what a CV shows |
| `setup rules`, `setup rules KEY=VALUE --reason "..."` | The writing and layout rules and their sources |
| `setup letter` | Rewrites the letter sentences about you from your profile |
| `setup check`, `setup gaps` | Hard rules, and a report of what is missing |

**Make an application**

| Chat | Terminal | What it does |
|---|---|---|
| `/cv <link or ad file>` | (the whole workflow) | Tailors the CV and letter, builds the PDFs and opens the report |
| `/cv-status` | `apply --status` | Lists everything not sent yet, with the next step for each |
| `/cv-pack NAME` | `apply --pack NAME` | Copies the CV and letter into `personal/output/ready/NAME` to send from. Sends nothing |

**After you have sent it** (you run these in your terminal; the chat skill only prints the command)

| Chat | Terminal | What it does |
|---|---|---|
| `/cv-sent NAME` | `apply --sent NAME` | Records the send: date, files, follow-up in a week, files moved to `personal/archive/sent/` |
| `/cv-undo-sent NAME` | `apply --undo-sent NAME` | Undoes a recorded send: files back to `personal/output/ready/`, entry a draft again |
| `/cv-scrap NAME` | `apply --scrap NAME` | Lists what would be removed; add `--yes` to delete the application completely (never a sent one) |

**Keep the record**

| Chat | Terminal | What it does |
|---|---|---|
| `/cv-log NAME EVENT TEXT` | `apply --log NAME --event EVENT --text "TEXT"` | Records an interview, email, call or note |
| `/cv-unlog NAME` | `apply --unlog NAME --number N` | Removes a wrong event |
| `/cv-mark NAME ...` | `apply --mark NAME --status S --follow-up DATE --comment "..."` | Changes status, follow-up date or comment |
| `/cv-add COMPANY ROLE LINK` | `apply --add NAME --company C --role R --link L` | Records an application you sent without this tool's files |

**Look at the record**

| Chat | Terminal | What it does |
|---|---|---|
| `/cv-list` | `apply --list` | The whole record as a table |
| `/cv-view` | `apply --view` | Opens the tracker board in the browser |
| `/cv-help` | (none) | This list |

Terminal only: `apply --report NAME` opens an application's report page, `apply --check <application file>` test-builds one without publishing.

More detail is in `docs/USAGE.md`.
