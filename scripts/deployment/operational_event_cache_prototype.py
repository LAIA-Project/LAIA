"""Bounded per-event decoding cache for parity and latency experiments only."""
from collections import Counter, OrderedDict
from copy import deepcopy
import json

from laia_flights.monitoring.store import LEADERBOARD_MODES
from laia_operational.ingestion import received_events
from laia_operational.ledger import _encoded


class EventDecoderCache:
    """Cache complete immutable event contents, never request-level features."""

    def __init__(self, *, config, timezones, max_entries):
        if type(max_entries) is not int or max_entries < 1:
            raise ValueError("A positive cache capacity is required")
        self.config = deepcopy(config)
        self.timezones = timezones
        self.max_entries = max_entries
        self._entries = OrderedDict()

    def decode(self, rows, mode):
        def key(row):
            return _encoded(row["instance"]), _encoded(row["outcome"]), row["label"], row["received_at"]

        return self._decode(rows, mode, key, lambda row: row)

    def decode_raw(self, rows, mode):
        def key(row):
            return (row["features"], row["flight_identity"], row["outcome"],
                    row["classification"], row["available_at"])

        def materialize(row):
            instance = json.loads(row["features"])
            instance.update(json.loads(row["flight_identity"]))
            return {
                "request_id": row["source_request_id"], "position": row["row_index"],
                "instance": instance, "label": row["classification"],
                "outcome": json.loads(row["outcome"]) if row["outcome"] is not None else {},
                "received_at": row["available_at"],
            }

        return self._decode(rows, mode, key, materialize)

    def _decode(self, rows, mode, make_key, materialize):
        if not isinstance(mode, str) or mode not in LEADERBOARD_MODES:
            raise ValueError("Expected live or sandbox mode")
        arrivals, departures, counts, seen = [], [], Counter(), {}
        # Keep batch-start hits available when earlier misses evict their entries.
        previous_entries = self._entries.copy() if len(self._entries) == self.max_entries else {}
        for row in rows:
            key = (mode, *make_key(row))
            if key in self._entries:
                arrival, departure, event_counts = self._entries[key]
                self._entries.move_to_end(key)
            else:
                cached = previous_entries.get(key)
                if cached is None:
                    parsed_arrivals, parsed_departures, event_counts = received_events(
                        [materialize(row)], mode, self.config, self.timezones,
                    )
                    arrival = parsed_arrivals[0] if parsed_arrivals else None
                    departure = parsed_departures[0] if parsed_departures else None
                else:
                    arrival, departure, event_counts = cached
                self._entries[key] = arrival, departure, event_counts
                if len(self._entries) > self.max_entries:
                    self._entries.popitem(last=False)
            if arrival is not None:
                identity = arrival.arrival.flight.identity
                pair = arrival.arrival, departure.departure
                previous = seen.get(identity)
                if previous is not None:
                    if previous != pair:
                        raise ValueError("Conflicting outcomes for the same flight identity")
                    counts["duplicate_flight"] += 1
                    continue
                seen[identity] = pair
                arrivals.append(arrival)
                departures.append(departure)
            counts.update(event_counts)
        return arrivals, departures, dict(counts)
