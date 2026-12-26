#!/usr/bin/env python3
"""Write the MIL-HDBK-5J material pack from the handbook's PDF.

    python3 tools/mil-hdbk-5j/make_cards.py MIL-HDBK-5J.pdf packs/mil-hdbk-5j [--report report.json]

Nothing is written while any check fails. Needs `pdftotext` (poppler) and the Python package pdfplumber.
"""
import argparse
import collections
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from read_tables import SIGNS, read, spread  # noqa: E402
from tables import EXPANSION, SPECIFIC_HEAT, TABLES  # noqa: E402

LIBRARY = "MIL-HDBK-5J aluminium sheet and plate"
LIBRARY_ID = "mil-hdbk-5j.aluminium-sheet-plate"
LICENCE = "US federal government work, not under US copyright (17 U.S.C. 105); facts cited."
REFERENCE = "https://everyspec.com/MIL-HDBK/MIL-HDBK-0001-0099/MIL_HDBK_5J_139/"
SOURCE = {"id": "MIL-HDBK-5J",
          "title": "US Department of Defense, \"MIL-HDBK-5J, Metallic Materials and Elements for Aerospace Vehicle Structures\", 31 January 2003",
          "kind": "public_reference", "license": LICENCE, "reference": REFERENCE}
MAX_PROPERTIES = 64  # a SolidCraft card's limit

KSI = 1000 * 0.45359237 * 9.80665 / 0.0254**2
LB_IN3 = 0.45359237 / 0.0254**3
BTU_HR_FT_F = 1055.05585262 / 3600 / 0.3048 * 1.8  # International Table Btu, to W/(m K)
BTU_LB_F = 4186.8  # the same Btu, to J/(kg K)

FAMILY = {"2": "copper", "5": "magnesium", "6": "magnesium-silicon", "7": "zinc"}
NAMES = {"Ftu": "tensile_strength", "Fty": "yield_strength", "Fcy": "compressive_yield_strength",
         "Fsu": "shear_strength", "Fbru": "bearing_ultimate_strength", "Fbry": "bearing_yield_strength"}
DIRECTIONS = {"L": "longitudinal", "LT": "long_transverse", "ST": "short_transverse", "45": "diagonal", "T": "transverse"}
BASES = {"A": "a_basis", "B": "b_basis", "S": "minimum"}


def schema_version(properties):
    """The oldest card schema that holds these properties, as SolidCraft works it out; never below 3 here."""
    new = {"temperature_max_k", "diameter_min_m", "diameter_max_m", "area_min_m2", "area_max_m2", "casting_class", "casting_location"}
    kinds = {"reduction_of_area", "poisson_ratio", "secondary_modulus", "secondary_compression_modulus"}
    seen = set()
    for p in properties:
        c, key = p["conditions"], shared_key(p)
        if p["data"]["kind"] in kinds or new & set(c) or c.get("direction") in ("transverse", "diagonal") or key in seen:
            return 4
        seen.add(key)
    return 3


def shared_key(p):
    """What SolidCraft's label of a value is made of."""
    d, c = p["data"], p["conditions"]
    return d["kind"], d.get("edge_distance_ratio"), c.get("direction"), p.get("basis")


def apart(a, b):
    """Two values of one key may stand together: no thickness has both, or the test methods differ."""
    low = lambda c: c.get("thickness_min_m", 0)  # noqa: E731
    high = lambda c: c.get("thickness_max_m", float("inf"))  # noqa: E731
    meet = (high(a) <= low(b) or high(b) <= low(a)) and (low(a), high(a)) != (low(b), high(b))
    return meet or ("method" in a and "method" in b and a["method"] != b["method"])


def expansion_range(over):
    """The printed range of a mean expansion in F, such as "68 to 212 F", as two numbers."""
    m = re.fullmatch(r"(\d+) to (\d+) F", over or "")
    return (int(m[1]), int(m[2])) if m else (None, None)


def kelvin(fahrenheit):
    return num((fahrenheit + 459.67) / 1.8)


def num(value):
    """A float that prints like the built-in cards' numbers (15 significant digits)."""
    return float(f"{value:.15g}")


def footnotes(pdf, page):
    """The page's footnotes: {letter: text}."""
    text = subprocess.run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), pdf, "-"],
                          check=True, capture_output=True, text=True).stdout
    body = re.split(r"\n\s*(?:C, ?K|K and|C, |K, |\W, 10-6)[^\n]*", text)[-1]
    notes, letter = {}, None
    for line in body.splitlines():
        line = line.strip()
        if m := re.match(r"^([a-h])\s+(\S.*)$", line):
            letter = m[1]
            notes[letter] = m[2]
        elif letter and line and not re.match(r"^(3-\d+|MIL-HDBK-5J|31 January 2003)$", line):
            notes[letter] += " " + line
    return notes


def kind_of_note(text):
    for pattern, kind in [(r"^Caution", "stress corrosion"), (r"T99", "capped"), (r"dry pin", "dry pin"),
                          (r"^See Table 3\.1\.2\.1\.1", "dry pin"), (r"^See Table", "elongation table"),
                          (r"ASTM B ?7?8?[63]", "shear test"), (r"1\.500-inch thickness only", "one thickness")]:
        if re.search(pattern, text):
            return kind
    return "other"


def check_headers(table, body, groups):
    """Every thickness range in tables.py is the one printed above its own columns."""
    problems = []
    middles = [(body["marks"][g[0]] + body["marks"][g[-1]]) / 2 for g in groups]
    found = [[] for _ in groups]
    for w in sorted(body["header"], key=lambda w: (round(w[1]), w[0])):
        numbers = re.findall(r"(?<![\d.])\d\.\d{2,3}(?![\d.])", w[4])
        if numbers and w[3] - w[1] < 15:
            x = (w[0] + w[2]) / 2
            found[min(range(len(middles)), key=lambda i: abs(middles[i] - x))] += numbers
    for column, numbers in zip(table["columns"], found):
        want = column["thickness"]
        if want is None:
            continue
        if sorted(set(numbers)) != sorted(set(want)):
            problems.append(f"{table['number']}: {column['tempers']} {want} is written, {numbers} is printed")
    return problems


def join(parts, last="or"):
    parts = list(parts)
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + f" {last} " + parts[-1]


def product_form(column):
    low, high = map(float, column["thickness"])
    if high < 0.25:
        return "sheet"
    if low >= 0.25:
        return "plate"
    return None


def make(table, body, notes, column, group):
    """One card, with what the schema can't hold listed beside it."""
    low, high = column["thickness"]
    form = product_form(column)
    basis = "".join(body["basis"][i] for i in group)
    shown = f"{low} in." if low == high else f"{low} to {high} in."
    names = [f"{table['alloy']}-{t}" for t in column["tempers"]]
    clad = "clad " if table["clad"] else ""
    shape = form or "sheet and plate"
    where = f"Table {table['number']}, page {table['page']}"
    properties, gaps, remarks, capped, caution, planes = [], [], [], [], [], []
    thick = {"thickness_min_m": num(float(low) * 0.0254), "thickness_max_m": num(float(high) * 0.0254)}

    methods = {}
    if any(kind_of_note(n) == "dry pin" and "dry pin" in n for n in notes.values()):
        methods["bearing"] = "Dry pin (MIL-HDBK-5J section 1.4.7.1)"
    if tested := re.search(r"ASTM B ?\d+(?:-\d+)?", " ".join(notes.get(n, "") for n in body["heads"].get("Fsu", ""))):
        methods["Fsu"] = tested[0]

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
        conditions |= span or thick
        properties.append({"data": data, "source_id": SOURCE["id"], "conditions": conditions, "basis": promise})

    for prop in ("Ftu", "Fty", "Fcy", "Fsu", "Fbru", "Fbry", "e"):
        for (name, which), row in body["rows"].items():
            if name != prop:
                continue
            for i in group:
                if not row[i] or not row[i][0]:
                    continue
                printed, letters = row[i]
                span = None
                label = f"{prop} ({which})" if which in DIRECTIONS else prop
                skip = False
                for letter in letters.replace(",", ""):
                    kind = kind_of_note(notes.get(letter, ""))
                    if kind == "capped" and prop != "e":
                        capped.append(label)
                    elif kind == "stress corrosion":
                        caution.append(label)
                    elif kind == "one thickness" and letter in table.get("only_thickness", {}):
                        t = num(float(table["only_thickness"][letter]) * 0.0254)
                        span = {"thickness_min_m": t, "thickness_max_m": t}
                    elif letter in table.get("note_text", {}):
                        remarks.append(f"{label} is {table['note_text'][letter]}.")
                    elif kind == "dry pin":
                        pass  # said once, below
                    elif prop == "e" and table["columns"].index(column) in table.get("remarks", {}):
                        pass  # said in tables.py
                    elif prop == "e" and kind == "capped":
                        skip = True
                        remarks.append(f"The {label} value, printed {printed} percent, is left off: its footnote is about another property.")
                    else:
                        raise SystemExit(f"{where}: {label} has footnote {letter!r}, which nothing handles: {notes.get(letter)}")
                if skip:
                    continue
                if prop == "Fsu" and which:
                    gaps.append("shear strength by shear plane")
                    planes.append((which, body["basis"][i], printed))
                    continue
                mark = body["basis"][i]
                if prop == "e":
                    add({"kind": "elongation_break", "ratio": num(float(printed) / 100)},
                        f"{where}, {label} row, S-basis; printed {printed} percent", "minimum", DIRECTIONS[which], span)
                    continue
                data = {"kind": NAMES[prop], "pa": num(float(printed) * KSI)}
                row_name = f"{label} row"
                if prop in ("Fbru", "Fbry"):
                    data["edge_distance_ratio"] = float(which)
                    row_name = f"{prop} row at e/D = {which}"
                add(data, f"{where}, {row_name}, {mark}-basis column; printed {printed} ksi", BASES[mark],
                    DIRECTIONS.get(which), span, method=methods.get("bearing" if prop in ("Fbru", "Fbry") else prop))

    # The elongation, when its own table gives it by thickness.
    if not any(p["data"]["kind"] == "elongation_break" for p in properties):
        table_e = table.get("elongation")
        rows = []
        if table_e:
            source = table_e.get("rows") or table_e["by_temper"].get(column["tempers"][0], [])
            rows = [r for r in source if float(r[0]) <= float(high) and float(r[1]) >= float(low)]
        for a, b, e in rows:
            span = {"thickness_min_m": num(max(float(a), float(low)) * 0.0254),
                    "thickness_max_m": num(min(float(b), float(high)) * 0.0254)}
            add({"kind": "elongation_break", "ratio": num(float(e) / 100)},
                f"{table_e['table']}, {column['tempers'][0]} row, S-basis; printed {e} percent", "minimum",
                DIRECTIONS[table_e["dir"]], span)
        if not rows:
            remarks.append("The handbook gives no elongation for it.")
    if (extra := table.get("remarks", {}).get(table["columns"].index(column))):
        remarks.append(extra)

    # Moduli and physical properties are typical values, by section 9.1.6 (7).
    spans, at = {}, group[0]
    for key, values in body["spans"].items():
        if values:
            given = spread(values, body["marks"], body["basis"])
            if given is None:
                raise SystemExit(f"{where}: can't tell which columns the {key} values cover: {values}")
            spans[key] = given[at]
    cite, tag = where, ""
    if "moduli" in table:
        e, ec, g, mu = table["moduli"]["sheet" if form == "sheet" else "plate"]
        spans |= {("E", None): e, ("Ec", None): ec, ("G", None): g, ("mu", None): mu}
        cite = table["moduli"]["table"]
    if ("E", "Primary") in spans:
        spans["E", None], spans["Ec", None], tag = spans["E", "Primary"], spans["Ec", "Primary"], " primary"
        remarks.append("E and Ec are the primary moduli, of the core and cladding together before the cladding yields. The "
                       "secondary moduli hold past that.")
    mu = spans.get(("mu", None))

    def modulus(kind, printed, row, direction=None):
        add({"kind": kind, "pa": num(float(printed) * 1000 * KSI)}, f"{cite}, {row} row; printed {printed} x 10^3 ksi",
            "typical", direction)

    if (e := spans.get(("E", None))) and mu:
        add({"kind": "elasticity", "model": {"symmetry": "isotropic", "young_modulus_pa": num(float(e) * 1000 * KSI),
                                             "poisson_ratio": float(mu)}},
            f"{cite}, E{tag} and µ rows; printed {e} x 10^3 ksi and {mu}", "typical")
    elif e:
        modulus("tensile_modulus", e, "E")
        remarks.append("The handbook gives no Poisson's ratio, so the card holds E alone.")
    if ec := spans.get(("Ec", None)):
        modulus("compression_modulus", ec, f"Ec{tag}")
    if tag:
        modulus("secondary_modulus", spans["E", "Secondary"], "E secondary")
        modulus("secondary_compression_modulus", spans["Ec", "Secondary"], "Ec secondary")
    if g := spans.get(("G", None)):
        modulus("shear_modulus", g, "G")
    for (name, sub), printed in spans.items():
        if name in ("E", "Ec") and sub not in (None, "Primary", "Secondary"):
            for part in sub.replace("&", " ").replace("LLT", "L LT").split():
                if part in DIRECTIONS:
                    modulus("tensile_modulus" if name == "E" else "compression_modulus", printed, f"{name} ({part})",
                            DIRECTIONS[part])
                else:
                    raise SystemExit(f"{where}: unknown {name} row {sub!r}")
    if not spans.get(("E", None)) and mu:
        add({"kind": "poisson_ratio", "ratio": float(mu)}, f"{cite}, \u00b5 row; printed {mu}", "typical")
    density = spans.get(("density", None))
    if not density:
        raise SystemExit(f"{where}: no density")
    add({"kind": "density", "kg_m3": num(float(density) * LB_IN3)},
        f"{where}, density row; printed {density} lb/in.^3", "typical")
    conductivity = table.get("conductivity")
    if isinstance(conductivity, dict):
        conductivity = conductivity.get(column["tempers"][0])
    if conductivity:
        k, degrees = conductivity
        value = num(float(k) * BTU_HR_FT_F)
        note = f" at {degrees} F" if degrees else ", with no temperature"
        add({"kind": "thermal_conductivity", "w_m_k": [value] * 3, "axes": "material123"},
            f"{where}, K row; printed {k} Btu/[(hr)(ft^2)(F)/ft]{note}", "typical", temperature=degrees)
    if heat := SPECIFIC_HEAT.get(table["pdf_page"]):
        c, degrees = heat
        note = f" at {degrees} F" if degrees else ", with no temperature"
        add({"kind": "specific_heat", "j_kg_k": num(float(c) * BTU_LB_F)},
            f"{where}, C row; printed {c} Btu/(lb)(F){note}", "typical", temperature=degrees)
    if expansion := EXPANSION.get(table["pdf_page"]):
        a, over = expansion
        low_f, high_f = expansion_range(over)
        note = f" for {over}" if over else ", with no temperature"
        add({"kind": "thermal_expansion", "per_k": [num(float(a) * 1e-6 * 1.8)] * 3, "axes": "material123"},
            f"{where}, \u03b1 row; printed {a} x 10^-6 in./in./F{note}", "typical", temperature=low_f, temperature_max=high_f)

    text = [f"Aluminium-{FAMILY[table['alloy'][0]]} alloy {table['alloy']} in temper {join(column['tempers'])}, "
            f"{'clad' if table['clad'] else 'bare (not clad)'} {shape} {shown.rstrip('.')}. thick, to {join(column['specs'])}."]
    text.append(
        "The strengths are the handbook's room-temperature design values, each in the grain direction it names. A-basis is the "
        "lower of the specification minimum and the value at least 99 % of material exceeds, B-basis is the value 90 % exceeds, "
        "both with 95 % confidence, and S-basis is the specification minimum. The elastic constants and physical properties are "
        "typical values. Each value is converted exactly from the printed number in its state.")
    text.append("MIL-HDBK-5J was the last edition of this handbook. The FAA's MMPDS handbook replaced it in 2004, and some design "
                "values have changed since, so check a design against the current specification.")
    body_notes = []
    if capped:
        body_notes.append(f"The A-basis {join(dict.fromkeys(capped), 'and')} {'is' if len(set(capped)) == 1 else 'are'} the "
                          "specification minimum: tested material reached a higher 99 % value.")
    if caution:
        body_notes.append("Caution: the handbook rates its stress-corrosion cracking resistance across the thickness (ST) as poor, "
                          "rating D (Table 3.1.2.3.1(a)).")
        gaps.append("stress-corrosion rating")
    if "h" in column["flags"]:
        body_notes.append("The values include material that suppliers heat treated from another temper; material formed or cold "
                          "worked before its solution heat treatment can be weaker.")
    if "c" in column["flags"]:
        body_notes.append("The strengths are averages across the whole section, cladding included.")
    has_bearing = any(p["data"]["kind"].startswith("bearing") for p in properties)
    if has_bearing and table["alloy"][0] in "27" and float(high) > 1.0:
        body_notes.append("The bearing values hold for bearing on the plate's face. For a load on its edge, Table 3.1.2.1.1 takes 15 % off Fbru at "
                          "e/D = 1.5, 10 % off Fbru at e/D = 2.0 and 5 % off Fbry, for plate 1.001 to 6.000 in. thick.")
        gaps.append("edgewise bearing in thick plate")
    def listed_values(values):
        return join([f"{name} {printed}{' percent' if name == 'e' else ' ksi'} ({mark}-basis)" for name, mark, printed in values], "and")

    if planes:
        body_notes.append("The shear strengths are left off because a card can't say their shear plane. The handbook prints, by "
                          f"grain and loading direction (ASTM B769), {listed_values(planes)}.")
    text.append(" ".join(body_notes + list(dict.fromkeys(remarks))))
    description = "\n".join(t for t in text if t)

    identity = f"mil-hdbk-5j-{'clad-' if table['clad'] else ''}{table['alloy']}-{column['tempers'][0].lower()}-"
    identity += f"{form or 'sheet-plate'}-{low}-{high}" if low != high else f"{form}-{low}"
    if "id_spec" in table:
        identity += "-" + table["id_spec"]
    title = f"{names[0]} {clad}{shape}, {shown}"
    if "id_spec" in table:
        title += f", {column['specs'][0]}"
    designations = names + column["specs"]
    card = {"schema_version": schema_version(properties), "designation": f"{title} (MIL-HDBK-5J)", "family": "metal", "description": description,
            "designations": designations, "sources": [SOURCE], "properties": properties}
    return {"id": identity, "look": "appearance-aluminum-satin", "card": card}, sorted(set(gaps))


def check_card(entry):
    """What must hold in every card, whatever the table."""
    problems, seen, values = [], {}, {}
    if entry["card"]["schema_version"] != schema_version(entry["card"]["properties"]):
        problems.append("schema_version is not the oldest that holds the card")
    for p in entry["card"]["properties"]:
        d, c, key = p["data"], p["conditions"], shared_key(p)
        if any(not apart(c, other) for other in seen.setdefault(key, [])):
            problems.append(f"{key} twice")
        seen[key].append(c)
        values[key] = d.get("pa")
        if not re.search(r"^Table [2-7]\.[\d.]+\([a-z]\d?\), page [2-7]-\d+, .*; printed [\d.]+( |$)", c["state"]):
            problems.append(f"state has no citation: {c['state']}")
        printed = float(re.search(r"printed ([\d.]+)", c["state"])[1])
        if "pa" in d and "x 10^3" not in c["state"] and round(d["pa"] / KSI, 6) != printed:
            problems.append(f"{key} isn't {printed} ksi")
    for (kind, ratio, direction, basis), value in values.items():
        if basis == "a_basis" and (b := values.get((kind, ratio, direction, "b_basis"))) and value > b:
            problems.append(f"{kind} {direction} {ratio}: A-basis is above B-basis")
        pair = {"yield_strength": "tensile_strength", "bearing_yield_strength": "bearing_ultimate_strength"}.get(kind)
        if pair and (u := values.get((pair, ratio, direction, basis))) and value > u:
            problems.append(f"{kind} {direction} {ratio} {basis}: yield is above ultimate")
    if len(entry["card"]["description"].encode()) > 4096:
        problems.append("description is over 4096 bytes")
    if len(entry["card"]["designation"].encode()) > 128 or not re.fullmatch(r"[a-z][a-z0-9._-]{0,63}", entry["id"]):
        problems.append(f"name or id too long: {entry['id']}")
    return problems


def dump(entry):
    """JSON with one property per line, so a diff shows one value."""
    card = entry["card"]
    lines = ["{", f'  "id": {json.dumps(entry["id"])},', f'  "look": {json.dumps(entry["look"])},', '  "card": {']
    for key, value in card.items():
        if key != "properties":
            lines.append(f"    {json.dumps(key)}: {json.dumps(value, ensure_ascii=False)},")
    lines.append('    "properties": [')
    lines.append(",\n".join("      " + json.dumps(p, ensure_ascii=False) for p in card["properties"]))
    return "\n".join(lines + ["    ]", "  }", "}"]) + "\n"


def build(pdf):
    entries, held, problems, skipped = [], [], [], []
    for table in TABLES:
        body = read(pdf, table["pdf_page"])
        if "rows" not in body:
            problems.append(f"{table['number']}: {body['problems']}")
            continue
        problems += [f"{table['number']}: {p}" for p in body["problems"]
                     if not re.search(r"is blank$|unread line under e: [a-z]( [a-z])*$", p)]
        if "".join(c["basis"] for c in table["columns"]) != "".join(body["basis"]):
            problems.append(f"{table['number']}: the Basis row reads {''.join(body['basis'])}")
            continue
        groups, at = [], 0
        for column in table["columns"]:
            groups.append(list(range(at, at + len(column["basis"]))))
            at += len(column["basis"])
        problems += check_headers(table, body, groups)
        notes = footnotes(pdf, table["pdf_page"])
        for i, (column, group) in enumerate(zip(table["columns"], groups)):
            if i in table.get("skip", {}):
                skipped.append({"table": table["number"], "column": i, "why": table["skip"][i]})
                continue
            entry, gaps = make(table, body, notes, column, group)
            problems += [f"{entry['id']}: {p}" for p in check_card(entry)]
            if len(entry["card"]["properties"]) > MAX_PROPERTIES:
                held.append((entry, gaps))
            else:
                entries.append((entry, gaps))
    for name, count in collections.Counter(e["id"] for e, _ in entries + held).items():
        if count > 1:
            problems.append(f"{name}: {count} cards have this id")
    return entries, held, skipped, problems


def write_library(pack, name, identity, entries):
    """One library folder: its manifest and one file per card. Returns its size in bytes."""
    folder = pack / name
    materials = folder / "materials"
    materials.mkdir(parents=True, exist_ok=True)
    names = {f"{e['id']}.json" for e in entries}
    for old in materials.glob("mil-hdbk-5j-*.json"):
        if old.name not in names:
            old.unlink()
    size = 0
    for entry in entries:
        text = dump(entry)
        size += len(text.encode())
        (materials / f"{entry['id']}.json").write_text(text)
    manifest = {"format": "solidcraft-library-folder/1", "id": identity, "name": name,
                "provenance": {"license": "LicenseRef-US-Government-Work", "author": "US Department of Defense (MIL-HDBK-5J)",
                               "source_url": REFERENCE}}
    (folder / f"{name}.sclibrary.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return size


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("pdf")
    args.add_argument("pack", type=pathlib.Path)
    args.add_argument("--report", type=pathlib.Path)
    args = args.parse_args()
    import handbook  # needs pdfplumber
    entries, held, skipped, problems = build(args.pdf)
    libraries = {(LIBRARY, LIBRARY_ID): entries}
    text = subprocess.run(["pdftotext", "-layout", args.pdf, "-"], check=True, capture_output=True).stdout.decode(errors="replace")
    rest, more, passed = handbook.build(args.pdf, [t.translate(SIGNS) for t in text.split("\f")])
    problems += more
    # tables.py leaves the extrusions in its tables to the ruled reader.
    skipped = [s for s in skipped if s["why"] != "extrusion"] + passed
    for made, entry in rest:
        problems += [f"{entry['id']}: {p}" for p in check_card(entry)]
        if len(entry["card"]["properties"]) > MAX_PROPERTIES:
            problems.append(f"{entry['id']}: {len(entry['card']['properties'])} properties")
        libraries.setdefault(handbook.LIBRARIES[made["library"]], []).append((entry, made["gaps"]))
    everything = [(e, g) for cards in libraries.values() for e, g in cards]
    for name, count in collections.Counter(e["id"] for e, _ in everything).items():
        if count > 1:
            problems.append(f"{name}: {count} cards have this id")
    if problems:
        print("\n".join(problems), file=sys.stderr)
        raise SystemExit(f"{len(problems)} problems; nothing written")
    for (name, identity), cards in libraries.items():
        size = write_library(args.pack, name, identity, [e for e, _ in cards])
        print(f"{len(cards):4} cards {size / 2**20:5.2f} MiB  {name}")
    print(f"{len(everything)} cards, {len(held)} held back for over {MAX_PROPERTIES} properties, {len(skipped)} columns skipped")
    if args.report:
        gaps = collections.defaultdict(list)
        for entry, found in everything + held:
            for gap in found:
                gaps[gap].append(entry["id"])
        args.report.write_text(json.dumps({
            "held_back": {e["id"]: len(e["card"]["properties"]) for e, _ in held}, "skipped": skipped,
            "gaps": {k: v for k, v in sorted(gaps.items())}}, indent=1) + "\n")


if __name__ == "__main__":
    main()
