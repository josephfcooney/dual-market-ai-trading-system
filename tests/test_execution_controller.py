
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import paper_trading.simulator as simulator_module
from config import settings
from paper_trading.simulator import PaperTradingSimulator
from paper_trading.execution_controller import PaperExecutionController


class PaperExecutionControllerTests(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()

        self.fixed_now = datetime(
            2026, 12, 3, 15, 0, 0,
            tzinfo=timezone.utc
        )

        paper_execution_patcher = patch.object(
            settings,
            "PAPER_EXECUTION_ENABLED",
            True
        )

        paper_execution_patcher.start()
        self.addCleanup(paper_execution_patcher.stop)

        self.original_log_directory = simulator_module.LOG_DIRECTORY
        self.original_account_file = simulator_module.ACCOUNT_STATE_FILE
        self.original_trade_file = simulator_module.TRADE_HISTORY_FILE

        simulator_module.LOG_DIRECTORY = self.temp_dir.name
        simulator_module.ACCOUNT_STATE_FILE = os.path.join(
            self.temp_dir.name,
            "account_state.json"
        )
        simulator_module.TRADE_HISTORY_FILE = os.path.join(
            self.temp_dir.name,
            "trade_history.json"
        )

        self.us_simulator = PaperTradingSimulator("US")
        self.b3_simulator = PaperTradingSimulator("B3")

        self.controller = PaperExecutionController(
            {
                "US": self.us_simulator,
                "B3": self.b3_simulator
            },
            clock=lambda: self.fixed_now
        )

    def tearDown(self):

        simulator_module.LOG_DIRECTORY = self.original_log_directory
        simulator_module.ACCOUNT_STATE_FILE = self.original_account_file
        simulator_module.TRADE_HISTORY_FILE = self.original_trade_file

        self.temp_dir.cleanup()

    def decision(self, market="US", signal="BUY"):

        return {
            "market": market,
            "signal": signal
        }

    def make_quote(self, price="100", timestamp=None, **overrides):

        if timestamp is None:
            timestamp = (
                self.fixed_now - timedelta(seconds=5)
            ).isoformat()

        quote = {
            "market": "US",
            "symbol": settings.US_SYMBOL,
            "price": price,
            "timestamp": timestamp,
            "source": "Alpaca IEX",
            "feed": "IEX"
        }

        quote.update(overrides)

        return quote

    def process(self, signal, price="100", market="US"):

        quote = self.make_quote(price=price)

        return self.controller.process_decision(
            market,
            self.decision(market, signal),
            quote
        )

    def test_constructor_rejects_non_dictionary(self):

        with self.assertRaises(ValueError):
            PaperExecutionController([])

    def test_buy_opens_paper_position(self):

        result = self.process("BUY")

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "OPENED")
        self.assertIsNotNone(self.us_simulator.open_position)
        self.assertEqual(
            str(self.us_simulator.open_position["entry_price"]),
            "100"
        )

    def test_wait_does_not_open_position(self):

        result = self.process("WAIT")

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "WAIT")
        self.assertIsNone(self.us_simulator.open_position)

    def test_sell_without_position_does_not_open_short(self):

        result = self.process("SELL")

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "WAIT")
        self.assertIsNone(self.us_simulator.open_position)

    def test_sell_closes_existing_position(self):

        self.us_simulator.execute_trade("BUY", "100")

        result = self.process("SELL", "101")

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "SIGNAL_EXIT")
        self.assertIsNone(self.us_simulator.open_position)
        self.assertEqual(
            self.us_simulator.trade_history[-1]["exit_reason"],
            "MANUAL"
        )

    def test_existing_position_is_held_on_buy_signal(self):

        self.us_simulator.execute_trade("BUY", "100")

        result = self.process("BUY", "100.50")

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "HOLD")
        self.assertIsNotNone(self.us_simulator.open_position)
        self.assertEqual(len(self.us_simulator.trade_history), 0)

    def test_stop_loss_closes_position(self):

        self.us_simulator.execute_trade("BUY", "100")

        result = self.process("WAIT", "98.50")

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "CLOSED")
        self.assertIsNone(self.us_simulator.open_position)
        self.assertEqual(
            self.us_simulator.trade_history[-1]["exit_reason"],
            "STOP_LOSS"
        )

    def test_take_profit_closes_position(self):

        self.us_simulator.execute_trade("BUY", "100")

        result = self.process("WAIT", "103")

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "CLOSED")
        self.assertIsNone(self.us_simulator.open_position)
        self.assertEqual(
            self.us_simulator.trade_history[-1]["exit_reason"],
            "TAKE_PROFIT"
        )

    def test_invalid_prices_are_rejected_without_opening_position(self):

        invalid_prices = [
            "0",
            "-1",
            "not-a-price",
            "NaN",
            "Infinity",
            True
        ]

        for price in invalid_prices:

            with self.subTest(price=price):

                result = self.process("BUY", price)

                self.assertFalse(result["success"])
                self.assertEqual(result["action"], "REJECTED")
                self.assertIsNone(self.us_simulator.open_position)

    def test_invalid_decision_type_is_rejected(self):

        result = self.controller.process_decision(
            "US",
            "BUY",
            self.make_quote()
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")

    def test_market_mismatch_is_rejected(self):

        result = self.controller.process_decision(
            "US",
            self.decision("B3", "BUY"),
            self.make_quote()
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")

    def test_unknown_market_is_rejected(self):

        result = self.controller.process_decision(
            "UNKNOWN",
            self.decision("UNKNOWN", "BUY"),
            self.make_quote()
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")

    def test_invalid_signal_is_rejected(self):

        result = self.process("INVALID")

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")

    def test_disabled_market_is_rejected(self):

        with patch.object(settings, "US_MARKET_ENABLED", False):
            result = self.process("BUY")

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")
        self.assertIsNone(self.us_simulator.open_position)

    def test_non_paper_mode_is_rejected(self):

        with patch.object(settings, "US_TRADING_MODE", "LIVE"):
            result = self.process("BUY")

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")
        self.assertIsNone(self.us_simulator.open_position)

    def test_live_trading_enabled_is_rejected(self):

        with patch.object(settings, "LIVE_TRADING_ENABLED", True):
            result = self.process("BUY")

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")
        self.assertIsNone(self.us_simulator.open_position)

    def test_paper_execution_disabled_is_rejected(self):

        with patch.object(settings, "PAPER_EXECUTION_ENABLED", False):
            result = self.process("BUY")

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")
        self.assertEqual(
            result["message"],
            "Paper execution is disabled"
        )
        self.assertIsNone(self.us_simulator.open_position)

    def test_stop_loss_closes_position_when_new_entries_disabled(self):

        self.us_simulator.execute_trade("BUY", "100")

        with patch.object(settings, "PAPER_EXECUTION_ENABLED", False):
            result = self.process("WAIT", "98.50")

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "CLOSED")
        self.assertIsNone(self.us_simulator.open_position)
        self.assertEqual(
            self.us_simulator.trade_history[-1]["exit_reason"],
            "STOP_LOSS"
        )

    def test_missing_simulator_is_rejected(self):

        controller = PaperExecutionController(
            {},
            clock=lambda: self.fixed_now
        )

        result = controller.process_decision(
            "US",
            self.decision("US", "BUY"),
            self.make_quote()
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")

    def test_emergency_stop_blocks_new_buy(self):

        with patch.object(settings, "EMERGENCY_STOP", True):
            result = self.process("BUY", "100")

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")
        self.assertEqual(
            result["message"],
            "GLOBAL EMERGENCY STOP ACTIVE"
        )
        self.assertIsNone(self.us_simulator.open_position)

    def test_emergency_stop_allows_existing_position_to_close(self):

        self.us_simulator.execute_trade("BUY", "100")

        with patch.object(settings, "EMERGENCY_STOP", True):
            result = self.process("SELL", "101")

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "SIGNAL_EXIT")
        self.assertIsNone(self.us_simulator.open_position)

    def test_emergency_stop_allows_stop_loss_management(self):

        self.us_simulator.execute_trade("BUY", "100")

        with patch.object(settings, "EMERGENCY_STOP", True):
            result = self.process("WAIT", "98.50")

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "CLOSED")
        self.assertIsNone(self.us_simulator.open_position)
        self.assertEqual(
            self.us_simulator.trade_history[-1]["exit_reason"],
            "STOP_LOSS"
        )

    def test_mismatched_simulator_is_rejected(self):

        controller = PaperExecutionController(
            {
                "US": self.b3_simulator
            },
            clock=lambda: self.fixed_now
        )

        result = controller.process_decision(
            "US",
            self.decision("US", "BUY"),
            self.make_quote()
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")

    def test_b3_execution_is_rejected(self):

        result = self.process("BUY", "50", "B3")

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")
        self.assertIn("B3 execution is disabled", result["message"])
        self.assertIsNone(self.b3_simulator.open_position)
        self.assertIsNone(self.us_simulator.open_position)

    def test_stale_us_quote_is_rejected(self):

        timestamp = (
            self.fixed_now - timedelta(seconds=16)
        ).isoformat()

        result = self.controller.process_decision(
            "US",
            self.decision(),
            self.make_quote(timestamp=timestamp)
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")
        self.assertEqual(
            result["message"],
            "US quote is stale or future-dated"
        )
        self.assertIsNone(self.us_simulator.open_position)

    def test_future_dated_us_quote_is_rejected(self):

        timestamp = (
            self.fixed_now + timedelta(seconds=1)
        ).isoformat()

        result = self.controller.process_decision(
            "US",
            self.decision(),
            self.make_quote(timestamp=timestamp)
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")
        self.assertIsNone(self.us_simulator.open_position)

    def test_quote_exactly_at_freshness_limit_is_accepted(self):

        timestamp = (
            self.fixed_now
            - timedelta(
                seconds=settings.US_MAX_QUOTE_AGE_SECONDS
            )
        ).isoformat()

        result = self.controller.process_decision(
            "US",
            self.decision(),
            self.make_quote(timestamp=timestamp)
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "OPENED")

    def test_duplicate_quote_is_rejected(self):

        quote = self.make_quote()

        first_result = self.controller.process_decision(
            "US",
            self.decision(signal="WAIT"),
            quote
        )

        second_result = self.controller.process_decision(
            "US",
            self.decision(signal="BUY"),
            quote
        )

        self.assertTrue(first_result["success"])
        self.assertFalse(second_result["success"])
        self.assertEqual(second_result["action"], "REJECTED")
        self.assertEqual(
            second_result["message"],
            "Duplicate or older US quote"
        )
        self.assertIsNone(self.us_simulator.open_position)

    def test_unapproved_quote_source_is_rejected(self):

        quote = self.make_quote(source="Unknown Provider")

        result = self.controller.process_decision(
            "US",
            self.decision(),
            quote
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")
        self.assertIsNone(self.us_simulator.open_position)

    def test_unapproved_quote_feed_is_rejected(self):

        quote = self.make_quote(feed="SIP")

        result = self.controller.process_decision(
            "US",
            self.decision(),
            quote
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")
        self.assertIsNone(self.us_simulator.open_position)

    def test_unexpected_symbol_is_rejected(self):

        quote = self.make_quote(symbol="MSFT")

        result = self.controller.process_decision(
            "US",
            self.decision(),
            quote
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")
        self.assertIsNone(self.us_simulator.open_position)

    def test_bare_price_is_rejected(self):

        result = self.controller.process_decision(
            "US",
            self.decision(),
            "100"
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["action"], "REJECTED")
        self.assertIsNone(self.us_simulator.open_position)

    def test_invalid_or_missing_quote_timestamp_is_rejected(self):

        invalid_timestamps = [
            None,
            "",
            "not-a-valid-timestamp"
        ]

        for timestamp in invalid_timestamps:

            with self.subTest(timestamp=timestamp):

                quote = self.make_quote()

                # Explicitly override the helper's default timestamp.
                quote["timestamp"] = timestamp

                result = self.controller.process_decision(
                    "US",
                    self.decision(),
                    quote
                )

                self.assertFalse(result["success"])
                self.assertEqual(result["action"], "REJECTED")

                self.assertEqual(
                    result["message"],
                    "Invalid or unverifiable quote timestamp"
                )

                self.assertIsNone(
                    self.us_simulator.open_position
                )

if __name__ == "__main__":
    unittest.main()

