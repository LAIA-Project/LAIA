# Intermediate LNCS report — 9 November 2026

- [Compiled report](intermediate-report.pdf): 26-page A4 LNCS report.
- [Editable source](intermediate-report.tex): complete document, including bibliography and vector diagrams; no external figure assets are needed.
- [Overleaf package](overleaf-report.zip): `main.tex`, the unmodified installed LNCS class, and these instructions.
- [Source manifest](source-manifest.tsv): source/evidence hashes at packaging time.

The report uses the repository README as its primary narrative source. It expands the scoring formulas, fold-local feature-count search, temporal validation, 676-fit baseline, larger selector-enabled experiment, configuration and code flow, container/VM architecture, exact-image release chain, MLflow and delayed-label monitoring. Historical metrics, synthetic/software acceptance, proposed workloads and deployed evidence are kept separate. Newer project records qualify the README's older test summary; no new predictive scores are claimed.

## Overleaf

For the existing LNCS template, upload `intermediate-report.tex` and select it as the project's Main document. This avoids overwriting an existing template source. Alternatively, upload `overleaf-report.zip` as a new project; its main document is `main.tex`. Use pdfLaTeX and recompile until cross-references settle. The report was compiled locally with LNCS class 2.24 (29 January 2024).

The browser could enumerate the user-identified Overleaf project but every editor/page operation failed, including after reconnection and a fresh control session. No Overleaf files, project settings or sharing permissions were changed. These local artifacts are complete, not evidence of an upload.

## Local reproduction

From the repository root, using a TeX installation with `llncs`, TikZ, xurl, hyperref, listings, booktabs, tabularx, microtype and AMS packages:

```bash
latexmk -pdf -interaction=nonstopmode -halt-on-error \
  -outdir=/tmp/laia-report-build docs/report/intermediate-report.tex
```

Compilation auxiliaries and QA images remain outside the repository. The shipped PDF passed compilation and page-layout review; no overfull boxes or unresolved references remain. The standard LNCS/amsmath `vec` warning does not affect the report equations. No application tests, training, builds, VM operations, commits or pushes were performed to author the report.
