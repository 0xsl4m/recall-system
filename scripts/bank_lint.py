#!/usr/bin/env python3
"""Coverage and structure lint for Reviews/bank/*.md.

Usage:
    python bank_lint.py --bank Reviews/bank [--items Reviews/items.md]
                        [--notes PATH] [--strict-levels] [--json]

Checks every bank file for:
  - metadata: note, subject, domain
  - a `## Coverage` table
  - items shaped as `## <ID> — <title>` with tag, level, kind, heading
  - at least two variants and an answer key with required points + traps
  - duplicate IDs (inside a file and across the bank)
  - IDs present in items.md but missing from the bank, and the reverse
  - with --notes: every heading of the source note appears in Coverage,
    and every Coverage row matches a real heading

Exit code 0 = clean or warnings only. 1 = at least one error.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

LEVELS = {"know", "why", "do", "transfer"}
KINDS = {"concept", "mechanism", "procedure", "tool", "attack", "defense"}


def norm(text: str) -> str:
    text = re.sub(r"[`*_#|]", "", text)
    text = text.lower().strip()
    text = re.sub(r"[^\w\s\u0600-\u06FF-]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def headings(note: Path) -> list[str]:
    out = []
    for line in note.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(##|###)\s+(.*)$", line)
        if m:
            out.append(m.group(2).strip())
    return out


def parse(path: Path, errors: list, warnings: list) -> dict:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    name = path.name

    meta = {}
    for line in lines:
        m = re.match(r"^-\s*(note|subject|domain|default kind|banked):\s*(.+)$", line.strip())
        if m:
            meta[m.group(1).lower()] = m.group(2).strip()
    for key in ("note", "subject", "domain"):
        if key not in meta:
            errors.append(f"{name}: missing metadata `- {key}:`")

    has_coverage = any(re.match(r"^##\s+Coverage", l) for l in lines)
    if not has_coverage:
        errors.append(f"{name}: missing `## Coverage` section")

    coverage: list[str] = []
    in_cov = False
    for line in lines:
        if re.match(r"^##\s+Coverage", line):
            in_cov = True
            continue
        if in_cov and line.startswith("## "):
            break
        if in_cov and line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and cells[0] and "Heading" not in cells[0] and "---" not in cells[0]:
                coverage.append(cells[0])

    items = []
    current = None
    for line in lines:
        m = re.match(r"^##\s+([A-Za-z0-9]+-[A-Za-z0-9]+-\d+)\s*[—–-]\s*(.+)$", line)
        if m:
            current = {"id": m.group(1), "title": m.group(2).strip(), "fields": {}, "variants": 0,
                       "answer": False, "required": False, "traps": False}
            items.append(current)
            continue
        if line.startswith("## ") and not m:
            current = None
            continue
        if current is None:
            continue
        stripped = line.strip()
        fm = re.match(r"^-\s*(tag|level|kind|heading):\s*(.+?)\s*$", stripped)
        if fm:
            current["fields"][fm.group(1).lower()] = fm.group(2).strip().strip("`").strip()
        if re.match(r"^\*\*V\d", stripped):
            current["variants"] += 1
        if stripped.startswith("**Answer key**"):
            current["answer"] = True
        low = stripped.lower()
        if low.startswith("- required points") or "required points:" in low:
            current["required"] = True
        if low.startswith("- traps") or "traps:" in low:
            current["traps"] = True

    if not items:
        errors.append(f"{name}: no items found (expected `## <ID> — <title>`)")

    for item in items:
        iid = item["id"]
        for key in ("tag", "level", "kind", "heading"):
            if key not in item["fields"]:
                errors.append(f"{name}: {iid} missing `- {key}:`")
        level = item["fields"].get("level", "")
        if level and level not in LEVELS:
            errors.append(f"{name}: {iid} has invalid level `{level}`")
        kind = item["fields"].get("kind", "")
        if kind and kind not in KINDS:
            errors.append(f"{name}: {iid} has invalid kind `{kind}`")
        if item["variants"] < 2:
            errors.append(f"{name}: {iid} has {item['variants']} variant(s), needs at least 2")
        if not item["answer"] or not item["required"] or not item["traps"]:
            errors.append(f"{name}: {iid} needs an answer key with required points and traps")

    levels = Counter(i["fields"].get("level", "") for i in items)
    if items and levels["know"] == 0:
        warnings.append(f"{name}: no `know` item")
    if items and levels["why"] == 0:
        warnings.append(f"{name}: no `why` item")
    if items and levels["do"] == 0 and levels["transfer"] == 0:
        warnings.append(f"{name}: no `do`/`transfer` item (fine only for pure reference notes)")

    note_value = meta.get("note", "")
    note_path = None
    if note_value and not note_value.startswith("http"):
        candidate = (path.parent / note_value).resolve()
        note_path = candidate if candidate.exists() else None

    return {
        "file": name,
        "meta": meta,
        "coverage": coverage,
        "items": items,
        "note_path": str(note_path) if note_path else None,
        "note_missing": bool(note_value) and note_path is None,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bank", default="Reviews/bank")
    parser.add_argument("--items", default=None)
    parser.add_argument("--notes", default=None, help="fallback directory for note files")
    parser.add_argument("--strict-levels", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

    bank_dir = Path(args.bank)
    if not bank_dir.is_dir():
        print(f"bank directory not found: {bank_dir}")
        return 1

    errors: list[str] = []
    warnings: list[str] = []
    parsed = []
    for path in sorted(bank_dir.glob("*.md")):
        parsed.append(parse(path, errors, warnings))

    all_ids = [i["id"] for p in parsed for i in p["items"]]
    dupes = [i for i, c in Counter(all_ids).items() if c > 1]
    if dupes:
        errors.append("duplicate IDs across the bank: " + ", ".join(sorted(dupes)))

    for p in parsed:
        if p["note_missing"]:
            fallback = None
            if args.notes:
                value = p["meta"].get("note", "")
                fallback = Path(args.notes) / Path(value).name
            if fallback and fallback.exists():
                p["note_path"] = str(fallback)
            else:
                warnings.append(f"{p['file']}: note file not found ({p['meta'].get('note', '')})")
                continue
        if not p["note_path"]:
            continue
        note = Path(p["note_path"])
        real = headings(note)
        covered = {norm(c) for c in p["coverage"]}
        missing = [h for h in real if norm(h) not in covered]
        if missing:
            errors.append(f"{p['file']}: headings not in Coverage: " + " · ".join(missing))
        known = {norm(h) for h in real}
        extra = [c for c in p["coverage"] if norm(c) not in known]
        if extra:
            warnings.append(f"{p['file']}: Coverage rows that match no heading: " + " · ".join(extra))
        for item in p["items"]:
            h = item["fields"].get("heading", "")
            if h and norm(h) not in known:
                errors.append(f"{p['file']}: {item['id']} points at a heading that does not exist: `{h}`")

    items_ids: set[str] = set()
    if args.items and Path(args.items).exists():
        for line in Path(args.items).read_text(encoding="utf-8").splitlines():
            m = re.match(r"^\|\s*([A-Za-z0-9]+-[A-Za-z0-9]+-\d+)\s*\|", line)
            if m:
                items_ids.add(m.group(1))
        bank_ids = set(all_ids)
        only_bank = sorted(bank_ids - items_ids)
        only_items = sorted(items_ids - bank_ids)
        if only_bank:
            errors.append("in the bank but not in items.md: " + ", ".join(only_bank))
        if only_items:
            errors.append("in items.md but not in the bank: " + ", ".join(only_items))

    if args.json:
        print(json.dumps(
            {
                "files": len(parsed),
                "items": len(all_ids),
                "errors": errors,
                "warnings": warnings,
            },
            ensure_ascii=False,
            indent=2,
        ))
        return 1 if errors else 0

    print(f"Bank lint: {len(parsed)} file(s), {len(all_ids)} item(s)")
    for p in parsed:
        print(f"  {p['file']:<32} {len(p['items'])} item(s), {len(p['coverage'])} coverage row(s)")
    print()
    if errors:
        print(f"ERRORS ({len(errors)}):")
        for e in errors:
            print(f"  - {e}")
    if warnings:
        print(f"WARNINGS ({len(warnings)}):")
        for w in warnings:
            print(f"  - {w}")
    if not errors and not warnings:
        print("clean")
    print()
    print("FAIL" if errors else "OK")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
