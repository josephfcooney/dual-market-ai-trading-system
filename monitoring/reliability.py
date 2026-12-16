"""Small, dependency-free helpers for resilient monitoring workflows."""

import math
import time
from typing import Any, Callable


def run_monitoring_loop(
    run_cycle: Callable[[], Any],
    interval_seconds: float,
    on_error: Callable[[Exception], Any],
    sleep_fn: Callable[[float], Any] = time.sleep,
) -> None:
    """Run cycles continuously, reporting ordinary errors without stopping.

    KeyboardInterrupt is intentionally not caught, so callers can stop the
    loop cleanly with Ctrl+C.
    """
    if (
        isinstance(interval_seconds, bool)
        or not isinstance(interval_seconds, (int, float))
        or not math.isfinite(interval_seconds)
        or interval_seconds <= 0
    ):
        raise ValueError("interval_seconds must be a positive finite number")

    while True:
        try:
            run_cycle()
        except Exception as error:
            on_error(error)

        sleep_fn(float(interval_seconds))


def run_fresh_analysis(
    fetch_data: Callable[[], Any],
    analyze: Callable[[Any], Any],
    publish_decisions: Callable[[Any], Any],
    clear_decisions: Callable[[], Any],
) -> Any:
    """Clear old decisions, then publish only after fresh analysis succeeds.

    If fetching or analysis raises an exception, no previous decision remains
    available to be mistaken for the result of the current cycle.
    """
    clear_decisions()
    data = fetch_data()
    decisions = analyze(data)
    publish_decisions(decisions)
    return decisions
