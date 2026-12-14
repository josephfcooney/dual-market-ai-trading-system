from datetime import datetime

import pytz


MARKET_TIMEZONES = {
    "US": "America/New_York",
    "B3": "America/Sao_Paulo"
}


def get_market_timezone(market):
    if not isinstance(market, str) or market not in MARKET_TIMEZONES:
        raise ValueError("Unsupported market")

    return pytz.timezone(MARKET_TIMEZONES[market])


def get_market_date(market, timestamp=None):
    market_timezone = get_market_timezone(market)

    if timestamp is None:
        timestamp = datetime.now(pytz.utc)

    if not isinstance(timestamp, datetime):
        raise ValueError("Timestamp must be a datetime")

    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("Timestamp must include timezone information")

    return timestamp.astimezone(market_timezone).date().isoformat()
