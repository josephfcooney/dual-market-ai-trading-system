
import unittest

from decimal import Decimal

from backtesting.performance_analytics import (
    BacktestPerformanceAnalytics
)


class TestBacktestPerformanceAnalytics(unittest.TestCase):

    def setUp(self):

        self.analytics = BacktestPerformanceAnalytics()

    def make_trade(self, result):

        return {
            "net_profit_loss": Decimal(str(result))
        }

    def test_calculates_winning_and_losing_trades(self):

        trades = [
            self.make_trade("10"),
            self.make_trade("-5"),
            self.make_trade("15"),
            self.make_trade("-10")
        ]

        report = self.analytics.analyze(
            Decimal("100"),
            trades
        )

        self.assertEqual(report["total_trades"], 4)
        self.assertEqual(report["winning_trades"], 2)
        self.assertEqual(report["losing_trades"], 2)

        self.assertEqual(
            report["total_net_profit"],
            Decimal("10")
        )

    def test_calculates_win_rate(self):

        trades = [
            self.make_trade("10"),
            self.make_trade("-5"),
            self.make_trade("15"),
            self.make_trade("-10")
        ]

        report = self.analytics.analyze(100, trades)

        self.assertEqual(
            report["win_rate_percent"],
            Decimal("50.00")
        )

    def test_calculates_profit_factor(self):

        trades = [
            self.make_trade("10"),
            self.make_trade("-5"),
            self.make_trade("15"),
            self.make_trade("-10")
        ]

        report = self.analytics.analyze(100, trades)

        self.assertEqual(
            report["profit_factor"],
            Decimal("25") / Decimal("15")
        )

    def test_calculates_average_winning_trade(self):

        trades = [
            self.make_trade("10"),
            self.make_trade("-5"),
            self.make_trade("15"),
            self.make_trade("-10")
        ]

        report = self.analytics.analyze(100, trades)

        self.assertEqual(
            report["average_winning_trade"],
            Decimal("12.5")
        )

    def test_calculates_average_losing_trade(self):

        trades = [
            self.make_trade("10"),
            self.make_trade("-5"),
            self.make_trade("15"),
            self.make_trade("-10")
        ]

        report = self.analytics.analyze(100, trades)

        self.assertEqual(
            report["average_losing_trade"],
            Decimal("-7.5")
        )

    def test_calculates_expectancy(self):

        trades = [
            self.make_trade("10"),
            self.make_trade("-5"),
            self.make_trade("15"),
            self.make_trade("-10")
        ]

        report = self.analytics.analyze(100, trades)

        self.assertEqual(
            report["expectancy_per_trade"],
            Decimal("2.5")
        )

    def test_calculates_maximum_drawdown(self):

        trades = [
            self.make_trade("10"),
            self.make_trade("-5"),
            self.make_trade("15"),
            self.make_trade("-10")
        ]

        report = self.analytics.analyze(100, trades)

        self.assertEqual(
            report["maximum_drawdown"],
            Decimal("10")
        )

        self.assertEqual(
            report["maximum_drawdown_percent"],
            Decimal("10") / Decimal("120") * Decimal("100")
        )

    def test_handles_breakeven_trades(self):

        trades = [
            self.make_trade("10"),
            self.make_trade("0"),
            self.make_trade("-5")
        ]

        report = self.analytics.analyze(100, trades)

        self.assertEqual(report["breakeven_trades"], 1)
        self.assertEqual(report["winning_trades"], 1)
        self.assertEqual(report["losing_trades"], 1)

    def test_profit_factor_is_none_without_losses(self):

        trades = [
            self.make_trade("10"),
            self.make_trade("20")
        ]

        report = self.analytics.analyze(100, trades)

        self.assertIsNone(report["profit_factor"])

    def test_empty_trade_list(self):

        report = self.analytics.analyze(100, [])

        self.assertEqual(report["total_trades"], 0)
        self.assertEqual(report["total_net_profit"], Decimal("0"))
        self.assertEqual(report["expectancy_per_trade"], Decimal("0"))
        self.assertIsNone(report["profit_factor"])

    def test_rejects_zero_starting_balance(self):

        with self.assertRaises(ValueError):

            self.analytics.analyze(0, [])

    def test_rejects_invalid_trade_list(self):

        with self.assertRaises(ValueError):

            self.analytics.analyze(100, "not a list")

    def test_rejects_trade_missing_net_profit_loss(self):

        with self.assertRaisesRegex(
            ValueError,
            "missing net_profit_loss"
        ):

            self.analytics.analyze(
                100,
                [{"entry_price": Decimal("100")}]
            )

    def test_rejects_non_finite_trade_result(self):

        with self.assertRaises(ValueError):

            self.analytics.analyze(
                100,
                [self.make_trade("NaN")]
            )

    def test_calculates_mark_to_market_drawdown(self):

        equity_curve = [
            Decimal("110"),
            Decimal("90"),
            Decimal("105")
        ]

        report = self.analytics.analyze_equity_curve(
            Decimal("100"),
            equity_curve
        )

        self.assertEqual(
            report["maximum_drawdown"],
            Decimal("20")
        )

        self.assertEqual(
            report["maximum_drawdown_percent"],
            Decimal("20") / Decimal("110") * Decimal("100")
        )

    def test_mark_to_market_drawdown_without_losses(self):

        equity_curve = [
            Decimal("100"),
            Decimal("105"),
            Decimal("110")
        ]

        report = self.analytics.analyze_equity_curve(
            Decimal("100"),
            equity_curve
        )

        self.assertEqual(
            report["maximum_drawdown"],
            Decimal("0")
        )

        self.assertEqual(
            report["maximum_drawdown_percent"],
            Decimal("0")
        )

    def test_rejects_invalid_equity_curve(self):

        with self.assertRaises(ValueError):

            self.analytics.analyze_equity_curve(
                Decimal("100"),
                "not a list"
            )


    def test_rejects_non_finite_equity_values(self):

        invalid_values = [
            "NaN",
            "Infinity",
            "-Infinity",
            "not-a-number"
        ]

        for value in invalid_values:

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.analytics.analyze_equity_curve(
                        Decimal("100"),
                        [Decimal("100"), value]
                    )


if __name__ == "__main__":
    unittest.main()

