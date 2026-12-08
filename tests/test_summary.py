import sys
import unittest
from datetime import date, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from attendance_tracker import WorkSchedule, load_punches_from_text, summarize_month

SCHEDULE = WorkSchedule(
    start_time=time(9, 0),
    end_time=time(18, 0),
    grace_minutes=5,
    overtime_min_minutes=30,
    holidays=frozenset({date(2026, 5, 1)}),
)

# May 2026: 31 days. May 1 (Fri) is a holiday; weekends 2,3,9,10,16,17,23,24,30,31.
# Workdays = 31 - 10 weekend days - 1 holiday = 20.
CSV_TEXT = """employee,date,check_in,check_out
Alice,2026-05-04,08:58,18:02
Alice,2026-05-05,09:20,18:40
Alice,2026-05-06,09:00,
Alice,2026-05-07,09:00,17:00
Alice,2026-05-02,10:00,13:00
Alice,2026-05-01,09:00,11:00
Bob,2026-05-04,09:00,18:00
Bob,2026-06-01,09:00,19:00
"""


class TestMonthlySummary(unittest.TestCase):
    def setUp(self):
        self.records = load_punches_from_text(CSV_TEXT)
        self.summaries = summarize_month(self.records, SCHEDULE, 2026, 5)
        self.by_name = {s.employee: s for s in self.summaries}

    def test_workday_count(self):
        self.assertEqual(self.by_name["Alice"].workdays, 20)

    def test_alice_counts(self):
        alice = self.by_name["Alice"]
        self.assertEqual(alice.attendance_days, 4)  # May 4,5,6,7
        self.assertEqual(alice.complete_days, 3)  # May 6 incomplete
        self.assertEqual(alice.absent_days, 16)
        self.assertEqual(alice.late_count, 1)  # May 5, 09:20
        self.assertEqual(alice.late_minutes_total, 20)
        self.assertEqual(alice.early_leave_count, 1)  # May 7, 17:00
        self.assertEqual(alice.early_minutes_total, 60)
        self.assertEqual(alice.missing_punch_count, 1)  # May 6
        self.assertEqual(alice.non_workday_punch_days, 2)  # May 1 holiday + May 2 Sat

    def test_alice_overtime_split(self):
        alice = self.by_name["Alice"]
        self.assertEqual(alice.weekday_overtime_minutes, 40)  # May 5 until 18:40
        self.assertEqual(alice.weekend_overtime_minutes, 180)  # May 2, 3h
        self.assertEqual(alice.holiday_overtime_minutes, 120)  # May 1, 2h
        self.assertEqual(alice.total_overtime_minutes, 340)
        self.assertEqual(alice.total_overtime_hours, 5.67)

    def test_bob_june_record_ignored(self):
        bob = self.by_name["Bob"]
        self.assertEqual(bob.attendance_days, 1)
        self.assertEqual(bob.absent_days, 19)
        self.assertEqual(bob.total_overtime_minutes, 0)

    def test_explicit_employee_list_includes_absent_staff(self):
        summaries = summarize_month(self.records, SCHEDULE, 2026, 5, employees=["Carol"])
        self.assertEqual(len(summaries), 1)
        self.assertEqual(summaries[0].absent_days, 20)
        self.assertEqual(summaries[0].attendance_days, 0)

    def test_sorted_by_employee(self):
        self.assertEqual([s.employee for s in self.summaries], ["Alice", "Bob"])

    def test_february_leap_year_workdays(self):
        # Feb 2028 is a leap February with 29 days, weekends 5,6,12,13,19,20,26,27.
        summaries = summarize_month([], SCHEDULE, 2028, 2, employees=["Alice"])
        self.assertEqual(summaries[0].workdays, 21)


if __name__ == "__main__":
    unittest.main()
