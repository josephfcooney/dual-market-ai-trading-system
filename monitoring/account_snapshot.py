
import json
import os

from datetime import datetime
from decimal import Decimal, InvalidOperation


PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

ACCOUNT_STATE_FILE = os.path.join(
    PROJECT_ROOT,
    "logs",
    "account_state.json"
)

STALE_AFTER_SECONDS = 24 * 60 * 60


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


class AccountSnapshotReader:

    def __init__(
        self,
        account_state_file=ACCOUNT_STATE_FILE,
        stale_after_seconds=STALE_AFTER_SECONDS
    ):

        if (
            isinstance(stale_after_seconds, bool)
            or not isinstance(stale_after_seconds, (int, float))
            or stale_after_seconds < 0
        ):
            raise ValueError("Invalid stale threshold")

        self.account_state_file = account_state_file
        self.stale_after_seconds = stale_after_seconds

    def unavailable(self, message):

        return {
            "status": "UNAVAILABLE",
            "message": message,
            "modified_at": None,
            "age_seconds": None,
            "markets": {
                "US": None,
                "B3": None
            }
        }


    def validate_market_record(self, market, record):

        if record is None:
            return None

        if not isinstance(record, dict):
            raise ValueError(
                "Invalid account record for " + market
            )

        if not all(
            key in record
            for key in (
                "balance",
                "daily_loss",
                "open_position"
            )
        ):
            raise ValueError(
                "Incomplete account record for " + market
            )

        balance = to_decimal(record["balance"])
        daily_loss = to_decimal(record["daily_loss"])
        daily_loss_date = record.get("daily_loss_date")

        if balance is None or balance < 0:
            raise ValueError(
                "Invalid account balance for " + market
            )

        if daily_loss is None or daily_loss < 0:
            raise ValueError(
                "Invalid daily loss for " + market
            )

        if daily_loss_date is not None:
            try:
                parsed_date = datetime.strptime(
                    daily_loss_date,
                    "%Y-%m-%d"
                )

                if parsed_date.strftime("%Y-%m-%d") != daily_loss_date:
                    raise ValueError("Invalid date format")

            except (TypeError, ValueError):
                raise ValueError(
                    "Invalid daily loss date for " + market
                )

        position_data = record["open_position"]
        position = None

        if position_data is not None:

            if not isinstance(position_data, dict):
                raise ValueError("Invalid position structure")

            expected_currency = (
                "USD" if market == "US" else "BRL"
            )

            if (
                position_data.get("market") != market
                or position_data.get("currency") != expected_currency
            ):
                raise ValueError(
                    "Position market or currency mismatch"
                )

            entry_price = to_decimal(
                position_data.get("entry_price")
            )

            quantity = to_decimal(
                position_data.get("quantity")
            )

            cost = to_decimal(
                position_data.get("cost")
            )

            if (
                entry_price is None or entry_price <= 0
                or quantity is None or quantity <= 0
                or cost is None or cost <= 0
            ):
                raise ValueError("Invalid saved position values")

            position = {
                "market": market,
                "currency": expected_currency,
                "entry_price": entry_price,
                "quantity": quantity,
                "cost": cost
            }

        return {
            "market": market,
            "currency": "USD" if market == "US" else "BRL",
            "balance": balance,
            "daily_loss": daily_loss,
            "daily_loss_date": daily_loss_date,
            "open_position": position
        }

    def load_snapshot(self, now=None):

        try:

            modified_timestamp = os.path.getmtime(
                self.account_state_file
            )

            with open(
                self.account_state_file,
                "r"
            ) as account_file:

                saved_state = json.load(account_file)

        except FileNotFoundError:

            return self.unavailable(
                "Account state file does not exist"
            )

        except (OSError, json.JSONDecodeError):

            return self.unavailable(
                "Account state file could not be read"
            )

        if not isinstance(saved_state, dict):

            return self.unavailable(
                "Invalid account state structure"
            )

        if not all(
            market in saved_state
            for market in ("US", "B3")
        ):

            return self.unavailable(
                "Account state is missing a market"
            )

        try:

            markets = {
                "US": self.validate_market_record(
                    "US",
                    saved_state["US"]
                ),
                "B3": self.validate_market_record(
                    "B3",
                    saved_state["B3"]
                )
            }

        except ValueError as error:

            return self.unavailable(str(error))

        modified_at = datetime.fromtimestamp(
            modified_timestamp
        )

        if now is None:
            now = datetime.now()

        age_seconds = (
            now - modified_at
        ).total_seconds()

        if age_seconds < 0:

            return self.unavailable(
                "Account snapshot timestamp is in the future"
            )

        status = (
            "STALE"
            if age_seconds > self.stale_after_seconds
            else "CURRENT"
        )

        return {
            "status": status,
            "message": (
                "Last saved account snapshot"
                if status == "STALE"
                else "Account snapshot within freshness limit"
            ),
            "modified_at": modified_at,
            "age_seconds": age_seconds,
            "markets": markets
        }
