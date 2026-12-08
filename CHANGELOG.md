# Changelog

## 0.1.0 - 2026-12-09

Initial release.

- CSV punch import with English and Chinese headers; multiple segments
  per day merge to earliest check-in and latest check-out; missing
  punches are preserved.
- Configurable work schedule: start/end time, grace minutes, weekend
  days, holidays and make-up workdays.
- Late and early-leave evaluation with grace-boundary rules.
- Overtime split into weekday, weekend and holiday categories with a
  configurable minimum block (default 30 minutes).
- Monthly summaries per employee (attendance, absence, late, early
  leave, missing punches, overtime) with CSV export.
- Anomaly detection: missing punch, single punch, short or long
  duration, non-workday punch and invalid time order.
- Test suite including a randomised cross-check against an independent
  brute-force reference implementation.
