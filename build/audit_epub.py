#!/usr/bin/env python3
"""audit_epub.py: the EPUB gate. Runs epubcheck, then the rules epubcheck cannot see.

  python3 build/audit_epub.py [hub|field|full ...]    default: all three
  python3 build/audit_epub.py --selftest

E0  build/ops-playbook-<edition>.epub is missing, or epubcheck reports an error or fatal
E1  a CSS rule forces a dark ink colour without painting its own ground (the
    reader's theme owns the page; Unsigned Sign / Same Starting Line rule)
E2  straight quotes in chapter prose (the print uses typographic quotes)
E3  accessibility metadata, toc.ncx, or nav landmarks with a start location missing
E4  the edition's chapter list (build/toc.py EDITIONS) differs from the EPUB's chapters
E5  a section heading (## N.k) of content/book/chNN.md is missing from the EPUB chapter
The colour, quote and package rules are ported from The Unsigned Sign's
build/audit_epub.py (upstream book-compiler, read 2026-10-06).
"""
import os
import re
import subprocess
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import md
import toc

COLOR = re.compile(r"(?<![-\w])color:\s*#([0-9A-F]{6}|[0-9A-F]{3})\b", re.I)


def dark(body):
    """A near-black ink (relative luminance under 0.06: #1A1917, #2A2A2A, #3A3A3C);
    track accents (#F7941D, #17A578, #616262) stay legible on any reader theme."""
    for h in COLOR.findall(body):
        h = "".join(c * 2 for c in h) if len(h) == 3 else h
        lin = [(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4) for v in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))]
        if 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2] < 0.06:
            return True
    return False


def audit(path, edition, epubcheck=True, root=toc.ROOT):
    fails = []
    if not os.path.exists(path):
        return ["E0 %s missing" % os.path.relpath(path, root)]
    if epubcheck:
        r = subprocess.run(["epubcheck", path], capture_output=True, text=True)
        m = re.search(r"Messages:\s*(\d+) fatals?\s*/\s*(\d+) errors?", r.stdout + r.stderr)
        if r.returncode or not m or int(m.group(1)) or int(m.group(2)):
            fails.append("E0 epubcheck: %s" % (m.group(0) if m else (r.stdout + r.stderr)[-300:]))
    z = zipfile.ZipFile(path)
    names = z.namelist()
    css = z.read("OEBPS/styles/style.css").decode() if "OEBPS/styles/style.css" in names else ""
    for sel, body in re.findall(r"([^{}]+)\{([^}]*)\}", css):
        if dark(body) and "background" not in body:
            fails.append("E1 %s forces dark ink without a ground" % sel.strip())
    chapters = sorted(n for n in names if re.search(r"text/ch-\d\d\.xhtml$", n))
    prose = " ".join(re.sub(r"<[^>]+>", " ", z.read(n).decode()) for n in chapters)
    straight = prose.count("'") + prose.count('"')
    if straight:
        fails.append("E2 %d straight quote(s) in chapter prose" % straight)
    opf = z.read("OEBPS/content.opf").decode() if "OEBPS/content.opf" in names else ""
    for meta in ("schema:accessMode", "schema:accessModeSufficient", "schema:accessibilityFeature",
                 "schema:accessibilityHazard", "schema:accessibilitySummary"):
        if meta not in opf:
            fails.append("E3 OPF missing %s" % meta)
    if "OEBPS/toc.ncx" not in names:
        fails.append("E3 toc.ncx missing")
    nav = z.read("OEBPS/text/nav.xhtml").decode() if "OEBPS/text/nav.xhtml" in names else ""
    if 'epub:type="landmarks"' not in nav or 'epub:type="bodymatter"' not in nav:
        fails.append("E3 nav landmarks or start location missing")
    got = [re.search(r"ch-(\d\d)", n).group(1) for n in chapters]
    want = toc.EDITIONS.get(edition, [])
    if got != sorted(want):
        fails.append("E4 chapters %s, edition %s wants %s" % (",".join(got), edition, ",".join(want)))
    for nn in got:
        p = os.path.join(root, "content", "book", "ch%s.md" % nn)
        if not os.path.exists(p):
            continue
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", z.read("OEBPS/text/ch-%s.xhtml" % nn).decode()))
        for t, pl in md.blocks(open(p, encoding="utf-8").read()):
            if t == "h2":
                sid = pl[0].split(" ", 1)[0]
                if re.match(r"^\d+\.\d+$", sid) and (" %s " % sid) not in " %s " % text:
                    fails.append("E5 ch%s: section %s missing from the EPUB" % (nn, sid))
    return fails


def selftest():
    with tempfile.TemporaryDirectory() as t:
        bad = os.path.join(t, "bad.epub")
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("mimetype", "application/epub+zip")
            z.writestr("OEBPS/styles/style.css", "p{color:#1A1917}")
            z.writestr("OEBPS/content.opf", "<package/>")
            z.writestr("OEBPS/text/nav.xhtml", "<nav/>")
            z.writestr("OEBPS/text/ch-05.xhtml", '<p>He said "go"</p>')
        ids = {f.split()[0] for f in audit(bad, "hub", epubcheck=False, root=t)}
        assert {"E1", "E2", "E3", "E4"} <= ids, ids
        assert audit(os.path.join(t, "none.epub"), "hub", root=t)[0].startswith("E0")
    print("audit_epub selftest — broken fixture fails as expected (E0-E4)")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--selftest" in a:
        sys.exit(selftest())
    eds = [e for e in a if e in toc.EDITIONS] or list(toc.EDITIONS)
    allf = []
    for e in eds:
        f = audit(os.path.join(toc.ROOT, "build", "ops-playbook-%s.epub" % e), e)
        allf += f
        for x in f:
            print("FAIL", e, x)
    print("audit_epub:", "PASS" if not allf else "%d failure(s)" % len(allf), "— %s" % ", ".join(eds))
    sys.exit(1 if allf else 0)
