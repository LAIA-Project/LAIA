# Open findings and follow-up register

## DVC access repaired; release integration remains open — 11 December 2026

The earlier VM1 DVC write-permission blocker for the selected candidate is
resolved: the candidate-only push succeeded and remote status is in sync.
The Git pointer is not committed; the seed has not been transferred.
The local DVC-backed Q4 workflow is not dispatched or commissioned, and
the new model is not connected to Delivery, Staging or Deployment.
The manual Q4 workflow is absent from default branch `main`, while live
legacy Delivery on `main` remains active. A follow-up tracking-helper
validation edit was denied by an SDK hook error.

## Seed implementation update — 11 December 2026 — @jnmonsanto

The following earlier finding that seeding was unimplemented is superseded:
an optional separately verified seed and synthetic Q4 integration now exist
locally. A development-data build was started but is not yet verified.
The January-history source, realistic latency, retention, operational
monitoring and Delivery/Staging/Deployment integration remain open; see
the [operational work plan](../model-development/OPERATIONAL_CASCADE_WORKPLAN.md#seed-enabled-local-continuation--11-december).

Update: the created development seed has been independently checked for
SQLite integrity, row count, dates and checksum after its builder reported a
temporary-directory cleanup error. See the current project state. The fix
for that cleanup has not been exercised in a second full data build.
The seeded real-candidate local container took 72.636 seconds for one
synthetic flight at one CPU with this 550,398-row history, exceeding the
30-second target even before a 1,000-flight batch or VM validation.

A separate, local manual direct-Q4 workflow and independently trusted
three-archive checksum-manifest path were added and tested synthetically;
they have not been dispatched or commissioned and do not implement
Delivery/Staging/Deployment or resolve the Q4-to-January handoff.

## Historical seed and populated-history latency remain open — 11 December 2026 — @jnmonsanto

José requested training/validation months as history for a later Q4 test
and production in the following year. The local archives end in September
2023. The current Q4 evaluator starts with an empty ledger; importing
historical outcomes into the operational store without creating misleading
prediction/monitoring events is not implemented. A later-year start also
needs recent, lawfully available Q4 outcomes or another source for the
14/30-day windows. Do not silently use future labels or claim warm history.

The completed 500,001-event synthetic feature-only benchmark reproduced
all 1,000 feature rows; materialized assembly took 31.943 seconds versus
62.854 seconds original, plus 7,688.526 seconds one-time materialization.
It excludes inference and HTTP, is not integrated into serving, and does
not meet the 30-second end-to-end target. See
`../model-development/OPERATIONAL_CASCADE_WORKPLAN.md`.

## Authorized candidate DVC push blocked by VM1 access — 11 December 2026 — @jnmonsanto

The selected candidate's authorized DVC push failed with permission denied.
The verified VM1 account is not in `laia-data`; the remote cache directory
is group-owned by `laia-data` and not writable by that account. DVC remote
status reported the candidate objects as new, not published. An authorized
administrator must resolve access or provide an already authorized
account. No Git push, Q4 evaluation or deployment followed.

## Local DVC is not VM publication — 11 December 2026 — @jnmonsanto

The selected candidate now has an unstaged local DVC pointer and verified
cache at `../../models/operational-cascade.dvc`; it has not been pushed to
the DVC remote. The real candidate passed a six-flight synthetic partial
no-fit evaluator check, not a real Q4 or VM run. Reviewed source, candidate
publication, runner setup and the operational Delivery path remain
unverified. Original training data does not have verified DVC lineage.
See `../model-development/OPERATIONAL_CASCADE_WORKPLAN.md`.

## Selected operational policy: local smoke is not release acceptance — 11 December 2026 — @jnmonsanto

The adjusted candidate is packaged locally at
`../../artifacts/operational-policy-bundle-2026-12-11/` and passed a
one-flight real-model container smoke; six Compose/loader tests passed.
This does not resolve populated-history 1,000-row/30-second latency,
safe history retention and capacity response, VM recovery and monitoring,
or reviewed release/lineage integration. The 500,001-event synthetic
feature benchmark was still running when last checked. The selected rule
was tuned on the reported 2023 validation data; Q4 was examined in prior
work. Neither establishes independent generalization. See
`../model-development/OPERATIONAL_CASCADE_WORKPLAN.md`.

## Recovered operational candidate misses every severe case - 11 December 2026 - @jnmonsanto

The authorized four-hour local replay/train/validation process exited with
`TimeoutExpired` while preparing features, after logging 24 September 2023.
It did not reach fitting or validation; no completed candidate or run report
was observed. Partial feature files remain in
`../../artifacts/operational-local-2026-12-10/features/`. On José's request,
an independent recovery and automatic training pipeline started without an
overall cutoff and with a 48-GiB address-space limit. Recovery, automatic
training and validation completed at 02:12:56 UTC. Recovered partition
counts were 200,000/10,000/10,000/10,000, coverage counts were 101 each
and overlap checks passed. On the natural-prevalence validation set,
accuracy was 0.7662, macro-F1 0.3514, and severe recall and precision were
zero: all 755 severe cases were missed, and no severe class was predicted.
This is a release blocker, not evidence that the cascade is ready.
Original partial files must not be overwritten.
The interrupted replay's startup operational source hash and exclusion
counters were not persisted, limiting provenance.

## Operational failure monitoring is not yet commissioned - 11 December 2026 - @jnmonsanto

The operational API records successful predictions but does not insert
failed classification requests into its durable monitoring ledger. Its
central ledger-derived error rate therefore does not measure those
failures. An opt-in authenticated process-local `/metrics` path was added
to the Gunicorn factory for request status counts and duration histograms,
including failed responses. Counters reset on process restart; they are not
durable failure records. Local rule tests now cover firing and resolution
for server errors, application processing over 30 seconds and an unavailable
queue. Actual scrape availability during long requests, VM target and alert
routing, threshold calibration, deployment and model-backed verification
remain open. No metric implies a production alert is active.
An operational Compose API template passed a local synthetic smoke. Its
optional `--operational-store` HTTPS shipper override has only been
configuration-validated; the actual monitoring image, endpoint, credentials,
target and VM wiring have not been verified.

## Operational retention can remove usable history - 10 December 2026 - @jnmonsanto

The existing generic monitoring prune uses request receipt age, not the
flight-event window. In an isolated synthetic test, a live callback
received 31 days earlier remained relevant to a target two flight dates
later; applying default live retention deleted its request and changed
`prior_route_severe_delay` from 1.0 to missing. The operational launcher
does not schedule that prune itself; do not apply the generic retention
job to its database. Evaluator receipt time and simulated flight-event
time are separate clocks, so a safe policy needs explicit late-callback,
retry, monitoring-export and event-window guarantees. Retention and
capacity management are unresolved release blockers; do not infer that
the default 30-day/one-day settings are safe for this store. The monitoring
CLI shipper now disables generic cleanup for detected operational tables;
its `--operational-store` mode explicitly requires an initialized store and
disables cleanup. The CLI refuses to serve monitoring from that database.
These guards do not prevent direct prune calls or establish a safe policy.
An isolated experimental store has no pruning and rejects an entire batch
when its event-count cap is reached; small tests preserve old flight-event
history, verify rollback and restore a backup taken during an uncommitted
write. It is not integrated into the operational ledger. A safe deletion
policy still requires verified future-query, late-callback, retry, export
and recovery bounds; an event-count cap alone is not a storage policy.

## Operational feature-store latency and temporary storage - 10 December 2026 - @jnmonsanto

A 1,000-instance request against 500,001 concentrated synthetic history
events failed with HTTP 503 and SQLite `database or disk is full` when
container `/tmp` was limited to 64 MiB. With 1 GiB temporary space it
completed in 65.439 seconds, above the 30-second target. A 100,001-event
synthetic history completed in 12.94 seconds. These are local synthetic
tests with an unfitted predictor, not VM or trained-model measurements.
The benchmark cloned one verified synthetic callback into unique flight
numbers with the same date, route, schedule, delay and receipt time; it is
a concentrated stress case, not a representative traffic distribution.
An isolated prototype sorts history rows in memory rather than SQLite's
wide-row temporary sort. On the same size synthetic stress case it returned
successfully with 64 MiB `/tmp`, but took 65.388 seconds and reached
2,363.5 MiB peak process RSS. It is not connected to production and does
not resolve the latency requirement.
Another isolated cache prototype reduced repeated decoding from 12.269 to
6.997 seconds for 100,001 synthetic events with capacity 50,000, by
retaining batch-start hits. It re-decoded 50,001 rather than 100,001
events, preserved repeat results and reached 518.9 MiB peak RSS. Cold
decoding took 12.641 seconds; the scan snapshot may temporarily retain
evicted entries beyond cache capacity. It remains unintegrated, and these
are decoding-only local synthetic results.
An independent persisted-event codec prototype reconstructs validated events
without repeating schedule inference; a single 2,000-event synthetic
microbenchmark took 0.061 seconds for a SQLite read plus decode versus
0.145 seconds for the original in-memory decode, after 0.194 seconds of
up-front materialization. It is not a cold-disk, end-to-end or VM test.
An isolated SQLite index now passes small selection-parity, batch atomicity,
concurrent retry and backup tests. It cannot update the real callback ledger
atomically, and migration, comprehensive integrity, realistic concurrency
and large-scale behavior remain unverified. It does not resolve the
feature-store latency blocker.
An ordered-receipt index avoided a temporary sort in the isolated query
plan. A 100,000-event concentrated synthetic feature-only comparison
matched 1,000 target rows exactly; original, first materialized and repeat
materialized paths took 12.577, 7.381 and 7.137 seconds respectively.
The source query was restricted to the synthetic prefix; caches were not
cleared, and HTTP, monitoring writes and model inference were excluded.
Materialization took 345.051 seconds. At 500,001 events, all 1,000 feature
rows matched; the restricted original path took 62.854 seconds and
materialized first/repeat reads took 31.943/32.526 seconds, above the
30-second target before HTTP, monitoring writes or model inference. Adding
the final 400,001 events took 7,688.526 seconds, cumulative peak RSS was
2,422,300 KiB and the prototype database was 473,305,088 bytes. The
single-threaded, low-priority synthetic measurements do not establish
production latency or throughput.
Do not promote on this evidence. The active local replay freezes source
identity; any optimization must preserve and verify exact feature
semantics, including global smoothing and receipt/event-time boundaries,
and must have separately verifiable serving provenance. Rerun realistic
populated-history latency and storage checks on the VM after authorization.

## Current kernel-history design not evaluated by paired report - 9 December 2026 - @jnmonsanto

The completed paired report evaluates the older ten-feature route/route-time
history design, not the current three-class-probability kernel design. Its
measured recall/precision/accuracy/runtime trade-off therefore cannot be
attributed to, or used to validate, the current kernel predictor. The current
training validator requires `sigma_time`, `sigma_duration`, `m`, and
`airport_source_sha256`; the older `paired-phase-a-history.json` preset uses
legacy settings and should remain historical evidence. If a new study is
approved, create a separate kernel-compatible preset and compare it with the
same baseline, data population and evaluation protocol. No new experiment or
production activation has been approved. The standalone release contract
still rejects history-aware artifacts.

## Paired history benefit small; no promotion decision - 9 December 2026 - @jnmonsanto

The approved real comparison and independent population/bundle verification
are complete. At 200k, history adds only 0.001854 mean macro-F1, gains 5.166 pp
severe recall but loses 1.324 pp accuracy; severe precision remains 12.758%.
History costs 2.39× baseline wall time. See the
[full report](../model-development/experiments/2026-12-09-paired-history/REPORT.md).
Target-level support/fallback distributions and deployment resource peaks
remain unmeasured. Iterative 2023 validation is not independent final evidence.
Recommendation is to retain the released baseline and pause further history
production build-out pending an explicit false-alert/recall acceptance
decision. No promotion or next experiment has been approved. Existing
packaging/security/operational reliability/release gates remain separate.

## Delivery missing schema: local fix verified, remote pending - 8 December 2026 - @jnmonsanto

The workflow now copies the missing feature schema locally. A new regression
ran the real frozen-bundle preparation against the actual workflow workspace
copy list: it failed with the reported missing-schema error before the fix and
passed afterward. The same preparation succeeded in the actual pinned
Delivery Docker image; 37 related tests passed. Ruff passed; actionlint was
unavailable. The local change has not been committed, pushed or exercised by
remote Delivery, so Staging and production remain blocked. Workflow definitions
for `workflow_run` come from default-branch main; reviewed promotion and
recovery must address that ordering rather than assuming a develop-only change
updates the remote Delivery definition.

## New Delivery failure: isolated feature schema omitted - 8 December 2026 - @jnmonsanto

Develop-push CI 48074644989 attempt 2 succeeded, triggering Delivery 48093741693.
Its old missing-v2 catalog problem was resolved: logs show both catalogs
copied. Frozen-bundle preparation then failed with FileNotFoundError for
`/work/configs/flight_features.schema.json`; Delivery copied only
`configs/flight_features.json`. Feature recipe validation reads the schema from
the /work runtime. Staging 48093844010 skipped and no exact-tree artifact
exists. Existing full-checkout contract did not exercise this isolated copy
boundary. Proposed fix/test not yet implemented; no Q4/MLflow prediction or
deployment occurred in this run.

## Production blocked: old default-branch Delivery omitted v2 catalog - 8 December 2026 - @jnmonsanto

Deployment 48077425899 selected no staged release for main tree
4a1ce9616e1ed543dfc552f2f37bf9f939ec6e52, also the develop 107750 tree.
Delivery 48076741021 checked out develop 107750 but executed old main workflow,
copying only model-baselines.json into isolated /work; frozen-bundle validation
failed because model-baselines-v2.json was missing. User-supplied deployment
error is downstream: failed Delivery meant Staging 48077062308 skipped, and
GitHub API reports zero staged artifacts for that tree. Main/develop workflow
now both copy the v2 catalog. Production rollout step was skipped; current
live service is not independently checked. See daily interaction log for
evidence and proposed ordered rerun, not yet authorized or performed.

## PR #49 tmpfs fix locally validated - 8 December 2026 - @jnmonsanto

User authorized the proposed test change. The family-image test now mounts
`/tmp:rw,noexec,nosuid,size=64m,mode=1777` with the root still read-only.
With a newly built local image, all 17 synthetic model cases passed, including
LightGBM, in 87.94 seconds (three QDA numerical warnings). Ruff and
`git diff --check` passed. No remote CI rerun, commit or push; PR #49 still
requires publication of the change and fresh CI validation. Findings below
remain the historical failure, not a claim that the local fix is published.

## PR #49 serving-image LightGBM check fails - 8 December 2026 - @jnmonsanto

User-provided pytest output and read-only GitHub CI run 47987551468 establish
16/17 synthetic family checks passed, with LightGBM subprocess failing while
Matplotlib could not create its configuration or temporary directory in the
read-only container. Frozen finalist-contract job passed; subsequent API and
monitoring checks were skipped. Runtime test provides no /tmp tmpfs, unlike CI
API, staging and deployment service invocations. CatBoost declares Matplotlib
as dependency and locally installed LightGBM imports it optionally; this is a
plausible import chain, not a fully captured traceback from the PR log.

Recommended, not implemented: add the existing hardened writable /tmp tmpfs
pattern to the family runtime test, check UID permissions and rerun the failing
case and complete CI; retain --read-only. Ensure any MPLCONFIGDIR points inside
a writable mount. Do not equate synthetic fixtures with four actual release
weights or assert the change is verified. User requested explanation only.
[Run](https://github.com/LAIA-Project/LAIA/actions/runs/47987551468).

## Mixed frozen release pending publication - 8 December 2026 - @jnmonsanto

Theoldlogistic/treebundleisnolongerthecurrentdefault:fourvalidatedmixedmodels
preparedinconfigs/finalists. Onlytheselected4weightswillship,all20seedsaudited.
Exactcommit/pushapproved,outcomependingcutoff;userwillcreatePR. No remotecertification/VM/MLflow
resultyet. FeaturepushdoesnottriggerDelivery;revieweddevelopintegrationplus
successfuldeveloppushCIrequired. NoLAIA_FINALIST_MANIFESTrepositoryoverride
returnedbyread-onlyghquery. Categoricallargeblobstorage remainsoutofrelease.

## Develop runner changes incorporated locally - 8 December 2026 - @jnmonsanto

CurrentCIjobsnowselfhostedVM1flight-training,notprevioushostedrunnerclaims.
Nosudo monitoringgroupchange usesrestrictedcontainer. AcceptedprivatePRtrust
boundaryandquota rationaleinupstreamdecisionrecord,preservedwithunknownauthor.
48sourceregressiontestspassed;notfreshVM/GitHubworkflowacceptanceevidence.
Userapprovedlocalmergecommit/nopush;outcomependingcutoffverification.

## Categorical completion and artifact publication decision - 8 December 2026 - @jnmonsanto

Supersedes earlierin-progressentry:fullstudycompleted2112fits/60validations.
OnlyBalancedRFimproved200kmacroF1overmixedsearch;severeprecisionstillweak.
Do notattributechanges solelytoencoding orclaimsignificance fromseedSD.
Oldfrozenmodelsverifiedandpreservedlocally,notpublished. Decide reviewedrelease
scope/storagebeforecommit/push:oldselectedlargest73.69MiB,new260.70MiBexceeds
ordinaryGitHub100MiBlimit;Deliverycheckoutlfs:false. Noautomaticmodelreplacement.
[Evidence/report](../model-development/experiments/2026-12-08-categorical/REPORT.md).

## GPU-memory recovery under real-study evaluation - 8 December 2026 - @jnmonsanto

Originalcategoricalruninterrupted after1546completedfolds(nativeCatBoostCUDAOOM).
Freshisolatedrun authorized andlaunched02:22UTC aftersyntheticspawn/nativeabort
regressions andrealGPU CatBoost/LightGBM smoke passed. Peakfull-flight fit memory
andwalltime areunproven. CPUretryafter nativeGPUchilddeath nowaudited; pinnedhost
categoricalvalues andfraction0.4 reducepressure, notautomaticunlimitedoffload.
Oldrunpreserved, no identitymigration; newrun startssearchfromscratch. Monitor
liveSQLite,notstalerun_state snapshot. No completednewvalidationresults.
KnownDVC/local archivecomparability remainsseparate; explicitoriginalinputsused.

## Fixed categorical follow-up ready for separate launch - 8 December 2026 - @jnmonsanto

The [new preset](../../configs/training/temporal-categorical.json) is implemented
and tested, not a completed real-data study. User selected128settings/model.
No feature search or policy comparison there; existing feature-search presets
remain intact. Larger grid/tree counts are not a runtime guarantee.

Before any authorized real run, resolve input selection deliberately: the
previous four-model study used original ZIPs, not DVC lineage. Default DVC
verification must not silently restore/replace those inputs or establish
unproven byte equivalence. Use a new output; source/config changes correctly
invalidate old resume identity. Future2023comparison remains model-selection
evidence; changed grid breadth prevents a pure encoding-only causal claim.
No run, fetch, release, transfer, commit or push was authorized/performed.

## CI/release operational boundaries - 8 December 2026 - @jnmonsanto

The [source-grounded architecture](../cicd/2_CICD_SUMMARY.md) identifies current
behavior, not newly discovered remote incidents:

- Regression comparison is warning-only; frozen Delivery enforces no minimum
  model score. A passing release is not proof of acceptable severe precision.
- Production alias update is best-effort; registry and deployed bytes can differ.
- Forwarding verification checks installed local configuration/cursors, not
  VM3 receipt, zero backlog or delayed-label delivery. Failure after healthy
  rollout fails the job without automatically reverting the API.
- Production rollout currently defaults to0.0.0.0:8000 without explicit API
  CPU/RAM/PID limits. Proxy/firewall/resource enforcement needs separate evidence.
- Matching-tree acceptance includes docs/memory; a new tree requires matching
  staged evidence. No manual Deployment dispatch/recovery input exists in YAML.
- Published default-branch definitions/settings were not freshly inspected.
  Existing local Delivery baseline-catalog-copy change is not proof of adoption.

Any implementation, host/network, release-policy or remote-settings change needs
separate express authorization. Current request changed documentation only.

## Monitoring source/runtime IP discrepancy - 8 December 2026 - @jnmonsanto

The [supplied BrunoSuDu record](../monitoring/6_MONITORING_WORK_SUMMARY_PT.md)
reports November30manualrecovery toVM1.155/VM2.162/VM3.152.
Local source inspection foundoriginaladdresses in monitoringNginxtemplates,
productionprobe/producertargets andcompose.vm.yamlGrafanaroot.
Reusing these files unchanged could reintroduce failedbinds/TLS/route errors.
README/operator/VMdocs now [warn explicitly](../monitoring/3_VM_DEPLOYMENT.md#address-change-and-repository-template-warning).
Configuration reconciliation requires separate implementation/review/
deployment authorization; no source/VM change or newavailabilitycheck.

Monitoringlimits remain:uncalibratedthresholds,class-only(noROC/PRprobability)
ledger,adjacent-window(nottraining-reference)drift,no installednodeexporters/
hostmetrics,private-receiver-only notifications,manualproductionmonitorimage,
no plannedwholeVMreboot/representativeload/offhostrestore evidence.
Current13ruledefinition has9nonhost+4hostconditions;not13activecoverage or
ninecurrentlyfiringalerts. Historicaltest/panel/rulecounts retain datedscope.

## Report-ready evidence; decisions remain open - 8 December 2026 - @jnmonsanto

The [four-model report and datasets](../model-development/experiments/2026-12-07-four-models/REPORT.md)
now make completed results durable outside ignored local artifacts.
No evidence that expanding these models resolves severe false alerts:
precision12.22-12.67%,meanmacroF1winnerLGB.386315 essentially matches incumbent.
ExtraTrees45 has best selectedseed .386895; do not confuse this with its mean.
Operating costs/thresholds/calibration, further temporal/feature work and release
adoption remain unauthorised future decisions, not automatically scheduled work.
200k remains predesignated export despite ExtraTrees100k's higher mean.

DVC default remains optional via explicit local overrides; original-data study
has no DVC lineage.2612byte directory mismatch/restore decision stays pending.
Selected-only bundle is120217425bytes; review storage/per-filehosting and
ordinaryGit constraints before separate reviewed adoption.
No new training, restoration, VM/MLflow activity or remote Git action.

## Four-family study complete; quality trade-off persists - 7 December 2026 - @jnmonsanto

Original-data study completed2352fits/60validationevaluations/82m20.68s;
20memberfull/fourcandidateselectedcontractsverified. LightGBMmeanmacroF1.386315
slightlyaboveExtraTrees.384796,CatBoost.379646,BalancedRF.377258.
Allfourmeansevereprecisions remain12.22-12.67%;no falsealertsolution or
independentfinaltestclaim. Need further scientific comparison/quality-gate
review before any separately authorized release adoption; no automatic VM/
MLflow promotion. DVCrestore remains deferred; original data used explicitly.
See [completed local evidence](../../artifacts/temporal-four-models-2026-12-07).

## Deferred DVC adoption for next study - 7 December 2026 - @jnmonsanto

Requester chose original-data explicit override for the upcoming four-model
run; do not restore or bypass reviewed DVC mismatch silently. Original21ZIP
checksums match local manifest and are the comparison inputs. Actual tiny
CatBoostCUDA/LightGBMOpenCL fits succeeded; temporal preset selects OpenCL
because installed LightGBM lacks CUDA. Full-study GPU memory/runtime remains
unmeasured. No real study started; user receives command to launch themselves.
Original DVC mismatch below is unresolved but does not block explicit mode.

## DVC download access verified; local restore pending - 7 December 2026 - @jnmonsanto

Requester verified/accepted VM1 host trust; subsequent isolated empty-cache
development pull succeeded and strict directory/archive validation passed:
21ZIPs plus manifest,587765209bytes,146.70seconds. Temporary download removed;
original working-data mismatch below remains. Normal CLI use still requires
appropriate local account/authentication configuration: no permanent DVC/SSH
configuration was installed by the assistant. Existing agent and temporary
agent-only settings avoided encrypted-key import; host verification retained.
An original-data restore is a separate action requiring express authorization.
See [verified result](interactions/2026-12-07.md#dvc-development-download-verified---jnmonsanto).

## Local development DVC pointer mismatch — 7 December 2026 — @jnmonsanto

New read-only input verification found22local files totaling587762597bytes;
the tracked development pointer declares22files/587765209bytes. All21ZIP
SHA256s/sizes match the local manifest, but complete directory MD5/size do not
match the reviewed pointer. This is not proof every ZIP is the reviewed
version or that only the manifest changed. No original cached directory object
was available at the inspected path to establish that distinction.
Input mode correctly fails closed. Review/preserve intentional local data
changes and obtain authorization/access for an explicit development-only
restore before running the new study. Do not dvc add the mismatch merely to
make it pass. No local dataset/pointer or remote changed in this task.
Pure planning/software tests remain available without restoring real data.

## Generic protocol adoption boundary — 7 December 2026 — @jnmonsanto

Local adapter/protocol/frozen-contract implementation verified with546tests;
23 opt-in tests skipped. New CatBoost/ExtraTrees/BalancedRF are hypotheses,
not observed improvements. No new study was authorized or run.
Choose/review the next experiment before fitting; six-model example is opt-in,
not a changed notebook model-family default. CatBoost GPU-first routing is now
implemented and synthetically verified; actual GPU availability/performance
remains unverified. Unregistered arbitrary estimators,
all-feature native-category projections and silent policy omission are not
supported. Native admission is an estimated allocation check, not hard RSS.
Shared-model runtime container tests and live VM/MLflow commissioning remain
separate evidence. New source/dependencies/docs are uncommitted and absent from
the current pushed PR until separately authorized.

## Model-study PR43 review/rollout — 7 December 2026 — @jnmonsanto

[PR43](https://github.com/LAIA-Project/LAIA/pull/43) created for featurebranch
to develop. Required checks are in progress; another member's approving
review and passing required checks remain necessary before merging.
Currentsource8458031; no new frozen result adopted into the release.
Scientific severe-precision/calibration/independent-test limitations remain.
Local software checks passed; no hosted-success, VM commission or deploy
claim follows from PR creation. No actual merge performed.

## Generic Delivery adoption/commissioning — 7 December 2026 — José Nuno Monsanto

Local Delivery now accepts the supported reviewed frozen-export protocols
without hard-coded experiment/families/seeds; CI checks the same manifest.
Focused fixtures and all actual available full/thin bundles verify.
Remaining boundary: a separately authorized reviewed bundle must enter the
tested checkout, and nondefault input needs the repository variable configured.
No temporal result was adopted or uploaded, and no live VM/Q4/MLflow workflow
was commissioned. Ordinary-Git hosting limits must be checked for large model
weights; LFS pointers are not fetched. Unknown model types and external upload
admission are outside this implementation. Scientific severe-precision and
reused-validation limitations are unchanged.

## Temporal-large study evidence boundary — 7 December 2026 — José Nuno Monsanto

The requester chose all-policy 50k/100k/200k learning curves with 200k
prespecified export. The [new study](../model-development/TEMPORAL_LARGE_SEARCH.md)
addresses temporal coverage and sample sensitivity; no new BTS result exists
yet. Existing severe precision around 12%, operational cost/threshold targets
and probability calibration remain unresolved. A larger sample or grid does
not guarantee a remedy. Reused 2023 validation remains selection/development
evidence; Q4 stays out of local tuning. Runtime/RSS at 200k requires measurement.
No VM/publication decision follows from successful software tests or hashes.

## Credential-file read incident — 2026-11-09 — jnmonsanto

A drift-check script hashed `docs/vm/vm-pws.txt` in process memory at about
01:44 UTC (value not shown, stored or copied; file unchanged). Rule: do not read
or hash that file. Mitigation: exclude the path before opening in future scripts.
Status: disclosed, no further action needed unless the owner decides otherwise.

## Feature-selection evidence boundary — 2026-11-08 — jnmonsanto

The approved local scoring/training/Delivery/MLflow implementation and focused
synthetic coverage are complete, but there is no real BTS model-utility result,
real-data resource pilot, hosted workflow/MLflow verification, VM evidence, or
frozen-Q4 run from this work. Do not describe the design as production- or
generalization-validated. The focused notebook static test
`test_notebook_has_no_model_tournament_or_mutation_calls` still fails because
the notebook contains pre-existing saved stream outputs; outputs were retained
to preserve prior work. Synthetic notebook execution and the other related
regressions passed. The broad validation deselected this one known assertion;
no full suite or real flight training was run.

## Q4 selection boundary update — 2026-11-08 — jnmonsanto

User expressly authorized selecting the best development recipe per family,
then the best frozen family finalist using Q4. Historical no-Q4-selection
statements are superseded; Q4-fitting/retuning and independent-holdout claims
remain prohibited. Current baseline fullQ4 inference plus60010fits has no real
VM runtime/RAM certification. A new untouched dataset would be needed for
independent generalization evaluation. Smoke inputs now contain arrival, fixing
the locally identified full-feature Staging blocker; real rollout still unverified.

Notebook navigation update — 2026-11-08 — jnmonsanto:
[01_flight_feature_analysis.ipynb](../../notebooks/01_flight_feature_analysis.ipynb)
is the current feature-only notebook. Earlier findings retain historical paths.

## Stage7 commissioning boundaries — 2026-11-08 — jnmonsanto

Stage6 local engine/notebook/images/temporary MLflow acceptance complete, no
real expanded-family utility/VM capacity/hosted release proof. Empty explicit
minima allowed per user; the historical80% warning precision is not an active
floor unless configured. Required LAIA_TRAINING_CONFIG has not been set here.
Default-branch workflow publication requires deliberate bootstrap; current main
push source automatically attempts production, unlike older manual/Iris guidance.
Runner capacity preflight still has historical Iris wording and only basic
1CPU/1GiB/storage gates,not4GiB all-model certification. No code fix or remote
disable authorized in Stage7. M04/M07/M09 operation limits remain unless verified
in later separately authorized work. Exact scope excludes older independent
records; commit would leave dirty work. Safe proposal is not commit/push approval.

## Current status at 2026-10-25T12:57:34.252764+00:00 — jnmonsanto

| Findings | Current interpretation |
| --- | --- |
| F01/F02/F04/F08 | Historical repository/IP/path/workflow references remain inconsistent; original runbooks retained. |
| F03 | Duplicate VM configuration sheets still byte-identical. |
| F05/F10 | Flight data/model/API/lineage/monitoring requirements remain implementation gaps. |
| F06/F07 | Current packaging exclusions, pinned dependencies/base and nonroot runtime remedy earlier source issues; historical published images and import-time model loading retain their documented limits. |
| F09 | Release identity still depends on the exact source tree; documentation changes matter. |
| F11 | Current rollback source verifies recovery health; the older missing-probe observation is historical. |
| F12/F13/F18 | Damaged annotated-PDF stream warning and inspection/transcript gaps remain explicit. |
| F14/F15 | Keep meeting/topology chronology and requester attribution; this requester confirmed jnmonsanto. |
| F16/F17 | Later report documents VM1 checks/VM2 foundations, while complete new-chain/production acceptance and live main/protection state remain unverified here. |

Local history includes merge 6e2c3cf (PR #10 message), superseding older pending-integration statements for this checkout. No live PR review/check assertion follows from that fact. The original dated findings below are preserved.

Observed 2026-10-20 during read-only source/document inspection for José Nuno Monsanto. These are local findings and proposed follow-ups, **not GitHub issues or implementation authorization**. No changes to the original source/runbooks were made.

| ID | Finding and evidence | Follow-up / status |
| --- | --- | --- |
| F01 | Actual remote is `LAIA-Project/LAIA`; CI/CD and VM notes repeatedly target `BrunoSuDu/LAIA` and its GHCR paths/settings. | Historical owner references must be reconciled before using commands. Current remote observed; settings not checked. |
| F02 | `docs/vm/VM1_runner_setup.md` calls VM2 `10.17.0.166` and uses it in `PRODUCTION_URL`. `VM-configs.md` assigns production VM2 `.230` and monitoring VM3 `.166`. | Use inventory as documented allocation authority; verify live routing before implementation. |
| F03 | Both `docs/vm/THREE_VM_CONFIGURATION_SHEET.md` and `docs/cicd/THREE_VM_CONFIGURATION_SHEET.md` have identical bytes. | Preserve both for now; choose a canonical document/redirect only if requested. |
| F04 | Reorganization broke relative Markdown links between context folders (listed below). | Inventory/state links supply a valid navigation route. Existing document link edits were not requested in this setup. |
| F05 | Source implements Iris `/predict` APIs; assignment requires raw BTS `/classify` and named delay classes. | Record as implementation gap, not completed work. Flight data/features/model/tracking/monitoring remain planned. |
| F06 | `docs/vm/vm-pws.txt` contains a credential note; Dockerfile copies the whole context; no `.dockerignore`/`.gitignore` in initial checkout. | Do not duplicate the value or build/publish/stage wholesale. Secret handling/build exclusion needs an explicit implementation/change request. Original file untouched. |
| F07 | Dependency versions are unpinned; tracked model loaded at Flask import; runtime is Python 3.10 versus proposed 3.12 in plans. | Reproducibility/compatibility are unverified. Do not load model to inspect it. |
| F08 | Runner note references `diag_training_runner.yml` and `diag_staging_runner.yml`; neither exists in local develop. It uses old long workflow filenames unlike the four current files. | Distinguish proposed/external/default-branch diagnostics from local presence; no claim of successful diagnostics. |
| F09 | Deployment artifacts are looked up by exact Git tree; adding docs changes that tree. A documentation commit may trigger existing CI/delivery because no path filtering exists. | Document the coupling before any requested commit/push. No workflow change or remote dispatch performed. |
| F10 | Current staging checks cover only Iris smoke behavior. Workflow manifests omit planned full BTS/data/MLflow lineage; no current Compose or monitoring implementation. | Green workflow source is not proof of assignment completion. Runtime and Actions outcomes were not tested. |
| F11 | Source rollback starts the previous image after failed candidate readiness but has no second readiness probe for that restored image. Staging admission also does not fully implement all planned provenance checks. | Static observations only; detailed engineering review/changes need a separate request. |
| F12 | Annotation PDF extracts identical text to clean assignment but emits `Bad block header in flate stream`. | All eight pages rendered/read visually; highlights emphasize existing requirements. Clean PDF remains requirements source. Successful rendering does not prove structural integrity or recover hidden annotations. |
| F13 | `.git` internals, model binary semantics, live VM state and older external chats are not exhaustively inspected. | Explicit inspection boundaries; never claim those were fully read or verified. Model byte/hash inventory is safe; no deserialization. |
| F14 | Meeting's two-VM-first decision differs from later three-VM recommended architecture. | Preserve dates/provenance; obtain actual deployment decision/evidence when relevant. |
| F15 | Git-configured name differs from roster/requester. | Resolved for this user: confirmed name José Nuno Monsanto. GitHub username remains unverified; future user must identify themselves. |

## Broken local links observed

- `docs/cicd/THREE_VM_CONFIGURATION_SHEET.md`: `DATASET_PLAN.md`, `IMPLEMENTATION_PLAN.md`, `TUTORIAL_REPOSITORY_ANALYSIS.md`, `VM-configs.md`.
- `docs/cicd/implementation_plan_cicd.md`: `IMPLEMENTATION_PLAN.md`, `TUTORIAL_REPOSITORY_ANALYSIS.md`, `VM-configs.md`.
- `docs/feature-engineering/DATASET_PLAN.md`: `IMPLEMENTATION_PLAN.md`, `implementation_plan_cicd.md`.
- `docs/planning/IMPLEMENTATION_PLAN.md`: `THREE_VM_CONFIGURATION_SHEET.md`, `VM-configs.md`.
- `docs/vm/THREE_VM_CONFIGURATION_SHEET.md`: `DATASET_PLAN.md`, `IMPLEMENTATION_PLAN.md`, `TUTORIAL_REPOSITORY_ANALYSIS.md`, `implementation_plan_cicd.md`.

Correct context paths can be found in `INVENTORY.md`. Other plain-text references inside runbooks may also assume the old flat layout; the automatic check covered Markdown link syntax only.

### F06 authorization update — 2026-10-20T17:46:32+01:00

José Nuno Monsanto explicitly authorized tracking docs/vm/vm-pws.txt as sole credential-file exception (fail-safe). Earlier exclusion applies historically; inclusion is now allowed within approved commit/push scope. Build-context exclusion and no duplication into logs/output still apply. Original file unchanged.

### Meeting #2 follow-up — 2026-10-20T19:55:34+01:00

Minutes `docs/meetings/Ata Reunião 2 10 20.txt` ask how GitHub Actions connectivity works with the VPN. Unresolved meeting question; runner installation/test reports remain unverified against live hosts/Actions. No issue created or technical investigation requested.

### CI/CD summary review — 2026-10-20T20:26:42+01:00

See `docs/cicd/CICD_SUMMARY_REVIEW.md`: summary overstates guaranteed record creation and rollback; candidate chain root is null; flight terminology exceeds current Iris implementation. Current Delivery context plus tracked credential strengthens F06 exposure concern; no builds/publishing executed here or fix authorized. Findings are local review notes, not new GitHub issues.

### Meeting #2 follow-up scope — 2026-10-20T20:55:15+01:00

New minutes lines propose external app exposure/Nginx, MLflow/script/promotion, Compose and personal-machine code import. Owners/deadlines, routing/VPN details, promotion gates and supplied code/tutorial evidence remain unspecified. No implementation authorized by minutes review; no issues created.

### F16 — Shared release-directory ACL mask — 2026-10-24 — brunodu

Delivery 39755307580 failed at manifest storage (verified GitHub job/log read). Requester-supplied handoff reports the missing /srv/releases and parent ACLs were fixed manually on VM1, then reproduces install -d masking inherited runner write access. Local correction adds -m 0770 in Delivery and Staging only; Linux ACL and YAML/Bash checks passed. Real-run verification remains pending. Existing 0755 Training-owned release directories cannot be repaired by Staging; owner/admin repair needs an explicitly authorized operation. See ../vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md.

F06 remains open: the inspected historical run's image build/publication succeeded before manifest failure; current whole-repository build context can include the tracked credential note. No image contents inspected or secret copied. Review build exclusions before authorizing another build/publication; no Docker/credential changes in this patch.

Historical cutoff evidence: commit 664c231 exists in fetched develop history, but this chat lacks José Monsanto's original post-cutoff final reply and independent push-verification output. Preserve the gap; do not reconstruct it from the merge alone.

### F06 local packaging remedy and F17 commissioning gate — 24 October 2026 — brunodu

Local default-deny Docker context, explicit COPY and isolated allowlisted context helper implemented; actual synthetic exclusion and runtime filesystem checks passed. Existing credential note unchanged, never read/copied; any historical image exposure not inspected or claimed resolved. Local remedy is not remotely active until reviewed integration.

F17: default-main workflow_run definitions must be updated deliberately; current new source includes manual-only production so main synchronization will not automatically deploy once integrated. Old definitions may run on the first develop push. Real reviewed CI push event rerun/Delivery/Staging acceptance, branch protection enforcement and peer review remain pending. Manual CI dispatch deliberately cannot bypass Delivery push admission. See ../cicd/CI_VALIDATION_AND_COMMISSIONING.md.

## Findings reconciliation — 2026-10-25T12:48:56.435000+00:00 — jnmonsanto

- F01/F02/F04: old owner references, VM2 address .166 and relative links remain historical documentation issues; use the inventory and current paths. Original runbooks were not corrected.
- F03: duplicate VM sheets will be checked at the checkpoint; originals retained.
- F06: packaging remedy present in HEAD (default-deny, explicit COPY and context helper); historical image exposure not audited. Credential note preserved with metadata-only coverage.
- F07: dependencies/base now pinned to Python 3.10; app.py still loads the model during import. Do not infer flight reproducibility or permanent security.
- F11: current rollout checks health after rollback and preserves the previous container/configuration; the missing check concerned an older version. The latest report documents Docker tests; no new tests were executed here.
- F15: requester confirmed jnmonsanto in this chat; identity was not inferred from the local account.
- F16/F17: the later report documents actual jq/ACL checks on VM1 and VM2 preparation. Complete automatic-chain acceptance, Production Runner registration and main integration need current evidence. PR #10 appears as a merge in local history; live state/reviews were not consulted.
- F18: transcript gap for post-cutoff operations on 24 October, partly described by the technical report; do not claim a complete transcript or reconstruct missing messages.

Summary and provenance: [consolidated context](CONSOLIDATED_CONTEXT.md).

## Flight implementation findings — 2026-10-25T15:19:33.385597+00:00 — jnmonsanto
- Shared feature schema/validator and separate local flight API now implemented; the deployed/Iris release path is unchanged. No claim of flight deployment.
- All24 full-feature2022–2023 archives downloaded, each109 columns,673536711 compressed bytes. Archive/size/SHA integrity verified; full row-level duplicate/key/population audit beyond the2-month pilot remains open.
- Tail identity is retrospectively operated aircraft; as-of-scheduled-departure assignment evidence missing. Flights constant1.00 in all537902 January2022 rows, not demonstrated aircraft lifetime counter. Both withheld from model inputs.
- Strict2400 rejection, required raw fields/evaluator schema and final limits need review. No UTC timestamp without timezone/DST/rollover semantics.
- Three fixed disjoint windows implemented; final-test outcomes unconsumed by development. One-time final testing still pending model/feature freeze.
- Small real pilot severely underdetects delays (severe recall2/164); no production-quality claim. Weighting/ablation/challengers/full-data scaling and shared experiment tracking remain future work.

## L03 analysis evidence — 2026-10-25T18:32:53.331154+00:00 — jnmonsanto
PCA/LDA and statistical/ROC feature selection are now implemented and locally verified.72 real pilot configurations/45figures generated, but evidence covers January-only2000/2000 samples, not a full2022/2023 temporal comparison. Best pilot numeric/PCA95/tree macro-F1 .353637 vs Dummy .293915; weak severe recall remains a concern. Sparse categorical expected counts, dependent flights, constant January calendar variables and lack of date-block uncertainty limit selection claims. Complete source/data/config provenance retained, test_evaluatedFalse. No final production feature/model selection accepted.

## Monitoring findings — 2026-11-06T21:50:18+00:00 — Bruno Su Du (brunodu)

Sources: [MONITORING-REVIEW-20261106-01 and CODEX-MONITORING-20261106-02](interactions/2026-11-06.md). Open unless stated.

- M01 (high): with monitoring enabled, `/classify` returns 400 for rows the model can classify when `OP_CARRIER_FL_NUM` is null, empty, non-numeric, 0, boolean or space-padded (`laia_flights/api.py`). Reproduced locally by Claude. VM2 production reportedly runs in monitored mode.
- M02 (high/medium): flight-identity label import rejects the whole file if any flight has no matching prediction (`laia_flights/monitoring_store.py`); a raw BTS monthly file will fail unless pre-filtered. Reproduced locally.
- M03: production VM2/VM3 changed from uncommitted code outside the PR/review policy; until merged, a normal main Deployment replaces the monitored container without monitoring.
- M04: Deployment workflow now requires VM2 monitoring provisioning (`/etc/laia/config/producer.env`, `laia-production-spool`, `/etc/laia/secrets/*`, CA).
- M05: Codex used `docs/vm/vm-pws.txt` for sudo, installed server software before the "confirm first" constraint, removed VM3's default Nginx site symlink and cleaned up remote diagnostic resources without an explicit chat approval. Review with the team.
- M06: no contemporaneous interaction log for the Codex session (the requester limited logging to "[记录]" messages); backfilled with paraphrased prompts.
- M07 (lower): central `/metrics` recomputes the full report per scrape (~2 s for 100k predictions locally); a permanently rejected batch blocks the shipper; no retention policy; 7-day default window vs possibly monthly label release; CI `timeout-minutes: 20` with the added full-stack job; the notification sink reuses the read token.

### Status update — 2026-11-06T23:37:07+00:00 — Bruno Su Du (brunodu)

Source: [MONITORING-FIXES-20261106-04](interactions/2026-11-06.md).

- M01: fixed — invalid flight-identity metadata is stored as null; the `/classify` outcome is unchanged. Not yet deployed to VM2.
- M02: fixed — unmatched and cancelled/diverted outcomes are skipped and reported; `--require-all-matched` keeps the strict mode. Not yet deployed to VM3.
- M08 (new, fixed): re-importing the same label with a later availability time rejected the whole import; it is now a duplicate that keeps the first availability.
- M09 (new, open): the default 7-day rolling window and previous-window drift baseline may not fit round-based label releases; there is no training-data drift reference; node exporters are not deployed, so host alerts are inactive; alerts reach only the local sink on VM3.
- M10 (new, open, low): `tests/test_rollout_docker.py:129` compares container mounts in order, which Docker does not guarantee.
- M03/M04: unchanged until this branch is merged and deployed.

### Status update — 2026-11-07T00:44:37+00:00 — Bruno Su Du (brunodu)

- M10: fixed in the working tree — the Docker rollback test compares mounts by destination; it was the cause of the PR #24 CI failure. See [CI-FIX-20261107-03](interactions/2026-11-07.md).

<!-- Local additions preserved 2026-11-07T17:18:38.626603+00:00; prior checkout model-feature-engineering; jnmonsanto; incoming content retained above. -->

## Fetch findings — 2026-11-04T11:20:27.143610+00:00 — jnmonsanto

Current fetched source supersedes older Iris/manual-production assumptions. Main/develop diagnostic-workflow tree mismatch persists and may prevent staged-release lookup; README CI/manual-production prose is stale. No trained-model quality gate seen in incoming Delivery changes. Historical image exposure remains unaudited. Production-runner evidence is user-reported, not a new live check. See [reconciliation](PROJECT_STATE.md) and original [November3 record](interactions/2026-11-03.md).

<!-- Incoming append from origin/develop, reconciled 2026-11-07T15:37:56.659833+00:00 by jnmonsanto exchange FETCH-20261107-01 -->

## Monitoring findings — 2026-11-06T21:50:18+00:00 — Bruno Su Du (brunodu)

Sources: [MONITORING-REVIEW-20261106-01 and CODEX-MONITORING-20261106-02](interactions/2026-11-06.md). Open unless stated.

- M01 (high): with monitoring enabled, `/classify` returns 400 for rows the model can classify when `OP_CARRIER_FL_NUM` is null, empty, non-numeric, 0, boolean or space-padded (`laia_flights/api.py`). Reproduced locally by Claude. VM2 production reportedly runs in monitored mode.
- M02 (high/medium): flight-identity label import rejects the whole file if any flight has no matching prediction (`laia_flights/monitoring_store.py`); a raw BTS monthly file will fail unless pre-filtered. Reproduced locally.
- M03: production VM2/VM3 changed from uncommitted code outside the PR/review policy; until merged, a normal main Deployment replaces the monitored container without monitoring.
- M04: Deployment workflow now requires VM2 monitoring provisioning (`/etc/laia/config/producer.env`, `laia-production-spool`, `/etc/laia/secrets/*`, CA).
- M05: Codex used `docs/vm/vm-pws.txt` for sudo, installed server software before the "confirm first" constraint, removed VM3's default Nginx site symlink and cleaned up remote diagnostic resources without an explicit chat approval. Review with the team.
- M06: no contemporaneous interaction log for the Codex session (the requester limited logging to "[记录]" messages); backfilled with paraphrased prompts.
- M07 (lower): central `/metrics` recomputes the full report per scrape (~2 s for 100k predictions locally); a permanently rejected batch blocks the shipper; no retention policy; 7-day default window vs possibly monthly label release; CI `timeout-minutes: 20` with the added full-stack job; the notification sink reuses the read token.

### Status update — 2026-11-06T23:37:07+00:00 — Bruno Su Du (brunodu)

Source: [MONITORING-FIXES-20261106-04](interactions/2026-11-06.md).

- M01: fixed — invalid flight-identity metadata is stored as null; the `/classify` outcome is unchanged. Not yet deployed to VM2.
- M02: fixed — unmatched and cancelled/diverted outcomes are skipped and reported; `--require-all-matched` keeps the strict mode. Not yet deployed to VM3.
- M08 (new, fixed): re-importing the same label with a later availability time rejected the whole import; it is now a duplicate that keeps the first availability.
- M09 (new, open): the default 7-day rolling window and previous-window drift baseline may not fit round-based label releases; there is no training-data drift reference; node exporters are not deployed, so host alerts are inactive; alerts reach only the local sink on VM3.
- M10 (new, open, low): `tests/test_rollout_docker.py:129` compares container mounts in order, which Docker does not guarantee.
- M03/M04: unchanged until this branch is merged and deployed.

### Status update — 2026-11-07T00:44:37+00:00 — Bruno Su Du (brunodu)

- M10: fixed in the working tree — the Docker rollback test compares mounts by destination; it was the cause of the PR #24 CI failure. See [CI-FIX-20261107-03](interactions/2026-11-07.md).

### Fetch status — 2026-11-07T15:37:56.659833+00:00 — jnmonsanto
Fetched main/develop trees now identical: prior diagnostic-workflow mismatch resolved. Monitoring M01/M02/M08/M10 fixes are committed in fetched ancestry; latest server rollout and hosted check/review status unverified. M04/M07/M09 operational boundaries remain; no claim of current VM fixes.

- 2026-11-07T16:34:17.742036+00:00 — jnmonsanto — MLflow commissioning pending: local implementation validated, but actual HTTPS/VPN/current installation/real CI chain/PostgreSQL/serverimage/reboot/restore not established. Provisional candidate gates need calibration; see MLFLOW-IMPLEMENT-20261107-11.

- 2026-11-07T16:38:47.581253+00:00 — jnmonsanto — Supersedes localimplementationavailability: discarded and removed as requested. VM-guided installation remains pending; no trackedcandidatepolicy or localMLflowcode now available.

### MLflow Actions local checkpoint — 2026-11-07T17:37:55.957981+00:00 — requester jnmonsanto
Local uncommitted implementation on codex/mlflow-actions (origin/develop 0eff0c4): Delivery tracks/selects/registers exact candidate; Staging approves matching registry version after rollout/checks and cleanup. Macro-F1 ranking plus required delay-precision gate; selection mode and all numeric thresholds remain unapproved/unset. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Final affected tests65 passed including real local MLflow roundtrip; earlier full suite517 passed4 skipped. Ruff/mypy/actionlint/ShellCheck pass. No VM/GitHub/commit/push action. Preserve concurrent holdout census evidence and all pre-existing memory.

### Superseding selection decision — jnmonsanto — 2026-11-07
User chose five chronological folds, logistic regression only, no minimum performance thresholds. Current code compares four encodings by mean macro-F1 over expanding whole-date development folds; Q4 holdout remains outside selection; dummy diagnostic only. MODEL_MIN_* and MODEL_SELECTION_MODE are no longer required. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Local uncommitted edits; live verification pending.

### Offline feature-study revision — 2026-11-07T18:39:07.785507+00:00 — jnmonsanto
Revised notebooks/01_flight_features_baseline.ipynb:36 independent date/clock/scaler logistic configurations and10conditional ablations, five whole-date folds inside2022, manual reviewedproposal before2023report, no Q4. Added feature_study.py, numeric_scaling options(defaultstandardunchanged), ordinal_day extractor; no activeprofilechange. 528tests passed4skipped; notebook synthetic smoke allcells passed. Historical94embeddedoutputs preserved at ignored artifacts/feature-notebook-before-revision-20261107.ipynb; source output-free. New realflightwinner NOT established; earlier textual/all/logistic0.3774 provisional. Pipeline stillfourprofile comparison pending realstudy/reviewedrecipe adoption. GitHub variables/secrets user-reported configured; no newexternal action/commit/push. See docs/feature-engineering/BASELINE_FEATURE_STUDY.md.


### M11 — VM2 monitoring image and Compose module paths can diverge — 2026-11-08T15:32:55+00:00 — BrunoSuDu

**Open.** [Deployment attempt 1](https://github.com/LAIA-Project/LAIA/actions/runs/42489530308) of `main@e8e0189` found and verified `r42479334113-1` for source tree `07136fe2da3315435e4898de12c8e0dc74e57ea4`. The production monitoring prepare step failed with a generic subprocess error and the API rollout was skipped. The previous successful Deployment was PR #25 on `main@db21945`. [Previous Deployment](https://github.com/LAIA-Project/LAIA/actions/runs/42386855854)

Commit `e26d696` moved monitoring code into packages. The checked-out `compose.shipper.yaml` imports `laia_flights.monitoring.store` and `laia_flights.monitoring.transport` in `spool-init` and invokes `scripts.monitoring.monitoring` for the shipper. It uses the separately installed immutable image in `/etc/laia/config/producer.env`. The layout handoff recorded that no new image was built or rolled out at the time. The mismatch is consistent with the observed failure if the 6 November image is still pinned. The exact image on VM2 and the import failure need the checkpoint A probe. The store source diff changes two imports and retains SQLite schema version 3. [Layout change](https://github.com/LAIA-Project/LAIA/commit/e26d696702385860189c4d8f4c11b61b34d142ff)

CI builds an isolated monitoring image from the checkout. Staging validates the candidate serving image. Both can pass while production points to an incompatible, separately provisioned monitoring image. A proposed production preflight would verify the installed image and import the Compose-referenced modules with no network or mounts before initialization. Pairing the image ID with the Compose revision in release evidence would make the runtime dependency reviewable. [Checkpoint record](interactions/2026-11-08.md#monitoring-vm2-20261108-a--bruno-su-du-brunosudu)


#### Checkpoint A confirmed — 2026-11-08T15:38:32+00:00 — BrunoSuDu

Direct SSH confirmed `/etc/laia/config/producer.env` mode `0644`, owner `root:root`, and pin `sha256:5ed9e3b22c03f524408ffe351918561e4b081e9dc0fc338df54830bc60db275a`. Bruno's on-VM Docker probe verified that installed ID and got `ModuleNotFoundError: No module named 'laia_flights.monitoring'` (exit 1). The target Compose uses this same import at the start of `spool-init`. The running API digest matches the last successful PR #25 deployment and the shipper remains healthy on the old image. The VM2 host bundle `20261106-e160756ab0be` still uses the old module names. The image/Compose mismatch is confirmed and remediation is open pending checkpoint B approval. [Evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-a--bruno-su-du-brunosudu)


#### Checkpoint B candidate — 2026-11-08T15:52:33+00:00 — BrunoSuDu

The original monitoring Dockerfile at `e8e0189db89c8f2b58c122836461b59b6b183edc` (tree `07136fe2da3315435e4898de12c8e0dc74e57ea4`) built Linux/amd64 image `sha256:f73023534e803d8badd41dd033dc495d78511ed64f53aae9d66f64d856c08bee` from a byte-verified isolated export. All three new module imports passed with effective UID/GID 10001/10001. A `docker save` archive with SHA-256 `5445c6517a366f9236014b201cb2a0d14a2d97da3f1e7ce53d2281ea63c4a087` is staged locally. Verified all ten layer digests and the exact 33 application files. No project credentials, dataset, models, runtime state or downloaded package cache were found by the audit. The original base and package install retain 2,386 Python library bytecode/cache paths, 133 dependency data-format paths and seven OS cache paths in the layers. A literal whole-image zero data/cache criterion remains unmet by the unchanged Dockerfile. No VM operation was performed. C awaits review of the exact candidate and pin. [Evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-b--bruno-su-du-brunosudu)


#### Checkpoint C configuration readback — 2026-11-08T16:12:36+00:00 — BrunoSuDu

The approved archive and exact e8e0189 shipper Compose were transferred to `/tmp/laia-monitoring-e8e0189.jhdKUjg5` on VM2, and both SHA-256 checks passed. Direct SSH verified that `/etc/laia/config/producer.env` now differs from `/etc/laia/config/producer.env.bak-20261108` only in its image pin `sha256:f73023534e803d8badd41dd033dc495d78511ed64f53aae9d66f64d856c08bee`. Both files are 0644 root:root. Quiet Compose validation with the exact staged file exited 0. The exact privileged commands and installed Docker image ID remain pending operator evidence because noninteractive sudo is unavailable. Deployment rerun remains gated. [Evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-c--bruno-su-du-brunosudu)


#### VM2 production repair verified — 2026-11-08T16:36:29+00:00 — BrunoSuDu

**VM2 resolved.** Bruno manually loaded `sha256:f73023534e803d8badd41dd033dc495d78511ed64f53aae9d66f64d856c08bee` from the local `e8e0189` build and updated the single image pin. The backup and edited producer configuration retained `0644 root:root` and quiet Compose validation passed. Bruno then reran the failed job. Production monitoring prepare, exact API rollout and forwarding verification passed on attempt 2. The new shipper was healthy in the operator snapshot. Keep old image `sha256:5ed9e3b22c03f524408ffe351918561e4b081e9dc0fc338df54830bc60db275a` and `producer.env.bak-20261108` for rollback through the one-to-two-day observation window. [Deployment attempt 2](https://github.com/LAIA-Project/LAIA/actions/runs/42489530308/attempts/2) · [Operator evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-manual-outcome--bruno-su-du-brunosudu-事后补记)

**Architecture gap remains open.** The production monitoring image is manually built and loaded from a local tar, outside the project registry release path. This replacement image was built locally from `e8e0189` and loaded on VM2 without publication to GHCR or another registry in this release. CI builds a fresh isolated stack and Delivery publishes the serving image. Staging validates that serving image. The chain does not build, publish or advance VM2's separately pinned monitoring image along with the production Compose. That delivery gap let the pre-move image persist when the checked-out Compose switched to new import paths. The direct failure was the missing module in `spool-init`. A follow-up could build and publish a monitoring image in CI, bind the same-release Compose and image digest in provenance, and deploy the pair by immutable digest with an import preflight.

**Other operational follow-ups.** The VM3 central stack still needs a paired image and `compose.yaml` upgrade according to the operator's account. The VM2 host bundle `/opt/laia/monitoring/releases/20261106-e160756ab0be` still uses the old module paths as verified at A. Those surfaces are separate from the runner-checkout Compose used in the successful rerun. No VM3 receipt evidence was obtained in this backfill. [Interaction](interactions/2026-11-08.md)

### Arrival-default correction — 2026-11-08T17:36:36.779644+00:00 — jnmonsanto

Local arrival-default mismatch corrected: eight legal sources retained unless explicitly dropped. Deployment boundary remains: production was last observed serving a seven-source artifact; source fixes need new training/registration/image/Staging and reviewed production release. No newer live production check performed during implementation. No live GitHub variable setting inferred from local filenames. See November8 arrival-default interaction and final checkpoint.

## Memory synchronization — 2026-11-09T01:20:30.595236+00:00 — jnmonsanto

Refresh9November: notebook retains outputs in8code cells; latest recorded738passed21skipped12notebook-tests-deselected is not a clean full-suite result. README validation subsection still starts with earlier731/21 and lags newer recorded selection work. Baseline676-fit and expanded Delivery498073-fit/1320256-association-test workloads require measured capacity; hosted config is user-reported delivery.json, policy variable not freshly verified. Pinned artifact remains untracked in current checkout although enabled workflow requires tracked policy. No fixes/remote actions authorized or performed in this memory refresh.

## No candidate-versus-deployed model comparison gate — 2026-11-10 — Miguel Santos (identity unconfirmed; inferred from account email)

Observation from reading `.github/workflows/1_ci.yml`, `2_delivery.yml`, `3_staging.yml`, `4_deployment.yml` and searching `.github/workflows` and `scripts/` for comparison terms (better, improv, champion, incumbent, compare, regress, outperform): no step compares a newly trained candidate with the currently deployed production model, and none blocks deployment when the candidate is not better. Existing gates check that the model works, not that it is good: CI uses a fixture model; Delivery checks report fields (`status`, `test_evaluated == false`, `q4_selection.eligible`, MLflow version) and trains with `selection.minimum`; Staging runs `smoke_api` and approves in MLflow; Production rolls back on failed health checks only. `selection.minimum` compares candidates within one run and is `{}` in `configs/training/baseline_delivery.json`, so it sets no floor. The only human quality control is the reviewed develop-to-main merge. Earlier related notes (the 2026-11-04 fetch finding "no trained-model quality gate seen" and the user decision of no minimum thresholds) did not record the missing comparison against the deployed model. Status: open, not fixed; no code, workflow or GitHub change made. Possible future work, for the team to decide: read the production model's macro-F1 from MLflow, evaluate both on the same Q4 data in Staging and fail if the candidate is worse. Evidence is from reading source files only; no workflow run was inspected.

### Status update — 2026-11-11 — Miguel Santos (revises the 2026-11-10 update)

Design changed at the requester's direction: no blocking Delivery gate. The Delivery-stage step, `selection.promotion` config/schema and their test edits were removed (the files were restored from Git). Instead, `4_deployment.yml` (push to `main`) gets a non-blocking step that warns before rollout when the staged model's Q4 macro-F1 is below the model holding a new MLflow `production` alias, plus a step that sets that alias after a successful rollout and monitoring check. Code: `compare_with_production`, `approve_production`, `warn-regression` and `approve-production` in `scripts/tracking/mlflow_tracking.py`; tests in `tests/tracking/test_promotion_gate.py`. Local evidence: `tests/tracking` and `tests/training/test_delivery.py` 72 passed, 2 skipped; Ruff clean; full suite and mypy not re-run after the change. Not verified: actionlint, real MLflow server, production runner (needs MLflow variable/secrets), hosted workflow run. Still uncommitted on branch `feat/delivery-promotion-gate`; the finding stays open until reviewed, merged and exercised. Details in [CONFIGURABLE_DELIVERY](../cicd/7_CONFIGURABLE_DELIVERY.md).

### Status update — 2026-11-24 — recorded by brunodu

The warning-only comparison step was committed as `e94f09f` and merged to `develop` through PR #35 (MERGED 2026-11-24T17:14:31Z, merge `9088ba1`; GitHub `reviewDecision` empty). Not yet verified: a hosted `4_deployment.yml` run against real MLflow.

## Leaderboard contract open items — 2026-11-24 — brunodu

Branch `feat/leaderboard-contract` (uncommitted at recording time, base `9088ba1`). Local evidence: ruff, mypy, full pytest 762 passed / 23 skipped; Codex reports both CI promtool checks and the isolated Docker monitoring acceptance passed within 180 s (not rerun by Claude). Not deployed; no VM touched.
- Deployment: monitoring ledger schema v4 rejects v3 databases. VM3 and VM2 test ledgers must be backed up and reinitialized, and the old `flight-api` container removed before the first v4 release (runbook `docs/monitoring/1_LOCAL_MONITORING.md`). No rollback container exists during that first release.
- Model team: server-side fallback returns `on_time` for rows with null/invalid required fields. Recommended: fold-local imputation with missing indicators, retrain, then remove the serving fallback. Watch `laia_monitor_fallback_ratio` after the first sandbox runs (e.g. `FL_DATE` format mismatch would make every row fall back).
- Observe after deploy: whether sandbox reuses `request_id` (`record_outcomes` cost grows with retained attempts); the `invalid` label counter (labels with missing outcomes are skipped by design); real live label delay p50/p95 to tune `expected_label_delay_seconds`.
- Service alert trade-off: live/manual service window 6 h with `minimum_service_support` 5; one failure keeps the error rate elevated for up to 6 h.
- Interface dependency: `laia_flights/serving/api.py` calls `normalize_record`, `parse_value`, `InputError`, `input_fields` and the `fields`/`aliases` config structure; André's features work should keep them stable.
- Pre-existing: the API still runs Flask's development server (`flight_app.py`); consider waitress before live scoring.
### Leaderboard follow-up status — 2026-11-24T23:41:52+00:00 — brunodu

- PR #36 merged to `develop` on 2026-11-24T21:30:25Z by jnmonsanto; GitHub shows only Copilot comments and no approving review. PR #37 (`feat/testes-validacao`, dtoandre) was merged directly into `main` at 22:54:23Z by jnmonsanto and carried PR #36 with it, bypassing the develop-to-main release step.
- Production is unchanged: Deployment 45505233220 stopped at "Find staged release". Until the VMs are prepared, a deployment that finds a staged release would fail at "Prepare persistent production monitoring" (the v4 shipper Compose imports `check_schema`, absent from the installed monitoring image) before touching the API.
- Blocker (dtoandre's change): `2_delivery.yml` checkout uses `lfs: true`, the training runner lacks `git-lfs`, and the repository has no `.gitattributes`; Delivery 45508410873 fails, so no new staged release can be produced.
- Follow-up fixes on `fix/leaderboard-review-followups` (Copilot, code review, Codex, Gemini): replay windows skip wall-clock pruning and label expiry; unknown predictor classes return 500; notifications keep `mode`; `LAIAFallbackRatioHigh` alert; fallback panel colours; `minimum_service_support` validation; cutover checklist `docs/monitoring/5_V4_CUTOVER_CHECKLIST.md`. Deliberately not changed: single-element array class check, test clock, Alertmanager `group_by`, read-only version probe, alert minimum sample, checklist E.2 ordering.
- Positive evidence: Staging 45508898291 deployed PR #36 serving code to VM1 and passed smoke checks (including row fallback).
### M11 and v4 cutover progress — 2026-11-25T02:03:18+00:00 — brunodu

- Monitoring image `laia-monitoring:ccb85f0` built locally from a byte-verified clean export of `ccb85f0` (PR #38 head) for linux/amd64, user `10001:10001`; archive SHA-256 `d6a561be504305effa7965c3c76fc26c18b0178b6bca03d5906fa23d3b923ebf`. Loaded on VM3 and VM2 by brunodu; both report image ID `sha256:0dc2d2810ec43207c8533da17cf8fc5e5e5cbdf6ddc67a8f292ee0ad01bc863e` (containerd image store; the config digest is `sha256:619c9b88…`).
- **M11, VM3 part resolved:** VM3 `current` now points to `/opt/laia/monitoring/releases/20261125-ccb85f0` (previous `20261106-e160756ab0be`); `monitoring` and `notification-sink` run the new image with a fresh v4 ledger; all six services healthy; nginx `client_max_body_size 16m`. The v3 ledger backup `/srv/laia/monitoring-backups/v4-cutover-vm3-20261125/vm3-central-v3.sqlite3` verified as schema 3, 74 requests, 10050 predictions, `integrity_check` ok.
- VM2 unchanged: old shipper image and v3 spool; shipper reported `checkpoint 74`, `pending_count 0`. Delivery from the v3 shipper to the v4 central service is not yet observed (no new events). VM2 cutover (checklist stage F) waits for the finalist bundle, a successful Staging run and PR #38.
- Until VM2 is cut over, the production API is the old v3 contract and rejects leaderboard requests that carry `request_id`/`mode` with 400.
- The architecture gap in M11 (no automated monitoring image build/publish) remains open; a separate task was proposed.
## 2026-12-03 source-reading observations — José Nuno Monsanto

Unfixed observations from complete source/configuration reading (not runtime validation):

- deploy/monitoring/grafana/dashboards/flight-monitoring.json describes a seven-day model window, whereas laia_flights/monitoring/service.py defaults to three days. Its report-age description says normally under 30 seconds although the default refresh is 60 seconds.
- Dashboard subgroup descriptions claim insufficient-support metrics are hidden; report/service code and tests/monitoring/test_monitoring_report.py instead expose metrics for labelled groups while gating alerts by support. CPU panel legend includes mountpoint although its CPU series lacks that label.
- Legacy scripts/training/delivery.py preflight requires Q4 configuration but its CLI rejects Q4; current workflow invokes frozen_delivery instead. No fix or test execution authorized by the reading request.

Evidence/coverage: interactions/2026-12-03.md SOURCE entries and snapshots/2026-12-03-outside-docs-reading.tsv. Binary artifacts are hash-verified/static-prefix-inspected only; do not describe them as fully interpreted or evaluated.


## Copilot sync qualification — 2026-12-06 — José Nuno Monsanto

No new implementation or runtime evidence in the latest Copilot work: memory-only
commit `1f698fa` verified locally. Existing findings remain unverified/unfixed by
this sync. The December 3 binary static-prefix limitation immediately above was
superseded by the same-day safe full static inspection recorded in PROJECT_STATE
and the three static-inspection JSON snapshots; this is still not model execution.
No new remote/VM evidence resolves historical deployment blockers. Copilot's exact
post-cutoff final reply is unavailable; Git verifies the commit but cannot recover it.


## Exhaustive ablation workload — 2026-12-06 — José Nuno Monsanto

Implementation is available, but full24candidate catalog creates204799compatible
subsets. Opt-in3model/four-grid/five-seed example exceeds retained resource caps
and is deliberately rejected. No performance/runtime estimate or real BTS
quality result established. A release must have a fresh model bundle matching its
reviewed experiment; active historical bundle/config remain unchanged. Current
feature formulas are limited to supported deterministic extractors. New
label-derived mean/probability features require separate availability-safe
implementation and fold-local fitting, not arbitrary JSON code.


## Exhaustive workload count correction — 2026-12-06 — José Nuno Monsanto

Requested cyclic hour/minute alternatives increase automatic catalog28candidates,
591871subsets. Previous24/204799counts are historical. The opt-in three-family
four-grid/five-seed example now requires8878065runs and up to577074420fits. Caps
remain135/676; budget guard verified. No actual performance/runtime claim.


## Projection workload update — 2026-12-06 — José Nuno Monsanto

Five enabled representation arms increase opt-in full workload to44390325runs
and2885371320upper-bound classifier fits. Caps unchanged; no full experiment
executed. PCA/LDA numeric-only candidates on categorical-only subsets explicitly
fail and remain in search records. Dense/rank-deficient projection limits remain
applicable; no claim that every projection is suitable for every subset.


## Joint protocol workload supersedes nested count — 2026-12-06 — José Nuno Monsanto

Opt-inexample nowjoint:887806515classifierfitupperbound,177561300seedruns,all
591871subsets/fivearms/fiveseeds. Earlier2885371320count applies to nestedmode.
Caps unchanged; no full experiment run. Existing limits/inapplicable projections
remain explicit. Caching/resumability/parallel execution and measured runtime/
storage budget remain pending. A fresh joint releasebundle matching active
notebook.json is still required before publication; originalbundle retained.


## Cache performance boundary — 2026-12-06 — José Nuno Monsanto

Run-scoped caching is implemented and synthetically verified, but no real BTS
speedup,hit-rate,peak-RSS or storage/runtime benchmark has been run.128MiB payload
limit excludes live matrices,models,keys and copies; it is not a process memory
cap. Classifier fits remain887806515upper bound; existing caps stay unchanged.
No cross-run persistent reuse,result resumability or parallel workers yet.

2026-12-06 — José Nuno Monsanto: local joint-search result resumability implemented and synthetic interruption/recovery tested; earlier pending-resume statements are historical. Parallel execution, real-BTS timing and exhaustive-scale journal growth remain unverified. In-memory preprocessing cache is deliberately rebuilt. Input relocation or any config/budget/source/runtime edit requires a new run. Corrupt databases fail closed, unlike individually corrupt task/blob recovery.

2026-12-06 José Nuno Monsanto — bounded local parallel execution implemented; prior pending-worker notes are historical. GPU acceleration optional, limited to supported boosters and selected compatible build; current installed probes fallbackCPU. Real GPU training/CPUartifact transfer, wall-time benefit, journal/full-catalog scale and RAM/VRAM peaks remain unverified. Admission reservations do not enforce RSS/VRAM. One-active-GPU-fit semaphore does not eliminate per-process CUDA context memory. No fullstudy executed; rawfullwork remains massive.

2026-12-06 José Nuno Monsanto — realBTS benchmark verifies8×1preferred over tested alternatives,330foldfits. Prior no-real-data-benchmark statements historical; GPU/fullscale remainunverified. Criticalnewverifiedmeasurement: eagercatalog andverboseGaussianfoldreports will exceedlocalRAM/disk wellbeforefullsearch completes; conditionalruntime8–14years. Recommendstreaming/compaction preservingallvalidcombos beforefullrun. Do not raisecaps/claimfullfeasibility fromworkerbenchmark. See benchmarkREPORT/rawJSON.

2026-12-06 José Nuno Monsanto — boundedstagedsearch/compactevidence implemented and realBTSpilotmeasured, addressing eagercatalog/verbosefoldmemorybarriers forboundedstudies. Originalexhaustive remainsinfeasible; stageddoesnotguaranteeoptimalcombination. Full4350study/2023validation/complete21archiveIO/allrawtraining/GPU performance unverified. Finalcap10k,iterationstoppingnotenabled,batchplateauimplemented. Forecast45–90minconditional. Needmatchingstagedselection/catalog/configwhenadoptingrelease.

2026-12-06 José Nuno Monsanto: one-validation-winner-per-familyVMhandoffimplemented;earlierrecommendation-onlynotes superseded. Preservefull15weightlocalrun forinspection;transferthree-weightdirectorywithall-seedauditJSON. LiveVM/MLflowadoption,newfullstudy/2023validationremainunexecuted. Defaultlegacyreleaseunchanged;reviewmustadoptmatchingconfig/catalog/bundle. Q4selectedscoreisnotunbiasedfinalperformance.

2026-12-06 — José Nuno Monsanto: notebook top-k export/manual shortlist removed; descriptive evidence preserved. All21 development archives verified; full configured staged run started at artifacts/staged-full-2026-12-06 (results pending). See ../model-development/experiments/2026-12-06-staged/REPORT.md.

2026-12-06 — José Nuno Monsanto: full staged run **complete**, superseding pending launch entry above.4200fits(4185search+15refits),15validationevaluations,31min10.21s,peakRSS2.815GiB/PSS2.354GiB;15localweights retained,3selected-onlybundle verified. Seedsforest44/xgboost42/lightgbm42;selectedmacroF1.341692/.336346/.337046,severerecall3.6–4.1%(weak). Full21devinputsverified;Q4untouched. Notebookdescriptivestudypreserved/topkremoved;newtestpassed,relatedsuite293pass/1skip. Evidence/report5files under ../model-development/experiments/2026-12-06-staged/ (REPORT.md,results.json,selection-summary.json,development-inputs.json,run-identity.json); tests/features/test_notebook_study.py added. NoVMtransfer/MLflowpublication/commit/push.

## Delay-performance diagnosis — 6 December 2026 — José Nuno Monsanto

Read-only reconstruction/inference confirmed the frozen training population hash and reproduced all three selected validation summaries. Final training has 733 severe examples; the initial 996-row screening fit has only 69. All selected models use full-matrix LDA (680/353/394 encoded inputs → 2 axes). No unprojected recipe was promoted; only 3/1/2 later unprojected rechecks used LDA-tuned parameters; all confirmation candidates remained LDA-all. Training macro-F1 RF0.99975/XGB0.68249/LGB0.71573 versus validation~0.34 demonstrates end-to-end overfitting. Severe AP0.094–0.099 versus prevalence0.0755 shows weak ranking; 88–89% of severe validation flights predicted on time. No class weighting; export quality minimums empty. Recommendation (not implemented): balanced promotion/matched projections, fold-local weights, learning curves/larger samples, stronger regularization, per-class diagnostic persistence and predeclared quality gates. Dense LDA at100k exceeds current256MiB limit; profile/admit before raising samples. No retraining/config/source/model edits or VM transfer. See ../model-development/experiments/2026-12-06-staged/ANALYSIS.md and diagnostics.json/search-diagnostics.json.

2026-12-06 — José Nuno Monsanto proposed fixed-core, encoding-only comparisons instead of feature-subset ablation, excluding year and keeping PCA/LDA notebook-only. Supported for the next experiment: year is constant2022; retain all scheduled predictor quantities and compare numeric/categorical/cyclic encodings with semantic exclusions. Balanced unique training samples with natural chronological holdouts are valid; compare against natural/unweighted and natural/class-weighted policies. Prefer class-stratified sampling from full eligible fold-training archives, not discarding the old10ksample down to2199rows. Implementation pending, no config/source/model changes or retraining. See ../model-development/ENCODING_ONLY_SEARCH_PROPOSAL.md.

2026-12-06 — José Nuno Monsanto: exhaustive encoding-only feasibility verified by pure enumeration:27calendar ×10departure ×10arrival=2700unique conflict-free recipes retaining all5identity predictors. Existingcatalogalreadyomitsyear;legacyprofilesincludeit. Onefixedbaseline/seed,3models×3folds→24300fits/policy,72900for3policies;5folds→40500/121500. Proposedtop5tuning+confirmation+final1950additionalfits,26250totalonepolicy. All proposed, no config/code/training changes. Runtime illustrativehours at10k, unmeasured atlargernewsettings; representativebenchmarkrequired. See ../model-development/ENCODING_ONLY_SEARCH_PROPOSAL.md.

2026-12-06 — José Nuno Monsanto requested cheaper baseline-window→smallgrid→fivefinalseed protocol. Proposed48structuredencodingrecipes(3calendarstyles×4departure×4arrival),2seasonalchronologicalwindows,top2recipes/family,8gridsettings,onefrozenrecipe×5seeds/family:288+96+15=399fits,15validationinference. Three imbalancepolicies initialcross→975fits. No predictorquantities dropped; mixedcomponent encodings omitted deliberately. Proposed10kactualtraining/window,50kfinal2022training; runtime20–45min(onepolicy)/45–90min(three) isunmeasuredplanningonly,ZIPpreparationalonepreviously~15min. No configuration/code/training changes. See ../model-development/ENCODING_ONLY_SEARCH_PROPOSAL.md.

## Compact encoding/imbalance pipeline — implemented 6 December 2026 — José Nuno Monsanto

Current notebook default: `configs/training/compact.json`, protocol `compact`.
Keeps all8predeparture sources/5identity predictors and calendar/bothclock quantities;
48groupedencodingrecipes, noyear or PCA/LDA predictor projections. Threepolicies:
natural/unweighted, same-natural/inverse-frequency trainingweights, andunique
class-balanced reservoirs drawnfromeachwindow's full eligible rawtrainingpool.
Holdouts/2023staynatural; 2023outcomes sampledonlyafterselection.json freezeswinners.
Two2022windows: April1–July15→July16–31; July1–October15→October16–31.
Defaults10kactualtraining/5kholdout perwindow,50kfinal2022training(49998balanced),
10kshared2023validation. Actualsupports/sha persist; rareclassquota downsamples
otherreservoirs uniformly (notprefixes), no duplication/synthesis.

CPUupperbound975fits:864screen+96grid+15final;495candidate/fidelityevaluations,
15validationinference. Top2encoding/policy pairs/family get8settingregularizationgrid;
retain screened baselines ifgrid regresses. Familywinner chosenon2022twowindows;
finalseeds42–46sharefixedtrainingpopulations. All15weights retained; version3
selected-onlyVMbundle exports3validationselectedartifacts. Fullperclassreports,
confusionmatrices/AP/AUC/logloss/trainingcounts persisted and verified. Existing
cache/source-runtimeidentity/resume/parentjournal/spawnedCPUadmission retained;
weightedboosterGPUCPUretry preservesrowweights,autoGPUworstcasecap1625.
Historicalbaseline/exhaustive/stagedconfigsandfrozenbytespreserved.

Notebook descriptivecells/outputs preserved; newtraining-onlyPCA/LDA diagnostic
cell capped1000rows, no modelselection influence. README nowdocuments baseline,
rankedtopkversusinfeasiblecombinatorialstudy, measuredstagedrun/diagnosis andcompact
rationale. Yearconstantjustifiesomission; overfit/imbalance/LDAconcentration are
observedassociation/plausiblecontributors, notproofofoneisolatedcauseorPCAfailure.
[Current guide](../model-development/COMPACT_SEARCH.md).

Finalfullsuite906passed22skipped3knownQDAwarnings248.23s;ruffwholetreepassed,
mypy66sourcefilespassed,9schema/semanticconfigspassed,oldfrozencontractpassed,
notebookcompile/preservedoutputs andactualPCA/LDAplot+JSONsmokepassed. Tests cover
all3families,5seedlocalruns/3candidatehandoff, balancingweights/labels, chronology,
resume/interruption/parallelism/GPUretry andsparsequotauniformity. Installedexisting
pinnedMatplotlib3.10.7 into/tmptrainingvenv(afterapprovedPyPIaccess) fornotebooksmoke;
requirementsunchanged. No realcompactBTSexperiment/GPUbenchmark/VMtransfer/MLflow
publication/commit/push. Newqualityandruntime remainunmeasured;prior45–90minplanning
rangeisnotverified. Existingweakrealcandidatesremainlocalpendingnewstudy.

## Completed compact study — 6 December 2026 — José Nuno Monsanto

José Nuno Monsanto executed artifacts/compact-full-2026-12-06. Verified end-to-end
complete2026-12-06T22:49:44.467759+00:00; started22:21:58.049655 (journal27m46.42s).
975CPUfits(960evaluatedfolds+15finalrefits),15validationevaluations,991complete
ledger tasks,onecompleted session,SQLitequick_checkok; no failedfolds/restarts.
Both old/new full15-model and selected-only3-model bundles passcontracts/hashes
withoutpredictordeserialization. Newbundleid db48515ba8d48e36d6824b0881114ad6c3756530a6161883a5fbd91e64a0a67f.

Five-seed means oldstaged→compact:
- RFmacroF1.339887→.370414;severerecall4.03%→49.22%(+45.19pp).
- XGB.336346→.379397;3.58%→40.66%(+37.09pp).
- LGB.337046→.374122;3.71%→39.07%(+35.36pp).
SelectedRFseed43:macroF1.371433/severerecall49.01%;XGB42:.379397/40.66%;
LGB42:.374122/39.07%. RFclass_balanced49998rows(16666/class);boostersclass_weighted
50000naturalrows(39511on/7025moderate/3464severe). Chosenencodings RFcycliccalendar/
numericclocks;XGBnumericcalendar/cyclicwholeclocks;LGBnumericcalendar/categorical
departure/cyclicwholearrival. Exactparameters/all15seeds/hashesstoredinreport.

Natural2023validation has10000rows(7793on/1452moderate/755severe). Archivecontents
all21/SHA256,sortediterator+samplersource,featurecontract,seed42/cap10000 andnumeric/
boosterPythonlibraryversions matchpreviousrun; supports confirmed. Thussamevalidation
sample followsdeterministically; independentper-flight IDsnotarchived. Source/runtime
identitiesdifferonlyasexpectedfornewimplementation; multipletraininginterventions
changed,so noisolatedcausalclaim. FiveSDreflectclassifiernotdatauncertainty;boosters
identicalacross5seedsnotzerogeneralizationuncertainty.

Improvementcomeswithsevereprecision~11.7–12.1%(~88%severealertsnot severe),accuracy
~50.8–52.7%instead~73–74%. Anydelayrecall~63–68%,precision~29–30%. SevereAP~.132
versus~.094–.099previous(prevalence.0755);probabilitycalibrationstilllimited. No
approvedoperatingpoint/qualityfloor, no demonstrationoverfittingeliminated; Q4not
usedinthisstudy/comparison. Currentcandidatequalityremainstobejudgedbeforetransfer.

READMEand10relevantguidesupdated;new7evidence/reportfilesunder
[completed comparison](../model-development/experiments/2026-12-06-compact/REPORT.md).
Arithmetic/mean-SD/selectedmatrixmetric/JSON/CSV/linkchecksandbundleverifierspassed.
No code/config/model edits,training/inference rerun,VMtransfer/MLflowpublication,
commit/push. Originalfrozenfilescheckpointunchanged. Pipeline906-testsoftwareevidence
isfromimplementationtask,not a newtestexecutionhere. CompactpeakRSSnotmeasured;
observedjournalelapsed10.8%shorterthanold31m07.70s,fitcount76.8%lower.

## Temporal-large results and resolved export defect — 7 December — José Nuno Monsanto

All three requested sizes completed: 45 saved final fits and evaluations.
The new exporter incorrectly used statistics.mean in both aggregate paths;
the exact contract rejected tiny RF differences. Expressly authorized repair
reuses canonical mean_scores and retains strict equality/identity checks.
Original reports, checkpoint and trained-source identity are preserved.
Both full and selected-only bundles/index now verify without retraining.
See [results/repair](../model-development/TEMPORAL_LARGE_SEARCH.md#completed-local-results-and-export-repair).

Open scientific issue: severe precision remains 11.6–12.7%; roughly 87–88%
of severe alerts are not severe. More data was not uniformly better (XGB
100k macro-F1 exceeds 200k). LightGBM 200k improves over earlier compact means,
but reused 2023 validation and multiple changed interventions prevent
independent-test/isolated-cause claims. No quality operating point approved.
Q4 remains outside local tuning and no deployment/release adoption occurred.
Original run lifecycle is interrupted; successful local postprocessing is
recorded separately, not hidden by rewriting journal/run state.

## Temporal-large automated release adoption pending — 7 December — José Nuno Monsanto

Readiness inspection of local source: frozen_delivery.py accepts the matching
temporal-large selected-only bundle, evaluates exactly RF43/XGB42/LGB42 on one
eligible Q4 population, chooses a family, copies its exact fitted bytes/config,
logs all three candidates and registers only the winner. Actual thin bundle
contract/index reverified without loading predictors.

The local Delivery workflow is not yet configured for this study: it consumes
configs/finalists (currently logistic/tree), copies notebook.json and invokes
frozen_delivery without --experiment. Adopting the temporal bundle also needs
its validation/selection evidence and model-baseline catalog in the isolated
container. CI finalist contract currently uses the legacy default paths/config.
Reviewed matching source/config/artifact adoption and workflow/CI wiring remain
pending express implementation and independent release-operation approvals.
No live published workflow/runner/MLflow readiness or Q4 run was verified here.
The workflow also builds/pushes an image and writes release candidates; it is
not merely a read-only Q4 test command.
