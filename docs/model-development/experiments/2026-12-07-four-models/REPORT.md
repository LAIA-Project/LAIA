# Four-model temporal study: completed local evidence

Study completed **7 December 2026**, requested by **José Nuno Monsanto
(@jnmonsanto)**. This report records a real completed local experiment, not
adapter tests, a planned workload, an independent final test or a deployment.

Documentation compiled across 7–8 December; run timestamps below remain the
original observed times.

**8 December follow-up:** the [fixed categorical study and comparison](../2026-12-08-categorical/REPORT.md)
used identical original archive bytes and the same natural validation sample.
At 200k, its macro-F1 was lower for LightGBM, CatBoost and ExtraTrees and higher
for Balanced RF. This report's original mixed-search results and frozen bundles
remain preserved; no later predictor replaced them or became an approved release.

## Executive findings

The comparison tested **LightGBM, CatBoost, ExtraTrees and Balanced Random
Forest** on the same natural 10,000-flight January–September 2023 validation
sample after selecting recipes exclusively on chronological 2022 holdouts.

- LightGBM leads the **five-seed 200k mean macro-F1: 0.386315**. The earlier
  three-family temporal study scored 0.386313: essentially the same result,
  not a material model-quality breakthrough.
- ExtraTrees is close at **0.384796**; CatBoost scores **0.379646** and
  Balanced RF **0.377258**. These are averages, not selected-seed scores.
- Balanced RF has the highest mean severe recall, **48.64%**, but severe
  precision across families remains **12.22–12.67%**. Roughly 87–88% of severe
  predictions are false severe alerts. No production operating point is approved.
- More rows do not help uniformly: ExtraTrees' 100k mean exceeds its 200k
  mean. Export nevertheless remains the **predesignated 200k size**.
- The run completed **2,352 actual classifier fits and 60 final validation
  evaluations in 1h 22m 20.68s**. CatBoost used CUDA and LightGBM OpenCL;
  the two forests remained CPU models. No recorded full-study CPU fallback
  occurred.
- **This run deliberately did not use DVC inputs.** The requester deferred
  restoration to preserve comparisons using the original local archives.
  Optional DVC integration is available but is not retroactive DVC provenance.
- Full and selected-only bundles passed contract/hash verification. No VM
  transfer, Q4 evaluation, MLflow publication or production adoption occurred.

## 1. Durable evidence and provenance

The ignored [raw output directory](../../../../artifacts/temporal-four-models-2026-12-07)
is preserved unchanged. The following documentation-side records allow report
work without requiring ignored local results or loading predictor binaries:

| Record | Purpose |
| --- | --- |
| [results.json](results.json) | Source JSON hashes, archive identities, runtime/journal accounting, populations, 12 aggregate groups, selected-artifact metrics and historical comparison checks |
| [learning-curve.csv](learning-curve.csv) | All four families × three sizes; five-seed mean metrics and macro-F1 seed SD |
| [per-seed.csv](per-seed.csv) | All 60 final fits/evaluations, actual sample size, seed, device, scores, probability metrics and artifact SHA-256 |
| [selection-summary.json](selection-summary.json) | Actual winners, active feature definitions, parameters and promoted encoding/policy shortlists |
| [experiment.json](experiment.json) | Exact experiment embedded in the completed manifest, not a reconstruction from current defaults |
| [run-identity.json](run-identity.json) | Checkpoint identity: input hashes, effective experiment/features, source hashes and runtime/library identity |

These are deterministic extracts of saved evidence, not fresh predictions.
The CSV `selected_export_seed` indicator is true for exactly four 200k members.
JSON retains full precision; tables round for readability. Probability-metric
means/SDs are calculated across the same five saved seed reports. Seed SD is
sample SD, not a confidence interval.

The source checkout recorded **8458031dfd189669e749bbb1bb8dc88ff35d1853,
dirty=true**. The commit alone does not reproduce the implementation;
the captured source hashes and experiment are necessary provenance.
Run identity:
`603bd0653fd4f945e0b99d30ddbb51459070c792638f67d03ccff37e9da0e920`.

Important raw evidence SHA-256 values:

| File | SHA-256 |
| --- | --- |
| `manifest.json` | `fa1488b78c7abd6de8de9ab90e0a341490b6cc76dfd08e965b1b770369d801cf` |
| `learning_curve.json` | `be19a7b352968143e981f5e7ae48a2671fadaa563293f46d28fa9630f2e5f9e3` |
| `validation.json` | `17f10bdb9e263b360cee13ffd83eea6402edc1e540c4b9156c9994bdd7f12030` |

## 2. Task, inputs and admissible predictors

Predict arrival-delay severity **before scheduled departure**: `on_time`
below 15 minutes; `moderate_delay` from 15 to below 60; `severe_delay` at least
60. Arrival delay is supervision, not a predictor. Cancelled/diverted flights
and invalid supervision/required predictors are excluded.

Inputs were the original **21 BTS monthly ZIPs**, January 2022–September
2023. No Q4 archive entered local selection or validation.

| Loader accounting | 2022 development | Jan–Sep 2023 validation |
| --- | ---: | ---: |
| Raw rows | 6,729,125 | 5,114,760 |
| Excluded cancelled | 181,286 | 82,674 |
| Excluded diverted | 15,826 | 14,039 |
| Excluded invalid arrival delay | 1 | 1 |
| Excluded invalid required predictor | 9 | 2 |
| Eligible rows | **6,532,003** | **5,018,044** |

The columns reconcile under ordered, mutually exclusive loader checks.
11,843,885 raw rows is one complete archive-pass count, not the cumulative
number read across all preparation stages. Eligible does not mean fitted:
the experiment uses bounded deterministic reservoirs.

Every model retained all eight raw predictor sources:

- `FL_DATE`: month, day of month and day of week, also chronology.
- `OP_UNIQUE_CARRIER`, `ORIGIN`, `DEST`: scheduled carrier and airports.
- `CRS_DEP_TIME`, `CRS_ARR_TIME`: scheduled origin/destination-local clocks.
- `CRS_ELAPSED_TIME`: scheduled duration; not a subtraction of local clocks.
- `DISTANCE`: route distance.

There was **no year, source-subset/top-k ablation, PCA or LDA** in the fitted
models. Projections remain notebook-only exploration. Actual departure/arrival
information, outcomes, aircraft tail and cancellation/diversion flags were not
predictors. See the [shared feature contract](../../../../configs/flight_features.json).

### Actual input mode versus available DVC support

The CLI received explicit `--data` original ZIP paths. Their identities
match the previous three-family temporal study; the raw manifest does not
claim `data_provenance` from DVC.

An earlier isolated DVC test downloaded and strictly verified 21 ZIPs plus
manifest, **587,765,209 bytes**, in **146.70 seconds**, from an empty temporary
cache. Directory MD5 was `9e4ee93b31efb25dd0b67396f5d10f94.dir`.
The original working directory totals **587,762,597 bytes**, 2,612 fewer.
Its ZIPs match its own manifest. Exact per-archive equivalence between the
remote snapshot and original files was not established: neither the size
difference nor a successful isolated download proves equivalence.

No original-data restoration was performed. DVC remains the verified-input
default when no explicit override is supplied; it is optional through
`--data` or notebook `LAIA_NOTEBOOK_INPUTS`. Pulling is explicit and may replace
local bytes. See [DVC admission and recorded download evidence](../../../dvc/0_SETUP_AND_USAGE.md#local-searchtrainingvalidation-input-mode).

## 3. Search protocol and leakage controls

**48 grouped encodings** = three calendar styles × four departure-clock
styles × four arrival-clock styles. Each recipe retains all predictor
quantities; only their representation changes.

| Style | Meaning |
| --- | --- |
| Numeric calendar | Separate month/day-of-month/weekday numbers |
| Categorical calendar | Separate category values |
| Cyclic calendar | Sine/cosine per component; month period 12, weekday 7, actual month length for day |
| Numeric clock | Separate hour and minute, not a raw HHMM integer |
| Categorical clock | Separate hour/minute categories |
| Cyclic clock | Separate sine/cosine pairs for hour 24 and minute 60 |
| Whole time of day | One sine/cosine pair for minutes since midnight, period1,440 |

All numeric components use **robust scaling fitted on training rows only**.
CatBoost retains categorical strings natively; the other families use a
training-fitted sparse one-hot `DictVectorizer`. Categories need not be
imposed on genuinely numeric CatBoost inputs.

### Four expanding chronological 2022 windows

Dates below are inclusive; implementation intervals are half-open.

| Window | Training | Natural holdout | Natural train support: on-time/moderate/severe | Holdout support: on-time/moderate/severe |
| --- | --- | --- | --- | --- |
| 1 | Jan1–Apr15 | Apr16–30 | 7,870 / 1,409 / 721 | 4,118 / 609 / 273 |
| 2 | Jan1–Jul15 | Jul16–31 | 7,851 / 1,436 / 713 | 3,675 / 806 / 519 |
| 3 | Jan1–Oct15 | Oct16–31 | 7,912 / 1,373 / 715 | 4,255 / 547 / 198 |
| 4 | Jan1–Dec15 | Dec16–31 | 7,951 / 1,404 / 645 | 3,235 / 1,010 / 755 |

Each natural training sample has 10,000 rows, each holdout 5,000.
Externally balanced samples have 9,999 unique rows, 3,333/class. Natural and
weighted policies share rows; only training weights differ.

LightGBM/CatBoost/ExtraTrees compare natural/unweighted,
natural/class-weighted and unique class-balanced/unweighted policies.
Balanced RF uses only natural/unweighted **external** rows, retaining
intrinsic per-tree balancing (`sampling_strategy="all"`, replacement true,
bootstrap false). It is not an ordinary unbalanced forest and is not
silently substituted with a GPU random forest.

Each candidate fits four fresh pipelines. Transformations/weights learn only
from their training window. Rank by the **arithmetic mean of four holdout
macro-F1 scores**, not pooled predictions over 20,000 rows.
Search populations are independently sampled and need not be nested.
Later training ranges can include earlier holdout periods; each fit still
precedes its own holdout. The folds are not independent replicates.

### Promotion, tuning and baseline retention

For each family, promote the top **three distinct encodings**, with their
screened policies, then cross each with eight parameter settings:

| Family | Actual grid; all unlisted parameters retain the catalog baseline |
| --- | --- |
| LightGBM | `num_leaves` 15/31 × `min_child_samples` 20/50 × `reg_lambda` 1/5 |
| CatBoost | `depth` 4/6 × `learning_rate` 0.05/0.1 × `l2_leaf_reg` 3/7 |
| ExtraTrees | `max_depth` 8/14 × `min_samples_leaf` 5/20 × `max_features` sqrt/0.5 |
| Balanced RF | `max_depth` 8/14 × `min_samples_leaf` 5/20 × `max_features` sqrt/0.5 |

The [v2 catalog](../../../../configs/training/policies/model-baselines-v2.json)
supplies baselines and their literature/library references; the actual small
grids above come from the captured experiment, not the catalog's broader
illustrative search spaces. Screened baselines remain eligible if tuning
regresses. One recipe/family freezes before final validation.

This is bounded encoding–parameter interaction testing, not a global joint
optimum: only three encodings receive grids; no second encoding search occurs
at 50k/100k/200k. CatBoost's fully categorical calendar/both-clock recipes
were screened under all three external policies, but did not make its
three-encoding shortlist. Mixed numeric/native-categorical handling is valid;
this run does not prove that categorizing every field would always be worse.

## 4. Selected recipes and hyperparameters

All four keep carrier/origin/destination categorical and distance/duration
numeric. These are **2022-selected recipes**, not chosen from 2023 scores:

| Family | Calendar | Departure clock | Arrival clock | Training policy | Mean 2022 holdout macro-F1 |
| --- | --- | --- | --- | --- | ---: |
| LightGBM | Numeric | Numeric hour/minute | Cyclic hour/minute | Class-weighted | 0.376090 |
| CatBoost | Native categorical | Numeric hour/minute | Numeric hour/minute | Unique external class-balanced | 0.384255 |
| ExtraTrees | Cyclic | Numeric hour/minute | Cyclic hour/minute | Class-weighted | 0.381793 |
| Balanced RF | Numeric | Whole cyclic time of day | Cyclic hour/minute | Natural external; per-tree balanced | 0.373339 |

Frozen parameters:

- **LightGBM:** 100 estimators, learning rate 0.1, 31 leaves, unlimited depth,
  min-child-weight 1.0; selected the retained screened baseline.
- **CatBoost:** 100 iterations, depth 6, learning rate 0.1, L2 leaf
  regularization 7, `MultiClass`; training file writes/snapshots disabled.
- **ExtraTrees:** 100 estimators, max depth 14, minimum leaf 5,
  max-features 0.5.
- **Balanced RF:** 100 estimators, max depth 12, minimum leaf 2,
  max-features sqrt, sampling-strategy all, replacement true, bootstrap false;
  selected the retained screened baseline.

One estimator thread per fit. Seed fields in declared catalog parameters are
baseline values; the adapter applies each actual final classifier seed 42–46.
Likewise CPU device placeholders in portable parameter declarations do not
mean GPU was unused: the execution context overrides the training backend.
Actual final devices are captured per seed; CatBoost inference is explicitly
CPU-portable.

Only the selected **active profile** defines fitted inputs. Saved effective
configurations may also retain inactive legacy profiles containing year;
those fields were not fitted. The selection summary extracts active features
explicitly to prevent confusing retained configuration with predictor use.

Feature declarations/components are not learned matrix widths:

| Family | Feature declarations | Numeric components | Categorical fields before encoding |
| --- | ---: | ---: | ---: |
| LightGBM | 12 | 11 | 3 |
| CatBoost | 12 | 6 | 6 |
| ExtraTrees | 12 | 14 | 3 |
| Balanced RF | 11 | 11 | 3 |

Cyclic declarations expand to two numeric components; one-hot widths depend
on the fitted vocabulary and were not inspected by deserializing models.
CatBoost keeps six categorical fields rather than one-hot expansion.

## 5. Final training, validation and seed selection

After freezing recipes, fit **fresh** pipelines at nominal 50k/100k/200k
from all eligible 2022, including earlier search-holdout periods. Samples are
nested **within policy**, fixed across classifier seeds 42–46. There is no
warm start or repeated grid at larger sizes.

| Requested cap | Natural/weighted actual rows | On-time / moderate / severe | Balanced actual rows | Rows/class |
| --- | ---: | --- | ---: | ---: |
| 50,000 | 50,000 | 39,274 / 7,171 / 3,555 | 49,998 | 16,666 |
| 100,000 | 100,000 | 78,784 / 14,118 / 7,098 | 99,999 | 33,333 |
| 200,000 | 200,000 | 157,639 / 28,344 / 14,017 | 199,998 | 66,666 |

CatBoost uses the balanced column; the others use the natural column, with
fold-local weights or intrinsic balancing as specified above. Natural input
counts for Balanced RF do not describe the per-tree internally sampled rows.

All **60 evaluations** use the identical natural 2023 validation sample:
**7,793 on-time / 1,452 moderate / 755 severe**. Severe prevalence is 7.55%;
any-delay prevalence 22.07%. Validation population SHA-256:
`301c1fc4d7757d61fb8f12621edbdbb36c6a266361599e67341b43873ddfb3c5`.
Validation rows are neither balanced nor weighted for metric reporting.

**200k was designated for export before seeing the curve.** At that size,
`best_validation` selects the highest-macro-F1 seed per family, breaking ties
deterministically. All five members and scores remain locally available.
This seed selection and repeated study redesign using 2023 mean it is
development/model-selection evidence, not an untouched final test.

## 6. Learning curves: five-seed mean ± seed SD

| Family | 50k macro-F1 | 100k macro-F1 | 200k macro-F1 |
| --- | ---: | ---: | ---: |
| LightGBM | 0.380250 ± 0.000104 | 0.381678 ± 0.000089 | **0.386315 ± 0.000003** |
| CatBoost | 0.372251 ± 0.001939 | 0.374983 ± 0.001204 | 0.379646 ± 0.001724 |
| ExtraTrees | 0.384590 ± 0.003673 | **0.386074 ± 0.001871** | 0.384796 ± 0.002190 |
| Balanced RF | 0.374431 ± 0.003289 | 0.376726 ± 0.001058 | 0.377258 ± 0.002124 |

LightGBM improves by 0.006065 from 50k to 200k, CatBoost 0.007395,
ExtraTrees 0.000206 and Balanced RF 0.002827. ExtraTrees is not monotonic.
These are within-selected-recipe observations, not proof larger samples
always help or a validation-driven instruction to export 100k.

## 7. Prespecified 200k results: aggregate basis

| Family | Mean macro-F1 | Accuracy | Severe precision | Severe recall | Any-delay precision | Any-delay recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LightGBM | **0.386315** | 53.740% | **12.670%** | 41.325% | 30.472% | 63.942% |
| CatBoost | 0.379646 | 51.952% | 12.335% | 47.205% | 30.159% | 66.706% |
| ExtraTrees | 0.384796 | **53.996%** | 12.362% | 45.325% | **30.542%** | 62.864% |
| Balanced RF | 0.377258 | 51.800% | 12.222% | **48.636%** | 30.250% | **66.978%** |

Macro-F1 treats the three classes equally. Accuracy is dominated by on-time
prevalence: an untrained always-on-time rule would score 77.93% accuracy on
these rows but zero severe recall. Lower model accuracy is therefore part
of the measured minority-detection trade-off, not evidence that macro-F1
improved enough for operational use.

| Family | Severe AP ↑ | Multiclass log loss ↓ | Macro one-vs-rest AUC ↑ |
| --- | ---: | ---: | ---: |
| LightGBM | 0.129483 | 1.019905 | 0.640123 |
| CatBoost | 0.130341 | 1.035039 | 0.647537 |
| ExtraTrees | 0.130562 | 1.010719 | 0.641938 |
| Balanced RF | 0.129915 | 1.051381 | 0.646528 |

These probability metrics are five-seed means. AP is average precision for
severe versus rest, not severe-class precision at the argmax decision;
7.55% prevalence is its no-skill reference, not a fitted comparator.
No calibration or threshold optimization was run. Imbalance interventions
can affect probability interpretation; these metrics do not establish calibration.

## 8. Exact selected artifacts: do not confuse with means

| Family | Selected seed | Artifact macro-F1 | Accuracy | Severe precision | Severe recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| LightGBM | 42 | 0.386320 | 53.740% | 12.657% | 41.325% |
| CatBoost | 44 | 0.381771 | 52.510% | 12.473% | 46.225% |
| ExtraTrees | 45 | **0.386895** | 54.250% | 12.382% | 45.298% |
| Balanced RF | 46 | 0.380122 | 52.240% | 12.347% | 47.947% |

**ExtraTrees has the highest individual selected-seed macro-F1, while
LightGBM has the highest five-seed mean.** Neither basis declares the Q4
winner. Individual seed maximization is itself validation selection and can
be optimistic.

Selected-artifact confusion matrices below use **rows=true, columns=predicted**
in the order **on_time, moderate_delay, severe_delay**:

```text
LightGBM seed 42         CatBoost seed 44
4573 1510 1710           4445 1388 1960
 520  489  443            506  457  489
 275  168  312            250  156  349

ExtraTrees seed 45       Balanced RF seed 46
4659 1200 1934           4424 1320 2049
 542  424  486            493  438  521
 279  134  342            251  142  362
```

| Selected artifact | Severe predictions | True severe alerts | False severe alerts | Severe flights missed |
| --- | ---: | ---: | ---: | ---: |
| LightGBM 42 | 2,465 | 312 | 2,153 | 443 |
| CatBoost 44 | 2,798 | 349 | 2,449 | 406 |
| ExtraTrees 45 | 2,762 | 342 | 2,420 | 413 |
| Balanced RF 46 | 2,932 | 362 | 2,570 | 393 |

The severe column includes both non-severe classes as false alerts. These
are integer counts from the selected artifacts, not rounded mean matrices.
Full selected classification reports, supports and hashes are in results.json.

## 9. Execution, optimization and actual accounting

One invocation started **2026-12-07T22:20:47.060887+00:00**, completed
**2026-12-07T23:43:07.740126+00:00**. Journal interval:
**4,940.679239 seconds**, including preparation, fitting, validation and export;
not a repeated benchmark or a GPU-vs-CPU speedup measurement.

| Stage | Base upper bound | Actual classifier fits |
| --- | ---: | ---: |
| Screen: 48 × (3×3 + 1×1) × four windows | 1,920 | 1,920 |
| Tune: four families × three encodings × eight settings × four windows | 384 | 372 |
| Final: four families × three sizes × five seeds | 60 | 60 |
| **Total** | **2,364** | **2,352** |

Twelve equivalent tasks were reused in class-balanced tuning; this is
checkpoint identity reuse, not omitted candidates or failed fits.
The configured **3,738-attempt cap** includes possible GPU-to-CPU retries,
not extra search. There were **2,413 computed/completed task records**:
2,292 search-fold tasks + 60 final-refit + 60 validation + one selection-evidence
task. Task records, classifier fits and inference evaluations are different
counts. `reused_tasks=12`; no failed/in-progress task remains.

The six saved search-loop timings sum to **1,141.56seconds (19m01.56s)**.
The remaining journal time includes population preparation, final fitting,
validation and export; it is not separately instrumented final-training time.
Tiny synthetic capability/preflight fits are outside the 2,352 flight-fit count.

Execution admitted **eight workers × one estimator thread**, CPU budget 8,
memory reservation 12 GiB (parent 2 GiB plus 1 GiB/worker), one shared GPU-fit slot.
All six screening/tuning batches reached maximum in-flight 8.
Reservations are admission controls, not measured RSS/VRAM or hard limits.

| Actual backend | Search fits | Final fits | Total |
| --- | ---: | ---: | ---: |
| CPU: ExtraTrees and Balanced RF | 960 | 30 | 990 |
| CUDA: CatBoost | 660 | 15 | 675 |
| OpenCL `gpu`: LightGBM | 672 | 15 | 687 |
| **Total** | **2,292** | **60** | **2,352** |

The installed LightGBM build lacked its CUDA learner; a successful OpenCL
capability fit justified using `lightgbm_gpu_backend: "gpu"`. This is a
different GPU backend, not CPU fallback. CatBoost's CUDA probe and a tiny
native-categorical weighted GPU fit/CPU inference roundtrip passed.
Full-study execution records confirm the table, with no recorded fallback.
Forests were deliberately preserved as CPU implementations.

GPU fits are serialized to avoid concurrent device pressure; CPU work can
continue in other workers. On supported GPU-unavailable failures, retries
preserve weights/categories and consume a separate fit attempt; unrelated
errors propagate. This run did not exercise a recorded fallback.
Private bounded caches reuse only identity-equivalent training-fitted
preprocessing. Parent-only checkpoint writes, exclusive run locking and
input/source/runtime/backend identity guards remain active.

Runtime versions: Python 3.10.20, scikit-learn 1.7.2, CatBoost 1.2.8,
LightGBM 4.6.0, imbalanced-learn 0.14.0, NumPy 2.2.6, pandas 2.3.3,
SciPy 1.15.3, joblib 1.6.0. Installed xgboost-cpu 3.1.2 was not a studied family.
No peak RSS/VRAM, energy consumption or controlled GPU speedup was measured.

## 10. Comparison with previous studies and interpretation

The previous [three-family temporal report](../2026-12-07-temporal-large/REPORT.md)
recorded 200k five-seed macro-F1 **0.373500 RF / 0.377284 XGBoost / 0.386313
LightGBM**. Direct checks against its saved manifest/curve established:

- Identical archive identity lists.
- Identical feature-contract hash.
- Identical sampled validation-population fingerprint.

The new LightGBM mean differs by approximately **0.0000014**, so the main
conclusion is replication of the incumbent, not a meaningful improvement.
Within this bounded protocol, none of the new families improves the mean
macro-F1 or resolves low severe precision. Their recall, probability metrics,
seed variability and model sizes differ, so ranking alone is incomplete.
Family-specific winning policies/encodings also differ: this is a comparison
of selected model procedures, not an isolated algorithm-only intervention.

The [compact comparison](../2026-12-06-compact/REPORT.md) documented a larger
minority-recall improvement over the projected staged study, with multiple
changes at once. Neither that history nor this run identifies imbalance,
projection removal, training-size growth or a model adapter as the sole
cause. The [staged study](../2026-12-06-staged/REPORT.md) remains preserved.

## 11. Export, release boundary and reproducibility

The main export retains **20 actual 200k seed members**. The **40 smaller-size
members** remain local learning-curve diagnostics. Exactly four selected
200k predictors enter the verified selected-only bundle:

`vm-candidates/a096a1c453564ba25de6fbced842a6cdb60d8849f45f983fd0ada648f5997da1/`

Relative to the raw output directory, keep its manifest, `validation.json`,
`selection.json` and `blobs/` together. Recorded contract/hash verification
covered both full and selected-only manifests without deserializing predictors.

The selected-only directory totals **120,217,425 bytes (~114.65 MiB)**.
Selected predictor sizes: LightGBM 1,111,390 bytes; CatBoost 297,997;
ExtraTrees 39,848,161; Balanced RF 77,266,349. The twenty main export blobs
alone total 591,398,388 bytes, excluding audits and smaller-size diagnostics.
Inspect per-file hosting limits and reviewed storage/transfer constraints;
do not indiscriminately commit the whole run.

Local export does not replace the reviewed release or deployed model.
Adoption requires a separately authorized reviewed bundle change and the
[Delivery gates](../../../cicd/7_CONFIGURABLE_DELIVERY.md#reviewed-frozen-bundle-input--7-december-2026).
Q4 would compare these four exact frozen selected artifacts, without
training, and select the winning family. It would therefore be
family-selection evidence, not a pristine independent final test.

To reproduce a fresh run, use the captured experiment, compatible source
hashes/runtime and exact original archive identities, following the
[CLI/notebook guide](../../TEMPORAL_LARGE_SEARCH.md#run-commands).
Do not resume an existing directory with a changed configuration, source,
input mode, pointer or library identity. A new DVC-backed study would require
an explicitly accepted data version and a new output directory; no automatic
rerun or restore is authorized by this report.

This preserves recipe/input/source lineage, not a guarantee of bit-identical
GPU output across hardware, driver/library builds or reruns. Hardware-specific
arithmetic and GPU nondeterminism can affect predictions and scores.

## 12. Limits and open decisions

1. Reused 2023 validation and best-seed selection introduce selection
   optimism. No independent final-test performance is claimed.
2. Five-seed SD holds data fixed. It is not temporal/data uncertainty;
   nearly identical LightGBM scores do not imply certainty.
3. Four overlapping windows broaden coverage but do not prove temporal
   generalization or absence of overfitting. This report adds no fresh
   frozen-model train-versus-validation audit.
4. The search did not exhaust encoding–hyperparameter combinations, retune
   at larger sizes, calibrate probabilities, optimize thresholds or add
   predictors. A larger grid is not yet demonstrated to address false alerts.
5. Acceptable severe precision/recall, alert volume and misclassification
   costs remain product/evaluation decisions. No operating threshold or
   production model is approved.
6. Further calibration/threshold work, temporal diagnostics, feature changes,
   new experiments and release adoption require their own authorized scope.
   The documented completion does not start them.

The defensible conclusion is **a completed, reproducible bounded comparison
with better minority detection than the earlier projected models, but still
weak severe-alert precision and no material improvement over the latest
LightGBM mean**.
