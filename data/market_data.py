
from decimal import Decimal, InvalidOperation


class MarketData:

    def __init__(self):

        self.prices = {
            "US": [],
            "B3": []
        }

    def add_price(self, market, price):

        if market not in self.prices:
            raise ValueError("Unknown market")

        try:
            price = Decimal(str(price))
        except (InvalidOperation, ValueError, TypeError):
            return False

        if not price.is_finite() or price <= 0:
            return False

        self.prices[market].append(price)

        return True

    def replace_prices(self, market, prices):

        if market not in self.prices:
            raise ValueError("Unknown market")

        if not isinstance(prices, (list, tuple)) or not prices:
            return False

        try:
            validated_prices = [
                Decimal(str(price))
                for price in prices
            ]

        except (InvalidOperation, ValueError, TypeError):
            return False

        if any(
            not price.is_finite() or price <= 0
            for price in validated_prices
        ):
            return False

        self.prices[market] = validated_prices

        return True

    def get_prices(self, market):

        if market not in self.prices:
            raise ValueError("Unknown market")

        return self.prices[market].copy()

    def get_latest_price(self, market):

        prices = self.get_prices(market)

        if not prices:
            return None

        return prices[-1]

    def clear_prices(self, market):

        if market not in self.prices:
            raise ValueError("Unknown market")

        self.prices[market] = []

        return True

