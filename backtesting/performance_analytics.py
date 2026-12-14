
from decimal import Decimal, InvalidOperation


class BacktestPerformanceAnalytics:

    @staticmethod
    def to_decimal(value, field_name):

        try:
            result = Decimal(str(value))

        except (InvalidOperation, TypeError, ValueError):
            raise ValueError(
                "{} must be a valid number".format(field_name)
            )

        if not result.is_finite():
            raise ValueError(
                "{} must be finite".format(field_name)
            )

        return result

    def analyze(self, starting_balance, trades):

        starting_balance = self.to_decimal(
            starting_balance,
            "starting_balance"
        )

        if starting_balance <= 0:
            raise ValueError(
                "Starting balance must be greater than zero"
            )

        if not isinstance(trades, list):
            raise ValueError(
                "Trades must be provided as a list"
            )

        net_results = []

        for index, trade in enumerate(trades):

            if not isinstance(trade, dict):
                raise ValueError(
                    "Trade {} must be a dictionary".format(index)
                )

            if "net_profit_loss" not in trade:
                raise ValueError(
                    "Trade {} is missing net_profit_loss".format(
                        index
                    )
                )

            net_result = self.to_decimal(
                trade["net_profit_loss"],
                "trade net_profit_loss"
            )

            net_results.append(net_result)

        winning_results = [
            result for result in net_results
            if result > 0
        ]

        losing_results = [
            result for result in net_results
            if result < 0
        ]

        breakeven_trades = sum(
            1 for result in net_results
            if result == 0
        )

        gross_winning_profit = sum(
            winning_results,
            Decimal("0")
        )

        gross_losing_loss = abs(
            sum(
                losing_results,
                Decimal("0")
            )
        )

        total_net_profit = sum(
            net_results,
            Decimal("0")
        )

        total_trades = len(net_results)

        winning_trades = len(winning_results)

        losing_trades = len(losing_results)

        win_rate = Decimal("0")

        if total_trades:

            win_rate = (
                Decimal(winning_trades)
                / Decimal(total_trades)
                * Decimal("100")
            )

        average_winning_trade = Decimal("0")

        if winning_trades:

            average_winning_trade = (
                gross_winning_profit
                / Decimal(winning_trades)
            )

        average_losing_trade = Decimal("0")

        if losing_trades:

            average_losing_trade = (
                sum(losing_results, Decimal("0"))
                / Decimal(losing_trades)
            )

        expectancy = Decimal("0")

        if total_trades:

            expectancy = (
                total_net_profit
                / Decimal(total_trades)
            )

        profit_factor = None

        if gross_losing_loss > 0:

            profit_factor = (
                gross_winning_profit
                / gross_losing_loss
            )

        equity = starting_balance

        peak_equity = starting_balance

        maximum_drawdown = Decimal("0")

        maximum_drawdown_percent = Decimal("0")

        for result in net_results:

            equity += result

            if equity > peak_equity:
                peak_equity = equity

            drawdown = peak_equity - equity

            if drawdown > maximum_drawdown:

                maximum_drawdown = drawdown

                maximum_drawdown_percent = (
                    drawdown
                    / peak_equity
                    * Decimal("100")

                )

        return {
            "starting_balance": starting_balance,
            "total_trades": total_trades,
            "winning_trades": winning_trades,
            "losing_trades": losing_trades,
            "breakeven_trades": breakeven_trades,
            "win_rate_percent": win_rate,
            "gross_winning_profit": gross_winning_profit,
            "gross_losing_loss": gross_losing_loss,
            "total_net_profit": total_net_profit,
            "average_winning_trade": average_winning_trade,
            "average_losing_trade": average_losing_trade,
            "expectancy_per_trade": expectancy,
            "profit_factor": profit_factor,
            "maximum_drawdown": maximum_drawdown,
            "maximum_drawdown_percent": maximum_drawdown_percent,
            "drawdown_method": "CLOSED_TRADE_EQUITY"
        }

    def analyze_equity_curve(self, starting_balance, equity_curve):

        starting_balance = self.to_decimal(
            starting_balance,
            "starting_balance"
        )

        if starting_balance <= 0:
            raise ValueError(
                "Starting balance must be greater than zero"
            )

        if not isinstance(equity_curve, list):
            raise ValueError(
                "Equity curve must be provided as a list"
            )

        equity_values = []

        for index, value in enumerate(equity_curve):

            equity = self.to_decimal(
                value,
                "equity value {}".format(index)
            )

            equity_values.append(equity)

        peak_equity = starting_balance

        maximum_drawdown = Decimal("0")

        maximum_drawdown_percent = Decimal("0")

        for equity in equity_values:

            if equity > peak_equity:
                peak_equity = equity

            drawdown = peak_equity - equity

            if drawdown > maximum_drawdown:

                maximum_drawdown = drawdown

                maximum_drawdown_percent = (
                    drawdown
                    / peak_equity
                    * Decimal("100")
                )

        return {
            "maximum_drawdown": maximum_drawdown,
            "maximum_drawdown_percent": maximum_drawdown_percent,
            "drawdown_method": "MARK_TO_MARKET_EQUITY"
        }

