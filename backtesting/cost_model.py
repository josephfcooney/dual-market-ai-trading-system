
from decimal import Decimal, InvalidOperation


class ExecutionCostModel:

    def __init__(
        self,
        fee_rate=Decimal("0"),
        slippage_rate=Decimal("0")
    ):

        self.fee_rate = self.to_decimal(
            fee_rate,
            "Invalid fee rate."
        )

        self.slippage_rate = self.to_decimal(
            slippage_rate,
            "Invalid slippage rate."
        )

        if not Decimal("0") <= self.fee_rate < Decimal("1"):
            raise ValueError("Fee rate must be between 0 and 1.")

        if not Decimal("0") <= self.slippage_rate < Decimal("1"):
            raise ValueError(
                "Slippage rate must be between 0 and 1."
            )

    def to_decimal(self, value, error_message):

        try:

            if isinstance(value, bool):
                raise ValueError()

            result = Decimal(str(value))

            if not result.is_finite():
                raise ValueError()

            return result

        except (
            InvalidOperation,
            ValueError,
            TypeError
        ):

            raise ValueError(error_message)

    def validate_positive(self, value, error_message):

        result = self.to_decimal(value, error_message)

        if result <= 0:
            raise ValueError(error_message)

        return result

    def get_buy_fill_price(self, reference_price):

        price = self.validate_positive(
            reference_price,
            "Invalid reference price."
        )

        return price * (
            Decimal("1") + self.slippage_rate
        )

    def get_sell_fill_price(self, reference_price):

        price = self.validate_positive(
            reference_price,
            "Invalid reference price."
        )

        return price * (
            Decimal("1") - self.slippage_rate
        )

    def calculate_fee(self, notional_value):

        notional = self.validate_positive(
            notional_value,
            "Invalid transaction value."
        )

        return notional * self.fee_rate

