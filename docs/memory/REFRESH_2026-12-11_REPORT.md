# Report synchronization — 11 December 2026

Requester: José Nuno Monsanto. Scope: documentation/memory and the existing live Overleaf report, project `6af1241c5d645cc783a060f0`.

## Reconciled development since 6 December

- Compact encoding/policy search was followed by four expanding chronological windows and 50k/100k/200k learning curves. The completed four-family 7 December study recorded 2,352 fits and 60 evaluations; LightGBM's 200k five-seed mean macro-F1 was 0.386315, severe precision 12.670%, recall 41.325%. The 8 December fixed categorical 128-setting follow-up did not improve LightGBM (0.383179); Balanced RF alone improved its mean. See the dated experiment reports.
- The 9 December matched historical-feature study improved mean macro-F1 0.380738→0.382592 and severe recall 42.384→47.550%, while accuracy and log loss worsened. The later duration-aware kernel routing study improved 0.383985→0.386398, with severe precision 13.256%, and took ~91 rather than ~35 minutes. These modest gains did not establish production usefulness.
- The 10 December five-seed matched flat/cascade comparison used separate 200k training, 10k calibration, 10k decision and 10k validation partitions. Flat LightGBM macro-F1 0.406953 exceeded LightGBM/CatBoost cascade 0.404415; severe recall was 7.95%/8.77%. Research replay assumptions, recovered failures and repeated validation are documented.
- A separate operational seed-42 cascade was recovered locally. Its original policy produced zero severe predictions. Later decision-weight searches used reused validation labels directly. Installed weights [1,3.5,6.481417095341909] yield in-sample macro-F1 0.42689268235843875, severe recall 203/755=26.887%, precision 203/1198=16.945%, accuracy 66.46%, and 995 false severe alerts. This is policy-selection evidence, not independent validation.
- The operational API, persistent callback/history ledger, optional separate verified seed, direct candidate/container and manual Q4 workflow are local implementations. Delivery is disabled in inspected source; cascade-specific Delivery/Staging/Deployment integration and commissioning are unfinished. Existing live service state was not verified. The operational candidate has no verified Q4/VM evaluation or deployment in the inspected records. Earlier project work did inspect Q4, so it is not pristine.
- Populated history is a release blocker: one real-candidate, synthetic-flight seeded request took 72.636 s (one CPU, 3 GiB; 550,398-row seed), above the 30 s target. Fast empty-history synthetic checks and unintegrated materialization prototypes do not establish readiness. January history handoff, safe retention/capacity and live feed availability remain open.

## Live inspection and provenance

Branch `feat/probabilistic-delay-features`, HEAD `264dc08`; extensive pre-existing unstaged/untracked work, no reported special index flags. No source changes, fitting, serialized-model loading, remote Git operations or deployment performed for this synchronization. Read current README, memory/state/latest dated log entries, reports, operational training/serving/availability and workflow source. Historical PR/deployment statements are retained as documented evidence, not fresh remote/service verification.

Independently hashed `models/operational-release/report.json`: `87919eb3e2f2b63329698b2c5589603a7e4ea2cf9568923b1c01cb48ff59dae0`. Its JSON confirms the policy-selection role, metrics, support and confusion matrix above. No model deserialization.

The live Overleaf editor contains the 69,121-character November source; its old PDF has 26 pages and the UI reports 11 compile warnings. Full source was read by editor select/copy, without mutation. The local November source has the same character count; exact byte equality has not yet been established. Report editing/compile outcome remains pending.

Evidence: [development history](../model-development/PROJECT_EVOLUTION_SINCE_PR_52.md), [operational work plan](../model-development/OPERATIONAL_CASCADE_WORKPLAN.md), [full hierarchical study](../model-development/experiments/2026-12-10-hierarchical-full.md), [operational policy diagnostics](../model-development/experiments/2026-12-11-operational-decision-diagnostic.md), and the [interaction log](interactions/2026-12-11.md).

## Live Overleaf update completed

The existing project's `main.tex` was edited directly in the in-app browser, expanded from 69,121 to 96,659 characters, and independently recopied from the editor after a full reload with exact equality to the pre-reload source. The date/abstract/evaluation status/conclusion were updated; six current sections cover search evolution, compact and larger studies, historical-feature evidence, matched cascade comparison, operational policy selection and release gates. November detail is preserved and explicitly labelled historical. Four new repository-evidence bibliography entries were added.

Overleaf generated a 37-page PDF with zero compiler errors and two template/package warnings (obsolete aliascnt and amsmath vec redefinition); no overfull boxes appeared in final diagnostics. Eight underfull spacing notices remain. Visual preview checked title/contents and matched-cascade results; the policy metrics were verified in the rendered PDF text. The export attempt did not return a successful download (browser control continuation expired); no local source/PDF export is claimed. Reload confirmed live persistence. The existing November files under docs/report remain historical artifacts and were not replaced.

Project: https://www.overleaf.com/project/6af1241c5d645cc783a060f0

## Repository artifact synchronization — 2026-12-11T09:56:55.917524+00:00

José requested downloading the current Overleaf PDF and source. Both exports now exist in docs/report: a fresh 37-page PDF and exact source ZIP; extracted intermediate-report.tex equals archive main.tex (96,664 UTF-8 bytes). Previous November artifacts are preserved in docs/report/archive/2026-11-09. ZIP CRC, hashes, PDF metadata/text and rendered policy-page layout verified. The earlier failed-export limitation is resolved by this later task; original failure records remain. See [edition/provenance guide](../report/README.md) and [artifact evidence](../report/overleaf-sync.json). No report narrative change, local TeX rebuild, code change, model execution or publication.

## Lifecycle report revision — 2026-12-11T11:09:02.761750+00:00 — José Nuno Monsanto

Reconciled the report with the 11 December lifecycle guide and README. Added historical Q4 evidence, corrected the last reported evaluator address and documented DVC publication, October seed provisioning, exact-source CI and Q4 admission, January seed transfer, matching-tree promotion and monitoring evidence limits. Inspected notebook code resolves conflicting docs: its bounded PCA/LDA cell is visualization only. Live Overleaf and repository PDF/source are synchronized at 40 pages. Archived the earlier 37-page revision. See [report guide](../report/README.md) and [artifact verification](../report/overleaf-sync.json).

## CLI and probability report clarification — 2026-12-11T11:14:25.719752+00:00 — José Nuno Monsanto

Verified the experiment chronology and added CLI output/selection and weighted historical probability details. Reconciled stale README notebook instructions with CLI ownership. Overleaf source reloaded and compiled to 41 pages with two warnings. Downloaded PDF and ZIP, verified CRC and source equality, and refreshed report hashes. See [report guide](../report/README.md) and [checkpoint](snapshots/2026-12-11-report-cli.tsv).

## Cascade decision and deployment validation — 2026-12-11T11:17:02.310694+00:00 — José Nuno Monsanto

README, lifecycle guide and synchronized report record the matched flat macro-F1 lead and the reason the cascade continued as an operational candidate. Added predictive, feature/latency and rollout/monitoring evidence requirements. The 42-page Overleaf revision is mirrored locally. No training or rollout. See [report guide](../report/README.md).

## Architecture and experiment map — 2026-12-11T11:28:59.006152+00:00 — José Nuno Monsanto

The README and 50-page Overleaf revision contain the CI/VM and model schematics, feature and result table, historical feature-store chronology, monitoring responsibilities, MLflow/DVC lifecycle and two protocol-qualified charts. [Shared guide](../model-development/SYSTEM_AND_EXPERIMENT_MAP.md) links lifecycle, DVC, MLflow, monitoring, VM and historical research evidence. The PDF and source mirror match the new Overleaf build. See [report guide](../report/README.md) and [checkpoint](snapshots/2026-12-11-report-system-map.tsv). This is documentation work and retains the previously documented commissioning status.
