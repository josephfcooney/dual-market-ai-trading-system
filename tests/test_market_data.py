
import unittest
from decimal import Decimal

from data.market_data import MarketData


class TestMarketData(unittest.TestCase):

    def setUp(self):
        self.market_data = MarketData()

    def test_valid_prices_replace_existing_prices(self):
        self.market_data.add_price("US", 100)
        self.market_data.add_price("US", 101)

        result = self.market_data.replace_prices(
            "US",
            [110, 111, 112]
        )

        self.assertTrue(result)
        self.assertEqual(
            self.market_data.get_prices("US"),
            [
                Decimal("110"),
                Decimal("111"),
                Decimal("112")
            ]
        )

    def test_invalid_batch_preserves_existing_prices(self):
        self.market_data.add_price("US", 100)

        result = self.market_data.replace_prices(
            "US",
            [110, "invalid", 120]
        )

        self.assertFalse(result)
        self.assertEqual(
            self.market_data.get_prices("US"),
            [Decimal("100")]
        )

    def test_zero_price_is_rejected(self):
        self.assertFalse(
            self.market_data.replace_prices("US", [100, 0])
        )

    def test_negative_price_is_rejected(self):
        self.assertFalse(
            self.market_data.replace_prices("US", [100, -5])
        )

    def test_nan_price_is_rejected(self):
        self.assertFalse(
            self.market_data.replace_prices("US", [100, "NaN"])
        )

    def test_infinite_price_is_rejected(self):
        self.assertFalse(
            self.market_data.replace_prices("US", [100, "Infinity"])
        )

    def test_empty_batch_is_rejected(self):
        self.assertFalse(
            self.market_data.replace_prices("US", [])
        )

    def test_non_list_batch_is_rejected(self):
        self.assertFalse(
            self.market_data.replace_prices("US", 100)
        )

    def test_us_and_b3_prices_remain_separate(self):
        self.market_data.replace_prices("US", [100, 101])
        self.market_data.replace_prices("B3", [50, 51])

        self.market_data.replace_prices("US", [110, 111])

        self.assertEqual(
            self.market_data.get_prices("US"),
            [Decimal("110"), Decimal("111")]
        )

        self.assertEqual(
            self.market_data.get_prices("B3"),
            [Decimal("50"), Decimal("51")]
        )

    def test_add_price_still_appends_prices(self):
        self.market_data.add_price("US", 100)
        self.market_data.add_price("US", 101)

        self.assertEqual(
            self.market_data.get_prices("US"),
            [Decimal("100"), Decimal("101")]
        )


if __name__ == "__main__":
    unittest.main()

