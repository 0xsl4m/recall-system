# Recall system

A spaced-recall layer for any study repository. It turns finished notes into atomic question items, schedules them, measures what decays, and produces a dashboard you can trust more than your memory.

Built for people who study by hand — pentesting, programming, languages — where "I recognise it" is not the same as "I can do it".

## What it is

- **A skill** (`SKILL.md`) that tells any AI agent exactly how to run a review block, bank a note, and bootstrap a new repo.
- **A data model** (`templates/`) — nine small Markdown files that live in your notes repo under `Reviews/`.
- **Three scripts** (`scripts/`) — stats + block suggestion + dashboard, coverage lint, and a filesystem note map — plus a fourth that renders the state as a local HTML page.
- **A design** (`docs/design.md`) — every decision with its reason and its evidence.

No app, no account, no build step. Markdown and Python 3.10+.

## Repository layout

```text
recall-system/
├── SKILL.md              the executable procedure — what the agent follows
├── docs/
│   ├── design.md         every decision (D1–D25), with reasons and evidence
│   ├── harnesses.md      install in Claude Code, OpenCode, Gemini, Codex, or none
│   ├── install.md        install, verify, troubleshoot
│   ├── quickstart.md     the first two weeks, day by day
│   └── faq.md            why Markdown, why untracked, why 12 items
├── templates/            the Reviews/ files to copy into a notes repo
├── scripts/              recall_stats.py · bank_lint.py · map_repo.py · build_dashboard.py
├── examples/             one sanitized bank, annotated line by line
├── tests/                fixture repo + 12 checks, no dependencies
└── .github/workflows/    CI on Python 3.10 and 3.12
```

## Install

Works with any agent harness — Claude Code, OpenCode, Gemini CLI, Codex, Cursor, Copilot, or one with no skill support at all. The format is the open Agent Skills layout: a folder with `SKILL.md` at its root, placed wherever your harness discovers skills.

**Ask the agent to install it.** Open a session and paste:

```text
Install the skill at https://github.com/0xsl4m/recall-system as "recall"
wherever this harness discovers skills: user-level if it has one, project-level
otherwise. If this harness has no skill loader, copy it into this repository as
skills/recall/ and add skills/recall/templates/AGENTS-snippet.md to the
instruction file you read. Then run tests/run_tests.py and tell me the path.
```

The agent finds the directory, copies the folder, falls back to vendoring when there is no loader, and verifies the install.

**Or copy it yourself:**

| Harness | User-level | Project-level |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| OpenCode | `~/.config/opencode/skills/` | `.opencode/skills/` |
| Gemini CLI | `~/.gemini/skills/` | `.gemini/skills/` |
| Codex | `~/.agents/skills/` | `.agents/skills/` |
| Anything on the open standard | `~/.agents/skills/` | `.agents/skills/` |

The target is `<skills-dir>/recall/SKILL.md`. Full commands per method, including Gemini CLI's one-line installer, the no-loader case, and how to verify: [docs/harnesses.md](docs/harnesses.md).

**Then create the data.** In your notes repository, say *"Set up the recall system in this repository."* The agent scans the tree, proposes a taxonomy and a first slice of notes, and writes nothing until you approve. What it creates is under [Files it creates](#files-it-creates).

## The three modes

| Mode | You say | The agent does |
|---|---|---|
| Review | "quiz me" / "review block" / "what's due" | builds 10–15 due items, asks, grades, explains, writes back |
| Learn | "bank this note" / "learn this note" | reads, banks 5–12 items, lints coverage, runs an ungraded encoding check |
| Bootstrap | "set up recall here" | discovery → taxonomy → skeleton → map → first learn pass |

The trigger phrases are matched in any language; the examples above are the English ones.

## Daily flow

```text
start of session   → review block (12 min), all due items, failures first
then               → new lesson / lab
end of session     → bank the finished note, run the lint
next day           → the items come back at +1 day
```

## The ladder

| Stage | Next review |
|---|---|
| 0 — new or failed | +1 day |
| 1 | +3 days |
| 2 | +7 days |
| 3 | +14 days |
| 4 | +30 days |
| 5 | +60 days, repeating |

✅ advances · 🟡 holds at +2 · ❌ resets to 0 at +1 · fragile items (2+ lapses) need two consecutive ✅.

## Scripts

```bash
# what is due, weakest tags, suggested block, dashboard
python scripts/recall_stats.py --items Reviews/items.md --bank Reviews/bank \
       --labs Reviews/labs.md --dashboard Reviews/dashboard.md

# does every note heading have an item? are the banks well-formed?
python scripts/bank_lint.py --bank Reviews/bank --items Reviews/items.md

# map every note in a repo (whole vault at once, duplicates flagged)
python scripts/map_repo.py --root . --subject web --out Reviews/map.md

# one self-contained local page: no server, no JavaScript, no network
python scripts/build_dashboard.py --items Reviews/items.md --bank Reviews/bank \
       --labs Reviews/labs.md --log Reviews/log.md --out Reviews/dashboard.html --open
```

`--today YYYY-MM-DD` and `--json` are available on the stats script; `--mode sweep|cumulative` changes the suggested block.

## Dashboard

`build_dashboard.py` writes one self-contained HTML file — no server, no JavaScript, no network — with the due load for the next 14 days, mastery by domain, the level and stage mix, the weakest tags, the suggested block, the practical track and the last blocks. Open it from disk, or print it to PDF.

```bash
python scripts/build_dashboard.py --items Reviews/items.md --bank Reviews/bank \
       --labs Reviews/labs.md --log Reviews/log.md --out Reviews/dashboard.html --open
```

`dashboard.md` stays the agent-facing summary inside the repository; `dashboard.html` is the page for you.

## Files it creates

```text
Reviews/
├── README.md      index + repo settings          tracked
├── items.md       scheduler state                tracked
├── log.md         one row per block              tracked
├── analytics.md   findings                       tracked
├── labs.md        practical evidence             tracked
├── map.md         note status map (generated)    tracked
├── dashboard.md   mastery + CV gate (generated)  tracked
├── dashboard.html local page, one file (generated) optional
├── bank/          questions + answer keys        UNTRACKED
└── sessions/      what was asked and graded      UNTRACKED
```

`bank/` and `sessions/` are untracked on purpose: an answer key in a public repo is a spoiler, and a session record is personal.

## Design rules worth knowing

- **Questions are written when the note is finished**, not when the review starts.
- **The item is scheduled; the variants are not.** One item, 2–3 phrasings.
- **The answer key is a rubric**, and the explanation is regenerated each time from the exact error.
- **Coverage is enforced by a lint**, because an agent can silently skip a section.
- **Every note heading must be covered or explicitly marked `reference only`.**
- **The block does not grow.** If the bank grows past what the block can ask, items wait — they do not compress.

## Documentation

| Document | For |
|---|---|
| [`docs/install.md`](docs/install.md) | install, verify, troubleshoot |
| [`docs/harnesses.md`](docs/harnesses.md) | install in a specific harness, or in one with no skill support |
| [`docs/quickstart.md`](docs/quickstart.md) | a full walkthrough of the first two weeks |
| [`docs/design.md`](docs/design.md) | every decision (D1–D25) with its reason and evidence |
| [`docs/faq.md`](docs/faq.md) | why Markdown, why untracked, why 12 items, why mastery starts near zero |
| [`CHANGELOG.md`](CHANGELOG.md) | what changed and why the first version exists |

## Tests

```bash
python tests/run_tests.py     # 12 checks, no dependencies
```

The suite runs the three scripts against `tests/fixture/` and asserts the numbers. It is also the CI job in `.github/workflows/tests.yml` (Python 3.10 and 3.12).

## What this is not

- **Not Anki.** Cards schedule phrases; these items carry a coverage link, a level and a rubric.
- **Not a course.** It does not teach; it measures what survived from what you already studied.
- **Not automatic.** The agent banks items when a note is finished, and a block is a conversation. The scripts only compute.
- **Not a guarantee.** Nothing prevents forgetting. The system makes forgetting **visible within days**, and names exactly what fell out.

## Status

v1.2.0 — harness-agnostic install, a local HTML dashboard, English-only docs, scripts tested, an Android study repository running on it since 2026-12-14.

## Licence

MIT — see [`LICENSE`](LICENSE).

