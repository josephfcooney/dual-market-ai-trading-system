import json
import os
import tempfile
import unittest
from unittest.mock import patch

from decimal import Decimal

import paper_trading.simulator as simulator_module
from paper_trading.simulator import PaperTradingSimulator


class AccountPersistenceTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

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

    def tearDown(self):
        simulator_module.LOG_DIRECTORY = self.original_log_directory
        simulator_module.ACCOUNT_STATE_FILE = self.original_account_file
        simulator_module.TRADE_HISTORY_FILE = self.original_trade_file

        self.temp_dir.cleanup()

    def write_account_file(self, content):
        with open(simulator_module.ACCOUNT_STATE_FILE, "w") as file:
            file.write(content)

    def write_trade_history_file(self, trades, market="US"):

        history = {
            "US": [],
            "B3": []
        }

        history[market] = trades

        with open(
            simulator_module.TRADE_HISTORY_FILE,
            "w"
        ) as file:
            json.dump(history, file)

    def test_corrupted_json_is_rejected(self):
        self.write_account_file("{invalid json")

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")

        with open(simulator_module.ACCOUNT_STATE_FILE, "r") as file:
            self.assertEqual(file.read(), "{invalid json")

    def test_missing_market_is_rejected(self):
        self.write_account_file(json.dumps({
            "US": {
                "balance": "100",
                "daily_loss": "0",
                "open_position": None
            }
        }))

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")

    def test_invalid_balance_is_rejected(self):
        self.write_account_file(json.dumps({
            "US": {
                "balance": "not-a-number",
                "daily_loss": "0",
                "open_position": None
            },
            "B3": None
        }))

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")

    def test_negative_balance_is_rejected(self):
        self.write_account_file(json.dumps({
            "US": {
                "balance": "-100",
                "daily_loss": "0",
                "open_position": None
            },
            "B3": None
        }))

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")

    def test_negative_daily_loss_is_rejected(self):
        self.write_account_file(json.dumps({
            "US": {
                "balance": "100",
                "daily_loss": "-5",
                "open_position": None
            },
            "B3": None
        }))

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")

    def test_invalid_daily_loss_is_rejected(self):
        self.write_account_file(json.dumps({
            "US": {
                "balance": "100",
                "daily_loss": "invalid",
                "open_position": None
            },
            "B3": None
        }))

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")

    def test_incomplete_account_record_is_rejected(self):
        self.write_account_file(json.dumps({
            "US": {
                "balance": "100",
                "daily_loss": "0"
            },
            "B3": None
        }))

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")

    def test_invalid_position_structure_is_rejected(self):
        self.write_account_file(json.dumps({
            "US": {
                "balance": "100",
                "daily_loss": "0",
                "open_position": "invalid"
            },
            "B3": None
        }))

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")
    def write_position_record(self, position):
        self.write_account_file(json.dumps({
            "US": {
                "balance": "99",
                "daily_loss": "0",
                "open_position": position
            },
            "B3": None
        }))

    def test_wrong_position_market_is_rejected(self):
        self.write_position_record({
            "market": "B3",
            "entry_price": "10",
            "quantity": "1",
            "cost": "10",
            "currency": "USD"
        })

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")

    def test_wrong_position_currency_is_rejected(self):
        self.write_position_record({
            "market": "US",
            "entry_price": "10",
            "quantity": "1",
            "cost": "10",
            "currency": "BRL"
        })

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")

    def test_invalid_entry_price_is_rejected(self):
        self.write_position_record({
            "market": "US",
            "entry_price": "0",
            "quantity": "1",
            "cost": "10",
            "currency": "USD"
        })

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")

    def test_negative_quantity_is_rejected(self):
        self.write_position_record({
            "market": "US",
            "entry_price": "10",
            "quantity": "-1",
            "cost": "10",
            "currency": "USD"
        })

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")

    def test_invalid_position_cost_is_rejected(self):
        self.write_position_record({
            "market": "US",
            "entry_price": "10",
            "quantity": "1",
            "cost": "0",
            "currency": "USD"
        })

        with self.assertRaises(RuntimeError):
            PaperTradingSimulator("US")
    def test_buy_save_failure_restores_account(self):

        bot = PaperTradingSimulator("US")

        original_balance = bot.balance

        with patch.object(
            bot,
            "save_account_state",
            side_effect=OSError("Simulated save failure")
        ):

            result = bot.execute_trade("BUY", Decimal("100"))

        self.assertFalse(result["success"])
        self.assertEqual(bot.balance, original_balance)
        self.assertIsNone(bot.open_position)

    def test_sell_save_failure_restores_account(self):

        bot = PaperTradingSimulator("US")

        buy_result = bot.execute_trade("BUY", Decimal("100"))

        self.assertTrue(buy_result["success"])

        original_balance = bot.balance
        original_position = bot.open_position.copy()
        original_trade_count = len(bot.trade_history)

        with patch.object(
            bot,
            "save_account_state",
            side_effect=OSError("Simulated save failure")
        ):

            result = bot.execute_trade("SELL", Decimal("110"))

        self.assertFalse(result["success"])
        self.assertEqual(bot.balance, original_balance)
        self.assertEqual(bot.open_position, original_position)
        self.assertEqual(len(bot.trade_history), original_trade_count)


    def test_losing_sell_save_failure_restores_daily_loss(self):

        bot = PaperTradingSimulator("US")

        buy_result = bot.execute_trade("BUY", Decimal("100"))

        self.assertTrue(buy_result["success"])

        # Keep the existing daily loss assigned to today's market date.
        bot.daily_loss = Decimal("0.50")
        bot.daily_loss_date = bot.get_market_date()

        original_balance = bot.balance
        original_position = bot.open_position.copy()
        original_daily_loss = bot.daily_loss
        original_trade_count = len(bot.trade_history)

        with patch.object(
            bot,
            "save_account_state",
            side_effect=OSError("Simulated save failure")
        ):

            result = bot.execute_trade("SELL", Decimal("90"))

        self.assertFalse(result["success"])
        self.assertEqual(bot.balance, original_balance)
        self.assertEqual(bot.open_position, original_position)
        self.assertEqual(bot.daily_loss, original_daily_loss)
        self.assertEqual(len(bot.trade_history), original_trade_count)

    def test_double_save_failure_raises_critical_error(self):

        bot = PaperTradingSimulator("US")

        buy_result = bot.execute_trade("BUY", Decimal("100"))

        self.assertTrue(buy_result["success"])

        original_balance = bot.balance
        original_position = bot.open_position.copy()
        original_trade_count = len(bot.trade_history)

        with patch.object(
            bot,
            "save_account_state",
            side_effect=OSError("Account save failure")
        ), patch.object(
            bot,
            "save_trade_history",
            side_effect=[
                None,
                OSError("Trade history rollback failure")
            ]
        ):

            with self.assertRaisesRegex(
                RuntimeError,
                "CRITICAL"
            ):

                bot.execute_trade("SELL", Decimal("110"))

        self.assertEqual(bot.balance, original_balance)
        self.assertEqual(bot.open_position, original_position)
        self.assertEqual(len(bot.trade_history), original_trade_count)
    def test_us_account_restores_after_restart(self):

        bot = PaperTradingSimulator("US")

        result = bot.execute_trade("BUY", Decimal("100"))

        self.assertTrue(result["success"])

        saved_balance = bot.balance
        saved_position = bot.open_position.copy()

        restored_bot = PaperTradingSimulator("US")

        self.assertEqual(restored_bot.balance, saved_balance)
        self.assertEqual(restored_bot.open_position, saved_position)

    def test_b3_account_restores_after_restart(self):

        bot = PaperTradingSimulator("B3")

        result = bot.execute_trade("BUY", Decimal("100"))

        self.assertTrue(result["success"])

        saved_balance = bot.balance
        saved_position = bot.open_position.copy()

        restored_bot = PaperTradingSimulator("B3")

        self.assertEqual(restored_bot.balance, saved_balance)
        self.assertEqual(restored_bot.open_position, saved_position)

    def test_us_position_size_respects_risk_and_exposure_limits(self):

        bot = PaperTradingSimulator("US")

        result = bot.execute_trade(
            "BUY",
            Decimal("100")
        )

        self.assertTrue(result["success"])

        self.assertEqual(
            bot.open_position["cost"],
            Decimal("25.00")
        )

        self.assertEqual(
            bot.balance,
            Decimal("75.00")
        )

        self.assertEqual(
            bot.open_position["quantity"],
            Decimal("0.25")
        )

    def test_b3_position_size_respects_risk_and_exposure_limits(self):

        bot = PaperTradingSimulator("B3")

        result = bot.execute_trade(
            "BUY",
            Decimal("50")
        )

        self.assertTrue(result["success"])

        self.assertEqual(
            bot.open_position["cost"],
            Decimal("25.00")
        )

        self.assertEqual(
            bot.balance,
            Decimal("75.00")
        )

        self.assertEqual(
            bot.open_position["quantity"],
            Decimal("0.50")
        )

    def test_both_markets_restore_together(self):

        us_bot = PaperTradingSimulator("US")
        b3_bot = PaperTradingSimulator("B3")

        us_result = us_bot.execute_trade(
            "BUY",
            Decimal("100")
        )

        b3_result = b3_bot.execute_trade(
            "BUY",
            Decimal("100")
        )

        self.assertTrue(us_result["success"])
        self.assertTrue(b3_result["success"])

        restored_us = PaperTradingSimulator("US")
        restored_b3 = PaperTradingSimulator("B3")

        self.assertEqual(restored_us.balance, us_bot.balance)
        self.assertEqual(restored_b3.balance, b3_bot.balance)

        self.assertEqual(
            restored_us.open_position,
            us_bot.open_position
        )

        self.assertEqual(
            restored_b3.open_position,
            b3_bot.open_position
        )

    def test_non_dictionary_trade_record_is_rejected(self):

        self.write_trade_history_file(["invalid record"])

        with self.assertRaisesRegex(
            RuntimeError,
            "expected a dictionary"
        ):
            PaperTradingSimulator("US")

    def test_invalid_trade_financial_values_are_rejected(self):

        trade = {
            "market": "US",
            "entry_price": "invalid",
            "exit_price": "110",
            "quantity": "1",
            "profit_loss": "10",
            "timestamp": "2026-11-30T12:00:00-03:00"
        }

        self.write_trade_history_file([trade])

        with self.assertRaisesRegex(
            RuntimeError,
            "Invalid financial values"
        ):
            PaperTradingSimulator("US")

    def test_invalid_trade_timestamp_is_rejected(self):

        trade = {
            "market": "US",
            "entry_price": "100",
            "exit_price": "110",
            "quantity": "1",
            "profit_loss": "10",
            "timestamp": "invalid timestamp"
        }

        self.write_trade_history_file([trade])

        with self.assertRaisesRegex(
            RuntimeError,
            "Invalid timestamp"
        ):
            PaperTradingSimulator("US")


    def test_corrupted_trade_history_json_is_rejected(self):

        with open(
            simulator_module.TRADE_HISTORY_FILE,
            "w"
        ) as file:
            file.write("{invalid json")

        with self.assertRaisesRegex(
            RuntimeError,
            "Trade history file could not be read"
        ):
            PaperTradingSimulator("US")

        with open(
            simulator_module.TRADE_HISTORY_FILE,
            "r"
        ) as file:
            self.assertEqual(file.read(), "{invalid json")

    def test_missing_market_in_trade_history_is_rejected(self):

        with open(
            simulator_module.TRADE_HISTORY_FILE,
            "w"
        ) as file:
            json.dump({"US": []}, file)

        with self.assertRaisesRegex(
            RuntimeError,
            "Trade history is missing a market"
        ):
            PaperTradingSimulator("US")

    def test_non_list_market_history_is_rejected(self):

        with open(
            simulator_module.TRADE_HISTORY_FILE,
            "w"
        ) as file:
            json.dump({
                "US": {},
                "B3": []
            }, file)

        with self.assertRaisesRegex(
            RuntimeError,
            "Invalid US trade history"
        ):
            PaperTradingSimulator("US")


    def test_daily_loss_is_preserved_on_same_day_restart(self):
        self.write_account_file(json.dumps({
            "US": {
                "balance": "100",
                "daily_loss": "5",
                "daily_loss_date": "2026-12-01",
                "open_position": None
            },
            "B3": None
        }))

        with patch.object(
            PaperTradingSimulator,
            "get_market_date",
            return_value="2026-12-01"
        ):
            simulator = PaperTradingSimulator("US")

        self.assertEqual(simulator.daily_loss, Decimal("5"))
        self.assertEqual(simulator.daily_loss_date, "2026-12-01")

    def test_overnight_losing_trade_counts_only_toward_new_day(self):
        with patch.object(
            PaperTradingSimulator,
            "get_market_date",
            return_value="2026-12-01"
        ):
            simulator = PaperTradingSimulator("US")

            simulator.daily_loss = Decimal("5")
            simulator.daily_loss_date = "2026-11-30"
            simulator.balance = Decimal("90")

            simulator.open_position = {
                "market": "US",
                "entry_price": Decimal("10"),
                "quantity": Decimal("1"),
                "cost": Decimal("10"),
                "currency": "USD"
            }

            result = simulator.close_trade(Decimal("8"))

        self.assertTrue(result["success"])
        self.assertEqual(simulator.daily_loss, Decimal("2"))
        self.assertEqual(simulator.daily_loss_date, "2026-12-01")


    def test_overnight_open_position_counts_unrealized_loss_on_new_day(self):

        with patch.object(
            PaperTradingSimulator,
            "get_market_date",
            return_value="2026-12-01"
        ):
            simulator = PaperTradingSimulator("US")

            simulator.cost_model = simulator_module.ExecutionCostModel(
                fee_rate=Decimal("0"),
                slippage_rate=Decimal("0")
            )

            simulator.daily_loss = Decimal("5")
            simulator.daily_loss_date = "2026-11-30"

            simulator.open_position = {
                "market": "US",
                "entry_price": Decimal("100"),
                "quantity": Decimal("1"),
                "cost": Decimal("100"),
                "currency": "USD"
            }

            simulator.reset_daily_loss_if_new_day()

            effective_loss = simulator.get_effective_daily_loss(
                Decimal("99.50")
            )

        self.assertEqual(
            simulator.daily_loss,
            Decimal("0")
        )

        self.assertEqual(
            simulator.daily_loss_date,
            "2026-12-01"
        )

        self.assertIsNotNone(simulator.open_position)

        self.assertEqual(
            effective_loss,
            Decimal("0.50")
        )

    def test_new_trade_resets_previous_day_loss_before_risk_check(self):
        with patch.object(
            PaperTradingSimulator,
            "get_market_date",
            return_value="2026-12-01"
        ):
            simulator = PaperTradingSimulator("US")

            simulator.daily_loss = Decimal("5")
            simulator.daily_loss_date = "2026-11-30"
            result = simulator.open_trade(Decimal("100"))

        self.assertTrue(result["success"])
        self.assertEqual(simulator.daily_loss, Decimal("0"))
        self.assertEqual(simulator.daily_loss_date, "2026-12-01")

    def test_daily_loss_resets_and_persists_for_both_markets(self):
        self.write_account_file(json.dumps({
            "US": {
                "balance": "100",
                "daily_loss": "5",
                "daily_loss_date": "2026-11-30",
                "open_position": None
            },
            "B3": {
                "balance": "100",
                "daily_loss": "7",
                "daily_loss_date": "2026-11-30",
                "open_position": None
            }
        }))

        with patch.object(
            PaperTradingSimulator,
            "get_market_date",
            return_value="2026-12-01"
        ):
            us_simulator = PaperTradingSimulator("US")
            b3_simulator = PaperTradingSimulator("B3")

            self.assertEqual(us_simulator.daily_loss, Decimal("0"))
            self.assertEqual(b3_simulator.daily_loss, Decimal("0"))

            self.assertEqual(us_simulator.daily_loss_date, "2026-12-01")
            self.assertEqual(b3_simulator.daily_loss_date, "2026-12-01")

            us_restarted = PaperTradingSimulator("US")
            b3_restarted = PaperTradingSimulator("B3")

        self.assertEqual(us_restarted.daily_loss, Decimal("0"))
        self.assertEqual(b3_restarted.daily_loss, Decimal("0"))

        with open(simulator_module.ACCOUNT_STATE_FILE, "r") as file:
            state = json.load(file)

        self.assertEqual(state["US"]["daily_loss"], "0")
        self.assertEqual(state["B3"]["daily_loss"], "0")


    def test_stop_loss_triggers_at_one_percent_below_entry(self):
        simulator = PaperTradingSimulator("US")
        simulator.open_position = {
            "market": "US",
            "entry_price": Decimal("100"),
            "quantity": Decimal("1"),
            "cost": Decimal("100"),
            "currency": "USD"
        }

        result = simulator.check_exit_conditions(Decimal("99"))

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "STOP_LOSS")
        self.assertEqual(result["trigger_price"], Decimal("99"))

    def test_manage_open_position_closes_at_stop_loss_and_records_loss(self):

        simulator = PaperTradingSimulator("US")

        simulator.balance = Decimal("75")

        simulator.open_position = {
            "market": "US",
            "entry_price": Decimal("100"),
            "quantity": Decimal("0.25"),
            "cost": Decimal("25"),
            "currency": "USD"
        }

        result = simulator.manage_open_position(Decimal("99"))

        self.assertTrue(result["success"])
        self.assertIsNone(simulator.open_position)

        trade = simulator.trade_history[-1]

        self.assertEqual(
            trade["exit_reason"],
            "STOP_LOSS"
        )

        self.assertEqual(
            trade["profit_loss"],
            Decimal("-0.25")
        )

        self.assertEqual(
            simulator.daily_loss,
            Decimal("0.25")
        )

        self.assertEqual(
            simulator.balance,
            Decimal("99.75")
        )

    def test_take_profit_triggers_at_two_percent_above_entry(self):
        simulator = PaperTradingSimulator("US")
        simulator.open_position = {
            "market": "US",
            "entry_price": Decimal("100"),
            "quantity": Decimal("1"),
            "cost": Decimal("100"),
            "currency": "USD"
        }

        result = simulator.check_exit_conditions(Decimal("102"))

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "TAKE_PROFIT")
        self.assertEqual(result["trigger_price"], Decimal("102"))

    def test_position_is_held_between_exit_thresholds(self):
        simulator = PaperTradingSimulator("US")
        simulator.open_position = {
            "market": "US",
            "entry_price": Decimal("100"),
            "quantity": Decimal("1"),
            "cost": Decimal("100"),
            "currency": "USD"
        }

        result = simulator.check_exit_conditions(Decimal("101"))

        self.assertTrue(result["success"])
        self.assertEqual(result["action"], "HOLD")

    def test_invalid_price_is_rejected_by_exit_check(self):
        simulator = PaperTradingSimulator("US")
        simulator.open_position = {
            "market": "US",
            "entry_price": Decimal("100"),
            "quantity": Decimal("1"),
            "cost": Decimal("100"),
            "currency": "USD"
        }

        result = simulator.check_exit_conditions(Decimal("0"))

        self.assertFalse(result["success"])
        self.assertEqual(result["message"], "Invalid current price")

    def test_effective_daily_loss_includes_unrealized_loss(self):

        simulator = PaperTradingSimulator("US")

        simulator.daily_loss = Decimal("0.50")

        simulator.open_position = {
            "market": "US",
            "entry_price": Decimal("100"),
            "quantity": Decimal("0.25"),
            "cost": Decimal("25"),
            "currency": "USD"
        }

        effective_loss = simulator.get_effective_daily_loss(
            Decimal("90")
        )

        self.assertEqual(
            effective_loss,
            Decimal("3.00")
        )

    def test_unrealized_profit_does_not_reduce_daily_loss(self):

        simulator = PaperTradingSimulator("US")

        simulator.daily_loss = Decimal("0.50")

        simulator.open_position = {
            "market": "US",
            "entry_price": Decimal("100"),
            "quantity": Decimal("0.25"),
            "cost": Decimal("25"),
            "currency": "USD"
        }

        effective_loss = simulator.get_effective_daily_loss(
            Decimal("110")
        )

        self.assertEqual(
            effective_loss,
            Decimal("0.50")
        )

    def test_daily_loss_limit_closes_position_using_unrealized_loss(self):

        simulator = PaperTradingSimulator("US")

        simulator.daily_loss = Decimal("2.25")
        simulator.daily_loss_date = simulator.get_market_date()

        simulator.open_position = {
            "market": "US",
            "entry_price": Decimal("100"),
            "quantity": Decimal("0.25"),
            "cost": Decimal("25"),
            "currency": "USD"
        }

        result = simulator.manage_open_position(Decimal("97"))

        self.assertTrue(result["success"])
        self.assertIsNone(simulator.open_position)

        self.assertEqual(
            simulator.trade_history[-1]["exit_reason"],
            "DAILY_LOSS_LIMIT"
        )

    def test_invalid_price_does_not_change_effective_daily_loss(self):

        simulator = PaperTradingSimulator("US")

        simulator.daily_loss = Decimal("0.50")

        simulator.open_position = {
            "market": "US",
            "entry_price": Decimal("100"),
            "quantity": Decimal("0.25"),
            "cost": Decimal("25"),
            "currency": "USD"
        }

        effective_loss = simulator.get_effective_daily_loss(
            Decimal("0")
        )

        self.assertEqual(
            effective_loss,
            Decimal("0.50")
        )

    def test_open_trade_applies_entry_slippage_and_fee(self):

        simulator = PaperTradingSimulator("US")

        simulator.cost_model = simulator_module.ExecutionCostModel(
            fee_rate=Decimal("0.10"),
            slippage_rate=Decimal("0.10")
        )

        with patch.object(
            simulator_module,
            "calculate_position_size",
            return_value=Decimal("25")
        ):
            result = simulator.open_trade(Decimal("100"))

        self.assertTrue(result["success"])

        position = simulator.open_position

        self.assertEqual(
            position["entry_price"],
            Decimal("110.00")
        )

        self.assertEqual(
            position["cost"],
            Decimal("25")
        )

        self.assertEqual(
            position["entry_fee"],
            position["entry_notional"] * Decimal("0.10")
        )

        self.assertEqual(
            simulator.balance,
            Decimal("75")
        )

    def test_close_trade_deducts_exit_slippage_and_fee(self):

        simulator = PaperTradingSimulator("US")

        simulator.cost_model = simulator_module.ExecutionCostModel(
            fee_rate=Decimal("0.10"),
            slippage_rate=Decimal("0.10")
        )

        simulator.balance = Decimal("0")

        simulator.open_position = {
            "market": "US",
            "entry_price": Decimal("100"),
            "quantity": Decimal("1"),
            "cost": Decimal("100"),
            "currency": "USD"
        }

        result = simulator.close_trade(Decimal("120"))

        self.assertTrue(result["success"])

        trade = result["trade"]

        self.assertEqual(
            trade["exit_price"],
            Decimal("108.00")
        )

        self.assertEqual(
            trade["sale_value"],
            Decimal("108.00")
        )

        self.assertEqual(
            trade["exit_fee"],
            Decimal("10.8000")
        )

        self.assertEqual(
            trade["net_sale_proceeds"],
            Decimal("97.2000")
        )

        self.assertEqual(
            trade["profit_loss"],
            Decimal("-2.8000")
        )

        self.assertEqual(
            simulator.balance,
            Decimal("97.2000")
        )

        self.assertEqual(
            simulator.daily_loss,
            Decimal("2.8000")
        )

    def test_position_status_includes_estimated_exit_costs(self):

        simulator = PaperTradingSimulator("US")

        simulator.cost_model = simulator_module.ExecutionCostModel(
            fee_rate=Decimal("0.10"),
            slippage_rate=Decimal("0.10")
        )

        simulator.open_position = {
            "market": "US",
            "entry_price": Decimal("100"),
            "quantity": Decimal("1"),
            "cost": Decimal("100"),
            "currency": "USD"
        }

        status = simulator.get_position_status(
            Decimal("120")
        )

        self.assertTrue(status["success"])

        self.assertEqual(
            status["current_value"],
            Decimal("120")
        )

        self.assertEqual(
            status["estimated_exit_price"],
            Decimal("108.00")
        )

        self.assertEqual(
            status["estimated_exit_fee"],
            Decimal("10.8000")
        )

        self.assertEqual(
            status["estimated_net_sale_proceeds"],
            Decimal("97.2000")
        )

        self.assertEqual(
            status["unrealized_profit_loss"],
            Decimal("-2.8000")
        )

    def test_effective_daily_loss_includes_estimated_exit_costs(self):

        simulator = PaperTradingSimulator("US")

        simulator.cost_model = simulator_module.ExecutionCostModel(
            fee_rate=Decimal("0.10"),
            slippage_rate=Decimal("0.10")
        )

        simulator.daily_loss = Decimal("1.50")

        simulator.open_position = {
            "market": "US",
            "entry_price": Decimal("100"),
            "quantity": Decimal("1"),
            "cost": Decimal("100"),
            "currency": "USD"
        }

        effective_loss = simulator.get_effective_daily_loss(
            Decimal("100")
        )

        self.assertEqual(
            effective_loss,
            Decimal("20.50")
        )
