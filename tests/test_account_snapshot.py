
import json
import os
import tempfile
import unittest

from datetime import datetime, timedelta
from decimal import Decimal

from monitoring.account_snapshot import AccountSnapshotReader


class TestAccountSnapshotReader(unittest.TestCase):

    def setUp(self):

        self.temp_directory = tempfile.TemporaryDirectory()

        self.account_file = os.path.join(
            self.temp_directory.name,
            "account_state.json"
        )

        self.valid_state = {
            "US": {
                "balance": "98.50",
                "daily_loss": "0.50",
                "open_position": {
                    "market": "US",
                    "entry_price": "120",
                    "quantity": "0.008",
                    "cost": "0.96",
                    "currency": "USD"
                }
            },
            "B3": {
                "balance": "99.00",
                "daily_loss": "0",
                "open_position": None
            }
        }

        self.write_state(self.valid_state)

        self.reader = AccountSnapshotReader(
            account_state_file=self.account_file
        )

    def tearDown(self):

        self.temp_directory.cleanup()

    def write_state(self, state):

        with open(self.account_file, "w") as account_file:

            json.dump(state, account_file)

    def test_valid_snapshot_is_read_correctly(self):

        result = self.reader.load_snapshot()

        self.assertEqual(result["status"], "CURRENT")

        self.assertEqual(
            result["markets"]["US"]["balance"],
            Decimal("98.50")
        )

        self.assertEqual(
            result["markets"]["B3"]["balance"],
            Decimal("99.00")
        )

    def test_market_currencies_remain_separate(self):

        result = self.reader.load_snapshot()

        self.assertEqual(
            result["markets"]["US"]["currency"],
            "USD"
        )

        self.assertEqual(
            result["markets"]["B3"]["currency"],
            "BRL"
        )

    def test_open_position_is_read_correctly(self):

        result = self.reader.load_snapshot()

        position = result["markets"]["US"]["open_position"]

        self.assertIsNotNone(position)

        self.assertEqual(
            position["entry_price"],
            Decimal("120")
        )

        self.assertEqual(
            position["quantity"],
            Decimal("0.008")
        )

        self.assertIsNone(
            result["markets"]["B3"]["open_position"]
        )

    def test_old_snapshot_is_marked_stale(self):

        modified_timestamp = os.path.getmtime(
            self.account_file
        )

        old_time = datetime.fromtimestamp(
            modified_timestamp
        ) + timedelta(hours=25)

        result = self.reader.load_snapshot(now=old_time)

        self.assertEqual(result["status"], "STALE")

        self.assertEqual(
            result["message"],
            "Last saved account snapshot"
        )

    def test_missing_file_is_unavailable(self):

        missing_file = os.path.join(
            self.temp_directory.name,
            "missing.json"
        )

        reader = AccountSnapshotReader(missing_file)

        result = reader.load_snapshot()

        self.assertEqual(result["status"], "UNAVAILABLE")

    def test_corrupted_json_is_unavailable(self):

        with open(self.account_file, "w") as account_file:

            account_file.write("{invalid json")

        result = self.reader.load_snapshot()

        self.assertEqual(result["status"], "UNAVAILABLE")

    def test_invalid_balance_is_rejected(self):

        invalid_state = {
            "US": {
                "balance": "-10",
                "open_position": None
            },
            "B3": {
                "balance": "99",
                "open_position": None
            }
        }

        self.write_state(invalid_state)

        result = self.reader.load_snapshot()

        self.assertEqual(result["status"], "UNAVAILABLE")

    def test_reading_does_not_modify_account_file(self):

        with open(self.account_file, "rb") as account_file:

            original_contents = account_file.read()

        original_timestamp = os.stat(
            self.account_file
        ).st_mtime_ns

        result = self.reader.load_snapshot()

        with open(self.account_file, "rb") as account_file:

            current_contents = account_file.read()

        current_timestamp = os.stat(
            self.account_file
        ).st_mtime_ns

        self.assertEqual(result["status"], "CURRENT")

        self.assertEqual(
            current_contents,
            original_contents
        )

        self.assertEqual(
            current_timestamp,
            original_timestamp
        )


    def test_daily_loss_is_returned_as_decimal(self):

        result = self.reader.load_snapshot()

        self.assertEqual(
            result["markets"]["US"]["daily_loss"],
            Decimal("0.50")
        )

        self.assertEqual(
            result["markets"]["B3"]["daily_loss"],
            Decimal("0")
        )

    def test_missing_daily_loss_date_is_unavailable(self):

        result = self.reader.load_snapshot()

        self.assertIsNone(
            result["markets"]["US"]["daily_loss_date"]
        )

    def test_invalid_daily_loss_is_rejected(self):

        invalid_state = self.valid_state.copy()

        invalid_state["US"] = self.valid_state["US"].copy()

        invalid_state["US"]["daily_loss"] = "-5"

        self.write_state(invalid_state)

        result = self.reader.load_snapshot()

        self.assertEqual(result["status"], "UNAVAILABLE")

    def test_invalid_daily_loss_date_is_rejected(self):

        invalid_state = self.valid_state.copy()

        invalid_state["US"] = self.valid_state["US"].copy()

        invalid_state["US"]["daily_loss_date"] = "2026-13-45"

        self.write_state(invalid_state)

        result = self.reader.load_snapshot()

        self.assertEqual(result["status"], "UNAVAILABLE")

if __name__ == "__main__":

    unittest.main()
