# Documentation commit proposal — @jnmonsanto

Prepared 11 December 2026. **Awaiting approval; no commit or push authorized.**

Exact Conventional Commit message (one line; no body or co-author trailer):

```text
docs(report): reconcile project documentation and final report
```

Branch: `final-steps`. Reviewed HEAD/base: `264dc083c48dbac084ab24f98b608c66c1a2ca56`.
The GitHub read API confirmed `develop` at the same commit during preparation.
Repository: `LAIA-Project/LAIA`; remote `origin` is `git@github.com:LAIA-Project/LAIA.git`.
Potential push destination is `origin/final-steps`, but push is outside this proposal
and requires separate express authorization. No PR or merge is proposed.

## Included scope

The [exact path allowlist](DOCUMENTATION_COMMIT_SCOPE.tsv) includes:

- README and lifecycle, CI/CD, DVC, feature/training, model-development, monitoring and usage documentation.
- Final 39-page report LaTeX, compiled local PDF, 14 figure sets, chart/source evidence, source manifest and local Overleaf package.
- Actual downloaded Overleaf PDF/source ZIP and identical root `report.pdf`.
- Related mandatory interaction, state, inventory, handoff and checkpoint records, including this proposal.

The report distinguishes the retained production model from the separate Q4/staging
candidate and unreleased historical/probabilistic research. Section 7.1 includes
VM configurations and their connections. Historical snapshots remain dated evidence;
they do not assert the current working tree has their earlier hashes.

## Exclusions and working-tree state

Preserve, do not stage or commit:

- `data/raw/bts.dvc`
- `models/.gitignore`
- `models/hierarchical-research.dvc`
- `models/operational-cascade.dvc`

These existing data/model-pointer changes will keep the checkout dirty after a
documentation-only commit. No application code, workflow, dataset, model binary,
credential file or external application change is included. Documentation names
local unpublished model pointers as pending; it does not depend on links to those
excluded files. Two pre-existing README links still refer to local ignored study
artifacts and an absent historical meetings directory.

## Validation and approval boundary

- `git diff --check`: passed.
- Root PDF: 39 pages; identical to the downloaded PDF, SHA-256
  `ac36fda2c61caeb6359a38c8e0cb8b32d30caaa38367deafadba70f551a0ed15`.
- Both source ZIPs: CRC passes; `main.tex` and all 14 PDF figures match local assets.
- Proposed text files: no matches for checked private-key, GitHub-token, AWS-key or URL-credential patterns. This is a bounded pattern check, not a universal secret guarantee.
- Index empty; no skip-worktree/assume-unchanged flags observed. No staging, commit or push performed.
- Prior report compilation/visual review is recorded in the report guide and interaction log; no training or application tests were rerun for this documentation proposal.

Approval would authorize only the exact message and listed documentation scope.
Before execution, refresh mandatory records and append the approval, exact scope,
logging cutoff and pending-outcome notice within the listed memory paths. If message,
branch or material scope changes, obtain renewed approval. Do not add a co-author
trailer. After a successful commit, follow the deferred-outcome logging rule in
`AGENTS.md`; do not create an extra commit to clean up logs.
