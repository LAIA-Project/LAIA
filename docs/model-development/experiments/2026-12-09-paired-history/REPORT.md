# Paired LightGBM historical-feature study — 9 December 2026

Requested and authorized by José Nuno Monsanto (@jnmonsanto).
Both fresh local runs completed successfully. **Recommendation: do not
promote the historical-feature model on this evidence alone.** The primary
metric improves only slightly, accuracy falls, and severe alerts remain
mostly false. This recommendation is not a release decision.

## Result at the predesignated 200k export size

Five-seed means; proportions except macro-F1 and log loss:

| Metric | Fresh paired baseline | With history | Change |
| --- | ---: | ---: | ---: |
| Macro-F1 | 0.380738 | 0.382592 | +0.001854 |
| Accuracy | 53.310% | 51.986% | -1.324 pp |
| Severe precision | 12.422% | 12.758% | +0.335 pp |
| Severe recall | 42.384% | 47.550% | +5.166 pp |
| Any-delay precision | 30.493% | 30.792% | +0.298 pp |
| Any-delay recall | 64.286% | 69.234% | +4.948 pp |
| Any-delay F0.5 | 0.340760 | 0.346382 | +0.005622 |
| Severe average precision | 0.130204 | 0.129914 | -0.000290 |
| Macro one-vs-rest AUC | 0.643506 | 0.648982 | +0.005475 |
| Log loss (lower is better) | 1.018066 | 1.036421 | +0.018355 |

History detects more severe outcomes at the existing classifier operating
point, but does not solve false alerts. Mean severe true positives rise
from **320 to 359** on 755 actual severe outcomes; false positives rise
from **2,256 to 2,455**. Approximately **87.24%** of enhanced severe alerts
are false. Severe ranking AP does not improve and probability log loss
worsens; higher recall is not evidence of well-calibrated risk estimates.

The selected artifacts are baseline **seed 45** and history **seed 42**,
chosen under the existing seed policy. Their scores must not be substituted
for five-seed means. Selected confusion matrices (rows actual, columns
predicted; order `on_time`, `moderate_delay`, `severe_delay`):

```text
Baseline seed 45                 History seed 42
4559  1449  1785                 4359  1494  1940
 528   452   472                  456   481   515
 260   175   320                  223   173   359
```

For these selected artifacts specifically, history adds **39** true severe
alerts and **198** false severe alerts; the corresponding five-seed-mean
false-alert increase is **199**.

## Controlled comparison and leakage safeguards

- Fixed reviewed [baseline configuration](../../../../configs/training/paired-phase-a-baseline.json)
  and [history configuration](../../../../configs/training/paired-phase-a-history.json).
  Both use LightGBM, numeric calendar/departure encodings, cyclic arrival
  encoding, robust numeric scaling, no projection, natural class-weighted
  training. The fixed recipe has 100 estimators, learning rate 0.1, 31 leaves,
  unlimited depth and minimum child weight 1. No broader grid was run.
- History adds ten route/route-time predictors, smoothing alpha 2 and
  minimum support 5. They are derived from eligible prior outcomes using
  simulated actual-arrival availability and scheduled-departure cutoffs.
  DST-aware schedule resolution and physical-flight identity exclusions
  remain active.
- Both arms use time-aware supervision. Four expanding 2022 windows each
  use 10,000 training and 5,000 natural-prevalence holdout flights. A training
  label must be available before the applicable fit instant. Histories roll
  forward during holdout/validation as earlier outcomes become available;
  they are not a frozen-at-year-start lookup.
- Final learning curves use identical natural samples of 50k/100k/200k and
  seeds 42–46. Class weights apply only to training. Each final member uses
  the nominal unique training size. **200k was designated for export before
  results**, not selected retrospectively from the curves.
- Final eligible training population: **6,525,096**. The common 200k sample
  contains 157,964 on-time /28,059 moderate /13,977 severe flights. Both arms
  withhold the same 4,480 departures at/after the final fit instant and
  2,427 not-yet-available labels.
- Validation is the same **10,000 January–September 2023 flights**:
  7,793 on-time /1,452 moderate /755 severe. Physical identities, labels,
  base predictors, windows, sampling and selected fixed recipes match.
  Enriched predictor hashes legitimately differ after adding history.
- All 21 input ZIP SHA-256 values matched the completed mixed-study
  provenance before launch (587,692,050 compressed bytes). Original local
  archives were explicitly approved; this is **not DVC-lineage evidence**.
  The pinned airport source supplies 7,590 IATA timezone mappings.
- Q4 2023 was not used. January–September 2023 has been consulted repeatedly
  and remains iterative validation/model-selection evidence, **not an
  independent final test**.

## Learning curves and temporal consistency

Each cell is a five-seed mean; severe P/R are percentages.

| Training size | Baseline F1 | History F1 | Delta F1 | Baseline severe P/R | History severe P/R |
| --- | ---: | ---: | ---: | ---: | ---: |
| 50k | 0.380027 | 0.369063 | -0.010964 | 12.201 /36.556 | 11.933 /42.252 |
| 100k | 0.382044 | 0.381391 | -0.000652 | 13.001 /41.722 | 12.757 /41.457 |
| 200k | 0.380738 | 0.382592 | +0.001854 | 12.422 /42.384 | 12.758 /47.550 |

History is not consistently better across sample sizes. The 100k baseline
outperforms the 200k baseline on macro-F1; these results do not establish
monotonic improvement from adding data.

Fixed-recipe 2022 holdouts, seed 42:

| Holdout | Baseline macro-F1 | History macro-F1 | Delta |
| --- | ---: | ---: | ---: |
| 16–30 April | 0.349921 | 0.366867 | +0.016946 |
| 16–31 July | 0.407145 | 0.413897 | +0.006751 |
| 16–31 October | 0.377840 | 0.395279 | +0.017439 |
| 16–31 December | 0.361503 | 0.358813 | -0.002690 |

The unweighted four-window aggregate improves, but December regresses.
These small-training-window checks are not a repeated temporal evaluation
of the final 200k artifacts.

200k macro-F1 seed SD is **0.000002164** baseline and **0.000032340** history.
Seeds share fixed sampled flights, and this largely deterministic recipe
varies little between fits. Seed variation does **not** quantify sampling,
temporal or deployment uncertainty. No significance claim or elimination
of overfitting follows from these SDs.

The older mixed-study LightGBM mean was 0.386315. It is context, not the
causal baseline here: revised availability/identity/sampling safeguards can
change training relative to that legacy run. Historical-feature effects
must be measured against the freshly paired baseline above.

## Runtime, computation and coverage

| Evidence | Baseline | History |
| --- | ---: | ---: |
| Outer wall time | 27m45.40s | 66m28.44s |
| Actual classifier fits | 19 | 19 |
| Final validation evaluations | 15 | 15 |
| Reused duplicate tuning-fold tasks | 4 | 4 |
| Computed journal task records | 35 | 35 |
| Screening-stage recorded elapsed | 5.13s | 6.69s |

Combined wall time: **94m13.84s**, **38 classifier fits**, **30 validation
evaluations**. All classifier fit execution records report GPU, one attempt
and no CPU fallback. A duplicated one-setting tuning grid reused the four
screening-fold fits per arm. Task counts are not classifier-fit counts.
Classifier-fit counts are journaled study fits, excluding capability probes.
Screening elapsed covers that stage only, not preprocessing or all final
fits.

History took approximately **2.39×** baseline wall time, an extra
**38m43.05s**. These sequential runs are not a controlled cold-cache/warm-cache
benchmark. Overall times include raw-data processing, UTC/availability
resolution, sampling, history construction, evaluation and export. Baseline
was still in population preparation after 17m38s; making the grid larger
would not address that observed preparation bottleneck.

The configured 8-CPU/12-GiB admission budget is an estimate, **not** a hard OS
reservation. Peak RSS/VRAM, production latency/throughput and exact end-to-end
phase breakdowns were not measured; a single process-RSS observation is
not a peak measurement.

The rolling validation history audit reports **11,550,058 admitted events**,
excluding 263,960 cancelled, 29,865 diverted and two invalid-delay records.
This proves source-population accounting under simulated availability,
not per-request support. **Per-target route/route-time support, cold-start
and fallback distributions were not persisted**, so target-level feature
coverage is unmeasured in this run. No expensive population reconstruction
was launched merely to fill that gap. Real BTS publication lag and live
receipt clocks differ from simulated actual-arrival availability.

## Verification, evidence and next decision

After both runs finished, the existing bundle validator independently
verified each complete bundle against its current reviewed configuration
and feature contract, including artifact bytes and audit hashes, **without
deserializing predictors**. All **63 recorded source hashes per arm** still
match current files. All 22 implementation paths in the prior reconciliation
checkpoint remain unchanged.

Independent population verification reproduced the saved `verified` record:
shared-population SHA-256
`d27ef030ced25e881d68569cc6e1dc9fada3ae7b4a401f45ca8a9827b3c92d66`.
The history bundle remains `offline_research`; standalone release admission
still refuses it as expected. No deployment-readiness claim follows from
research-bundle validation.

Raw evidence, preserved locally:
- [Baseline output](../../../../artifacts/paired-phase-a-baseline-2026-12-09-1630/)
- [History output](../../../../artifacts/paired-phase-a-history-2026-12-09-1630/)
- [Pairing verification](../../../../artifacts/paired-phase-a-history-2026-12-09-1630/pairing_verification.json)
- [History audit](../../../../artifacts/paired-phase-a-history-2026-12-09-1630/validation_history.json)
- [Derived comparison](comparison.json) and [all 30 seed/size results](per-seed.csv)

**Recommended next decision:** retain the released baseline and pause further
historical-store production build-out unless the recall/false-alert trade-off
is explicitly worth accepting. Do not enlarge grids or repeat date/time
encoding searches just because the gain is disappointing. First agree the
cost/acceptance criterion for missed delays versus false alerts. Any next
study should target that operating point or materially stronger pre-departure
signals with audited availability, rather than more infrastructure or a
blind parameter expansion. No next experiment is authorized by this report.

No source/configuration change, VM transfer, MLflow publication, service
installation, deployment, commit or push occurred during these runs/reporting.
Earlier study artifacts and released weights remain preserved.
