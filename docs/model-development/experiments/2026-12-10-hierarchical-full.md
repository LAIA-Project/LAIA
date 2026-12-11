# Full-scale hierarchical research comparison — 10 December 2026

José Nuno Monsanto authorized this local, five-seed comparison. It is
production-scale research, **not a production-ready implementation or an
independent final test**.

## Design and boundaries

The same natural-prevalence populations and features were used for both
models: 200,000 January–September 2022 training flights, 10,000 October
calibration flights, 10,000 November–December decision-selection flights,
and 10,000 January–September 2023 validation flights. Labels in an earlier
partition had to be available before the next, with a conservative 48-hour
boundary buffer. The validation identities match the earlier 10,000-flight
comparison exactly: 7,793 on-time, 1,452 moderate, and 755 severe.

The flat model is LightGBM; the cascade uses LightGBM for any delay and
CatBoost for severity conditional on delay. Each is calibrated on the
calibration period; the later decision period selects class multipliers
from a nine-choice grid for macro-F1. All five seeds selected `[1, 2, 2]`
for both approaches. The models use 30 logical inputs including historical
probabilities and other approved context: the flat and disruption stages
have 780 encoded dimensions, while the severity stage has 30 native-category
columns. Train, calibration and decision samples differ from the earlier
production-style study.

## Results on the shared validation flights

Five-seed means; counts are per 10,000 flights. Flat results were identical
across seeds under this setup.

| Metric | Flat LightGBM | Hierarchical |
| --- | ---: | ---: |
| Macro-F1 | 0.406953 | 0.404415 |
| Accuracy | 76.15% | 76.27% |
| Severe precision | 32.26% | 33.92% |
| Severe recall | 7.95% | 8.77% |
| Severe true alerts | 60.0 | 66.2 |
| Severe false alerts | 126.0 | 129.4 |
| Severe average precision | 0.179301 | 0.179044 |
| Log loss | 0.624396 | 0.625356 |

Hierarchical seed 42, for example, detected 68 of 755 severe flights and
missed 687; it raised 132 false severe alerts. The cascade did not beat
the matched flat model on mean macro-F1. Both approaches miss most severe
flights at their selected decision policies.

The earlier fixed-recipe LightGBM baseline scored macro-F1 0.383985 and
severe recall 43.31% on the matched flights; its history alternative scored
0.386398 and 43.84%. The present methods trade much higher precision and
accuracy for far lower severe recall. The last verified *deployment record*
identified a tree, not LightGBM: on the matched flights it scored 0.324825
macro-F1, 75.96% accuracy, 16.67% severe precision and 1.19% severe recall.
This is historical artifact evidence, not a check of the current live
service. These are comparisons of different training and decision protocols,
not causal attribution to features or model architecture.

## Provenance and limitations

The original full run indexed 11,843,885 source rows and created 47 feature
batches but failed before training because of CatBoost thread configuration.
After a correction, recovery reproduced the original four partition hashes
exactly and wrote verified JSONL caches, then crashed at seed 42 with native
exit code 139 and no established cause. The successful cache-only retry
rechecked input, source and partition hashes and used one CPU thread with
Python fault handling. Its ten model hashes and five individual result files
match the final report. One-thread success does not prove the crash cause.

Final BTS schedules and event receipt are simulated rather than verified
historical snapshots; early-2022 history is incomplete. Aircraft assignment,
weather and live-queue data were unavailable. The 2023 validation set has
been reused for model selection and is not an independent final test;
five seeds do not quantify temporal or sampling uncertainty. Q4 2023 was not
accessed. The research alternative is not integrated into ordinary serving,
monitoring, DVC/MLflow or delivery. Release requires separate evidence and
authorization; no deployment, publication, commit or push occurred.

The ignored [result directory](../../../artifacts/hierarchical-full-2026-12-10-cached/)
contains all ten saved models, per-seed metrics and the
[machine-readable report](../../../artifacts/hierarchical-full-2026-12-10-cached/report.json),
whose SHA-256 is
`cfe0d42a20a7a9fc06f9c0768d72eeab87b70721a0e5066659e6692dbf0d2ecd`.
These local artifacts are not DVC-verified and may not exist in another
checkout. Deserialize only trusted artifacts.
