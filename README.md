# LAIA - Group 6

End-to-end MLOps project for **flight arrival-delay severity**, Advanced
Artificial Intelligence Laboratory 2026-2027.

| Student | Student number | Class |
| --- | --- | --- |
| José Nuno Monsanto | 2006124316 | PL3 |
| André Silva | 2020228054 | PL2 |
| Bruno Su Du | 2022227171 | PL2 |
| Miguel Santos | 2024129272 | PL2 |

For the complete history, rationale, reproduction entry points and current
release architecture, start with the
[project lifecycle guide](docs/planning/PROJECT_LIFECYCLE.md). It distinguishes
local research, historical releases, the locally integrated cascade and
operations that have not yet been commissioned.

## System, model and experiment map

This map uses the 11 December 2026 lifecycle checkpoint. The November service and monitoring rollout are historical evidence. The operational cascade is a local release candidate with DVC objects and an October replay seed provisioned on VM1. The new release chain still awaits full Q4, Staging, and Production execution.

### CI and VM topology

| Location | Recorded allocation | Role |
| --- | --- | --- |
| Developer machine | Local Python 3.10 experiment environment | BTS audit, feature notebook, chronological search, training, calibration, validation, and frozen export |
| VM1 `laia-dev` | 6 vCPU, 8 GiB, 50 GB | DVC object store, MLflow tracking and registry with PostgreSQL backing, self-hosted `flight-training` and `flight-staging` runners, and staging API behind Nginx |
| VM2 `laia-prod` | 2 vCPU, 4 GiB, 25 GB | Self-hosted `flight-production` runner, Nginx ingress to API, persistent prediction and callback spool, and an independent forwarding shipper |
| VM3 `laia-monitor` | 2 vCPU, 4 GiB, 25 GB | Authenticated ingest, central monitoring ledger, blackbox probe, Prometheus, Grafana, Alertmanager, and private notification receiver |

```mermaid
flowchart TD
  A[Developer: BTS to features to trained candidate] --> D[VM1 DVC: candidate and separate BTS outputs]
  G[GitHub: reviewed source and DVC pointers] --> C[VM1 CI: PR checks or trusted develop smoke]
  D --> C
  D --> Q[VM1: frozen Q4 inference with October seed]
  Q --> E[Delivery: exact-source and Q4 admission]
  C --> E
  E --> M[VM1 MLflow: exact registered version]
  E --> H[GHCR: runtime image digest]
  H --> S[VM1 Staging: digest and January seed]
  M --> S
  Q --> J[January seed from eligible Q4 callbacks]
  J --> S
  S --> P[VM2 Production: identical reviewed Git tree]
  J --> P
  P --> V[VM2 API, local ledger and shipper]
  V -->|Authenticated HTTPS| L[VM3 central ledger and reports]
  L --> T[Prometheus: scrape and evaluate rules]
  T --> F[Grafana: dashboards]
  T --> R[Alertmanager: route to private receiver]
```

GitHub Actions runs on self-hosted VM1 runners. CI checks the pinned Python dependencies, workflow and shell syntax, lint, types, schemas and selected tests. It builds unpublished images and exercises synthetic inference, callbacks and monitoring. The trusted `develop` push adds a DVC restore and an isolated smoke test using the real frozen candidate. PR checks use synthetic or metadata-only evidence. Keep real Q4 data and fitting outside CI. The separately triggered, no-fit Q4 replay verifies the October seed and the three Q4 archives. Delivery checks successful CI for the exact source and the Q4 run before packaging. Staging verifies the Delivery record, digest and retained January seed. Production requires the accepted stage record for the identical Git tree and its own checksum-verified January seed. The last documented remote status has Delivery and Deployment manually disabled and Staging active. Default-branch workflow publication and the bootstrap are pending.

### What the monitoring services do

The evaluator sends a batch to VM2 and later posts labels and outcomes to `/labels`. The API joins them by mode, request ID and row position and records them durably. The shipper sends predictions and delayed outcomes to VM3 and advances separate checkpoints after acknowledgement. Retries preserve event identity. VM3 computes label coverage, accuracy, macro-F1, severe recall, confusion matrices and support by airline and origin. Reports separate live and sandbox traffic and compare adjacent windows for drift. Pending labels and insufficient support limit which scores and alerts are meaningful.

Prometheus periodically scrapes metrics exporters and evaluates rules for availability, forwarding, latency, coverage and supported degradation or drift. A blackbox probe checks HTTP readiness separately from the producer. Grafana queries Prometheus to display time series and dashboards by mode. Alertmanager groups and routes notifications to the private receiver. The operational rollout currently verifies that the shipper is running and its queue is readable. Confirmed receipt and delayed-label reporting on VM3 remain a commissioning step for the cascade.

### MLflow and DVC across releases

| Iteration | MLflow | DVC and runtime |
| --- | --- | --- |
| Early configurable logistic Delivery | VM1 Delivery logged fold metrics and aggregate cross-validation results, refit on sampled development data, and registered the exact winning joblib/config/report bundle. Staging verified the release before moving its alias. | Development source and configuration identified the fit. The runtime image supplied the selected model bytes. |
| Frozen logistic/tree and mixed-family Delivery | Local training produced candidate bundles. VM1 evaluated frozen finalists on a common Q4 population, tracked finalists' Q4 scores and registered the winner. | The later frozen route restored Q4 through DVC and consumed reviewed candidate bundles. The deployed image carried the winning artifact. |
| Operational LightGBM/CatBoost cascade | Local fitting and calibration precede release. Delivery is wired to register the already evaluated candidate and Q4 report in MLflow on VM1. Staging and Production associate aliases with that exact version after rollout checks. | Candidate bytes are restored from VM1 DVC for trusted CI, Q4 and Delivery. Delivery packages the verified candidate into a GHCR image. Production loads the image by digest and loads the January seed separately. |

In training, Git versions `data/raw/bts.dvc` and DVC verifies and restores the 21 development archives and manifest. The local CLI defaults to verified development inputs. Explicit local archives use recorded file hashes. The measured studies used that local-input route, so their provenance does not become DVC training lineage after publishing the candidate. `data/raw/bts_q4.dvc` is separate and belongs to the no-fit Q4 run. `models/operational-cascade.dvc` identifies the frozen candidate output and remains untracked at the documented checkpoint. The model service loads verified packaged bytes at startup. The registry tracks evidence and versions, and the container image and seed identify what actually serves. DVC has no training DAG here.

### How the feature store evolved

1. **Point-in-time calculation.** The first estimator counted earlier eligible flights at natural prevalence, separately from any balancing used to fit the classifier. It resolved airport timezones and schedule rollover, excluded the target flight, and admitted prior labels only after estimated arrival and simulated availability. Route and route/time counts were smoothed with support checks.
2. **Reusable offline SQLite store.** A builder scanned approved development archives before model sampling, persisted eligible historical rows and their availability, and recorded source, feature, timezone and content identities. It wrote a temporary database and published it after successful validation. Readers opened a verified read-only snapshot. Rolling research added earlier arrivals as simulated time advanced and checked that baseline and history arms used identical target flights.
3. **Compact probability features and cold-start routing.** The later kernel produced a three-class probability vector from weighted earlier outcomes using circular departure time, scheduled duration and backoff from broad groups to route, weekday and month. The richer member used these probabilities with the existing LightGBM recipe. The schedule-only member covered requests without eligible history.
4. **Callback and recovery prototypes.** Research work added separate live and sandbox namespaces, validated model-bound seeds, a durable outbox and replay, backups and recovery checks. Their purpose was to preserve what had actually been received and when. These opt-in research paths did not constitute the later operational service.
5. **Operational SQLite ledger.** The cascade shares feature assembly between day-ordered replay and serving. It stores request predictions and callbacks, indexes received history and checks the server receipt and flight-event cutoffs separately. The optional checksum-verified seed contributes historical events separately from monitoring predictions. The October seed starts Q4 replay. A complete Q4 run is designed to export a January seed with only eligible earlier receipts. Request traffic counts cover the supplied batch. Weather, aircraft assignments and complete airport queues were unavailable. Safe retention, representative latency, production coverage and VM3 receipt still need evidence.

### Model architectures and feature comparison

```mermaid
flowchart LR
  A[Legal schedule inputs] --> B[Logistic or tree ensembles]
  B --> C[Three class scores]
  A --> D[Schedule-only LightGBM]
  A --> E[History-enriched LightGBM]
  H[Prior outcomes] --> K[Smoothed weights and class probabilities]
  K --> E
  D -->|No history| R[Cold-start router]
  E -->|History available| R
  A --> F[Schedule and operational context]
  H --> F
  F --> G[LightGBM: probability of any delay]
  F --> I[CatBoost: severe given delay]
  G --> J[Compose three probabilities]
  I --> J
  J --> L[Calibrate and apply class decision weights]
```

The schedule inputs are carrier, origin, destination, calendar, scheduled departure and arrival clocks, scheduled duration, and distance, subject to each historical recipe's input profile. Encodings change representation. A projection changes the coordinates seen by the estimator.

| Version | Features and architecture | Recorded result and evaluation basis |
| --- | --- | --- |
| First logistic pilot and L03 tournament | Schedule fields, numeric/textual/cyclic variants, optional PCA/LDA or selection controls. Logistic regression, shallow tree and forest. | Pilot logistic macro-F1 0.309377. Frozen textual/all/logistic scored 0.3489 and 4.88% severe recall on 1,725,357 eligible Q4 flights. |
| November source ranking and projection study | Schedule fields, fold-local association and stability ranking, top-k prefixes, PCA/LDA alternatives. | Five-seed encoding/scaling follow-up led at 0.318135 macro-F1 and about 1.16% severe recall. This is a separate study from the Q4 result. |
| Staged RF, XGBoost, LightGBM | Compatible derived subsets and projection alternatives. All three winning families used two LDA axes. | Five-seed macro-F1 0.339887 / 0.336346 / 0.337046. Severe recall 4.03% / 3.58% / 3.71%. |
| Compact RF, XGBoost, LightGBM | All schedule sources, no year or model projection. Calendar / departure / arrival winners: cyclic / numeric / numeric, numeric / whole-clock cyclic / whole-clock cyclic, numeric / categorical / whole-clock cyclic. | Five-seed macro-F1 0.370414 / 0.379397 / 0.374122. Severe recall 49.22% / 40.66% / 39.07%. Severe precision still about 12%. |
| Four-family temporal and fixed categorical follow-up | All schedule inputs. Calendar / departure / arrival winners: LightGBM numeric / numeric / cyclic components, CatBoost categorical / numeric / numeric, ExtraTrees cyclic / numeric / cyclic components, Balanced RF numeric / whole-clock cyclic / cyclic components. Follow-up fixes categorical calendar and clock components. | At 200k, mixed macro-F1 0.386315 / 0.379646 / 0.384796 / 0.377258. Categorical 0.383179 / 0.372676 / 0.380618 / 0.382533 in the same family order. |
| Matched LightGBM with aggregate history | Fixed schedule recipe plus ten route/route-time aggregates in the enriched arm. | At 200k, macro-F1 0.380738 → 0.382592 and severe recall 42.38% → 47.55%. False severe alerts increased. |
| Matched LightGBM with probability history | Same fixed schedule recipe plus three normalized historical probabilities. History-aware model and schedule-only fallback. | At 200k, macro-F1 0.383985 → 0.386398 and severe recall 43.31% → 43.84%. |
| Matched flat vs. two-stage research | Same 30 logical inputs including schedule, route/carrier-origin/origin-hour priors, traffic, recent delays, volatility and holiday context. Flat LightGBM vs. LightGBM disruption and CatBoost conditional severity, with calibration and decision rules. | Macro-F1 0.406953 vs. 0.404415. Severe precision 32.26% vs. 33.92% and recall 7.95% vs. 8.77%. |
| Operational cascade and policy selection | Separate seed-42 replay. Numeric calendar and departure components, cyclic arrival components, request-scoped traffic and point-in-time callback history. The context adds a departure sine/cosine pair. Original and installed decision rules use the same fitted classifiers. | Original macro-F1 0.35143 and zero severe predictions. Installed rule 0.426893, 26.89% severe recall, 16.94% severe precision and 995 false alerts. The latter is in-sample policy selection. |

Charts below keep comparisons in their own protocols. The learning curves show each family's change with training size, and the comparison panels give the baselines and alternatives on their documented validation populations. A cross-study ranking would mix sampling, features, calibration and operating points.

![Four-family learning curves](docs/model-development/figures/temporal-learning-curves.png)

Five-seed means on the shared natural 2023 validation set. ExtraTrees peaked at
100k in this experiment, while the other families improved at 200k.
[Source learning-curve CSV](docs/model-development/experiments/2026-12-07-four-models/learning-curve.csv).

![Within-protocol macro-F1 comparisons](docs/model-development/figures/matched-model-comparisons.png)

The aggregate, kernel and flat/cascade rows use paired experiments. The
selected-policy row uses labels that selected the winning weights. Read its score
as in-sample, and compare bars only within a row.

See the [system and experiment map](docs/model-development/SYSTEM_AND_EXPERIMENT_MAP.md) for the source guides and evidence for each stage.

## Current candidate and development since LightGBM

**Status, 11 December 2026:** a locally tested two-stage operational
candidate and a container template exist. The candidate's DVC objects have
been published to VM1, but its Git pointer is uncommitted and the model has
**not been deployed**. The earlier
schedule-only/frozen-model release and the older workflow descriptions below
remain useful historical context; they do not describe an already deployed
two-stage model. Local workflows now connect DVC-backed Q4, Delivery,
Staging and Deployment; the old jobs are disabled locally. On GitHub, the
legacy Delivery and Deployment workflows were manually disabled on 11 December
with José's approval; the `main` files still contain the legacy code. The local DVC-backed Q4
workflow uses the candidate, Q4 data and a separately verified seed; a
separate direct path uses an independently trusted data manifest. Neither
workflow is commissioned.

### Why we investigated probabilities

The schedule-only studies searched encodings, training imbalance policies,
model families and hyperparameters using chronological 2022 windows.
LightGBM led the four-family mixed-feature study at 200,000 training rows,
with five-seed mean macro-F1 **0.386315**. Severe-delay precision was only
**12.67%**, however: most severe alerts were false. A wider fixed-categorical
grid did not improve LightGBM's mean. These results motivated historical
context and a different modeling strategy, not an assumption that a larger
grid or more features would solve the problem. Earlier artifacts and results
remain preserved; see the [four-model report](docs/model-development/experiments/2026-12-07-four-models/REPORT.md)
and [categorical follow-up](docs/model-development/experiments/2026-12-08-categorical/REPORT.md).

The subsequent experiments were:

1. **Historical aggregates alongside LightGBM.** The paired study added
   ten point-in-time route/route-time history features to a fixed LightGBM recipe,
   using simulated event availability and label-arrival lag. At the
   preselected 200,000-row size, five-seed mean macro-F1 was
   **0.380738 → 0.382592** and severe recall **42.38% → 47.55%**;
   accuracy fell **53.31% → 51.99%**. The history arm took 2.39 times as
   long. This modest gain did not justify assuming a production history
   platform was ready. See the [paired report](docs/model-development/experiments/2026-12-09-paired-history/REPORT.md).
2. **Smoothed, duration-aware historical probabilities.** To simplify the
   representation, a later kernel estimated a normalized three-class
   historical distribution using route, time, weekday, month and scheduled
   duration, with broader backoff. A matched pair of LightGBM predictors
   routed rows with available history to the history model and cold-start
   rows to the schedule-only model. This routing pair is **not** the later
   disruption/severity cascade. On the same verified 200,000 training and
   10,000 validation flights, five-seed mean macro-F1 was
   **0.383985 → 0.386398**, severe precision **12.824% → 13.256%** and
   severe recall **43.311% → 43.841%**. The history run took approximately
   91 minutes versus 35 minutes. This was an incremental result, not a
   release decision or proof of generalization. See the
   [design, matching and caveats](docs/model-development/PROJECT_EVOLUTION_SINCE_PR_52.md#simplification-and-the-current-kernel-design).
3. **Flat versus hierarchical research.** We then tested whether predicting
   disruption first and severity conditional on disruption would help.
   The reduced-input research pipeline combined available schedule fields
   with smoothed historical priors, origin/time context and simulated
   point-in-time operational observations. A pilot checked feasibility;
   the full five-seed comparison used matched populations, separate
   chronological fitting, calibration and decision periods, and a
   natural-prevalence validation sample. Flat LightGBM achieved mean
   macro-F1 **0.406953**, severe recall **7.95%**, and the LightGBM/CatBoost
   cascade **0.404415**, **8.77%**, respectively. The cascade did **not**
   demonstrate an overall macro-F1 improvement in this comparison. See the
   [pilot](docs/model-development/experiments/2026-12-10-hierarchical-pilot.md)
   and [full comparison](docs/model-development/experiments/2026-12-10-hierarchical-full.md).
4. **Operational replay and selected decision policy.** A separate,
   single-seed operational candidate uses a larger simulated replay,
   point-in-time history and an explicit live serving path. Its recovered
   run prepared **200,000 training** and **10,000 each calibration, decision
   and validation** flights. The original decision rule predicted no severe
   flights on validation: macro-F1 **0.3514**, accuracy **76.62%** and
   severe recall **0%**. We therefore explored post-processing weights on
   the already generated validation probabilities; no model refit was
   required. The selected rule is documented below. See
   [recovery and provenance](docs/model-development/experiments/2026-12-11-operational-recovery.md)
   and the [decision searches](docs/model-development/experiments/2026-12-11-operational-decision-diagnostic.md).

These are different studies, populations and protocols; their scores are not
a controlled causal sequence. Five-seed variation does not capture temporal
or data-sampling uncertainty. Retrospective BTS archives simulate when
observations and labels would have been available; they do not prove that
the corresponding live feeds or historical schedules were actually
available at those times.

### Why we continued with the cascade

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

### What must be validated before deployment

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

### How the operational cascade works

The public classes remain `on_time` for arrival delay **<15 minutes**,
`moderate_delay` for **15 to <60**, and `severe_delay` for **≥60**. A
offline research replay uses a two-hour pre-departure prediction horizon;
the live implementation instead uses actual server receipt and separate
scheduled-departure event cutoffs, not a proven two-hour request time. The
replay uses chronological partitions and makes prior labels available only
after simulated arrival and receipt; departure observations have their own
availability rule. It uses schedule inputs and the approved reduced-input
feature catalog, including route/carrier/origin-time priors, traffic and
recent-delay context. Aircraft assignments, historical weather forecasts and
live queue feeds are not established as available.

1. A LightGBM binary model estimates `P(delay ≥ 15 minutes)`.
2. A CatBoost binary model, trained on delayed flights, estimates
   `P(severe | delay ≥ 15 minutes)`.
3. The two probabilities are combined into the three exclusive classes:
   `P(on_time) = 1 - P(delay)`, `P(moderate) = P(delay) ×
   (1 - P(severe | delay))`, and `P(severe) = P(delay) ×
   P(severe | delay)`.
4. A logistic calibrator is fitted on the separate chronological calibration
   partition. A decision partition initially chooses class multipliers.
   Subsequent diagnostics selected a replacement rule **on the reused 2023
   validation set**, making the result below in-sample policy-selection
   evidence rather than a fresh validation result.

The installed rule chooses the largest calibrated class probability
multiplied by **`[1, 3.5, 6.481417095341909]`** in on-time, moderate,
severe order. These are decision weights, not training weights: the model
bytes and probabilities are unchanged and retraining is unnecessary.
The exact precision matters at decision boundaries.

| 10,000-flight reused validation sample | Original rule | Installed rule |
| --- | ---: | ---: |
| Macro-F1 | 0.3514 | **0.426893** |
| Accuracy | 76.62% | 66.46% |
| Severe recall | 0% | 26.89% |
| Severe precision | 0% | 16.94% |
| False severe alerts | 0 | 995 |

The installed rule catches 203 of 755 severe cases, but misses 552; most
severe alerts are still false. The repeated model and weight selection on
2023 make these numbers optimistic for future flights. Prior work also
examined Q4, so it is not a pristine untouched final test. An independently
timed future evaluation, subgroup analysis and explicit alert-cost
acceptance are still needed.

### What is ready locally and what is not

- The selected candidate is packaged at
  [`artifacts/operational-policy-bundle-2026-12-11/`](artifacts/operational-policy-bundle-2026-12-11/)
  and also exists locally at [`models/operational-cascade/`](models/operational-cascade/).
  These generated, ignored directories may be absent from another checkout.
  The original recovered candidate is preserved. The report SHA-256 is
  `87919eb3e2f2b63329698b2c5589603a7e4ea2cf9568923b1c01cb48ff59dae0`;
  provide it independently to the trusted loader, which checks model,
  configuration, source and runtime identity before deserialization.
- The candidate was pushed to the configured VM1 DVC remote and DVC reports
  the candidate cache and remote in sync. Its
  [`models/operational-cascade.dvc`](models/operational-cascade.dvc) pointer
  remains untracked. The Q4 pointer is tracked and the remote reports its
  files as remote-only; Q4 was not pulled or evaluated in this step.
- For the reviewed DVC-free Git handoff, the same verified bundle has been
  prepared in [`models/operational-release/`](models/operational-release/).
  Local CI configuration instead pulls the candidate from DVC for an
  isolated, no-fit real-candidate smoke test on trusted `develop` pushes;
  pull requests use the synthetic candidate only. These files are not yet
  committed or published. The separate local Q4, Delivery, Staging and
  Deployment integration is described below; none has run end to end.
- The [operational Compose template](deploy/operational/compose.yaml) mounts
  the verified candidate read-only, persistent state read-write and a
  metrics-token file separately. It binds to loopback and requires explicit
  image, resource, temporary-storage and history-capacity settings. It is
  a **direct bundle route**, not the existing DVC-backed Q4 workflow and
  not the old Delivery/MLflow release chain.
- For a direct handoff, the locally tested assignment-compatible image was exported
  to [`artifacts/operational-direct-2026-12-11/operational-image-assignment.tar`](artifacts/operational-direct-2026-12-11/operational-image-assignment.tar)
  (approximately 283 MiB; SHA-256
  `014bd62d57cd1863a3d8802cc6791bae664788206b2d76c595a8d1fe558c9465`).
  This archive predates history-seed integration and must not be used as
  the seed-enabled image. It has **not** been loaded on a VM. Transfer the image,
  candidate and Compose template only after authorization; verify their
  identities on the destination, configure secrets and persistent state
  separately, then test the loaded service before any traffic switch.
- The operational `/classify` path accepts a nonempty batch of at most
  **1,000** flights. The serving entry point defaults an omitted mode to
  `live` and generates a unique request ID when omitted, so the assignment's
  `instances`-only request works. Explicit metadata is still validated.
  A generated ID is not returned, so callers needing delayed callbacks
  must supply their own ID. This is distinct from the earlier schedule-only
  service below.
  The service stores predictions and delayed outcomes in its persistent
  operational monitoring database; history depends on received callbacks,
  not an automatically connected live flight feed.
- An optional history seed and seeded Q4 evaluator are implemented and
  tested synthetically. The seed is a separate, checksum-verified SQLite
  file, not fabricated monitoring predictions. BTS availability is
  simulated, not evidence of actual receipt. September 2023 history can
  warm an October 2023 replay but cannot warm January 2024's 14/30-day
  windows without newer eligible outcomes. The local DVC Q4 workflow now
  prepares a January 2024 seed from already-recorded Q4 callbacks strictly
  available before 1 January UTC; it retains the seed on the runner and
  uploads only its checksum. This export is synthetically tested, not yet
  run on Q4 data. Local Staging and Deployment consume the seed through the
  release chain described below; neither has run on a VM. No live outcome
  feed is established.
  A local October-start seed contains 550,398 eligible events; SQLite
  integrity and SHA-256
  `c537d10a2093db2269290fb6a7840205415daf3908b07756b5d2c0a950a9c467`
  were independently checked. The builder exited with a temporary-directory
  cleanup error after producing it; the cleanup mechanism was subsequently
  fixed and tested on the same filesystem, but the full build was not rerun.
  An isolated local smoke using this seed and the real candidate returned
  HTTP 200 for **one** synthetic flight in **72.636 s** (one CPU, 3 GiB
  memory limit), exceeding the 30-second target. It is not a Q4 or VM test.
- A local container with the actual candidate passed health, classification,
  authenticated metrics, delayed callback and restart-persistence checks.
  A 1,000-flight synthetic **empty-history** request took **0.2675 s** with
  one CPU and 1 GiB memory. Synthetic Q4 evaluator checks and focused
  loader/Compose/monitoring tests also passed. These checks do not prove
  VM readiness, monitoring delivery or production throughput.
- Populated history is a material constraint: a concentrated synthetic
  **500,001-event** case failed with 64 MiB temporary storage and took
  **65.439 s** with 1 GiB, above the 30-second target. A separate
  materialized-feature prototype matched 1,000 feature rows at 500,001
  synthetic events, but took **31.943 s** for feature assembly alone
  versus **62.854 s** for the original, plus **7,688.526 s** one-time
  materialization. It is not integrated into serving and does not meet the
  30-second end-to-end target. Generic monitoring pruning can remove
  history required by model features. Safe retention, capacity behavior,
  realistic latency, recovery and monitoring remain unresolved gates.
- The initial candidate DVC push failed because the VM account lacked write
  access; after permissions were repaired, the candidate-only push succeeded.
  The operational training used verified local
  archive hashes, **not verified DVC training lineage**; recovery also
  lacked the original replay-start source hash and exclusion counters.
  Do not infer publication or lineage from the local pointer.

Direct deployment still requires separately authorized transfer and VM
operations, a verified compatible image and bundle, appropriate secrets,
persistent storage and a reviewed operational risk decision; no local
smoke test silently overrides those requirements. See the
[operational work plan and remaining gates](docs/model-development/OPERATIONAL_CASCADE_WORKPLAN.md).

### Reproducing studies and preparing history

These commands are entry points, not a claim that rerunning them reproduces
the recorded results without their exact inputs, versions, seeds and provenance.
Each writes new output and can require substantial CPU, memory and time.
Do not include Q4 data in development inputs. See the linked reports above
for populations, run identities and limitations.

```sh
# Inspect the encoding/model search and its configured workload without fitting.
python -m scripts.training.run_experiments --experiment configs/training/compact.json --dry-run
# Train and validate an earlier experiment using explicit development archives.
python -m scripts.training.run_experiments --experiment configs/training/compact.json \
  --data /path/to/development-only-archives/*.zip --output artifacts/my-compact-study
```

The same runner accepts [`temporal-large.json`](configs/training/temporal-large.json),
[`temporal-categorical.json`](configs/training/temporal-categorical.json)
and the paired history configurations; the latter also need their verified
history inputs. Resume only with the same verified inputs and configuration.
See the [compact guide](docs/model-development/COMPACT_SEARCH.md) and
[temporal guide](docs/model-development/TEMPORAL_LARGE_SEARCH.md).

For hierarchical research, inspect `python -m
scripts.training.run_hierarchical_research --help`, `python -m
scripts.training.run_hierarchical_full_research --help` and `python -m
scripts.training.run_hierarchical_cached_research --help`; each requires
explicit verified datasets, timezone and population evidence. For the
operational cascade, `python -m scripts.training.run_operational_local
--help` describes the bounded replay, fit and validation orchestrator;
`python -m scripts.training.train_operational_cascade --help` trains from
previously verified prepared partitions. These are different protocols,
not interchangeable model stages. The
[operational work plan](docs/model-development/OPERATIONAL_CASCADE_WORKPLAN.md)
records recovery and packaging evidence.

Build an October 2023 replay seed from **development-only** archives using
the exact candidate and timezone mapping. The source list should cover the
full trailing window, including flights scheduled on the preceding day:

```sh
python -m scripts.training.operational_seed \
  --candidate models/operational-release \
  --trusted-report-sha256 87919eb3e2f2b63329698b2c5589603a7e4ea2cf9568923b1c01cb48ff59dae0 \
  --airport-timezones models/operational-release/airport_timezones.csv \
  --data /path/to/2023-08.zip /path/to/2023-09.zip \
  --as-of 2023-10-01 --max-source-rows 2000000 \
  --output /path/to/new-seed.sqlite
```

Record the printed SHA-256 independently. The builder refuses overwrites,
limits rows, checks inputs before and after, excludes unavailable outcomes
and binds metadata to the candidate, configuration and timezones. It supports
development cutoffs only through 1 October 2023, **not** a January 2024
production bootstrap. For a separately authorized full Q4 evaluation, the
following evaluates all three months; the seed provides prior history before
October, not an October-only validation:

```sh
python -m scripts.training.operational_q4 \
  --candidate models/operational-release \
  --trusted-report-sha256 87919eb3e2f2b63329698b2c5589603a7e4ea2cf9568923b1c01cb48ff59dae0 \
  --airport-timezones models/operational-release/airport_timezones.csv \
  --data /path/to/2023-10.zip /path/to/2023-11.zip /path/to/2023-12.zip \
  --dvc-pointer data/raw/bts_q4.dvc --output /path/to/new-q4-results \
  --max-source-rows 3000000 --max-history-rows 1000000 \
  --history-seed /path/to/new-seed.sqlite --history-seed-sha256 VERIFIED_SEED_SHA256
```

Replace paths and the seed hash with independently verified values. With
`--dvc-pointer`, the Q4 archives must belong to its clean local DVC target.
Alternatively replace that option with `--trusted-data-manifest /path/to/manifest.json
--trusted-data-manifest-sha256 VERIFIED_MANIFEST_SHA256` for a no-DVC
evaluation. The trusted manifest contains exactly three independently hashed
files, for example:

```json
{
  "version": 1,
  "archives": {
    "2023-10": {"filename": "october.zip", "sha256": "OCTOBER_SHA256"},
    "2023-11": {"filename": "november.zip", "sha256": "NOVEMBER_SHA256"},
    "2023-12": {"filename": "december.zip", "sha256": "DECEMBER_SHA256"}
  }
}
```

Replace the placeholder digests with real lowercase SHA-256 values and review
the manifest hash independently; computing a hash from untrusted files alone
does not establish their authenticity. The
[direct Q4 workflow](.github/workflows/6_operational_direct_q4.yml) uses this
method and the reviewed Git candidate; it requires separately provisioned
input, seed, manifest and results paths on the runner. It has not been run
or commissioned. On success it uploads the aggregate report and an evidence
record binding its checksum to the source tree, run, candidate, manifest and
seed; these records are not yet connected to Delivery. The row limits are
explicit examples, not measured capacity
recommendations; the existing 480-minute timeout may be insufficient with
populated history. Evaluation is inference-only and Q4 is not pristine.
The DVC-backed release order is complete verified Q4, then Delivery and
Staging, then a reviewed promotion to `main` for Deployment. Those workflow
jobs are integrated locally but have not been commissioned or run.

After a completed full Q4 run, the DVC workflow also exports a January
history seed from the already-recorded callbacks. To perform the same
export from a verified local result:

```sh
python -m scripts.training.q4_history_seed \
  --candidate models/operational-cascade \
  --trusted-report-sha256 87919eb3e2f2b63329698b2c5589603a7e4ea2cf9568923b1c01cb48ff59dae0 \
  --q4-report /path/to/q4-results/report.json \
  --q4-database /path/to/q4-results/monitor.sqlite \
  --max-history-rows 1000000 --output /path/to/january-seed.sqlite
```

Only callbacks available before 2024-01-01 UTC and arrivals within the
preceding 30 days are included. Availability is simulated; this is a
January 2024 replay seed, not recent history for current flights. The
export verifies the candidate and the report-bound database and refuses
partial Q4 reports. The full workflow and handoff remain untested.

To supply a seed to the direct serving template, layer
[`compose.seed.yaml`](deploy/operational/compose.seed.yaml) over
[`compose.yaml`](deploy/operational/compose.yaml), set the seed file and
independently checked hash, and retain the original persistent state:

```sh
docker compose -f deploy/operational/compose.yaml \
  -f deploy/operational/compose.seed.yaml config
```

The seed is mounted read-only and rechecked during history lookup; a state
database bound to it cannot silently start without it or with another seed.
This extra hashing has not been performance-qualified. Create a fresh image
from the allowlisted context after source changes; the previous image archive
does not contain this adapter. Configuration validation does not deploy.

### Direct operational architecture and monitoring boundary

```mermaid
flowchart LR
  C[Batch caller] --> A[Operational API and frozen cascade]
  M[Verified candidate and timezone mapping] --> A
  S[Optional verified history seed] --> A
  A --> D[Persistent prediction and callback database]
  C -->|Delayed labels and outcomes| A
  D -->|Operational-mode shipper, separately configured| V[Central monitoring]
  A -->|Authenticated process metrics| P[Metrics scraper]
```

The API assembles features from schedules, eligible past seed rows and
received callbacks; it does not invent monitoring predictions for the seed.
The optional shipper and central monitoring connection still require
commissioning, retention/recovery safeguards and validation on the target
hosts. The older release chain and its architecture below are not an
operational-cascade deployment.

## Feature exploration, training and VM testing

The current notebook performs descriptive, training-only feature analysis;
the separate training CLI selects encoding and imbalance recipes on 2022
flights and validates finalists on January–September 2023. The earlier
frozen-release design carries predictors and configurations to VM
evaluation, MLflow and staging/production. Those intended steps do not
imply that Delivery is enabled or that the operational cascade has
completed them. Prior work examined Q4, so it is not untouched.

Start with [the compact experiment](configs/training/compact.json), [the notebook](notebooks/01_flight_feature_analysis.ipynb) and [the compact-search guide](docs/model-development/COMPACT_SEARCH.md). The CLI's compact study keeps all predictor quantities, compares **48 encoding recipes × three imbalance policies** for forest, XGBoost and LightGBM on two chronological 2022 windows, then searches a small grid for the best two pairs per family. Its base workload is **975 fits**, including five final seed refits per model; GPU-first execution admits **1,625 attempts** including possible CPU retries. DVC inputs are the CLI default, with an explicit local-data override. The current notebook reports descriptive statistics; it does not fit PCA/LDA or predictive models. Frozen release files are unchanged until a matching export is reviewed.

**Completed mixed-feature study (7 December):** [temporal-large.json](configs/training/temporal-large.json)
extends the compact protocol to four expanding 2022 windows, all three policies
for LightGBM/CatBoost/ExtraTrees and natural external input for internally
Balanced RF, with three encoding-diverse finalists per family. It adds five-seed learning
curves at **50k/100k/200k** nominal training rows; **200k is designated for export
in advance**. Base workload: **2,364 fits**, plus 60 validation evaluations;
GPU-first execution admits **3,738 attempts**, including possible CPU retries.
The user-run experiment completed **2,352 actual fits and 60 final validation
evaluations in 1h22m20.68s**, using original local data by explicit decision,
not DVC lineage. LightGBM leads the 200k five-seed mean macro-F1 (**0.386315**);
severe precision remains only **12.22–12.67%**. All four selected artifacts
are verified locally, not deployed.
See [the full report, all sizes/seeds and provenance](docs/model-development/experiments/2026-12-07-four-models/REPORT.md)
and [the rationale, safeguards and run instructions](docs/model-development/TEMPORAL_LARGE_SEARCH.md).
The original three-family user-run study has verified local results: all 45 final fits/evaluations
are saved and both bundles pass verification after an authorized aggregate-only
export repair, without retraining. See [results and repair provenance](docs/model-development/TEMPORAL_LARGE_SEARCH.md#completed-local-results-and-export-repair).
The current descriptive notebook and all earlier study artifacts remain preserved.

**Generic protocols:** the engines now use configured model families, compatible
training policies, windows, seeds, shortlists and grid/learning-curve sizes.
The opt-in [six-model configuration](configs/training/generic-six-models.json)
adds native-categorical CatBoost, ExtraTrees and internally Balanced Random
Forest. Those three additions have now been tested against LightGBM in the
completed four-model temporal study. The six-model preset itself has not been
run; adapter support is distinct from measured model quality and release
adoption. See [configuration rules and compatibility](docs/model-development/GENERIC_PROTOCOLS.md).

**Earlier paired historical-feature study, 9 December:**
Both fixed-recipe LightGBM arms finished: **38 journaled classifier fits and
30 validation evaluations in 94m13.84s**, all study fits on GPU without fallback.
At the predesignated 200k size, five-seed mean macro-F1 changes
**0.380738 → 0.382592**; severe precision **12.42% → 12.76%**, severe recall
**42.38% → 47.55%**, and accuracy **53.31% → 51.99%**. Physical-flight
populations and complete bundles were independently verified. History took
2.39× baseline wall time, and ~87% of severe alerts remain false.
**Recommendation, not an approved release decision: do not promote on this
small gain alone; pause additional history-store production build-out.**
See [the full paired report, all sizes/seeds, cost and coverage limits](docs/model-development/experiments/2026-12-09-paired-history/REPORT.md).
These are fresh time-aware paired arms, not a causal comparison with the
legacy mixed-study score. Q4 remains excluded; 2023 is reused validation.
At that study's completion, released weights/defaults were unchanged and no deployment or publication had occurred. Later local operational work is described above.

**Completed fixed categorical study, 8 December:**
[`temporal-categorical.json`](configs/training/temporal-categorical.json)
fixes categorical calendar components and departure/arrival hour/minute,
keeps distance/duration numeric, and skips feature/encoding screening.
The same four models use their previously selected imbalance policies and
**128 hyperparameter settings each**, retaining catalog baselines.
The four chronological windows and five-seed 50k/100k/200k learning curves
remain unchanged. Planned cap: **2,124 base fits /3,186 GPU-first attempts**,
including 60 final refits/evaluations, with no runtime promise. Existing
`compact.json` and `temporal-large.json` still perform feature-encoding search.
See [grid values, input-comparability caveats and dry-run](docs/model-development/TEMPORAL_LARGE_SEARCH.md#fixed-categorical-hyperparameter-follow-up--8-december-2026).
The first attempt stopped after 1,546 completed fold tasks when a native CatBoost
CUDA out-of-memory crash broke the worker pool. That interrupted output remains
preserved. The authorized **fresh run completed 2,112 classifier fits and 60
final validation evaluations in 1h19m39.53s journal elapsed**, excluding the failed
attempt and recovery work. Twelve equivalent search tasks were reused.
GPU fit/probe subprocesses exit between fits; CatBoost uses pinned-host
categorical storage and a 0.4 GPU-memory fraction, with audited bounded CPU retry
if a GPU child exits abnormally. All final booster fits recorded GPU execution
without fallback. This is measured completion, not a guarantee against future
OOMs; worker startup and host transfers add overhead.

### Categorical follow-up compared with mixed-feature search

**200k training size, five-seed validation means** (not selected-seed scores).
Both studies used the **same 21 original ZIP byte identities and the identical
natural 10,000-flight January–September 2023 validation sample**, verified by
saved hashes. Newly fitted models produced fresh predictions and scores;
"reused validation" means the population, not copied metrics.

| Model | Mixed-search macro-F1 | Categorical macro-F1 | Absolute change |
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

Only Balanced RF improved macro-F1; **the previous mixed-search LightGBM remains
the best 200k mean across these studies**. CatBoost traded precision/accuracy
for more severe recall. Severe precision remains **11.89–12.41%** in the new
study (roughly 88% of severe predictions are false severe alerts), against 7.55%
severe prevalence. This follow-up did not resolve that limitation.

Learning curves are not uniformly increasing: categorical ExtraTrees' 100k
macro-F1 is 0.383044 versus 0.380618 at 200k; export still uses the **predesignated
200k**, not a retrospectively chosen size. Categorical selected seeds are
LightGBM44/CatBoost44/ExtraTrees44/BalancedRF46. CatBoost's balanced nominal
200k sample contains 199,998 unique rows; other families use 200,000.

**Interpretation:** fixed encodings, broader hyperparameter grids, fixed prior
policies and execution settings changed together, so gains/losses cannot be
attributed solely to categorical encoding. Seed variation is not temporal/data
uncertainty. Repeated 2023 inspection and seed selection are model-selection
evidence, not independent final testing; local Q4 remains excluded.
See the [completed follow-up report, all sizes/seeds, comparison CSV and provenance](docs/model-development/experiments/2026-12-08-categorical/REPORT.md).

**Frozen models remain preserved:** both the previous mixed and new categorical
studies retain verified full 20-member and selected-only four-model bundles,
plus 40 smaller-size diagnostics each. The originals remain local under ignored
`artifacts/`; exports are not automatically adopted by Delivery. The previous selected bundle
is **113.03 MiB total**, largest blob **73.69 MiB**; the categorical selected
bundle is **293.68 MiB**, largest blob **260.70 MiB**, above ordinary GitHub's
100 MiB per-file limit. Delivery currently uses `lfs: false`, so LFS is not a
drop-in solution. The **mixed-feature bundle is now explicitly prepared for
review under `configs/finalists/`**, replacing the legacy logistic/tree default;
the categorical bundle is not selected for release. See the release table below.
Commit/push approval and successful CI/Delivery remain separate evidence; local
adoption alone is not publication, VM transfer or deployment.

### Earlier frozen mixed-feature release prepared for CI and Delivery

At José Nuno Monsanto's request on **8 December**, the default reviewed bundle
now contains **only these four frozen predictors from the 7 December study**:

| Model | Validation-selected seed | Predictor bytes |
| --- | ---: | ---: |
| LightGBM | 42 | 1,111,390 |
| CatBoost | 44 | 297,997 |
| ExtraTrees | 45 | 39,848,161 |
| Balanced RF | 46 | 77,266,349 |

The [default manifest](configs/finalists/manifest.json) is `selected_only` with
`best_validation` seed policy. Its embedded experiment is the completed mixed
study, **not the newer categorical preset**. The matching
[experiment](configs/finalists/experiment.json),
[selection audit](configs/finalists/selection.json) and
[all-seed validation audit](configs/finalists/validation.json) accompany exactly
four checksum-addressed blobs. All 20 export-size member records remain in the
audits, but only the four selected weights are shipped. No retraining or
retrospective Q4 seed selection occurs. Legacy logistic/tree weights are removed
from the current release directory and remain recoverable in earlier Git commits;
the completed study outputs are unchanged.

This describes the earlier frozen-release configuration, not the current
operational candidate. The earlier Delivery job is disabled locally; the
separate operational job is described above. Local preflight and CPU prediction smoke checks do
not prove a remote run or deployment succeeded.

## Contents

- [Production access for evaluation](#production-access-for-evaluation)
- [Project baseline](#project-baseline)
- [How the study evolved](#how-the-feature-and-model-study-evolved)
- [Completed compact study](#completed-compact-study--6-december-2026)
- [Completed four-model temporal study](#completed-four-model-temporal-study--7-december-2026)
- [Infrastructure and deployment](#infrastructure-and-deployment)
- [Earlier frozen-model Python execution flow](#earlier-frozen-model-python-execution-flow)
- [Docker images and deployed artifacts](#docker-images-and-deployed-artifacts)
- [Current state and evidence](#current-state-and-evidence)
- [Architecture and file ownership](#architecture-and-file-ownership)
- [Local setup](#local-setup)
- [Data, labels and legal predictors](#data-labels-and-legal-predictors)
- [DVC data versioning and pipeline lineage](#dvc-data-versioning-and-pipeline-lineage)
- [Notebook execution and exports](#notebook-execution-and-exports)
- [Configuring models, features and seeds](#configuring-models-features-and-seeds)
- [Earlier frozen-family training, ranking and final model](#earlier-frozen-family-training-ranking-and-final-model)
- [Pipeline, configurations, variables and data splits](#pipeline-configurations-variables-and-data-splits)
- [Serving and the batch API](#serving-and-the-batch-api)
- [MLflow and release workflows](#mlflow-and-release-workflows)
- [Monitoring](#monitoring)
- [Validation and troubleshooting](#validation-and-troubleshooting)
- [Documentation organization](#documentation-organization)
- [AI-assisted development and shared context](#ai-assisted-development-and-shared-context)

## Production access for evaluation

**Last reported production address: `10.17.0.162` (VM2, `laia-prod`),
30 November 2026.** This supersedes `10.17.0.230` following the
[recorded IP incident and recovery](docs/monitoring/6_MONITORING_WORK_SUMMARY_PT.md).
Connect from the university network or its VPN; this private IP is not
publicly Internet-routable. No new connectivity check was made for this update.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | [http://10.17.0.162/health](http://10.17.0.162/health) | Model and enabled monitoring-storage readiness |
| GET | [http://10.17.0.162/openapi.json](http://10.17.0.162/openapi.json) | Machine-readable contract for the loaded model |
| POST | [http://10.17.0.162/classify](http://10.17.0.162/classify) | Ordered batch classification |
| POST | [http://10.17.0.162/labels](http://10.17.0.162/labels) | Evaluator outcome callback after the leaderboard-enabled release |

`/classify` requires a POST client; opening its link in a browser sends GET.
The application has no homepage or Swagger UI route. Example request:

```bash
curl --fail-with-body http://10.17.0.162/classify \
  -H 'Content-Type: application/json' \
  -d '{"instances":[{"FL_DATE":"2023-03-15","OP_UNIQUE_CARRIER":"AA","ORIGIN":"JFK","DEST":"LAX","CRS_DEP_TIME":800,"CRS_ARR_TIME":1050,"CRS_ELAPSED_TIME":350,"DISTANCE":2475}]}'
```

The current source accepts up to 2,000 instances and 8 MiB per request. `request_id`
and `mode` are optional, and other top-level fields are ignored. The ordered response
has shape `{"classifications":["on_time"]}`. Invalid rows receive `on_time` in their
original positions. Use the deployed OpenAPI document for the active contract.
Real requests enter the production prediction ledger when monitoring is enabled.
The separate HTTPS `/metrics` route is restricted to monitoring hosts and requires
a read token; it is not an evaluator endpoint.

**Deployment boundary:** the local default now includes scheduled arrival. The
previously checked production model still exposed seven inputs; it must be
retrained, registered, packaged and promoted before that API changes. Its loaded
OpenAPI contract remains the authority for requests.

Verification on **8 November 2026**: a direct `GET /health` returned HTTP 200,
`ready: true` and `monitoring_ready: true`. The OpenAPI and classification routes
are defined in the serving source; this documentation review did not send a
production prediction. That inspection's successful deployment was
[Deployment attempt 2](https://github.com/LAIA-Project/LAIA/actions/runs/42489530308/attempts/2),
completed at 16:09 UTC. The supplied monitoring history subsequently records
the 25 November v4 release and 30 November repair/leaderboard sandbox success;
those are attributed historical records, not a fresh inspection here.
Later local training runs are not evidence of a newer deployment.

## Project baseline

The historical release configuration in `configs/training/notebook.json` compares logistic regression and a decision tree: 24 complete recipes × five seeds × five chronological folds, plus ten final fits, gives **610 fits**. It remains available for compatibility with the earlier frozen release. The compact CLI configuration compares forest, XGBoost and LightGBM; the completed temporal study compares LightGBM, CatBoost, ExtraTrees and Balanced RF. Source and configuration changes do not replace deployed artifacts automatically.

## How the feature and model study evolved

1. **Flight baseline and exploratory notebook.** We established the three arrival-delay labels, pre-departure input contract, chronological 2022 development / January–September 2023 validation / Q4 VM boundary, and a categorical/robust baseline. Earlier notebooks compared date/clock encodings and representations: the documented October study had 72 configurations; November studies used 36 encoding/scaling candidates, chronological folds, conditional ablations and a later 10,000-row/five-seed repeat. Small margins and large fold variability prevented treating the exploratory ranking as proof of the best recipe. The [baseline study](docs/feature-engineering/7_BASELINE_FEATURE_STUDY.md) and [five-seed report](docs/feature-engineering/8_FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md) retain their actual results and limitations. Some historical Q4 analysis predates this study; those observations are not a pristine encoding-selection dataset.

2. **Ranked top-k source selection and the larger ablation ambition.** The old method ranked eight raw-source groups using fold-local association/stability evidence and tested ranked prefixes, top-1 through top-8, jointly with model settings. It could miss useful interactions between individually weak variables. Eight prefixes alone are not computationally infeasible; the expensive part was multiplying recipes, folds, seeds and inner parameter searches. The subsequent attempt to cover all derived-feature combinations was much larger: 28 encoding candidates yielded **591,871 compatible nonempty subsets**, crossed with none/PCA/LDA alternatives, model settings and seeds. The [joint-search design](docs/model-development/DERIVED_FEATURE_ABLATIONS.md) removed repeated nested grids; caching, resumability and bounded parallel/GPU support followed. Even then, conditional measured-throughput extrapolations put the complete study in years, with excessive report/catalog memory. We did not run that full exhaustive study. Top-k scoring was retired from the notebook; violin plots, Kruskal–Wallis H, Cramér’s V, Spearman correlation, encoding and subgroup analysis remain descriptive evidence.

3. **Bounded derived-feature/PCA/LDA study.** The [staged implementation](docs/model-development/STAGED_SEARCH.md) sampled 500 subset/projection pairs per family, screened on 2,000 rows, promoted survivors to three chronological folds on a 10,000-row reservoir, tuned parameters, tried local changes and confirmed candidates before five final seeds. The completed [21-archive run](docs/model-development/experiments/2026-12-06-staged/REPORT.md) made **4,200 fits in 31m 10s**, with peak summed RSS **2.81 GiB**. It retained 15 models and exported three local VM candidates; it was not exhaustive over all subsets or trained on all raw flights.

4. **Why those candidates were held locally.** [Exact frozen-model diagnostics](docs/model-development/experiments/2026-12-06-staged/ANALYSIS.md) reproduced selected validation macro-F1 of **0.3417 / 0.3363 / 0.3370** for RF/XGBoost/LightGBM, with severe recall only **4.11% / 3.58% / 3.71%**. Training macro-F1 was **0.9998 / 0.6825 / 0.7157**, showing end-to-end overfitting. All winners used LDA-all, reducing **680 / 353 / 394 encoded columns to two axes**. No unprojected recipe survived initial promotion; all 15 tuning parents were LDA-all. A few late unprojected rechecks inherited parameters tuned under LDA, so they were not a fair separately tuned comparison. The initial screen actually fitted only 996 flights, including **69 severe examples**; final training had only **733 severe examples** and no class weighting. About 88–89% of severe validation flights were called on time. Small minority support, unweighted learning, high capacity and representation/search concentration are plausible contributors; the measurements do **not** isolate imbalance as the sole cause or prove that PCA/LDA are intrinsically unsuitable.

5. **Current compact design: retain information, compare encodings and imbalance policies.** We now retain carrier, origin, destination, duration, distance, calendar components and both scheduled clocks in every candidate. We compare **48 grouped encoding recipes** (three calendar styles × four departure-clock styles × four arrival-clock styles), with **natural/unweighted, natural/class-weighted and unique class-balanced/unweighted** training. Two fixed 2022 seasonal windows fit up to **10,000 actual training rows each**, with natural holdouts. The top two encoding/policy pairs per family get eight regularization settings. One winner per family is refitted for seeds 42–46 on at most **50,000** eligible 2022 records (49,998 for exact three-class balance), then evaluated on one natural 2023 validation sample. Total cap: **975 CPU fits**, plus 15 validation inference evaluations. This trades mixed-encoding/seasonal coverage for speed; it is not an exhaustive or globally optimal search.

6. **Broader temporal evidence and a larger-sample learning curve.** Following
   the completed compact results, José Nuno Monsanto authorized the
   [all-policy temporal-large study](docs/model-development/TEMPORAL_LARGE_SEARCH.md).
   Four expanding 2022 windows replace two seasonal windows only in this new
   opt-in preset; per-window caps remain 10k training/5k natural holdout.
   Three distinct encoding recipes per family advance with their screened
   policies to eight-setting grids; screened baselines remain eligible.
   Freeze recipes on 2022 scores, then compare 50k/100k/200k nominal training
   sizes with five seeds each. This tests temporal robustness, bounded
   encoding–parameter interactions and data-growth sensitivity separately from
   choosing an operating threshold. It does not prove optimal encodings, remove
   overfitting or guarantee improved severe precision.

7. **Completed temporal studies and three additional model families.** The
   first three-family temporal run established LightGBM's 200k five-seed
   mean macro-F1 of 0.386313. We then compared that incumbent procedure with
   native-categorical CatBoost, randomized-threshold ExtraTrees and internally
   class-balanced RF under the same four-window/three-size protocol.
   The [completed four-model report](docs/model-development/experiments/2026-12-07-four-models/REPORT.md)
   records all 60 final evaluations, actual encodings/policies, GPU/CPU usage
   and artifact provenance. LightGBM's mean remains 0.386315; none of the new
   families materially resolves the false-severe-alert problem. ExtraTrees
   has the highest individual selected-seed score, a different comparison
   basis from the five-seed mean. No model is approved for release here.

**Why year and projections were excluded from compact search.** Year is constant in 2022 training, so it cannot learn a predictive year effect for 2023; it was already absent from the active derived-ablation catalog, although legacy profiles include it. Its removal is justified by the training domain, not by an isolated measured score gain. We retain `FL_DATE` for chronology and derivation. PCA/LDA were removed from compact search to preserve the original encoded information and avoid the observed early concentration/two-axis bottleneck. PCA did not win the previous study; that is not proof that it is always harmful. Earlier experiments evaluated projections, but the current descriptive notebook does not fit them. Class-balanced and weighted fits are evaluated empirically rather than assumed to cure overfitting; validation/test retain real prevalence, and actual supports, matrices and probability metrics are saved.

The compact implementation is locally testable and resumable; **the first full compact BTS run has now completed (results below)**. The earlier 45–90 minute three-policy allowance was a planning estimate; the observed completed journal interval was 27m46s. Existing baseline, exhaustive and staged configurations/results remain historical references. See [the executable protocol, grid values, fit accounting and handoff](docs/model-development/COMPACT_SEARCH.md).

## Completed compact study — 6 December 2026

The user-run compact experiment completed and both the full and selected-only bundles passed contract/hash verification. These are **means over five final seeds on the same naturally imbalanced 10,000-flight 2023 validation sample** (7,793 on-time, 1,452 moderate, 755 severe):

| Model | Staged → compact macro-F1 | Absolute gain | Staged → compact severe recall | Gain (percentage points) |
| --- | ---: | ---: | ---: | ---: |
| forest | 0.3399 → 0.3704 | +0.0305 | 4.03% → 49.22% | +45.19 |
| xgboost | 0.3363 → 0.3794 | +0.0431 | 3.58% → 40.66% | +37.09 |
| lightgbm | 0.3370 → 0.3741 | +0.0371 | 3.71% → 39.07% | +35.36 |

**Actual selected candidates:** RF seed 43 scores 0.371433 macro-F1 / 49.01% severe recall; XGBoost seed 42 scores 0.379397 / 40.66%; LightGBM seed 42 scores 0.374122 / 39.07%. RF uses unique class-balanced training (49,998 rows, 16,666/class); the boosters use fold-local class weighting on 50,000 natural rows (3,464 severe). All predictor quantities are retained without PCA/LDA. XGBoost leads macro-F1; RF leads severe recall. All 15 artifacts are retained locally and exactly three frozen candidates are available for VM review.

**The trade-off matters:** selected severe precision remains 11.69–12.06%, so approximately 88% of severe alerts are not severe. Overall accuracy fell from 73.04–74.38% to 50.77–52.72%; any-delay recall rose to 62.89–67.65% while any-delay precision stayed near 29–30%. Severe average precision improved from ~0.094–0.099 to ~0.132 (prevalence 0.0755), showing some ranking improvement, but discrimination/calibration are still limited. This is improved minority detection, not an approved production operating point or proof that overfitting is eliminated.

The ledger records **975 fits**, 15 validation inference evaluations and **27m46s journal elapsed**, versus 4,200 fits and 31m08s previous journal elapsed (old external wall monitor 31m10s). Thus fit count fell 76.8% but observed journal time only 10.8%; archive scanning, larger final samples and other overhead remain. No compact peak-RSS measurement was collected. The earlier 45–90min allowance was a planning estimate, not the measured result.

Archive contents, validation sampler/seed/cap, feature contract and library versions match. Predictor sets, projections, training populations, weighting, windows and regularization changed together, so gains cannot be attributed to removing LDA or handling imbalance alone. Five-seed SD reflects classifier randomness, not data/temporal uncertainty; the boosters' identical seed scores do not establish zero uncertainty. Validation has been inspected repeatedly and selects seed artifacts; Q4 was not evaluated in this comparison. No VM transfer, MLflow publication, commit or push occurred.

See the [completed report and both comparison bases](docs/model-development/experiments/2026-12-06-compact/REPORT.md), [machine-readable comparison](docs/model-development/experiments/2026-12-06-compact/comparison.json) and [all seed scores](docs/model-development/experiments/2026-12-06-compact/per-seed.csv). Source artifacts remain under `artifacts/compact-full-2026-12-06`; the verified transfer directory is `vm-candidates/db48515ba8d48e36d6824b0881114ad6c3756530a6161883a5fbd91e64a0a67f/` within that run. It has not been transferred.

## Completed four-model temporal study — 7 December 2026

The completed study's severe precision of about 12%, modest severe average
precision and limited two-window coverage motivate a better-controlled
investigation—not merely a larger grid. The
[preset](configs/training/temporal-large.json) screens all 48 encodings and
three policies on four expanding windows, tunes three encoding-diverse
finalists/family, then freezes one recipe/family before reading 2023 outcomes.
It keeps the eight-setting regularization grid rather than multiplying many
new dimensions before temporal evidence justifies them.

The current comparison is **LightGBM + CatBoost + ExtraTrees + Balanced RF**.
LightGBM was the latest temporal-study incumbent, not the earlier compact
winner. Only Balanced RF omits external weighted/balanced policies; its own
per-tree balancing remains active.

Base upper bound: **1,920 screening + 384 tuning + 60 final fits = 2,364**.
The completed run performed **1,920 + 372 + 60 = 2,352 actual fits**:
twelve equivalent tuning-fold tasks were reused without dropping candidates.
The current preset tries LightGBM/CatBoost on GPU first and admits **3,738**
attempts including possible CPU retries. ExtraTrees/Balanced RF stay CPU-only;
neither algorithm is replaced. Fallback allowance is not extra search.
The 60 final fits are four families × five seeds × three nominal training sizes
(50k/100k/200k; balanced maxima 49,998/99,999/199,998).
The same natural 10k 2023 validation sample evaluates every size. The 200k
size is prespecified for export: twenty full seed artifacts and four selected
VM candidates; smaller-size models/results remain local diagnostics.
2023 does not choose the training size, encoding or hyperparameters.

### How search differs from final training

**Search chooses the recipe; final training measures that frozen recipe at
larger sample sizes.** For each encoding/policy/parameter candidate, fit four
fresh pipelines: Jan 1–Apr 15 → Apr 16–30, Jan 1–Jul 15 → Jul 16–31,
Jan 1–Oct 15 → Oct 16–31, and Jan 1–Dec 15 → Dec 16–31, all in 2022.
Each fit uses 10,000 natural training rows (9,999 for balanced training) and
5,000 natural holdout rows. Preprocessing and weights learn only from that
fit's training rows. Rank candidates by the **arithmetic mean of the four
holdout macro-F1 scores**, not pooled predictions over the 20,000 holdout rows.

The date ranges expand, but independently sampled search populations are
**not guaranteed to be nested**. Models do not continue from an earlier window.
An earlier holdout date may become eligible training data in a later window;
each fit still trains strictly before its own holdout.

After freezing one recipe per family, use samples from **all of 2022**,
including earlier search-holdout dates. Final rows are nested within policy:
**50k is contained in 100k, which is contained in 200k**. Fit five fresh
pipelines at each size with seeds 42–46, keeping rows fixed across those seeds;
evaluate all 60 on the same natural 10k Jan–Sep 2023 sample. There is no
warm-start from 50k to 100k to 200k, and **no repeat grid search at larger
sizes**. Encodings/policy/parameters remain frozen, so this is a learning
curve for the selected recipe, not proof it is optimal at every size.
See the [step-by-step guide](docs/model-development/TEMPORAL_LARGE_SEARCH.md#how-the-search-fits-run)
and [actual four-model populations and results](docs/model-development/experiments/2026-12-07-four-models/REPORT.md).

Four overlapping temporal folds and five classifier seeds do not provide an
independent final test. The 2023 validation has already informed study redesign;
Q4 remains outside local tuning. This larger-sample study does not introduce
calibration, alert-threshold tuning or new predictors. Any measured comparison
must report severe precision/recall, AP, probability metrics and support as well
as macro-F1, and avoid single-factor causal claims.

### Measured results, encodings and trade-offs

The completed run lasted **4,940.679239 seconds (1h22m20.68s)**, from
22:20:47 to 23:43:07 UTC on 7 December. The prior 90–150 minute/reserve 3 hour
allowance was a planning estimate, not the measurement. It used eight
one-thread search workers and one shared GPU-fit slot. Saved task metadata
records **687 LightGBM OpenCL fits, 675 CatBoost CUDA fits and 990 CPU
forest fits**, with no recorded full-study CPU fallback. The installed
LightGBM build lacked CUDA support but successfully used OpenCL. Final
refits were fresh/sequential. No peak RSS/VRAM or controlled GPU speedup
was measured; the 12 GiB reservation is admission control, not memory telemetry.

Five-seed means at the **prespecified 200k export size**, evaluated on the
same natural 10k 2023 sample as earlier comparisons:

| Family | Macro-F1 ± seed SD | Accuracy | Severe precision | Severe recall | Severe AP | Log loss |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LightGBM | **0.386315 ±0.000003** | 53.740% | **12.670%** | 41.325% | 0.129483 | 1.019905 |
| CatBoost | 0.379646 ±0.001724 | 51.952% | 12.335% | 47.205% | 0.130341 | 1.035039 |
| ExtraTrees | 0.384796 ±0.002190 | **53.996%** | 12.362% | 45.325% | **0.130562** | **1.010719** |
| Balanced RF | 0.377258 ±0.002124 | 51.800% | 12.222% | **48.636%** | 0.129915 | 1.051381 |

This is not a breakthrough over the earlier LightGBM mean 0.386313.
Severe prevalence is 7.55%; roughly 87–88% of severe predictions are false
severe alerts. AP measures ranking, not alert precision, and probability
calibration has not been established. An always-on-time rule would achieve
77.93% accuracy on these rows but zero severe recall; accuracy alone obscures
the minority-detection trade-off.

| Family | Calendar | Departure clock | Arrival clock | Winning training policy |
| --- | --- | --- | --- | --- |
| LightGBM | Numeric | Numeric hour/minute | Cyclic hour/minute | Natural rows, class-weighted |
| CatBoost | Native categorical | Numeric hour/minute | Numeric hour/minute | Unique external class-balanced |
| ExtraTrees | Cyclic | Numeric hour/minute | Cyclic hour/minute | Natural rows, class-weighted |
| Balanced RF | Numeric | Whole cyclic time of day | Cyclic hour/minute | Natural external rows, intrinsic per-tree balancing |

All keep carrier/origin/destination categorical, distance/duration numeric,
all eight predictor sources and training-only robust scaling. CatBoost uses
native category strings; the others use sparse one-hot encoding.
Numeric clocks are separate hour/minute, not raw HHMM. Cyclic clocks use
separate 24/60 periods; whole time-of-day uses 1,440 minutes. Fully categorical
CatBoost date/both-clock recipes were actually screened under all three
policies, but did not make its top-three encoding shortlist. This is bounded
evidence, not proof of a globally optimal encoding/parameter combination.

The frozen parameter choices were LightGBM 100 trees/rate 0.1/31 leaves
(retained baseline); CatBoost 100 iterations/depth 6/rate 0.1/L2=7;
ExtraTrees 100 trees/depth 14/min-leaf 5/max-features 0.5; and Balanced RF
100 trees/depth 12/min-leaf 2/sqrt features (retained baseline, intrinsic
balancing intact). Exact parameters/active features are captured in
[selection-summary.json](docs/model-development/experiments/2026-12-07-four-models/selection-summary.json).

| Family | 50k mean macro-F1 | 100k | 200k |
| --- | ---: | ---: | ---: |
| LightGBM | 0.380250 | 0.381678 | 0.386315 |
| CatBoost | 0.372251 | 0.374983 | 0.379646 |
| ExtraTrees | 0.384590 | **0.386074** | 0.384796 |
| Balanced RF | 0.374431 | 0.376726 | 0.377258 |

ExtraTrees' curve is not monotonic. No encoding/grid search was repeated at
larger sizes, and 2023 did not choose the export size. Balanced actual
samples were 49,998/99,999/199,998, not the nominal caps.

**Exact selected artifacts:** LightGBM seed 42 macro-F1 **0.386320**, CatBoost 44
**0.381771**, ExtraTrees 45 **0.386895**, Balanced RF 46 **0.380122**.
ExtraTrees leads on the selected-single-seed basis while LightGBM leads the
five-seed mean. Selection itself uses 2023, so these are not unbiased test
estimates. The LightGBM selected artifact makes 2,465 severe predictions:
312 true and 2,153 false severe alerts; it misses 443 of 755 severe flights.
The report contains all four confusion matrices and alert counts.

The full export retains 20 members at 200k; 40 smaller-size models remain
diagnostics. The verified four-candidate directory is
`vm-candidates/a096a1c453564ba25de6fbced842a6cdb60d8849f45f983fd0ada648f5997da1/`
within `artifacts/temporal-four-models-2026-12-07`. It totals
**120,217,425 bytes (~114.65 MiB)**; it is not the historical small release
bundle and has not been transferred/adopted. The largest selected blob,
Balanced RF, is 77,266,349 bytes. Review storage and per-file hosting limits
before any separately authorized release change.

**Scientific limits:** 2023 has repeatedly informed study design and selects
seed artifacts; it is iterative validation/model-selection evidence.
Seed SD measures classifier randomness on fixed rows, not temporal/data
uncertainty. Broader windows, more samples and new models do not establish
absence of overfitting. Acceptable alert costs/precision-recall thresholds,
calibration, further predictors and release adoption remain open decisions.
Q4 was not read here; its later family-selection score would also be
selection evidence, not an untouched final test.

See the [report and evidence map](docs/model-development/experiments/2026-12-07-four-models/REPORT.md),
[all 60 seed evaluations](docs/model-development/experiments/2026-12-07-four-models/per-seed.csv),
[all 12 aggregate groups](docs/model-development/experiments/2026-12-07-four-models/learning-curve.csv)
and [machine-readable results/provenance](docs/model-development/experiments/2026-12-07-four-models/results.json).

**Historical measured three-family follow-up (2,061 fits/45 final evaluations):** the user-run output
[temporal-large-2026-12-07](artifacts/temporal-large-2026-12-07) contains all
three sizes and verified full/selected-only bundles. Five-seed 200k macro-F1
is **0.3735 RF / 0.3773 XGBoost / 0.3863 LightGBM**; severe precision remains
**11.66% / 11.96% / 12.67%**. XGBoost's 100k score (0.3801) exceeds its 200k
score, so larger training samples are not uniformly better. Export remains
the predesignated 200k size, not the validation-best size.
See [all sizes and the transparent export repair](docs/model-development/TEMPORAL_LARGE_SEARCH.md#completed-local-results-and-export-repair).
These historical three-family results are distinct from the completed four-model run above.
Its old experiment remains embedded in the manifest; do not resume that output
against the changed current configuration.

```bash
. .venv/bin/activate
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json --dry-run
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json \
  --output artifacts/my-temporal-study
```

The second command requires the verified DVC development snapshot already
restored. For explicit local files or resumption, follow the
[explicit-input CLI and resume instructions](docs/model-development/TEMPORAL_LARGE_SEARCH.md#run-commands).
Use a new output directory; preserve every completed run. The December7
four-model run explicitly used original ZIPs via `--data`, after the requester
deferred DVC restoration for comparability. It claims no DVC lineage.
Successful local completion/verification is not approval for release.

## Infrastructure and deployment

The recorded three-VM allocation is shown below. Resource sizes come from the
[VM inventory](docs/vm/1_VM-configs.md); addresses reflect the latest
[30 November monitoring incident record](docs/monitoring/6_MONITORING_WORK_SUMMARY_PT.md),
not a fresh live hardware, connectivity or database audit.

| Host | Address | Allocation | Documented services and role |
| --- | --- | --- | --- |
| VM1 `laia-dev` | `10.17.0.155` | 6 vCPU, 8 GiB RAM, 50 GB disk | MLflow/model registry and PostgreSQL backing store; separate `flight-training` and `flight-staging` Actions runners; persistent staging API on host loopback port 8001 behind Nginx |
| VM2 `laia-prod` | `10.17.0.162` | 2 vCPU, 4 GiB RAM, 25 GB disk | `flight-production` runner; Nginx port 80 to API port 8000; persistent prediction spool and independent forwarding shipper |
| VM3 `laia-monitor` | `10.17.0.152` | 2 vCPU, 4 GiB RAM, 25 GB disk | Central monitoring ledger, Prometheus, Grafana, Alertmanager, blackbox and private notification receiver; no installed node exporters reported |

Some checked-in Nginx, discovery-target and Grafana overlay templates still
contain the original addresses. Do not equate reported host repairs with
updated repository templates or redeploy those files unchanged; see the
[address/configuration warning](docs/monitoring/3_VM_DEPLOYMENT.md#address-change-and-repository-template-warning).


```mermaid
flowchart TD
    DevData[DVC development snapshot or explicit local archives] --> Local[Local notebook: explore; CLI: search, train, validate]
    Local --> Bundle[Review and adopt frozen bundle in Git]
    Bundle --> PR[PR to develop: self-hosted software and bundle checks]
    PR -->|team review and merge| CI[Develop push: successful VM1 CI]
    CI --> VM1[VM1 Delivery: verify frozen bundle and infer on Q4]
    Q4Data[DVC: October to December 2023] --> VM1
    VM1 --> MLflow[MLflow: all finalists and exact winner version]
    VM1 --> GHCR[GHCR: runtime image by digest]
    GHCR --> Stage[VM1 Staging: identity, smoke and persistent API]
    MLflow --> Stage
    Stage --> Staged[Staged tree artifact and staging alias]
    Staged -->|separately reviewed merge to main| Prod[VM2: exact matching-tree digest rollout]
    Prod --> Spool[VM2 persistent spool and independent shipper]
    Spool -->|authenticated HTTPS| Monitor[VM3: delayed-label monitoring]
    Monitor --> Exports[Labelled exports: separate operator setup]
    Exports -->|manual reviewed data version, no automatic retraining| Rounds[DVC: evaluator rounds]
```

**Architecture evidence boundary:** this diagram describes the earlier
frozen-release workflow design, not the current direct operational route.
The earlier Delivery job is disabled locally, and the diagram is not evidence
of current default-branch workflows or deployed hosts.
The [implemented CI/CD architecture](docs/cicd/2_CICD_SUMMARY.md) is the detailed
source map, including triggers, identities, resources, artifacts and failure
semantics. The original implementation plans remain historical recommendations.

## Earlier frozen-model Python execution flow

This section describes the earlier schedule-only frozen-model route, not
the current operational cascade. The [training CLI](scripts/training/run_experiments.py)
uses `export_finalists` in [local_finalists.py](scripts/training/local_finalists.py).
[Configuration expansion](laia_flights/training/configuration.py) builds
each recipe from the declared sources, encodings, scaler, projection and
classifier. The earlier [contract checker](scripts/training/finalist_contract.py)
and [VM Delivery](scripts/training/frozen_delivery.py) validate and evaluate
those frozen artifacts.

At inference:

```text
Docker CMD -> flight_app.main -> joblib.load(trusted full predictor)
  -> serving.api.create_app(predictor, optional matching config)
  -> POST /classify -> features.normalize_record (each row)
  -> valid rows in batches -> FlightPredictor.predict -> features.feature_rows -> fitted estimator.predict
  -> ordered {"classifications": [...]} with on_time for invalid rows
  -> optional after_request -> MonitoringStore.record_request
```

The loaded feature configuration defines the predictor inputs. Leaderboard request limits and row fallback follow the serving API contract below.

**Opt-in historical serving prototype (9 December):** ordinary models retain
the behavior above. A history-aware model instead requires an explicitly
verified [history context](laia_flights/serving/history.py), activated isolated
live/sandbox stores and `mode: live` or `mode: sandbox`. It resolves complete
flight identity, generates history inputs internally at server receipt time,
and rejects invalid context or requests at/after departure. Required-state
failures return 503; genuinely empty history uses the trained cold-start
features. Readiness checks model/configuration/seed/timezone compatibility.
This is locally tested research integration, not enabled by the ordinary
runtime CLI or approved for deployment; the separate loopback-only research
entrypoint is documented below. Historical BTS replay needs a separate simulation
clock/evaluation contract; it is not silently allowed by this live policy.
See [policies, verification and remaining release gates](docs/feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#opt-in-history-aware-classification--9-december-2026).

**Opt-in recovery (9 December):** the [history replay CLI](scripts/monitoring/history_replay.py)
can run as a separately supervised worker, recovering pending receipts on
start and polling bounded, fair sweeps. It verifies model/history binding
inside writes. Audited remediation preserves the original blocked receipt
and creates an unchanged-label retry available from remediation time; it
cannot force conflicting outcomes or invent identity. No worker/service has
been installed or started. See [commands, evidence and limits](docs/feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#bounded-recovery-and-audited-remediation--9-december-2026).

**Opt-in coordinated backups (9 December):** the same CLI now provides
`backup`, `verify-backup` and `restore-backup`. Capture briefly locks all three
writers together, includes committed WAL data and pending receipts, and checks
integrity, release bindings and cross-database receipt/audit consistency.
Verification/restore require the trusted archive SHA-256. Restore creates only
a new directory and publishes completion metadata last; it never replaces
active databases or switches services. **389 related tests, Ruff and mypy
passed**, including synthetic model/seed/HTTP recovery parity. No real backup
or restore was run. See [policy, commands and remaining operational gates](docs/feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#coordinated-history-backup-and-new-location-restore--9-december-2026).

**Schema lifecycle safeguards (9 December):** store/release admission now checks
required layouts and namespaces, rejecting incompatible schemas without repair
or downgrade. Schema outages remain retryable storage failures, not invalid
labels or deliveries. The read-only `schema-plan` command verifies a pinned
backup and requires a fresh proposed destination. Current versions explicitly
report **no migration needed**; no speculative migration is implemented.
See [approved policy, command and rollback limits](docs/feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#non-destructive-schema-lifecycle-admission--9-december-2026).

**Loopback historical research runtime (9 December):** the separate
[history serving CLI](scripts/monitoring/history_serve.py) requires explicit
research acknowledgement, trusted manifest/seed/timezone pins and already
initialized stores/outbox. It checks release bindings and loads the selected
predictor only from a private checksum-verified copy, then wires historical
prediction and callback ingestion without a background worker. It neither
changes ordinary startup nor removes production/frozen/Delivery guards.
419 related regression tests, final 13-case runtime follow-up, Ruff and mypy
passed; evidence is synthetic and the new CLI's listener was intercepted in tests.
See [command, verification and remaining gates](docs/feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#loopback-only-historical-research-runtime--9-december-2026).

**Research supervision templates (9 December):** optional, uninstalled
[systemd API/replay units](configs/monitoring/systemd/) share one protected,
absolute-path [argument configuration](configs/monitoring/history-research.args.example.json).
The [supervisor entrypoint](scripts/monitoring/history_service.py) checks the
same pinned release/existing stores without loading a predictor or initializing
the outbox. API and bounded recovery run independently; SIGINT/SIGTERM stop
replay between bounded ticks. No service is installed, enabled or started.
These templates retain the research environment and loopback development
server, not production WSGI/image admission. See
[configuration, stop/restart policy and commissioning limits](docs/feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#uninstalled-research-supervisor-templates--9-december-2026).

**Post-backup receipt recovery (9 December):** the existing operator CLI now
supports `capture-receipts` and `reconcile-receipts`. A pinned snapshot of the
surviving monitor is combined with verified older histories in a fresh directory;
missing accepted effects replay before pending labels, at original receipt
availability. Producer/receipt/audit contradictions, storage failures and replay
budget overflow refuse publication. Completion is marked last and never permits
activation or claims to cover receipts newer than the snapshot.
35 targeted tests, Ruff and mypy passed; no operational recovery was run.
See [policy, commands and cutover limits](docs/feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md#pinned-post-backup-receipt-reconciliation--9-december-2026).

## Docker images and deployed artifacts

The earlier Delivery design packages the winning predictor and matching
feature JSON into a runtime-only image, binding release identities for staging
and production checks. Delivery is disabled and this is not the current
operational candidate's direct-bundle path. Production monitoring uses its
separately managed image and persistent spool.

## Current state and evidence

The release path has been exercised locally with synthetic flight records and an isolated MLflow registry. For operational evidence about earlier releases see [project state](docs/memory/PROJECT_STATE.md) and the dated production checks above. The project includes the batch API, delayed-label monitoring and airline/origin reporting. DVC data pointers, Delivery retrieval/lineage and labelled monitoring-export tooling are implemented; their VM commissioning limits are recorded in [the DVC guide](docs/dvc/0_SETUP_AND_USAGE.md#not-done-yet), not inferred from source or local tests.

## Architecture and file ownership

| Path | Responsibility |
| --- | --- |
| `configs/flight_features.json` | Legal input definitions, labels and temporal boundaries |
| `configs/training/*.json` | Local CLI experiment presets, including `compact.json` and `temporal-large.json`; historical release profiles remain available |
| `configs/finalists/` or reviewed path selected by `LAIA_FINALIST_MANIFEST` | Adopted frozen manifest/embedded experiment, selection audits and trusted model blobs; local results are not adopted automatically |
| `notebooks/`, `laia_flights/`, `scripts/training/` | Exploration, local fitting, frozen export, contract checks and VM test entry point |
| `scripts/tracking/`, `scripts/deployment/`, `.github/workflows/` | MLflow, release provenance and deployment |
| `.dvc/`, `data/raw/*.dvc`, `requirements-dvc.txt` | Shared data remote, versioned development/Q4 pointers and separate pinned DVC client |
| `laia_flights/serving/`, `deploy/monitoring/`, `tests/` | Inference service, monitoring and verification |

## Local setup

Prerequisites: repository access, your own GitHub SSH authentication, Python 3.10;
Docker only for container workflows. Open the actual repository root in VS Code.
For a **new** directory/environment:

```bash
git clone --branch develop git@github.com:LAIA-Project/LAIA.git
cd LAIA
git status --short --branch
python3.10 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-flight-dev.txt
python -m pip check
```

Windows activation: `.venv\Scripts\Activate.ps1`. Existing checkouts/environments
must be inspected/preserved, not replaced. Do not copy another project's `.git`.

| Dependency manifest | Use |
| --- | --- |
| [requirements.txt](requirements.txt) | Pinned inference/model CPU runtime |
| [requirements-experiments.txt](requirements-experiments.txt) | Runtime plus training schema dependency |
| [requirements-dev.txt](requirements-dev.txt) | Software test/lint/type/schema tools |
| [requirements-flight-dev.txt](requirements-flight-dev.txt) | Full development/notebook dependencies |
| [requirements-tracking.txt](requirements-tracking.txt) | Optional MLflow SDK; install for explicit tracking |
| [requirements-monitoring.txt](requirements-monitoring.txt) | Monitoring service runtime |
| [requirements-dvc.txt](requirements-dvc.txt) | DVC 3.67.1 with SSH support for data operators; not a serving dependency |

Serving remains CPU-based. Active compact, temporal-large and generic-six-model
studies use GPU-first capability checks for XGBoost/LightGBM/CatBoost and CPU
fallback when the accelerator is unavailable. Execution policy owns device
settings; model-level device overrides remain restricted.
Linux XGBoost/LightGBM native dependencies include `libgomp1` in supplied images.
MLflow clients are not required by serving.

## Data, labels and legal predictors

Assignment source: [flight MLOps assignment](docs/assignment/mlops_project_flight.v1.1.pdf).
Develop on eligible BTS 2022-2023 completed flights using only information known
before scheduled departure. Labels from arrival delay are:

| Label | Arrival delay |
| --- | --- |
| `on_time` | <15 minutes |
| `moderate_delay` | >=15 and <60 minutes |
| `severe_delay` | >=60 minutes |

Cancelled/diverted/unusable-label rows are excluded with counts.
Model predictors must not include actual departure/arrival/delay causes or
unverified aircraft assignment.

| Cleared source | Meaning |
| --- | --- |
| `FL_DATE` | Published date; month/day-of-month/day-of-week, optional ordinal trend |
| `OP_UNIQUE_CARRIER` | Scheduled carrier identity |
| `ORIGIN`, `DEST` | Scheduled airports, nominal categories |
| `CRS_DEP_TIME` | Origin-local scheduled HHMM departure |
| `CRS_ARR_TIME` | Destination-local **scheduled** HHMM arrival |
| `CRS_ELAPSED_TIME` | Scheduled duration in minutes |
| `DISTANCE` | Route miles |

For legacy source-group comparisons, list raw inputs in `features.source_sets`.
For exhaustive feature-level ablations, use `features.derived_ablation` with no
source sets or raw exclusions. Candidate features are derived first; compatible
subsets keep at most one encoding of each quantity. Each fitted pipeline carries
its exact selected feature definitions and learned transformations.

To compare candidates fairly, development sampling and Q4 evaluation use a
shared population with valid inputs for all eight groups. Flights with missing
or invalid scheduled-arrival times are therefore excluded even if a candidate
does not use arrival as a predictor; these exclusions are recorded in the
population counts.

Scheduled departure and arrival times use their respective airports' local
clocks. Use the published `CRS_ELAPSED_TIME` for flight duration rather than
subtracting those clock times.

For the existing versioned development dataset, use DVC as described below.
The downloader remains the acquisition tool for new official BTS files:

```bash
python -m scripts.data.download_bts --output data/raw/bts --workers 2
```

The downloader's default fetches the 21 development months, January 2022 through
September 2023. It discovers official links, verifies archive/schema/partition
and stored hashes, retains ZIPs/full columns and writes a local manifest.
The local operational Q4 workflow does **not** download Q4 from the website:
it restores the reviewed DVC version before Delivery. Raw data and generated artifacts stay out of Git; DVC
pointers/configuration are tracked. See
[data and training](docs/usage/2_FEATURES_AND_TRAINING.md).

## DVC data versioning and pipeline lineage

The DVC implementation arrived through PR #42, incorporated into this branch
by merge `c31cce1`. **Git versions the pointers; DVC stores the dataset bytes;
MLflow tracks model results and the winning model version.** This does not add
automatic retraining or replace the reviewed frozen-model handoff.

- [Development pointer](data/raw/bts.dvc): 21 monthly archives,
  January 2022 through September 2023, plus their manifest.
- [Q4 pointer](data/raw/bts_q4.dvc): three October-December 2023 archives
  plus their manifest, kept separate for VM no-fit evaluation, not cascade selection.
- [Operational candidate pointer](models/operational-cascade.dvc): the
  selected cascade bundle; its DVC objects were published to VM1, while this
  pointer remains untracked locally.
- Evaluator rounds: the export tooling is implemented, but `data/rounds.dvc`
  is created only when the first reviewed export is versioned; it is not
  currently checked in.

The shared remote `vm1` is defined in [.dvc/config](.dvc/config); the current
configured SSH destination is `10.17.0.155:/srv/laia/dvc-store`.
This is configuration, not a fresh connectivity check; do not substitute an
older VM inventory address without confirming the actual store. With approved
network/VPN and SSH access, install/configure the separate client in your
environment:

```bash
python -m pip install -r requirements-dvc.txt
dvc remote modify --local vm1 user <your-vm-user>
dvc remote modify --local vm1 keyfile <path-to-your-private-key>
dvc pull data/raw/bts.dvc
dvc status
```

User/key settings belong only in ignored `.dvc/config.local`; never commit
credentials. Pull the development pointer explicitly for local studies:
plain `dvc pull` also restores Q4. DVC separation helps input selection but
does not replace the training loader's chronological/leakage checks.

**Integrated local search/training/validation:** after installing the optional
DVC requirements, the training CLI defaults to verifying and using that reviewed
development snapshot:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json \
  --output artifacts/my-temporal-dvc-study
```

There is no implicit fetch: add `--dvc-pull` only to explicitly restore the
development output first. Missing/modified pointer, manifest or archive bytes
stop the run. `data_provenance` binds the DVC version and checksums to resume
identity and full/selected-only exports; CI/Delivery verify the portable record
without fetching development data. Existing explicit `--data` remains
supported as an explicit non-DVC override; `--dvc-data` remains an optional
compatibility spelling of the default. The descriptive notebook has its own
manifest/input controls and does not export training DVC lineage.
No default input mode triggers a restore. `--dry-run` never pulls or reads archives.
See [local DVC mode and resume rules](docs/dvc/0_SETUP_AND_USAGE.md#local-searchtrainingvalidation-input-mode).

**DVC is optional for local search + training + validation**, even though it
is the training CLI default. Choose the source deliberately:

| Input choice | How | Restore/network | Evidence |
| --- | --- | --- | --- |
| Reviewed DVC snapshot already present | Omit `--data`; optional `--dvc-data` | No implicit pull | Strict pointer/manifest/21archive checks and portable DVC lineage |
| Explicit DVC restoration | Add `--dvc-pull` | Explicit remote read; may replace local bytes | Same checks/lineage after successful pull |
| Original/local archives | Supply `--data` | No DVC invocation/pull | Exact archive identities, **no DVC provenance** |
| Descriptive notebook inputs | Use its manifest or `LAIA_NOTEBOOK_INPUTS` JSON list | No automatic restore | Training-period feature evidence, not a model search or DVC training lineage |
| Planning only | `--dry-run` | No DVC command/archive read/network | Validates configuration and budget, not data availability |

For example, the original development-only local ZIPs can be supplied without
DVC, using a fresh output directory:

```bash
python -m scripts.training.run_experiments \
  --experiment configs/training/temporal-large.json \
  --data data/raw/bts/*2022_*.zip data/raw/bts/*2023_[1-9].zip \
  --output artifacts/my-temporal-local-study
```

Verify those paths against your manifest; do not broaden them to Q4.
`--data` conflicts with `--dvc-data`/`--dvc-pull`. Legacy noncheckpointed
protocols require explicit files. Resume requires the original input mode,
archive/source/runtime identities and output; switching modes/version requires
a new directory, not weakening checks.

**Recorded December 7 evidence:** an isolated empty-cache DVC test successfully
downloaded and strictly verified all 21 ZIPs plus manifest in 146.70 seconds
(587,765,209 bytes; directory MD5 `9e4ee93b31efb25dd0b67396f5d10f94.dir`).
The original working version totals 587,762,597 bytes, 2,612 fewer.
Its archives match its own manifest, but exact original/remote archive
equivalence was not established. The requester therefore deferred restoration;
the completed four-model study used the original local override. No original
data was replaced, and its result manifest does **not** claim DVC lineage.
This proves development-remote download access, not Q4/Delivery/cron
commissioning. There is no `dvc.yaml` training DAG, `dvc repro`, automatic
model-output upload or automatic retraining in this integration.

**CI and the earlier Delivery design:** CI checks source/configuration/frozen-artifact contracts
without fetching real BTS data. **The earlier Delivery job is disabled locally.** If the
earlier job were deliberately re-enabled, it would check out the successful
develop-push CI SHA, verify the reviewed frozen bundle and require
DVC **3.67.1** on the VM1 runner. It points `vm1` locally at
`/srv/laia/dvc-store`, pulls **only** `data/raw/bts_q4.dvc`, and mounts those
archives read-only for frozen inference. Missing client/data/store errors stop
the release; there is no website-download fallback. The pointer's directory
MD5 becomes `LAIA_DATA_VERSION` and the MLflow tag `laia.q4_dvc_md5` on every
finalist run and the registered winner. It is not a new release-manifest field
or the SHA-256 of the eligible evaluation population.

**Monitoring rounds:** `export-labelled` writes labelled, non-fallback
live/manual predictions from a ledger **backup**, with deterministic CSV/gzip
bytes and a metadata sidecar containing the window, cutoff, counts and SHA-256.
Daily export requires a cutoff at least 12 hours after the UTC day ends.
The supplied VM3 cron/script targets 13:15 UTC and retries missing exports
from the previous three days; installation, image and host timezone must be
verified first. It does not push to DVC, commit to Git or trigger retraining.
Versioning those files remains a manual reviewed task; outcome/label fields
must never become pre-departure predictors.

See [setup, runner prerequisites and recorded commissioning limits](docs/dvc/0_SETUP_AND_USAGE.md),
[reviewed rounds versioning](docs/dvc/1_ROUNDS_VERSIONING_GUIDE.md) and
[Delivery data admission](docs/cicd/7_CONFIGURABLE_DELIVERY.md#dvc-backed-q4-admission-and-lineage).
The imported DVC guide records a historical restore check, but no verified
VM1 Delivery run, installed VM3 cron or real versioned rounds. This documentation
update performs none of those operations.

## Notebook diagnostics and CLI outputs

Run the notebook for training-period distributions, associations, correlations,
subgroups and exploratory projection plots. Run `scripts.training.run_experiments`
for feature recipe search, hyperparameter selection, final fitting and validation.
For the CLI workflow, output paths and the rationale connecting the historical
studies to the cascade, see the [project lifecycle guide](docs/planning/PROJECT_LIFECYCLE.md#5-how-to-reproduce-or-extend-a-study).
The following paths illustrate CLI output when the chosen run directory is named
`finalists`. Files vary by protocol.

| File | Contents |
| --- | --- |
| `finalists/training.json` | Training-fold results per recipe and seed |
| `finalists/validation.json` | Selected recipe and local validation scores per family and seed |
| `finalists/manifest.json` | Full experiment, data and feature-contract fingerprints, fitted configurations and hashes of all finalists |
| `finalists/blobs/<sha256>` | One frozen predictor per model and seed, including the fitted feature transforms |
| `finalists/checkpoint.sqlite3`, `run_state.json`, `run.lock`, `staging/` | Local joint-search continuation journal, invocation status, writer lock and temporary refits; preserve SQLite companion files with the run |
| `finalists/vm-candidates/index.json`, `vm-candidates/<bundle-id>/` | Selected-only transfer manifest, one candidate/family and all-seed audit metadata: compact3/15members; current temporal4/20members |
| `finalists/execution.json` | Admitted resources, device choices, worker concurrency and cache counter deltas for bounded execution |
| `finalists/cache.json` | Cache hit/miss/eviction and payload-size counters when run-scoped caching is enabled |
| `finalists/learning_curve.json`, `finalists/diagnostics/learning_curve/models/` | Temporal-large: all-size evidence; current four-family run has40smaller-size diagnostic members and20main200k members (historical three-family run30/15) |

Adopt a trusted exported bundle through a release PR. The default reviewed
manifest is `configs/finalists/manifest.json`; repository variable
**`LAIA_FINALIST_MANIFEST`** can select another repository-relative manifest
in the tested checkout. CI and Delivery use the same input and its embedded
experiment: no fixed family list, seed or notebook preset is imposed.
Commit the bundle as ordinary Git files, not Git LFS pointers (`lfs: false`).
Larger tree/booster bundles are not necessarily small; verify ordinary-Git file
limits before adopting one.

Keep the manifest, `blobs/` and required audit files together. Prefer the
exporter's selected-only directory for compact/staged/temporal studies:
`validation.json` and `selection.json` retain every seed's audit while only the
selected weights travel. A full temporal bundle additionally needs its
`learning_curve.json` and referenced diagnostic artifacts for verification.
Delivery validates the complete source before staging only selected candidates;
legacy bundles keep their all-seed behavior. It copies exact bytes and writes
the matching runtime `experiment.json`, without refitting. Missing, altered,
incompatible or symlinked inputs fail before Q4 acquisition. See
[reviewed-bundle adoption](docs/cicd/7_CONFIGURABLE_DELIVERY.md#reviewed-frozen-bundle-input--7-december-2026).
This capability does not itself adopt local results or authorize publication.

The small-bundle estimate above is historical, not a guarantee for the 200k
temporal-large forest/booster exports. Measure the new artifacts and review
release storage/transfer constraints separately; smaller-size diagnostic weights
do not belong in the release bundle.

## Configuring models, features and seeds

Choose the local experiment, such as [compact.json](configs/training/compact.json)
or [temporal-large.json](configs/training/temporal-large.json);
[notebook.json](configs/training/notebook.json) remains the historical release
example. [schema.json](configs/training/schema.json) defines accepted values.
The exact experiment travels inside the reviewed manifest. CI and VM1 validate
it against the current schema/catalog and verify each recipe, hyperparameter
set, seed, effective feature contract and predictor checksum. The explicit
experiment argument on the lower-level verifier remains available for checking
against a separately selected preset.

| JSON setting | What to change |
| --- | --- |
| `models` | Compact/staged experiments select family names with empty `parameters`, using the sourced baseline catalog. Joint/nested experiments retain fixed parameters and optional grids. |
| `baseline_catalog_version` | Omitted/`1` preserves the fourteen-family historical catalog and frozen hashes. `2` adds CatBoost, ExtraTrees and Balanced Random Forest for catalog-driven protocols. |
| `features.source_sets` | Each inner list is one complete set of **included** raw fields. For example, `[["DISTANCE"], ["DISTANCE", "CRS_ELAPSED_TIME"]]` compares distance alone with distance plus scheduled flight duration. Every family sees the same declared alternatives. |
| `features.derived_ablation` | `{"enabled": true}` enumerates all compatible nonempty derived-feature subsets, optionally from an explicit `candidates` catalog. Do not combine with `source_sets`, raw exclusions or ranked selection. |
| `validation.search_protocol` | `compact` compares 48 grouped encodings under configured compatible policies/windows and grids. `staged` performs bounded screening/tuning/recheck/confirmation. Both refit configured final seeds. `joint` evaluates a declared complete grid; omitted/`nested` retains inner tuning. |
| `features.date_encodings`, `clock_encodings`, `numeric_scalers`, `representations` | In derived-ablation mode, date/clock encodings define candidate alternatives; cross compatible feature subsets with scalers/projections. Legacy mode crosses source sets with whole-recipe encodings. |
| `validation.seeds` | Finalist exports retain at least two distinct seeds, needed for sample SD; historical presets retain five. Each is trained and validated on fixed populations; `selection.seed_policy` determines which artifacts reach VM1. |
| `validation.max_per_split`, `resources`, `selection.minimum` | Set sample caps for local development, fit/resource limits and optional minimum validation scores. The CLI's `--dry-run` displays the fit budget before training. |
| `selection.seed_policy` | `best_validation` selects one validated seed artifact per family and exports a selected-only VM bundle. Omitted/`all_seeds_mean` preserves legacy cross-seed Q4 comparison. |
| `compact_search` | Configured chronological windows, actual sample caps, default/per-model compatible policies, shortlist and per-model Cartesian or conditional grids. Incompatible requests are rejected, not silently skipped. |
| `temporal_study` | Opt-in compact extension with configured increasing learning-curve caps, final seeds, prespecified export cap and shared natural validation size. The current preset keeps 50k/100k/200k, seeds 42–46, export200k and validation10k while comparing the four selected families. |
| `staged_search` | Historical bounded screening, promotion, parameter batches, feature rechecks, confirmation seeds and sample limits; see the staged experiment. |
| `resources.execution` | Bounded local training workers, thread/CPU and memory reservations, `accelerator: "cpu"` or `"auto"`; requires checkpointing. |
| `resources.checkpoint` | Set `enabled: true` for durable local training tasks; continue the same run explicitly with `--resume`. |
| `resources.cache` | Enable bounded run-scoped reuse of extraction, fold-fitted encoding/scaling/PCA/LDA and transformed matrices. Set `max_bytes` (serialized payload budget) and `max_entries`. |

Validate edits from the repository root:

```bash
python -m check_jsonschema --schemafile configs/training/schema.json configs/training/compact.json
```

Select compact explicitly with `--experiment configs/training/compact.json`
in `scripts.training.run_experiments`; its `--dry-run` rejects over-budget
work before data loading. The feature-only notebook does not run this search.
Joint training exports frozen local finalists. The local operational Q4
workflow evaluates the already-frozen cascade; Delivery handles its
release tracking.
The earlier Delivery job derives the matching experiment from the reviewed
manifest selected by `LAIA_FINALIST_MANIFEST`. An opt-in export still requires
reviewed bundle adoption before publication; changing a local preset alone does
not change the release.

## Earlier frozen-family training, ranking and final model

This table describes the earlier multi-family frozen-model protocol, not the
current single-cascade Q4 path. Q4 previously selected a family; the current
operational Q4 workflow evaluates one already-selected candidate without fitting
or selecting a winner.

| Stage | Period and population | Decision |
| --- | --- | --- |
| Local training | Compact: two2022windows; temporal: four expanding2022windows, then all-2022samples | Screen complete encodings/policies at baselines, tune best two(compact)/three distinct encodings(temporal), retain baselines and freeze one recipe/family. Temporal then fits50k/100k/200k ×five seeds, without new grids. |
| Local validation | One shared natural January–September2023 sample | Evaluate every frozen size/seed and retain class/probability reports; choose one seed at the prespecified export size. Within-run encodings/parameters/size remain frozen, but repeated redesign makes2023model-selection evidence. |
| VM1 test | All eligible flights in October-December 2023, one common population | New compact/staged bundles test one validation-selected artifact per family. Legacy bundles compare family means across seeds. |

For compact/staged experiments, validation selects one seed artifact per family before Q4; legacy bundles use the first configured deployment seed. No model, transform or threshold is fitted on VM1. Q4 selects the winning family, so its reported scores are selection evidence.

Joint CV scores are configuration-selection scores. January–September 2023
evaluates the frozen selections separately; using those results to redesign the
experiment also makes that period selection data.

The exhaustive example enables a run-scoped cache with a 128 MiB serialized
payload budget and 256 entries. Derived-feature computations can be shared across
subsets; equivalent encoding/scaling fits can be shared across projection arms;
each exact subset/fold projection can be shared across models and parameter
settings. Keys bind ordered training rows, labels, seed, feature contract,
transformation settings and code/library identity. Held-out rows are transformed
without fitting; changed training inputs invalidate reuse. LRU eviction and
oversized-entry bypass bound stored payloads, not total process RSS. Exported
predictors remain self-contained and inference works with caching disabled.
This cache lasts for one run and reads no cache files from disk. Successful
exports include `cache.json` counters; classifier fit counts and experiment
coverage are unchanged. The exhaustive example also enables
`resources.checkpoint.enabled`. Start a new local joint run normally; repeat its
CLI command with `--resume` and the same output directory to continue it.
Verified completed folds, final refits and validation results are reused;
unfinished or corrupt tasks are recomputed. Identity checks bind exact inputs,
configuration, training source and runtime. An exclusive OS lock prevents two
writers. The in-memory preprocessing cache is rebuilt after interruption.

Notebook continuation uses `LAIA_NOTEBOOK_RESUME=1` plus the original explicit
`LAIA_NOTEBOOK_OUTPUT_DIR`. Preserve the entire run directory, including SQLite
companions. `run_state.json` reports invocation-boundary status/counters,
not live fit-by-fit progress; inspect checkpoint tasks read-only during a run.
Checkpoints are local
operational files, separate from the frozen release contract. Full workload caps
still apply. See [resume instructions and limitations](docs/model-development/DERIVED_FEATURE_ABLATIONS.md#resuming-interrupted-joint-training).
The exhaustive example now requests up to two spawned fold workers with one
thread each, capped by CPU and memory admission. Caches are private to each
worker; only the parent writes checkpoints. `accelerator: "auto"` probes
XGBoost/LightGBM/CatBoost GPU support, falls back to CPU and serializes GPU fits.
Forest, feature processing and PCA/LDA stay on CPU. The default Linux XGBoost
package is CPU-only; GPU training needs a separate compatible environment.
See [execution budgets, GPU setup and limitations](docs/model-development/DERIVED_FEATURE_ABLATIONS.md#bounded-parallel-execution-and-optional-gpus).
Memory reservations are admission controls, not hard RSS/VRAM limits. Auto mode
also admits possible CPU retries; the full example remains blocked by its caps.

A [local BTS benchmark](docs/model-development/benchmarks/2026-12-06/REPORT.md)
on this i9-9900K machine recommends **8 workers × 1 thread** for bounded dedicated
runs, or **4×1** for lighter use. The repeated 30-fold workload took about15s
at8×1 versus66.5s at1×1, peaking at about2.1GiB summed process-tree RSS.
The portable checked-in default remains2×1. The historical exhaustive search is **not currently
feasible**: conditional throughput extrapolations are8–14years, and eager
candidate/report storage exceeds local RAM/disk. Streaming and compact diagnostic
storage are required before considering a full run; no combinations were removed.

The [new staged timing pilot](docs/model-development/benchmarks/2026-12-06-staged/REPORT.md)
completed 447 attempts including 15 final refits in about four minutes, peaking at
1.87GiB summed RSS. Stage-weighting projects about31minutes for the configured
4,350-attempt budget. Allow45–90minutes end to end once archives are available;
this was a preliminary planning allowance; the subsequent complete staged run is recorded above. It applies to
the declared 2,000/10,000-row limits, not all raw BTS flights.

Compact and historical staged experiments use `selection.seed_policy: "best_validation"`:
keep all five trained artifacts and validation scores locally, then export only
one validation-selected predictor per family under `vm-candidates/<bundle-id>/`.
The VM tests those exact candidates (three for compact, four for the current
temporal study); MLflow records their own selected
seeds/hashes, all-seed validation evidence and the exact Q4 winner. Transfer the
selected-only directory returned by the CLI, preserving the full local run for
inspection. See [selection, verification and handoff](docs/model-development/VALIDATION_SEED_HANDOFF.md).
The compact base workload is 975 fits, with a GPU-first cap of 1,625 attempts
(historical staged CPU cap 4,350); both retain 15 local validation evaluations. VM inference
evaluates one artifact per selected family. The latest temporal run retains
20export-size members,40diagnostics and60local evaluations.
Existing default release bundles keep their policy.

## Pipeline, configurations, variables and data splits

### Local operational cascade release path

The local [DVC Q4 workflow](.github/workflows/5_operational_q4.yml) evaluates
the frozen candidate without fitting, exports January history from eligible
callbacks and records source, input, candidate and seed hashes. Successful
Q4 on `develop` triggers [Delivery](.github/workflows/2_delivery.yml), which
also requires successful CI for the exact source, registers the evaluated
cascade in MLflow and publishes its immutable image. [Staging](.github/workflows/3_staging.yml)
admits that exact candidate and starts the API and shipper using the Q4
runner's retained seed. A `main` push can select the approved staging
artifact only for an identical Git tree and then run
[Deployment](.github/workflows/4_deployment.yml). The direct-manifest Q4
path is separate and does not trigger this chain.

The local rollout verifies the candidate report/model, image revision,
seed and persistent-state binding, performs an isolated inference
preflight, and attempts API/shipper rollback on rollout failure. It checks
that the shipper is running and its local queue is readable; it **does not
verify remote monitoring delivery**. MLflow alias failure fails the workflow
but does not roll back an already running service. Persistent state needs
capacity and retention planning, real callback feeds and separate monitoring
transport verification. Local tests are not VM commissioning.

Before any authorized execution, provision and verify:

- DVC 3.67.1 and VM1 access to the candidate and Q4 archives; the October
  seed at `LAIA_HISTORY_SEED_FILE`, and a writable shared
  `LAIA_Q4_RESULTS_DIR` accessible to the Q4 and staging runners. Its
  inherited ACL must allow the staging runner and container UID 10001 to
  read the exported January seed; the Q4 workflow enables the ACL mask.
  These two paths were provisioned and the October seed checksum verified
  on VM1 on 11 December; actual runner access and Q4 capacity remain untested.
- Staging `LAIA_STAGING_STATE_DIR`, `LAIA_STAGING_METRICS_TOKEN_FILE`,
  `LAIA_STAGING_INGEST_TOKEN_FILE` and `LAIA_STAGING_MONITOR_TARGET`;
  production counterparts use `LAIA_PRODUCTION_` instead of `LAIA_STAGING_`.
  Production additionally needs `LAIA_PRODUCTION_SEED_FILE`: the January
  seed must be separately transferred and its digest match Q4 evidence.
- Shared `LAIA_MONITOR_CA_FILE`, digest-pinned `LAIA_OPERATIONAL_SHIPPER_IMAGE`,
  `LAIA_OPERATIONAL_CPUS`, `LAIA_OPERATIONAL_MEMORY`,
  `LAIA_OPERATIONAL_TMP_SIZE` and `LAIA_MAX_HISTORY_ROWS`; state and secret
  files must be accessible to container UID/GID 10001. The monitoring
  target must use HTTPS. Configure the MLflow URI, experiment, model name
  and authentication used by the workflows, plus `/srv/releases` access.

The Q4 workflow must first exist on GitHub's default branch. Delivery and
Deployment are manually disabled remotely and must be deliberately enabled
at the appropriate stages; Staging remains active. Enable the reviewed
operational Delivery workflow before Q4 completes, or that completion
cannot trigger it. Enable Deployment only before the separately authorized
main promotion. Committing, pushing,
configuration, transferring seeds, workflow re-enabling,
dispatching Q4 and deployment require their respective authorization.
The measured populated-history request exceeded the 30-second target;
Q4 duration, VM resources, end-to-end monitoring and production performance
remain unverified. No Q4 run, staging or production deployment has occurred
for this candidate.

### Implemented workflow gates

The following table and subsequent identity/rollback details describe the
**earlier frozen-release jobs**, which are disabled locally. They are
historical, not the operational jobs described above.

| Workflow | Trigger and execution | What must happen |
| --- | --- | --- |
| [CI](.github/workflows/1_ci.yml) | PR targeting `develop`, develop push or manual; self-hosted VM1 `flight-training`, Python 3.10 | Dependencies, actionlint/shell, Ruff, mypy, JSON schemas, selected no-fit pytest cases, unpublished runtime image/hash/API checks, Docker rollback/model-runtime checks, promtool and isolated monitoring loop |
| [Delivery](.github/workflows/2_delivery.yml) | **Disabled**; earlier design required successful same-repository develop-push CI on VM1 `flight-training` | Earlier design: exact tested SHA, MLflow/storage preflight, frozen-bundle admission, DVC Q4 pull, inference, tracking and packaging |
| [Staging](.github/workflows/3_staging.yml) | Successful Delivery; VM1 `flight-staging` | Exact upstream candidate/run, provenance/tree/model/config/image checks, temporary API smoke/cleanup, persistent staging replacement, record and matching MLflow `staging` alias/cleanup before accepted artifact upload |
| [Deployment](.github/workflows/4_deployment.yml) | Push to `main` in this repository; VM2 `flight-production` | Successful unexpired staged artifact for the identical Git tree, verified release chain, installed monitoring/shipper preflight, exact digest rollout/readiness, local forwarding-runtime verification and deployment evidence |

Both CI jobs use VM1's self-hosted `flight-training` runner following the
[recorded quota/runner decision](docs/cicd/9_CI_ON_SELF_HOSTED_RUNNER_DECISION.md),
not GitHub-hosted Ubuntu. PR code consequently runs on the private VM; this
accepted trust boundary depends on private, trusted contributions. CI queues
with other jobs on that runner. Monitoring secret-file group setup uses a
network-disabled, capability-restricted container instead of passwordless sudo.

CI's independent frozen-contract job runs **only on develop-targeting PRs**.
It requires the tracked manifest selected by `LAIA_FINALIST_MANIFEST`
(default `configs/finalists/manifest.json`) and checks its embedded experiment,
audits and hashes without deserializing predictors or fetching real BTS data.
Delivery repeats bundle verification before pulling Q4. New-policy bundles
evaluate one selected seed per family; legacy evaluates every declared seed.
No training, feature/parameter search or refitting occurs on the VM.

For the earlier chain, CI/manual validation was not a release trigger: accepted Delivery required the
successful **push** run after reviewed develop integration. Production is
automatic on a main push, not manual dispatch. The separate review is team
policy; workflow YAML alone does not establish protected branches or environment
approvals. No path filters exclude documentation changes. `workflow_run`
definitions must be published appropriately on the default branch; changing
only develop does not prove which definitions are active remotely.

Limits: CI's main job 20 minutes; Delivery 480 minutes with 4 CPU/`4g`/256-PID
inference containers; Staging 15 minutes with 1 CPU/`1g`/256-PID API containers;
Deployment 20 minutes. CI cancels older runs of the same ref; `training`,
`staging` and `production` serialize each stage without cancelling it. These
are separate groups, not a VM-wide resource reservation.

### Identity, rollback and deliberate limits

The candidate binds source SHA/**tree**, CI/Delivery run identities, model and
feature-config SHA256, exact MLflow run/version and immutable image digest.
`staging.json` hashes the candidate; `deployment.json` hashes the staging record.
Candidate/training-report/staged/deployment artifacts retain 90 days; CI's
sanitized monitoring acceptance report retains seven. Host release records use
required writable `/srv/releases/<release-id>/` storage. Different main and
develop commit SHAs can qualify only with identical trees: even documentation
or memory edits invalidate an older staged-tree match.

- Functional/readiness failure **inside rollout** attempts restoration and
  verification of the previous container. Recovery is not guaranteed and a
  successful rollback still fails the attempted new deployment.
- Model-regression comparison is **warning-only**, not a promotion veto.
  The frozen evaluator selects the best supplied family without an enforced
  minimum score; infrastructure/identity acceptance is not model-quality approval.
- Local forwarding verification after a healthy rollout is required, but a
  failure there does not automatically roll back the API. It validates local
  configuration/status, not end-to-end VM3 delivery or a zero backlog.
- Updating the `production` MLflow alias is attempted only after rollout and
  forwarding checks pass, but is **best-effort**. A healthy service can run with
  a stale alias; the packaged digest, not a registry lookup, determines inference.
- Production's rollout currently defaults to `0.0.0.0:8000` and receives no
  explicit API CPU/RAM/PID limits, unlike loopback-limited Staging. Proxy/firewall
  restrictions require independent verification; no configuration fix is implied.

Delivery uses `MLFLOW_TRACKING_URI`, `MLFLOW_EXPERIMENT_NAME`, `MLFLOW_MODEL_NAME`
and step-scoped authentication; Staging/Deployment use the exact candidate
reference and authenticated endpoint for alias operations. Shared settings,
remote workflow publication and host state were not inspected here.
There is no automatic CT, monitoring-triggered model replacement, probability/
latency SLA gate or VM3 image rollout in this chain. See the
[complete architecture and recovery boundaries](docs/cicd/2_CICD_SUMMARY.md).

## Serving and the batch API

This section documents the earlier schedule-only service. For the distinct
operational cascade and its 1,000-flight batch limit, see
[the current candidate](#current-candidate-and-development-since-lightgbm).

Only load a full predictor from your **own trusted training**; joblib/pickle
can execute code. The Iris artifact is retired. Host-process example:

```bash
python flight_app.py \
  --model artifacts/my-reviewed-experiment/selected/predictor.joblib \
  --config artifacts/my-reviewed-experiment/selected/feature_config.json \
  --host 127.0.0.1 --port 8001
curl --fail-with-body -sS http://127.0.0.1:8001/classify \
  -H 'Content-Type: application/json' \
  -d '{"instances":[{"FL_DATE":"2023-03-15","OP_UNIQUE_CARRIER":"AA","ORIGIN":"JFK","DEST":"LAX","CRS_DEP_TIME":800,"CRS_ARR_TIME":1050,"CRS_ELAPSED_TIME":350,"DISTANCE":2475}]}'
```

The response has shape `{"classifications":["on_time"]}` and preserves input order
and count, including repeats.
Date is ISO, HHMM 800 means 08:00, duration minutes, distance miles. Arrival-enabled
profiles also require scheduled `CRS_ARR_TIME`; loaded `/openapi.json` is authority.
The JSON object requires an `instances` array and accepts optional `request_id` and
`mode`. Other top-level fields are ignored. `mode` records `live` or `sandbox` when
provided and defaults to `manual`. The limits are 2,000 rows and an 8 MiB body.

### Extra fields, required fields and batch errors

Required fields come from the **loaded predictor's configuration**, not every
column present in a BTS record. Current defaults set `extra_fields: "ignore"`:

| Flight object inside `instances` | Result |
| --- | --- |
| Contains all required inputs plus additional fields | Extra fields are accepted and discarded before prediction; only configured features enter the estimator. |
| Omits a source explicitly excluded by the fitted recipe | Accepted; that source is not required. Supplying it also does not make it a predictor. |
| Omits a required source or supplies an invalid value | That row receives `on_time` as its fallback classification. |
| Supplies multiple aliases for a required source or is not an object | That row receives `on_time` as its fallback classification. |

Adding unrelated columns never compensates for a missing required input. Accepted
outcome fields such as `ARR_DELAY` are discarded, not learned or used at inference.
Optional scheduled-flight identity metadata may separately support monitoring
label matching; it does not enter the model's predictor features.

`/classify` returns HTTP 400 for malformed JSON or an invalid request envelope,
including an `instances` array beyond the row limit. A wrong content type returns
415, an oversized body returns 413 and a persistence failure returns 503 when
monitoring is enabled. `/health` returns 200 when ready and 503 when the model or
monitoring storage is unavailable. A process started without a model stays unready.
Optional `--config` must match the embedded model config; omit it to use that config.

The evaluator sends `POST /labels` with `request_id`, `mode`, and parallel `labels`
and `outcomes` arrays in the original instance order. Monitoring matches by mode,
request ID and row position, then forwards outcomes to the central ledger. A valid
callback returns HTTP 200 with processing counts. See the [monitoring guide](docs/monitoring/1_LOCAL_MONITORING.md#receive-leaderboard-labels).

For a **synthetic local image smoke**, not a real flight performance demo:

```bash
LAIA_WORK=$(mktemp -d)
python -m scripts.fixtures.train_flight_fixture --output "$LAIA_WORK/model.pkl"
python -m scripts.deployment.prepare_build_context \
  --model "$LAIA_WORK/model.pkl" --output "$LAIA_WORK/context"
docker build --tag laia:local "$LAIA_WORK/context"
docker run -d --name laia-local --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=64m --cap-drop ALL \
  --security-opt no-new-privileges --cpus 1 --memory 1g --pids-limit 256 \
  -p 127.0.0.1:8000:8000 laia:local
python -m scripts.deployment.smoke_api --url http://127.0.0.1:8000
```

For a real export pass its exact config to context preparation. Runtime context
contains only approved recursive Python, requirements, entry point, model/config and
Docker definitions; docs/Git/data/credentials/MLflow client are excluded.
Never publish a whole-checkout context. Image is nonroot UID/GID 10001 and loads
once, no startup training. Flask remains the current server, not final WSGI/TLS
production acceptance. Inspect existing container ownership before replacing it;
cleanup only your own container/image/context. See [serving](docs/usage/3_SERVING.md).

## MLflow and release workflows

The following family-comparison description is the **earlier frozen-model
release**. The local operational chain registers the single already-selected
cascade after Q4 without choosing or refitting a Q4 winner; see the
[lifecycle guide](docs/planning/PROJECT_LIFECYCLE.md#7-local-ci-and-the-intended-release-sequence).

Search the configured experiment by release ID. Each tested family has its own run with the model name, selected recipe, deployment seed and winner tag. The metrics `q4_seed_<seed>.<metric>` expose individual results; `q4_selected.<metric>` describes the selected artifact for new-policy bundles, while `q4_mean.<metric>` is the legacy seed aggregate. The `q4/<model>-q4.json` artifact contains the effective model and feature configurations, seed-specific results, population counts and subgroup metrics. All families must finish logging before the winner is registered.

The registered version refers to the exact validation-selected artifact of the Q4-winning family for the staged policy (the first configured seed for legacy bundles). Its model artifacts include the predictor, feature JSON and release report. The winner's `test.macro_f1` records that single deployable predictor's score for comparisons with production. Staging and production use the registered version and the matching image digest.

## Monitoring

The account below primarily documents the earlier schedule-only v4 monitoring
contract. The operational cascade has a different 1,000-row API, callback
and persistent-history contract; its shipper and VM3 delivery remain
uncommissioned. See the [operational monitoring boundary](docs/planning/PROJECT_LIFECYCLE.md#8-serving-callbacks-and-monitoring)
before applying legacy instructions.

Monitoring work is attributed to **Bruno Su Du (`BrunoSuDu`)**, covering
PRs #24, #31, #36, #38 and #39. The
[supplied work summary](docs/monitoring/6_MONITORING_WORK_SUMMARY_PT.md)
records implementation, validation, v4 cutover and the IP incident.
The account below distinguishes that dated evidence from locally checked
source/configuration; this documentation update did not contact the VMs,
run a deployment or send production predictions.

### Architecture, persistence and delivery

```mermaid
flowchart LR
    Client[Client or leaderboard] -->|POST /classify| API[VM2: serving API]
    Client -->|POST /labels: delayed outcomes| API
    API -->|commit before response| Spool[(VM2: durable SQLite spool)]
    Spool --> Shipper[Independent shipper: requests then labels]
    Shipper -->|HTTPS, token, private CA| Ledger[(VM3: v4 central ledger)]
    BTS[Released BTS labels] -->|Protected local CSV/JSONL import| Ledger
    Ledger --> Reports[Mode-specific metrics and previous-window drift]
    Reports --> Prom[Prometheus]
    Probe[Independent blackbox HTTP probe] --> Prom
    Prom --> Grafana[Grafana: mode filter]
    Prom --> Alerts[Alertmanager]
    Alerts --> Receiver[Private notification receiver]
```

With `--monitor-db` enabled, VM2 commits the request and ordered predictions
before acknowledging them. Local persistence failure returns
**503 `monitoring_unavailable`** rather than an unrecorded success.
The shipper uses authenticated HTTPS with the private CA and IP certificate
checks; it retains original event IDs, retries at least once and advances
separate request/label checkpoints only after a complete durable ACK.
Duplicate retries are deduplicated; conflicting events are not overwritten.
If VM3 is unavailable, the API can continue while its local spool remains
writable, then drain the queue on recovery. This is not protection against
an exhausted or failed local disk.

VM3 exposes authenticated `/ingest`, `/report` and `/metrics`, with distinct
write/read tokens, plus minimal `/healthz`. Prometheus, Grafana, Alertmanager,
blackbox and a private notification receiver complete the central stack.
The scheduled six-field flight identity is metadata for outcome matching,
**not a predictor or a change to the classification response**.

### Leaderboard modes and delayed labels

`/classify` accepts up to **2,000 rows / 8 MiB**, optional `request_id`,
and `mode: "live"` or `"sandbox"`; omitted/unusable mode is recorded as
`manual`. Invalid input rows receive ordered `on_time` fallback, are marked
as fallback and retain usable airline/origin metadata. Sandbox observations
remain separate from live metrics.

An illustrative sandbox request, not a request executed by this update:

```json
{"request_id":"monitoring-example-001","mode":"sandbox","instances":[{"FL_DATE":"2023-03-15","OP_UNIQUE_CARRIER":"AA","ORIGIN":"JFK","DEST":"LAX","CRS_DEP_TIME":800,"CRS_ARR_TIME":1050,"CRS_ELAPSED_TIME":350,"DISTANCE":2475}]}
```

The evaluator later calls `/labels` with the same external `mode`,
`request_id` and ordered positions:

```json
{"request_id":"monitoring-example-001","mode":"sandbox","labels":["on_time"],"outcomes":[{"ARR_DELAY":0}]}
```

Valid callbacks are idempotent and return HTTP 200 with inserted/duplicate/
conflict/unmatched/invalid counts. Callback receipt establishes first label
availability; labels are not assumed known when predictions are made.
The local BTS CSV/JSONL importer provides a separate full-flight-identity
route, reporting unmatched/cancelled/diverted rows and rejecting conflicting
imports. Report `as_of` cutoffs hide labels not yet available.
See [callback and import details](docs/monitoring/1_LOCAL_MONITORING.md#receive-leaderboard-labels).

### Metrics, windows, retention and drift

Per mode, reports provide **accuracy, fixed-three-class macro-F1, confusion
matrix, severe-delay recall and label coverage**, globally and by
**airline and origin airport**. They also expose pending labels, fallback
ratio, request errors/latency and label-delay p50/p95. Missing labels yield
`awaiting_labels`/null metrics; small groups remain `insufficient_support`
and suppress corresponding model alerts. No severe support means undefined
recall, not measured zero recall.

| Mode | Model/report window | Service window | Ledger retention |
| --- | --- | --- | --- |
| Live | 3 days | 6 hours | 30 days |
| Manual | 3 days | 6 hours | 30 days |
| Sandbox | 1 hour | 1 hour | 24 hours |

These are current source/Compose defaults, not the old seven-day/five-minute
v3 settings. Retention and report windows serve different purposes; producer
cleanup must not remove unacknowledged request/label events.

The configured `--baseline-previous-window` compares each mode with its
**immediately preceding equal-duration window**, not training data.
Categorical inputs and prediction distributions use **total variation**;
numeric inputs use **KS/empirical-CDF maximum distance**, with categories new
relative to that previous window reported separately. These descriptive
scores are neither significance tests nor proof of performance deterioration.
Seasonality, label coverage and support remain interpretation constraints.

### Alerts, dashboard and CI/CD

The checked-in configuration defines **13 Prometheus rules**:
**nine non-host rules are operationally applicable**; that does not mean nine
alerts are currently firing. They cover endpoint availability, monitoring/
producer/blackbox exporters, stale reports, fallback ratio, shipping backlog/
delay and supported live report/model/drift conditions.
Fallback above **20% for 15 minutes** alerts for live or sandbox.
The four host rules—node-exporter availability, CPU, memory and disk—cannot
fire in the reported setup because no node exporters are installed and
[nodes.json](deploy/monitoring/targets/nodes.json) is empty.
An absence of host alerts therefore does not establish healthy host resources.

Grafana provides a mode selector; dashboards display support, label coverage,
fallback and model/drift information. Alertmanager sends notifications only
to the **private receiver**, not email or chat.
CI checks alert rules/scenarios with `promtool` and exercises an isolated
full-stack test. Deployment prepares VM2 monitoring, requires `ready` and
`monitoring_ready`, verifies forwarding and advances the MLflow `production`
alias only after rollout and monitoring verification succeed.
The **production monitoring image is still built/loaded manually and pinned
separately**; CI stack testing is not automatic VM3 image deployment.

### Recorded validation, cutover and IP incident

| Date / reference | Recorded evidence and scope |
| --- | --- |
| 6 Nov, #24 | VM3 six services healthy; VM2 spool/shipper commissioned; Nginx upstream 8001→8000 repaired 502→200. Cross-VM TLS, deduplicated resend, restart, idempotent delayed-label visibility verified in isolated diagnostic stores. Seven targets, 11 rules, 17-panel dashboard and firing/resolved notifications recorded. Local 492-test regression and 120-prediction/120-label full-stack exercise; central-outage queue recovered without duplicates. |
| 8 Nov, #31 | VM2 monitoring image replaced after package reorganization; Deployment succeeded again. |
| 24 Nov, #36 / #38 | Leaderboard contract and ledger v4 follow-ups; 771 tests passed/24 skipped, Ruff/Mypy/promtool passed, with a separate cutover checklist. |
| 25 Nov, #39 | Production monitoring image built from `ccb85f0`, loaded on VM2/VM3; verified v3 backup held 74 requests/10,050 predictions. VM3 switched to v4, Nginx admission increased to 16 MB, release promoted to `main` and Deployment succeeded. Backup counts do not prove those rows were migrated into the fresh v4 ledger. |
| 30 Nov | Address change recorded: VM1 `10.17.0.155`, VM2 `10.17.0.162`, VM3 `10.17.0.152`. VM2 Nginx had failed since 26 Nov 13:08 UTC while binding its old IP, leaving port 80 classification unavailable until manual recovery. |

Recovery updated VM2 Nginx, reissued IP certificates using the same CA,
updated VM3 Nginx/targets/Grafana and VM2 `MONITOR_URL`, and corrected the
GitHub MLflow URI/VM1 allowed-hosts. The summary records healthy VM2 readiness,
no shipper backlog, and successful leaderboard sandbox `/classify` with
`/labels` delivered at the new address. These are **reported November
observations**, not a December availability guarantee.
Historical 11-rule/17-panel counts must not be presented as a fresh audit of
the later 13-rule setup.

### Limits and operator references

- Thresholds remain illustrative and uncalibrated.
- The ledger stores predicted classes, not probabilities: no ROC/PR
  probability evaluation or statistical uncertainty is provided.
- Drift has no stored training-data reference; it compares adjacent windows.
- Host CPU/memory/disk monitoring is not commissioned; notifications have no
  email/chat destination.
- Production monitoring-image updates and fixed-IP/certificate recovery are
  manual. Checked-in templates still containing old IPs require reviewed
  reconciliation before reuse.
- Planned whole-VM reboot, representative load and off-host restore
  acceptance remain unverified. Container restarts and same-host backups do
  not establish these properties.
- Monitoring does not automatically retrain, promote or roll back models.
  Labelled DVC round exports remain a separate operator feature, not proof
  of an installed cron or real versioned monitoring dataset.

For a **synthetic local demonstration only**:

```bash
python -m pip install -r requirements-monitoring.txt
python -m scripts.monitoring.monitoring demo --output artifacts/my-monitoring-demo
```

Fresh output only. Full local Compose/secret initialization is documented in the
[operator guide](docs/monitoring/1_LOCAL_MONITORING.md); configured ports are
loopback 8000 API,8002 monitor,3000 Grafana,9090 Prometheus,9093 Alertmanager.
Secrets must remain private with correct Linux bind permissions; never log values.
See the [current architecture](docs/monitoring/0_ARCHITECTURE.md),
[dated local evidence](docs/monitoring/2_VALIDATION.md),
[VM routing/recovery guide](docs/monitoring/3_VM_DEPLOYMENT.md),
[original 6 November commissioning](docs/monitoring/4_VM_VALIDATION_2026-11-06.md),
[historical v4 checklist](docs/monitoring/5_V4_CUTOVER_CHECKLIST.md),
[Bruno's supplied summary](docs/monitoring/6_MONITORING_WORK_SUMMARY_PT.md)
and [open findings](docs/memory/OPEN_FINDINGS.md).

## Validation and troubleshooting

Install both `requirements-flight-dev.txt` and `requirements-tracking.txt` to exercise the MLflow integration test. From the project root run:

```bash
python -m pytest -q tests/training/test_notebook_finalists.py tests/deployment/test_workflow_policies.py
python -m pytest -q
python -m ruff check .
python -m mypy
```

The local verification on 24 November 2026 completed with 757 passing tests, 23 skips and three QDA warnings. The integration tests use synthetic dates, alternative feature sets, non-consecutive seeds and a temporary MLflow registry. A manifest mismatch signals a stale export or a different checked-in experiment. A checksum failure identifies a missing, incomplete or modified blob. Real Q4 archives are accessed only by the VM release workflow.

Leaderboard coverage also checks the row-level fallback for missing required inputs, ordered batch responses and matching delayed outcomes through `POST /labels`.

## Documentation organization

All narrative documentation belongs under docs. Topic folders remain contextual;
existing narrative files were prefixed **`0_`, `1_`, ... oldest to newest within
each immediate folder**, using documented creation/session dates and earliest
Git additions when original dates are unknown. Nested contexts restart at 0;
ties use known sequence or basename. Numbers are not zero-padded: use natural
sorting for 10+ files.

[Rename map](docs/usage/documentation-renames.tsv) records every old/new path
and chronology evidence. Original PDF/minutes bytes are preserved; current local
narrative references repaired. Protected assignment/memory/MEMORY_RULES, credential
note and stable JSON/TSV interfaces were not renamed. Old paths in protected
historical records are intentionally navigated through the map, not rewritten.

| Context | Navigation |
| --- | --- |
| Current instructions | [usage/](docs/usage/) |
| Original requirements | [assignment/](docs/assignment/) |
| Data/feature studies | [feature-engineering/](docs/feature-engineering/) |
| Shared training semantics | [model-development/](docs/model-development/) |
| CI/CD history/current integration | [cicd/](docs/cicd/) |
| Monitoring | [monitoring/](docs/monitoring/) |
| General plans/layout | [planning/](docs/planning/) |
| Meeting originals | [meetings/](docs/meetings/) |
| Historical infrastructure | [vm/](docs/vm/) |
| DVC data versions and evaluator rounds | [dvc/](docs/dvc/) |
| Protected history/state | [memory/](docs/memory/) |

Old Iris/freeze/VM reports remain historical, not executable current recipes.
Previous Stage 7 commit proposal/scope is **superseded for approval** by these
renames/new guides/README; any commit needs a fresh exact-file proposal.

## AI-assisted development and shared context

This project is prepared to work with AI models that assist the group in
development, analysis, testing and documentation. [AGENTS.md](AGENTS.md) provides
a shared entry point for compatible assistants, connecting their work to the
repository's automated memory and context-saving/retrieval process.

When an assistant loads and follows that entry point, it records the interaction,
work performed, decisions and verification evidence in [project memory](docs/memory/).
In later sessions, it retrieves the current project state and relevant records
before continuing. This helps all group members resume work with a shared account
of what was done, why decisions were made and what remains unresolved, rather
than relying on one person's chat history or repeatedly supplying the same context.

The records are repository-based, attributable and portable between contributors
and compatible AI tools. Sharing them through the project's normal version-control
workflow supports handoffs and preserves the reasoning and evidence needed to
understand and defend the system.

This is assistant-driven automation, not a continuously running synchronization
service or an intrinsic memory shared by every AI provider. It depends on the
assistant loading the project context and on contributors sharing updated records.
AI models support development; the group remains responsible for reviewing their
work, validating results and understanding the complete project.

### Notebook feature study update — 2026-12-06

The current notebook is descriptive only; compact and staged model searches
run through the separate training CLI. The notebook retains distributions,
Kruskal–Wallis H tests, Cramér’s V, Spearman correlation and subgroup analysis.
The obsolete top-k scoring/policy export and manual raw-feature shortlist
interface have been removed. These statistics do not filter the staged search.
Legacy selection-policy code/configuration remains for compatibility with
earlier experiments. The historical staged execution retained five final seeds
for XGBoost, LightGBM and random forest and exported one validation-selected
artifact per family.

Full configured run completed on 6 December 2026: **4,200 classifier fits**, **31min10s**, peak**2.81GiBRSS**, all 21 development archives, five final seeds per model, three verified validation-selected VM candidates. Selected seeds: forest 44, XGBoost 42, LightGBM 42. Selected validation macro-F1:0.341692/0.336346/0.337046 respectively; severe-delay recall remains low(3.6–4.1%). Full features, parameters, per-seed scores, hashes and limitations: [experiment report](docs/model-development/experiments/2026-12-06-staged/REPORT.md). No VM transfer/publication performed.
