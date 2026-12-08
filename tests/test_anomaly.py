import sys
import unittest
from datetime import date, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from attendance_tracker import WorkSchedule, detect_anomalies, load_punches_from_text

SCHEDULE = WorkSchedule(
    holidays=frozenset({date(2026, 5, 1)}),
    min_work_minutes=240,
    max_work_minutes=960,
)

CSV_TEXT = """employee,date,check_in,check_out
Alice,2026-05-04,09:00,18:00
Alice,2026-05-05,09:00,
Alice,2026-05-06,09:00,10:00
Alice,2026-05-07,06:00,23:30
Alice,2026-05-02,10:00,12:00
Alice,2026-05-08,18:00,09:00
Alice,2026-05-11,,18:00
"""


class TestAnomalies(unittest.TestCase):
    def setUp(self):
        records = load_punches_from_text(CSV_TEXT)
        self.anomalies = detect_anomalies(records, SCHEDULE)
        self.codes_by_day = {}
        for anomaly in self.anomalies:
            self.codes_by_day.setdefault(anomaly.day, set()).add(anomaly.code)

    def test_clean_day_has_no_anomaly(self):
        self.assertNotIn(date(2026, 5, 4), self.codes_by_day)

    def test_missing_checkout_flagged(self):
        codes = self.codes_by_day[date(2026, 5, 5)]
        self.assertIn("missing_punch", codes)
        self.assertIn("single_punch", codes)

    def test_missing_checkin_flagged(self):
        codes = self.codes_by_day[date(2026, 5, 11)]
        self.assertIn("missing_punch", codes)
        self.assertIn("single_punch", codes)

    def test_short_duration_flagged(self):
        self.assertIn("short_duration", self.codes_by_day[date(2026, 5, 6)])

    def test_long_duration_flagged(self):
        self.assertIn("long_duration", self.codes_by_day[date(2026, 5, 7)])

    def test_non_workday_punch_flagged(self):
        self.assertIn("non_workday_punch", self.codes_by_day[date(2026, 5, 2)])

    def test_invalid_time_order_flagged(self):
        self.assertIn("invalid_time_order", self.codes_by_day[date(2026, 5, 8)])

    def test_sorted_output(self):
        keys = [(a.employee, a.day, a.code) for a in self.anomalies]
        self.assertEqual(keys, sorted(keys))

    def test_duration_boundaries_not_flagged(self):
        text = (
            "employee,date,check_in,check_out\n"
            "Alice,2026-05-04,09:00,13:00\n"  # exactly 240 min
            "Alice,2026-05-05,08:00,00:00\n"  # invalid, skipped below
            "Alice,2026-05-06,02:00,18:00\n"  # exactly 960 min
        )
        records = load_punches_from_text(text)
        anomalies = detect_anomalies(records, SCHEDULE)
        codes = {a.code for a in anomalies}
        self.assertNotIn("short_duration", codes)
        self.assertNotIn("long_duration", codes)


if __name__ == "__main__":
    unittest.main()
