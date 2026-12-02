#!/usr/bin/env python3
"""coverage_gate.py: nothing a FieldOperator needs from a source is lost in the book.

  python3 build/coverage_gate.py              gate docs/coverage.tsv
  python3 build/coverage_gate.py --selftest

docs/coverage.tsv is written from the per-source completeness audits (Astra reads each
source in full and lists every step, flow, number and nuance the book drops or flattens).
Editorial Rule, 2026-10-07: "a deep sweep that none of the content nuance or specifics are missed
... like the whole reverse logistics flow and the app flow".
V1  docs/coverage.tsv is missing, or a cited source has no audit row (each source needs
    at least one row, a gap or a 'complete' marker)
V2  a high or medium, FieldOperator-facing gap has no resolution: one of
    'added chNN <where>', 'slot chNN <id>', 'conflict <register id>', 'owned chNN <where>',
    'not-applicable: <reason>'
"""
import csv
import json
import os
import re
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RES_RE = re.compile(r"^(added ch\d\d\b|slot ch\d\d\b|conflict \S+|owned ch\d\d\b|not-applicable: \S)")


def check(root=ROOT):
    path = os.path.join(root, "docs", "coverage.tsv")
    if not os.path.exists(path):
        return ["V1 docs/coverage.tsv missing (run the coverage sweep)"], 0
    rows = list(csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"))
    fails = []
    docs_json = os.path.join(root, "build", "work", "coverage-docs.json")
    if os.path.exists(docs_json):
        audited = {r["source"] for r in rows}
        for d in json.load(open(docs_json)):
            if d.get("slug") and d["doc"] not in audited:
                fails.append("V1 %s has no coverage audit row" % d["doc"])
    for r in rows:
        if r.get("status") == "complete":
            continue
        if r.get("severity") in ("high", "medium") and r.get("operator_facing", "true").lower() == "true":
            if not RES_RE.match(r.get("resolution", "").strip()):
                fails.append("V2 %s %s (%s %s): %s — no resolution" % (
                    r["source"], r.get("id"), r.get("severity"), r.get("status"), r.get("what", "")[:90]))
    return fails, len(rows)


def selftest():
    with tempfile.TemporaryDirectory() as t:
        os.makedirs(os.path.join(t, "docs"))
        cols = ["source", "id", "kind", "what", "status", "severity", "operator_facing", "belongs_in", "book_where", "resolution"]
        with open(os.path.join(t, "docs", "coverage.tsv"), "w") as f:
            f.write("\t".join(cols) + "\n")
            f.write("\t".join(["a.md", "G1", "flow", "reverse logistics flow", "absent", "high", "true", "ch14 14.1", "none", ""]) + "\n")
            f.write("\t".join(["a.md", "G2", "step", "manager roster", "absent", "high", "false", "", "none", ""]) + "\n")
            f.write("\t".join(["a.md", "G3", "number", "90 minutes", "partial", "medium", "true", "ch14", "ch14", "added ch14 14.1"]) + "\n")
        fails, _ = check(t)
        assert len(fails) == 1 and fails[0].startswith("V2") and "G1" in fails[0], fails
        os.remove(os.path.join(t, "docs", "coverage.tsv"))
        assert check(t)[0][0].startswith("V1")
    print("coverage_gate selftest — broken fixture fails as expected (V1, V2)")
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    fails, n = check()
    for f in fails[:60]:
        print("FAIL", f)
    if len(fails) > 60:
        print("... %d more" % (len(fails) - 60))
    print("coverage_gate:", "PASS" if not fails else "%d failure(s)" % len(fails), "— %d row(s)" % n)
    sys.exit(1 if fails else 0)
