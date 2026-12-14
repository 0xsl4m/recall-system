# Example bank — one note, two items

Sanitized excerpt. It shows the shape the lint enforces: metadata, a Coverage table that maps **every heading** of the note, and items with a level, three variants and a rubric-style answer key.

```markdown
# 08 — Intent Sharpening

- note: ../../Phase-1-Android-Fundamentals/08-Intent-Sharpening.md
- subject: android
- domain: android.security
- default kind: concept
- banked: 2026-12-14

> Agent-facing. None of this is shown in chat outside a review block.

## Coverage

| Heading in the note | Items | Status |
|---|---|---|
| The three layers | P1-INT-01 | covered |
| Exported: the door | P1-INT-02 | covered |
| Who sends, who receives | — | reference only: vocabulary, not a testable claim |

## P1-INT-01 — three layers, three different questions

- tag: `intents.layers`
- level: `know`
- kind: `concept`
- heading: The three layers

**V1 (explain).** `android:exported`, `<intent-filter>` and `<category>` — which
question does each one answer, and where is each written?

**V2 (scenario).** An activity is `exported="true"` with a filter that declares
`SEND` + `text/plain` and no `DEFAULT`. A colleague says: "it is exported, so any
app reaching it is fine." What exactly is wrong with that sentence?

**V3 (fix).** "The intent is exported, therefore other apps can call it."
Correct the statement.

**Answer key**

- Required points: `exported` is an attribute on the **component**, not on the
  intent — it answers "can another app start this component at all". The filter
  answers "which **implicit** intents does it accept". A category is a condition
  inside the filter. `exported="true"` alone guarantees nothing for an implicit
  intent: action, data and categories must all match.
- Traps: calling `exported` a property of the intent; treating
  `exported="true"` as "any intent will be delivered".
- Reference answer: exported = the door; filter = the conditions; category = one
  clause inside those conditions.
```

## Why each part exists

| Part | If it is missing |
|---|---|
| `- note:`, `subject`, `domain` | the item cannot be joined to the note or the dashboard |
| Coverage table | a section of the note can be skipped and nobody notices |
| `level` | the block over-asks definitions and never asks procedures |
| three variants | the second review asks the same sentence, so you memorise the sentence |
| required points + traps | grading drifts, and the same error is re-explained the same way |

## Row in `items.md`

The scheduler holds one row per item, never one per variant:

```markdown
| P1-INT-01 | intents.layers | 08 | know | 0 | 0 | 2026-12-14 | 2026-12-16 | 2026-12-14 V1 🟡 | 0 |
```
