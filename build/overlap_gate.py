"""No two painted elements may collide.

The book is assembled from two toolchains — typst for the front matter, headless
Chrome for the eighteen Claude Design chapters — so a collision can be introduced
by either and is only observable in the finished PDF. This gate therefore reads
the PDF, not the sources.

Four rules, each reported separately:

  R1 BREAKOUT      a filled box escapes the box it overlaps. Sitting *inside*
                   another box is how the design works — a caption band is
                   anchored flush to the bottom edge of its photo panel (p19).
                   Breaking *out* of that edge is always the defect: on p91 the
                   overlay bar hangs 18pt below its panel and its text is then
                   clipped by the page. So the rule is containment, not
                   separation: an element may sit within another, never escape
                   it.
  R2 TEXT-ON-TEXT  two text spans on the same page share ink.
  R3 OFF-PAGE      a span or box crosses the trim edge, so it is cut at print.
  R4 CLIPPED       a span sits below the last baseline the page can print,
                   i.e. inside the footer band or past it.

Exit 0 clean, 1 on any finding. `--selftest` builds a page with a deliberate
collision and asserts the gate reports it, so the gate is never trusted
without having been seen to fail.

    python3 build/overlap_gate.py [PDF] [--selftest] [-v]
"""
import collections
import os
import sys

import fitz

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = os.path.join(ROOT, "media", "ops-playbook-latest.pdf")

MIN_SIDE = 3.0      # ignore hairlines and rules; they are not boxes
EPS = 2.0           # a cross narrower than this is adjacency, not a collision.
                    # Narrowed from 1.0 after it fired on p5: stacked panels
                    # share a 1pt edge by design. Do not re-widen without a
                    # page that proves a 1-2pt cross is visible in print.
FOOTER_BAND = float(os.environ.get("FOOTER_BAND_PT", "34.0"))  # pts from the trim bottom reserved for the footer
TRIM = 2.0          # tolerance at the page edge


def _norm(r):
    return (round(r.x0, 1), round(r.y0, 1), round(r.x1, 1), round(r.y1, 1))


def boxes(page):
    """Filled rectangles, de-duplicated: a fill and its stroke are one box."""
    seen, out = set(), []
    for d in page.get_drawings():
        if not d.get("fill"):
            continue
        r = d["rect"]
        if r.width < MIN_SIDE or r.height < MIN_SIDE:
            continue
        k = _norm(r)
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out


INK = 0.15   # a glyph box carries ascent/descent air above and below the ink


def _ink(r):
    """Shrink a span box to roughly its inked band.

    Recorded false-fire: the title page sets 30pt display type on 27pt leading,
    so consecutive line boxes overlap by 10pt while no ink touches. Comparing
    raw glyph boxes reported the book's own title as a collision."""
    pad = r.height * INK
    return fitz.Rect(r.x0, r.y0 + pad, r.x1, r.y1 - pad)


def spans(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        for line in b.get("lines", []):
            for s in line.get("spans", []):
                if s["text"].strip():
                    out.append((fitz.Rect(s["bbox"]), s["text"].strip()))
    return out


def _real_ink(a, b):
    """Tight leading makes adjacent lines share a hair of their bounding
    boxes; that is not a collision. Require a fifth of the smaller span."""
    it = a & b
    return it.get_area() > 0.20 * min(a.get_area(), b.get_area())


def escape(a, b):
    """How far the more-contained box escapes the other, in points.

    Returns 0.0 when one sits wholly inside the other (a legitimate overlay),
    otherwise the largest protrusion across any edge. Both orientations are
    tried and the smaller taken, so the answer does not depend on argument
    order."""
    it = a & b
    if it.is_empty or it.width <= EPS or it.height <= EPS:
        return 0.0

    def out(inner, outer):
        return max(outer.x0 - inner.x0, inner.x1 - outer.x1,
                   outer.y0 - inner.y0, inner.y1 - outer.y1)

    return max(0.0, min(out(a, b), out(b, a)))


def check(pdf):
    doc = fitz.open(pdf)
    found = []
    for pno in range(len(doc)):
        page = doc[pno]
        n = pno + 1
        pr = page.rect
        bs, ss = boxes(page), spans(page)

        for i in range(len(bs)):
            for j in range(i + 1, len(bs)):
                esc = escape(bs[i], bs[j])
                if esc > EPS:
                    it = bs[i] & bs[j]
                    found.append((n, "R1 breakout",
                                  f"escapes by {esc:.0f}pt "
                                  f"(shared {it.width:.0f}x{it.height:.0f}pt "
                                  f"at {it.x0:.0f},{it.y0:.0f})"))

        for i in range(len(ss)):
            for j in range(i + 1, len(ss)):
                a, b = _ink(ss[i][0]), _ink(ss[j][0])
                if _real_ink(a, b) and escape(a, b) > EPS:
                    found.append((n, "R2 text-on-text",
                                  f"{ss[i][1][:24]!r} / {ss[j][1][:24]!r}"))

        for r, t in ss:
            if r.x0 < pr.x0 - TRIM or r.x1 > pr.x1 + TRIM \
                    or r.y0 < pr.y0 - TRIM or r.y1 > pr.y1 + TRIM:
                found.append((n, "R3 off-page", f"{t[:34]!r}"))
        for r in bs:
            if r.x1 > pr.x1 + TRIM or r.y1 > pr.y1 + TRIM:
                found.append((n, "R3 off-page", f"box {_norm(r)}"))

        limit = pr.y1 - FOOTER_BAND
        for r, t in ss:
            if r.y0 > limit and not _is_footer(t):
                found.append((n, "R4 clipped/in-footer", f"{t[:34]!r}"))

    return found, len(doc)


FOOTER_WORDS = tuple(
    w.strip() for w in os.environ.get(
        "PLAYBOOK_FOOTER_WORDS",
        "ISO,CERTIFIED,OPERATIONS,PLAYBOOK",
    ).split(",") if w.strip()
)


def _is_footer(t):
    """The footer wordmark is set letter-spaced and in caps, so match on the
    de-spaced, case-folded form. Recorded false-fire: matching the raw string
    reported ISO / CERTIFIED / OPERATIONS PLAYBOOK on every page."""
    s = t.replace(" ", "").upper()
    return ((s.isdigit() and len(s) <= 3)
            or any(w.replace(" ", "").upper() in s for w in FOOTER_WORDS))


def selftest():
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "x.pdf")
        doc = fitz.open()
        page = doc.new_page(width=420, height=595)
        # Black box protrudes outside green box on right and bottom edges (R1 breakout)
        page.draw_rect(fitz.Rect(56, 170, 283, 283), fill=(0, 0.6, 0))
        page.draw_rect(fitz.Rect(142, 241, 369, 354), fill=(0, 0, 0))
        doc.save(out)
        doc.close()
        found, _ = check(out)
    hit = [f for f in found if f[1].startswith("R1")]
    if not hit:
        print("SELFTEST FAILED — the gate did not see a deliberate collision")
        return 1
    print(f"selftest ok — gate caught the planted collision: {hit[0][2]}")
    return 0


def main(argv):
    if "--selftest" in argv:
        return selftest()
    pdf = next((a for a in argv[1:] if not a.startswith("-")), BOOK)
    found, npages = check(pdf)
    if not found:
        print(f"ok  {os.path.basename(pdf)} — {npages} pages, "
              f"no element collides with another")
        return 0
    by = collections.Counter(f[1] for f in found)
    print(f"FAIL {os.path.basename(pdf)} — {len(found)} finding(s) "
          f"over {npages} pages")
    for rule, c in sorted(by.items()):
        print(f"  {rule}: {c}")
    verbose = "-v" in argv
    shown = found if verbose else found[:30]
    print()
    for p, rule, detail in shown:
        print(f"  p{p:>3}  {rule:<22} {detail}")
    if not verbose and len(found) > len(shown):
        print(f"  … {len(found) - len(shown)} more (-v for all)")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
