"""Tests for the CPU monitor."""

from services.monitor import SystemMonitor


def test_alert_needs_two_high_readings_and_then_clears():
    """The alert starts after two high readings and ends with one normal reading."""
    # The first value is the reading skipped in __init__.
    values = iter([0, 95, 95, 95, 20])
    monitor = SystemMonitor(read_cpu=lambda: next(values))
    assert monitor.update() is False  # one spike is not enough
    assert monitor.update() is True
    assert monitor.is_high
    assert monitor.update() is False  # still high, nothing new to report
    assert monitor.update() is True
    assert not monitor.is_high