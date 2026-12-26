# MIL-HDBK-5J materials

SolidCraft material cards with the design values of MIL-HDBK-5J, "Metallic Materials and Elements for
Aerospace Vehicle Structures" (US Department of Defense, 31 January 2003). The handbook is a US
government work, approved for public release. It was replaced by MMPDS in 2004, which is copyrighted and
is not a source here. Check a design against the current specification.

Every room-temperature design table of Chapters 2 to 7 is here, as 1,111 cards in eight libraries:

| Library | Cards |
|---|---|
| Aluminium sheet and plate | 318 |
| Aluminium bar, tube and extrusions | 160 |
| Aluminium forgings and castings | 150 |
| Steels | 150 |
| Titanium alloys | 134 |
| Heat-resistant alloys | 92 |
| Magnesium alloys | 61 |
| Other alloys (beryllium, copper, cobalt-nickel, aramid laminates) | 46 |

One card is one alloy, condition, form and size range. Every value cites its table, page, row and
printed number. The card quotes the handbook's footnotes for its values.

Not here: the curves (strength against temperature, stress-strain, fatigue, creep), fracture toughness,
and Chapter 8's joints and fasteners.

The cards need SolidCraft 0.73.0 or later. Add this folder as a library place of the kind "folder".

## Where a card differs from the page

- 7249 hand forgings (Table 3.7.9.0(b)) have no cards: the handbook prints no density, and a SolidCraft
  library material needs one.
- Alclad 2524-T3's first column has no card: its thickness is printed as "0.032-", with no upper limit.
- Four printed numbers contradict their own table. They are left off, and the card says so: Ftu (LT)
  B-basis of Ti-6Al-6V-2Sn annealed sheet, Fsu of 7055-T74511 extrusion 0.250 to 0.499 in., and the shear
  modulus of 5083 extrusions and of 17-4PH castings.
- Values the handbook calls estimates or calculated have no basis.
- 5454-O's elongations are printed for 0.020 to 0.031 in. and for 0.030 to 0.050 in. The card gives the lower
  one up to 0.031 in.

## Rebuild

The cards are written by a script, never by hand. It needs the handbook's PDF, poppler's `pdftotext` and
the Python package `pdfplumber`:

```sh
python3 tools/mil-hdbk-5j/make_cards.py MIL-HDBK-5J.pdf packs/mil-hdbk-5j --report report.json
python3 tools/mil-hdbk-5j/test_pack.py    # needs neither the PDF nor pdfplumber
```

- `read_tables.py` and `tables.py`: aluminium sheet and plate, with headers written by hand.
- `grid.py` and `handbook.py`: every other table, read by its ruled cells.
- `odd.py`: each table's alloy, the pages printed in their own way, and the numbers left off.
- `report.json` lists the columns skipped and what the schema can't hold yet.
