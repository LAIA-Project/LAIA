# Implemented validation-seed selection and frozen VM handoff

## Mixed-study default bundle adoption — 8 December 2026

José Nuno Monsanto requested the **7 December mixed-feature study** for the next
CI/Delivery review, not the later categorical follow-up. The default
[`configs/finalists/manifest.json`](../../configs/finalists/manifest.json) now
selects LightGBM42, CatBoost44, ExtraTrees45 and BalancedRF46. It carries the
completed experiment and exactly four selected weights, plus all-seed validation
and selection audits. Legacy logistic/tree artifacts are no longer in this
current release directory; earlier Git history preserves them.

Contract verification does not load models; an additional trusted-artifact CPU
prediction smoke uses synthetic non-Q4 input, without fitting. A targeted legacy
compatibility test now generates its own legacy bundle rather than assuming
the current checked-in release must always use the old seed policy.
See [adoption and trigger boundaries](../cicd/7_CONFIGURABLE_DELIVERY.md#adopt-an-export).
Commit/push and the later user-created PR remain separate from this local
preparation; no VM transfer or MLflow publication is implied.

> Current local training: [compact encoding/imbalance search](COMPACT_SEARCH.md), with 975 CPU fits and five final seeds. Earlier baseline/staged examples below retain their historical or release-specific scope; local exports do not automatically replace reviewed release configuration.


Requested by José Nuno Monsanto on 6 December 2026. The staged experiment now
sets `selection.seed_policy: "best_validation"`. The policy is supported by
checkpointed staged exports, where every seed uses the same fixed validation
population. It is not silently applied to legacy experiments with different
per-seed validation samples. Omitted policy or `all_seeds_mean` preserves the
version2 legacy behavior and existing frozen release bundle.

## Additional study step — 7 December 2026

The opt-in [temporal-large study](TEMPORAL_LARGE_SEARCH.md) freezes a recipe on
four 2022 windows and compares five seeds at 50k/100k/200k training caps.
**200k is designated for export before validation**, not chosen from the
learning curve. Its full bundle keeps the fifteen 200k model members; the
selected-only VM bundle keeps three 200k predictors with the usual all-five-seed
audit per family. Thirty smaller-size members remain local under
`diagnostics/learning_curve/models/`, with all-size evidence in
`learning_curve.json`. Those diagnostics are not needed or claimed by the
selected-only VM manifest.

Use the matching temporal-large experiment for contract verification; do not
substitute compact.json or overwrite the old release. No new VM transfer or
publication is authorized by this implementation. 2023 seed selection remains
model-selection evidence; larger training caps do not make it an independent
final test.

## Local selection and inspection

Feature/projection/parameter selection remains confined to 2022 chronological
folds. The selected recipe is fitted for seeds42–46, then every trained artifact
is evaluated on the SAME fixed January–September2023 validation sample. Validation
is inference, not another randomized training operation. One fixed sampling seed
for that population suffices; evaluating only one trained artifact cannot choose
the best of five. The configured final train/validation caps remain10000records.

For each family select the member with the highest validation macro-F1, then
highest delay precision, highest severe recall and lowest numeric seed. The rule
is fixed before Q4. Save the actual fitted bytes; seed metadata does not justify
retraining a supposedly identical model on the VM. Models/projections are not
refitted and parameters are not retuned after seeing held-out scores.

The full local run retains all five predictors per model under `blobs/`, all
members and their scores/configurations/parameters/hashes in `validation.json`
and `manifest.json`, and per-metric validation means plus sample standard
deviations (`validation_std`, ddof1). `selected_member` records the selected
seed/hash per family. Selection recipe evidence remains in `selection.json`;
its `held_out_validation_used: false` describes **feature/parameter selection**,
not the later validation-based seed choice. Search evidence is itself journaled,
so completed resume preserves its original timing/provenance record while
`execution.json` can report the new invocation. Atomic JSON has canonical key
ordering to prevent meaningless hash/bundle changes after checkpoint reads.

## Transfer bundle and verifier

**Automated reviewed-Git handoff (7 December):** CI and Delivery now accept a
manifest selected by `LAIA_FINALIST_MANIFEST` (default
`configs/finalists/manifest.json`) and use its embedded reviewed experiment.
The bundle must be adopted into the tested checkout through a reviewed release
change; local training output is not automatically uploaded or published.
Keep manifest, blobs and required validation/selection evidence together.
Preparation verifies the entire source without loading predictors, copies
exact selected weights and audit files, and writes the matching runtime
experiment. A full temporal source also needs local learning-curve diagnostics
for initial verification; the exporter's selected-only source does not.
Legacy all-seed behavior remains. See
[input, adoption and runtime sequence](../cicd/7_CONFIGURABLE_DELIVERY.md#reviewed-frozen-bundle-input--7-december-2026).
No live VM run or new model adoption was performed by implementing this path.

New-policy manifests are **version3**, with `seed_policy: best_validation`,
`seed_selection_rule`, `validation_sampling_seed` and `artifact_scope`. There is
no global `deployment_seed`: different families may select different seeds.
The winning family's seed becomes the deployment seed only after VM comparison.

The complete local manifest uses `artifact_scope: all_members`. After verification,
export also creates an immutable content-addressed directory:

```text
<output>/
  manifest.json                 # complete local run; all five members/family
  validation.json               # all scores, selected pointers, mean/std
  selection.json                # 2022 feature/parameter search provenance
  blobs/                        # all 15 trained artifacts for three families
  vm-candidates/index.json      # path/hash of the current transfer manifest
  vm-candidates/<bundle-id>/
    manifest.json               # artifact_scope: selected_only
    validation.json            # all five validation records/family
    selection.json
    blobs/                     # only the three validation-selected predictors
```

The CLI returns `vm_candidates_manifest`; the notebook prints its path. Transfer
**that exact `<bundle-id>` directory**, not the whole local run or the entire
history of `vm-candidates/`. Preserve/archive the full local output for later
inspection of all five actual weights and runs. The VM copy contains all five
members' audit metadata but not the nonselected model files. Earlier immutable
bundle directories are retained; nothing is deleted to manufacture cleanliness.
A completed resume reuses verified fits/scores and can restore a missing copied
candidate from the intact complete local run without fitting again.

Verification recomputes the validation winner and seed mean/std, checks metric
validity, the validation-file hash and exact audit contents, the source catalog/
recipe/projection/feature exclusions and every member's canonical configuration.
The complete run requires all member hashes; the selected-only bundle requires
only selected artifact bytes and rejects extra model files. No predictor is
loaded by verification. Version/policy mismatches cannot downgrade a new bundle
to the old first-seed selection rule. These are provenance/integrity checks, not
an independent rerun of the empirical validation experiment.

```bash
# After local staged training/validation produces the frozen bundle:
python -m scripts.training.finalist_contract --experiment configs/training/ablations/staged.json --manifest artifacts/staged-run/vm-candidates/<bundle-id>/manifest.json --blobs artifacts/staged-run/vm-candidates/<bundle-id>/blobs
# On VM1, with the reviewed matching config/catalog/features and Q4 archives:
python -m scripts.training.frozen_delivery --experiment configs/training/ablations/staged.json --manifest /path/to/candidates/manifest.json --blobs /path/to/candidates/blobs --data /path/to/october.zip /path/to/november.zip /path/to/december.zip --output /path/to/q4-result
```

Angle-bracket paths above are placeholders. The verifier and VM entry point keep
legacy default config paths for existing CI/releases; pass the matching reviewed
staged experiment explicitly for this new policy. A release must adopt the new
selected-only manifest/evidence/blob directory **and** its reviewed experiment,
baseline catalog and source together. The checked-in old default release bundle
was not overwritten, and no live VM transfer/deployment was performed here.
The VM command includes the existing explicit tracking/publication behavior;
execution requires separately authorized release context and configured MLflow.

## VM comparison and MLflow

The VM evaluates exactly one frozen selected artifact per family on the same
complete eligible October–December2023 population. It never trains, retunes or
switches to an unselected seed after seeing Q4. Rank by Q4 macro-F1, delay
precision, severe recall, then model name. Copy the winning artifact's exact
bytes and feature configuration; record its selected seed and SHA-256.

MLflow code logs each candidate's own seed/hash and `q4_selected.*` metrics,
all five `validation_seed_<seed>.*` scores, validation means/std and full audit
metadata. These selected-artifact scores are not mislabeled as five-seed Q4 means.
Only the exact Q4 winner is registered by the existing publication flow; review,
staging and production promotion gates are preserved. No MLflow service write
or model-version registration was executed by implementation/tests.

Version2 legacy bundles still evaluate all members, rank families by mean Q4
scores and deploy the first configured seed. Their `q4_mean.*` logging is retained.
This compatibility does not change the new staged experiment's three-artifact rule.

## Scientific interpretation and what has actually run

Selecting the best validation seed is legitimate model selection, not evidence
that the seed number is inherently superior. Retain all-seed results and their
variation rather than presenting the maximum as typical performance. Validation
is now explicitly used for seed selection. If Q4 selects the promoted family,
Q4 is also model-selection evidence, not an untouched final performance estimate.
For that stronger claim, select the overall winner before Q4 or use a later
untouched evaluation period. See [Cawley and Talbot2010](https://jmlr.org/papers/volume11/cawley10a/cawley10a.pdf).

The prior real-data timing pilot did447fits including15finalrefits, but no2023
validation, Q4 comparison, VM handoff or MLflow registration. Those benchmark
artifacts are not validated release finalists. This implementation was verified
with synthetic training/validation/Q4 fixtures and mocked tracking; it did not
launch the full4350fit study. Counts remain15finalrefits and15localvalidation
inference evaluations; new-policy VM evaluations fall from15 to **three**.

## Current compact study — 6 December 2026

The notebook now defaults to `configs/training/compact.json` and `search_protocol: "compact"`. It keeps all predictor quantities, omits year/PCA/LDA from predictors and compares48 grouped encoding recipes ×three training imbalance policies on two fixed2022 chronological windows. The top2 encoding/policy pairs per family get eight regularization settings, followed by five final seed refits per selected family. CPU cap975fits(864screen+96grid+15final),495candidate/fidelity evaluations,15natural2023validation inference evaluations. Search fits up to10kactualtraining rows/window; final cap50k(49998ifexactthreeclassbalance). Allfive runs and per-class reports/counts are retained; only one validation-selected artifact per family goes into the verifiedthree-candidate VM bundle. A compact BTS experiment has now completed; no VM transfer has occurred (see completed results below).

Natural/weighted training shares rows; weights use only training labels. Balanced class reservoirs draw unique eligible flights within each training window; holdouts and2023 stay natural. PCA/LDA remain exploratory training-only notebook diagnostics. Cache/resume/source-identity/parent-only journal and bounded CPU/GPU retry controls remain active; autoGPU mode needs an explicit1625fit allowance. Historical baseline/exhaustive/staged sections below or above retain their original scope; they are not current notebook defaults. [Current protocol, precise windows/grids and limitations](COMPACT_SEARCH.md).

## Completed compact run — 6 December 2026

The full local experiment completed: 975 classifier fits, 15 final validation evaluations, 27min46s journal elapsed; 15 local model artifacts and three selected-only VM candidates verified. Five-seed mean macro-F1 changed RF0.339887→0.370414 / XGB0.336346→0.379397 / LGB0.337046→0.374122. Mean severe recall changed 4.03%→49.22% / 3.58%→40.66% / 3.71%→39.07%, respectively. Selected seeds are RF43/ XGB42/ LGB42. The same natural 10k 2023 validation sampling provenance/support is verified; multiple training interventions changed together, so this is not isolated causal evidence. Severe precision remains ~12%, with many false alerts and lower overall accuracy. No new in-sample training evaluation or calibrated operating point was established. [Measured results, per-seed scores, hashes, runtime scope and limitations](experiments/2026-12-06-compact/REPORT.md). No VM transfer, Q4 evaluation or MLflow publication was performed. Earlier pending-run statements record implementation/proposal time and are superseded by this observed completion.
