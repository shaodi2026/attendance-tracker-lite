# attendance-tracker-lite

A zero-dependency Python 3.11+ library that turns raw punch-clock CSV
exports into monthly attendance statistics: late and early-leave
counts, missing punches, overtime split by weekday / weekend /
holiday, and a list of anomalous days that need a human look.

## 使用场景 (Use cases)

- 行政/HR 每月把考勤机或打卡 App 导出的 CSV 汇总成月度考勤表，
  不再手工数迟到、早退、缺卡和加班。
- 财务按工作日延时加班、周末加班、节假日加班三类分别核对加班时长，
  对接工资核算。
- 异常考勤（缺卡、单次打卡、工时异常过短/过长、非工作日打卡）自动
  标记，行政只需复核被标记的记录。
- 小团队、门店、工厂班组等没有完整 HR 系统、只有打卡导出文件的场景。

## 安装 (Install)

No third-party dependencies. Python 3.11 or newer.

```bash
pip install .
```

Or use it straight from a checkout without installing:

```bash
PYTHONPATH=src python3 examples/demo.py
```

## Quick start

Punch CSV format (English or Chinese headers both work; multiple
rows per employee per day are merged to the earliest check-in and
latest check-out; empty cells mean a missing punch):

```csv
employee,date,check_in,check_out
Alice,2026-05-04,08:57,18:03
Alice,2026-05-12,09:10,12:00
Alice,2026-05-12,13:00,18:20
Alice,2026-05-13,09:00,
```

```python
from datetime import date, time
from attendance_tracker import (
    WorkSchedule, load_punches, summarize_month,
    detect_anomalies, write_summary_csv,
)

schedule = WorkSchedule(
    start_time=time(9, 0),
    end_time=time(18, 0),
    grace_minutes=5,            # 09:05 arrival is not late
    overtime_min_minutes=30,    # overtime counts only from 30 min
    holidays=frozenset({date(2026, 5, 1)}),
    extra_workdays=frozenset({date(2026, 5, 9)}),  # make-up workday
)

records = load_punches("punches.csv")
summaries = summarize_month(records, schedule, 2026, 5)
write_summary_csv(summaries, "summary-2026-05.csv")

for anomaly in detect_anomalies(records, schedule):
    print(anomaly.employee, anomaly.day, anomaly.code, anomaly.detail)
```

Rules in brief:

- Late: first check-in strictly after start + grace; late minutes
  count from the scheduled start. Early leave mirrors this at the
  scheduled end.
- Weekday overtime: minutes after the scheduled end. Weekend and
  holiday overtime: full worked duration. In every category, raw
  overtime below `overtime_min_minutes` counts as zero.
- Monthly summary definitions (attendance days, absent days, missing
  punches and the rest) are documented in `summarize_month`.
- Anomaly codes: `missing_punch`, `single_punch`, `short_duration`,
  `long_duration`, `non_workday_punch`, `invalid_time_order`.

## Demo 输出 (real output)

`examples/demo.py` builds a realistic May 2026 punch export for three
employees (including a holiday, a make-up workday, a multi-segment
day and missing punches) and runs the full pipeline. Its actual
output:

```text
Imported 35 merged day records from punch CSV
Schedule: 09:00-18:00, grace 5 min, overtime counts from 30 min
Calendar: holiday 2026-05-01, make-up workday 2026-05-09

Monthly summary for 2026-05
employee   attend absent  late  early  missing OT weekday OT weekend OT holiday  OT total
Alice          11     10     2      1        1       4:25       4:30       3:00     11:55
Bob            11     10     3      2        1       2:00       0:00       0:00      2:00
Carol          11     10     0      0        0       0:00       0:00       0:00      0:00

Summary CSV export:
employee,year,month,workdays,attendance_days,complete_days,absent_days,late_count,late_minutes_total,early_leave_count,early_minutes_total,missing_punch_count,non_workday_punch_days,weekday_overtime_minutes,weekend_overtime_minutes,holiday_overtime_minutes,total_overtime_minutes,total_overtime_hours
Alice,2026,5,21,11,10,10,2,35,1,40,1,2,265,270,180,715,11.92
Bob,2026,5,21,11,10,10,3,48,2,110,1,0,120,0,0,120,2.00
Carol,2026,5,21,11,11,10,0,0,0,0,0,0,0,0,0,0,0.00

Anomalies (7):
  Alice 2026-05-01 non_workday_punch: punched on holiday
  Alice 2026-05-01 short_duration: worked 180 min < 240 min
  Alice 2026-05-13 missing_punch: missing check-out
  Alice 2026-05-13 single_punch: only one punch recorded
  Alice 2026-05-16 non_workday_punch: punched on weekend
  Bob 2026-05-09 missing_punch: missing check-in
  Bob 2026-05-09 single_punch: only one punch recorded
```

## 测试 (Tests)

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The suite covers grace-boundary late/early rules, every overtime
category and the minimum-block rule, monthly summaries, anomaly
flags, CSV import/export, and a randomised cross-check that compares
summaries and anomalies against an independent brute-force reference
implementation across many generated datasets.

## 限制 (Limitations)

- One schedule per run: shift workers with different start/end times
  per employee need one run per shift group (per-employee schedules
  are on the roadmap).
- Times are same-day clock times (`HH:MM` or `HH:MM:SS`). Overnight
  shifts crossing midnight are not modelled; a check-out at or
  before check-in is flagged as `invalid_time_order`.
- Leave, business trips and approved absences are not tracked:
  workdays without punches count as absent. Feed only the days you
  want judged, or filter the summary afterwards.
- Overtime is reported as minutes/hours, not money. Pay multipliers
  and rounding-to-payroll rules belong to the payroll step.
- Duration uses first check-in to last check-out, so lunch breaks
  inside a day are not deducted.

## 变现对接 (Monetisation)

This library is the engine behind an administrative automation
service offering:

- 考勤月度汇总代处理：客户每月提供打卡导出 CSV，服务方交付月度
  汇总表（出勤/迟到/早退/缺卡/三类加班）与异常清单，按员工数或
  按月收费。
- 定制规则包：按客户的班次、宽限、节假日与调休日历、加班起算
  规则配置 `WorkSchedule`，并对接其工资表模板导出。
- 异常复核工作流：在异常标记之上叠加人工复核与补卡审批记录，
  形成可审计的考勤档案。
- 私有化部署：零依赖、单文件 CSV 进出，可直接部署在客户内网
  机器上，数据不出内网，适合对数据敏感的中小企业。

## 路线图 (Roadmap)

- Per-employee and per-shift schedules.
- Overnight shift support with date-rollover handling.
- Leave / approval import so approved absences stop counting as absent.
- Excel (.xlsx) import and export alongside CSV.
- Optional CLI wrapper (`attendance-tracker summary punches.csv --month 2026-05`).

## License

MIT. See `LICENSE`.
