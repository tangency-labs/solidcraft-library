"""Cards for the handbook's other tables, read by their ruled cells (grid.py).

Unlike aluminium sheet and plate (tables.py), these headers are read from the page itself. What
a table prints in its own way is written by hand in `odd.py`. A printed number that no rule here
places stops the build.
"""
import re

import odd
from grid import grid, open_pdf
from make_cards import (BTU_HR_FT_F, BTU_LB_F, DIRECTIONS, KSI, LB_IN3, NAMES, SOURCE, apart, expansion_range, join, kelvin, num,
                        schema_version, shared_key)

LIBRARIES = {
    "extrusions": ("MIL-HDBK-5J aluminium bar, tube and extrusions", "mil-hdbk-5j.aluminium-bar-tube-extrusions"),
    "forgings": ("MIL-HDBK-5J aluminium forgings and castings", "mil-hdbk-5j.aluminium-forgings-castings"),
    "steels": ("MIL-HDBK-5J steels", "mil-hdbk-5j.steels"),
    "magnesium": ("MIL-HDBK-5J magnesium alloys", "mil-hdbk-5j.magnesium"),
    "titanium": ("MIL-HDBK-5J titanium alloys", "mil-hdbk-5j.titanium"),
    "heat": ("MIL-HDBK-5J heat-resistant alloys", "mil-hdbk-5j.heat-resistant"),
    "other": ("MIL-HDBK-5J other alloys", "mil-hdbk-5j.other"),
}
SPEC = re.compile(r"(?:AMS \d+|AMS-[A-Z0-9/-]*\d|ASTM [A-Z] ?\d+|MIL-[A-Z0-9/-]*\d|QQ-[A-Z0-9/-]*\d|WW-[A-Z0-9/-]*\d)"
                  r"(?:,? (?:and )?Comp\.? [A-Z]+-\d)?")
VALUE = re.compile(r"^(?:([a-z](?:,[a-z])*) )?(\d+(?:\.\d+)?)(?:\^([a-z,]+))?$")
FIELDS = [("specification", r"^Specification"), ("alloy", r"^(Alloy|Designation)"), ("comp", r"^Comp"), ("form", r"^Form"),
          ("condition", r"^(Temper|Condition)"), ("area", r"^Cross"), ("outside", r"^Outside"), ("width", r"^Width"),
          ("location", r"^Location"), ("class", r"^Strength Class"), ("layup", r"^Laminate"),
          ("thickness", r"^(Wall |Nominal )?(Thick|Diameter|thick)"), ("basis", r"^Basis")]


def tidy(text):
    """A header cell's text: breaks after a hyphen closed, temperature signs restored."""
    text = re.sub(r"(?<=[\w/])- (?=[\w])", "-", text).replace("(F", " °F").replace("  ", " ")
    return re.sub(r"\s+,", ",", text).strip()


def split_notes(text):
    """(text without note letters, the letters)."""
    letters = [c for m in re.findall(r"\^([a-z,]+)", text) for c in m if c != ","]
    return tidy(re.sub(r"\^[a-z,]+", "", text)), letters


def span_of(text):
    """The printed dimension as (least, most) in inches, either None when it isn't given."""
    n = r"(\d*\.?\d+)"
    text = text.replace("Up to", "≤").replace(", exclusive", "").replace(" ", "")
    text = re.sub(r"(wall|in\.O\.D\.|in\.)$", "", text)
    if m := re.fullmatch(rf"[>≥]?{n}(?:-|to){n}", text):
        return m[1], m[2]
    if m := re.fullmatch(rf"[<≤]{n}", text):
        return None, m[1]
    if m := re.fullmatch(rf"[>≥]{n}", text):
        return m[1], None
    if m := re.fullmatch(rf"O\.D\.>{n}Wall>{n}", text):
        return m[2], None
    if m := re.fullmatch(n, text):
        return m[1], m[1]
    return None, None


def area_of(text):
    """The printed cross-section area as (least, most) in square inches, or None."""
    text = text.replace(" ", "")
    if m := re.fullmatch(r"[>\u2265](\d+)(?:-|,)?[<\u2264](\d+)", text):
        return m[1], m[2]
    low, high = span_of(text)
    return (low, high) if low or high else None


def said(text, unit="in."):
    """A printed dimension in words."""
    text = tidy(text)
    for sign, word in (("≤", "up to "), ("<", "under "), ("≥", "from "), (">", "over ")):
        text = re.sub(rf"^{sign}\s*", word, text)
    text = re.sub(r"(?<=\d)-(?=\d)", " to ", text)
    if re.search(r"\d$", text):
        text += f" {unit}"
    return text[0].lower() + text[1:] if text[:2] in ("Up",) else text


def form_of(text, low, high):
    """The product form a header's Form cell and thickness name, or None when it names several."""
    t = text.lower()
    if "casting" in t:
        return "casting"
    kinds = {"extrusion": r"extru|profile", "hand_forging": r"hand forging", "forging": r"(?<!hand )forging|ring",
             "tube": r"tub(e|ing)|pipe", "bar": r"\bbars?\b|\brods?\b|shapes?|round|square|hexagon",
             "sheet": r"sheet|strip", "plate": r"plate"}
    found = [k for k, p in kinds.items() if re.search(p, t)]
    if "extrusion" in found:
        found = ["extrusion"]
    if set(found) == {"sheet", "plate"}:
        if high and float(high) <= 0.1875:
            return "sheet"
        if low and float(low) >= 0.25:
            return "plate"
        return None
    return found[0] if len(found) == 1 else None


SHORT = [(r"solution,? .*stabili.*precip.*", "sta"), (r"solution treated,? cold drawn,? and aged", "cold-drawn-aged"),
         (r"solution treated and cold drawn", "cold-drawn"), (r"(alpha-beta.*annealed)", "annealed"),
         (r"solution treated and stabilized", "stabilized"), (r"solution treated and aged.*", "sta"),
         (r"solution treated.*", "st"), (r"sta \(duplex annealed\)", "sta"), (r"sta \(.*", "sta"),
         (r"quenched and tempered", "qt"), (r"normalized and tempered.*", "nt"), (r"normalized", "n"),
         (r"stress relieved.*", "sr"), (r"annealed and aged", "aa"), (r"equalized and aged", "ea"),
         (r"air-cool annealed", "annealed"), (r"maraged at.*", "maraged"), (r"heat treated.*", "ht"),
         (r"hot pressed.*", "hot-pressed"), (r"as cast", "cast"), (r"(\d+) anneal", r"\1-anneal")]


def slug(text):
    t = text.lower()
    for pattern, short in SHORT:
        if re.fullmatch(pattern, t):
            t = re.sub(pattern, short, t)
            break
    t = t.replace("¼", "quarter").replace("½", "half").replace("¾", "three-quarter").replace("é", "e")
    return re.sub(r"[^a-z0-9.]+", "-", t).strip("-.")


def footnotes(text):
    """The page's footnotes, whole: {letter: text}."""
    body = re.split(r"\n[^\n]*(?:See Fig|see Fig|\.\.\. *$|C, K|K and|α)[^\n]*", text)
    start = text.find("Physical Prop", text.find("Mechanical Prop"))
    notes, letter = {}, None
    for line in text[start:].splitlines()[1:]:
        line = line.strip()
        m = re.match(r"^([a-h])\s+([A-Z\"“0-9>].*)$", line)
        if m and not re.match(r"^\S+$", line):
            letter = m[1]
            notes[letter] = (notes[letter] + " " if letter in notes else "") + m[2]
        elif re.match(r"^(\d-\d+|MIL-HDBK-5J|31 January 2003|Note:.*|Table .*)$", line):
            letter = None if line.startswith(("Note", "Table")) else letter
        elif letter and line:
            notes[letter] += " " + line
    del body
    return {k: re.sub(r"\s+", " ", v.replace("(F", "°F").replace("15(", "15°")).strip() for k, v in notes.items()}


class Table:
    """One page read into columns, value rows and notes."""

    def __init__(self, pdf, path, page, text):
        fix = odd.PAGES.get(page, {})
        g = grid(pdf, path, page)
        if not g:
            raise SystemExit(f"PDF page {page}: no ruled table")
        self.page, self.n = page, g["columns"]
        m = re.search(r"Table\s+([2-7]\.[\d.]+ ?\([a-z]\d?\))\.?\s+(.*?)(?:\n\s*(?:Specification|Alloy|Designation)|\n\n)", text, re.S)
        self.number = m[1].replace(" ", "")
        printed = re.findall(r"^\s*([2-7]-\d+)\s*$", text, re.M) or re.findall(r"^([2-7]-\d+)", text, re.M)
        self.where = f"Table {self.number}, page {printed[-1]}"
        self.notes = footnotes(text) | fix.get("notes", {})
        self.fields, self.header_notes, self.problems = {}, {}, []
        for name, cells in fix.get("header", g["header"]):
            kind = next((k for k, p in FIELDS if re.search(p, name.strip())), None)
            if kind is None and not name.strip() and cells and cells[0][2].startswith("Comp"):
                kind = "comp"
            if kind is None:
                if cells:
                    self.problems.append(f"header {name!r} {cells}")
                continue
            row = self.fields.setdefault(kind, [""] * self.n)
            marks = self.header_notes.setdefault(kind, [[] for _ in range(self.n)])
            label_notes = split_notes(name)[1]
            if kind == "thickness":
                self.thickness_label = split_notes(name)[0]
            for a, b, cell in cells:
                shown, letters = split_notes(cell)
                letters = [fix.get("relabel", {}).get((kind, x), x) for x in letters]
                for c in range(a, b + 1):
                    row[c] = shown
                    marks[c] += letters + label_notes
        if self.fields.get("basis") is None or fix.get("basis"):
            self.fields["basis"] = list(fix.get("basis", ""))
        self.rows, self.heads, self.spans, self.physical, self.s_basis = [], {}, {}, [], set()
        self.extra_notes, self.remark = fix.get("extra_notes", []), fix.get("remark")
        self.read_body(fix.get("body", g["body"]), fix)

    def read_body(self, body, fix):
        prop, pending = None, None
        for name, cells in body:
            if (name, len(cells)) in fix.get("ignore", ()):
                continue
            # Values a line below their label.
            if not name and pending and cells:
                name = pending
            pending = name if name and not cells else None
            if name.startswith(chr(0x3b5)) or re.match(r"^e t[a-z] ?, percent", name):
                prop = "strain"
                self.heads[prop] = ["d" if name.startswith(chr(0x3b5)) else "c"]
                continue
            plain, letters = split_notes("Ec, 10 3 ksi" if re.match(r"^E ?, 10 3 ksi\^c", name) else re.sub(r"^E ?\^c", "Ec", name))
            tight = plain.replace(" ", "").rstrip(".:").replace("(S-basis)", "")
            if any("See Table" in c[2] or "see Table" in c[2] for c in cells):
                self.see = [c for c in cells if "able" in c[2]]
                cells = [c for c in cells if "able" not in c[2]]
            tight = re.sub(r"^(R|Red\.inArea),(?=percent)", "RA,", tight)
            m = re.match(r"^(Ftu|Fty|Fcy|Fsu|Fsy|Fbru|Fbry|e|RA|KIc|KIC)([a-z])?,?(?=ksi|percent)", tight)
            if m and m[2]:
                letters = letters + [m[2]]
            if tight.startswith("Mechanical") or tight.startswith("Physical"):
                if tight.startswith("Mech"):
                    self.heads["all"] = letters
                prop = "physical" if tight.startswith("Phys") else None
                continue
            if m and prop != "physical":
                prop = m[1]
                # Elongation is S-basis, unless a table with A and B columns prints a value in each.
                if "S-basis" in name or "S basis" in name:
                    self.s_basis.add(prop)
                if letters:
                    self.heads[prop] = letters
                if "Estimate" in tight:
                    self.heads.setdefault(prop, []).append("estimate")
                rest = re.sub(r"^.*?(?:ksi|percent)[^:]*:?", "", tight)
                if cells:
                    which = rest if rest in DIRECTIONS else None
                    self.add(prop, which, letters, cells, "S-basis" in name)
                continue
            if re.match(r"^E3?c?,?(10|$|,)", tight):
                prop = "Ec" if tight.startswith(("Ec", "E3c")) or name.startswith("E 3^c") else "E"
                self.span(prop, None, cells)
                continue
            if tight.startswith("G,"):
                prop = "G"
                self.span("G", None, cells)
                continue
            if ord(tight[:1] or " ") in (0xb5, 0x3bc) or (prop == "G" and tight == ")"):
                prop = "mu"
                self.span("mu", None, cells)
                continue
            if "ω" in tight or "lb/in" in tight:
                prop = "physical"
                self.span("density", None, cells)
                continue
            if prop in ("E", "Ec", "G", "mu") and tight in ("L", "LT", "T", "ST", "Primary", "Secondary"):
                self.span(prop, tight, cells)
                continue
            if prop == "physical":
                if cells:
                    self.physical.append((plain, cells))
                continue
            if prop and (m := re.match(r"^(LT|ST|L|T)(?=$|,|\(e/D)", tight)) and prop not in ("E", "Ec", "G", "mu"):
                ratio = re.search(r"e/D=(\d\.\d)", tight)
                extra = re.search(r"in\d+inch(es)?", tight)
                key = (m[1], ratio[1]) if ratio else m[1]
                if extra:
                    key = (m[1], re.sub(r"in(\d+)inch(es)?", r"in \1 in.", extra[0]))
                self.add(prop, key, letters, cells, "S-basis" in name)
                continue
            if prop in ("Fbru", "Fbry") and (m := re.search(r"e/D=(\d\.\d)", tight)):
                self.add(prop, (None, m[1]), letters, cells, False)
                continue
            if prop == "Fsu" and (m := re.match(r"^([LTS]{1,2}-[A-Z]{1,2})", tight)):
                self.add("Fsu by plane", m[1], letters, cells, False)
                continue
            if re.search(r"percent|ksi", tight) and not cells:
                self.problems.append(f"unknown heading {name!r}")
            if any(re.search(r"\d", c[2]) for c in cells):
                self.problems.append(f"unread row under {prop}: {name!r} {cells}")
        self.spans |= fix.get("spans", {})
        self.physical += fix.get("physical", [])

    see = ()

    def add(self, prop, which, letters, cells, s_basis):
        self.rows.append((prop, which, letters, cells, s_basis))

    def span(self, key, sub, cells):
        row = [None] * self.n
        for a, b, text in cells:
            for c in range(a, b + 1):
                row[c] = text
        if (key, sub) in self.spans and any(row) and (key, sub) not in odd.PAGES.get(self.page, {}).get("spans", {}):
            self.problems.append(f"two rows of {key} {sub or ''}: {row}")
        self.spans[key, sub] = row


def cells_for(row_cells, group):
    """The printed text a row has for each column of a card; one value over both goes to the first."""
    out = {}
    for a, b, text in row_cells:
        inside = [c for c in group if a <= c <= b]
        if inside:
            out[inside[0]] = text
    return out


def make(table, group, meta):
    alloy_id, chapter, look = meta["id"], meta["library"], meta["look"]
    at = group[0]
    field = {k: v[at] for k, v in table.fields.items()}
    basis = [table.fields["basis"][c] for c in group]
    low, high = span_of(field.get("thickness", ""))
    note_uses, gaps, remarks, properties = {}, [], [], []

    def uses(letters, what):
        for letter in letters:
            if letter in table.notes:
                note_uses.setdefault(letter, [])
                if what not in note_uses[letter]:
                    note_uses[letter].append(what)
            elif letter != "estimate":
                table.problems.append(f"{what}: no footnote {letter!r}")

    for kind, marks in table.header_notes.items():
        uses(marks[at], {"condition": "the condition", "form": "the form", "thickness": "the thickness", "area": "the area",
                         "specification": "the specification", "alloy": "the alloy", "basis": "every value",
                         "class": "the strength class"}.get(kind, kind))
    uses(table.heads.get("all", []), "every mechanical property")
    for column, letter, what in table.extra_notes:
        if column is None or column == at:
            uses([letter], what)
    if table.remark:
        remarks.append(table.remark)
    specs = [s.replace(", Comp", " Comp").replace(" and Comp", " Comp").replace("Comp ", "Comp. ").replace("Comp.. ", "Comp. ")
             for s in SPEC.findall(field.get("specification", ""))]
    if field.get("comp"):
        specs = [f"{s} {field['comp']}" for s in specs]
    form = meta.get("form") or form_of(field.get("form", ""), low, high)
    condition = field.get("condition", "") or meta.get("condition", "")
    if condition in ("0",):
        condition = "O"
    tempers = []
    if re.match(r"^(T\d|H\d|O$|F$|TF|TH0)", condition):
        tempers = [t for t in re.split(r",? and |,? or |, |,", condition) if t]
        tempers = [t.strip() for t in tempers]
    thick = {}
    if low:
        thick["thickness_min_m"] = num(float(low) * 0.0254)
    if high:
        thick["thickness_max_m"] = num(float(high) * 0.0254)
    # What the stock's size and place are, on every value.
    stock = {}
    label = getattr(table, "thickness_label", "Thickness").lower()
    if re.search(r"dia", label):
        for end in ("min", "max"):
            if (value := thick.get(f"thickness_{end}_m")) is not None:
                stock[f"diameter_{end}_m"] = value
        if not label.startswith("thickness"):
            thick = {}
    outside = span_of(field.get("outside", ""))
    for end, inches in zip(("min", "max"), outside):
        if inches:
            stock[f"diameter_{end}_m"] = num(float(inches) * 0.0254)
    if area := area_of(field.get("area", "")):
        for end, inches in zip(("min", "max"), area):
            if inches:
                stock[f"area_{end}_m2"] = num(float(inches) * 0.0254**2)
    if form == "casting":
        if field.get("class"):
            stock["casting_class"] = field["class"]
        if place := {"Designated area": "designated_area", "Nondesignated area": "other_area", "Any area": "any_area",
                     "Any": "any_area", "Thick and thin areas": "any_area"}.get(field.get("location", "")):
            stock["casting_location"] = place

    def add(data, state, promise, direction=None, span=None, temperature=None, method=None, temperature_max=None):
        conditions = {}
        if temperature is not None:
            conditions["temperature_k"] = kelvin(temperature)
        if temperature_max is not None:
            conditions["temperature_max_k"] = kelvin(temperature_max)
        conditions["state"] = state
        if direction:
            conditions["direction"] = direction
        if method:
            conditions["method"] = method
        if form:
            conditions["product_form"] = form
        conditions |= (span or thick) | stock
        entry = {"data": data, "source_id": SOURCE["id"], "conditions": conditions}
        if promise:
            entry["basis"] = promise
        if any(shared_key(p) == shared_key(entry) and not apart(p["conditions"], conditions) for p in properties):
            return False
        properties.append(entry)
        return True

    left_off, seen_notes = {}, set()
    doubtful = odd.DOUBTFUL.get((table.page, at), [])
    remarks += [why for *_, why in doubtful]
    for prop, which, row_letters, cells, s_basis in table.rows:
        direction, ratio = which if isinstance(which, tuple) else (which, None)
        label = f"{prop} ({direction})" if direction else prop
        head_letters = table.heads.get(prop, [])
        for c, text in cells_for(cells, group).items():
            m = VALUE.match(text.replace(" ,", ","))
            if not m:
                found = split_notes(text)
                if re.fullmatch(r"[a-z](,[a-z])*", text):
                    uses([x for x in text if x != ","], label)
                elif found[0] not in ("...", "") or found[1]:
                    if found[0] == "...":
                        uses(found[1], label)
                    else:
                        table.problems.append(f"{table.where} {label}: reads {text!r}")
                continue
            letters = [x for x in (m[1] or "") + (m[3] or "") if x != ","]
            printed = m[2]
            mark = table.fields["basis"][c][:1]
            # An A column alone holds S-basis elongations; a row with a B value too means what its columns say.
            b_value = any(table.fields["basis"][a][:1] == "B" and re.search(r"\d", split_notes(x)[0]) for a, _, x in cells)
            if s_basis or (prop in ("e", "RA") and (prop in table.s_basis or not b_value)):
                mark = "S"
            every = letters + row_letters + head_letters
            seen_notes.update(every)
            dry = [x for x in every if "dry pin" in table.notes.get(x, "")]
            tests = [x for x in every if re.search(r"ASTM (Procedure )?B ?769", table.notes.get(x, ""))]
            if "estimate" in every or any(re.match(r"^(Estimated|Calculated value|These properties do not represent)", table.notes.get(x, ""))
                                          for x in every):
                promise = None
            elif any("based upon average" in table.notes.get(x, "") for x in every):
                promise = "typical"
            else:
                promise = {"A": "a_basis", "B": "b_basis", "S": "minimum"}.get(mark)
            if promise is None and mark and "estimate" in every:
                remarks.append("The handbook marks some of these values as estimates; those have no basis here.")
            shown = "S-basis" if prop in ("e", "RA") and mark == "S" else f"{mark}-basis column" if mark else "no basis"
            if any(p == prop and w == direction and mark in b for p, w, b, _ in doubtful):
                continue
            uses([x for x in every if x not in tests and (x not in dry or "3.1.2.1.1" in table.notes[x])], label)
            if prop == "RA":
                if not add({"kind": "reduction_of_area", "ratio": num(float(printed) / 100)},
                           f"{table.where}, {label} row, {shown}; printed {printed} percent", promise, DIRECTIONS.get(direction)):
                    table.problems.append(f"{table.where}: {label} is there twice")
                continue
            if prop == "Fsy":
                left_off.setdefault("shear yield strength", []).append(f"{printed} ksi")
                continue
            if prop == "strain":
                left_off.setdefault("total strain at failure", []).append(f"{direction} {printed} percent")
                continue
            if prop in ("KIc", "KIC"):
                left_off.setdefault("fracture toughness", []).append(printed)
                continue
            if prop == "Fsu by plane":
                left_off.setdefault("shear strength by plane", []).append(f"{direction} {printed} ksi ({mark}-basis)")
                continue
            if prop == "e":
                method = f"Gauge length {ratio[3:]}" if ratio and ratio.startswith("in ") else None
                if not add({"kind": "elongation_break", "ratio": num(float(printed) / 100)},
                           f"{table.where}, {label} row, {shown}; printed {printed} percent", promise, DIRECTIONS.get(direction),
                           method=method):
                    left_off.setdefault("elongation at a second gauge length", []).append(f"{printed} percent {ratio}")
                continue
            data = {"kind": NAMES[prop], "pa": num(float(printed) * KSI)}
            row = f"{label} row"
            method = None
            if prop in ("Fbru", "Fbry"):
                data["edge_distance_ratio"] = float(ratio)
                row = f"{label} row at e/D = {ratio}"
                method = "Dry pin (MIL-HDBK-5J section 1.4.7.1)" if dry else None
            elif tests:
                method = "ASTM B769"
            if not add(data, f"{table.where}, {row}, {shown}; printed {printed} ksi", promise, DIRECTIONS.get(direction), method=method):
                table.problems.append(f"{table.where}: {label} {ratio or ''} is there twice")

    see = [text for a, b, text in table.see if a <= at <= b]
    elongation = odd.elongation(table.page, at, condition, field, properties)
    if elongation and not any(p["data"]["kind"] == "elongation_break" for p in properties):
        cite, direction, rows, unit = elongation
        def overlaps(r):
            return (r[0] is None or high is None or float(r[0]) <= float(high)) and (r[1] is None or low is None or float(r[1]) >= float(low))
        rows = [r for r in rows if overlaps(r)]
        if rows:
            for start, end, percent in rows:
                bounds = {}
                lows, highs = [float(x) for x in (start, low) if x], [float(x) for x in (end, high) if x]
                if lows:
                    bounds["thickness_min_m"] = num(max(lows) * 0.0254)
                if highs:
                    bounds["thickness_max_m"] = num(min(highs) * 0.0254)
                add({"kind": "elongation_break", "ratio": num(float(percent) / 100)}, f"{cite}; printed {percent} percent",
                    "minimum", DIRECTIONS.get(direction), bounds or None, method=unit)
    elif see and not elongation:
        remarks.append(f"The handbook gives its elongation in {re.sub('^[Ss]ee ', '', see[0])}, by form and thickness.")

    def printed_at(key, sub=None):
        row = table.spans.get((key, sub))
        text = row[at] if row else None
        if not text:
            return None, []
        shown, letters = split_notes(text)
        m = re.match(r"^(\d*\.?\d+)", shown)
        return (m[1] if m else None), letters

    def modulus(kind, printed, row, letters, direction=None):
        uses(letters, row)
        add({"kind": kind, "pa": num(float(printed) * 1000 * KSI)}, f"{table.where}, {row} row; printed {printed} x 10^3 ksi",
            "typical", DIRECTIONS.get(direction))

    (e, e_notes), (mu, mu_notes) = printed_at("E"), printed_at("mu")
    if e and mu:
        uses(e_notes + mu_notes, "E")
        add({"kind": "elasticity", "model": {"symmetry": "isotropic", "young_modulus_pa": num(float(e) * 1000 * KSI),
                                             "poisson_ratio": float(mu)}},
            f"{table.where}, E and µ rows; printed {e} x 10^3 ksi and {mu}", "typical")
        if re.search(r"\(", table.spans["mu", None][at] or ""):
            remarks.append(f"The handbook prints Poisson's ratio as {table.spans['mu', None][at]}.")
    elif e:
        modulus("tensile_modulus", e, "E", e_notes)
        remarks.append("The handbook gives no Poisson's ratio, so the card holds E alone.")
    for sub in ("L", "LT"):
        value, letters = printed_at("E", sub)
        if value:
            modulus("tensile_modulus", value, f"E ({sub})", letters, sub)
    if not e and mu:
        uses(mu_notes, "Poisson's ratio")
        add({"kind": "poisson_ratio", "ratio": float(mu)}, f"{table.where}, \u00b5 row; printed {mu}", "typical")
    for sub in ("L", "LT"):
        value, letters = printed_at("mu", sub)
        if value:
            uses(letters, f"Poisson's ratio ({sub})")
            add({"kind": "poisson_ratio", "ratio": float(value)}, f"{table.where}, \u00b5 ({sub}) row; printed {value}", "typical",
                DIRECTIONS[sub])
    for sub in (None, "L", "LT"):
        value, letters = printed_at("Ec", sub)
        if value:
            modulus("compression_modulus", value, f"Ec ({sub})" if sub else "Ec", letters, sub)
        value, letters = printed_at("G", sub)
        if value:
            modulus("shear_modulus", value, f"G ({sub})" if sub else "G", letters, sub)
    row = table.spans.get(("density", None))
    text = row[at] if row else None
    if not text or not re.search(r"\d", text):
        if table.page not in odd.DENSITY:
            return None
        text, where = odd.DENSITY[table.page]
    else:
        where = table.where
    density = re.match(r"^(\d*\.\d+)", text)[1]
    if "(" in text:
        by = dict((c, d) for d, c in re.findall(r"(0\.\d+) \((\w+)\)", text))
        density = by.get(condition) or by.get("H1075") or density
        if condition not in by:
            remarks.append(f"The handbook prints the density as {text}; the card holds {density}.")
    add({"kind": "density", "kg_m3": num(float(density) * LB_IN3)}, f"{where}, density row; printed {density} lb/in.^3", "typical")
    for name, cells in table.physical:
        text = cells_for([c for c in cells], [at]).get(at)
        if not text or text.startswith("See Fig") or not re.search(r"\d", re.sub(r"[Ss]ee Fig\S* [\d.]+(\([a-z]\d?\))?(\(a\))?", "", text)):
            continue
        plain, letters = split_notes(text)
        plain = plain.replace("°F", "F")
        m = re.match(r"(\d*\.?\d+)(?: ?\((?:[aA][tT] )?(\d+) ?F\))?", plain)
        ranged = re.match(r"\d*\.?\d+ ?\((\d+)(?: ?F)?(?: to |-)(\d+) ?F\)", plain)
        held = (int(m[2]), None) if m and m[2] else (int(ranged[1]), int(ranged[2])) if ranged else (None, None)
        when = f" at {m[2]} F" if m and m[2] else f" for {ranged[1]} to {ranged[2]} F" if ranged else ", with no temperature"
        key = re.sub(r"^([CK],)2", r"\1", name.replace(" ", ""))
        if key.startswith("C,Btu") and m:
            uses(letters, "C")
            calculated = any("alculated" in table.notes.get(x, "") for x in letters)
            add({"kind": "specific_heat", "j_kg_k": num(float(m[1]) * BTU_LB_F)},
                f"{table.where}, C row; printed {m[1]} Btu/(lb)(F)" + when,
                None if calculated or "Est" in plain else "typical", temperature=held[0], temperature_max=held[1])
        elif key.startswith("K,Btu") or key.startswith("KBtu"):
            if not m:
                table.problems.append(f"{table.where}: K reads {text!r}")
                continue
            uses(letters, "K")
            value = num(float(m[1]) * BTU_HR_FT_F)
            add({"kind": "thermal_conductivity", "w_m_k": [value] * 3, "axes": "material123"},
                f"{table.where}, K row; printed {m[1]} Btu/[(hr)(ft^2)(F)/ft]" + when,
                "typical", temperature=held[0], temperature_max=held[1])
        elif re.match(r"^(α|a),?10|^-6α", key):
            m = re.match(r"^(\d+\.?\d*)(?: ?\((.*)\))?$", plain)
            if not m:
                table.problems.append(f"{table.where}: expansion reads {text!r}")
                continue
            over = (m[2] or "").replace("RT", "room temperature").replace("-", " to ").replace(" F to", " to")
            if over and not over.endswith("F"):
                over += " F"
            low_f, high_f = expansion_range(over)
            add({"kind": "thermal_expansion", "per_k": [num(float(m[1]) * 1e-6 * 1.8)] * 3, "axes": "material123"},
                f"{table.where}, \u03b1 row; printed {m[1]} x 10^-6 in./in./F" + (f" for {over}" if over else ", with no temperature"),
                "typical", temperature=low_f, temperature_max=high_f)
        elif "lectrical" in name:
            left_off.setdefault("electrical conductivity", []).append(f"{plain} % IACS")
        else:
            table.problems.append(f"{table.where}: physical row {name!r} reads {text!r}")

    for what, values in left_off.items():
        gaps.append(what)
        listed = join(list(dict.fromkeys(values)), "and")
        remarks.append(f"Left off, because a card has no place for it: {what}, printed {listed}.")
    if any("Caution" in table.notes.get(x, "") for x in note_uses):
        gaps.append("stress-corrosion rating")

    # The text.
    # A header that holds only a note letter, such as a heat treatment, is told by its footnote.
    if re.fullmatch(r"[a-z](,[a-z])*", condition):
        uses([x for x in condition if x != ","], "the condition")
        condition = meta.get("condition", "")
    if re.fullmatch(r"[a-z](,[a-z])*", field.get("thickness", "")):
        uses([x for x in field["thickness"] if x != ","], "the thickness")
    if re.fullmatch(r"[a-z](,[a-z])*", field.get("area", "")):
        uses([x for x in field["area"] if x != ","], "the area")
    alloy = meta["name"]
    shape = field.get("form", "")
    shape = shape[0].lower() + shape[1:] if shape else ""
    size = []
    if re.search(r"\d", field.get("thickness", "")):
        label = getattr(table, "thickness_label", "Thickness").lower()
        what = "diameter " if label.startswith("diameter") else "wall " if label.startswith("wall") else ""
        size.append(what + said(field["thickness"]))
    for kind, word, unit in (("width", "width", "in."), ("outside", "outside diameter", "in."), ("area", "area", "sq in.")):
        if re.search(r"\d", field.get(kind, "")):
            size.append(f"{word} {said(field[kind], unit)}")
            if kind == "width":
                gaps.append("width of the stock")
    extra = []
    if field.get("class"):
        extra.append(f"strength class {field['class']}")
    if field.get("location"):
        extra.append({"Designated area": "designated area", "Nondesignated area": "other areas"}.get(field["location"], field["location"].lower()))
    if field.get("layup"):
        extra.append(f"lay-up {field['layup']}")
    head = f"{alloy}-{tempers[0]}" if tempers and meta["dash"] else f"{alloy} {tempers[0]}" if tempers else f"{alloy}, {condition}" if condition else alloy
    head = re.sub(r", ([A-Z])(?=[a-z])", lambda x: ", " + x[1].lower(), head)
    sizes = "; ".join(size)
    where_used = ", ".join(x for x in [shape, *extra] if x)
    first = f"{meta['about']}" + (f", {'temper' if tempers else 'condition'} {join(tempers) if tempers else condition}" if condition else "")
    first += f", {where_used}" if where_used else ""
    first += f", {sizes}" if sizes else ""
    first += f", to {join(specs)}" if specs else ""
    text = [first.rstrip(".") + "."]
    text.append(
        "The strengths are the handbook's room-temperature design values. A-basis is the lower of the specification minimum and the "
        "value at least 99 % of material exceeds, B-basis is the value 90 % exceeds, both with 95 % confidence, and S-basis is the "
        "specification minimum. The elastic constants and physical properties are typical values. Each value is converted exactly "
        "from the printed number in its state.")
    text.append("MIL-HDBK-5J was the last edition of this handbook. The FAA's MMPDS handbook replaced it in 2004, and some design "
                "values have changed since, so check a design against the current specification.")
    quoted = [f"On {join(what, 'and')}: \"{table.notes[letter]}\"" for letter, what in sorted(note_uses.items())]
    if quoted:
        text.append("The handbook's footnotes. " + " ".join(quoted))
    if remarks:
        text.append(" ".join(dict.fromkeys(remarks)))
    designations = [f"{alloy}-{t}" if meta["dash"] else f"{alloy} {t}" for t in tempers] or [alloy]
    designations += [x for x in meta.get("also", []) if x not in designations] + specs
    card = {"schema_version": schema_version(properties), "designation": "", "family": "metal", "description": "\n".join(text),
            "designations": list(dict.fromkeys(designations))[:32], "sources": [SOURCE], "properties": properties}
    level = next((p["conditions"]["state"].split("printed ")[1] for p in properties if p["data"]["kind"] == "tensile_strength"), None)
    form_slug = {"hand_forging": "hand-forging"}.get(form, form) or slug(re.split(r",| and ", shape)[0]) or "stock"
    if form == "forging" and "die" in shape:
        form_slug = "die-forging"
    dims = "-".join(dict.fromkeys(x for x in span_of(field.get("thickness", "")) if x))
    dims = ("over-" if low and not high else "to-" if high and not low else "") + dims if low != high else dims
    parts = {"alloy": alloy_id, "temper": slug(tempers[0] if tempers else condition), "form": form_slug, "dims": dims,
             "spec": slug(specs[0]) if specs else "", "area": slug(said(field.get("area", ""), "")).replace("up-to", "to") if re.search(r"\d", field.get("area", "")) else "",
             "width": slug(field.get("width", "")), "outside": slug(field.get("outside", "")) if re.search(r"\d", field.get("outside", "")) else "",
             "class": f"class-{field['class']}" if field.get("class") else "", "level": "ftu-" + level.split()[0] if level else "",
             "form2": slug(shape)[:24].strip("-"), "layup": slug(field.get("layup", ""))}
    words = {"alloy": "", "temper": head, "form": shape, "dims": sizes if not size else size[0], "spec": specs[0] if specs else "",
             "area": next((x for x in size if x.startswith("area")), ""), "width": next((x for x in size if x.startswith("width")), ""),
             "outside": next((x for x in size if x.startswith("outside")), ""), "class": ", ".join(extra), "level": f"Ftu {level}" if level else "",
             "form2": "", "layup": ", ".join(extra)}
    return {"id": parts, "title": words, "look": look, "card": card, "library": chapter, "gaps": sorted(set(gaps)), "where": table.where,
            "page": table.page, "notes": set(note_uses) | seen_notes}


def name_cards(made):
    """Ids and names: alloy, temper, form and size, then only what it takes to tell two cards apart."""
    base = ["alloy", "temper", "form", "dims"]
    always = {"class", "layup"}
    keys = {id(m): base + [k for k in ("class", "layup") if m["id"][k]] for m in made}
    for more in ("spec", "area", "width", "outside", "form2", "level"):
        groups = {}
        for m in made:
            groups.setdefault("-".join(m["id"][k] for k in keys[id(m)] if m["id"][k]), []).append(m)
        for same in groups.values():
            if len(same) > 1 and len({m["id"][more] for m in same}) > 1:
                for m in same:
                    keys[id(m)] = keys[id(m)] + [more]
    del always
    out = []
    for m in made:
        used = keys[id(m)]
        identity = "mil-hdbk-5j-" + "-".join(m["id"][k] for k in used if m["id"][k])
        title = ", ".join(dict.fromkeys(m["title"][k] for k in used if m["title"][k]))
        card = m["card"]
        if len(title.encode()) > 110:
            title = title.replace(m["title"]["form"], m["id"]["form"].replace("-", " "))
        card["designation"] = f"{title} (MIL-HDBK-5J)"
        out.append((m, {"id": identity, "look": m["look"], "card": card}))
    return out


def build(path, texts):
    """[(library key, entry, gaps)], [problem]."""
    pdf = open_pdf(path)
    made, problems, skipped = [], [], []
    for page in sorted(odd.ALLOYS):
        table = Table(pdf, path, page, texts[page - 1])
        groups, basis = [], table.fields["basis"]
        if len(basis) != table.n:
            problems.append(f"{table.where}: {table.n} columns, Basis {basis}")
            continue
        for c in range(table.n):
            if basis[c][:1] == "B" and groups and basis[c - 1][:1] == "A":
                groups[-1].append(c)
            else:
                groups.append([c])
        for group in groups:
            meta = odd.alloy(page, {k: v[group[0]] for k, v in table.fields.items()})
            if meta is None:
                continue
            card = make(table, group, meta)
            if card:
                made.append(card)
            else:
                skipped.append({"table": table.number, "column": group[0], "why": "the handbook prints no density, which a card needs"})
        used = set().union(*(m["notes"] for m in made if m["page"] == page), *odd.UNUSED_NOTES.get(page, ()))
        # A note on rows that print no value says nothing about a card.
        used |= {x for letters in table.heads.values() for x in letters} | {x for _, _, letters, _, _ in table.rows for x in letters}
        problems += [f"PDF page {page}: no card tells footnote {k!r}: {v}" for k, v in table.notes.items()
                     if k not in used and not v.startswith("See Table") and any(m["page"] == page for m in made)]
        problems += [f"PDF page {page}: {p}" for p in dict.fromkeys(table.problems)]
    return name_cards(made), problems, skipped
