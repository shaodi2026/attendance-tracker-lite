"""Overtime calculation split by weekday / weekend / holiday."""

from __future__ import annotations

from .models import DayAttendance, OvertimeResult, WorkSchedule, time_to_minutes
from .rules import day_kind


def _apply_minimum(raw_minutes: int, minimum: int) -> int:
    """Apply the minimum-block rule: below the threshold counts as zero."""
    if raw_minutes <= 0:
        return 0
    if raw_minutes < minimum:
        return 0
    return raw_minutes


def calculate_overtime(record: DayAttendance, schedule: WorkSchedule) -> OvertimeResult:
    """Calculate overtime for one merged day record.

    - Workday: minutes worked after the scheduled end time.
      Early arrival before start_time does not create overtime.
    - Weekend: full worked duration (last_out - first_in).
    - Holiday: full worked duration, categorised as holiday even
      when the holiday falls on a weekend.
    - The minimum-block rule (overtime_min_minutes) applies to
      every category: raw overtime below it counts as zero.
    - Incomplete days (missing in or out) yield zero overtime on
      non-workdays; on workdays a present check-out still yields
      after-hours overtime, and a missing check-out yields zero.
    - Non-positive durations (out <= in) yield zero.
    """
    kind = day_kind(record.day, schedule)
    minimum = schedule.overtime_min_minutes

    if kind == "workday":
        if record.last_out is None:
            return OvertimeResult()
        raw = time_to_minutes(record.last_out) - time_to_minutes(schedule.end_time)
        return OvertimeResult(weekday_minutes=_apply_minimum(raw, minimum))

    duration = record.duration_minutes
    if duration is None or duration <= 0:
        return OvertimeResult()
    counted = _apply_minimum(duration, minimum)
    if kind == "holiday":
        return OvertimeResult(holiday_minutes=counted)
    return OvertimeResult(weekend_minutes=counted)
