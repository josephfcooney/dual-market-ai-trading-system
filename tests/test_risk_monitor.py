import unittest
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from unittest.mock import Mock, patch

from monitoring.risk_monitor import RiskMonitor

class TestRiskMonitor(unittest.TestCase):

    def setUp(self):

        self.snapshot_reader = Mock()

        self.monitor = RiskMonitor(
            snapshot_reader=self.snapshot_reader
        )

    def test_unavailable_snapshot_prevents_risk_calculation(self):

        self.snapshot_reader.load_snapshot.return_value = {
            "status": "UNAVAILABLE",
            "message": "Account state file could not be read",
            "modified_at": None,
            "age_seconds": None,
            "markets": {
                "US": None,
                "B3": None
            }
        }

        result = self.monitor.evaluate(quotes={})

        self.assertEqual(
            result["status"],
            "UNAVAILABLE"
        )

        self.assertFalse(
            result["risk_calculated"]
        )

        self.assertEqual(
            self.snapshot_reader.load_snapshot.call_count,
            1
        )

    def test_stale_snapshot_prevents_risk_calculation(self):

        self.snapshot_reader.load_snapshot.return_value = {
            "status": "STALE",
            "message": "Account snapshot is too old",
            "modified_at": None,
            "age_seconds": 90000,
            "markets": {
                "US": None,
                "B3": None
            }
        }

        result = self.monitor.evaluate(quotes={})

        self.assertEqual(
            result["status"],
            "STALE"
        )

        self.assertFalse(
            result["risk_calculated"]
        )

    def test_missing_daily_loss_date_marks_market_unavailable(self):

        self.snapshot_reader.load_snapshot.return_value = {
            "status": "CURRENT",
            "message": "Account snapshot within freshness limit",
            "modified_at": None,
            "age_seconds": 60,
            "markets": {
                "US": {
                    "market": "US",
                    "currency": "USD",
                    "balance": Decimal("98.50"),
                    "daily_loss": Decimal("1.50"),
                    "daily_loss_date": None,
                    "open_position": None
                },
                "B3": None
            }
        }

        result = self.monitor.evaluate(quotes={})

        self.assertEqual(
            result["markets"]["US"]["status"],
            "UNAVAILABLE"
        )

        self.assertFalse(
            result["markets"]["US"]["risk_calculated"]
        )

    def test_us_and_b3_market_dates_are_independent(self):

        now = datetime(
            2026, 12, 18, 4, 0,
            tzinfo=timezone.utc
        )

        self.snapshot_reader.load_snapshot.return_value = {
            "status": "CURRENT",
            "message": "Account snapshot within freshness limit",
            "modified_at": None,
            "age_seconds": 60,
            "markets": {
                "US": {
                    "market": "US",
                    "currency": "USD",
                    "balance": Decimal("100"),
                    "daily_loss": Decimal("1"),
                    "daily_loss_date": "2026-12-17",
                    "open_position": None
                },
                "B3": {
                    "market": "B3",
                    "currency": "BRL",
                    "balance": Decimal("100"),
                    "daily_loss": Decimal("2"),
                    "daily_loss_date": "2026-12-18",
                    "open_position": None
                }
            }
        }

        result = self.monitor.evaluate(
            quotes={},
            now=now
        )

        self.assertEqual(
            result["markets"]["US"]["market_date"],
            "2026-12-17"
        )

        self.assertEqual(
            result["markets"]["B3"]["market_date"],
            "2026-12-18"
        )

    def test_stale_us_quote_marks_market_unavailable(self):

        now = datetime(
            2026, 12, 18, 4, 0,
            tzinfo=timezone.utc
        )

        self.snapshot_reader.load_snapshot.return_value = {
            "status": "CURRENT",
            "message": "Account snapshot within freshness limit",
            "modified_at": None,
            "age_seconds": 60,
            "markets": {
                "US": {
                    "market": "US",
                    "currency": "USD",
                    "balance": Decimal("100"),
                    "daily_loss": Decimal("1"),
                    "daily_loss_date": "2026-12-17",
                    "open_position": {
                        "market": "US",
                        "currency": "USD",
                        "entry_price": Decimal("100"),
                        "quantity": Decimal("1"),
                        "cost": Decimal("100")
                    }
                },
                "B3": None
            }
        }

        quotes = {
            "US": {
                "price": Decimal("95"),
                "timestamp": (now - timedelta(seconds=30)).isoformat(),
                "source": "Alpaca IEX"
            }
        }

        result = self.monitor.evaluate(
            quotes=quotes,
            now=now
        )

        self.assertEqual(
            result["markets"]["US"]["status"],
            "UNAVAILABLE"
        )

        self.assertFalse(
            result["markets"]["US"]["risk_calculated"]
        )

    def test_b3_quote_without_freshness_policy_is_unavailable(self):

        now = datetime(
            2026, 12, 18, 4, 0,
            tzinfo=timezone.utc
        )

        self.snapshot_reader.load_snapshot.return_value = {
            "status": "CURRENT",
            "message": "Account snapshot within freshness limit",
            "modified_at": None,
            "age_seconds": 60,
            "markets": {
                "US": None,
                "B3": {
                    "market": "B3",
                    "currency": "BRL",
                    "balance": Decimal("100"),
                    "daily_loss": Decimal("2"),
                    "daily_loss_date": "2026-12-18",
                    "open_position": {
                        "market": "B3",
                        "currency": "BRL",
                        "entry_price": Decimal("50"),
                        "quantity": Decimal("2"),
                        "cost": Decimal("100")
                    }
                }
            }
        }

        quotes = {
            "B3": {
                "price": Decimal("45"),
                "timestamp": (now - timedelta(minutes=30)).isoformat(),
                "source": "brapi",
                "delay": "Approximately 30 minutes on free plan"
            }
        }

        result = self.monitor.evaluate(
            quotes=quotes,
            now=now
        )

        self.assertEqual(
            result["markets"]["B3"]["status"],
            "UNAVAILABLE"
        )

        self.assertFalse(
            result["markets"]["B3"]["risk_calculated"]
        )

    def test_calculates_us_effective_daily_loss(self):

        now = datetime(
            2026, 12, 18, 4, 0,
            tzinfo=timezone.utc
        )

        self.snapshot_reader.load_snapshot.return_value = {
            "status": "CURRENT",
            "message": "Account snapshot within freshness limit",
            "modified_at": None,
            "age_seconds": 60,
            "markets": {
                "US": {
                    "market": "US",
                    "currency": "USD",
                    "balance": Decimal("100"),
                    "daily_loss": Decimal("1"),
                    "daily_loss_date": "2026-12-17",
                    "open_position": {
                        "market": "US",
                        "currency": "USD",
                        "entry_price": Decimal("100"),
                        "quantity": Decimal("1"),
                        "cost": Decimal("100")
                    }
                },
                "B3": None
            }
        }

        quotes = {
            "US": {
                "price": Decimal("95"),
                "timestamp": (now - timedelta(seconds=5)).isoformat(),
                "source": "Alpaca IEX"
            }
        }

        result = self.monitor.evaluate(
            quotes=quotes,
            now=now
        )

        us_result = result["markets"]["US"]

        self.assertTrue(
            us_result["risk_calculated"]
        )

        self.assertEqual(
            us_result["unrealized_profit_loss"],
            Decimal("-5")
        )

        self.assertEqual(
            us_result["effective_daily_loss"],
            Decimal("6")
        )

        self.assertEqual(
            us_result["daily_loss_limit"],
            Decimal("3")
        )

        self.assertTrue(
            us_result["limit_reached"]
        )

    def test_effective_loss_includes_exit_fees_and_slippage(self):

        now = datetime(
            2026, 12, 18, 4, 0,
            tzinfo=timezone.utc
        )

        self.snapshot_reader.load_snapshot.return_value = {
            "status": "CURRENT",
            "message": "Account snapshot within freshness limit",
            "modified_at": None,
            "age_seconds": 60,
            "markets": {
                "US": {
                    "market": "US",
                    "currency": "USD",
                    "balance": Decimal("100"),
                    "daily_loss": Decimal("1"),
                    "daily_loss_date": "2026-12-17",
                    "open_position": {
                        "market": "US",
                        "currency": "USD",
                        "entry_price": Decimal("100"),
                        "quantity": Decimal("1"),
                        "cost": Decimal("100")
                    }
                },
                "B3": None
            }
        }

        quotes = {
            "US": {
                "price": Decimal("95"),
                "timestamp": (now - timedelta(seconds=5)).isoformat(),
                "source": "Alpaca IEX"
            }
        }

        with patch(
            "monitoring.risk_monitor.settings.US_SLIPPAGE_RATE",
            "0.01"
        ), patch(
            "monitoring.risk_monitor.settings.US_TRANSACTION_FEE_RATE",
            "0.02"
        ):

            result = self.monitor.evaluate(
                quotes=quotes,
                now=now
            )

        us_result = result["markets"]["US"]

        self.assertEqual(
            us_result["estimated_exit_price"],
            Decimal("94.05")
        )

        self.assertEqual(
            us_result["estimated_exit_fee"],
            Decimal("1.8810")
        )

        self.assertEqual(
            us_result["unrealized_profit_loss"],
            Decimal("-7.8310")
        )

        self.assertEqual(
            us_result["effective_daily_loss"],
            Decimal("8.8310")
        )

    def test_unrealized_profit_does_not_reduce_realized_daily_loss(self):

        now = datetime(
            2026, 12, 18, 4, 0,
            tzinfo=timezone.utc
        )

        self.snapshot_reader.load_snapshot.return_value = {
            "status": "CURRENT",
            "message": "Account snapshot within freshness limit",
            "modified_at": None,
            "age_seconds": 60,
            "markets": {
                "US": {
                    "market": "US",
                    "currency": "USD",
                    "balance": Decimal("100"),
                    "daily_loss": Decimal("2"),
                    "daily_loss_date": "2026-12-17",
                    "open_position": {
                        "market": "US",
                        "currency": "USD",
                        "entry_price": Decimal("100"),
                        "quantity": Decimal("1"),
                        "cost": Decimal("100")
                    }
                },
                "B3": None
            }
        }

        quotes = {
            "US": {
                "price": Decimal("105"),
                "timestamp": (now - timedelta(seconds=5)).isoformat(),
                "source": "Alpaca IEX"
            }
        }

        result = self.monitor.evaluate(
            quotes=quotes,
            now=now
        )

        us_result = result["markets"]["US"]

        self.assertEqual(
            us_result["unrealized_profit_loss"],
            Decimal("5")
        )

        self.assertEqual(
            us_result["effective_daily_loss"],
            Decimal("2")
        )

    def test_us_and_b3_losses_remain_in_separate_currencies(self):

        now = datetime(
            2026, 12, 18, 4, 0,
            tzinfo=timezone.utc
        )

        self.snapshot_reader.load_snapshot.return_value = {
            "status": "CURRENT",
            "message": "Account snapshot within freshness limit",
            "modified_at": None,
            "age_seconds": 60,
            "markets": {
                "US": {
                    "market": "US",
                    "currency": "USD",
                    "balance": Decimal("100"),
                    "daily_loss": Decimal("1"),
                    "daily_loss_date": "2026-12-17",
                    "open_position": None
                },
                "B3": {
                    "market": "B3",
                    "currency": "BRL",
                    "balance": Decimal("100"),
                    "daily_loss": Decimal("2"),
                    "daily_loss_date": "2026-12-18",
                    "open_position": None
                }
            }
        }

        result = self.monitor.evaluate(
            quotes={},
            now=now
        )

        us_result = result["markets"]["US"]
        b3_result = result["markets"]["B3"]

        self.assertEqual(
            us_result["currency"],
            "USD"
        )

        self.assertEqual(
            b3_result["currency"],
            "BRL"
        )

        self.assertEqual(
            us_result["effective_daily_loss"],
            Decimal("1")
        )

        self.assertEqual(
            b3_result["effective_daily_loss"],
            Decimal("2")
        )

    def test_future_us_quote_marks_market_unavailable(self):

        now = datetime(
            2026, 12, 18, 4, 0,
            tzinfo=timezone.utc
        )

        self.snapshot_reader.load_snapshot.return_value = {
            "status": "CURRENT",
            "message": "Account snapshot within freshness limit",
            "modified_at": None,
            "age_seconds": 60,
            "markets": {
                "US": {
                    "market": "US",
                    "currency": "USD",
                    "balance": Decimal("100"),
                    "daily_loss": Decimal("1"),
                    "daily_loss_date": "2026-12-17",
                    "open_position": {
                        "market": "US",
                        "currency": "USD",
                        "entry_price": Decimal("100"),
                        "quantity": Decimal("1"),
                        "cost": Decimal("100")
                    }
                },
                "B3": None
            }
        }

        quotes = {
            "US": {
                "price": Decimal("95"),
                "timestamp": (
                    now + timedelta(seconds=30)
                ).isoformat(),
                "source": "Alpaca IEX"
            }
        }

        result = self.monitor.evaluate(
            quotes=quotes,
            now=now
        )

        self.assertEqual(
            result["markets"]["US"]["status"],
            "UNAVAILABLE"
        )

        self.assertFalse(
            result["markets"]["US"]["risk_calculated"]
        )

if __name__ == "__main__":
    unittest.main()
