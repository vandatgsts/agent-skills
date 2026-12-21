# Local usage tracking V2

Python 3.11+ with the standard library. Run `python -B -m unittest discover -s usage` from the repository root. Tests use temporary synthetic logs.

Copy the Python files from this folder into `~/.codex/usage/` and merge the Local Task Usage section from [AGENTS.md](../AGENTS.md). Keep the existing SQLite file in place. Never copy a database, session log or export into Git. Calendar reminders are personal and separate from installation.

## Local commands

- Near the end of a main turn with CODEX_THREAD_ID set, run `python -B "$HOME/.codex/usage/usage.py" track --category feature` with the appropriate category. This saves a checkpoint. A subsequent sync of the thread finalizes its turn.
- On request, run `python -B "$HOME/.codex/usage/usage.py" report --days 14 --top 5`. Optional `--project NAME` filters results by session workspace. This refreshes known threads and creates a private CSV. At 14 days or more, the report also compares the two most recent rolling weeks by project and category.
- Compare completed tasks of similar complexity. Check sample sizes, missing counters, uncached versus cached input and version coverage before recommending one focused change. Recheck after another week. Keep required verification even if costly.

## Reading the evidence

Each window holds a token counter delta, observed skill names and phase labels. No names means unknown. Multiple names indicate shared context. Even a single name only shows co-occurrence. Windows do not isolate model reasoning or child-agent usage. A counter reset invalidates the turn delta. Older details stay intact without invented versions.

Skill activity includes first and last observed tool timestamps, paired call latency and result bytes. Commands may overlap or mention multiple skills. Do not sum these as wall time. The first observed reference fingerprints local skill instructions, references and scripts when their timestamps allow. Paths and optional shell comments are evidence of possible use. A path mention does not prove execution. Identical command and output hashes do not establish that all inputs stayed unchanged.

The tracker stores counters, timestamps, identifiers, local cursor paths, project names and hashes. It does not copy messages, commands or tool output into the database. On track or report it removes ended tasks and recognized CSV exports older than 30 days. SQLite reuses free pages and compacts when at least 256 pages and a quarter of the file are free. Unfinished tasks, cursors and original Codex sessions remain intact.
