# LNCS report — synchronized from Overleaf, 11 December 2026

- [Compiled report](intermediate-report.pdf): exact downloaded Overleaf PDF, 37 A4 pages.
- [LaTeX source](intermediate-report.tex): byte-identical to `main.tex` in the downloaded source archive; only the local filename differs.
- [Complete Overleaf source archive](overleaf-report.zip): exact downloaded ZIP containing `main.tex`, `llncs.cls` and the project's README.
- [LNCS class](llncs.cls): exact archive member, provided for local compilation.
- [Original Overleaf README](overleaf-README.md): exact archive member; its November packaging instructions are historical, not the current synchronization status.
- [Artifact hashes](source-manifest.tsv) and [download provenance](overleaf-sync.json).
- [Preserved November edition](archive/2026-11-09/): previous PDF, source, ZIP and manifest, retained unchanged.

## Edition and evidence boundary

The source was downloaded from the [existing Overleaf project](https://www.overleaf.com/project/6af1241c5d645cc783a060f0).
A fresh Overleaf compilation preceded the successful PDF download. The live source
was last revised in the earlier report-update task; this download does not add
subsequent release-integration work to its narrative. It is a point-in-time mirror,
not automatic synchronization.

The report covers the baseline/top-k/exhaustive/staged/compact study evolution,
larger encoding studies, historical-feature comparisons, matched flat/cascade
results, operational decision-policy selection and release blockers. November
implementation detail is explicitly labelled historical. Macro-F1 0.426893 is
in-sample policy selection on reused validation labels, not independent test
performance. Read current repository documentation for work done after the report's
recorded inspection boundary.

## Verification

The ZIP passed its CRC check. The extracted LaTeX exactly matches its archive
member and contains 96,659 Unicode characters (96,664 UTF-8 bytes). The PDF is
unencrypted, 37-page A4, with 11 December metadata; extracted text contains the
updated date, selected policy results and latency limitation. The policy-results
page was rendered and visually inspected. Overleaf reported zero errors and two
package warnings (obsolete `aliascnt` and the LNCS/amsmath `vec` redefinition),
with underfull spacing notices. No local recompilation or model tests were needed
for copying verified files.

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
