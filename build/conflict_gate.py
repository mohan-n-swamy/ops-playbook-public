#!/usr/bin/env python3
"""conflict_gate — a claim ruled wrong in docs/source-conflicts.md must never reach the book.

Reads the "Banned claims" table of docs/source-conflicts.md and fails if any pattern
appears in content/book/**.md or in the generated design/*.dc.html.
Exit 1 on a hit, or if the register is missing.
"""
import os, re, sys, glob, tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

def banned(root):
    reg = os.path.join(root, "docs", "source-conflicts.md")
    if not os.path.exists(reg):
        return None
    out, seen = [], False
    for line in open(reg, encoding="utf-8"):
        if line.startswith("## Banned claims"): seen = True; continue
        if seen and line.startswith("## "): break
        if seen and line.startswith("| ") and not line.startswith("| id") and "---" not in line:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2:
                for pat in re.findall(r"`([^`]+)`", cells[1]):
                    out.append((cells[0], pat))
    return out

def check(root):
    pats = banned(root)
    if pats is None: return ["docs/source-conflicts.md missing — the register is the source of truth"]
    files = glob.glob(os.path.join(root, "content", "book", "*.md")) + \
            glob.glob(os.path.join(root, "design", "*.dc.html"))
    fails = []
    for f in files:
        text = open(f, encoding="utf-8", errors="ignore").read()
        # an HTML comment never prints (md.blocks skips it): a reviewer note may name the
        # banned claim ("never 24x7"); blank it, keeping its newlines so line numbers hold
        if f.endswith(".md"):
            text = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
        for cid, pat in pats:
            for m in re.finditer(re.escape(pat), text, re.I):
                line = text[:m.start()].count("\n") + 1
                fails.append(f"{os.path.relpath(f, root)}:{line} — banned claim {cid}: {pat!r}")
    return fails

def selftest():
    with tempfile.TemporaryDirectory() as t:
        os.makedirs(os.path.join(t, "docs")); os.makedirs(os.path.join(t, "content", "book")); os.makedirs(os.path.join(t, "design"))
        open(os.path.join(t, "docs", "source-conflicts.md"), "w").write(
            "## Banned claims\n| id | banned pattern | why |\n|---|---|---|\n| X01 | `24 by 7` | test |\n")
        open(os.path.join(t, "content", "book", "ch99.md"), "w").write("<!-- reviewer: never 24 by 7 -->\nour team is available 24 by 7.\n")
        f = check(t)
        assert len(f) == 1 and "X01" in f[0] and ":2 " in f[0], f   # the printed line, not the comment
        print("conflict_gate selftest — broken fixture fails as expected:", f[0]); return 0

if __name__ == "__main__":
    if "--selftest" in sys.argv: sys.exit(selftest())
    f = check(ROOT)
    if f:
        print("conflict_gate FAIL"); [print("  -", x) for x in f]; sys.exit(1)
    n = len(banned(ROOT) or [])
    print(f"conflict_gate OK — {n} banned pattern(s), none present in content/book or design")
