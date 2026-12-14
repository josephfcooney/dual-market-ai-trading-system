
from decimal import Decimal, InvalidOperation

from config import settings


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


def calculate_position_risk(balance):
    balance = to_decimal(balance)

    if balance is None or balance <= 0:
        return Decimal("0")

    risk_percentage = to_decimal(settings.RISK_PER_TRADE)

    if (
        risk_percentage is None
        or risk_percentage <= 0
        or risk_percentage > 1
    ):
        return Decimal("0")

    return balance * risk_percentage


def calculate_position_size(balance, stop_loss_percent):
    balance = to_decimal(balance)
    stop_loss_percent = to_decimal(stop_loss_percent)

    if balance is None or balance <= 0:
        return Decimal("0")

    if (
        stop_loss_percent is None
        or stop_loss_percent <= 0
        or stop_loss_percent > 1
    ):
        return Decimal("0")

    risk_amount = calculate_position_risk(balance)

    if risk_amount <= 0:
        return Decimal("0")

    exposure_percentage = to_decimal(
        settings.MAX_POSITION_EXPOSURE
    )

    if (
        exposure_percentage is None
        or exposure_percentage <= 0
        or exposure_percentage > 1
    ):
        return Decimal("0")

    risk_based_size = risk_amount / stop_loss_percent

    maximum_exposure = balance * exposure_percentage

    return min(risk_based_size, maximum_exposure)


def calculate_daily_loss_limit(starting_balance):
    starting_balance = to_decimal(starting_balance)

    if starting_balance is None or starting_balance <= 0:
        return Decimal("0")

    max_daily_loss = to_decimal(settings.MAX_DAILY_LOSS)

    if (
        max_daily_loss is None
        or max_daily_loss <= 0
        or max_daily_loss > 1
    ):
        return Decimal("0")

    return starting_balance * max_daily_loss


def check_trade_allowed(market, starting_balance, daily_loss):
    starting_balance = to_decimal(starting_balance)
    daily_loss = to_decimal(daily_loss)

    if settings.EMERGENCY_STOP:
        return False, "GLOBAL EMERGENCY STOP ACTIVE"

    if starting_balance is None or starting_balance <= 0:
        return False, "INVALID ACCOUNT BALANCE"

    if daily_loss is None or daily_loss < 0:
        return False, "INVALID DAILY LOSS VALUE"

    if market == "US" and not settings.US_MARKET_ENABLED:
        return False, "US MARKET DISABLED"

    if market == "B3" and not settings.B3_MARKET_ENABLED:
        return False, "B3 MARKET DISABLED"

    if market not in ("US", "B3"):
        return False, "UNKNOWN MARKET"

    daily_loss_limit = calculate_daily_loss_limit(starting_balance)

    if daily_loss_limit <= 0:
        return False, "INVALID DAILY LOSS LIMIT"

    if daily_loss >= daily_loss_limit:
        return False, "DAILY LOSS LIMIT REACHED"

    if settings.LIVE_TRADING_ENABLED:
        return False, "LIVE TRADING NOT IMPLEMENTED"

    return True, "TRADE APPROVED FOR PAPER TESTING"

