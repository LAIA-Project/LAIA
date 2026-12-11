# LNCS report — synchronized from Overleaf, 11 December 2026

- [Compiled report](intermediate-report.pdf): exact downloaded Overleaf PDF, 50 A4 pages.
- [LaTeX source](intermediate-report.tex): byte-identical to `main.tex` in the downloaded source archive; only the local filename differs.
- [Complete Overleaf source archive](overleaf-report.zip): exact downloaded ZIP containing `main.tex`, `llncs.cls` and the project's README.
- [LNCS class](llncs.cls): exact archive member, provided for local compilation.
- [Original Overleaf README](overleaf-README.md): exact archive member; its November packaging instructions are historical, not the current synchronization status.
- [Artifact hashes](source-manifest.tsv) and [download provenance](overleaf-sync.json).
- [Preserved November edition](archive/2026-11-09/): previous PDF, source, ZIP and manifest, retained unchanged.

## Edition and evidence boundary

This revision follows the repository [README](../../README.md) and
[project lifecycle guide](../planning/PROJECT_LIFECYCLE.md) through their
11 December checkpoint. It adds early experiment and historical Q4 evidence,
corrects the last reported evaluation endpoint, and documents DVC candidate
publication, VM1 seed provisioning and the locally integrated Q4, Delivery,
Staging and Deployment chain. It distinguishes the earlier November rollout
from commissioning of the cascade, and records the populated-history latency
and monitoring gaps. The notebook's projection cell is exploratory. The CLI
owns predictive selection. The operational score of 0.426893 comes from policy
selection on reused validation labels.

The system and experiment map adds CI and VM topology, monitoring, MLflow and DVC across releases, the feature-store chronology, model diagrams, a feature and results table, and two charts. It is also available in the [repository guide](../model-development/SYSTEM_AND_EXPERIMENT_MAP.md).

This edition also explains the CLI and historical probability calculation, why the cascade continued as an operational candidate, and the evidence required before deployment.

The [initial 37-page December edition](archive/2026-12-11-initial/) is
preserved alongside the November edition.

## Verification

The source extracted from Overleaf exactly matches the LaTeX compiled locally.
Overleaf rebuilt the 50-page A4 PDF after reloading the saved project and reported
two package warnings. The local build had no undefined references or overfull
boxes. The downloaded PDF's content was checked, and the release-stage table
was rendered and visually inspected. The ZIP passed CRC verification.

## Local reproduction

With pdfLaTeX/latexmk and the required packages (including Latin Modern, TikZ,
xurl, hyperref, listings, booktabs, tabularx, microtype and AMS):

```bash
mkdir -p /tmp/laia-report-build
cd docs/report
latexmk -pdf -interaction=nonstopmode -halt-on-error \
  -outdir=/tmp/laia-report-build intermediate-report.tex
```

Keep compilation auxiliaries outside the repository. A local rebuild can differ
in PDF bytes across TeX installations; the checked-in PDF here is the direct
Overleaf download. To refresh, download both source ZIP and a fresh compiled PDF,
verify archive-member equality and report content, then refresh provenance/hashes.
Do not infer model deployment, CI success or independent performance from a report
export. No commit, push or deployment was performed during this synchronization.
