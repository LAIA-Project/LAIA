# Scientific report and README reconciliation — 11 December 2026

Requester: @jnmonsanto. Exchange: REPORT-REVISION-20261211.

## Accepted decision and live repository

The requester confirmed non-release of the historical/probabilistic two-stage
model and retention of the existing production approach because insufficient
time remained to commission CI/CD, DVC, MLflow, monitoring and common feature
history across local development, VM Q4 replay and production. Preserve the
research results as qualified future work requiring exploration and compute.

Observed branch final-steps, HEAD264dc08. Existing README/domain/memory changes,
data/raw/bts.dvc and untracked model pointers were preserved; no Git mutation.
The four-family mixed bundle in configs/finalists is distinct from retained
production and from research code pinned to70b7675.

## Reconciled evidence

The last successful production record identifies tree42/MLflow11, exact-artifact
Q4 F1 .33267561745383517. ExtraTrees45/MLflow13 won the later1,725,357-flight
Q4 comparison at .3519296614 and reached staging. Neither record is a new live
VM check. Delivery/Deployment status remains the dated11December observation.

Compact improved minority recall over staged/LDA but false severe alerts
remained high. Mixed 200k mean leader LightGBM=.386315; chosen-seed leader
ExtraTrees45=.386895. Categorical restriction/larger grids did not uniformly
improve results. Seeds42–46 in these later studies share fitted rows and vary
classifier randomness. The older November .318135 study instead varied
reservoir seeds with fixed classifier seed; its SD includes sample variation.

Ten-aggregate and kernel/router paired gains were small (.001854/.002413 F1).
Matched enriched flat LightGBM=.406953 beats cascade=.404415. The operational
.426893 rule was selected using reused validation labels (203 true severe,
995 false severe,552 misses); it is in-sample policy selection. No new-model
Q4 result or historical/cascade staging/production rollout exists in this
reconciled evidence. Runtime72.636s remains above30s target; future store
assembly31.943s is neither complete-request latency nor target-VM acceptance.

## Reading and coverage

Read current instructions, root README sections, memory rules/state and recent
interaction evidence, lifecycle/CI/DVC/monitoring guides, assignment PDF,
October/November pilot/holdout/five-seed reports, December staged diagnosis,
compact/temporal/four-family/categorical reports, numeric JSON/CSV and actual
owning current/pinned feature/runtime/release source. Pinned70b7675 research
reports were read directly with git show; no branch switch or fetch.

An inventory of172 nonsecret narrative/config/record text files (8,908,793bytes
at inventory time) is saved at ../report/evidence/context-inventory.tsv.
It is a corpus inventory, **not a claim that every line of all historical logs
was manually read**. Task-relevant sections and owning evidence were reviewed;
large truncated reads were followed by focused reads. Unknown historical
transcripts/attribution are not reconstructed. Prior successful-cutoff records
were inspected through the latest daily-log tail; no new missing deferred
successful operation was inferred. Earlier gaps remain explicit history.

## Deliverables and verification

Root README adds all13 shared figures, early/staged/enriched feature tables,
result explanations and future feature-store requirements. Its52-section
contents and206 local links/anchors pass. Earlier request not to link the old
source report in README is preserved.

Report rewritten as one final scientific narrative (legacy path
../report/intermediate-report.tex),38LNCS pages,13figures, mathematical
contracts/architectures, feature/result tables, experiment evolution and limits.
The old checked-in local report was26November pages; the live previous edition
had50pages. This revision reconciles them rather than treating local source as
proof of live content. The existing Overleaf project was updated through UI
upload of main.tex+13PDFfigures. Existing class/projectREADME and sharing
settings preserved. UI confirmed38pages,Errors0,Warnings2(aliascnt/amsmath),
nooverfull/undefinedreference warnings; full reload retained final source,
all13assets and successful compile. Earlier source remains in Overleaf history.

All38final local pages rendered; five contact sheets visually checked, plus
selected full figures and live PDF. No observed clipping/overlap. Local compile
has one amsmath package warning; Overleaf's installed class adds aliascnt.
Underfull spacing notices remain. ZIPCRC/source/13figure parity, saved numeric
consistency/confusion arithmetic and scoped whitespace checks pass. No software
test suite/training/inference/VMprobe/modeldeserialization run for authoring.

See ../report/README.md, source-manifest.tsv and figures/evidence. Temporary
rendering/QA helpers remain under /tmp, without project dependency changes.
No code/config/workflow/dataset/model mutation; no commit/push/deployment.
Mandatory project records make/keep the checkout dirty; all prior work retained.
