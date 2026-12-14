
import unittest
from decimal import Decimal
from unittest.mock import patch

from risk_management.risk_manager import (
    to_decimal,
    calculate_position_risk,
    calculate_position_size,
    calculate_daily_loss_limit,
    check_trade_allowed
)


class TestRiskManager(unittest.TestCase):

    def test_position_risk_is_one_percent(self):
        result = calculate_position_risk(Decimal("100"))

        self.assertEqual(result, Decimal("1.00"))

    def test_position_size_respects_twenty_five_percent_cap(self):
        result = calculate_position_size(
            Decimal("100"),
            Decimal("0.01")
        )

        self.assertEqual(result, Decimal("25.00"))

    def test_position_size_uses_risk_based_amount_when_lower(self):
        result = calculate_position_size(
            Decimal("100"),
            Decimal("0.05")
        )

        self.assertEqual(result, Decimal("20"))

    def test_position_size_with_larger_exposure_cap(self):
        with patch(
            "risk_management.risk_manager.settings.MAX_POSITION_EXPOSURE",
            Decimal("0.50")
        ):
            result = calculate_position_size(
                Decimal("100"),
                Decimal("0.01")
            )

        self.assertEqual(result, Decimal("50.00"))

    def test_invalid_balance_returns_zero(self):
        for balance in (
            0,
            -100,
            "invalid",
            True
        ):
            with self.subTest(balance=balance):
                self.assertEqual(
                    calculate_position_size(balance, "0.01"),
                    Decimal("0")
                )

    def test_invalid_stop_loss_returns_zero(self):
        for stop_loss in (
            0,
            -0.01,
            1.01,
            "invalid",
            True
        ):
            with self.subTest(stop_loss=stop_loss):
                self.assertEqual(
                    calculate_position_size(100, stop_loss),
                    Decimal("0")
                )

    def test_invalid_exposure_setting_returns_zero(self):
        with patch(
            "risk_management.risk_manager.settings.MAX_POSITION_EXPOSURE",
            Decimal("0")
        ):
            result = calculate_position_size(100, "0.01")

        self.assertEqual(result, Decimal("0"))

    def test_invalid_risk_percentage_returns_zero(self):
        with patch(
            "risk_management.risk_manager.settings.RISK_PER_TRADE",
            Decimal("1.5")
        ):
            result = calculate_position_size(100, "0.01")

        self.assertEqual(result, Decimal("0"))

    def test_daily_loss_limit_is_three_percent(self):
        result = calculate_daily_loss_limit(Decimal("100"))

        self.assertEqual(result, Decimal("3.00"))

    def test_daily_loss_limit_blocks_trade(self):
        allowed, message = check_trade_allowed(
            "US",
            Decimal("100"),
            Decimal("3")
        )

        self.assertFalse(allowed)
        self.assertEqual(message, "DAILY LOSS LIMIT REACHED")

    def test_emergency_stop_blocks_trade(self):

        with patch(
            "risk_management.risk_manager.settings.EMERGENCY_STOP",
            True
        ):
            allowed, message = check_trade_allowed(
                "US",
                Decimal("100"),
                Decimal("0")
            )

        self.assertFalse(allowed)
        self.assertEqual(message, "GLOBAL EMERGENCY STOP ACTIVE")

    def test_disabled_us_market_blocks_trade(self):

        with patch(
            "risk_management.risk_manager.settings.US_MARKET_ENABLED",
            False
        ):
            allowed, message = check_trade_allowed(
                "US",
                Decimal("100"),
                Decimal("0")
            )

        self.assertFalse(allowed)

        self.assertEqual(
            message,
            "US MARKET DISABLED"
        )

    def test_disabled_b3_market_blocks_trade(self):

        with patch(
            "risk_management.risk_manager.settings.B3_MARKET_ENABLED",
            False
        ):
            allowed, message = check_trade_allowed(
                "B3",
                Decimal("100"),
                Decimal("0")
            )

        self.assertFalse(allowed)

        self.assertEqual(
            message,
            "B3 MARKET DISABLED"
        )

        self.assertFalse(allowed)

        self.assertEqual(
            message,
            "US MARKET DISABLED"
        )

        self.assertFalse(allowed)
        self.assertEqual(message, "GLOBAL EMERGENCY STOP ACTIVE")

    def test_disabled_b3_market_blocks_trade(self):

        with patch(
            "risk_management.risk_manager.settings.B3_MARKET_ENABLED",
            False
        ):
            allowed, message = check_trade_allowed(
                "B3",
                Decimal("100"),
                Decimal("0")
            )

        self.assertFalse(allowed)

        self.assertEqual(
            message,
            "B3 MARKET DISABLED"
        )

    def test_invalid_daily_loss_blocks_trade(self):

        for daily_loss in (
            Decimal("-0.01"),
            "invalid",
            True,
            float("nan")
        ):
            with self.subTest(daily_loss=daily_loss):

                allowed, message = check_trade_allowed(
                    "US",
                    Decimal("100"),
                    daily_loss
                )

                self.assertFalse(allowed)

                self.assertEqual(
                    message,
                    "INVALID DAILY LOSS VALUE"
                )

    def test_invalid_starting_balance_blocks_trade(self):

        for balance in (
            Decimal("0"),
            Decimal("-100"),
            "invalid",
            True,
            float("nan")
        ):
            with self.subTest(balance=balance):

                allowed, message = check_trade_allowed(
                    "US",
                    balance,
                    Decimal("0")
                )

                self.assertFalse(allowed)

                self.assertEqual(
                    message,
                    "INVALID ACCOUNT BALANCE"
                )

    def test_live_trading_is_blocked(self):

        with patch(
            "risk_management.risk_manager.settings.LIVE_TRADING_ENABLED",
            True
        ):
            allowed, message = check_trade_allowed(
                "US",
                Decimal("100"),
                Decimal("0")
            )

        self.assertFalse(allowed)

        self.assertEqual(
            message,
            "LIVE TRADING NOT IMPLEMENTED"
        )

    def test_invalid_decimal_is_rejected(self):
        self.assertIsNone(to_decimal("invalid"))
        self.assertIsNone(to_decimal(float("nan")))
        self.assertIsNone(to_decimal(True))


if __name__ == "__main__":
    unittest.main()

