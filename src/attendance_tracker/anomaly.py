"""Anomalous attendance detection."""

from __future__ import annotations

from .models import Anomaly, DayAttendance, WorkSchedule
from .rules import day_kind

MISSING_PUNCH = "missing_punch"
SINGLE_PUNCH = "single_punch"
SHORT_DURATION = "short_duration"
LONG_DURATION = "long_duration"
NON_WORKDAY_PUNCH = "non_workday_punch"
INVALID_TIME_ORDER = "invalid_time_order"


def detect_anomalies(
    records: list[DayAttendance], schedule: WorkSchedule
) -> list[Anomaly]:
    """Detect anomalies across merged day records.

    Codes:
    - missing_punch: a workday with exactly one of check-in/check-out.
    - single_punch: only one punch timestamp in the whole day.
    - short_duration: worked duration below min_work_minutes.
    - long_duration: worked duration above max_work_minutes.
    - non_workday_punch: any punch on a weekend or holiday.
    - invalid_time_order: check-out at or before check-in.

    One day can produce several anomalies. Results are sorted by
    employee, date, then code for stable reporting.
    """
    anomalies: list[Anomaly] = []
    for record in records:
        kind = day_kind(record.day, schedule)
        workday = kind == "workday"

        if workday and record.is_partial:
            missing = "check-in" if record.first_in is None else "check-out"
            anomalies.append(
                Anomaly(record.employee, record.day, MISSING_PUNCH, f"missing {missing}")
            )
        if record.punch_count == 1:
            anomalies.append(
                Anomaly(record.employee, record.day, SINGLE_PUNCH, "only one punch recorded")
            )
        if not workday and record.has_any_punch:
            anomalies.append(
                Anomaly(
                    record.employee,
                    record.day,
                    NON_WORKDAY_PUNCH,
                    f"punched on {kind}",
                )
            )
        duration = record.duration_minutes
        if duration is not None:
            if duration <= 0:
                anomalies.append(
                    Anomaly(
                        record.employee,
                        record.day,
                        INVALID_TIME_ORDER,
                        f"check-out not after check-in ({duration} min)",
                    )
                )
            elif duration < schedule.min_work_minutes:
                anomalies.append(
                    Anomaly(
                        record.employee,
                        record.day,
                        SHORT_DURATION,
                        f"worked {duration} min < {schedule.min_work_minutes} min",
                    )
                )
            elif duration > schedule.max_work_minutes:
                anomalies.append(
                    Anomaly(
                        record.employee,
                        record.day,
                        LONG_DURATION,
                        f"worked {duration} min > {schedule.max_work_minutes} min",
                    )
                )

    anomalies.sort(key=lambda a: (a.employee, a.day, a.code))
    return anomalies
