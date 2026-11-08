# L03-style safe-feature experiments

Requested by **jnmonsanto**, 25 October 2026. Implemented in [the flight notebook (current path)](../../notebooks/01_flight_feature_analysis.ipynb), [shared experiments](../../laia_flights/experiments.py) and [plot helpers](https://github.com/LAIA-Project/LAIA/blob/3f5765d8005574ccd830b41b15dea424d1a5ec09/laia_flights/eda_plots.py). This extends the first adaptation; PCA/LDA and statistical feature selection were executable experiments rather than deferred suggestions. These are historical methods: the current notebook performs descriptive feature analysis only.

## What is compared

Four raw-input/encoding configurations: numeric calendar/clock; textual/categorical calendar/clock; sine/cosine calendar/clock; and sine/cosine with scheduled arrival. Each uses the shared availability allowlist. The comparison samples a common population with valid values for all eight candidate raw fields so different profiles see identical flights. The default notebook verifies the complete 24-month manifest but opens only the 21 training/validation monthly archives.

The numeric display includes distance, scheduled duration, year/month/day-of-month/ISO weekday, departure hour/minute and scheduled arrival hour/minute. Each has class-specific violin graphs and counts. Constants and tiny classes use point marks because density estimation is undefined. Nominal carrier/origin/destination use class-proportion charts, not misleading numeric IDs. Display sampling is deterministic and bounded; statistical tables use the entire training sample.

## Training evidence and selection

- Numeric Kruskal–Wallis H-tests compare the three training-class distributions. Report H, p, BH-adjusted q and a stated effect size. Nominal categories have separate chi-square/Cramer's V diagnostics and sparse-expected-cell warnings. They are never sent through numeric H/PCA/LDA as arbitrary integers.
- H/association selection combines q≤0.05 with a minimum numeric H-based eta-squared effect size 0.01 or categorical Cramer's V 0.05. These are explicit initial experiment choices, not universal guarantees of relevance. Report the selected feature names and validate the resulting subset against full features.
- Univariate ROC-AUC selection uses its own chronological split inside 2022: earliest 70% of distinct training dates for fitting, remaining dates for scoring. Whole dates stay together. Each one-feature logistic model has its own training-fitted scale/vocabulary. Select macro OvR AUC ≥ 0.52 as a prespecified exploratory rule; constants and unsupported class coverage are unavailable. This AUC is a discrimination metric, not a significance test, and it measures the chosen univariate model rather than every possible nonlinear relationship.
- Both sine/cosine coordinates are retained if either is selected. Empty screens explicitly fall back to all features with a visible flag. A constant/undefined statistic is not converted into an invented p-value/AUC, and is not interpreted as proof that a legal feature can never help another model.

The numeric effect is `eta²_H = max(0,(H-k+1)/(n-k))`, following the [H-based eta-squared convention](https://rpkgs.datanovia.com/rstatix/reference/kruskal_effsize.html). It is not rank epsilon-squared `H/(n-1)`.

P-values require caution: flights sharing disruption/day context are dependent. [SciPy's Kruskal–Wallis documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.kruskal.html) describes independent-sample and adequate-group-size assumptions. [Chi-square documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.chi2_contingency.html) explains expected-count limitations. The tables expose sparse cells; nominal p-values remain exploratory rather than definitive evidence. Effect sizes and independent temporal model comparisons are necessary alongside them.

## Representations and models

Six representations per encoding:

1. All safe extracted features.
2. Training H/association/FDR/effect-size-selected subset.
3. Inner-training ROC-AUC-selected subset.
4. Standardized numeric PCA retaining 95% of training variance, plus categories.
5. Standardized numeric PCA retaining up to two components, plus categories.
6. Training-supervised numeric LDA retaining up to two components, plus categories.

Constant numeric inputs are removed before projections; year is notably constant in 2022-only training. PCA fits the training spectrum and reports scree, cumulative variance, retained count and loadings. Kaiser eigenvalues>1 are displayed as a heuristic rather than the sole selection rule. LDA uses the SVD solver and training labels; three classes permit at most two discriminant components. Projection plots show training fit beside validation transform-only views. Categorical encoding stays in a separate fitted branch and remains part of the classifier even though it is absent from the numeric scatter plot.

Each representation is evaluated with logistic regression, a bounded shallow decision tree and a bounded 64-tree random forest (one worker): **72 configurations**, plus a separate Dummy reference. Tree depth/leaf limits, seeds and screening rules are fixed before validation. Failed configurations retain their reason rather than silently changing representation.

Every candidate is a complete FlightPredictor containing the raw feature config, representation parameters, fitted scaler/projection/category vocabulary and classifier. It can later be serialized and served through the same raw-input API. No client-computed projection vector is required and no model is automatically exported/promoted by the notebook.

## Validation and evidence

Train=2022; validation=January–September2023; final test=October–December2023. All fitting, H/FDR screening, inner AUC ranking and projection selection use training only. Validation compares the frozen candidates on exactly the same records. Final test outcomes are not opened by the default notebook and never used for feature/model selection.

The notebook emits complete comparison/selection evidence with per-class scores/support, confusion matrices, macro-F1, severe recall/AP, probability ROC-AUC, timing and dimensionality. Validation ROC overlays have separate one-versus-rest panels for all three classes. Undefined class curves/scores are not treated as zero. Subgroup support and airline/origin results are inspected for the provisional validation leader; a sample winner is not a production decision.

Figures, screening CSVs, exact configuration/data/source hashes and comparison JSON are saved under a new ignored `artifacts/feature-experiments-<timestamp>/` directory. Keep the source notebook output-free; an executed copy may be retained beside these artifacts. State whether evidence uses the full development population sample or an explicitly named pilot subset. Larger sample sensitivity, day-block uncertainty and a frozen one-time final test remain later decisions.

## Correlation display update

At jnmonsanto’s request, the notebook now places an annotated Spearman heatmap in its own cells immediately after the violin/categorical distributions and before statistical screening. It uses the same training-only numeric candidates, excludes nominal codes/outcomes, fixes the color range to[-1,+1], shows constant-variable correlations as gray `n/a`, and saves the matrix CSV/PNG. This is a display/redundancy diagnostic, not a new feature-selection rule; downstream experiment cells and previous pilot model results are unchanged.
