import datetime as dt
import unittest

from date_utils import deadline_sort_group, parse_iso_date, publication_date_label


class ParseIsoDateTests(unittest.TestCase):
    def test_parses_iso_string(self):
        self.assertEqual(parse_iso_date("2026-12-08"), dt.date(2026, 12, 8))

    def test_accepts_date_and_datetime_values(self):
        expected = dt.date(2026, 12, 8)
        self.assertEqual(parse_iso_date(expected), expected)
        self.assertEqual(parse_iso_date(dt.datetime(2026, 12, 8, 14, 30)), expected)

    def test_returns_none_for_missing_or_invalid_values(self):
        for value in (None, "", "not-a-date", 20261208):
            with self.subTest(value=value):
                self.assertIsNone(parse_iso_date(value))

    def test_returns_none_for_pandas_nat(self):
        try:
            import pandas as pd
        except ImportError:
            self.skipTest("pandas is not installed")
        self.assertIsNone(parse_iso_date(pd.NaT))

    def test_deadline_sort_groups_put_current_records_first(self):
        today = dt.date(2026, 12, 8)
        self.assertEqual(deadline_sort_group("2026-12-10", today), 0)
        self.assertEqual(deadline_sort_group(None, today), 1)
        self.assertEqual(deadline_sort_group("2026-12-07", today), 2)

    def test_publication_date_marks_snapshot_fallback_as_unverified(self):
        self.assertEqual(
            publication_date_label("2026-12-07", "2026-12-07"),
            "日期 2026-12-07（与快照采集日相同，未单独核实）",
        )
        self.assertEqual(
            publication_date_label("2026-10-16", "2026-12-07"),
            "发布日期 2026-10-16",
        )
        self.assertEqual(publication_date_label(None, "2026-12-07"), "发布日期未注明")


if __name__ == "__main__":
    unittest.main()
