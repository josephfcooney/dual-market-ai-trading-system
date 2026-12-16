"""Tests for the public monitoring reliability examples."""

import unittest
from unittest.mock import Mock

from monitoring.reliability import (
    run_fresh_analysis,
    run_monitoring_loop,
)


class MonitoringReliabilityTests(unittest.TestCase):
    def test_monitoring_continues_after_cycle_error(self):
        run_cycle = Mock(
            side_effect=[RuntimeError("temporary failure"), None]
        )
        sleep_fn = Mock(side_effect=[None, KeyboardInterrupt])
        errors = []

        with self.assertRaises(KeyboardInterrupt):
            run_monitoring_loop(
                run_cycle,
                15,
                errors.append,
                sleep_fn=sleep_fn,
            )

        self.assertEqual(run_cycle.call_count, 2)
        self.assertEqual(sleep_fn.call_count, 2)
        sleep_fn.assert_called_with(15.0)
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], RuntimeError)

    def test_invalid_polling_intervals_are_rejected(self):
        invalid_intervals = (0, -1, float("nan"), float("inf"), True)

        for interval in invalid_intervals:
            with self.subTest(interval=interval):
                run_cycle = Mock()
                sleep_fn = Mock()
                on_error = Mock()

                with self.assertRaises(ValueError):
                    run_monitoring_loop(
                        run_cycle,
                        interval,
                        on_error,
                        sleep_fn=sleep_fn,
                    )

                run_cycle.assert_not_called()
                sleep_fn.assert_not_called()

    def test_failed_fetch_clears_previous_decisions(self):
        state = {"decisions": {"US": "BUY"}}
        publish_decisions = Mock()

        def clear_decisions():
            state.clear()

        def fetch_data():
            raise RuntimeError("market data unavailable")

        with self.assertRaises(RuntimeError):
            run_fresh_analysis(
                fetch_data,
                Mock(),
                publish_decisions,
                clear_decisions,
            )

        self.assertEqual(state, {})
        publish_decisions.assert_not_called()

    def test_success_publishes_fresh_decisions(self):
        state = {"decisions": {"US": "BUY"}}
        fresh_decisions = {"US": "WAIT"}

        def publish_decisions(decisions):
            state["decisions"] = decisions

        result = run_fresh_analysis(
            lambda: [100, 101],
            lambda data: fresh_decisions,
            publish_decisions,
            state.clear,
        )

        self.assertIs(result, fresh_decisions)
        self.assertIs(state["decisions"], fresh_decisions)


if __name__ == "__main__":
    unittest.main()
