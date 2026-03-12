import unittest

from stock_analysis import (
    daily_limit_up_statistics,
    first_limit_up_within_days,
    normalize_records,
    single_stock_sentiment_extremes,
)


class StockAnalysisTests(unittest.TestCase):
    def setUp(self) -> None:
        self.rows = [
            {"trade_date": "2026-03-01", "code": "000001", "name": "A", "close": "10", "pre_close": "10"},
            {"trade_date": "2026-03-02", "code": "000001", "name": "A", "close": "11", "pre_close": "10"},
            {"trade_date": "2026-03-05", "code": "000001", "name": "A", "close": "12.1", "pre_close": "11"},
            {"trade_date": "2026-03-16", "code": "000001", "name": "A", "close": "13.31", "pre_close": "12.1"},
            {"trade_date": "2026-03-02", "code": "000002", "name": "B", "close": "22", "pre_close": "20"},
            {"trade_date": "2026-03-03", "code": "000002", "name": "B", "close": "21", "pre_close": "22"},
        ]
        self.records = normalize_records(self.rows)

    def test_first_limit_up_within_10_days(self) -> None:
        first_limit = first_limit_up_within_days(self.records, days=10)
        pairs = {(r["trade_date"], r["code"]) for r in first_limit}
        self.assertIn(("2026-03-02", "000001"), pairs)
        self.assertNotIn(("2026-03-05", "000001"), pairs)
        self.assertIn(("2026-03-16", "000001"), pairs)

    def test_daily_limit_up_statistics(self) -> None:
        stats = daily_limit_up_statistics(self.records, days_for_first=10)
        by_date = {r["trade_date"]: r for r in stats}
        self.assertEqual(by_date["2026-03-02"]["limit_up_count"], 2)
        self.assertEqual(by_date["2026-03-02"]["first_limit_up_count"], 2)
        self.assertEqual(by_date["2026-03-05"]["limit_up_count"], 1)
        self.assertEqual(by_date["2026-03-05"]["first_limit_up_count"], 0)

    def test_single_stock_sentiment_extremes(self) -> None:
        sentiment = single_stock_sentiment_extremes(self.records, code="000001", top_n=1)
        self.assertEqual(len(sentiment["strong"]), 1)
        self.assertEqual(len(sentiment["weak"]), 1)
        self.assertEqual(sentiment["strong"][0]["trade_date"], "2026-03-16")
        self.assertEqual(sentiment["weak"][0]["trade_date"], "2026-03-01")


if __name__ == "__main__":
    unittest.main()
