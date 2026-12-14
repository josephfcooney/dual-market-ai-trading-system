class CandleTracker:

    def __init__(self):

        self.last_processed_timestamp = None

    def is_new_candle(self, timestamp):

        if timestamp is None:
            raise ValueError(
                "Candle timestamp cannot be None"
            )

        if not hasattr(timestamp, "tzinfo"):
            raise ValueError(
                "Candle timestamp must be a datetime"
            )

        if (
            timestamp.tzinfo is None
            or timestamp.utcoffset() is None
        ):
            raise ValueError(
                "Candle timestamp must include timezone information"
            )

        if self.last_processed_timestamp is None:
            return True

        if timestamp < self.last_processed_timestamp:
            raise ValueError(
                "Received candle older than last processed candle"
            )

        return timestamp > self.last_processed_timestamp

    def mark_processed(self, timestamp):

        if not self.is_new_candle(timestamp):
            raise ValueError(
                "Candle has already been processed"
            )

        self.last_processed_timestamp = timestamp

