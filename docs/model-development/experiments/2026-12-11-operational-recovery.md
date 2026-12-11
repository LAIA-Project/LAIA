# Operational cascade: recovered local run

Requested by José Nuno Monsanto. Recovery and local training completed on
11 December 2026; no VM or Q4 run, release or deployment occurred.

The interrupted replay was recovered into a new directory without changing
the original partial files. Verified input evidence and overlapping replay
rows were checked. Prepared partitions contain 200,000 training and 10,000
each calibration, decision and natural-prevalence 2023 validation flights.
Each of the three coverage scenarios contains 101 validation flights.

The original replay's startup operational source hash and exclusion
counters were not persisted. The recovered evidence records this
provenance limitation; source identity was verified at recovery. Q4 was
not used in this local replay. The 2023 validation is iterative selection
evidence, not an independent final test.

## Validation

One seed-42 LightGBM/CatBoost cascade trained locally with eight threads.
On the 10,000-flight validation population:

| Metric | Value |
| --- | ---: |
| Accuracy | 0.7662 |
| Macro-F1 | 0.3514 |
| Moderate recall | 0.1302 |
| Severe precision | 0.0000 |
| Severe recall | 0.0000 |

Confusion matrix, rows actual and columns predicted, in `on_time`,
`moderate_delay`, `severe_delay` order:

| Actual | On time | Moderate | Severe |
| --- | ---: | ---: | ---: |
| On time | 7473 | 320 | 0 |
| Moderate | 1263 | 189 | 0 |
| Severe | 683 | 72 | 0 |

All 755 severe validation flights were missed. This candidate is not
suitable for production based on these results. The 101-flight coverage
samples also had zero severe recall, but are too small to establish
reliable sensitivity conclusions. Do not compare these results as a
controlled paired study against earlier experiments with different
populations or protocols.

## Evidence

- Candidate report: `../../../artifacts/operational-recovered-candidate-2026-12-11/report.json`
  (SHA-256 `88c639d13bf70c9294dcdd24ff6cfe8296a537cc75c6dbd9ee233414306ba134`).
- Prepared input evidence: `../../../artifacts/operational-recovered-2026-12-11/input_evidence.json`
  (SHA-256 `28cfcb922d23b7bd57a7d600630ca6b842ee45bf68bcd9c21d06eeee460c7eb3`).
- The report's model, feature configuration and prepared-evidence hashes
  were independently recomputed and matched. The model was not
  deserialized for these checks.
