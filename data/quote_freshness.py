
from datetime import datetime, timezone


class QuoteFreshnessTracker:

    def __init__(self):
        self.last_timestamps = {}

    def parse_timestamp(self, timestamp):

        if isinstance(timestamp, bool):
            raise ValueError("Invalid quote timestamp")

        if isinstance(timestamp, (int, float)):
            try:
                return datetime.fromtimestamp(
                    timestamp,
                    tz=timezone.utc
                )
            except (ValueError, OverflowError, OSError):
                raise ValueError("Invalid quote timestamp")

        if not isinstance(timestamp, str):
            raise ValueError("Invalid quote timestamp")

        timestamp = timestamp.strip()

        if not timestamp:
            raise ValueError("Quote timestamp cannot be empty")

        try:
            # Support Unix timestamps supplied as strings.
            if timestamp.replace(".", "", 1).isdigit():
                return datetime.fromtimestamp(
                    float(timestamp),
                    tz=timezone.utc
                )

            # Support ISO timestamps ending in Z.
            if timestamp.endswith("Z"):
                timestamp = timestamp[:-1] + "+00:00"

            parsed = datetime.fromisoformat(timestamp)

        except (ValueError, OverflowError, OSError):
            raise ValueError("Invalid quote timestamp")

        if parsed.tzinfo is None:
            raise ValueError(
                "Quote timestamp must include a timezone"
            )

        return parsed.astimezone(timezone.utc)

    def is_quote_new(self, market, timestamp):

        if not isinstance(market, str) or not market.strip():
            raise ValueError("Market cannot be empty")

        market = market.strip().upper()
        parsed = self.parse_timestamp(timestamp)

        previous = self.last_timestamps.get(market)

        if previous is not None and parsed <= previous:
            return False

        return True

    def record_quote(self, market, timestamp):

        if not isinstance(market, str) or not market.strip():
            raise ValueError("Market cannot be empty")

        market = market.strip().upper()
        parsed = self.parse_timestamp(timestamp)

        previous = self.last_timestamps.get(market)

        if previous is not None and parsed <= previous:
            raise ValueError("Quote timestamp is not newer")

        self.last_timestamps[market] = parsed

    def is_new_quote(self, market, timestamp):

        if not self.is_quote_new(market, timestamp):
            return False

        self.record_quote(market, timestamp)

        return True

    def get_age_seconds(self, timestamp, now=None):

        parsed = self.parse_timestamp(timestamp)

        if now is None:
            now = datetime.now(timezone.utc)

        if not isinstance(now, datetime):
            raise ValueError("Current time must be a datetime")

        if now.tzinfo is None:
            raise ValueError("Current time must include a timezone")

        now = now.astimezone(timezone.utc)

        return (now - parsed).total_seconds()

    def is_fresh(self, timestamp, max_age_seconds, now=None):

        if (
            isinstance(max_age_seconds, bool)
            or not isinstance(max_age_seconds, (int, float))
            or max_age_seconds <= 0
        ):
            raise ValueError("Maximum quote age must be positive")

        age = self.get_age_seconds(timestamp, now)

        return 0 <= age <= max_age_seconds

