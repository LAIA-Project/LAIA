# Compact encoding and imbalance search

For the [complete study chronology, rationale, periods and local commands](../planning/PROJECT_LIFECYCLE.md),
start with the lifecycle guide. This remains the notebook's default protocol
on `final-steps`; later history/cascade results live on a separate branch.
Search, final fitting and January-September 2023 validation run locally because
of shared VM capacity. VM1 (development/staging) performs frozen Q4 inference
in Delivery, then the separate Staging job checks the image/API; neither refits.

**Opt-in fixed-encoding extension (8 December):** the separate
[`temporal-categorical.json`](../../configs/training/temporal-categorical.json)
uses `compact_search.fixed_encoding` to bypass encoding screening/promotion and
run full hyperparameter grids with fixed per-model policies. See the
[categorical follow-up,128-setting grids and budgets](TEMPORAL_LARGE_SEARCH.md#fixed-categorical-hyperparameter-follow-up--8-december-2026).
This page's48-recipe protocol and existing presets remain unchanged when that
optional key is absent. New code/config identity requires a new run directory;
completed evidence is preserved, not resumed against changed source.

Latest follow-up: the [completed four-model temporal report](experiments/2026-12-07-four-models/REPORT.md)
records LightGBM/CatBoost/ExtraTrees/BalancedRF, four windows and three final
sample sizes, 2,352 actual fits/60 evaluations/82m20.68s. It does not replace the
compact results below or the notebook default. Its original local inputs
explicitly bypassed the optional DVC default; no DVC lineage or release
adoption is claimed. Severe precision remains about 12%.

Implemented locally for José Nuno Monsanto on 6 December 2026. Configuration:
[`configs/training/compact.json`](../../configs/training/compact.json). The implementation was verified with synthetic regressions; the first real-flight
run is now complete and documented in the [comparison report](experiments/2026-12-06-compact/REPORT.md). No VM release is implied.
The [earlier proposal](ENCODING_ONLY_SEARCH_PROPOSAL.md) records the design history;
[this measured diagnosis](experiments/2026-12-06-staged/ANALYSIS.md) motivated it.

## Next study step — 7 December 2026

The opt-in [temporal-large extension](TEMPORAL_LARGE_SEARCH.md) preserves this
975-base-fit design and both completed runs. It uses four expanding 2022 windows,
all three policies, three encoding-diverse finalists per family and five-seed
50k/100k/200k learning curves. Its current four-model base is2,364fits;
the GPU-first cap is3,738attempts; the 200k export size
is selected in advance, not from 2023 outcomes. The broader coverage and sample
growth address different uncertainties; no new measured quality claim is made.
The notebook default remains this compact configuration.

**Execution/input update:** active compact defaults to verified DVC inputs
(explicit CLI `--data` or notebook `LAIA_NOTEBOOK_INPUTS` overrides remain)
and GPU-first XGBoost/LightGBM. The cap is now1,625attempts including possible
CPU retries, not additional candidates. Saved975CPU-fit runs remain untouched.
The current four-model temporal extension has2,364basefits/3,738maximum attempts;
the original2,061fit temporal numbers below describe its historical predecessor.

The values and results below describe the historical CPU preset.
The [generic engine](GENERIC_PROTOCOLS.md) also accepts other registered
families, explicit compatible policy subsets and configured windows,
shortlists, grids and final seeds; it does not require this preset's counts.

## Fixed information and 48 recipes

Every recipe retains categorical carrier, origin and destination, numeric distance
and scheduled duration, month/day-of-month/weekday and both scheduled clocks.
Year is excluded. The flight date remains necessary for chronology and derivation.

Three calendar styles apply numeric, categorical or cyclic encoding to all three
calendar components together. Each clock independently chooses one of four styles:
numeric hour/minute, categorical hour/minute, cyclic hour/minute or whole cyclic
time-of-day. Thus **3 × 4 × 4 = 48** unique complete recipes. Sine/cosine coordinates
are atomic; a whole clock excludes its component representations. Numeric clocks
are hour/minute components, never a misleading continuous HHMM number.

This groups choices deliberately. It does not evaluate mixed encodings within the
calendar block or within one clock, unlike the 2,700-recipe complete catalog.
No quantity is removed; no raw-source or derived-subset ablation, ranked top-k,
PCA or LDA projection enters this experiment. Legacy paths remain available for
historical reproduction and frozen bundle compatibility. Notebook PCA/LDA is
training-only exploratory evidence and cannot filter the compact search.

## Windows, sampling and imbalance

The default search uses two fixed 2022 windows, with half-open ISO-date bounds:

| Fit period | Natural chronological holdout |
| --- | --- |
| April 1–July 15 | July 16–31 |
| July 1–October 15 | October 16–31 |

The held-out month is already represented in its preceding training period, so
categorical month is not automatically unseen. The chronological boundary remains
strict: no holdout row contributes to training or balancing.

Each window fits at most **10,000 actual training flights**, and evaluates the
same at-most-5,000 naturally distributed holdout flights across every recipe and
policy. Two windows provide limited seasonal coverage, not an all-season guarantee.
They avoid the previous 2,000-total-row screen whose actual fit had only 69 severe
examples. Actual class supports and sampled-population hashes are persisted.

Each recipe/model is evaluated under all three policies:

- `natural`: a prevalence-preserving reservoir, equal row weights.
- `class_weighted`: the exact same natural reservoir, inverse-frequency row weights
  computed only from that window's training labels, `n / (3 × class_count)`.
- `class_balanced`: independent class-stratified reservoirs drawn directly from
  the complete eligible training period, equal class counts and no extra weighting.
  No synthetic records or duplicated flights are generated.

Balanced quota is the smaller of `floor(training_limit / 3)` and the available
count of the smallest class. A nominal 10,000-row cap therefore allows **9,999**
balanced rows; 50,000 allows **49,998**. Scarce periods may produce fewer, and their
actual counts are recorded. Missing classes in natural training or natural holdout
fail before fits. Balancing is per training window, not per month or across a fold
boundary. Within each class, reservoir sampling preserves its time distribution
in expectation; it does not preserve the original joint class/date distribution.

The training acquisition pass skips January–September 2023 before inspecting its
outcomes. Q4/test dates are rejected. Window holdouts are never balanced or fitted.
Natural and weighted policies share rows; balanced rows are shared across recipes
within that policy. Vocabulary/scaling are fitted on each window train only.

## Baselines, grid and selection

Selected models are random forest, XGBoost and LightGBM. Screening uses the
[existing sourced baseline catalog](../../configs/training/policies/model-baselines.json)
and one fixed search seed, 42. The catalog still covers all 14 legacy selectable
families. Catalog version2 adds three new adapters without changing version1.
Compact mode accepts explicit compatible policies and a bounded declared grid;
unsupported requested weighting is rejected, while natural/balanced input
remains available where supported. It does not
change serving model names or silently substitute another classifier.

All 48 encoding recipes × three policies receive the same two-window comparison.
The best **two encoding/policy pairs per model** advance, ranked by mean window
macro-F1, delay precision, severe recall, then deterministic candidate name.
There is no intermediate global pruning of individual feature quantities.

Each survivor gets an exhaustive eight-setting Cartesian grid:

| Family | Two-valued parameters (2 × 2 × 2) |
| --- | --- |
| RF | depth 8/14; leaf minimum 5/20; max_features sqrt/0.5 |
| XGBoost | depth 3/5; min_child_weight 1/5; L2 1/5 |
| LightGBM | leaves 15/31; min_child_samples 20/50; L2 1/5 |

Other parameters, including tree/round count and learning rate, stay at the
catalog baseline. These finite regularization brackets are engineering choices,
not published optimal settings for these flights. They respond to the observed
training/generalization gaps. The original paper/default provenance of the
baseline is retained. Class weights, seeds, device/thread controls and hidden
probability calibration cannot be additional grid dimensions.

Retain the two screened baselines alongside the grid results, so an unsuccessful
grid cannot force a regression. Choose one complete recipe per family from these
comparable two-window scores, before
sampling the 2023 validation outcomes. Taking two survivors limits, but does not
eliminate, encoding/hyperparameter interaction risk. No claim of global optimality
or independent performance from these selection scores is made.

## Final five seeds and VM handoff

Refit each winner for seeds **42–46** on one fixed all-2022 reservoir: at most
**50,000** natural records or **49,998** balanced records. That is a larger sample,
not every one of the 6.5 million eligible 2022 flights. Final class weights are
recomputed from final training labels when the weighted policy wins. Sampling is
fixed across classifier seeds and shared across families using the same policy.

Freeze the winner evidence in `selection.json`, then acquire one natural
January–September 2023 validation sample (cap **10,000**) for all 15 artifacts.
Each member retains its configuration, parameters, training counts, validation
class report, confusion matrix, AP/AUC/log loss, scores and hash. Mean/sample-SD
across five seeds is retained. Validation selects only the seed artifact under
the existing deterministic rule; it does not revise encoding or hyperparameters.
Current minimum score floors remain explicitly configurable, not fabricated here;
a checksum-valid export is not proof of useful predictive quality.

The local run retains all 15 models. An immutable `vm-candidates/<id>/` bundle
contains exactly three model blobs plus selection evidence and all-five-member
validation metadata. Transfer/publication is separate. The VM tests exactly these
three frozen artifacts; it never fits or switches seeds after Q4. The Q4 winner's
score is model-selection evidence, not an untouched independent final estimate.

## Fit budget, cache, resume and execution

| Stage | Maximum CPU classifier fits |
| --- | ---: |
| 48 recipes × 3 policies × 2 windows × 3 families | 864 |
| 2 survivors × 8 grid settings × 2 windows × 3 families | 96 |
| 5 final seeds × 3 families | 15 |
| **Total** | **975** |

This is 495 seeded candidate/fidelity evaluations and 15 validation inference
calls, not 15 more fits. Verified duplicate baseline/grid tasks can reduce actual
fits. There is no separate multi-seed confirmation tournament or hidden grid
refit. Default CPU admission is eight workers × one thread, within the existing
12 GiB reservations and private 128 MiB caches. No dense projection is requested.
Optional accelerator auto mode preserves weights on GPU and CPU retry and needs
an explicit **1,625-fit** allowance for worst-case booster fallbacks; CPU cap975
rejects that larger plan before execution.

Only the parent writes the SQLite journal. Explicit window indices pass through
the same spawned fold engine and leakage-safe caches. Resume verifies task JSON,
model hashes, population fingerprints, configuration, baseline bytes, source and
runtime. Completed folds/refits/validation are reused; sampling and in-memory
caches are rebuilt. Completed selection timing evidence is journaled so a resumed
bundle has a stable identity. Files from older runs are not overwritten or adopted.

Use the notebook with all 21 official development archives, or the shared CLI with
explicit development-only paths (research CSV inputs are also supported):

```bash
python -m scripts.training.run_experiments --experiment configs/training/compact.json --dry-run
python -m scripts.training.run_experiments --experiment configs/training/compact.json --data /path/to/development-only.csv --output artifacts/compact-study
python -m scripts.training.run_experiments --experiment configs/training/compact.json --data /path/to/development-only.csv --output artifacts/compact-study --resume
```

The notebook enforces full development archive coverage for a real default run;
CLI research inputs retain their explicit archive lineage and must cover both
windows and validation. Never include Q4 archives. Local tracking is rejected;
MLflow belongs to the reviewed frozen VM Delivery step. Preserve the whole output
directory and use the exact same arguments/input bytes for resume.

The earlier **45–90 minute** allowance for this three-policy compact study is an
unmeasured planning estimate, not a new benchmark. Larger unprojected inputs and
50k final refits change costs; archive scanning alone previously took many minutes.
No full compact BTS experiment, GPU fit or VM transfer was performed by this
implementation task. [Model-selection guidance](https://scikit-learn.org/stable/modules/grid_search.html)
and [resampling pitfalls](https://imbalanced-learn.org/stable/common_pitfalls.html)
explain why selection and natural held-out evaluation remain separate.

## Verification of the implementation

Final full suite: **906 passed, 22 skipped**, with three existing QDA covariance
warnings, in248.23s. Whole-tree Ruff and mypy (66source files) pass; all nine
experiment JSON schemas/semantic checks and the historical frozen-bundle verifier
pass. The notebook's original descriptive cells/outputs are unchanged; all code
cells compile and the new PCA/LDA plots and JSON executed on a synthetic training
fixture. Matplotlib3.10.7 was already declared and was installed only in the
temporary verification environment.

Synthetic regressions cover48unique complete conflict-free recipes,975CPU/1625
autoGPUbudget accounting, temporal/classsupport/config guards, actual unique
balancing, natural holdouts, fold-only weights and encoded label alignment,
GPU-to-CPU weight preservation, all three families/five-seed inspection/three
candidates, interruption/completed resume, spawned window execution, retained
baselines and sparse-class quota uniformity. This is software evidence, not a
new measured flight-quality result or training-time benchmark.

## Completed compact run — 6 December 2026

The full local experiment completed: 975 classifier fits, 15 final validation evaluations, 27min46s journal elapsed; 15 local model artifacts and three selected-only VM candidates verified. Five-seed mean macro-F1 changed RF0.339887→0.370414 / XGB0.336346→0.379397 / LGB0.337046→0.374122. Mean severe recall changed 4.03%→49.22% / 3.58%→40.66% / 3.71%→39.07%, respectively. Selected seeds are RF43/ XGB42/ LGB42. The same natural 10k 2023 validation sampling provenance/support is verified; multiple training interventions changed together, so this is not isolated causal evidence. Severe precision remains ~12%, with many false alerts and lower overall accuracy. No new in-sample training evaluation or calibrated operating point was established. [Measured results, per-seed scores, hashes, runtime scope and limitations](experiments/2026-12-06-compact/REPORT.md). No VM transfer, Q4 evaluation or MLflow publication was performed. Earlier pending-run statements record implementation/proposal time and are superseded by this observed completion.
