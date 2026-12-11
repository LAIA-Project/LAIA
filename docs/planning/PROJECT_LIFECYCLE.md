# Flight-delay project: development, training and release lifecycle

> For the CI and VM topology, registry and monitoring roles, feature-store milestones and experiment figures, see the [system and experiment map](../model-development/SYSTEM_AND_EXPERIMENT_MAP.md).

This guide joins the project's historical experiments to the **local
operational-cascade release implementation observed on 11 December 2026**.
It distinguishes measurements from plans and from a running service. Source
and dated reports linked below are the detailed evidence; local `artifacts/`
directories are ignored and may not exist in another checkout.

## 1. What the system predicts and when

The assignment concerns eligible, completed BTS reporting-carrier flights.
The label is based on actual arrival delay: `on_time` for less than 15
minutes, `moderate_delay` for 15 to less than 60, and `severe_delay` for
60 or more. Cancelled, diverted and invalid-target records are excluded;
this is not a cancellation predictor. `ARR_DELAY`, actual departure/arrival,
cancellation, diversion and retrospective delay causes are labels,
eligibility or audit data, **not target-flight predictors**.

The original schedule-only feature contract uses flight date, operating
carrier, origin, destination, scheduled departure and arrival, scheduled
duration and distance. Scheduled clocks are local to their respective
airports; `HHMM` is parsed as a clock, not a decimal quantity, and one must
not subtract clocks from different timezones to infer duration. The shared
[feature contract](../feature-engineering/2_FEATURE_CONTRACT.md) and
[`flight_features.json`](../../configs/flight_features.json) define the
actual input and label rules.

Historical context is only permissible if the earlier event was available
at the target's prediction. Retrospective BTS arrival/receipt times in
these studies are **simulated availability**, not proof of a historical
live feed. The local operational service separates server receipt time
from the flight-event timeline, excludes the target itself, same/future
flight dates and outcomes not yet received, and checks prior arrival
against the target's scheduled departure. A scheduled-departure cutoff is
not evidence that a request actually arrived two hours beforehand. Aircraft
assignment, historical weather forecasts and complete live airport queues
were not established as available.

## 2. Where each activity happens

| Activity | Where and how | What it does not establish |
| --- | --- | --- |
| Acquire and audit data | Developer obtains official BTS monthly archives, verifies manifest, checks eligibility, aliases and source hashes; raw bytes are outside Git. | Downloading an outcome column does not make it a legal predictor. |
| Descriptive feature engineering | Developer runs the [feature-only notebook](../../notebooks/01_flight_feature_analysis.ipynb) and shared feature code on training-period inputs. It reports distributions, associations, missingness and subgroups. | Its bounded PCA/LDA plots are exploratory. Classifier fitting and predictive selection belong to the CLI. |
| Feature/encoding and model search | Developer machine runs configuration-driven [experiment CLI](../../scripts/training/run_experiments.py), chronological training windows, fold-fitted transformations and bounded model/policy grids. | An exploratory ranking is not a global optimum or a deployed configuration. |
| Final fit and development validation | Developer machine freezes a recipe, fits its documented training sample/seeds and evaluates the natural January–September 2023 validation sample. Operational replay separately builds time-safe examples, fits/calibrates the cascade and checks coverage. | The repeatedly inspected 2023 set is model/policy-selection evidence, not an independent final test. |
| Software CI | VM1 `flight-training` GitHub runner executes the local [CI workflow](../../.github/workflows/1_ci.yml) for eligible PRs/pushes. | Synthetic fixtures and CI tests do not train the production flight candidate or prove live accuracy. |
| Frozen Q4 evaluation | After separate authorization and bootstrap, the local [Q4 workflow](../../.github/workflows/5_operational_q4.yml) is designed to run on VM1 `flight-training`, pulling DVC candidate and Q4 archives. | It does not refit the candidate. Q4 was examined historically and is not a pristine independent test. |
| Delivery and Staging | The locally integrated workflows use VM1 `flight-training` and `flight-staging`: verify evidence, register the evaluated artifact, build the image, smoke and stage. | These new jobs have not run remotely; a local YAML definition is not deployment evidence. |
| Production and monitoring | The local Deployment job targets VM2 `flight-production`; the API keeps local state and a shipper is intended to send events to VM3 monitoring. | VM2 rollout, current callback feed and end-to-end VM3 delivery for the cascade are unverified. |

The training runner label reflects its host role; the **Q4 and Delivery
release jobs do inference and packaging, not feature search or model
training**. Notebook work, experiments and candidate fits were performed
locally in the recorded studies. A release must not silently rerun a
training or threshold search on Q4.

## 3. Development history and decisions

1. **Iris scaffold to flight baseline.** The original Flask/Iris example
   was not a flight-delay model. The team defined the BTS source, eligibility,
   strict pre-departure contract and disjoint chronological periods. All 24
   official 2022–2023 monthly archives were acquired and checked; the
   [acquisition evidence](../feature-engineering/1_ACQUISITION_AND_PILOT_EVIDENCE.md)
   records the original local manifest. A January 2022/January 2023 pilot
   trained a multinomial logistic baseline on 2,000 flights per period:
   macro-F1 **0.309377**, severe recall **1.22%**. It verified a pipeline,
   not an adequate delay detector.
2. **First feature experiments.** The October L03-style study compared four
   encodings, six representations and logistic regression, a shallow tree
   and a random forest: **72 configurations**. H/association and
   inner-time AUC screening, PCA/LDA and full-feature controls were fitted
   on training data. The January-only pilot's provisional numeric/PCA/tree
   leader scored **0.3536** macro-F1, but the sample was small; the larger
   study's validation leader was textual/all/logistic. See the
   [method](../feature-engineering/4_L03_FEATURE_EXPERIMENTS.md) and
   [pilot](../feature-engineering/5_L03_PILOT_RESULTS_2026-10-25.md).
3. **First full Q4 evaluation and its consequence.** The frozen
   textual/all/logistic candidate was evaluated on **1,725,357** eligible
   Q4 flights: macro-F1 **0.3489**, severe recall **4.88%**. It missed
   most delayed flights despite 79% accuracy. This is a historical
   evaluation of that candidate, not the current cascade. It also means
   Q4 has already been inspected and cannot later be called untouched.
   [Holdout evidence](../feature-engineering/6_L03_HOLDOUT_TEST_RESULTS_2026-11-07.md).
4. **Separate encoding and scaling decisions.** A November study tested
   36 date/clock/scaler combinations on five chronological 2022 folds,
   with conditional feature-group ablations. The 10,000-row, five-sampling-
   seed repeat had `categorical/categorical/robust` average macro-F1
   **0.318135**, only **0.000079** above the next recipe and about
   **1.16%** severe recall. José chose it as the historical frozen
   baseline despite that uncertainty; it is not the final cascade.
   See the [five-seed report](../feature-engineering/8_FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md)
   and [freeze decision](../feature-engineering/9_FROZEN_BASELINE_CONFIGURATION.md).
5. **Configurable and bounded search.** The project moved predictive
   selection from the notebook into the shared chronological training
   engine. A ranked top-k approach could miss interacting features; an
   exhaustive derived-feature search was too large. A bounded staged
   subset/PCA/LDA search performed **4,200 fits**. Its selected members
   had only about **3.6–4.1%** severe recall and the promoted parents
   concentrated on two-axis LDA. These observations motivated, but do
   not individually prove, a change in representation and training policy.
   See the [staged report](../model-development/experiments/2026-12-06-staged/REPORT.md)
   and [diagnosis](../model-development/experiments/2026-12-06-staged/ANALYSIS.md).
6. **Compact and temporal studies.** Compact search retained the eight
   schedule sources, comparing 48 grouped calendar/departure/arrival
   encodings, three training-only imbalance policies, two 2022 windows and
   eight-setting finalist grids. Its **975 fits** improved five-seed severe
   recall to roughly 39–49%, while severe precision stayed around 12%.
   A wider four-window LightGBM/CatBoost/ExtraTrees/Balanced-RF comparison
   examined fixed recipes at 50k/100k/200k rows: at the preselected 200k
   size LightGBM had mean macro-F1 **0.386315** and severe precision
   **12.67%**. A larger fixed-categorical follow-up did not improve that
   mean. Changing several interventions together does not prove which
   caused the gains. [Compact](../model-development/experiments/2026-12-06-compact/REPORT.md),
   [four-model](../model-development/experiments/2026-12-07-four-models/REPORT.md),
   [categorical follow-up](../model-development/experiments/2026-12-08-categorical/REPORT.md).
7. **Historical probabilities.** A matched LightGBM study added ten
   point-in-time route features; 200k mean macro-F1 changed
   **0.380738 → 0.382592** and severe recall **42.38% → 47.55%**, while
   accuracy fell and false severe alerts increased. A simpler smoothed,
   duration-aware three-class historical distribution plus a cold-start
   schedule-only router produced a separate matched comparison
   **0.383985 → 0.386398** macro-F1. These were modest research results,
   not proof of a commissioned live feature store. The cold-start router
   is **not** the later two-stage classifier. [Paired study](../model-development/experiments/2026-12-09-paired-history/REPORT.md),
   [simplified kernel](../model-development/PROJECT_EVOLUTION_SINCE_PR_52.md#simplification-and-the-current-kernel-design).
8. **Flat versus hierarchical research.** On matched 200k training,
   separate 10k calibration and decision samples, and the same 10k
   validation flights, flat LightGBM averaged **0.406953** macro-F1 and
   **7.95%** severe recall; a LightGBM/CatBoost cascade averaged
   **0.404415** and **8.77%**. The cascade did not outperform the flat
   model on mean macro-F1 in this comparison. Both missed most severe
   flights. [Full study](../model-development/experiments/2026-12-10-hierarchical-full.md).
9. **Operational replay and decision rule.** A separate recovered
   single-seed operational replay supplied 200k training and 10k each
   calibration, decision and 2023 validation examples. Its original
   policy gave **0%** severe recall. Several decision-weight alternatives
   were explored without refitting. The installed multipliers
   `[1, 3.5, 6.481417095341909]` give macro-F1 **0.426893**, severe
   recall **26.89%**, precision **16.94%**, and **995** false severe
   alerts on that same 10k validation set. Because the rule was selected
   using reused validation labels, this is in-sample policy-selection
   evidence, not a fresh validation estimate. The recovered replay lacks
   its original startup source hash and exclusion counters. [Recovery](../model-development/experiments/2026-12-11-operational-recovery.md),
   [decision diagnostic](../model-development/experiments/2026-12-11-operational-decision-diagnostic.md).

Five classifier seeds describe variability under the recorded setup, not
uncertainty across future months or datasets. Different studies used
different populations, protocols and decision rules; their scores are not
a controlled causal sequence. An independent future-time evaluation,
subgroup support and an explicit false-alert/recall acceptance decision
remain necessary.

### Why operational development continued

Flat LightGBM led the matched five-seed comparison on macro-F1
(0.406953 versus 0.404415). At the chosen decision rules, the cascade had
higher severe precision (33.92% versus 32.26%) and recall (8.77% versus
7.95%), with 66.2 true and 129.4 false severe alerts per 10,000 flights
versus 60.0 and 126.0 for flat LightGBM. Both missed most severe cases.
Severe average precision was nearly identical, so these results show a
trade-off at the tested operating points.

We continued the cascade as an operational candidate because the two-stage
design lets us model any delay and severity among delayed flights separately,
and José requested adapting it to the VM and evaluator's delayed callbacks.
That choice tested whether its history-dependent features could be built at
request time and whether its decision policy could offer an acceptable severe
alert trade-off. The later operational run used a separate replay, and the
0.426893 score came from tuning the rule on reused 2023 labels. Flat LightGBM
remains the stronger matched comparator on macro-F1 and a candidate for a
future comparison under the same operational conditions.

## 4. Current cascade and feature generation

The candidate uses one LightGBM binary model for
`P(arrival delay >= 15 minutes)` and a CatBoost binary model trained on
delayed examples for `P(severe | delayed)`. It composes
`P(on_time)=1-P(delay)`, `P(moderate)=P(delay)*(1-P(severe|delay))` and
`P(severe)=P(delay)*P(severe|delay)`. A logistic calibrator is fitted
on the chronological calibration partition; a separate decision partition
originally selected multipliers. The later installed rule was selected on
the reused validation set as described above; it changes decisions, not
the fitted model probabilities.

The shared [operational feature assembly](../../laia_operational/features.py)
combines legal base fields, smoothed historical arrival priors and
request-scoped schedule/departure context. Examples include carrier/route/
origin-time priors, origin volatility, scheduled traffic and recent
departure-delay context. Only available observations are admitted under the
[separate-clock rules](../../laia_operational/availability.py). A batch
provides only its own known schedules; it is not proof of a complete
airport schedule. Missing or unverifiable context is handled under the
frozen feature contract, rather than backfilled with target outcomes.

The verified candidate report binds the model, feature configuration,
airport-timezone mapping, Python/library runtime and both research and
operational source hashes. The loader rejects mismatches before loading a
trusted serialized model. Never load an untrusted pickle/joblib artifact.

## 5. How to reproduce or extend a study

Use Python 3.10 and the repository's pinned dependency manifests; see
[local setup](../../README.md#local-setup). These entry points create new
outputs and can consume substantial resources. Commands and `--help`
below are not authorization to run an experiment or publish anything.

**Descriptive features.** Open
[`01_flight_feature_analysis.ipynb`](../../notebooks/01_flight_feature_analysis.ipynb).
It uses a training-only sample and reports distributions, categorical
associations, Kruskal–Wallis/effect sizes, correlations, missingness and
subgroup support. The [notebook guide](../feature-engineering/11_FEATURE_ONLY_NOTEBOOK.md)
describes `LAIA_NOTEBOOK_INPUTS`, `LAIA_NOTEBOOK_SAMPLE_LIMIT`, `LAIA_NOTEBOOK_SEED`
and output controls. Statistical associations do not automatically select
features or prove causality.

**Schedule-only model/encoding search.** From the repository root:

```sh
python -m scripts.training.run_experiments \
  --experiment configs/training/compact.json --dry-run
python -m scripts.training.run_experiments \
  --experiment configs/training/compact.json \
  --output artifacts/my-compact-study
```

The dry run checks configuration/budget without reading flight data. The
second command expects an already restored, unchanged DVC development
snapshot; it does not implicitly pull. Supply `--data` followed by all
verified development archives to explicitly use local files **without**
claiming DVC lineage. `--dvc-pull` explicitly restores only development
data; it can change local bytes. `--resume` requires the same output,
source, runtime, configuration and input identities. The
[compact guide](../model-development/COMPACT_SEARCH.md) explains windows,
sampling, fold-local weights/encoding, grids and output. Substitute
[`temporal-large.json`](../../configs/training/temporal-large.json) for the
four-window/four-family study, or
[`temporal-categorical.json`](../../configs/training/temporal-categorical.json)
for its separate fixed-categorical follow-up. Earlier staged/joint options
are described in [generic protocols](../model-development/GENERIC_PROTOCOLS.md).
Sample caps do not necessarily cap archive scan time.

For the completed compact design, each of 48 recipes and three training
policies is scored on two strictly chronological 2022 windows. The top two
encoding/policy pairs per family get eight regularization settings;
screened baselines remain eligible. The selected recipe is frozen before
five final seed fits on up to 50k 2022 flights and evaluation on natural
2023 validation. Weighting or balancing affects training only. Cache and
verified checkpoints reduce repeated work; workers, CPU/memory and GPU
fallback are bounded in configuration. They do not relax data identity or
leakage checks.

**From search winners to the comparison.** Search is run independently for
each configured family. A recipe binds the feature representation, training
imbalance policy and hyperparameters. Candidate ranking uses the mean macro-F1
over that protocol's chronological 2022 holdouts. The winner for each family is
then fitted from scratch for the configured final seeds and evaluated on the
same naturally distributed January–September 2023 sample. This compares each
model with its own selected features and settings. The temporal study repeats
the final fit at each predeclared sample size and fixes the export size at 200k.
The CLI writes `selection.json` for the recipe decisions, `validation.json` for
individual seed metrics and family aggregates, and `manifest.json` for artifact
identity. A selected-only VM bundle ships one validation-selected seed per
family while retaining the other runs' evidence. The earlier VM family
tournament scored those frozen artifacts on the same eligible Q4 population.
The current cascade workflow evaluates a single already selected candidate.

**Historical and hierarchical experiments.** The paired-history presets
in [`configs/training/`](../../configs/training/) need verified historical
store, timezone and baseline inputs. Inspect `python -m
scripts.training.run_experiments --help` and the [paired report](../model-development/experiments/2026-12-09-paired-history/REPORT.md)
before running. For the distinct flat/cascade research protocol inspect:

```sh
python -m scripts.training.run_hierarchical_research --help
python -m scripts.training.run_hierarchical_full_research --help
python -m scripts.training.run_hierarchical_cached_research --help
```

These are local research entry points with explicit datasets, timezone,
time boundaries and population evidence; cached recovery must match its
original identities. They are not the operational release workflow.

**Operational candidate.** The local orchestrator
`python -m scripts.training.run_operational_local --help` takes a verified
BTS index/evidence, target identities, feature configuration, timezone,
coverage days and resource limits. It materializes day-ordered replay
examples and then trains/validates the four chronological partitions.
The separate `prepare_operational_features --help` and
`train_operational_cascade --help` commands expose these steps when prepared
evidence already exists. Packaging with
`python -m scripts.training.package_operational_candidate --help` does not
refit or publish. Preserve the recorded recovered candidate and its
limitations rather than claiming that a new run reproduces it automatically.
See the [work plan](../model-development/OPERATIONAL_CASCADE_WORKPLAN.md).

## 6. DVC, Git and MLflow responsibilities

Git versions reviewed source, workflow definitions and small DVC pointers.
The VM1 DVC remote stores content-addressed bytes; DVC 3.67.1 verifies and
restores selected outputs. MLflow tracks experiment/release metadata and
registered model versions; GHCR stores deployable image digests. These are
separate systems. DVC is **not** an automatic training DAG: there is no
`dvc.yaml`, `dvc repro`, automatic data push or monitoring-triggered
retraining in this design.

| Pointer / artifact | Purpose and evidence |
| --- | --- |
| [`data/raw/bts.dvc`](../../data/raw/bts.dvc) | 21 development archives, 2022 through September 2023, plus manifest. Default local checkpointed training verifies pointer, manifest and archives; explicit local files do not acquire DVC lineage. |
| [`data/raw/bts_q4.dvc`](../../data/raw/bts_q4.dvc) | Separate October–December 2023 input; the Q4 evaluator pulls this pointer explicitly. A plain `dvc pull` also pulls Q4, so use specific pointers. |
| [`models/operational-cascade.dvc`](../../models/operational-cascade.dvc) | Five-file selected candidate output; its six DVC objects were pushed to VM1 and remote status checked. The Git pointer is still untracked locally. |
| Evaluator rounds | Export/versioning helpers exist, but no `data/rounds.dvc` or automatic versioning/retraining is established. |

The completed model studies used verified local archive identities; do not
retroactively assert DVC training lineage. DVC validates bytes, not whether
features were available at prediction time. Credentials and private key
paths belong in ignored local configuration, not documentation or Git.
See the [DVC guide](../dvc/0_SETUP_AND_USAGE.md).

## 7. Local CI and the intended release sequence

```mermaid
flowchart LR
  Data[Development BTS: DVC or verified local archives] --> Local[Developer: feature exploration, search, training, validation]
  Local --> Candidate[Frozen candidate and report]
  Candidate --> DVC[VM1 DVC candidate objects]
  Code[Reviewed Git source and pointers] --> CI[VM1: PR and develop CI]
  DVC --> CI
  Q4Data[VM1 DVC: Q4 archives] --> Q4[VM1: manual no-fit Q4 replay]
  DVC --> Q4
  Seed[Verified October seed] --> Q4
  CI --> Delivery[VM1: admit exact CI and Q4; MLflow and GHCR]
  Q4 --> Delivery
  Delivery --> Stage[VM1: seed-aware staging API and shipper]
  Q4 --> Jan[January seed from cutoff-safe Q4 callbacks]
  Jan --> Stage
  Stage --> Promote[Reviewed matching-tree main promotion]
  Promote --> Prod[VM2: exact digest API and shipper]
  Jan -. separately provisioned .-> Prod
  Prod --> Monitor[VM3: central monitoring, labels and reports]
```

This diagram describes the **local implementation/intended placement**,
not an already completed cascade deployment. The GitHub default branch
must contain the workflow definitions for the relevant `workflow_run` and
manual-dispatch behavior. The active default-branch files currently contain
the earlier release code. Delivery and Deployment were manually disabled
on GitHub with José's approval; Staging was active at the last read.
Enabling either, publishing source, dispatching Q4 and deploying each need
their own authorization.

1. **CI, VM1.** On a `develop` PR/push or manual CI, the source-defined
   workflow installs pinned dependencies, checks actions/shell, Ruff, mypy
   and schemas, runs selected no-fit tests, builds unpublished legacy and
   operational runtime images, and tests synthetic API/metrics/callback
   behavior and an isolated monitoring loop. On a trusted `develop` push
   only, it also pulls the reviewed DVC candidate and runs an isolated
   no-fit real-candidate smoke. No Q4 flight data is used in CI. The
   candidate path has not run on the runner.
2. **Q4, VM1.** After reviewed source/bootstrap and authorization, dispatch
   the DVC workflow on `develop` with independently verified candidate
   report and October-seed SHA-256 values. It pulls only the candidate and
   Q4 pointers, verifies input/runtime identities, replays all three
   months chronologically without fitting, and persists the Q4 ledger and
   aggregate report. It exports a January seed from arrivals in the prior
   30 days whose simulated callbacks were available strictly before
   2024-01-01 UTC. It uploads report/evidence hashes, not the seed's
   individual records. A successful complete run is required; the
   480-minute timeout and disk requirements are unproven.
3. **Delivery, VM1.** A successful same-repository Q4 `workflow_dispatch`
   on `develop` triggers the local operational Delivery job only when the
   workflow is enabled. It admits the exact Q4 report/run and successful
   same-source CI, checks the candidate again, logs/registers its exact
   no-refit MLflow version, builds an allowlisted operational image with
   that candidate, pushes it to GHCR and records immutable digest,
   model/config/report/source/tree and seed provenance. Enable the
   reviewed Delivery workflow **before Q4 completes**, otherwise that
   completion cannot trigger it.
4. **Staging, VM1.** Staging downloads the exact Delivery-run artifact,
   rechecks provenance and candidate source, verifies the retained January
   seed, then runs the seed-aware API and shipper. A passing staging record
   and matching MLflow staging alias are needed for the `staged-<tree>`
   artifact. The rollout checks an isolated classification before replacing
   existing owned services and attempts rollback on rollout failure.
5. **Production, VM2.** A separately reviewed, authorized `main` push
   selects only a successful staged release with the **identical Git
   tree**, verifies its record and image digest, and requires the January
   seed separately provisioned on VM2 with the same checksum. The local
   workflow starts the API and shipper on loopback and updates the exact
   MLflow production alias after rollout. Alias failure fails the workflow
   but does not automatically undo an already healthy rollout. Any source
   or documentation change alters the Git tree and requires a newly
   matching staged artifact.

The [direct Q4 workflow](../../.github/workflows/6_operational_direct_q4.yml)
is a separate no-DVC option using a reviewed Git bundle and trusted archive
manifest. It is not connected to this DVC Delivery chain. The earlier
schedule-only Delivery/production jobs remain in the YAML as locally
disabled history; their old Q4 family selection and warning-only production
alias behavior should not be confused with the operational chain.

### Provisioning and current evidence

VM1's October seed is at `/srv/laia/operational-q4/october-seed.sqlite`
with SHA-256
`c537d10a2093db2269290fb6a7840205415daf3908b07756b5d2c0a950a9c467`.
The shared results directory is `/srv/laia/operational-q4/results`; the
two corresponding repository variables were set with José's approval.
Their ACL metadata permits the training runner, staging runner and
container UID 10001 as appropriate, and a mode-0600 probe confirmed the
January-seed ACL mask behavior. Actual runner/container access was not
tested. VM1 had about 11 GiB free after transfer; Q4 storage needs are
unknown. The candidate report SHA-256 is
`87919eb3e2f2b63329698b2c5589603a7e4ea2cf9568923b1c01cb48ff59dae0`.

The local workflows also require staging/production state directories,
metrics and ingest token files, authenticated HTTPS monitoring target and
CA, a separately built digest-pinned monitoring image with operational
store support, resource limits, `/srv/releases` access, MLflow settings
and the separately provisioned production seed. The exact variable names
are in the [README release prerequisites](../../README.md#local-operational-cascade-release-path)
and workflow `env` blocks. Never publish token contents.

## 8. Serving, callbacks and monitoring

The operational WSGI factory verifies the candidate and timezone mapping,
opens the persistent SQLite store and optionally binds the independently
verified seed. The seed supplements history; it does not invent monitoring
predictions or labels. A state database bound to a seed refuses to start
without that seed or with a different hash. This January 2024 replay seed
is not recent history for today's flights.

`POST /classify` accepts an `instances` batch of up to **1,000** flights.
The WSGI adapter supplies `mode: live` and a unique request ID when omitted;
callers needing `/labels` correlation must provide and retain their own
request ID and mode. The service validates inputs, builds point-in-time
features, predicts, and durably records the request before returning ordered
classes. A conflicting request is rejected; local state/feature failures
are surfaced rather than silently pretending to record success.
`POST /labels` associates delayed outcomes with the original mode, request
ID and positions. Only received and eligible outcomes can improve later
history; no live outcomes feed is implied by implementing the endpoint.

The optional operational shipper reads the persistent queue, sends bounded
requests and labels to the central receiver over authenticated HTTPS and
advances delivery checkpoints only after acknowledgement. Retries preserve
the queue. The API exposes authenticated operational HTTP and queue metrics
when its read-token file is configured. The central monitoring design
provides mode-separated accuracy, macro-F1, severe recall, coverage and
airline/origin breakdowns, drift against a previous window, Prometheus,
Grafana and Alertmanager. Missing labels and low support must not be
presented as measured model success. Existing VM3 and legacy-v4 monitoring
evidence is dated, not proof this candidate's transport is working.

The current operational rollout checks that the shipper is running and its
local queue is readable; it explicitly records
`monitoring_delivery_verified: false`. It does **not** prove VM3 accepted
an event. Operational history disables generic pruning because pruning can
delete features' history; disk capacity, safe retention, backup/restore and
recovery must be designed and verified. Host exporters and external alert
destinations also require independent commissioning.

## 9. Acceptance and known blockers

1. **Predictive quality.** Freeze the model, calibration and decision policy,
   then complete the no-fit Q4 replay. Check per-class precision and recall,
   macro-F1, calibration, missed severe cases and false alerts, with support
   by month, airline and origin airport. Agree acceptable costs for misses
   and false alerts before using these results for a release decision. Q4
   has been inspected before. To claim superiority, compare the frozen
   cascade and flat LightGBM under identical operational replay conditions
   on a later period that has not informed either candidate's selection.
2. **Feature availability and capacity.** Check training and serving parity
   with actual callback payloads, receipt delays, missing/late outcomes,
   partial schedules and cold starts. Verify Q4 runtime and disk use,
   cutoff-safe January seed export and checksum-verified access in staging
   and on VM2. Measure populated-history latency for representative batch
   sizes and concurrency on the target VM. The local seeded one-flight
   request took 72.636 s against the 30 s target.
3. **Release and monitoring.** Verify the exact-source CI and Q4 evidence,
   MLflow version, image digest and matching-tree promotion. Exercise a
   seeded staging rollout, restart, backup and restore, safe retention and
   rollback. Confirm actual VM3 receipt of predictions and delayed labels,
   queue recovery, and supported subgroup reporting and alerts. A readable
   local queue alone provides no evidence of receiver delivery.

### Evidence at the lifecycle checkpoint

- The local release-integration tests reported **86 passed, 3 skipped**
  before the latest Q4 ACL adjustment; the focused follow-up reported
  **44 passed, 1 skipped**, with offline actionlint. These are bounded local
  checks, not a successful GitHub/VM release.
- A local real-candidate seeded synthetic request took **72.636 s** at one
  CPU and 3 GiB; the required **30-second** target is not established.
  Empty-history 1,000-row results do not prove populated-history throughput.
- Q4 and January seed generation have not run. Q4 timeout/storage, VM
  permissions, production seed transfer, live callbacks, monitoring
  delivery, resource settings and failure recovery remain unverified.
- A bootstrap/review sequence must reconcile GitHub's default-branch
  workflow requirement with same-source CI/Q4 admission and same-tree
  production promotion. A local change alone does not publish workflows.
- No commit, push, PR, workflow re-enable, Q4 dispatch, January seed transfer
  or deployment is authorized merely by this guide.
