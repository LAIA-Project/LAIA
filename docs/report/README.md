# Flight-delay technical report

## Clickable references

Report citations now resolve to bibliography entries with full repository locations and clickable GitHub links. Existing files use commit72564e2 permalinks; research and original pilot code use their pinned commits. Feature-provenance JSON has its own citation/bibliography entry on final-steps, explicitly marked pending publication because the new file is not committed/pushed yet. PDF URI annotations were inspected, not merely printed paths. Currentreport stays24pages; Overleaf/localPDF/package/rootPDF synchronized.

## Current edition — exact model features

The current report has **24 pages**, five chapters,16tables and15visualassets. Table4 spans three pages and gives23model/versionrows: exact logical inputs, derivation and selection. Table5 expands historical/probabilistic/context blocks and their time windows. Shared notation avoids repeating full lists. These replace the old feature-summary/recipe tables.

[Current actual Overleaf PDF](overleaf-exact-features-2026-12-11.pdf) matches root `report.pdf`. [Machine-readable provenance](evidence/model-feature-provenance.json) preserves saved feature declarations, source paths/hashes and pinned research-source identities. The acquisition logistic and numeric/PCA95/tree logical schemas are now recovered from source3f5765d8005574ccd830b41b15dea424d1a5ec09 and dated25October run records. Acquisition: cyclical profile with numeric year, no arrival; DictVectorizer/MaxAbs/logistic. Tree: numeric profile, training-only constant removal/StandardScaler/PCA95 plus separate categorical branch. Original ignored artifacts are absent; fitted PCA count/loadings and category vocabulary remain unverified. No rerun or model deserialization was used. Logical declarations precede fitted one-hot vocabularies and LDA loading matrices.

Compilation has no overfull boxes or unresolved references. All24pages were rendered/reviewed; new tables were inspected at larger scale. Overleaf was saved/reloaded and its24-page actual PDF downloaded. SourceZIPCRC/main.tex/15figurebytes androotPDFidentity pass. No code/workflow/VM orGitcommit/push changes.

## Prior 23-page edition — five assignment topics

The prior report has **23 pages**, reduced from35 (34.3%) and39 (41.0%). It uses five chapters:

1. Dataset and preprocessing steps.
2. Model architecture and training strategy.
3. MLOps pipeline design and implementation.
4. Monitoring and drift detection approach.
5. Results and reflections on challenges faced.

This follows section6 of the assignment PDF (required report content, page6). There is no assignment page cap in that supplied PDF.

- [Prior 23-page Overleaf PDF](overleaf-five-chapters-2026-12-11.pdf); historical snapshot.
- [Editable LaTeX](intermediate-report.tex); legacy filename retained.
- [Local compilation](intermediate-report.pdf); same23-page content, different build-environment bytes.
- [Standalone Overleaf package](overleaf-report.zip): main.tex, unmodified LNCS class and15PDFvisualassets. CRC/source/figure parity verified.
- [Figures and editable sources](figures/);17tables and14figureenvironments containall15assets (paired/historyevolution shareonefigure).
- [Chart evidence](evidence/chart-data.json), [original curve CSV](evidence/temporal-three-learning-curve.csv), [packaging source manifest](source-manifest.tsv).

The report keeps the student numbers and repository link before the abstract. It keeps production/staging/research distinctions, matched controls, false-alert costs, data/temporal roles, availability rules, selection bias and release blockers. Detailed run commands, seed rows and the long artifact inventory stay in README/domain reports. Repeated metric narration, the duplicate curve table and path appendix were removed. Body font and margins are unchanged.

## Writing method and verification

The rewrite follows [official ASD-STE100 guidance](https://www.asd-ste100.org/STE_faq.html) for short sentences, one topic per sentence, active verbs and consistent terms. Technical names remain necessary. This is **STE-inspired**, not a claim of full approved-vocabulary/rule compliance. Scientific qualifications remain explicit.

Local latexmk compilation:23pages; no unresolved references or overfull boxes. All23pages were rendered and reviewed in contact sheets; title and combined comparison page were reviewed at larger scale. Overleaf was updated through the existing project's upload UI, then reloaded:23pages, compile completed with the two existing package warnings. The actual PDF was downloaded from that build. Package CRC/main.tex/15figurebytes, rootPDF identity, author IDs and required chapter/content checks pass. No application tests/training/VM probes or release actions were performed.

## Historical editions

The [35-page workflow edition](overleaf-workflows-2026-12-11.pdf) and [39-page actual Overleaf PDF](overleaf-export-2026-12-11.pdf) remain dated snapshots. The [original downloaded source ZIP](overleaf-source-2026-12-11.zip) is the39-pageedition, not the current source. Use the rebuilt `overleaf-report.zip` for current editing.

## Local compilation

From the repository root with the documented TeX dependencies and LNCS class available:

```bash
latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=/tmp/laia-report-build docs/report/intermediate-report.tex
```

In the standalone package, compile main.tex. The current report also uses placeins for chapter float boundaries. Compilation needs no shell escape or external diagram tool.
