#!/usr/bin/env python3
"""md.py: the one markdown parser for content/book/chNN.md (docs/book-grammar.md).

blocks(), list_tree() and table_rows() are copied from The Unsigned Sign's
build/md.py (upstream book-compiler, read 2026-10-06), which lifted them
from Same Starting Line, so the three books read markdown the same way. This
book adds two things: `::: name attrs` directive blocks (the original design's
elements) and the `source:` line under every heading. Every renderer and gate
imports this module; a parsing rule exists once.

  blocks(md) -> [(type, payload)]
    ("h1", text) ("h2", (text, source)) ("h3", (text, source))
    ("p", text) ("ul", buf) ("ol", buf) ("table", buf) ("image", (alt, path))
    ("dir", (name, attrs, body_lines))
"""
import re

ATTR_RE = re.compile(r'(\w[\w-]*)="([^"]*)"|(\w[\w-]*)=(\S+)')
DIR_RE = re.compile(r'^:::\s*([a-z][\w-]*)\b(.*)$')


def attrs(s):
    """key="value" and key=value pairs; a bare word (callout gold) becomes word=True."""
    out = {}
    for m in ATTR_RE.finditer(s or ""):
        if m.group(1):
            out[m.group(1)] = m.group(2)
        else:
            out[m.group(3)] = m.group(4)
    for w in ATTR_RE.sub(" ", s or "").split():
        out.setdefault(w, True)
    return out


def _source_after(lines, i):
    """The `source:` line directly under a heading, and the index after it."""
    j = i + 1
    while j < len(lines) and not lines[j].strip():
        j += 1
    if j < len(lines) and lines[j].strip().startswith("source:"):
        return lines[j].strip()[len("source:"):].strip(), j + 1
    return None, i + 1


def blocks(md):
    lines = md.split("\n")
    i, n = 0, len(lines)
    out = []
    while i < n:
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if s.startswith("<!--"):
            while i < n and "-->" not in lines[i]:
                i += 1
            i += 1
            continue
        m = DIR_RE.match(s)
        if m:
            name, a = m.group(1), attrs(m.group(2))
            body = []
            i += 1
            while i < n and lines[i].strip() != ":::":
                body.append(lines[i])
                i += 1
            i += 1
            out.append(("dir", (name, a, body)))
            continue
        if s.startswith("# "):
            out.append(("h1", s[2:].strip()))
            i += 1
            continue
        if s.startswith("## ") or s.startswith("### "):
            lvl = "h2" if s.startswith("## ") else "h3"
            src, i = _source_after(lines, i)
            out.append((lvl, (s.split(" ", 1)[1].strip(), src)))
            continue
        if s.startswith("source:"):
            i += 1          # a stray source line belongs to no heading; fact_gate reports it
            continue
        if s.startswith("!["):
            m = re.match(r'^!\[(.*)\]\(([^)]+)\)\s*$', s, re.DOTALL)
            if m:
                out.append(("image", (m.group(1), m.group(2))))
                i += 1
                continue
        if "|" in s and i + 1 < n and re.match(r'^\s*\|?[\s:|-]+\|[\s:|-]+$', lines[i + 1]):
            buf = []
            while i < n and "|" in lines[i]:
                buf.append(lines[i])
                i += 1
            out.append(("table", buf))
            continue
        buf = [line]
        i += 1
        while i < n and lines[i].strip() and not DIR_RE.match(lines[i].strip()) and not lines[i].startswith("#"):
            buf.append(lines[i])
            i += 1
        kind = ("ol" if re.match(r'^\s*\d+\.\s', buf[0]) else
                "ul" if re.match(r'^\s*[-*]\s', buf[0]) else None)
        if kind:
            # A list broken by blank lines is still ONE list (Unsigned Sign, 2026-09-13).
            while True:
                j = i
                while j < n and not lines[j].strip():
                    j += 1
                if j >= n:
                    break
                nxt = lines[j]
                cont = (re.match(r'^\s{2,}\S', nxt) or
                        (kind == "ol" and re.match(r'^\s*\d+\.\s', nxt)) or
                        (kind == "ul" and re.match(r'^\s*[-*]\s', nxt) and
                         len(nxt) - len(nxt.lstrip()) == len(buf[0]) - len(buf[0].lstrip())))
                if not cont:
                    break
                buf.append("")
                i = j
                while i < n and lines[i].strip():
                    buf.append(lines[i])
                    i += 1
            out.append((kind, buf))
            continue
        out.append(("p", "\n".join(buf).strip()))
    return out


MARK_RE = re.compile(r'^(\s*)(?:\d+\.|[-*+])\s+(.*)')


def _kids(lines):
    lines = list(lines)
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return []
    cut = min(len(l) - len(l.lstrip()) for l in lines if l.strip())
    lines = [l[cut:] if l.strip() else "" for l in lines]
    out, chunk = [], []

    def flush():
        if not chunk:
            return
        if MARK_RE.match(chunk[0]):
            out.append(("ol" if re.match(r'^\s*\d+\.', chunk[0]) else "ul", list(chunk)))
        else:
            out.append(("p", " ".join(x.strip() for x in chunk)))
        chunk.clear()
    for l in lines:
        if l.strip():
            chunk.append(l)
        else:
            flush()
    flush()
    return out


def list_tree(buf):
    """[(item text, [child blocks])]; a wrapped item stays one item."""
    base, raw = None, []
    for ln in buf:
        m = MARK_RE.match(ln)
        indent = len(ln) - len(ln.lstrip())
        if m and ln.strip() and (base is None or indent == base):
            base = indent if base is None else base
            raw.append([m.group(2), []])
            continue
        if not raw:
            if ln.strip():
                raw.append([ln.strip(), []])
            continue
        raw[-1][1].append(ln)
    items = []
    for text, cont in raw:
        k = 0
        while k < len(cont) and cont[k].strip():
            text = text + " " + cont[k].strip()
            k += 1
        items.append((text, _kids(cont[k:])))
    return items


def table_rows(buf):
    rows = [[c.strip() for c in re.split(r'(?<!\\)\|', r.strip().strip("|"))] for r in buf if "|" in r]
    return [r for r in rows if not re.match(r'^[\s:-]+$', "".join(r))]


def kv(body):
    """`key: value` lines of a directive body (opener)."""
    out = {}
    for ln in body:
        m = re.match(r'^\s*([a-z]+):\s*(.*)$', ln)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def checks(body):
    """`+ allowed` / `- not allowed` lines -> [(ok, text)]."""
    out = []
    for ln in body:
        m = re.match(r'^\s*([+-])\s+(.*)$', ln)
        if m:
            out.append((m.group(1) == "+", m.group(2).strip()))
        elif out and ln.strip():
            out[-1] = (out[-1][0], out[-1][1] + " " + ln.strip())
    return out


def letters(body):
    """`S | Safety First | meaning | what you do` lines -> [(letter, name, meaning, do)]."""
    out = []
    for ln in body:
        if "|" in ln and ln.strip():
            parts = [x.strip() for x in ln.strip().strip("|").split("|")]
            parts += [""] * (4 - len(parts))
            out.append(tuple(parts[:4]))
    return out


def steps(body):
    """`1. Title — detail` lines -> [(title, detail)]."""
    out = []
    for text, _ in list_tree([l for l in body if l.strip()]):
        t, _, d = text.partition(" — ")
        out.append((t.strip(), d.strip()))
    return out


if __name__ == "__main__":
    sample = """# T

::: opener
family: A line.
photo: slot
overlay: A promise.
:::

## 1.1 A ==word== here
source: content/raw/ch01/x.md "q"

Para one
continues.

::: checks title="Uniform"
+ Navy trousers
- Jeans
:::

::: steps
1. Wash — Both hands.
2. Glove — New pair.
:::

::: table caption="T" ref=master-sheet
| a | b |
|---|---|
| 1 | 2 |
:::

- one
- two
"""
    b = blocks(sample)
    kinds = [x[0] for x in b]
    assert kinds == ["h1", "dir", "h2", "p", "dir", "dir", "dir", "ul"], kinds
    assert b[2][1] == ("1.1 A ==word== here", 'content/raw/ch01/x.md "q"'), b[2]
    assert checks(b[4][1][2]) == [(True, "Navy trousers"), (False, "Jeans")]
    assert steps(b[5][1][2]) == [("Wash", "Both hands."), ("Glove", "New pair.")]
    assert table_rows(b[6][1][2]) == [["a", "b"], ["1", "2"]]
    assert b[6][1][1] == {"caption": "T", "ref": "master-sheet"}
    assert attrs('gold title="Gold standard"') == {"title": "Gold standard", "gold": True}
    assert kv(b[1][1][2])["overlay"] == "A promise."
    assert letters(["S | Safety First | Safety comes before speed. | Follow the checklist every time."]) == [("S", "Safety First", "Safety comes before speed.", "Follow the checklist every time.")]
    print("md.py fixtures ok")
