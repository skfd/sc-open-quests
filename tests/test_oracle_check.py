"""tools/oracle_check.py: the parts that decide a verdict (no engine, no Gradle)."""
from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import oracle_check as oc  # noqa: E402

HEADER = "\t".join(oc.ENGINE_HEADER)


class QuarterTest(unittest.TestCase):
    def test_quarters_turn_at_six_hour_marks_local(self):
        # 23:06Z on 11-28 is 08:06 on 11-29 in Tokyo and 18:06 on 11-28 in Toronto
        t = datetime(2026, 11, 28, 23, 6, tzinfo=timezone.utc)
        self.assertEqual(oc.quarter(t, "Asia/Tokyo"), ("2026-11-29", 1))
        self.assertEqual(oc.quarter(t, "America/Toronto"), ("2026-11-28", 3))
        # 05:59 and 06:00 Berlin (winter, UTC+1) are different quarters of the same day
        a = datetime(2026, 11, 29, 4, 59, tzinfo=timezone.utc)
        b = datetime(2026, 11, 29, 5, 0, tzinfo=timezone.utc)
        self.assertNotEqual(oc.quarter(a, "Europe/Berlin"), oc.quarter(b, "Europe/Berlin"))


    def test_dst_zones_keep_an_hour_clear_of_a_mark(self):
        # 18:30 Toronto (23:30Z): an hour back is 17:30, the quarter before; Tokyo has no DST, so no margin
        near = datetime(2026, 11, 28, 23, 30, tzinfo=timezone.utc)
        self.assertEqual(len(oc.quarters_of([near], "America/Toronto")), 2)
        self.assertEqual(len(oc.quarters_of([near], "Asia/Tokyo")), 1)
        a = datetime(2026, 11, 29, 0, 30, tzinfo=timezone.utc)   # 19:30 Toronto
        b = datetime(2026, 11, 29, 3, 30, tzinfo=timezone.utc)   # 22:30 Toronto
        self.assertEqual(oc.quarters_of([a, b], "America/Toronto"), {("2026-11-28", 3)})


class GatingTest(unittest.TestCase):
    def test_as_the_engines_countries(self):
        self.assertTrue(oc.is_enabled({"type": "AllCountries"}, ["JP"]))
        self.assertTrue(oc.is_enabled(None, ["JP"]))
        self.assertFalse(oc.is_enabled({"type": "AllCountriesExcept", "codes": ["JP"]}, ["JP-38", "JP"]))
        self.assertTrue(oc.is_enabled({"type": "AllCountriesExcept", "codes": ["JP"]}, ["CA", "CA-ON"]))
        # a subdivision code matches only an equal id: CA-ON is in, CA alone is not
        cyc = {"type": "NoCountriesExcept", "codes": ["CA-ON", "US-DC"]}
        self.assertTrue(oc.is_enabled(cyc, ["CA", "CA-ON"]))
        self.assertFalse(oc.is_enabled(cyc, ["CA", "CA-AB"]))


class BboxTest(unittest.TestCase):
    def test_reads_the_area_line_of_the_city(self):
        text = ("area: dumping other's map data, bbox BoundingBox(min=LatLon(latitude=1.0, longitude=2.0), "
                "max=LatLon(latitude=3.0, longitude=4.0))\n"
                "area: dumping matsuyama's map data, bbox BoundingBox(min=LatLon(latitude=33.6783748, "
                "longitude=132.435589), max=LatLon(latitude=34.1317801, longitude=132.9376553))\n")
        self.assertEqual(oc.area_bbox(text, "matsuyama"), (33.6783748, 132.435589, 34.1317801, 132.9376553))
        self.assertEqual(oc.area_bbox("area: dumping x's map data, bbox BoundingBox(min=LatLon(latitude=-1.5E-4, "
                                      "longitude=-80.0), max=LatLon(latitude=2.0, longitude=-79.0))", "x"),
                         (-1.5e-4, -80.0, 2.0, -79.0))
        self.assertIsNone(oc.area_bbox(text, "guelph"))


class CompareTest(unittest.TestCase):
    def engine(self, *rows):
        return oc.read_engine_matches("\n".join([HEADER, *rows]) + "\n", "c")

    def test_equal_differing_and_gated(self):
        engine = self.engine("A\tnode\t1\t1\t0\tc\t0\t0\tfalse", "A\tway\t2\t1\t0\tc\t0\t0\tfalse",
                             "B\tnode\t3\t1\t0\tc\t0\t0\ttrue", "A\tnode\t9\t1\t0\tother\t0\t0\tfalse")
        oracle = oc.read_oracle("quest\ttype\tid\nA\tnode\t1\nA\tway\t2\nB\tnode\t4\nG\tnode\t5\n")
        rows, diffs = oc.compare(["A", "B", "G"], {"G": False}, engine, oracle)
        by = {r["quest"]: r for r in rows}
        self.assertTrue(by["A"]["equal"])            # the other city's row is not read
        self.assertFalse(by["B"]["equal"])
        self.assertTrue(by["G"]["equal"])            # off here: the oracle's 1 is not a difference
        self.assertEqual(by["G"]["oracle"], 1)
        self.assertEqual(diffs, [("B", "engine_only", "node", 3), ("B", "oracle_only", "node", 4)])
        self.assertEqual(oc.verdict(rows, True), "DIFF")
        self.assertEqual(oc.verdict([by["A"], by["G"]], True), "PASS")
        self.assertEqual(oc.verdict([by["A"]], False), "CLOCK")

    def test_engine_rows_in_a_gated_quest_are_a_difference(self):
        engine = self.engine("G\tnode\t5\t1\t0\tc\t0\t0\tfalse")
        rows, diffs = oc.compare(["G"], {"G": False}, engine, {})
        self.assertFalse(rows[0]["equal"])
        self.assertEqual(diffs, [("G", "engine_only", "node", 5)])

    def test_an_oracle_that_gates_itself_gets_no_allowance(self):
        oracle = oc.read_oracle("quest\ttype\tid\nG\tnode\t5\n")
        rows, diffs = oc.compare(["G"], {"G": False}, {}, oracle, oracle_gated=True)
        self.assertFalse(rows[0]["equal"])
        self.assertEqual(diffs, [("G", "oracle_only", "node", 5)])
        rows, _ = oc.compare(["G"], {"G": False}, {}, {}, oracle_gated=True)
        self.assertTrue(rows[0]["equal"])

    def test_rejects_an_unexpected_header(self):
        with self.assertRaises(ValueError):
            oc.read_engine_matches("quest\ttype\tid\n", "c")
        with self.assertRaises(ValueError):
            oc.read_oracle("a\tb\tc\n")


if __name__ == "__main__":
    unittest.main()
