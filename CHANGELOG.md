# Changelog

## v1.2.0 — 2026-12-14

**Local dashboard**

- **`scripts/build_dashboard.py`** — renders the whole state as one self-contained HTML page: no server, no JavaScript, no network. Opens straight from the filesystem and prints to PDF.
- **Sections**: headline numbers, mastery by domain, knowledge level mix, stage ladder, 14-day due load, weakest tags, suggested block, due queue, practical track (attempts, or the pending tasks when there are none), recent blocks.
- **`recall_stats.py --json`** now carries the stage and level distributions, repeat offenders, the full item list, the labs tables and the block log, plus a `--log` flag. The HTML has one source of numbers.
- **`templates/Reviews-README.md`** documents the page and the command that builds it.
- **Tests**: a fixture build of the page, now 12 checks.

## v1.1.0 — 2026-12-14

Harness-agnostic install.

- **`docs/harnesses.md`** — one page for every harness: Claude Code, OpenCode, Gemini CLI, Codex, Cursor, Copilot, Cline, Windsurf, Aider, and any harness on the open `.agents/skills` standard. Includes the paste-to-agent install prompt, the copy commands, the no-loader (vendor into the repo) fallback, verification and uninstall.
- **`README.md`** — install rewritten around three methods: ask the agent, copy the folder, vendor it. The OpenCode-only paths are gone from the front page.
- **`docs/install.md`** — restructured around the same three methods, with troubleshooting for scope problems (user-level vs project-level) instead of only OpenCode's.
- **`SKILL.md`** — states that it is the only entry point and that tool-specific paths belong in the harness doc; trigger phrases are language-agnostic and the examples are English.
- **`templates/AGENTS-snippet.md`** — no longer assumes a global install; points at `SKILL.md` or `skills/recall/SKILL.md`.
- **Docs are English-only** — the Arabic example prompts were removed from the README, install and quickstart.

## v1.0.0 — 2026-12-14

First public release.

**Design**

- Atomic items with a stable ID, a tag, a knowledge level (`know` / `why` / `do` / `transfer`) and a coverage link back to the note heading.
- Ladder of 1 / 3 / 7 / 14 / 30 / 60 days; ✅ advances, 🟡 holds at 2 days, ❌ resets to 1 day and increments lapses.
- Fragile items (2+ lapses) need two consecutive ✅ to advance.
- Block of 10–15 items, filled by failures → partials → rotation → breadth, with no two adjacent items from the same note.
- Weekly sweep (one item per note) and a monthly cumulative block (20–30 mixed items plus one practical task).
- Questions are generated when the note is finished, not when the review starts; the item is scheduled, the variants are not.
- The answer key is a rubric (required points + traps), and the explanation at review time is regenerated from the exact error, with the representation logged.
- Practical track (`labs.md`) because cards do not prove that a procedure can be executed.
- Coverage manifest per note, enforced by a lint.

**Scripts**

- `recall_stats.py` — due load, stage and level distribution, accuracy per tag and level, repeat offenders, stale notes, suggested block (normal / sweep / cumulative), generated dashboard.
- `bank_lint.py` — metadata, coverage against the note's real headings, variant and answer-key checks, duplicate IDs, `items.md` ↔ bank consistency.
- `map_repo.py` — filesystem note map with domain inference, duplicate candidates, and generated / stale statuses.

**Templates**

- Nine Markdown files for a `Reviews/` directory, plus an `AGENTS.md` snippet and the `.gitignore` lines.

**Docs**

- `docs/design.md` — the full design with D1–D25 and the evidence base.
- `docs/install.md` — install, verify, troubleshoot.
- `docs/quickstart.md` — the first two weeks.
- `docs/faq.md` — why Markdown, why untracked, why 12 items, and the rest.

**Tests**

- `tests/run_tests.py` — nine checks against a fixture repo, no dependencies.

## v0.1 — 2026-12-13 (private)

Manual system with 15 items, one block, one log. Ran 3–4 days after the lesson instead of 1: 5 ✅, 6 🟡, 4 ❌, and all three items about the DEX pipeline came back blank. That block is the reason coverage, representation logging and the note-time banking rule exist.
