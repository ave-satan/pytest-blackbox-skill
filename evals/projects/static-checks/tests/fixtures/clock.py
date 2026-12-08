from datetime import datetime, timedelta, timezone
from time import monotonic


class Clock:
    def __init__(self):
        self._start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self._started_at = monotonic()
        self._offset = timedelta()

    def now(self):
        return (
            self._start
            + self._offset
            + timedelta(seconds=monotonic() - self._started_at)
        )

    def advance(self, delta):
        self._offset += delta
