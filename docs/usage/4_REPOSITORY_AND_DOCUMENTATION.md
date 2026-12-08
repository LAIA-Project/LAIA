# Repository organization and chronological documentation

Created 8 November 2026. **Current paths are contextual; historical names in memory
remain historical evidence.** Use this guide and the rename map to navigate them.

## Implementation ownership

| Location | Responsibility |
| --- | --- |
| [laia_flights/data/](../../laia_flights/data/) | Archive iteration, eligible outcomes, splits, independent reservoirs and field/population counts |
| [laia_flights/features/](../../laia_flights/features/) | Raw schema/validation/extraction, deterministic recipes, descriptive studies and plots |
| [laia_flights/models/](../../laia_flights/models/) | Predictor wrapper and 14-family CPU classifier registry |
| [laia_flights/training/](../../laia_flights/training/) | Config admission, representations, chronological evaluation/search/ranking/final fit |
| [laia_flights/serving/](../../laia_flights/serving/) | Flask API factory and dynamic contract |
| [laia_flights/monitoring/](../../laia_flights/monitoring/) | Identity, durable store, delayed reports, authenticated transport/service/sink |
| [scripts/data/](../../scripts/data/) | Official BTS archive discovery/download/manifest |
| [scripts/training/](../../scripts/training/) | Experiment/Delivery/local-baseline CLI; legacy fixed trainer |
| [scripts/tracking/](../../scripts/tracking/) | Optional MLflow tracking/registration/alias adapter |
| [scripts/deployment/](../../scripts/deployment/) | Isolated contexts/workspaces, release chain, preflight, smoke, rollout/producer integration |
| [scripts/monitoring/](../../scripts/monitoring/) | Monitoring operator CLI and stack validation |
| [scripts/fixtures/](../../scripts/fixtures/) | Trusted fresh synthetic-model generator |
| [tests/](../../tests/) | Same contexts: data/features/models/training/serving/tracking/monitoring/deployment |
| [configs/training/](../../configs/training/) | Training schema and named procedure matrices |
| [notebooks/](../../notebooks/) | Feature-only evidence, not model tournaments |
| [deploy/training/](../../deploy/training/) | Isolated CPU training image |
| [deploy/monitoring/](../../deploy/monitoring/) | Central/producer Compose and observability configuration |
| [.github/workflows/](../../.github/workflows/) | CI -> Delivery -> Staging; separately reviewed main Deployment |
| [.dvc/config](../../.dvc/config), [data/raw/bts.dvc](../../data/raw/bts.dvc), [data/raw/bts_q4.dvc](../../data/raw/bts_q4.dvc) | Shared DVC remote and separate development/Q4 data pointers; archive bytes stay outside Git |

Root [flight_app.py](../../flight_app.py) is the serving CLI.
Four narrow flat compatibility modules (`model`, `experiments`, `research`,
`research_models`) resolve trusted legacy fitted-class paths to current packages;
they are not duplicate engines. Old flat script commands are retired: use
`python -m scripts.<context>.<command>`.

Iris `app.py`, `train.py`, its synthetic trainer, historical model and root endpoint
test were explicitly retired. Generated trusted flight bundles still use the
release model path; do not restore/load an Iris artifact merely to fill it.

## Documentation contexts

| Folder | Contents |
| --- | --- |
| [usage/](.) | Current how-to/config/training/serving/layout/operations instructions |
| [assignment/](../assignment/) | Professor's original assignment/roster, unchanged |
| [cicd/](../cicd/) | Automation designs, historical reports, current Delivery and commissioning |
| [dvc/](../dvc/) | Implemented data versioning, Delivery Q4 lineage, runner setup and manual evaluator-round versioning; commissioning limits are explicit |
| [feature-engineering/](../feature-engineering/) | Data/leakage contract, EDA, historical studies/freeze/current notebook |
| [meetings/](../meetings/) | Original minutes, chronological dates in filenames |
| [model-development/](../model-development/) | Current shared engine semantics and model-development evidence |
| [monitoring/](../monitoring/) | Architecture/operator/deployment/validation records; proposals remain nested |
| [planning/](../planning/) | Original plans/tutorial/annotation, redesign/layout/commit proposal |
| [vm/](../vm/) | Historical host/config/runner/permission runbooks |
| [memory/](../memory/) | Protected append-only history, inventories/state/handoff/checkpoints |

## Numbering policy used in this reorganization

- Number **narrative Markdown/text/PDF files within each immediate parent folder**
  from `0_` oldest, `1_` second oldest, etc. Each nested context restarts at 0;
  numbers are not global across all docs.
- Documented original dates and attributable session events take precedence over
  later imports/edits. Otherwise earliest tracked addition (`git log --follow`)
  is a fallback, not proof of an unknown original creation time.
- Same-date/same-import records without better ordering use basename order;
  known stage/report chronology breaks ties. Unknown times remain unknown.
- Original basename/case/extension is preserved after the prefix. No files were
  split/merged/deleted to achieve ordering. Forty-one existing narratives renamed.
- Initial usage guides were created together in explicit reading order0-5;
  [6_BASELINE_DELIVERY.md](6_BASELINE_DELIVERY.md) was subsequently added for the
  requested logistic encoding/projection release configuration.
- Decimal prefixes are deliberately **not zero-padded**, as requested. In folders
  with 10+ files use natural/numeric sorting: lexical sorting puts `10_` before `2_`.
- [documentation-renames.tsv](documentation-renames.tsv) records **old path, new
  path, ordering date and evidence**. Look up old links from protected memory/
  assignment without rewriting their historical text.
- Assignment/memory trees and [MEMORY_RULES.md](../MEMORY_RULES.md) were excluded.
  The protected credential note is explicitly unchanged; do not inspect its values.
- JSON/TSV machine interfaces remain at stable names/bytes by requester decision,
  including source manifest/OpenAPI and historical commit-scope TSV.
- Existing local topic narrative links/bare path references and README navigation
  were repaired. PDFs/minutes retain exact bytes; external historical links/
  content and protected-tree references are not rewritten.

## History versus current instructions

Older source reports preserve historical Iris, flat paths, earlier freeze/protocol
and VM claims. They are **not current operating commands**, even after numbering.
Use usage guides/current source, then consult dated evidence for provenance.

The prior Stage 7 commit proposal and its stable scope TSV describe a pre-rename
checkout. They are now **superseded for commit approval**: renames/new guides/
README materially change scope. No approval/commit/push follows automatically;
a future requested proposal must review the actual new paths and all preserved
unrelated work.

Future documents should use the next integer in their own context unless a
deliberate historical insertion/reindexing is requested. Do not renumber existing
memory or rewrite other contributors' history. All new narrative docs belong under
docs except the established root README/AGENTS entry points.
