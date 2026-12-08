# Current project state

## Delivery schema branch/commit/push approved - 8 December 2026 - @jnmonsanto

User approved creating `fix/delivery-feature-schema` from current origin/develop
1077502828112030712166d27c31a51af06ccb88, preserving the nine modified files,
committing `fix(ci): include feature schema in delivery runtime` without a
coauthor trailer, and pushing to the matching origin task branch.
The requested PR text was provided. The user explicitly requested no later
memory cutoff and approved a one-operation exception: record through approval,
then report actual branch/commit/push/verification and final reply in chat only,
without deferred backfill. This entry is preparatory; no execution outcome is
claimed. No PR creation, merge, workflow dispatch or deployment is authorized.

## Delivery schema fix: PR description and publication requested - 8 December 2026 - @jnmonsanto

User requested a PR message, a Conventional Commit without coauthor trailer and
push with no deferred memory cutoff. Local schema copy/test/guide changes
remain uncommitted; 37 related tests including the actual Delivery image passed.
Live develop 1077502828112030712166d27c31a51af06ccb88 and local HEAD 261a0bf
have identical trees; prior PR #49 is merged. A new task branch from the live
develop commit is needed under team policy and requires specific authorization.
Proposed `fix/delivery-feature-schema` was absent locally and remotely on
inspection. The live develop commit and origin/develop ref are present locally.

The user requests no later logging debt. A one-operation exception is proposed:
include records through approval, then report actual commit/push verification
and final answer in chat only with no deferred backfill; do not make a permanent
rule change or assert unknown outcomes. No branch switch, PR creation, commit,
push, deploy or workflow dispatch has been performed yet.

## Delivery workspace schema fix locally validated - 8 December 2026 - @jnmonsanto

User authorized a local implementation. Delivery workflow now copies
`configs/flight_features.schema.json` alongside the feature configuration into
its isolated runtime. A new always-run policy regression executes the actual
workflow copy commands and prepares the current reviewed frozen bundle from
the isolated workspace. Before the fix it reproduced the missing-schema
failure. An opt-in test repeats that preparation in the actual pinned Delivery
Docker image, using workflow-equivalent isolation and mounts.

Local validation: 37 related tests passed with the Docker check enabled;
regular workflow-policy mode 23 passed/1 Docker skip; Ruff and whitespace
passed. actionlint unavailable locally and not run. No Q4 evaluation, release
model fitting, live Delivery, remote writes, commit or push. Actual remote
workflow remains unmodified and the PR/deployment bootstrap needs separate
authorization; `workflow_run` uses the definition on default branch `main`.

## Develop CI rerun passed; Delivery missing feature schema - 8 December 2026 - @jnmonsanto

The user re-ran develop push CI 48074644989; attempt 2 passed. It triggered new
Delivery 48093741693, which copied both baseline catalogs correctly, resolving
the prior missing-v2 failure, but stopped at frozen-bundle staging because
`/work/configs/flight_features.schema.json` was absent from the isolated
workspace. The workflow copies `flight_features.json` but not its schema;
`laia_flights/features/ablation.py` loads the schema from the runtime tree.
Staging 48093844010 skipped; no staged artifact exists for the identical
develop/main tree. Q4 evaluation/image publication did not run.

User requested investigation only; no code change or workflow rerun by the
assistant. Candidate fix: include the schema in the isolated Delivery
workspace and test the actual mixed frozen-bundle admission through the exact
isolated workflow, rather than relying only on a full-checkout contract.
This fix is not implemented or validated and additional missing inputs remain
possible. Safe publication/release sequencing needs separate authorization.

## PR #50 merged; production blocked by Delivery packaging - 8 December 2026 - @jnmonsanto

Read-only GitHub observations: PR #49 CI passed at 261a0bf; PR #49 merged into
develop 1077502828112030712166d27c31a51af06ccb88; develop push CI succeeded.
PR #50 merged to main c0a3c889e54e825866c9367a91bc254d060619cc. Both commits
have identical tree `4a1ce9616e1ed543dfc552f2f37bf9f939ec6e52`.

Delivery run 48076741021 failed verifying frozen candidates because its
isolated `/work` lacked `configs/training/policies/model-baselines-v2.json`.
Logs show it checked out correct develop source 107750 but used a workflow
definition that copied only v1. At event time main/default branch was old
50aea575, whose Delivery workflow copied only v1; develop and current main
workflow copy both catalogs. Staging 48077062308 skipped after Delivery failed;
no staged artifact exists for that tree. Production deployment 48077425899
failed safely at selection before rollout. No production service state was
independently inspected.

User requested investigation only: no workflow rerun, source edit, deployment or
remote mutation was performed. Possible recovery is to rerun develop push CI
now current main carries the corrected workflow, verify new Delivery and
Staging succeed for the same tree, then separately rerun the failed production
deployment after a matching staged artifact exists. This recovery is proposed,
not executed or guaranteed; failures must be diagnosed rather than bypassed.

## PR #49 CI-fix commit/push approved - 8 December 2026 - @jnmonsanto

User approved exact message `fix(ci): provide writable tmp for model runtime tests`
without a coauthor trailer, for the one-line test fix plus six related memory
files. Approved non-force push to origin/feat/model-training-configuration,
updating existing open PR #49. Local image tests: 17 passed; Ruff/whitespace
passed. This entry precedes execution: outcome is unknown. A successful
post-cutoff result and exact final reply are deferred for backfill next
interaction; no PR creation/edit or merge authorized.

## PR #49 CI failure and local fix - 8 December 2026 - @jnmonsanto

Live PR #49 targets develop from feat/model-training-configuration, head
59e0133; test job failed on the LightGBM serving-image fixture while the
finalist-contract job passed. User authorized the hardened writable /tmp tmpfs
in the existing test. All 17 local image tests passed, including LightGBM;
Ruff and whitespace checks passed. The change remains uncommitted at this
preparation checkpoint and remote PR CI is not yet rerun.

User requested commit/push to the same PR; exact commit scope/message must
receive approval before execution. No new PR, merge or deployment authorized.

## Pending records approved for commit and push - 8 December 2026 - @jnmonsanto

Jose Nuno Monsanto explicitly approved
`docs(memory): record release publication and PR handoff` for the five modified
memory records on feat/model-training-configuration, pushed to its existing
origin task branch, without a coauthor trailer. This includes the prior release
publication backfill and complete supplied PR description.

The user also explicitly approved a one-operation logging exception: all
available records through approval are included; the actual resulting commit
hash, push verification and final reply will be reported in chat only, with no
deferred backfill obligation from this operation. This does not change ordinary
logging for future work or authorize a PR/merge. Execution has not happened at
the time of this record; do not infer success from this preparatory entry.

## Mixed release published; PR description requested - 8 December 2026 - @jnmonsanto

Verified release commit `1d6a3f53866318ce3e42f50c0b9ea6017d9e0560` was pushed to
`origin/feat/model-training-configuration`; local and live remote hashes matched,
ahead/behind was 0/0 and checkout was clean at successful publication.
Post-cutoff outcome and exact reply are now backfilled in the
[daily log](interactions/2026-12-08.md#release-publication-backfill-and-pr-message-request---jnmonsanto---2026-12-08t0424408870000).
GitHub accepted the 73.69 MiB blob with a recommendation warning.

At 04:24:40 UTC Jose Nuno Monsanto requested a thorough PR message, not PR
creation or merge. Live GitHub compare reports develop base `658f893`, task
head `1d6a3f5`, three commits ahead, none behind, 135 changed files.
The description must cover accumulated generic training/DVC/GPU work,
completed mixed/categorical studies and four-model mixed-release adoption.
Remote CI/Delivery success is not established by this inspection. Mandatory
backfill/description records make the local checkout dirty again; no new
commit/push is authorized.

## Mixed-feature default release prepared - 8 December 2026 - @jnmonsanto

Userrequestedmixedstudyfrozenmodelsforcommit/push,thenuser-createdPRtodevelop.
ClarifiednoconcurrentVMtransfer/noagentPRcreation. Rejectedpreservinglegacy
modelsincurrentrelease:configs/finalistsnowcontainsexactlyLightGBM42,CatBoost44,
ExtraTrees45,BalancedRF46from7Decembermixedstudy. No categoricalweights.
Superseded10legacylogistic/treeblobsremovedfromcurrentcheckout,recoverablein
Gitparent3f5c29c;completedlocalstudiesuntouched.

Selected-onlybest_validationmanifest+matchingexperiment/selection/validation
auditsretainall20members'evidence.118523897predictorbytes/113.03MiBtotal,
largest77266349bytes,allbelow100MiB. ExactCIprepare_frozen_bundle--checkpassed,
36targetedtestspassed/1MLflowskipped,Ruffpassed,174doclinkschecked;allfourtrusted
modelsCPUpredictionsmokeononesyntheticnonQ4rowpassed. Nofitting/Q4evaluation.
Legacycompatibilitytestnowbuildsownlegacyfixture;initialmissingfixturefeature
configfailurefixed. No productioncode/workflow/GitHubvariablechanges.

RepositoryvariablelistreturnednoLAIA_FINALIST_MANIFESToverride;remote taskhead
observed3f5c29c,sameaslocalpreparationparent. Thisisremoteobservation,noclaimwe
pushedpreviousmerge. Commit/pushproposalexplicitlyapproved;executionoutcomependingcutoffverification;
PRlefttouser.
Deliveryrequirespostmerge successfuldeveloppushCI,notjustfeaturepush/PRCI.

## Approved develop integration, commit pending - 8 December 2026 - @jnmonsanto

Backfilledverifiede739585commit/noCo-authored-by/nopush/cleansuccessfromprevious
chat. Userrequestedpullfromdevelop. Fetchedorigin/develop658f893;branchdiverged
1local/8incomingcommits. Userexplicitlyapprovedmerge(notrewritinghistory),
documentationreconciliationandlocalcommit:
`chore(merge): integrate origin/develop CI runner updates`,notrailer,nopush.

Mergeconflictlimitedtodocs/cicd/2_CICD_SUMMARY.md: retaineddetailedflight/frozen
architectureandincorporatedincomingVM1selfhostedCI/without-sudo decision.
IncomingCIworkflow/testchangesretained,decisionrecordoriginalattributionunknown
preserved. README/currentarchitecture/operations andhistoricalplanentrynotes
aligned;originaldatedplanbodiesremainhistorical.48affectedworkflow/monitoring
testspassed. Nobackgroundtraining/VMcommandsrun. Mergecommitoutcomepending;
successfulresult/exactreplydeferredafterrecordcutofffornextbackfill.

## Approved accumulated commit, outcome pending - 8 December 2026 - @jnmonsanto

Userapprovedfull111file accumulatedscope andexactConventionalCommitmessage:
`feat(training): generalize model studies with DVC and categorical support`.
Branchfeat/model-training-configuration,precommitHEAD8458031. Includestraining/
DVC/GPU/configs/tests/notebook/dependencies,Deliverypolicycopy,allcurrenttopic
docs/reports/mandatorymemory andcommit-preparationrecords. NoCo-authored-by
trailer,nostagingignoredmodels/data/credentials,nopush. Modelsremainlocal.
Stagingappearedexternallyduringapproval;all111pathsmatchedapprovedscope,
noactorinferred,nofilesdiscarded. Finalrecordcutoff/outcomesindailylog;
successfulcommitverification/finalreplymustbebackfillednextinteraction.

## Completed-study documentation and preserved bundles - 8 December 2026 - @jnmonsanto

README andtemporalguide nowincludecompletedcategoricalresults,200kfive-seed
comparisonagainstpreviousmixedsearch,learningcurvepattern,OOM/restartprovenance
andpublicationlimits. [Dedicated report](../model-development/experiments/2026-12-08-categorical/REPORT.md)
retains fullprecisionJSON,28metriccomparisonrows,12aggregate/60seedCSVrecords,
winningfeature/parameters,embeddedexperiment andrunidentity.
Same21archivebyteidentities andvalidationhashes verified.172editedtopiclinks/
anchors andall60seedmetrics/sourceJSONhashes/deltas validated.

Previousmixed20-member andselected4bundles verifiedagainwithoutmodelloading;
newcategoricalfull/selectedalsoverified. Priorselected113.03MiBtotal/largest
73.69MiB; newselected293.68MiBtotal/largest260.70MiB. Allunderignoredartifacts;
trackedconfigs/finalists unchanged. Newlargest exceedsGitHub100MiBfilelimit;
Deliverylfs:false meansLFSrequiresintegration,notblindadoption.
No commit/push,staging,modelcopy,VM/MLflow orcode/configchange authorized here.

## Categorical isolated run completed - 8 December 2026 - @jnmonsanto

Supersedes in-progress status below. Detached run exited0; statecomplete at
03:42:27.043157UTC,2112classifierfits,12reusedtasks,60finalvalidations.
Full frozenbundle contract/hashverification passed using currentcategoricalpreset
withoutmodeldeserialization. 200k five-seed meanmacroF1:LightGBM0.383178910,
CatBoost0.372675770,ExtraTrees0.380618070,BalancedRF0.382532852.
Selectedseeds44/44/44/46. Severeprecision11.89–12.41%; qualityissue persists.
No independentfinaltest/VMtransfer/MLflowpublication. Detailed comparison and
full selectedbundle verification remain separate; this entry records completion.

## GPU-isolated categorical restart - 8 December 2026 - @jnmonsanto

The first categorical attempt stopped at01:59:11UTC: nativeCatBoost CUDAOOM
aborted a child andbroke theouterpool after1546completedfoldtasks.
That interruptedoutput is preserved,notmigrated. José Nuno Monsanto expressly
approved implementation/tests thenfreshoutput/rerun ratherthan checkpointreuse.

Opt-in isolatedGPUprobe/fit subprocesses nowrelease theirCUDAcontexts before
releasing thesingleGPUslot. Nativechilddeath triggers oneauditedCPUretry in the
survivingouterworker, preservingweights/options/fitbudget; nonacceleratorerrors
stillpropagate. Categoricalpreset usesCpuPinnedMemory andGPUfraction0.4.
CPUinference/exportreceive estimatorinhostRAM; subprocessstartup/transport adds
cost. Otherpresets omit theseflags andretainexistingexecution/search behavior.
No guarantee thatpeakOOM cannot recur; no provedleak ormodelqualityclaim.

Validation78regressiontests passed/1GPUtest initiallyskipped; explicitrealGPU
testthenpassed(two10k-rowcategoricalCatBoostdepth6/200iterationsfits,
LightGBMOpenCL andCPUprediction). Ruffpassed,mypy50sourcefilespassed,
10top-levelpresetsvalidated;3186attemptbudget unchanged.

Fresh detachedlocalrun started02:22UTC:
`artifacts/temporal-categorical-isolated-2026-12-08`; console sibling `.console.log`.
At02:23:02UTC parentPID2140728 alive,checkpointstatusrunning,initialsampling/
no tasks yet. Original21developmentZIPoverride,notDVC,noQ4/noMLflow/VMrelease.
Do not edit source/config duringrun; oldresumeidentityprotections retained.
See [GPU recovery and progress](../model-development/TEMPORAL_LARGE_SEARCH.md#gpu-memory-recovery-and-fresh-restart).

## Fixed categorical grid prepared, not run - 8 December 2026 - @jnmonsanto

José Nuno Monsanto authorized backward-compatible implementation and explicitly
selected128hyperparameter settings/model. Added the separate
[temporal-categorical preset](../../configs/training/temporal-categorical.json)
and optional `compact_search.fixed_encoding`. Without that key the existing
compact48recipe search and temporal encoding-diverse promotion remain unchanged;
both original presets are byte-identical to this request's before checkpoint.

New preset: categorical calendar/departure/arrival hour-minute, numeric distance/
duration; LightGBM/ExtraTrees class-weighted, CatBoost class-balanced,
BalancedRF natural external/intrinsic balancing. All128settings and catalog
baseline compete on the same four2022windows; no feature screening or policy
shortlisting. Baselines retained if tuning regresses; failed baseline does not
block valid grid trials. Same50k/100k/200k,five-seed learning curve and natural
10k2023sample.128-grid choices are engineering ranges, not proven optima.

Upperbounds2124basefits(0screen+16baseline+2048grid+60final),3186GPU-first
attempts,576candidate/seedruns,60finalvalidationevaluations. ExistingGPU/
fallback/cache/checkpoint/frozen-handoff guards reused; verifier checks fixed
baselines and complete grids. Changed source/config identity requires a new
output; never resume completed studies against changed code or overwrite them.
See [protocol and data-comparability warning](../model-development/TEMPORAL_LARGE_SEARCH.md#fixed-categorical-hyperparameter-follow-up--8-december-2026).

Validation:84passed/1skipped targeted regression tests, Ruff passed, mypy69files,
12configs validated, old/new dry budgets correct, four existing frozen bundles
verified without deserialization,153topic links/anchors passed. All fits were
synthetic tests; **no new BTS study launched**, data restored, VM/MLflow release,
commit or push. Prior original/DVC equivalence issue remains unresolved.

## CI-grounded architecture reconciled - 8 December 2026 - @jnmonsanto

At José Nuno Monsanto's request, traced all four current workflow definitions
and their release/rollout/monitoring/tracking/frozen-evaluation helpers.
[Implemented architecture](../cicd/2_CICD_SUMMARY.md) now supersedes the obsolete
Iris overview; README and eight related guides/navigation sections are aligned.
Original dated plans/commissioning records remain explicitly historical.

Local search/train/validation exports reviewed frozen bundles. Hosted CI gates
same-repository develop-push Delivery; VM1 verifies/infer-scores DVC Q4,
registers the exact winner and publishes a digest. VM1 persistent Staging
approves the exact version and tree artifact; separately reviewed main pushes
automatically promote matching-tree bytes to VM2. VM3 is independent monitoring,
not an automated retraining/promotion controller. No VM fitting occurs.

Important boundaries: PR-only contract job, repeated Delivery verification,
480-minute Delivery/4CPU/4g inference caps; warning-only model regression,
best-effort production alias, and local-only forwarding verification. A failure
after healthy rollout need not restore the previous API. The deployment record's
rollout result is not the final job conclusion. Production defaults to
all-interface8000 without explicit API CPU/RAM/PID limits in that call; this
is documented, not changed. Default-branch publication and live VM state were
not checked; inherited Delivery catalog-copy modification remains unpublished
local evidence, not a confirmed remote fact.

Validation:242local links/anchors, workflow/helper assertions and whitespace
passed;126-path checkpoint shows only10authorized docs changed/116unchanged
source/config/workflow/original-summary paths. No software/Docker/VM tests,
remote mutation, training, configuration fix, commit or push.

## Monitoring v4 documentation synchronized - 8 December 2026 - @jnmonsanto

At Jose Nuno Monsanto's request, read and preserved
[BrunoSuDu's supplied monitoring summary](../monitoring/6_MONITORING_WORK_SUMMARY_PT.md).
README and monitoringarchitecture/operator/validation/VMrouting plus VMinventory
now document v4,VM2spool→VM3TLS/ACK/dedup,labelcallbackmodes andforwarding,
global/airline/origin metrics,previous-window drift,3day/1hour model windows,
6hourservice(1hoursandbox),30day/24hourretention,13rules(ninenonhost/fourhost),
calibration/hostmetrics/notification/image/recovery limits anddatedhistory.
Historicalv3/11rule/17panel evidence remains labelledhistorical; backupcounts
74requests/10050predictions do not establish rowsmigrated into freshv4.

Latest reported November30addresses:VM1.155/VM2.162/VM3.152 on10.17.0/24.
No new connectivity check. Checked-in monitoring Nginx/discovery/Grafana
templates stilluse original .230/.166; flagged as a redeploymentrisk,notfixed
under documentation-only authorization. Node targets empty; hostcoverage
notcommissioned. Productionmonitoringimages remainmanual/pinned independently.
See [deployment warning](../monitoring/3_VM_DEPLOYMENT.md#address-change-and-repository-template-warning).

Validation passed169local links/anchors,documentedconfiguration/rule/example
checks and46before/afterhashes:onlysixauthorizeddocs changed;40scopefiles,
including suppliedsummary,historicalrecords,source/config/workflows unchanged.
No applicationtests/services/VM/network/deployment/retraining/commit/push.
This supersedes outdatedmonitoringnavigation,not the completedmodelstudy.

## Completed-study documentation and evidence - 8 December 2026 - @jnmonsanto

The December7 request is documented in README, DVC setup, temporal/generic/
configurable/compact model guides, training usage and Delivery admission.
The [dedicated report](../model-development/experiments/2026-12-07-four-models/REPORT.md)
and six generated evidence files preserve all60seed evaluations/12groups,
exact experiment/active recipes/runtime identity, selected metrics/matrices,
input/source hashes and actual mixed-device accounting.
Source/config/raw results unchanged; no new model run, DVCrestore or release.

Important comparison-basis correction: LightGBM leads the200k five-seed mean
(.386315); ExtraTrees45 leads selected-single-seed macroF1(.386895).
Other selected scores:LGB42 .386320,Cat44 .381771,Balanced46 .380122.
Severe precision remains12.22-12.67%. New LGB result essentially replicates
prior .386313; reused2023/seedselection are not an independent final test.
Actual full-study backends:990CPU,675CatBoostCUDA,687LightGBMOpenCL fits;
no recordedCPUfallback. Selectedbundle120217425bytes; not adopted/transferred.

DVC is an optional input/lineage route despite CLI/notebook default.
Explicit files bypass DVC; current completed study used original archives.
No automaticpull/trainingDAG/modelupload. Original/remote2612byte directory
difference unresolved; original ZIPs match their own manifest, not proof of
remote equivalence. Future restoration/version choice remains deferred.
Validation:60rows/12groups/fiveseeds/20export/40diagnostics/fourselected,
all metrics/SDs/recipes/provenance,50sourcehashes,prior boundary hashes and
231localdocumentationlinks/anchors passed; rounded report/README tables checked.
See [checkpoint](snapshots/2026-12-08-four-model-documentation.tsv) and
[attributed continuation](interactions/2026-12-08.md).

## Four-model study complete and bundles verified - 7 December 2026 - @jnmonsanto

User-launched original-data study completed23:43:07.740126UTC; observed23:44:20.
Parent2075662exited;session/run_statecomplete.2292searchfoldfits+60finalrefits
=2352actualclassifierfits;60finalvalidationevaluations. Journalelapsed4940.68s
(1h22m20.68s). No interrupted/unfinished task at final checkpoint snapshot.
Full20export-size-member bundle and selected4familybundle contract/hash checks
passed without predictor deserialization.40smaller-size diagnostic members
remain in learningcurve evidence. Output
[temporal-four-models](../../artifacts/temporal-four-models-2026-12-07);
selectedbundle vm-candidates/a096a1c453564ba25de6fbced842a6cdb60d8849f45f983fd0ada648f5997da1.

200kfive-seedmeanmacroF1:LightGBM.386314713,ExtraTrees.384795864,
CatBoost.379646435,BalancedRF.377257850. SelectedvalidationseedsLGB42/
Cat44/Extra45/Balanced46. Meansevereprecision12.22-12.67%,recall41.32-48.64%;
falsealertproblem remains. Reused2023validation,notindependentfinaltest.
No new run/retraining/VMtransfer/MLflowpublication/commit/push performed here.
Previous pending-status entries below are historical.

## Selected feature recipes verified - 7 December 2026 - @jnmonsanto

Actual running-study selection.json active profiles retain all predictor
quantities, noyear/PCA/LDA. LightGBM calendar_numeric/departure_numeric/
arrival_cyclic,class_weighted;CatBoost calendar_categorical/departure_numeric/
arrival_numeric,class_balanced;ExtraTrees calendar_cyclic/departure_numeric/
arrival_cyclic,class_weighted;BalancedRF calendar_numeric/departure_time_of_day/
arrival_cyclic,naturalexternal/per-treebalanced. Robust numeric scaling all;
CatBoost nativecategories, others sparseDictVectorizeronehot. Cyclicarrival
meansseparatehour/minute sinecos pairs; BalancedRFdeparture is1440minperiod.
Recipes frozen on2022selection before2023validation, not retuned per finalcap.

## Partial validation results inspected - after23:18UTC - @jnmonsanto

Read-only live checkpoint snapshot contained41completed final validations.
On the shared natural10000-flight2023sample(755severe),200kfive-seedmeans:
LightGBM macroF1.386314/accuracy.5374/severeprecision.126695/recall.413245;
CatBoost.379646/.51952/.123355/.472053. ExtraTrees200kseed42only:
.381094/.5358/.121951/.450331;not comparable five-seed aggregate yet.
ExtraTrees100kfive-seedmeanmacroF1.386074. BalancedRFpending at observation.
No completed-family severe-precision breakthrough;~87%predictedseverealerts
false on this reusedvalidation. No independent-test/winner/bundle claim.
Metrics read from JSON checkpoint results, never loaded serialized predictors.

## Final stage40/60 - 2026-12-07T23:17:12+00:00 - @jnmonsanto

Live PID2075662 active56m27s. Checkpoint2292completefolds,
40completefinalrefits/40completevalidationtasks,1refitrunning.
Latestcompletedrefit diagnostic100000/extra_trees-seed-46.joblib,CPU1attempt.
Verified family-outer/size-inner exporter ordering:LightGBM/CatBoost15eachdone,
ExtraTrees50k/100kdone,200kactive;BalancedRF15remainafterExtraTrees.
Final reports/manifest not yet written.20fitsremainincludingactive.
No wall-time ETA or completed bundle/quality claim. No source/data intervention.

## Final fits advancing - 2026-12-07T23:03:18+00:00 - @jnmonsanto

Live PID2075662 active42m34s. Read-only checkpoint:2292complete searchfolds,
34completelearning_curve_refit and34completelearning_curve_validation,
1refitrunning. Selection evidencecomplete; sessionrunning. Final phase34/60
fit-validationpairscomplete(~57%),26remainincludingactivefit. execution.json
exists; finalcurve/validation/manifest absent. Ten local releaseblobfiles,
not proof complete20exportmembers because duplicates may share bytes.
No completion ETA or final performance claim. No intervention/source/data edit.

## Search completed; final-stage transition - 2026-12-07T22:49:30+00:00 - @jnmonsanto

PID2075662 active28m46s. Live checkpoint2292completefoldtasks plus completed
selection_evidence, no runningfoldtasks at observation. Selection file exists:
screening1920attempts, tuning372attempts(384upperbound;12reusedfits).
Metadata covers all screen/tune policies. Parent remainsactive; only resource
tracker child, so worker search pools finished. Final learningcurve/validation/
manifest not yet present; transitioning to final fits/validation, not complete.
No completion ETA inferred from fit counts. No intervention/code/data changes.

## Screening active - 2026-12-07T22:43:30+00:00 - @jnmonsanto

Live PID2075662 elapsed22m45s. Read-only checkpoint reports1627complete fold
tasks plus8running; metadata populations cover natural/weighted/balanced
screening only, so still screening(1920logicalfoldtasks;about85%complete).
Eight active worker children observed plus multiprocessing helper. No selection,
execution, learning-curve or final manifest yet. Invocation run_state still
shows initialzero counts and is not live fit progress. Next384tuningfits/
60finalfits and validation, with variable per-stage cost; no reliable completion
ETA inferred from screening count. No intervention/source/config/data edits.

## User-launched four-model study active - 2026-12-07T22:22:29+00:00 - @jnmonsanto

Live process2075662 runs the prepared temporal-four-models command with original
21development archives, elapsed1m44s and104%CPU at observation. Output directory
exists; journal invocation state running since22:20:47.063664UTC. Read-only
checkpoint query found0tasks/0recordedpopulations: initial preparation, not
completed model fits. No adjacent .log observed; process stdout capture not
verified. Do not edit source/config/data while active. This status supersedes
earlier no-study-started records. No intervention or background watcher started.

## Four-model launch prepared on original data - 7 December 2026 - @jnmonsanto

Requester explicitly deferred DVC for this run to preserve comparisons with
original data. No restore or backup performed. Use explicit --data original
21ZIP globs, not --dvc-pull; SHA256s/sizes match the original local manifest.
Original DVC-directory mismatch remains; no false DVC provenance claimed.

Actual tiny synthetic GPU checks now passed CatBoost CUDA and LightGBM OpenCL.
Installed LightGBM lacks CUDA learner; active temporal preset changed only its
GPU backend preference to"gpu" (OpenCL). A tiny native-categorical weighted
CatBoost GPU fit and explicit CPU prediction/pickle roundtrip also passed.
This verifies capability/portability, not full-flight throughput/memory.
Resource admission8workers/1thread. Forests remain CPU-only.
15temporaltests and exact explicit-data CLI dry-run passed; no new dependencies.
Logical2364fits/60validationevaluations,3738retry-inclusive attemptcap.
Original data/source artifacts unchanged; no real study started.

User-run command will use existing /tmp/laia-ablation-venv/bin/python and new
artifacts/temporal-four-models-2026-12-07, both run directory and adjacent .log
confirmed unused. New [two-path checkpoint](snapshots/2026-12-07-four-model-launch.tsv)
supersedes prior hashes only for preset/guide. No commit/push.

## DVC defaults and GPU-first studies - 7 December 2026 - @jnmonsanto

Requester chose DVC default with explicit non-DVC override and preservation
of existing forest algorithms. CLI/no-input and notebook default paths now
verify reviewed development DVC bytes and export lineage. CLI --data and
notebook LAIA_NOTEBOOK_INPUTS explicitly opt out. No implicit pull, local Q4
or silent mismatch fallback; legacy noncheckpointed CLI needs explicit --data.

Active compact/temporal-large/generic-six-model presets acceleratorauto;
XGBoost/LightGBM/CatBoost capability-fit GPU first. CatBoost shares existing
single-GPU-slot, weighted retry and fit-budget accounting; CPU inference is
explicit. ExtraTrees/Balanced RF stay CPU with unsupported-backend reason.
Actual backend/probe/fallback reasons recorded; unrelated errors propagate.
Logical fits975/2364/1758 remain unchanged; retry-inclusive caps1625/3738/2733.
Saved artifacts/configurations and notebook outputs are preserved. No actual
GPU throughput/success claim or new flight study. Source changes invalidate
old resume identities intentionally.

Verification135passed plus54passed/2opt-in-skipped in overlapping focused
suites, Ruff/mypy50 clean,131guide links, actual three CLI dry-runs and
notebook output/ID/count equality against HEAD passed.
[Task checkpoint](snapshots/2026-12-07-dvc-default-gpu-first.tsv).
Original development snapshot mismatch still blocks default real study;
restore requires separate authorization. No training/data restore,
dependency change, commit or push.

## DVC remote download verified - 7 December 2026 - @jnmonsanto

After requester verified/accepted VM1 host trust, isolated development-only
`dvc pull data/raw/bts.dvc --jobs 2` succeeded from an empty temporary cache.
Complete21archive-plus-manifest snapshot passed the strict input helper:
587765209bytes, directory9e4ee93b31efb25dd0b67396f5d10f94.dir; total test146.70s.
Approved project key mode0600, existing SSH agent and temporary agent-only
configuration used; server-key verification retained. No private-key contents
read/copied/hashed or passphrase requested. Temporary download/cache removed;
original pointer/all22working files hash-identical before/after. Original local
pointer mismatch remains; no working-data restore, Q4, training, upload or
permanent DVC configuration change. Earlier no-remote-operation statements
below describe their earlier boundaries, not this successful download test.

## Local DVC input/lineage implemented — 7 December 2026 — @jnmonsanto

Requester chose input_lineage, not a dvc.yaml output/reproduction pipeline.
Local CLI now accepts mutually exclusive --dvc-data/--data plus explicit
--dvc-pull. DVC mode requires checkpointed joint/staged/compact export, pinned
client3.67.1 and exact development-only21archive snapshot. It validates
pointer/manifest/files/directory identity, binds portable data_provenance into
resume and export manifests, and preserves lineage through thin/prepared
bundles. Dry-run performs no input/DVC/network work. No implicit fetching,
Q4 admission, upload, auto-Git or MLflow operation.
See [DVC local mode](../dvc/0_SETUP_AND_USAGE.md#local-searchtrainingvalidation-input-mode).

Final verification73passed/1opt-in skipped, Ruff/mypy69,140local links and
seven actual historical bundles passed. A real pinned-client temporary
no-SCM DVC add/status fixture confirms directory hashing; prepared validation
works with optional DVC/YAML imports blocked. DVC client installed only in
existing temporary validation environment after missing-module failure.
No serving dependency/workflow/config/model/data edits in this task.
[Eleven-path checkpoint](snapshots/2026-12-07-dvc-local-inputs.tsv).

**Before a real DVC-input study:** current local development directory failed
pointer admission. Archive SHA256s match its local manifest, but total bytes
587762597 differ from reviewed pointer587765209 and directory MD5 differs.
No claim which individual file needs replacement without original object
evidence. Dataset/pointer unchanged; do not silently re-add local bytes or
weaken the guard. Review/explicitly restore the approved version first.
No real experiment, remote pull/push, VM operation, MLflow, commit or push.

## Four-model temporal preset configured — 7 December 2026 — @jnmonsanto

Requester explicitly chose LightGBM + CatBoost + ExtraTrees + Balanced RF.
[temporal-large.json](../../configs/training/temporal-large.json) now selects
catalogv2, those four families and BalancedRF natural-only external input.
Existing four windows,10k/5k search caps,top3/eight-setting grids,
50k/100k/200k final caps,seeds42–46 and predesignated200k export remain.
CLI/schema verify1920screen+384tune+60final=2364CPUfits,636candidate/seedruns,
60validationevaluations,20exportmembers/fourVMcandidates.
All four families will be searched/refitted; no saved incumbent substitution.

32 focused temporal/generic tests and Ruff passed;127local documentation
links/whitespace checked. Original saved temporal manifest experiment equals
the original GitHEAD config and its full bundle still verifies read-only.
New [checkpoint](snapshots/2026-12-07-temporal-four-models.tsv) covers six
configuration/test/docs paths; inherited work preserved. README/current guide
separate new plan from historical three-family results and pinned config.

Estimate90–150minutes/reserve up to3hours on the prior eight-worker setup:
unmeasured allowance, not a benchmark/deadline/proportional fit scaling.
No new flight experiment or inference, dependency/workflow/engine edit,
DVC/VM/MLflow operation, commit, push or PR mutation. Training not started.
This supersedes the earlier paused-scope note, not the historical study evidence.

## Merged DVC documentation synchronized — 7 December 2026 — @jnmonsanto

Documentation-only request completed against the actual merged PR42 source:
[README overview](../../README.md#dvc-data-versioning-and-pipeline-lineage),
[DVC setup/evidence](../dvc/0_SETUP_AND_USAGE.md),
[Delivery lineage](../cicd/7_CONFIGURABLE_DELIVERY.md#dvc-backed-q4-admission-and-lineage),
rounds versioning, monitoring and current usage guides now agree.
Git holds separate development/Q4 pointers; current Delivery restores Q4 with
pinned DVC3.67.1 after frozen admission and logs directory identity to MLflow.
Exports use a monitoring backup with explicit cutoff; cron/manual versioning
are not automatic retraining. Twelve-hour admission is not label completeness.
Pending runner/VM3 setup statements are inherited feature-handoff evidence,
not fresh live verification.

207 local Markdown links and topic-doc whitespace passed. Eight-file
[documentation checkpoint](snapshots/2026-12-07-dvc-documentation.tsv);
all31 prior generic-task paths checked, only README changed as expected.
No new code/config/workflow change, experiment, VM/DVC operation, MLflow
publication, commit or push. Existing dirty generic implementation preserved.
Six-model study discussion is paused; the proposed3738-fit plan was calculated
only, not configured or run.

## Generic protocols and additional models — 7 December 2026 — @jnmonsanto

Authorized local implementation complete, uncommitted on
`feat/model-training-configuration`, HEAD `8458031`.
[Generic protocol guide](../model-development/GENERIC_PROTOCOLS.md) and
[six-model opt-in](../../configs/training/generic-six-models.json) document
configured families/policies/windows/seeds/grids/curve caps. Added native
CatBoost, ExtraTrees and internally balanced RF, bringing registry to17.
Baseline catalogv1 bytes and all historical study presets/artifacts unchanged;
v2 is explicit and bound into selection and checkpoint identity.

Verification:546passed/23skipped, Ruff, mypy67 and compileall passed;
nine root experiment plans and all seven legacy/full/thin frozen bundles verify.
Synthetic native/BF multi-size export includes nonlargest predesignated export,
full/thin contract verification and reviewed Delivery preparation. Opt-in
container/extended tests remain skipped; no live VM commissioning implied.
Six-model CPU plan1758fits/894runs/30validation evaluations, not a measured run.
No new flight experiment, model adoption, transfer, MLflow publication, commit,
push, PR modification or merge. Existing PR43 still contains only pushed work;
this new implementation is not there until separately authorized commit/push.
Scientific limitations and independent review requirements remain unchanged.

## PR43 created — 7 December 2026 — José Nuno Monsanto (@jnmonsanto)

[PR43](https://github.com/LAIA-Project/LAIA/pull/43) is open/non-draft:
`feat(training): add temporal studies and frozen-bundle delivery`.
Base develop53e966b, headfeaturebranch8458031. Thorough verified body covers
full208-file branch, model-study protocols/results/limitations, execution/
identity safeguards, canonical-mean repair, generic frozen-bundle Delivery,
local validation and reviewer/rollout boundary. Hostedtest/finalist-contract
checks currently IN_PROGRESS, no approving review verified; not merged.

CLI installation/authentication was expressly approved after unavailable
GitHub write tools. Authentication verifiedjnmonsanto/repository push access.
Earlier unsupported auth flag corrected; no secret value handled or logged.
No additional commit/push/source edit/model adoption/VM publication.
Mandatory commit-outcome backfill and PR records remain uncommitted locally.
Final snapshot:finalist-contractSUCCESS/testIN_PROGRESS; no reviewdecision,
PR stillOPEN/notmerged. Source/doc hashes andHEAD unchanged;7memory records
dirty/empty index/no untracked files. Concurrent side-chat history preserved.

Verified commit/push backfill at2026-12-07T16:02:36.468+00:00, @jnmonsanto:
8458031dfd189669e749bbb1bb8dc88ff35d1853 committed/pushed exact19approved
paths, no trailer; remote matches, checkout was clean immediately afterward.
Now authorized PR creation from featurebranch todevelop, not actual merge,
extra commit/push or model adoption. Current base53e966b/head8458031;
full208-file branch scope includes model studies plus generic Delivery.
Mandatory backfill/PR records dirty checkout locally; do not auto-commit.

Commit/push preparation at2026-12-07T15:56:10.401+00:00, @jnmonsanto:
all19pending generic-Delivery/label/tests/docs/memory files proposed together,
message `feat(delivery): accept reviewed frozen training bundles` plus default
Copilot trailer. Local and liveorigin featurebranch bothc31cce1; no staging,
commit or push yet. Exact proposal awaiting approval; no new model adoption.
Approval subsequently received:commit AND push same19paths, exact message
without coauthor trailer. Preparation/cutoff verification pending; outcomes
not yet known. No extra commit or release operation authorized.

## Generic reviewed-bundle Delivery — 7 December 2026 — José Nuno Monsanto

Express local implementation request and reviewed-Git input choice now have
working source/tests/docs. CI and Delivery share LAIA_FINALIST_MANIFEST,
default configs/finalists/manifest.json, and derive the exact reviewed
experiment from that manifest. Preparation uses existing strict contracts,
current schema/features/catalog, protected source paths, checksum-verified
copies and a fresh isolated destination. Selected-seed exports preserve
all-seed audit but stage only selected weights; legacy preserves all seeds.
Runtime mounts the whole bundle read-only with explicit experiment/audit/blob
paths, before unchanged exact-winner tracking and release gates.

36 focused tests, Ruff and mypy67 passed; actual legacy and six full/thin
staged/compact/temporal exports verified read-only. Broader existing training
regression:273passed/1skipped in215.52s; the extended full-temporal preparation
integration then passed separately in17.93s. First targeted run exposed and repaired obsolete
legacy validation-hash metadata handling; no strict verifier weakened.
No model adoption, GitHub variable change, commit/push, Docker build, DVC pull,
VM/Q4 BTS execution or MLflow publication. Existing old release files remain
unchanged. Live branch c31cce1 feature branch; all task edits unstaged.
The earlier automated-wiring blocker below is superseded for local source
capability, not for reviewed artifact adoption or live commissioning.

## Local results finalized without retraining — 7 December 2026 — José Nuno Monsanto

Explicit repair approval at 02:25:15.602Z supersedes the pending-authorization
entry below. Both new aggregation paths now use canonical mean_scores.
All 45 saved fits/evaluations matched immutable journal evidence; only
16 aggregate metric entries and dependent report hashes were canonicalized.
Postprocessing finished at 02:35:23.529825Z; full bundle (15 members),
selected-only bundle (three candidates) and index independently verified.
Original reports/state/checkpoint/trained identity retained under the run's
postprocessing/canonical-mean-2026-12-07 folder. Original interrupted lifecycle
state intentionally remains unchanged; do not resume against changed source.

Five-seed 200k macro-F1 RF .373500 / XGB .377284 / LGB .386313;
severe precision 11.66% / 11.96% / 12.67%; recall 52.37% / 44.11% / 41.32%.
XGB 100k macro-F1 .380147 exceeds 200k; export remains prespecified 200k.
Selected seeds RF43/XGB42/LGB42. Reused 2023 validation is not independent test
evidence; Q4 untouched. All 66 historical files unchanged. Targeted 49 tests,
Ruff and mypy66 passed; corrected regression demonstrably fails old helper.
See [study results](../model-development/TEMPORAL_LARGE_SEARCH.md#completed-local-results-and-export-repair)
and [worklog](interactions/2026-12-07.md). No retraining/transfer/publication/
commit/push; extensive prior dirty work preserved, no staging or flag changes.

The [completed-study protocol report](../model-development/experiments/2026-12-07-temporal-large/REPORT.md)
now records actual eight-source features and supports. Winning encodings:
RF categorical calendar/whole-day cyclic departure/separate cyclic arrival;
XGB cyclic calendar/whole-day cyclic clocks; LGB numeric calendar/separate
numeric departure/separate cyclic arrival. RF/XGB selected tuned settings;
LGB retained its screened baseline. Raw/eligible totals reconcile:
2022 6,729,125/6,532,003; Jan–Sep2023 5,114,760/5,018,044.
These were reported from saved evidence, not new training or test execution.

Process documentation clarification now incorporated with explicit requester
approval: README, study guide and report describe fresh per-window/per-size
fits, independently sampled nonnested search periods, arithmetic fold-score
ranking, nested final rows/fixed seeds, and no larger-size grid repetition.
Existing history/results retained; documentation-only change.

Pipeline-readiness clarification: actual temporal selected-only bundle verifies
and frozen VM inference/MLflow selection code supports it. The local Delivery/
CI defaults still target the old logistic/tree reviewed release, notebook.json
and default experiment arguments. New bundle/experiment/catalog/evidence
adoption and isolated-workflow wiring are not yet implemented. Live VM/MLflow/
published workflow state and actual Q4 evaluation are unverified; no operation
was authorized or executed by the readiness question.

## Approved model-study commit — 7 December 2026 — José Nuno Monsanto

Merge preparation update: approved prerequisite memory commit completed as
04c8160a788130bca6fbfb814722173f17f336ee (no trailer/no push).
Fetchedorigin/develop53e966b and merged into current task branch with
--no-ff --no-commit; no conflicts,19incoming DVC/monitoring/workflow paths.
41targeted tests/Ruff/mypy66passed; actual temporal thin bundle still verifies.
Final merge commit pending explicit proposal approval. No retraining, DVC pull,
VM or registry operation; old frozen release defaults still not adopted anew.

Merge completion verified:c31cce1at15:25:46Z,24paths,two parents,clean immediately
afterward,no assistant push. At15:33readiness check,core exact selected-seed VM
path supportsRF43/XGB42/LGB42but automated Delivery stilloldlogistic/tree and
notebook experiment. DVC merge did not adopt temporal artifacts/config/catalog/
audit evidence. Actual thin bundle reverifies; no VM run or MLflow write.
Successful merge cutoff/backfill completed in daily log; current logs dirty.

Update verified at15:16:36Z: approved commit actually completed as
a9f498dc39507d472dd84636cc512d62e8ee0cef at15:04:48Z,182paths,no coauthor,
no assistant push. User subsequently committed13previous exclusions as
ae02d2d866a3f836e88642651f87bc3a83594b12. Current task branch atae02d2d,
clean before new mandatory logging. Its fetchedorigin/develop diverges3/6;
pull stopped requesting reconciliation policy. Recommend explicit merge,
not rewrite history. No assistant merge/rebase/fetch/push performed.
Successful cutoff actions/reply backfilled in daily log; original pending
entry below retained as preparation history.

Requester approved the exact182-file model-study scope on the existing task
branch, explicitly removing the Co-authored-by trailer. Local commit only,
no push. Message: feat(training): add resumable staged and temporal model studies.
Included implementation/config/tests/notebook/CI schema admission, documentation,
aggregate evidence and attributed memory. Excluded empty .editorconfig and12
unrelated Copilot handoff/sync snapshots remain; checkout will not be clean.
Precommit verification at15:03:40Z confirms HEAD1f698fa, no pre-existing staging,
approved paths intact and non-transcript diff-check passed. Commit outcome
pending; successful post-cutoff results/final reply must be backfilled next turn.

## Training/validation finished; export failed — 7 December 2026 — José Nuno Monsanto

Read-only inspection at02:23:38Z: all2016searchfolds,45curve refits,
45curve validations and1selection task complete. Process absent; session
interrupted at02:17:09Z. learning_curve.json,validation.json,manifest.json
exist, but selected-only VM index absent. Full contract raises
"Invalid all-seed validation mean": new curve exporter used statistics.mean
instead of canonical mean_scores, producing RF-only float differences of
5.55e-17–1.11e-16. Models/results remain saved; export not verified complete.
This is a bug in the new implementation, not a model-training failure.
No repair/source/run mutation authorized or performed yet; seeking express
permission for code fix and transparent local finalization without retraining.
Do not blindly resume after changing source or rewrite checkpoint identity.

## Three-size final training/validation active — 7 December 2026 — José Nuno Monsanto

Latest read-only inspection confirms10learning_curve_refit tasks complete,
10learning_curve_validation complete and1refit running; all2016searchfolds
complete. Resume processPID1785380 active, elapsed23m09. Config explicitly
has50k/100k/200k, five seeds42–46,200kexport, shared10k2023sample. Finalreports
not yet published. This is the requested full three-size study, not a separate
10k-only experiment; no additional command is needed while it runs.

## Preliminary 2022 selection scores — 7 December 2026 — José Nuno Monsanto

Read-only inspection at02:05:26Z: all2016folds and selection evidence complete;
final curve/validation/manifest files absent, resumed process still active.
Selected four-window mean scores (not2023validation):
RFmacroF1.371898/severeprecision.125130/recall.417646;
XGB.378605/.126924/.261683;LGB.376070/.130905/.153462.
Policies RFbalanced,boostersweighted. Cannot compare these selection scores
directly with historical2023validation or claim larger-sample gains.
See [run selection](../../artifacts/temporal-large-2026-12-07/selection.json)
and [worklog](interactions/2026-12-07.md). Final results remain pending.

## Screening/tuning complete; final phase pending — 7 December 2026 — José Nuno Monsanto

Read-only status at02:01:10Z:2016completedfold records, all evaluated;
selection_evidence complete. Resumed processPID1785380 active, elapsed15m12.
No learning_curve_refit/validation records yet. This establishes finished
2022screen/tuning and frozen selection, not finished final models or 2023
quality results. Likely preparing shared2023validation population per source
execution order. No assistant-launched run or process/artifact/source mutation.

## Resume invocation active — 7 December 2026 — José Nuno Monsanto

Read-only inspection at01:47:33Z confirms a new --resume processPID1785380,
session started01:45:59Z, active at~102%CPU and1m35elapsed.1257completedfold
records remain,8unfinished records; no additional completed folds yet.
Likely rebuilding archive samples before task reuse. This verifies an active
resume invocation, not final results or completion of all identity/task checks.
No assistant-launched run or process/run mutation.

## User-run study stopped; continuation available — 7 December 2026 — José Nuno Monsanto

The requester reported closing the terminal. Read-only inspection at01:44:22Z:
known parentPID1684891 and its children absent; checkpoint contains1257complete
fold records and8unfinished records. Session still says running because abrupt
termination did not update lifecycle state. Exclusive nonblocking lock check
confirms no writer holds the run lock. Supplied the same command with explicit
--resume; continuation is not yet executed/verified. Sampling will repeat;
verified completed tasks can be reused. No source/model/data change, process
signal or assistant-launched run. See [worklog](interactions/2026-12-07.md).

## User-run temporal-large study in progress — 7 December 2026 — José Nuno Monsanto

José Nuno Monsanto launched the complete local study himself. Read-only checkpoint
inspection at01:42:17Z: session running since01:16:13Z, known parentPID1684891
active,1216completedfoldtasks/eightrunning. A subsequent read confirmed1224
completedfolds, all with evaluated outcomes, and eight busy CPU workers.
These are in-progress screening/tuning tasks, not final validation results.
No learning-curve refit/validation task was present in the inspected stage counts.
No assistant-launched run, process signal, source change, VM transfer or
publication. See [attributed progress log](interactions/2026-12-07.md).

## Temporal-large study — implementation verified — 7 December 2026

Requester José Nuno Monsanto (@jnmonsanto) explicitly selected the **all-policy
50k/100k/200k variant, exporting 200k** after clarification. This replaces the
initial fixed-policy interpretation for this task, not historical results.
The new [study guide](../model-development/TEMPORAL_LARGE_SEARCH.md) records
the rationale: broader temporal evidence, encoding-diverse tuning and a
prespecified learning curve, without assuming larger grids cure false alerts.

Planned CPU upper bound 2,061: 1,728 screening, 288 tuning, 45 final fits.
Four expanding 2022 windows; all 48 complete encodings/three training policies;
three distinct encoding finalists per family; unchanged eight-setting grids.
200k is designated for export before shared natural 2023 evaluation; smaller
sizes are diagnostic only. Existing compact notebook default, completed staged
and compact runs, and reviewed deployment artifacts remain unchanged.
Implementation is verified: final source-frozen full suite **920 passed,
22 skipped** (263.54s, three existing QDA warnings); whole-tree Ruff and mypy
(66 source files), all ten config schema/semantic checks, exact new/old dry-runs,
historical release and both completed full/thin artifact contracts pass.
Synthetic integrated coverage verifies all 45 final fits/evaluations,
15 export members/three VM candidates, training-only weights, fixed validation
and interrupted resume. Smaller-size artifacts remain local diagnostics.
All 66 prior run files match the preservation checkpoint.
**No new real-flight run or quality result, VM transfer, publication, commit
or push**.
See [December 7 worklog](interactions/2026-12-07.md).

## Read-only Copilot handoff verification — 6 December 2026 — José Nuno Monsanto

The handoff's branch and HEAD match live Git: `feat/model-training-configuration`
at `1f698fa3d81104e873f05bff70f0c7fc65ffc73a`. The existing worktree remains
dirty (29 modified tracked paths, 123 untracked paths at inspection), with no
staged changes or nonstandard index flags. Both `artifacts/staged-full-2026-12-06`
and `artifacts/compact-full-2026-12-06` exist; artifact contents were not opened.

Read-only inspection of [the compact guide](../model-development/COMPACT_SEARCH.md),
[the completed report](../model-development/experiments/2026-12-06-compact/REPORT.md),
[`compact.json`](../../configs/training/compact.json), [compact search](../../laia_flights/training/compact.py),
[sampling](../../laia_flights/training/compact_data.py) and [finalist export](../../scripts/training/local_finalists.py)
confirms the described source path: 48 full-information encoding recipes, three
training-only imbalance policies, 2022-only recipe selection, frozen selection
before 2023 validation outcomes are sampled, and Q4 rejection. Cache/resume identity
and weighted accelerator retry protections were verified in source/tests by
inspection. No tests were run in this interaction; the previously reported 906
passes and 22 skips remain implementation-stage evidence.

Still unresolved: the acceptable severe-alert precision/recall and accuracy
trade-off, any probability calibration/decision threshold, and whether the current
validation-selected candidates meet a quality bar for transfer or publication.
Severe precision remains about 12%; 2023 results have informed repeated selection,
and Q4 was not used in this comparison. No new experiment or implementation is
authorized until the requester supplies a specific next request. Read-only
checkpoint: [interaction log](interactions/2026-12-06.md),
[file inventory](snapshots/2026-12-06-copilot-handoff-233208-files.tsv),
[Git state](snapshots/2026-12-06-copilot-handoff-233208-git.txt).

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


## Compact encoding/imbalance pipeline — implementation-stage snapshot — José Nuno Monsanto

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


## Copilot reconciliation — 2026-12-06 — José Nuno Monsanto

Verified local branch `feat/model-training-configuration` at
`1f698fa3d81104e873f05bff70f0c7fc65ffc73a`, the approved local commit
`docs(memory): record December repository review` (13 memory files, no trailer).
Copilot's December 6 record documents an origin fetch, local main fast-forward to
`b341b4c`, and task branch creation from `origin/develop` `2993b54`.
The checkout was clean at this exchange's intake. This sync adds uncommitted
memory updates. Nothing staged; no special index flags. No new fetch, commit,
push, source changes, tests or deployment checks during this sync.

Next requested work in Copilot's record: first configure selected training
models, then develop a probability/mean-based feature step by step. Neither is
implemented by the recorded December work; model choices and feature design
remain to be specified. Existing flight implementation remains as previously read.
Prior cutoff outcome is now Git-verified; Copilot's exact post-cutoff final reply
and original verification output are unavailable, explicitly recorded as a gap.
Local refs are saved observations, not live remote/publication evidence.
See [daily reconciliation](interactions/2026-12-06.md),
[file checkpoint](snapshots/2026-12-06-copilot-sync-files.tsv),
[delta](snapshots/2026-12-06-copilot-sync-delta.tsv) and
[Git checkpoint](snapshots/2026-12-06-copilot-sync-git.txt).

## Local sync checkpoint — 2026-12-06 — jnmonsanto

Fetched `origin`, fast-forwarded local `main` to `b341b4c`, and created local
`feat/model-training-configuration` at `origin/develop` (`2993b54`). The fetched
commits changed no files compared with the prior local HEAD. Pre-existing
uncommitted documentation records remain in the worktree. This is a local Git
observation, not evidence of deployment or newly implemented training work.
See the [interaction record](interactions/2026-12-06.md).

## v4 monitoring cutover progress — 2026-11-25 — brunodu

VM3 runs the v4 central monitoring service from release `20261125-ccb85f0` with
image `sha256:0dc2d281…` and a fresh v4 ledger (v3 backup verified and kept);
nginx accepts 16m. The same image is loaded on VM2, but VM2 still runs the old
shipper, v3 spool and v3 API, so leaderboard-format requests are still rejected in
production. VM2's cutover and the production release wait for the finalist bundle
(CI `finalist-contract` and Delivery currently fail without `configs/finalists/`),
a successful Staging run and PR #38. Progress and commands:
[v4 cutover checklist](../monitoring/5_V4_CUTOVER_CHECKLIST.md),
[OPEN_FINDINGS](OPEN_FINDINGS.md).

## Leaderboard follow-ups and pipeline state — 2026-11-24T23:41:52+00:00 — brunodu

`develop` and `main` are both at `039746a` (PR #37 from dtoandre, merged directly
into `main` by jnmonsanto, carrying PR #36). Production is unchanged: the
Deployment stopped at "Find staged release", and Delivery currently fails because
the training runner lacks `git-lfs` (`lfs: true` in `2_delivery.yml`). PR #36's
serving code passed Staging on VM1. Branch `fix/leaderboard-review-followups`
(commit `3a3bdd1`, merge with develop `f321264`) fixes the post-merge review
findings and adds the [v4 cutover checklist](../monitoring/5_V4_CUTOVER_CHECKLIST.md);
local validation on the merged tree: 771 passed / 24 skipped, ruff and mypy clean,
promtool rules and tests pass. The v4 monitoring image still has to be built and
loaded by hand on VM3 and VM2 before any production release. Details:
[OPEN_FINDINGS](OPEN_FINDINGS.md).

## Leaderboard contract — 2026-11-24T20:40:09+00:00 — brunodu

`develop` is at `9088ba1` (PR #35, warning-only promotion comparison, merged
2026-11-24). Branch `feat/leaderboard-contract` holds uncommitted work awaiting
commit approval: `/classify` accepts the course leaderboard envelope
(`request_id`, `mode`; up to 2,000 rows and 8 MiB) with per-row `on_time`
fallback; new `/labels` callback joins outcomes by mode, external request ID
and position; monitoring ledger schema v4 (mode, source request ID, outcomes,
fallback flags) with a separate label cursor through VM2 → VM3 `/ingest`;
mode-aware retention (sandbox 24 h, live/manual 30 days), cached reports
(live 3-day model window, sandbox 1 h, 1-day label grace, label-delay
p50/p95), Grafana mode filter and fallback ratio, report-stale alert. Local
validation: full pytest 762 passed / 23 skipped, ruff and mypy clean; Codex
reports promtool and the isolated Docker acceptance passed. Not deployed; the
first v4 release needs ledger reinitialization (see
[runbook](../monitoring/1_LOCAL_MONITORING.md)). Open items:
[OPEN_FINDINGS](OPEN_FINDINGS.md). Scope snapshot:
[2026-11-24-leaderboard-commit-prep-files.tsv](snapshots/2026-11-24-leaderboard-commit-prep-files.tsv).

## Commit preparation synchronization — 2026-11-09T01:46:00+00:00 — jnmonsanto

Memory re-synchronized after the LNCS report (`docs/report/`) and the earlier
01:20 refresh; no source change since. Live observation: branch
`docs/intermediate-delivery-report`, HEAD and `origin/develop`
`760b4a3f603b388f560fcd5fc72070bf64a7f0ec`, 55 modified and 25 untracked paths,
nothing staged. A single conventional commit of the reviewed work (63 non-memory
paths plus memory records) is awaiting explicit approval of its message and scope;
nothing is committed or pushed yet. Scope snapshot:
[2026-11-09-commit-prep-files.tsv](snapshots/2026-11-09-commit-prep-files.tsv).
Interaction log: [2026-11-09](interactions/2026-11-09.md). Latest validation remains
738 passed, 21 skipped, 12 notebook tests deselected (known saved-output assertion);
no tests were rerun in this sync.

## Verified memory refresh — 9 November 2026 — jnmonsanto

Current source and all latest available records reconciled; see
[full refresh](REFRESH_2026-11-09.md). This section supersedes older configuration
names/counts and pending roster status below; original histories are preserved.

- `baseline_delivery.json`: **45 procedures,135 runs,676 fits**; logistic,3date ×
  3clock × robust ×5representations,3seeds,no grid,**notebook selector disabled**.
- `delivery.json`: expanded logistic grid,**selector enabled**,480procedures/
  2400runs/**498073fits**,1320256association tests; workload not commissioned.
- Notebook has training-only encoding diagnostics and policy export; shared
  selector scores source effects/stability, and training recomputes top-k rankings
  fold-locally. Pinned artifact contract matches current feature configuration.
- Eight candidate source groups include scheduled arrival. Selector-enabled mode
  requires all8 and empty drop_sources; disabled mode allows explicit exclusions.
  Serving follows the exact fitted selected subset, ignores extras and400s missing
  required fields. Old models are not reconfigured by source edits.
- All five configs explicitly set feature_selection.enabled; four enable the
  pinned export, baseline deliberately defers it. Hosted LAIA_TRAINING_CONFIG
  remains **user-reported delivery.json**, not independently verified here.
- README now covers formulas, config/pipeline variables and phases; all four
  roster number/class values are confirmed in latest original records/README.
- Latest recorded regression **738passed21skipped12notebook-tests-deselected**;
  no new tests run. Notebook retains outputs in8code cells, so empty-output test
  limitation persists. README validation text still leads with older731 result.
- Local branch docs/intermediate-delivery-report at760b4a3,55tracked dirty paths
  at intake plus selector additions; staging empty/flags preserved. No fetch,
  remote verification, source changes, commit, push or deployment in refresh.
- Nov9 events recorded inside Nov8 log now have chronology links; summary-only
  incoming final replies remain explicit gaps, not reconstructed transcripts.


## Baseline consumes exported selector policy — 2026-11-08T23:19:16+00:00 — jnmonsanto

The user-approved baseline now pins the exact notebook export preserved at
`configs/training/policies/feature-selection-policy.json`. Original export and
preserved artifact share SHA256
`ccece420f76860c0faff71397ad3776c4e00974d9068fce1c59f889c9b2ded59`.
The full grid/seeds remain; 240 fixed and 240 selector procedures require
2,400 seed/procedure runs, up to 498,073 fits and 1,320,256 association tests.
These are admitted computational ceilings, not measured runtime certification.
Both research and explicitly pinned Delivery dry-runs passed. Subsequent
directly affected regression batches: 56 passed and 15 passed; Ruff and
whitespace passed. No large training, commit, push, hosted setting or VM change.
Repository remains dirty with prior work preserved.

## Fold-local source-selection design implemented — 2026-11-08 — jnmonsanto

The expressly approved three-stage source-selection design is implemented
locally. Shared scoring uses η²H for numeric sources and bias-corrected
Cramér’s V for categorical sources, pairs cyclic effects before logical-source
averaging, assigns within-family midrank points, and applies block-level
stability scoring. Four date-only chronological blocks share one balanced
without-replacement row sample across all sources/encodings. There are no
minimum-support gates beyond mathematical validity; sparse-cell warnings do
not gate admission.

Selection is opt-in. The notebook exports a versioned policy artifact; training
requires explicit compatible admission, recomputes scores only within each
inner training split, jointly searches top-1…8 and model parameters, uses
macro-F1/delay precision/severe recall/source-count/canonical-ID tie breaks,
then rescoring occurs on outer training and development-only final refit.
Frozen Q4 is inference-only. Selector counterparts retain original candidates;
budgets account for expanded fits and association tests. Delivery requires an
explicit pinned policy path and verifies the selected feature identity.
MLflow logs policy and selection evidence.

Focused related regression completed: 244 passed, one notebook saved-output
assertion intentionally deselected in the broad pass; the assertion also
fails when run alone because the notebook retains pre-existing saved outputs.
Ruff, mypy (28 source files), and `git diff --check` pass. No full repository
suite, real BTS training, hosted workflow, VM operation, or Q4 tuning occurred.
See [feature-selection guide](../model-development/0_CONFIGURABLE_TRAINING.md),
[daily interaction evidence](interactions/2026-11-08.md), and
[scoped final hash snapshot](snapshots/2026-11-08-feature-selection-final-files.tsv).
No commit, push, or GitHub mutation.

## Descriptive encoding diagnostics added — 2026-11-08 — jnmonsanto

Notebook section 3a now compares four date/three clock encodings on shared
training rows, with examples/cardinalities/dimension estimates/association
diagnostics and separate encoding-diagnostics.json export. Boundary probes
verify CSV conversion (API numeric strings remain rejected), midnight, leap
days, actual month lengths, unit-circle pairs and ordinal-day origin.
Validated exact cell on first 2000 eligible real 2022 records, explicitly not
the default reservoir; twelve recipes passed, no model fitting or future labels.
Notebook schema/all code syntax, editor diagnostics and scoped whitespace pass.
Original notebook cells/outputs retained; rerun all cells for a consistent new
full notebook evidence run. README/usage describe new section. Local only.

## Intermediate-delivery documentation branch — 2026-11-08 — jnmonsanto

Created and checked out local `docs/intermediate-delivery-report` from verified
live/current `origin/develop` at `760b4a3f603b388f560fcd5fc72070bf64a7f0ec`.
Requester intends README revision and intermediate-delivery report based on
existing evidence; no README/report edits performed yet. No commit, push or PR.
Prior c2105c7 publication verified in available chat evidence and backfilled;
other contributors' records retained without claiming their pending outcomes.
Checkout clean at branch creation; mandatory memory updates now uncommitted.

## Merged branch publication approved — 2026-11-08 — jnmonsanto

User approved staging all three pending memory files, commit
`docs(memory): record develop merge and branch reconciliation`, then normal
push of codex/mlflow-actions to same-name origin branch. Includes existing
merge feca040; no source changes, PR, force-push or protected-branch mutation.
Commit/push pending at cutoff; successful verification deferred for backfill.

## Develop merged into task branch locally — 2026-11-08 — jnmonsanto

Approved local merge `feca040b057ea7fcf6eb32f585307957ec90b1e6` on
`codex/mlflow-actions`, parents `e600df3` and `2acf668`. Exact message:
`chore(sync): merge develop into codex/mlflow-actions`, no coauthor.
Committed tree unchanged; develop ancestry fully included (2 ahead/0 behind).
No push. Pending interaction log preserved byte-for-byte during merge;
ordinary post-merge memory records remain uncommitted. No source changes.

## Memory follow-up commit/push approved — 2026-11-08 — jnmonsanto

Current checkout `codex/mlflow-actions`, after expressly requested switch with
all pending memory edits preserved. User approved the preceding draft message
by requesting commit and push at 03:59. Scope: this state, interaction index,
and November 8 daily log only. Local/live remote tip both `9fe1d45` at preflight.
No source changes, PR, merge or force-push. Follow-up commit and push pending
at logging cutoff; successful outcome will be backfilled next interaction.

## Branch synchronization observed — 2026-11-08 — jnmonsanto

At 03:52 interaction, live remote SHA comparison confirms all eight local
branches equal their same-name origin branches. `main` and `develop` both point
to `2acf66893ba1005b0fad9521f02e2c15cb165061`. Local Git history identifies
that commit as merge of PR #27 from codex/mlflow-actions; that branch's
`9fe1d45` tip is an ancestor, with develop four commits ahead and none behind.
Checkout is now develop, changed outside this assistant's actions; no switch,
fetch, merge, commit or push performed in this interaction.
Previous approved memory commit/push succeeded at 9fe1d45; deferred evidence
and exact reply are now backfilled. Working tree clean at intake, then ordinary
memory recording introduces local documentation changes.

## Replacement commit verified locally — 2026-11-08 — jnmonsanto

HEAD verified as `e26d696702385860189c4d8f4c11b61b34d142ff` on
`codex/mlflow-actions`. All 318 approved changed/nonignored paths were committed
with the previous message, without a Copilot trailer. No push or PR performed.
Checkout was clean before this interaction's mandatory memory backfill; this
record and the daily log now introduce ordinary local documentation changes.
The pending-cutoff sections below are historical intentions, not current status.

## Approved replacement commit pending — 2026-11-08 — jnmonsanto

Prior local commit3c48d7ea5dec318555935a224616ecfe2b0433b7 succeeded and was not
pushed. User now approved replacing it by soft reset to its parent and a single
commit containing all318reviewed changed/nonignored paths, including20earlier
excluded records/checkpoints and current backfill/state updates. Same exact
Conventional Commit message, no Copilot coauthor, local only. No data/environment/
credential force-add. New commit outcome pending at cutoff.

## Approved local commit pending — 2026-11-08 — jnmonsanto

Requester approved exact comprehensive Conventional Commit after removing
Copilot coauthor trailer.298reviewed paths included,20older unrelated records/
checkpoints retained dirty. Branch codex/mlflow-actions; no push/PR authorized.
Full local regression716passed21skipped, repository Ruff/mypy passed.
Commit outcome is pending at logging cutoff; do not infer a hash or publication.

## Delivery best-of-family Q4 selection — 2026-11-08 — jnmonsanto

Explicit user change supersedes prior no-Q4-selection policy. Development
chronological validation chooses each configured family's best complete eligible
recipe; all champions get development-only final search/refit before Q4 labels.
Full eligible October–December2023 then selects among frozen finalists by
macro-F1/delay precision/severe recall/name. No Q4 fitting or retuning.
Q4 is selection/validation, historically inspected, not independent final testing.
Baseline and bounded Delivery config declare `q4_comparison:{"seed":42}` without
`max_rows` (full Q4); a positive optional cap selects one shared reservoir.
Baseline remains logistic-only240procedures60010fits plus full-Q4 inference.
118affected synthetic training/workflow/smoke/MLflow tests passed; lint/types/
workflow YAML+Bash/schema/dry-run checks passed. All local/uncommitted; actual
Q4 workload, VM capacity, remote publication/registry/Staging unverified.

## Unified predictor selection — 2026-11-08 — jnmonsanto

Scheduled arrival now uses the same `drop_sources` mechanism as all other
predictor groups. Removed the separate training `include_arrival` key, factor,
candidate setting/name segment and builder argument. Generated recipes include
arrival by default; shipped no-arrival examples explicitly drop `CRS_ARR_TIME`
to preserve their prior behavior. Full-feature baseline retains240procedures/
60010fits.146 targeted synthetic tests passed; lint and editor diagnostics passed.
Real expanded training/deployment not run. All work remains local/uncommitted.

## Baseline expansion — 2026-11-08 — jnmonsanto

Supersedes prior1501-fit baseline below: logistic C[.1,1,10] nested grid,
all4scalers,scheduled arrival always enabled,all date/clock/projection choices
and5seeds retained.240procedures1200seed-runs60010max fits. Exact regression,
Delivery dry-run/schema/lint/editor checks passed. Real VM time/RAM unmeasured;
existing90minute workflow unchanged,not certified for expanded workload.

## Requested baseline Delivery config — 2026-11-08 — jnmonsanto

[baseline_delivery.json](../../configs/training/baseline_delivery.json) admits
logistic/all4date/all3clock/5projection choices,5seeds,robust/noarrival/fixed params,
macro-F1 ranking/delay precision reporting,explicit empty minima,one winner export.
60procedures300seed-runs1501fits. Delivery dry-run/schema and22synthetic Delivery
tests passed. GitHub selection/real workload/MLflow registration/Staging not run;
current reviewed PR merge/develop-push chain required,not unmerged PR deployment.

## Notebook path update — 2026-11-08 — jnmonsanto

Current notebook: [01_flight_feature_analysis.ipynb](../../notebooks/01_flight_feature_analysis.ipynb).
Renamed to describe training-only descriptive feature analysis, not baseline
training. README/docs/tests/self-hash references updated. Historical names in
prior state/log/snapshot entries below are retained as evidence, not current paths.

## Latest local update — Stage7, 2026-11-08 — jnmonsanto

Stages1–6 implementation locally validated; Stage7 commissioning/resource/evidence
plan and exact safe commit proposal/path scope complete. New docs:
[commissioning](../cicd/UNIFIED_TRAINING_COMMISSIONING.md),
[proposal](../planning/UNIFIED_TRAINING_COMMIT_PROPOSAL.md).
Fresh no-data dry-runs delivery26/unified925/logistic-grid900/all-model1751 fits.
Earlier software688/21 skipped, actual serving14/training1/localhost MLflow2
retained; documentation-only stage does not rerun those tests or real BTS.
Explicit empty minima are allowed per requester; not80%-precision certification.
No current-VM/GitHub/release-capacity claim; main push automatically deploys under
existing source. Separate authorization gates remain for remote publication/
configuration and each commit/push/PR/VM operation.
Existing task branch/local origin/develop0eff0c4 snapshot unchanged,no fetch,
index empty,dirty unrelated/older records preserved. This supersedes Stage6's
pending-Stage7 heading below, not historical evidence.

## Latest local update — Stage6, 2026-11-08 — jnmonsanto

[Configurable Delivery](../cicd/CONFIGURABLE_DELIVERY.md) is implemented locally:
required LAIA_TRAINING_CONFIG selects reviewed export-enabled JSON; shared
multi-seed/nested/fixed engine selects one complete aggregate winner and packages
exact registered bytes. Requester explicitly allows empty minima/below80% delay
precision; configured thresholds still gate. Staging binds model/config/image/
source/version before alias approval. All14 CPU models verified in actual nonroot
serving image; actual isolated training image validates schema/MLflow/model imports.
Native libgomp1 included; job images cleaned. Old frozen trainer is a regression
reference, not Delivery policy; local frozen model config and notebook unchanged.
Final software688/21 opt-in skipped; actual runtime14,training1,localhost MLflow2
passed,static/workflow checks passed. No real BTS/VM/remote/Git write. Stage7
commissioning/commit proposal remains gated. Publication/config variable not set.

## Latest local update — Stage 5, 2026-11-08 — jnmonsanto

[Stage5](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-5-completed-locally--8-november-2026)
is complete. [Notebook guide](../feature-engineering/FEATURE_ONLY_NOTEBOOK.md):
train-only descriptive feature evidence, missingness/availability/distributions/
associations/redundancy/subgroup support and optional manual raw shortlist.
No model/encoding/scaler/PCA/LDA tournament or validation fit in the notebook.
Obsolete engines/plots and four temporary import exports retired; durable legacy
fitted-class compatibility preserved. Frozen Delivery unchanged via dedicated
exact-fit helper. Default development sampler unchanged; train-only notebook
withholds future labels before eligibility. Tagged schema matches ordinal source.
Final full suite663 passed/6 skipped, actual localhost MLflow2 passed, lint/type/
schemas/editor checks passed. Synthetic notebook execution only; no new real BTS
study/winner claim, image build, VM/remote/Git write. Stage6 integration awaits
approval. See [scoped checkpoint](snapshots/2026-11-08-stage5-features.tsv).

## Latest local update — Stage 4, 2026-11-08 — jnmonsanto

[Stage 4](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-4-completed-locally--8-november-2026)
completed locally: contextual library/script/test packages, `configs/training/`,
recursive runtime copies and active command/workflow/lineage references.
[Actual layout](../planning/CONTEXTUAL_REPOSITORY_LAYOUT.md) records durable
serialized-class exports and temporary notebook exports. Five exact approved
Iris-only files retired, including separately approved root `test_api.py`.
Final full suite **640 passed/6 opt-in skipped**; both relocated actual localhost
MLflow tests passed, plus lint/type/schema/workflow validation. Notebook unchanged;
no real-data rerun, VM operation, image build, external write, commit or push.
Frozen Delivery remains unchanged. Stage 5 notebook rewrite and Stage 6
selectable-model Delivery/runtime admission still require separate approval.

The sections below are historical checkpoints; old flat paths describe their
then-current layout, not supported current commands.

## Latest local update — Stage 3, 2026-11-08 — jnmonsanto

[Stage 3](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-3-completed-locally--8-november-2026)
is complete locally. Shared `training.py` executes fixed/nested chronological
grids, all-seed aggregate ranking, optional explicitly configured minima, budget
preflight, one independently seeded final search/refit and optional exact MLflow
registration. Research CLI delegates to it; frozen Delivery only reuses unchanged
fold/metric helpers and retains its fixed logistic policy.

Full Python 3.10 suite 631 passed/6 opt-in skipped; focused tests120 passed;
real temporary localhost MLflow winner/checksum/config-hash evidence and frozen
Staging-alias regression passed. Ruff/mypy/schemas/dependency checks passed.
No new real-flight quality study, VM/container/remote operation, commit/push,
move/delete or notebook rewrite. Task branch codex/mlflow-actions, HEAD unchanged
`0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`, no staged files/non-H index flags
at checkpoint. Existing dirty work retained. Next gate: separately approved Stage 4.
See [training guide](../model-development/CONFIGURABLE_TRAINING.md).

## Latest local update — Stage 2, 2026-11-07 — jnmonsanto

Approved [unified-training Stage 2](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-2-completed-locally--7-november-2026)
is implemented locally: 14 model families, distinct Gaussian/Fisher LDA,
CPU LightGBM, sampling seed counts, fixed classifier/final-refit seeds, and
declarative per-model grids. Existing runner rejects enabled grids until Stage 3;
it does not silently ignore search. Optional research exports apply final-refit
classifier seed. Shared pinned CPU dependencies installed/validated locally, not
verified in VM/container runtime.

Full suite 606 passed/5 opt-in skipped; final inference-thread change subsequently
passed 75 affected tests. Ruff, mypy, schemas and dependency consistency passed.
No new real BTS study, remote operation, commit/push, notebook rewrite, move/delete
or Delivery-policy change. Branch `codex/mlflow-actions`, unchanged HEAD
`0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`; existing dirty work preserved, zero staged,
no non-H index flags at observed checkpoint. See daily log for failures/corrections.
Next authorized gate is not yet approved: Stage 3 engine/search/MLflow adapter.

> Consolidated refresh at 2026-10-25T12:57:34.252764+00:00, requested by jnmonsanto: read the [current context](CONSOLIDATED_CONTEXT.md), [interaction catalogue](INTERACTION_CATALOG.md) and [coverage record](REFRESH_COVERAGE_2026-10-25.md). Historical sections below retain their original scope. Active branch `model-feature-engineering`, HEAD `6e2c3cf`; nine staged memory files preserved.

Recorded 2026-10-20, Europe/Lisbon. Setup requester: **José Nuno Monsanto**, confirmed in chat. This is a dated handoff, not live status.

## Purpose, people and scope

Group 6, Advanced Artificial Intelligence Laboratory, 2026–2027. The roster in `docs/assignment/groups_v2.pdf` lists José Nuno Monsanto, André Silva, Bruno Su Du and Miguel Santos. Git on this workstation reports `José Carvalho`; do not use that configuration to override José Nuno Monsanto's confirmed identifying name. GitHub usernames for all members have not been verified in this setup.

The new Codex project is intended to be centered solely on this repository root (original local path `/mnt/Data/LAIA/Project`) and its code and docs. The parent `/mnt/Data/LAIA` also contains practical/lecture/topic materials, which are outside the new project's scope. Do not depend on parent-only files without explicitly importing authorized evidence.

Current remote: `git@github.com:LAIA-Project/LAIA.git`; branch `develop`, tracking `origin/develop`. Successful SSH clone occurred in this visible chat. GitHub plugin access was initially denied (404), then succeeded after the user's retry. HTTPS local clone failed first on network restrictions and then missing local credentials; SSH worked after network approval. No commits or pushes were made by the assistant. No repository settings, PRs, issues, VM state or external application state were changed.

## Assignment requirements

Source: `docs/assignment/mlops_project_flight.v1.1.pdf`, updated 12 October 2026. The planning annotation PDF yields the same extracted text; extraction emitted a damaged-stream warning for that copy. Subsequent visual inspection of all eight annotated pages confirmed highlights on key requirements/deliverables and grading, plus the architecture diagram; no additional requirement was inferred from highlight color. Use the clean assignment for requirements.

- Train/develop/validate on 2022–2023 BTS domestic Reporting Carrier On-Time Performance flight data. Future years are reserved for centralized evaluation. Exclude cancelled/diverted flights and missing/invalid recorded arrival delay.
- Only pre-scheduled-departure information is legal as a predictor. Arrival delay is supervision; actual departure/arrival operations and delay causes are not predictor inputs.
- Arrival delay <15 → `on_time`; 15–<60 → `moderate_delay`; ≥60 → `severe_delay`. Preserve early arrivals and exact boundaries.
- Required batch endpoint `/classify`: JSON `instances` array of raw BTS-named flight records; response `classifications` array of these strings in input order. Meaningful validation errors and unseen-category robustness are required. FastAPI is an example, not mandated.
- GitHub/GitHub Actions, automated tests/training, Docker packaging/deployment, reproducible preprocessing, MLflow or equivalent experiment/model tracking and promotion evidence.
- Delayed-label overall and subgroup performance, particularly operating airline and origin airport; input/performance drift and demonstrated alerting.
- At least two VMs; recommended project plan uses three. DVC and continuous training are optional bonuses, not prerequisites to core completion.
- Checkpoint **10 November 2026** (5%): baseline, code/experiment versioning, automation, containerized training/serving and endpoint registration. Final **11 December 2026** (95%): full system, monitoring/drift, technical report, self- and peer-assessment. Five core evaluation dimensions carry 20% each; optional bonus up to +10%; the stated passing minimum is 35%.
- Every member must demonstrate contribution and understand the whole project; merely copying a baseline or citing an AI as justification is insufficient.

## Implemented source versus plans

The checked-out source is a minimal Iris example: Flask `/predict` and `/predict_batch`, logistic-regression training on `load_iris`, a tracked joblib model, and two light API tests. It does not yet implement flight data, `/classify`, data normalization/eligibility, temporal evaluation, MLflow, DVC, durable prediction records or monitoring.

Four checked-in workflows provide CI on develop, trusted push-derived delivery on a training runner, staging smoke checks and main/manual production rollout using image digests and checksum-chained JSON records. This is source behavior, not verified execution. Deployment matches staged artifacts by source tree hash. See inventory for exact files and limitations. Older tutorial reviews describe a different upstream repository, not the current local files.

There is no lockfile, `.gitignore`, `.dockerignore`, Compose deployment definition, shared `src/flight_delay` package, dataset or verified report output in the initial checkout. Do not create missing implementation structures without an express request.

## Existing planning direction (not implementation proof)

`docs/feature-engineering/DATASET_PLAN.md`: acquire 24 monthly partitions, all geography, immutable source snapshots and checksums; recommended compact 19-column acquisition distinguishes eight predictor candidates, three label/eligibility fields and eight identity/audit fields. Predictor count differs from download count. Validate actual headers and evaluator fields before freezing schema.

`docs/planning/IMPLEMENTATION_PLAN.md`: expanding chronological development folds through September 2023; protected October–December 2023 holdout; dummy/logistic baseline then bounded LightGBM challenger; macro-F1, severe-class PR/recall and subgroup support, probability-based ROC/PR with fixed class order; fold-contained preprocessing/EDA/selection/PCA/LDA, no leakage. Refit for deployment is distinct from the independently evaluated model. Shared predictor must give identical offline/API and single/batch results.

`docs/cicd/implementation_plan_cicd.md`: four conceptual stages, trusted handoffs and original-source identity, immutable release manifests and image/model versions, actual staging, persistent production, fail-closed required checks, controlled rollout/rollback, delayed-label records and monitoring. Many target paths and names are proposals and differ from this checkout.

## Infrastructure inventory and limitations

Source: `docs/vm/VM-configs.md`; all Ubuntu Server 22.04, documented allocation, not a new live-host inspection.

| Role | Host | IP | vCPU / RAM / disk |
| --- | --- | --- | --- |
| VM1 training, MLflow/data and staging | laia-dev | 10.17.0.202 | 6 / 8 GiB / 50 GB |
| VM2 production and durable event spool | laia-prod | 10.17.0.230 | 2 / 4 GiB / 25 GB |
| VM3 monitoring/events/labels | laia-monitor | 10.17.0.166 | 2 / 4 GiB / 25 GB |

VM3 disk name is `laia-monitoring`, distinct from hostname. Three VMs are not high availability. Staging should match the production application envelope, not consume all VM1 resources. Documented initial training cap is 4 CPUs/~4 GiB with training paused during staging. These are proposed bounds, not benchmark evidence. Runner labels route jobs but do not secure them; Docker socket access is effectively host-root access.

The runbooks report previously configured SSH accounts, but this setup did not connect to hosts. Actual deployment, protections, runner registration/health, MLflow, backups, evaluator route, TLS and DNS remain unverified here. The two consolidated VM configuration sheets are byte-identical. `VM1_runner_setup.md` contradicts VM2's inventory IP and references absent diagnostic workflows; read `OPEN_FINDINGS.md` before using it.

## Meeting context

Original minutes: `docs/meetings/Ata Reunião 1 10 13.txt` (13 October, year inferred from project context). They discuss 2 versus 3 VMs: three preferred, start with the professor's two-VM pipeline and expand if needed. This differs from later three-VM recommended plans; retain chronology instead of claiming unanimous final provisioning proof.

Recorded preferences: André and José on feature engineering/initial models; Bruno on GitHub; Miguel on server configuration. André and Bruno tasked with obtaining GitHub student benefits. Weekly short meeting: Tuesday 21:15, approximately 15 minutes; original note has no explicit timezone (Europe/Lisbon is the working project timezone). These are meeting-record assignments/preferences, not verified completed work or permanent ownership.

## Next handoff

### Team onboarding update — 2026-10-20

José Nuno Monsanto requested a root README for Docker operation and shared AI workflow. `README.md` now documents an explicit six-file tar build context (to exclude local docs/secrets), container-local Iris training/startup, demo requests and cleanup, current pipeline behavior, and AI instruction/memory onboarding. No Docker build, test, training or deployment was executed to write it; commands were checked structurally and against source/official Docker docs.

New standing team policy: no direct commits/pushes on develop; use a task branch from up-to-date develop and a PR back into develop, with at least one other team member's approval and required checks. AGENTS now records this rule. Each commit, push, remote write, PR and merge still requires its specific express authorization; the request to encourage agent-assisted commits does not authorize a commit now. GitHub enforcement/settings remain unverified and unchanged. Do not merge every branch automatically in the name of memory synchronization. Preserve all contributors' interaction records and consolidate the chronological index at synchronization boundaries.

Read root `AGENTS.md` and `docs/MEMORY_RULES.md` first. Identify the active user. Refresh live status/file monitoring; use the inventory to load relevant sources only. Resolve/document the existing discrepancies before executing runbooks. Current request authorizes documentation/memory setup only. Nothing is staged, committed, pushed or published by this setup. Preserve the existing credential file; never include its value in records or indiscriminate Git/build operations.

### Commit convention — 2026-10-20T17:21:41+01:00

José Nuno Monsanto requested that every commit follow Conventional Commits. README now requires the format, gives examples and breaking-change notation, and covers merge/squash messages. Documentation only; no enforcement tooling or commit created.

### Commit proposal approval example — 2026-10-20T17:23:58+01:00

José Nuno Monsanto requested a README example for proposing a Conventional Commit covering work since the last commit, showing the message, awaiting approval, revising on feedback, then committing and pushing only within that approval. README includes the verbatim request and clarifies file/branch/destination review, preservation of unrelated work, and independent PR/merge authorization. This documentation request did not authorize an actual commit or push.

### Standing commit rules promoted to AGENTS — 2026-10-20T17:26:11+01:00

At José Nuno Monsanto’s request, root AGENTS.md now makes Conventional Commits (including merge/squash) and the proposal/approval/revision workflow explicit standing agent instructions. Both commit and push require approval within their expressly requested scope. README remains the user-facing example; memory retains provenance. No commit/push authorized or performed.

### Required README reading — 2026-10-20T17:27:03+01:00

José Nuno Monsanto requested explicit README reading in AGENTS.md. The session-start reading route now requires root README.md after AGENTS.md, followed by memory rules, current state and relevant logs. Verified case-sensitive relative README link.

### Commit preparation — 2026-10-20T17:27:56+01:00

José Nuno Monsanto requested a Conventional Commit. Proposed `docs: add team onboarding and shared AI workflow rules` for AGENTS.md, README.md, docs/MEMORY_RULES.md and docs/memory/ only, on proposed codex/team-ai-workflow branch. Approval pending under standing rule; no branch/commit/push performed. Existing domain documents excluded.

### Explicit pre/post commit and push recording — 2026-10-20T17:32:35+01:00

José Nuno Monsanto authorized clarification of the proposed recording sequence. AGENTS now mandates pre-commit staged-record verification and pre/post push recording; MEMORY_RULES supplies the detailed four-step procedure and includes push in synchronization coverage; README aligns. Later records remain local until separately authorized commit/push. Existing commit proposal remains pending; no commit/push approval inferred.

### Authorized commit execution — 2026-10-20T17:34:58+01:00

José Nuno Monsanto approved the revised message and commit/push scope. Fetched origin/develop unchanged at 4429874; created codex/team-ai-workflow preserving all existing files. Preparing one docs-only commit; actual hash and push result not yet known. Original domain documents remain excluded.

### Verified local documentation commit — 2026-10-20T17:35:45+01:00

Commit `0f80fc92e0acdf71cec14e3511ee3cf0a8d9db30` verified on codex/team-ai-workflow with exact approved message and 23 approved files. Push authorized but not yet observed. Post-commit log/state updates remain uncommitted; no automatic additional commit.

### Verified task-branch push — 2026-10-20T17:36:29+01:00

Commit `0f80fc92e0acdf71cec14e3511ee3cf0a8d9db30` pushed to origin/codex/team-ai-workflow; independently verified by ls-remote. 23 approved instruction/onboarding/memory files only. Existing domain documents and credential note excluded. No PR/merge. Post-commit memory records remain local; no additional commit authorized.

### Remaining documentation tracking request — 2026-10-20T17:44:05+01:00

José Nuno Monsanto requested tracking remaining files and another Conventional Commit for review before pushing. Proposed inclusion: 13 pre-existing non-credential docs plus outstanding memory records/checkpoints. Credential note remains excluded. New commit message approval pending; no additional push authorized.

### Credential-note inclusion expressly authorized — 2026-10-20T17:46:32+01:00

José Nuno Monsanto explicitly authorized existing docs/vm/vm-pws.txt as sole credential-bearing tracked file, a fail-safe. Supersedes earlier exclusion for the next approved scope; no other credentials authorized. AGENTS/README/MEMORY_RULES aligned. Contents never copied to memory or printed. Revised commit proposal pending approval; no new commit/push.

### Approved second documentation commit — 2026-10-20T17:53:29+01:00

José Nuno Monsanto approved revised message and commit/push including sole credential note. Fetched task branch unchanged at 0f80fc92e0acdf71cec14e3511ee3cf0a8d9db30; no incoming records or conflicts. Preparing second commit with all remaining documentation and latest records; credential contents untouched and omitted from output/logs.

### Verified second local commit — 2026-10-20T17:54:39+01:00

Commit `80f995789a7a796859ab5f11cb57cbf2d3275011` verified with exact approved message and 26 paths including the authorized credential note. All original files now tracked. Push authorized, result pending; post-commit records remain local.

### Verified second push — 2026-10-20T17:55:12+01:00

Commit `80f995789a7a796859ab5f11cb57cbf2d3275011` pushed and independently verified on origin/codex/team-ai-workflow. All original documentation tracked including sole authorized credential note. No untracked files before final generated snapshot; post-commit memory remains local until separately authorized commit/push. No PR/merge.

### Clean checkout logging cutoff — 2026-10-20T18:26:49+01:00

José Nuno Monsanto authorized replacing immediate post-commit logging with a successful-completion cutoff. AGENTS, MEMORY_RULES and README now require complete pre-commit records and cutoff, approved commit/push and read-only verification, chat-only successful outcome/final reply, and backfill at next interaction before new work. Failures/uncertainty/unexpected changes resume local logging. No extra commits, hidden/discarded work or push permission implied. Historical post-operation logging guidance above is superseded for successful cutoff flows. Current change authorizes policy edits only; no new commit/push. Previous unlogged question/reply repaired verbatim in daily record with unknown original times.

### Approved cutoff-policy commit/push — 2026-10-20T18:31:29+01:00

José Nuno Monsanto approved message `docs: keep checkout clean after successful commits and pushes` and scope AGENTS/README/MEMORY_RULES plus outstanding memory records/checkpoints, on codex/team-ai-workflow. Refreshed remote equals local 80f995789a7a796859ab5f11cb57cbf2d3275011. Preparing logging cutoff; commit/push outcomes pending. Successful events will be reported in chat and backfilled next interaction; failures resume logging.

### Meeting #2 registered — 2026-10-20T19:55:34+01:00

Meeting #2 source: `docs/meetings/Ata Reunião 2 10 20.txt`, dated 10/20 (2026 inferred from project context; no meeting time stated). User supplied the file; minute author not identified. Minutes mention an MLflow lesson and Grafana configuration as topics, not verified installations. They attribute VM/runner configuration discussion to Miguel, report two installed runners (staging and training) and a prior test while also saying the current setup does not yet do anything useful. Treat these as meeting-reported claims, not independently verified infrastructure/CI evidence. Open question: how GitHub Actions connectivity works with the VPN; no answer accepted or implementation authorized. José’s section emphasizes attributable contributions, README run instructions, automation of questions and AGENTS-based recording of questions/choices. Original wording/typos preserved; no new GitHub issues or tasks created.

Previous cutoff commit 266e70a verified/pushed in prior exchange and now backfilled. Current local branch develop at f2e2186; merge messages observed locally, GitHub review/check/deployment state unverified. Proposed new task branch codex/meeting-2026-10-20; commit/push message approval pending.

### Meeting #2 commit/push approved — 2026-10-20T19:59:33+01:00

José Nuno Monsanto approved `docs(meetings): record October 20 meeting and refresh project memory`, source minutes plus related memory records/checkpoints. Refreshed origin/develop unchanged at f2e2186f0c9b50411f65d197f2d987e5820e2cf3; created codex/meeting-2026-10-20 preserving work. Commit and push pending at logging cutoff; successful results deferred to next interaction.

### CI/CD summary reviewed — 2026-10-20T20:26:42+01:00

José Nuno Monsanto added CICD_SUMMARY.md; registered and reviewed against four workflow sources and commit 4429874. See docs/cicd/CICD_SUMMARY_REVIEW.md for qualifications, especially conditional records and rollback without readiness verification. Source remains unchanged. Prior meeting cutoff outcomes backfilled (479717a pushed and verified clean). Current develop/local origin-develop at 005e067; merge message observed, live PR checks unverified. New commit/push proposal pending approval.

### CI/CD documentation commit/push approved — 2026-10-20T20:45:35+01:00

José Nuno Monsanto approved `docs(cicd): add pipeline summary and source-based review`, both docs/cicd/CICD_SUMMARY.md and CICD_SUMMARY_REVIEW.md plus related memory/checkpoints. Created codex/cicd-summary from refreshed unchanged origin/develop 005e06755779993edc1f7033af0e3d78ea5d2e8a. Commit/push pending; successful post-cutoff evidence to be backfilled next interaction.

### Meeting #2 additional follow-ups — 2026-10-20T20:55:15+01:00

Five requester-added lines in `docs/meetings/Ata Reunião 2 10 20.txt` record these follow-ups: have VM1 dev build/run the app image and expose the service with “NJINXS” (interpreted as Nginx, spelling not corrected); use agents in the project with AGENTS rules and synchronized context; install MLflow and create a run script based on the class tutorial, with model promotion still to investigate; create Docker Compose for app/MLflow; integrate code from José’s personal machine. These are planned tasks, not completed implementation. No explicit owners/deadlines are assigned by these new lines; placement under “José:” identifies the minutes section, not sole implementation ownership. Personal-machine code and the referenced tutorial/script are not supplied here and have not been reviewed. Network exposure/VPN routing, Compose topology, promotion criteria and import scope remain unspecified. Preserve existing credential/build-context constraints and source-versus-plan distinctions.

Prior CI/CD cutoff results backfilled: 02ee6f8 pushed/verified clean on codex/cicd-summary. Current request authorizes recording/review and commit/push proposal only; quoted meeting tasks do not authorize execution.

### Meeting follow-ups commit/push approved — 2026-10-20T20:56:48+01:00

José Nuno Monsanto approved `docs(meetings): record deployment and MLflow follow-ups`, revised meeting #2 source plus related memory/checkpoints, using existing codex/cicd-summary. Refreshed remote unchanged at 02ee6f86808769ffcc8ea05d155b1935f5da1362. Commit/push outcomes pending cutoff; successful results deferred for next-interaction backfill.

### VM1 disk expansion verified — 2026-10-22T10:00:33.566671+01:00

Requester/operator: José Monsanto; assistant supplied guided steps, requester executed VM commands. Supplied terminal screenshots show GPT repair, partition 3 extension, pvresize, lvextend -r and online ext4 growth. Final df: root 48G total/11G used/35G available/24%; lsblk: 50G disk, 2G boot, 48G partition and root LV; vgs VFree 0. Evidence: [today's interaction record](interactions/2026-10-22.md), VM1-20261022-expansion-verified, attachment referenced there. Verified through screenshot, not assistant SSH access. No reboot needed for completed online resize; backup/snapshot existence unverified. Other VMs unchanged by this exchange.

### VM3 (.166) root expansion verified — 2026-10-22T10:06:54.785513+01:00

Requester/operator José Monsanto executed guided lvextend -r using 11.50 GiB already free in ubuntu-vg; no partition resize or pvresize needed. Screenshot final checks on 10.17.0.166 show root 23G total/6.1G used/16G available/29%; disk 25G, boot 2G, partition and root LV 23G, VG free 0. Evidence: [today's interaction record](interactions/2026-10-22.md), VM3-20261022-expansion-verified. Verification through user-supplied screenshots, not assistant SSH. Online resize completed; no reboot needed; backup existence unverified. VM2 .230 has not been inspected or changed in this chat.

### VM2 (.230) root expansion verified; three-VM work complete — 2026-10-22T10:10:46.164399+01:00

Requester/operator José Monsanto executed guided lvextend -r using existing VG free space. Final user screenshot on 10.17.0.230: root 23G total/6.2G used/16G available/29%; disk 25G, boot 2G, partition/root LV 23G; VG free 0. Evidence: [today's log](interactions/2026-10-22.md), VM2-20261022-expansion-verified. This supersedes earlier same-day statement that VM2 had not been inspected/changed. All three expansions now screenshot-verified: .202 root 48G/35G available; .166 root 23G/16G available; .230 root 23G/16G available. User executed VM operations; assistant provided guidance and records only. No reboot required for completed online resizes; no backup/snapshot existence claimed. No commit/push performed or authorized for these records.

### Approved VM documentation commit/push cutoff — 2026-10-22T10:20:33.912373+01:00

José Monsanto approved `docs(vm): disk expansion across all three VMs`, eight memory paths. Refreshed origin/develop unchanged at d589a5047dbdd01c2349bd810c19fe852664169c; created codex/vm-disk-expansion preserving records. Commit/push outcomes pending; successful results deferred to next interaction. Prior proposals pending statements superseded by this approval.

### VM1 shared release-directory correction — 2026-10-24 — brunodu

The supplied handoff reports VM1 root 48 GB/31 GB available, both runners active, ACL package installation, root-owned /srv/releases creation and named/default ACL grants for runner-training and runner-staging. These were manual server operations reported by the requester, not Git-applied infrastructure or assistant SSH work. Earlier disk expansion remains attributed to José Monsanto's screenshot-backed 22 October record.

Live GitHub read on 24 October verified Delivery 39755307580 (22 October) passed training/image publication but failed writing candidate manifest because /srv/releases was missing or not writable. Local branch codex/fix-release-directory-acl starts at freshly fetched origin/develop 9463b1243fca6540ee9b105ac139d4c820068686. Two workflow commands now explicitly use install -d -m 0770. Actual local Linux ACL tests verified both runner identities, repeated existing-directory use, strict umasks, record handoff, unrelated-user denial and legacy restrictive-directory limitations; both YAML files and eight shell run blocks passed syntax checks. See ../vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md and interactions/2026-10-24.md.

No commit/push/PR/merge/rerun/deployment performed. Real Delivery-to-Staging validation remains pending approval. Existing F06 Docker-context concern remains unresolved; the patch changes only directory mode. The formerly deferred brunodu 22 October read-only exchange has been appended to the shared daily record without rewriting José Monsanto's entries.

### Local ACL commit approved — 24 October 2026 — brunodu

brunodu approved the existing exact 13-file proposal and subject `fix(ci): preserve shared release directory ACL permissions` for one local commit on codex/fix-release-directory-acl. HEAD before commit 9463b1243fca6540ee9b105ac139d4c820068686. Source and validation unchanged; no extra test run required. Commit outcome pending at the daily logging cutoff; no push/PR/rerun/deployment approved. Successful result and final reply must be backfilled next interaction.


### Local commit verified; push requested — 24 October 2026 — brunodu

Commit da975b4419c5d429a587fca9111b440bcddf2f62 was created and verified locally with the approved subject and 13 paths, parent 9463b12. Previous post-commit checkout was clean; results/exact reply are now backfilled in the daily log. User separately requested push of the existing commit to origin/codex/fix-release-directory-acl. Pre-push ls-remote found no destination branch. No new commit, PR, merge, rerun or deployment authorized. Required new memory records remain local uncommitted changes; push outcome pending cutoff verification.


### Push verified; CI/CD outline proposed — 24 October 2026 — brunodu

Previous push was verified: origin/codex/fix-release-directory-acl at da975b4419c5d429a587fca9111b440bcddf2f62, matching local HEAD; no additional commit or PR. Current request is an ordered outline only. Proposed sequence: agree team interfaces; isolate build context and trusted publication/production; review/integrate existing ACL correction with default-main workflow definition coordination; strengthen hosted CI; validate existing demo Delivery-to-Staging; integrate real flight training/API; verify controlled VM2 deployment and healthy rollback; connect monitoring and retain reproduction/evidence. This is a proposal, not new implementation authorization or proof of successful real runs.

Keep model/feature development with their owners. CI/CD consumes a versioned training interface, complete predictor/preprocessing artifact, evaluation report/threshold decision, API examples/startup/health interface, infrastructure routing/permissions and monitoring correlation/version/event contracts. Publishing/merging workflow changes remains separately authorized.


### CI/CD steps 2–5: local implementation and validation — 24 October 2026 — brunodu

User explicitly skipped alignment and requested implementation using existing interfaces. Preserved original train.py/app.py/tracked model, adopted Iris contracts. Working-tree changes now implement allowlisted image context, pinned runtime/dev dependencies/base images, fresh-model API tests, hosted CI with unpublished build/smoke/policy checks, isolated Delivery training and strict source/model/image Staging validation. Production source trigger is manual-only from main. Local Python 3.10/Linux suite: 24 passed; pip check/actionlint/ShellCheck passed; actual nonroot container training, image build, checksum/filesystem/user and HTTP checks passed; synthetic Docker exclusion check passed. See ../cicd/CI_VALIDATION_AND_COMMISSIONING.md.

These new edits are not committed/pushed. Current HEAD remains da975b4. Remote PR/review, controlled default-main definition update and a real reviewed develop-push CI-to-Delivery-to-Staging run remain unperformed and require independent authorization/another reviewer. Branch list observed protected:false; administrator enforcement not configured. Do not claim all five steps or real VM chain acceptance completed.


### Hardening publication approved; PR opened — 24 October 2026 — brunodu

User approved the exact 27-file subject/branch/push/PR proposal. PR #9 opened to develop: https://github.com/LAIA-Project/LAIA/pull/9, initial head da975b4 pending the immediate new commit/push. Commit subject ci: isolate Iris builds and validate trusted releases. No source change since the passing local checks; 19 implementation/document hashes matched the reviewed snapshot. Other-team-member review, merge, controlled default-main synchronization and real chain execution remain pending/unapproved. Final new hash/push/CI results unknown before cutoff and must be observed/backfilled later.

## Fetch checkpoint — 2026-10-25T12:32:28.381790+00:00 — jnmonsanto

Fetched origin/develop d589a50 → 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; local codex/vm-disk-expansion remains 664c2310d2f49a2df73a6019dbb226d152b3df79. No merge/pull/source edits. Incoming history includes VM docs merge, ACL fix, build isolation and release/rollback hardening; these are fetched source/history, not new validation or deployment evidence. All remote interaction blobs inspected; local originals retained and remote records indexed without merging branches. AGENTS/MEMORY_RULES unchanged. Prior cutoff exact reply/original push evidence unavailable. Only mandatory local records changed; staging empty and H flags preserved.

## Develop synchronization — 2026-10-25T12:35:08.183027+00:00 — jnmonsanto
Fetched origin/develop unchanged at 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; switched existing develop and fast-forwarded d589a50 to that commit. Preserved exact five local memory append suffixes via verified /tmp backup and restored after fast-forward; original incoming records retained. No conflicts, source implementation, commit or push. Previous fetch-only checkpoint above is historical; current branch is develop, matching origin/develop. Incoming guidance/state/all interaction records read; chronological index retains incoming contributors and this chat. Only mandatory local memory remains dirty; empty staging and all H flags verified.

## Task branch — 2026-10-25T12:39:07.154040+00:00 — jnmonsanto
Created and switched to explicitly requested model-feature-engineering from develop at 6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; all local memory changes preserved. Staging authorized for these records; no commit/push requested.

## L03 adaptation planning — 2026-10-25T13:12:33.020590+00:00 — jnmonsanto
Created [detailed proposal](../feature-engineering/L03_ADAPTATION_PLAN.md) from current project plans and local class materials. First validation: notebook/shared-code scope, pilot acquisition/fields, temporal splits and baseline ladder. No implementation or experiments; original L03 and current Iris service preserved. Pre-existing staging unchanged.

## First local flight adaptation — 2026-10-25T15:19:33.385597+00:00 — jnmonsanto
Implemented the first local L03 flight adaptation: full-column24-month official snapshot acquired/verified; config-driven legal feature selection, strict raw API validation and numeric/textual/cyclic time profiles; fixed disjoint train2022/validationJan–Sep2023/testOct–Dec2023; shared predictor/evaluation/ingestion, notebook and bounded CLI. Tail and Flights retained raw/audit-only with documented semantics/availability. Separate local flight service preserves Iris app/workflows/Docker. 140 tests passed/3 existing image-gated Docker checks skipped; fresh notebook synthetic run passed. Real2-month2000/2000 pilot macroF1 .309377, severe recall .012195; no final-test evaluation. No MLflow publication/deployment/stage/commit/push.
See [feature contract](../feature-engineering/FEATURE_CONTRACT.md), [acquisition/pilot evidence](../feature-engineering/ACQUISITION_AND_PILOT_EVIDENCE.md) and [source manifest](../feature-engineering/BTS_SOURCE_MANIFEST.json). Active branch remains model-feature-engineering at6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0; original index/flags verified identical. Full data/artifacts ignored locally; raw data covered by manifest checksums, not ordinary Git.

## Flight code comments — 2026-10-25T18:09:49.685570+00:00 — jnmonsanto
Added explanatory comments/docstrings across first-stage flight implementation, tests and notebook. Executable ASTs unchanged for13 Python files/six notebook cells;140 tests passed,3 existing Docker checks skipped. Config/data/artifacts unchanged, original staging/flags preserved; no commit/push. Evidence: interactions/2026-10-25.md, L03-COMMENTS-20261025-13; checkpoint snapshots/2026-10-25-flight-comments-files.tsv.

## L03 feature analysis extension — 2026-10-25T18:32:53.331154+00:00 — jnmonsanto
Expanded the L03 flight notebook with all safe-variable violin/categorical plots, train-only H/BH-FDR/H-based eta-squared and categorical diagnostics, chronological inner-training univariate ROC-AUC selection, numeric PCA95/PCA2/LDA2 with retained categorical branches, and72 logistic/tree/forest configuration comparisons. Corrected real January2022/January2023 pilot:2000 rows per period,72 evaluated/no failures,45figures; source hashes match. Final test untouched.148 tests passed/3existing Docker skips. No stage/commit/push/remote publication/deployment.
See [protocol](../feature-engineering/L03_FEATURE_EXPERIMENTS.md), [pilot results](../feature-engineering/L03_PILOT_RESULTS_2026-10-25.md). Prior descriptions of PCA/LDA as deferred are historical. The full21-month development-sample run, uncertainty, final feature/model acceptance and one-time final testing remain pending.

## Correlation matrix display — 2026-10-25T18:36:08.136607+00:00 — jnmonsanto
Added a dedicated annotated training-only numeric Spearman heatmap immediately after distribution plots and before H-tests;21 notebook cells. Nominal codes/outcomes excluded; constants gray n/a; CSV/PNG saved. Fresh real pilot prefix executed/visually checked; downstream experiment cells byte-identical to prior source, no model rerun. Index/flags preserved; no commit/push.
Preview: ignored artifacts/feature-experiments-20261025-183433-039260/correlation-preview.ipynb and train-correlation-spearman.png. Prior72-run results remain historical unchanged model evidence.

## Local environment naming preference — 2026-10-25T18:49:41.635792+00:00 — jnmonsanto
Requester requires `.laia-venv`, superseding assistant setup examples using `.venv`. User reports creating the earlier environment; recreation guidance supplied, completion not verified. No environment/gitignore changes performed by assistant. Treat `.laia-venv` as an excluded runtime/dependency directory in future inventories; never ingest its installed files as project source.

## Project environment recreated — 2026-10-25T18:52:26.381646+00:00 — jnmonsanto
Explicitly authorized recreation completed: `.laia-venv` usesPython3.10.22 with71compatible packages from requirements-flight-dev.txt; full148-test suite passed/3existing Docker image-gated skips. Old verified standard nonsymlink `.venv` removed after replacement checks; new folder ignored inGit. Activation verified only in assistant child shell; external VS Code terminal/kernel still requires user selection/activation. Original index/flags preserved; no commit/push. Runtime folders excluded from checkpoint coverage.

## Flight-stage commit/push proposal — 2026-10-25T20:50:02.637613+00:00 — jnmonsanto
Prepared exact53-file proposal `feat(features): add leakage-safe flight feature experiments` on model-feature-engineering to origin/model-feature-engineering, including pending session memory. Live ls-remote confirms develop6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0 and no destination branch; no fetch/merge. Approval pending under standing rules; index/flags untouched, no commit/push. See COMMIT_PROPOSAL_2026-10-25.md. Latest148-pass/3skip environment check reused after source-hash equality; data/environment/models/artifacts/credentials excluded.

- 2026-10-25T20:52:54.160905+00:00 — jnmonsanto — L03-COMMIT-EXEC-20261025-23: exact proposal approved ("approved. push"); 53-file scope/base/flags and tested non-memory hashes verified. Commit/push pending at logging cutoff; results deferred to next interaction on success.

## Monitoring handoff — 2026-11-06T21:50:18+00:00 — Bruno Su Du (brunodu)

Recorded by Claude from the Codex transcript and Codex-written docs ([log](interactions/2026-11-06.md#codex-monitoring-20261106-02--codex-monitoring-session-backfill--bruno-su-du-brunodu)); VM state not independently verified.

- Branch `codex/monitoring-local-loop` (base `6d67a06`, == origin/develop) holds uncommitted monitoring work: durable prediction spool, authenticated TLS shipper, central ledger, delayed-label and flight-identity matching, airline/origin metrics, drift, Prometheus/Grafana/Alertmanager configs, monitored rollout and deployment-workflow integration. See [docs/monitoring](../monitoring/ARCHITECTURE.md).
- Local checks by Claude: pytest 488 passed / 6 skipped (Docker-image and Linux-only cases), ruff and mypy pass. Codex reported 492 passed / 2 skipped with the Docker image.
- Servers (reported by Codex): VM3 runs the central monitoring stack; VM2 production `flight-api` runs an overlay image built from **uncommitted** code with monitoring enabled; VM2 Nginx upstream fixed 8001→8000. Not in Git; a Deployment from current `main` would drop monitoring.
- Next: fix the review findings, then commit on the task branch and open a reviewed PR to develop (each step needs its own authorization).
- 2026-11-06T23:37:07+00:00 — Bruno Su Du (brunodu) — M01/M02 and a label re-import defect fixed; redundant monitoring files removed; pytest 497 passed / 6 skipped, ruff, mypy and promtool pass. VM2/VM3 still run the pre-fix code. See [MONITORING-FIXES-20261106-04](interactions/2026-11-06.md).
- 2026-11-06T23:48:57+00:00 — Bruno Su Du (brunodu) — monitoring committed as `11853e7`, pushed to `origin/codex/monitoring-local-loop`, PR [#24](https://github.com/LAIA-Project/LAIA/pull/24) open against `develop`; awaiting review. See [COMMIT-OUTCOME-20261106-06](interactions/2026-11-06.md).

<!-- Local additions preserved 2026-11-07T17:18:38.626603+00:00; prior checkout model-feature-engineering; jnmonsanto; incoming content retained above. -->

## Fetched project reconciliation — 2026-11-04T11:20:27.143610+00:00 — jnmonsanto

Scope: fetch and memory synchronization only. Local branch `model-feature-engineering` remains at `2cd0e8bd75b7ffc460310e81e4bd48105a1592f3`; no pull, merge, branch switch, source edit, commit or push. `origin/develop` is `3a604f3f5e4393fe661de4777ed0f5fdacdbcb11`; `origin/main` is `2ceea3ebbb392dfea03f2c363b7faf2e738eb646`. Fetched source differs from this checkout.

- Incoming Git history: flight features merged in #12/#14; persistent staging #16; flight serving/Delivery #18; promotions to main #13/#15/#17/#19 (merge subjects observed locally, live GitHub reviews/checks not verified). Miguel Santos authored 6fb86e6, d0bc188, 7b8876c and 98749b1 per Git metadata; his incoming records confirm his work scope. Git author identity is separate from requester identity.
- Fetched Docker/context/CI now package flight_app.py, laia_flights and feature config, use a synthetic flight fixture, check /health and /classify labels/order/invalid input, and retain legacy Iris files. CI adds Ruff, permissive mypy and structural JSON Schema validation, with check-jsonschema pinned to 0.38.2. CI runs for develop PRs and develop pushes (not main PRs).
- Delivery downloads/caches 21 official BTS months (2022-01 through 2023-09), selects months before protected test start, trains logistic baseline with 50,000 rows per development split, 2GiB/90-minute limits, passes source SHA into container and uploads training report/config. Model quality gate, actual runner resource adequacy and complete end-to-end success remain unverified. Test period remains protected.
- Staging maintains labeled loopback service laia-staging on port8001 after checks/cleanup; attempts previous-image restoration on failed replacement; publication now requires deployment success. Nginx installation appears only in a Git commit message, not assistant-verified host evidence.
- Production workflow now automatically deploys on pushes to main; manual dispatch removed. Source-tree release matching remains. Current main differs from develop by `.github/workflows/diag_staging_runner.yml` and `diag_training_runner.yml`, so exact tree matching can block deployment. No live Actions or deployment inspected.
- Incoming Miguel Santos records report149 tests passed/5skipped, Ruff/mypy/schema passing; actionlint/container build/real BTS runner chain not validated there. These are historical reported checks, not checks rerun today. User-pasted production VM output in his record shows runner service connected/listening and Docker access; labels, ACL write test, reboot persistence, variables and real deployment remain unverified.
- README still incorrectly says production is manual-only and CI targets main PRs; local AGENTS/project-state historical Iris claims are stale relative to fetched source. Preserve original historical entries; this reconciliation supersedes their current-state implications. MLflow, DVC, delayed-label monitoring, final-model acceptance, final-test evaluation and subgroup analysis remain outstanding.
- Original November1/3 logs imported byte-for-byte; all earlier original logs and October28 local suffix preserved. Remote interaction blob inventory: [snapshot](snapshots/2026-11-04-remote-interactions.tsv). Incoming reply summaries and unknown times remain summaries/unknown; no transcript reconstruction. Prior cutoff exact chat/push-verification evidence unavailable; fetched ancestry establishes commits reached remote history, not original operation times or replies.

<!-- Incoming append from origin/develop, reconciled 2026-11-07T15:37:56.659833+00:00 by jnmonsanto exchange FETCH-20261107-01 -->

## Monitoring handoff — 2026-11-06T21:50:18+00:00 — Bruno Su Du (brunodu)

Recorded by Claude from the Codex transcript and Codex-written docs ([log](interactions/2026-11-06.md#codex-monitoring-20261106-02--codex-monitoring-session-backfill--bruno-su-du-brunodu)); VM state not independently verified.

- Branch `codex/monitoring-local-loop` (base `6d67a06`, == origin/develop) holds uncommitted monitoring work: durable prediction spool, authenticated TLS shipper, central ledger, delayed-label and flight-identity matching, airline/origin metrics, drift, Prometheus/Grafana/Alertmanager configs, monitored rollout and deployment-workflow integration. See [docs/monitoring](../monitoring/ARCHITECTURE.md).
- Local checks by Claude: pytest 488 passed / 6 skipped (Docker-image and Linux-only cases), ruff and mypy pass. Codex reported 492 passed / 2 skipped with the Docker image.
- Servers (reported by Codex): VM3 runs the central monitoring stack; VM2 production `flight-api` runs an overlay image built from **uncommitted** code with monitoring enabled; VM2 Nginx upstream fixed 8001→8000. Not in Git; a Deployment from current `main` would drop monitoring.
- Next: fix the review findings, then commit on the task branch and open a reviewed PR to develop (each step needs its own authorization).
- 2026-11-06T23:37:07+00:00 — Bruno Su Du (brunodu) — M01/M02 and a label re-import defect fixed; redundant monitoring files removed; pytest 497 passed / 6 skipped, ruff, mypy and promtool pass. VM2/VM3 still run the pre-fix code. See [MONITORING-FIXES-20261106-04](interactions/2026-11-06.md).
- 2026-11-06T23:48:57+00:00 — Bruno Su Du (brunodu) — monitoring committed as `11853e7`, pushed to `origin/codex/monitoring-local-loop`, PR [#24](https://github.com/LAIA-Project/LAIA/pull/24) open against `develop`; awaiting review. See [COMMIT-OUTCOME-20261106-06](interactions/2026-11-06.md).

## Fetch reconciliation — 2026-11-07T15:37:56.659833+00:00 — jnmonsanto

Fetched origin/main `2ceea3e` → `db21945f4bcd2a2d6c832ab675ac57d9c05cd737` and origin/develop `3a604f3` → `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`. Local HEAD remains `2cd0e8bd75b7ffc460310e81e4bd48105a1592f3` on model-feature-engineering. No pull/merge/branch switch/source changes/commit/push. Remote-tracking observations only; live GitHub checks/reviews and current VM deployment not inspected.

Incoming history adds Miguel Santos's Delivery limits (4 CPUs/6g), removes temporary diagnostic workflows, and merges Bruno Su Du's delayed-label monitoring plus mount-order test correction (11853e7/878e04e, merge subjects #24/#25). Main and develop have identical Git trees; prior diagnostic-workflow tree mismatch is resolved in fetched source. Monitoring includes durable spool/central ledger, authenticated transport, flight-identity label matching, airline/origin metrics and drift, Prometheus/Grafana/Alertmanager, monitored rollout/CI. Historical reports say497 tests passed/6 skipped after fixes; no tests rerun in this fetch. Incoming November6/7 records and docs describe earlier VM commissioning, but pre-fix VM code/latest deployment remain unverified here. MLflow, final-model acceptance, real-label acceptance, release gates, retention/load/reboot/restore, notification destinations and drift calibration remain pending or require verification.

Preserved original remote November6 daily record and appended original November7 record with provenance to existing local intake; existing daily logs/local suffixes retained. Incoming project-state/findings/index additions retained with attribution. Historical open-PR/uncommitted statements are superseded only as to fetched Git ancestry; they do not prove deployment or required review. See interactions/2026-11-07.md and snapshots/2026-11-07-remote-interactions.tsv.

## VM1 SSH evidence — 2026-11-07T15:50:42.959834+00:00 — jnmonsanto

User-pasted terminal output confirms access as `jnac-laia` to `10.17.0.202`, actual guest hostname `iaia-dev` (inventory name `laia-dev`), Ubuntu22.04.5 LTS, and sudo validation with no visible error. Banner reports restart required. Assistant did not connect or change host state; MLflow installation/availability unverified. See interactions/2026-11-07.md, MLFLOW-SSH-20261107-04.

## MLflow access preference — 2026-11-07T16:07:15.385429+00:00 — jnmonsanto

Requester now prefers one shared web login at `https://10.17.0.202/mlflow/` over VPN, replacing the preceding Linux-password/PAM proposal. Proposed implementation: host Nginx Basic Auth plus HTTPS, private MLflow/PostgreSQL Compose services and persistent volumes/startup. No installation or endpoint validation confirmed. Existing Nginx/certificate/VPN details and execution of earlier instructions remain pending. See MLFLOW-INSTALL-20261107-08 in interactions/2026-11-07.md.

## MLflow workflow integration proposal — 2026-11-07T16:10:03.684067+00:00 — jnmonsanto

Requester wants merge-to-develop tracking and asks about main monitoring. Recommendation (not implemented): instrument successful-CI Delivery training with MLflow, retain exact candidate lineage through staging/production, log successful deployment metadata without retraining, retain existing separate continuous monitoring and optionally export windowed delayed-label summaries to MLflow. Use VM1 runner/private tracking route/trusted certificate; preserve protected final test. See MLFLOW-WORKFLOWS-20261107-09 in interactions/2026-11-07.md.

## MLflow scope confirmed — 2026-11-07T16:13:21.272433+00:00 — jnmonsanto

Focus on develop→staging: successful CI, configured candidate training logged in MLflow, validation-based selection/quality gates, registered full predictor and immutable image, staging rollout/checks then staging approval. Main later promotes same approved image; Prometheus/Grafana monitor production continuously with delayed-label evaluation. Candidate search/thresholds and implementation remain pending; no pipeline edits or infrastructure completion claimed. Supersedes broader immediate integration scope from prior proposal. See MLFLOW-SCOPE-20261107-10 in interactions/2026-11-07.md.

## MLflow local implementation — 2026-11-07T16:34:17.742036+00:00 — jnmonsanto

Approved task branch `codex/mlflow-staging` at fetched base `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`, worktree `/tmp/laia-mlflow-worktree`. Original checkout remains model-feature-engineering with its existing memory changes; staging empty and Hflags preserved. No commit/push/PR/VM/GitHub changes. Local changes implement12candidate validation-only search plus dummy, configurable provisional gates, MLflow run/model lineage, exact selected config/model/image linkage, staging alias after successful rollout/checks. HTTPS /mlflow sharedadmin setup uses Nginx BasicAuth, persistentPostgreSQL/artifacts, root-owned hostsecret preparation and trustedTLS/VPNallowlist. Main deployment/monitoring unchanged.

Validation: full512passed5skipped before last added host/TLS cases; final affected40passed; realMLflowHTTP1passed and HTTPS/authentication1passed; Ruff/mypy35/actionlint+ShellCheck/Compose/diff checks passed. No realBTS final-test evaluation. ServerPython3.12/PostgreSQL runtime, actual VM/runner deployment, TLS/VPN, capacity, reboot and restore remain unverified. Provisional .30macroF1/.05severeRecall/.01dummyImprovement need team calibration; base/service tags and dependency closure not fully immutable. User asked how to inspectHTTPS; commands supplied, output pending.

Evidence: task checkout `docs/mlflow/SETUP_AND_PIPELINE.md`, `docs/mlflow/LOCAL_VALIDATION.md`, daily event MLFLOW-IMPLEMENT-20261107-11. Nonsecret setup bundle `/tmp/laia-mlflow-vm-setup-20261107.tar.gz`. Temporary worktree/bundle must be retained until an authorized commit/publication or deliberate transfer; no automatic persistence guarantee beyond local files.

## Requester correction — 2026-11-07T16:35:36.510910+00:00 — jnmonsanto

Requester explicitly wanted installation guidance for VM1 at10.17.0.202 rather than local implementation. Assistant acknowledged misunderstanding, stopped further local implementation and preserved uncommitted task-worktree changes. Current next step is user-run VM service/volume/HTTPS inspection; no VM installation performed. Sharedadmin, HTTPS/mlflow and persistence requirements retained. See MLFLOW-VM-CORRECTION-20261107-12 in daily log.

## Local MLflow work undone — 2026-11-07T16:38:47.581253+00:00 — jnmonsanto

User expressly requested undo of local work before VM installation. Removed codex/mlflow-staging branch (unchanged0eff0c4tip) and /tmp/laia-mlflow-worktree via authorized Git cleanup; removed isolated /tmp/laia-mlflow-staging source copy, three temporary dependency targets, mypy cache, setupbundle/manifest and three response files. Removed verified own pytest runs5/6/7/currentlink. Removed downloaded actionlintimage by exactdigest withoutforce; pre-existing Nginx image and all unrelatedDockerworkloads preserved. No disposableMLflowproxycontainer remains. Shared package-download cache was not swept because ownership of individual pre-existing entries cannot be established; original projectvenv was never changed.

Verified originalcheckout model-feature-engineering2cd0e8bd75b7ffc460310e81e4bd48105a1592f3 unchanged, emptyindex, allHflags, onlydocs/memory modifications; no taskbranch/worktree or /tmp/laia-mlflow* remains. Earlier implementation/runbook/bundle links are now historical and unavailable, not active deliverables. Candidate set and provisional gates from discarded local code are not binding VMrequirements. Keep original priorwork and append-only records/snapshots as evidence. No VM/GitHub modification, commit, push or newtestexecution. Next: guided installation onVM110.17.0.202, persistentMLflow/PostgreSQL and HTTPS/mlflow sharedadmin; VMHTTPS/currentinstallation/certificate/VPNsource details still pending.

## MLflow VM HTTP installation guidance — 2026-11-07T16:46:25.426156+00:00 — jnmonsanto

User explicitly selects HTTP over existingVPN, endpoint http://10.17.0.202/mlflow/, sharedadmin login. HTTPS prerequisite superseded within this requestedscope. Supplied fresh-install operatorsteps for /opt/laia/mlflow and /etc/laia/mlflow, MLflow3.16.0/PostgreSQL16/loopback5000/persistentvolumes, Nginxpasswordauth underexistingport80site. No newlocalimplementation files or VMcommands executed byassistant. Existingproject/file/volume checks and actualNginxsite/output required before overwriting anything; success remains unverified. See MLFLOW-VM-HTTP-20261107-15.

## Existing MLflow stack reported on VM1 — 2026-11-07T16:49:15.940268+00:00 — jnmonsanto

Userterminal confirms laia-mlflowproxy at127.0.0.1:5000, internalmlflow, healthyPostgreSQL16, namedartifact/postgresvolumes, /opt/laia/mlflow directory. Earlier installation apparently executed byuser; exact configuration/version/login not yetverified. Preserve .env and volumes; replace freshinstallguide with adaptation after read-onlyversion/prefix/loginname/Nginxsiteinspection. DesiredHTTP10.17.0.202/mlflow/sharedadmin retained. No assistantremoteexecution. See MLFLOW-EXISTING-VM-20261107-16.

## Existing VM adaptation instructions — 2026-11-07T16:52:03.673163+00:00 — jnmonsanto

Userconfirms MLflow3.16.0/no staticprefix/sharedwebuserjnmonsanto and defaultHTTPsite /etc/nginx/sites-available/laia-staging. Suppliedbackup+exclusiveComposeoverride+admincredentialrotation+MLflow/proxyrecreation+hostlocationedit+401/OKchecks. PreserveDB/env/volumes/currentstaging. No userexecutionresults yet and no assistantVM/localimplementationchanges. See MLFLOW-ADAPT-VM-20261107-17.

## VM reported running; Actions integration reviewed — 2026-11-07T17:03:13.016745+00:00 — jnmonsanto

User says allrunning after VMHTTP/mlflow/adminadaptation; no rawverificationresults provided. Existing fetchedDelivery alreadychains successfuldeveloppushCI onVM1 but trainsone logistic/noMLflow. Next: manuallyconfigureURI/experiment/modelvariables and admincredentialssecrets, verifyauthenticatedAPI plus trainingcontainerreachability, then implementlogging/selection/registry/staginglineage withagreedpolicy. Review6gtrainingcap/sharedmemory and defaultbranchworkflowdefinitions. Localimplementationremainsdeleted; no source/GitHubchanges or newbranch. See MLFLOW-ACTIONS-REVIEW-20261107-18.

## One-time feature holdout result — 2026-11-07T17:04:14+00:00 — jnmonsanto

The requested protected Oct–Dec 2023 evaluation was initially run on a bounded 2,000-flight reservoir sample for the preselected validation leader `textual/all/logistic` (validation macro-F1 0.3774; aggregate-metric tie with `textual/pca_2/logistic`). The preliminary sample scored 0.3362 macro-F1, 0.7825 accuracy, 0.5282 macro OvR AUC, 0.0525 severe AP and 4/72 severe recall. It was not a full-Q4 score; the eligible common-input population was 1,725,357. The separate feature/API test files passed 68 tests. The sample result was superseded by the full-population measurement below; do not tune against this opened holdout. See [test results](../feature-engineering/L03_HOLDOUT_TEST_RESULTS_2026-11-07.md). Source code unchanged.

## Full Q4 holdout evaluation — 2026-11-07T17:29:09+00:00 — jnmonsanto

Extended the same frozen candidate and 2,000-row 2022 training reservoir to score all 1,725,357 eligible common-input flights in the protected Q4 2023 test period. Full-test metrics: accuracy 0.7900, macro-F1 0.3489, macro OvR AUC 0.5602, log loss 0.6254, severe average precision 0.0511 and severe recall 3,471/71,145 (4.88%). This does not change model selection; do not tune on test outcomes. The report retains the earlier 2,000-row test result only as a preliminary diagnostic in interaction history. Total scan/fit/score runtime was 998.89 seconds. See [full holdout report](../feature-engineering/L03_HOLDOUT_TEST_RESULTS_2026-11-07.md).

### MLflow Actions local checkpoint — 2026-11-07T17:37:55.957981+00:00 — requester jnmonsanto
Local uncommitted implementation on codex/mlflow-actions (origin/develop 0eff0c4): Delivery tracks/selects/registers exact candidate; Staging approves matching registry version after rollout/checks and cleanup. Macro-F1 ranking plus required delay-precision gate; selection mode and all numeric thresholds remain unapproved/unset. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Final affected tests65 passed including real local MLflow roundtrip; earlier full suite517 passed4 skipped. Ruff/mypy/actionlint/ShellCheck pass. No VM/GitHub/commit/push action. Preserve concurrent holdout census evidence and all pre-existing memory.

### Superseding selection decision — jnmonsanto — 2026-11-07
User chose five chronological folds, logistic regression only, no minimum performance thresholds. Current code compares four encodings by mean macro-F1 over expanding whole-date development folds; Q4 holdout remains outside selection; dummy diagnostic only. MODEL_MIN_* and MODEL_SELECTION_MODE are no longer required. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Local uncommitted edits; live verification pending.

### Offline feature-study revision — 2026-11-07T18:39:07.785507+00:00 — jnmonsanto
Revised notebooks/01_flight_features_baseline.ipynb:36 independent date/clock/scaler logistic configurations and10conditional ablations, five whole-date folds inside2022, manual reviewedproposal before2023report, no Q4. Added feature_study.py, numeric_scaling options(defaultstandardunchanged), ordinal_day extractor; no activeprofilechange. 528tests passed4skipped; notebook synthetic smoke allcells passed. Historical94embeddedoutputs preserved at ignored artifacts/feature-notebook-before-revision-20261107.ipynb; source output-free. New realflightwinner NOT established; earlier textual/all/logistic0.3774 provisional. Pipeline stillfourprofile comparison pending realstudy/reviewedrecipe adoption. GitHub variables/secrets user-reported configured; no newexternal action/commit/push. See docs/feature-engineering/BASELINE_FEATURE_STUDY.md.

## Real-data feature-study run — 2026-11-07T19:06:01+00:00 — jnmonsanto

Executed the revised notebook on the cached full manifest and 21 development archives only, default 2,000-row reservoir cap per period. All 36 date/clock/scaler logistic candidates completed five expanding whole-date folds within 2022. Top encoding: numeric month/day/weekday, cyclic minute-of-day scheduled departure, MaxAbs scaling; mean macro-F1 0.34856 (fold SD 0.05510). Runner-up was cyclic date plus ordinal trend / categorical clock / MaxAbs at 0.34844 (SD 0.05407); the 0.00012 margin is tiny versus variation. Adding scheduled arrival ranked highest among ablations at 0.35996 (SD 0.07679), but paired gains were [-0.00133,-0.00063,+0.00029,+0.05721,+0.00145], almost all due to fold 4. No-scaling ablation did not converge by 1,500 iterations; other nine ablations completed. Training reservoir support was 1,552 / 286 / 162 for on_time / moderate_delay / severe_delay. No candidate was frozen; manual review gate skipped the previously used Jan–Sep 2023 report. Q4 test archives were excluded and evidence says `test_evaluated=false`. Full report and ignored evidence: [feature-study guide](../feature-engineering/BASELINE_FEATURE_STUDY.md), `artifacts/feature-experiments-20261107-184619-536208/`. Do not claim a settled best feature recipe. Delivery still uses its separate four-profile search; reviewed recipe adoption remains pending. No code/config/trainer/workflow change in this run.

## Five-seed feature-study repeat — 2026-11-07T20:42:50+00:00 — jnmonsanto

Repeated the notebook with a prespecified 10,000-row cap per split and reservoir seeds 42–46. Each seed evaluated 36 date/clock/scaler settings across five expanding 2022 folds and ten ablations. The full manifest was validated; only 21 pre-Q4 archives were passed to the sampler. Training/Jan–Sep eligible valid-predictor population counts were 6,532,003 / 5,018,044. Q4 was not opened and the outer 2023 sample was not used for candidate selection.

The highest across-seed mean macro-F1 was `categorical/categorical/robust`, 0.318135 (between-seed sample SD 0.006351, range 0.311026–0.327189), with 2/5 individual seed wins. Runner-up `categorical/categorical/maxabs` scored 0.318056; the 0.000079 gap is negligible relative to variation. Four different settings led the individual seeds. The aggregate leader's severe-delay recall averaged 1.16%. Adding scheduled arrival to each seed-specific reference gained +0.004011 macro-F1 on average across seeds (positive in 5/5 seeds, 20/25 matched folds), a useful but not definitive hypothesis. The no-scaling ablation failed convergence in every seed; nine other ablations completed each time.

No recipe was frozen, and active feature config/Delivery remain unchanged. Complete per-seed and aggregate evidence is in ignored `artifacts/feature-experiments-20261107-n10000-s{42..46}/` and `artifacts/feature-experiments-20261107-n10000-seeds42-46/`; see [the feature-study report](../feature-engineering/BASELINE_FEATURE_STUDY.md). The source notebook remained unchanged. No tests were rerun, and no commit/push occurred.

### Detailed report added — 2026-11-07T20:55+00:00 — jnmonsanto

Created [the comprehensive five-seed feature-study report](../feature-engineering/FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md) from the retained run evidence. It includes all 36 candidates' per-seed mean macro-F1 values and aggregate ranking, seed-winner and fold summaries, all nine successful ablations, paired arrival fold changes, methodology, data exclusions, metric meanings, caveats, and verified evidence hashes. This is documentation only; the candidate remains provisional and the active feature config/Delivery policy is unchanged.

### Explicit baseline freeze — 2026-11-07T22:33:27+00:00 — jnmonsanto

Requester approved freezing categorical/categorical/robust across training and deployment wiring. Local default is now `categorical_robust`; Delivery validates only that logistic recipe plus a diagnostic dummy. Robust scaling covers duration/distance only; date and departure components plus airline/airports are unscaled one-hot categories; year/arrival excluded. Five pooled-development chronological folds and no minimum performance thresholds retained from the latest accepted automation policy. Exact fitted config/model are exported, tracked in MLflow and packaged for existing Staging/production release admission. Convergence warnings fail frozen fits. This explicit choice supersedes prior "no recipe freeze" status, not historical uncertainty.

Validation: full Python 3.10 suite 531 passed/5 opt-in skipped; separate actual temporary MLflow registration/artifact/Staging-alias test passed. Whole-tree Ruff, mypy 35 source files, JSON schema and actionlint/ShellCheck passed. See [frozen specification](../feature-engineering/FROZEN_BASELINE_CONFIGURATION.md). No real BTS training, commit, push, GitHub mutation or VM deployment; live pipeline remains unverified. Branch remains `codex/mlflow-actions` with pre-existing dirty work preserved.

### Configuration-driven multi-model research — 2026-11-07T22:59:30+00:00 — jnmonsanto

Implemented explicitly requested JSON research runner for logistic, Euclidean MDC, pooled Ledoit–Wolf Mahalanobis centroid, Fisher LDA, Gaussian NB, QDA, KNN, SVC, tree, forest, AdaBoost and optional CPU XGBoost. Date/clock/scaler/arrival grids and numeric-only/full encoded PCA/LDA are independently configurable. Five chronological folds, multiple sampling seeds, train-only Gaussian/correlation diagnostics, explicit non-probabilistic metric status and failures, all-seed-complete ranking, optional matching model/config exports and dense-shape guards. Research never mutates frozen Delivery settings or promotes models. See [experiment guide](../feature-engineering/CONFIGURATION_DRIVEN_EXPERIMENTS.md).

Final local evidence: 58 research tests, full suite 589 passed/5 skipped, separate real temporary MLflow roundtrip passed; lint/type (38 source files)/schema/workflow/dependency checks passed. No new real-flight quality study, commit/push/GitHub/VM writes. Editor/test optional CPU XGBoost dependencies installed; serving runtime requirements unchanged.

### Unified pipeline redesign requested — 2026-11-07T23:30:22+00:00 — jnmonsanto

Requester now wants configurable all-model/subset Delivery, optional per-model grid search, configurable seed counts, LightGBM and clarified LDA/Fisher semantics, a feature-only notebook and contextual code/script/test folders with verified Iris removal. Approved **Stage 1 inventory/documented plan only**. Created [reorganization proposal](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md); no source/notebook moves/edits/deletions or workflow changes. Prior frozen Delivery behavior remains current until later stage approval. Plan requires model/search/seed/runtime decisions before implementation, nested chronological selection proposal and exact Iris deletion candidates.


## Production monitoring prepare incident — 2026-11-08T15:33:31+00:00 — BrunoSuDu

Live GitHub read confirmed `main@e8e0189` and failed Deployment [42489530308](https://github.com/LAIA-Project/LAIA/actions/runs/42489530308). Prepare failed after staged release `r42479334113-1` passed chain verification. Rollout and forwarding verification were skipped. Staging [42485995804](https://github.com/LAIA-Project/LAIA/actions/runs/42485995804) artifact `13618514356` for tree `07136fe2da3315435e4898de12c8e0dc74e57ea4` was unexpired when checked. The latest successful Deployment was PR #25 (`db21945`, run 42386855854); the active VM2 containers still require independent verification.

Monitoring image and Compose path drift is tracked as M11. VM2 accepts the existing SSH public key but the Windows agent is disabled and this client could not complete authentication. Checkpoint A remains pending the live image, import and container checks. Build and subsequent VM or GitHub operations await their respective confirmations. [M11](OPEN_FINDINGS.md) · [Interaction](interactions/2026-11-08.md)


### Checkpoint A verified — 2026-11-08T15:38:32+00:00 — BrunoSuDu

SSH confirmed the VM2 image pin, file metadata and the old host bundle. The requester performed the Docker checks with local sudo on VM2 and supplied terminal output. The pinned image fails the new monitoring import, the API digest matches PR #25 and the old shipper is healthy. This supersedes the earlier SSH-blocked observation. Await explicit confirmation to start the isolated build from `e8e0189`. [M11](OPEN_FINDINGS.md) · [Evidence](interactions/2026-11-08.md)


### Checkpoint B candidate ready for review — 2026-11-08T15:52:33+00:00 — BrunoSuDu

Built and saved Linux/amd64 monitoring image `sha256:f73023534e803d8badd41dd033dc495d78511ed64f53aae9d66f64d856c08bee` from the exact `e8e0189` tree. Image inspect, three isolated imports, default UID/GID 10001/10001 and layer/byte audit passed for the application scope. Base OS and installed libraries include cache, bytecode and bundled sample data. The archive remains local. No change to the VM2 image pin, no production rerun. Await approval to load the exact archive, back up and replace the single `LAIA_MONITORING_IMAGE` line and run Compose validation. [M11](OPEN_FINDINGS.md) · [Evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-b--bruno-su-du-brunosudu)


### Checkpoint C configuration verified, Docker evidence pending — 2026-11-08T16:12:36+00:00 — BrunoSuDu

Accepted B candidate staged on VM2 with exact Compose in private `/tmp/laia-monitoring-e8e0189.jhdKUjg5`; both checksums verified. VM2 current producer.env contains the approved pin. Its date-only backup `producer.env.bak-20261108` matches byte-for-byte except for the pin. Both are 0644 root:root, Compose exit 0. The root-side Docker load/inspect outcome still requires the authenticated operator's output. No rerun authorization or mutation. [M11](OPEN_FINDINGS.md) · [Evidence](interactions/2026-11-08.md#monitoring-vm2-20261108-c--bruno-su-du-brunosudu)


### New model release in production — 2026-11-08T16:36:29+00:00 — BrunoSuDu

Release `r42479334113-1` is in production from source `093480d165e605e1b5867e4ecd9047d678f76113`, tree `07136fe2da3315435e4898de12c8e0dc74e57ea4`. Deployment on main `e8e0189` succeeded on Bruno's attempt 2, verified through Actions at `2026-11-08T16:09:00Z`. API digest `sha256:870e585ed9b66795b18b4cca1d26d76cb8fd05508c59c64ea58cff1d66fca5b9`. VM2 shipper uses `sha256:f73023534e803d8badd41dd033dc495d78511ed64f53aae9d66f64d856c08bee`; Bruno's post-deploy terminal evidence shows it healthy. Workflow forwarding counts were 0/0/0 (checkpoint/last_sequence/pending). Old image and dated config backup retained for observation and rollback. VM3 and VM2's older host bundle remain follow-ups, alongside the registry delivery gap. [Deployment attempt 2](https://github.com/LAIA-Project/LAIA/actions/runs/42489530308/attempts/2) · [M11](OPEN_FINDINGS.md)

Bruno reported fast-forwarding develop to main on José's request using `git push origin origin/main:develop` at an unknown time. A subsequent fetch and live refs confirmed both at `e8e0189`, with identical trees before and after the fast-forward. The separate documentation branch `docs/vm2-monitoring-image-backfill-e8e0189` starts at that verified tip. [Reconciliation](interactions/2026-11-08.md)


### VM2 backfill publication approved — 2026-11-08T16:44:21+00:00 — BrunoSuDu

Approved the exact one-commit, one-push and one-PR proposal on `docs/vm2-monitoring-image-backfill-e8e0189` based on `e8e0189`. Target the same remote task branch and a PR to develop. This is publication approval for the ten documentation paths only. Production state remains the verified earlier attempt 2. Publication outcomes pending cutoff verification. [Approval and scope](interactions/2026-11-08.md#monitoring-vm2-20261108-publish--bruno-su-du-brunosudu)

### README architecture and access review — 2026-11-08T17:15:50.624896+00:00 — jnmonsanto

README now opens with production VM2 10.17.0.230, GET health/OpenAPI and POST classify access, network requirements and example. Added three-VM/release diagram, exact artifact lifecycle, Python call/config/dependency flow, Docker roles and historical feature-study explanation. Corrected stale Delivery timeout 90 to actual 480 minutes; distinguished baseline_delivery.json from frozen delivery.json and both from live setting/model identity. Read-only GitHub confirms Deployment 42489530308 attempt 2 success; direct approved GET /health returned 200 ready=true monitoring_ready=true. No classification POST or live hardware/VM3/database audit. Documentation checks only, no implementation/build/training/commit/push/PR/VM mutation. Existing three dirty records preserved. Evidence: [interaction](interactions/2026-11-08.md), [README](../../README.md).

### Feature-analysis export documentation — 2026-11-08T17:18:23.195939+00:00 — jnmonsanto

README feature-only notebook section expanded with exact setup, sampling/data boundary, five analysis steps, eleven artifact entries (including conditional shortlist), interpretation limits and explicit handoff to training. Source notebook read but not executed/changed; export names verified against cells.

### Group-first README — 2026-11-08T17:22:47.549958+00:00 — jnmonsanto

README now starts with project/group table, followed by Contents and production access. Contents follows actual section order. Assignment roster confirms names only; student numbers requested and pending, explicitly labeled rather than guessed. Documentation-only order/whitespace validation passed.

### Arrival-default correction — 2026-11-08T17:36:36.779644+00:00 — jnmonsanto

Corrected stale no-arrival defaults in delivery/unified/all_models/logistic_feature_grid (baseline already full), and categorical_robust source profile now includes arrival hour/minute: eight raw sources/twelve logical features. User's explicit arrival-unless-dropped policy supersedes prior historical freeze rationale; earlier assistant explanations did not correctly reflect current intended default. Shared builder already honored drop_sources; audit found no extra filter in selection/export/tracking/build context/API. Updated synthetic packaging and raw-input fixtures, static OpenAPI/current guides/README; historical freeze evidence retained with superseding note. Added end-to-end tests for no drop/every individual source drop, exact exported config/build-context/API and missing-arrival validation. Existing artifacts retain embedded config; no automatic production change. Full escalated Python3.10 suite:731passed21opt-in-skipped3warnings,139.57s; current config-enumeration test separately1passed after small assertion refinement. Whole-tree Ruff/mypy51/schema/Delivery26-fit dry-run/whitespace/README link checks pass. No actual BTS training, Docker build/publication, VM/GitHub mutation, commit or push.

### README arrival/API reconciliation — 2026-11-08T17:42:20.440056+00:00 — jnmonsanto

README reconciled with eight raw/twelve logical default features, all shipped configs including arrival unless explicitly dropped, exact export/deployment boundary, per-flight extra/missing/invalid behavior, whole-batch400 and strict outer instances envelope, missing-arrival error example and retained731passed21skipped/focused4passed evidence. No source changes or test rerun. Documentation checks passed.

## LNCS intermediate report — 2026-11-09T01:36:36.319330+00:00 — jnmonsanto

Created26-page A4LNCS intermediate report under docs/report/ from current README, qualified by newer memory evidence. Includes math/algorithm/rationale,676fit baseline versus selector sweep, temporal nesting/Q4, code/configuration, VM/Docker/Actions/MLflow/API/monitoring, historical scores and limitations. PDF compiled/rendered/visually reviewed; editable TeX, clean Overleaf ZIP and source manifest available. Overleaf browser tab enumerated but UI operations repeatedly failed before/after requester reconnection and runtime reset; no Overleaf edits or uploads occurred. Existing source unchanged, no new training/tests/deployment/commit/push.

2026-11-24 — dtoandre. Checkout inicialmente limpo em main ae95a2d (merge do PR #34), origin/main local no mesmo commit e origin/develop local em 32b6788. O repositório inclui treino temporal para atrasos de voos BTS, API por lotes, MLflow, quatro workflows e monitorização. A evidência de produção consultada é histórica. Relatório intermédio em docs/report/.
2026-11-24T16:31:46.9037073+00:00 — dtoandre. Revalidação local: main e origin/main em ae95a2d, origin/develop em 32b6788. À entrada havia cinco caminhos de memória modificados ou novos. Sem alterações de implementação observadas.
2026-11-24T17:07:39.7780382+00:00 — dtoandre confirmou o desenho pretendido: treino, engenharia de features e validação cronológica locais no Jupyter; apenas teste dos pipelines finalistas congelados na VM. Implementação pendente. Q4 historicamente usado para seleção.
2026-11-24T17:11:52.3878863+00:00 — dtoandre. Correção que prevalece sobre sugestões anteriores: períodos cronológicos separados para treino e validação locais; exportar o melhor pipeline de cada modelo segundo validação; Q4 exclusivo para testes na VM. Sem escolha de vencedor global pedida. Datas pré-Q4 ainda propostas.
2026-11-24T17:21:08.7035718+00:00 — dtoandre. Sincronizado com develop em 9088ba1 (PR #35). Nova verificação de promoção em Deployment; decisão anterior de treino local continua por implementar.
2026-11-24T17:38:52.8768181+00:00 — dtoandre. Implementado localmente em feat/testes-validacao: treino 2022, validação pré-Q4 2023, um finalista congelado por família. Delivery testa Q4 e publica a escolha prévia local. Notebook sintético 8 receitas / 2 finalistas, suite 753 passaram / 23 skips / 3 avisos QDA, teste adicional promoção aprovado. Sem treino BTS, transferência, commit, push, staging ou VM.
2026-11-24T17:56:38.4663696+00:00 — dtoandre. Protocolo multi-seed implementado localmente: 5+ seeds, ranking por família em folds de treino 2022, validação separada, comparação média Q4 no PR, identidade do vencedor verificada depois do merge em develop e promoção do digest em main. Q4 agora é seleção. Notebook sintético 24 receitas, 610 fits previstos, 10 pipelines; 754 testes passaram e 23 skips. Sem execução em infraestrutura.
2026-11-24T22:18:29.3047563+00:00 — dtoandre. Configuração única em configs/training/notebook.json (models, features.source_sets, validation.seeds); manifesto verificado no PR e na VM1. Q4 real exclusivo da VM1 após successful push CI em develop. MLflow com execução por família, métricas por seed, configuração e registo do vencedor. README atualizado. Suite final 757 pass/23 skips/3 avisos, validação sintética do notebook e tracking real em armazenamento temporário. Ainda sem confirmação nas VMs e sem publicação.
2026-11-24T22:35:11.3272722+00:00 — dtoandre aprovou o commit e push com todos os 30 caminhos, incluindo a nota vazia. Resultados pendentes no cutoff.
2026-11-24T22:42:55.1960835+00:00 — dtoandre. Reconciliação local: pipeline multi-seed do notebook e Q4 na VM coexistem com contrato leaderboard (fallback por linha e callback /labels). Ainda sem publicação desta integração.

## 2026-12-03 reading checkpoint — José Nuno Monsanto

Completed sequential project-text familiarization outside docs: 170 text files, including all 48 files under tests, all notebook text/stored outputs/metadata and 15 decoded plots. Coverage details and read ranges are in interactions/2026-12-03.md (SOURCE entries); the file/hash checkpoint is snapshots/2026-12-03-outside-docs-reading.tsv. Ten finalist blobs (424231 bytes) were byte-read and SHA256-verified; static pickle inspection reached joblib raw-array blocks, so their contents are **not claimed fully interpreted**. No deserialization or application/test execution occurred. The 72 internal .git files were excluded from project-content reading. Empty .agents/.aws/.codex directories and absence of symlinks verified.

Live local Git at this boundary: main tracks origin/main, HEAD 223b1a7b63f4698f396ca0635a7a8435ce70c7e2; tracked/staged source unchanged, all 392 tracked index flags H. Local memory updates remain uncommitted. No fetch, remote verification, commit, push or deployment performed. Existing source now implements flight inference/training/monitoring; older scaffold descriptions in AGENTS are historical. The current Delivery workflow evaluates frozen notebook finalists on Q4 and packages exact selected seed bytes; this reading does not establish current deployed state or fresh test results.


## 2026-12-03T21:09:49.211722+00:00 remaining-binary/Git inspection — José Nuno Monsanto

Supersedes the preceding partial binary/Git coverage limitation for **safe static inspection**. All ten current finalist artifacts (424231 bytes) fully parsed through exact EOF by a temporary inert symbolic opcode inspector; all 60 raw arrays decoded, no external constructor/reducer invoked. Embedded configs/seeds/fingerprints match the manifest; numeric values finite; all five trees have valid connected acyclic child references and depth 8. Two retired historical model pickles also fully inert-parsed (eight arrays). No model loaded or executed.

Every current physical .git file (81 files, 7683036 bytes) byte-read and accounted, including all 51 loose objects, pack/idx/reverse-index, full text of 14 sample hooks, refs/reflogs/config and working index. All 1384 available objects, including unreachable, consumed and checked: 89 commits, 461 trees, 834 blobs. All 1333 packed entries CRC/zlib/length and pack/index/reverse-index checks pass; all 392 working-index entries and 60 cache-tree entries decoded. git fsck --full --strict --no-reflogs and verify-pack pass; eight dangling trees preserved. All 17 binary Git blobs accounted; historical PDFs/ZIP are exact current-doc matches. Credential-note content and reflog emails protected from outputs/records.

Evidence: snapshots/2026-12-03-model-static-inspection.json, snapshots/2026-12-03-retired-model-static-inspection.json and snapshots/2026-12-03-git-static-inspection.json; actions in interactions/2026-12-03.md BINARY-GIT entries. Static byte/structure coverage is distinct from manual line-by-line rereading of every historical source revision, runtime testing and live remote verification. No source changes, tests, network, hooks, model execution, commit or push. Prior 180-file outside-docs checkpoint unchanged.

## 2026-12-03T22:31:21+00:00 current-state review continuation — José Nuno Monsanto

Reused the same-day full-reading and coverage evidence recorded in `interactions/2026-12-03.md` and the dated snapshots: onboarding and memory records, current documentation, and the 180-file outside-docs project-text review. The current daily log was read through line 1709 before this continuation. No historical Git revision was read for this review. A fresh read-only Git check confirmed `main`/`origin/main` at `223b1a7b63f4698f396ca0635a7a8435ce70c7e2`, no staged paths, and no non-`H` index flags. Current dirty/untracked paths are memory records and snapshots only; no source, configuration, workflow, script or test path changed. No deployment, remote state or test/build/training result was newly verified. Detailed status: `REPOSITORY_STATE.md`; interaction evidence and coverage boundary: `interactions/2026-12-03.md`.


## Revised training requirements — 2026-12-06 — José Nuno Monsanto

Requester rejects further logistic comparison, requests conceptually justified
candidates, all leakage-safe inputs and grid search. Supersedes the preceding
logistic-inclusive fixed-parameter recommendation. Proposed RF/XGBoost/LightGBM
with four grid candidates each on all eight cleared sources:1170fits for one
shared encoding,5seeds,5outer/3inner folds. Not implemented or trained; exact
model/grid/encoding settings remain recommendations. Active notebook and existing
finalist bundle unchanged. See EXCHANGE-20261206-ENSEMBLES-AND-GRID in
[December6 record](interactions/2026-12-06.md).


## Feature-subset intent clarified — 2026-12-06 — José Nuno Monsanto

Requester wants multiple ablations through combinations of all leakage-safe raw
sources; supersedes assistant interpretation that every fit must retain all eight.
Notebook already exports exploratory association/stability rankings and top1..8
subsets; shared engine implements fold-local top-k x parameter search. This is
ranked-prefix selection, not exhaustive255nonempty subsets. Active notebook still
uses3explicit source_sets with automatic selection disabled. Existing source_sets
can represent255subsets; current export requires them and validator forbids mixing
with enabled automatic selection. No configuration edits/training performed. See
EXCHANGE-20261206-EXISTING-SUBSET-SEARCH in December6 interaction log.


## Ablation granularity correction — 2026-12-06 — José Nuno Monsanto

Requester specifies ablation on features rather than source sets. Prior assistant
proposal to enumerate255raw-source subsets is too coarse. Keep all cleared raw
inputs available; compare subsets of derived feature groups within chronological
training and model grids. Existing source-ranking heuristic is nonexhaustive and
can miss interactions; it is not inherently invalid as screening. Automatic
selector currently filters raw sources. Exact derived-feature grouping remains
to be settled; no code/config change performed. See FEATURE-VERSUS-SOURCE daily entry.


## Derived-feature ablation implementation — 2026-12-06 — José Nuno Monsanto

Implemented exhaustive nonempty compatible derived-feature subsets in
`laia_flights/features/ablation.py`, training configuration/schema expansion and
notebook finalist planning/export. Calendar representations of the same quantity
are mutually exclusive, aliases normalized, cyclic pairs/categorical vocabularies
atomic; whole-clock cyclic representations exclude overlapping hour/minute units.
Month and weekday can vary independently despite sharing FL_DATE. Rankings remain
exploratory and never prune this mode. Exact selected definitions travel in frozen
predictor/manifest and are checked by the existing release contract.

Notebook now supports LAIA_NOTEBOOK_EXPERIMENT; default release config/bundle
unchanged. New opt-in `configs/training/ablations/exhaustive.json` has no logistic
and proposes forest/XGBoost/LightGBM,4grid combinations each, all numeric/categorical/
cyclic alternatives.24candidates yield204799valid subsets,3071985seed/recipe runs
and199679220maximumfits. Existing135/676caps intentionally reject it before
subset expansion. No real-data training, publication or deployment occurred.

Validation:31focused pass/1optional skip; full suite766pass/22skip/20socket failures
in sandbox, then all20failed tests passed outside sandbox (combined786pass/22skip,
3existing QDA warnings). Whole-tree Ruff, mypy56sourcefiles, training schema/JSON
validation, dependency compatibility, original finalist contract and notebook
compile/output-preservation checks pass. Only synthetic test-owned predictors
were fitted/loaded. Test dependencies installed under /tmp, no repo dependencies
changed. See [guide](../model-development/DERIVED_FEATURE_ABLATIONS.md), new tests,
[interaction](interactions/2026-12-06.md) and derived-ablation boundary snapshots.
Changes are local/uncommitted; existing memory work preserved; no staged paths.


## Cyclic clock-component catalog extension — 2026-12-06 — José Nuno Monsanto

Explicitly requested follow-up implemented: automatic derived-ablation catalog
now includes cyclic_departure_hour/cyclic_arrival_hour (period24) and
cyclic_departure_minute/cyclic_arrival_minute (period60), with zero offsets.
Only added when cyclic clock encoding is declared; explicit custom catalogs and
legacy study recipes unchanged. Same-component encodings remain exclusive; hour
and minute may coexist; whole-clock cyclic excludes all separate components.
Catalog now28candidates/591871compatible nonempty subsets, superseding prior24/204799
counts. Opt-in3model grid requires8878065seed/recipe runs and577074420upper-bound
fits; existing135/676caps still reject before expansion. No real-data training.

Verification:36focusedtests passed/1optionalMLflow skipped in15.05s, independent
per-clock brute-force oracles and actual extraction of all four new candidates
(including midnight/2359 and separate hour/minute invariance); full tree Ruff,
mypy56sourcefiles, original finalist contract and scoped whitespace pass. Default
notebook.json/current frozen models unchanged. Docs/guide updated. Existing work
preserved; uncommitted, nothing staged; no commit/push/deployment. See today's
ADD-CYCLIC-CLOCK-PARTS interaction and cyclic-clock-parts checkpoint snapshots.


## PCA/LDA alternatives added — 2026-12-06 — José Nuno Monsanto

Opt-in configs/training/ablations/exhaustive.json now compares five representation
arms for every compatible subset: none; PCA numeric/all (95%training variance);
LDA numeric/all (up to2dimensions). Existing fold-local projection implementation
is reused; robust scaling retained. Numeric-only scopes retain categorical columns;
all scopes project the complete encoded matrix. No fitted transforms/labels from
validation or Q4 enter fitting. Invalid no-numeric candidates fail explicitly,
not silently replaced. Active release config/frozen artifacts unchanged.

591871subsets remain unchanged. Five representation arms increase upper bound to
44390325seed/recipe runs and2885371320classifier fits (2885371125outer/search+195
final); transform fitting is additional.135/676caps unchanged and verified to
reject before enumeration. No full-realdata training or protocol redesign.

Validation:89focusedpass/1optionalMLflow skip in41.63s plus2new inapplicable-scope
tests passed in0.67s (91unique focused pass/1skip). Tests cover exact per-subset
arm expansion,95%PCA/2dimLDA settings, no inference-time refit of projections/
scalers/vocabularies, trusted synthetic artifact serialization/API inference,
and logged failure for numeric-only projections on categorical-only subsets.
Whole-tree Ruff,mypy56sourcefiles,example schema and original finalist contract
pass. Guide updated; no commit/push/deployment. See ADD-PROJECTIONS daily entry
and pca-lda checkpoint snapshots.


## Joint chronological search implemented — 2026-12-06 — José Nuno Monsanto

Explicit validation.search_protocol joint is enabled in the opt-in exhaustive
experiment. It expands all feature/projection/model/grid combinations into fixed
candidates, evaluates5whole-date2022folds for each of5seeds and selects one complete
candidate per family by equal-fold/equal-seed CV. Fixed selectedparameters are
refitted for everyseed (15finalfits for3families),withoutinner/finalretuning.
January–September2023 remains frozen validation; Q4 isVM-only. CVscores are
selection evidence. Originalnestedprotocol is the omitted/default behavior for
legacyconfigs/bundles; active releaseconfig and frozenbytes unchanged.

Notebook andCLI sharefinalistexport; jointCLI rejects localtracking before network
setup and preservesoriginalexperimentJSON inmanifest. Sharedplanning counts
expandedfixedcandidates,0inner/0finalsearch and per-family/seedrefits; directlegacy
run_training rejectsjoint. Earlyfullgridguard counts591871subsets*5arms*12model/
parameterchoices*5seeds=177561300runs;887806500foldfits+15final=887806515upperfits.
Caps135/676notraised. All28candidates,encodingexclusions,PCA/LDA alternatives and
fiveseeds retained. Caching,resume,parallelworkers remain futurestages.

Evidence:fullsuite809passed/22skipped/3knownQDAwarnings in130.44s; afteradditional
VM-inference-only assertion/CLItracking/inactiveinnerfold checks,jointmodule
11passed in4.49s. Synthetictraining observesexact255fits withfixedparams across
seeds,2022onlyfits,2023validation andfullmanifest/API/syntheticQ4roundtripwithout
VM-sidefits. Whole-treeRuff,mypy56files,trainingJSON/schema,originalfrozencontract,
notebookcompile/outputpreservation and8Markdownfileslocallinks pass. README,
notebookguidance,usage0/1/2,modeldevelopment0/ablationguide,Delivery7/commissioning8
updated; historicalevidence retained. No actualBTSrun,remote/VMwrite,commit/push.
See IMPLEMENT-JOINT-SEARCH dailyentry and joint-search checkpointfiles.


## Leakage-safe training caching implemented — 2026-12-06 — José Nuno Monsanto

Added laia_flights/cache.py with a bounded, run-scoped LRU of internally produced
serialized payloads. Each read returns isolated state. Deterministic extraction
is reused by batch and atomic derived feature across subsets, after retaining
full-profile validation. Equivalent fold-fitted encoding/scaling is reused
across PCA/LDA alternatives; exact subset/fold projections and prepared matrices
are reused across models/parameter settings. Held-out transforms are keyed to
the fitted-state fingerprint and input contents; no held-out fitting occurs.

Preparation keys bind ordered raw training records, labels, seed, feature
contract, transform settings and source/Python/library identity. LDA binds the
labels actually supplied; caller mutations cannot poison another candidate.
Separate chunked-training/prediction extraction identities retain batch limits.
Cached and uncached predictions/probabilities agree in synthetic tests; exported
predictors work outside the cache context and contain no cache object/path.

Opt-in exhaustive JSON enables resources.cache:128MiB payloads/256entries. Omitted
or disabled cache preserves uncached behavior. Successful local exports write
cache.json counters; standalone summaries also include them. LRU eviction and
oversize bypass preserve execution. Payload budget is not total RSS. Caching
lasts one run and reads no disk-cache files; resume/parallel workers remain
pending. All feature combinations/arms/seeds and887806515classifier-fit upper
bound remain unchanged;135/676caps still block full training.

Final full suite832passed/22skipped/3knownQDAwarnings in126.19s. Focused cache/joint/
model suite97passed during development, plus final base-label-key check1passed.
Whole-tree Ruff,mypy57sourcefiles,training JSON/schema,originalfrozencontract,
scopedwhitespace and7Markdownlocallink checks pass. Updated README/currentguides,
new tests/training/test_training_cache.py and joint-export cache-report assertion.
No actual BTS experiment/speedup benchmark, dependencies, release model changes,
remote/VMwrites,commit/push. See IMPLEMENT-TRAINING-CACHE daily entry and cache
checkpoint files.

## Verified joint-search resumability — 6 December 2026

Requested by José Nuno Monsanto; implementation local/uncommitted on
`feat/model-training-configuration`. Opt-in exhaustive JSON enables
`resources.checkpoint.enabled`; only local joint export supports it. CLI
`--resume` or notebook `LAIA_NOTEBOOK_RESUME=1` plus original explicit output
continues an owned directory. SQLite WAL/FULL stores checksummed JSON fold,
refit and validation outcomes; atomic content-addressed model publication and
SHA checks precede any model load. OS locks reject concurrent writers and die
with the process. Strict config/features/input-path+bytes/source/runtime and
sampled-population/fold identities reject incompatible continuation. Unfinished
or corrupt task/artifact work is recomputed; complete valid work is reused.
Failed/inapplicable folds stay terminal and cannot win. Memory cache restarts
empty, so no fitted PCA/LDA transform crosses folds. Full planned-workload caps,
all591871subsets/projectionarms/fiveseeds and887806515fitupperbound unchanged.
Task attempts, completed records and invocation classifier attempts are distinct;
hard termination can leave incomplete session counters/staging evidence.
See [resumption protocol](../model-development/DERIVED_FEATURE_ABLATIONS.md#resuming-interrupted-joint-training)
and daily `EXCHANGE-20261206-IMPLEMENT-RESUMABILITY`. No full BTS run, distributed
workers, exhaustive-scale storage/runtime benchmark, commit, push or remote/VM
write. Focused interruption/recovery tests12pass; final full-suite evidence follows.

Final resumability validation (2026-12-06T16:34:02.199797+00:00, José Nuno Monsanto): full843passed/22skipped/3knownwarnings; all12focusedresume tests passed including extraCLIcase after fullcollection. Ruff, configuredmypy58files,7experiment+featureschemas, frozenbundlecontract and scopedwhitespace checks passed. Notebook training cells compile. No actual BTS training/commit/push. Final checkpoint: `snapshots/2026-12-06-training-resume-{files.tsv,delta.tsv,git.txt}`.

## Bounded parallel execution and optional GPUs — 6 December 2026

José Nuno Monsanto authorized local implementation; dirty work preserved on
`feat/model-training-configuration`, HEAD1f698fa, nothing staged. Added
`training/execution.py` and `training/parallel.py`: spawned per-seed fold pools,
CPU/thread and parent/worker RAM admission, cgroup-v2/affinity detection, bounded
outstanding jobs, private caches, parent-only checkpoint writes, deterministic
aggregation and interruption settlement. Workers monitor parent sentinel. Shared
GPU semaphore allows one active accelerator fit. Optional auto mode probes
XGBoost/LightGBM GPU builds and falls back to CPU; forest/extraction/PCA/LDA stay
CPU. Physical fallback attempts consume budget, separately from diagnostic
probes. CPU-portable exported settings retain no pool/journal/cache/lock.
Resolved backend/thread identity binds resume; current available workers may
shrink without changing declared policy. RAM reservation is admission, not a
hard RSS/VRAM cap; GPU contexts and parent candidate/report catalog still cost
memory. No exhaustive-scale resource/speedup benchmark exists.

Exhaustive config requests2workers/1thread,CPUbudget2,total4GiB,parent/worker1GiB,
autoGPU,LightGBMCUDAdevice0. All591871subsets,5projectionarms,5seeds and model
grids retained; base887806515fits plus591871010possibleCPUretries give
1479677525auto-attempt upper bound. Existing caps not raised; default release
config/frozen bundle unchanged. Docs/README/notebook/tests updated. Installed
booster capability probes selected CPU; actual GPU training/artifact transfer
and speedups require hardware verification. No dependencies installed, actual
BTS training, remote/VMwrites, commits or pushes. See ablation guide and daily
`EXCHANGE-20261206-PARALLEL-GPU`. Firstfull854pass/22skip; final regression follows.

Final parallel/GPU evidence (2026-12-06T16:51:43.433769+00:00, José Nuno Monsanto): full856passed/22skipped/3knownwarnings in160.73s; focusedparallel12pass; Ruff/mypy60files/7experiment+featureschemas/frozenbundlecontract/notebookcompile+outputpreservation/8guideslinkcheck/scopedwhitespace pass. No realGPU/BTSrun or dependencies/remote/VMwrites/commit/push. Snapshot `snapshots/2026-12-06-parallel-gpu-{files.tsv,delta.tsv,git.txt}` compares training-resume boundary; active memory sampled before final log.

## Real BTS benchmark — 6 December 2026 — José Nuno Monsanto

Downloaded verified2022-01/04/07/10 official archives (112808091compressedbytes,
109columns), reservoir10000seed42 from2194683eligible-valid/2261648raw rows.
No2023/Q4testdata. Machine i9-9900K8physical/16logicalCPU,~62.7GiBtotalRAM.
Ninecases330foldfits/no failures; productioncache/journal/worker flow. Recommend
8workers×1thread dedicated boundedruns or4×1lighter; portable2×1default unchanged.
Fixed30fold workload66.53s1×1,19.82s4×1,15.02s8×1(repeat14.77s),peakRSS2.13GiB.
Uniform12validsubsets across12family/gridentries/5arms,60folds:26.63s4×1,
17.24s8×1; all60checksums match. All30stressresults match1vs8workers too.

Conditionalbase887806515fit estimates8.08years uniform8×1 vs~14yearsstress8×1;
scenario8–14years,NOTconfidencebounds/guarantee. Currenteagerfullcatalog/report
retention also infeasible:1000candidateallocation24.49MB implies~810GiBcatalog;
uniformfoldpayloadmean116.8kB implies~104TBrawJSON;stresssample~2.09PB.
These are limitedsampleextrapolations; memory/diskbarriers stand evenbeforelong
fitrun. Needstreamedcandidate/aggregate state andcompact/deduplicatediagnostics,
preservingvalidcombinations; notimplementedbythisbenchmark. GPUunusablefrom
currentenvironment; noGPUbenchmark/install/driverchange. CPU profilebudget12GiB,
parent2GiB,worker1GiB is forboundedstudies, notfulleagercatalog.

Evidence: [benchmark report](../model-development/benchmarks/2026-12-06/REPORT.md),
rawresults/protocol/verificationJSON and machineexecutionfragment alongside.
Ignoreddata/raw/bts partialmanifest andartifacts/benchmark-2026-12-06 retainlocal
ZIPs/population/journals/harness/logs. Not a complete21monthrelease snapshot.
README/currentguides/memoryupdated; source/config/testhashes unchanged from
parallelGPUboundary. No fullsearch/finalexport/newsoftwaretestclaim, remote/VM
write,dependencyinstall,commit/push. See EXCHANGE-20261206-BENCHMARK dailyrecord.

2026-12-06 — José Nuno Monsanto proposed fixed-baseline feature screening, subsequent adaptive hyperparameter search, final seeded training. Research assessment saved as `../model-development/STAGED_SEARCH_PROPOSAL.md`, unimplemented proposal. Recommend shortlist/featurecheckback, budgeted rather than exhaustive search, 1screen/3confirm/5finalseeds,2022selection only. All591871subsets at onebaseline/seed/fold×3models×5arms still8878065tasks. Code/config unchanged; examplethresholds/budgets require agreement, exactparameter sources distinguished from defaults.

2026-12-06 José Nuno Monsanto follow-up: stagedproposal expandedto14baselinefamilies (logisticremainsexcluded), parameterlessmdc/mahalanobisskipmodeltuning. Workedcap500pairs/50promotions/5survivors/40trials/10featurechecks/3recipes×3seeds×5foldconfirm/5refits yields850M+600Tfits:4350forcurrent3,17650forall13nonlogistic,19100all14onlyifreenabled.10survivors6600/26200/28400. All14constructorsacceptedproposedparams,nofits. Exactsettingsprovenancedistinguishespapers/defaults/engineeringchoices. Source/config unchanged; countsareunimplementedbudgetcaps. See STAGED_SEARCH_PROPOSAL.md and ALL-MODELS-COUNTS interaction.

2026-12-06 — José Nuno Monsanto clarified logistic regression must remain selectable. Only the current experiment omits it, selecting random forest/XGBoost/LightGBM. Registry and exhaustive config already match; no source/config change. Proposal disabled/re-enable language corrected. Earlier historical exclusion wording does not remove capability. Current staged3modelcap4350 unchanged.

## Staged search implemented — 6 December 2026 — José Nuno Monsanto

Newconfigs/training/ablations/staged.json selectsforest/XGBoost/LightGBM;
all14families includinglogistic remainselectable via versioned sourcedcatalog
configs/training/policies/model-baselines.json. Newtraining/baselines.py and
training/staged.py:500sampledpairs/model,50promotions,5survivors,40uniqueparameter
trials in10trialbatches(30trialfloor/3stalebatches/0.002cumulativegain),10local
featurechecks,3recipes×5folds×3seedconfirmation,5finalrefits/model. No fullcatalog
materialization. CompactmetricsomitGaussianmatrices/subgroupduplication.
Existingparentjournal/privatecaches/boundedworkers reused;scopedpopulations,
baselinehash andselection.json-boundmanifest protectresume/export. Validationdates
requiredpreflight,2023labels sampledonlyafterfreeze. Fivefinalclassifiersshareone
2022trainingreservoir, varyingclassifierseeds. Data caps2000screen/10000later,
NOTallrawBTSrows; treeiterationsbounded,search-batchplateauonly. Legacy/default
releaseconfigs/frozenbytes preserved.

CPUplan2442seededcandidateevaluations,4350fitcap(1500screen/450promote/1800tune/
450recheck/135confirm/15final),plus15heldoutinferenceevaluations. OptionalautoGPU
needs7250cap;configuredCPU8workers×1thread,12GiBadmission,parent2GiB/worker1GiB,
128MiBprivatecaches. Actualrunsmaylowerthroughpruning/duplicates/checkpoints.

Fullsuite868pass/22skip/3knownQDAwarnings170.53s;final14stagedtests14.29s after
missing-validation-datepreflight;targetedworkflow19pass. Ruff/mypy62files,
8experimentschemas/oldfrozencontract/notebookcompile+outputpreservation/11guide
locallinks/scopedwhitespacepass. NewCIglobvalidatesablationJSON. Pilot447attempts
including15refits241.63s,0failedfoldrecords,peakRSS1.87GiB/PSS1.43GiB,
meanfoldJSON1774bytes. Stageweighted4350budgetpredicts31.39minsearch/refits;
allow45–90minendtoendafterinputsavailable,withunmeasured21archiveIO/validation
andselection-widthuncertainty. Downloadsadditional. Notafullconfiguredrun or
releasevalidation/GPU/allrawdatasetbenchmark.

See [implemented protocol](../model-development/STAGED_SEARCH.md) and
[staged pilot](../model-development/benchmarks/2026-12-06-staged/REPORT.md), plus
EXCHANGE-20261206-IMPLEMENT-STAGED. README/notebook/currentguides/memoryupdated.
No dependencyinstall,remote/VMwrite,commit/push. Localuncommittedchanges remain
onfeat/model-training-configuration,HEAD1f698fa;priorworkpreserved.

2026-12-06 José Nuno Monsanto requestedpipelineclarificationandaskedwhetheronebestvalidationseedartifactperfamilyisviable. Recommendationrecorded in ../model-development/VALIDATION_SEED_HANDOFF.md:yesasexplicitmodelselection,validateall5artifactsononesharedpopulation,retainseeddistributionandallprovenance,hand3frozencandidatestotheVM. Q4winnerselectioncannotclaimuntouchedfinaltestscore. Currentcodeinsteadtestsall15anddeploysfirstseedofmeanQ4winningfamily;oneartifacthandoffnotimplemented. Actualpilotno2023validation/VM/MLflowregistration. Code/configunchangedpendingexplicitpolicyimplementation.

## Validation-seed handoff implemented — 6 December 2026 — José Nuno Monsanto

Staged experimentselection.seed_policy=best_validation. Localrunretains5weights/
scores/configurations per family,mean/std andselectedseed/hashpointer. Ranking
validationmacroF1,delayprecision,severerecall,lowestseed beforeQ4. All5evaluatedon
same2023population; feature/parameterchoicesremain2022only. Newversion3manifest
all_membersfullscope plusimmutablevm-candidates/<id> selected_onlyscope:3weights,
all5auditmembermetadata/family,selection/validationJSON. CLIs/notebookprintthe
transferpath; transferonlythatdirectory,archivefullrun. Verifierrecomputeswinner/
summary/hash/configlegalitywithoutloadingmodels;oldversion2bundlesunchanged.

VMtestsonechosenartifact/family,neverretrains/switchesseedafterQ4,deploysactual
winningseed/hash/config. MLflowcodelogsq4_selected,eachcandidate'sseed/hash,
all5validationmetrics+mean/std/fullJSON,registersexactwinnerthrougholdgates.
NoactualMLflow/VMwriteperformed. Explicitreviewed--experiment supportedbyVM/
verifier;oldreviewedreleaseconfigandfrozenbytespreservedpendingnewbundleadoption.
Journaledselectionevidence/canonicalatomicJSONkeepresumebundleidentitystable;
missingthinweightsrepairfromfullrunwithoutnewfits. Caching/workerlimitsretained.

Fullsuite878passed/22skipped/3knownQDAwarnings197.90s. Focusedpolicy/staged/resume
33pass46.75s;newCLIcaseincludedinfullrun. Ruff,mypy64files,8experimentschemas,
oldfrozencontract,notebookcompile/outputpreservation,10guidelinks/workflowYAML/
scopedwhitespacepassed. 4350CPUfitcap/2442evaluations/15validationevaluations
unchanged;VMcandidateartifacts3. No realtraining/VMtransfer/MLflowregistration,
commit/push. Syntheticfixture/faketrackingvalidationonly. Q4winnerselectionremains
selectionevidence;noindependent-final-testclaim. Seeimplemented
../model-development/VALIDATION_SEED_HANDOFF.md andIMPLEMENT-VALIDATION-SEED-HANDOFF
interaction. Allchangeslocaluncommittedonfeat/model-training-configuration,
HEAD1f698fa;priorworkpreserved.

2026-12-06 — José Nuno Monsanto: notebook top-k export/manual shortlist removed; descriptive evidence preserved. All21 development archives verified; full configured staged run started at artifacts/staged-full-2026-12-06 (results pending). See ../model-development/experiments/2026-12-06-staged/REPORT.md.

2026-12-06 — José Nuno Monsanto: full staged run **complete**, superseding pending launch entry above.4200fits(4185search+15refits),15validationevaluations,31min10.21s,peakRSS2.815GiB/PSS2.354GiB;15localweights retained,3selected-onlybundle verified. Seedsforest44/xgboost42/lightgbm42;selectedmacroF1.341692/.336346/.337046,severerecall3.6–4.1%(weak). Full21devinputsverified;Q4untouched. Notebookdescriptivestudypreserved/topkremoved;newtestpassed,relatedsuite293pass/1skip. Evidence/report5files under ../model-development/experiments/2026-12-06-staged/ (REPORT.md,results.json,selection-summary.json,development-inputs.json,run-identity.json); tests/features/test_notebook_study.py added. NoVMtransfer/MLflowpublication/commit/push.

## Delay-performance diagnosis — 6 December 2026 — José Nuno Monsanto

Read-only reconstruction/inference confirmed the frozen training population hash and reproduced all three selected validation summaries. Final training has 733 severe examples; the initial 996-row screening fit has only 69. All selected models use full-matrix LDA (680/353/394 encoded inputs → 2 axes). No unprojected recipe was promoted; only 3/1/2 later unprojected rechecks used LDA-tuned parameters; all confirmation candidates remained LDA-all. Training macro-F1 RF0.99975/XGB0.68249/LGB0.71573 versus validation~0.34 demonstrates end-to-end overfitting. Severe AP0.094–0.099 versus prevalence0.0755 shows weak ranking; 88–89% of severe validation flights predicted on time. No class weighting; export quality minimums empty. Recommendation (not implemented): balanced promotion/matched projections, fold-local weights, learning curves/larger samples, stronger regularization, per-class diagnostic persistence and predeclared quality gates. Dense LDA at100k exceeds current256MiB limit; profile/admit before raising samples. No retraining/config/source/model edits or VM transfer. See ../model-development/experiments/2026-12-06-staged/ANALYSIS.md and diagnostics.json/search-diagnostics.json.

2026-12-06 — José Nuno Monsanto proposed fixed-core, encoding-only comparisons instead of feature-subset ablation, excluding year and keeping PCA/LDA notebook-only. Supported for the next experiment: year is constant2022; retain all scheduled predictor quantities and compare numeric/categorical/cyclic encodings with semantic exclusions. Balanced unique training samples with natural chronological holdouts are valid; compare against natural/unweighted and natural/class-weighted policies. Prefer class-stratified sampling from full eligible fold-training archives, not discarding the old10ksample down to2199rows. Implementation pending, no config/source/model changes or retraining. See ../model-development/ENCODING_ONLY_SEARCH_PROPOSAL.md.

2026-12-06 — José Nuno Monsanto: exhaustive encoding-only feasibility verified by pure enumeration:27calendar ×10departure ×10arrival=2700unique conflict-free recipes retaining all5identity predictors. Existingcatalogalreadyomitsyear;legacyprofilesincludeit. Onefixedbaseline/seed,3models×3folds→24300fits/policy,72900for3policies;5folds→40500/121500. Proposedtop5tuning+confirmation+final1950additionalfits,26250totalonepolicy. All proposed, no config/code/training changes. Runtime illustrativehours at10k, unmeasured atlargernewsettings; representativebenchmarkrequired. See ../model-development/ENCODING_ONLY_SEARCH_PROPOSAL.md.

2026-12-06 — José Nuno Monsanto requested cheaper baseline-window→smallgrid→fivefinalseed protocol. Proposed48structuredencodingrecipes(3calendarstyles×4departure×4arrival),2seasonalchronologicalwindows,top2recipes/family,8gridsettings,onefrozenrecipe×5seeds/family:288+96+15=399fits,15validationinference. Three imbalancepolicies initialcross→975fits. No predictorquantities dropped; mixedcomponent encodings omitted deliberately. Proposed10kactualtraining/window,50kfinal2022training; runtime20–45min(onepolicy)/45–90min(three) isunmeasuredplanningonly,ZIPpreparationalonepreviously~15min. No configuration/code/training changes. See ../model-development/ENCODING_ONLY_SEARCH_PROPOSAL.md.

2026-12-06 — José Nuno Monsanto will run the compact study manually and reportcompletion. Verifiedall21developmentarchivesexist and shellpatterns *_2022_*.zip / *_2023_[1-9].zip matchthemexactly,excludingQ4. TestedtemporaryPythonexists; suggestednewoutput artifacts/compact-full-2026-12-06 doesnotexistyet. No traininglaunchedhere. Aftercompletioncompareper-familyfive-seedmean/sampleSDandvalidation-selectedmacroF1/severerecall withprior artifacts/staged-full-2026-12-06;checkinput/validationprovenance andreportfidelity/policychanges,thenupdateREADME/docs/memory asrequested. Preservecode/config/datawhile running/resuming;mandatorymemory/docsrecordsdo notaltertrainingidentity.
