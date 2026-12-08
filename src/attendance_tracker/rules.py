"""Work-calendar classification and late / early-leave rules."""

from __future__ import annotations

from datetime import date

from .models import DayAttendance, DayEvaluation, WorkSchedule, time_to_minutes


def day_kind(day: date, schedule: WorkSchedule) -> str:
    """Classify a date as 'workday', 'weekend' or 'holiday'.

    Extra workdays (make-up days) win over weekends and holidays.
    Holidays win over weekends when a holiday falls on a weekend.
    """
    if day in schedule.extra_workdays:
        return "workday"
    if day in schedule.holidays:
        return "holiday"
    if day.weekday() in schedule.weekend_days:
        return "weekend"
    return "workday"


def is_workday(day: date, schedule: WorkSchedule) -> bool:
    return day_kind(day, schedule) == "workday"


def evaluate_day(record: DayAttendance, schedule: WorkSchedule) -> DayEvaluation:
    """Evaluate lateness and early leave for one merged day record.

    Rules (workdays only):
    - Late when first_in is strictly after start_time + grace.
      late_minutes counts minutes beyond the scheduled start.
    - Early leave when last_out is strictly before end_time - grace.
      early_minutes counts minutes before the scheduled end.
    - Missing punches produce no late/early verdict for that side.
    Non-workdays never count as late or early leave.
    """
    kind = day_kind(record.day, schedule)
    workday = kind == "workday"
    is_late = False
    late_minutes = 0
    is_early = False
    early_minutes = 0

    if workday and record.first_in is not None:
        start_min = time_to_minutes(schedule.start_time)
        in_min = time_to_minutes(record.first_in)
        if in_min > start_min + schedule.grace_minutes:
            is_late = True
            late_minutes = in_min - start_min

    if workday and record.last_out is not None:
        end_min = time_to_minutes(schedule.end_time)
        out_min = time_to_minutes(record.last_out)
        if out_min < end_min - schedule.grace_minutes:
            is_early = True
            early_minutes = end_min - out_min

    return DayEvaluation(
        employee=record.employee,
        day=record.day,
        is_workday=workday,
        day_kind=kind,
        is_late=is_late,
        late_minutes=late_minutes,
        is_early_leave=is_early,
        early_minutes=early_minutes,
    )
