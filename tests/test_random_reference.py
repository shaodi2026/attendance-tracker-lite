"""Randomised cross-check against an independent brute-force reference.

The reference below is written directly from the specification using
plain integer-minute arithmetic. It shares no code with the library
under test, so agreement across many random inputs is meaningful
evidence that the library implements the spec.
"""

import calendar
import random
import sys
import unittest
from datetime import date, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from attendance_tracker import (
    WorkSchedule,
    detect_anomalies,
    load_punches_from_text,
    summarize_month,
)

START = 9 * 60
END = 18 * 60
GRACE = 5
OT_MIN = 30
MIN_WORK = 240
MAX_WORK = 960
HOLIDAYS = {date(2026, 5, 1), date(2026, 5, 20)}
EXTRA_WORKDAYS = {date(2026, 5, 9)}
WEEKEND = {5, 6}

SCHEDULE = WorkSchedule(
    start_time=time(9, 0),
    end_time=time(18, 0),
    grace_minutes=GRACE,
    overtime_min_minutes=OT_MIN,
    holidays=frozenset(HOLIDAYS),
    extra_workdays=frozenset(EXTRA_WORKDAYS),
    min_work_minutes=MIN_WORK,
    max_work_minutes=MAX_WORK,
)


def ref_kind(day):
    if day in EXTRA_WORKDAYS:
        return "workday"
    if day in HOLIDAYS:
        return "holiday"
    if day.weekday() in WEEKEND:
        return "weekend"
    return "workday"


def ref_merge(segments):
    """segments: list of (employee, day, in_min|None, out_min|None)."""
    merged = {}
    for employee, day, in_min, out_min in segments:
        key = (employee, day)
        entry = merged.setdefault(key, {"in": None, "out": None, "punches": 0})
        if in_min is not None:
            entry["punches"] += 1
            entry["in"] = in_min if entry["in"] is None else min(entry["in"], in_min)
        if out_min is not None:
            entry["punches"] += 1
            entry["out"] = out_min if entry["out"] is None else max(entry["out"], out_min)
    return merged


def ref_summary(segments, year, month):
    merged = ref_merge(segments)
    employees = sorted({emp for emp, day in merged if day.year == year and day.month == month})
    result = {}
    for employee in employees:
        stats = dict(
            workdays=0, attendance_days=0, complete_days=0, absent_days=0,
            late_count=0, late_minutes_total=0, early_leave_count=0,
            early_minutes_total=0, missing_punch_count=0,
            non_workday_punch_days=0, weekday_overtime_minutes=0,
            weekend_overtime_minutes=0, holiday_overtime_minutes=0,
        )
        for d in range(1, calendar.monthrange(year, month)[1] + 1):
            day = date(year, month, d)
            kind = ref_kind(day)
            entry = merged.get((employee, day))
            has_any = entry is not None and (entry["in"] is not None or entry["out"] is not None)
            if kind == "workday":
                stats["workdays"] += 1
                if not has_any:
                    stats["absent_days"] += 1
                else:
                    stats["attendance_days"] += 1
                    if entry["in"] is not None and entry["out"] is not None:
                        stats["complete_days"] += 1
                    if (entry["in"] is None) != (entry["out"] is None):
                        stats["missing_punch_count"] += 1
                    if entry["in"] is not None and entry["in"] > START + GRACE:
                        stats["late_count"] += 1
                        stats["late_minutes_total"] += entry["in"] - START
                    if entry["out"] is not None and entry["out"] < END - GRACE:
                        stats["early_leave_count"] += 1
                        stats["early_minutes_total"] += END - entry["out"]
            else:
                if has_any:
                    stats["non_workday_punch_days"] += 1
            if entry is not None:
                if kind == "workday":
                    if entry["out"] is not None:
                        raw = entry["out"] - END
                        if raw >= OT_MIN:
                            stats["weekday_overtime_minutes"] += raw
                else:
                    if entry["in"] is not None and entry["out"] is not None:
                        duration = entry["out"] - entry["in"]
                        if duration >= OT_MIN and duration > 0:
                            if kind == "holiday":
                                stats["holiday_overtime_minutes"] += duration
                            else:
                                stats["weekend_overtime_minutes"] += duration
        result[employee] = stats
    return result


def ref_anomalies(segments):
    merged = ref_merge(segments)
    found = set()
    for (employee, day), entry in merged.items():
        kind = ref_kind(day)
        has_in = entry["in"] is not None
        has_out = entry["out"] is not None
        if kind == "workday" and (has_in != has_out):
            found.add((employee, day, "missing_punch"))
        if entry["punches"] == 1:
            found.add((employee, day, "single_punch"))
        if kind != "workday" and (has_in or has_out):
            found.add((employee, day, "non_workday_punch"))
        if has_in and has_out:
            duration = entry["out"] - entry["in"]
            if duration <= 0:
                found.add((employee, day, "invalid_time_order"))
            elif duration < MIN_WORK:
                found.add((employee, day, "short_duration"))
            elif duration > MAX_WORK:
                found.add((employee, day, "long_duration"))
    return found


def fmt(minutes):
    return "" if minutes is None else f"{minutes // 60:02d}:{minutes % 60:02d}"


def generate_segments(rng, year, month):
    employees = ["Alice", "Bob", "Carol", "Dave"]
    segments = []
    for employee in employees:
        for d in range(1, calendar.monthrange(year, month)[1] + 1):
            day = date(year, month, d)
            roll = rng.random()
            if roll < 0.25:
                continue  # no record that day
            segment_count = rng.choice([1, 1, 1, 2, 3])
            for _ in range(segment_count):
                in_min = None if rng.random() < 0.08 else rng.randint(7 * 60, 11 * 60)
                if rng.random() < 0.08:
                    out_min = None
                elif rng.random() < 0.03:
                    out_min = rng.randint(0, 8 * 60)  # occasionally invalid order
                else:
                    out_min = rng.randint(15 * 60, 23 * 60 + 59)
                segments.append((employee, day, in_min, out_min))
    return segments


def segments_to_csv(segments):
    lines = ["employee,date,check_in,check_out"]
    for employee, day, in_min, out_min in segments:
        lines.append(f"{employee},{day.isoformat()},{fmt(in_min)},{fmt(out_min)}")
    return "\n".join(lines) + "\n"


SUMMARY_FIELDS = [
    "workdays", "attendance_days", "complete_days", "absent_days",
    "late_count", "late_minutes_total", "early_leave_count",
    "early_minutes_total", "missing_punch_count", "non_workday_punch_days",
    "weekday_overtime_minutes", "weekend_overtime_minutes",
    "holiday_overtime_minutes",
]


class TestRandomReference(unittest.TestCase):
    def check_seed(self, seed):
        rng = random.Random(seed)
        segments = generate_segments(rng, 2026, 5)
        records = load_punches_from_text(segments_to_csv(segments))

        expected = ref_summary(segments, 2026, 5)
        actual = {s.employee: s for s in summarize_month(records, SCHEDULE, 2026, 5)}
        self.assertEqual(sorted(actual), sorted(expected), f"seed {seed}")
        for employee, stats in expected.items():
            summary = actual[employee]
            for field_name in SUMMARY_FIELDS:
                self.assertEqual(
                    getattr(summary, field_name),
                    stats[field_name],
                    f"seed {seed} {employee} {field_name}",
                )
            self.assertEqual(
                summary.total_overtime_minutes,
                stats["weekday_overtime_minutes"]
                + stats["weekend_overtime_minutes"]
                + stats["holiday_overtime_minutes"],
            )

        expected_anomalies = ref_anomalies(segments)
        actual_anomalies = {
            (a.employee, a.day, a.code) for a in detect_anomalies(records, SCHEDULE)
        }
        self.assertEqual(actual_anomalies, expected_anomalies, f"seed {seed} anomalies")

    def test_seed_1(self):
        self.check_seed(1)

    def test_seed_42(self):
        self.check_seed(42)

    def test_seed_2026(self):
        self.check_seed(2026)

    def test_seed_777(self):
        self.check_seed(777)

    def test_many_seeds(self):
        for seed in range(100, 130):
            with self.subTest(seed=seed):
                self.check_seed(seed)


if __name__ == "__main__":
    unittest.main()
