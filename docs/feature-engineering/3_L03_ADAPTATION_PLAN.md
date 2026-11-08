# L03 adaptation plan: flight features and initial models

> **Implementation update, 25 October 2026 — jnmonsanto:** requester authorized code adaptation and revised acquisition to full-column monthly snapshots, shared training/API configuration, expanded time-encoding comparisons and explicit disjoint test-only data. See [2_FEATURE_CONTRACT.md](2_FEATURE_CONTRACT.md) for current behavior. The proposal below is preserved as planning history; its compact-download and expanding-fold defaults are superseded.

Prepared 25 October 2026 for **jnmonsanto**. Status: **proposal for stepwise validation; no implementation or experiments performed**. The requester confirmed this GitHub username in the current exchange. Technical recommendations below are proposals; assignment obligations are identified separately. Validate each gate before implementing the next stage.

## 1. Objective and boundaries

Adapt the investigative sequence of L03 into a reproducible flight-delay workflow: historical source → audited eligible population → temporal splits → legal features → EDA → baseline comparisons → complete predictor artifact and evidence. The notebook explains and orchestrates shared functions; it must not become a second implementation of transformations used in training/serving.

This first work package ends with reproducible feature decisions and an initial model candidate, including experiment lineage. API migration, CI/CD integration, registry promotion, deployment and operational monitoring are later packages. Preserve their interfaces now so the candidate is usable later. The 10 November checkpoint includes those broader deliveries; finishing this package alone does not meet the checkpoint.

Only this plan and required memory records are authorized now. Do not copy executable notebook cells into the project, install dependencies, download data, train, change workflows or modify the application until the corresponding implementation step is explicitly requested. No branch changes, staging, commit, push or external writes are part of this plan.

## 2. Evidence and precedence

Project sources:

- [Assignment v1.1](../assignment/mlops_project_flight.v1.1.pdf): mandatory 2022–2023 development population, pre-scheduled-departure predictors, three classes, raw-BTS batch inference and delayed-label/subgroup monitoring.
- [Dataset plan](0_DATASET_PLAN.md): 24 monthly reporting-carrier partitions, 19-field acquisition proposal, header aliases, exclusions, provenance and pilot-first acquisition.
- [Overall plan](../planning/0_IMPLEMENTATION_PLAN.md), especially sections 4–8 and 13: leakage control, expanding temporal folds, feature experiments, bounded models and verification.
- [Tutorial repository analysis](../planning/1_TUTORIAL_REPOSITORY_ANALYSIS.md): skeleton reuse and limits. That separate tutorial is not L03.
- Current README, train.py, app.py, dependency manifests and Git state: the implementation still serves Iris, with hardened packaging/release machinery. Historical whole-checkout Docker warnings do not describe the current allowlisted project context.

Local teaching sources, outside the repository (source locator relative to repository root; these paths are not portable bundled assets):

- `../PL/L03/MLRecapAssignment.ipynb`: 34 cells; EDA, logistic regression, trees, forest, XGBoost, comparison and optional future-batch exercise. Inspected JSON sources without execution; existing saved outputs are historical, not independently reproduced results.
- `../PL/L03/app.py`, Dockerfile, run.sh, requirements.txt, pyproject.toml and uv.lock; README is only a repeated heading.
- AI4I CSV: 10,000 rows; future CSV: 2,500 rows. Inspected headers/counts only. These are maintenance data, not flight-development data.
- `../T/L02/T02-ML_Introdution.pdf`: feature preparation/selection, validation and model foundations; T/L03 covers parity/versioned preprocessing; T/L04 covers pipeline/data validation and tracking; T/L05 and PL/L04 cover delivery; PL/L05 covers MLflow/Compose; PL/L06 covers deployment, drift and retraining. Used text extraction and targeted passages, not a visual review of every slide.

Original class files stay unchanged. Record the source notebook hash and attribution before any later adaptation; clarify reuse attribution if distributing copied teaching content. Prefer a fresh flight-specific notebook structure over retaining obsolete machine-failure code and results.

Current observed checkout: branch `model-feature-engineering`, HEAD `6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0`; existing staged/unstaged/untracked memory predates this work and is preserved. No visible BTS CSV/Parquet/ZIP was found in the non-hidden file inventory under `/mnt/Data/LAIA/`; this does not prove none exists on a VM or elsewhere.

## 3. What to reuse and change

| L03 section / file | Reuse | Flight adaptation |
| --- | --- | --- |
| Part 1, cells 0–7 | Questions, shape/type/missingness checks, plots | Provenance, eligibility and leakage audit first; split before target-informed EDA; three classes and monthly/group coverage |
| Scaling/H-tests/PCA/LDA, cells 5–6 | Diagnostic ideas | Fit only on training folds; numeric legal branch separate from nominal categories; FDR/effect sizes; projections optional |
| Part 2, cells 8–11 | Logistic baseline, coefficients, PR reasoning | Dummy reference + multinomial logistic regression; three-class metrics; argmax initially; severe OvR analysis |
| Part 3, cells 12–15 | Shallow tree and overfit demonstration | Controlled diagnostic comparison on same temporal records; correct point metrics and plot the actual selected tree |
| Part 4, cells 16–20 | Forest/importance questions | Optional bounded sample benchmark; tune on development windows, measure memory/time |
| Part 5, cells 21–24 | Boosting and small sweep | Existing plan prefers LightGBM; XGBoost is an optional alternative for class familiarity, not an additional default dependency |
| Part 6, cells 25–27 | Common comparison/reflection | Immutable per-run records and all fold results; choose by validation evidence, cost and subgroup effects |
| Export, cell 29 | Persist a candidate | Save complete raw-record-to-class predictor, fitted preprocessing, schema, class order and provenance |
| Future-batch stretch, cells 28–33 | Later chronological drift demonstration | Separate prospective predictions from delayed label join; airline/origin breakdowns; no future-label retuning |
| Flask / Docker / run.sh | Broad train-once/serve-artifact separation | Do not copy over current hardened packaging; later implement assignment contract with shared predictor |

Observed hazards to correct:

1. Numeric selection retains TWF/HDF/PWF/OSF/RNF while predicting machine failure. The flight analogue is admitting delay outcomes or causes. Use an allowlist before any transformation, including exploratory projections.
2. `normalize_numeric_data` fits scaling before random splitting. Full-data H-tests select features, and full-data PCA determines component count. All learned preprocessing/selection must fit on each training fold only.
3. Random stratified 70/30 splitting estimates a different scenario from future-flight deployment. Replace with calendar windows; never stratify by moving flights across the time boundary.
4. Part 3 reads the final PR-curve point as recall/F1. Compute decision metrics from actual class predictions; AP is a separate ranking metric.
5. Notebook variables are overwritten during sweeps: e.g. `rf` at comparison/export can be the last forest trial while cached predictions came from another fit. Store estimator, configuration, probabilities and metrics together under a run ID; verify exported predictions.
6. Binary `[:,1]`, 0.5 thresholds and `scale_pos_weight` do not transfer directly to three classes. Fix label/probability ordering and derive optional multiclass weights from training only.
7. Notebook training scales/ordinal-encodes Type and can retain failure flags; the API constructs raw sensors plus Type_L/M/H. Exporting only the estimator cannot resolve that mismatch. Persist and test the complete predictor.
8. L03 pyproject requires Python ≥3.12 while its Dockerfile uses 3.10, and declarations differ from the project's pinned environment. Do not copy its lockfile or replace project runtime pins without a tested compatibility decision.
9. Original L03 Docker uses COPY . . and broad dependencies. Keep current project allowlisting and runtime isolation; notebook/dev packages must not enter serving by accident.

## 4. Proposed artifact layout (to implement only after approval)

| Proposed path | Responsibility |
| --- | --- |
| `notebooks/01_flight_feature_analysis.ipynb` | Narrative adapted from L03, importing shared package functions; controlled outputs and fresh-kernel execution |
| `src/laia_flights/data.py` | Explicit aliases, typed normalization, eligibility/target construction, row identity and quality accounting |
| `src/laia_flights/features.py` | Raw-field allowlist, deterministic calendar/time derivations and model-specific fitted preprocessing |
| `src/laia_flights/evaluation.py` | Temporal splits, explicit-class metrics and subgroup summaries |
| `src/laia_flights/training.py` | Configured fitting, experiment records and complete predictor export |
| `configs/flight_baseline.yaml` | Data manifest, schema/feature version, split windows, seed, model and resource limits |
| `tests/` | Focused business-rule, leakage, unknown-category, split and serialization checks |
| `docs/feature-engineering/` | Source manifest specification, dictionary, quality findings and feature decisions |
| `docs/model-development/` | Experiment protocol/results, comparison and candidate model card |

These filenames are proposals, not existing modules. New narrative documents remain under docs; executable code belongs in code locations. Decide import/package setup and dependency groups before creating src files. Large data, Parquet, models, experiment stores and local caches stay outside ordinary Git; retain portable logical paths/configuration and checksum manifests. Small synthetic fixtures may be versioned. No generated artifacts should be created merely to make the tree look complete.

Keep current Iris entry points intact during early development. Later CI/CD integration must deliberately update training entry point, model package, explicit build context, smoke tests and model-integrity evidence together; inserting a flight pickle into Iris Delivery is not an integration.

## 5. Stepwise implementation and review gates

### Step 1 — Validate scope and contracts (next user decision)

Prepare the flight data dictionary and experiment specification before coding. Proposed starting predictor set: FL_DATE, OP_UNIQUE_CARRIER, ORIGIN, DEST, CRS_DEP_TIME, CRS_ELAPSED_TIME and DISTANCE. The eighth acquisition candidate, CRS_ARR_TIME, is an ablation. The evaluator field set remains unconfirmed: distinguish locally available fields from guaranteed evaluator inputs, document required/optional choices and seek instructor examples before freezing serving requirements.

Acquire the dataset plan's 19 fields for audit breadth, not as 19 model inputs. Labels/eligibility: ARR_DELAY, CANCELLED, DIVERTED. Additional fields are identity/calendar audit columns. No actual departure/arrival, delay causes or cancellation/diversion outcomes enter X or any derivative.

**Review artifact:** dictionary with source name/alias, role, type, availability, missing/unknown handling and proposed use; explicit assumptions list. **Gate:** requester validates initial features, first-stage scope, chronological protocol and acquisition route. Approval of choices is distinct from an express implementation request.

### Step 2 — Pilot source acquisition and resource sizing

After authorization, acquire one 2022 month from the verified official reporting-carrier table, geography All. Recommended pilot: January 2022, using the compact custom checklist; assess official pre-zipped content if acquisition friction warrants it. Verify live source links at acquisition time; do not invent archive URLs. Ask whether a team member already has data on VM1 before downloading duplicates.

Retain immutable original file/archive; record source/table/year/month, original filename, acquisition time, size, SHA-256, selected columns and geography. Check actual headers and aliases, encoding, dates, row counts, malformed values and archive integrity. Measure disk, read time and memory to choose monthly processing and Parquet strategy; do not load two years into pandas by default.

**Review artifact:** pilot schema, quality/exclusion preview, provenance and measured resource report. **Gate:** accept acquisition route/schema and processing/storage budget before repeating 23 more downloads. A single month verifies mechanics, not final model quality or seasonality.

### Step 3 — Implement and verify population preparation

Normalize explicit aliases; stop on unknown/conflicting required aliases. Separate predictor, label/eligibility and identity/provenance views with a stable internal row key. Require known noncancelled/nondiverted flags and finite numeric ARR_DELAY. Assign target without rounding: <15 on_time; ≥15 and <60 moderate_delay; ≥60 severe_delay. Negative delays are valid on_time; missing/infinite delays are exclusions.

Count mutually exclusive exclusion reasons and overlapping quality flags separately; reconcile raw = eligible + excluded. Investigate exact-source duplicates and composite-key collisions; never deduplicate identical feature vectors as if they were duplicate flights. Preserve severe/extreme valid delays. Define HHMM/2400, date, missingness, invalid duration/distance and quarantine policies from source evidence rather than guessing.

**Review artifact:** reproducible preparation report and focused tests (14/15/59/60 and fractional boundaries; negative/missing/infinite target; flag states; conflicting aliases; duplicate handling). **Gate:** same source/config produces identical eligible rows/labels and documented exceptions.

### Step 4 — Complete historical snapshot and freeze evaluation

Verify all 24 monthly partitions from 2022–2023; hashes, date coverage and counts must reconcile. Use column projection and partitioned typed storage. Freeze dataset ID and temporal manifest before target-informed exploration.

| Fold | Training window | Validation window |
| --- | --- | --- |
| A | Jan–Dec 2022 | Jan–Mar 2023 |
| B | Jan 2022–Mar 2023 | Apr–Jun 2023 |
| C | Jan 2022–Jun 2023 | Jul–Sep 2023 |
| Final holdout | Frozen procedure refit on Jan 2022–Sep 2023 | Oct–Dec 2023, once |

Start with fold A during iteration; confirm finalists on all development folds. Protect holdout outcomes from EDA/selection; mechanical schema/integrity checks are allowed. Create deterministic small training samples/fixtures with documented seeds and sampling units; comparative validation keeps natural class prevalence. Use the same records for candidates. Quantify group/class support and retain date blocks for uncertainty.

**Review artifact:** manifest, split counts/date extrema, no-overlap checks, fixture provenance and resource budget. **Gate:** accept the frozen evaluation specification before comparative modeling.

### Step 5 — Build shared features and the adapted notebook

Use the notebook sequence: objective/provenance → eligibility/leakage → splits → train-only EDA → baseline preprocessing → comparisons → feature decisions → export/reproduction. Organize sections around defendable questions, not leftover TODOs. Restart-and-run-all must work once implemented.

Derive month/weekday consistently from FL_DATE; parse HHMM to minutes with explicit validation and midnight convention. Do not subtract airport-local arrival/departure clocks to infer duration. Compare departure-hour bins and cyclic sin/cos representations. Treat airline/airport codes, IDs and flight number as nominal; never feed numeric IDs into sensor-style PCA/correlation.

Linear baseline: train-fitted numeric imputation/scaling and category encoding with deterministic unknown/missing behavior. Tree experiments use appropriate numeric/category treatment without compulsory scaling. Build the complete transformation/model pipeline once and reuse it in notebook, CLI and future serving.

Train-window EDA: missingness, distributions/quantiles, correlations of legal numeric variables, class proportions by hour/month/carrier/origin, sparse-group support and seasonality. Use bounded deterministic plot samples. Kruskal–Wallis uses all three classes, missing policy, effect sizes and FDR; dependence and large sample sizes limit p-value interpretation. Do not select solely by significance.

PCA/LDA are optional controlled experiments after an honest baseline: numeric branch only initially, categorical branch retained, fit within folds; LDA at most two components for three classes. Log component counts/loadings and select by temporal evidence. They are not baseline prerequisites.

**Review artifact:** notebook EDA, reusable pipeline contract and legality/quality table. **Gate:** validate hypotheses and preprocessing behavior, including invalid times and unseen categories, before expanding model search.

### Step 6 — Baselines, bounded challengers and ablations

Run Dummy majority baseline, multinomial logistic regression, and optional shallow tree for explanation. Compare unweighted and modest train-derived class weights. Proposed next main challenger remains LightGBM, following the project plan; choose XGBoost instead only after reviewing compatibility/learning value/resource measurements. A bounded forest is optional, not a required full-data sweep.

Initial budgeting proposal: a few fixed configurations for plumbing; expand to at most 15–30 challenger trials only after pilot timing/memory approval. Set threads, seeds and wall-time/memory limits from measured hardware. Early stopping and tuning use development windows. Avoid a Cartesian product of all projections, features, algorithms and weights.

Ablations on identical folds: schedule/calendar → add carrier/origin/destination → cyclic timing → scheduled arrival → route → optional flight number/identity alternatives. Keep historical outcome aggregates and external weather/aircraft features deferred until label availability and inference lookups are designed.

Metrics: provisional primary macro-F1; per-class precision/recall/F1/support; severe recall/AP; confusion matrix; balanced accuracy; accuracy as context; probability-based OvR per-class/macro ROC-AUC and optional OvO; log loss if probabilities retained. Use fixed on_time/moderate_delay/severe_delay mapping aligned to estimator classes. Undefined subgroup metrics are unavailable with support, never zero. Severe OvR curves are diagnostic; use argmax as the initial complete three-class decision policy.

Report monthly and airline/origin results with supports and coverage; paired day-block uncertainty for close candidates, plus training time, peak memory, artifact size and prediction latency. Record raw-feature grouped permutation importance/ablations rather than treating tree importance as causal evidence.

**Review artifact:** run-linked comparison, subgroup table and feature keep/drop rationale. **Gate:** requester accepts candidate configuration and tradeoffs before opening holdout. No promised score or arbitrary passing threshold is claimed before data evidence.

### Step 7 — Tracking, candidate export and reproduction

Tracking starts with the first comparative run, not after selection. Follow the class MLflow logging concepts while using a tested pinned environment, explicit configuration and project-appropriate access controls. Verify the existing tracking service before remote use; local run artifacts can preserve evidence while setup is pending. Creating experiments or registry entries in a shared service needs specific external-write authorization.

Record source SHA plus dirty status/source diff identity, original/prepared data hashes, schema/features/splits, environment versions, seed/threads, parameters, all fold/class/group metrics, costs and full pipeline artifact. Use immutable per-run records so tables and exports refer to the same fitted estimator. No automatic environment promotion.

Freeze the chosen procedure, refit through Sep 2023 and evaluate holdout once. If results trigger redesign, disclose holdout contamination rather than claiming independent final evidence. Optional refit on all 2022–2023 is a distinct artifact without that independent local holdout.

Verify complete-predictor serialization, raw-record offline predictions, class mapping, no label/eligibility dependency, unknown categories, identical results across batch composition/order and fresh-process load. Tests use freshly trained trusted fixtures; never inspect existing pickle binaries by loading them.

**Review artifact:** candidate model card, exact reproduction procedure, manifests, feature decisions and verified artifact checksums. **Gate:** accept a handoff candidate; this is not production approval.

### Step 8 — Separate integration and monitoring handoff

Supply CI/CD owner with versioned train entry point/config, data access expectations, complete predictor/environment, evaluation report, input examples and release identity. Retain the project's explicit context allowlist and source/model/image provenance protections. Later API work must preserve raw BTS `instances` → ordered `classifications`, shared preprocessing and validation/unseen-category behavior; confirm full evaluator schema first.

Carry raw airline/origin identity, stable record matching strategy, feature/prediction reference distributions and model/schema version into monitoring. Later future rounds must record predictions before outcomes, join delayed labels by validated IDs, and report label coverage, unmatched/ambiguous cases and subgroup degradation. L03 future_batch is conceptual inspiration only, not flight validation data. DVC/CT remain optional later work.

**Gate:** an independently requested integration plan/change with appropriate contract tests and operational evidence. No claim of deployment or full checkpoint completion at first-stage handoff.

## 6. Immediate validation proposal

Accept or revise these four choices first:

1. Build a new flight notebook using L03's sequence and shared reusable code; preserve original teaching material and current Iris service during early work.
2. Pilot one official January 2022 reporting-carrier month with the 19-field acquisition checklist; baseline uses seven legal raw fields, with scheduled arrival as a separate ablation and evaluator availability explicitly unresolved.
3. Use the existing expanding 2023 windows and protected Oct–Dec holdout; fit every learned transform/selection on training only.
4. Begin with Dummy + logistic regression; defer projections and costly challengers until baseline/resource evidence; retain LightGBM as proposed main challenger pending validation.

After these choices are validated, the next concrete deliverable is **Step 1's dictionary and experiment specification**. Data acquisition and executable implementation each follow their own explicit request. This sequencing lets the requester validate evidence and decisions rather than approve an unspecified implementation.
