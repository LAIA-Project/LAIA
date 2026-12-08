# Implemented staged feature and parameter search

> Superseded as the default local study by [compact encoding/imbalance search](COMPACT_SEARCH.md). This document retains the previous protocol.

The historical settings below remain unchanged. The [generic engine](GENERIC_PROTOCOLS.md)
supports catalog version2's seventeen families and configurable search/final
folds, seed counts and budgets; these are no longer fixed to this preset.

Requested by José Nuno Monsanto on 6 December 2026. Use
[the staged experiment](../../configs/training/ablations/staged.json); the earlier
[proposal](STAGED_SEARCH_PROPOSAL.md) records the design discussion. This protocol
is a bounded heuristic, not exhaustive evaluation or a guarantee of an optimal
subset. Every compatible derived-feature combination remains eligible; most are
not tested. Association ranking stays exploratory and does not filter candidates.

## Selected models and baseline catalog

The experiment selects random forest, XGBoost and LightGBM. All 14 legacy
families, including logistic regression, remain selectable through experiment
model names. [The baseline catalog](../../configs/training/policies/model-baselines.json)
contains each model's fixed screening parameters, finite conditional search
spaces, pinned library versions, sources and setting-provenance notes. Models
in a staged experiment declare names and empty `parameters`; overrides/search
grids belong in the versioned catalog, so screening cannot silently use a
different baseline. Complete fitted settings are included in exported predictors.

Methodological evidence, published numerical settings, library defaults and
engineering safeguards are distinguished. The catalog does not claim optimal
parameters for these BTS flights. Random forest uses 200 trees/sqrt/leaf1;
XGBoost uses 100 rounds/depth8/rate0.1; LightGBM uses 100 rounds/31leaves/
unlimiteddepth/rate0.1/min_child_weight1. Model objectives adapt to three classes.
Centroids have no exposed model parameters and skip tuning. Finite small spaces
are sampled without replacement rather than repeated to fill a nominal budget.
LDA shrinkage is searched only with compatible solvers; operational thread,
device, seed and SVM probability-calibration controls cannot be trial dimensions.
Classifiers named LDA/Fisher are distinct from preprocessing LDA alternatives.

## Stages and chronology

1. Sample **500 subset/projection pairs per model**, balanced to 100 for each
   declared arm: none, PCA numeric/all, LDA numeric/all. Component-wise unranking
   samples valid subsets without constructing 591,871 subsets or 35.5 million
   complete configurations. The same candidate pairs and seed are used across
   families. Sine/cosine pairs and categorical vocabularies remain atomic;
   conflicting representations of a quantity cannot coexist.
2. Screen with the fixed model baseline, one whole-date chronological holdout,
   one classifier seed and up to 2,000 training-population records. Promote the
   best 50 complete candidates to three chronological folds on up to 10,000
   records. Retain the five best unique complete recipes for each model.
3. For each survivor, sample at most 40 new parameter settings from its catalog
   space, excluding the baseline, in batches of ten. Compare on three folds and
   one seed. After at least 30 trials, stop for three stale batches, where a
   significant improvement is 0.002 absolute macro-F1. Small cumulative gains
   count against the last significant incumbent, not just the preceding batch.
   Otherwise stop at the finite-space/trial cap. The exact limits are explicit
   engineering choices, not paper-prescribed constants or proof of convergence.
4. Check up to ten unique local alternatives per survivor: remove a feature,
   add/swap compatible derived representations, or change projection. Inserting
   a representation removes conflicting representations before evaluation. Keep
   three leading unique complete recipes after tuning and this feature recheck.
5. Confirm these three recipes with five chronological folds and classifier
   seeds 42–44. Select one per family by equal-fold, then equal-seed mean macro-F1,
   with existing delay-precision/severe-recall/name tie breaks. Inapplicable or
   failed candidates cannot win; all folds/seeds must complete for eligibility.
6. Freeze each winner, then refit it once for each final seed 42–46. Only now
   sample January–September 2023 for validation. No 2023 validation score drives
   a feature, parameter, plateau or tree-count decision; Q4 stays VM-only.

All search stages use **2022 records only**. Sampling is deterministic and
nested within a fixed training reservoir; prevalence is not artificially
balanced. All candidates in a resource rung share its rows/folds/seeds. Date
boundaries can change between resource rungs, so scores from unlike rungs are
not directly ranked together. Larger rungs and confirmation reassess survivors.
Preprocessing/scaling/PCA/LDA are fitted on each training fold only.

The configured final training population is explicitly **at most 10,000 eligible
2022 records**, matching `validation.max_per_split`; it is not every raw BTS
flight. The final five models share that training population and validation
sample, so differences measure classifier randomness, not different reservoirs.
Deterministic models may return identical seed results. Increase the declared
sample limit only after profiling finalist memory; dense PCA/LDA limits still
apply. Complete 2022 and January–September 2023 archive coverage must be acquired
for a release; the four-month benchmark subset is not a full release input.

This implementation stops **parameter-search batches**, not individual boosting
iterations. Boosting rounds are explicit, bounded catalog parameters; there is
no hidden early-stopping validation fit or post-stopping fold refit. This keeps
fit counts auditable. Per-iteration boosting stopping is a separate possible
extension requiring an inner chronological stopping population and explicit
iteration/refit accounting. No additional feature/tuning alternation is implicit.

## Counted budgets

| Stage | Per tunable model | Three selected models |
| --- | ---: | ---: |
| 500 screen pairs ×1 fold ×1 seed | 500 | 1,500 |
| 50 promoted ×3 folds ×1 seed | 150 | 450 |
| 5 survivors ×40 settings ×3 folds ×1 seed | 600 | 1,800 |
| 5 survivors ×10 local variants ×3 folds ×1 seed | 150 | 450 |
| 3 recipes ×5 folds ×3 seeds | 45 | 135 |
| 5 frozen final refits | 5 | 15 |
| **Upper bound** | **1,450** | **4,350** |

There are at most **2,442 seeded candidate/fidelity evaluations**, including final
refits, plus **15 held-out validation evaluations** (inference, not fits).
The 500 initial candidates already include projection arms; do not multiply by
five again. Actual work can shrink through finite spaces, pruning, duplicate
elimination or verified checkpoint reuse. Fit attempts include failed/inapplicable
preprocessing/model attempts. PCA/LDA fits are additional operations, not extra
classifier fits. Dry-run computes finite-space-aware stage counts for whatever
models are selected; centroids skip parameter trials. This is a new bounded
protocol, not faster exhaustive coverage.

The machine configuration uses 8 workers ×1 thread, CPU budget8, 12GiB admission
budget with parent2GiB/worker1GiB, and 128MiB private caches. Default accelerator
is CPU because that was usable in the machine benchmark. Optional `auto` mode
retains GPU probing, one-slot GPU serialization and CPU fallback; admission then
includes retry allowances (up to 7,250 attempts for the selected three families)
and requires an explicitly sufficient `max_fits`. CPU mode caps at 4,350. Memory
admission remains a reservation, not a hard RSS/VRAM cap.

## Checkpoints, compact evidence and export

The existing single-writer SQLite journal verifies fold outcomes and final model
hashes. Staged population namespaces distinguish fidelity stages and the fixed
final population; identities also bind exact baseline-catalog bytes, raw config,
features, inputs, source and runtime. Resume deterministically reconstructs stage
choices from verified fold results and repeats neither verified completed folds
nor verified final refits/validation. Incomplete work is retried. Pool size may
shrink with available resources; thread/backend identity must remain compatible.

Search folds retain compact scores, classification metrics, dates and parameters,
not repeated Gaussian/correlation matrices or airport/carrier diagnostic tables.
Large exploratory diagnostics remain available outside the staged search. The
parent retains bounded stage candidates and compact traces, never the full
Cartesian catalog. Private worker caches are reset between pools and restart
empty after an interruption; no fitted transform crosses a fold boundary.

`selection.json` contains catalog digest, policy, selected effective recipes,
compact stage outcomes, stopping reasons, timings and execution counters. It is
written before held-out labels are sampled. `manifest.json` binds its SHA-256;
the bundle checker verifies selected model names, semantic feature exclusions,
projections, legal parameter spaces, canonical feature configurations, five
member seeds and final artifact hashes without loading predictors. Preserve and
include `selection.json` when reviewing/copying a staged release bundle.
`training.json`, `validation.json`, `cache.json`, `execution.json`, checkpoint
files and content-addressed `blobs/` retain their existing roles. Release CI/Q4
must use the exact staged experiment/catalog/evidence when adopting a new bundle;
the checked-in default release config and old frozen bundle remain unchanged.

```bash
python -m scripts.training.run_experiments --experiment configs/training/ablations/staged.json --dry-run
python -m scripts.training.run_experiments --experiment configs/training/ablations/staged.json --data /path/to/development.zip --output artifacts/staged-run
# Continue an owned interrupted run with identical config/inputs/source/runtime:
python -m scripts.training.run_experiments --experiment configs/training/ablations/staged.json --data /path/to/development.zip --output artifacts/staged-run --resume
```

Notebook users set `LAIA_NOTEBOOK_EXPERIMENT=configs/training/ablations/staged.json`;
resume additionally uses the original explicit output directory and
`LAIA_NOTEBOOK_RESUME=1`. Default notebook/release behavior is preserved.

## Runtime estimate on the measured machine

The [real-BTS staged pilot](benchmarks/2026-12-06-staged/REPORT.md) executed
447 attempts including15finalrefits in241.63seconds, peak summedtreeRSS1.87GiB.
Weighting each phase to its configured cap predicts31.39minutes forsearch/refits.
Provisionally allow45–90minutes endtoend oncearchivesareavailable, including
source scans/heldoutinference/variation. This is not a measured full4350fitrun
or a confidenceinterval; it applies to the2k/10ksamplelimits and currentthree
models/CPUprofile only. Downloadtime is additional. No fullstudy orrelease
validation was run by thisimplementation task.

## Validation-selected VM candidates — implemented 6 December 2026

The staged experiment uses `selection.seed_policy: "best_validation"`. Train and
validate all five classifier seeds on fixed populations, choose each family's
validation winner by macro-F1/delay precision/severe recall/lowest seed, and
retain every artifact and validation record locally. A version3 selected-only
bundle under `vm-candidates/<bundle-id>/` carries only the chosen three weights
plus all-seed audit metadata. The VM evaluates those exact candidates, deploys
the Q4 winner with its own selected seed/hash, and logs `q4_selected.*` and all
validation scores in MLflow. Existing version2 bundles retain legacy behavior.
Use the matching reviewed experiment/catalog when verifying/adopting a new
bundle; legacy release defaults are unchanged. Q4 is model-selection evidence
when it chooses promotion. See [bundle paths, verification, seed policy and
scientific limits](VALIDATION_SEED_HANDOFF.md). No actual VM transfer/MLflow write occurred here.

### Notebook feature study update — 2026-12-06

The notebook now defaults to `configs/training/ablations/staged.json`. Its descriptive study retains distributions/violin plots, Kruskal–Wallis H tests, Cramér’s V, Spearman correlation, encoding diagnostics and temporal/subgroup analysis for raw and derived features. The obsolete top-k scoring/policy export and manual raw-feature shortlist interface have been removed. These statistics do not filter the staged search. Legacy selection-policy code/configuration remains for compatibility with earlier experiments. Full staged execution retains five final seeds for XGBoost, LightGBM and random forest and exports one validation-selected artifact per family.

Full configured run completed on 6 December 2026: **4,200 classifier fits**, **31min10s**, peak**2.81GiBRSS**, all 21 development archives, five final seeds per model, three verified validation-selected VM candidates. Selected seeds: forest 44, XGBoost 42, LightGBM 42. Selected validation macro-F1:0.341692/0.336346/0.337046 respectively; severe-delay recall remains low(3.6–4.1%). Full features, parameters, per-seed scores, hashes and limitations: [experiment report](experiments/2026-12-06-staged/REPORT.md). No VM transfer/publication performed.

## Current compact study — 6 December 2026

The notebook now defaults to `configs/training/compact.json` and `search_protocol: "compact"`. It keeps all predictor quantities, omits year/PCA/LDA from predictors and compares48 grouped encoding recipes ×three training imbalance policies on two fixed2022 chronological windows. The top2 encoding/policy pairs per family get eight regularization settings, followed by five final seed refits per selected family. CPU cap975fits(864screen+96grid+15final),495candidate/fidelity evaluations,15natural2023validation inference evaluations. Search fits up to10kactualtraining rows/window; final cap50k(49998ifexactthreeclassbalance). Allfive runs and per-class reports/counts are retained; only one validation-selected artifact per family goes into the verifiedthree-candidate VM bundle. A compact BTS experiment has now completed; no VM transfer has occurred (see completed results below).

Natural/weighted training shares rows; weights use only training labels. Balanced class reservoirs draw unique eligible flights within each training window; holdouts and2023 stay natural. PCA/LDA remain exploratory training-only notebook diagnostics. Cache/resume/source-identity/parent-only journal and bounded CPU/GPU retry controls remain active; autoGPU mode needs an explicit1625fit allowance. Historical baseline/exhaustive/staged sections below or above retain their original scope; they are not current notebook defaults. [Current protocol, precise windows/grids and limitations](COMPACT_SEARCH.md).

## Completed compact run — 6 December 2026

The full local experiment completed: 975 classifier fits, 15 final validation evaluations, 27min46s journal elapsed; 15 local model artifacts and three selected-only VM candidates verified. Five-seed mean macro-F1 changed RF0.339887→0.370414 / XGB0.336346→0.379397 / LGB0.337046→0.374122. Mean severe recall changed 4.03%→49.22% / 3.58%→40.66% / 3.71%→39.07%, respectively. Selected seeds are RF43/ XGB42/ LGB42. The same natural 10k 2023 validation sampling provenance/support is verified; multiple training interventions changed together, so this is not isolated causal evidence. Severe precision remains ~12%, with many false alerts and lower overall accuracy. No new in-sample training evaluation or calibrated operating point was established. [Measured results, per-seed scores, hashes, runtime scope and limitations](experiments/2026-12-06-compact/REPORT.md). No VM transfer, Q4 evaluation or MLflow publication was performed. Earlier pending-run statements record implementation/proposal time and are superseded by this observed completion.
