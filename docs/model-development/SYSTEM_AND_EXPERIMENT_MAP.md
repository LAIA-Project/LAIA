# System, model and experiment map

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

![Four-family learning curves](figures/temporal-learning-curves.png)

Five-seed means on the shared natural 2023 validation set. ExtraTrees peaked at
100k in this experiment, while the other families improved at 200k.
[Source learning-curve CSV](experiments/2026-12-07-four-models/learning-curve.csv).

![Within-protocol macro-F1 comparisons](figures/matched-model-comparisons.png)

The aggregate, kernel and flat/cascade rows use paired experiments. The
selected-policy row uses labels that selected the winning weights. Read its score
as in-sample, and compare bars only within a row.

### Evidence and operating guides

- [Lifecycle and reproduction](../planning/PROJECT_LIFECYCLE.md)
- [CI/CD triggers, provenance and release gates](../cicd/2_CICD_SUMMARY.md)
- [Early logistic MLflow integration](../cicd/6_MLFLOW_DEVELOP_INTEGRATION.md)
- [Frozen finalist Delivery](../cicd/7_CONFIGURABLE_DELIVERY.md)
- [DVC development, Q4 and candidate roles](../dvc/0_SETUP_AND_USAGE.md)
- [Three-VM configuration](../vm/0_THREE_VM_CONFIGURATION_SHEET.md) and [monitoring architecture](../monitoring/0_ARCHITECTURE.md)
- [Detailed feature-store history](../feature-engineering/12_PROBABILISTIC_FEATURE_STORE_PLAN.md)
- [Compact vs. staged](experiments/2026-12-06-compact/REPORT.md), [four-family](experiments/2026-12-07-four-models/REPORT.md) and [categorical](experiments/2026-12-08-categorical/REPORT.md) studies
- [Paired aggregates](experiments/2026-12-09-paired-history/REPORT.md), [kernel comparison](PROJECT_EVOLUTION_SINCE_PR_52.md), [matched cascade](experiments/2026-12-10-hierarchical-full.md) and [operational policy](experiments/2026-12-11-operational-decision-diagnostic.md)
