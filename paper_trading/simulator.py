
import json
import os

from decimal import Decimal, InvalidOperation
from datetime import datetime

from markets.market_time import (
    get_market_date as convert_market_date
)

from config import settings
from backtesting.cost_model import ExecutionCostModel

from risk_management.risk_manager import (
    check_trade_allowed,
    calculate_position_size,
    calculate_daily_loss_limit
)

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

LOG_DIRECTORY = os.path.join(PROJECT_ROOT, "logs")

TRADE_HISTORY_FILE = os.path.join(
    LOG_DIRECTORY,
    "trade_history.json"
)

ACCOUNT_STATE_FILE = os.path.join(
    LOG_DIRECTORY,
    "account_state.json"
)


def to_decimal(value):
    try:
        if isinstance(value, bool):
            return None

        result = Decimal(str(value))

        if not result.is_finite():
            return None

        return result

    except (InvalidOperation, ValueError, TypeError):
        return None


class PaperTradingSimulator:

    def get_market_date(self):
        return convert_market_date(self.market)

    def __init__(self, market):

        if market == "US":
            self.stop_loss_percent = to_decimal(
                settings.US_STOP_LOSS_PERCENT
            )
            self.take_profit_percent = to_decimal(
                settings.US_TAKE_PROFIT_PERCENT
            )
            starting_balance = settings.US_STARTING_BALANCE
            self.currency = "USD"

            transaction_fee_rate = (
                settings.US_TRANSACTION_FEE_RATE
            )
            slippage_rate = settings.US_SLIPPAGE_RATE

        elif market == "B3":
            self.stop_loss_percent = to_decimal(
                settings.B3_STOP_LOSS_PERCENT
            )
            self.take_profit_percent = to_decimal(
                settings.B3_TAKE_PROFIT_PERCENT
            )
            starting_balance = settings.B3_STARTING_BALANCE
            self.currency = "BRL"

            transaction_fee_rate = (
                settings.B3_TRANSACTION_FEE_RATE
            )
            slippage_rate = settings.B3_SLIPPAGE_RATE

        else:
            raise ValueError("Unknown market")

        if (
            self.stop_loss_percent is None
            or self.stop_loss_percent <= 0
            or self.stop_loss_percent >= 1
        ):
            raise ValueError("Invalid stop-loss setting")

        if (
            self.take_profit_percent is None
            or self.take_profit_percent <= 0
        ):
            raise ValueError("Invalid take-profit setting")

        self.market = market

        self.cost_model = ExecutionCostModel(
            fee_rate=transaction_fee_rate,
            slippage_rate=slippage_rate
        )

        self.balance = to_decimal(starting_balance)

        if self.balance is None or self.balance <= 0:
            raise ValueError("Invalid starting balance")

        self.starting_balance = self.balance

        self.daily_loss = Decimal("0")
        self.daily_loss_date = self.get_market_date()

        self.open_position = None

        self.trade_history = self.load_trade_history()

        self.restore_account_state()

        self.reset_daily_loss_if_new_day()

    def read_all_trade_history(self):

        if not os.path.exists(TRADE_HISTORY_FILE):
            return {
                "US": [],
                "B3": []
            }

        try:
            with open(TRADE_HISTORY_FILE, "r") as file:
                history = json.load(file)

        except (json.JSONDecodeError, OSError) as error:
            raise RuntimeError(
                "Trade history file could not be read. "
                "The existing file has been left untouched."
            ) from error

        if not isinstance(history, dict):
            raise RuntimeError("Invalid trade history file structure")

        if "US" not in history or "B3" not in history:
            raise RuntimeError("Trade history is missing a market")

        if not isinstance(history["US"], list):
            raise RuntimeError("Invalid US trade history")

        if not isinstance(history["B3"], list):
            raise RuntimeError("Invalid B3 trade history")

        return history

    def load_trade_history(self):

        history = self.read_all_trade_history()

        market_trades = history[self.market]

        valid_trades = []

        for index, trade in enumerate(market_trades):

            if not isinstance(trade, dict):
                raise RuntimeError(
                    f"Invalid trade record at index {index} "
                    f"in {self.market} history: expected a dictionary"
                )

            if trade.get("market") != self.market:
                raise RuntimeError(
                    f"Invalid market in trade record at index {index}"
                )

            entry_price = to_decimal(trade.get("entry_price"))
            exit_price = to_decimal(trade.get("exit_price"))
            quantity = to_decimal(trade.get("quantity"))
            profit_loss = to_decimal(trade.get("profit_loss"))

            timestamp = trade.get("timestamp")

            if (
                entry_price is None
                or exit_price is None
                or quantity is None
                or profit_loss is None
            ):
                raise RuntimeError(
                    f"Invalid financial values in trade record "
                    f"at index {index}"
                )

            if (
                entry_price <= 0
                or exit_price <= 0
                or quantity <= 0
            ):
                raise RuntimeError(
                    f"Non-positive trade values in record "
                    f"at index {index}"
                )

            if not isinstance(timestamp, str):
                raise RuntimeError(
                    f"Invalid timestamp in trade record at index {index}"
                )

            try:
                parsed_timestamp = datetime.fromisoformat(timestamp)

                if parsed_timestamp.tzinfo is None:
                    raise ValueError("Timestamp has no timezone")

            except ValueError as error:
                raise RuntimeError(
                    f"Invalid timestamp in trade record at index {index}"
                ) from error

            loaded_trade = trade.copy()

            loaded_trade["entry_price"] = entry_price
            loaded_trade["exit_price"] = exit_price
            loaded_trade["quantity"] = quantity
            loaded_trade["profit_loss"] = profit_loss

            valid_trades.append(loaded_trade)

        return valid_trades

    def save_trade_history(self):

        os.makedirs(LOG_DIRECTORY, exist_ok=True)

        history = self.read_all_trade_history()

        history[self.market] = [
            {
                key: str(value) if isinstance(value, Decimal) else value
                for key, value in trade.items()
            }
            for trade in self.trade_history
        ]

        temporary_file = TRADE_HISTORY_FILE + ".tmp"

        try:
            with open(temporary_file, "w") as file:
                json.dump(history, file, indent=4)

            os.replace(temporary_file, TRADE_HISTORY_FILE)

        finally:
            if os.path.exists(temporary_file):
                os.remove(temporary_file)

    def read_all_account_state(self):

        if not os.path.exists(ACCOUNT_STATE_FILE):
            return {
                "US": None,
                "B3": None
            }

        try:
            with open(ACCOUNT_STATE_FILE, "r") as file:
                state = json.load(file)

        except (json.JSONDecodeError, OSError) as error:
            raise RuntimeError(
                "Account state file could not be read. "
                "The existing file has been left untouched."
            ) from error

        if not isinstance(state, dict):
            raise RuntimeError("Invalid account state file structure")

        if "US" not in state or "B3" not in state:
            raise RuntimeError("Account state file is missing a market")

        for market in ("US", "B3"):
            record = state[market]

            if record is not None and not isinstance(record, dict):
                raise RuntimeError(
                    "Invalid account state for " + market
                )

        return state


    def save_account_state(self):

        os.makedirs(LOG_DIRECTORY, exist_ok=True)

        state = self.read_all_account_state()

        position = None


        if self.open_position is not None:

            position = {
                "market": self.open_position["market"],
                "entry_price": str(self.open_position["entry_price"]),
                "quantity": str(self.open_position["quantity"]),
                "cost": str(self.open_position["cost"]),
                "currency": self.open_position["currency"]
            }

            if "entry_notional" in self.open_position:
                position["entry_notional"] = str(
                    self.open_position["entry_notional"]
                )

            if "entry_fee" in self.open_position:
                position["entry_fee"] = str(
                    self.open_position["entry_fee"]
                )

        state[self.market] = {
            "balance": str(self.balance),
            "daily_loss": str(self.daily_loss),
            "daily_loss_date": self.daily_loss_date,
            "open_position": position
        }

        temporary_file = ACCOUNT_STATE_FILE + ".tmp"

        try:
            with open(temporary_file, "w") as file:
                json.dump(state, file, indent=4)

            os.replace(temporary_file, ACCOUNT_STATE_FILE)

        finally:
            if os.path.exists(temporary_file):
                os.remove(temporary_file)

    def restore_account_state(self):

        state = self.read_all_account_state()
        record = state[self.market]

        if record is None:
            return

        if not all(
            key in record
            for key in ("balance", "daily_loss", "open_position")
        ):
            raise RuntimeError(
                "Incomplete saved account state for " + self.market
            )

        balance = to_decimal(record["balance"])
        daily_loss = to_decimal(record["daily_loss"])
        daily_loss_date = record.get("daily_loss_date")

        if daily_loss_date is None:
            daily_loss_date = self.get_market_date()
        else:
            try:
                parsed_date = datetime.strptime(
                    daily_loss_date, "%Y-%m-%d"
                ).date()

                if parsed_date.isoformat() != daily_loss_date:
                    raise ValueError("Invalid date format")

            except (TypeError, ValueError):
                raise RuntimeError(
                    "Invalid saved daily loss date for " + self.market
                )

        if balance is None or balance < 0:
            raise RuntimeError("Invalid saved balance for " + self.market)

        if daily_loss is None or daily_loss < 0:
            raise RuntimeError("Invalid saved daily loss for " + self.market)

        position_data = record["open_position"]
        position = None

        if position_data is not None:

            if not isinstance(position_data, dict):
                raise RuntimeError("Invalid saved position structure")

            if (
                position_data.get("market") != self.market
                or position_data.get("currency") != self.currency
            ):
                raise RuntimeError(
                    "Saved position market or currency mismatch"
                )

            entry_price = to_decimal(position_data.get("entry_price"))
            quantity = to_decimal(position_data.get("quantity"))
            cost = to_decimal(position_data.get("cost"))

            # Legacy positions use their existing cost as entry notional.
            entry_notional = to_decimal(
                position_data.get("entry_notional", position_data.get("cost"))
            )

            # Legacy positions have no separately recorded entry fee.
            entry_fee = to_decimal(
                position_data.get("entry_fee", "0")
            )

            if (
                entry_price is None or entry_price <= 0
                or quantity is None or quantity <= 0
                or cost is None or cost <= 0
                or entry_notional is None or entry_notional <= 0
                or entry_fee is None or entry_fee < 0
            ):
                raise RuntimeError("Invalid saved position values")

            position = {
                "market": self.market,
                "entry_price": entry_price,
                "quantity": quantity,
                "cost": cost,
                "currency": self.currency
            }

            if "entry_notional" in position_data:
                position["entry_notional"] = entry_notional

            if "entry_fee" in position_data:
                position["entry_fee"] = entry_fee

        self.balance = balance
        self.daily_loss = daily_loss
        self.daily_loss_date = daily_loss_date
        self.open_position = position

    def reset_daily_loss_if_new_day(self):

        current_date = self.get_market_date()

        if self.daily_loss_date != current_date:

            self.daily_loss = Decimal("0")
            self.daily_loss_date = current_date

            self.save_account_state()

    def get_effective_daily_loss(self, current_price=None):

        effective_loss = self.daily_loss

        if self.open_position is None or current_price is None:
            return effective_loss

        position_status = self.get_position_status(current_price)

        if not position_status.get("success"):
            return effective_loss

        unrealized_profit_loss = position_status[
            "unrealized_profit_loss"
        ]

        if unrealized_profit_loss < 0:
            effective_loss += abs(unrealized_profit_loss)

        return effective_loss

    def execute_trade(self, signal, price):

        if signal not in ("BUY", "SELL"):
            return {
                "success": False,
                "message": "Invalid trading signal"
            }

        price = to_decimal(price)

        if price is None or price <= 0:
            return {
                "success": False,
                "message": "Invalid price"
            }

        if signal == "BUY":
            return self.open_trade(price)

        return self.close_trade(price)


    def open_trade(self, price):

        if self.open_position is not None:
            return {
                "success": False,
                "message": "A position is already open"
            }

        self.reset_daily_loss_if_new_day()

        effective_daily_loss = self.get_effective_daily_loss(price)

        allowed, message = check_trade_allowed(
            self.market,
            self.starting_balance,
            effective_daily_loss
        )

        if not allowed:
            return {
                "success": False,
                "message": message
            }

        position_budget = calculate_position_size(
            self.balance,
            self.stop_loss_percent
        )

        if position_budget is None or position_budget <= 0:
            return {
                "success": False,
                "message": "Invalid position size"
            }

        if position_budget > self.balance:
            return {
                "success": False,
                "message": "Insufficient balance"
            }

        entry_fill_price = self.cost_model.get_buy_fill_price(price)

        entry_notional = position_budget / (
            Decimal("1") + self.cost_model.fee_rate
        )

        entry_fee = self.cost_model.calculate_fee(entry_notional)

        total_cost = entry_notional + entry_fee

        if (
            entry_notional <= 0
            or total_cost <= 0
            or total_cost > self.balance
            or total_cost > position_budget
        ):
            return {
                "success": False,
                "message": "Insufficient balance after transaction costs"
            }

        quantity = entry_notional / entry_fill_price

        if quantity <= 0:
            return {
                "success": False,
                "message": "Invalid position quantity"
            }

        self.balance -= total_cost

        self.open_position = {
            "market": self.market,
            "entry_price": entry_fill_price,
            "quantity": quantity,
            "cost": total_cost,
            "entry_notional": entry_notional,
            "entry_fee": entry_fee,
            "currency": self.currency
        }

        try:
            self.save_account_state()

        except (OSError, RuntimeError, TypeError, ValueError) as error:
            self.balance += total_cost
            self.open_position = None

            return {
                "success": False,
                "message": "Could not save account state: " + str(error)
            }

        return {
            "success": True,
            "message": "PAPER POSITION OPENED",
            "position": self.open_position.copy()
        }

    def close_trade(self, price, exit_reason="MANUAL"):

        if self.open_position is None:
            return {
                "success": False,
                "message": "No open position to close"
            }

        price = to_decimal(price)

        if price is None or price <= 0:
            return {
                "success": False,
                "message": "Invalid closing price"
            }

        self.reset_daily_loss_if_new_day()

        position = self.open_position

        sell_fill_price = self.cost_model.get_sell_fill_price(price)

        sale_value = position["quantity"] * sell_fill_price

        exit_fee = self.cost_model.calculate_fee(sale_value)

        net_sale_proceeds = sale_value - exit_fee

        profit_loss = net_sale_proceeds - position["cost"]

        trade = {
            "market": self.market,
            "entry_price": position["entry_price"],
            "exit_price": sell_fill_price,
            "quantity": position["quantity"],
            "sale_value": sale_value,
            "exit_fee": exit_fee,
            "net_sale_proceeds": net_sale_proceeds,
            "profit_loss": profit_loss,
            "currency": self.currency,
            "timestamp": datetime.now().astimezone().isoformat(),
            "exit_reason": exit_reason
        }

        self.trade_history.append(trade)

        try:
            self.save_trade_history()

        except (OSError, RuntimeError) as error:
            self.trade_history.pop()

            return {
                "success": False,
                "message": "Could not save trade history: " + str(error)
            }

        previous_balance = self.balance
        previous_daily_loss = self.daily_loss
        previous_position = self.open_position

        self.balance += net_sale_proceeds

        if profit_loss < 0:
            self.daily_loss += abs(profit_loss)

        self.open_position = None

        try:
            self.save_account_state()

        except (OSError, RuntimeError, TypeError, ValueError) as error:

            self.balance = previous_balance
            self.daily_loss = previous_daily_loss
            self.open_position = previous_position
            self.trade_history.pop()

            try:
                self.save_trade_history()

            except (OSError, RuntimeError) as rollback_error:
                raise RuntimeError(
                    "CRITICAL: Account save failed and trade-history "
                    "rollback also failed. Stop the simulator and "
                    "inspect both saved files. Account error: "
                    + str(error)
                    + ". Rollback error: "
                    + str(rollback_error)
                ) from rollback_error

            return {
                "success": False,
                "message": "Could not save account state: " + str(error)
            }

        return {
            "success": True,
            "message": "PAPER POSITION CLOSED",
            "trade": trade
        }

    def check_exit_conditions(self, current_price):

        current_price = to_decimal(current_price)

        if current_price is None or current_price <= 0:
            return {
                "success": False,
                "message": "Invalid current price"
            }

        if self.open_position is None:
            return {
                "success": False,
                "message": "No open position"
            }

        entry_price = self.open_position["entry_price"]

        stop_loss_price = entry_price * (
            Decimal("1") - self.stop_loss_percent
        )

        take_profit_price = entry_price * (
            Decimal("1") + self.take_profit_percent
        )

        if current_price <= stop_loss_price:
            return {
                "success": True,
                "action": "STOP_LOSS",
                "trigger_price": stop_loss_price
            }

        if current_price >= take_profit_price:
            return {
                "success": True,
                "action": "TAKE_PROFIT",
                "trigger_price": take_profit_price
            }

        return {
            "success": True,
            "action": "HOLD"
        }

    def manage_open_position(self, current_price):

        exit_check = self.check_exit_conditions(current_price)

        if not exit_check["success"]:
            return exit_check

        self.reset_daily_loss_if_new_day()

        effective_daily_loss = self.get_effective_daily_loss(
            current_price
        )

        daily_loss_limit = calculate_daily_loss_limit(
            self.starting_balance
        )

        if (
            daily_loss_limit > 0
            and effective_daily_loss >= daily_loss_limit
        ):
            return self.close_trade(
                to_decimal(current_price),
                exit_reason="DAILY_LOSS_LIMIT"
            )

        if exit_check["action"] == "HOLD":
            return {
                "success": True,
                "message": "POSITION HELD",
                "action": "HOLD"
            }

        return self.close_trade(
            to_decimal(current_price),
            exit_reason=exit_check["action"]
            )

    def get_position_status(self, current_price):

        current_price = to_decimal(current_price)

        if current_price is None or current_price <= 0:
            return {
                "success": False,
                "message": "Invalid current price"
            }

        if self.open_position is None:
            return {
                "success": False,
                "message": "No open position"
            }

        position = self.open_position

        current_value = position["quantity"] * current_price

        estimated_exit_price = (
            self.cost_model.get_sell_fill_price(current_price)
        )

        estimated_sale_value = (
            position["quantity"] * estimated_exit_price
        )

        estimated_exit_fee = (
            self.cost_model.calculate_fee(estimated_sale_value)
        )

        estimated_net_sale_proceeds = (
            estimated_sale_value - estimated_exit_fee
        )

        unrealized_profit_loss = (
            estimated_net_sale_proceeds - position["cost"]
        )

        return {
            "success": True,
            "market": self.market,
            "entry_price": position["entry_price"],
            "current_price": current_price,
            "quantity": position["quantity"],
            "current_value": current_value,
            "estimated_exit_price": estimated_exit_price,
            "estimated_exit_fee": estimated_exit_fee,
            "estimated_net_sale_proceeds": estimated_net_sale_proceeds,
            "unrealized_profit_loss": unrealized_profit_loss,
            "currency": self.currency
        }

    def get_account_status(self):

        return {
            "market": self.market,
            "balance": self.balance,
            "currency": self.currency,
            "daily_loss": self.daily_loss,
            "trades": len(self.trade_history),
            "position_open": self.open_position is not None
        }
