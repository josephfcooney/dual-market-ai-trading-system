
import os
import unittest
from datetime import datetime, timezone

from markets.market_time import (
    get_market_date,
    get_market_timezone
)


class TestMarketTime(unittest.TestCase):

    def test_us_winter_timezone_conversion(self):
        timestamp = datetime(
            2026, 1, 15, 4, 30,
            tzinfo=timezone.utc
        )

        result = get_market_date("US", timestamp)

        self.assertEqual(result, "2026-01-14")

    def test_us_summer_daylight_saving_conversion(self):
        timestamp = datetime(
            2026, 7, 15, 4, 30,
            tzinfo=timezone.utc
        )

        result = get_market_date("US", timestamp)

        self.assertEqual(result, "2026-07-15")

    def test_b3_timezone_conversion(self):
        timestamp = datetime(
            2026, 12, 4, 2, 0,
            tzinfo=timezone.utc
        )

        result = get_market_date("B3", timestamp)

        self.assertEqual(result, "2026-12-03")

    def test_us_timezone_is_correct(self):
        result = get_market_timezone("US")

        self.assertEqual(result.zone, "America/New_York")

    def test_b3_timezone_is_correct(self):
        result = get_market_timezone("B3")

        self.assertEqual(result.zone, "America/Sao_Paulo")

    def test_invalid_market_is_rejected(self):
        with self.assertRaises(ValueError):
            get_market_timezone("INVALID")

    def test_non_string_market_is_rejected(self):
        with self.assertRaises(ValueError):
            get_market_timezone(123)

    def test_naive_timestamp_is_rejected(self):
        timestamp = datetime(2026, 12, 4, 12, 0)

        with self.assertRaises(ValueError):
            get_market_date("US", timestamp)

    def test_non_datetime_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            get_market_date("US", "2026-12-04")

    def test_timezone_environment_variable_is_unchanged(self):
        original_timezone = os.environ.get("TZ")

        os.environ["TZ"] = "TEST_TIMEZONE"

        try:
            timestamp = datetime(
                2026, 12, 4, 14, 0,
                tzinfo=timezone.utc
            )

            get_market_date("US", timestamp)

            self.assertEqual(
                os.environ.get("TZ"),
                "TEST_TIMEZONE"
            )

        finally:
            if original_timezone is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = original_timezone


if __name__ == "__main__":
    unittest.main()

