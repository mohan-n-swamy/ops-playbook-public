#!/usr/bin/env python3
"""fact_gate.py: nothing in the book that its cited sources do not say.

Reads content/book/chNN.md (contract: docs/book-grammar.md). Exit 1 on any:

  F1  an H1 with body before the first H2, or any H2/H3, is not followed by a
      `source:` line (the H1 only needs one when its opener holds a number)
  F2  a cited path does not exist
  F3  a quoted locator is not in the cited file
  F4  a number in the section is not in any cited file (digits compared with
      thousands separators removed; heading ids, list markers and image
      paths are not checked)
  F5  a phone number or email outside chapters 11, 13, 23 and 25, or one that
      is not in a cited file
  F6  (--tests-from-master) the chapter 03 table marked ref=master-sheet does
      not have the master sheet's row count
  F7  (policy chapter 04) a "quoted" span in printed text is not word for word
      in a cited file (whitespace, markdown emphasis and curly quotes
      normalised; case and punctuation kept; each "…" fragment checked alone);
      a quoted book heading (a cross-reference) is allowed. Policy must never
      be misquoted (N3, 2026-10-07: misquotes recurred across four reads)

  python3 build/fact_gate.py [NN ...] [--tests-from-master]
  python3 build/fact_gate.py --selftest
"""
import json
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import toc

CONTACT_OK = {"11", "13", "23", "25"}
QUOTE_STRICT = {"04"}
QUOTE_RE = re.compile(r'"([^"\n]+)"')
HEAD_RE = re.compile(r'^(#{1,3})\s+(.*)$')
SRC_ITEM_RE = re.compile(r'\s*([^";]+?)\s*(?:"([^"]*)")?\s*(?:;|$)')
NUM_RE = re.compile(r'(?<![\w/.-])\d+(?:[.,:]\d+)*(?![\w/-])')
PHONE_RE = re.compile(r'(?<!\d)(?:\+?\d[\d -]{8,}\d)(?!\d)')
EMAIL_RE = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+')
STRIP_RE = [
    re.compile(r'\b(?:src|topic)=("[^"]*"|\S+)'),      # image paths and slot ids
    re.compile(r'!\[[^\]]*\]\([^)]*\)'),                # markdown images
    re.compile(r'^\s*\d+\.\s', re.M),                   # ordered-list markers
    re.compile(r'content/raw[\w/.-]*'),                 # paths in prose
]


def norm(s):
    return re.sub(r'\s+', ' ', s).lower()


def qnorm(s):
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r'\s+', ' ', re.sub(r'\*\*|__', '', s)).strip()


_heads = None


def book_headings():
    global _heads
    if _heads is None:
        _heads = set()
        d = os.path.join(toc.ROOT, "content", "book")
        for f in os.listdir(d) if os.path.isdir(d) else []:
            for ln in open(os.path.join(d, f), encoding="utf-8"):
                m = HEAD_RE.match(ln)
                if m:
                    _heads.add(qnorm(re.sub(r'^\d+\.\d+\s+', '', m.group(2))))
    return _heads


def quotes(nn, where, body, cited, fails):
    pool = qnorm(" ".join(cited))
    text = re.sub(r'<!--.*?-->', ' ', body, flags=re.S)
    text = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(":::"))
    for q in QUOTE_RE.findall(text):
        if qnorm(q) in book_headings():
            continue
        for frag in re.split(r'\s*(?:\u2026|\.\.\.)\s*', q):
            f = qnorm(frag)
            if f and f not in pool:
                fails.append("F7 %s: quote %r is not word for word in its sources" % (where, f[:60]))


def digits(s):
    return re.sub(r'(?<=\d),(?=\d{2,3}\b)', '', s)


_cache = {}


def source_text(path):
    if path not in _cache:
        p = os.path.join(toc.ROOT, path)
        _cache[path] = open(p, encoding="utf-8", errors="ignore").read() if os.path.isfile(p) else None
    return _cache[path]


def sections(md):
    """[(level, heading, source_line or None, body)]"""
    out, cur = [], None
    lines = md.splitlines()
    for i, ln in enumerate(lines):
        m = HEAD_RE.match(ln)
        if m and not ln.startswith("####"):
            if cur:
                out.append(cur)
            nxt = next((l for l in lines[i + 1:] if l.strip()), "")
            src = nxt.strip()[len("source:"):].strip() if nxt.strip().startswith("source:") else None
            cur = [len(m.group(1)), m.group(2).strip(), src, []]
            continue
        if cur and not ln.strip().startswith("source:"):
            cur[3].append(ln)
    if cur:
        out.append(cur)
    return [(a, b, c, "\n".join(d)) for a, b, c, d in out]


def check_file(nn, path, fails):
    md = open(path, encoding="utf-8").read()
    for level, head, src, body in sections(md):
        where = "ch%s %s" % (nn, head[:48])
        text = body
        for rx in STRIP_RE:
            text = rx.sub(" ", text)
        if level == 1:
            body_until = text
            if not src and not NUM_RE.search(body_until):
                continue
        if src is None:
            fails.append("F1 %s: no source: line" % where)
            continue
        cited = []
        for m in SRC_ITEM_RE.finditer(src):
            p, loc = m.group(1).strip(), m.group(2)
            if not p:
                continue
            t = source_text(p)
            if t is None:
                fails.append("F2 %s: cited file does not exist: %s" % (where, p))
                continue
            if loc and norm(loc) not in norm(t):
                fails.append("F3 %s: locator %r not in %s" % (where, loc[:40], p))
            cited.append(t)
        if not cited:
            continue
        if nn in QUOTE_STRICT:
            quotes(nn, where, body, cited, fails)
        pool = digits(" ".join(cited))
        pool_digits = re.sub(r'\D', '', pool)
        for em in EMAIL_RE.findall(text):
            if nn not in CONTACT_OK:
                fails.append("F5 %s: email %s outside the support and escalation chapters" % (where, em))
            elif em.lower() not in pool.lower():
                fails.append("F5 %s: email %s is not in its sources" % (where, em))
        text = EMAIL_RE.sub(" ", text)
        for ph in PHONE_RE.findall(text):
            d = re.sub(r'\D', '', ph)
            if len(d) < 10:
                continue
            if nn not in CONTACT_OK:
                fails.append("F5 %s: phone %s outside the support and escalation chapters" % (where, ph.strip()))
            elif d not in pool_digits:
                fails.append("F5 %s: phone %s is not in its sources" % (where, ph.strip()))
            text = text.replace(ph, " ")
        for n in NUM_RE.findall(text):
            if level > 1 and head.startswith(n):
                continue
            if not re.search(r'(?<![\d])%s(?![\d])' % re.escape(digits(n)), pool):
                fails.append("F4 %s: number %s is not in its sources" % (where, n))


def tests_from_master(fails, root=None):
    """Chapter 03's test table must carry every row of the verified master sheet."""
    root = root or toc.ROOT
    new_pdf = os.path.join(root, "content", "raw", "ch03", "diagnostic-master-sheet-all-tests.pdf")
    old_pdf = os.path.join(root, "content", "raw-v18", "ch04", "diagnostic-master-sheet-all-tests.pdf")
    clean = os.path.join(root, "content", "raw-v18", "ch04", "master-sheet-clean.json")
    import hashlib
    h = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None
    if h(new_pdf) is None or h(new_pdf) != h(old_pdf):
        fails.append("F6 the master sheet changed since the 52-row verification; re-verify before counting")
        return
    want = len(json.load(open(clean)))
    md = os.path.join(root, "content", "book", "ch03.md")
    if not os.path.exists(md):
        fails.append("F6 content/book/ch03.md missing")
        return
    s = open(md, encoding="utf-8").read()
    m = re.search(r'^:::\s*table[^\n]*ref=master-sheet[^\n]*\n(.*?)^:::\s*$', s, re.M | re.S)
    if not m:
        fails.append("F6 ch03 has no table marked ref=master-sheet")
        return
    rows = [l for l in m.group(1).splitlines() if l.strip().startswith("|") and not re.match(r'^\|\s*:?-', l.strip())]
    got = max(0, len(rows) - 1)
    if got != want:
        fails.append("F6 ch03 test table has %d rows, the master sheet has %d" % (got, want))


def run(only=None, tests=False, book_dir=None):
    fails = []
    book_dir = book_dir or os.path.join(toc.ROOT, "content", "book")
    n = 0
    for c in toc.CHAPTERS:
        if only and c["nn"] not in only:
            continue
        p = os.path.join(book_dir, "ch%s.md" % c["nn"])
        if os.path.exists(p):
            n += 1
            check_file(c["nn"], p, fails)
        else:
            fails.append("F0 ch%s: content/book/ch%s.md missing (a gate that reads nothing cannot pass)" % (c["nn"], c["nn"]))
    if tests:
        tests_from_master(fails)
    return fails, n


def selftest():
    with tempfile.TemporaryDirectory(dir=toc.ROOT) as t:
        rel = os.path.relpath(t, toc.ROOT)
        open(os.path.join(t, "src.md"), "w").write("Shift S1 runs 6:30 AM to 12:30 PM. Call 98450 12345.")
        good = ("# T\n\n## 5.1 Shift\nsource: %s/src.md \"Shift S1\"\n\nS1 runs 6:30 AM to 12:30 PM.\n" % rel)
        bad = good + ("\n## 5.2 Extra\n\nIt pays 1500 rupees.\n"
                      "\n## 5.3 Made up\nsource: %s/src.md\n\nThe break is 45 minutes. Call 98450 12345.\n" % rel)
        f0, f1 = [], []
        open(os.path.join(t, "good.md"), "w").write(good)
        open(os.path.join(t, "bad.md"), "w").write(bad)
        check_file("05", os.path.join(t, "good.md"), f0)
        check_file("05", os.path.join(t, "bad.md"), f1)
        open(os.path.join(t, "pol.md"), "w").write("Reprisal: \u201cAny reprisal will be subject to disciplinary action.\u201d")
        pol = "# T\n\n## 4.1 Policy\nsource: %s/pol.md \"Any reprisal\"\n\n%s\n"
        f2, f3 = [], []
        open(os.path.join(t, "pgood.md"), "w").write(pol % (rel, '"Any reprisal will be subject to disciplinary action." <!-- "not a quote" -->'))
        open(os.path.join(t, "pbad.md"), "w").write(pol % (rel, '"Any reprisal will be subject to disciplinary action." "any reprisal is punished"'))
        check_file("04", os.path.join(t, "pgood.md"), f2)
        check_file("04", os.path.join(t, "pbad.md"), f3)
        assert f2 == [], f2
        assert [x.split()[0] for x in f3] == ["F7"], f3
    kinds = {x.split()[0] for x in f1}
    assert f0 == [], f0
    assert {"F1", "F4", "F5"} <= kinds, f1
    kinds.add("F7")
    print("fact_gate selftest — broken fixture fails as expected:", sorted(kinds))
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    only = [a.zfill(2) for a in sys.argv[1:] if a.isdigit()] or None
    fails, n = run(only, tests="--tests-from-master" in sys.argv)
    for f in fails:
        print("FAIL", f)
    print("fact_gate:", "PASS" if not fails else "%d failure(s)" % len(fails), "— %d chapter file(s) read" % n)
    sys.exit(1 if fails else 0)
