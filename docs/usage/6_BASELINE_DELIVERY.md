# Logistic encoding/projection baseline for Delivery

Requested by **jnmonsanto**,8 November2026.
Configuration: [delivery.json](../../configs/training/delivery.json).
This is a release-admissible configuration, not evidence of real-data quality,
VM capacity or a performed deployment.

## Exact comparison

- Logistic regression only, fixed `max_iter:1500`, nested grid search over
  `C:[0.1,1.0,10.0]` using three inner chronological folds.
- All four date options: numeric,categorical,cyclic,cyclic_trend. Trend is cycles
  plus ordinal days, not an epoch/timezone conversion.
- All three clock options: numeric,categorical,cyclic, applied to both scheduled
  departure and scheduled arrival. Arrival is included in every fixed procedure;
  selector procedures may exclude it according to their training-only ranking.
  Like every other predictor group, it is controlled only by `drop_sources`;
  this baseline's empty list retains all eight sources.
- All scaling options: standard,robust,maxabs,none.
- Exact notebook export is copied, byte-for-byte, to
  [feature-selection-policy.json](../../configs/training/policies/feature-selection-policy.json).
  The baseline already points to it. Every fixed recipe retains a selector
  counterpart, searching all eight raw-source counts inside inner validation.
  Notebook exploratory rankings never replace fold-local selection.
- No projection; numeric/full-matrix PCA95% variance; numeric/full-matrix LDA
  up to2components. LDA here is **preprocessing**, not a second classifier.
- Five reservoir seeds42–46, fixed classifier42, final-refit42.
- Five chronological whole-date outer folds over pooled January2022-September2023
  development; cap10,000 retained rows per historical split.
- 480 procedures x5seeds x5folds =12,000 outer fits, plus486,000 inner fits,
  at most72 winner-only final-search fits and one refit =**498,073 fits**.
  Explicit `max_runs:2400`, `max_fits:498073`,
  `max_feature_selection_tests:1320256`,256MiB dense-workspace guard.
  Hyperparameter trials occur inside each procedure; they are not independently
  selected using outer validation labels.

## Metrics and export decision

The earlier second metric was **delayed-flight warning precision**: among flights
predicted moderate or severe delay, the fraction actually delayed by at least15
minutes. It makes false warnings visible; it does not guarantee correct severity.
Recall prevents ignoring how many delays are missed, and severe precision/recall
plus the confusion matrix show severity errors.

As explicitly reconfirmed, **macro-F1 ranks complete aggregate procedures**;
delay precision is reported and breaks exact macro-F1 ties, followed by severe
recall/name. `selection.minimum:{}` imposes **no precision floor**, including80%.
This is not a weighted two-metric objective. Other supported metrics are reported
automatically; they do not need a list in this schema.

`export_models:true` selects the best eligible complete all-seed/all-fold
procedure **within each configured model family**, resamples development with
the final seed, re-searches each champion's grid on that development sample and
refits each once. All finalists are frozen before any Q4 labels are read.

```json
"selection": {
  "metric": "macro_f1",
  "minimum": {},
  "q4_comparison": {"seed": 42}
}
```

The baseline omits `q4_comparison.max_rows`, so every eligible flight in
October–December2023 is evaluated, using a shared on-disk population and bounded
inference batches. Optionally add `"max_rows":10000` inside `q4_comparison` for
one fixed shared reservoir sample; omit it to restore full evaluation. Explicit
null/zero/negative caps fail validation.

Q4 macro-F1 ranks the family finalists, ties use delay precision/severe recall/
name, and configured minima gate both stages. With logistic only, Q4 assesses the
single finalist; adding model families makes this a cross-model tournament.
No family without a complete eligible development champion is silently skipped.
No finalist is retrained, retuned or replaced with another recipe using Q4.
Q4 is historically inspected **selection/validation data**, not a pristine or
independent final test; its winner score is selection-biased.

Bundles live in `finalists/<model>/`; `q4-comparison.json` records all scores and
the winner. Q4 confusion/class/warning/subgroup metrics are exact streamed
counts; log-loss is available for probabilistic models, but AUC/AP are explicitly
unavailable in streaming mode. Independent `test_evaluated` remains false, with
separate Q4-selection evidence. Exact winning predictor/config/report bytes are
copied to `selected/`, registered once in MLflow and copied to the release bundle
without another fit. All finalist reports/Q4 scores are logged, not just the winner.
Full-Q4 inference adds time/storage beyond the498,073fit baseline budget.

## Preflight and integration

```bash
python -m scripts.training.delivery \
  --training-config configs/training/delivery.json \
  --feature-selection-policy configs/training/policies/feature-selection-policy.json \
  --dry-run
```

Dry-run reads config/schema and admits model/budgets, but no BTS data/tracker.
Real workload acceptance still needs all-class/date support, convergence and
RAM/time evidence. Full encoded PCA/LDA can hit dense bounds or4GiB VM/container
ceilings; this 498,073-fit job plus scoring is not runtime-certified.
The expanded config passes admission, but real runtime is unmeasured and this is
a substantial commissioning risk. No workflow timeout/resource limit was raised.
No silent fallback for rejected projection, failed refit or registry outage.

For the reviewed shared release, set repository variable **`LAIA_TRAINING_CONFIG`**
to **`configs/training/delivery.json`** under separate authorization.
Also set **`LAIA_FEATURE_SELECTION_POLICY`** to
**`configs/training/policies/feature-selection-policy.json`** under separate
authorization. The repository-local policy must be committed with the reviewed
source before hosted Delivery can use it. No remote variable was changed here.
Existing MLflow endpoint/experiment/model variables and private credentials must
also be configured and verified from the runner and training container.

Current trigger is **PR CI -> reviewed merge to develop -> push CI -> Delivery
-> Staging**. A PR itself is tested, not deployed; credentials/training/publication
are not granted to ordinary PR CI. Do not alter this trusted boundary to bypass
merge/review. Default-branch workflow publication may also need deliberate bootstrap.

Delivery uses the exact tested source and exports one registered winner. Staging
pins candidate model/config file hashes,source revision and immutable image digest,
then approves the **matching MLflow model version** after checks. It does not
download whichever version a mutable alias currently points to. Production main
promotion is separate and automatic on authorized push, using the staged image.

No GitHub setting,PR,commit,push,real training,registry mutation or VM action was
performed by creating this file. See [operations](5_OPERATIONS.md) for gates.
