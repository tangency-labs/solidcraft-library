"""What the page alone doesn't say: each table's alloy, and tables printed in their own way."""


def _a(name, about, library, look, dash=True, **more):
    return {"id": name.lower().replace("/", "-").replace(" ", "-").replace(".0", ""), "name": name, "about": about, "library": library,
            "look": look, "dash": dash, **more}


def _al(name, about=None):
    group = {"2": "copper", "5": "magnesium", "6": "magnesium-silicon", "7": "zinc"}.get(name[0])
    return _a(name, about or f"Aluminium-{group} alloy {name}", "extrusions", "appearance-aluminum-satin")


def _cast(name, about):
    return _a(name, f"{about} casting alloy {name}", "forgings", "appearance-aluminum-satin")


def _steel(name, about, stainless=False, id=None):
    a = _a(name, about, "steels", "appearance-stainless-steel-brushed" if stainless else "appearance-steel-satin", dash=False)
    return a | ({"id": id} if id else {})


def _mg(name):
    return _a(name, f"Magnesium alloy {name}", "magnesium", "appearance-aluminum-satin")


def _ti(name, id=None, about=None):
    a = _a(name, about or f"Titanium alloy {name}", "titanium", "appearance-titanium", dash=False)
    return a | ({"id": id} if id else {})


def _hot(name, about):
    return _a(name, about, "heat", "appearance-steel-satin", dash=False)


def _other(name, about, look):
    return _a(name, about, "other", look, dash=False)


ALLOYS = {
    62: _steel("AISI 1025", "Carbon steel AISI 1025"),
    **{p: _steel("", "Low-alloy steel") for p in (71, 72, 73, 74, 76, 77, 78, 79)},
    122: _steel("5Cr-Mo-V", "Hot-work tool steel 5Cr-Mo-V (H11), aircraft quality"),
    123: _steel("5Cr-Mo-V", "Hot-work tool steel 5Cr-Mo-V (H11), aircraft quality"),
    129: _steel("9Ni-4Co-0.20C", "High-strength steel 9Ni-4Co-0.20C"),
    134: _steel("9Ni-4Co-0.30C", "High-strength steel 9Ni-4Co-0.30C"),
    148: _steel("250 maraging steel", "18 % nickel maraging steel, grade 250", id="maraging-250"),
    149: _steel("280 maraging steel", "18 % nickel maraging steel, grade 280 (300)", id="maraging-280"),
    159: _steel("AF1410", "High-strength steel AF1410"),
    162: _steel("AerMet 100", "High-strength steel AerMet 100"),
    171: _steel("AM-350", "Precipitation-hardening stainless steel AM-350", True),
    177: _steel("AM-355", "Precipitation-hardening stainless steel AM-355", True),
    178: _steel("AM-355", "Precipitation-hardening stainless steel AM-355", True),
    **{p: _steel(n, f"Precipitation-hardening stainless steel {n}", True) for p, n in {
        183: "Custom 450", 184: "Custom 450", 195: "Custom 455", 207: "Custom 465", 212: "PH13-8Mo", 213: "PH13-8Mo",
        223: "15-5PH", 224: "15-5PH", 225: "15-5PH", 238: "PH15-7Mo", 251: "17-4PH", 252: "17-4PH", 253: "17-4PH", 254: "17-4PH",
        268: "17-7PH"}.items()},
    277: _steel("AISI 301", "Austenitic stainless steel AISI 301", True) | {"also": []},
    **{p: _al(n) for p, n in {
        334: "2014", 335: "2014", 336: "2014", 337: "2014", 368: "2017", 382: "2024", 384: "2024", 385: "2024", 386: "2024",
        387: "2024", 388: "2024", 453: "2025", 455: "2026", 473: "2219", 474: "2219", 512: "2618", 513: "2618", 535: "5083",
        540: "5086", 550: "5454", 556: "5456", 569: "6061", 571: "6061", 572: "6061", 573: "6061", 574: "6061", 593: "6151",
        609: "7049/7149", 610: "7049/7149", 611: "7049/7149", 628: "7050", 629: "7050", 630: "7050", 631: "7050", 632: "7050",
        633: "7050", 666: "7055", 667: "7055", 669: "7055", 682: "7075", 683: "7075", 684: "7075", 685: "7075", 686: "7075",
        687: "7075", 688: "7075", 689: "7075", 732: "7150", 733: "7150", 742: "7175", 743: "7175", 744: "7175", 745: "7175",
        757: "7249"}.items()},
    789: _cast("A201.0", "Aluminium-copper-silver"),
    **{p: _cast(n, "Aluminium-silicon") for p, n in {
        799: "354.0", 801: "355.0", 804: "C355.0", 806: "356.0", 809: "A356.0", 810: "A356.0", 813: "A357.0", 816: "D357.0",
        819: "359.0"}.items()},
    **{p: _mg(n) for p, n in {
        841: "AZ31B", 842: "AZ31B", 843: "AZ31B", 852: "AZ61A", 854: "ZK60A", 855: "ZK60A", 862: "AM100A", 864: "AZ91C",
        865: "AZ91E", 868: "AZ92A", 874: "EZ33A", 879: "QE22A", 883: "ZE41A"}.items()},
    899: _ti("CP titanium", "cp-ti", "Commercially pure titanium"), 900: _ti("CP titanium", "cp-ti", "Commercially pure titanium"),
    **{p: _ti("Ti-5Al-2.5Sn") for p in (909, 910, 911)},
    **{p: _ti("Ti-8Al-1Mo-1V") for p in (921, 922, 923)},
    **{p: _ti("Ti-6Al-2Sn-4Zr-2Mo", "ti-6242") for p in (937, 938)},
    **{p: _ti("Ti-6Al-4V") for p in (945, 946, 947, 948, 949, 950, 951)},
    **{p: _ti("Ti-6Al-6V-2Sn") for p in (986, 987, 988, 989)},
    **{p: _ti("Ti-4.5Al-3V-2Fe-2Mo", "ti-4.5al-3v-2fe-2mo") for p in (1003, 1004)},
    1012: _ti("Ti-13V-11Cr-3Al"), 1028: _ti("Ti-15V-3Cr-3Sn-3Al", "ti-15-3-3-3"),
    1033: _ti("Ti-10V-2Fe-3Al"), 1034: _ti("Ti-10V-2Fe-3Al"),
    1046: _hot("A-286", "Iron-nickel-chromium alloy A-286"), 1056: _hot("N-155", "Iron-chromium-nickel-cobalt alloy N-155"),
    **{p: _hot(n, f"Nickel alloy {n}") for p, n in {
        1062: "Hastelloy X", 1068: "Inconel 600", 1069: "Inconel 600", 1070: "Inconel 600", 1075: "Inconel 625", 1076: "Inconel 625",
        1086: "Inconel 706", 1092: "Inconel 718", 1093: "Inconel 718", 1094: "Inconel 718", 1118: "Inconel X-750",
        1131: "Waspaloy", 1137: "HAYNES 230", 1138: "HAYNES 230", 1150: "HAYNES HR-120"}.items()},
    1124: _hot("René 41", "Nickel alloy René 41") | {"id": "rene-41"},
    1158: _hot("L-605", "Cobalt alloy L-605"), 1165: _hot("HS 188", "Cobalt alloy HS 188"),
    1184: _other("Beryllium", "Beryllium", "appearance-steel-satin"), 1185: _other("Beryllium", "Beryllium", "appearance-steel-satin"),
    1190: _other("C86500", "Manganese bronze C86500", "appearance-brass-polished"),
    1191: _other("C86300", "Manganese bronze C86300", "appearance-brass-polished"),
    1194: _other("Copper beryllium", "Copper beryllium", "appearance-copper"),
    **{p: _other("C17200", "Copper beryllium C17200", "appearance-copper") for p in (1195, 1196, 1197, 1198)},
    1202: _other("MP35N", "Cobalt-nickel-chromium-molybdenum alloy MP35N", "appearance-steel-satin"),
    1203: _other("MP35N", "Cobalt-nickel-chromium-molybdenum alloy MP35N", "appearance-steel-satin"),
    1208: _other("MP159", "Cobalt-nickel alloy MP159", "appearance-steel-satin"),
    1209: _other("MP159", "Cobalt-nickel alloy MP159", "appearance-steel-satin"),
    1214: _other("2024-T3 aramid laminate", "Aramid-fibre reinforced laminate of 2024-T3 aluminium sheet", "appearance-aluminum-satin"),
    1222: _other("7475-T761 aramid laminate", "Aramid-fibre reinforced laminate of 7475-T761 aluminium sheet", "appearance-aluminum-satin"),
}


def alloy(page, field):
    """The alloy of one column, or None when the column isn't this batch's."""
    meta = dict(ALLOYS[page])
    form = field.get("form", "").lower()
    if page in (540, 550) and "extru" not in form:
        return None  # in tables.py
    if meta["library"] == "extrusions" and "forging" in form:
        meta["library"] = "forgings"
    if 71 <= page <= 79:
        name = field["alloy"]
        if name.startswith("See steels"):
            name = "Low-alloy steel"
            meta["about"] = "Low-alloy steel of Table 2.3.0.2 at this strength level (AISI 4130, 4135, 4140, 4340, 8630, 8735, 8740, 4330V, 4335V, D6AC or Hy-Tuf where the footnotes allow)"
        else:
            meta["about"] = f"Low-alloy steel {name}"
        meta["name"], meta["id"] = name, name.lower().replace(" ", "-")
    if page == 899:
        name = field["alloy"]
        meta["name"], meta["about"], meta["id"] = f"{name} titanium", f"Commercially pure titanium {name}", name.lower() + "-ti"
    if page == 900:
        name = field["comp"].replace("Comp. ", "")
        meta["name"], meta["about"], meta["id"] = f"{name} titanium", f"Commercially pure titanium {name}", name.lower() + "-ti"
    return meta


# Elongations the design tables send elsewhere: (cite, direction, [(from, to, percent)], gauge or specimen).
def elongation(page, column, condition, field, properties):
    steel_round = {"125": 17, "140": 15, "150": 14, "160": 13, "180": 12, "200": 10}
    steel_tube = {"125": 12, "140": 10, "150": 10, "160": 9, "180": 8, "200": 6}
    ftu = next((p["conditions"]["state"].split("printed ")[1].split()[0] for p in properties
                if p["data"]["kind"] == "tensile_strength"), None)
    form = field.get("form", "")
    heat_treated = "Table 2.3.1.0(e), page 2-21"
    if page in (72, 74) and ftu in steel_tube:
        return f"{heat_treated}, {ftu} ksi row, tubing (L), S-basis", "L", [(None, None, steel_tube[ftu])], "2 in. gauge length, full tube"
    if page == 73 and ftu in steel_round:
        return f"{heat_treated}, {ftu} ksi row, round specimens (L), S-basis", "L", [(None, None, steel_round[ftu])], "4D gauge length, round specimen"
    normalized = "Table 2.3.1.0(d), page 2-21"
    if page in (71, 78) and form == "Tubing":
        return f"{normalized}, tubing (L) rows, S-basis", "L", [(None, "0.035", 10), ("0.035", "0.188", 12), ("0.188", None, 15)], "Full tube"
    if page in (71, 78) and form.startswith("Sheet, strip, and plate"):
        return f"{normalized}, sheet, strip, and plate (T) rows, S-basis", "T", [
            (None, "0.062", 8), ("0.062", "0.125", 10), ("0.125", "0.187", 12), ("0.187", "0.249", 15), ("0.249", "0.749", 16),
            ("0.749", "1.500", 18)], None
    if page == 177 and condition == "SCT850":
        return "Table 2.6.2.0(e), page 2-125, e (LT) rows, S-basis", "LT", [
            ("0.0005", "0.0015", 2), ("0.0015", "0.0020", 3), ("0.0020", "0.0050", 5), ("0.0050", "0.0100", 7), ("0.0100", "0.1875", 8)], "2 in. gauge length"
    if page == 238:
        return "Table 2.6.8.0(c), page 2-185, e (LT) rows, S-basis", "LT", [
            ("0.0015", "0.0049", 2), ("0.0050", "0.0099", 3), ("0.010", "0.019", 4), ("0.020", "0.1874", 5), ("0.1875", "0.500", 6)], None
    if page == 251:
        low, mid, high = {"H900": (5, 8, 10), "H925": (5, 8, 10), "H1025": (5, 8, 12), "H1075": (5, 9, 13), "H1100": (5, 10, 14),
                          "H1150": (8, 10, 16)}[condition]
        return f"Table 2.6.9.0(c), page 2-197, e (LT), {condition} column, S-basis", "LT", [
            ("0.015", "0.186", low), ("0.187", "0.625", mid), ("0.626", "4.000", high)], None
    if page == 268 and "Sheet" in form:
        return "Table 2.6.10.0(c), page 2-215, e (LT) rows, S-basis", "LT", [("0.005", "0.010", 4), ("0.011", "0.019", 5), ("0.020", "0.187", 6)], None
    if page == 277:
        rows = {"½ Hard": [(None, "0.015", 15), ("0.016", None, 18)], "¾ Hard": [(None, "0.030", 10), ("0.031", None, 12)],
                "Full Hard": [(None, "0.015", 8), ("0.016", None, 9)]}.get(condition)
        return rows and (f"Table 2.7.1.0(c), page 2-224, e (LT), {condition.lower()} rows, S-basis", "LT", rows, None)
    if page == 382:
        rows = [("0.025", "0.049", 5), ("0.050", "0.249", 6)] if condition == "T81" else [
            ("0.018", "0.024", 10), ("0.025", "0.049", 12), ("0.050", "0.259", 14), ("0.260", "0.500", 16)]
        return f"Table 3.2.3.0(h), page 3-81, e (L), {condition} rows, S-basis", "L", rows, "Full-section specimen"
    if page == 569:
        rows = [("0.025", "0.049", 10), ("0.050", "0.259", 12), ("0.260", "0.500", 14)] if condition.startswith("T6") else [
            ("0.025", "0.049", 16), ("0.050", "0.259", 18), ("0.260", "0.500", 20)]
        return f"Table 3.6.2.0(c2), page 3-268, e (L), {condition.split()[0]} rows, S-basis", "L", rows, "Full-section specimen"
    if page in (148, 149) and column <= 2:
        return f"Table 2.5.1.0({'b' if page == 148 else 'c'}), page 2-9{4 if page == 148 else 5}, elongation footnote, S-basis", None, [
            (None, "0.090", "2.5"), ("0.091", "0.125", "3.0"), ("0.126", "0.250", "4.0"), ("0.251", "0.375", "5.0"), ("0.376", None, "6.0")], None
    if page == 900:
        comp = {"CP-4": (25, 20, 18), "CP-3": (20, 18, 15), "CP-2": (18, 15, 12), "CP-1": (15, 12, 10)}[field["comp"].replace("Comp. ", "")]
        return "Table 5.2.1.0(c), page 5-8, elongation footnote, S-basis", "L", [
            ("0.188", "1.000", comp[0]), ("1.001", "2.000", comp[1]), ("2.001", "3.000", comp[2])], None
    if page == 1158 and column == 0:
        return "Table 6.4.1.0(b), page 6-118, elongation footnote, S-basis", "LT", [
            (None, "0.020", 30), ("0.021", "0.032", 35), ("0.033", "0.043", 40), ("0.043", None, 45)], None
    return None


# Numbers that contradict their own table: (PDF page, first column) -> (property, direction, bases, why).
DOUBTFUL = {
    (986, 0): [("Ftu", "LT", "B", "The B-basis Ftu (LT) is printed as 150 ksi, below the A-basis 155 ksi and the B-basis yield strength of "
                                  "154 ksi, so it looks misprinted and is left off.")],
    (666, 2): [("Fsu", None, "AB", "Fsu is printed as 46 ksi A-basis and 45 ksi B-basis. A B-basis value is never the lower one, so both are "
                                   "left off.")],
}
# A density another table of the same alloy prints, where this one has none.
DENSITY = {951: ("0.160", "Table 5.4.1.0(b), page 5-53")}

# Footnotes that belong to no card: (PDF page) -> letters.
UNUSED_NOTES = {148: ["a"]}  # the elongations below give it

PAGES = {
    178: {"extra_notes": [(2, "d", "Fty (LT)")]},
    254: {"spans": {("G", None): [None] * 3},
          "remark": "The printed shear modulus of 12.7 x 10^3 ksi is left off: the table's own E and Poisson's ratio give 11.2, which the "
                    "other 17-4PH tables print, so it looks misprinted."},
    277: {"extra_notes": [(None, x, "the alloy") for x in "abc"]},
    535: {"spans": {("G", None): [None] * 4},
          "remark": "The printed shear modulus of 3.35 x 10^3 ksi is left off: the table's own E and Poisson's ratio give 3.83, and the 5083 "
                    "sheet table prints 3.85, so it looks misprinted."},
    742: {"physical": [("K, Btu/", [(0, 0, "76 (at 77 F)"), (1, 7, "90 (at 77 F)")])]},
    841: {"extra_notes": [(None, "a", "Fcy (LT)")]},
    842: {"extra_notes": [(None, "a", "Fcy (LT)")]},
    843: {"relabel": {("thickness", "b"): "a"}},  # the page marks the tube's wall thickness with the bearing footnote
    1056: {"extra_notes": [(2, "c", "e (L)")]},
    1124: {"spans": {("density", None): ["0.298"] * 5}, "ignore": {("C, K, and \u03b1", 1)}},
    1138: {"basis": ["A", "B"] * 6},
    1214: {"spans": {("mu", "L"): ["0.33", "0.34", "0.34", "0.32"], ("mu", "LT"): ["0.29", "0.27", "0.26", "0.25"]}, "ignore": {("", 4)}},
    # The Basis row holds only a footnote: these values have no statistical or specification basis.
    78: {"basis": [""] * 8, "extra_notes": [(None, "b", "every mechanical property")]},
    79: {"basis": [""] * 7, "extra_notes": [(None, "d", "every mechanical property")]},
    # The page prints each header one row off its label.
    571: {"header": [
        ("Specification", [(0, 0, "AMS 4116 and AMS-QQ-A-225/8"), (1, 1, "AMS 4128 and AMS-QQ-A-225/8"), (2, 2, "AMS-QQ-A-225/8"),
                           (3, 3, "AMS 4117 and AMS-QQ-A-225/8"), (4, 4, "AMS 4128 and AMS-QQ-A-225/8"),
                           (5, 5, "AMS 4115, AMS 4116, and AMS-QQ-A-225/8")]),
        ("Form", [(0, 5, "Rolled, drawn, or cold-finished rod and special shapes")]),
        ("Temper", [(0, 0, "T4"), (1, 1, "T451"), (2, 2, "T42^a"), (3, 3, "T6"), (4, 4, "T651"), (5, 5, "T62^a")]),
        ("Cross-Sectional Area, in", [(0, 5, "≤50")]),
        ("Thickness, in.", [(0, 0, "≤8.000"), (1, 1, "0.500-8.000"), (2, 3, "≤8.000"), (4, 4, "0.500-8.000"), (5, 5, "≤8.000")]),
        ("Basis", [(0, 5, "S")])]},
    854: {"header": [
        ("Specification", [(0, 5, "ASTM B 107")]),
        ("Form", [(0, 3, "Extruded rod, bar, and solid shapes"), (4, 4, "Extruded hollow shapes"), (5, 5, "Extruded tube")]),
        ("Temper", [(0, 5, "F")]),
        ("Cross-sectional area", [(0, 0, "<2.000"), (1, 1, "2.000-2.999"), (2, 2, "3.000-4.999"), (3, 3, "5.000-39.999"), (4, 4, "All")]),
        ("Outside Diameter", [(5, 5, "<3.000")]), ("Thickness, in.", [(0, 4, "All"), (5, 5, "0.028-0.750")]),
        ("Basis", [(0, 5, "S")])]},
    855: {"header": [
        ("Specification", [(0, 8, "AMS 4352"), (9, 10, "AMS 4362")]),
        ("Form", [(0, 5, "Extruded rod, bar, and solid shapes"), (6, 6, "Extruded hollow shapes"), (7, 8, "Extruded tube"),
                  (9, 9, "Die forging"), (10, 10, "Hand forging")]),
        ("Temper", [(0, 10, "T5")]),
        ("Cross-sectional area", [(0, 0, "<2.000"), (1, 1, "2.000-2.999"), (2, 2, "3.000-4.999"), (3, 3, "5.000-9.999"),
                                  (4, 4, "10.000-24.999"), (5, 5, "25.000-39.999"), (6, 6, "All")]),
        ("Outside Diameter", [(7, 7, "<3.000"), (8, 8, "3.000-8.500")]),
        ("Thickness, in.", [(0, 6, "All"), (7, 7, "0.028-0.250"), (8, 8, "0.094-1.188"), (9, 9, "<3.000"), (10, 10, "<6.000")]),
        ("Basis", [(0, 10, "S")])]},
}
