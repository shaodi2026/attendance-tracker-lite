"""End-to-end demo: import punches, summarise May 2026, flag anomalies.

Run from the repository root:
    PYTHONPATH=src python3 examples/demo.py
"""

import sys
from datetime import date, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from attendance_tracker import (
    WorkSchedule,
    detect_anomalies,
    load_punches_from_text,
    minutes_to_hhmm,
    summarize_month,
    summary_to_csv_text,
)

# Realistic punch export for May 2026 (2026-05-01 is a holiday,
# 2026-05-09 is a make-up workday). Note the multi-segment day for
# Alice on 2026-05-12 and the missing punches on 2026-05-06/13.
PUNCH_CSV = """employee,date,check_in,check_out
Alice,2026-05-04,08:57,18:03
Alice,2026-05-05,09:04,18:10
Alice,2026-05-06,09:25,19:40
Alice,2026-05-07,08:59,17:20
Alice,2026-05-08,09:01,18:05
Alice,2026-05-09,09:02,18:00
Alice,2026-05-11,08:58,18:45
Alice,2026-05-12,09:10,12:00
Alice,2026-05-12,13:00,18:20
Alice,2026-05-13,09:00,
Alice,2026-05-14,08:56,18:02
Alice,2026-05-15,09:03,20:00
Alice,2026-05-16,10:00,14:30
Alice,2026-05-01,09:00,12:00
Bob,2026-05-04,09:30,18:30
Bob,2026-05-05,08:50,17:30
Bob,2026-05-06,09:00,18:00
Bob,2026-05-07,09:06,18:15
Bob,2026-05-08,08:55,18:00
Bob,2026-05-09,,18:10
Bob,2026-05-11,09:00,19:30
Bob,2026-05-12,08:59,18:00
Bob,2026-05-13,09:12,18:00
Bob,2026-05-14,09:00,16:40
Bob,2026-05-15,09:00,18:00
Carol,2026-05-04,08:45,18:00
Carol,2026-05-05,08:47,18:00
Carol,2026-05-06,08:44,18:00
Carol,2026-05-07,08:46,18:00
Carol,2026-05-08,08:45,18:00
Carol,2026-05-09,08:45,18:00
Carol,2026-05-11,08:45,18:00
Carol,2026-05-12,08:45,18:00
Carol,2026-05-13,08:45,18:00
Carol,2026-05-14,08:45,18:00
Carol,2026-05-15,08:45,18:00
"""


def main() -> None:
    schedule = WorkSchedule(
        start_time=time(9, 0),
        end_time=time(18, 0),
        grace_minutes=5,
        overtime_min_minutes=30,
        holidays=frozenset({date(2026, 5, 1)}),
        extra_workdays=frozenset({date(2026, 5, 9)}),
    )

    records = load_punches_from_text(PUNCH_CSV)
    print(f"Imported {len(records)} merged day records from punch CSV")
    print("Schedule: 09:00-18:00, grace 5 min, overtime counts from 30 min")
    print("Calendar: holiday 2026-05-01, make-up workday 2026-05-09")
    print()

    summaries = summarize_month(records, schedule, 2026, 5)
    print("Monthly summary for 2026-05")
    print(
        f"{'employee':<10} {'attend':>6} {'absent':>6} {'late':>5} "
        f"{'early':>6} {'missing':>8} {'OT weekday':>10} {'OT weekend':>10} "
        f"{'OT holiday':>10} {'OT total':>9}"
    )
    for summary in summaries:
        print(
            f"{summary.employee:<10} {summary.attendance_days:>6} "
            f"{summary.absent_days:>6} {summary.late_count:>5} "
            f"{summary.early_leave_count:>6} {summary.missing_punch_count:>8} "
            f"{minutes_to_hhmm(summary.weekday_overtime_minutes):>10} "
            f"{minutes_to_hhmm(summary.weekend_overtime_minutes):>10} "
            f"{minutes_to_hhmm(summary.holiday_overtime_minutes):>10} "
            f"{minutes_to_hhmm(summary.total_overtime_minutes):>9}"
        )
    print()

    print("Summary CSV export:")
    print(summary_to_csv_text(summaries), end="")
    print()

    anomalies = detect_anomalies(records, schedule)
    print(f"Anomalies ({len(anomalies)}):")
    for anomaly in anomalies:
        print(f"  {anomaly.employee} {anomaly.day.isoformat()} {anomaly.code}: {anomaly.detail}")


if __name__ == "__main__":
    main()
