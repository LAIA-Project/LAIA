# Reduced-input hierarchical pilot — 10 December 2026

José Nuno Monsanto authorized this bounded offline research run. It compares
two models using the same logical inputs and flight partitions, **not** the
deployed model. Neither output is approved for release.

## Design

- Simulated BTS context: 15 December 2022–5 January 2023, inclusive;
  390,276 source rows. Prediction cutoff: two hours before scheduled departure.
- Target flights: 5,000 training (18–24 December), 1,000 calibration
  (26–27 December), 1,000 decision selection (29–30 December), and 2,000
  evaluation (2–4 January 2023). Seed 42 and deterministic identity-hash
  ranking were used without class balancing. Eighteen calibration candidates
  whose labels were not available before the next selected period were
  excluded for temporal safety. Full selection details, counts, source hashes,
  feature configuration, timezone mapping and target identities are retained
  with the [local result](../../../artifacts/hierarchical-pilot-2026-12-10-v2/).
- Both models use the previously selected numeric calendar/departure and
  cyclic arrival recipe, plus the 16 approved research inputs. Natural,
  unweighted training, chronological calibration and decision selection
  were used. The flat and first-stage inputs had 531 encoded dimensions;
  the cascade's CatBoost stage used 30 columns with native categories.
- Final BTS schedules were assumed published on 1 December 2022; event receipt
  was simulated at event time. The 30-day prior has incomplete history:
  the context begins only three days before the first training date.
  Aircraft, weather and live-queue data were unavailable. This simulation
  cannot establish actual historical availability or live readiness.

## Evaluation

The evaluation sample contains 1,233 on-time, 421 moderate and 346 severe
flights; its severe prevalence is 17.3%. These three January days are not a
representative annual sample.

| Metric | Flat LightGBM | Hierarchical LightGBM/CatBoost |
| --- | ---: | ---: |
| Macro-F1 | 0.4090 | 0.3692 |
| Accuracy | 51.25% | 53.65% |
| Severe precision | 26.96% | 35.59% |
| Severe recall | 31.79% | 6.07% |
| Severe true / false alerts | 110 / 298 | 21 / 38 |
| Log loss | 0.9179 | 0.9230 |

The cascade had higher severe precision but missed 325 of 346 severe flights;
the flat model had better macro-F1 and much higher severe recall. The decision
selection sample had 7.8% severe prevalence, versus 17.3% in evaluation;
this is an observed difference, not proof of the cause of the result. A single
seed and short, different time periods do not establish temporal uncertainty,
generalizability or improvement over production. The previously reused 2023
data are not an untouched final test. Q4 was not accessed.

## Validation and provenance

The [machine-readable report](../../../artifacts/hierarchical-pilot-2026-12-10-v2/report.json)
contains full class metrics, confusion matrices, calibration diagnostics,
partition hashes and runtime versions. Both serialized model hashes were
verified; deserialize only trusted local artifacts. The result directory is
git-ignored and is not DVC-verified. Its report SHA-256 is
`1e1d76ae0a7a77b8f5868fb59ed0207067513e7a9260d2687d72a3be699d2aef`.

The first output at `artifacts/hierarchical-pilot-2026-12-10` is preserved
but **invalid for this feature set**: BTS `DepDelay` was not recognized and
the departure-delay context was missing. A targeted alias fix was regression
tested; 21 focused tests passed with warnings as errors and Ruff passed.
The corrected run used the same source rows and target identities.
