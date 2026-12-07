# Staged-search timing pilot — 6 December 2026

Requested by José Nuno Monsanto. This measured the implemented staged engine,
not the older exhaustive/joint workflow. The experiment remains unrun at its full
configured budget. The pilot did not evaluate 2023 validation or Q4, select a
release model, or publish a bundle.

Machine and source population are the same as the [earlier benchmark](../2026-12-06/REPORT.md):
i9-9900K (8 physical/16 logical CPUs), 64 GB RAM, verified January/April/July/
October 2022 archives. The fixed reservoir contains 10,000 eligible 2022 flights.
No additional data download or package/driver installation was performed.
GPU was not usable from this environment; the configured experiment uses CPU.

Pilot: 8 workers ×1 thread; 2,000-row screening and 10,000-row later stages;
30 screen pairs, six promotions, two survivors, eight parameter trials in batches
of four, three local alternatives and two recipes confirmed on five chronological
folds/three seeds, for each of the selected forest/XGBoost/LightGBM families.
The current baseline catalog and real finite trial spaces were used, including
100–400-tree trials. Fifteen final refits used the same 10,000-row training set
and seeds 42–46. These are benchmark artifacts, not reviewed release finalists.

The pilot executed **447 fit attempts**: 432 search/confirmation folds and 15
final refits. It took **241.63 seconds** internally (242.80 seconds subprocess
wall time); selection took208.60seconds and final refits/serialization33.03seconds.
An external /proc supervisor polled the entire process tree every0.2seconds:
peak summed RSS **1.87GiB**, peak PSS **1.43GiB**. RSS double-counts shared pages;
sampled peaks can miss short spikes and are not hard limits. No competing
regression suite was running during measurement.

## Stage-weighted prediction

Each phase is extrapolated separately to its declared fit cap, then measured
15-final-refit cost is added. This accounts for the much smaller screening
sample and different stage mix rather than multiplying a single global average.
Pool startup, private-cache behavior, preprocessing/PCA/LDA, model fitting,
classification metrics, IPC and durable compact journal commits are included.

| Stage | Pilot fits | Pilot seconds | Configured cap | Projected seconds |
| --- | ---: | ---: | ---: | ---: |
| screen | 90 | 22.50 | 1500 | 374.95 |
| promote | 54 | 25.59 | 450 | 213.25 |
| tune | 144 | 76.27 | 1800 | 953.36 |
| recheck | 54 | 26.78 | 450 | 223.14 |
| confirm | 90 | 57.21 | 135 | 85.82 |
| Final refits | 15 | 32.99 | 15 | 32.99 |

This gives **31.39 minutes for the capped search and refits**. Allow **45–90
minutes end to end once inputs are available**, including source scans, final
held-out inference, model-size differences, variable subset widths, cache
locality, thermal behavior and other machine activity. This is a conservative
planning scenario, **not a confidence interval or a measured full-run duration**.
The pilot did not measure complete 21-archive input scanning or 2023 validation;
those parts of the allowance are assumptions. Downloads are additional and
network-dependent. Early stopping/reuse may shorten work; more complex selected
recipes or contention may lengthen it. Larger data limits require a new profile.

The estimate applies to the actual **2,000/10,000/10,000 record caps**, not
training on every raw BTS flight. It does not extrapolate to other model families
or GPU execution. All five final seeds remain in the configured 4,350-fit cap.

Compact fold records averaged approximately1.7kB, compared with MB-sized Gaussian
reports in the earlier stress benchmark. The bounded driver does not construct
all35.5million configurations. These implementation changes remove the specific
RAM/report-retention barriers measured earlier for the configured bounded study;
they do not make exhaustive evaluation cheap or claim a memory guarantee.

Raw timings, phase counts, memory polling, catalog/population/harness digests,
failed/inapplicable fold evidence and projection arithmetic are preserved in
[results.json](results.json). Local full journals, selected pilot recipes, timing
harnesses and serialized benchmark predictors remain under ignored
`artifacts/staged-pilot-2026-12-06/`. Scores from this partial seasonal timing
sample are not release-quality claims. No commit/push or external publication.
