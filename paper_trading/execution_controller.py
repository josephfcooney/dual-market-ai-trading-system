
from decimal import Decimal, InvalidOperation

from config import settings
from data.quote_freshness import QuoteFreshnessTracker


class PaperExecutionController:

    def __init__(self, simulators, clock=None):

        if not isinstance(simulators, dict):
            raise ValueError("Simulators must be supplied as a dictionary")

        self.simulators = simulators
        self.freshness_tracker = QuoteFreshnessTracker()
        self.clock = clock

    def to_decimal(self, value):

        try:
            if isinstance(value, bool):
                return None

            result = Decimal(str(value))

            if not result.is_finite():
                return None

            return result

        except (InvalidOperation, ValueError, TypeError):
            return None

    def reject(self, message):

        return {
            "success": False,
            "action": "REJECTED",
            "message": message
        }

    def validate_quote(self, market, quote):

        if not isinstance(quote, dict):
            return None, "A complete market quote is required"

        if market == "B3":
            return None, "B3 execution is disabled pending real-time data"

        if quote.get("market") != "US":
            return None, "Quote market mismatch"

        if quote.get("symbol") != settings.US_SYMBOL:
            return None, "Unexpected US symbol"

        if quote.get("source") != "Alpaca IEX":
            return None, "Unapproved US market data source"

        if quote.get("feed") != "IEX":
            return None, "Unapproved US market data feed"

        price = self.to_decimal(quote.get("price"))

        if price is None or price <= 0:
            return None, "Invalid market price"

        timestamp = quote.get("timestamp")

        try:
            is_fresh = self.freshness_tracker.is_fresh(
                timestamp,
                settings.US_MAX_QUOTE_AGE_SECONDS,
                now=self.clock() if self.clock else None
            )

        except (ValueError, TypeError, OverflowError):
            return None, "Invalid or unverifiable quote timestamp"

        if not is_fresh:
            return None, "US quote is stale or future-dated"

        try:
            is_new = self.freshness_tracker.is_new_quote(
                market,
                timestamp
            )

        except (ValueError, TypeError, OverflowError):
            return None, "Unable to validate quote sequence"

        if not is_new:
            return None, "Duplicate or older US quote"

        return price, None

    def process_decision(self, market, decision, quote):

        if market not in ("US", "B3"):
            return self.reject("Unknown market")

        if market == "B3":
            return self.reject(
                "B3 execution is disabled pending real-time data"
            )

        if not isinstance(decision, dict):
            return self.reject("Invalid decision")

        if decision.get("market") != market:
            return self.reject("Decision market mismatch")

        signal = decision.get("signal")

        if signal not in ("BUY", "SELL", "WAIT"):
            return self.reject("Invalid trading signal")

        if settings.LIVE_TRADING_ENABLED:
            return self.reject("Live trading is not permitted")

        enabled = settings.US_MARKET_ENABLED
        trading_mode = settings.US_TRADING_MODE

        if not enabled:
            return self.reject("Market is disabled")

        if trading_mode != "PAPER":
            return self.reject(
                "Market is not configured for paper trading"
            )

        simulator = self.simulators.get(market)

        if simulator is None or simulator.market != market:
            return self.reject(
                "No valid simulator for this market"
            )

        price, error = self.validate_quote(market, quote)

        if error is not None:
            return self.reject(error)

        # Manage an existing position before considering a new signal.

        if simulator.open_position is not None:

            management = simulator.manage_open_position(price)

            if not management["success"]:
                return management

            if management.get("action") != "HOLD":

                return {
                    "success": True,
                    "action": "CLOSED",
                    "message": management["message"],
                    "result": management
                }

            # A SELL signal closes an existing long position.

            if signal == "SELL":

                result = simulator.execute_trade("SELL", price)

                return {
                    "success": result["success"],
                    "action": "SIGNAL_EXIT",
                    "message": result["message"],
                    "result": result
                }

            return {
                "success": True,
                "action": "HOLD",
                "message": "Existing position remains open"
            }

        # No position exists. Only BUY can open one.

        if signal == "BUY":

            if not settings.PAPER_EXECUTION_ENABLED:
                return self.reject("Paper execution is disabled")

            result = simulator.execute_trade("BUY", price)

            return {
                "success": result["success"],
                "action": "OPENED" if result["success"] else "REJECTED",
                "message": result["message"],
                "result": result
            }

        return {
            "success": True,
            "action": "WAIT",
            "message": "No position opened"
        }

