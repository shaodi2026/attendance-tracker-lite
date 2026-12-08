"""Core data models for attendance tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time


def time_to_minutes(value: time) -> int:
    """Convert a time of day to minutes since midnight (seconds ignored beyond minute precision)."""
    return value.hour * 60 + value.minute


def minutes_to_hhmm(minutes: int) -> str:
    """Format a duration in minutes as H:MM, e.g. 125 -> '2:05'."""
    sign = "-" if minutes < 0 else ""
    total = abs(int(minutes))
    return f"{sign}{total // 60}:{total % 60:02d}"


@dataclass(frozen=True)
class WorkSchedule:
    """Configurable work schedule and calendar rules.

    Attributes:
        start_time: Scheduled start of the workday.
        end_time: Scheduled end of the workday.
        grace_minutes: Grace period. Arriving at or before
            start_time + grace is not late; leaving at or after
            end_time - grace is not early leave.
        overtime_min_minutes: Minimum overtime block that counts.
            Raw overtime below this threshold counts as zero; at or
            above it, the full raw amount counts.
        weekend_days: Weekday numbers treated as weekend (Monday=0).
        holidays: Dates treated as holidays (non-workdays).
        extra_workdays: Dates forced to be workdays even if they fall
            on a weekend or holiday (make-up workdays).
        min_work_minutes: Durations shorter than this are anomalous.
        max_work_minutes: Durations longer than this are anomalous.
    """

    start_time: time = time(9, 0)
    end_time: time = time(18, 0)
    grace_minutes: int = 5
    overtime_min_minutes: int = 30
    weekend_days: frozenset[int] = frozenset({5, 6})
    holidays: frozenset[date] = frozenset()
    extra_workdays: frozenset[date] = frozenset()
    min_work_minutes: int = 240
    max_work_minutes: int = 16 * 60

    def __post_init__(self) -> None:
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        if self.grace_minutes < 0:
            raise ValueError("grace_minutes must be >= 0")
        if self.overtime_min_minutes < 0:
            raise ValueError("overtime_min_minutes must be >= 0")
        if self.min_work_minutes < 0 or self.max_work_minutes <= self.min_work_minutes:
            raise ValueError("require 0 <= min_work_minutes < max_work_minutes")
        for day in self.weekend_days:
            if day < 0 or day > 6:
                raise ValueError("weekend_days entries must be in 0..6")


@dataclass
class DayAttendance:
    """All punches of one employee on one calendar date, merged.

    Multiple punch segments on the same day are merged by taking the
    earliest check-in and the latest check-out.
    """

    employee: str
    day: date
    first_in: time | None = None
    last_out: time | None = None
    segment_count: int = 0
    punch_count: int = 0

    @property
    def has_any_punch(self) -> bool:
        return self.first_in is not None or self.last_out is not None

    @property
    def is_complete(self) -> bool:
        return self.first_in is not None and self.last_out is not None

    @property
    def is_partial(self) -> bool:
        return (self.first_in is None) != (self.last_out is None)

    @property
    def duration_minutes(self) -> int | None:
        """Minutes between first check-in and last check-out, or None if incomplete."""
        if self.first_in is None or self.last_out is None:
            return None
        return time_to_minutes(self.last_out) - time_to_minutes(self.first_in)

    def add_segment(self, check_in: time | None, check_out: time | None) -> None:
        """Merge one punch segment (one CSV row) into this day."""
        self.segment_count += 1
        if check_in is not None:
            self.punch_count += 1
            if self.first_in is None or check_in < self.first_in:
                self.first_in = check_in
        if check_out is not None:
            self.punch_count += 1
            if self.last_out is None or check_out > self.last_out:
                self.last_out = check_out


@dataclass(frozen=True)
class DayEvaluation:
    """Late / early-leave evaluation of one day."""

    employee: str
    day: date
    is_workday: bool
    day_kind: str  # "workday" | "weekend" | "holiday"
    is_late: bool
    late_minutes: int
    is_early_leave: bool
    early_minutes: int


@dataclass(frozen=True)
class OvertimeResult:
    """Overtime minutes of one day, split by category."""

    weekday_minutes: int = 0
    weekend_minutes: int = 0
    holiday_minutes: int = 0

    @property
    def total_minutes(self) -> int:
        return self.weekday_minutes + self.weekend_minutes + self.holiday_minutes


@dataclass
class MonthlySummary:
    """Monthly attendance summary for one employee."""

    employee: str
    year: int
    month: int
    workdays: int = 0
    attendance_days: int = 0
    complete_days: int = 0
    absent_days: int = 0
    late_count: int = 0
    late_minutes_total: int = 0
    early_leave_count: int = 0
    early_minutes_total: int = 0
    missing_punch_count: int = 0
    non_workday_punch_days: int = 0
    weekday_overtime_minutes: int = 0
    weekend_overtime_minutes: int = 0
    holiday_overtime_minutes: int = 0

    @property
    def total_overtime_minutes(self) -> int:
        return (
            self.weekday_overtime_minutes
            + self.weekend_overtime_minutes
            + self.holiday_overtime_minutes
        )

    @property
    def total_overtime_hours(self) -> float:
        return round(self.total_overtime_minutes / 60, 2)


@dataclass(frozen=True)
class Anomaly:
    """One anomalous attendance finding."""

    employee: str
    day: date
    code: str
    detail: str
