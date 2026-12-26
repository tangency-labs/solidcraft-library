#!/usr/bin/env python3
"""Read the body of MIL-HDBK-5J design-allowables tables by word position.

The Basis row (A, B and S marks) fixes the columns. Each number in a strength row goes to the
nearest column. A row that doesn't put exactly one entry in every column is reported as a
problem and never filled in by guessing.
"""
import html
import re
import subprocess

STRENGTH = ("Ftu", "Fty", "Fcy", "Fsu", "Fbru", "Fbry", "e")
# The PDF's symbol font has no text encoding for these.
SIGNS = {0x06: "\u2264", 0x07: "\u2265", 0x226: "\u03c9", 0x12e: "\u03b1", 0x130: "\u03b5"}
CELL = re.compile(r"^(\d+(?:\.\d+)?)((?:[a-z](?:,[a-z])*)?)$")


def words(pdf, page):
    """The page's words as (x0, y0, x1, y1, text), turned upright."""
    out = subprocess.run(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), pdf, "-"],
                         check=True, capture_output=True, text=True).stdout
    found = []
    for m in re.finditer(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</word>', out):
        found.append((*map(float, m.groups()[:4]), html.unescape(m[5]).translate(SIGNS)))
    long = [w for w in found if len(w[4]) > 4]
    found = [w for w in found if 62 < (w[1] + w[3]) / 2 < 745]  # not the page's running head or number
    if sum(w[3] - w[1] > w[2] - w[0] for w in long) > len(long) / 2:  # a table printed sideways
        found = [(792 - y1, x0, 792 - y0, x1, t) for x0, y0, x1, y1, t in found]
    return found


def lines(found, slack=3.0):
    """Words grouped into printed lines. Raised and lowered marks join the line they belong to."""
    rows = []
    small = [w for w in found if w[3] - w[1] < 7.5 and not re.fullmatch(r"\.+", w[4])]
    for w in sorted((w for w in found if w not in small), key=lambda w: (w[1] + w[3]) / 2):
        y = (w[1] + w[3]) / 2
        if rows and y - rows[-1][0] <= slack:
            rows[-1][1].append(w)
        else:
            rows.append([y, [w]])
    for w in small:
        y = (w[1] + w[3]) / 2
        near = min(rows, key=lambda r: (abs(r[0] - y) + 0.2 * min(gap(w, o) for o in r[1])), default=None)
        if near and abs(near[0] - y) <= 7:
            near[1].append(w)
        else:
            rows.append([y, [w]])
    return [sorted(r[1]) for r in sorted(rows, key=lambda r: r[0])]


def gap(a, b):
    """The sideways distance between two words."""
    return max(a[0] - b[2], b[0] - a[2], 0)


def is_leader(text):
    return re.fullmatch(r"\.+", text) is not None and text != "..."


MODULI = ("E", "Ec")


def read(pdf, page):
    """The table's body: {"basis", "marks", "rows", "spans", "heads", "problems", "header"}.

    "rows" maps (property, grain direction or e/D) to one cell per column. A cell is None for
    "..." or (number text, note letters). "spans" maps (E, Ec, G, mu or density, sub-row) to the
    printed (number text, middle) pairs, whose values each cover several columns: `spread` gives
    them to the columns. "header" holds the words above the Basis row, for checking the header
    written in tables.py.
    """
    rows = lines(words(pdf, page))
    start = next((i for i, r in enumerate(rows) if r[0][4] == "Basis"), None)
    if start is None:
        return {"problems": ["no Basis row"]}
    at = start if any(w[4] in ("A", "B", "S") for w in rows[start]) else start + 1
    found = [w for w in rows[at] if w[4] in ("A", "B", "S")]
    if not found:
        return {"problems": ["the Basis row has no A, B or S"]}
    marks, basis = [middle(w) for w in found], [w[4] for w in found]
    step = min((b - a for a, b in zip(marks, marks[1:])), default=60)
    left = marks[0] - min(max(step / 2, 14), 30)
    out, spans, problems, heads, prop = {}, {}, [], {}, None
    for r in rows[at + 1:]:
        joined = " ".join(w[4] for w in r)
        name = " ".join(w[4].rstrip(".") for w in r if w[0] < left - 20 and w[4].strip("."))
        tight = name.replace(" ", "")
        cells = [w for w in r if middle(w) > left and not is_leader(w[4])]
        values = [(w[4], middle(w)) for w in cells if re.fullmatch(r"\d+(\.\d+)?", w[4])]
        head = re.match(r"^(Ftu|Fty|Fcy|Fsu|Fbru|Fbry|e)([a-z](?:,[a-z])*)?,([a-z](?:,[a-z])*)?(?=ksi|percent)", tight)
        if joined.startswith("Physical Properties"):
            prop = "physical"
            continue
        if prop == "physical":
            if re.search(r"lb\.?/in", joined):
                spans["density", None] = [(w[4], middle(w)) for w in r if re.fullmatch(r"0?\.\d+", w[4])]
            continue
        if head:
            prop = head[1]
            if head[2] or head[3]:
                heads[prop] = (head[2] or "") + (head[3] or "")
            if prop != "Fsu":
                continue
            if not cells:  # its values are on lines of their own, by shear plane
                prop = "Fsu by plane"
                continue
            key = ("Fsu", None)
        elif m := re.match(r"^(Ec?),", tight):
            prop = m[1]
            if values:
                spans[prop, None] = values
            continue
        elif tight.startswith("G,"):
            prop = "G"
            spans["G", None] = values
            continue
        elif r[0][4] in ("\u00b5", "\u03bc"):
            prop = "mu"
            spans["mu", None] = values
            continue
        elif prop in MODULI and values:
            spans[prop, tight.replace("45(", "45")] = values
            continue
        elif prop in STRENGTH and re.match(r"^(L|LT|ST|T|45\()(?!\S)", name):
            key = (prop, name.split()[0].replace("45(", "45"))
        elif prop in ("Fbru", "Fbry") and (m := re.search(r"e/D ?= ?(\d\.\d)", name)):
            key = (prop, m[1])
        elif prop == "Fsu by plane" and (m := re.match(r"^([LTS]{1,2}-[LTS]{1,2})", name)):
            key = ("Fsu", m[1])
        else:
            if prop in STRENGTH and any(CELL.match(w[4]) or re.fullmatch(r"[a-z]", w[4]) for w in cells):
                problems.append(f"unread line under {prop}: {joined[:90]}")
            continue
        if key in out:
            problems.append(f"{key} printed twice")
            continue
        got = [[] for _ in marks]
        for w in cells:
            if w[4] == "..." or CELL.match(w[4]) or re.fullmatch(r"[a-z](,[a-z])*", w[4]):
                got[nearest(marks, w)].append(w[4])
            else:
                problems.append(f"{key}: odd entry {w[4]!r}")
        row = []
        for column, texts in enumerate(got):
            text = "".join(t for t in texts if t != "...")
            if m := CELL.match(text):
                row.append((m[1], m[2]))
            elif not text:
                if not texts:
                    problems.append(f"{key}: column {column} ({basis[column]}) is blank")
                row.append(None)
            elif re.fullmatch(r"[a-z]", text):
                row.append(("", text))
            else:
                problems.append(f"{key}: column {column} ({basis[column]}) reads {texts}")
                row.append(None)
        out[key] = row
    return {"basis": basis, "marks": marks, "rows": out, "spans": spans, "heads": heads, "problems": problems,
            "header": [w for r in rows[:at] for w in r]}


def spread(values, marks, basis, slack=9.0):
    """Give values that each cover several columns to those columns.

    A value is printed in the middle of the columns it covers, so the columns are cut into as
    many neighbouring groups as there are values, never between an A and its B, such that every
    value sits in the middle of its group. Returns one number text per column, or None when no
    cut puts every value within `slack` points of its group's middle.
    """
    n, k = len(marks), len(values)
    if k == 0:
        return None
    if k == 1:
        return [values[0][0]] * n
    cuts = [i for i in range(n + 1) if i in (0, n) or not (basis[i - 1] == "A" and basis[i] == "B")]
    best = {(0, 0): (0.0, [])}
    for v, (text, x) in enumerate(values):
        for end in cuts:
            options = [(best[v, begin][0] + off * off, best[v, begin][1] + [text] * (end - begin))
                       for begin in cuts if begin < end and (v, begin) in best
                       for off in [abs((marks[begin] + marks[end - 1]) / 2 - x)] if off <= slack]
            if options:
                best[v + 1, end] = min(options)
    return best[k, n][1] if (k, n) in best else None


def middle(w):
    return (w[0] + w[2]) / 2


def nearest(marks, w):
    return min(range(len(marks)), key=lambda i: abs(marks[i] - middle(w)))
