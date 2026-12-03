"""
打刻計算ロジック (ClockCalculate) のビジネスロジックテスト。

ClockRepository のクラスレベル DB クエリ問題を修正済みのため、
通常どおりトップレベルでインポートできる。
各テストでは ClockRepository をモック化して計算ロジックのみを検証する。
"""
from django.test import TestCase
from datetime import datetime, date, timedelta
from decimal import Decimal
from unittest.mock import MagicMock

from features.clock.usecases.clock_calc import ClockCalculate


class TestClockCalculate(TestCase):

    def setUp(self):
        """各テスト前にリポジトリをモック化してクリーンな状態にする"""
        self._original_repo = ClockCalculate.clock_repository
        self.mock_repo = MagicMock()
        ClockCalculate.clock_repository = self.mock_repo

    def tearDown(self):
        """テスト後にリポジトリを元に戻して後続テストへの影響を防ぐ"""
        ClockCalculate.clock_repository = self._original_repo

    # ------------------------------------------------------------------ helpers

    def _make_record(self, date_str, time_str, break_time=Decimal("1.00")):
        """打刻レコードを模倣する MagicMock を生成する"""
        record = MagicMock()
        record.date_stamp = datetime.strptime(date_str, "%Y-%m-%d").date()
        record.time_stamp = datetime.strptime(time_str, "%H:%M").time()
        record.break_time = break_time
        return record

    def _set_clocks(self, in_time=None, out_time=None,
                    break_time=Decimal("1.00"), date_str="2024-04-01"):
        in_clock = self._make_record(date_str, in_time, break_time) if in_time else None
        out_clock = self._make_record(date_str, out_time, break_time) if out_time else None
        self.mock_repo.get_clock.return_value = {
            "in_clock": in_clock,
            "out_clock": out_clock,
        }

    # -------------------------------------------------------- get_base_datetime

    def test_base_datetime_no_records(self):
        """打刻レコードなし → in/out が None で返ること"""
        self._set_clocks()
        result = ClockCalculate.get_base_datetime(None, date(2024, 4, 1))
        self.assertIsNone(result["in_datetime"])
        self.assertIsNone(result["out_datetime"])

    def test_base_datetime_only_in(self):
        """打刻 IN のみ → in/out が None で返ること"""
        self._set_clocks(in_time="09:00")
        result = ClockCalculate.get_base_datetime(None, date(2024, 4, 1))
        self.assertIsNone(result["in_datetime"])
        self.assertIsNone(result["out_datetime"])

    def test_base_datetime_normal(self):
        """通常の IN/OUT → 正しい datetime が返ること"""
        self._set_clocks(in_time="09:00", out_time="18:00")
        result = ClockCalculate.get_base_datetime(None, date(2024, 4, 1))
        self.assertEqual(result["in_datetime"].hour, 9)
        self.assertEqual(result["in_datetime"].minute, 0)
        self.assertEqual(result["out_datetime"].hour, 18)
        self.assertEqual(result["out_datetime"].minute, 0)

    def test_base_datetime_rounds_seconds_in_favor_of_worker(self):
        """分未満は IN を切り捨て、OUT を切り上げること"""
        self._set_clocks(in_time="09:00", out_time="18:00")
        clocks = self.mock_repo.get_clock.return_value
        clocks["in_clock"].time_stamp = clocks["in_clock"].time_stamp.replace(minute=7, second=30)
        clocks["out_clock"].time_stamp = clocks["out_clock"].time_stamp.replace(minute=2, second=1)

        result = ClockCalculate.get_base_datetime(None, date(2024, 4, 1))
        self.assertEqual(result["in_datetime"], datetime(2024, 4, 1, 9, 7))
        self.assertEqual(result["out_datetime"], datetime(2024, 4, 1, 18, 3))

    def test_base_datetime_midnight_crossing(self):
        """退勤が翌日にまたぐ場合、out_datetime が in_datetime より後になること"""
        self._set_clocks(in_time="22:00", out_time="02:00")
        result = ClockCalculate.get_base_datetime(None, date(2024, 4, 1))
        self.assertGreater(result["out_datetime"], result["in_datetime"])

    # ------------------------------------------------------- calculate_work_time

    def test_work_time_no_records(self):
        """打刻なし → 0.0"""
        base = {"in_datetime": None, "out_datetime": None, "break_time": timedelta(0)}
        self.assertEqual(ClockCalculate.calculate_work_time(base), 0.0)

    def test_work_time_standard_day(self):
        """09:00-18:00、休憩 1h → 8.0h（境界上なので丸めなし）"""
        base = {
            "in_datetime": datetime(2024, 4, 1, 9, 0),
            "out_datetime": datetime(2024, 4, 1, 18, 0),
            "break_time": timedelta(hours=1),
        }
        self.assertAlmostEqual(ClockCalculate.calculate_work_time(base), 8.0, places=2)

    def test_work_time_is_not_rounded(self):
        """09:07-17:58、休憩 1h → 15 分単位に丸めず 7 時間 51 分となること"""
        base = {
            "in_datetime": datetime(2024, 4, 1, 9, 7),
            "out_datetime": datetime(2024, 4, 1, 17, 58),
            "break_time": timedelta(hours=1),
        }
        self.assertAlmostEqual(ClockCalculate.calculate_work_time(base), 7 + 51 / 60, places=6)

    def test_work_time_counts_single_minute(self):
        """所定の終業から 1 分の差も労働時間に含まれること"""
        base = {
            "in_datetime": datetime(2024, 4, 1, 9, 0),
            "out_datetime": datetime(2024, 4, 1, 17, 46),
            "break_time": timedelta(hours=1),
        }
        self.assertAlmostEqual(ClockCalculate.calculate_work_time(base), 7.75 + 1 / 60, places=6)

    def test_work_time_exact_scheduled_hours(self):
        """09:00-17:45、休憩 1h → 所定 7.75h"""
        base = {
            "in_datetime": datetime(2024, 4, 1, 9, 0),
            "out_datetime": datetime(2024, 4, 1, 17, 45),
            "break_time": timedelta(hours=1),
        }
        self.assertAlmostEqual(ClockCalculate.calculate_work_time(base), 7.75, places=2)

    # ------------------------------------------------------ calculate_night_work

    def test_night_work_none(self):
        """22:00 前に退勤 → 深夜労働 0h"""
        start = datetime(2024, 4, 1, 9, 0)
        end = datetime(2024, 4, 1, 21, 0)
        self.assertEqual(ClockCalculate.calculate_night_work(start, end), 0.0)

    def test_night_work_partial(self):
        """22:00-23:00 の 1h 深夜労働"""
        start = datetime(2024, 4, 1, 9, 0)
        end = datetime(2024, 4, 1, 23, 0)
        self.assertAlmostEqual(
            ClockCalculate.calculate_night_work(start, end), 1.0, places=2
        )

    def test_night_work_full(self):
        """22:00-05:00 の 7h 全深夜労働"""
        start = datetime(2024, 4, 1, 22, 0)
        end = datetime(2024, 4, 2, 5, 0)
        self.assertAlmostEqual(
            ClockCalculate.calculate_night_work(start, end), 7.0, places=2
        )

    def test_night_work_is_not_rounded(self):
        """22:00-22:07 の深夜労働は 15 分単位に丸めず 7 分となること"""
        start = datetime(2024, 4, 1, 9, 0)
        end = datetime(2024, 4, 1, 22, 7)
        self.assertAlmostEqual(
            ClockCalculate.calculate_night_work(start, end), 7 / 60, places=6
        )

    def test_night_work_capped_at_night_end(self):
        """05:00 以降も勤務していても深夜時間は 7h を超えないこと"""
        start = datetime(2024, 4, 1, 22, 0)
        end = datetime(2024, 4, 2, 8, 0)
        self.assertAlmostEqual(
            ClockCalculate.calculate_night_work(start, end), 7.0, places=2
        )

    # ----------------------------------------------------------- daily_summary

    def test_daily_summary_no_records(self):
        """打刻なし → 全項目 0.0"""
        self._set_clocks()
        result = ClockCalculate.daily_summary(None, date(2024, 4, 1))
        self.assertEqual(result["work_duration"], 0.0)
        self.assertEqual(result["night_work"], 0.0)
        self.assertEqual(result["overtime_duration"], 0.0)
        self.assertEqual(result["break_time"], 0.0)

    def test_daily_summary_with_overtime(self):
        """7.75h 超の場合、残業時間が計算されること"""
        self._set_clocks(in_time="09:00", out_time="19:00")
        result = ClockCalculate.daily_summary(None, date(2024, 4, 1))
        self.assertGreater(result["work_duration"], 7.75)
        self.assertGreater(result["overtime_duration"], 0.0)

    def test_daily_summary_no_overtime(self):
        """7.75h 以下の場合、残業なし"""
        self._set_clocks(in_time="09:00", out_time="16:45")
        result = ClockCalculate.daily_summary(None, date(2024, 4, 1))
        self.assertEqual(result["overtime_duration"], 0.0)

    def test_daily_summary_punch_times_are_strings(self):
        """punch_in / punch_out が HH:MM 形式の文字列で返ること"""
        self._set_clocks(in_time="09:00", out_time="18:00")
        result = ClockCalculate.daily_summary(None, date(2024, 4, 1))
        self.assertIsInstance(result["punch_in"], str)
        self.assertIsInstance(result["punch_out"], str)
        self.assertRegex(result["punch_in"], r"^\d{2}:\d{2}$")

    # --------------------------------------------------------- monthly_summary

    def test_monthly_summary_single_working_day(self):
        """1 日分だけ打刻がある月の合計が日次勤務時間と一致すること"""
        day1_in = self._make_record("2024-04-01", "09:00")
        day1_out = self._make_record("2024-04-01", "18:00")

        def get_clock_side_effect(user, d):
            if d == date(2024, 4, 1):
                return {"in_clock": day1_in, "out_clock": day1_out}
            return {"in_clock": None, "out_clock": None}

        self.mock_repo.get_clock.side_effect = get_clock_side_effect

        result = ClockCalculate.monthly_summary(None, 2024, 4)
        self.assertAlmostEqual(result["total_work_time"], 8.0, places=2)

    def test_monthly_summary_no_records(self):
        """打刻ゼロの月 → 全合計 0.0"""
        self.mock_repo.get_clock.return_value = {"in_clock": None, "out_clock": None}
        result = ClockCalculate.monthly_summary(None, 2024, 4)
        self.assertEqual(result["total_work_time"], 0.0)
        self.assertEqual(result["total_overtime"], 0.0)

    def test_monthly_summary_includes_all_keys(self):
        """月次集計が必要なキーを全て含むこと"""
        self.mock_repo.get_clock.return_value = {"in_clock": None, "out_clock": None}
        result = ClockCalculate.monthly_summary(None, 2024, 4)
        for key in ("total_work_time", "total_night_work", "total_break_time", "total_overtime"):
            self.assertIn(key, result)


class TestMonthlyDetail(TestCase):
    """月次の日別明細 (monthly_detail)"""

    def setUp(self):
        self._original_repo = ClockCalculate.clock_repository
        self.mock_repo = MagicMock()
        ClockCalculate.clock_repository = self.mock_repo

    def tearDown(self):
        ClockCalculate.clock_repository = self._original_repo

    def _make_record(self, date_str, time_str, break_time=Decimal("1.00")):
        record = MagicMock()
        record.date_stamp = datetime.strptime(date_str, "%Y-%m-%d").date()
        record.time_stamp = datetime.strptime(time_str, "%H:%M").time()
        record.break_time = break_time
        return record

    def test_month_dates_covers_all_days(self):
        """月の日数分の日付が生成されること"""
        self.assertEqual(len(ClockCalculate.month_dates(2024, 4)), 30)
        self.assertEqual(len(ClockCalculate.month_dates(2024, 1)), 31)

    def test_month_dates_handles_leap_year(self):
        """うるう年の 2 月は 29 日になること"""
        self.assertEqual(len(ClockCalculate.month_dates(2024, 2)), 29)
        self.assertEqual(len(ClockCalculate.month_dates(2023, 2)), 28)

    def test_daily_records_count_matches_month_length(self):
        """日別明細が月の日数分だけ返ること"""
        self.mock_repo.get_clock.return_value = {"in_clock": None, "out_clock": None}
        detail = ClockCalculate.monthly_detail(None, 2024, 4)
        self.assertEqual(len(detail["daily_records"]), 30)
        self.assertEqual(detail["daily_records"][0]["date"], date(2024, 4, 1))
        self.assertEqual(detail["daily_records"][-1]["date"], date(2024, 4, 30))

    def test_daily_record_holds_summary(self):
        """各明細が日次集計を保持すること"""
        day_in = self._make_record("2024-04-01", "09:00")
        day_out = self._make_record("2024-04-01", "18:00")

        def get_clock_side_effect(user, d):
            if d == date(2024, 4, 1):
                return {"in_clock": day_in, "out_clock": day_out}
            return {"in_clock": None, "out_clock": None}

        self.mock_repo.get_clock.side_effect = get_clock_side_effect

        detail = ClockCalculate.monthly_detail(None, 2024, 4)
        first_day = detail["daily_records"][0]["summary"]
        self.assertEqual(first_day["punch_in"], "09:00")
        self.assertEqual(first_day["punch_out"], "18:00")
        self.assertAlmostEqual(first_day["work_duration"], 8.0, places=2)

    def test_totals_match_sum_of_daily_records(self):
        """合計が日別明細の合算と一致すること"""
        day_in = self._make_record("2024-04-01", "09:00")
        day_out = self._make_record("2024-04-01", "20:00")

        def get_clock_side_effect(user, d):
            if d in (date(2024, 4, 1), date(2024, 4, 2)):
                return {"in_clock": day_in, "out_clock": day_out}
            return {"in_clock": None, "out_clock": None}

        self.mock_repo.get_clock.side_effect = get_clock_side_effect

        detail = ClockCalculate.monthly_detail(None, 2024, 4)
        expected = sum(r["summary"]["work_duration"] for r in detail["daily_records"])
        self.assertAlmostEqual(detail["totals"]["total_work_time"], expected, places=2)
        self.assertGreater(detail["totals"]["total_overtime"], 0.0)

    def test_monthly_summary_returns_totals_of_detail(self):
        """monthly_summary が monthly_detail の合計と一致すること"""
        self.mock_repo.get_clock.return_value = {"in_clock": None, "out_clock": None}
        self.assertEqual(
            ClockCalculate.monthly_summary(None, 2024, 4),
            ClockCalculate.monthly_detail(None, 2024, 4)["totals"],
        )
