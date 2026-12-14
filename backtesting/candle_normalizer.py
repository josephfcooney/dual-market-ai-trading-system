
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation


class HistoricalCandleNormalizer:

    SUPPORTED_MARKETS = ("US", "B3")

    def to_decimal(self, value, field_name):

        if isinstance(value, bool):
            raise ValueError(
                "Invalid candle {}".format(field_name)
            )

        try:
            result = Decimal(str(value))

        except (InvalidOperation, TypeError, ValueError):

            raise ValueError(
                "Invalid candle {}".format(field_name)
            )

        if not result.is_finite():
            raise ValueError(
                "Invalid candle {}".format(field_name)
            )

        return result

    def normalize_timestamp(self, market, bar):

        if market == "US":

            timestamp = bar.get("timestamp")

            if (
                not isinstance(timestamp, datetime)
                or timestamp.tzinfo is None
                or timestamp.utcoffset() is None
            ):
                raise ValueError(
                    "US candle must have a timezone-aware timestamp"
                )

            return timestamp.astimezone(timezone.utc)

        if market == "B3":

            timestamp_ms = bar.get("timestamp_ms")

            if (
                isinstance(timestamp_ms, bool)
                or not isinstance(timestamp_ms, int)
                or timestamp_ms <= 0
            ):
                raise ValueError(
                    "B3 candle must have a valid timestamp_ms"
                )


            try:
                return (
                    datetime(1970, 1, 1, tzinfo=timezone.utc)
                    + timedelta(milliseconds=timestamp_ms)
                )

            except (OverflowError, ValueError):
                raise ValueError(
                    "B3 candle timestamp is outside the supported range"
                )

        raise ValueError("Unsupported market")

    def normalize_bar(self, market, bar):

        if market not in self.SUPPORTED_MARKETS:
            raise ValueError("Unsupported market")

        if not isinstance(bar, dict):
            raise ValueError("Candle must be a dictionary")

        if (
            "market" in bar
            and bar["market"] != market
        ):
            raise ValueError(
                "Candle market does not match requested market"
            )

        timestamp = self.normalize_timestamp(
            market,
            bar
        )

        open_price = self.to_decimal(
            bar.get("open"),
            "opening price"
        )

        high_price = self.to_decimal(
            bar.get("high"),
            "high price"
        )

        low_price = self.to_decimal(
            bar.get("low"),
            "low price"
        )

        close_price = self.to_decimal(
            bar.get("close"),
            "closing price"
        )

        volume = self.to_decimal(
            bar.get("volume"),
            "volume"
        )

        if (
            open_price <= 0
            or high_price <= 0
            or low_price <= 0
            or close_price <= 0
            or volume < 0
        ):
            raise ValueError(
                "Candle contains a non-positive price "
                "or negative volume"
            )

        if (
            low_price > high_price
            or low_price > open_price
            or low_price > close_price
            or high_price < open_price
            or high_price < close_price
        ):
            raise ValueError(
                "Candle contains inconsistent OHLC prices"
            )

        return {
            "market": market,
            "timestamp": timestamp,
            "open": open_price,
            "high": high_price,
            "low": low_price,
            "close": close_price,
            "volume": volume
        }

    def normalize_bars(self, market, bars):

        if not isinstance(bars, list):
            raise ValueError("Historical candles must be a list")

        normalized = []

        for bar in bars:

            normalized_bar = self.normalize_bar(
                market,
                bar
            )

            if normalized:

                previous_timestamp = normalized[-1]["timestamp"]

                if (
                    normalized_bar["timestamp"]
                    <= previous_timestamp
                ):
                    raise ValueError(
                        "Duplicate or unordered candle timestamps"
                    )

            normalized.append(normalized_bar)

        return normalized

