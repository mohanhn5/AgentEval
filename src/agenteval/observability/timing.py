"""Monotonic timing helpers for latency measurements."""

from time import perf_counter_ns


def now_ns() -> int:
    """Return a monotonic timestamp suitable for duration calculations."""

    return perf_counter_ns()


def elapsed_ms(start_ns: int, end_ns: int | None = None) -> float:
    """Return elapsed time in milliseconds with sub-millisecond precision."""

    finish_ns = end_ns if end_ns is not None else now_ns()
    return (finish_ns - start_ns) / 1_000_000

