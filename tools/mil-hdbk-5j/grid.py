"""Read a MIL-HDBK-5J table by its ruled cells. Needs pdfplumber, and pdftotext for the words.

`grid` gives the table as rows of cells. A cell is (first column, last column, text), where the
columns are the ones ruled off in the Basis row. Raised marks follow their word as ^a.
"""
import re

import pdfplumber

from read_tables import words

HEADS = ("Specification", "Alloy", "Form", "Temper", "Condition", "Heat", "Thickness", "Diameter", "Cross", "Basis",
         "Size", "Location", "Class", "Strength", "Orientation", "Processing", "Cold", "Quality", "Area", "Thickness,")


def rules(page, sideways):
    """The page's rules, turned upright: (vertical [x, top, bottom], horizontal [y, left, right])."""
    vertical, horizontal = [], []
    for l in page.lines + page.rects:
        x0, x1, y0, y1 = l["x0"], l["x1"], l["top"], l["bottom"]
        if sideways:
            x0, x1, y0, y1 = 792 - y1, 792 - y0, x0, x1
        if x1 - x0 < 2 and y1 - y0 > 3:
            vertical.append(((x0 + x1) / 2, y0, y1))
        elif y1 - y0 < 2 and x1 - x0 > 3:
            horizontal.append(((y0 + y1) / 2, x0, x1))
    return vertical, horizontal


def merged(values, slack=2.5):
    out = []
    for v in sorted(values):
        if not out or v - out[-1] > slack:
            out.append(v)
    return out


def is_leader(text):
    return re.fullmatch(r"\.{1,}", text) is not None and text != "..."


def text_of(found):
    """Words in reading order, raised letters as ^a, dot leaders dropped."""
    lines = []
    for w in sorted(found, key=lambda w: (w[1] + w[3]) / 2):
        y = (w[1] + w[3]) / 2
        if w[3] - w[1] < 7.5 and lines:
            near = min(lines, key=lambda l: abs(l[0] - y))
            if abs(near[0] - y) <= 7:
                near[1].append(w)
                continue
        if lines and abs(y - lines[-1][0]) <= 3.5:
            lines[-1][1].append(w)
        else:
            lines.append([y, [w]])
    out = []
    for _, line in lines:
        for w in sorted(line):
            text = w[4]
            if is_leader(text):
                continue
            text = re.sub(r"\.{4,}$", "", text)
            if not text:
                continue
            small = w[3] - w[1] < 7.5
            if small and re.fullmatch(r"[a-z](,[a-z])*,?", text) and out:
                out[-1] += "^" + text.strip(",")
            else:
                out.append(text)
    return " ".join(out)


def grid(pdf, path, number):
    page = pdf.pages[number - 1]
    raw = words(path, number)
    long = [w for w in page.extract_words(keep_blank_chars=False) if len(w["text"]) > 4]
    # `words` has already turned a sideways page; tell by where its Basis word is in the original.
    sideways = sum(1 for w in long if w["bottom"] - w["top"] > w["x1"] - w["x0"]) > len(long) / 2
    vertical, horizontal = rules(page, sideways)
    label = next((w for w in raw if re.match(r"Basis", w[4])), None)
    if not label or not vertical:
        return None
    y = (label[1] + label[3]) / 2
    edges = []
    for at in [y] + [y + d for d in (-14, 24, 36, 48, 60)]:
        found = merged(x for x, top, bottom in vertical if top - 1 <= at <= bottom + 1 and x > label[2])
        if len(found) > len(edges):
            edges = found
    below = y + 12
    if not edges:
        return None
    right = max(b for _, _, b in horizontal)
    if right - edges[-1] > 8:
        edges.append(right)
    left = edges[0]
    n = len(edges) - 1
    top = min(t for x, t, _ in vertical if abs(x - left) < 3)
    bottom = max(b for x, _, b in vertical if abs(x - left) < 3)
    column = lambda x: max(0, min(n - 1, sum(e <= x + 0.5 for e in edges) - 1))  # noqa: E731

    def cut(y0, y1, found):
        """The words of one ruled row as cells."""
        mid = (y0 + y1) / 2
        inner = merged(x for x, t, b in vertical if t - 1 <= mid <= b + 1)
        inner = [e for e in edges if any(abs(e - x) < 3 for x in inner)]
        if not inner or inner[0] != left:
            inner = [left] + inner
        if inner[-1] != edges[-1]:
            inner.append(edges[-1])
        cells = []
        for a, b in zip(inner, inner[1:]):
            inside = [w for w in found if a - 1 <= (w[0] + w[2]) / 2 < b - 1 or (b == inner[-1] and (w[0] + w[2]) / 2 >= b - 1)]
            if any(not is_leader(w[4]) for w in inside):
                cells.append((column(a + 1), column(b - 2), text_of(inside)))
        return cells

    inside = [w for w in raw if top - 3 <= (w[1] + w[3]) / 2 <= bottom + 3]
    labels = [w for w in inside if (w[0] + w[2]) / 2 < left - 1 or w[0] < left - 40]
    values = [w for w in inside if w not in labels]
    # Header rows run from one full-width rule to the next.
    stops = merged([h for h, a, b in horizontal if top - 2 <= h <= y + 25 and b > left + 5], 3)
    header = []
    for y0, y1 in zip(stops, stops[1:]):
        name = text_of([w for w in labels if y0 - 2 <= (w[1] + w[3]) / 2 <= y1])
        row = cut(y0, y1, [w for w in values if y0 <= (w[1] + w[3]) / 2 <= y1])
        if row or name:
            header.append((name, row, y1))
        if name.startswith("Basis") or "Basis" in name:
            below = y1
            break
    lines = []
    big = sorted((w for w in inside if (w[1] + w[3]) / 2 > below and w[3] - w[1] >= 7.5), key=lambda w: (w[1] + w[3]) / 2)
    for w in big:
        m = (w[1] + w[3]) / 2
        if lines and m - lines[-1][0] <= 3:
            lines[-1][1].append(w)
        else:
            lines.append([m, [w]])
    for w in inside:
        m = (w[1] + w[3]) / 2
        if m > below and w[3] - w[1] < 7.5 and lines:
            near = min(lines, key=lambda l: (abs(l[0] - m) + (0 if any(abs(o[2] - w[0]) < 4 for o in l[1]) else 2)))
            if abs(near[0] - m) <= 7:
                near[1].append(w)
    # A label can sit a few points above or below its values: join a line that has only one of them.
    joined = []
    for m, found in lines:
        only_label = all(w in labels for w in found)
        if joined and m - joined[-1][0] <= 6.5 and only_label != all(w in labels for w in joined[-1][1]) \
                and (only_label or not any(w in labels for w in found)) \
                and (all(w in labels for w in joined[-1][1]) or not any(w in labels for w in joined[-1][1])):
            joined[-1][1].extend(found)
        else:
            joined.append([m, found])
    # Values printed a little off their row's line, in columns the row leaves empty, belong to it.
    whole = []
    for m, found in joined:
        if whole and m - whole[-1][0] <= 6.5 and any(w in labels for w in whole[-1][1] + found) \
                and not (any(w in labels for w in whole[-1][1]) and any(w in labels for w in found)):
            there = {column((w[0] + w[2]) / 2) for w in whole[-1][1] if w not in labels and not is_leader(w[4])}
            here = {column((w[0] + w[2]) / 2) for w in found if w not in labels and not is_leader(w[4])}
            if there and here and not there & here:
                whole[-1][1].extend(found)
                continue
        whole.append([m, found])
    body = []
    for m, found in whole:
        name = text_of([w for w in found if w in labels])
        body.append((name, cut(m - 1, m + 1, [w for w in found if w not in labels])))
    return {"columns": n, "header": [(a, b) for a, b, _ in header], "body": body}


def open_pdf(path):
    return pdfplumber.open(path)
