# Handoff and visible-chat history

## Workflow event map documented — 11 December 2026 — @jnmonsanto

Updated README/CI summary with five-workflow purpose/trigger/runner overview,
develop/main commit/push/PR/merge/manual matrix, missing main PR CI and remote
activation distinctions. Fresh read-only GitHub activation/default-branch
checks only; no source behavior change, commit/push or dispatch. 240 local
links/anchors and complete workflow/runner coverage verified.

## External-PR handling implemented locally — 11 December 2026 — @jnmonsanto

Requester approved auto-close plus collaborator gate for self-hosted CI.
Added `close_external_prs.yml`; CI now uses trusted pull_request_target
definition, hosted authorization and dependent VM jobs with explicit head
checkout. Non-404 API failures propagate. Six-file checkpoint records code/
tests/docs; 16 focused tests passed. No commit/push/live enforcement or
visibility change; credential history not purged. Existing work preserved.

## Copilot/Codex reconciliation — 11 December 2026, 16:40 UTC — @jnmonsanto

Loaded Codex shared records through credential removal, report reconciliation
and release evidence. Verified local `final-steps` HEAD `72564e2`, 39-page
PDF and live open/draft PR #53 to `develop`. Retained production evidence is
tree/seed42/MLflow11, not a new VM probe. Credential deletion is local and
uncommitted; preserve it and unrelated pointer/memory work. No fetch, source
edit, staging, commit, push or deployment. Shared records, not direct access
to every Codex conversation, are the evidence.

## 11 December 2026 — Copilot consumed Codex report handoff — @jnmonsanto

On the explicit memory-sync request, Copilot read Codex's reconciliation and
attributed authoring/completion records and verified current local deliverables.
Working context now reflects 38 final report pages, 13 shared figures and
52 README contents entries, retained tree/version11 production evidence,
ExtraTrees/version13 staging evidence and unreleased probabilistic research.
All 50 preceding checkpoint hashes, 97 local manifest rows and ZIP/source/
figure parity pass. Overleaf's zero-error/two-warning persisted compile is
attributed to Codex's earlier UI verification, not repeated here.
No application/report/README edits, Git synchronization or external changes.

## Scientific report and shared visual comparison — 11 December 2026 — @jnmonsanto

User@jnmonsanto requested full context synchronization and scientific README/report revision following final historical-model non-release. Wrote one reconciled38-page report,13shared figures and comparison/feature tables; uploaded main.tex+13PDFfigures to existing Overleaf and verified persisted compile. Local PDF/TeX/ZIP regenerated; legacy filenames retained. Source/workflow/data/model/Git changes not made. See [reconciliation](REFRESH_2026-12-11_REPORT_REVISION.md).

## 11 December 2026 — probabilistic research non-release decision — @jnmonsanto

Requester confirmed that the research branch was retained but not promoted:
insufficient time for confident CI/DVC/monitoring/stateful runtime migration
and full new-model Q4 testing. README now analyzes the supplied old report
and pinned research evidence through five comparison/cost tables, with
explicit selection-bias and non-guaranteed future-potential caveats.

Fresh GitHub release artifacts identify the last successful production tree
seed42/version11, distinct from ExtraTrees45 Q4/staging/version13. No live
VM identity was checked; no training, Q4 run, source change or deployment.
Original PDF remains untracked and unchanged. Documentation/records remain
uncommitted, with all prior work preserved.

## 11 December 2026 — authorized DVC store update — @jnmonsanto

After explicit version/scope confirmation, DVC add/push synchronized the
original development manifest and two existing model bundles to VM1.
Development is now `08116058b4c7526c5507bd1b79190e55.dir`, only manifest bytes
differ from old DVC; all 21 ZIPs are unchanged. Q4 and old remote objects
preserved, independently hashed remotely. Nine objects pushed, three target
statuses clean, actual local input adapter and candidate checksum contract pass.
Model pointers do not adopt operational code/weights into the mixed release.

No Git commit/push, training, Q4 download/scoring, deployment, VM service change
or GC. Current pointer/doc changes remain local; documentation includes exact
hashes, bytes, roles, restoration commands and remaining runner/backup/monitoring
boundaries. See [evidence](snapshots/2026-12-11-dvc-sync-remote.json).

## 11 December 2026 — lifecycle documentation audit — @jnmonsanto

User requested complete CI/monitoring/MLflow/DVC and feature/model evolution
documentation, rationale, periods and local execution. Updated only narrative
documentation/mandatory records; no source or infrastructure change.
Use the [lifecycle guide](../planning/PROJECT_LIFECYCLE.md) and its pinned
cross-branch evidence to distinguish develop-derived `final-steps` from
operational code on `feat/probabilistic-delay-features` at `70b7675`.

Read-only GitHub artifacts establish successful mixed-release Q4 and Staging:
ExtraTrees45 winner, macro-F1 0.351930, 1,725,357 flights, MLflow version 13.
Latest observed Deployment failed earlier; Delivery/Deployment now manually
disabled. No fresh VM/service/alias evidence. The later cascade's 0.426893
is reused-validation policy selection, not an independent test.

Existing memory changes/untracked models remain preserved, no staging,
commit or push. Document links/whitespace are checked separately from runtime:
attempted system-Python dry-run failed at missing joblib before data access.
The daily log retains the request, tools, partial-patch recovery and outcomes.

## 8 December 2026 - Delivery schema publication approved - @jnmonsanto

User approved new task branch fix/delivery-feature-schema from develop
1077502828112030712166d27c31a51af06ccb88, nine-file scope, subject
`fix(ci): include feature schema in delivery runtime`, no coauthor trailer and
push to the same origin branch. User requested and approved no deferred memory
for this operation: actual verified outcomes and final reply will be chat-only.
At record time the branch/commit/push have not happened; no success is claimed.
The supplied PR text remains in the interaction log; creating/merging a PR and
deploying remain separately unauthorized.

## 8 December 2026 - Delivery schema PR/commit/push request - @jnmonsanto

User requested a PR message, Conventional Commit with no coauthor trailer and
push all pending content without a deferred memory cutoff. The earlier task PR
#49 is merged. Team policy calls for a new task branch from current develop;
the proposed fix/delivery-feature-schema is free, and local current HEAD has
the same tree as live develop 1077502828112030712166d27c31a51af06ccb88.
Branch switch/create and exact commit/push scope require approval; nothing has
been staged, switched, committed or pushed. A one-operation no-backfill
exception is proposed per the user request; no success is claimed in advance.

## 8 December 2026 - Delivery schema fix locally tested - @jnmonsanto

At user request, added the feature schema to the isolated Delivery copy and
added regression tests tied to the workflow copy commands, covering the real
reviewed bundle in both normal isolated execution and the pinned Docker image.
The normal regression failed before the fix with the reported FileNotFoundError;
37 related tests passed with Docker enabled afterward. Ruff passed; actionlint
not available locally. Updated Delivery guide with workflow-run default-branch
semantics. No remote writes/reruns, Q4 evaluation or model retraining; changes
uncommitted and staging/deployment recovery needs separate authorization.

## 8 December 2026 - new Delivery schema failure - @jnmonsanto

User reran the original develop push CI successfully; new Delivery 48093741693
passed the previously failing catalog-copy boundary but failed frozen-bundle
validation for missing `/work/configs/flight_features.schema.json`. Staging
skipped. Workflow copies feature config but not schema; ablation recipe
validation needs the latter in the isolated code tree. Existing full-checkout
checks missed this. User requested diagnosis, not an implementation or rerun;
the candidate isolated-workspace copy and representative test remain proposed.

## 8 December 2026 - PR #49 fix published; PR #50 production investigation - @jnmonsanto

Prior approved fix 261a0bf92cb44ccbd8b420af15918377d49b7924 was pushed, PR #49
subsequently passed CI and merged. The previous cutoff's exact final reply and
post-push evidence are backfilled in the daily log.

PR #50 merged develop to main; deployment failed before rollout due to no
matching staged release. Underlying Delivery failure was an isolated-workspace
missing v2 baseline catalog: old default-branch workflow copied only v1 despite
checking out develop, while the new main/develop workflow copies both.
Staging was skipped. The commits' Git trees are identical. User requested
diagnosis, not reruns or changes; proposed recovery and live-run evidence are
recorded in the daily log.

## 8 December 2026 - PR #49 CI-fix commit/push approved - @jnmonsanto

User explicitly removed the proposed coauthor trailer and then approved
`fix(ci): provide writable tmp for model runtime tests`, the test plus six
mandatory memory files, and non-force push to the existing PR source branch.
17 local runtime image model tests and Ruff passed; remote CI is not yet
verified. This preparation predates execution; successful commit/push result
and exact final reply are deferred for backfill under the normal cutoff.

## 8 December 2026 - PR #49 local CI fix and publication request - @jnmonsanto

PR #49 CI failed only the LightGBM model-runtime image case; the independent
finalist contract passed. At the user's request added hardened /tmp tmpfs to
that test's read-only container and locally validated 17 model cases plus Ruff.
User now requests commit/push to the existing PR; exact scope/message and
destination require approval. No remote CI rerun, PR creation/edit, merge or
deployment authorized or claimed.

## 8 December 2026 - all pending memory approved for publication - @jnmonsanto

User expressly requested a Conventional Commit and push without later pending
memory content. Approved exact message:
`docs(memory): record release publication and PR handoff`; five modified memory
records only, existing task branch/destination, no coauthor trailer or force.
Prior release outcome and full PR description are recorded. The approved
one-operation exception leaves the actual result/final reply in chat only,
not scheduled for later backfill. No current result is claimed in this
pre-execution entry. PR creation and merge remain outside authorization.

## 8 December 2026 - mixed release published and PR text requested - @jnmonsanto

Release `1d6a3f53866318ce3e42f50c0b9ea6017d9e0560` successfully pushed to the
existing task branch; exact message/parent, live remote identity and clean
staged/tracked/untracked status were verified after publication. GitHub accepted
the largest model with a 50 MiB recommendation warning. The daily log now
backfills that result and the exact prior final reply under the cutoff rules.
User next requested a thorough PR message targeting develop. Live comparison
confirms all three task commits, 135 files, develop at 658f893; description must
cover the accumulated training work as well as four mixed predictors.
No new PR/merge/push/experiment/deployment is authorized. Ordinary mandatory
memory writes resume and are uncommitted.

## 8 December 2026 - @jnmonsanto - Mixed release prepared for commit/push approval

UserconfirmedGitHubbranchpublicationandlatermanualPR,notVMtransfer.
Afterlegacybundlequestion,replaceddefaultconfigs/finalistswith4selectedmixed
models,audits/experiment;removed10legacyblobsbutretainedGit/completedrunhistory.
Contractcheck/4CPUsyntheticinferencespassed;36tests/1skip,Ruff,174links.
Changedonelegacytestfixtureassumption,notapplicationcode/workflows.
README/adoption/handoff/reportcurrentstatusesupdated. Exactcommit/pushapproved,
executionpendingcutoff;usercreatesPRlater.
Previousmerge3f5c29ccleansuccessfullybackfilledfromtools/chatthisinteraction.

## 8 December 2026 - @jnmonsanto - Approved pull/merge from develop

Fetchsuccessorigin/develop658f893,1ahead/8behind. Userapprovedexplicitmergecommit
chore(merge): integrate origin/develop CI runner updates,nocoauthor,nopush.
ResolvedoneCIoverviewconflictwithoutwholesaleeither-sidechoice: detailedflight
architecturekept,upstreamselfhostedrunner/nosudofactsintegrated. Incomingdecision
attributionunknownretained;noincominginteractionlogsfound.48affectedtestspassed.
CurrentREADME/usage/plantopnotesaligned. No mergecommitresultclaimedbeforecutoff.

## 8 December 2026 - @jnmonsanto - Approved commit preparation, outcome pending

UserrequestedConventionalCommit/noCo-authored-by;approvedexactmessage
feat(training): generalize model studies with DVC and categorical support
andfullaccumulatedscopeincludingtaggedDeliveryworkflow/earliermonitoringdocs.
Agentread-onlyscopeinspectionused;noimplementationchanges. Nopushapproved.
Rufflaia_flights/scripts/training/paralleltestpassed,mypy50sourcefilespassed;
prior79GPU/protocolregressionsanddocumentaryverificationretained.
Precutoffrecordsrefreshed;successresultsandfinalreplydeferredfornextbackfill.

## 8 December 2026 - @jnmonsanto - Completed categorical comparison documentation

UserrequestedREADME/documentationfollow-up andaskedwhetherpreviousfrozenmodels
remainforfuturecommit/push. No commit/pushauthorization inferred.
UpdatedREADME/twotopicreports/temporalguide; generatednewcategoricalreportfolder
withresultsJSON,comparison/learningcurve/perseedCSVs,selection/experiment/identity.
Verifiedbothstudiesfull/selectedbundles,frozenpredictorsnotloaded.
172links,60seedmetrics,28comparisons,12aggregatesandprovenancehashespassed.
Documentedpriorselected113.03MiB/new293.68MiB withnewlargest260.70MiBstorage
blocker. Allmodelsremainignoredlocalartifacts;releasefilesuntouched.

## 8 December 2026 - @jnmonsanto - GPU isolation and fresh authorized restart

After diagnosis-only exchanges, user explicitlyapprovedcode/tests/newoutput
rerun at02:11:59UTC. Addedopt-in GPUfit/probe disposablechildren/sharedparent
watchdog, explicitnativechilddeath→boundedCPUretry; CatBoostpinnedhost/.4GPU
fraction injected at executionboundary, neveruserGPUmodelparams orCPUretry.
79tests passed across78regressions and1realGPUtest; Ruff/mypy50files passed,
10configsvalidated. Sevenexistingcoveredpaths changed,75unchanged.
Original1546completedfoldtasks retained withoutmigration.

Freshlocalrun started02:22UTC,PID2140728, detachedshell
categorical-isolated-study. Newoutputartifacts/temporal-categorical-isolated-2026-12-08.
Initialcheckpoint running/samplingverified02:23UTC. No completedresults yet,
noDVCpull/VM/MLflow/commits/pushes. Source/config frozenafterlaunch. See dailylog
forpreciseoperations andchronologyreconciliation ofone misplacedvalidationentry.

## 8 December 2026 - @jnmonsanto - Fixed categorical grid implementation

User approved opt-in extension and chose128settings/family after clarification.
Added fixed_encoding schema/recipe/planning/selection and strict frozen audit
support, separate temporal-categorical preset and focused tests. Reused existing
feature representations/GPU-first/weighted fallback/cache/checkpoint/learning
curves/export plumbing. Existing compact/temporal-large configs unchanged.
Updated README/compact/temporal guides; completed studies preserved.

84passed/1skipped targeted tests; Ruff/mypy69files;12configs;153links;
old/new plans and fourexisting frozen bundles verified without loading models.
Initial verifier projection bug and later overly strict test proxy were fixed;
failures/results retained in attributed daily log. No full experiment launched.
[Checkpoint delta](snapshots/2026-12-08-fixed-categorical-delta.tsv):
eightcovered files modified,onepreset added,73covered paths unchanged.
Boundary01:22:48+00:00:samebranch/HEAD8458031,59modifiedtracked/39untracked,
emptyindex/all582flagsH. Separate launch/data-source decision still needed;
no restoration, VM/MLflow publication, commit or push performed.

## 8 December 2026 - @jnmonsanto - CI-grounded architecture documentation

Requested revision based on implemented CI. Traced four workflows and actual
called helpers; replaced obsolete cicd2 Iris overview with canonical current
architecture, two diagrams (including README), stage/event/resource tables,
frozen Q4/MLflow/GHCR/persistent staging/tree promotion and failure semantics.
Updated README plus nine existing docs; original planning/commissioning bodies
remain dated and explicitly superseded. No new architecture report was needed.

Documented warning-only regression, best-effort production alias, local-only
forwarding check, post-rollout nontransactional failures, production all-interface
default/no API resource flags and absence of manual Deployment/automatic CT.
No code/config/workflow/VM or remote changes; no model fit, commit or push.
242local link/anchor checks plus workflow/helper assertions/whitespace passed.
[126-path delta](snapshots/2026-12-08-ci-architecture-delta.tsv):
10authorized docs modified/116covered paths unchanged.
Git boundary00:45:19+00:00: same feature branch/HEAD8458031, empty index,
all582flagsH,59modified tracked/34untracked files. Preserve inherited work.

## 8 December 2026 - @jnmonsanto - Monitoring summary integrated

User supplied6_MONITORING_WORK_SUMMARY_PT.md,attributing implementation and
PR24/31/36/38/39work toBrunoSuDu. Preserved original;updatedREADME plusfive
existing monitoring/VMguides. v4labelshipping/modes/windows/grace corrected;
datedNovembercommissioning/cutover/IPincident distinguished from freshchecks.
Current source templates stilloldIP:documentedrisk,not a configuration fix.
No newfinalreport/applicationcode/service/VM/networktest or deployment.

Validation169links/anchors,13=9+4rules,currentwindow/retention/grace/support,
validsandboxcallbackJSON and46pathbefore/aftercomparison passed.
Only6docsmodified/40scopefilesunchanged(includingprovidedsource/history).
Checkpoint00:24:18UTC:samefeaturebranch/HEAD8458031,emptyindex,
53modifiedtracked/30untrackedfiles,all582trackedflagsH.
Fourmonitoringdocscheckpoint files added; source/previousmodelstudy preserved.
No commit/push; follow-uprequiresreviewedold-IPtemplatereconciliation.

## 8 December 2026 - @jnmonsanto - Thorough completed-study documentation

Continued December7 23:50 documentation request across Lisbonmidnight.
README and seven relevant guides now distinguish optionalDVC/defaultinput
semantics from actualoriginaldata study, completednewfamilies from mere adapter
support, and five-seed means from selectedartifact scores. Added
[report](../model-development/experiments/2026-12-07-four-models/REPORT.md)
plus six generated JSON/CSV evidence records:60seeds/12groups,fullpreserved
experiment,activefeatures,source/runtime/input provenance,exactselectedscores.

Validation passed231local links/anchors,allmetric/SD/recipe/population/rowcount/
sourcehash checks and roundednarrativetables. Fiftyrun-source identities and
prior config/test/notebook boundaries unchanged; no predictors deserialized.
Snapshot15documentation/evidence paths plusdelta andGitboundary recorded.
Branchfeat/model-training-configuration,HEAD8458031,emptyindex,
49modifiedtracked/25untrackedfiles,all582trackedflagsH at00:08:27UTC.
No application edits, experiment, datarestore, deployment, commit or push.
Logs preserve inspection KeyError corrections and partialpatch recovery.
Remaining decisions:~12%severeprecision/alertcosts,calibration/temporalwork,
deferredDVCrestore andseparatelyreviewed120217425bytebundleadoption.

## 7 December 2026 - @jnmonsanto - Four-model study completed

User-run original-data study completed23:43:07UTC. Read-only inspection verified
2352classifierfits(2292search+60final),60validationevaluations,82m20.68s,
20exportmembers/fourselectedcandidatecontract/hashchecks. LGBmeanmacroF1.386315
highest;Extra.384796/Cat.379646/Balanced.377258;severeprecisionstill12-13%.
Allresults/seeds/learningcurvesavailable in ignored local output, no report
creation or release operation performed during status request.
Selectedseeds42/44/45/46 in modelorderLGB/Cat/Extra/Balanced.
Do not treat reused2023validation as independenttest or auto-adopt artifacts.
Prior running-status and partial-results records retained in daily log.

## 7 December 2026 - @jnmonsanto - Preparing original-data four-model run

Requester asked setup/launch command, then deferred DVC because earlier
studies used original data. No restore authorized/performed. Verified original
21ZIP checksums/selection, unused output/log and existing runtime. Actual tiny
CatBoost CUDA and LightGBM OpenCL probes passed; active temporal preset selects
OpenCL since installed LightGBM lacks CUDA. Native weighted CatBoost GPU fit
with CPU prediction/pickle roundtrip passed.15temporaltests and exact explicit-
data dry-run passed. Guide/memory refreshed; no real study/commit/push.
User receives unbuffered foreground command with log capture and resume advice;
freeze source/config/data during run. Evidence in daily log.

## 7 December 2026 - @jnmonsanto - DVC default and GPU-first

Requested DVC future studies and GPU-first models. Clarified default-with-
override and confirmed preserving CPU-only ExtraTrees/Balanced RF after live
upstream research found no supported GPU drop-ins. Implemented CLI/notebook
DVC defaults/lineage with explicit non-DVC overrides and no implicit pull;
CatBoost now reuses shared GPU probe/lock/weighted CPU retry/budget reporting,
explicit CPU prediction. Active compact/temporal/generic retry caps
1625/3738/2733; logical candidate budgets unchanged. No model replacement.
135passed and54passed/2skipped overlapping focused suites; Ruff/mypy50,
131links, actual CLI plans and preserved notebook outputs verified.
Real GPU performance not tested. No flight run, original data restore,
dependency install, commit or push. Original local DVC mismatch remains.
See [daily evidence](interactions/2026-12-07.md).

## 7 December 2026 — @jnmonsanto — DVC inputs for local study

User requested DVC search/train/validation support, explicitly chose input/
lineage over dvc.yaml/model-output versioning. Implemented opt-in verified
development input mode with explicit fetch flag, portable checkpoint/full/
thin/prepared lineage and existing explicit-file compatibility.73focusedtests/
1skip,Ruff/mypy69/140links and seven historical bundles passed.
One selected-seed synthetic fixture initially used unsupported joint policy;
corrected to existing compact fixture, no policy relaxation. Helper relocated
into existing packaged data module after actual Delivery-copy inspection.
Current local restored directory does not match reviewed pointer; all ZIP
hashes match its local manifest, but directory MD5/total bytes fail.
No data modified/restored or real experiment launched. Resolve that mismatch
under explicit authorization before a real DVC-mode run; no VM/MLflow/
commit/push/PR action occurred.

## 7 December 2026 — @jnmonsanto — four-model temporal plan configured

User confirmed LightGBM + CatBoost + ExtraTrees + Balanced RF after explicit
four-versus-six clarification. Updated temporal-large preset/catalog/policies/
grids/budgets, preserving four windows/three sizes/five seeds/export200k.
Verified2364fits/636runs/60validation/20members/4VMcandidates.32targetedtests,
Ruff/schema/127links/whitespace and original temporal full-bundle verification
passed. Initial combined test exposed a fixture import/alias leak; corrected
only scoped test mocking and reran successfully. New estimate90–150minutes,
reserve3hours, is unmeasured and not a promise. No experiment was launched;
training/VM transfer/MLflow/commit/push/PR changes still need authorization.

## 7 December 2026 — @jnmonsanto — merged DVC documentation

User paused the prospective six-model study and requested README/relevant-guide
coverage of prior develop DVC merge. Eight topic docs now describe development
restore, distinct Q4 pointer, fail-closed frozen Delivery, MLflow directory
lineage and backup-based labelled-round exports/manual DVC review. VM1/VM3
commissioning assertions remain explicitly historical/unverified, not new
operational acceptance.207links/whitespace and prior31task hashes verified;
only README differs from prior generic checkpoint. No pipeline/source/config
changes or experiment/VM/data/remote/commit/push operation.

## 7 December 2026 — @jnmonsanto — generic training protocols implemented

Explicitly authorized configurable protocols plus CatBoost, ExtraTrees and
BalancedRF. User selected native CatBoost, explicit compatible per-family
policies/rejection and natural external input for internally BalancedRF.
Implementation adds version2 catalog while preserving all fourteen legacy
entries/version1 bytes and frozen bundles. Native preprocessing, cache backend
separation, catalog-bound resume identity and generalized strict export/Delivery
checks verified. Six-model opt-in plans1758fits, no real experiment started.
Parent implemented engine/preprocessing/contracts/docs; one bounded adapter
agent implemented registry/CatBoost/catalog/dependency/tests, then parent
installed missing pins and integrated/verified behavior.

546passed/23skipped; Ruff/mypy67/compileall, nine root presets and seven actual
historical frozen bundles passed. A first broad suite encountered source-change
identity guard during concurrent parent editing; re-run on stable source passed.
All code/docs/memory remain uncommitted atHEAD8458031; no new commit/push/PR edit,
merge, VM transfer, model adoption or MLflow publication authorized.
Next step is requester review and explicit choice/authorization of a study
or commit/push, not automatic fitting or updating PR43.

## 7 December 2026 — @jnmonsanto — PR43 created

Verified prior8458031commit/push outcome and deferred reply backfilled.
Explicit PR request fulfilled as
[PR43](https://github.com/LAIA-Project/LAIA/pull/43), featurebranch→develop,
full208-file branch and detailed technical/results/reviewer description.
Current compileall/Ruff/mypy67passed; hosted checks still running,
no approving review or merge verified. GitHub CLI installed/authenticated
after missing writer capability; no secrets pasted or logged.
Next: independent review and required checks, then separately authorized merge.
No additional commit/push, source or trained artifact changes.

## 7 December 2026 — @jnmonsanto — approved generic Delivery commit/push

Exact19-file local implementation/rename/tests/docs/memory scope approved,
message `feat(delivery): accept reviewed frozen training bundles`, no coauthor
trailer. Branch/destinationfeat/model-training-configuration onorigin.
Preparation verified remote matchesc31cce1; commit/push stillpending.
No model adoption/PR/merge/deployment. Successful post-cutoff results/final
reply must be backfilled next interaction; no extra cleanup commit.

## 7 December 2026 — José Nuno Monsanto — generic Delivery input

Approved implementation route: reviewed bundle in Git checkout. Local source
now verifies/stages matching embedded experiments, supported model families,
selected frozen seeds and required audits using existing strict contracts;
CI and Delivery share LAIA_FINALIST_MANIFEST with legacy default compatibility.
Full/thin staged, compact and temporal bundles pass read-only verification.
No actual bundle adoption, VM run, GitHub variable change or publication.
Broader regression273passed/1skipped; extended temporal preparation integration,
Ruff and mypy67passed. Final checkpoint follows this note's sampling boundary.
See [current input/adoption guide](../cicd/7_CONFIGURABLE_DELIVERY.md#reviewed-frozen-bundle-input--7-december-2026)
and [attributed actions/first-run repair](interactions/2026-12-07.md).

## 7 December 2026 — José Nuno Monsanto — temporal-large implementation

Implemented the expressly chosen all-policy 50k/100k/200k study, with200k
prespecified export. Opt-in [configuration](../../configs/training/temporal-large.json),
[rationale/runbook](../model-development/TEMPORAL_LARGE_SEARCH.md) and
[worklog](interactions/2026-12-07.md). Four expanding2022windows,48encodings,
three distinct encoding finalists/family,8-setting grids;2061CPUfits,
45shared2023evaluations,15full/3thin export members. Smaller weights remain
diagnostics. No claim of global optimality, independent2023test or solved
severe precision. Compact default and all66files in completedruns preserved.
Final source-frozen regression920passed/22skipped; Ruff/mypy66files,10configs
and historical bundle contracts passed. No real BTS run, Git commit/push,
VM transfer or MLflow publication. Next action is user-run experiment with a
new output directory; collect actual runtime/RSS and scientific trade-offs.

## Commit preparation — 2026-11-09T01:46:00+00:00 — jnmonsanto

Request: sync memory, then create one conventional commit describing everything
done. Memory is synchronized; the commit awaits approval of the exact message,
file scope, branch (`docs/intermediate-delivery-report`) and destination (local
commit only, no push authorized). Remaining handoff items: hosted variables
`LAIA_TRAINING_CONFIG`/`LAIA_FEATURE_SELECTION_POLICY` are unset or unverified by
this chat; real BTS training, runtime capacity of the 498,073-fit sweep and the
Overleaf upload are not done. See the daily log for corrections about file placement.

## Fold-local feature selection completed — 2026-11-08 — jnmonsanto

Implemented the expressly approved opt-in feature-source selection contract:
shared η²H/Cramér’s V scoring, shared balanced date-block samples, rank/stability
aggregation, strict policy artifacts, fold-local inner selection, outer and
final development rescoring/refit, expanded budgets, exact Delivery pinning and
MLflow evidence. README and related usage/model/feature/Delivery docs updated.
Focused related regression: 244 passed; one known notebook saved-output check
was intentionally deselected after reproducing its pre-existing-output failure.
Ruff, mypy and whitespace checks passed; no BTS training/full suite/VM/hosted
workflow/commit/push/GitHub write. Preserve the existing dirty checkout.

## Local replacement verified; publication requested — 2026-11-08 — jnmonsanto

Replacement `e26d696702385860189c4d8f4c11b61b34d142ff` is verified locally on
`codex/mlflow-actions`, with all 318 approved paths and previous message.
No push at that cutoff. Deferred outcome/reply backfilled at 03:39 interaction.
At 03:46 requester asks to commit remaining memory changes and publish to
same-name remote branch. Proposed Conventional Commit and five memory paths
require approval; no PR, merge, force-push or application change included.

## Prior commit verified; replacement approved — 2026-11-08 — jnmonsanto

3c48d7ea5dec318555935a224616ecfe2b0433b7 committed298paths with approved
message/no coauthor,20paths dirty,no push. Outcome now backfilled. User requests
undo local commit, stage/commit everything with identical message; revised
318path scope explicitly approved. Soft reset preserves all changes, ignored
data/environments/credentials not force-added. Replacement pending at cutoff.

## Commit requested; exact proposal pending — 2026-11-08 — jnmonsanto

Conventional Commit body prepared to explain features/models, two-stage
development/Q4 finalist selection, exact MLflow Delivery/Staging identity,
contextual migration/Iris retirement and chronological docs/usage/AI memory.
Scope reviewed against318actual dirty paths:298include20older independent
records/checkpoints preserved excluded. Earlier Q4 report included as separately
labelled historical evidence to keep study links intact. No commit/push or
staging before explicit exact proposal approval; request is local commit only.

## Best-of-family Delivery update — 2026-11-08 — jnmonsanto

Implemented requested two-stage selection/fullQ4 with optional cap. Each family's
best complete chronological-development recipe is searched/refitted before Q4,
then frozen predictors compete without retuning. Export copies exact Q4 winner.
See [baseline guide](../usage/6_BASELINE_DELIVERY.md) and daily interaction record
f65471d6-delivery-selection-clarification for question/answers, limitations,
failed validations and subsequent118passed checks. No actual flight workload,
shared MLflow/VM operation or Git publication performed. Existing superseded
commit proposal needs fresh full-scope review; no commit/push permission exists.

## Current notebook navigation — 2026-11-08 — jnmonsanto

Notebook renamed to [01_flight_feature_analysis.ipynb](../../notebooks/01_flight_feature_analysis.ipynb).
Use this path for current descriptive analysis and synthetic notebook tests.
Historical transcripts/hash snapshots preserve original names/provenance.

## Stage7 completed locally — 2026-11-08 — jnmonsanto

Prompt `ok move on to stage 7` explicitly approved final documentation/proposal,
not Git/VM/remote operations. Four dry-run budgets26/925/900/1751 verified.
See current commissioning guide and exact commit proposal/scope. Existing task
branch matches local origin/develop snapshot,no Stage7 fetch. Index empty; old
sync/operational records excluded and retained,so proposed commit intentionally
cannot clean the whole checkout. Main's push trigger is automatic, not the old
Iris/manual guide assumption. Workflow bootstrap requires separate reviewed
authorization,as do specific settings/real BTS/VM/commit/push/PR actions.
No real new utility/capacity evidence, no source changes, no commit/push occurred.
Continue only after user chooses the next expressly authorized operation.

## Stage6 configurable Delivery complete — 2026-11-08 — jnmonsanto

Approved local all-model Delivery/runtime integration complete. Required reviewed
training JSON, explicit empty minima allowed by requester, aggregate winner/
exact artifacts and config/model/registry/Staging checks implemented.
Software688 passed/21 opt-in skipped, actual CPU serving14 families passed,
actual training image1 passed, actual localhost MLflow2 passed; lint/types/
schemas/workflow validation passed. Images cleaned, no real BTS/new winner
quality claim/VM/remote/Git writes. See [guide](../cicd/CONFIGURABLE_DELIVERY.md).
Next gated Stage7 commissioning/evidence/safe proposal; no commit/push implied.

## Stage 5 feature-only notebook complete — 2026-11-08 — jnmonsanto

`continue` approved Stage5 only. Feature-only notebook/provenance/manual raw
shortlist implemented; duplicate tournaments and four temporary exports removed,
durable fitted class paths and exact frozen Delivery preserved. Full suite663/6
skipped, real synthetic notebook/no-fit/future-label tests and actual temporary
MLflow2 passed; static/schema checks passed. No real BTS winner assertion or
VM/build/remote/Git writes. See [guide](../feature-engineering/FEATURE_ONLY_NOTEBOOK.md).
Next separate approval: Stage6 selectable Delivery/Staging/runtime admission.

## Stage 4 contextual migration complete — 2026-11-08 — jnmonsanto

Approved contextual migration/compatibility and five exact Iris retirements are
complete locally; root `test_api.py` removal received additional explicit approval.
Final full pytest640 passed/6 skipped, relocated localhost MLflow2 passed,
lint/type/schema/workflow/editor checks passed. All14-family legacy fitted paths
load in fresh recursive runtime contexts using trusted synthetic artifacts.
See [layout](../planning/CONTEXTUAL_REPOSITORY_LAYOUT.md). Notebook unchanged;
temporary exports and consumed feature tournaments remain until approved Stage 5.
Frozen Delivery remains until approved Stage 6. No BTS study/VM/build/remote/Git
write performed. Preserve dirty unstaged work; no index flags changed.

## 2026-11-08 Stage 3 — jnmonsanto

User `continue` approved Stage 3 after Stage 2 completion. Local shared nested
chronological engine, all-seed ranking, configured thresholds/budgets, single
final-seed winner refit and explicit MLflow adapter completed. Research duplicate
engine removed; frozen Delivery policy unchanged. Full suite631 passed/6 skipped,
focused120 passed; real temporary MLflow exact-winner/config-hash and frozen-alias
tests passed. [Daily record](interactions/2026-11-08.md) retains failure/correction
and exact-reply evidence. No commits/pushes/VM changes/moves/deletions/notebook
rewrite. Stop for explicit Stage 4 approval; preserve all dirty work.

## 2026-11-07 Stage 2 — jnmonsanto

Seed/runtime decisions approved; model/configuration implementation completed
locally. See [stage evidence](../planning/UNIFIED_FLIGHT_TRAINING_REORGANIZATION.md#stage-2-completed-locally--7-november-2026).
Registry includes Gaussian LDA, separate Fisher centroid rule and CPU LightGBM;
sampling count expansion, fixed classifier/refit seeds and grid declarations
validated. Grid execution explicitly blocked pending Stage 3. Full regression
606 passed/5 opt-in skipped; final thread-budget patch 75 affected tests passed.
No commits/pushes/VM changes, notebook rewrite or path removal. Continue only on
new Stage 3 approval; preserve pre-existing dirty work and unchanged frozen Delivery.

> Consolidated refresh at 2026-10-25T12:57:34.252764+00:00, requested by jnmonsanto: read the [current context](CONSOLIDATED_CONTEXT.md), [interaction catalogue](INTERACTION_CATALOG.md) and [coverage record](REFRESH_COVERAGE_2026-10-25.md). Historical sections below retain their original scope. Active branch `model-feature-engineering`, HEAD `6e2c3cf`; nine staged memory files preserved.

Recorded 2026-10-20 for **José Nuno Monsanto** (identity confirmed during setup). Original pre-setup message timestamps are unavailable. Sequence below is known from visible chat; recording dates do not establish original action times. [Historical chat](interactions/HISTORICAL_CHAT.md) preserves visible prompt/reply wording; [daily record](interactions/2026-10-20.md) covers this setup. This file is a summary/action register, not a verbatim transcript.

## Known sequence before memory setup

1. User initially said their group was group 6 from `groups_v2.pdf`, and requested all project-folder documents under `docs` ahead of bringing in a Git repository. The parent workspace root was `/mnt/Data/LAIA` with `PL`, `Project`, `T`, `Topic Review` and protected hidden environment folders.
2. Assistant inspected root/files. Initial `pwd && rg … && ls` stopped at rg's no-match exit 1. Follow-up `ls`/`find` succeeded. An unbounded recursive find traversed lab `.git`/`.venv`, producing a heavily truncated listing; that output was not a useful complete inventory. Assistant moved all four root material folders beneath parent `/mnt/Data/LAIA/docs/`, preserving structure, and generated a README mentioning group 6. This was broader than just the later Project directory.
3. User explicitly requested undo and disregard. Assistant restored `PL`, `Project`, `T`, `Topic Review`, verified/generated README content before removing it, and removed the now-empty parent docs directory. The first reorganization and its group note were undone. Do not restore it as an active plan.
4. User manually reorganized documents inside `/mnt/Data/LAIA/Project/docs/` and asked for folder analysis/context update. Assistant enumerated folders and Markdown headings. Project root then contained only docs; folders: assignment, cicd, dvc, feature-engineering, meetings, model-development, planning, vm. No files changed in that inspection. The manual reorganization is user work; do not attribute its execution to the assistant.
5. User asked whether repository could be pulled directly into nonempty Project and combined with docs. Assistant explained clone refuses nonempty destination and suggested temporary docs move/merge. Later actual execution used a separate incoming clone instead, preserving docs in place.
6. User supplied `https://github.com/LAIA-Project/LAIA/tree/develop` and requested GitHub plugin use. Tool discovery listed GitHub metadata; initial contents fetch returned 404 and installed-repository search returned no accessible repository. Assistant reported access missing. No local source/docs changes or remote writes.
7. On user's retry, GitHub plugin contents read for develop succeeded. Root entries were `.github`, Dockerfile, app.py, model_data, requirements.txt, test_api.py, train.py; no docs conflict. Response contained temporary credential-bearing download URLs; do not reproduce them in persistent logs. Local HTTPS clone to `/mnt/Data/LAIA/.laia-incoming` first failed due sandbox DNS; approved network retry reached GitHub but failed because local HTTPS credentials were absent. No checkout imported at this stage.
8. User confirmed SSH was configured. Local SSH clone first failed sandbox DNS, then approved network retry succeeded. Clone selected develop from `git@github.com:LAIA-Project/LAIA.git`. Assistant moved all incoming checkout entries (including its `.git`) into Project only after checking destination conflicts, removed the empty incoming folder, and verified SHA-256 hashes of all 14 existing docs were unchanged. Final `git status` reported `develop...origin/develop` and `?? docs/`; remote fetch/push URLs SSH. No commit, push or remote mutation occurred.
9. User requested this portable AI instruction/memory system: all-file inventory and reading, all visible parent-chat context exported, every interaction/action logged with identity and independent authorizations. New target Codex project is rooted solely in Project. Assistant read source/documents, identified inconsistencies and created root rules plus docs memory. See daily record for exact request and results.

## Bootstrap attribution and actual state

Initial local Git configured name was José Carvalho; configured email was observed but is not duplicated in memory. Group roster lists José Nuno Monsanto. Assistant asked which identifying name to use; user explicitly replied **José Nuno Monsanto**. Apply this confirmed attribution to this chat's records; GitHub username remains unknown. Other group members' activity is only documented by existing minutes/actual Git history, not guessed from this conversation.

Local checkout baseline commit is `4429874` (full verified hash in repository state). Git history predates this assistant's clone and is authored by Miguel Santos in the observed seven-commit log. These are existing commits, not assistant-created work. No live PR list/settings/deployment/runners were inspected in bootstrap. Remote-tracking develop reflects the clone, not a new fetch at memory setup.

## What cannot be exported as a complete record

- Other chats or sessions that produced October 12–18 plans/runbooks are not available in this visible conversation. Their existing documents are retained as artifacts and their stated dates/history summarized with source attribution.
- Original message/action timestamps for earlier chat exchanges are unavailable. Keep known order and mark unknown times; do not substitute mtimes or Git authorship dates.
- Hidden reasoning and system/developer instructions are excluded. Sensitive credentials, unnecessary emails, unrelated roster personal data and temporary signed download URLs are excluded/redacted.
- Binary model internals and PDF visual annotations are not fully reconstructed by the safe inventory. No VM deployment or workflow success can be inferred from the documents.
- The earlier undo/disregard request remains part of factual history. The later explicit request to export everything authorizes documenting its existence, not reviving canceled work.

The new project can use these files without access to the parent chat. They provide source navigation, exact available message history, honest action summaries and gaps; they do not claim product-global/private memory was changed or that a new Codex project was created automatically.

## VM expansion review — 2026-10-22T10:16:12.613993+01:00 — José Monsanto

José Monsanto performed guided disk expansion on all three VMs; final root sizes .202 48G, .166/.230 23G, all VG free 0. Screenshot evidence and exact replies in interactions/2026-10-22.md. No code change or assistant SSH execution. Preparing docs-only commit proposal; approval pending. Prior 2026-10-20 cutoff exact final reply and remote-push evidence unavailable; local history only establishes commit 25e67cd and merge d589a50.

### Approved VM documentation commit/push cutoff — 2026-10-22T10:20:33.912373+01:00

José Monsanto approved `docs(vm): disk expansion across all three VMs`, eight memory paths. Refreshed origin/develop unchanged at d589a5047dbdd01c2349bd810c19fe852664169c; created codex/vm-disk-expansion preserving records. Commit/push outcomes pending; successful results deferred to next interaction. Prior proposals pending statements superseded by this approval.

## 24 October 2026 — VM1 release permissions — brunodu

brunodu supplied an English infrastructure handoff, then explicitly requested Chinese replies. The handoff authorizes minimal Delivery/Staging fixes, local checks and documentation; actual commit/push/merge/rerun/deployment remain unapproved. Preserve the reported manual-server provenance separately from repository changes.

Fetched develop and created codex/fix-release-directory-acl at 9463b12 without dropping local intake records. Exactly two source lines add -m 0770. Local WSL Linux ACL validation passed for fresh and existing shared directories under umask 022/077; legacy 0755 directories cannot be repaired by the nonowner Staging account. YAML parsing and eight Bash syntax checks passed. No VM connection, training, build, workflow execution or external write occurred in this exchange. Detailed evidence: ../vm/VM1_RELEASE_PERMISSIONS_2026-10-24.md and interactions/2026-10-24.md.

Consolidated incoming José Monsanto records and appended brunodu's previously deferred 22 October read-only exchange. Existing 664c231 disk-expansion commit is verified in fetched history; missing original post-cutoff reply/push-verification evidence remains explicitly unavailable. No authorship inferred from Git configuration.

### 24 October local-commit approval — brunodu

Approved the prior exact subject and 13-file scope for one local commit only. Existing source/checks unchanged; Git author configured as Bruno Su Du, requester independently confirmed as brunodu. No active local hooks/custom hooks path. Actual commit hash is unknown before execution; observe it after the logging cutoff and backfill next interaction. Push and all other remote mutations remain unapproved.


### Push-only continuation — 24 October 2026 — brunodu

Backfilled the verified da975b4 local commit and exact previous final reply under BDU-20261024-12. User requested push, independently of prior commit approval. Destination is the same task branch on origin; remote ref absent at read-only preflight. Publish the existing commit only. No extra commit/amend or remote PR/merge. Routine backfill makes memory dirty; preserve it and report it rather than claiming a clean checkout.


### CI/CD ownership outline — 24 October 2026 — brunodu

Backfilled verified previous task-branch push and exact reply. User requested only a simple detailed ordered outline, preserving collaboration interfaces for model/API/other owners. One read-only subagent independently checked sequencing; parent centralized logging, no concurrent writes. Outline emphasizes Docker-context exclusion before develop merges that auto-publish, and controlled default-main workflow definition updates before using revised workflow_run behavior. No code/remote state changed in this planning turn.


### Existing-interface CI hardening implementation — 24 October 2026 — brunodu

Implemented requested independent local portions of steps 2–5, retaining four stages and original Iris training/API code. New allowlist/context/fresh-model/smoke helpers and tests; exact dependencies and image digests; hosted no-publication CI; trusted handoff checks; manual-only production definition. Twenty-four Linux tests and container/context identity/API checks passed locally. Full evidence and proposed PR body in ../cicd/CI_VALIDATION_AND_COMMISSIONING.md. No GitHub settings/write, new commit/push/PR/merge, Actions rerun or VM connection in this turn. Prepare exact commit/push/PR request; peer review and real integration are still necessary.


### 24 October hardening approval and PR provenance — brunodu

Approved new Conventional Commit/push and the preceding PR proposal. Created PR #9 before final cutoff so its actual URL is included in records, then prepare the same approved 27 paths for publication. Initial PR head da975b4 will update after push; do not report new code remote before verification. No source modifications/retest needed this turn. Commit/push/new-head/CI outcomes pending; no merge or real VM chain authorized.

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

## Project environment recreated — 2026-10-25T18:52:26.381646+00:00 — jnmonsanto
Explicitly authorized recreation completed: `.laia-venv` usesPython3.10.22 with71compatible packages from requirements-flight-dev.txt; full148-test suite passed/3existing Docker image-gated skips. Old verified standard nonsymlink `.venv` removed after replacement checks; new folder ignored inGit. Activation verified only in assistant child shell; external VS Code terminal/kernel still requires user selection/activation. Original index/flags preserved; no commit/push. Runtime folders excluded from checkpoint coverage.

## Flight-stage commit/push proposal — 2026-10-25T20:50:02.637613+00:00 — jnmonsanto
Prepared exact53-file proposal `feat(features): add leakage-safe flight feature experiments` on model-feature-engineering to origin/model-feature-engineering, including pending session memory. Live ls-remote confirms develop6e2c3cff25f8c2f6c8bf2a77bbf73782436979d0 and no destination branch; no fetch/merge. Approval pending under standing rules; index/flags untouched, no commit/push. See COMMIT_PROPOSAL_2026-10-25.md. Latest148-pass/3skip environment check reused after source-hash equality; data/environment/models/artifacts/credentials excluded.

- 2026-10-25T20:52:54.160905+00:00 — jnmonsanto — L03-COMMIT-EXEC-20261025-23: exact proposal approved ("approved. push"); 53-file scope/base/flags and tested non-memory hashes verified. Commit/push pending at logging cutoff; results deferred to next interaction on success.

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

## Fetch reconciliation — 2026-11-07T15:37:56.659833+00:00 — jnmonsanto

Fetched origin/main `2ceea3e` → `db21945f4bcd2a2d6c832ab675ac57d9c05cd737` and origin/develop `3a604f3` → `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`. Local HEAD remains `2cd0e8bd75b7ffc460310e81e4bd48105a1592f3` on model-feature-engineering. No pull/merge/branch switch/source changes/commit/push. Remote-tracking observations only; live GitHub checks/reviews and current VM deployment not inspected.

Incoming history adds Miguel Santos's Delivery limits (4 CPUs/6g), removes temporary diagnostic workflows, and merges Bruno Su Du's delayed-label monitoring plus mount-order test correction (11853e7/878e04e, merge subjects #24/#25). Main and develop have identical Git trees; prior diagnostic-workflow tree mismatch is resolved in fetched source. Monitoring includes durable spool/central ledger, authenticated transport, flight-identity label matching, airline/origin metrics and drift, Prometheus/Grafana/Alertmanager, monitored rollout/CI. Historical reports say497 tests passed/6 skipped after fixes; no tests rerun in this fetch. Incoming November6/7 records and docs describe earlier VM commissioning, but pre-fix VM code/latest deployment remain unverified here. MLflow, final-model acceptance, real-label acceptance, release gates, retention/load/reboot/restore, notification destinations and drift calibration remain pending or require verification.

Preserved original remote November6 daily record and appended original November7 record with provenance to existing local intake; existing daily logs/local suffixes retained. Incoming project-state/findings/index additions retained with attribution. Historical open-PR/uncommitted statements are superseded only as to fetched Git ancestry; they do not prove deployment or required review. See interactions/2026-11-07.md and snapshots/2026-11-07-remote-interactions.tsv.

## MLflow local implementation — 2026-11-07T16:34:17.742036+00:00 — jnmonsanto

Approved task branch `codex/mlflow-staging` at fetched base `0eff0c4a3a2c77a43557dd4942befc82ea1a7b85`, worktree `/tmp/laia-mlflow-worktree`. Original checkout remains model-feature-engineering with its existing memory changes; staging empty and Hflags preserved. No commit/push/PR/VM/GitHub changes. Local changes implement12candidate validation-only search plus dummy, configurable provisional gates, MLflow run/model lineage, exact selected config/model/image linkage, staging alias after successful rollout/checks. HTTPS /mlflow sharedadmin setup uses Nginx BasicAuth, persistentPostgreSQL/artifacts, root-owned hostsecret preparation and trustedTLS/VPNallowlist. Main deployment/monitoring unchanged.

Validation: full512passed5skipped before last added host/TLS cases; final affected40passed; realMLflowHTTP1passed and HTTPS/authentication1passed; Ruff/mypy35/actionlint+ShellCheck/Compose/diff checks passed. No realBTS final-test evaluation. ServerPython3.12/PostgreSQL runtime, actual VM/runner deployment, TLS/VPN, capacity, reboot and restore remain unverified. Provisional .30macroF1/.05severeRecall/.01dummyImprovement need team calibration; base/service tags and dependency closure not fully immutable. User asked how to inspectHTTPS; commands supplied, output pending.

Evidence: task checkout `docs/mlflow/SETUP_AND_PIPELINE.md`, `docs/mlflow/LOCAL_VALIDATION.md`, daily event MLFLOW-IMPLEMENT-20261107-11. Nonsecret setup bundle `/tmp/laia-mlflow-vm-setup-20261107.tar.gz`. Temporary worktree/bundle must be retained until an authorized commit/publication or deliberate transfer; no automatic persistence guarantee beyond local files.

## Local MLflow work undone — 2026-11-07T16:38:47.581253+00:00 — jnmonsanto

User expressly requested undo of local work before VM installation. Removed codex/mlflow-staging branch (unchanged0eff0c4tip) and /tmp/laia-mlflow-worktree via authorized Git cleanup; removed isolated /tmp/laia-mlflow-staging source copy, three temporary dependency targets, mypy cache, setupbundle/manifest and three response files. Removed verified own pytest runs5/6/7/currentlink. Removed downloaded actionlintimage by exactdigest withoutforce; pre-existing Nginx image and all unrelatedDockerworkloads preserved. No disposableMLflowproxycontainer remains. Shared package-download cache was not swept because ownership of individual pre-existing entries cannot be established; original projectvenv was never changed.

Verified originalcheckout model-feature-engineering2cd0e8bd75b7ffc460310e81e4bd48105a1592f3 unchanged, emptyindex, allHflags, onlydocs/memory modifications; no taskbranch/worktree or /tmp/laia-mlflow* remains. Earlier implementation/runbook/bundle links are now historical and unavailable, not active deliverables. Candidate set and provisional gates from discarded local code are not binding VMrequirements. Keep original priorwork and append-only records/snapshots as evidence. No VM/GitHub modification, commit, push or newtestexecution. Next: guided installation onVM110.17.0.202, persistentMLflow/PostgreSQL and HTTPS/mlflow sharedadmin; VMHTTPS/currentinstallation/certificate/VPNsource details still pending.

### MLflow Actions local checkpoint — 2026-11-07T17:37:55.957981+00:00 — requester jnmonsanto
Local uncommitted implementation on codex/mlflow-actions (origin/develop 0eff0c4): Delivery tracks/selects/registers exact candidate; Staging approves matching registry version after rollout/checks and cleanup. Macro-F1 ranking plus required delay-precision gate; selection mode and all numeric thresholds remain unapproved/unset. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Final affected tests65 passed including real local MLflow roundtrip; earlier full suite517 passed4 skipped. Ruff/mypy/actionlint/ShellCheck pass. No VM/GitHub/commit/push action. Preserve concurrent holdout census evidence and all pre-existing memory.

### Superseding selection decision — jnmonsanto — 2026-11-07
User chose five chronological folds, logistic regression only, no minimum performance thresholds. Current code compares four encodings by mean macro-F1 over expanding whole-date development folds; Q4 holdout remains outside selection; dummy diagnostic only. MODEL_MIN_* and MODEL_SELECTION_MODE are no longer required. See docs/cicd/MLFLOW_DEVELOP_INTEGRATION.md. Local uncommitted edits; live verification pending.

### Offline feature-study revision — 2026-11-07T18:39:07.785507+00:00 — jnmonsanto
Revised notebooks/01_flight_features_baseline.ipynb:36 independent date/clock/scaler logistic configurations and10conditional ablations, five whole-date folds inside2022, manual reviewedproposal before2023report, no Q4. Added feature_study.py, numeric_scaling options(defaultstandardunchanged), ordinal_day extractor; no activeprofilechange. 528tests passed4skipped; notebook synthetic smoke allcells passed. Historical94embeddedoutputs preserved at ignored artifacts/feature-notebook-before-revision-20261107.ipynb; source output-free. New realflightwinner NOT established; earlier textual/all/logistic0.3774 provisional. Pipeline stillfourprofile comparison pending realstudy/reviewedrecipe adoption. GitHub variables/secrets user-reported configured; no newexternal action/commit/push. See docs/feature-engineering/BASELINE_FEATURE_STUDY.md.

## Five-seed feature-study continuation — 2026-11-07T20:42:50+00:00 — jnmonsanto

Responding to the request to repeat at larger sample size and five seeds, ran the live notebook through temporary copies using `.laia-venv` Python 3.10.22 / nbclient. Prespecified cap 10,000 per split; seeds 42–46. All five runs completed with all 36 encoding/scaler candidates. Each ran the same five chronological 2022 folds and ten conditional ablations. The notebook used the 21 development archives only; Q4 was never opened, and outer-period reporting remained gated off.

Aggregate `categorical/categorical/robust` led at macro-F1 0.318135 (seed SD 0.006351, 2/5 wins), only 0.000079 above second place. Four candidate settings led individual seeds; severe recall of the mean leader was 1.16%. Adding scheduled arrival yielded +0.004011 paired macro-F1 on average, positive in all seeds and 20/25 folds; not conclusive enough to freeze. No-scaling failed convergence in all seeds. Report/evidence under `docs/feature-engineering/BASELINE_FEATURE_STUDY.md` and ignored `artifacts/feature-experiments-20261107-n10000-*`. No source notebook, feature config, Delivery workflow or code changed; no tests rerun, commit, push or external write.

The temporary execution directory was automatically removed; per-seed evidence and the aggregate JSON/rankings remain. One malformed quoted read-only Git-status command returned a shell parse error and made no changes; a corrected command captured final state. A scoped documentation diff check passed. The broad historical interaction-log whitespace check still flags existing raw transcript lines; they were preserved without normalization. See `snapshots/2026-11-07-feature-study-5seed-{files,git,delta}.*`.

## Detailed five-seed feature report — 2026-11-07T20:55+00:00 — jnmonsanto

Added `docs/feature-engineering/FIVE_SEED_FEATURE_STUDY_REPORT_2026-11-07.md`, a standalone detailed account sourced from the five retained per-seed JSON files and aggregate CSV/JSON. It includes the complete 36-candidate per-seed macro-F1 table, winner metrics/fold scores, all nine successful ablations, paired arrival fold deltas, eligibility and temporal protocol, metric definitions, limits, and hashes. The report distinguishes this 2022-fold development evidence from the previously opened Q4 evaluation. No model selection, source/config change, experiment rerun, test run, commit, push or external write.

## Frozen baseline across training and release wiring — 2026-11-07T22:33:27+00:00 — jnmonsanto

Implemented explicitly requested categorical/categorical/robust freeze, named `categorical_robust`, for default local baseline and sole automated logistic candidate. Existing research profiles retained; full config/model exports stay paired. Delivery checks profile/scaler before packaging; existing release identity/MLflow alias flow serves that same artifact. Full suite 531 passed/5 skipped, plus real temporary MLflow roundtrip passed; lint/type/schema/workflow validation passed. Documentation: `docs/feature-engineering/FROZEN_BASELINE_CONFIGURATION.md`. No commit/push/BTS training/VM writes. Next publication requires safe scope review, approved task-branch commit/push, reviewed PR/merge to develop and coordinated default-branch workflow availability; not authorized/executed by this request.

## Configuration-driven research matrix — 2026-11-07T22:59:30+00:00 — jnmonsanto

User selected all listed classifier families, both numeric/full projection scopes and both Gaussian NB/QDA. Added separate research JSON matrices, runner, model adapters, probability capability and Gaussian/correlation diagnostics. Frozen deployment remains separate. Final full suite 589 passed/5 skipped, 58 research tests, actual local MLflow baseline roundtrip passed; lint/type/schema/workflow checks passed. Guide: `docs/feature-engineering/CONFIGURATION_DRIVEN_EXPERIMENTS.md`. No real BTS experiment, commit, push or live deployment; example all-model file requests 1,500 fold fits plus 300 optional refits and requires deliberate workload authorization.

## Memory synchronization — 2026-11-09T01:20:30.595236+00:00 — jnmonsanto

Current handoff reconciled in REFRESH_2026-11-09.md and PROJECT_STATE top: baseline676fits selector-off versus delivery498073fits selector-on; newer notebook/source-selection and completed roster supersede earlier chat snapshots. Retained outputs and738/21/12deselected evidence remain caveats; no current remote/VM verification. No commit/push/new implementation performed.

## LNCS intermediate report — 2026-11-09T01:36:36.319330+00:00 — jnmonsanto

LNCS report is complete locally and verified at docs/report/intermediate-report.pdf, source beside it and upload-ready ZIP. User specifically requested open Brave Overleaf project; external editor remains unmodified because browser operations fail even after reconnect. Do not claim publication/successful upload. Report can be loaded into template when browser capability recovers; no unrequested source/Git/VM action.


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

2026-12-06 — José Nuno Monsanto will run the compact study manually and reportcompletion. Verifiedall21developmentarchivesexist and shellpatterns *_2022_*.zip / *_2023_[1-9].zip matchthemexactly,excludingQ4. TestedtemporaryPythonexists; suggestednewoutput artifacts/compact-full-2026-12-06 doesnotexistyet. No traininglaunchedhere. Aftercompletioncompareper-familyfive-seedmean/sampleSDandvalidation-selectedmacroF1/severerecall withprior artifacts/staged-full-2026-12-06;checkinput/validationprovenance andreportfidelity/policychanges,thenupdateREADME/docs/memory asrequested. Preservecode/config/datawhile running/resuming;mandatorymemory/docsrecordsdo notaltertrainingidentity.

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

## VS Code Copilot continuation — 6 December 2026 — José Nuno Monsanto

Requested a copy/paste handoffprompt. Latestverifiedbranchfeat/model-training-configuration/HEAD1f698fa,dirtypriorworkpreserved,none staged. Prompt directsCopilottoAGENTSreadingroute/currentmemory/livefiles, compactconfig/protocol/completedcomparison; captures975fitcompletion, mean/selectedmetrics, false-alarmtradeoff andscope/authorizationguardrails. No newexperiment or implementation task inferred; Copilot shouldsummarizestate/open decisions andawaitspecificnextimplementationrequest. Exactprompt preservedindailyinteractionrecord.

## Temporal-large completion and postprocessing — 7 December — José Nuno Monsanto

Implemented the expressly selected all-policy four-window 50k/100k/200k study;
prespecified 200k export. User launched and resumed it after terminal closure.
All search/final-fit/validation results saved. Exact bundle verification exposed
a new exporter averaging defect, repaired with express approval using canonical
mean_scores and aggregate-only saved-result postprocessing, no BTS retraining.
Full/thin/index contracts pass; originals and trained identity preserved;
original interrupted run state deliberately unchanged. Do not blindly resume
this output against changed source. Results and severe-alert limitations are
in the [study guide](../model-development/TEMPORAL_LARGE_SEARCH.md#completed-local-results-and-export-repair).
Same dirty task branch/HEAD retained; no staging/commit/push/transfer/publication.

## Report section 7.1 VM table and topology — 11 December 2026 — @jnmonsanto

Added recorded OS/CPU/RAM/disk/IP/runners/services table and inter-VM/release connections schematic, citing allocation/address history. Report is now39pages/14figures (original13shared withREADME); localPDF/LaTeX/ZIP and Overleaf updated. Live compile0errors/2packagewarnings and persisted source verified afterreload; localpages26–27 visually checked. Prior source fingerprint matched before overwrite. No VMprobe/change, codeedit, commit/push. [Checkpoint](snapshots/2026-12-11-report-vm-71.tsv).

## Actual Overleaf downloads added — 11 December 2026 — @jnmonsanto

Saved direct browser downloads underdocs/report: overleaf-export-2026-12-11.pdf(39pages) andoverleaf-source-2026-12-11.zip(17files/14figurePDFs). main.tex/allfigurebytesmatch currentlocalsource;ZIPCRCpasses. ExistinglocalPDF/packagepreserved; actualOverleafPDFdiffersinbytes fromlocalbuild. DownloadwaiterforZIPtimedoutbutexactnewDownloadsfilewasverifiedandcopied. NoGitstaging/commit/push. [Checkpoint](snapshots/2026-12-11-overleaf-download.tsv).


## Documentation commit preparation — 2026-12-11T15:26:17.507072+00:00 — @jnmonsanto

Documentation commit proposal prepared for @jnmonsanto on `final-steps`; exact one-line message `docs(report): reconcile project documentation and final report`, no co-author trailer; approval pending, no staging/commit/push. Four data/model-pointer paths excluded; checkout will remain dirty.


## Approved commit execution — 2026-12-11T15:28:21.158278+00:00 — @jnmonsanto

@jnmonsanto explicitly approved proposed documentation commit and push to origin/final-steps. Approved98-path allowlist unchanged except mandatory record refresh within listed paths. No co-author trailer; execution outcomes pending.


## Verified documentation commit and push — 2026-12-11T15:30:32.171238+00:00 — @jnmonsanto

@jnmonsanto approved commit+push completed:72564e2117e74438cffba80e5732cec7869ef16a, final-steps→origin/final-steps. Newremote branch created, tracking set, ls-remoteverified. No PR/merge. Exactmessage/scope/no-coauthor verified. Whitespacecheckfailure recorded under normal logging; four exclusions and memoryupdates pending locally.


## Draft documentation PR — 2026-12-11T15:33:35.406493+00:00 — @jnmonsanto

@jnmonsanto requested draft PR; created #53 https://github.com/LAIA-Project/LAIA/pull/53 with title docs(report): reconcile project documentation and final report. Verified draft/base/head/scope in create response. No duplicate openPR found beforehand; no merge or reviewrequests.


## VM credential removal — 2026-12-11T16:11:49.599050+00:00 — @jnmonsanto

@jnmonsanto requestedVMcredentialremoval; deleted docs/vm/vm-pws.txt locally. Commit/push/historyrewrite remainunauthorized; deletionpending. Do notrestorefile based onolderstandinginstructions.


## Shorter report and workflow synchronization — 2026-12-11T17:24:25.934646+00:00 — @jnmonsanto

@jnmonsanto requested report revision/shortening; completed35-page revision with hostedmoderation/authorization, perVMtriggerinventory, local-vs-published boundaries, authorstudentIDs,repoURL. Actualdownload docs/report/overleaf-workflows-2026-12-11.pdf equalsrootreport.pdf. Uncommitted; priorpendingworkflow/test/deletionwork untouched.


## Five-chapter report revision — 2026-12-11T17:43:08.290975+00:00 — @jnmonsanto

@jnmonsanto requestedassignmentfive-topicstructureandSTE-inspiredshortening. Completed23-page report from35, sourcewordtokens8803→4515 includingmarkup. Retainednecessarymetrics,methods,limits andall15visualassets; addedchallenge/response/limittable. Fullcommands/artifactinventoryremaininrepository. Noimplementation/releasechanges.


## Exact feature report table — 2026-12-11T18:03:36.144403+00:00 — @jnmonsanto

@jnmonsanto requestedexactfeaturetable inclhistory/probability. Verifiedsavedstaged/compact/fourmodel/categoricalwinners,originalthreefamilyreport,productionfeatureconfigJSON(nojoblibload),andpinned70b7675history/operationalsource. Preservedsemanticdifference researchcutoff-2h vsoperationalcallback/prior-day/request-onlytraffic. SourceprovenanceJSONadded; report/sourcepackage/rootPDFsynced.


## Early pilot logical-schema recovery — 2026-12-11T18:11:14.276946+00:00 — @jnmonsanto

@jnmonsanto requestedearlypilotfeature recovery. Recovered acquisitionlogistic cyclical+year/noarrival withMaxAbs; numericPCA95tree fullnumericprofile withconstantfilter/StandardScaler/PCA95+separatecategoricalbranch. Pinned3f5765dsourcehashes/fullprofiles inevidenceJSON. Table23rows,24pages, Overleaf/root/sourcepackageupdated; nofittedstatefabrication.


## Linkable report references — 2026-12-11T18:17:32.804596+00:00 — @jnmonsanto

@jnmonsanto requiredrepositorypathsincitationswithlinkablebibliography. Replacedbarefeaturepathwithcitefeatureledger; addedpinnedearlyschemassourceref; existingbibpathslinkedtopinnedHEADandabbreviatedfilenamesexpanded. UnpublishedJSONlinkmarkedpending.24pagePDFsynced.


## Latest report commit proposal — 2026-12-11T18:26:30.357484+00:00 — @jnmonsanto

@jnmonsanto requestedproposal andconditionalpushonapproval. Preparedexactlatestreport14paths+relatedrecords/checkpoints/proposal (28total); PR53freshlyverifiedopen/draft final-steps→develop. Approvalpending; checkoutwillremaindirty.

### Full-scope clean-checkout proposal — @jnmonsanto — 2026-12-11T18:31:47.479217+00:00

Supersedes report-only scope: all 46 pending paths are proposed, including workflows/tests, README/CI docs, DVC/model pointers, credential deletion and all memory/report artifacts. Exact message: `chore: finalize report, CI safeguards and artifact provenance`. Branch final-steps at 72564e2; normal push to origin/final-steps updates draft PR53 after explicit approval. No staging/commit/push performed. Changed-policy checks14passed; broader selection35passed/1skipped/1failed(missing joblib). See [proposal](../planning/REPORT_COMMIT_PROPOSAL_2026-12-11.md) and [interaction](interactions/2026-12-11.md). Clean success requires logging cutoff and read-only post-success verification; outcomes deferred for next-interaction backfill.

### Publication approved, results pending — 11 December 2026 — @jnmonsanto

Approved all 46 paths and exact proposal message without trailer; normal push
to origin/final-steps updates PR #53, no merge. Focused checks rerun: 14 passed.
Scope and remote head verified, credential-pattern scan clear (not proof of
history sanitization). After the interaction-log cutoff, verify actual commit,
push and clean checkout read-only; backfill those outcomes and exact final
reply at the next interaction. Do not infer success from this intent entry.

## 2026-12-21 · [chore-1221](interactions/2026-12-21.md) · attribution pending

The [defense guide](../planning/DEFENSE_GUIDE.md) covers training, workflow
triggers, deployment and delayed labels. The [VM inventory](../vm/1_VM-configs.md)
records the December update. Fetched develop 8b96572 and local main 9119f8c
have identical trees. No incoming interaction changes or conflicts. Check the
daily log for approval and the publication cutoff before inferring PR status.

Attribution confirmed for this update by @jnmonsanto in the [daily log](interactions/2026-12-21.md).

## 2026-12-21 · @jnmonsanto · [Actions follow-up](interactions/2026-12-21.md)

[PR #61](https://github.com/LAIA-Project/LAIA/pull/61) merged as 4391223.
Its push CI succeeded while Delivery was disabled. The subsequent GitHub
settings change re-enabled Delivery and Deployment. Staging was already
active. No rerun or release was initiated during this work.
