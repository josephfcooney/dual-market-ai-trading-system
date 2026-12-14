
import unittest

from datetime import datetime, timezone
from decimal import Decimal

from backtesting.candle_normalizer import (
    HistoricalCandleNormalizer
)


class TestHistoricalCandleNormalizer(unittest.TestCase):

    def setUp(self):

        self.normalizer = HistoricalCandleNormalizer()

    def test_normalize_us_candle(self):

        bar = {
            "timestamp": datetime(
                2026, 12, 1, 15, 0,
                tzinfo=timezone.utc
            ),
            "open": Decimal("100"),
            "high": Decimal("102"),
            "low": Decimal("99"),
            "close": Decimal("101"),
            "volume": Decimal("5000")
        }

        result = self.normalizer.normalize_bar(
            "US",
            bar
        )

        self.assertEqual(result["market"], "US")
        self.assertEqual(result["close"], Decimal("101"))
        self.assertEqual(result["volume"], Decimal("5000"))

    def test_normalize_b3_candle(self):

        bar = {
            "timestamp_ms": 1796151600000,
            "open": Decimal("42.18"),
            "high": Decimal("42.23"),
            "low": Decimal("42.13"),
            "close": Decimal("42.23"),
            "volume": Decimal("174000")
        }

        result = self.normalizer.normalize_bar(
            "B3",
            bar
        )

        self.assertEqual(result["market"], "B3")
        self.assertEqual(result["close"], Decimal("42.23"))
        self.assertEqual(result["volume"], Decimal("174000"))

    def test_us_timestamp_is_converted_to_utc(self):

        bar = {
            "timestamp": datetime.fromisoformat(
                "2026-12-01T10:00:00-05:00"
            ),
            "open": "100",
            "high": "101",
            "low": "99",
            "close": "100",
            "volume": "1000"
        }

        result = self.normalizer.normalize_bar(
            "US",
            bar
        )

        self.assertEqual(
            result["timestamp"].hour,
            15
        )

        self.assertEqual(
            result["timestamp"].utcoffset().total_seconds(),
            0
        )

    def test_naive_us_timestamp_is_rejected(self):

        bar = {
            "timestamp": datetime(2026, 12, 1, 15, 0),
            "open": "100",
            "high": "101",
            "low": "99",
            "close": "100",
            "volume": "1000"
        }

        with self.assertRaises(ValueError):

            self.normalizer.normalize_bar("US", bar)

    def test_invalid_b3_timestamp_is_rejected(self):

        bar = {
            "timestamp_ms": "invalid",
            "open": "100",
            "high": "101",
            "low": "99",
            "close": "100",
            "volume": "1000"
        }

        with self.assertRaises(ValueError):

            self.normalizer.normalize_bar("B3", bar)

    def test_invalid_market_is_rejected(self):

        with self.assertRaises(ValueError):

            self.normalizer.normalize_bar(
                "UNKNOWN",
                {}
            )

    def test_inconsistent_prices_are_rejected(self):

        bar = {
            "timestamp": datetime(
                2026, 12, 1, 15, 0,
                tzinfo=timezone.utc
            ),
            "open": "100",
            "high": "99",
            "low": "98",
            "close": "100",
            "volume": "1000"
        }

        with self.assertRaises(ValueError):

            self.normalizer.normalize_bar("US", bar)

    def test_duplicate_timestamps_are_rejected(self):

        timestamp = datetime(
            2026, 12, 1, 15, 0,
            tzinfo=timezone.utc
        )

        bars = []

        for close in ("100", "101"):

            bars.append({
                "timestamp": timestamp,
                "open": close,
                "high": close,
                "low": close,
                "close": close,
                "volume": "1000"
            })

        with self.assertRaises(ValueError):

            self.normalizer.normalize_bars("US", bars)

    def test_unordered_timestamps_are_rejected(self):

        bars = []

        for minute in (1, 0):

            bars.append({
                "timestamp": datetime(
                    2026, 12, 1, 15, minute,
                    tzinfo=timezone.utc
                ),
                "open": "100",
                "high": "101",
                "low": "99",
                "close": "100",
                "volume": "1000"
            })

        with self.assertRaises(ValueError):

            self.normalizer.normalize_bars("US", bars)


    def test_market_mismatch_is_rejected(self):

        bar = {
            "market": "B3",
            "timestamp": datetime(
                2026, 12, 1, 15, 0,
                tzinfo=timezone.utc
            ),
            "open": "100",
            "high": "101",
            "low": "99",
            "close": "100",
            "volume": "1000"
        }

        with self.assertRaisesRegex(
            ValueError,
            "Candle market does not match"
        ):

            self.normalizer.normalize_bar("US", bar)


    def test_out_of_range_b3_timestamp_is_rejected(self):

        bar = {
            "timestamp_ms": 10 ** 30,
            "open": "100",
            "high": "101",
            "low": "99",
            "close": "100",
            "volume": "1000"
        }

        with self.assertRaisesRegex(
            ValueError,
            "B3 candle timestamp is outside the supported range"
        ):

            self.normalizer.normalize_bar("B3", bar)

if __name__ == "__main__":
    unittest.main()

