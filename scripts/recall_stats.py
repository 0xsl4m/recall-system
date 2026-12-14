#!/usr/bin/env python3
"""Stats, block suggestion and dashboard for the Reviews/ spaced-recall system.

Usage:
    python recall_stats.py [--items PATH] [--bank DIR] [--labs PATH]
                           [--today YYYY-MM-DD] [--mode normal|sweep|cumulative]
                           [--dashboard PATH] [--json]

Reads the scheduler table in Reviews/items.md and prints:
  - bank size, due today, overdue, next-7-day load
  - the due queue with stage / level / lapses
  - stage and level distribution
  - accuracy per tag
  - repeat offenders and stale notes
  - a suggested block for the chosen mode

With --bank it joins the bank files for `domain`/`kind`/`level` and can write
Reviews/dashboard.md (--dashboard). The dashboard is generated, never hand-edited.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

EMOJI = {"\u2705": "ok", "\U0001F7E1": "partial", "\u274C": "fail"}
LADDER = [1, 3, 7, 14, 30, 60]
LEVELS = ("know", "why", "do", "transfer")
DEFAULT_SLOTS = 12


def parse_date(value: str, today: dt.date) -> dt.date | None:
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%m-%d"):
        try:
            d = dt.datetime.strptime(value, fmt).date()
            if fmt == "%m-%d":
                d = d.replace(year=today.year)
            return d
        except ValueError:
            continue
    return None


def read_table(path: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    header: dict[str, int] | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line.startswith("|"):
            if header is not None and rows:
                break
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            if "ID" in cells and "Next" in cells:
                header = {name.lower(): i for i, name in enumerate(cells)}
            continue
        if all(set(c) <= set("-: ") for c in cells):
            continue
        if len(cells) < len(header):
            continue
        rows.append({key: cells[i] for key, i in header.items()})
    return rows


def read_table_rows(text: str) -> list[list[str]]:
    """Every markdown table row in `text`, header included, separators dropped."""
    rows: list[list[str]] = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):
            continue
        rows.append(cells)
    return rows


def read_log(path: Path) -> list[list[str]]:
    """The block table of log.md, header row first."""
    if not path.exists():
        return []
    block: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("|"):
            block.append(line)
        elif block:
            break
    return read_table_rows("\n".join(block))


def read_labs(path: Path) -> list[list[str]]:
    """The Attempts table of labs.md, header row first."""
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^##\s+Attempts\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
    return read_table_rows(m.group(1)) if m else []


def read_labs_pending(path: Path) -> list[list[str]]:
    """The Pending attempts table of labs.md, header row first."""
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^##\s+Pending attempts\s*$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
    return read_table_rows(m.group(1)) if m else []


def history_counts(history: str) -> Counter:
    counts: Counter = Counter()
    for ch, name in EMOJI.items():
        counts[name] += history.count(ch)
    return counts


def last_result(history: str) -> str | None:
    hits = [(m.start(), EMOJI[m.group()]) for m in re.finditer("[✅🟡❌]", history)]
    return hits[-1][1] if hits else None


def read_bank(bank_dir: Path) -> dict[str, dict[str, str]]:
    """ID -> {domain, kind, level, tag, note} from the bank files."""
    meta: dict[str, dict[str, str]] = {}
    if not bank_dir.is_dir():
        return meta
    for path in sorted(bank_dir.glob("*.md")):
        domain = ""
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^-\s*domain:\s*(.+)$", line.strip())
            if m:
                domain = m.group(1).strip()
                break
        current: str | None = None
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^##\s+([A-Z0-9-]+)\s*[—–-]", line)
            if m:
                current = m.group(1)
                meta.setdefault(current, {})["domain"] = domain
                continue
            if current is None:
                continue
            m = re.match(r"^-\s*(tag|level|kind):\s*`?([^`]+?)`?\s*$", line.strip())
            if m:
                meta[current][m.group(1).lower()] = m.group(2).strip()
    return meta


def interleave(items: list[dict]) -> list[dict]:
    remaining = list(items)
    out: list[dict] = []
    last_note = None
    while remaining:
        pick = next((i for i in remaining if i["note"] != last_note), remaining[0])
        out.append(pick)
        remaining.remove(pick)
        last_note = pick["note"]
    return out


def build_normal(due: list[dict], slots: int) -> list[dict]:
    failures = [i for i in due if i["stage"] == 0 and i["last"] == "fail"][:8]
    partials = [i for i in due if i["last"] == "partial"][:4]
    block = failures + partials
    remaining = [i for i in due if i not in block]
    note_last = defaultdict(lambda: dt.date.min)
    for i in due:
        note_last[i["note"]] = max(note_last[i["note"]], i["last_date"] or dt.date.min)

    while len(block) < slots and remaining:
        seen = {i["note"] for i in block}
        unrepresented = sorted(
            [i for i in remaining if i["note"] not in seen],
            key=lambda i: (note_last[i["note"]], i["next"]),
        )
        pick = unrepresented[0] if unrepresented else remaining[0]
        block.append(pick)
        remaining.remove(pick)

    if len({i["note"] for i in due}) >= 3 and len({i["note"] for i in block}) < 3:
        for i in due:
            if i not in block:
                block.append(i)
                if len({x["note"] for x in block}) >= 3:
                    break
    return interleave(block)


def build_sweep(due: list[dict], slots: int = 15, per_note: int = 3) -> list[dict]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for i in due:
        groups[i["note"]].append(i)
    order = sorted(
        groups,
        key=lambda n: min((x["last_date"] or dt.date.min) for x in groups[n]),
    )
    out: list[dict] = []
    for note in order:
        out.append(groups[note][0])
    for note in order:
        for extra in groups[note][1:]:
            if len(out) >= slots:
                break
            if sum(1 for x in out if x["note"] == note) < per_note:
                out.append(extra)
    return interleave(out[:slots])


def build_cumulative(all_items: list[dict], slots: int = 25) -> list[dict]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for i in all_items:
        groups[i["note"]].append(i)
    order = sorted(groups, key=lambda n: min((x["last_date"] or dt.date.min) for x in groups[n]))
    out: list[dict] = []
    depth = 0
    while len(out) < slots:
        added = False
        for note in order:
            if depth < len(groups[note]) and len(out) < slots:
                out.append(groups[note][depth])
                added = True
        if not added:
            break
        depth += 1
    level_count = Counter(i.get("level", "") for i in out)
    for level in LEVELS:
        if level_count[level] == 0:
            candidate = next((i for i in all_items if i.get("level") == level and i not in out), None)
            if candidate:
                out[-1] = candidate
    return interleave(out[:30])


def mastery(items: list[dict]) -> tuple[float, int]:
    num = den = 0.0
    for i in items:
        total = sum(i["counts"].values())
        if total == 0:
            continue
        ok_rate = i["counts"]["ok"] / total
        c = min(1.0, total / 3) * (0.7 + 0.3 * ok_rate)
        s = i["stage"] / 5
        w = 1.5 if i.get("level") in ("do", "transfer") else 1.0
        num += w * s * c
        den += w
    return (100 * num / den if den else 0.0), int(den)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--items", default="Reviews/items.md")
    parser.add_argument("--bank", default=None, help="Reviews/bank directory")
    parser.add_argument("--labs", default=None, help="Reviews/labs.md")
    parser.add_argument("--log", default=None, help="Reviews/log.md")
    parser.add_argument("--today", default=None)
    parser.add_argument("--mode", choices=["normal", "sweep", "cumulative"], default="normal")
    parser.add_argument("--dashboard", default=None, help="write the generated dashboard here")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    path = Path(args.items)
    if not path.exists():
        print(f"items file not found: {path}")
        return 1

    bank = read_bank(Path(args.bank)) if args.bank else {}

    items = []
    for row in read_table(path):
        if not row.get("id") or not row.get("next"):
            continue
        nxt = parse_date(row["next"], today)
        if nxt is None:
            continue
        hist = row.get("history", "")
        iid = row["id"]
        meta = bank.get(iid, {})
        items.append(
            {
                "id": iid,
                "tag": row.get("tag") or meta.get("tag", ""),
                "note": row.get("note", ""),
                "level": row.get("level") or meta.get("level", ""),
                "domain": meta.get("domain", ""),
                "kind": meta.get("kind", ""),
                "stage": int(row.get("stage") or 0),
                "streak": int(row.get("streak") or 0),
                "lapses": int(row.get("lapses") or 0),
                "next": nxt,
                "last_date": max(
                    [d for d in (parse_date(t, today) for t in re.findall(r"\d{4}-\d{2}-\d{2}", hist)) if d],
                    default=None,
                ),
                "last": last_result(hist),
                "counts": history_counts(hist),
            }
        )

    due = sorted([i for i in items if i["next"] <= today], key=lambda i: (i["next"], -i["lapses"]))
    overdue = [i for i in due if i["next"] < today]
    stale = [i for i in items if i["last_date"] and (today - i["last_date"]).days > 30]
    load = Counter()
    for i in items:
        delta = (i["next"] - today).days
        if 0 <= delta <= 7:
            load[i["next"].isoformat()] += 1

    acc: dict[str, Counter] = defaultdict(Counter)
    for i in items:
        acc[i["tag"]].update(i["counts"])

    level_acc: dict[str, Counter] = defaultdict(Counter)
    for i in items:
        if i["level"]:
            level_acc[i["level"]].update(i["counts"])

    if args.mode == "sweep":
        block = build_sweep(due)
    elif args.mode == "cumulative":
        block = build_cumulative(items)
    else:
        block = build_normal(due, DEFAULT_SLOTS)

    domain_groups: dict[str, list[dict]] = defaultdict(list)
    for i in items:
        domain_groups[i["domain"] or "unmapped"].append(i)
    domain_rows = []
    for domain, group in sorted(domain_groups.items()):
        m, weight = mastery(group)
        attempts = sum(sum(i["counts"].values()) for i in group)
        ok = sum(i["counts"]["ok"] for i in group)
        domain_rows.append(
            {
                "domain": domain,
                "items": len(group),
                "attempts": attempts,
                "ok_rate": (ok / attempts) if attempts else 0.0,
                "mastery": m,
                "weight": weight,
            }
        )

    stages = Counter(i["stage"] for i in items)
    levels = Counter(i["level"] for i in items if i["level"])
    repeat = [i for i in items if i["lapses"] >= 2]
    stale_notes = sorted({i["note"] for i in stale})
    lab_rows = read_labs(Path(args.labs)) if args.labs else []
    lab_pending = read_labs_pending(Path(args.labs)) if args.labs else []
    log_rows = read_log(Path(args.log)) if args.log else []

    if args.json:
        print(
            json.dumps(
                {
                    "today": today.isoformat(),
                    "mode": args.mode,
                    "bank": len(items),
                    "due": len(due),
                    "overdue": len(overdue),
                    "stale": [i["id"] for i in stale],
                    "stale_notes": stale_notes,
                    "load": dict(load),
                    "block": [i["id"] for i in block],
                    "domains": domain_rows,
                    "tags": {
                        tag: {
                            "attempts": sum(c.values()),
                            "ok": c["ok"],
                            "partial": c["partial"],
                            "fail": c["fail"],
                        }
                        for tag, c in acc.items()
                    },
                    "stages": {str(s): stages.get(s, 0) for s in range(6)},
                    "levels": {lv: levels.get(lv, 0) for lv in LEVELS},
                    "repeat": [i["id"] for i in repeat],
                    "items": [
                        {
                            "id": i["id"],
                            "tag": i["tag"],
                            "note": i["note"],
                            "level": i["level"],
                            "domain": i["domain"],
                            "kind": i["kind"],
                            "stage": i["stage"],
                            "streak": i["streak"],
                            "lapses": i["lapses"],
                            "next": i["next"].isoformat(),
                            "last": i["last"],
                            "last_date": i["last_date"].isoformat() if i["last_date"] else None,
                            "counts": dict(i["counts"]),
                        }
                        for i in items
                    ],
                    "labs": lab_rows,
                    "labs_pending": lab_pending,
                    "log": log_rows,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    print(f"Recall stats - {today.isoformat()} | mode: {args.mode}")
    print(f"Bank: {len(items)} items | due today: {len(due)} | overdue: {len(overdue)} | stale: {len(stale)}")
    if load:
        print("Next 7 days: " + " | ".join(f"{d}: {n}" for d, n in sorted(load.items())))
    print()

    print("Due queue (oldest first):")
    for i in due[:20]:
        age = (today - i["next"]).days
        flag = f"overdue {age}d" if age > 0 else "due today"
        print(
            f"  {i['next'].isoformat()}  {i['id']:<11} {i['tag']:<22} {i['level']:<8} "
            f"stage {i['stage']} | streak {i['streak']} | lapses {i['lapses']} | {flag}"
        )
    if len(due) > 20:
        print(f"  ... and {len(due) - 20} more")
    print()

    print("Stage distribution: " + " | ".join(f"{s}: {stages.get(s, 0)}" for s in range(6)))
    if levels:
        print("Level distribution: " + " | ".join(f"{lv}: {levels.get(lv, 0)}" for lv in LEVELS))
    print()

    print("Accuracy by tag (attempts | ok/partial/fail):")
    ranked = sorted(
        acc.items(),
        key=lambda kv: (kv[1]["ok"] / max(sum(kv[1].values()), 1), -sum(kv[1].values())),
    )
    for tag, c in ranked:
        total = sum(c.values())
        ratio = c["ok"] / total if total else 0
        marker = "  <-- weakest" if ratio < 0.5 and total >= 2 else ""
        print(f"  {tag:<24} {total:>2} | {c['ok']}/{c['partial']}/{c['fail']}  ({ratio:.0%}){marker}")
    print()

    if level_acc:
        print("Accuracy by level:")
        for lv in LEVELS:
            c = level_acc.get(lv)
            if not c:
                continue
            total = sum(c.values())
            ratio = c["ok"] / total if total else 0
            print(f"  {lv:<9} {total:>2} | {c['ok']}/{c['partial']}/{c['fail']}  ({ratio:.0%})")
        print()

    print("Repeat offenders (lapses >= 2): " + (", ".join(i["id"] for i in repeat) if repeat else "none"))
    if stale:
        print("Stale notes (no review in 30+ days): " + ", ".join(stale_notes))
    print()

    print(f"Suggested block ({len(block)}):")
    for i in block:
        print(
            f"  {i['id']:<11} {i['tag']:<22} note {i['note']:<3} {i['level']:<8} "
            f"| stage {i['stage']} | last {i['last'] or '-'}"
        )
    if len(due) > 20 and args.mode == "normal":
        print("  Pool > 20: split failures+partials before the lesson, rotation+breadth after it.")

    if args.dashboard:
        lines = [
            "# Dashboard",
            "",
            f"> Generated by `recall_stats.py` on {today.isoformat()}. **Never hand-edited.**",
            "",
            f"- Bank: **{len(items)}** items · due **{len(due)}** · overdue **{len(overdue)}** · stale **{len(stale)}**",
            "",
            "## Mastery by domain",
            "",
            "> Stage-weighted: stays near 0 until items pass stage 1. It is a long-run metric, not a block score.",
            "",
            "| Domain | Items | Attempts | ✅ rate | Mastery |",
            "|---|---|---|---|---|",
        ]
        for r in sorted(domain_rows, key=lambda r: -r["mastery"]):
            lines.append(
                f"| {r['domain']} | {r['items']} | {r['attempts']} | {r['ok_rate']:.0%} | "
                f"{r['mastery']:.1f}% |"
            )
        lines += ["", "## Weakest tags", "", "| Tag | Attempts | ✅/🟡/❌ | ✅ rate |", "|---|---|---|---|"]
        for tag, c in ranked[:8]:
            total = sum(c.values())
            ratio = c["ok"] / total if total else 0
            lines.append(f"| {tag} | {total} | {c['ok']}/{c['partial']}/{c['fail']} | {ratio:.0%} |")
        if stale:
            lines += ["", "## Stale notes", "", ", ".join(stale_notes)]
        if lab_rows:
            lines += ["", "## Practical evidence", "", f"{max(0, len(lab_rows) - 1)} recorded attempt(s) in `labs.md`."]
        lines += [
            "",
            "## CV gate",
            "",
            "A topic is claimable only with `know` + `why` + `do` + `transfer` evidence, mastery ≥ 70%,",
            "and one `pass-changed` row in `labs.md`.",
            "",
        ]
        out = Path(args.dashboard)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(lines), encoding="utf-8")
        print(f"\nDashboard written: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
