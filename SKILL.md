---
name: Recall Block
description: Spaced-recall system for any study repository that has a Reviews/ folder. Use at the start of a study session to run a review block ("quiz me", "review block", "what's due"); at the end of a session to turn a finished note into question items ("bank this note", "learn this note"); and to bootstrap the system into a new or legacy repository ("set up recall here"). Also use when the user asks for the dashboard, mastery numbers, or what is due. The Arabic equivalents of those phrases trigger the same three modes.
---

# Recall system

Executable half of the `Reviews/` design. Three modes:

| Mode | Trigger | Does |
|---|---|---|
| **Review** | start of a session, items are due | build a block from `items.md`, ask, grade, teach, write back |
| **Learn** | first pass on a note (new or legacy) | read → bank 5–12 items → lint → encoding check |
| **Bootstrap** | repo has no `Reviews/` yet | discovery → taxonomy → skeleton → map → first learn pass |

Design contract: `docs/design.md` inside this skill, and `RECALL-PLAN.md` in the study repo. **Precedence: the study repo's `RECALL-PLAN.md` → this skill's `docs/design.md` → this file.** If they disagree, follow the repo's plan and fix this file afterwards.

Triggers are language-agnostic: any phrasing that asks to be quizzed, to bank a finished note, or to set the system up maps to the mode above. The questions themselves are asked in the user's language, and the technical terms stay in English.

**Portability.** This file is the only entry point. A harness that loads skills treats this folder as the skill; a harness that only reads an instruction file gets a pointer to this file from `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` or whatever it reads. Nothing here depends on one tool — if a path or a command only exists in OpenCode, Claude Code or Gemini CLI, it belongs in `docs/harnesses.md`, not in this procedure.

## 1. Locate

- Run `scripts/recall_stats.py` first: it tells you bank size, due load, weakest tags and a suggested block. Use `--items <repo>/Reviews/items.md`.
- Read `Reviews/items.md`, the last two rows of `Reviews/log.md`, `Reviews/analytics.md`, and the bank files for the items in the block.
- Subject repos hold one `Reviews/` each; never merge two repos' state. Cross-subject numbers come from exports, not from one shared table.

## 2. Review block

**Pool** = items with `Next <= today`. **Slots** = 12 (10–15 by available time, ~12 min). The bank grows; the block does not.

Fill order:

1. **Failures** — stage 0, last result ❌, oldest `Next` first, max 8.
2. **Partials** — last result 🟡, max 4.
3. **Rotation** — remaining ✅, oldest `Next` first.
4. **Breadth** — swap up to 2 rotation slots for notes not yet in the block, least-recently-reviewed first.

Constraints: no two adjacent items from the same note (unless only one note is due); if the pool spans 3+ notes, the block must touch 3+. If the pool is over ~20, split: failures + partials before the new material, rotation + breadth after it.

Two alternates replace the normal fill:

- **Sweep** (first session of the week): 1 item per note, least-recently-reviewed note first, max 15, max 3 per note.
- **Cumulative** (once a month): 20–30 items mixed across every note and every `level`, plus **one practical task** from `labs.md`. Replaces that week's sweep. Do not let the monthly block become the primary system.

## 3. Ask

- In the user's language (Egyptian Arabic by default), numbered, **no answers, no hints, no "do you remember"**, never yes/no.
- Mix per block: ~40% explain, ~30% scenario, ~20% compare / fix-the-misconception, ~10% transfer to a case never seen.
- **Variant rotation:** never the same variant twice in a row for the same item; at stage 2+ prefer open formats (explain, draw, reconstruct); an item must pass **two different variants** before it can reach stage 5.
- Ask `know` and `why` items in 1–3 lines; `do` items as "walk me through the steps"; `transfer` items as a changed scenario (new package name, new auth flow, new position in the pipeline).
- One item per question. Do not bundle.

## 4. Grade and teach

- **✅** right answer **and** right reason. **🟡** conclusion right and reason missing/wrong (or the reverse). **❌** wrong or blank.
- Strict: "I was about to say it" is ❌. Grade the technical content, not the wording.
- The bank's answer key is a **rubric, not a script**. It has *required points*, *traps*, and one *reference answer*.
- For every miss: name the exact error → give the rule → give a **new representation** (`table`, `analogy`, `scenario`, `diagram`, `code-trace`, `lab`, `writeup`). Read the last sessions to avoid reusing the same representation for the same item.
- Never add a fact that is not in the note or the answer key. If the note is thin or wrong, fix the note first, then the bank.
- Spend words on misses only.

## 5. Write back (same turn as the corrections)

| Result | Stage | Streak | Next | Lapses |
|---|---|---|---|---|
| ✅ | +1, unless fragile (`Lapses >= 2` and `Streak < 1`) → hold | +1 | today + `LADDER[new stage]`; if held, +2 | same |
| 🟡 | same | 0 | today + 2 | same |
| ❌ | 0 | 0 | today + 1 | +1 |

`LADDER = [1, 3, 7, 14, 30, 60]` — the gap is applied **after** the stage changes. Stage 5 repeats every 60 days; it is a cycle, not retirement.

Then:

1. Append `YYYY-MM-DD Vn result` to the item's `History` (comma separated, oldest first).
2. Append one row to `Reviews/log.md`.
3. Write/append `Reviews/sessions/<date>-block-<n>.md`: per item the variant asked, the user's answer (compressed), the grade, and the `repr` used.
4. Update the `Due queue` section of `items.md` with the next three dates.
5. Re-run `scripts/recall_stats.py` and report the numbers.
6. Refresh the local page: run `scripts/build_dashboard.py --items Reviews/items.md --bank Reviews/bank --labs Reviews/labs.md --log Reviews/log.md --out Reviews/dashboard.html`. Mention the path; it is one self-contained HTML file, no server.

## 6. End of a note — banking

Runs when the note is finished, **before** any blog/translation work. The English note is the source of truth.

1. List every `##` and `###` heading of the note.
2. Extract **8–12** atomic items (5–8 for a legacy note). Each heading maps to ≥1 item **or** an explicit `reference only` row.
3. Per item: ID, subject, domain, tag, **level** (`know|why|do|transfer`), kind, 2–3 variants, answer key (required points + traps + reference answer), source heading.
4. Coverage floor: ≥1 `know` and ≥1 `why` per note; ≥1 `do` and ≥1 `transfer` when the note teaches a procedure or an attack. If the note has no `do`/`transfer`, say so in the bank instead of inventing one.
5. Write `Reviews/bank/<nn>-<slug>.md` (format in `templates/bank.md`).
6. Run `scripts/bank_lint.py --bank Reviews/bank --items Reviews/items.md --notes <notes-dir>`; fix until it exits 0.
7. Add the items to `items.md`: stage 0, streak 0, last = today, next = today + 1.
8. **Do not print the questions in chat.** The bank is agent-facing; the user meets a question only inside a block.

## 7. Learn mode (first pass, new or legacy note)

The first pass is **not** a review; grading it would collapse the first 1-day gap.

1. Optional pre-test: 2–3 questions before reading, to activate. Not graded, not scheduled.
2. Read the note fully (and any lab it links). Never bank a note you have not read.
3. Bank 5–8 items (see §6, steps 2–6).
4. Encoding check: 6–8 questions at the end, asked in Egyptian Arabic, **logged as `check` in the session file, never as ✅/🟡/❌** in `items.md`.
5. Items enter at stage 0, due +1 day.
6. Batch: 3–5 notes per learn session; bank 2–3 at a time if quality drops.

## 8. Bootstrap (repo without `Reviews/`)

Never write before the user approves.

**Phase 1 — discovery only, no files written.** Scan the tree (skip `.obsidian`, `.trash`, `Excalidraw`, binaries, `node_modules`). Report: note count, folders, duplicates, non-note files. Propose `subject` + `domains`, a first slice of 3 notes and why, the session plan, and the risks.

**Phase 2 — after approval.** Copy `RECALL-PLAN.md`, create the `Reviews/` skeleton from `templates/`, add the `AGENTS.md` snippet and the `.gitignore` lines. Generate `map.md` with `scripts/map_repo.py` — **the whole repo at once, not incrementally** — marking duplicates. Then run one learn pass.

Statuses in `map.md`: `unmapped` → `mapped` (banked) → `stale` (not reviewed in 30+ days). Duplicates are flagged, never banked twice. The old index file is never trusted for paths; the filesystem is.

## 9. Practical track

`Reviews/labs.md` records what cards cannot: a lab is `watch → reconstruct from memory → run it → change one variable → short report`. Per attempt: date, lab, level, time, hints, reproduced?, explained?, report link, verdict. A topic is never CV-claimable on cards alone; it needs `do`/`transfer` evidence plus one pass in a changed environment.

## 10. Analytics and dashboard

- After every third block, or when a tag reaches 3 misses: append a dated finding to `analytics.md` — what decayed, likely cause, action.
- Tag under 50% across two blocks = representation problem, not memory problem. Rewrite the representation, do not lengthen the text.
- `dashboard.md` is generated (`recall_stats.py --dashboard`), never hand-written: mastery per domain, weakest tags, stale notes, lab/tool matrix, CV readiness.
- Mastery = `100 * Σ(w·s·c)/Σw`, `s = stage/5`, `c = min(1, attempts/3)·(0.7 + 0.3·recent_rate)`, `w = 1` for know/why and `1.5` for do/transfer.

## Guardrails

- Never reveal an answer key before the block is answered.
- Never grow a block past 15; overdue items wait.
- Never skip failures to make the score look better.
- Never renumber IDs; never reuse an ID for a different idea.
- Never modify the study notes from this skill — propose the fix instead.
- Never put `Reviews/` inside a phase folder, number it `NN-`, or list it in roadmap READMEs.
- Never bank a note that was not read in this session.
- Never fetch, guess or invent a fact to fill a bank; an unknown is `reference only` or a question for the user.
- Keep the bank and the session records **untracked** in public repos (spoilers); state, log, analytics, labs, map, dashboard and the plan stay tracked.
