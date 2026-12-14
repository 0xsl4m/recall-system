#!/usr/bin/env python3
"""Smoke tests for the recall scripts.

    python tests/run_tests.py

Runs the three scripts against tests/fixture and asserts the numbers.
No network, no dependencies, no writes outside tests/.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixture"
SCRIPTS = ROOT / "scripts"
TODAY = "2026-01-03"

checks: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    checks.append((name, ok, detail))


def run(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPTS / script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def main() -> int:
    items = str(FIXTURE / "Reviews" / "items.md")
    bank = str(FIXTURE / "Reviews" / "bank")

    lint = run("bank_lint.py", "--bank", bank, "--items", items)
    check("bank_lint exits 0", lint.returncode == 0, lint.stdout.strip()[-200:])
    check("bank_lint sees 2 items", "2 item(s)" in lint.stdout, lint.stdout.strip()[:120])
    check("bank_lint sees no errors", "ERRORS" not in lint.stdout, lint.stdout.strip()[-120:])

    stats = run(
        "recall_stats.py", "--items", items, "--bank", bank, "--today", TODAY, "--json"
    )
    try:
        data = json.loads(stats.stdout)
    except json.JSONDecodeError:
        check("stats returns JSON", False, stats.stdout[:200] + stats.stderr[:200])
        data = {}
    else:
        check("stats returns JSON", True)
    check("stats bank = 2", data.get("bank") == 2, str(data.get("bank")))
    check("stats due = 1", data.get("due") == 1, str(data.get("due")))
    check("block has the due item", data.get("block") == ["T1-EX-01"], str(data.get("block")))

    sweep = run("recall_stats.py", "--items", items, "--bank", bank, "--today", TODAY, "--mode", "sweep", "--json")
    try:
        sweep_data = json.loads(sweep.stdout)
    except json.JSONDecodeError:
        sweep_data = {}
    check("sweep runs", sweep.returncode == 0 and "block" in sweep_data, sweep.stdout[:120])

    mp = run("map_repo.py", "--root", str(FIXTURE), "--subject", "fixture", "--exclude", "items.md,bank")
    check("map_repo finds 1 note", "1 notes" in mp.stdout or "Total: **1**" in mp.stdout, mp.stdout.strip()[:160])

    tmp = Path(tempfile.mkdtemp())
    dash_out = tmp / "dashboard.html"
    dash = run("build_dashboard.py", "--items", items, "--bank", bank, "--out", str(dash_out), "--today", TODAY)
    check("dashboard builds", dash.returncode == 0 and dash_out.exists(), (dash.stdout + dash.stderr)[:200])
    page = dash_out.read_text(encoding="utf-8") if dash_out.exists() else ""
    check("dashboard lists the due item", "T1-EX-01" in page, page[:200])
    check("dashboard carries the date", TODAY in page, page[:200])

    for name, ok, detail in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"\n      {detail}"))
    passed = sum(1 for _, ok, _ in checks if ok)
    print(f"\n{passed}/{len(checks)} checks passed")
    if passed == len(checks):
        print(f"OK ({len(checks)} checks)")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
