"""Bounded restart-safe history recovery for an explicitly supervised worker."""
import logging
import math
import sqlite3

from laia_flights.monitoring.history_ingestion import HistoryIngestor
from laia_flights.monitoring.store import SchemaCompatibilityError

LOGGER = logging.getLogger(__name__)


class HistoryReplayWorker:
    """Sweep a fixed high-water mark fairly, including when old receipts fail."""

    def __init__(self, ingestor, *, batch_size=100, max_batches=10, interval_seconds=5):
        if not isinstance(ingestor, HistoryIngestor):
            raise ValueError("A history ingestor is required")
        if type(batch_size) is not int or not 1 <= batch_size <= 10000:
            raise ValueError("Replay batch size must be between 1 and 10000")
        if type(max_batches) is not int or not 1 <= max_batches <= 100:
            raise ValueError("Replay batch count must be between 1 and 100")
        if (type(interval_seconds) not in (int, float) or not math.isfinite(interval_seconds)
                or interval_seconds <= 0):
            raise ValueError("Replay interval must be positive and finite")
        self.ingestor = ingestor
        self.batch_size = batch_size
        self.max_batches = max_batches
        self.interval_seconds = interval_seconds
        self._cursor = 0
        self._ceiling = None

    def tick(self):
        """Process bounded work, retaining only an ephemeral fair-sweep cursor."""
        monitor = self.ingestor.monitor
        if self._ceiling is None:
            self._ceiling = monitor.history_outbox_highwater()
        result = dict(processed=0, applied=0, blocked=0, retry=0)
        for _ in range(self.max_batches):
            events = monitor.history_outbox_events(
                after_sequence=self._cursor, through_sequence=self._ceiling, limit=self.batch_size)
            if not events:
                self._cursor, self._ceiling = 0, None
                break
            counts = self.ingestor._replay_events(events)
            result["processed"] += len(events)
            for name in counts:
                result[name] += counts[name]
            self._cursor = events[-1]["sequence"]
            if self._cursor >= self._ceiling:
                self._cursor, self._ceiling = 0, None
                break
        result["sweep_complete"] = self._ceiling is None
        if result["blocked"] or result["retry"]:
            LOGGER.warning("History replay requires attention: blocked=%s retry=%s",
                           result["blocked"], result["retry"])
        return result

    def run(self, stop):
        """Recover immediately after start and poll until the caller requests stop."""
        while not stop.is_set():
            try:
                self.tick()
            except (OSError, sqlite3.Error, SchemaCompatibilityError):
                LOGGER.exception("History replay failed; durable pending receipts will be retried")
            stop.wait(self.interval_seconds)
