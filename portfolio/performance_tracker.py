
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation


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


class PerformanceTracker:

    def summarize_trades(self, market, trades):

        now = datetime.now().astimezone()

        today = now.date()

        week_start = today - timedelta(days=today.weekday())

        month_start = today.replace(day=1)

        valid_trades = []

        for trade in trades:

            if trade.get("market") != market:
                continue

            try:
                timestamp = datetime.fromisoformat(
                    trade["timestamp"]
                )

                if timestamp.tzinfo is None:
                    continue

                profit_loss = to_decimal(
                    trade.get("profit_loss")
                )

                if profit_loss is None:
                    continue

                valid_trades.append({
                    "timestamp": timestamp,
                    "profit_loss": profit_loss
                })

            except (KeyError, ValueError, TypeError):
                continue

        daily_trades = [
            trade for trade in valid_trades
            if trade["timestamp"].astimezone(now.tzinfo).date() == today
        ]

        weekly_trades = [
            trade for trade in valid_trades
            if trade["timestamp"].astimezone(now.tzinfo).date() >= week_start
            and trade["timestamp"].astimezone(now.tzinfo).date() <= today
        ]

        monthly_trades = [
            trade for trade in valid_trades
            if trade["timestamp"].astimezone(now.tzinfo).date() >= month_start
            and trade["timestamp"].astimezone(now.tzinfo).date() <= today
        ]

        total_profit_loss = sum(
            (trade["profit_loss"] for trade in valid_trades),
            Decimal("0")
        )

        winning_trades = sum(
            1 for trade in valid_trades
            if trade["profit_loss"] > 0
        )

        losing_trades = sum(
            1 for trade in valid_trades
            if trade["profit_loss"] < 0
        )

        total_trades = len(valid_trades)

        win_rate = Decimal("0")

        if total_trades > 0:
            win_rate = (
                Decimal(winning_trades)
                / Decimal(total_trades)
            ) * Decimal("100")

        return {
            "market": market,
            "currency": "USD" if market == "US" else "BRL",
            "daily_trades": len(daily_trades),
            "weekly_trades": len(weekly_trades),
            "monthly_trades": len(monthly_trades),
            "total_trades": total_trades,
            "winning_trades": winning_trades,
            "losing_trades": losing_trades,
            "win_rate_percent": win_rate,
            "total_realized_profit_loss": total_profit_loss
        }

    def get_full_report(self, us_trades, b3_trades):

        return {
            "US": self.summarize_trades("US", us_trades),
            "B3": self.summarize_trades("B3", b3_trades)
        }
