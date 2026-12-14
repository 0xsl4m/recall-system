# Reviews — <SUBJECT>

> Rules and design: [`../RECALL-PLAN.md`](../RECALL-PLAN.md) (this repo's contract) and the global `recall` skill (`docs/design.md`). If they disagree, `RECALL-PLAN.md` wins.

Spaced recall for this repository. A finished note becomes a bank of **atomic items**; each item returns on a fixed ladder; every block is measured and logged. The purpose is not to re-read — it is to **retrieve**, find what decayed, and spend the next block exactly there.

## Files

| File | Holds | Tracked |
|---|---|---|
| `README.md` | this index and the repo's settings | yes |
| `items.md` | scheduler state only — the single source of *what is due* | yes |
| `log.md` | one row per block | yes |
| `analytics.md` | findings: what decayed, why, action | yes |
| `labs.md` | practical evidence: attempts, time, hints, reports | yes |
| `map.md` | every note in the repo with a status | yes |
| `dashboard.md` | generated — never hand-edited | yes |
| `bank/<nn>-<slug>.md` | questions + variants + answer keys | **no** (spoilers) |
| `sessions/<date>-block-<n>.md` | what was asked, answered, graded, and how it was explained | **no** (personal) |

The scripts live in the global `recall` skill, so the repository stays Markdown-only.

## The ladder

| Stage | Next review |
|---|---|
| 0 — new or failed | **+1 day** |
| 1 | **+3 days** |
| 2 | **+7 days** |
| 3 | **+14 days** |
| 4 | **+30 days** |
| 5 | **+60 days**, repeating |

| Result | What happens |
|---|---|
| ✅ right answer **and** reason | stage +1, next = today + new gap |
| 🟡 conclusion or reason, not both | stage holds, next = today + 2 |
| ❌ wrong or blank | stage 0, `lapses` +1, next = today + 1 |

**Fragile** (`lapses >= 2`): a single ✅ holds the stage and returns in 2 days; it takes two consecutive ✅ to advance.

## The item

- **Atomic:** one idea. If the answer needs more than a few lines, split it.
- **ID:** `<SUBJECT>-<TOPIC>-<nn>` (e.g. `P1-INT-03`). Stable forever; never renumbered or reused.
- **Level:** `know` (definition/step) · `why` (mechanism) · `do` (procedure) · `transfer` (new case).
- **Variants:** 2–3 phrasings of the same item. The item is scheduled; variants are not.
- **Answer key:** required points + traps + one reference answer. A rubric, not a script.

## Repo settings

```text
subject        <SUBJECT>
notes root     <path/to/notes>
bank naming    <nn>-<slug>.md   (nn = note number)
ID prefix      <P1>             (phase/unit)
new note       8–12 items
legacy note    5–8 items
```

## Where the rules live

Block composition, grading, adaptive explanations, learn vs review, bootstrap, sweeps, the monthly cumulative block, analytics and the CV gate all live in `RECALL-PLAN.md` §1–§10 and in the skill's `docs/design.md`. Do not restate them here — link instead, so there is only one copy to keep correct.
