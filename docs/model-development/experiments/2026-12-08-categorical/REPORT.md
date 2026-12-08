# Fixed categorical follow-up: completed results and mixed-search comparison

Completed **8 December 2026**, requested by **José Nuno Monsanto (@jnmonsanto)**.
This is local model-selection evidence, not an independent final test or release.

## What this experiment tested

The [categorical preset](../../../../configs/training/temporal-categorical.json)
replaced the previous study's 48-recipe encoding screen with one categorical
calendar/departure/arrival recipe and **128 hyperparameter settings per family**.
All eight predictor sources remain: calendar, carrier, origin, destination,
scheduled departure/arrival clocks, distance and scheduled duration. Calendar
components and clock hour/minute are categorical; distance/duration stay numeric
with training-fitted robust scaling. CatBoost uses native categories; other
adapters use training-fitted one-hot encoding. No year, PCA/LDA or outcome feature
was introduced.

The four chronological 2022 windows, 10k training/5k natural holdout caps,
seeds 42–46, nested 50k/100k/200k final samples and designated **200k export size**
are unchanged. Imbalance policies were fixed to the previous winners:
LightGBM/ExtraTrees class-weighted, CatBoost unique class-balanced, Balanced RF
natural external rows with intrinsic per-tree balancing. No new policy search.
Training-only transformations/balancing and natural validation prevalence remain.

Selection used mean macro-F1 across the four 2022 holdouts; catalog baselines
remained eligible if the grid regressed. Then selected configurations were frozen
and refitted at all three sizes. See the [complete protocol and grids](../../TEMPORAL_LARGE_SEARCH.md#fixed-categorical-hyperparameter-follow-up--8-december-2026).

## Evidence and comparability

- [results.json](results.json): full-precision aggregate scores/deltas, source
  evidence hashes, timing, validation identity and sample counts.
- [comparison.csv](comparison.csv): all seven mean metric comparisons.
- [learning-curve.csv](learning-curve.csv): all 12 model/size groups and macro-F1
  seed sample SD.
- [per-seed.csv](per-seed.csv): all 60 members, training counts, device, scores
  and artifact hashes; CPU-only families mark fallback as not applicable.
- [selection-summary.json](selection-summary.json): frozen winning parameters,
  active features and training policies.
- [experiment.json](experiment.json), [run-identity.json](run-identity.json):
  effective experiment and checkpoint data/source/runtime identity.

These are deterministic extracts of saved JSON/checkpoint evidence, not rerun
predictions. Source commit was `8458031dfd189669e749bbb1bb8dc88ff35d1853`,
**dirty=true**; the commit alone cannot reproduce uncommitted source.

Both studies used the **same 21 original monthly ZIP byte identities**, through
explicit local `--data`, not DVC lineage. Both evaluated the **identical natural
10,000-flight January–September 2023 sample**: 7,793 on-time, 1,452 moderate,
755 severe (7.55% severe prevalence).
Validation sample SHA-256:
`31b176ce93d3373280935bccaa725b5f0674214e8ce018f6adba99936a0dc436`;
eligible-population SHA-256:
`301c1fc4d7757d61fb8f12621edbdbb36c6a266361599e67341b43873ddfb3c5`.
Fresh predictors produced fresh predictions/scores; only the population was
reused. The original/DVC snapshot discrepancy remains separate and unresolved.

## 200k five-seed validation means

Previous means come from the [7 December mixed-search study](../2026-12-07-four-models/REPORT.md).
Changes are absolute macro-F1 units, not relative percentages.

| Model | Mixed-search macro-F1 | Categorical macro-F1 | Change |
| --- | ---: | ---: | ---: |
| LightGBM | **0.386315** | 0.383179 | -0.003136 |
| CatBoost | 0.379646 | 0.372676 | -0.006971 |
| ExtraTrees | 0.384796 | 0.380618 | -0.004178 |
| Balanced RF | 0.377258 | **0.382533** | **+0.005275** |

| Model | Accuracy: mixed → categorical | Severe precision: mixed → categorical | Severe recall: mixed → categorical |
| --- | ---: | ---: | ---: |
| LightGBM | 53.740% → 53.220% | 12.670% → 11.960% | 41.325% → 40.424% |
| CatBoost | 51.952% → 50.326% | 12.335% → 11.895% | 47.205% → 49.510% |
| ExtraTrees | 53.996% → 52.616% | 12.362% → 12.315% | 45.325% → 45.007% |
| Balanced RF | 51.800% → 53.140% | 12.222% → 12.414% | 48.636% → 46.199% |

Only Balanced RF improved macro-F1. CatBoost increased severe recall but lost
precision, accuracy and macro-F1. The previous mixed-search LightGBM remains the
best 200k family mean across these two studies. This is not a universal ranking
across every training size or selected single seed.

Severe precision remains **11.89–12.41%**: approximately 87.6–88.1% of predicted
severe alerts are not severe. More hyperparameter settings and categorical clocks
did not resolve this operating-point limitation.

## Learning curves and selected artifacts

| Model | 50k macro-F1 | 100k macro-F1 | 200k macro-F1 | Selected 200k seed |
| --- | ---: | ---: | ---: | ---: |
| LightGBM | 0.370884 | 0.376784 | 0.383179 | 44 |
| CatBoost | 0.369194 | 0.369395 | 0.372676 | 44 |
| ExtraTrees | 0.382477 | **0.383044** | 0.380618 | 44 |
| Balanced RF | 0.380063 | 0.380255 | 0.382533 | 46 |

The export size remains 200k, not retrospectively changed to ExtraTrees' best
validation size. Balanced CatBoost fits use 199,998 unique rows at the nominal
200k cap (66,666/class); the other families use 200,000. Five-seed means above
are not the selected seed's metrics. Seed SD describes classifier-seed variation,
not temporal/data uncertainty or statistical significance.

## Execution, failure and recovery

The first attempt in `artifacts/temporal-categorical-2026-12-08` stopped at
01:59 UTC with 1,546 completed fold tasks after a native CatBoost CUDA OOM.
It is preserved, not resumed/migrated into the successful run.

With explicit requester approval, the fresh run in
`artifacts/temporal-categorical-isolated-2026-12-08` started at
02:22:47.508423 UTC and completed at 03:42:27.043157 UTC:
**1h19m39.53s journal elapsed**, **2,112 classifier fits**, **60 validation
evaluations**, and 12 equivalent task reuses. This successful-run interval excludes
the failed attempt, implementation, tests and capability checks.
The prior mixed run took 1h22m20.68s with 2,352 fits; this is descriptive, not a
controlled hardware benchmark.

Search accounted for 2,052 distinct configuration/fold tasks; final learning
curves added 60 fits. GPU fits/probes now use disposable spawned children;
CatBoost categorical storage uses pinned host RAM and GPU fraction 0.4.
Native GPU-child death can trigger the existing bounded CPU retry without
destroying the outer pool. All 30 final booster members recorded GPU execution
and no fallback; the two forests remained CPU models. Full-study fit accounting
matches 2,052 + 60 without extra recorded classifier retries. GPU-memory warnings
alone did not indicate failure. This does not establish a general OOM guarantee.

## Frozen-model preservation and publication boundary

Both studies' **full 20-member bundles and selected-only four-model bundles**
passed fresh contract/hash verification without loading predictor binaries.
Each also retains 40 smaller-size diagnostic models.

| Bundle | Predictor blobs | Total blob size | Largest blob |
| --- | ---: | ---: | ---: |
| Previous mixed full | 20 | 564.00 MiB | 73.69 MiB |
| Previous mixed selected-only | 4 | 113.03 MiB | 73.69 MiB |
| Categorical full | 20 | 1,464.85 MiB | 260.70 MiB |
| Categorical selected-only | 4 | 293.68 MiB | 260.70 MiB |

Sizes exclude manifests/diagnostics and are measured binary MiB.
The preserved selected-only bundles are:

- [Previous mixed bundle](../../../../artifacts/temporal-four-models-2026-12-07/vm-candidates/a096a1c453564ba25de6fbced842a6cdb60d8849f45f983fd0ada648f5997da1/manifest.json).
- [Categorical bundle](../../../../artifacts/temporal-categorical-isolated-2026-12-08/vm-candidates/5078cc926c550ec1199f833a1a7a115bf945b513b943f1fcd3c084dea6dfab4b/manifest.json).

`artifacts/` is Git-ignored: local preservation is not a remote backup or a
committed release. At report compilation the tracked `configs/finalists/` bundle
had not been replaced. **Subsequent explicit release preparation on 8 December**
adopts the previous mixed-study four selected models there, not the categorical
models; see [current handoff status](../../VALIDATION_SEED_HANDOFF.md#mixed-study-default-bundle-adoption--8-december-2026).
The previous selected-only blobs are below GitHub's 100 MiB per-file limit,
though the bundle is substantial. The categorical bundle contains a 260.70 MiB
blob and cannot be pushed as ordinary Git files. Do not silently force-add
artifacts or introduce LFS: Delivery currently checks out with `lfs: false`.
A reviewed artifact-storage/release strategy is needed for that larger bundle.

No staging, commit, push, VM transfer, Q4 evaluation or MLflow publication was
performed. Selecting release files, committing and pushing each require the
standing explicit approvals.

## Interpretation limits

Encoding restriction, larger grids and execution settings changed together;
imbalance policies were fixed instead of searched. Consequently this is **not**
a single-factor causal test that categorical encoding is worse. Larger grids
can also select 2022-specific behavior. Repeated 2023 inspection and seed
selection make this model-selection evidence, not an untouched final test.
No local Q4 testing was introduced. No claim of eliminated overfitting,
statistical significance or a production-ready severe-alert threshold is made.
