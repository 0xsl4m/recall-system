# Quickstart

A complete walkthrough of the first two weeks, using a hypothetical repo about HTTP.

## Day 0 — bootstrap

You say:

> Set up the recall system in this repository.

The agent scans `notes/` and reports:

```text
Notes: 42 markdown files
Folders: 01-basics (12), 02-auth (9), 03-attacks (21)
Duplicates: "sessions.md" and "Session Handling.md" (same size, overlapping titles)
Proposed subject: web
Proposed domains: web.basics, web.auth, web.attacks
First slice: 01-basics/01-http.md, 01-basics/02-status-codes.md, 01-basics/03-headers.md
```

You approve. It creates `Reviews/`, generates `map.md` for **all 42 notes at once** (status `unmapped`), and starts the learn pass on the first slice.

## Day 0 — learn pass, per note

1. Optional pre-test: 2–3 questions before reading, to activate. Not graded.
2. It reads the note.
3. It banks **5–8 items** into `Reviews/bank/01-http.md`, with a Coverage table and, per item, a `level`, 2–3 variants and an answer key.
4. It runs `bank_lint.py`. If a heading of the note is missing from Coverage, the lint fails and the item is added.
5. It asks **6–8 encoding questions** and logs them as `check` — they do not change the ladder.
6. The items enter `items.md` at stage 0, due **+1 day**.

You see the questions, not the bank. The bank is the agent's answer key.

## Day 1 — first real block

At the start of the session, before anything new:

```text
Due: 19 items (from three notes)
Block: 12 items · failures first · no two from the same note
```

The agent asks them one by one in Arabic, no hints. You answer from memory. Then it grades:

| Result | What it means | Ladder |
|---|---|---|
| ✅ | right answer and right reason | stage +1 |
| 🟡 | conclusion or reason, but not both | stage holds, +2 days |
| ❌ | wrong or blank | stage 0, +1 day, `lapses` +1 |

For each miss it names the exact error, gives the rule, and gives a **new representation** — a table, an analogy, a scenario — not the same paragraph again.

Then it writes back: `items.md`, `log.md`, and a session file with the variant asked and the representation used.

## Day 2 — new material

The same loop: a 12-minute block of whatever is due, then the new lesson, then bank the finished note.

The block does not grow. If 30 items are due, 12 are asked and the rest wait in priority order.

## Week 1 — the sweep

The first session of the week replaces the normal block with a **sweep**: one item per note, least-recently-reviewed note first, max 15. This catches notes the ladder has pushed out to 30 or 60 days.

## Month 1 — the cumulative block

Once a month the block becomes **20–30 mixed items** across every note and every level, plus **one practical task** from `labs.md`. It replaces that week's sweep.

## What good looks like

| Signal | Reading |
|---|---|
| 80–85% correct | the gaps are right |
| above 90% twice in a row | the gaps are too short — move up a rung earlier |
| below 60% | the gap was too long — repeat the previous rung |
| a tag under 50% over two blocks | a representation problem, not a memory problem |
| an item with 2+ lapses | fragile: a new representation, not more reviews |

## Commands you will actually use

```bash
# what is due, weakest tags, suggested block, dashboard
python scripts/recall_stats.py --items Reviews/items.md --bank Reviews/bank \
       --labs Reviews/labs.md --dashboard Reviews/dashboard.md

# weekly sweep instead of the normal block
python scripts/recall_stats.py --items Reviews/items.md --mode sweep

# monthly mixed block
python scripts/recall_stats.py --items Reviews/items.md --mode cumulative

# validate the banks after banking a note
python scripts/bank_lint.py --bank Reviews/bank --items Reviews/items.md

# regenerate the note map (preserves statuses and review dates)
python scripts/map_repo.py --root . --subject web --out Reviews/map.md \
       --bank Reviews/bank --items Reviews/items.md --exclude "README.md"

# the local page: one file, opens from disk
python scripts/build_dashboard.py --items Reviews/items.md --bank Reviews/bank \
       --labs Reviews/labs.md --log Reviews/log.md --out Reviews/dashboard.html --open
```
