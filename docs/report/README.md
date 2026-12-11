# Flight-delay scientific report — 11 December 2026

The revised report explains the retained schedule-only production approach,
the complete recorded feature/model development sequence, and the historical/
probabilistic models preserved as unreleased research and future work.

- [Compiled report](intermediate-report.pdf): 39-page LNCS final project report.
- [Editable LaTeX](intermediate-report.tex): the legacy filename is retained for compatibility; the title and content are the final December report.
- [Overleaf package](overleaf-report.zip): `main.tex`, the installed unmodified LNCS class and all 14 vector PDF figures at project root.
- [Figures](figures/): eight editable Graphviz schematics (DOT/SVG/PDF/PNG), plus six scientific plots (PDF/PNG).
- [Chart evidence](evidence/chart-data.json): aggregate values and provenance; [original three-family curve extract](evidence/temporal-three-learning-curve.csv) preserves the locally saved source curve without depending on ignored artifacts.
- [Source manifest](source-manifest.tsv): evidence and deliverable byte identities at packaging time; excludes itself and mutable logs.

The original 13 visuals appear in the root README, accompanied by feature tables,
result comparisons and the required integration work. The README does not
link the previous report used as source material, respecting the earlier request.

## Downloaded Overleaf snapshot — 11 December 2026

- [Actual compiled Overleaf PDF](overleaf-export-2026-12-11.pdf): 39 pages, including section 7.1's VM configuration table and connection schematic.
- [Actual Overleaf source download](overleaf-source-2026-12-11.zip): untouched 17-file archive with `main.tex`, the project's class/README and 14 PDF figures.

These are direct browser downloads, distinct from the locally compiled PDF
and locally assembled `overleaf-report.zip`. The downloaded `main.tex` and
all 14 figure PDFs match the current local report source/assets byte for byte.
The ZIP CRC check passes. The PDF has 39 A4 pages; its bytes differ from the
local compilation because Overleaf uses its own build environment. Both local
build artifacts remain preserved. This download does not commit or push files.

## Live Overleaf edition

The existing [Overleaf project](https://www.overleaf.com/project/6af1241c5d645cc783a060f0)
was updated in place through its file-upload UI: `main.tex` and 13 PDF figures.
A follow-up added the VM configuration table and connection diagram to section 7.1 (Table 14/Figure 12, pages 26–27), uploading the revised main.tex and vm-connections.pdf. The report now has 14 figures; the original 13 remain shared with README. The existing class and unrelated project README were preserved. Compilation
and persistence after a full reload were verified: **39 pages, zero errors,
two package warnings** (`aliascnt` obsolete in the installed class; `amsmath`
`vec`). Underfull spacing notices remain; there are no overfull boxes or
unresolved references. The title now says Final Project Report, 11 December 2026.
No sharing/project-access settings were changed.

The former live edition had grown to 50 pages through earlier updates, while
the checked-in source/PDF remained the November 26-page report. This revision
replaces the stacked historical/current narrative with one reconciled account.
Overleaf history retains the overwritten live source; Git retains the earlier
local source. No claim is made that the old local file represented the live draft.

## Scientific interpretation

- Retained production record: decision tree42, MLflow version 11. ExtraTrees45/version13 has separate Q4 and staging evidence.
- Original pilots, 2022 fold averages, later 2023 five-seed means, chosen artifacts, Q4 family selection and reused-label policy selection have different assessment roles.
- Historical probabilities improved matched macro-F1 modestly; the research cascade lost matched macro-F1 to enriched flat LightGBM.
- The operational 0.426893 result is in-sample policy selection. No completed historical/cascade Q4 or production rollout is claimed.
- Insufficient time to commission common feature history across local development, VM Q4 and production, together with CI/CD, DVC, MLflow and monitoring changes, explains non-release. Additional exploration and compute remain necessary.

Dated experiment reports retain their original study-time state; later release
and DVC synchronization evidence is reconciled explicitly, without rewriting
past experiments as DVC-backed or current VM checks.

## Local reproduction and validation

From the repository root, with pdfLaTeX/LNCS, xurl, hyperref, listings, booktabs,
tabularx, longtable, microtype, Latin Modern and AMS packages installed:

```bash
latexmk -pdf -interaction=nonstopmode -halt-on-error \
  -outdir=/tmp/laia-report-build docs/report/intermediate-report.tex
```

In a standalone extracted package, compile `main.tex` instead. All graphics
are ordinary vector PDFs; no shell escape or external diagram tool is needed
to compile. The Graphviz sources permit schematic editing; chart values remain
in source CSV/JSON evidence. PDF/PNG figures share the same rendering inputs.

The authoring checks cover compilation, numerical consistency, figure presence,
package CRC/source parity, README links/anchors, scoped whitespace and visual
page review. They are documentation checks, not a new software test-suite,
training, Q4 inference, VM acceptance or production validation. No application,
workflow, configuration, dataset, model, Git staging/commit/push or deployment
was changed by report authoring. Existing unrelated dirty work is preserved.
