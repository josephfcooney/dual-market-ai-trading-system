
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from config import settings
from backtesting.cost_model import ExecutionCostModel
from data.quote_freshness import QuoteFreshnessTracker
from markets.market_time import get_market_date
from monitoring.account_snapshot import AccountSnapshotReader
from risk_management.risk_manager import calculate_daily_loss_limit


class RiskMonitor:
    """
    Read-only effective daily-loss monitor.

    Reads validated account snapshots and supplied quote snapshots.
    Never executes trades or modifies persisted account state.
    """

    MARKET_CONFIG = {
        "US": {
            "currency": "USD",
            "starting_balance": "US_STARTING_BALANCE",
            "fee_rate": "US_TRANSACTION_FEE_RATE",
            "slippage_rate": "US_SLIPPAGE_RATE",
            "max_quote_age": "US_MAX_QUOTE_AGE_SECONDS"
        },
        "B3": {
            "currency": "BRL",
            "starting_balance": "B3_STARTING_BALANCE",
            "fee_rate": "B3_TRANSACTION_FEE_RATE",
            "slippage_rate": "B3_SLIPPAGE_RATE",
            "max_quote_age": "B3_MAX_QUOTE_AGE_SECONDS"
        }
    }

    def __init__(
        self,
        snapshot_reader=None,
        freshness_tracker=None
    ):
        self.snapshot_reader = (
            snapshot_reader
            if snapshot_reader is not None
            else AccountSnapshotReader()
        )

        self.freshness_tracker = (
            freshness_tracker
            if freshness_tracker is not None
            else QuoteFreshnessTracker()
        )

    @staticmethod
    def _to_decimal(value):
        if isinstance(value, bool):
            return None

        try:
            result = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            return None

        if not result.is_finite():
            return None

        return result

    @staticmethod
    def _unavailable_market(message, market_date=None):
        return {
            "status": "UNAVAILABLE",
            "message": message,
            "risk_calculated": False,
            "market_date": market_date,
            "currency": None,
            "realized_daily_loss": None,
            "unrealized_profit_loss": None,
            "effective_daily_loss": None,
            "daily_loss_limit": None,
            "limit_reached": None,
            "estimated_exit_price": None,
            "estimated_exit_fee": None
        }

    def _validate_quote(self, market, quote, now):
        if not isinstance(quote, dict):
            return None, "A valid quote snapshot is required."

        price = self._to_decimal(quote.get("price"))

        if price is None or price <= 0:
            return None, "Quote price is invalid."

        timestamp = quote.get("timestamp")

        if market == "B3":
            max_age = getattr(
                settings,
                "B3_MAX_QUOTE_AGE_SECONDS",
                None
            )

            if max_age is None:
                return None, (
                    "B3 maximum quote age is not configured. "
                    "Unrealized risk cannot be calculated safely."
                )
        else:
            max_age = getattr(
                settings,
                "US_MAX_QUOTE_AGE_SECONDS",
                None
            )

        if (
            isinstance(max_age, bool)
            or not isinstance(max_age, (int, float))
            or max_age <= 0
        ):
            return None, "A valid maximum quote age is not configured."

        try:
            fresh = self.freshness_tracker.is_fresh(
                timestamp,
                max_age,
                now=now
            )
        except (TypeError, ValueError, OverflowError):
            fresh = False

        if not fresh:
            return None, "Quote is stale, future-dated, or invalid."

        return price, None

    def _evaluate_market(self, market, record, quotes, now):
        if not isinstance(record, dict):
            return self._unavailable_market(
                "No validated account record is available."
            )

        config = self.MARKET_CONFIG[market]
        expected_currency = config["currency"]

        try:
            market_date = get_market_date(market, now)
        except (TypeError, ValueError):
            return self._unavailable_market(
                "Could not determine the exchange-local date."
            )

        if record.get("daily_loss_date") != market_date:
            return self._unavailable_market(
                "Daily-loss date is missing or does not match "
                "the current exchange-local date.",
                market_date
            )

        if record.get("currency") != expected_currency:
            return self._unavailable_market(
                "Account currency does not match the market.",
                market_date
            )

        realized_loss = self._to_decimal(
            record.get("daily_loss")
        )

        if realized_loss is None or realized_loss < 0:
            return self._unavailable_market(
                "Realized daily loss is invalid.",
                market_date
            )

        position = record.get("open_position")
        unrealized_profit_loss = Decimal("0")
        estimated_exit_price = None
        estimated_exit_fee = None

        if position is not None:
            if not isinstance(position, dict):
                return self._unavailable_market(
                    "Open-position data is invalid.",
                    market_date
                )

            if (
                position.get("market") != market
                or position.get("currency") != expected_currency
            ):
                return self._unavailable_market(
                    "Open-position market or currency does not match.",
                    market_date
                )

            quantity = self._to_decimal(
                position.get("quantity")
            )
            position_cost = self._to_decimal(
                position.get("cost")
            )

            if (
                quantity is None
                or quantity <= 0
                or position_cost is None
                or position_cost <= 0
            ):
                return self._unavailable_market(
                    "Open-position quantity or cost is invalid.",
                    market_date
                )

            quote = quotes.get(market) if isinstance(
                quotes, dict
            ) else None

            current_price, quote_error = self._validate_quote(
                market,
                quote,
                now
            )

            if quote_error is not None:
                return self._unavailable_market(
                    quote_error,
                    market_date
                )

            fee_rate = getattr(
                settings,
                config["fee_rate"],
                None
            )
            slippage_rate = getattr(
                settings,
                config["slippage_rate"],
                None
            )

            try:
                cost_model = ExecutionCostModel(
                    fee_rate=fee_rate,
                    slippage_rate=slippage_rate
                )

                estimated_exit_price = (
                    cost_model.get_sell_fill_price(current_price)
                )

                estimated_sale_value = (
                    quantity * estimated_exit_price
                )

                estimated_exit_fee = (
                    cost_model.calculate_fee(
                        estimated_sale_value
                    )
                )

                net_sale_proceeds = (
                    estimated_sale_value - estimated_exit_fee
                )

                unrealized_profit_loss = (
                    net_sale_proceeds - position_cost
                )

            except (TypeError, ValueError, InvalidOperation):
                return self._unavailable_market(
                    "Could not calculate estimated exit costs.",
                    market_date
                )

        starting_balance = self._to_decimal(
            getattr(settings, config["starting_balance"], None)
        )

        if starting_balance is None or starting_balance <= 0:
            return self._unavailable_market(
                "Market starting balance is invalid.",
                market_date
            )

        daily_loss_limit = self._to_decimal(
            calculate_daily_loss_limit(starting_balance)
        )

        if daily_loss_limit is None or daily_loss_limit <= 0:
            return self._unavailable_market(
                "Daily-loss limit could not be calculated.",
                market_date
            )

        effective_daily_loss = realized_loss

        if unrealized_profit_loss < 0:
            effective_daily_loss += abs(
                unrealized_profit_loss
            )

        return {
            "status": "CURRENT",
            "message": "Effective daily risk calculated successfully.",
            "risk_calculated": True,
            "market_date": market_date,
            "currency": expected_currency,
            "realized_daily_loss": realized_loss,
            "unrealized_profit_loss": unrealized_profit_loss,
            "effective_daily_loss": effective_daily_loss,
            "daily_loss_limit": daily_loss_limit,
            "limit_reached": (
                effective_daily_loss >= daily_loss_limit
            ),
            "estimated_exit_price": estimated_exit_price,
            "estimated_exit_fee": estimated_exit_fee
        }

    def evaluate(self, quotes=None, now=None):
        """
        Evaluate both markets using read-only account and quote snapshots.
        """

        if quotes is None:
            quotes = {}

        if now is None:
            now = datetime.now(timezone.utc)

        if (
            not isinstance(now, datetime)
            or now.tzinfo is None
            or now.utcoffset() is None
        ):
            return {
                "status": "UNAVAILABLE",
                "message": "A timezone-aware evaluation time is required.",
                "risk_calculated": False,
                "markets": {
                    "US": self._unavailable_market(
                        "Evaluation time is invalid."
                    ),
                    "B3": self._unavailable_market(
                        "Evaluation time is invalid."
                    )
                }
            }

        snapshot = self.snapshot_reader.load_snapshot()

        if not isinstance(snapshot, dict):
            snapshot = {}

        snapshot_status = snapshot.get("status")

        if snapshot_status != "CURRENT":
            status = (
                snapshot_status
                if snapshot_status in ("STALE", "UNAVAILABLE")
                else "UNAVAILABLE"
            )

            message = snapshot.get(
                "message",
                "Account snapshot is not current."
            )

            return {
                "status": status,
                "message": message,
                "risk_calculated": False,
                "markets": {
                    "US": self._unavailable_market(message),
                    "B3": self._unavailable_market(message)
                }
            }

        records = snapshot.get("markets", {})

        if not isinstance(records, dict):
            records = {}

        market_results = {
            market: self._evaluate_market(
                market,
                records.get(market),
                quotes,
                now
            )
            for market in ("US", "B3")
        }

        calculated_count = sum(
            1
            for result in market_results.values()
            if result["risk_calculated"]
        )

        if calculated_count == 2:
            overall_status = "CURRENT"
        elif calculated_count == 1:
            overall_status = "PARTIAL"
        else:
            overall_status = "UNAVAILABLE"

        return {
            "status": overall_status,
            "message": (
                "Risk evaluation completed."
                if calculated_count
                else "No market risk calculation was available."
            ),
            "risk_calculated": calculated_count > 0,
            "markets": market_results
        }
