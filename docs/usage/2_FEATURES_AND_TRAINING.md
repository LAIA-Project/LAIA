# Feature analysis, experiments and one final model

Created 8 November 2026. These procedures have separate responsibilities:
**notebook = raw-feature evidence; engine = predictive comparisons; Delivery =
tracked exact-winner release training**.

## 1. Acquire and preserve data

The downloader discovers official Reporting Carrier full-column archive links;
it does not guess a URL, extract ZIP members or remove outcome/audit columns.
It stores compressed archives and a local manifest with byte hashes, table/header/
partition evidence; verified existing archives may be reused, unmatched bytes
fail rather than being overwritten.

An explicitly bounded acquisition example:

```bash
python -m scripts.data.download_bts --output data/raw/bts \
  --partition 2022-01 --partition 2022-02 --workers 2
```

No `--partition` downloads **all 24 months**, including historically inspected Q4.
For model development request only January 2022-September 2023; downloader scope
is independent of the sampler's later label protection. Data, artifacts and
environments stay outside Git. DVC is not yet implemented.

The notebook default requires the complete 24-month manifest but opens only the 12
training archives. For a deliberately smaller study use `LAIA_NOTEBOOK_INPUTS`
and record that subset instead of pretending the manifest is complete.

## 2. Feature-only notebook

Open [the notebook](../../notebooks/01_flight_feature_analysis.ipynb) in VS Code/
Jupyter with the project Python 3.10 environment and notebook dependencies.
Prespecify input, cap and seed before examining outcomes:

```bash
export LAIA_NOTEBOOK_INPUTS='["data/raw/bts/your-2022-archive.zip"]'
export LAIA_NOTEBOOK_SAMPLE_LIMIT=2000
export LAIA_NOTEBOOK_SEED=42
export LAIA_NOTEBOOK_OUTPUT_DIR=artifacts/my-feature-evidence
```

Use an actual existing file instead of the placeholder. The output must be new.
Without explicit output the notebook creates an ignored timestamped directory.
Run all cells. Retain source outputs empty; do not commit raw rows/large figures.

Evidence includes availability/leakage, overlapping missing/invalid counters,
class/month/carrier/origin support, distributions, Kruskal-Wallis/chi-square
associations with effect sizes/BH corrections, Spearman redundancy and JSON/CSV/
figures. The sample is training-only; future labels are withheld before eligibility.
Calendar/local-clock coordinates are descriptive, not a chosen predictive encoding.

The last cell may export a manually reviewed shortlist: fill `REVIEWER` and a
`consider`/`exclude` decision plus rationale for **each of the eight raw sources**.
No automatic cutoff adopts features. A shortlist is not a model config;
translate reviewed hypotheses into separate controlled `drop_sources`
experiment files and evaluate their combined effects.

The notebook does **not** fit classifiers/scalers/PCA/LDA, rank models, grid-search,
register MLflow or score held-out validation/test outcomes.

## 3. Predictive experiments

Validate/count without input reads:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/unified_training.json --dry-run
```

To execute a reviewed config on actual declared archives, use an unused output:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/unified_training.json \
  --data data/raw/bts/your-2022-archive.zip data/raw/bts/your-2023-archive.zip \
  --output artifacts/my-reviewed-experiment
```

These filenames are placeholders, not shipped samples. Sufficient distinct dates
and all-class support must exist on both sides of every outer/inner fold.
Archive size or a valid dry-run does not establish that support.

The shared engine:

1. Reservoir-samples the common eligible completed-flight population for each
   declared seed. Cancelled/diverted/missing-label/invalid-required-input rows are
   excluded with counts. No class balancing or random date shuffle.
2. Uses 2022 alone or pre-Q4 pooled development. Splits whole sorted dates into
   six near-equal blocks; five expanding-window outer folds score later dates.
3. Fits vocabulary/scaling/projection/classifier on training only. Enabled grids
   repeat that fitting in chronological **inner** folds within outer training.
4. Selects a complete inner trial by mean inner macro-F1; refits on outer training,
   then evaluates that outer future partition.
5. Requires every declared seed/fold for ranking. A failed trial/procedure stays
   visible; successful folds alone do not qualify a candidate.
6. Averages folds equally within seeds, then seeds equally; ranks macro-F1,
   breaking exact ties by delay precision, severe recall, deterministic name.
7. Enforces configured minima. No eligible procedure means no final export.
8. Research without Q4 comparison resamples development with `final_refit_seed`,
   searches/refits one global winner. Delivery's `selection.q4_comparison`
   instead selects one complete eligible recipe per model family, runs each
   champion's development-only final search/refit, then freezes all finalists.
9. Only after freezing, reads shared eligible Q4 flights and evaluates all
   finalists without fitting. Q4 macro-F1 (same tie-breakers/minima) selects
   the final model; exact winning bytes are copied, not retrained.

Do not select a lucky seed/fold or reinterpret the winner's outer score as an
unbiased final test: choosing among many procedures creates selection optimism.
Q4 was opened historically and is **non-pristine**. In explicit Q4 mode it is
second-stage selection/validation data, never preprocessing/model-fitting data
or an independent final test. Do not tune recipes, seeds or thresholds on it.
The current baseline uses full eligible Q4. Optional
`selection.q4_comparison.max_rows` caps one shared reservoir sample; omission
means full data. `seed` fixes that sample if capped.

## 4. Reports and artifacts

Inspect `experiment.json`, `summary.json`, `ranking.csv`, seed/candidate fold and
search reports. Export-enabled runs add:

```text
selected/
  predictor.joblib
  feature_config.json
  report.json
```

The predictor contains deterministic raw extraction plus all learned preprocessing
and the classifier. Keep the entire bundle and source/input/config hashes, not
just classifier coefficients or a copied JSON. Final report records effective
parameters, seed, support, final search and checksums. Q4 mode adds
`finalists/<model>/` bundles, `q4-population.json` (counts/hash/role) and
`q4-comparison.json` (all finalist scores/ranking/winner). A shared JSONL
population supports bounded-memory evaluation; its full flight rows are not
uploaded to MLflow. The winner's matching finalist report is copied unchanged.
Independent `test_evaluated` stays false; Q4-selection evidence is explicit.
Class/confusion/warning/subgroup metrics are exact across batches; log-loss is
streamed for probabilistic models. Q4 AUC/AP are explicitly unavailable in this
mode rather than retaining every probability row in RAM.

Metrics include macro-F1, accuracy, class precision/recall/F1, collapsed delayed-
warning precision/recall, severe precision/recall, confusion matrices and airline/
origin support; probability metrics only when supported. Groups below 30 rows
are marked insufficient. A high majority-class accuracy may coexist with poor
delay recall. Seed SD is descriptive, not a confidence interval.

The general experiment CLI exits nonzero on partial-candidate failures even when
complete alternatives rank; inspect saved statuses/traces. Delivery can package
a complete registered eligible winner despite recorded alternative failures,
but cannot fallback on incomplete seeds, failed final fit or failed registration.

## 5. Optional tracking and distinct local baseline

No tracking occurs by default. Explicit registration example, after installing
tracking requirements and privately configuring authenticated MLflow:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/delivery.json \
  --data data/raw/bts/your-development-archive.zip \
  --output artifacts/my-tracked-experiment \
  --track --experiment-name flight-delay-development \
  --model-name flight-delay-model --release-id my-reviewed-local-run
```

This mutates MLflow; it is not a read-only test or a GitHub release. Export must
be enabled and all three names supplied; see [operations](5_OPERATIONS.md).

For the separate frozen train-only local reference:

```bash
python -m scripts.training.train_flights \
  --data data/raw/bts/your-2022-archive.zip data/raw/bts/your-2023-archive.zip \
  --output artifacts/my-baseline --limit 10000
```

It fits 2022 training once and reports disjoint January-September 2023 validation;
its model choices are logistic/dummy, not the 14-family engine. It neither
registers nor deploys. `scripts.training.train_candidates` is a retained legacy
fixed-policy regression reference, **not current Delivery**.

## Resource planning

Procedures are model xdate xclock xscaler xarrival xrepresentation combinations.
`drop_sources` is one shared set, not another product. For S seeds, C procedures,
O outer folds, I inner folds and grids Gc: outer=S*O*C, inner=S*O*I*sum(Gc) for
enabled search. Export adds at most I*max(Gc) final-search fits plus one refit.
No-search procedures contribute zero inner fits.

The all-model/projection example is 1,751 fits with five seeds; ten/twenty seeds
would yield 3,501/7,001 at the same settings. It is **not** a recommended first VM
run. Start with 26-fit Delivery and measure wall time/peak RSS/disk/network/inference
under concurrent services before expanding; see the
[commissioning plan](../cicd/8_UNIFIED_TRAINING_COMMISSIONING.md).
