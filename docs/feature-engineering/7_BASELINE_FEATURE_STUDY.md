# Freeze baseline features before automated retraining

> **Stage 5 update, 8 November 2026:** the current notebook is now
> [feature-only](11_FEATURE_ONLY_NOTEBOOK.md). Its encoding/scaler tournaments,
> univariate model AUC and predictive validation cells were retired in favor of
> configurable chronological training. The dated protocol/results below remain
> historical evidence, not current execution instructions or a new experiment.

Requester: jnmonsanto, 7 November2026. The GitHub variables/secrets are now
**user-reported configured**. This task changes the offline feature study, not
GitHub settings, shared MLflow state or deployed services.

**Later decision, 7 November 2026:** jnmonsanto explicitly chose to freeze
`categorical/categorical/robust` for local training and the Delivery/MLflow/Staging
chain. The default profile is now `categorical_robust`; automatic alternative
encoding selection is disabled. See the
[frozen baseline specification](9_FROZEN_BASELINE_CONFIGURATION.md).
Historical study results and cautions below remain evidence, not a new run.

## What the earlier work establishes

The prior 72-configuration study compared four encoding profiles, six
representations and three models. On its common reservoir sample (2,000 rows per
period), textual/all/logistic and textual/pca_2/logistic tied at validation
macro-F1≈0.3774. Evidence:
`artifacts/feature-experiments-20261025-185457-850607/experiment-evidence.json`
(local ignored artifact), and the existing L03 feature report. Date and clock
encoding changed together; scaling was fixed. This is provisional sample evidence,
not proof of the best individual encoding or a production specification. Other
artifact directories include synthetic smoke and partial pilots; do not pool them
as independent real-flight replications. The already opened Q4 census is historical
test evidence, not an encoding-selection dataset.

At the start of this study, the JSON defaulted to cyclical, the earlier validation leader was textual,
and the uncommitted MLflow trainer compares four profiles. These are different
states. No default has been silently relabeled as a settled feature decision.

## Revised notebook protocol

`notebooks/01_flight_feature_analysis.ipynb` retains raw eligibility rules,
training distributions, categorical proportions and the Spearman matrix. It now
separates the experimental factors for a fixed logistic classifier:

- Date: numeric calendar components, categorical components, cyclic components,
  or cyclic components plus an ordinal day index from2022-01-01. Year is omitted
  because it is constant in2022 training.
- Clock: numeric hour/minute, categorical hour/minute, or sine/cosine of minute of
  day. Arrival, when tested later, uses the same encoding as departure. Clocks
  retain airport-local semantics; no inferred UTC epoch or duration subtraction.
- Numeric scaling: standard mean/std, robust median/IQR, or maximum-absolute.
  Categorical one-hot indicators remain in a separate unscaled sparse branch.
  The chosen scaler applies to every numeric coordinate, including cyclic pairs.

All36 combinations use the same training rows and five expanding whole-date folds
**inside2022**. All learned state is fit separately per fold. Three-class support
is mandatory; unsupported folds fail visibly. Mean validation macro-F1 ranks
complete fits; exact ties use name order. Precision/recall, confusion matrices,
dimensions, timing, convergence failures and descriptive population score standard
deviations remain visible. A standard deviation is not a confidence interval.

Next hold the best date/clock/scaler recipe fixed and evaluate10 conditional
variants: reference, seven single raw-group removals, added scheduled arrival, and
no scaling. The omitted groups are carrier, origin, destination, distance,
scheduled duration, calendar and departure clock. Do not combine drop gains without
fitting that combined recipe. Main search excludes arrival but all comparisons use
a common valid-arrival population, so the arrival ablation does not change rows.

Training-only associations/FDR/effect sizes and univariate chronological AUC are
diagnostics, not automatic significance thresholds for feature inclusion. Prior
PCA/LDA exploration is preserved in source history/experiments and its existing
report, but is outside this targeted encoding/scaling study. No model threshold,
baseline-improvement requirement, tree/forest search or C/class-weight tuning is
introduced here.

## Execute and review

Activate the existing Python3.10 environment with requirements-flight-dev.txt,
then open the notebook in Jupyter/VS Code and run through the selection sections.
Default data route validates the complete24-month manifest but opens only21
pre-Q4 monthly archives. Source data are streamed again to build bounded samples;
the sample cap does not cap raw scan time. Default2,000 per period is exploratory;
set LAIA_NOTEBOOK_SAMPLE_LIMIT before execution for a larger prespecified study.
The cap applies separately to2022 andJan–Sep2023; only2022 participates in search.
LAIA_NOTEBOOK_INPUTS explicitly selects smoke/pilot files; label their evidence.

Artifacts go to a new ignored feature-experiments timestamp directory: complete
JSON study, grid/fold/ablation CSVs, diagnostic tables and plots. The notebook stays
output-free. After examining paired folds, failures, score margins, class support,
complexity and sample/seed sensitivity, enter REVIEWED_CANDIDATE,
REVIEW_RATIONALE and REVIEWER in the notebook. It writes a local reviewed proposal
with raw feature configuration, scaler, logistic settings and evidence hash.

Only then run the gated2023 outer reporting cell: fit on2022, report onJan–Sep2023,
including airline/origin results. This period was previously inspected; reporting
it now does not create a fresh unbiased test. If its results cause revisions,
record them as additional development feedback. Never open Q4 here or claim it is
still pristine. No statistical result can prove a universal best encoding.

## Freeze versus fit

The reviewed proposal is a recipe, not fitted preprocessing. Adopt it through a
reviewed config/trainer integration. Later five-fold training must use that one
fixed recipe, fitting its vocabulary/scaler/model within each fold, then refit for
serving. The current Delivery trainer still compares profiles until this explicit
integration step. The notebook does not choose a production recipe without real
executed evidence or automatically publish models/registry aliases.

The small shared code extension adds numeric_scaling to the existing representation
(default remains standard), plus the deterministic ordinal_day extractor. Both
remain inside the serialized predictor, using the same serving extraction. No
active production feature profile is changed by the study.

References: [scikit-learn time-feature example](https://scikit-learn.org/stable/auto_examples/applications/plot_cyclical_feature_engineering.html),
[preprocessing](https://scikit-learn.org/stable/modules/preprocessing.html).

## Real-data exploratory run — 2026-11-07

The revised 21-cell notebook was executed with `.laia-venv` / Python 3.10.22
using the full BTS manifest and 21 development archives (2022 plus January–
September 2023). The already-opened Q4 2023 period was excluded from the input
paths. The default reservoir limit was 2,000 rows per split; training support was
1,552 on-time, 286 moderate-delay and 162 severe-delay flights. The five-fold
feature ranking used the 2022 sample only. January–September validation was not
used to select the candidate, and the manual review gate remained closed.

The top encoding/scaling candidate was **numeric date components + cyclic
departure clock + MaxAbs scaling**: mean five-fold macro-F1 **0.34856**, fold
standard deviation **0.05510**. The next candidate,
`cyclic_trend/categorical/maxabs`, scored **0.34844** (SD **0.05407**); the
leader's margin was only **0.00012**. All 36 main-grid candidates completed,
but their fold-to-fold variation is much larger than the ranking margin.

That recipe contains nominal carrier, origin and destination; numeric scheduled
duration and distance; numeric month, day-of-month and weekday (year omitted);
and a cyclic minute-of-day encoding for scheduled departure, with period 1,440.
Its scaling variant was MaxAbs. A conditional **with-arrival** ablation ranked
first at mean macro-F1 **0.35996** (SD **0.07679**), versus **0.34856** for the
reference. Its paired fold gains were **−0.00133, −0.00063, +0.00029, +0.05721,
+0.00145**; almost all the average gain came from fold 4. Thus arrival is a
promising follow-up, not a robustly established improvement. The no-scaling
ablation failed to converge by 1,500 iterations; the other nine ablations
completed.

**Decision: do not assert/freeze a best feature recipe from this run yet.** The
leader margin is negligible relative to fold variability, the sample cap is
exploratory, and the apparent arrival gain is concentrated in one fold. Review
fold supports and class metrics, then repeat with a larger prespecified sample
and/or a different seed before freezing. No production config or Delivery
candidate policy was changed. The 2023 report remains skipped until explicit
manual review, and Q4 must not be used for selection.

Run evidence (ignored local artifacts): [complete evidence JSON](../../artifacts/feature-experiments-20261107-184619-536208/feature-study-evidence.json),
[encoding CV table](../../artifacts/feature-experiments-20261107-184619-536208/encoding-scaling-cv.csv),
[paired fold scores](../../artifacts/feature-experiments-20261107-184619-536208/encoding-fold-scores.csv),
[feature ablations](../../artifacts/feature-experiments-20261107-184619-536208/feature-group-ablations.csv),
and [fold plot](../../artifacts/feature-experiments-20261107-184619-536208/encoding-folds.png).
Evidence SHA-256: `b110cf3ef743fe3c14b1664c9fffab14cf46a629b9a54bd0b03ca2917fdd53d5`.

## Larger-sample, five-seed repeat — 2026-11-07

To check whether the exploratory ranking persists beyond the 2,000-row run, the
same notebook protocol was repeated with a **prespecified reservoir cap of 10,000
rows per split** and seeds **42, 43, 44, 45, 46**. The cap applies separately to
the 2022 training sample and the Jan–Sep 2023 reporting sample. The same 36
date × clock × scaler candidates, fixed logistic-regression settings, and five
expanding whole-date folds inside 2022 were used for each seed. Each run also
repeated the 10 conditional ablations. No candidate was frozen, and no
hyperparameters were tuned.

The notebook validated the full 24-month manifest but selected only the **21
pre-Q4 development archives**. The eligible valid-predictor populations were
6,532,003 training-period rows and 5,018,044 Jan–Sep reporting-period rows;
each run sampled at most 10,000 from each period. The 2023 sample was not used
to select the encoding. Q4 archives were excluded; all five evidence files say
`test_evaluated=false` and `validation_used_for_selection=false`.

| Sampling seed | Leading date / clock / scaler | Mean five-fold macro-F1 | Fold SD | Severe-delay recall |
|---:|---|---:|---:|---:|
| 42 | categorical / categorical / robust | 0.32159 | 0.02315 | 1.43% |
| 43 | categorical / cyclic / robust | 0.31765 | 0.01184 | 1.15% |
| 44 | numeric / categorical / MaxAbs | 0.31545 | 0.00767 | 0.60% |
| 45 | categorical / categorical / robust | 0.32719 | 0.01927 | 0.85% |
| 46 | numeric / categorical / standard | 0.31304 | 0.01882 | 1.78% |

Across seeds, `categorical/categorical/robust` had the highest average
macro-F1, **0.31814** (between-seed sample SD **0.00635**, range
**0.31103–0.32719**); it led only **2/5** individual samples. The next two
average scores were `categorical/categorical/maxabs`, **0.31806**, and
`categorical/categorical/standard`, **0.31792**. The top-two margin is only
**0.000079**, far below the leader's seed-to-seed SD. Four different
configurations led across the five seeds. The aggregate leader's mean
severe-delay recall was only **1.16%**, so its macro-F1 lead does not establish
an adequate severe-delay detector.

The conditional `with_arrival` ablation ranked highest within **all five**
seed-specific ablation tables. Its macro-F1 averaged **0.32300**, versus
**0.31898** for each run's matched `reference`, a mean paired gain of
**+0.00401** across seeds (paired seed SD **0.00387**). The paired fold gain was
positive in **20/25** folds, not all folds. Each `with_arrival` result adds
scheduled arrival to that seed's selected encoding/scaler; it is not one
preselected, fixed arrival configuration across seeds. This is encouraging
follow-up evidence, not sufficient to freeze arrival or a recipe. The
no-scaling ablation failed convergence in every seed; the other nine completed.

**Decision: still do not freeze a feature recipe.** The top encoding/scaler
changes across samples, and the aggregate leaders are practically tied relative
to seed variation. Severe-delay recall is very low. Treat
`categorical/categorical/robust` and adding scheduled arrival as hypotheses for
a prespecified follow-up, not a production choice. These five samples share the
same source population and chronological folds; between-seed SDs are descriptive
stability summaries, not confidence intervals or independent external
replications.

Ignored run evidence and summaries:

- Per-seed complete evidence: [`s42`](../../artifacts/feature-experiments-20261107-n10000-s42/feature-study-evidence.json),
  [`s43`](../../artifacts/feature-experiments-20261107-n10000-s43/feature-study-evidence.json),
  [`s44`](../../artifacts/feature-experiments-20261107-n10000-s44/feature-study-evidence.json),
  [`s45`](../../artifacts/feature-experiments-20261107-n10000-s45/feature-study-evidence.json),
  [`s46`](../../artifacts/feature-experiments-20261107-n10000-s46/feature-study-evidence.json).
- [`Five-seed aggregate JSON`](../../artifacts/feature-experiments-20261107-n10000-seeds42-46/multiseed-analysis.json),
  [`encoding ranking CSV`](../../artifacts/feature-experiments-20261107-n10000-seeds42-46/encoding-multiseed-ranking.csv),
  and [`ablation ranking CSV`](../../artifacts/feature-experiments-20261107-n10000-seeds42-46/ablation-multiseed-ranking.csv).

Per-seed evidence confirms 36 encoding/scaler candidates and 10 ablations were
attempted each time. Complete output files are under the ignored
`artifacts/feature-experiments-20261107-n10000-s{42..46}/` directories. This is
development evidence only; it does not change the active feature profile or
Delivery trainer.

For the full candidate-by-candidate per-seed macro-F1 table, all ablation
summaries, fold details, metric interpretation, data population and limitations,
see the [comprehensive five-seed report](8_FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md).
