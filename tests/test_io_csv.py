import sys
import tempfile
import unittest
from datetime import date, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from attendance_tracker import (
    WorkSchedule,
    load_punches,
    load_punches_from_text,
    summarize_month,
    summary_to_csv_text,
    write_summary_csv,
)


class TestLoadPunches(unittest.TestCase):
    def test_basic_parse(self):
        records = load_punches_from_text(
            "employee,date,check_in,check_out\nAlice,2026-05-04,08:58,18:02\n"
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].first_in, time(8, 58))
        self.assertEqual(records[0].last_out, time(18, 2))
        self.assertEqual(records[0].duration_minutes, 544)

    def test_multiple_segments_merge_earliest_latest(self):
        records = load_punches_from_text(
            "employee,date,check_in,check_out\n"
            "Alice,2026-05-04,09:10,12:00\n"
            "Alice,2026-05-04,13:00,18:30\n"
            "Alice,2026-05-04,08:50,17:00\n"
        )
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record.first_in, time(8, 50))
        self.assertEqual(record.last_out, time(18, 30))
        self.assertEqual(record.segment_count, 3)
        self.assertEqual(record.punch_count, 6)

    def test_missing_punch_cells(self):
        records = load_punches_from_text(
            "employee,date,check_in,check_out\nAlice,2026-05-04,,18:00\nBob,2026-05-04,09:00,\n"
        )
        by_name = {r.employee: r for r in records}
        self.assertIsNone(by_name["Alice"].first_in)
        self.assertTrue(by_name["Alice"].is_partial)
        self.assertIsNone(by_name["Bob"].last_out)

    def test_chinese_headers(self):
        records = load_punches_from_text("员工,日期,上班打卡,下班打卡\n张三,2026-05-04,09:00,18:00\n")
        self.assertEqual(records[0].employee, "张三")
        self.assertEqual(records[0].day, date(2026, 5, 4))

    def test_seconds_accepted(self):
        records = load_punches_from_text(
            "employee,date,check_in,check_out\nAlice,2026-05-04,09:00:30,18:00:00\n"
        )
        self.assertEqual(records[0].first_in, time(9, 0, 30))

    def test_sorted_output(self):
        records = load_punches_from_text(
            "employee,date,check_in,check_out\n"
            "Bob,2026-05-05,09:00,18:00\n"
            "Alice,2026-05-06,09:00,18:00\n"
            "Alice,2026-05-04,09:00,18:00\n"
        )
        self.assertEqual(
            [(r.employee, r.day) for r in records],
            [("Alice", date(2026, 5, 4)), ("Alice", date(2026, 5, 6)), ("Bob", date(2026, 5, 5))],
        )

    def test_missing_column_rejected(self):
        with self.assertRaises(ValueError):
            load_punches_from_text("employee,date,check_in\nAlice,2026-05-04,09:00\n")

    def test_bad_date_reports_line(self):
        with self.assertRaises(ValueError) as ctx:
            load_punches_from_text(
                "employee,date,check_in,check_out\nAlice,2026/05/04,09:00,18:00\n"
            )
        self.assertIn("line 2", str(ctx.exception))

    def test_load_from_file_with_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "punches.csv"
            path.write_bytes(
                "﻿employee,date,check_in,check_out\nAlice,2026-05-04,09:00,18:00\n".encode("utf-8")
            )
            records = load_punches(path)
            self.assertEqual(len(records), 1)


class TestSummaryExport(unittest.TestCase):
    def test_csv_text_round_trip_shape(self):
        records = load_punches_from_text(
            "employee,date,check_in,check_out\nAlice,2026-05-04,09:00,19:00\n"
        )
        summaries = summarize_month(records, WorkSchedule(), 2026, 5)
        text = summary_to_csv_text(summaries)
        lines = text.strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("employee,year,month,"))
        self.assertIn("Alice,2026,5,", lines[1])
        self.assertIn(",60,", lines[1])  # weekday overtime minutes

    def test_write_summary_csv_file(self):
        records = load_punches_from_text(
            "employee,date,check_in,check_out\nAlice,2026-05-04,09:00,18:00\n"
        )
        summaries = summarize_month(records, WorkSchedule(), 2026, 5)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "summary.csv"
            write_summary_csv(summaries, path)
            self.assertEqual(path.read_text(encoding="utf-8"), summary_to_csv_text(summaries))


if __name__ == "__main__":
    unittest.main()
