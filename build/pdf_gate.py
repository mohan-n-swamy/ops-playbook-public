#!/usr/bin/env python3
"""Gate on the finished PDF — the artifact, not an intermediate.

Every A5 page carries a footer band whose middle cell always reads
"ISO 9001 CERTIFIED · FIELD OPERATIONS PLAYBOOK". Any body word that sits at
or below that band's top edge is colliding with the footer, and any word beyond
the page box is running off the sheet.

  python3 build/pdf_gate.py [book.pdf]     exit 0 clean / 1 findings
  python3 build/pdf_gate.py --selftest     proves the gate can still fail
"""
import os
import sys
import tempfile

import fitz

BOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "media", "ops-playbook-latest.pdf")
SLACK = 1.0   # pt of tolerance before a word counts as colliding


def footer_top(ws, ph):
    """The footer band is letter-spaced, so glyph extraction emits it as a run of
    single characters sharing one y. Find the lowest such band on the page."""
    bands = {}
    for w in ws:
        bands.setdefault(round(w[1] / 2) * 2, []).append(w)
    cands = [(y, b) for y, b in bands.items()
             if sum(1 for x in b if len(x[4]) == 1) >= 8 and y > ph * 0.80]
    if cands:
        y, b = max(cands, key=lambda kv: kv[0])
        return min(x[1] for x in b), max(x[3] for x in b)
    return None


def words_by_page(pdf):
    doc = fitz.open(pdf)
    out = []
    for page in doc:
        pr = page.rect
        ws = [(float(w[0]), float(w[1]), float(w[2]), float(w[3]), str(w[4]))
              for w in page.get_text("words")]
        out.append((float(pr.width), float(pr.height), ws))
    doc.close()
    return out


def check(pdf):
    findings = []
    for i, (pw, ph, ws) in enumerate(words_by_page(pdf), 1):
        if not ws:
            continue
        band = footer_top(ws, ph)
        if band is None:
            continue          # cover and dividers carry no footer band
        ftop, fbot = band
        for w in ws:
            if w[3] <= ftop + SLACK:
                continue                       # body copy, safely above the band
            if w[1] >= ftop - SLACK and w[3] <= fbot + SLACK:
                continue                       # sits inside the band: it IS the footer
            near = w[1] < fbot + 15 and w[3] > ftop - 15
            if near and w[4].isdigit() and w[0] > pw * 0.78:
                continue                       # the folio: numeric, right-hand, on the band
            findings.append((i, "collides with the footer band",
                             f"{w[4]!r} spans {w[1]:.0f}-{w[3]:.0f}, band {ftop:.0f}-{fbot:.0f}"))
        for w in ws:
            if w[3] > ph + SLACK or w[2] > pw + SLACK or w[0] < -SLACK or w[1] < -SLACK:
                findings.append((i, "runs off the page box", repr(w[4])))

        def rotated(w):
            return (w[3] - w[1]) > 1.3 * (w[2] - w[0])

        flat = [w for w in ws if not rotated(w)]
        for a in range(len(flat)):
            wa = flat[a]
            for b in range(a + 1, len(flat)):
                wb = flat[b]
                if abs(wa[1] - wb[1]) < 4:
                    continue      # same baseline
                ox = min(wa[2], wb[2]) - max(wa[0], wa[0] if False else wb[0])
                oy = min(wa[3], wb[3]) - max(wa[1], wb[1])
                ha, hb = wa[3] - wa[1], wb[3] - wb[1]
                wa_w, wb_w = wa[2] - wa[0], wb[2] - wb[0]
                caps = lambda s: s.isupper() and len(s) > 1
                if caps(wa[4]) != caps(wb[4]):
                    continue
                if oy > 0.55 * max(ha, hb) and ox > 0.5 * min(wa_w, wb_w):
                    findings.append((i, "text overlaps other text",
                                     f"{wa[4]!r} over {wb[4]!r}"))
                    break
            else:
                continue
            break
    return findings


def selftest():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "gate.pdf")
        doc = fitz.open()
        page = doc.new_page(width=420, height=595)
        # Letter-spaced footer band near bottom of page (y=565 > 0.80 * 595)
        page.insert_text((40, 565), "I S O   C E R T I F I E D   G U I D E", fontsize=9)
        # Body text protruding past footer top (y=572)
        page.insert_text((40, 574), "Deliberately overlapping row caught by gate", fontsize=11)
        doc.save(p)
        doc.close()
        f = check(p)
    hit = any("footer" in y[1] for y in f)
    print(f"SELFTEST — broken fixture produced {len(f)} findings")
    for y in f[:4]:
        print("   - page %s: %s %s" % y)
    print("SELFTEST", "PASS" if hit else "FAIL")
    return 0 if hit else 1


def main(argv):
    if "--selftest" in argv:
        return selftest()
    pdf = next((a for a in argv[1:] if not a.startswith("-")), BOOK)
    f = check(pdf)
    if not f:
        n = len(words_by_page(pdf))
        print(f"ok  {os.path.basename(pdf)} — {n} pages, no footer collisions, nothing off-page")
        return 0
    by = {}
    for pg_no, kind, det in f:
        by.setdefault((pg_no, kind), []).append(det)
    print(f"FAIL  {os.path.basename(pdf)} — {len(by)} page/issue pairs")
    for (pg_no, kind), det in sorted(by.items()):
        print(f"   page {pg_no:>3}: {kind} ({len(det)} words)  e.g. {det[0]}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
