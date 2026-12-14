
import unittest
from decimal import Decimal

from backtesting.cost_model import ExecutionCostModel


class TestExecutionCostModel(unittest.TestCase):

    def test_default_costs_are_zero(self):

        model = ExecutionCostModel()

        self.assertEqual(
            model.fee_rate,
            Decimal("0")
        )

        self.assertEqual(
            model.slippage_rate,
            Decimal("0")
        )

    def test_buy_slippage(self):

        model = ExecutionCostModel(
            slippage_rate=Decimal("0.0005")
        )

        result = model.get_buy_fill_price("100")

        self.assertEqual(
            result,
            Decimal("100.0500")
        )

    def test_sell_slippage(self):

        model = ExecutionCostModel(
            slippage_rate=Decimal("0.0005")
        )

        result = model.get_sell_fill_price("100")

        self.assertEqual(
            result,
            Decimal("99.9500")
        )

    def test_transaction_fee(self):

        model = ExecutionCostModel(
            fee_rate=Decimal("0.001")
        )

        result = model.calculate_fee("100")

        self.assertEqual(
            result,
            Decimal("0.100")
        )

    def test_invalid_fee_rate_is_rejected(self):

        with self.assertRaises(ValueError):

            ExecutionCostModel(fee_rate="-0.01")

    def test_fee_rate_of_one_is_rejected(self):

        with self.assertRaises(ValueError):

            ExecutionCostModel(fee_rate="1")

    def test_invalid_slippage_is_rejected(self):

        with self.assertRaises(ValueError):

            ExecutionCostModel(slippage_rate="invalid")

    def test_negative_reference_price_is_rejected(self):

        model = ExecutionCostModel()

        with self.assertRaises(ValueError):

            model.get_buy_fill_price("-100")


if __name__ == "__main__":
    unittest.main()

