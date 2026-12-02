#!/usr/bin/env python3
"""toc.py — Single source of truth for chapters, tracks, editions, and Amazon KDP 6x9 geometry."""
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET = os.environ.get("PLAYBOOK_TOC_CSV", os.path.join(ROOT, "content", "reference", "toc.csv"))

PARTS = {
    "common": {"label": "Common", "sheet": None, "colour": "#D97757", "third": 0},
    "hub": {"label": "Hub", "sheet": "HUB", "colour": "#17A578", "third": 1},
    "field": {"label": "Field", "sheet": "FIELD", "colour": "#4B5563", "third": 2},
}

TAB_TOP = tuple(round(mm / 210, 6) for mm in (26, 84, 142))

_TRIM = tuple(float(x) for x in os.environ.get("KDP_TRIM_SIZE", "6.0x9.0").lower().split("x"))
_BLEED = 0.125
_PAGE_IN = (round(_TRIM[0] + _BLEED, 3), round(_TRIM[1] + 2 * _BLEED, 3))

KDP = {
    "trim_in": _TRIM,
    "bleed_in": _BLEED,
    "page_in": _PAGE_IN,
    "page_pt": (round(_PAGE_IN[0] * 72.0, 1), round(_PAGE_IN[1] * 72.0, 1)),
    "outside_min_in": 0.375,
    "pages_min": 24,
    "pages_max": 600,
    "file_max_mb": 650,
    "dpi_min": int(os.environ.get("KDP_DPI_MIN", "300")),
}
GUTTER_IN = ((150, 0.375), (300, 0.5), (500, 0.625), (700, 0.75), (828, 0.875))

WORDS = (
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
    "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen", "Eighteen", "Nineteen", "Twenty",
)


def number_word(n: int) -> str:
    return WORDS[n] if 0 < n < len(WORDS) else str(n)


def gutter_in(pages: int) -> float:
    for upto, g in GUTTER_IN:
        if pages <= upto:
            return g
    raise ValueError(f"KDP paperbacks stop at 828 pages, got {pages}")


NUM_RE = re.compile(r"^\s*\d+\s*\.\s*\d+\s*-?\s*")


def clean_topic(text: str) -> str:
    return NUM_RE.sub("", text.replace("\n", " ")).strip().rstrip(",").strip()


def parse(path: str = SHEET) -> list[dict]:
    if not os.path.exists(path):
        return []
    rows = list(csv.reader(open(path, encoding="utf-8")))
    part = "common"
    sheet_part = {v["sheet"]: k for k, v in PARTS.items() if v["sheet"]}
    chapters, cur, group = [], None, ""
    for r in rows[1:]:
        r = (r + [""] * 7)[:7]
        c0, c1, c2, c3 = (x.strip() for x in r[:4])
        if c0 in sheet_part and not (c1 or c2 or c3):
            part = sheet_part[c0]
            continue
        if c0:
            cur = {"num": int(c0), "title": r[1].split("\n")[0].strip(), "part": part, "status": r[4].strip(), "topics": []}
            chapters.append(cur)
            group = ""
        if cur is None or not c3:
            continue
        if c2 and c2 != c1:
            group = clean_topic(c2)
        k = len(cur["topics"]) + 1
        cur["topics"].append({"id": f"{cur['num']}.{k}", "text": clean_topic(c3), "group": group})
    for ch in chapters:
        p = PARTS[ch["part"]]
        ch.update(
            nn=f"{ch['num']:02d}",
            track=p["label"],
            colour=p["colour"],
            tab_top=TAB_TOP[p["third"]],
            word=number_word(ch["num"]),
            running=ch["title"][:30],
        )
    return chapters


CHAPTERS = parse()
BY_NN = {c["nn"]: c for c in CHAPTERS}
EDITIONS = {
    "hub": [c["nn"] for c in CHAPTERS if c["part"] in ("common", "hub")],
    "field": [c["nn"] for c in CHAPTERS if c["part"] in ("common", "field")],
    "full": [c["nn"] for c in CHAPTERS],
}

DEFAULT_EDITION = os.environ.get("EDITION_TARGET", "full")

if __name__ == "__main__":
    allowed = set(EDITIONS.get(DEFAULT_EDITION, EDITIONS["full"]))
    for c in CHAPTERS:
        if c["nn"] not in allowed:
            continue
        print(f"{c['nn']} [{c['track']}] {c['title']} ({len(c['topics'])} topics)")
