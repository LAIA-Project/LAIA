"""Prototype an order-preserving history read without SQLite's wide-row sort.

This is not wired into serving or a release. It must remain behaviorally
equivalent to OperationalMonitoringStore.received_history.
"""
from datetime import date
import json

from laia_flights.monitoring.store import LEADERBOARD_MODES, utc_timestamp
from laia_operational.monitoring import OperationalMonitoringStore


class UnsortedHistoryStore(OperationalMonitoringStore):
    """Sort bounded rows in memory before reconstructing callback inputs."""

    def read_history_rows(self, mode, flight_date, received_before, *, max_rows,
                          earliest_event_at=None, latest_event_at=None):
        if not isinstance(mode, str) or mode not in LEADERBOARD_MODES:
            raise ValueError("Expected live or sandbox mode")
        if type(flight_date) is not date or type(max_rows) is not int or max_rows < 1:
            raise ValueError("A flight date and positive history-row limit are required")
        receipt = utc_timestamp(received_before)
        lower = utc_timestamp(earliest_event_at) if earliest_event_at is not None else "0001-01-01"
        upper = utc_timestamp(latest_event_at) if latest_event_at is not None else "9999-12-31"
        if lower >= upper:
            raise ValueError("Event-time bounds must be increasing")
        with self.monitor._connection() as db:
            rows = db.execute("""
                SELECT r.source_request_id, r.sequence, p.row_index, p.features, p.flight_identity,
                       l.classification, l.outcome, l.available_at
                FROM operational_events e INDEXED BY operational_events_arrival
                CROSS JOIN labels l ON l.prediction_id=e.prediction_id
                JOIN predictions p USING(prediction_id)
                JOIN requests r USING(request_id)
                JOIN operational_requests o ON o.request_id = r.request_id
                WHERE r.mode=? AND l.available_at<? AND p.flight_identity IS NOT NULL
                  AND json_extract(p.features, '$.FL_DATE')<?
                  AND e.arrival_at>=? AND e.arrival_at<?
                LIMIT ?
            """, (mode, receipt, flight_date.isoformat(), lower, upper, max_rows + 1)).fetchall()
        if len(rows) > max_rows:
            raise ValueError("Received history exceeds the configured row limit")
        rows.sort(key=lambda row: (row["available_at"], row["sequence"], row["row_index"]))
        return rows

    def received_history(self, mode, flight_date, received_before, *, max_rows,
                         earliest_event_at=None, latest_event_at=None):
        rows = self.read_history_rows(
            mode, flight_date, received_before, max_rows=max_rows,
            earliest_event_at=earliest_event_at, latest_event_at=latest_event_at,
        )
        result = []
        for row in rows:
            instance = json.loads(row["features"])
            instance.update(json.loads(row["flight_identity"]))
            result.append({
                "request_id": row["source_request_id"], "position": row["row_index"],
                "instance": instance, "label": row["classification"],
                "outcome": json.loads(row["outcome"]) if row["outcome"] is not None else {},
                "received_at": row["available_at"],
            })
        return result
