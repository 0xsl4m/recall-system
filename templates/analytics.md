# Analytics

What the data says. Updated after every third block, when a tag reaches 3 misses, and once a month regardless.

## What to compute

| Metric | How | What it tells you |
|---|---|---|
| Tag accuracy | ✅ / attempts per tag | content that is not sticking |
| Level accuracy | ✅ rate per `know/why/do/transfer` | whether the gap is knowledge or application |
| Stage accuracy | ✅ rate at stage 1, 2, 3… | whether the ladder gaps are calibrated |
| Variant accuracy | ✅ rate per V1/V2/V3 | phrases that only work one way = memorised wording |
| Representation | ✅ rate after each `repr` | which explanation shape works for you |
| Repeat offenders | `lapses >= 2` | needs a new representation, not more reviews |
| Stale notes | last review > 30 days | silent rot |
| Lab metrics | time, hints, reproduced, report | performance, not recognition |

## Findings

<!-- ### YYYY-MM-DD — after Block N
- **Held:** ...
- **Broke:** ...
- **Weakest tag:** ...
- **Action:** ...
-->

## Thresholds

- Tag under 50% over two blocks → change the representation (table, diagram, scenario), not the wording.
- Stage 2 (7-day) accuracy under 60% → repeat the 3-day rung once.
- Stage 1 (3-day) accuracy above 90% twice → use the 7-day rung early.
- Block accuracy above 90% twice in a row → intervals are too short; move up a rung.
- Block accuracy below 60% → the gap was too long; repeat the previous rung.
