# Install in any agent harness

A skill is **a folder whose root contains `SKILL.md`**. That is the whole format. Every harness that supports skills looks for that folder in one or more known places, and the file is identical everywhere — which is why this package does not belong to one tool.

There are three ways to install it:

1. **Ask the agent to install it** — works everywhere, including harnesses with no skill loader.
2. **Copy the folder yourself** — native skill support, one line per OS.
3. **Vendor it into the repository** — no skill support, or you want every teammate and CI run to get it.

Pick one. They all end with the same files in the same shape.

## 1. Ask the agent

Open a session in the repository you study in and paste this:

```text
Install the skill at https://github.com/0xsl4m/recall-system

1. Find where this harness loads skills from: a user-level directory (all projects)
   or a project-level one (this repository). Prefer user-level unless I say otherwise.
2. Clone the repo to a temporary directory. If git or the network is unavailable,
   download the release zip instead: https://github.com/0xsl4m/recall-system/releases/latest
3. Copy it so that the target is <skills-dir>/recall/ and the file
   <skills-dir>/recall/SKILL.md exists. The folder name must be "recall".
4. If this harness has no skill loader, copy the folder into this repository as
   skills/recall/ and add the section from skills/recall/templates/AGENTS-snippet.md
   to the instruction file this harness reads (AGENTS.md, CLAUDE.md, GEMINI.md,
   .cursor/rules, .github/copilot-instructions.md, ...), with the path skills/recall/SKILL.md.
5. Verify: python <skills-dir>/recall/tests/run_tests.py must end with "OK (12 checks)".
6. Report the exact path you used and whether it is user-level or project-level.
   Do not modify my notes.
```

Say **globally** or **only in this repository** in the first line if you care which one it picks.

The agent reports the path; you restart the session and the skill is discovered. If the agent cannot reach GitHub, download the zip from the releases page, unzip it, and paste the same prompt with the local path instead of the URL.

## 2. Copy it yourself

The known locations, as of December 2026. User-level means "every project on this machine"; project-level means "this repository only, and it travels with the repo".

| Harness | User-level | Project-level |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| OpenCode | `~/.config/opencode/skills/` | `.opencode/skills/` (also reads `.claude/skills/` and `.agents/skills/`) |
| Gemini CLI | `~/.gemini/skills/` or `~/.agents/skills/` | `.gemini/skills/` or `.agents/skills/` |
| Codex | `~/.agents/skills/` (version-dependent) | `.agents/skills/` |
| Cursor, VS Code + Claude | — | `.claude/skills/` |
| Anything else on the open standard | `~/.agents/skills/` | `.agents/skills/` |

On Windows, `~` is `C:\Users\<you>`. The folder inside the skills directory must be named `recall` and must contain `SKILL.md` directly — not `recall/recall/SKILL.md`.

Linux and macOS:

```bash
git clone https://github.com/0xsl4m/recall-system /tmp/recall-system

# user-level, for Claude Code; swap the path for your harness
mkdir -p ~/.claude/skills
cp -R /tmp/recall-system ~/.claude/skills/recall

# or project-level
mkdir -p .claude/skills
cp -R /tmp/recall-system .claude/skills/recall
```

Windows PowerShell:

```powershell
git clone https://github.com/0xsl4m/recall-system "$env:TEMP\recall-system"

# user-level, for Claude Code; swap the path for your harness
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
robocopy "$env:TEMP\recall-system" "$env:USERPROFILE\.claude\skills\recall" /E /NFL /NDL /NJH /NJS | Out-Null

# or project-level
robocopy "$env:TEMP\recall-system" ".claude\skills\recall" /E /NFL /NDL /NJH /NJS | Out-Null
```

Gemini CLI can fetch and install the repository itself:

```bash
gemini skills install https://github.com/0xsl4m/recall-system.git --scope user      # or --scope workspace
gemini skills list --all
```

A user-level install is convenient but invisible to teammates and to CI. A project-level install is committed with the repository, so it is the one to use for a team or a public notes repo.

## 3. No skill loader: vendor it

Some harnesses read only an instruction file. Copy the folder into the repository and point at it:

```text
your-notes/
├── skills/recall/SKILL.md      the whole package, committed
├── AGENTS.md                   one section that says "read skills/recall/SKILL.md"
└── Reviews/                    the data the skill works on
```

| Harness | Instruction file it reads |
|---|---|
| Codex, OpenCode, many others | `AGENTS.md` |
| Claude Code | `CLAUDE.md` |
| Gemini CLI | `GEMINI.md` |
| Cursor | `.cursor/rules/*.mdc` |
| GitHub Copilot | `.github/copilot-instructions.md` |
| Cline | `.clinerules` |
| Windsurf | `.windsurf/rules/` |
| Aider | `CONVENTIONS.md` |

The section to paste is in [`templates/AGENTS-snippet.md`](../templates/AGENTS-snippet.md). Change the last line to name the real path:

```markdown
- **Start of a study session:** run the review block from `Reviews/items.md` before any new material. Follow `skills/recall/SKILL.md` exactly.
```

This is also the right choice for a public repository: anyone who clones it gets the workflow with the notes, in whatever harness they use.

## Verify the install

1. **Restart the session.** Most harnesses discover skills at startup.
2. **List the skills.** Ask the agent to list its skills, or use the harness command (`/skills list` in Gemini CLI). The name is **Recall Block**.
3. **Run the tests** from the installed folder:

```bash
python <skills-dir>/recall/tests/run_tests.py     # must end with: OK (12 checks)
```

If the skill does not appear:

| Check | Why |
|---|---|
| The file is `SKILL.md` exactly | `skill.md` is ignored on case-sensitive filesystems |
| The folder is `recall` and holds `SKILL.md` at its root | one extra nesting level hides it |
| The frontmatter has `name` and `description` | the description is what triggers it |
| You restarted the session | discovery happens once, at startup |
| The harness supports skills at all | if not, use method 3 |

## Update and uninstall

```bash
# update a cloned install
git -C <skills-dir>/recall pull

# or re-copy the folder, which also works when it was not a clone
```

To uninstall, delete the folder. Nothing in `Reviews/` is touched: the data lives in your notes repository, the skill only reads and writes those files.

## What stays in the study repository

Installing the skill does **not** create the data. The first session in a notes repo runs **bootstrap mode**, which creates `Reviews/`, `RECALL-PLAN.md` and the instruction-file section — after showing you a plan and waiting for approval. See [install.md](install.md) for that half.
