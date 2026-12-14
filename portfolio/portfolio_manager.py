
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


class PortfolioManager:

    def __init__(self, us_starting_balance, b3_starting_balance):

        self.us_starting_balance = to_decimal(us_starting_balance)
        self.b3_starting_balance = to_decimal(b3_starting_balance)

        if self.us_starting_balance is None or self.us_starting_balance <= 0:
            raise ValueError("Invalid US starting balance")

        if self.b3_starting_balance is None or self.b3_starting_balance <= 0:
            raise ValueError("Invalid B3 starting balance")

        self.us_balance = self.us_starting_balance
        self.b3_balance = self.b3_starting_balance

    def update_balances(self, us_balance, b3_balance):

        us_balance = to_decimal(us_balance)
        b3_balance = to_decimal(b3_balance)

        if us_balance is None or us_balance < 0:
            raise ValueError("Invalid US balance")

        if b3_balance is None or b3_balance < 0:
            raise ValueError("Invalid B3 balance")

        self.us_balance = us_balance
        self.b3_balance = b3_balance

    def calculate_market_equity(self, market, position):

        if market == "US":
            cash = self.us_balance
            currency = "USD"

        elif market == "B3":
            cash = self.b3_balance
            currency = "BRL"

        else:
            raise ValueError("Unknown market")

        if position is None:
            position_value = Decimal("0")
            unrealized_profit_loss = Decimal("0")

        else:
            quantity = to_decimal(position.get("quantity"))
            cost = to_decimal(position.get("cost"))
            entry_price = to_decimal(position.get("entry_price"))

            if quantity is None or quantity <= 0:
                raise ValueError("Invalid position quantity")

            if cost is None or cost <= 0:
                raise ValueError("Invalid position cost")

            if entry_price is None or entry_price <= 0:
                raise ValueError("Invalid entry price")

            current_price = to_decimal(position.get("current_price"))

            if current_price is None or current_price <= 0:
                raise ValueError("Invalid current price")

            position_value = quantity * current_price
            unrealized_profit_loss = position_value - cost

        return {
            "market": market,
            "cash_balance": cash,
            "position_value": position_value,
            "unrealized_profit_loss": unrealized_profit_loss,
            "total_equity": cash + position_value,
            "currency": currency
        }

    def get_full_portfolio_status(self, us_position, b3_position):

        us_equity = self.calculate_market_equity(
            "US",
            us_position
        )

        b3_equity = self.calculate_market_equity(
            "B3",
            b3_position
        )

        return {
            "US": us_equity,
            "B3": b3_equity
        }

    def get_portfolio_status(self, us_position=None, b3_position=None):

        us_equity = self.calculate_market_equity(
            "US",
            us_position
        )

        b3_equity = self.calculate_market_equity(
            "B3",
            b3_position
        )

        return {
            "US": us_equity,
            "B3": b3_equity
        }

