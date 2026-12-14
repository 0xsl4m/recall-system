# FAQ

## Which harnesses does it work with?

Any of them. The package is a folder with `SKILL.md` at its root, which is the open Agent Skills layout — the same file works in Claude Code, OpenCode, Gemini CLI, Codex, Cursor, Copilot, Cline or Aider. Harnesses that load skills read the folder directly; harnesses that only read an instruction file get one line pointing at `SKILL.md`. The exact paths, the copy commands, and the no-loader fallback are in [harnesses.md](harnesses.md).

## Is this Anki?

No, and it is not trying to be. Anki schedules cards; this schedules **items that have a coverage link, a knowledge level, and a rubric**. The point is not to remember a card, it is to prove you can explain a mechanism, walk a procedure, and transfer it to a case you have not seen.

At ~500 items, or when the manual stage arithmetic becomes a chore, the design includes a migration to FSRS — the scheduler Anki uses — while keeping the bank and the coverage map. See `docs/design.md` §10.

## Why not just use Anki from day one?

Because Anki cannot tell you that **section 5 of note 09 was never asked**. Coverage is the feature that matters most when the source material is 300+ notes written over a year: an LLM can silently skip a section, and without a checklist nobody notices. The lint is the part Anki does not have.

## Why is the bank untracked?

Two reasons: an answer key in a public repository is a spoiler, and a session record contains your mistakes in your own words. The scheduler state, the log, the analytics, the map and the dashboard are tracked, so a lost machine costs you the questions, not the measurement.

## Why 10–15 items and not everything due?

Attention is the constraint. A 30-item block is not a better review, it is a review you will skip. Overdue items wait in a priority order that puts failures first, so the thing that actually decays is never the thing that waits.

## Why does the block not cover every note?

Coverage is a property of the **ladder plus the weekly sweep**, not of an even split. Early on, when everything is stage 0–1, a block naturally covers the last one or two notes. A month later most items sit at 14/30/60 days, so one block touches four or five notes, and the sweep guarantees the old ones appear.

## Can I use it without an AI agent?

Partly. The scripts work standalone: `recall_stats.py` tells you what is due and suggests a block; `bank_lint.py` validates a bank you wrote by hand. What you lose is the adaptive explanation and the question generation. The data model still works — the bank is readable Markdown.

## Does it work for non-technical subjects?

Yes. Nothing in the schema is specific to security: `level` is `know/why/do/transfer`, not "exploit". The only assumption is that the subject has notes and that recall is worth measuring.

## My notes have no headings. What happens?

The bootstrap either proposes a split (turning the file into sections) or treats the file as one topic with an explicit checklist in Coverage. The lint still applies: every Coverage row must map to a real heading, or the file is declared single-topic with `reference only` rows for the parts that are not testable.

## What if I disagree with a grade?

Fix the record, not the memory. Edit the item's `History`, `Stage`, `Streak`, `Lapses` and `Next` in `items.md`, and note the correction in the session file. The log is a record, not a verdict — but a wrong grade that stays wrong corrupts the analytics, so correct it the same day.

## How do I change the ladder?

Edit `LADDER` in `scripts/recall_stats.py` and the table in `docs/design.md` §7 and in the repo's `RECALL-PLAN.md`. Nothing else reads the gaps; the items carry dates, not intervals.

## How do I add a second subject to the same repo?

Add a `subject` value to the bank metadata and a domain per subject, keep one `Reviews/` and one ladder so the numbers stay comparable, and use a distinct ID prefix (`P1-` for phase 1, `W-` for web). Two repos stay separate on purpose: one `Reviews/` per repository.

## Why does mastery show 1–2% for weeks?

Mastery is stage-weighted: `s = stage/5`. At stage 0 an item contributes nothing no matter how well you answered it today, because stage measures how long the memory has survived, not how good today felt. It climbs as items pass the 3-day, 7-day and 14-day rungs. Expect it to look flat for the first two weeks and then move.

## Is my data sent anywhere?

No. The scripts read and write local Markdown files with the standard library. There is no network call in any script.

## Can two agents use the same repo?

They can, but not at the same time. The files are the state; two writers will overwrite each other. Run one session at a time per repository.

## What happens at stage 5?

It is a 60-day cycle, not retirement. The item keeps returning, and the monthly cumulative block samples it again with a mixed set. Nothing leaves the bank unless you delete it deliberately.
