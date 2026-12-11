"""Run the approved production-scale, simulated-BTS hierarchical comparison."""
import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import random

import joblib

from laia_flights.data import csv_record, iter_csv
from laia_flights.data.airport_timezones import load_airport_timezones
from laia_flights.data.hierarchical_disk_replay import IndexedBTSReplay
from laia_flights.features import InputError, fingerprint, load_config
from laia_flights.features.ablation import subset_config
from laia_flights.features.hierarchical_priors import _utc
from laia_flights.training.compact import recipes
from laia_flights.training.compact_data import Reservoir
from laia_flights.training.configuration import load_experiment_config
from laia_flights.training.execution import execution_context
from laia_flights.training.hierarchical_research import _source_tree_hash, fit_paired_research


_START = date(2022, 1, 1)
_END = date(2023, 10, 1)
_PERIODS = (
    (date(2022, 1, 1), date(2022, 10, 1), 200000),
    (date(2022, 10, 1), date(2022, 11, 1), 10000),
    (date(2022, 11, 1), date(2023, 1, 1), 10000),
)


def _sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _content_hash(items):
    digest = hashlib.sha256()
    for item in items:
        data = json.dumps(
            [item.identity, _utc(item.cutoff).isoformat(), _utc(item.label_available_at).isoformat(),
             item.label, item.features], sort_keys=True, separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def _write_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")


def _progress(stage, **values):
    print(json.dumps({"stage": stage, **values}), flush=True)


def fit_models(partitions, *, seed, threads, lightgbm_parameters=None, catboost_parameters=None):
    """Train through the existing CPU thread-control context."""
    plan = {"threads_per_worker": threads}
    devices = {name: {"device": "cpu"} for name in ("lightgbm", "catboost")}
    with execution_context(plan, devices):
        return fit_paired_research(
            *partitions, seed=seed, lightgbm_parameters=lightgbm_parameters,
            catboost_parameters=catboost_parameters,
        )


def materialize(index, populations, *, max_context_rows):
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    batches = {}
    identity_partition = {}
    for partition, flights in enumerate(populations):
        for flight in flights:
            if flight.identity in identity_partition:
                raise ValueError("Target populations overlap")
            identity_partition[flight.identity] = partition
            bucket = (_utc(flight.scheduled_at) - epoch).days // 14
            batches.setdefault(bucket, []).append(flight)
    partitions = [[] for _ in populations]
    for number, bucket in enumerate(sorted(batches), 1):
        examples, _ = index.prepare_batch(batches[bucket], max_context_rows=max_context_rows)
        for example in examples:
            partitions[identity_partition[example.identity]].append(example)
        _progress("features", batch=number, batches=len(batches), targets=len(examples))
    for partition in partitions:
        partition.sort(key=lambda item: (item.cutoff, item.identity))
    if [len(items) for items in partitions] != [len(items) for items in populations]:
        raise ValueError("Materialized target counts do not match selected populations")
    return partitions


def save_seed_results(output, base, partitions, *, seed, threads):
    _progress("training", seed=seed)
    models, metrics = fit_models(partitions, seed=seed, threads=threads)
    if seed == 42:
        sample = [partitions[0][0].features]
        flat = models["flat"].model.named_steps["researchrepresentation"]
        severity = models["hierarchical"].model.severity_estimator_.named_steps[
            "nativecategoricalrepresentation"
        ]
        base["encoded_dimensions"] = {
            "flat_and_disruption": int(flat.transform(sample).shape[1]),
            "severity_native": int(severity.transform(sample).shape[1]),
        }
    hashes = {}
    for name, predictor in models.items():
        path = output / f"{name}-seed-{seed}.joblib"
        with path.open("xb") as stream:
            joblib.dump(predictor, stream)
        hashes[name] = _sha(path)
    base["seeds"][str(seed)] = {"metrics": metrics, "artifacts_sha256": hashes}
    _write_json(output / f"seed-{seed}.json", base["seeds"][str(seed)])
    _progress("completed_seed", seed=seed)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", nargs="+", type=Path, required=True)
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--recipe", type=Path, required=True)
    parser.add_argument("--airport-timezones", type=Path, required=True)
    parser.add_argument("--airport-source-sha256", required=True)
    parser.add_argument("--validation-identities", type=Path, required=True)
    parser.add_argument("--schedule-publication-at", type=datetime.fromisoformat, required=True)
    parser.add_argument("--max-source-rows", type=int, required=True)
    parser.add_argument("--max-context-rows", type=int, required=True)
    parser.add_argument("--threads", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.exists() or args.output.is_symlink() or not args.output.parent.is_dir():
        parser.error("Output must be a new path with an existing parent")
    if args.threads < 1:
        parser.error("Threads must be positive")
    data_paths = sorted(args.data)
    if len(data_paths) != len(set(data_paths)):
        parser.error("Input paths must be unique")
    validation_bytes = args.validation_identities.read_bytes()
    validation_ids = validation_bytes.decode("utf-8").splitlines()
    if len(validation_ids) != 10000 or len(set(validation_ids)) != 10000 or any(not x for x in validation_ids):
        parser.error("Expected 10,000 unique previous-validation identities")
    validation_set = set(validation_ids)
    features = load_config(args.features)
    recipe = recipes(load_experiment_config(args.recipe), features)
    if len(recipe) != 1:
        raise ValueError("The fixed baseline encoding must resolve to one recipe")
    features = subset_config(features, recipe[0]["features"])
    zones = load_airport_timezones(args.airport_timezones, expected_sha256=args.airport_source_sha256)
    source_tree_sha = _source_tree_hash()
    input_hashes = {str(path): _sha(path) for path in data_paths}
    entrypoint_hash = _sha(Path(__file__).resolve())
    reservoirs = [Reservoir(limit, f"hierarchical-full-42-{index}")
                  for index, (_, _, limit) in enumerate(_PERIODS)]
    selected_validation = {}
    validation_replacements = Reservoir(1000, "hierarchical-full-42-validation-replacements")
    exclusions = Counter()
    args.output.mkdir()
    _write_json(args.output / "feature_config.json", features)
    _progress("indexing", archive_count=len(data_paths))

    def observe(raw, flight, observed, label):
        day = flight.scheduled_at.date()
        selected_period = None
        for index, (start, end, _) in enumerate(_PERIODS):
            if start <= day < end:
                # The two-day buffer safely precedes any next-period UTC cutoff.
                boundary = datetime.combine(end, datetime.min.time(), timezone.utc) - timedelta(days=2)
                if (_utc(flight.scheduled_at) - timedelta(hours=2) >= boundary
                        or _utc(observed.available_at) >= boundary):
                    exclusions[f"period_{index}_temporal_buffer"] += 1
                    return
                selected_period = index
                break
        in_validation = date(2023, 1, 1) <= day < _END
        if selected_period is None and not in_validation:
            return
        try:
            csv_record(raw, features)
        except InputError:
            exclusions["invalid_target_predictors"] += 1
            return
        if selected_period is not None:
            reservoirs[selected_period].add(flight)
        elif flight.identity in validation_set:
            if flight.identity in selected_validation:
                raise ValueError("Duplicate prior validation target")
            selected_validation[flight.identity] = flight
        else:
            validation_replacements.add(flight)

    with IndexedBTSReplay(
        args.output / "context.sqlite", features, zones,
        history_start=_START, history_end=_END,
        schedule_publication_at=args.schedule_publication_at,
        max_source_rows=args.max_source_rows,
    ) as index:
        source = index.ingest(iter_csv(data_paths), on_eligible=observe,
                              on_progress=lambda count: _progress("indexing", source_rows=count))
        if {str(path): _sha(path) for path in data_paths} != input_hashes:
            raise ValueError("Source archives changed during indexing")
        missing_validation = validation_set - set(selected_validation)
        if len(missing_validation) > len(validation_replacements.items):
            raise ValueError("Insufficient eligible replacement validation targets")
        replacements = random.Random("hierarchical-full-42-replacement-selection").sample(
            validation_replacements.items, len(missing_validation),
        )
        populations = [r.items for r in reservoirs] + [
            [selected_validation[identity] for identity in validation_ids if identity in selected_validation]
            + replacements
        ]
        if [len(items) for items in populations] != [200000, 10000, 10000, 10000]:
            raise ValueError("One or more periods have fewer than the required eligible targets")
        _write_json(args.output / "targets.json", [[flight.identity for flight in items] for items in populations])
        _progress("indexed", counts=source["counts"], eligible=[r.seen for r in reservoirs])
        partitions = materialize(index, populations, max_context_rows=args.max_context_rows)
    if [len(items) for items in partitions] != [200000, 10000, 10000, 10000]:
        raise ValueError("Materialized target counts do not match selected populations")
    if _source_tree_hash() != source_tree_sha or _sha(Path(__file__).resolve()) != entrypoint_hash:
        raise ValueError("Research source changed during feature construction")
    base = {
        "scope": "offline_research_only", "release_permitted": False,
        "lineage": "explicit_local_inputs_not_dvc_verified",
        "schedule_source": "simulated_bts_final_schedule",
        "event_availability": "simulated_at_event",
        "schedule_publication_at": args.schedule_publication_at.isoformat(),
        "airport_timezone_sha256": zones.sha256,
        "timezone_rules_identity": "unverified_system_zoneinfo",
        "source_archives_sha256": input_hashes, "source": source,
        "source_tree_sha256": source_tree_sha, "entrypoint_sha256": entrypoint_hash,
        "feature_config_sha256": fingerprint(features),
        "validation_identity_file_sha256": hashlib.sha256(validation_bytes).hexdigest(),
        "partition_counts": [len(items) for items in partitions],
        "partition_content_sha256": [_content_hash(items) for items in partitions],
        "partition_class_counts": [dict(Counter(item.label for item in items)) for items in partitions],
        "selection_exclusions": dict(exclusions),
        "sampling": "deterministic natural-prevalence reservoirs; prior validation identities where eligible",
        "validation_matches_previous": not missing_validation,
        "prior_validation_missing_or_ineligible": len(missing_validation),
        "periods": [[start.isoformat(), end.isoformat(), count] for start, end, count in _PERIODS],
        "temporal_buffer": "exclude training/calibration/decision cutoffs or labels within 48h of next period",
        "cutoff": "scheduled_departure_minus_2_hours",
        "source_row_budget": args.max_source_rows,
        "context_row_budget_per_batch": args.max_context_rows,
        "threads_per_model": args.threads,
        "runtime": {
            "python": platform.python_version(),
            **{name: importlib.metadata.version(name) for name in
               ("numpy", "pandas", "scipy", "scikit-learn", "lightgbm", "catboost")},
        },
        "logical_feature_names": sorted(partitions[0][0].features),
        "evaluation_feature_missing_counts": {
            name: sum(item.features[name] is None for item in partitions[3])
            for name in partitions[0][0].features
        },
        "lightgbm_parameters": {},
        "catboost_parameters": {"loss_function": "Logloss"},
        "numeric_scaling": "none",
        "seeds": {},
        "limitations": [
            "Final BTS schedules and event receipt times are simulated, not verified historical snapshots.",
            "Aircraft assignment, weather and live queue features are unavailable.",
            "Early 2022 history is incomplete because source data start in 2022.",
            "Schedules after the protected September 2023 boundary are unavailable to local replay.",
            "Training, calibration and decision samples differ from the prior production-style training sample.",
            "The 2023 validation set has been reused and is not an independent final test.",
        ],
    }
    _write_json(args.output / "input_evidence.json", base)
    for seed in range(42, 47):
        save_seed_results(args.output, base, partitions, seed=seed, threads=args.threads)
    if _source_tree_hash() != source_tree_sha or _sha(Path(__file__).resolve()) != entrypoint_hash:
        raise ValueError("Research source changed during training")
    _write_json(args.output / "report.json", base)
    _progress("completed", report=str(args.output / "report.json"))


if __name__ == "__main__":
    main()
