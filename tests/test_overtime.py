import sys
import unittest
from datetime import date, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from attendance_tracker import DayAttendance, WorkSchedule, calculate_overtime

SCHEDULE = WorkSchedule(
    start_time=time(9, 0),
    end_time=time(18, 0),
    overtime_min_minutes=30,
    holidays=frozenset({date(2026, 5, 1)}),
)


def make(day, first_in=None, last_out=None):
    record = DayAttendance(employee="Bob", day=day)
    record.add_segment(first_in, last_out)
    return record


class TestWeekdayOvertime(unittest.TestCase):
    def test_no_overtime_when_leaving_on_time(self):
        result = calculate_overtime(make(date(2026, 5, 4), time(9, 0), time(18, 0)), SCHEDULE)
        self.assertEqual(result.total_minutes, 0)

    def test_overtime_below_minimum_counts_zero(self):
        result = calculate_overtime(make(date(2026, 5, 4), time(9, 0), time(18, 29)), SCHEDULE)
        self.assertEqual(result.weekday_minutes, 0)

    def test_overtime_at_minimum_counts_full(self):
        result = calculate_overtime(make(date(2026, 5, 4), time(9, 0), time(18, 30)), SCHEDULE)
        self.assertEqual(result.weekday_minutes, 30)

    def test_overtime_counts_full_raw_amount(self):
        result = calculate_overtime(make(date(2026, 5, 4), time(9, 0), time(20, 15)), SCHEDULE)
        self.assertEqual(result.weekday_minutes, 135)
        self.assertEqual(result.weekend_minutes, 0)
        self.assertEqual(result.holiday_minutes, 0)

    def test_early_arrival_is_not_overtime(self):
        result = calculate_overtime(make(date(2026, 5, 4), time(7, 0), time(18, 0)), SCHEDULE)
        self.assertEqual(result.total_minutes, 0)

    def test_missing_checkout_zero(self):
        result = calculate_overtime(make(date(2026, 5, 4), time(9, 0), None), SCHEDULE)
        self.assertEqual(result.total_minutes, 0)

    def test_missing_checkin_still_counts_after_hours(self):
        result = calculate_overtime(make(date(2026, 5, 4), None, time(19, 0)), SCHEDULE)
        self.assertEqual(result.weekday_minutes, 60)

    def test_zero_minimum_counts_any_overtime(self):
        schedule = WorkSchedule(overtime_min_minutes=0)
        result = calculate_overtime(make(date(2026, 5, 4), time(9, 0), time(18, 5)), schedule)
        self.assertEqual(result.weekday_minutes, 5)


class TestWeekendHolidayOvertime(unittest.TestCase):
    def test_weekend_counts_full_duration(self):
        result = calculate_overtime(make(date(2026, 5, 2), time(10, 0), time(14, 0)), SCHEDULE)
        self.assertEqual(result.weekend_minutes, 240)
        self.assertEqual(result.weekday_minutes, 0)

    def test_weekend_below_minimum_zero(self):
        result = calculate_overtime(make(date(2026, 5, 2), time(10, 0), time(10, 20)), SCHEDULE)
        self.assertEqual(result.total_minutes, 0)

    def test_holiday_counts_as_holiday(self):
        result = calculate_overtime(make(date(2026, 5, 1), time(9, 0), time(13, 0)), SCHEDULE)
        self.assertEqual(result.holiday_minutes, 240)
        self.assertEqual(result.weekend_minutes, 0)

    def test_holiday_on_weekend_counts_as_holiday(self):
        schedule = WorkSchedule(holidays=frozenset({date(2026, 5, 2)}))
        result = calculate_overtime(make(date(2026, 5, 2), time(9, 0), time(12, 0)), schedule)
        self.assertEqual(result.holiday_minutes, 180)
        self.assertEqual(result.weekend_minutes, 0)

    def test_partial_weekend_day_zero(self):
        result = calculate_overtime(make(date(2026, 5, 2), time(10, 0), None), SCHEDULE)
        self.assertEqual(result.total_minutes, 0)

    def test_invalid_duration_zero(self):
        result = calculate_overtime(make(date(2026, 5, 2), time(14, 0), time(10, 0)), SCHEDULE)
        self.assertEqual(result.total_minutes, 0)


if __name__ == "__main__":
    unittest.main()
