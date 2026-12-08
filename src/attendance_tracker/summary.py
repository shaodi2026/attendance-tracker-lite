"""Monthly attendance summaries."""

from __future__ import annotations

import calendar
from datetime import date

from .models import DayAttendance, MonthlySummary, WorkSchedule
from .overtime import calculate_overtime
from .rules import day_kind, evaluate_day


def summarize_month(
    records: list[DayAttendance],
    schedule: WorkSchedule,
    year: int,
    month: int,
    employees: list[str] | None = None,
) -> list[MonthlySummary]:
    """Build one MonthlySummary per employee for the given month.

    Definitions:
    - workdays: workdays in the month under the schedule calendar.
    - attendance_days: workdays with at least one punch.
    - complete_days: workdays with both check-in and check-out.
    - absent_days: workdays with no punch record at all.
    - missing_punch_count: workdays with exactly one punch side.
    - late/early counts and minutes follow evaluate_day rules.
    - non_workday_punch_days: weekend/holiday days with any punch.
    - overtime minutes follow calculate_overtime, split by category.

    Employees default to every employee present in records for the
    month; pass employees explicitly to include staff with no records
    at all (they will show as fully absent). Records outside the
    month are ignored. Results are sorted by employee name.
    """
    days_in_month = calendar.monthrange(year, month)[1]
    month_dates = [date(year, month, d) for d in range(1, days_in_month + 1)]

    by_key: dict[tuple[str, date], DayAttendance] = {}
    found_employees: set[str] = set()
    for record in records:
        if record.day.year == year and record.day.month == month:
            by_key[(record.employee, record.day)] = record
            found_employees.add(record.employee)

    names = sorted(employees) if employees is not None else sorted(found_employees)
    summaries: list[MonthlySummary] = []

    for name in names:
        summary = MonthlySummary(employee=name, year=year, month=month)
        for day in month_dates:
            kind = day_kind(day, schedule)
            record = by_key.get((name, day))
            if kind == "workday":
                summary.workdays += 1
                if record is None or not record.has_any_punch:
                    summary.absent_days += 1
                    continue
                summary.attendance_days += 1
                if record.is_complete:
                    summary.complete_days += 1
                if record.is_partial:
                    summary.missing_punch_count += 1
                evaluation = evaluate_day(record, schedule)
                if evaluation.is_late:
                    summary.late_count += 1
                    summary.late_minutes_total += evaluation.late_minutes
                if evaluation.is_early_leave:
                    summary.early_leave_count += 1
                    summary.early_minutes_total += evaluation.early_minutes
            else:
                if record is not None and record.has_any_punch:
                    summary.non_workday_punch_days += 1

            if record is not None:
                overtime = calculate_overtime(record, schedule)
                summary.weekday_overtime_minutes += overtime.weekday_minutes
                summary.weekend_overtime_minutes += overtime.weekend_minutes
                summary.holiday_overtime_minutes += overtime.holiday_minutes

        summaries.append(summary)

    return summaries
