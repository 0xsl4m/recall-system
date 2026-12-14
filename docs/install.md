# Install

Three steps: put the skill where the agent can see it, verify it runs, then create the data in a study repo.

## Requirements

- **Python 3.10+** on the PATH (`python --version`).
- An agent that can read a skill folder — OpenCode is the reference, but the skill is plain Markdown and works with any agent that loads skills from a directory.
- Git, only if you want the state to survive a lost machine.

No dependencies. The scripts use the standard library.

## 1. Copy the skill

```text
Linux / macOS   ~/.config/opencode/skills/recall/
Windows         C:\Users\<you>\.config\opencode\skills\recall\
```

If the `skills` folder does not exist, create it. The folder name must be `recall` and `SKILL.md` must be at its root.

Shell one-liners:

```bash
# Linux / macOS
mkdir -p ~/.config/opencode/skills
cp -R recall-system ~/.config/opencode/skills/recall
```

```powershell
# Windows (PowerShell)
New-Item -ItemType Directory -Force "$env:USERPROFILE\.config\opencode\skills" | Out-Null
Copy-Item ".\recall-system\*" "$env:USERPROFILE\.config\opencode\skills\recall" -Recurse -Force
```

The agent discovers the skill on its next session. If it does not, start a new session — skills are registered at startup.

## 2. Verify the scripts

From anywhere:

```bash
python ~/.config/opencode/skills/recall/scripts/recall_stats.py --help
python ~/.config/opencode/skills/recall/scripts/bank_lint.py --help
python ~/.config/opencode/skills/recall/scripts/map_repo.py --help
```

Each must print a usage block and exit 0.

Run the bundled test suite from the repository root — it runs the scripts against `tests/fixture/` and asserts the numbers:

```bash
cd recall-system
python tests/run_tests.py
```

Expected output ends with `OK (9 checks)`.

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
├── bank/               (untracked)
└── sessions/           (untracked)
```

and adds the paragraph from `templates/AGENTS-snippet.md` to your `AGENTS.md`, plus the lines from `templates/gitignore-additions.txt` to `.gitignore`.

If you prefer to do it by hand, copy the files from `templates/` and fill in the placeholders. `templates/Reviews-README.md` lists every file and what belongs in it.

## 4. First session

With the data in place, the next session starts with a review block. See [quickstart.md](quickstart.md) for a full walkthrough of day one, day two and week two.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| The agent never mentions the skill | the skill folder is nested one level too deep | `SKILL.md` must be at `.../skills/recall/SKILL.md`, not `.../skills/recall/recall/SKILL.md` |
| `python` not found on Windows | the Microsoft Store alias | use `py` instead, or install Python from python.org and tick "Add to PATH" |
| `items file not found: Reviews/items.md` | running from the wrong directory | pass `--items <repo>/Reviews/items.md` |
| Blank boxes instead of emoji in the terminal | the console encoding | the scripts force UTF-8; if your terminal still fails, use Windows Terminal or add `--json` and pipe it |
| `bank_lint` says a heading is not in Coverage | the note heading changed after banking | update the Coverage row and the item's `heading:` field, then re-run |
| The block suggests 0 items | nothing is due | that is correct — check `Next 7 days` in the stats output |
