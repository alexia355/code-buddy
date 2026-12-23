"""Reads the CPU load with psutil."""

import psutil


class SystemMonitor:
    """Keeps the last CPU reading and says when the load is high."""

    def __init__(self, threshold=80.0, samples_needed=2, read_cpu=None):
        self.threshold = threshold
        # Several readings in a row must be high, so a short spike
        # does not trigger the axolotl's reaction.
        self.samples_needed = samples_needed
        # Tests pass a fake function instead of psutil.
        self._read_cpu = read_cpu or (lambda: psutil.cpu_percent(interval=None))
        self._samples_over = 0
        self.percent = 0.0
        self.is_high = False
        self._read_cpu()  # psutil's first reading is always 0.0, so skip it

    def update(self):
        """Read the CPU. Return True if `is_high` changed."""
        self.percent = self._read_cpu()
        if self.percent > self.threshold:
            self._samples_over += 1
        else:
            self._samples_over = 0
        was_high = self.is_high
        self.is_high = self._samples_over >= self.samples_needed
        return self.is_high != was_high
