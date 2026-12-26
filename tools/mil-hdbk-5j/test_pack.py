#!/usr/bin/env python3
"""Check the committed MIL-HDBK-5J pack without the PDF: python3 tools/mil-hdbk-5j/test_pack.py"""
import json
import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from make_cards import MAX_PROPERTIES, check_card, dump  # noqa: E402

PACK = HERE.parents[1] / "packs/mil-hdbk-5j"


class Pack(unittest.TestCase):
    def setUp(self):
        self.libraries = sorted(f.parent for f in PACK.glob("*/*.sclibrary.json"))
        self.cards = {f: json.loads(f.read_text()) for f in sorted(PACK.glob("*/materials/*.json"))}

    def test_every_card_keeps_the_handbooks_rules(self):
        self.assertGreater(len(self.cards), 1000)
        for file, entry in self.cards.items():
            with self.subTest(file.name):
                self.assertEqual(check_card(entry), [])
                self.assertEqual(file.name, entry["id"] + ".json")
                self.assertLessEqual(len(entry["card"]["properties"]), MAX_PROPERTIES)
                self.assertEqual(file.read_text(), dump(entry), "written by make_cards.py, not by hand")

    def test_no_description_shows_a_missing_value(self):
        for file, entry in self.cards.items():
            self.assertNotRegex(entry["card"]["description"], r"\bNone\b", file.name)

    def test_no_two_cards_share_an_id_or_a_name(self):
        for key in (lambda e: e["id"], lambda e: e["card"]["designation"]):
            self.assertEqual(len({key(e) for e in self.cards.values()}), len(self.cards))

    def test_each_library_fits_solidcrafts_limits(self):
        self.assertEqual(len(self.libraries), 8)
        ids = {json.loads(next(f.glob("*.sclibrary.json")).read_text())["id"] for f in self.libraries}
        self.assertEqual(len(ids), 8)
        for folder in self.libraries:
            files = [f for f in folder.rglob("*") if f.is_file()]
            self.assertLessEqual(len(files) - 1, 1024, folder.name)
            self.assertLess(sum(f.stat().st_size for f in files), 4 * 2**20, folder.name)

    def test_printed_values_read_by_eye(self):
        """Numbers read from the page images, not from the text the reader uses."""
        def printed(card, start):
            states = [p["conditions"]["state"] for p in next(e for e in self.cards.values() if e["id"] == card)["card"]["properties"]]
            return [s.split("printed ")[1] for s in states if start in s]
        self.assertEqual(printed("mil-hdbk-5j-7050-t7451-plate-0.250-1.500", " Ftu (L) row"), ["74 ksi", "76 ksi"])
        self.assertEqual(printed("mil-hdbk-5j-7050-t7451-plate-1.501-2.000", "e/D = 2.0, B"), ["146 ksi", "107 ksi"])
        self.assertEqual(printed("mil-hdbk-5j-2024-t42-plate-0.500-1.000", " Ftu (L) row"), ["61 ksi"])
        self.assertEqual(printed("mil-hdbk-5j-5083-h343-sheet-0.126-0.249", " Fty (L) row"), ["39 ksi"])
        self.assertEqual(printed("mil-hdbk-5j-clad-7475-t761-sheet-0.188-0.249", " Ftu (LT) row"), ["70 ksi", "72 ksi"])
        self.assertEqual(printed("mil-hdbk-5j-az31b-f-extrusion-0.250-1.499", " Fbry row"), ["23 ksi", "23 ksi"])
        self.assertEqual(printed("mil-hdbk-5j-17-4ph-h1000-casting", " Fbru row"), ["254 ksi", "329 ksi"])
        self.assertEqual(printed("mil-hdbk-5j-haynes-230-2250-anneal-bar-to-1.000", " e (L) row"), ["35 percent", "46 percent"])
        self.assertEqual(printed("mil-hdbk-5j-custom-450-st-bar-to-12.000", " e (L) row"), ["10 percent"])
        self.assertEqual(printed("mil-hdbk-5j-ti-6al-6v-2sn-annealed-plate-1.501-2.000", " Fcy (LT) row"), ["136 ksi"])


if __name__ == "__main__":
    unittest.main()
