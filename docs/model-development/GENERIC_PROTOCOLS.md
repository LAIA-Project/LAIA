# Generic model-training protocols

Authorized by Jose Nuno Monsanto on 7 December 2026. The implementation supports
registered classifier adapters, not arbitrary class names or dynamic imports.
Saved historical experiment configurations remain intact; active
[compact](../../configs/training/compact.json) and generic presets now use
GPU-first execution with explicit CPU retry allowances.
The requester subsequently updated
[temporal-large](../../configs/training/temporal-large.json) to LightGBM plus the
three new families: four windows, 50k/100k/200k, five seeds, 2,364 base fits
(3,738 maximum GPU/CPU attempts).
See [current settings versus historical results](TEMPORAL_LARGE_SEARCH.md).
Existing study artifacts and their embedded configurations are not rewritten.

## Completed real-flight comparison

The four-model temporal study is now **completed**, not just configured:
2,352 actual fits, 60 final validation evaluations, 1h22m20.68s.
At the prespecified 200k size, five-seed macro-F1 means are
**0.386315 LightGBM / 0.379646 CatBoost / 0.384796 ExtraTrees
/ 0.377258 Balanced RF**. Severe precision remains 12.22–12.67%.
LightGBM leads the mean, but ExtraTrees' selected seed 45 scores 0.386895,
the highest individual selected artifact; comparison bases must remain distinct.

Actual final devices were CatBoost CUDA, LightGBM OpenCL and CPU for both forests.
The run used original local archives by explicit override and does not claim
DVC lineage. Twenty export-size members, 40 smaller-size diagnostics and four selected
candidates remain local; no release was adopted. See the
[complete report, exact recipes and all sizes/seeds](experiments/2026-12-07-four-models/REPORT.md).
The six-model preset below remains an unrun configuration, not additional
measured quality evidence. 2023 is reused model-selection validation.

## Models and catalogs

The registry supports the original fourteen families plus `catboost`,
`extra_trees` and `balanced_forest`. The opt-in
[six-model preset](../../configs/training/generic-six-models.json) compares RF,
XGBoost, LightGBM and these three additions.

Catalog-driven compact/staged configurations declare empty model parameters.
Omitted `baseline_catalog_version` means version1. Its original
[catalog](../../configs/training/policies/model-baselines.json) remains unchanged:
its digest is part of existing frozen selection evidence. Set
`baseline_catalog_version: 2` for the
[extended catalog](../../configs/training/policies/model-baselines-v2.json).
Joint/nested experiments instead retain explicit fixed parameters/search grids.

Adapters publish sample-weight support, native-categorical requirements and
intrinsic balancing. Unsupported requested combinations raise errors before
training; the engine never silently drops a model or policy. Future adapters
need registry/schema integration, capability declarations, legal catalog
parameters where applicable, runtime dependencies and frozen-roundtrip tests.
Supporting an adapter does not establish practical scalability or predictive
quality at a particular sample size.

## Policies and native categories

`compact_search.imbalance_policies` is the default list. Override it explicitly
per family, for example:

```json
{
  "imbalance_policies": ["natural", "class_weighted", "class_balanced"],
  "model_imbalance_policies": {
    "knn": ["natural", "class_balanced"],
    "balanced_forest": ["natural"]
  }
}
```

Only selected model names may appear in the override map. `class_weighted`
requires an actual sample-weight fit interface; weights come exclusively from
each training fold. `class_balanced` uses unique external training reservoirs.
Holdouts and January-September 2023 validation retain natural prevalence.

Balanced RF instead receives natural/unweighted external input and balances
classes internally per tree (`sampling_strategy="all"`, `replacement=true`,
`bootstrap=false`). External weighting/balancing and hidden imbalance-grid
controls are rejected. Its intrinsic mechanism is recorded in canonical
recipes and frozen effective configurations; "natural" describes the incoming
sample, not an internally unbalanced algorithm.

CatBoost receives categorical strings in a DataFrame, not one-hot columns.
Other configured columns remain numeric: native category support does not
require categorizing distance, duration or every clock component. In the
completed run it selected categorical calendar and numeric hour/minute for
both clocks. Fully categorical calendar/both-clock alternatives were screened
under all three policies but did not make its top-three encoding shortlist;
this is not proof of global optimality.
Numeric scaling and optional numeric PCA/LDA are fitted on training rows only;
categorical values remain strings, including unseen inference categories.
Compact still excludes projections; staged/joint/nested may use compatible
numeric-scope projections. All-feature projections or encoded ranked selection
with native categoricals are explicitly incompatible. Native DataFrame
admission checks the configured dense-byte budget; it is not a hard RSS bound.
CatBoost now participates in GPU-first capability checks, serialized GPU fits
and weighted CPU fallback with separately budgeted attempts. Its trained
artifact predicts explicitly on CPU and disables training-file writes.
ExtraTrees/Balanced RF remain the existing CPU algorithms; backend-selection
evidence states why. Unsupported model/data/parameter errors still propagate.
Compatible GPU builds/drivers are required; software routing tests are not
proof that a particular machine has a usable GPU.

Real CLI and notebook study inputs default to verified development DVC data
and portable lineage; explicit `--data` / `LAIA_NOTEBOOK_INPUTS` override that
default without claiming DVC provenance. Fetch/restore remains explicit.
See [DVC admission and resume](../dvc/0_SETUP_AND_USAGE.md#local-searchtrainingvalidation-input-mode).

## Configurable protocols

- **Compact:** at least two unique ordered 2022 windows with valid half-open
  dates, matching `validation.folds`, configurable sample caps and shortlist.
  All 48 grouped calendar/departure/arrival encodings remain eligible.
- **Grids:** each selected family needs a declared grid, including `{}` for
  its baseline alone. A grid can be a Cartesian object or a list of conditional
  objects. Arrays must be nonempty; conditional branches must not overlap.
  There is no fixed eight-setting limit. Explicit fit/run/time budgets still
  reject oversized workloads before execution; seeds, execution and imbalance
  controls are not ordinary compact tuning parameters.
- **Temporal extension:** increasing unique class-capable
  `learning_curve_sizes`, at least two unique `learning_curve_seeds`, an
  `export_size` belonging to those sizes and a `validation_sample_size`.
  Seeds must equal `validation.seeds`; validation size must equal
  `validation.max_per_split`; `final_train_limit` must cover the largest curve
  cap. Every family/size/seed fits afresh on deterministic nested training
  samples. All use the same configured natural validation population.
- **Staged:** existing screening/promotion/tuning/recheck budgets, sample caps,
  search/final fold counts and confirmation/final seeds are configurable.
  Confirmation seeds must belong to the final seed set; budget/sample
  consistency checks remain active.
- **Finalist exports:** at least two distinct final seeds are required because
  reports use sample SD. Presets retain five. Seed SD is not temporal/data
  uncertainty, and larger grids do not guarantee the best encoding.

The six-model compact preset uses the historical two windows/caps, eight grid
settings per family and five final seeds: **1,758 base fits**
(1,536 screening + 192 tuning + 30 final), **894 candidate/seed runs** and
30 validation evaluations. Its GPU-first cap is **2,733 attempts**, including
possible CPU retries. This is a configured upper bound, not a measured
runtime or new real-flight result. Display its plan without fitting:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/generic-six-models.json --dry-run
```

Changing settings changes run identity. Start a new output directory rather
than weakening resumability checks or reusing completed historical task evidence.
Cache identity includes backend class, training population/labels/seed,
effective transforms, model source and relevant library versions.

## Frozen Delivery and evidence boundaries

The reviewed experiment carries model names, catalog version and configured
sizes/seeds/grids. The strict verifier derives expected counts from it and
checks canonical recipes, catalog/selection hashes, full learning-curve
evidence and selected-seed provenance. Only the predesignated export-size
models enter release blobs; all other sizes remain diagnostics even when
larger. Selected-only bundles retain validation evidence without claiming local
diagnostic weights. Delivery packages both catalogs in its isolated runtime
and accepts the matching reviewed bundle without retraining or changing seeds.

Preparing code/configuration is not authorization to run another study, adopt
models, transfer to the VM, publish to MLflow, edit a PR, commit or push.
The repeatedly used 2023 validation population remains development/model-
selection evidence, not an independent final test. Q4 remains outside local
tuning and selects the frozen winning family only under the reviewed VM flow.
