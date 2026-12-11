# LAIA - Group 6

End-to-end MLOps project for **flight arrival-delay severity**, Advanced
Artificial Intelligence Laboratory 2026-2027.

## Contents

- [Project team](#project-team)

- [Start here: study, local execution and release status](#start-here-study-local-execution-and-release-status)

- [Notebook training and VM testing](#notebook-training-and-vm-testing)

    - [Categorical follow-up compared with mixed-feature search](#categorical-follow-up-compared-with-mixed-feature-search)

    - [Frozen mixed-feature release in CI and Delivery](#frozen-mixed-feature-release-in-ci-and-delivery)

- [Production access for evaluation](#production-access-for-evaluation)

- [Project baseline](#project-baseline)

- [How the feature and model study evolved](#how-the-feature-and-model-study-evolved)

- [Completed compact study — 6 December 2026](#completed-compact-study--6-december-2026)

- [Completed four-model temporal study — 7 December 2026](#completed-four-model-temporal-study--7-december-2026)

    - [How search differs from final training](#how-search-differs-from-final-training)

    - [Measured results, encodings and trade-offs](#measured-results-encodings-and-trade-offs)

- [Unreleased probabilistic-feature research and release decision](#unreleased-probabilistic-feature-research-and-release-decision)

    - [Research question and development sequence](#research-question-and-development-sequence)

    - [Model and feature comparison](#model-and-feature-comparison)

    - [Measured results and comparison boundaries](#measured-results-and-comparison-boundaries)

    - [Computational cost and required pipeline changes](#computational-cost-and-required-pipeline-changes)

    - [Why the production model was retained](#why-the-production-model-was-retained)

    - [Research potential and evidence still needed](#research-potential-and-evidence-still-needed)

- [Pipeline, model architectures and experimental evolution](#pipeline-model-architectures-and-experimental-evolution)

    - [Pipeline and component schematics](#pipeline-and-component-schematics)

    - [Model architectures and feature versions](#model-architectures-and-feature-versions)

    - [Graphs of results and evolution](#graphs-of-results-and-evolution)

    - [Feature store and integration required for future work](#feature-store-and-integration-required-for-future-work)

- [Infrastructure and deployment](#infrastructure-and-deployment)

- [Python execution flow](#python-execution-flow)

- [Docker images and deployed artifacts](#docker-images-and-deployed-artifacts)

- [Current state and evidence](#current-state-and-evidence)

- [Architecture and file ownership](#architecture-and-file-ownership)

- [Local setup](#local-setup)

- [Data, labels and legal predictors](#data-labels-and-legal-predictors)

- [DVC data versioning and pipeline lineage](#dvc-data-versioning-and-pipeline-lineage)

- [Notebook execution and exports](#notebook-execution-and-exports)

- [Configuring models, features and seeds](#configuring-models-features-and-seeds)

- [Training, ranking and one final model](#training-ranking-and-one-final-model)

- [Pipeline, configurations, variables and data splits](#pipeline-configurations-variables-and-data-splits)

    - [GitHub Actions overview](#github-actions-overview)

    - [What runs on commits, PRs and merges](#what-runs-on-commits-prs-and-merges)

    - [Implemented workflow gates](#implemented-workflow-gates)

    - [Identity, rollback and deliberate limits](#identity-rollback-and-deliberate-limits)

- [Serving and the batch API](#serving-and-the-batch-api)

    - [Extra fields, required fields and batch errors](#extra-fields-required-fields-and-batch-errors)

- [MLflow and release workflows](#mlflow-and-release-workflows)

- [Monitoring](#monitoring)

    - [Architecture, persistence and delivery](#architecture-persistence-and-delivery)

    - [Leaderboard modes and delayed labels](#leaderboard-modes-and-delayed-labels)

    - [Metrics, windows, retention and drift](#metrics-windows-retention-and-drift)

    - [Alerts, dashboard and CI/CD](#alerts-dashboard-and-cicd)

    - [Recorded validation, cutover and IP incident](#recorded-validation-cutover-and-ip-incident)

    - [Limits and operator references](#limits-and-operator-references)

- [Validation and troubleshooting](#validation-and-troubleshooting)

- [Documentation organization](#documentation-organization)

- [AI-assisted development and shared context](#ai-assisted-development-and-shared-context)

    - [Notebook feature study update — 2026-12-06](#notebook-feature-study-update--2026-12-06)

For the integrated study narrative, see the
[complete lifecycle, rationale, periods and run commands](docs/planning/PROJECT_LIFECYCLE.md).

## Project team

| Student | Student number | Class |
| --- | --- | --- |
| José Nuno Monsanto | 2006124316 | PL3 |
| André Silva | 2020228054 | PL2 |
| Bruno Su Du | 2022227171 | PL2 |
| Miguel Santos | 2024129272 | PL2 |

## Start here: study, local execution and release status

The [complete lifecycle and rationale](docs/planning/PROJECT_LIFECYCLE.md)
joins the first notebook, top-k exploration, exhaustive/staged search,
compact/temporal studies and later history/cascade work. It includes
[local search + train + validation commands](docs/planning/PROJECT_LIFECYCLE.md#5-run-local-search--final-training--validation),
[exact periods and why](docs/planning/PROJECT_LIFECYCLE.md#4-chronology-what-is-fitted-on-which-period-and-why),
test coverage and the remaining VM verification checklist.

**Branch matters:** this `final-steps` checkout starts at develop `264dc08`.
The 9-11 December operational-cascade implementation/results are on the
separate `feat/probabilistic-delay-features` branch, not integrated here.
Carried-over memory describes that later work; it does not change this
branch's code or reviewed four-model release. The lifecycle guide links its
pinned evidence rather than presenting it as deployed.

**Final research/release decision:** the probabilistic-history and two-stage
models remained experimental on `feat/probabilistic-delay-features`. They
were **not promoted to staging or production**: there was insufficient time
to commission the changed CI/CD, stateful feature history, DVC/monitoring
integration and full Q4 evaluation confidently. The existing production model
was retained. See the [research comparisons and decision](#unreleased-probabilistic-feature-research-and-release-decision).

**Why local-only training:** VM1's shared 6-vCPU/8-GiB resources host DVC,
MLflow, CI and staging; broad search/history work moved to the developer
machine. Local search/fitting uses 2022, validation uses January-September
2023, and the development/staging **VM1 tests frozen candidates on Q4 2023**.
Specifically, Delivery runs Q4 inference on `flight-training`; the subsequent
`flight-staging` job smokes/promotes the image on the same VM. Neither job
trains a replacement. VM2 serves production and VM3 hosts monitoring.

**Why CI also runs on the VMs:** moving CI from GitHub-hosted runners to
VM1's self-hosted runner avoids consuming the private repository's included
GitHub Actions compute allowance and potential paid overage, allowing more
frequent checks. These are runner-usage charges, **not charges per
authentication token**. Keeping execution beside private data/services also
supports tighter network, credential and deployment control. This is not
automatic isolation: PR code executes on VM1, so trusted contributions,
least-privilege credentials and runner hardening remain essential. GitHub
still orchestrates Actions; artifact/package storage and VM operation may
still incur costs. See the [decision and security trade-offs](docs/cicd/9_CI_ON_SELF_HOSTED_RUNNER_DECISION.md).

**DVC qualification:** completed original-ZIP studies and the later operational
replay are not an end-to-end DVC-managed search/train/validation pipeline.
There is no training DAG or automatic retraining/model upload. However, the
schedule-only CLI/notebook **already supports verified DVC development inputs
by default**; explicit local inputs bypass that adapter. It would be inaccurate
to call DVC entirely unintegrated. See [the precise boundaries](docs/dvc/0_SETUP_AND_USAGE.md).

**Which model wins:** mixed-feature LightGBM leads the 200k five-seed mean
(macro-F1 **0.386315**); ExtraTrees45 leads selected single-artifact scores
(**0.386895**). **The completed VM1 Q4 comparison selected ExtraTrees45**
(macro-F1 **0.351930** on **1,725,357** flights), registered as MLflow
`flight-delay-model` **version 13**, followed by successful Staging.
The latest observed production Deployment failed before that staging evidence
existed; this does not establish a VM2 rollout.
The later branch's operational cascade has a selected-rule
score of **0.426893**, but that rule was tuned on reused validation labels:
it is in-sample policy selection, not an independent test or proof of a
deployment win. Its matched five-seed comparison actually favored flat
LightGBM (0.406953 versus 0.404415). The last successful production record
instead identifies the earlier **decision tree, MLflow version 11**;
ExtraTrees version 13 has Q4/staging evidence, not a verified production
rollout. These are release records, not a fresh inspection of the live VM.

**Live GitHub check, 11 December:** CI and Staging are active; **Delivery and
Deployment are manually disabled**, despite their YAML definitions. See the
[Q4 results, release identities and run evidence](docs/planning/PROJECT_LIFECYCLE.md#verified-mixed-release-q4-and-staging-not-a-production-rollout).

For infrastructure, start with the [complete CI/CD chain](docs/cicd/2_CICD_SUMMARY.md),
[MLflow integration](docs/cicd/6_MLFLOW_DEVELOP_INTEGRATION.md),
[DVC guide](docs/dvc/0_SETUP_AND_USAGE.md) and
[Prometheus/Grafana monitoring architecture](docs/monitoring/0_ARCHITECTURE.md).
Repository configuration and historical evidence are not a fresh VM inspection.

## Notebook training and VM testing

The notebook selects encoding and imbalance recipes per model on 2022 flights and validates each finalist on January-September 2023. The release carries a frozen predictor and its effective feature configuration for every model and seed. Only the development/staging VM1 release evaluation reads the real October-December 2023 (Q4) test population. MLflow records every finalist and registers the winning predictor. The staging and production services use the same image digest.

Start with [the compact experiment](configs/training/compact.json), [the notebook](notebooks/01_flight_feature_analysis.ipynb) and [the compact-search guide](docs/model-development/COMPACT_SEARCH.md). The notebook's default study keeps all predictor quantities, compares **48 encoding recipes × three imbalance policies** for forest, XGBoost and LightGBM on two chronological 2022 windows, then searches a small grid for the best two pairs per family. Its base workload is **975 fits**, including five final seed refits per model; GPU-first execution admits **1,625 attempts** including possible CPU retries. DVC inputs are the default, with an explicit local-data override. The notebook keeps descriptive feature statistics and training-only PCA/LDA diagnostics; projections do not enter these predictors. Frozen release files are unchanged until a matching export is reviewed.

**Completed mixed-feature study (7 December):** [temporal-large.json](configs/training/temporal-large.json)
extends the compact protocol to four expanding 2022 windows, all three policies
for LightGBM/CatBoost/ExtraTrees and natural external input for internally
Balanced RF, with three encoding-diverse finalists per family. It adds five-seed learning
curves at **50k/100k/200k** nominal training rows; **200k is designated for export
in advance**. Base workload: **2,364 fits**, plus 60 validation evaluations;
GPU-first execution admits **3,738 attempts**, including possible CPU retries.
The experiment completed **2,352 actual fits and 60 final validation
evaluations in 1h22m20.68s**, using original local data,
not DVC lineage. LightGBM leads the 200k five-seed mean macro-F1 (**0.386315**);
severe precision remains only **12.22–12.67%**. All four selected artifacts
were verified locally at study completion; the subsequent mixed-release
Delivery/Staging result is recorded in the lifecycle guide. Production remains
unverified.
See [the full report, all sizes/seeds and provenance](docs/model-development/experiments/2026-12-07-four-models/REPORT.md)
and [the rationale, safeguards and run instructions](docs/model-development/TEMPORAL_LARGE_SEARCH.md).
The original three-family study has verified local results: all 45 final fits/evaluations
are saved and both bundles pass verification after an aggregate-only
export repair, without retraining. See [results and repair provenance](docs/model-development/TEMPORAL_LARGE_SEARCH.md#completed-local-results-and-export-repair).
The notebook default and all earlier study artifacts remain preserved.

**Generic protocols:** the engines now use configured model families, compatible
training policies, windows, seeds, shortlists and grid/learning-curve sizes.
The opt-in [six-model configuration](configs/training/generic-six-models.json)
adds native-categorical CatBoost, ExtraTrees and internally Balanced Random
Forest. Those three additions have now been tested against LightGBM in the
completed four-model temporal study. The six-model preset itself has not been
run; adapter support is distinct from measured model quality and release
adoption. See [configuration rules and compatibility](docs/model-development/GENERIC_PROTOCOLS.md).

**Latest completed schedule-only follow-up on this branch: fixed categorical study, 8 December:**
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
preserved. The **fresh run completed 2,112 classifier fits and 60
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

### Frozen mixed-feature release in CI and Delivery

The default reviewed bundle contains
**only these four frozen predictors from the 7 December study**:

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

Both CI and Delivery already default to this manifest; no workflow default or
GitHub variable change is required. A develop-targeting **PR** runs the frozen
contract check. When enabled, Delivery runs **only after successful same-repository CI on a
develop push**, normally after the reviewed merge—not merely on this branch push
or PR creation. Delivery verifies this bundle and uses the separately versioned
Q4 population for frozen inference/model comparison, MLflow and packaging;
staging/deployment keep their existing gates. Local preflight and CPU prediction
smoke checks do not prove a remote run or deployment succeeded. The
[subsequently verified Delivery and Staging runs](docs/planning/PROJECT_LIFECYCLE.md#verified-mixed-release-q4-and-staging-not-a-production-rollout)
do establish the mixed bundle's Q4 selection and accepted staging, not a
successful production rollout.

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

**Deployment boundary:** the last successful production record identifies a
schedule-only decision tree whose recipe includes scheduled arrival. Neither
the mixed-release staging result nor the later probabilistic research proves
a replacement production rollout. The loaded OpenAPI contract remains the
authority for the live service's accepted inputs.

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

The historical release configuration in `configs/training/notebook.json` compares logistic regression and a decision tree: 24 complete recipes × five seeds × five chronological folds, plus ten final fits, gives **610 fits**. It remains available for compatibility with the earlier frozen release. The compact notebook default selects forest, XGBoost and LightGBM; the latest completed temporal study compares LightGBM, CatBoost, ExtraTrees and Balanced RF. Source and configuration changes do not replace deployed artifacts automatically.

## How the feature and model study evolved

1. **Flight baseline and exploratory notebook.** We established the three arrival-delay labels, pre-departure input contract, chronological 2022 development / January–September 2023 validation / Q4 VM boundary, and a categorical/robust baseline. Earlier notebooks compared date/clock encodings and representations: the documented October study had 72 configurations; November studies used 36 encoding/scaling candidates, chronological folds, conditional ablations and a later 10,000-row/five-seed repeat. Small margins and large fold variability prevented treating the exploratory ranking as proof of the best recipe. The [baseline study](docs/feature-engineering/7_BASELINE_FEATURE_STUDY.md) and [five-seed report](docs/feature-engineering/8_FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md) retain their actual results and limitations. Some historical Q4 analysis predates this study; those observations are not a pristine encoding-selection dataset.

2. **Ranked top-k source selection and the larger ablation ambition.** The old method ranked eight raw-source groups using fold-local association/stability evidence and tested ranked prefixes, top-1 through top-8, jointly with model settings. It could miss useful interactions between individually weak variables. Eight prefixes alone are not computationally infeasible; the expensive part was multiplying recipes, folds, seeds and inner parameter searches. The subsequent attempt to cover all derived-feature combinations was much larger: 28 encoding candidates yielded **591,871 compatible nonempty subsets**, crossed with none/PCA/LDA alternatives, model settings and seeds. The [joint-search design](docs/model-development/DERIVED_FEATURE_ABLATIONS.md) removed repeated nested grids; caching, resumability and bounded parallel/GPU support followed. Even then, conditional measured-throughput extrapolations put the complete study in years, with excessive report/catalog memory. We did not run that full exhaustive study. Top-k scoring was retired from the notebook; violin plots, Kruskal–Wallis H, Cramér’s V, Spearman correlation, encoding and subgroup analysis remain descriptive evidence.

3. **Bounded derived-feature/PCA/LDA study.** The [staged implementation](docs/model-development/STAGED_SEARCH.md) sampled 500 subset/projection pairs per family, screened on 2,000 rows, promoted survivors to three chronological folds on a 10,000-row reservoir, tuned parameters, tried local changes and confirmed candidates before five final seeds. The completed [21-archive run](docs/model-development/experiments/2026-12-06-staged/REPORT.md) made **4,200 fits in 31m 10s**, with peak summed RSS **2.81 GiB**. It retained 15 models and exported three local VM candidates; it was not exhaustive over all subsets or trained on all raw flights.

4. **Why those candidates were held locally.** [Exact frozen-model diagnostics](docs/model-development/experiments/2026-12-06-staged/ANALYSIS.md) reproduced selected validation macro-F1 of **0.3417 / 0.3363 / 0.3370** for RF/XGBoost/LightGBM, with severe recall only **4.11% / 3.58% / 3.71%**. Training macro-F1 was **0.9998 / 0.6825 / 0.7157**, showing end-to-end overfitting. All winners used LDA-all, reducing **680 / 353 / 394 encoded columns to two axes**. No unprojected recipe survived initial promotion; all 15 tuning parents were LDA-all. A few late unprojected rechecks inherited parameters tuned under LDA, so they were not a fair separately tuned comparison. The initial screen actually fitted only 996 flights, including **69 severe examples**; final training had only **733 severe examples** and no class weighting. About 88–89% of severe validation flights were called on time. Small minority support, unweighted learning, high capacity and representation/search concentration are plausible contributors; the measurements do **not** isolate imbalance as the sole cause or prove that PCA/LDA are intrinsically unsuitable.

5. **Current compact design: retain information, compare encodings and imbalance policies.** We now retain carrier, origin, destination, duration, distance, calendar components and both scheduled clocks in every candidate. We compare **48 grouped encoding recipes** (three calendar styles × four departure-clock styles × four arrival-clock styles), with **natural/unweighted, natural/class-weighted and unique class-balanced/unweighted** training. Two fixed 2022 seasonal windows fit up to **10,000 actual training rows each**, with natural holdouts. The top two encoding/policy pairs per family get eight regularization settings. One winner per family is refitted for seeds 42–46 on at most **50,000** eligible 2022 records (49,998 for exact three-class balance), then evaluated on one natural 2023 validation sample. Total cap: **975 CPU fits**, plus 15 validation inference evaluations. This trades mixed-encoding/seasonal coverage for speed; it is not an exhaustive or globally optimal search.

6. **Broader temporal evidence and a larger-sample learning curve.** The
   [all-policy temporal-large study](docs/model-development/TEMPORAL_LARGE_SEARCH.md)
   extends the completed compact experiment.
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
   basis from the five-seed mean. This was study-time evidence; the later mixed
   release adoption and Q4 result are recorded separately above.

**Why year and projections are excluded now.** Year is constant in 2022 training, so it cannot learn a predictive year effect for 2023; it was already absent from the active derived-ablation catalog, although legacy profiles include it. Its removal is justified by the training domain, not by an isolated measured score gain. We retain `FL_DATE` for chronology and derivation. PCA/LDA are removed from the current training search to preserve the original encoded information and avoid the observed early concentration/two-axis bottleneck. PCA did not win the previous study; that is not proof that it is always harmful. Both remain notebook-only, training-period diagnostics for the current study. Class-balanced and weighted fits are evaluated empirically rather than assumed to cure overfitting; validation/test retain real prevalence, and actual supports, matrices and probability metrics are saved.

The compact implementation is locally testable and resumable; **the first full compact BTS run has now completed (results below)**. The earlier 45–90 minute three-policy allowance was a planning estimate; the observed completed journal interval was 27m46s. Existing baseline, exhaustive and staged configurations/results are historical references, not the current notebook default. See [the executable protocol, grid values, fit accounting and handoff](docs/model-development/COMPACT_SEARCH.md).

## Completed compact study — 6 December 2026

The compact experiment completed and both the full and selected-only bundles passed contract/hash verification. These are **means over five final seeds on the same naturally imbalanced 10,000-flight 2023 validation sample** (7,793 on-time, 1,452 moderate, 755 severe):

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
bundle. At study completion it had not been transferred/adopted; its four
selected artifacts were later adopted and evaluated by Delivery. The largest selected blob,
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

**Historical measured three-family follow-up (2,061 fits/45 final evaluations):** the experiment output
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
export LAIA_NOTEBOOK_EXPERIMENT=configs/training/temporal-large.json
export LAIA_NOTEBOOK_OUTPUT_DIR=artifacts/my-temporal-notebook-study
```

Then run the notebook training/export cells with the complete verified
development-only manifest, or follow the
[explicit-input CLI and resume instructions](docs/model-development/TEMPORAL_LARGE_SEARCH.md#run-commands).
Use a new output directory; preserve every completed run. The December7
four-model run used original ZIPs via `--data` to preserve input comparability
without DVC restoration. It claims no DVC lineage.
Successful local completion/verification is not approval for release.

## Unreleased probabilistic-feature research and release decision

After the schedule-only release work, a separate study explored whether
**earlier flights' outcomes could improve pre-departure arrival-delay
severity prediction**, particularly the precision/recall trade-off for severe
delays. The implementation and experiment records are preserved on
[`feat/probabilistic-delay-features`](https://github.com/LAIA-Project/LAIA/tree/70b767570fb463a7fd5ea9194c7ae02c26459b39).
They are not part of this branch's serving implementation.

The final decision was to preserve this research without releasing it,
retaining the existing production model.

### Research question and development sequence

1. **Start from the schedule-only limitation.** Larger samples, alternative
   encodings and four model families still produced many false severe alerts.
   The mixed-study models achieved roughly 12-13% severe precision locally.
   More hyperparameter search alone did not resolve this. Route, carrier and
   airport conditions can persist, motivating the use of earlier outcomes.
2. **Test historical aggregates with a controlled baseline.** The first
   paired LightGBM study added ten smoothed route/route-time aggregates while
   retaining the same schedule recipe, target rows and training policy.
   This separated the historical-feature question from a new broad search.
   Gains were small and not uniform across training sizes or seasonal windows.
3. **Simplify to a probability distribution and handle cold starts.**
   A duration-aware kernel summarized eligible history as
   `P(on_time)`, `P(moderate_delay)` and `P(severe_delay)`.
   Circular departure-time similarity used a 60-minute bandwidth; scheduled
   duration used 20 minutes. Hierarchical smoothing backed off from specific
   route/weekday/month/time combinations to broader origin/global groups,
   using `(weighted_count + 10 * broader_probability) / (weight_sum + 10)`.
   Empty groups inherited broader estimates. A history-aware LightGBM member
   handled covered rows; a separately fitted schedule-only member handled
   rows without history. This **cold-start routing pair is not the later
   disruption/severity cascade**.
4. **Test a conditional model rather than only adding features.**
   The cascade used LightGBM for any delay and CatBoost for severe delay
   conditional on delay. It tested whether two related decisions could use
   different estimators and an explicit alert policy. A matched flat
   LightGBM comparator used the same enriched inputs. With `d=P(delay)` and
   `s=P(severe|delay)`, the composed probabilities were
   `P(on_time)=1-d`, `P(moderate)=d*(1-s)`, `P(severe)=d*s`.
   A later logistic calibrator and class multipliers separated probability
   estimation from the final decision rule. Errors in the first stage can
   propagate; this factorization does not guarantee a better classifier.
5. **Adapt research to actual delayed callbacks.** A separate operational
   replay shared feature assembly with serving and persisted requests,
   outcomes and historical context. Its initial policy produced no severe
   alerts, so decision-policy diagnostics explored the trade-off rather than
   assuming a successful fit implied useful predictions. Later tuning reused
   the 2023 validation labels; those scores must be labelled in-sample.

**Availability is part of the feature definition.** History used only earlier
eligible outcomes, excluded the target flight and retained natural class
frequencies independently of classifier weighting. Timezone/DST, `2400`,
arrival rollover and contradictory times required explicit checks.
Retrospective BTS arrival/receipt times simulate availability; they do not
prove that a live data feed existed. A deployed system must distinguish
**event time** from **server receipt time** and admit only information
available before the prediction cutoff. Actual target arrival delay,
actual duration, future labels, unverified weather/aircraft assignments and
complete live airport queues were not legitimate replacement inputs.

### Model and feature comparison

| Model or study | Inputs and architecture | Operational difference |
| --- | --- | --- |
| Retained production release: decision tree, seed 42 | Encoded schedule/calendar sources; one flat three-class predictor | Packaged predictor; does not need a probabilistic-history store |
| Reviewed mixed release: LightGBM, CatBoost, ExtraTrees, Balanced RF | Same schedule quantities, selected family-specific encodings/policies; four frozen finalists | VM1 Q4 comparison selected ExtraTrees45; staging success is separate from production |
| Paired historical LightGBM | Fixed schedule recipe plus ten route/route-time historical aggregates | Requires cutoff-safe rolling history; no new encoding/grid search |
| Kernel-history LightGBM routing pair | Schedule recipe plus three normalized historical probabilities, with a schedule-only fallback | Must reproduce kernel/backoff calculations and observe history/fallback coverage |
| Matched enriched flat LightGBM | 30 logical inputs: schedule, six moderate/severe priors for route/carrier-origin/origin-hour, traffic, recent delays, volatility and calendar context | Research control for the cascade; 780 encoded dimensions |
| Research LightGBM/CatBoost cascade | Same 30 inputs; any-delay stage plus severe-given-delay stage, calibration and policy | 780 encoded disruption dimensions and 30 native-category severity columns; extra fitted/calibrated components |
| Operational seed-42 cascade | Shared replay/serving feature code, callback history, request-scoped traffic and selected policy | Persistent SQLite state, verified bootstrap seed, delayed-label lifecycle and a different release/runtime path |

### Measured results and comparison boundaries

Local studies use a natural **10,000-flight January-September 2023** sample
(7,793 on-time, 1,452 moderate, 755 severe). Schedule-only temporal models
were fitted on 2022 samples up to 200k after chronological search. The
hierarchical study instead used **200k January-September 2022 for training,
10k October for calibration and 10k November-December for decision selection**,
with conservative 48-hour availability buffers. These later partitions
prevent classifier fitting, calibration and policy fitting from sharing
the same training role.

The table gives context, **not one controlled leaderboard**. Five-seed means,
single deployed artifacts and in-sample policy selection are different
estimands. Even where class counts match, exact row identity across the
original mixed study and later history study was not independently
established. Only the paired comparisons below isolate their respective
within-protocol changes.

| Local validation evidence | Macro-F1 | Accuracy | Severe precision | Severe recall | Basis |
| --- | ---: | ---: | ---: | ---: | --- |
| Recorded production decision tree | 0.324825 | 75.960% | 16.670% | 1.190% | Deployed artifact re-scored in the history comparison; not a new live-service measurement |
| Mixed LightGBM | 0.386315 | 53.740% | 12.670% | 41.325% | Five-seed mean, 200k |
| Mixed CatBoost | 0.379646 | 51.952% | 12.335% | 47.205% | Five-seed mean, 200k |
| Mixed ExtraTrees | 0.384796 | 53.996% | 12.362% | 45.325% | Five-seed mean, 200k; not selected-seed or Q4 score |
| Mixed Balanced RF | 0.377258 | 51.800% | 12.222% | 48.636% | Five-seed mean, 200k |
| Enriched flat LightGBM | **0.406953** | 76.150% | 32.260% | 7.950% | Five-seed matched hierarchical-study control |
| Research cascade | 0.404415 | 76.270% | **33.920%** | 8.770% | Five-seed matched hierarchical study |
| Operational cascade, selected policy | 0.426893 | 66.460% | 16.940% | 26.890% | **In-sample policy selection**, one fitted seed; not an independent improvement |

**Historical-feature paired tests, five-seed means at 200k:**

| Controlled change | Baseline → history macro-F1 | Severe precision | Severe recall | Severe average precision | Baseline → history wall time |
| --- | --- | --- | --- | --- | --- |
| Ten historical aggregates | 0.380738 → 0.382592 (+0.001854) | 12.422% → 12.758% | 42.384% → 47.550% | 0.130204 → 0.129914 | 27m45.40s → 66m28.44s |
| Duration-aware probability kernel/router | 0.383985 → 0.386398 (+0.002413) | 12.824% → 13.256% | 43.311% → 43.841% | 0.128582 → 0.135935 | 34m47.74s → 1h31m08s |

The aggregate arm lost accuracy (53.310% → 51.986%) and slightly worsened
severe ranking despite better macro-F1/recall. The kernel arm improved
accuracy (53.410% → 54.334%); its selected seed detected 331 rather than
327 severe cases and reduced false severe alerts from 2,223 to 2,166.
About 86.7% of its severe alerts were still false. These are modest gains
at substantially higher cost, not proof of operational usefulness.

**The cascade was not the matched macro-F1 winner.** Flat LightGBM scored
0.406953 versus 0.404415. The cascade detected 66.2 rather than 60.0 severe
cases per 10k on average, with 129.4 rather than 126.0 false severe alerts.
Both missed most severe flights. Its development continued to investigate
separate disruption/severity estimation and alert control, not because it
had demonstrated architectural superiority.

For the separate operational replay, policy `[1, 2, 1]` scored 0.35143
macro-F1 with **zero severe predictions**. Searching multipliers without
refitting eventually selected `[1, 3.5, 6.481417095341909]`, with 203 severe
detections, 995 false severe alerts and 552 missed severe cases. The
0.426893 score used the same labels that selected the policy across
6,400,640 finite-example decision regions. A 50%-recall alternative reached
50.07% recall but only 13.89% precision, 2,344 false severe alerts and
0.40021 macro-F1. Greater recall was not a free improvement.

**Q4 release evidence is a separate comparison.** On 1,725,357 eligible
October-December 2023 flights:

| Frozen artifact | Q4 macro-F1 | Accuracy | Severe precision | Severe recall | Release evidence |
| --- | ---: | ---: | ---: | ---: | --- |
| Production-record tree, seed 42 | 0.332676 | 82.581% | 6.413% | 0.589% | Successful 7 December deployment; exact serving artifact, not legacy five-seed aggregate |
| ExtraTrees45 | 0.351930 | 57.486% | 6.744% | 33.645% | 8 December Q4 winner and successful staging |
| LightGBM42 | 0.348256 | 55.999% | 7.158% | 30.070% | Same mixed-release Q4 comparison |
| CatBoost44 | 0.340721 | 54.315% | 6.405% | 33.255% | Same mixed-release Q4 comparison |
| Balanced RF46 | 0.328222 | 50.309% | 6.230% | 43.650% | Same mixed-release Q4 comparison |
| New probabilistic/operational models | **Not evaluated** | — | — | — | No completed new-model Q4 run or staging promotion |

Q4 was already used in earlier studies and selects a family in the mixed
release: it is not pristine independent testing. **Do not compare the
operational 0.426893 local tuned score with these Q4 scores as a measured
production gain.** The latest successful production artifact is bound to
[Deployment 47880120419](https://github.com/LAIA-Project/LAIA/actions/runs/47880120419),
MLflow version **11**, predictor SHA-256
`d22340b828e96196312d28f99481aabf11686ff33ab5ee9c30971ed72b302edb`
and image digest
`sha256:ad6fd320ac84aea8234a8e81a23ab9ac882081f892b388ce4be1a54032ed96c6`.
The 11 December read-only check found no later successful Deployment among
the eight latest runs. The running VM was not probed, so these identify the
last verified deployment, not independently verified current serving bytes.

### Computational cost and required pipeline changes

Historical-feature preparation is not simply another classifier fit.
It scans/indexes earlier flights and replays availability for every target;
features must agree between training, evaluation and serving. The full
hierarchical preparation indexed **11,843,885 source rows**. A separate
operational replay exhausted its **four-hour limit before fitting began**
and needed recovery. These measurements, and the paired-study runtimes
above, motivated local execution rather than competing for VM1's shared
6-vCPU/8-GiB resources.

| Area | Work required by the probabilistic approach | Remaining release risk |
| --- | --- | --- |
| History preparation/training | Point-in-time indexing/replay, smoothed probabilities, classifier fits, calibration, policy freezing and matched baselines | Multi-hour preparation, recovery provenance gaps and no full-Q4 runtime evidence |
| CI/CD | Tests for availability/parity/callbacks/state; admit exact candidate/source; a separate chronological no-fit Q4 replay; bind seed/report/image through Delivery, Staging and Production | Local branch implementations and tests existed, but did not commission the new remote chain or authorize promotion |
| DVC | Version not only ZIPs/model bytes but also reviewed history/seed identities, timezone/feature contracts and replay lineage | Candidate/research bundles were stored and later synchronized; storage alone is not integrated search/train/validation or verified seeded deployment |
| MLflow and packaging | Record both classifier stages, calibrator, policy and feature/seed contracts; package exact runtime and candidate | Registered schedule-only models cannot be replaced by changing an alias or swapping one predictor file |
| Serving | Persistent callback/history database, cutoff checks, seed binding, cold starts, concurrency, restart and backup/restore | A real-candidate single-flight request with a 550,398-row seed took **72.636s**, above the **30s** target; synthetic empty-history speed was not representative |
| Monitoring | Preserve request/label identity and VM3 forwarding; observe history availability/freshness, fallback rates, calibration/alert trade-offs, latency and subgroup support | New state/shipper path needed end-to-end commissioning; ordinary ledger retention can delete history still required for features |
| Q4 and history handoff | Replay October-December in order without refitting; ingest only earlier available outcomes; export a cutoff-safe January seed and provision the same verified bytes on the target VM | October seed provisioning was preparation, not a completed Q4 test, January handoff or staging rollout |

The verified October seed contained **550,398 rows (~422 MiB)**. The
unintegrated feature-store optimization prototype reduced feature assembly
from 62.854s to 31.943s on its synthetic workload, with 7,688.526s of
up-front materialization; even assembly alone still exceeded 30s.
Those are local measurements, not target-VM benchmarks or a solved
end-to-end latency problem. An August-September bootstrap cannot provide
January's recent 14/30-day history without newer eligible outcomes.

### Why the production model was retained

There was insufficient remaining project time to change and confidently
validate **all** of CI/CD admission, DVC/history lineage, monitoring,
stateful serving, full Q4 replay and seed handoff. The measured latency
failure, incomplete live-data availability evidence and selection-biased
metrics made a rushed replacement unjustified. The decision was therefore
to **retain the existing production model and release path**, rather than
promote an incompletely validated research model.

The developments were saved on `feat/probabilistic-delay-features` but
**never promoted to staging or production**. Git branch publication,
candidate uploads to the VM1 DVC store and October seed provisioning did
occur; these are distinct from a staged/running service. No new-model Q4
result exists to report. This preserves substantial research and engineering
work without presenting it as a completed release or a failed live rollout.

### Research potential and evidence still needed

The results justify further investigation, **not a numerical forecast of
future performance**. Historical probabilities supplied a small matched
gain; calibrated enriched models demonstrated a different precision/recall
operating region; the policy sweep exposed a tunable alert-cost trade-off.
With more time, credible next experiments would include:

- Better history coverage, measured cold-start behavior and real callback
  receipt delays, with parity and exclusion/support diagnostics.
- More efficient indexed/materialized history, bounded retention and
  representative seeded latency/concurrency tests on the actual VMs.
- Calibration and decision-policy selection on dedicated earlier data,
  followed by a matched flat-versus-cascade operational comparison on a
  later period unused in selection.
- Full frozen Q4 replay, reproducible seed handoff and staged monitoring/
  rollback/restore checks before any new release decision.

These could improve reliability, feature availability, latency or the
precision/recall balance. They might also show that flat LightGBM is preferable
or that the historical features do not justify their cost. No supported claim
can be made that more work would necessarily beat the retained production
model on unseen flights.

Pinned evidence: [development and kernel study](https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/PROJECT_EVOLUTION_SINCE_PR_52.md),
[paired aggregate study](https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/experiments/2026-12-09-paired-history/REPORT.md),
[matched hierarchy comparison](https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/experiments/2026-12-10-hierarchical-full.md),
[operational policy diagnostic](https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/experiments/2026-12-11-operational-decision-diagnostic.md)
and [uncommissioned release work](https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/OPERATIONAL_CASCADE_WORKPLAN.md).

## Pipeline, model architectures and experimental evolution

The schematics below describe the implemented **schedule-only release path**
and the **separate historical-feature research**. Research storage, a local
prototype and a staged image are different from a production deployment.
Figures use saved aggregate evidence; no new model was fitted or scored to
produce them. Exact chart inputs are preserved in
[chart-data.json](docs/report/evidence/chart-data.json) and the original
study records linked below. Diagrams have editable Graphviz sources alongside
vector/PDF and PNG versions in `docs/report/figures/`.

### Pipeline and component schematics

![Schedule-only lifecycle and separate research boundary](docs/report/figures/lifecycle.png)

**Lifecycle.** Search, fitting and January–September validation run locally;
VM1 checks the frozen bundle and evaluates Q4 without fitting, then logs and
packages the winner. Staging and production preserve artifact/image identity.
The last successful production record remains tree/version 11; the later
ExtraTrees/version 13 completed Q4 and staging. Delivery and Deployment were
observed manually disabled on 11 December, so the arrows describe the source
design rather than an assertion of a currently enabled automation chain.

![Four-window encoding search and frozen final training](docs/report/figures/search.png)

**Search versus final fitting.** Four later-date holdouts select the recipe
on 2022 alone; transformations and training weights are fitted separately in
each window. Recipes freeze before fitting nested 50k/100k/200k samples with
five classifier seeds. The natural 2023 sample measures the curves and
selects a seed at the **prespecified 200k export size**. There is no warm start,
new grid at each size or validation-based choice of export size.

![Prediction persistence, delayed labels and monitoring components](docs/report/figures/monitoring.png)

**Monitoring.** Prediction persistence, independent shipping, central label
matching, support-aware subgroup reports, drift, dashboards and alerts have
separate responsibilities. Event IDs survive retries; acknowledgements follow
durable central ingestion. A label callback arrives after prediction and is
joined by request/mode/row position. The prediction ledger is not automatically
a feature store. Monitoring does not automatically retrain or promote models.

### Model architectures and feature versions

![Schedule-only classifier architectures](docs/report/figures/flat-architectures.png)

**Flat architectures.** Logistic regression uses linear logits; a decision
tree uses one recursive partition; RF/ExtraTrees/Balanced RF average tree
probabilities with different randomness/balancing; XGBoost/LightGBM/CatBoost
build additive boosted trees. The current CatBoost adapter retains native
categories. Historical staged projections precede the classifier and are
absent from current compact/temporal predictors. These are architectural
schematics, not learned tree visualizations or a claim that every registered
family completed a full study.

The staged experiment's selected subsets differed materially from the later
full-information studies. This table records that difference rather than
calling every version “the same features.”

| Version | Calendar/clock selection before projection | Other sources retained | Representation |
| --- | --- | --- | --- |
| Staged RF | Categorical month/day, numeric weekday/departure hour, cyclic arrival minute | Carrier, origin, destination, scheduled duration; no distance | 680 encoded columns → 2 LDA axes |
| Staged XGBoost | Numeric month/day/weekday/departure minute/arrival minute; categorical arrival hour | Carrier, destination; no origin/distance/duration | 353 → 2 LDA axes |
| Staged LightGBM | Cyclic day/weekday/departure hour/minute/arrival hour; categorical arrival minute; no month | Carrier, destination; no origin/distance/duration | 394 → 2 LDA axes |
| Compact and temporal families | All calendar and scheduled-clock quantities, selected family-specific encodings | All eight cleared raw sources | No PCA/LDA; year omitted |
| Fixed categorical follow-up | Categorical month/day/weekday and separate departure/arrival hour/minute | Same eight sources; distance/duration numeric | Native CatBoost categories; otherwise one-hot |
| Ten-aggregate historical LightGBM | Fixed numeric-calendar/numeric-departure/cyclic-arrival recipe | Schedule + route and route/time: three class probabilities, count and unavailable indicator each | Ten added values; point-in-time history |
| Kernel/router LightGBM | Same fixed schedule recipe | Schedule + one three-class probability distribution; schedule-only fallback | Three added values; smoothed kernel/backoff |
| Enriched flat and conditional research | Schedule/calendar plus priors and contextual blocks below | Same 30 logical inputs in matched flat/cascade comparison | Flat/disruption: 780 encoded dimensions; severity: 30 native-category/numeric columns |
| Operational cascade | Shared replay/serving feature assembly with callback receipt checks | Request-scoped context and persistent seeded outcome history | Two stages, calibration and frozen decision rule; unreleased |

Source: [staged diagnosis and exact selected features](docs/model-development/experiments/2026-12-06-staged/ANALYSIS.md),
[mixed selection summary](docs/model-development/experiments/2026-12-07-four-models/selection-summary.json)
and the [pinned research implementation](https://github.com/LAIA-Project/LAIA/tree/70b767570fb463a7fd5ea9194c7ae02c26459b39).
“Logical input” and “encoded dimension” are different units: cyclic features
expand into pairs and nominal categories can expand into many indicators.

![Historical aggregates, kernel probabilities and cold-start routing](docs/report/figures/history-router.png)

**History assembly.** Earlier outcomes enter only when available before the
target cutoff, with target identity excluded and natural class frequencies.
The aggregate arm adds ten values. The kernel arm weights circular departure
time (60-minute bandwidth) and scheduled duration (20 minutes), then smooths
specific estimates toward broader groups with mass 10. Its history-aware and
schedule-only fallback members form a routing pair; this is separate from the
conditional cascade below.

![Conditional disruption/severity architecture and matched flat control](docs/report/figures/cascade.png)

**Cascade.** LightGBM estimates `d=P(delay)` and CatBoost estimates
`s=P(severe|delay)`. The three probabilities are `1-d`, `d*(1-s)` and `d*s`.
Logistic calibration and class decision multipliers follow on separate later
2022 partitions in the research protocol. Calibration and an alert decision
rule serve different purposes. The five-seed matched flat control scored
**0.406953** macro-F1 versus **0.404415** for the cascade.

| Enriched research feature block | Logical columns | Definition |
| --- | ---: | --- |
| Schedule/calendar | 14 | Carrier/origin/destination, distance/duration, numeric month/day/weekday/departure hour/minute and cyclic arrival hour/minute pairs |
| Historical class priors | 6 | Moderate/severe probabilities for route, carrier–origin and origin–hour |
| Arrival-history context | 2 | Origin–hour severe rate over 30 days; origin arrival-delay volatility over 14 days |
| Scheduled traffic | 4 | Scheduled origin/destination departures/arrivals in defined windows |
| Recent departure context | 1 | Earlier origin departure-delay mean in the preceding two hours |
| Additional calendar | 3 | Departure minute-of-day sine/cosine; days to US federal holiday |
| **Total** | **30** | No weather, aircraft-chain assignment or complete live airport queue |

The research used reconstructed final schedules/event availability; these are
not verified live feeds. Operational request-scoped traffic is not a full
airport queue. Event occurrence and server receipt must both precede the
prediction cutoff. Full feature definitions are in the
[pinned research feature assembly](https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/laia_flights/features/hierarchical_research.py).

### Graphs of results and evolution

Early scores have different sample sizes and assessment roles; retain these
boundaries when discussing the whole development history.

| Early study/artifact | Assessment population | Macro-F1 | Severe recall |
| --- | --- | ---: | ---: |
| Acquisition logistic pilot | 2,000 January 2023 flights; 164 severe | 0.309377 | 1.22% |
| Numeric/PCA-95/tree pilot leader | 2,000 January 2023; 72 configurations compared | 0.3536 | 7.93% |
| Textual/all/logistic | 2,000 Jan–Sep 2023 validation flights | 0.3774 | 7.45% |
| Frozen textual/all/logistic procedure | 1,725,357 Q4 2023 flights; 71,145 severe | 0.3489 | 4.88% |
| Five-seed categorical/categorical/robust study leader | 2022 chronological development folds | 0.318135 ± 0.006351 seed SD | 1.16% |

The old textual logistic profile included categorical year/calendar and
scheduled departure hour/minute, carrier/airports, numeric distance/duration,
and omitted scheduled arrival. The numeric/PCA pilot fitted its projection
on training only. These early features differ from the current all-eight-source
recipes and the retained tree's arrival-inclusive contract. The November
study varied reservoir-sampling seeds with a fixed classifier seed; its SD
therefore differs from later classifier-seed SD. Its leader won only two of five seeds; its margin over second place was 0.000079.
The paired scheduled-arrival addition averaged +0.004011 macro-F1; no-scaling
failed convergence in every seed. Sources: [initial pilot](docs/feature-engineering/1_ACQUISITION_AND_PILOT_EVIDENCE.md),
[72-configuration pilot](docs/feature-engineering/5_L03_PILOT_RESULTS_2026-10-25.md),
[frozen logistic Q4 evaluation](docs/feature-engineering/6_L03_HOLDOUT_TEST_RESULTS_2026-11-07.md)
and [five-seed study](docs/feature-engineering/8_FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md).


![Within-family progression from staged through compact to temporal studies](docs/report/figures/study-evolution.png)

**Across successive studies.** Five-seed means show the change from staged
10k/LDA selection to compact 50k/full-information recipes and the original
three-family temporal 200k run. The lines show development chronology;
features, sampling, regularization, weighting and windows changed together.
They do not isolate any one cause of improvement. Source:
[staged/compact comparison](docs/model-development/experiments/2026-12-06-compact/comparison.csv)
and [preserved original temporal aggregates](docs/report/evidence/temporal-three-learning-curve.csv).

![Learning curves for mixed and fixed categorical recipes](docs/report/figures/learning-curves.png)

**Within each family.** Solid lines show the mixed-feature search and dashed
lines the categorical follow-up; points are five-seed means, bars are sample
seed SD. All use the same natural validation sample. ExtraTrees is not
monotonic; more rows and a larger categorical grid do not uniformly help.
SD describes classifier randomness on fixed rows, not future-season uncertainty.
Sources: [mixed curves](docs/model-development/experiments/2026-12-07-four-models/learning-curve.csv)
and [categorical curves](docs/model-development/experiments/2026-12-08-categorical/learning-curve.csv).

![Paired historical-feature and conditional-model comparisons](docs/report/figures/paired-history.png)

**Controlled comparisons.** Each row has its own matched baseline. Historical
aggregates and kernel/router features give small macro-F1 gains; the cascade
loses macro-F1 to its matched enriched flat control. Precision and recall
move differently, so a score alone does not determine an acceptable alert
policy. These five-seed results are local iterative-validation evidence.
Sources: [aggregate pair](https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/experiments/2026-12-09-paired-history/REPORT.md),
[kernel pair](https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/PROJECT_EVOLUTION_SINCE_PR_52.md)
and [matched cascade](https://github.com/LAIA-Project/LAIA/blob/70b767570fb463a7fd5ea9194c7ae02c26459b39/docs/model-development/experiments/2026-12-10-hierarchical-full.md).

![Historical aggregates across training sizes and seasonal holdouts](docs/report/figures/history-evolution.png)

**Within historical-feature research.** Ten aggregates regress at 50k and
100k, then give a small 200k gain; the December holdout regresses despite
improvement in three other windows. The seasonal panel uses one seed and
10k fitting caps, not the five-seed final artifacts. This argues for further
coverage/seasonal investigation before assuming the features generalize.

![Operational candidate before and after validation-reused policy tuning](docs/report/figures/operational-policy.png)

**Policy evolution, explicitly in-sample.** The original operational rule
raises no severe alerts. Tuning on reused validation selects 203 true severe
alerts with 995 false alerts and 552 misses, macro-F1 **0.426893**. Counts
are actual versus predicted classes, colors normalized within each actual
class. The second matrix is **selection evidence**, not independent model
improvement or a Q4 result. No new classifier fit was involved in that tuning.

![Frozen single-artifact Q4 scores and severe precision/recall](docs/report/figures/q4-release.png)

**Separate Q4 release comparison.** Scores are individual frozen artifacts
on 1,725,357 eligible flights, rather than local five-seed means. The tree
has the last successful production record; ExtraTrees has Q4/staging
acceptance. No probabilistic model has a completed Q4 score. Q4 selects a
family and was inspected historically, so it is not pristine independent
testing. Sources: [verified Q4 evidence](docs/planning/PROJECT_LIFECYCLE.md#verified-mixed-release-q4-and-staging-not-a-production-rollout)
and [exact retained-artifact evidence](docs/memory/snapshots/2026-12-11-probabilistic-production-evidence.json).

### Feature store and integration required for future work

![Required common point-in-time feature history across local development, Q4 and production](docs/report/figures/future-feature-store.png)

A common feature-history layer would have to reproduce identical definitions
for **local training/calibration/policy/validation, VM1 frozen Q4 replay and
VM2 serving**, while separating event time from actual server receipt. DVC
would bind snapshots/seeds/contracts; MLflow would bind both stages,
calibrator and policy; CI would verify parity and exact release identities;
monitoring would observe freshness, support, cold starts, fallback, latency
and subgroup errors. Monitoring cleanup must not delete history still needed
for features. An October bootstrap is not January's recent history.

The research prototypes did not commission this complete cross-environment
system. A real-candidate seeded request took **72.636s**, above the **30s**
target; the optimization prototype's **31.943s** assembly remained above
target even before complete request overhead. Preparation/recovery also
required substantial computing time. With insufficient project time to
revise and validate CI/CD, DVC, MLflow, monitoring and feature-store behavior
together, the decision was to **retain the production model and preserve
these experiments as qualified future work**. No future numerical gain is
promised.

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
    DevData[DVC development snapshot or explicit local archives] --> Local[Local notebook or CLI: search, train, validate]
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

**Architecture evidence boundary (8 December):** this diagram describes the
current local workflow/helper implementation, including inherited uncommitted
changes, not a fresh inspection of default-branch workflows or deployed hosts.
The [implemented CI/CD architecture](docs/cicd/2_CICD_SUMMARY.md) is the detailed
source map, including triggers, identities, resources, artifacts and failure
semantics. The original implementation plans remain historical recommendations.

## Python execution flow

The notebook calls `local_plan` and `export_finalists` in [local_finalists.py](scripts/training/local_finalists.py). [Configuration expansion](laia_flights/training/configuration.py) builds each recipe from the declared raw sources, encodings, scaler, projection and classifier. The same [contract checker](scripts/training/finalist_contract.py) runs in PR CI and before VM inference. [VM Delivery](scripts/training/frozen_delivery.py) evaluates the frozen artifacts, logs the results and registers the winner.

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

## Docker images and deployed artifacts

Delivery packages the exact winning predictor and its matching feature JSON into the runtime-only image. The release manifest binds the source tree, predictor hash, configuration hash, MLflow version and GHCR digest. Staging on VM1 and production on VM2 verify those identities. Production monitoring uses its separately managed image and persistent spool.

## Current state and evidence

Fresh GitHub evidence confirms successful mixed-release Q4 Delivery and Staging
on 8 December, ExtraTrees selection and MLflow version 13. The earlier latest
Deployment failed on its staged-tree gate; Delivery/Deployment are now manually
disabled. See the [run evidence and metrics](docs/planning/PROJECT_LIFECYCLE.md#verified-mixed-release-q4-and-staging-not-a-production-rollout).
No current VM service, alias, callback feed or monitoring dashboard was checked.
The later cascade remains a separate branch with unresolved release/latency
gates. DVC inputs/Q4 retrieval and labelled monitoring exports are implemented,
but automatic DVC training lineage and commissioned rounds feedback are not.
See [DVC limits](docs/dvc/0_SETUP_AND_USAGE.md#not-done-yet) and
[project state](docs/memory/PROJECT_STATE.md).

## Architecture and file ownership

| Path | Responsibility |
| --- | --- |
| `configs/flight_features.json` | Legal input definitions, labels and temporal boundaries |
| `configs/training/*.json` | Local experiment presets; `compact.json` notebook default and opt-in `temporal-large.json`; historical release profiles remain available |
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
Current VM Delivery does **not** download Q4 from the website: it restores the
reviewed DVC version. Raw data and generated artifacts stay out of Git; DVC
pointers/configuration are tracked. See
[data and training](docs/usage/2_FEATURES_AND_TRAINING.md).

## DVC data versioning and pipeline lineage

**Synchronized to VM1 on 11 December:** the development pointer is now
`08116058b4c7526c5507bd1b79190e55.dir` (**587,762,597 bytes**).
All 21 ZIPs already matched the old remote: only the manifest changed to the
original experiment manifest. Q4 remains unchanged. The existing operational
candidate and historical research bundle now have local DVC pointers and
verified VM1 objects. See the [complete current version table and checks](docs/dvc/0_SETUP_AND_USAGE.md#current-synchronized-versions--11-december-2026).
Nine objects were pushed; 38 unique remote file objects plus five directory
objects were independently verified, retaining the old version. No model was
retrained or adopted into Delivery. Pointers/docs are not Git-committed or
pushed; other checkouts still select their existing Git versions.

The DVC implementation arrived through PR #42, incorporated into this branch
by merge `c31cce1`. **Git versions the pointers; DVC stores the dataset bytes;
MLflow tracks model results and the winning model version.** This does not add
automatic retraining or replace the reviewed frozen-model handoff.

- [Development pointer](data/raw/bts.dvc): 21 monthly archives,
  January 2022 through September 2023, plus their manifest.
- [Q4 pointer](data/raw/bts_q4.dvc): three October-December 2023 archives
  plus their manifest, kept separate for VM-only frozen-model selection.
- Operational candidate pointer `models/operational-cascade.dvc` and
  historical research pointer `models/hierarchical-research.dvc` (local files
  pending separate Git publication): existing
  model bundles synchronized for provenance/storage, not a change to the
  current Git-backed four-model release or its workflow.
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
plain `dvc pull` also restores Q4 and the two model bundles. DVC separation helps input selection but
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
compatibility spelling of the default. The notebook also defaults to verified
DVC inputs and exported lineage; `LAIA_NOTEBOOK_INPUTS` explicitly overrides
them. No default input mode triggers a restore. `--dry-run` never pulls or reads archives.
See [local DVC mode and resume rules](docs/dvc/0_SETUP_AND_USAGE.md#local-searchtrainingvalidation-input-mode).

**DVC is optional for local search + training + validation**, even though it
is the CLI/notebook default. Choose the source deliberately:

| Input choice | How | Restore/network | Evidence |
| --- | --- | --- | --- |
| Reviewed DVC snapshot already present | Omit `--data`; optional `--dvc-data` | No implicit pull | Strict pointer/manifest/21archive checks and portable DVC lineage |
| Explicit DVC restoration | Add `--dvc-pull` | Explicit remote read; may replace local bytes | Same checks/lineage after successful pull |
| Original/local archives | Supply `--data` | No DVC invocation/pull | Exact archive identities, **no DVC provenance** |
| Notebook local override | Set `LAIA_NOTEBOOK_INPUTS` to a JSON list of paths | No automatic restore | Same explicit non-DVC distinction |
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
equivalence was not established then. The December 11 synchronization has now
verified every ZIP matches and that only the manifest differed.
The completed four-model study used the original local override to preserve
input comparability while manifest equivalence remained unverified. No original
data was replaced, and its result manifest does **not** claim DVC lineage.
This proves development-remote download access, not Q4/Delivery/cron
commissioning. There is no `dvc.yaml` training DAG, `dvc repro`, automatic
model-output upload or automatic retraining in this integration.

**CI and Delivery:** CI checks source/configuration/frozen-artifact contracts
without fetching real BTS data. After successful develop-push CI, Delivery
checks out that exact SHA, verifies the reviewed frozen bundle and requires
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
The imported DVC guide's historical restore check is now complemented by
[verified successful VM1 frozen Q4 Delivery](docs/planning/PROJECT_LIFECYCLE.md#verified-mixed-release-q4-and-staging-not-a-production-rollout).
The subsequent DVC synchronization verified current SSH-account
store access and all referenced object bytes. It does not establish the
runner's permissions, an installed VM3 cron or real versioned rounds.

## Notebook execution and exports

Install the development dependencies, acquire the 21 development months and run the notebook cells in order. The exploratory sections use 2022 rows and the first configured seed. The training section expands the declared feature recipes for every model and seed. Its output directory contains:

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
| `validation.max_per_split`, `resources`, `selection.minimum` | Set sample caps for local development, fit/resource limits and optional minimum validation scores. The notebook displays the fit budget before training. |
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

The notebook defaults to compact mode; select it explicitly with
`LAIA_NOTEBOOK_EXPERIMENT=configs/training/compact.json`. Historical experiments remain opt-in. The same
compact protocol is available through `scripts.training.run_experiments`; its
`--dry-run` rejects over-budget work before data loading. Joint training exports
frozen local finalists; VM Delivery owns Q4 evaluation and MLflow tracking.
The active Delivery workflow derives the matching experiment from the reviewed
manifest selected by `LAIA_FINALIST_MANIFEST`. An opt-in export still requires
reviewed bundle adoption before publication; changing a local preset alone does
not change the release.

## Training, ranking and one final model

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

### GitHub Actions overview

The checkout defines **five workflows**. The table describes local source,
including the new, **unpublished** external-PR policy and CI admission gate.
It is not a claim that every workflow is enabled remotely.

| Workflow | Small description | Trigger | Where it runs |
| --- | --- | --- | --- |
| [Close External PRs](.github/workflows/close_external_prs.yml) | Checks repository collaborator status and closes outside PRs; never checks out PR code | PR opened/reopened against **any branch**, using `pull_request_target` | GitHub-hosted `ubuntu-latest`; no VM |
| [CI](.github/workflows/1_ci.yml) | Authorizes PR authors, then checks source/configuration, tests, containers, monitoring and frozen-model contracts without publishing | PR opened/reopened/updated targeting `develop` (`pull_request_target`); push to `develop`; manual dispatch | `authorize`: GitHub-hosted `ubuntu-latest`; `test` and PR-only `finalist-contract`: **VM1**, `[self-hosted, flight-training]` |
| [Delivery](.github/workflows/2_delivery.yml) | Evaluates reviewed frozen models on DVC Q4 data, tracks/registers the winner in MLflow, publishes its image and candidate evidence; **no fitting** | Completion of successful same-repository CI triggered by a **push to `develop`** | **VM1**, `[self-hosted, flight-training]` |
| [Staging](.github/workflows/3_staging.yml) | Verifies the exact candidate/image, runs smoke checks, replaces the staging service and records accepted release evidence | Completion of successful same-repository Delivery with the expected workflow path | **VM1**, `[self-hosted, flight-staging]` |
| [Deployment](.github/workflows/4_deployment.yml) | Verifies a matching staged release and rolls out its exact image digest with monitoring/shipper checks and rollback handling | Push to **`main`** in this repository | **VM2**, `[self-hosted, flight-production]` |

**Live GitHub check, 11 December 2026 at 16:59 UTC:** the repository is
**private**, default branch `main`; CI and Staging are active, while Delivery
and Deployment are **manually disabled**. Published CI still uses the older
`pull_request` definition; the new hosted gate and Close External PRs are
local changes, not live enforcement. Only the four release workflow files
exist on `main`. GitHub also lists three legacy workflow-name records without
corresponding files and a platform-managed **Copilot** reviewer; those are not
additional locally maintained release workflows or evidence that old jobs run.

### What runs on commits, PRs and merges

A **local commit runs nothing on GitHub** until pushed. A merge normally
creates a **push on the destination branch**; the release workflows do not
listen for a special "merged PR" event. The following is the configured local
behavior **once the definitions are integrated and the workflows enabled**:

| Event | Target/ref | What runs |
| --- | --- | --- |
| Local commit, without push | Any branch | No GitHub Actions workflow |
| Push to a task branch, without an open develop PR | Task branch | None of these five workflows |
| Open/reopen a PR | `develop` | Close External PRs and CI authorization run independently on hosted runners; only collaborators reach CI's two VM1 jobs |
| Push new commits to an existing PR | `develop` | CI authorization, then both VM1 jobs for collaborators; moderation does not rerun on `synchronize` |
| Open/reopen a PR | `main` or another branch | Close External PRs only; **no configured main-targeting PR CI** |
| Push new commits to an existing PR | `main` | None of these five workflows; moderation listens only for opened/reopened PRs |
| Merge a PR, or push directly | `develop` | CI authorization and `test` (not `finalist-contract`); successful push-CI can start Delivery, then successful Delivery can start Staging |
| Merge a PR, or push directly | `main` | Deployment only, requiring a valid staged release for the identical Git tree; no new CI/Delivery/Staging run |
| Close a PR without merging | Any branch | None of these five workflows |
| Manually dispatch CI | Selected available ref | CI authorization and `test`; no PR contract job or accepted Delivery chain |

Direct pushes are described to explain triggers, **not authorized by team
policy**: use reviewed PRs for `develop` and separate promotion to `main`.
PR/manual CI cannot release a model. Documentation-only pushes are not
excluded by path filters. With Delivery/Deployment currently disabled, the
configured downstream release/production steps do not run automatically.
See the [detailed trigger and permission map](docs/cicd/2_CICD_SUMMARY.md#workflow-triggers-resources-and-permissions).

### Implemented workflow gates

| Workflow | Trigger and execution | What must happen |
| --- | --- | --- |
| [Close External PRs](.github/workflows/close_external_prs.yml) | Opened/reopened PR, any target; GitHub-hosted Ubuntu | Repository-collaborator API check; close only non-collaborators, surface API failures; no checkout |
| [CI](.github/workflows/1_ci.yml) | Trusted-base PR targeting `develop`, develop push or manual; hosted authorization before VM1 `flight-training`, Python 3.10/Node 22 | Collaborator gate for PRs; dependencies, actionlint/shell, Ruff, mypy, JSON schemas, pytest, unpublished synthetic runtime image/hash/nonroot/API checks, Docker rollback/model-runtime checks, promtool and isolated full monitoring loop |
| [Delivery](.github/workflows/2_delivery.yml) | Successful same-repository **develop-push CI only**; VM1 `flight-training` | Exact tested SHA, MLflow/storage preflight, reviewed frozen-bundle admission, DVC Q4 pull, common-population inference, all-finalist tracking, exact winner registration, GHCR image and candidate manifest |
| [Staging](.github/workflows/3_staging.yml) | Successful Delivery; VM1 `flight-staging` | Exact upstream candidate/run, provenance/tree/model/config/image checks, temporary API smoke/cleanup, persistent staging replacement, record and matching MLflow `staging` alias/cleanup before accepted artifact upload |
| [Deployment](.github/workflows/4_deployment.yml) | Push to `main` in this repository; VM2 `flight-production` | Successful unexpired staged artifact for the identical Git tree, verified release chain, installed monitoring/shipper preflight, exact digest rollout/readiness, local forwarding-runtime verification and deployment evidence |

Both code-executing CI jobs use VM1's self-hosted `flight-training` runner following the
[recorded quota/runner decision](docs/cicd/9_CI_ON_SELF_HOSTED_RUNNER_DECISION.md),
not GitHub-hosted Ubuntu. The local CI update adds a separate hosted
`authorize` job: the trusted base-branch workflow checks repository collaborator
status before checking out the exact PR head on VM1. Unknown authors/API
failures cannot reach those dependent jobs. Collaborator code remains trusted
with the persistent runner's access; auto-closing PRs alone is not a security
boundary. CI queues with other jobs on that runner. Monitoring secret-file group setup uses a
network-disabled, capability-restricted container instead of passwordless sudo.
Before public exposure, publish the appropriate trusted definitions, review
other runner/workflow access and rotate exposed credentials: local deletion
does not purge Git history.

CI's independent frozen-contract job runs **only on develop-targeting PRs**.
It requires the tracked manifest selected by `LAIA_FINALIST_MANIFEST`
(default `configs/finalists/manifest.json`) and checks its embedded experiment,
audits and hashes without deserializing predictors or fetching real BTS data.
Delivery repeats bundle verification before pulling Q4. New-policy bundles
evaluate one selected seed per family; legacy evaluates every declared seed.
No training, feature/parameter search or refitting occurs on the VM.

CI/manual validation is not a release trigger: accepted Delivery requires the
successful **push** run after reviewed develop integration. Production is
automatic on a main push, not manual dispatch. The separate review is team
policy; workflow YAML alone does not establish protected branches or environment
approvals. No path filters exclude documentation changes. `workflow_run`
definitions must be published appropriately on the default branch; changing
only develop does not prove which definitions are active remotely.

Limits: hosted authorization/moderation jobs five minutes each; CI's main job
20 minutes; Delivery 480 minutes with 4 CPU/`4g`/256-PID
inference containers; Staging 15 minutes with 1 CPU/`1g`/256-PID API containers;
Deployment 20 minutes. CI cancels older runs of the same PR number or push/manual ref; `training`,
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

Search the configured experiment by release ID. Each tested family has its own run with the model name, selected recipe, deployment seed and winner tag. The metrics `q4_seed_<seed>.<metric>` expose individual results; `q4_selected.<metric>` describes the selected artifact for new-policy bundles, while `q4_mean.<metric>` is the legacy seed aggregate. The `q4/<model>-q4.json` artifact contains the effective model and feature configurations, seed-specific results, population counts and subgroup metrics. All families must finish logging before the winner is registered.

The registered version refers to the exact validation-selected artifact of the Q4-winning family for the staged policy (the first configured seed for legacy bundles). Its model artifacts include the predictor, feature JSON and release report. The winner's `test.macro_f1` records that single deployable predictor's score for comparisons with production. Staging and production use the registered version and the matching image digest.

## Monitoring

The [monitoring implementation summary](docs/monitoring/6_MONITORING_WORK_SUMMARY_PT.md),
covering PRs #24, #31, #36, #38 and #39,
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
[monitoring implementation summary](docs/monitoring/6_MONITORING_WORK_SUMMARY_PT.md)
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

The notebook now defaults to `configs/training/compact.json`; the earlier staged default is historical. Its descriptive study retains distributions/violin plots, Kruskal–Wallis H tests, Cramér’s V, Spearman correlation, encoding diagnostics and temporal/subgroup analysis for raw and derived features. The obsolete top-k scoring/policy export and manual raw-feature shortlist interface have been removed. These statistics do not filter the staged search. Legacy selection-policy code/configuration remains for compatibility with earlier experiments. Full staged execution retains five final seeds for XGBoost, LightGBM and random forest and exports one validation-selected artifact per family.

Full configured run completed on 6 December 2026: **4,200 classifier fits**, **31min10s**, peak**2.81GiBRSS**, all 21 development archives, five final seeds per model, three verified validation-selected VM candidates. Selected seeds: forest 44, XGBoost 42, LightGBM 42. Selected validation macro-F1:0.341692/0.336346/0.337046 respectively; severe-delay recall remains low(3.6–4.1%). Full features, parameters, per-seed scores, hashes and limitations: [experiment report](docs/model-development/experiments/2026-12-06-staged/REPORT.md). No VM transfer/publication performed.
