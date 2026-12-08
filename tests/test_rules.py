import sys
import unittest
from datetime import date, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from attendance_tracker import DayAttendance, WorkSchedule, day_kind, evaluate_day, is_workday

SCHEDULE = WorkSchedule(
    start_time=time(9, 0),
    end_time=time(18, 0),
    grace_minutes=5,
    holidays=frozenset({date(2026, 5, 1)}),
    extra_workdays=frozenset({date(2026, 5, 9)}),
)


def make(day, first_in=None, last_out=None, employee="Alice"):
    record = DayAttendance(employee=employee, day=day)
    record.add_segment(first_in, last_out)
    return record


class TestCalendar(unittest.TestCase):
    def test_weekday_is_workday(self):
        self.assertEqual(day_kind(date(2026, 5, 4), SCHEDULE), "workday")  # Monday
        self.assertTrue(is_workday(date(2026, 5, 4), SCHEDULE))

    def test_weekend(self):
        self.assertEqual(day_kind(date(2026, 5, 2), SCHEDULE), "weekend")  # Saturday
        self.assertEqual(day_kind(date(2026, 5, 3), SCHEDULE), "weekend")  # Sunday
        self.assertFalse(is_workday(date(2026, 5, 3), SCHEDULE))

    def test_holiday_on_friday(self):
        self.assertEqual(day_kind(date(2026, 5, 1), SCHEDULE), "holiday")

    def test_holiday_wins_over_weekend(self):
        schedule = WorkSchedule(holidays=frozenset({date(2026, 5, 2)}))
        self.assertEqual(day_kind(date(2026, 5, 2), schedule), "holiday")

    def test_extra_workday_overrides_weekend(self):
        # 2026-05-09 is a Saturday but configured as a make-up workday.
        self.assertEqual(day_kind(date(2026, 5, 9), SCHEDULE), "workday")

    def test_custom_weekend(self):
        schedule = WorkSchedule(weekend_days=frozenset({4, 5}))  # Fri/Sat weekend
        self.assertEqual(day_kind(date(2026, 5, 1), schedule), "weekend")
        self.assertEqual(day_kind(date(2026, 5, 3), schedule), "workday")


class TestLateEarly(unittest.TestCase):
    def test_on_time(self):
        result = evaluate_day(make(date(2026, 5, 4), time(8, 55), time(18, 5)), SCHEDULE)
        self.assertFalse(result.is_late)
        self.assertFalse(result.is_early_leave)

    def test_grace_boundary_not_late(self):
        result = evaluate_day(make(date(2026, 5, 4), time(9, 5), time(18, 0)), SCHEDULE)
        self.assertFalse(result.is_late)
        self.assertEqual(result.late_minutes, 0)

    def test_one_minute_past_grace_is_late(self):
        result = evaluate_day(make(date(2026, 5, 4), time(9, 6), time(18, 0)), SCHEDULE)
        self.assertTrue(result.is_late)
        self.assertEqual(result.late_minutes, 6)

    def test_late_minutes_count_from_scheduled_start(self):
        result = evaluate_day(make(date(2026, 5, 4), time(9, 40), time(18, 0)), SCHEDULE)
        self.assertTrue(result.is_late)
        self.assertEqual(result.late_minutes, 40)

    def test_early_boundary_not_early(self):
        result = evaluate_day(make(date(2026, 5, 4), time(9, 0), time(17, 55)), SCHEDULE)
        self.assertFalse(result.is_early_leave)

    def test_one_minute_before_boundary_is_early(self):
        result = evaluate_day(make(date(2026, 5, 4), time(9, 0), time(17, 54)), SCHEDULE)
        self.assertTrue(result.is_early_leave)
        self.assertEqual(result.early_minutes, 6)

    def test_zero_grace(self):
        schedule = WorkSchedule(grace_minutes=0)
        result = evaluate_day(make(date(2026, 5, 4), time(9, 1), time(17, 59)), schedule)
        self.assertTrue(result.is_late)
        self.assertTrue(result.is_early_leave)

    def test_weekend_never_late_or_early(self):
        result = evaluate_day(make(date(2026, 5, 2), time(11, 0), time(12, 0)), SCHEDULE)
        self.assertFalse(result.is_workday)
        self.assertFalse(result.is_late)
        self.assertFalse(result.is_early_leave)

    def test_missing_punches_give_no_verdict(self):
        result = evaluate_day(make(date(2026, 5, 4), None, time(17, 0)), SCHEDULE)
        self.assertFalse(result.is_late)
        self.assertTrue(result.is_early_leave)
        result = evaluate_day(make(date(2026, 5, 4), time(10, 0), None), SCHEDULE)
        self.assertTrue(result.is_late)
        self.assertFalse(result.is_early_leave)

    def test_invalid_schedule_rejected(self):
        with self.assertRaises(ValueError):
            WorkSchedule(start_time=time(18, 0), end_time=time(9, 0))
        with self.assertRaises(ValueError):
            WorkSchedule(grace_minutes=-1)


if __name__ == "__main__":
    unittest.main()
