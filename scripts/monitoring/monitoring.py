"""Operate flight monitoring locally or in an isolated production service."""
import argparse
import csv
from contextlib import ExitStack, nullcontext
from datetime import datetime, timedelta, timezone
import gzip
import hashlib
import io
from itertools import chain
import json
import os
from pathlib import Path
import sqlite3
import sys
import time

from laia_flights.monitoring.service import MODEL_WINDOW_SECONDS, REPORT_INTERVAL_SECONDS, SANDBOX_WINDOW_SECONDS
from laia_flights.monitoring.service import SERVICE_WINDOW_SECONDS, create_monitoring_app, report_for
from laia_flights.monitoring.store import LIVE_RETENTION_SECONDS, MODES, SANDBOX_RETENTION_SECONDS
from laia_flights.monitoring.store import SCHEMA_VERSION, utc_timestamp
from laia_flights.monitoring.store import MonitoringStore, ReinitializationRequired, backup_database, retention_cutoffs
from laia_flights.monitoring.transport import MAX_REQUEST_BYTES, TransportError


def _flight_labels(path, *, available_at=None, input_format="auto"):
    """Read original BTS CSV or JSONL without asking for internal prediction IDs.

    Returns the normalized labels and the number of well-formed cancelled or
    diverted rows, which have no delay class and are skipped rather than
    rejecting the release. Any malformed row still rejects the whole input.
    """
    from laia_flights.monitoring.identity import IneligibleFlight, parse_flight_label
    source = Path(path)
    is_csv = input_format == "csv" or (input_format == "auto" and source.suffix.lower() == ".csv")
    context = nullcontext(sys.stdin) if str(source) == "-" else source.open(encoding="utf-8-sig", newline="")
    with context as stream:
        # Both file and piped CSV/JSONL accept one UTF-8 byte-order mark.
        first = next(iter(stream), "")
        lines = chain((first.removeprefix("\ufeff"),), stream)
        if is_csv:
            reader = csv.DictReader(lines)
            headers = reader.fieldnames
            if not headers or len(headers) != len(set(headers)):
                raise ValueError("CSV requires distinct named columns")
            raw_rows = reader
        else:
            raw_rows = (json.loads(line) for line in lines if line.strip())
        rows = []
        ineligible = 0
        for index, row in enumerate(raw_rows, 1):
            if is_csv and None in row:
                raise ValueError(f"CSV row {index} has more values than named columns")
            try:
                rows.append(parse_flight_label(row, available_at=available_at, csv=is_csv))
            except IneligibleFlight:
                ineligible += 1
            except ValueError as exc:
                # The parser emits allowlisted field names and fixed diagnostics,
                # never the supplied field values or an entire raw flight record.
                raise ValueError(f"Flight label row {index}: {exc}") from None
    if not rows and not ineligible:
        raise ValueError("Flight label input is empty")
    return rows, ineligible


def _json_file(path):
    with Path(path).open(encoding="utf-8") as stream:
        return json.load(stream)


def _options(args):
    options = {name: getattr(args, name, None) for name in
               ("start", "end", "as_of", "baseline_start", "baseline_end", "model_version")}
    options["baseline_previous_window"] = args.baseline_previous_window
    options["thresholds"] = _json_file(args.thresholds) if args.thresholds else {}
    options["service_window_seconds"] = args.service_window_seconds
    options["model_window_seconds"] = args.model_window_seconds
    options["sandbox_window_seconds"] = args.sandbox_window_seconds
    return options


def _output(value, path=None):
    text = json.dumps(value, indent=2, allow_nan=False) + "\n"
    if path:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("x", encoding="utf-8") as stream:
            stream.write(text)
    else:
        print(text, end="")


def initialize(output, with_fixture=False):
    """Create local runtime secrets without printing or committing their values."""
    import secrets
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    secret_dir = output / "secrets"
    secret_dir.mkdir(mode=0o750)
    paths = {}
    for name in ("ingest_token", "read_token", "grafana_password"):
        path = secret_dir / name
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o640)
        # Docker's Grafana entry point removes LF, but a Windows CRLF would
        # leave a literal CR in its initial password. Always write Unix lines.
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(secrets.token_urlsafe(48) + "\n")
        paths[name] = path
    environment = {"LAIA_INGEST_TOKEN_FILE": paths["ingest_token"],
                   "LAIA_READ_TOKEN_FILE": paths["read_token"],
                   "LAIA_GRAFANA_PASSWORD_FILE": paths["grafana_password"]}
    if with_fixture:
        from scripts.fixtures.train_flight_fixture import train_fixture
        from scripts.deployment.prepare_build_context import prepare_context
        model = train_fixture(output / "fixture-model.joblib")
        environment["FLIGHT_BUILD_CONTEXT"] = prepare_context(output / "flight-context", model)
    (output / ".env").write_text("LAIA_REPORT_INTERVAL_SECONDS=5\n" + "".join(
        f"{key}={json.dumps(path.as_posix(), ensure_ascii=False)}\n" for key, path in environment.items()),
        encoding="utf-8")
    return {"output": str(output), "environment_file": str(output / ".env"),
            "secrets_created": len(paths), "synthetic_fixture": with_fixture}


def demo(output):
    """Exercise the actual prediction API with our own freshly trained fixture.

    Labels and injected degradation are synthetic test stimuli, never evidence
    of the flight model's real performance. No protected dataset is opened.
    """
    from copy import deepcopy
    import joblib
    from laia_flights.serving.api import create_app
    from laia_flights.monitoring.identity import extract_flight_identity, flight_key, parse_flight_label
    from scripts.fixtures.train_flight_fixture import fixture_rows, train_fixture
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    model = train_fixture(output / "fixture-model.joblib")
    predictor = joblib.load(model)  # only the fixture created immediately above
    version = hashlib.sha256(model.read_bytes()).hexdigest()
    store = MonitoringStore(output / "events.sqlite3")
    base = [dict((k, v) for k, v in row.items() if k not in ("ARR_DELAY", "CANCELLED", "DIVERTED"))
            for row in fixture_rows()[:6]]
    for index, row in enumerate(base):
        row["OP_CARRIER_FL_NUM"] = str(100 + index)
    rows = base * 10
    labels = []
    flight_labels = {}
    for period, timestamp in (("baseline", "2023-03-01T10:00:00+00:00"),
                              ("current", "2023-03-02T10:00:00+00:00")):
        batch = deepcopy(rows)
        for row in batch:
            row["FL_DATE"] = "2023-03-01" if period == "baseline" else "2023-03-02"
        if period == "current":
            for row in batch:
                row["DISTANCE"] += 5000  # known input-shift stimulus
        client = create_app(predictor, monitor=store, model_version=version,
                            clock=lambda stamp=timestamp: datetime.fromisoformat(stamp)).test_client()
        response = client.post("/classify", json={"instances": batch, "mode": "live"})
        if response.status_code != 200:
            raise RuntimeError("Synthetic monitored request failed")
        for i, predicted in enumerate(response.json["classifications"]):
            # Keep most flights correct, but deliberately degrade one airline.
            truth = ("severe_delay" if predicted != "severe_delay" else "on_time") if (
                period == "current" and batch[i]["OP_UNIQUE_CARRIER"] == "AA") else predicted
            labels.append(dict(prediction_id=f"{response.headers['X-Request-ID']}:{i}",
                               classification=truth,
                               available_at="2023-03-02T13:00:00Z"))
            identity = extract_flight_identity(batch[i], required=True)
            flight_labels[flight_key(identity)] = dict(identity, classification=truth,
                                                       available_at="2023-03-02T13:00:00Z")
        # Repeatable invalid input tests client-error collection without outcomes.
        client.post("/classify", json={"mode": "live", "instances": "bad"})
    label_file = output / "labels.jsonl"
    label_file.write_text("".join(json.dumps(row) + "\n" for row in labels), encoding="utf-8")
    aliases = {"FL_DATE": "FlightDate", "OP_UNIQUE_CARRIER": "Reporting_Airline",
               "OP_CARRIER_FL_NUM": "Flight_Number_Reporting_Airline", "ORIGIN": "Origin",
               "DEST": "Dest", "CRS_DEP_TIME": "CRSDepTime"}
    with (output / "flight-labels.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=[*aliases.values(), "ArrDelay", "Cancelled", "Diverted"])
        writer.writeheader()
        for row in flight_labels.values():
            writer.writerow({**{alias: row[name] for name, alias in aliases.items()},
                             "ArrDelay": {"on_time": -5, "moderate_delay": 30, "severe_delay": 75}[row["classification"]],
                             "Cancelled": 0, "Diverted": 0})
    matching = store.import_flight_labels([parse_flight_label(row) for row in flight_labels.values()])
    options = dict(start="2023-03-02T00:00:00Z", end="2023-03-03T00:00:00Z",
                   baseline_previous_window=True,
                   thresholds={"minimum_support": 10, "minimum_severe_support": 2})
    # Observation window must end by as_of; use fixed noon windows for the demo.
    options.update(start="2023-03-02T00:00:00Z", end="2023-03-02T12:00:00Z",
                   baseline_previous_window=False,
                   baseline_start="2023-03-01T00:00:00Z", baseline_end="2023-03-01T12:00:00Z")
    for name, cutoff in (("pending", "2023-03-02T12:00:00Z"),
                         ("evaluated", "2023-03-02T14:00:00Z")):
        _output(report_for(store, as_of=cutoff, **options), output / (name + ".json"))
    return {"output": str(output), "synthetic": True, "prediction_count": len(labels),
            "flight_matching": matching,
            "reports": ["pending.json", "evaluated.json"]}


EXPORT_MODES = ("live", "manual")
EXPORT_FIELDS = ("prediction_id", "request_id", "source_request_id", "row_index", "mode", "occurred_at",
                 "model_version", "config_sha256", "predicted_class", "label", "label_available_at",
                 "flight_key", "OP_CARRIER_FL_NUM", "outcome_json")
# The slowest live label seen on VM3 took about 10.5 h. Waiting 12 h after a day ends means every
# row of that day is labelled, so the exported file never changes afterwards.
LABEL_WAIT = timedelta(hours=12)


def export_labelled(store, output, *, start=None, end=None, as_of=None, modes=EXPORT_MODES, day=None):
    """Write the labelled, non-fallback predictions of a window as one deterministic file.

    `day` (YYYY-MM-DD, UTC) selects one complete day and refuses to run until its labels have had
    time to arrive, so consecutive days never overlap and a day is exported only once. Only labels
    already available at `as_of` are exported. Rows are ordered by request time, request and row
    position, so the same window and `as_of` always give identical bytes. An output name ending
    in `.gz` is written as deterministic gzip. A `<output>.meta.json` file records the window and
    the file hash; both are meant to be versioned with DVC, because the ledger prunes live rows
    after 30 days.
    """
    destination = Path(output)
    metadata_path = destination.with_name(destination.name + ".meta.json")
    if destination.exists() or metadata_path.exists():
        raise ValueError("Export output already exists")
    if day is not None:
        if start is not None or end is not None:
            raise ValueError("--day replaces --start and --end")
        first = datetime.fromisoformat(day).replace(tzinfo=timezone.utc)
        start, end = first, first + timedelta(days=1)
    as_of = utc_timestamp(as_of if as_of is not None else datetime.now(timezone.utc))
    if day is not None:
        ready = end + LABEL_WAIT
        if datetime.fromisoformat(as_of.replace("Z", "+00:00")) < ready:
            raise ValueError(f"Labels for {day} may still be arriving; export with as-of at or after "
                             f"{utc_timestamp(ready)}")
    rows = []
    for mode in modes:
        snapshot = store.snapshot(start=start, end=end, as_of=as_of, mode=mode)
        rows.extend(row for row in snapshot["predictions"] if row["label"] is not None and not row["fallback"])
    rows.sort(key=lambda row: (row["occurred_at"], row["request_id"], row["row_index"]))
    features = sorted({name for row in rows for name in row["features"]})
    columns = [*EXPORT_FIELDS, *features]
    destination.parent.mkdir(parents=True, exist_ok=True)
    compressed = destination.suffix == ".gz"
    with ExitStack() as stack:
        raw = stack.enter_context(destination.open("xb"))
        # mtime=0 and no stored file name keep the gzip bytes identical between runs.
        binary = (stack.enter_context(gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0))
                  if compressed else raw)
        stream = stack.enter_context(io.TextIOWrapper(binary, encoding="utf-8", newline=""))
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            identity = row.get("flight_identity") or {}
            writer.writerow({
                **{field: row.get(field) for field in EXPORT_FIELDS
                   if field not in ("outcome_json", "OP_CARRIER_FL_NUM")},
                "OP_CARRIER_FL_NUM": identity.get("OP_CARRIER_FL_NUM"),
                "outcome_json": json.dumps(row["outcome"], sort_keys=True, separators=(",", ":"))
                if row.get("outcome") is not None else "",
                **row["features"]})
    metadata = {"schema_version": SCHEMA_VERSION, "modes": list(modes), "day": day,
                "start": utc_timestamp(start) if start is not None else None,
                "end": utc_timestamp(end) if end is not None else None, "as_of": as_of,
                "rows": len(rows), "requests": len({row["request_id"] for row in rows}),
                "columns": columns, "compressed": compressed,
                "sha256": hashlib.sha256(destination.read_bytes()).hexdigest()}
    _output(metadata, metadata_path)
    return metadata


def _serve(app, host, port):
    # Waitress is installed by requirements-monitoring.txt, including in the
    # production image. Flask's development server is never the default here.
    from waitress import serve
    serve(app, host=host, port=port, threads=4, max_request_body_size=MAX_REQUEST_BYTES)


def _retention_options(command):
    command.add_argument("--live-retention-seconds", type=int, default=LIVE_RETENTION_SECONDS)
    command.add_argument("--sandbox-retention-seconds", type=int, default=SANDBOX_RETENTION_SECONDS)


def _has_operational_history(store):
    with store._connection() as connection:
        return bool(connection.execute(
            "SELECT EXISTS(SELECT 1 FROM sqlite_master WHERE type='table' "
            "AND name IN ('operational_requests', 'operational_metadata', 'operational_events'))"
        ).fetchone()[0])


def _operational_store_ready(store):
    with store._connection() as connection:
        tables = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name IN ('operational_requests', 'operational_metadata', 'operational_events')"
        )}
        if tables != {"operational_requests", "operational_metadata", "operational_events"}:
            return False
        return connection.execute(
            "SELECT COUNT(*) FROM operational_metadata WHERE singleton=1 "
            "AND config_sha256 IS NOT NULL AND timezone_sha256 IS NOT NULL"
        ).fetchone()[0] == 1


def _parser():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    initialize_parser = commands.add_parser("init", help="Fresh ignored runtime directory and credentials")
    initialize_parser.add_argument("--output", type=Path, required=True)
    initialize_parser.add_argument("--with-fixture", action="store_true")
    run_demo = commands.add_parser("demo", help="Synthetic end-to-end scenario; fresh output directory")
    run_demo.add_argument("--output", type=Path, required=True)
    for name in ("report", "serve"):
        command = commands.add_parser(name)
        command.add_argument("--db", type=Path, required=True)
        for field in ("start", "end", "as-of", "baseline-start", "baseline-end", "model-version"):
            command.add_argument("--" + field)
        command.add_argument("--baseline-previous-window", action="store_true")
        command.add_argument("--thresholds", type=Path)
        command.add_argument("--service-window-seconds", type=float, default=SERVICE_WINDOW_SECONDS)
        command.add_argument("--model-window-seconds", type=int, default=MODEL_WINDOW_SECONDS)
        command.add_argument("--sandbox-window-seconds", type=int, default=SANDBOX_WINDOW_SECONDS)
        if name == "report":
            command.add_argument("--output", type=Path)
            command.add_argument("--mode", choices=MODES, default="live")
        else:
            command.add_argument("--host", default="127.0.0.1")
            command.add_argument("--port", type=int, default=8002)
            command.add_argument("--ingest-token-file", type=Path)
            command.add_argument("--read-token-file", type=Path)
            command.add_argument("--report-interval-seconds", type=float, default=REPORT_INTERVAL_SECONDS)
            _retention_options(command)
    labels = commands.add_parser("labels")
    labels.add_argument("--db", type=Path, required=True)
    labels.add_argument("--input", type=Path, required=True)
    labels.add_argument("--match-flight", action="store_true",
                        help="Match BTS flight identity instead of internal prediction_id")
    labels.add_argument("--available-at", help="Publication/availability timestamp for flight labels")
    labels.add_argument("--model-version", help="Optionally match one recorded model version")
    labels.add_argument("--input-format", choices=("auto", "csv", "jsonl"), default="auto",
                        help="Flight-label format; use --input - for piped data")
    labels.add_argument("--require-all-matched", action="store_true",
                        help="Reject the whole import if any eligible flight has no prior prediction "
                             "(default: skip and report unmatched_flights)")
    ship = commands.add_parser("ship")
    ship.add_argument("--db", type=Path, required=True)
    ship.add_argument("--target", default=os.environ.get("MONITORING_URL"))
    ship.add_argument("--token-file", type=Path)
    ship.add_argument("--ca-file", type=Path, default=os.environ.get("MONITORING_CA_FILE"),
                      help="Additional trusted PEM CA for HTTPS; server identity is still verified")
    ship.add_argument("--batch-size", type=int, default=100)
    ship.add_argument("--interval", type=float, default=0, help="0 sends one batch then exits")
    ship.add_argument("--allow-http", action="store_true", help="Explicit opt-in for trusted private HTTP")
    ship.add_argument("--operational-store", action="store_true",
                      help="Require an initialized operational database and disable generic cleanup")
    _retention_options(ship)
    status = commands.add_parser("status")
    status.add_argument("--db", type=Path, required=True)
    backup = commands.add_parser("backup")
    backup.add_argument("--db", type=Path, required=True)
    backup.add_argument("--output", type=Path, required=True)
    export = commands.add_parser("export-labelled",
                                 help="Labelled live predictions of a window as CSV plus metadata, for DVC")
    export.add_argument("--db", type=Path, required=True, help="Use a backup copy, not the live ledger")
    export.add_argument("--output", type=Path, required=True,
                        help="New file path (.csv.gz for gzip); <path>.meta.json is also written")
    export.add_argument("--day", help="One complete UTC day, YYYY-MM-DD; needs --as-of 12 h after it ends")
    export.add_argument("--start", help="Inclusive UTC window start (ISO with offset)")
    export.add_argument("--end", help="Exclusive UTC window end (ISO with offset)")
    export.add_argument("--as-of", help="Only labels available by this time; default now")
    export.add_argument("--mode", action="append", choices=MODES, dest="modes",
                        help="Repeatable; default live and manual (sandbox rows are pruned after 24 h)")
    sink = commands.add_parser("sink", help="Local/private Alertmanager test receiver")
    sink.add_argument("--output", type=Path, required=True)
    sink.add_argument("--token-file", type=Path)
    sink.add_argument("--host", default="127.0.0.1")
    sink.add_argument("--port", type=int, default=8003)
    return parser


def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            _output(initialize(args.output, args.with_fixture))
            return 0
        if args.command == "demo":
            _output(demo(args.output))
            return 0
        if args.command == "sink":
            from laia_flights.monitoring.sink import create_sink_app
            from laia_flights.monitoring.transport import read_secret
            _serve(create_sink_app(args.output, read_secret(args.token_file, env_name="MONITORING_READ_TOKEN")),
                   args.host, args.port)
            return 0
        # Reading the wrong path must not silently create a fresh empty database.
        if args.command != "serve" and not args.db.is_file():
            raise ValueError("Monitoring database does not exist")
        if args.command == "backup":
            backup_database(args.db, args.output)
            _output({"backup": str(args.output)})
            return 0
        if args.command in ("serve", "ship") and min(args.live_retention_seconds, args.sandbox_retention_seconds) <= 0:
            raise ValueError("Retention durations must be positive")
        if args.command == "ship" and args.operational_store and not args.db.is_file():
            print("An initialized operational database is required.", file=sys.stderr)
            return 2
        store = MonitoringStore(args.db)
        if args.command == "report":
            _output(report_for(store, mode=args.mode, **_options(args)), args.output)
        elif args.command == "export-labelled":
            _output(export_labelled(store, args.output, start=args.start, end=args.end, as_of=args.as_of,
                                    modes=tuple(args.modes) if args.modes else EXPORT_MODES, day=args.day))
        elif args.command == "labels":
            if args.match_flight:
                try:
                    rows, ineligible = _flight_labels(args.input, available_at=args.available_at,
                                                      input_format=args.input_format)
                    result = store.import_flight_labels(rows, model_version=args.model_version,
                                                        require_all_matched=args.require_all_matched)
                except ValueError as exc:
                    print(f"Flight label import rejected; no labels written. {exc}", file=sys.stderr)
                    return 2
                _output({**result, "ineligible_rows": ineligible})
            else:
                if (args.available_at is not None or args.model_version is not None
                        or args.input_format != "auto" or args.require_all_matched):
                    raise ValueError("Flight-match options require --match-flight")
                with args.input.open(encoding="utf-8") as stream:
                    rows = [json.loads(line) for line in stream if line.strip()]
                _output(store.import_labels(rows))
        elif args.command == "status":
            _output(store.queue_status("central"))
        elif args.command == "serve":
            if _has_operational_history(store):
                print("Use a separate monitoring database; serving would prune operational history.",
                      file=sys.stderr)
                return 2
            from laia_flights.monitoring.transport import read_secret
            app = create_monitoring_app(store,
                   ingest_token=read_secret(args.ingest_token_file),
                   read_token=read_secret(args.read_token_file, env_name="MONITORING_READ_TOKEN"),
                   report_options=_options(args), report_interval_seconds=args.report_interval_seconds,
                   live_retention_seconds=args.live_retention_seconds,
                   sandbox_retention_seconds=args.sandbox_retention_seconds)
            try:
                _serve(app, args.host, args.port)
            finally:
                app.extensions["stop_monitoring_worker"]()
        elif args.command == "ship":
            from laia_flights.monitoring.transport import read_secret, ship_once
            import math
            if not math.isfinite(args.interval) or args.interval < 0:
                raise ValueError("Shipping interval must be finite and nonnegative")
            if args.operational_store and not _operational_store_ready(store):
                print("An initialized operational database is required.", file=sys.stderr)
                return 2
            token = read_secret(args.token_file)
            failures = 0
            next_cleanup = time.monotonic()
            operational_warning = False
            while True:
                delay = args.interval
                try:
                    result = ship_once(store, args.target, token, batch_size=args.batch_size,
                                       allow_http=args.allow_http, ca_file=args.ca_file)
                    _output(result)
                    failures = 0
                    if result["pending_count"]:
                        delay = 0  # drain a healthy backlog without a rate bottleneck
                except TransportError:
                    # A network failure never touches inference. Preserve cursor
                    # and queue, retry in this isolated worker, redact diagnostics.
                    print("Shipping failed; durable queue retained", file=sys.stderr)
                    if not args.interval:
                        return 1
                    failures = min(failures + 1, 6)
                    delay = min(60, args.interval * 2 ** failures)
                if time.monotonic() >= next_cleanup:
                    if args.operational_store or _has_operational_history(store):
                        if not operational_warning:
                            print("Operational history detected; monitoring retention cleanup is disabled.",
                                  file=sys.stderr)
                            operational_warning = True
                    else:
                        try:
                            store.prune(retention_cutoffs(datetime.now(timezone.utc), args.live_retention_seconds,
                                                          args.sandbox_retention_seconds), checkpoint_name="central")
                        except sqlite3.Error:
                            print("Monitoring retention cleanup failed. Retrying in 60 seconds.", file=sys.stderr)
                    next_cleanup = time.monotonic() + 60
                if not args.interval:
                    break
                time.sleep(delay)
        return 0
    except ReinitializationRequired as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except (ValueError, TypeError, OSError, TransportError, sqlite3.Error) as exc:
        # Operator arguments may contain URLs/secrets. Do not echo their values.
        print(f"Monitoring operation failed ({type(exc).__name__}); check configuration and storage", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
