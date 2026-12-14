#!/usr/bin/env python3
"""Render the Reviews/ state as one self-contained HTML page.

Usage:
    python build_dashboard.py [--items PATH] [--bank DIR] [--labs PATH]
                              [--log PATH] [--out PATH] [--today YYYY-MM-DD]
                              [--open]

The page carries its own CSS, has no JavaScript and makes no network calls, so
it opens straight from the filesystem. The numbers come from recall_stats.py
(--json), which is the single parser for items, bank, log and labs.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import subprocess
import sys
import webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEVEL_COLORS = {"know": "#38bdf8", "why": "#a78bfa", "do": "#34d399", "transfer": "#fbbf24"}
LEVEL_TEXT = {
    "know": "definition / step",
    "why": "mechanism / reason",
    "do": "procedure",
    "transfer": "unseen case",
}
STAGE_TEXT = ["new or failed", "+3 days", "+7 days", "+14 days", "+30 days", "+60 days"]


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def md(text: str) -> str:
    """Escape, then render `code spans`."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", esc(text))


def stats_payload(args: argparse.Namespace) -> dict:
    cmd = [sys.executable, str(HERE / "recall_stats.py"), "--items", args.items, "--json"]
    for flag, value in (("--bank", args.bank), ("--labs", args.labs), ("--log", args.log)):
        if value:
            cmd += [flag, value]
    if args.today:
        cmd += ["--today", args.today]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if res.returncode != 0:
        sys.stderr.write(res.stdout + res.stderr)
        raise SystemExit(1)
    return json.loads(res.stdout)


def bar_row(label: str, value: float, maximum: float, color: str, right: str | None = None) -> str:
    pct = (value / maximum * 100) if maximum else 0.0
    return (
        '<div class="bar-row">'
        f'<span class="bar-label">{label}</span>'
        f'<span class="bar-track"><span class="bar-fill" style="width:{pct:.1f}%;background:{color}"></span></span>'
        f'<span class="bar-value">{right if right is not None else esc(value)}</span>'
        "</div>"
    )


def table(headers: list[str], rows: list[list[str]], empty: str = "Nothing here yet.") -> str:
    if not rows:
        return f'<p class="empty">{esc(empty)}</p>'
    head = "".join(f"<th>{esc(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def card(title: str, body: str, note: str = "", span: int = 1) -> str:
    note_html = f'<p class="note">{note}</p>' if note else ""
    cls = "card wide" if span == 2 else "card"
    return f'<section class="{cls}"><h2>{esc(title)}</h2>{note_html}{body}</section>'


def build(data: dict, args: argparse.Namespace) -> str:
    today = dt.date.fromisoformat(data["today"])
    items = data["items"]
    lab_rows = data.get("labs") or []
    log_rows = data.get("log") or []
    tag_stats = data.get("tags", {})
    domains = data.get("domains", [])
    block_ids = data.get("block", [])
    by_id = {i["id"]: i for i in items}

    total_weight = sum(d.get("weight", 0) for d in domains) or 1
    mastery = sum(d.get("mastery", 0) * d.get("weight", 0) for d in domains) / total_weight
    attempts = max(0, len(lab_rows) - 1) if lab_rows else 0
    overdue = data.get("overdue", 0)
    due = data.get("due", 0)

    repo = Path(args.items).resolve().parent.parent.name if Path(args.items).resolve().parent.parent.name else "study repo"

    # --- headline numbers -------------------------------------------------
    kpis = [
        ("Items in the bank", len(items), "one row per atomic item", ""),
        ("Due today", due, f"{overdue} overdue" if overdue else "nothing overdue", "accent"),
        ("Mastery", f"{mastery:.0f}%", "stage-weighted, long-run", ""),
        ("Practical rows", attempts, "in labs.md", "warn" if attempts == 0 else ""),
        ("Stale notes", len(data.get("stale", [])), "no review in 30+ days", "warn" if data.get("stale") else ""),
    ]
    kpi_html = "".join(
        f'<div class="kpi {cls}"><span class="kpi-value">{esc(value)}</span>'
        f'<span class="kpi-label">{esc(label)}</span><span class="kpi-sub">{esc(sub)}</span></div>'
        for label, value, sub, cls in kpis
    )

    # --- mastery by domain ------------------------------------------------
    if domains:
        rows = "".join(
            bar_row(
                esc(d["domain"]),
                d["mastery"],
                100,
                "#34d399" if d["mastery"] >= 70 else "#fbbf24" if d["mastery"] >= 40 else "#f87171",
                f'{d["mastery"]:.1f}% · {d["items"]} items · {d["ok_rate"]:.0%} ok',
            )
            for d in sorted(domains, key=lambda d: -d["mastery"])
        )
    else:
        rows = '<p class="empty">No domain metadata: add <code>domain:</code> to each bank file.</p>'
    domain_html = card(
        "Mastery by domain",
        rows,
        "Stage-weighted: near zero until items pass stage 1. A long-run metric, not a block score.",
    )

    # --- level mix --------------------------------------------------------
    levels = data.get("levels", {})
    ltotal = sum(levels.values()) or 1
    level_rows = "".join(
        bar_row(
            f'<span class="dot" style="background:{LEVEL_COLORS[lv]}"></span>{lv} <em>{esc(LEVEL_TEXT[lv])}</em>',
            levels.get(lv, 0),
            ltotal,
            LEVEL_COLORS[lv],
            f'{levels.get(lv, 0)} · {levels.get(lv, 0) / ltotal:.0%}',
        )
        for lv in ("know", "why", "do", "transfer")
    )
    missing = [lv for lv in ("do", "transfer") if not levels.get(lv)]
    level_note = (
        "CV gate needs all four levels. Missing: " + ", ".join(f"<code>{lv}</code>" for lv in missing) + "."
        if missing
        else "All four knowledge levels are represented."
    )
    level_html = card("Knowledge level mix", level_rows, level_note)

    # --- stage ladder -----------------------------------------------------
    stages = data.get("stages", {})
    smax = max(stages.values()) or 1
    stage_rows = "".join(
        bar_row(
            f"stage {s} <em>{esc(STAGE_TEXT[s])}</em>",
            stages.get(str(s), 0),
            smax,
            "#38bdf8" if s <= 1 else "#a78bfa" if s <= 3 else "#34d399",
            str(stages.get(str(s), 0)),
        )
        for s in range(6)
    )
    stage_html = card("Stage ladder", stage_rows, "How many items sit on each rung; stage 5 is a 60-day cycle, not retirement.")

    # --- due load ---------------------------------------------------------
    labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    per_day = {}
    for item in items:
        per_day[item["next"]] = per_day.get(item["next"], 0) + 1
    days = [(today + dt.timedelta(days=n)) for n in range(14)]
    peak = max([per_day.get(d.isoformat(), 0) for d in days] + [1])
    columns = []
    for d in days:
        n = per_day.get(d.isoformat(), 0)
        height = max(2, round(n / peak * 100))
        cls = ' class="col-bar' + (" zero" if n == 0 else "") + (" today" if d == today else "") + '"'
        columns.append(
            f'<div class="col" title="{d.isoformat()}: {n}">'
            f'<span class="col-count">{n or ""}</span>'
            f"<span{cls} style=\"height:{height}%\"></span>"
            f'<span class="col-label">{d.day}<small>{labels[d.weekday()][:1]}</small></span>'
            "</div>"
        )
    load_html = card(
        "Due load, next 14 days",
        f'<div class="cols">{"".join(columns)}</div>',
        f"Today {today.isoformat()} · {overdue} item(s) already overdue are not in the bars.",
    )

    # --- weakest tags -----------------------------------------------------
    ranked = sorted(
        tag_stats.items(),
        key=lambda kv: (kv[1]["ok"] / max(kv[1]["attempts"], 1), -kv[1]["attempts"]),
    )[:10]
    tag_rows = []
    for tag, c in ranked:
        rate = c["ok"] / c["attempts"] if c["attempts"] else 0
        color = "#34d399" if rate >= 0.7 else "#fbbf24" if rate >= 0.4 else "#f87171"
        tag_rows.append(
            [
                f"<code>{esc(tag)}</code>",
                str(c["attempts"]),
                f'{c["ok"]} / {c["partial"]} / {c["fail"]}',
                f'<span class="nowrap"><span class="mini-track"><span class="mini-fill" style="width:{rate * 100:.0f}%;background:{color}"></span></span> {rate:.0%}</span>',
            ]
        )
    tag_html = card(
        "Weakest tags",
        table(["Tag", "Attempts", "ok / part / fail", "ok rate"], tag_rows, "No graded attempt yet."),
        "Sorted by ok rate, then volume. A tag under 50% over two blocks is a representation problem, not memory.",
    )

    # --- suggested block --------------------------------------------------
    chips = []
    for iid in block_ids:
        item = by_id.get(iid, {})
        chips.append(
            f'<li><span class="chip">{esc(iid)}</span> '
            f'<span class="muted">{esc(item.get("tag", ""))}</span> '
            f'<span class="pill">note {esc(item.get("note", "?"))}</span> '
            f'<span class="pill">{esc(item.get("level", "?"))}</span> '
            f'<span class="pill">stage {esc(item.get("stage", "?"))}</span></li>'
        )
    block_html = card(
        "Suggested block",
        f'<ol class="chips">{"".join(chips)}</ol>' if chips else '<p class="empty">Nothing due: the next items are scheduled ahead.</p>',
        f"{len(block_ids)} item(s) for the next session, failures first, interleaved by note.",
    )

    # --- due queue --------------------------------------------------------
    due_items = sorted([i for i in items if i["next"] <= today.isoformat()], key=lambda i: (i["next"], -i["lapses"]))[:40]
    queue_rows = []
    for i in due_items:
        late = (today - dt.date.fromisoformat(i["next"])).days
        when = "today" if late == 0 else f"{late}d late"
        queue_rows.append(
            [
                f'<code>{esc(i["id"])}</code>',
                f'<code>{esc(i["tag"])}</code>',
                f'note {esc(i["note"])}',
                esc(i["level"] or "—"),
                str(i["stage"]),
                f'<span class="{"late" if late else "today"}">{when}</span>',
                str(i["lapses"]),
            ]
        )
    queue_html = card(
        "Due queue",
        table(["Item", "Tag", "Note", "Level", "Stage", "Due", "Lapses"], queue_rows, "Nothing due today."),
        "The pool a block is built from; the block itself is capped at 10–15.",
        span=2,
    )

    # --- practical evidence ----------------------------------------------
    pending_rows = data.get("labs_pending") or []
    lab_body = [[md(c) for c in row] for row in lab_rows[1:]] if lab_rows else []
    if lab_body:
        lab_html = card(
            "Practical evidence",
            table(lab_rows[0], lab_body),
            "One row per attempt: time, hints, reproduced, explained, report, verdict.",
            span=2,
        )
    elif pending_rows:
        lab_html = card(
            "Practical evidence",
            '<p class="empty">No attempt recorded yet. The next tasks, from labs.md:</p>'
            + table(pending_rows[0], [[md(c) for c in row] for row in pending_rows[1:]]),
            "Cards do not prove a procedure; the practical track does.",
            span=2,
        )
    else:
        lab_html = card(
            "Practical evidence",
            '<p class="empty">No labs.md found or no Attempts table in it.</p>',
            "Cards do not prove a procedure; this table does.",
            span=2,
        )

    # --- block history ----------------------------------------------------
    if log_rows:
        head = log_rows[0]
        low = [h.strip().lower() for h in head]

        def idx(*names: str) -> int | None:
            for name in names:
                if name in low:
                    return low.index(name)
            return None

        i_date, i_block, i_mode = idx("date"), idx("block"), idx("mode")
        i_items, i_min = idx("items"), idx("min", "minutes")
        i_ok, i_part, i_fail = idx("✅"), idx("🟡"), idx("❌")
        score = None not in (i_ok, i_part, i_fail)
        cols = [(name, i) for name, i in (("Date", i_date), ("Block", i_block), ("Mode", i_mode), ("Items", i_items)) if i is not None]
        header = [name for name, _ in cols]
        rows = []
        for row in log_rows[1:][-8:][::-1]:
            cells = [md(row[i]) if i < len(row) else "" for _, i in cols]
            if score and max(i_ok, i_part, i_fail) < len(row):
                cells.append(f"{esc(row[i_ok])} / {esc(row[i_part])} / {esc(row[i_fail])}")
            if i_min is not None and i_min < len(row):
                cells.append(esc(row[i_min]))
            rows.append(cells)
        if score:
            header.append("ok / part / fail")
        if i_min is not None:
            header.append("Min")
        log_html = card(
            "Recent blocks",
            table(header, rows, "No block logged yet."),
            "Newest first; the full table and the notes are in log.md.",
            span=2,
        )
    else:
        log_html = card("Recent blocks", '<p class="empty">No log.md found.</p>', span=2)

    generated = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Recall dashboard · {esc(repo)}</title>
<style>
  :root {{
    --bg: #0b0f14; --card: #121821; --line: #1f2a37; --text: #e5edf5;
    --muted: #8fa3b8; --accent: #22d3ee; --green: #34d399; --amber: #fbbf24; --red: #f87171;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--text);
         font: 15px/1.55 ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }}
  main {{ max-width: 1180px; margin: 0 auto; padding: 32px 20px 64px; }}
  header {{ display: flex; flex-wrap: wrap; align-items: baseline; gap: 12px; margin-bottom: 8px; }}
  h1 {{ font-size: 26px; margin: 0; letter-spacing: -0.02em; }}
  .sub {{ color: var(--muted); font-size: 13px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 24px 0; }}
  .kpi {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 14px 16px;
          display: flex; flex-direction: column; gap: 2px; }}
  .kpi.accent {{ border-color: #164e63; box-shadow: inset 0 0 0 1px #0e7490; }}
  .kpi.warn {{ border-color: #78350f; }}
  .kpi-value {{ font-size: 26px; font-weight: 650; letter-spacing: -0.02em; }}
  .kpi-label {{ font-size: 13px; }}
  .kpi-sub {{ font-size: 12px; color: var(--muted); }}
  .grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }}
  .card {{ background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 18px 20px; }}
  .card.wide {{ grid-column: 1 / -1; }}
  h2 {{ font-size: 15px; margin: 0 0 4px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); }}
  .note {{ margin: 0 0 14px; font-size: 12.5px; color: var(--muted); }}
  .empty {{ color: var(--muted); font-size: 13px; margin: 8px 0 0; }}
  .bar-row {{ display: grid; grid-template-columns: minmax(150px, 2fr) 3fr auto; gap: 12px;
              align-items: center; padding: 5px 0; font-size: 13px; }}
  .bar-label {{ overflow-wrap: anywhere; }}
  .bar-label em {{ color: var(--muted); font-style: normal; font-size: 12px; }}
  .bar-track {{ height: 8px; background: #0c1117; border-radius: 99px; overflow: hidden; }}
  .bar-fill {{ display: block; height: 100%; border-radius: 99px; }}
  .bar-value {{ color: var(--muted); font-size: 12px; white-space: nowrap; }}
  .dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ text-align: left; font-weight: 600; color: var(--muted); font-size: 11.5px;
        text-transform: uppercase; letter-spacing: 0.05em; border-bottom: 1px solid var(--line); padding: 6px 8px; }}
  td {{ border-bottom: 1px solid #17202b; padding: 7px 8px; vertical-align: top; }}
  tr:last-child td {{ border-bottom: 0; }}
  code {{ font: 12.5px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; color: #cfe3f3; }}
  .mini-track {{ display: inline-block; width: 64px; height: 6px; background: #0c1117;
                 border-radius: 99px; overflow: hidden; vertical-align: middle; }}
  .mini-fill {{ display: block; height: 100%; }}
  .cols {{ display: flex; align-items: flex-end; gap: 8px; height: 170px; margin-top: 8px; }}
  .col {{ flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end;
          height: 100%; gap: 4px; }}
  .col-count {{ font-size: 11px; color: var(--muted); height: 14px; }}
  .col-bar {{ width: 100%; max-width: 44px; background: #1e3a5f; border-radius: 5px 5px 0 0; }}
  .col-bar.zero {{ background: #16202b; }}
  .col-bar.today {{ background: var(--accent); }}
  .col-label {{ font-size: 10.5px; color: var(--muted); text-align: center; }}
  .col-label small {{ display: block; font-size: 9.5px; opacity: 0.7; }}
  .chips {{ list-style: none; margin: 10px 0 0; padding: 0; display: flex; flex-direction: column; gap: 7px; }}
  .chips li {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; font-size: 13px; }}
  .chip {{ background: #0e2a3a; color: #7dd3fc; border: 1px solid #155e75; border-radius: 6px;
           padding: 1px 7px; font: 12px ui-monospace, monospace; }}
  .pill {{ border: 1px solid var(--line); border-radius: 99px; padding: 0 8px; font-size: 11.5px; color: var(--muted); }}
  .muted {{ color: var(--muted); }}
  .late {{ color: var(--red); }}
  .today {{ color: var(--amber); }}
  .nowrap {{ white-space: nowrap; }}
  footer {{ margin-top: 28px; color: var(--muted); font-size: 12px; }}
  footer code {{ color: #9fb4c8; }}
  @media (max-width: 860px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  @media print {{
    :root {{ --bg: #fff; --card: #fff; --text: #111; --muted: #555; --line: #ddd; }}
    body {{ background: #fff; }} .card {{ break-inside: avoid; }}
  }}
</style>
</head>
<body>
<main>
  <header>
    <h1>Recall dashboard</h1>
    <span class="sub">{esc(repo)} · {today.isoformat()} · {len(items)} items</span>
  </header>
  <div class="sub">Generated from <code>Reviews/items.md</code>, <code>bank/</code>, <code>log.md</code> and <code>labs.md</code>. Never hand-edited.</div>

  <div class="kpis">{kpi_html}</div>

  <div class="grid">
    {domain_html}
    {level_html}
    {stage_html}
    {load_html}
    {tag_html}
    {block_html}
    {queue_html}
    {lab_html}
    {log_html}
  </div>

  <footer>
    Generated by <code>build_dashboard.py</code> on {generated} · source of truth: the banks and <code>items.md</code> ·
    re-run: <code>python build_dashboard.py --items Reviews/items.md --bank Reviews/bank --labs Reviews/labs.md --log Reviews/log.md --out Reviews/dashboard.html</code>
  </footer>
</main>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--items", default="Reviews/items.md")
    parser.add_argument("--bank", default="Reviews/bank")
    parser.add_argument("--labs", default="Reviews/labs.md")
    parser.add_argument("--log", default="Reviews/log.md")
    parser.add_argument("--out", default="Reviews/dashboard.html")
    parser.add_argument("--today", default=None)
    parser.add_argument("--open", action="store_true", help="open the page in the default browser")
    args = parser.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

    data = stats_payload(args)
    page = build(data, args)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"Dashboard written: {out}  ({len(page):,} bytes)")

    if args.open:
        webbrowser.open(out.resolve().as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
