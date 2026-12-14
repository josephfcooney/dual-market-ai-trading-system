
import unittest

from datetime import datetime, timezone

from data.quote_freshness import QuoteFreshnessTracker


class TestQuoteFreshnessTracker(unittest.TestCase):

    def setUp(self):
        self.tracker = QuoteFreshnessTracker()

    def test_accepts_new_us_timestamp(self):

        result = self.tracker.is_new_quote(
            "US",
            "2026-12-01T14:00:00Z"
        )

        self.assertTrue(result)

    def test_accepts_new_b3_timestamp(self):

        result = self.tracker.is_new_quote(
            "B3",
            1796133600
        )

        self.assertTrue(result)

    def test_rejects_duplicate_timestamp(self):

        timestamp = "2026-12-01T14:00:00Z"

        self.assertTrue(
            self.tracker.is_new_quote("US", timestamp)
        )

        self.assertFalse(
            self.tracker.is_new_quote("US", timestamp)
        )

    def test_rejects_older_timestamp(self):

        self.tracker.is_new_quote(
            "US",
            "2026-12-01T14:01:00Z"
        )

        result = self.tracker.is_new_quote(
            "US",
            "2026-12-01T14:00:00Z"
        )

        self.assertFalse(result)

    def test_markets_track_timestamps_independently(self):

        self.assertTrue(
            self.tracker.is_new_quote(
                "US",
                "2026-12-01T14:00:00Z"
            )
        )

        self.assertTrue(
            self.tracker.is_new_quote(
                "B3",
                "2026-12-01T14:00:00Z"
            )
        )

    def test_rejects_timestamp_without_timezone(self):

        with self.assertRaises(ValueError):
            self.tracker.parse_timestamp(
                "2026-12-01T14:00:00"
            )

    def test_identifies_fresh_quote(self):

        now = datetime(
            2026, 12, 1, 14, 10,
            tzinfo=timezone.utc
        )

        result = self.tracker.is_fresh(
            "2026-12-01T14:05:00Z",
            600,
            now
        )

        self.assertTrue(result)

    def test_identifies_stale_quote(self):

        now = datetime(
            2026, 12, 1, 14, 10,
            tzinfo=timezone.utc
        )

        result = self.tracker.is_fresh(
            "2026-12-01T14:00:00Z",
            300,
            now
        )

        self.assertFalse(result)

    def test_rejects_future_timestamp_as_fresh(self):

        now = datetime(
            2026, 12, 1, 14, 10,
            tzinfo=timezone.utc
        )

        result = self.tracker.is_fresh(
            "2026-12-01T14:11:00Z",
            600,
            now
        )

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()

