# Temporal-large study: features, populations, protocol and results

Requester: José Nuno Monsanto (@jnmonsanto). Report dated **7 December 2026**.
This describes the actual saved local study, not a proposed run or a deployment.

## Evidence and scope

- [Original experiment configuration at commit 8458031](https://github.com/LAIA-Project/LAIA/blob/8458031dfd189669e749bbb1bb8dc88ff35d1853/configs/training/temporal-large.json).
- [Study rationale and execution guide](../../TEMPORAL_LARGE_SEARCH.md).
- [Frozen selection and window supports](../../../../artifacts/temporal-large-2026-12-07/selection.json).
- [All sizes, seeds, populations and metrics](../../../../artifacts/temporal-large-2026-12-07/learning_curve.json).
- [200k export manifest](../../../../artifacts/temporal-large-2026-12-07/manifest.json).
- [Repair receipt and original-evidence hashes](../../../../artifacts/temporal-large-2026-12-07/postprocessing/canonical-mean-2026-12-07/repair.json).

Three model families were studied: random forest, XGBoost and LightGBM.
The study rescreened all three training policies, expanded temporal search
to four windows, and evaluated frozen recipes at 50k/100k/200k.
The notebook default and earlier staged/compact runs were preserved.
The working `temporal-large.json` preset was subsequently changed to a
four-model follow-up. This report and the original experiment embedded in the
saved manifest still describe the three-family run; no result was regenerated.

## 1. Prediction task and source records

Predict **arrival-delay severity before scheduled departure**:

| Label | Actual arrival delay |
| --- | --- |
| `on_time` | Less than 15 minutes, including early arrivals |
| `moderate_delay` | At least 15 but less than 60 minutes |
| `severe_delay` | At least 60 minutes |

Arrival delay provides supervision only. Cancelled/diverted flights and rows
with invalid required supervision or predictors are excluded, not assigned
an invented label.

Inputs comprised **21 BTS monthly archives**: twelve months of 2022 and
January–September 2023. No October–December 2023 archive was supplied.

| Record accounting | 2022 development | Jan–Sep 2023 validation |
| --- | ---: | ---: |
| Raw archive rows | 6,729,125 | 5,114,760 |
| Excluded: cancelled | 181,286 | 82,674 |
| Excluded: diverted | 15,826 | 14,039 |
| Excluded: invalid arrival delay | 1 | 1 |
| Excluded: invalid required predictor | 9 | 2 |
| Eligible rows | **6,532,003** | **5,018,044** |

Total raw rows scanned per complete archive pass: **11,843,885**.
Exclusion counts are mutually exclusive under the loader's ordered checks.
The two columns reconcile exactly to their raw totals.

**Eligible is not the same as fitted.** Training uses bounded reservoirs from
the 2022 population, not all 6.53 million eligible flights. During 2022 recipe
selection, the 5,114,760 validation-period rows were counted by date and their
outcomes withheld; validation sampling/eligibility was assessed afterward.
Archive passes can repeat after resume, so the raw total is not a count of
all cumulative read operations.

## 2. Predictor information retained

All families retain the same **eight raw predictor sources**:

| Raw source | Predictor information |
| --- | --- |
| `FL_DATE` | Month, day of month and day of week |
| `OP_UNIQUE_CARRIER` | Scheduled operating/reporting carrier |
| `ORIGIN` | Origin airport |
| `DEST` | Destination airport |
| `CRS_DEP_TIME` | Scheduled origin-local departure time |
| `CRS_ARR_TIME` | Scheduled destination-local arrival time |
| `CRS_ELAPSED_TIME` | Scheduled duration in minutes |
| `DISTANCE` | Route distance in miles |

These are pre-scheduled-departure inputs under the shared
[feature contract](../../../../configs/flight_features.json).
The pipeline does not subtract the two local clocks to estimate duration;
it uses the published scheduled duration.

**Not predictors:** year, actual arrival/departure outcomes, arrival delay,
cancelled/diverted flags, aircraft tail number and the BTS `FLIGHTS` measure.
No top-k/source-subset selection, PCA or LDA enters these fitted predictors.
Notebook PCA/LDA exploration is separate.

### Actual winning encodings

| Feature group | Random forest | XGBoost | LightGBM |
| --- | --- | --- | --- |
| Carrier, origin, destination | Categorical one-hot | Categorical one-hot | Categorical one-hot |
| Distance, scheduled duration | Numeric, robust-scaled | Numeric, robust-scaled | Numeric, robust-scaled |
| Month/day of month/day of week | Categorical one-hot | Cyclic sine/cosine for each | Numeric, robust-scaled |
| Scheduled departure | One cyclic whole-day time | One cyclic whole-day time | Separate numeric hour/minute |
| Scheduled arrival | Separate cyclic hour/minute | One cyclic whole-day time | Separate cyclic hour/minute |

Encoding details:

- Whole-day time converts HHMM to minutes since midnight, then uses a
  sine/cosine pair with period 1,440.
- Separate cyclic hour/minute uses two pairs, with periods 24 and 60.
- Cyclic calendar uses periods 12 for month, 7 for weekday and the actual
  month length for day of month. Weekdays are ISO 1–7.
- Categorical values use a training-fitted sparse `DictVectorizer` vocabulary.
  Numeric components, including cyclic coordinates, use a training-fitted
  robust scaler. All preprocessing is refitted on each training population,
  never on its holdout or the 2023 validation rows.

The frozen profiles contain **11 RF / 10 XGBoost / 12 LightGBM feature
declarations**. Cyclic declarations expand to two components:

| Family | Numeric components after extraction | Categorical fields before one-hot | Total before one-hot |
| --- | ---: | ---: | ---: |
| RF | 8 | 6 | 14 |
| XGBoost | 12 | 3 | 15 |
| LightGBM | 11 | 3 | 14 |

These are not the final encoded matrix widths: one-hot expansion depends on
the vocabulary learned for each training population. Those exact fitted
widths were not inspected by loading model binaries for this report.

## 3. Temporal boundaries: search, validation and test

### Global split

| Role | Dates, inclusive | Actually used here |
| --- | --- | --- |
| Development/training | Jan 1–Dec 31, 2022 | Recipe search and final refits |
| Development validation | Jan 1–Sep 30, 2023 | One natural 10,000-row sample |
| Reserved VM test | Oct 1–Dec 31, 2023 | **Not run; no test score** |

Internally, intervals are half-open: start included, next boundary excluded.
The 2022 search holdouts below do not replace the global 2023 validation/test
splits.

### Four expanding 2022 search windows

| Window | Training dates, inclusive | Holdout dates, inclusive | Natural/weighted training rows | Balanced training rows | Holdout rows |
| --- | --- | --- | ---: | ---: | ---: |
| 1 | Jan 1–Apr 15 | Apr 16–30 | 10,000 | 9,999 | 5,000 |
| 2 | Jan 1–Jul 15 | Jul 16–31 | 10,000 | 9,999 | 5,000 |
| 3 | Jan 1–Oct 15 | Oct 16–31 | 10,000 | 9,999 | 5,000 |
| 4 | Jan 1–Dec 15 | Dec 16–31 | 10,000 | 9,999 | 5,000 |

All dates in this table are in **2022**. Balanced training contains exactly
3,333 records of each class per window. Natural and class-weighted policies
use identical natural rows, differing only in training weights.

Actual natural sample supports, ordered **on-time / moderate / severe**:

| Window | Natural training class counts | Natural holdout class counts |
| --- | --- | --- |
| 1 | 7,870 / 1,409 / 721 | 4,118 / 609 / 273 |
| 2 | 7,851 / 1,436 / 713 | 3,675 / 806 / 519 |
| 3 | 7,912 / 1,373 / 715 | 4,255 / 547 / 198 |
| 4 | 7,951 / 1,404 / 645 | 3,235 / 1,010 / 755 |

The four holdouts total **20,000 sampled rows** across non-overlapping periods,
reused across candidates. Training periods overlap; later windows may include
earlier holdout periods. Four folds are therefore not four independent tests.
Broader date coverage does not mean training on every flight in each period.

For each candidate, each window fits a **fresh pipeline** from its own fixed
training sample, learns preprocessing/weights only there, and predicts its
fixed natural holdout. Models are not incrementally extended between windows.
The expanding date ranges do **not** guarantee nested training samples:
each window has an independently seeded deterministic reservoir. An April 20
flight can qualify for window 1's holdout and a later window's training
population; sampling may not select it. Each fit still trains before its
own holdout.

## 4. Search and selected models

Search compared **48 complete encoding recipes**:
three calendar styles × four departure styles × four arrival styles.
For each family, all recipes were screened under:

1. Natural rows, unweighted.
2. The same natural rows with inverse-frequency class-balanced sample weights.
3. Unique class-balanced sampled rows, unweighted.

Weights/resampling apply only to training. Holdout and validation populations
retain natural prevalence. No synthetic flights or oversampling duplication
is introduced by the balancing sampler.

Search and sampling seeds were **42**. Selection uses mean chronological
macro-F1, with delay precision/severe recall and deterministic tie-breaks.
Specifically, this is the **arithmetic mean of four fold macro-F1 scores**,
not macro-F1 calculated from pooled predictions over the 20,000 holdout rows.
Three distinct encoding recipes per family were promoted, each carrying its
best screened policy. Each received all eight settings on all four windows:

| Family | Eight-setting Cartesian grid |
| --- | --- |
| RF | depth 8/14 × minimum leaf 5/20 × max features sqrt/0.5 |
| XGBoost | depth 3/5 × min child weight 1/5 × lambda 1/5 |
| LightGBM | leaves 15/31 × min child samples 20/50 × lambda 1/5 |

Screened baselines remained eligible if tuning regressed. The actual winners:

- **RF: tuned, balanced policy.** 200 trees; depth 8; minimum leaf 5;
  `max_features="sqrt"`; bootstrap enabled.
- **XGBoost: tuned, class-weighted policy.** 100 trees; learning rate 0.1;
  depth 5; min child weight 1; lambda 1; column subsampling 1;
  CPU histogram tree method.
- **LightGBM: retained screened baseline, class-weighted policy.**
  100 trees; learning rate 0.1; 31 leaves; unlimited depth (`max_depth=-1`);
  min child weight 1; CPU device. Additional library defaults are not
  represented here as explicitly searched winning parameters.

One recipe/policy/parameter set per family was frozen using 2022 evidence
before final 2023 evaluation. This is not exhaustive tuning of all 48
encodings under every eventual winning hyperparameter/policy combination.

## 5. Final training populations: actual sizes

All final samples span **Jan 1–Dec 31, 2022**. Each recipe was fitted with
classifier seeds **42, 43, 44, 45, 46** at every size.

| Nominal cap | RF actual rows | RF counts per class | XGBoost actual rows | LightGBM actual rows |
| ---: | ---: | ---: | ---: | ---: |
| 50,000 | 49,998 | 16,666 each | 50,000 | 50,000 |
| 100,000 | 99,999 | 33,333 each | 100,000 | 100,000 |
| 200,000 | 199,998 | 66,666 each | 200,000 | 200,000 |

The two boosters use the **same natural population** at each size:

| Size | On-time | Moderate | Severe |
| ---: | ---: | ---: | ---: |
| 50,000 | 39,274 | 7,171 | 3,555 |
| 100,000 | 78,784 | 14,118 | 7,098 |
| 200,000 | 157,639 | 28,344 | 14,017 |

Samples are deterministic and nested within each policy: 50k is contained
in 100k, which is contained in 200k. At a given family/size, all five seeds
use the same rows. Class weights are recomputed for the actual population.
Do not sum rows across seeds, sizes or families as a count of distinct flights.
The 50k sample is a new nested reference, not a byte-identical repeat of the
historical compact sample.

After 2022 selection, the four search samples are replaced by final samples
drawn from **all eligible 2022 dates**, including earlier search holdouts.
For every family/size, five **fresh pipelines** use classifier seeds 42–46,
fit preprocessing/training weights on the fixed rows, and each predict the
same 2023 validation population. There is **no warm-start or continued training**
from 50k to 100k to 200k. Nestedness applies to rows, not model state.

**The encoding/hyperparameter grid is not repeated at any final size.**
The 2022-selected encoding, policy and parameters stay frozen throughout the
45 fits. This measures a learning curve for the chosen recipe; it does not
establish that recipe is optimal at every sample size. Seed variation measures
classifier randomness, not independent resampling or temporal uncertainty.

## 6. Shared 2023 validation and measured results

Every final model used the **same 10,000 sampled validation rows**:

| Class | Rows | Prevalence |
| --- | ---: | ---: |
| On-time | 7,793 | 77.93% |
| Moderate | 1,452 | 14.52% |
| Severe | 755 | 7.55% |

Population record dates span Jan 1–Sep 30, 2023; sampling seed is 42.
Population SHA-256:
`301c1fc4d7757d61fb8f12621edbdbb36c6a266361599e67341b43873ddfb3c5`.
There were **45 evaluation calls**, or 450,000 prediction row-uses, not
450,000 different validation flights.

Five-seed mean results:

| Size | Family | Macro-F1 | Accuracy | Severe precision | Severe recall |
| --- | --- | ---: | ---: | ---: | ---: |
| 50k | RF | 0.371786 | 52.00% | 11.62% | 50.12% |
| 100k | RF | 0.371404 | 51.20% | 11.65% | 53.25% |
| 200k | RF | 0.373500 | 51.30% | 11.66% | 52.37% |
| 50k | XGBoost | 0.374336 | 52.20% | 11.93% | 40.53% |
| 100k | XGBoost | 0.380147 | 52.18% | 12.05% | 43.05% |
| 200k | XGBoost | 0.377284 | 51.59% | 11.96% | 44.11% |
| 50k | LightGBM | 0.380300 | 54.36% | 12.18% | 34.97% |
| 100k | LightGBM | 0.381703 | 53.89% | 12.07% | 38.28% |
| 200k | LightGBM | 0.386313 | 53.74% | 12.67% | 41.32% |

RF macro-F1 sample SD across seeds is 0.002387 / 0.001774 / 0.003170
at 50k/100k/200k. Both boosters produced identical reported scores across
the five seeds at each size, so their score SD is zero. This does not imply
zero generalization uncertainty: data/temporal uncertainty was not estimated.
The saved evidence additionally contains class reports, confusion matrices,
average precision and probability metrics; this table is a concise subset.

## 7. Workload, optimization and retained artifacts

| Stage | Saved classifier fits |
| --- | ---: |
| Screening: 48 recipes × 3 policies × 3 families × 4 windows | 1,728 |
| Tuning: 3 promoted pairs × 8 settings × 3 families × 4 windows | 288 |
| Final: 3 sizes × 5 seeds × 3 families | 45 |
| **Total completed fit results** | **2,061** |

Plus 45 final validation tasks and one selection-evidence task:
**2,107 complete journal records**. These are saved completed tasks, not a
claim that abrupt interruption incurred no additional unfinished fit attempt.
The declared 549 candidate/fidelity runs are 432 screened candidates,
72 tuning candidates and 45 final fits; each search candidate has four folds.

Execution was CPU-only, up to eight workers with one thread each, CPU budget 8.
Admission memory budget was 12 GiB, with 1 GiB worker reservations and
2 GiB parent reservation; this is not a measured peak or hard RSS limit.
The configured cache allowed 128 MiB/256 entries; dense conversion guard
was 256 MiB. Deterministic reservoirs, bounded workers, preprocessing cache,
verified task/model checksums and explicit resume avoid unnecessary repeated
work while preserving identities and training-only preprocessing.

**200k was designated for export before validation**, even though XGBoost
scored better at 100k. Fifteen 200k seed members are retained in the full
bundle; RF seed 43 and both booster seeds 42 supply three selected-only
local candidates. The thirty 50k/100k model artifacts remain diagnostics.
No candidate has been transferred or published by this study.

## 8. Completion, repair and interpretation limits

All fits/evaluations were saved when the original invocation stopped during
export at **02:17:09.725929 UTC**. After express authorization, an aggregate-only
repair finalized the local bundles at **02:35:23.529825 UTC**, without retraining.
The new exporter had used `statistics.mean` instead of canonical `mean_scores`;
strict verification rejected tiny float differences. Both aggregation paths
were corrected, without weakening equality or checkpoint identity checks.

Original reports, checkpoint, interrupted run state and trained-source
identity remain preserved. All 45 model hashes and per-seed metrics are
unchanged; both bundles and the selected-only index verify. The original
interrupted lifecycle is intentionally not rewritten as a successful
training invocation. Do not ordinarily resume this output against changed source.

Software evidence: implementation full suite 920 passed/22 skipped; repair
targeted suite 49 passed; Ruff and mypy (66 files) passed. This report was
produced by reading source/JSON/checkpoint evidence, not running another model
experiment or loading predictor binaries.

Scientific conclusions:

- LightGBM gains most versus compact five-seed macro-F1; RF gains modestly;
  XGBoost 200k declines slightly. Larger samples are not uniformly better.
- Severe precision remains 11.6–12.7%: roughly 87–88% of predicted severe
  alerts are not actually severe. No approved operating point is established.
- Multiple interventions changed versus compact; no isolated causal claim
  about sample size, imbalance policy or encoding is justified.
- The 2023 population is reused development/model-selection validation,
  including selection of a seed per family, **not an independent final test**.
- Q4 test performance and deployment behavior remain unmeasured by this run.
  No VM transfer, MLflow publication, commit or push occurred.
