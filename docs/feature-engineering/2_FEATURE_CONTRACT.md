# Shared flight feature contract and first implementation

> **Current navigation, 8 November 2026:** deterministic extraction now lives in
> [`features/__init__.py`](../../laia_flights/features/__init__.py). The notebook is
> [training-only descriptive feature evidence](11_FEATURE_ONLY_NOTEBOOK.md), not the
> historical L03 model tournament. Iris has been retired; frozen flight Delivery
> remains pending configurable-model integration. Earlier dated behavior below
> is preserved as provenance, not a claim of current runtime/notebook behavior.

> **25 October 2026 — L03 analysis extension:** the notebook now executes violin/categorical plots, training-only H/FDR/effect-size and inner-training ROC-AUC selection, PCA/LDA diagnostics and a bounded72-configuration comparison. See [4_L03_FEATURE_EXPERIMENTS.md](4_L03_FEATURE_EXPERIMENTS.md). Earlier descriptions of these techniques as follow-up work below refer to the initial minimal baseline; larger-sample validation, frozen final testing and promotion remain pending.

25 October 2026 — requested by **jnmonsanto**, implemented with Codex. This is the first local adaptation of L03, not a deployed flight system or a final model evaluation.

## Configuration and code

[`configs/flight_features.json`](../../configs/flight_features.json) is the single editable definition of raw input types/aliases, active feature profile, time conventions, limits and disjoint data windows. [`laia_flights/features.py`](../../laia_flights/features/__init__.py) validates the configuration and implements deterministic extraction. Training, notebook and flight API import this code. No parallel API-only feature calculations exist.

[`notebooks/01_flight_feature_analysis.ipynb`](../../notebooks/01_flight_feature_analysis.ipynb) is the current path of the notebook originally adapted from L03's EDA, baseline and reflection sequence; it now performs feature-only descriptive analysis. [`scripts/training/train_flights.py`](../../scripts/training/train_flights.py) provides a reproducible bounded baseline; [`flight_app.py`](../../flight_app.py) starts the separate flight service. The statements below about preserving/deploying Iris describe the original adaptation, not current flight Delivery; Iris has since been retired.

The complete predictor contains a deep copy of its feature configuration, the fitted category vocabulary/scaler and estimator. API construction checks the configuration SHA-256 against the artifact. Changing the profile requires retraining; an API must not reinterpret an existing estimator with different features.

## Raw acquisition versus model inputs

The requester selected **full official monthly snapshots with all columns**, superseding the earlier recommendation to download only 19 fields. Preserve outcomes and diagnostics in the immutable raw archives; never allow them into the feature pipeline. The historical compact checklist remains useful for auditing required fields, not restricting acquisition.

The downloader discovers actual official links in the [BTS archive index](https://www.transtats.bts.gov/PREZIP/), including filename variants. It saves compressed ZIPs without extracting members and verifies ZIP CRC, a single CSV, required reporting-table headers and first-row month. The manifest records URL, acquisition timestamp, file size/SHA-256, all headers and uncompressed size. These are archive integrity/schema checks; they do not prove every row's quality, monthly coverage or uniqueness. Full row-level audit remains a later step.

Run from the repository root with Python 3.10:

```bash
python -m scripts.data.download_bts --output data/raw/bts
```

Default scope: all 24 reporting-carrier months in 2022–2023, geography All, all published columns. Two concurrent transfers, bounded retries, atomic final files and a resumable checksum manifest. Existing files lacking matching manifest evidence are not silently overwritten. A failed `.part` file is not a completed archive. Data and generated artifacts are ignored by Git and excluded by the unchanged Docker allowlist. No raw data is published.

## Feature roles and justification

| Raw field | Baseline use | Why it is available/useful; limitation |
| --- | --- | --- |
| FL_DATE | Year, month, day of month, weekday | Published scheduled flight date. Supports seasonality/calendar hypotheses, not actual timestamps. Year is constant in 2022-only training; no learned year trend can be claimed. |
| CRS_DEP_TIME | Hour/minute or cyclic minute-of-day | Scheduled origin-local time is known before departure. Actual departure time/delay is prohibited. |
| OP_UNIQUE_CARRIER | Nominal category | Scheduled carrier can affect operating patterns; verify evaluator reporting/operating identity semantics before freezing production contract. |
| ORIGIN / DEST | Nominal categories | Scheduled route endpoints may reflect congestion/route structure. Category effects are associations, not proof of causation. Origin also supports required subgroup reporting. |
| CRS_ELAPSED_TIME | Numeric minutes | Planned duration, known in advance; avoids invalid subtraction across local airport clocks. |
| DISTANCE | Numeric miles | Planned route length. Validate redundancy with duration through ablation. |
| CRS_ARR_TIME | Separate arrival-clock profile | Planned destination-local arrival is known before departure even though arrival occurs later. Never substitute actual arrival time. |
| Tail_Number / TAIL_NUM | Retained, excluded from model profiles | Plausible aircraft effects need investigation, but retrospective aircraft identity is not an as-of-cutoff assignment snapshot. Tail number is nominal, not an ordered number. |
| Flights / FLIGHTS | Retained, audit only | BTS calls this Number of Flights, not an aircraft lifetime-flight counter. January 2022 audit found 1.00 in every one of 537,902 rows, giving no within-month discrimination. Do not invent utilization from this value. |
| ARR_DELAY | Target only | Actual arrival outcome is supervision. It is unknowable at prediction time. |
| CANCELLED / DIVERTED | Eligibility only | Define the completed-flight development population; never predictor inputs. |
| Actual times, departure delay, taxi/wheels times, delay causes, diversion details | Raw diagnostics only | Observed after the cutoff or retrospectively attributed. Transformations, missingness flags and projections cannot make them legal. |

Sources: [BTS field dictionary](https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ), [reporting directive effective 2019, aircraft substitution examples](https://www.bts.gov/topics/airlines-and-airports/number-31-technical-directive-time-reporting-effective-jan-1-2019). The directive describes the reported aircraft after operational substitutions; therefore its retrospective tail value does not establish what was known before scheduled departure. This is the reason for withholding it from the baseline, not a claim that aircraft effects cannot exist.

To explore aircraft utilization later, obtain an **as-of prediction-time aircraft assignment** and a history of prior flights whose events/labels were available at the cutoff. Define window, prior-history counts, cold-start fallback and serving state. Full-year tail totals or final aircraft identity can leak future information. Current configuration validation deliberately blocks TAIL_NUM/FLIGHTS/outcome fields from all model profiles; enabling aircraft experiments requires a reviewed data-availability change, not just toggling a boolean.

## Time extraction and encoding

| Quantity | Numeric representation | Text/category representation | Cyclic representation |
| --- | --- | --- | --- |
| Year | Calendar year | Year string | No cycle assumed |
| Month | 1–12 | English month name | sin/cos, period 12, offset 1 |
| Day of month | 1–28/29/30/31 | Day string | sin/cos, actual days in that month, offset 1 |
| Weekday | ISO Monday=1…Sunday=7 | English weekday name | sin/cos, period 7, offset 1 |
| Departure hour/minute | Hour 0–23 and minute 0–59 | Hour/minute categories | Combined minutes since midnight, period 1440 |
| Scheduled arrival | Optional separate extractor | Configurable category | Optional destination-local cycle, period 1440 |

Formula: `sin(2π(value-offset)/period)`, `cos(2π(value-offset)/period)`. Day-of-month normalization is an explicit modeling hypothesis: its phase changes with month length, so compare against numeric/text variants. Raw numeric components impose artificial distances; textual encodings remove arbitrary ordering but add sparse dimensions and unseen-category behavior. Cyclic encoding places adjacent clocks near each other across midnight, at the cost of smooth periodic assumptions. Encoding is selected through development validation, not visual separation or training scores.

All deterministic derivations are stateless and shared. Learned vocabulary/scaling fit on training only. English month/weekday names are deterministic category labels, not locale-dependent extra information. Categories are one-hot encoded, never arbitrarily ordered. Unknown category values receive no fitted category indicator; this behavior is independent of other rows in a batch. Baseline MaxAbs scaling retains sparse indicator values while scaling numeric magnitudes; alternative scalers are future controlled experiments.

FL_DATE is strict `YYYY-MM-DD`. HHMM is an integral JSON number; `925` means 09:25, `5` means 00:05. Values like `1260`, fractional clocks, numeric strings and booleans are rejected by the API. Current policy rejects `2400` rather than guessing date rollover; raw archives retain those rows and development preparation counts them as invalid predictors. Verify source/evaluator convention before revising that policy. CSV ingestion separately converts numeric text and then runs the same validator.

No UTC/epoch timestamp is generated: origin and destination clocks are local, timezones/DST and arrival-day rollover are not encoded in HHMM. Treating naive local clocks as UTC would fabricate temporal precision. Calendar features can still be extracted from the published date; actual departure/arrival timestamps remain prohibited regardless of encoding.

## Fixed train, validation and final test periods

All intervals are **start inclusive, end exclusive**, with validated ordering and no overlap:

| Role | Interval | Permitted use |
| --- | --- | --- |
| Train | [2022-01-01, 2023-01-01) | Fit model, vocabulary, scaler and any selection/projection |
| Validation | [2023-01-01, 2023-10-01) | Compare encodings, hyperparameters and feature ablations |
| Test only | [2023-10-01, 2024-01-01) | Evaluate the frozen procedure once in a later explicit evaluation step |

This implementation supersedes the adaptation proposal's expanding-fold default. It makes the requested completely separate roles explicit. Future rolling experiments need a separate specification and must not consume the final test period. No date shuffling or class-based reassignment across boundaries occurs.

`development_sample` checks date/split before label construction and skips test outcomes entirely. It streams the original CSV/ZIPs and independently reservoir-samples train and validation with fixed seeds; it does not balance validation classes. A bounded sample is not full-dataset performance evidence. Count population exclusions separately from invalid predictors and protected test rows. Final testing is deliberately absent from the development notebook/CLI.

## API behavior

The local contract is generated from the configuration: [`flight-openapi.json`](flight-openapi.json). A running flight app also exposes `/openapi.json`, reflecting its loaded artifact's active profile. Do not edit the generated file independently; regenerate it when changing the configuration/contract code. The schema describes canonical fields and aliases; runtime validation also enforces calendar/HHMM semantics.

POST `/classify`:

```json
{"instances":[{"FL_DATE":"2025-05-15","OP_UNIQUE_CARRIER":"AA","ORIGIN":"JFK","DEST":"LAX","CRS_DEP_TIME":925,"CRS_ELAPSED_TIME":350,"DISTANCE":2475}]}
```

Response shape: `{"classifications":["on_time"]}` (illustrative category, not a prediction claimed for that example).

The required raw fields are derived from the active profile. The default cyclic profile requires seven raw fields; the arrival ablation adds CRS_ARR_TIME. Client-computed calendar values are not required or trusted. Missing/null/invalid required values reject the whole batch with 400 and row/field details. Canonical and configured BTS names are accepted; supplying multiple aliases for the same input is rejected even if their values agree.

The default row-extra policy ignores unused fields; it never passes them to the estimator. This permits raw full-record payloads without granting predictor access to labels/outcomes. Set `extra_fields` to `reject` for a strict allowlisted payload if the evaluator supports it. The envelope itself permits only `instances`. Empty and oversized batches fail; default maximum 1000 rows and 2,000,000 body bytes are local provisional limits, pending evaluator requirements. Numeric strings, booleans and nonfinite numbers are rejected, not coerced. Wrong content type returns 415, oversized body 413, unavailable model 503, internal predictor failure 500 without raw exception disclosure.

One classification per row, original order and duplicates preserved; no partial batch response. `/health` reports readiness and config hash. Without an explicitly supplied trusted flight artifact, the service starts with validation available and returns 503 for valid classification requests; it never falls back to the Iris model or emits dummy predictions as production behavior.

## Local use and evidence gates

```bash
python -m pip install -r requirements-flight-dev.txt
python -m pytest -q
python -m scripts.training.train_flights --data data/raw/bts/*.zip --output artifacts/flight-baseline --profile cyclical --limit 10000
python flight_app.py --model artifacts/flight-baseline/predictor.joblib --port 8001
```

Use a new output directory. The artifact records full config, input checksums, source SHA/dirty state/source-file hashes, seed/sample counts, validation metrics and predictor checksum. This is local evidence; shared MLflow experiment/registry creation is not performed without specific external-write authorization. Do not deserialize untrusted historical artifacts. The service binds loopback for local review; Docker/deployment integration is deferred.

Next review: confirm the feature/type/time conventions, then run and discuss real-data EDA and controlled comparisons. Full raw population/duplicate audit, train-size scaling, PCA/LDA or tree/boosting challengers, shared experiment tracking, a one-time frozen final test, evaluator field compatibility and release integration remain further work. No claim of a chosen production winner is supported by synthetic tests or this initial notebook.
