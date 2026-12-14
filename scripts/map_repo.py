#!/usr/bin/env python3
"""Generate Reviews/map.md from the filesystem.

Usage:
    python map_repo.py --root <repo> [--subject web] [--out Reviews/map.md]
                       [--items Reviews/items.md] [--bank Reviews/bank]
                       [--domain-map domains.json] [--json]

- Walks the tree for `.md` files, skipping editor, VCS, asset and export folders.
- Infers a domain from the parent folder: `<subject>.<slug>`.
- Flags duplicates by normalised title and by near-identical size.
- Preserves status / items / last reviewed from an existing map.md.
- Never reads or trusts an old index file: the paths come from the filesystem.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

SKIP_DIRS = {
    ".git", ".obsidian", ".trash", ".excalidraw", "excalidraw", "node_modules",
    ".venv", "venv", "__pycache__", ".idea", ".vscode", "vendor", "dist", "build",
    "site-packages", ".next", "target", "bin", "obj", "reviews", ".claude",
}

GENERIC_NAMES = {"index", "readme", "untitled", "notes", "main", "todo", "contents", "summary"}


def slug(text: str) -> str:
    text = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF]", "", text)
    text = text.replace("\\", "/").strip()
    text = re.sub(r"^[\d\s._-]+", "", text)
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    return re.sub(r"[\s_]+", "-", text).strip("-") or "root"


def note_key(path: Path) -> str:
    stem = path.stem.lower()
    stem = re.sub(r"^[\d\s._-]*", "", stem)
    stem = re.sub(r"\s*(notes?|copy|final|new|old|v\d+)$", "", stem)
    stem = re.sub(r"[^\w\s-]", "", stem)
    return re.sub(r"[\s_-]+", " ", stem).strip()


def squash(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def read_existing(path: Path) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 4 or cells[0] in ("Path", "") or "---" in cells[0]:
            continue
        out[cells[0]] = {
            "status": cells[2],
            "duplicate": cells[3],
            "items": cells[4] if len(cells) > 4 else "—",
            "last": cells[5] if len(cells) > 5 else "—",
        }
    return out


def bank_index(bank: Path, root: Path) -> dict[str, tuple[int, str]]:
    """note path (relative to root) -> (item count, note number)."""
    out: dict[str, tuple[int, str]] = {}
    if not bank.is_dir():
        return out
    for path in sorted(bank.glob("*.md")):
        num = path.stem.split("-")[0]
        count = len(re.findall(r"^##\s+[A-Za-z0-9]+-[A-Za-z0-9]+-\d+\s*[—–-]", path.read_text(encoding="utf-8"), re.M))
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"^-\s*note:\s*(.+)$", line.strip())
            if m:
                target = (path.parent / m.group(1)).resolve()
                try:
                    rel = target.relative_to(root.resolve()).as_posix()
                except ValueError:
                    continue
                out[rel] = (count, num)
                break
    return out


def items_last_dates(items: Path) -> dict[str, str]:
    """note number -> latest history date."""
    out: dict[str, str] = {}
    if not items.exists():
        return out
    header = None
    for line in items.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            if "ID" in cells and "Next" in cells:
                header = {c.lower(): i for i, c in enumerate(cells)}
            continue
        if all(set(c) <= set("-: ") for c in cells) or len(cells) < len(header):
            continue
        note = cells[header["note"]] if "note" in header else ""
        hist = cells[header["history"]] if "history" in header else ""
        dates = re.findall(r"\d{4}-\d{2}-\d{2}", hist)
        if note and dates:
            out[note] = max(out.get(note, ""), max(dates))
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--subject", default="notes")
    parser.add_argument("--out", default=None)
    parser.add_argument("--items", default=None)
    parser.add_argument("--bank", default=None)
    parser.add_argument("--domain-map", default=None)
    parser.add_argument("--exclude", default="", help="comma-separated globs matched against the file name or relative path")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"root not found: {root}")
        return 1

    overrides = {}
    if args.domain_map and Path(args.domain_map).exists():
        overrides = json.loads(Path(args.domain_map).read_text(encoding="utf-8"))

    existing = read_existing(Path(args.out)) if args.out else {}
    bank = bank_index(Path(args.bank).resolve(), root) if args.bank else {}
    last_by_note = items_last_dates(Path(args.items)) if args.items else {}

    files = []
    excludes = [e.strip() for e in args.exclude.split(",") if e.strip()]
    for path in root.rglob("*.md"):
        if any(part.lower() in SKIP_DIRS for part in path.parts):
            continue
        rel = path.relative_to(root).as_posix()
        if any(fnmatch.fnmatch(path.name, pat) or fnmatch.fnmatch(rel, pat) for pat in excludes):
            continue
        files.append(rel)
    files.sort()

    tokens = {f: set(note_key(Path(f)).split()) for f in files}
    sizes = {f: (root / f).stat().st_size for f in files}
    generic = {f for f in files if squash(Path(f).stem) in GENERIC_NAMES}
    dup_of: dict[str, str] = {}
    for i, a in enumerate(files):
        if a in generic:
            continue
        ta = tokens[a]
        for b in files[i + 1:]:
            if b in generic:
                continue
            tb = tokens[b]
            same = squash(Path(a).stem) == squash(Path(b).stem)
            if not same and ta and tb and min(len(ta), len(tb)) >= 2:
                overlap = len(ta & tb) / min(len(ta), len(tb))
                sa, sb = sizes[a], sizes[b]
                close_size = min(sa, sb) > 500 and abs(sa - sb) / max(sa, sb) < 0.02
                same = overlap >= 0.7 and close_size
            if same:
                dup_of.setdefault(a, b)
                dup_of.setdefault(b, a)

    rows = []
    for rel in files:
        p = Path(rel)
        parent = p.parent.name if p.parent.name else "root"
        domain = overrides.get(parent) or f"{args.subject}.{slug(parent)}"
        prev = existing.get(rel, {})
        items_count = "—"
        last = prev.get("last", "—")
        if rel in bank:
            items_count = str(bank[rel][0])
            num = bank[rel][1]
            last = last_by_note.get(num, last) or "—"
        status = prev.get("status")
        if status in (None, "", "—"):
            status = "mapped" if rel in bank else "unmapped"
        if status == "mapped" and last not in ("—", "") and last != "—":
            try:
                if (dt.date.today() - dt.date.fromisoformat(last)).days > 30:
                    status = "stale"
            except ValueError:
                pass
        dup = dup_of.get(rel, "")
        rows.append(
            {
                "path": rel,
                "domain": domain,
                "status": status,
                "duplicate": prev.get("duplicate") or (f"≈ {dup}" if dup else "—"),
                "items": items_count,
                "last": last,
            }
        )

    if args.json:
        print(json.dumps({"root": str(root), "files": len(rows), "rows": rows}, ensure_ascii=False, indent=2))
        return 0

    lines = [
        "# Note map",
        "",
        f"> Generated by `map_repo.py` from `{root}` on {dt.date.today().isoformat()}. **Never hand-edited.**",
        "> Statuses: `unmapped` → `mapped` → `stale` (not reviewed in 30+ days).",
        "",
        f"Total: **{len(rows)}** notes · mapped **{sum(1 for r in rows if r['status'] != 'unmapped')}** · "
        f"unmapped **{sum(1 for r in rows if r['status'] == 'unmapped')}**",
        "",
        "| Path | Domain | Status | Duplicate of | Items | Last reviewed |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['path']} | {r['domain']} | {r['status']} | {r['duplicate']} | {r['items']} | {r['last']} |"
        )
    by_domain = Counter(r["domain"] for r in rows)
    lines += ["", "## Domains", "", "| Domain | Notes |", "|---|---|"]
    for d, c in sorted(by_domain.items()):
        lines.append(f"| {d} | {c} |")
    dup_rows = [r for r in rows if r["duplicate"] != "—"]
    if dup_rows:
        lines += ["", "## Possible duplicates", ""]
        for r in dup_rows:
            lines.append(f"- `{r['path']}` — {r['duplicate']}")
    lines.append("")

    text = "\n".join(lines)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"map written: {out} ({len(rows)} notes)")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
