import unittest
from datetime import datetime, timedelta, timezone

from data.candle_tracker import CandleTracker


class TestCandleTracker(unittest.TestCase):

    def setUp(self):

        self.tracker = CandleTracker()

        self.timestamp = datetime(
            2026, 12, 4, 12, 0,
            tzinfo=timezone.utc
        )

    def test_first_candle_is_new(self):

        self.assertTrue(
            self.tracker.is_new_candle(self.timestamp)
        )

    def test_newer_candle_is_recognised(self):

        self.tracker.mark_processed(self.timestamp)

        newer_timestamp = (
            self.timestamp + timedelta(minutes=1)
        )

        self.assertTrue(
            self.tracker.is_new_candle(newer_timestamp)
        )

    def test_repeated_candle_is_not_new(self):

        self.tracker.mark_processed(self.timestamp)

        self.assertFalse(
            self.tracker.is_new_candle(self.timestamp)
        )

    def test_older_candle_is_rejected(self):

        self.tracker.mark_processed(self.timestamp)

        older_timestamp = (
            self.timestamp - timedelta(minutes=1)
        )

        with self.assertRaisesRegex(
            ValueError,
            "older than last processed candle"
        ):

            self.tracker.is_new_candle(older_timestamp)

    def test_none_timestamp_is_rejected(self):

        with self.assertRaisesRegex(
            ValueError,
            "cannot be None"
        ):

            self.tracker.is_new_candle(None)

    def test_timezone_naive_timestamp_is_rejected(self):

        naive_timestamp = datetime(
            2026, 12, 4, 12, 0
        )

        with self.assertRaisesRegex(
            ValueError,
            "must include timezone information"
        ):

            self.tracker.is_new_candle(naive_timestamp)

    def test_mark_processed_remembers_timestamp(self):

        self.tracker.mark_processed(self.timestamp)

        self.assertEqual(
            self.tracker.last_processed_timestamp,
            self.timestamp
        )

    def test_duplicate_cannot_be_marked_processed(self):

        self.tracker.mark_processed(self.timestamp)

        with self.assertRaisesRegex(
            ValueError,
            "already been processed"
        ):

            self.tracker.mark_processed(self.timestamp)


if __name__ == "__main__":
    unittest.main()
