"""CSV import of punch records and export of monthly summaries."""

from __future__ import annotations

import csv
import io
from datetime import date, time
from pathlib import Path

from .models import DayAttendance, MonthlySummary

_HEADER_ALIASES = {
    "employee": "employee",
    "员工": "employee",
    "姓名": "employee",
    "date": "date",
    "日期": "date",
    "check_in": "check_in",
    "上班打卡": "check_in",
    "上班": "check_in",
    "check_out": "check_out",
    "下班打卡": "check_out",
    "下班": "check_out",
}

SUMMARY_FIELDS = [
    "employee",
    "year",
    "month",
    "workdays",
    "attendance_days",
    "complete_days",
    "absent_days",
    "late_count",
    "late_minutes_total",
    "early_leave_count",
    "early_minutes_total",
    "missing_punch_count",
    "non_workday_punch_days",
    "weekday_overtime_minutes",
    "weekend_overtime_minutes",
    "holiday_overtime_minutes",
    "total_overtime_minutes",
    "total_overtime_hours",
]


def _parse_time(text: str) -> time | None:
    text = text.strip()
    if not text:
        return None
    parts = text.split(":")
    if len(parts) == 2:
        hour, minute = parts
        return time(int(hour), int(minute))
    if len(parts) == 3:
        hour, minute, second = parts
        return time(int(hour), int(minute), int(second))
    raise ValueError(f"invalid time value: {text!r}")


def _parse_date(text: str) -> date:
    text = text.strip()
    parts = text.split("-")
    if len(parts) != 3:
        raise ValueError(f"invalid date value: {text!r}")
    year, month, day = (int(p) for p in parts)
    return date(year, month, day)


def load_punches_from_text(csv_text: str) -> list[DayAttendance]:
    """Parse punch CSV text into merged per-day records.

    Expected columns (English or Chinese headers both work):
    employee,date,check_in,check_out

    Multiple rows for the same employee and date are merged:
    earliest check-in and latest check-out win. Empty time cells
    mean a missing punch. Rows where both times are empty still
    register the day with zero punches. Results are sorted by
    employee then date.
    """
    reader = csv.DictReader(io.StringIO(csv_text))
    if reader.fieldnames is None:
        raise ValueError("CSV text has no header row")
    field_map: dict[str, str] = {}
    for raw_name in reader.fieldnames:
        key = (raw_name or "").strip()
        canonical = _HEADER_ALIASES.get(key)
        if canonical is not None:
            field_map[raw_name] = canonical
    for required in ("employee", "date", "check_in", "check_out"):
        if required not in field_map.values():
            raise ValueError(f"CSV is missing required column: {required}")

    merged: dict[tuple[str, date], DayAttendance] = {}
    for line_no, row in enumerate(reader, start=2):
        values = {field_map[k]: (v or "") for k, v in row.items() if k in field_map}
        employee = values["employee"].strip()
        if not employee:
            raise ValueError(f"empty employee on CSV line {line_no}")
        try:
            day = _parse_date(values["date"])
            check_in = _parse_time(values["check_in"])
            check_out = _parse_time(values["check_out"])
        except ValueError as exc:
            raise ValueError(f"CSV line {line_no}: {exc}") from exc
        key = (employee, day)
        record = merged.get(key)
        if record is None:
            record = DayAttendance(employee=employee, day=day)
            merged[key] = record
        record.add_segment(check_in, check_out)

    return sorted(merged.values(), key=lambda r: (r.employee, r.day))


def load_punches(path: str | Path) -> list[DayAttendance]:
    """Load punch records from a CSV file (UTF-8, BOM tolerated)."""
    text = Path(path).read_text(encoding="utf-8-sig")
    return load_punches_from_text(text)


def summary_to_csv_text(summaries: list[MonthlySummary]) -> str:
    """Render monthly summaries as CSV text."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=SUMMARY_FIELDS, lineterminator="\n")
    writer.writeheader()
    for summary in summaries:
        writer.writerow(
            {
                "employee": summary.employee,
                "year": summary.year,
                "month": summary.month,
                "workdays": summary.workdays,
                "attendance_days": summary.attendance_days,
                "complete_days": summary.complete_days,
                "absent_days": summary.absent_days,
                "late_count": summary.late_count,
                "late_minutes_total": summary.late_minutes_total,
                "early_leave_count": summary.early_leave_count,
                "early_minutes_total": summary.early_minutes_total,
                "missing_punch_count": summary.missing_punch_count,
                "non_workday_punch_days": summary.non_workday_punch_days,
                "weekday_overtime_minutes": summary.weekday_overtime_minutes,
                "weekend_overtime_minutes": summary.weekend_overtime_minutes,
                "holiday_overtime_minutes": summary.holiday_overtime_minutes,
                "total_overtime_minutes": summary.total_overtime_minutes,
                "total_overtime_hours": f"{summary.total_overtime_hours:.2f}",
            }
        )
    return buffer.getvalue()


def write_summary_csv(summaries: list[MonthlySummary], path: str | Path) -> None:
    """Write monthly summaries to a CSV file (UTF-8)."""
    Path(path).write_text(summary_to_csv_text(summaries), encoding="utf-8")
