# Recall system — design

Subject-agnostic design for a spaced-recall layer that sits beside a study repository. This is the reference document; each study repo keeps its own `RECALL-PLAN.md`, which may add local decisions but must not contradict this one.

Version: **v4** (2026-12-14).

## 0. One paragraph

Every note becomes a bank of **atomic items**. Each item has an ID, a tag, a **knowledge level**, a coverage link back to the note heading, a canonical answer key, and 2–3 question variants. A scheduler (`items.md`) decides what is due; 10–15 items run at the start of each study session; every grade updates the item and the log. A practical track (`labs.md`) records lab attempts and report quality, because retrieval cards alone do not prove you can do the task. A generated dashboard turns the state into mastery per domain, feeding a future CV. The bank and the session records stay local; the rules, state, log, analytics, labs, map and the plan are tracked.

## 1. Decisions

| # | Decision | Why |
|---|---|---|
| D1 | Review block at the **start** of a session, before new material | retrieval before re-encoding; protects old material |
| D2 | 10–15 items per block, ~12 minutes; the bank grows, the block does not | attention is the constraint, not content |
| D3 | Atomic items, 8–12 per new note (5–8 for legacy), plus one item per heading | one idea per item; coverage is measurable |
| D4 | Ladder **1 / 3 / 7 / 14 / 30 / 60** days; ✅ advances, 🟡 +2, ❌ resets to +1; **monthly cumulative block** | matches the spacing evidence and still expands |
| D5 | Fragile item (`lapses >= 2`) needs **two consecutive ✅** | approximates FSRS difficulty without the math |
| D6 | Fill order: failures → partials → rotation → breadth; no two adjacent items from the same note | mastery first, coverage second, interleaving always |
| D7 | **Questions are generated at note-completion time**, not at review time | fresh context, better questions; generating is itself encoding |
| D8 | One bank file per note; the item is the scheduling unit, variants are not | avoids bank inflation and phrase-memorisation |
| D9 | IDs are the key; question text is the display (`P1-INT-03` / `/V2`) | stable references for state, logs, analytics, dashboard |
| D10 | The bank stores a **canonical answer key**; the review answer is **adaptive** | fixed facts, fresh wording: no phrase-memorisation, no drift |
| D11 | Coverage manifest from the note's own headings; lint fails on an unmapped heading | an LLM can silently skip a section; the checklist makes it visible |
| D12 | Bank + session records **untracked**; rules, state, log, analytics, labs, map, dashboard, plan tracked | spoiler protection + personal data; repo stays useful |
| D13 | One `Reviews/` per subject repo, one shared schema, one generic skill | data lives next to the notes; tooling is shared |
| D14 | Migrate to FSRS at ~500 items; log every grade now | grade history is the raw material for the migration |
| D15 | This design is the source of truth; change it before changing the files | no reliance on agent context |
| D16 | Legacy onboarding has two modes: **learn** and **review**, never mixed | the first pass is not a review; mixing corrupts the ladder |
| D17 | Legacy notes: 5–8 items, 3–5 notes per learn session | coverage of a large vault beats exhaustiveness per note |
| D18 | `map.md` generated from the filesystem, never from an old index; duplicates flagged | the old index drifts; the vault has duplicates |
| D19 | A same-session **encoding check** (5–8 questions) after reading; not graded | the testing effect without collapsing the first 1-day gap |
| D20 | Every item has a **level**: `know`, `why`, `do`, `transfer` | "I recognise it" ≠ "I can explain it" ≠ "I can do it" ≠ "I can transfer it" |
| D21 | Each note: ≥1 `know` and ≥1 `why`; applied notes: ≥1 `do` and ≥1 `transfer` | a topic is not covered by definitions alone |
| D22 | Practical track `labs.md`: watch → reconstruct → lab → change a variable → report | procedures need performance feedback, not cards |
| D23 | Monthly **cumulative** block: 20–30 mixed items + one practical task | a monthly review is a sweep, not the primary system |
| D24 | Every miss becomes a **trap** or a new **variant**, not a separate notebook | the error becomes the next question |
| D25 | Ships as a standalone repo (skill + templates + scripts + docs); study repos hold only `Reviews/` + a contract | repo-agnostic and shareable |

## 2. Layout

```text
RECALL-PLAN.md                  design + decisions for this repo (tracked)
Reviews/
├── README.md                   index and repo settings (tracked)
├── items.md                    scheduler state only (tracked)
├── log.md                      one row per block (tracked)
├── analytics.md                findings (tracked)
├── labs.md                     practical evidence (tracked)
├── map.md                      every note with a status (tracked, generated)
├── dashboard.md                generated, never hand-edited (tracked)
├── dashboard.html              the local page (generated, optional)
├── bank/                       UNTRACKED — one file per note
│   └── 08-intent-sharpening.md
└── sessions/                   UNTRACKED — one file per block
    └── 2026-12-14-block-1.md
```

Enforced in `.gitignore`. If a file contains a question, an answer or a personal explanation, it is untracked.

## 3. Item model

```text
ID              P1-INT-03                 stable, never renumbered
Subject         android
Domain          android.security
Tag             intents.categories        topic.subtopic
Note            08
Level           know | why | do | transfer
Kind            concept | mechanism | procedure | tool | attack | defense
Evidence        note | lab | ctf | project | real-target
Stage           0–5
Streak          consecutive ✅
Lapses          ❌ count
Last / Next     dates
History         "2026-12-14 V1 🟡, 2026-12-16 V2 ✅"
Variants        V1 explain · V2 scenario · V3 compare / reconstruct
Answer key      required points + traps + one reference answer
```

Rules:

- The **item** is atomic; the **variant** is a phrasing. One item, 2–3 variants, one schedule.
- `know`/`why` items are answered in 1–5 lines. `do` items describe a procedure. `transfer` items are cases that were not in the note.
- An item without an answer key and two variants is invalid; the lint rejects it.
- Metadata lives in the bank; `items.md` keeps the scheduler columns plus `Level` (needed by the block mix and the stats). The dashboard joins the rest.

## 4. Note completion — generation time

Runs at the end of a session, after the note is finished and before any translation:

1. List every `##` and `###` heading.
2. Extract 8–12 atomic items (5–8 legacy). Each heading maps to ≥1 item **or** an explicit `reference only`.
3. Per item: ID, subject, domain, tag, level, kind, 2–3 variants, answer key (required points + traps + reference answer), linked heading.
4. Write `Reviews/bank/<nn>-<slug>.md` with a `Coverage` table at the top.
5. Run `bank_lint.py`: unmapped headings, items without a heading, missing variants/answer/level, duplicate IDs, items.md↔bank mismatch.
6. Add the items: stage 0, streak 0, last = today, next = today + 1.
7. **Do not show the questions in chat.** The bank is agent-facing; the user meets a question only inside a block.

The note is the source of truth; a translation is derived and not banked separately.

## 5. Review block — retrieval time

1. Build from `items.md` by D6; sweep on the first session of the week; cumulative once a month.
2. Ask in the user's language, numbered, no answers, no hints. Mix ~40% explain, ~30% scenario, ~20% compare, ~10% transfer.
3. **Variant rotation:** never the same variant twice in a row; at stage 2+ prefer open formats; every item passes two different variants before stage 5.
4. Grade ✅ / 🟡 / ❌ against the rubric, strictly.
5. Explain adaptively (D10), log the representation, update `items.md`, `log.md`, the session record and `analytics.md`.
6. Run `recall_stats.py` and report the numbers.

## 6. Grading and adaptive answers

The answer key is **not a script to paste**:

- **Required points** — the facts that must appear; missing one is 🟡 at best.
- **Traps** — the specific confusions that produce a wrong answer.
- **One reference answer** — a model, not a template.

At review time:

- Grade against the required points, not the wording.
- Name the exact error, give the rule, then a **new representation** (table, analogy, scenario, diagram, code trace, lab).
- Never reuse the same representation for the same item twice in a row.
- Never introduce a fact that is not in the note or the answer key. If the note is thin, fix the note first.
- Record `repr`. A repeat offender is repaired by a new representation, not a longer paragraph.

This is also the experiment for *"which representation works for me?"*: compare the next result per `repr`. Small samples are hypotheses, not proof.

## 7. Scheduling

- Ladder 0→5 with gaps **1 / 3 / 7 / 14 / 30 / 60**.
- ✅ advances (unless fragile), 🟡 holds at +2, ❌ resets to 0 at +1.
- Fill: failures (max 8) → partials (max 4) → rotation (oldest) → breadth (unrepresented notes).
- Over ~20 due: split before/after the new material.
- Weekly sweep replaces the normal block; monthly cumulative replaces the sweep that week.
- Capacity ≈ bank size / average gap items per day. At ~300 items the block saturates — merge duplicates instead of growing the block.
- Stage 5 is a 60-day cycle, not retirement.

## 8. Analytics, dashboard, CV

```text
subject   android · web · api · cloud · tooling
domain    android.fundamentals · web.owasp · api.auth …
tag       topic.subtopic
level     know · why · do · transfer
kind      concept · mechanism · procedure · tool · attack · defense
evidence  note · lab · ctf · project · real-target
```

Metrics: accuracy per tag, domain, level and stage; per variant and per representation; repeat offenders; stale notes (>30 days); lab time, hints, reproducibility, report quality; false positives / negatives.

`dashboard.md` is generated for the repository; `dashboard.html` is the same numbers as one self-contained page — no server, no JavaScript, no network — for a human to open or print.

Draft mastery:

```text
mastery = 100 * Σ(w · s · c) / Σw
s = stage / 5
c = min(1, attempts / 3) · (0.7 + 0.3 · success_rate)
w = 1 for know/why, 1.5 for do/transfer
```

CV gate: `know` + `why` + `do` + `transfer` evidence, mastery ≥ 70%, and one `pass-changed` lab.

## 9. Multi-repo and bootstrap

- One `Reviews/` per subject repo. The skill detects `Reviews/items.md`; each repo gets a contract paragraph in `AGENTS.md`.
- Cross-subject aggregation is a later thin layer (a `career/` repo reading exports). Do not centralise live data.
- **Bootstrap:** discovery (read-only) → taxonomy + `map.md` → skeleton → first learn pass. Never rewrite existing notes.
- **Legacy:** `map.md` statuses `unmapped → mapped → stale`; duplicates flagged, never banked twice; items carry `legacy: true` and cannot earn CV credit until a lab/ctf pass.
- Notes without headings: propose a split or treat as one topic with an explicit checklist.

### 9.1 Learn mode

| Mode | When | What happens | Ladder |
|---|---|---|---|
| **Learn** | first pass on a note | read → bank → lint → encoding check | stage 0, due +1; same-day questions are **not** graded |
| **Review** | any later session | due items only | grades update the ladder |

Per note: optional pre-test 2–3 (activation) → read → bank 5–8 → lint → 5–8 encoding questions → stage 0, due +1.

Batch 3–5 notes; bank 2–3 at a time if quality drops.

### 9.2 First session in a new repo

1. Discovery only: tree, note count, folders, duplicates, non-note files.
2. Propose subject + domains, a first slice of 3 notes, the session plan, the risks.
3. Wait for approval.
4. Copy `RECALL-PLAN.md`, create the skeleton, add the `AGENTS.md` snippet and `.gitignore` lines.
5. Generate `map.md` for the **whole repo at once**.
6. Run the learn pass, lint, encoding check.
7. Report: banked, coverage, due, next slice.

## 10. FSRS migration

FSRS models **Difficulty**, **Stability** (days for recall probability to fall 100% → 90%) and **Retrievability** (probability now), and schedules when predicted recall hits the target (default 90%).

The manual system approximates it: stage ≈ stability, lapses ≈ difficulty, streak ≈ relearning gate. The migration needs per-item grade history — which is why every grade is logged from day one. Threshold: ~500 items, or when manual arithmetic becomes the bottleneck. Path: export `items.md` + bank metadata, run FSRS (Anki deck per domain or a local script), keep the bank and the plan as the source of truth.

## 11. Tracking policy

Tracked: the plan, `README.md`, `items.md`, `log.md`, `analytics.md`, `labs.md`, `map.md`, `dashboard.md`.

Untracked: `bank/`, `sessions/`, `questions/` (legacy).

Reason: question banks and answer keys are spoilers; session records are personal. State and design are shareable and must survive a lost machine.

## 12. Evidence base

| Rule | Evidence |
|---|---|
| Test, don't re-read | Roediger & Karpicke 2006; Karpicke & Blunt 2011; Adesope et al. 2017 meta-analysis |
| Space the reviews | Cepeda et al. 2006, 2008 — the best gap grows with the retention horizon |
| Expand the gaps | Leitner; SM-2; expanding intervals beat fixed ones |
| Mix the topics | Rohrer & Taylor 2007; interleaving improves discrimination and transfer |
| Same-session retrieval | testing effect without a second massed session (D19) |
| Per-item difficulty | FSRS — hard items earn stability slowly |
| Four knowledge types | direct · causal · procedural · transfer; cards cover the first two |
| Practical loop | deliberate practice (Ericsson 2008): focused task, immediate feedback, repetition |
| Lab metrics | time, hints, reproducibility, evidence — not the flag |
| Monthly cumulative | a sweep, never the primary system |
