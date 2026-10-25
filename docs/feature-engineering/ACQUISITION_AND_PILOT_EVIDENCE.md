# Acquisition and bounded baseline evidence — 25 October 2026

Requester: **jnmonsanto**. Executed locally by Codex; no deployment or shared registry write. This record separates acquisition checks, synthetic verification and real pilot measurements.

## Acquisition

Official source: https://www.transtats.bts.gov/PREZIP/ — Reporting Carrier On-Time Performance (1987-present), geography All, all columns, development years 2022–2023. Per-archive integrity, source URLs, header lists, sizes, timestamps and SHA-256 are in the Git-ignored `data/raw/bts/manifest.json`. A portable metadata copy is saved separately after acquisition completes. Raw archive checks do not imply that every row is eligible, unique or valid.

January 2022 complete-row audit (raw, before eligibility filtering): **537,902 rows**, Flights exactly `1.00` in all rows, Tail_Number present in **529,429**, missing in **8,473**. This verifies the constant value in that month only. No tail-outcome performance experiment was run, and a populated tail value does not establish pre-cutoff availability.

## Real two-month pilot

Purpose: verify full-column CSV/ZIP ingestion, shared feature derivation, train-only fitting, validation scoring, export and reload/API behavior. This is not a final feature/model selection experiment.

Inputs: January 2022 training and January 2023 validation only, original official full archives. Neither October–December 2023 data nor outcomes were supplied to this pilot. Reservoir sample maximum **2,000 records per period**, seed42, no class balancing. Model: regularized multinomial logistic baseline, default cyclical feature profile, train-fitted DictVectorizer/MaxAbsScaler.

| Check | Training January 2022 | Validation January 2023 |
| --- | --- | --- |
| Raw rows | 537,902 | 538,837 |
| Cancelled (first exclusive exclusion) | 33,256 | 10,295 |
| Diverted (remaining records) | 1,117 | 1,345 |
| Eligible with valid predictors | 503,528 | 527,197 |
| Invalid predictor, otherwise eligible | 1 | 0 |
| Selected sample | 2,000 | 2,000 |

Counts reconcile to 1,076,739 raw records. No other exclusions were reported in these two months by this implementation. This does not replace an independent full-population eligibility/quality audit. Duplicate rows/composite-key collisions are not yet investigated; potential repeated raw records remain a stated limitation.

Validation metrics: macro-F1 **0.309377**, accuracy **0.772000**, severe recall **0.012195**, severe average precision **0.099382**, macro OvR AUC **0.538378**, log loss **0.743087**. Validation support: on_time1577, moderate259, severe164. Severe predictions correctly identify **2 of164** severe flights. This low minority-class recall does not justify adopting the model; broader EDA, controlled weighting/feature/model comparisons and resource-aware scaling remain necessary.

Elapsed sampler/fit/validation time: **56.20s** on the local machine; this is not a VM benchmark and excludes later hash/export overhead. No peak-memory/inference-latency claim was measured.

Local ignored outputs: `artifacts/flight-pilot-20261025/report.json`, `feature_config.json`, `predictor.joblib`. The report records source SHA/dirty state/source-file hashes, full config, input data hashes, sample supports and metrics. Its predictor SHA-256 is `d9257b1603dc35990a2ec4d2c9d59497596b161721dfbf38eea9358fa3fae931`. Only this freshly produced trusted artifact was reloaded for an API smoke: duplicate-count/order response and structured rejection of a numeric string passed. No historical model binary was deserialized.

## Verification scope

- Current local full pytest suite: **140 passed, 3 skipped**. Skips require `LAIA_ROLLOUT_TEST_IMAGE` for the pre-existing Docker rollout checks; no fresh Docker image was built in this task.
- Flight tests cover strict required types, booleans/nonfinite/huge numbers, date/clock parsing, calendar/cyclic encodings, alias conflicts, prohibited/unverified fields, disjoint split edges, protected test labels, unknown categories, serialization/API parity, batch ordering, payload bounds and configuration mismatch.
- Fresh-kernel notebook execution passed using an explicit synthetic fixture with train/validation rows and unusable protected-test labels. Executed output stays under `/tmp`; the repository notebook has no stored outputs. Its subsequent split assertions were updated to read the shared config; final execution is rechecked before handoff.
- The complete predictor CLI also passed a temporary synthetic train/validation/test integration test; neither synthetic test proves model quality.
- `uv pip check`: all71 installed test/notebook packages compatible. Original Iris tests still pass. The separate flight service is not included in the current Iris Docker build/delivery flow.
- No MLflow server, GitHub checks, VM service, evaluator schema, deployment or final test performance was verified here. No commit, push, branch change or staging occurred.

## Next review

Validate the shared field/type/time conventions and pilot exclusions first. Then use training-only EDA and the disjoint validation period to compare numeric/textual/cyclic profiles, feature ablations and suitable class weighting/challengers. Freeze that procedure before a separate one-time final test. Do not tune against held-out test outcomes or treat this January-only sample as a production model.

## Completed acquisition verification

All24 expected monthly archives are present, each with109 named columns. Recomputed every archive SHA-256 and size against its manifest; all match. No partial downloads remain. Compressed bytes: **673,536,711**; combined original CSV bytes: **6,130,340,025** (retained inside ZIPs). [Portable source metadata](BTS_SOURCE_MANIFEST.json) preserves exact source URLs/timestamps, headers and checksums; raw data remains ignored locally. This check does not expose or evaluate test outcomes.
