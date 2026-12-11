# Flight-delay study and MLOps lifecycle

Documentation audit for @jnmonsanto, 11 December 2026.

## Evidence boundary: two branches, not one deployed system

This checkout is `final-steps`, based on develop commit `264dc08`. Its
executable local search is the compact/temporal engine; its reviewed release
is the four-model mixed-feature bundle in
[`configs/finalists/`](../../configs/finalists/). The later historical-feature
and operational-cascade work is on **`feat/probabilistic-delay-features` at
`70b767570fb463a7fd5ea9194c7ae02c26459b39`**, not integrated into this branch.
Transferred interaction records describe both; they are not proof that the
later code is available or deployed here.

**Subsequent authorized DVC synchronization, 11 December:** this branch now has
local pointers for the existing operational and historical research bundles,
both verified in the VM1 store. Its development pointer now binds the original
experiment manifest; all 21 ZIP bytes are unchanged and Q4 was preserved.
See the [current version table](../dvc/0_SETUP_AND_USAGE.md#current-synchronized-versions--11-december-2026).
These pointer changes remain uncommitted and do not import the later code,
change the mixed-feature release or make past experiments DVC-backed.

This guide covers the complete recorded development path, identifying that
later work explicitly. Links to the later branch are pinned to that commit.
Local ignored experiment outputs may survive branch changes; their presence
does not adopt them into the current release. Neither old deployment records
nor current YAML prove which model is serving now.

## 1. Research question, target and legal information

We study whether information available **before scheduled departure** predicts
arrival-delay severity for eligible completed BTS flights:

| Class | Actual arrival delay |
| --- | --- |
| `on_time` | Less than 15 minutes |
| `moderate_delay` | At least 15 and less than 60 minutes |
| `severe_delay` | At least 60 minutes |

Cancelled/diverted flights and unusable labels are excluded, with counts.
This is not a cancellation model. The schedule-only contract has eight sources:
flight date, carrier, origin, destination, scheduled departure, scheduled
arrival, scheduled duration and distance. Actual target-flight departure or
arrival, outcome delays and retrospective delay causes must not enter predictors.
See the [feature contract](../feature-engineering/2_FEATURE_CONTRACT.md).

Feature engineering asks which representations retain useful information;
model development asks which complete representation, training policy,
parameters and decision rule generalize to later dates. Association is not
causation or a universal feature-importance measure. Macro-F1 treats the three
classes equally, unlike accuracy dominated by on-time flights. Report severe
precision/recall, false alerts, support, confusion matrices, probability/ranking
metrics where available, and airline/origin performance alongside macro-F1.
High recall with mostly false alerts is not automatically an acceptable service.

Scheduled HHMM is parsed into clock components, never treated as decimal hours.
Origin departure and destination arrival use different local clocks; scheduled
duration is the published field, not their subtraction. Constant training-year
information cannot establish a predictive effect of a future year.

## 2. Why search, training and validation moved off the VMs

The project evolved from VM-side configurable training to **local-only feature
search + final training + development validation**, followed by a frozen handoff.
VM1's recorded allocation is 6 vCPU/8 GiB/50 GB and it shares DVC, MLflow,
the training-labelled runner and staging responsibilities. Broad searches,
dense projections and larger history replays compete with those services.
The temporal local preset alone declares a 12 GiB admission budget and optional
GPU execution. These are capacity/design reasons for the separation, not a
claim that every rejected workload was benchmarked on the VM.

The development/staging **VM1 owns Q4 release testing**, not local model
selection. In this branch Q4 inference actually runs in **Delivery on the
`flight-training` runner** on VM1. The separately named **Staging workflow**
uses `flight-staging` on the same VM to smoke/promote the packaged candidate;
it does not itself fit models or run a second Q4 search. VM2 serves production;
VM3 hosts monitoring. See the [CI/CD topology and gates](../cicd/2_CICD_SUMMARY.md).

The runner's historical name does not authorize or imply VM training.
Synthetic CI fixture fits test software contracts, not production candidate
training. Local resources also remain bounded: shared-machine availability,
configuration admission, CPU/GPU retries, checkpoint identity and explicit
experiment authorization still apply.

## 3. From the first notebook to the selected candidates

### Initial feature notebook and logistic baseline

The [L03 adaptation](../feature-engineering/4_L03_FEATURE_EXPERIMENTS.md)
compared four encodings, six representations and three classifiers
(72 configurations), with training-only screening/projections and full-feature
controls. Its [pilot](../feature-engineering/5_L03_PILOT_RESULTS_2026-10-25.md)
was limited evidence, not a production recipe. A subsequent
[full Q4 evaluation](../feature-engineering/6_L03_HOLDOUT_TEST_RESULTS_2026-11-07.md)
of textual/all/logistic scored macro-F1 0.3489 and severe recall 4.88% over
1,725,357 eligible flights. This historical use means Q4 is **not pristine**.

The [five-seed feature study](../feature-engineering/8_FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md)
then separated calendar, clock and scaler choices: 36 combinations, five
chronological 2022 folds, five independently sampled 10k reservoirs, plus
conditional source-group ablations. The aggregate categorical/categorical/robust
leader scored 0.318135, only 0.000079 above second place against seed SD
0.006351, and severe recall was 1.16%. José's subsequent
[baseline freeze](../feature-engineering/9_FROZEN_BASELINE_CONFIGURATION.md)
was an explicit operational choice, not statistically decisive superiority.
Scheduled-arrival ablation gains were hypotheses, not permission to combine
independently observed feature-removal gains without a joint experiment.

### Ranked top-k: useful diagnostic, incomplete subset search

The configurable engine introduced fold-local ranking of eight **raw-source
groups**. Numeric association used eta-squared H; categorical association used
bias-corrected Cramer's V. Comparable within-family rank points were aggregated
over chronological blocks; association mean and
`max(0, mean - lambda * sample_SD)` stability contributed equally.
Training recomputed the ranking on training rows inside every relevant fold
and searched top-1 through top-8 jointly with parameters.

This protects held-out labels but tests only ranked **prefixes**. Eight prefixes
are not the 255 possible nonempty subsets of eight sources. Individually weak
features can interact, and correlated features can rank redundantly. The
[6 December discussion](../memory/interactions/2026-12-06.md) records why ranking
was no longer allowed to eliminate candidates from the broader search.
Legacy selector code remains for compatibility; the current notebook does not
export its old policy/shortlist, and compact search does not use it.

### Exhaustive ambition, then bounded staged search

Moving from source groups to alternative derived representations produced
**591,871 compatible nonempty subsets** of 28 candidate features. Crossing
subsets with projections, models, seeds and tuning made exhaustive fitting
impractical: the [joint design](../model-development/DERIVED_FEATURE_ABLATIONS.md)
has an 887,806,515-fit upper bound and deliberately rejects it under its safety
caps. Removing repeated nested grids, caching, checkpointing and parallelism
reduce redundant work, not the underlying combinatorial coverage. No exhaustive
full-flight result exists.

The [staged search](../model-development/STAGED_SEARCH.md) instead screened
500 subset/projection pairs per family, promoted survivors, tuned bounded
parameter batches, tried local changes and confirmed on more folds/seeds.
The [completed run](../model-development/experiments/2026-12-06-staged/REPORT.md)
made 4,200 fits. Its [diagnosis](../model-development/experiments/2026-12-06-staged/ANALYSIS.md)
found severe recall only about 3.6-4.1%, large training/validation gaps and
concentration on two-axis LDA. Initial screening had only 69 severe training
examples; final training had 733. Those findings motivated more training
support, information retention and imbalance comparisons. They do not prove
that LDA alone caused the failure or that all projections are intrinsically bad.

### Compact: retain information; study encoding and imbalance

The [compact protocol](../model-development/COMPACT_SEARCH.md) keeps every
schedule source and compares **48 complete grouped encodings**:
three calendar styles times four departure-clock times four arrival-clock
styles. It excludes year and predictive PCA/LDA. Natural, class-weighted and
unique class-balanced policies affect training only. Holdouts stay natural.
The top two encoding/policy pairs per family receive eight regularization
settings; screened baselines remain eligible to avoid forcing a worse grid fit.

The [completed 975-fit study](../model-development/experiments/2026-12-06-compact/REPORT.md)
gave five-seed macro-F1 0.370414 RF / 0.379397 XGBoost / 0.374122 LightGBM.
Severe recall rose to about 39-49%, but precision remained around 12%, with
lower accuracy. Larger samples, policies and representations changed together:
this is not isolated causal evidence for removing LDA or balancing alone.

### Temporal coverage, sample growth and categorical follow-up

The [temporal extension](../model-development/TEMPORAL_LARGE_SEARCH.md) uses
four expanding 2022 windows, three encoding-diverse finalists per family and
five-seed 50k/100k/200k learning curves. **200k was designated for export before
validation**, not chosen retrospectively from a nonmonotonic curve.
After the original three-family run, CatBoost, ExtraTrees and internally
Balanced RF were compared with the LightGBM incumbent.

The [four-model run](../model-development/experiments/2026-12-07-four-models/REPORT.md)
completed 2,352 fits and 60 validation evaluations in 1h22m20.68s.
The [fixed-categorical follow-up](../model-development/experiments/2026-12-08-categorical/REPORT.md)
expanded grids to 128 settings per family without encoding screening;
it did not improve the leading mixed LightGBM mean. A native CatBoost GPU
OOM interrupted its first attempt; isolated child fits, bounded CPU fallback
and a fresh run preserved the failed attempt instead of hiding it.

**Current schedule-only winner depends on the comparison basis:**

| Basis | Leader | Macro-F1 | Meaning |
| --- | --- | ---: | --- |
| Mixed 200k, five-seed mean | LightGBM | 0.386315 | Procedure comparison on fixed validation rows |
| Mixed selected single artifact | ExtraTrees, seed 45 | 0.386895 | Highest selected-seed score, not a five-seed mean |
| Reviewed release in this checkout | Four mixed finalists | Q4 selected ExtraTrees45 | LightGBM42, CatBoost44, ExtraTrees45, BalancedRF46 |

The [release manifest](../../configs/finalists/manifest.json) carries those
four exact frozen artifacts. Updating a preset or writing a result report
does not change serving bytes. The completed Q4 release below establishes
its selected winner, but current production still needs VM evidence.

### Verified mixed-release Q4 and Staging, not a production rollout

A fresh read-only GitHub check on **11 December 2026** recovered the actual
8 December [successful Delivery run 48111304768](https://github.com/LAIA-Project/LAIA/actions/runs/48111304768)
and its JSON reports, superseding older pending-run notes. Source was develop
`264dc08`, after [successful CI 48102274074](https://github.com/LAIA-Project/LAIA/actions/runs/48102274074).
All four frozen selected seeds were evaluated on the same **1,725,357 eligible
October-December 2023 flights**:

| Frozen family | Q4 macro-F1 | Accuracy | Severe precision | Severe recall |
| --- | ---: | ---: | ---: | ---: |
| **ExtraTrees, seed 45** | **0.351930** | **57.486%** | 6.744% | 33.645% |
| LightGBM, seed 42 | 0.348256 | 55.999% | **7.158%** | 30.070% |
| CatBoost, seed 44 | 0.340721 | 54.315% | 6.405% | 33.255% |
| Balanced RF, seed 46 | 0.328222 | 50.309% | 6.230% | **43.650%** |

`report.json` names **ExtraTrees** as the Q4 winner. This is the latest
verified mixed-release selection, distinct from the LightGBM five-seed local
mean and the later branch's tuned cascade. The low Q4 severe precision means
roughly 93% of ExtraTrees severe alerts are false severe alerts. Q4's
family-selection role means its winning score is not independent final-test
evidence or a scientifically justified quality threshold.

Candidate artifact `16192527180` binds the winner SHA-256
`a3eba2c29b6a741227b310350e2fa45879ef3cdeebcc816db5d03bd88c9fab07`,
MLflow `flight-delay-model` **version 13**, run
`6f12f60f8cc64fc29ce3d68ffa1a14ea`, and image digest
`sha256:5788c08b5fd2802b68dc687b66974e28ec226908425c95a2261211d602ab2424`.
The four `*-q4.json` and winning `report.json` were read from training-report
artifact `16190499919`; no predictor was deserialized.

[Staging 48114740458](https://github.com/LAIA-Project/LAIA/actions/runs/48114740458)
succeeded afterward. The latest observed
[Deployment 48107944920](https://github.com/LAIA-Project/LAIA/actions/runs/48107944920)
failed earlier at **Find staged release with identical content**, before those
successful Delivery/Staging runs. No newer production success appeared in the
latest-run query. Thus the evidence establishes Q4 completion, registered/
packaged identity and accepted staging, **not the current VM2 model**.

At the same read-only observation, the default branch was `main`, CI and Staging
were active, and **Delivery and Deployment were `disabled_manually`**.
Historical `*_continuous_*` workflow registry records also reported `active`;
that state alone is not evidence that their absent/current definitions execute.
The YAML release design documented here is not an enabled end-to-end live
automation claim. No workflow was enabled or dispatched by this audit.

### Later branch: history probabilities and operational cascade

**Final disposition:** the research was preserved on
`feat/probabilistic-delay-features` but not promoted to staging or production.
There was insufficient remaining time to commission the changed CI/CD,
history/DVC lineage, monitoring and stateful runtime and complete the new
model's frozen Q4 replay. The existing production model was retained.
Candidate storage/October-seed provisioning are not staging deployment.
See the [README research comparison and release decision](../../README.md#unreleased-probabilistic-feature-research-and-release-decision)
for the superseded report, matched results, production-record baseline,
latency costs and scientifically qualified future potential.

The following work exists on the **separate feature branch**, not as executable
code in `final-steps`; see its pinned [evolution record][evolution].

1. A [paired history study][paired-history] added ten point-in-time route
   features. Mean macro-F1 moved 0.380738 to 0.382592, with more severe
   recall but more false severe alerts. A simplified duration-aware kernel
   used smoothed historical three-class probabilities and a matched
   schedule-only cold-start router: 0.383985 to 0.386398. This router is not
   the later two-stage classifier. These modest gains motivated examining
   availability, history coverage and operational parity, not claiming a
   commissioned live feature store.
2. The [matched full hierarchical comparison][hierarchical] used flat LightGBM
   versus a LightGBM any-delay model and CatBoost severe-given-delay model,
   with calibration and decision partitions. Flat mean macro-F1 **0.406953**
   exceeded cascade **0.404415**; severe recall was **7.95% versus 8.77%**.
   The cascade was continued as an operational candidate for its separate
   delay/severity decisions and requested callback integration, not because
   it won this matched macro-F1 comparison.
3. A separately recovered operational replay initially produced **zero severe
   predictions**. Its [policy diagnostic][policy] searched decision multipliers
   without refitting. The installed `[1, 3.5, 6.481417095341909]` rule scored
   **0.426893 macro-F1, 26.89% severe recall, 16.94% severe precision and
   995 false severe alerts** on the reused 10k 2023 population. This is
   **in-sample policy-selection evidence**, not a new independent validation
   win. The [recovery report][recovery] discloses missing original startup
   source hash and exclusion counters.

The cascade composes `P(on_time)=1-P(delay)`,
`P(moderate)=P(delay)*(1-P(severe|delay))` and
`P(severe)=P(delay)*P(severe|delay)`, then calibrates probabilities and applies
the decision rule. Earlier-flight outcomes are only legal when available at the
prediction cutoff. Replay receipt times and final schedules are simulated;
no verified live weather, aircraft-chain or complete airport-queue feed exists.
The [operational work plan][operational-plan] records seed/monitoring/release
integration and the unresolved populated-history latency blocker
(72.636 seconds for a seeded single-flight local smoke, above 30 seconds).
No completed cascade Q4 test or production rollout is established here.

## 4. Chronology: what is fitted on which period, and why

| Protocol/stage | Fit population | Later scoring population and purpose |
| --- | --- | --- |
| Historical logistic/top-k/nested research | Earlier whole dates inside 2022 outer/inner folds; old opt-in pooled-development protocols differ | Later whole dates in each fold; do not confuse old pooled mode with current compact |
| Compact search | Apr 1-Jul 15 and Jul 1-Oct 15, 2022; up to 10k training rows/window | Jul 16-31 and Oct 16-31 respectively; up to 5k natural rows/window |
| Temporal-large/categorical search | Jan 1-Apr 15 / Jul 15 / Oct 15 / Dec 15, 2022; up to 10k/window | Apr 16-30 / Jul 16-31 / Oct 16-31 / Dec 16-31 respectively; up to 5k/window |
| Compact final fit | Fixed all-2022 sample, up to 50k (49,998 balanced), five classifier seeds | Same natural 10k Jan-Sep 2023 sample; seed-artifact selection |
| Temporal final fits | Nested all-2022 samples at 50k/100k/200k, five seeds each; no new grid | Same natural 10k Jan-Sep 2023 sample; export size stays 200k, select seed per family there |
| Later hierarchical/operational work | 200k Jan-Sep 2022 training; 10k Oct 2022 calibration; 10k Nov-Dec 2022 decision selection, with label-availability buffers | 10k Jan-Sep 2023; later reused for policy tuning, so not independent |
| VM1 frozen Q4 evaluation | **No fitting**, no new encoding/parameter/seed/threshold search | All eligible Oct-Dec 2023, common population across reviewed finalists; selects a family in this branch |

All intervals above show inclusive calendar dates; JSON uses exclusive upper
bounds. Fold preprocessing/vocabularies/scalers/weights/projections learn only
from their training side. A chronological design approximates predicting future
flights and exposes seasonal changes; random shuffling would obscure that task.
The larger final fit may reuse earlier **2022 search-holdout dates**, but never
2023 validation as fit rows in compact/temporal. Final learning-curve fits start
fresh, not warm-started; samples are fixed across classifier seeds.

Calibration and decision-policy fitting require their own later partitions,
which is why the later cascade does not train its classifiers on all of 2022.
Its conservative 48-hour partition buffer guards delayed label availability.
Repeated 2023 inspection and policy/seed selection are selection evidence.
Q4 was already examined historically and selects a family in frozen Delivery;
neither period is an untouched independent final test. Do not refit or optimize
on Q4 after seeing its outcome.

## 5. Run local search + final training + validation

From the repository root, create a Python 3.10 virtual environment and install
the existing manifests; these are instructions, not experiments executed by
this documentation audit:

```bash
python3.10 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-flight-dev.txt
python -m pip install -r requirements-experiments.txt
# Only for the DVC input route:
python -m pip install -r requirements-dvc.txt
```

First validate/count the desired protocol without opening archives or pulling:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json --dry-run
```

Then choose **one** input route and a fresh output directory:

```bash
# Original local ZIPs: no DVC invocation or DVC training lineage.
# Confirm these patterns resolve to exactly the 21 manifest-verified months.
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json \
  --data data/raw/bts/*_2022_*.zip data/raw/bts/*_2023_[1-9].zip \
  --output artifacts/my-temporal-local-study

# Alternatively: already restored, unchanged reviewed DVC development snapshot.
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json \
  --output artifacts/my-temporal-dvc-study
```

Neither command downloads data implicitly. DVC restoration is the separate
`dvc pull data/raw/bts.dvc` operation, or the explicit `--dvc-pull` option.
Do not use a generic ZIP wildcard or plain `dvc pull`: Q4 must stay out of local
training. Replace filenames/patterns with your actual verified manifest paths.
Changing to `compact.json` runs the smaller two-window/three-family protocol;
`temporal-categorical.json` is the fixed-encoding follow-up, not feature search.

**The CLI invocation performs all three steps:** 2022 recipe search, fresh
final fits and 2023 validation, then verifies frozen exports. It does not
trigger MLflow, GitHub or deployment. Local `--track` is rejected for these
protocols. Resume repeats the original command with `--resume`, exactly the
same output/source/runtime/configuration/input bytes and input mode.
Preserve the complete run, including SQLite companions; changes require a
new run, not edits to checkpoint identity.

Outputs include `selection.json`, `training.json`, `validation.json`,
`manifest.json`, checksum-addressed `blobs/`, `checkpoint.sqlite3`,
`execution.json` and `cache.json`. Temporal runs add `learning_curve.json`
and smaller-size diagnostic models. Only the verified selected-only
`vm-candidates/<id>/` bundle belongs in a reviewed release handoff; retaining
full local audits is mandatory. See the [handoff guide](../model-development/VALIDATION_SEED_HANDOFF.md).

For the [notebook](../../notebooks/01_flight_feature_analysis.ipynb), set
`LAIA_NOTEBOOK_EXPERIMENT`, a fresh `LAIA_NOTEBOOK_OUTPUT_DIR` and optionally
`LAIA_NOTEBOOK_INPUTS` (JSON array of all development paths for local training).
Exploratory cells use 2022 only; the final cells invoke the **same exporter**
and train/validate. PCA/LDA diagnostic fitting is training-only and does not
enter compact predictors. This supersedes old claims that the whole notebook
does no fitting or that it still exports top-k policy files.

**Later operational route:** it is not runnable on this branch. Its pinned
[`run_operational_local` entry point][operational-cli] requires a previously
verified replay index, target identities, recovery evidence and independent
evidence hash, feature contract and airport-timezone mapping. In a separate
reviewed checkout of that implementation, the invocation shape is:

```bash
python -m scripts.training.run_operational_local \
  --index /path/to/verified/context.sqlite \
  --evidence /path/to/verified/input_evidence.json \
  --evidence-sha256 <independently-verified-sha256> \
  --targets /path/to/verified/targets.json \
  --features /path/to/reviewed/feature_config.json \
  --airport-timezones /path/to/verified/airport-timezones.csv \
  --output artifacts/my-new-operational-run \
  --coverage-days 2023-03-15 \
  --threads 1 --max-source-rows-per-day <reviewed-limit> \
  --max-history-rows <reviewed-limit> --memory-gib <reviewed-budget> \
  --timeout-seconds 14400
```

Angle-bracket values are required reviewed inputs, **not shell-ready values**.
Do not invent hashes, point at incompatible old evidence or treat a surviving
ignored artifact as a verified replay input. This orchestrates replay feature
generation, a fixed cascade fit and validation; it does not rerun compact
encoding search, perform the later policy sweep or dispatch Q4. The pinned
[work plan][operational-plan] and [recovery evidence][recovery] explain its
preparation and provenance limits. This audit does not switch branches or
authorize another run.

## 6. DVC, MLflow, release and monitoring are different links

**Why CI moved onto the VMs:** separate from moving expensive model search
back to the developer machine, VM1 self-hosted CI avoids GitHub-hosted
compute allowance consumption and potential paid overage for this private
repository. This is Actions runner usage, not billed authentication tokens.
As clarified by @jnmonsanto on 11 December, the move also supports security
through control of execution, internal service access and credential placement.
GitHub still orchestrates workflows and stores selected logs/artifacts/images;
storage and VM costs remain. Persistent private runners execute PR code, so
trusted contributions and hardening are essential, not guaranteed by
self-hosting. See the [decision, cost boundary and security trade-off](../cicd/9_CI_ON_SELF_HOSTED_RUNNER_DECISION.md).

- **Git** versions source/configuration, small DVC pointers and the reviewed
  frozen release/audits. **DVC** versions raw development and separate Q4
  bytes and the two separately tracked model bundles in the VM1 SSH store.
  The completed original-ZIP studies and later
  operational local replay are **not end-to-end DVC search/train/validation
  pipelines**. The schedule-only CLI nevertheless already has a verified DVC
  input adapter/default. There is **no `dvc.yaml`/`dvc.lock` training DAG,
  `dvc repro` training, automatic candidate upload or monitoring-triggered CT**.
  Candidate-only publication on the later branch does not retrospectively
  establish raw-data-to-training lineage. See [DVC details](../dvc/0_SETUP_AND_USAGE.md).
- **CI** checks code, schemas, tests, synthetic runtime/monitoring integration
  and PR frozen-bundle contracts. **Delivery**, after successful develop-push
  CI, verifies the exact source/bundle, restores DVC Q4 on VM1, performs frozen
  inference, logs finalists in **MLflow**, registers the winner and publishes
  an immutable **GHCR** image. **Staging** verifies/smokes that image on VM1;
  **Deployment** on a main push requires matching staged Git-tree evidence
  and deploys the same digest on VM2. Historical VM-fit workflows are not this
  branch's current release path.
- **MLflow** tracks runs, metrics, artifact identities, model versions and
  staging/production aliases. Serving loads packaged verified model bytes,
  not a newly looked-up alias on every request. It is not the DVC remote,
  container registry or live monitoring database.
- **Monitoring** records predictions and delayed labels, then computes matched
  quality/coverage/drift and subgroup reports. Producers ship to VM3;
  **Prometheus** scrapes metrics/evaluates rules, **Grafana** queries Prometheus
  dashboards, **Alertmanager** routes alerts, and blackbox/node exporters check
  endpoint/host health. These do not train models or automatically promote one.
  Reviewed labelled-round exports are a possible future DVC data input, not an
  established automatic feedback-to-training loop. See
  [monitoring architecture](../monitoring/0_ARCHITECTURE.md).

## 7. Software tests versus measured experiments

These are implemented test contracts, **not tests freshly executed by this
documentation-only audit**:

| Concern | Existing tests and what they protect |
| --- | --- |
| Legal features/notebook | [feature tests](../../tests/features/): availability, clocks/cycles, descriptive outputs and separation from predictive selection |
| Historical top-k | [selector tests](../../tests/features/test_feature_selection.py), [fold-local training tests](../../tests/training/test_feature_selection_training.py): effect/rank arithmetic, fold isolation, artifact admission and parameter interaction |
| Chronological search | [compact tests](../../tests/training/test_compact_search.py): 48 recipes, budgets, training-only weights, unique balance, natural holdouts, freeze-before-validation and interruption/resume |
| Temporal learning curves | [temporal tests](../../tests/training/test_temporal_large.py): four windows, distinct encoding promotion, nested sizes, export-size admission and fixed-grid follow-up |
| Provenance/export | [DVC tests](../../tests/training/test_dvc_inputs.py), [seed handoff](../../tests/training/test_validation_seed_handoff.py), [resume tests](../../tests/training/test_training_resume.py): fail-closed data identity, no implicit pull, chosen-seed hashes and reuse |
| Runtime/release | [deployment tests](../../tests/deployment/), [tracking tests](../../tests/tracking/), [serving tests](../../tests/serving/): build boundaries, exact artifacts, MLflow promotion, API order/validation and rollout/rollback |
| Delayed labels/monitoring | [monitoring tests](../../tests/monitoring/): identity matching, persistence, modes, transport retries, report/coverage and scrape configuration |

The later branch adds separate availability/history, kernel/cold-start,
hierarchical calibration/policy, replay, candidate verification, seeded API
and Q4-admission tests; its [work plan][operational-plan] retains their dated
outcomes and open failures. Earlier test counts are not a current green-suite
claim for either branch. Synthetic passing tests do not establish predictive
quality, real callback availability, live GPU compatibility or VM performance.

## 8. What still requires VM/GitHub verification

The initial documentation audit did not access a VM. The subsequent authorized
DVC synchronization verified VM1 store access/object hashes only; no running
service or runner account was inspected. Before claiming a complete running
pipeline, perform an authorized read-only check of:

1. **VM1:** runner labels/workspaces/capacity; DVC client/store permissions and
   exact Q4 pointer availability; MLflow health, backing/artifact storage and
   registered run/version; latest Delivery/Q4 result and staged model/image/tree.
2. **VM2:** running image digest/model checksum/OpenAPI, proxy/readiness,
   persistent prediction/label storage and shipper queue/status. A healthy
   empty-history smoke does not settle seeded operational latency.
3. **VM3:** actual compose revision/services, Prometheus targets/rules, Grafana
   datasource/dashboard provisioning, Alertmanager receiver/route, label matching,
   production callback coverage and cron/export installation.
4. **GitHub:** reconcile the observed disabled Delivery/Deployment and historical
   workflow records with the intended release route; verify current variables/
   secrets presence without values, required reviews/checks, exact-tree
   admission and artifact retention before any separately authorized resumption.

This is the distinction between **implemented**, **configured**, **historically
verified** and **currently running**. The latter cannot be established from
interaction logs, copied documentation or YAML alone.

[evolution]: https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/PROJECT_EVOLUTION_SINCE_PR_52.md
[paired-history]: https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/experiments/2026-12-09-paired-history/REPORT.md
[hierarchical]: https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/experiments/2026-12-10-hierarchical-full.md
[recovery]: https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/experiments/2026-12-11-operational-recovery.md
[policy]: https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/experiments/2026-12-11-operational-decision-diagnostic.md
[operational-plan]: https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/OPERATIONAL_CASCADE_WORKPLAN.md
[operational-cli]: https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/scripts/training/run_operational_local.py
