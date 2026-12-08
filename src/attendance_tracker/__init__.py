"""attendance-tracker-lite: zero-dependency attendance statistics.

Public API:
    WorkSchedule, DayAttendance, DayEvaluation, OvertimeResult,
    MonthlySummary, Anomaly, day_kind, is_workday, evaluate_day,
    calculate_overtime, summarize_month, detect_anomalies,
    load_punches, load_punches_from_text, summary_to_csv_text,
    write_summary_csv, minutes_to_hhmm
"""

from .anomaly import detect_anomalies
from .io_csv import (
    load_punches,
    load_punches_from_text,
    summary_to_csv_text,
    write_summary_csv,
)
from .models import (
    Anomaly,
    DayAttendance,
    DayEvaluation,
    MonthlySummary,
    OvertimeResult,
    WorkSchedule,
    minutes_to_hhmm,
)
from .overtime import calculate_overtime
from .rules import day_kind, evaluate_day, is_workday
from .summary import summarize_month

__version__ = "0.1.0"

__all__ = [
    "Anomaly",
    "DayAttendance",
    "DayEvaluation",
    "MonthlySummary",
    "OvertimeResult",
    "WorkSchedule",
    "calculate_overtime",
    "day_kind",
    "detect_anomalies",
    "evaluate_day",
    "is_workday",
    "load_punches",
    "load_punches_from_text",
    "minutes_to_hhmm",
    "summarize_month",
    "summary_to_csv_text",
    "write_summary_csv",
]
