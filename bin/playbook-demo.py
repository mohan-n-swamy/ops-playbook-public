#!/usr/bin/env python3
"""Runs TOC parsing, word-for-word source fact_gate, conflict_gate, and coverage_gate on the starter playbook."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "build"))
import toc
import conflict_gate
import coverage_gate


def main() -> None:
    fact_rc = subprocess.run([sys.executable, str(ROOT / "build" / "fact_gate.py")], cwd=str(ROOT), capture_output=True, text=True)
    if fact_rc.returncode != 0:
        raise SystemExit(f"fact_gate failed:\n{fact_rc.stdout}\n{fact_rc.stderr}")
    conf_fails = conflict_gate.check(str(ROOT))
    cov_fails, cov_rows = coverage_gate.check(str(ROOT))
    if conf_fails or cov_fails:
        raise SystemExit(f"Gates failed: conflict={conf_fails}, coverage={cov_fails}")
    target = os.environ.get("EDITION_TARGET", "full")
    print(json.dumps({
        "edition_target": target,
        "edition_chapters": toc.EDITIONS.get(target, []),
        "editions": toc.EDITIONS,
        "chapters": len(toc.CHAPTERS),
        "fact_gate": "PASS",
        "conflict_gate": "PASS (0 banned claims present)",
        "coverage_gate": f"PASS ({cov_rows} source rows verified)",
    }, indent=2))


if __name__ == "__main__":
    main()
