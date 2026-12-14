# Install

Two halves: put the **skill** where your agent can see it, then let it create the **data** in a notes repository. The first half depends on your harness; the second half is identical everywhere.

## Requirements

- **Python 3.10+** on the PATH (`python --version`). No dependencies; the scripts use the standard library.
- An agent harness. Any one: Claude Code, OpenCode, Gemini CLI, Codex, Cursor, Copilot, Cline, Aider, or a harness with no skill support at all.
- Git, only if you want the state to survive a lost machine.

## 1. Install the skill

Three methods, all documented in [harnesses.md](harnesses.md):

| Method | Use it when |
|---|---|
| **Ask the agent** to install it from the repository URL | always; the simplest, and the only one that works without a skill loader |
| **Copy the folder** into the harness's skills directory | you want a native, user-level or project-level install |
| **Vendor it** into the notes repository as `skills/recall/` | a team, a public notes repo, CI, or a harness with no skill loader |

The fastest path: open a session in your notes repository and paste the install prompt from [harnesses.md §1](harnesses.md#1-ask-the-agent). It tells the agent to find the harness's skills directory, install the folder as `recall`, fall back to vendoring if there is no loader, and verify the result.

The short version of that prompt:

```text
Install the skill at https://github.com/0xsl4m/recall-system
as "recall" wherever this harness discovers skills, then run
tests/run_tests.py and tell me the path you used.
```

## 2. Verify

Restart the session, then:

```bash
python <skills-dir>/recall/tests/run_tests.py              # must end with: OK (12 checks)
python <skills-dir>/recall/scripts/build_dashboard.py --help
```

Ask the agent to list its skills; the name is **Recall Block**. If it does not appear, the table in [harnesses.md](harnesses.md#verify-the-install) covers the five usual causes.

## 3. Create the data in a study repo

Open your notes repository and say:

> Set up the recall system in this repository. It is an old repo, and I don't want the notes reformatted.

The agent enters **bootstrap mode**: it inspects the tree, reports note count, folders and duplicates, proposes a subject and domains, and proposes a first slice of three notes. It writes nothing until you approve.

After approval it creates:

```text
RECALL-PLAN.md          design + decisions for this repo
Reviews/
├── README.md
├── items.md
├── log.md
├── analytics.md
├── labs.md
├── map.md
├── dashboard.md
├── dashboard.html      (generated on demand)
├── bank/               (untracked)
└── sessions/           (untracked)
```

and adds the section from `templates/AGENTS-snippet.md` to the instruction file your harness reads — `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.cursor/rules/`, `.github/copilot-instructions.md`, `.clinerules` or `CONVENTIONS.md` — plus the lines from `templates/gitignore-additions.txt` to `.gitignore`.

If you prefer to do it by hand, copy the files from `templates/` and fill in the placeholders. `templates/Reviews-README.md` lists every file and what belongs in it.

## 4. First session

With the data in place, the next session starts with a review block. See [quickstart.md](quickstart.md) for a full walkthrough of day one, day two and week two.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| The agent never mentions the skill | the skill folder is nested one level too deep | `SKILL.md` must be at `.../skills/recall/SKILL.md`, not `.../skills/recall/recall/SKILL.md` |
| The skill appears in one project but not another | it was installed at project level | copy it to the user-level directory, or vendor it in the other repo |
| The skill disappears after a teammate's clone | it was installed at user level | commit it at project level instead (`.claude/skills/`, `.opencode/skills/`, `.agents/skills/`) |
| `python` not found on Windows | the Microsoft Store alias | use `py` instead, or install Python from python.org and tick "Add to PATH" |
| `items file not found: Reviews/items.md` | running from the wrong directory | pass `--items <repo>/Reviews/items.md` |
| Blank boxes instead of emoji in the terminal | the console encoding | the scripts force UTF-8; if your terminal still fails, use Windows Terminal or add `--json` and pipe it |
| `bank_lint` says a heading is not in Coverage | the note heading changed after banking | update the Coverage row and the item's `heading:` field, then re-run |
| The block suggests 0 items | nothing is due | that is correct — check `Next 7 days` in the stats output |
