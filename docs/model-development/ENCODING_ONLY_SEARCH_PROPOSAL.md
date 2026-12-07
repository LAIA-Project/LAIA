# Proposed encoding-only development experiment

> The compact48-recipe/three-policy variant is now implemented locally in
> [the current protocol](COMPACT_SEARCH.md). The larger catalogs, alternatives and
> timing allowances below retain their original proposal scope; no new real-flight
> run is implied.


Discussion with José Nuno Monsanto, 6 December 2026. **Historical design discussion.** The compact variant is now implemented separately; frozen real-flight artifacts remain unchanged. This supersedes exhaustive/subset-ablation and PCA/LDA recommendations as the preferred next experiment, not historical run evidence.

## Fixed predictor information

Retain carrier, origin, destination, scheduled duration and distance in every recipe. Retain month, day of month, weekday, scheduled departure clock and scheduled arrival clock; vary their representations rather than deleting quantities. Preserve encoding exclusions: one representation per quantity, sine/cosine kept together; whole time-of-day replaces the matching hour/minute representations. Numeric/categorical hour and minute, their separate cyclic versions, and whole cyclic time of day are alternative designs, not all concurrent duplicates. Encodings can differ across quantities and between departure/arrival. A nine-recipe calendar-style × clock-style first pass is a possible coarse comparison, not exhaustive coverage of mixed encodings.

Exclude year from predictors in this experiment: training only covers2022, so year has no variation. Keep FL_DATE for chronological splitting, deriving calendar fields and auditing. This is specific to the current data; multiple training years could make trend effects testable. Do not treat an absolute unique calendar date as a meaningful categorical predictor.

User direction: remove PCA/LDA projections from model-development search/final predictors, keeping them only as descriptive notebook studies. Any supervised LDA notebook study must remain within2022 training data. No claim that these diagnostics are already implemented in the notebook. Use unprojected encoded features for the three chosen tree families. Cyclic encoding preserves wraparound, but is not guaranteed to beat numeric/one-hot for trees; compare using the same rows, folds, baseline settings and imbalance policy per recipe. Stronger regularization and minority support still need attention; encoding changes are not a proven cure.

## Balanced training, natural validation

This is a valid experiment. Split the raw data chronologically first; sample/balance only the training side of each fold, fit preprocessing there, and leave the fold holdout and2023 validation at natural prevalence. Q4 stays untouched. Do not balance the full2022 reservoir once and then use its balanced subsets as validation.

Prefer collecting unique class-stratified reservoirs directly from each fold’s eligible full training archives. At total budget10000, a balanced sample could contain approximately3333 distinct severe flights rather than the733 in the existing natural sample. Undersampling only that old sample instead gives733perclass=2199total and discards much of the available information; duplicating its733 severe rows does not add independent events. A fixed total budget still sacrifices some majority diversity, so compare policies empirically.

If balancing within calendar periods, allocate time-period budgets deliberately (for example proportional to eligible monthly traffic, then equal class quotas within each training month). This preserves the chosen time coverage while altering class proportions; it does not preserve the full original joint class/time distribution. For scarce class-period cells, report support and relax quotas or reduce the corresponding comparison rather than borrowing future observations. Balanced within-fold minibatches/reservoirs must use only dates before that fold’s cutoff.

Recommended comparison on identical chronological holdouts: natural sample/unweighted; natural sample/fold-local class weights; unique class-balanced sample/unweighted. Do not automatically combine full class balancing and inverse-frequency class weights. Treat weighting and physical resampling as separate declared interventions; finite tree algorithms do not make them identical. Avoid default synthetic oversampling for mixed categorical/cyclic flight inputs without a justified design.

Expect recall/precision trade-offs. Both class weighting and resampling can change probability calibration; use a natural-prevalence chronological calibration slice within2022 if calibration/decision policies are fitted, and freeze before2023 evaluation. Compare macro-F1, moderate/severe recall, severe and overall-delay precision, severe AP, confusion matrices and probability quality. Balanced training does not guarantee better performance. No probability threshold or operating point has been approved.

## Sources

- [imbalanced-learn resampling pitfalls](https://imbalanced-learn.org/stable/common_pitfalls.html): resample training partitions only; evaluate at natural prevalence.
- [scikit-learn time feature engineering](https://scikit-learn.org/stable/auto_examples/applications/plot_cyclical_feature_engineering.html): cyclic and categorical alternatives; model-dependent representation effects.
- [LightGBM classifier documentation](https://lightgbm.readthedocs.io/en/v4.6.0/pythonapi/lightgbm.LGBMClassifier.html): class weights and probability-calibration considerations.
- [Measured candidate diagnosis](experiments/2026-12-06-staged/ANALYSIS.md): current sample supports, two-axis bottlenecks and overfitting.

## Exhaustive encoding feasibility — 6 December 2026

José Nuno Monsanto asked whether every encoding combination can be evaluated before hyperparameter search. **Yes, within a declared finite catalog and a bounded training sample.** Pure enumeration against the live28candidate catalog verified2700unique conflict-free full-information recipes, without fitting anything. Five identity predictors are always present. Calendar month/day-of-month/weekday each choose numeric/categorical/cyclic:3³=27. Each clock independently chooses hour×minute encodings(3×3=9) or one whole cyclic time-of-day pair:10 options. Total27×10×10=2700. Excluding whole cyclic time-of-day would instead give2187; adding new representations such as whole numeric minutes-since-midnight or new calendar quantities changes this total. Year is absent from the current derived-ablation catalog already, although legacy shared profiles contain it; the new encoding-only policy should exclude it explicitly.

At one fixed baseline and one search seed per family:

| Chronological folds | One imbalance policy | Three imbalance policies |
| --- | ---: | ---: |
| 3 | 24300fits | 72900fits |
| 5 | 40500fits | 121500fits |

Five search seeds would multiply these encoding-study counts by5; the recommendation remains one initial search seed and five final seed refits per model. Compare all recipes at identical chronology/fidelity, with no global early-pruning of encodings; preprocessing/sampling/balancing must remain fold-local. Exhaustive recipe coverage does not require using every raw flight in every fit.

After enumerating all2700recipes, retain3–5 strong encodings per family rather than only the baseline winner: the best encoding can change with hyperparameters. Tuning5recipes ×40settings ×3folds ×3models adds at most1800fits. Confirming3recipes/family on5folds×3seeds adds135fits; five final refits per family add15fits, followed by15held-out validation inference evaluations. Example total26250fits for one imbalance policy, or74850if all3policies were fully crossed initially and only5recipe/policy pairs per family advance. These are explicit illustrative budgets, not approved configuration; tuning every policy separately would cost more. Exhaustive encodings at fixed baselines do not guarantee the optimal joint encoding/hyperparameter pair.

Prior measured workloads imply roughly0.23–0.50 aggregate wall-seconds per fit with8workers at10k-or-smaller rows, giving a purely illustrative1.6–3.4hours for24300fits, excluding acquisition/preparation and later stages. These are not timing measurements for the proposed fixed-core unprojected study: prior work included narrow subsets, mixed PCA/LDA and many2000-row screens; baseline tree counts and widths differ. At50k/100krows or with all3balancingpolicies, budget longer and benchmark representative complete recipes before quoting a schedule. Do not retain the old weak screening cap just to achieve the optimistic extrapolation. CPU/memory profiling, bounded workers, shared extraction/fold caches and verified checkpoints remain necessary. No new benchmark or study was run.

All selection stays within2022 chronology; later2023 validation must not be used to choose encodings or hyperparameters. Selection-fold scores are rankings rather than independent generalization evidence, as explained in [scikit-learn’s model-selection documentation](https://scikit-learn.org/stable/modules/grid_search.html). Q4 remains untouched during this decision. The separate2023 validation has already been inspected and is iterative validation evidence.

## Compact alternative — 6 December 2026

José Nuno Monsanto requested reducing combinations and doing baseline tests on short windows, a small grid, then five-seed final training/validation. **Proposal only; no implementation/run.**

Recommend48structured recipes: three uniform calendar styles(numeric/categorical/cyclic applied together to month/weekday/day-of-month) ×four departure-clock styles ×four arrival-clock styles. Each clock style is numeric hour+minute, categorical hour+minute, cyclic hour+minute, or whole cyclic time-of-day. Retain all5fixed identity predictors, all calendar/clock quantities, noyear/PCA/LDA. This deliberately doesnot cover mixed calendar encodings or mixed hour/minute encodings within a clock. It keeps both separate cyclic components and whole cyclic time-of-day comparisons. A smaller27recipevariant would omit the separate cyclic hour/minute clockstyle, but is not the recommended48recipebudget.

Use two prespecified2022 rolling chronological windows at different seasonal positions, for example April–June training/July holdout and July–September training/October holdout. Sample up to10000actualtraining rows and5000natural-prevalence holdout rows in each window, shared acrossrecipes withinpolicy. These are engineering budget choices, not statistically proven adequate sizes; report classsupports and refuse too-sparse periods. This is not the old2000totalrow split that fitted only69severeexamples. Fit preprocessing and any balancing only inside each training window; minority reservoirs must draw from its full raweligiblepool.

| Stage | Count across3families, one imbalance policy |
| --- | ---: |
|48recipes ×2windows ×3models ×1searchseed |288fits|
|Top2recipes/model ×8gridsettings ×2windows ×3models ×1searchseed |96fits|
|One frozen recipe/model ×5finalseeds ×3models |15fits|
|Total|399fits|

Select the grid winner within2022 before final refits. Grid means a declared eight-combination Cartesian product, for example three two-valued regularization choices with treecount/rate held fixed; exact values still need review against baselinecatalog. A plausible focus isRF depth/leafsize/maxfeatures, XGB depth/minchildweight/L2, LGB leaves/minchildsamples/L2. Top2ratherthantop1 mitigates encoding/parameter interaction with little addedcost. This compact design omits a separate multi-seed/multi-fold confirmation tournament; its two-window selection is a speed/coverage trade-off, not equivalent to exhaustive search or robust all-season confirmation.

After selecting one full recipe per family on2022, train each on the same larger declared final reservoir, provisionally50000eligible2022flights, with seeds42–46. Score all15frozenartifacts on one shared naturally imbalanced2023validation sample, provisionally10000rows. Validation is15inferenceevaluations, not15additionalfits; rank the5seedartifacts within eachfamily underthealreadyagreedvalidationseedpolicy, retainallruns andexportthreecandidates onlyifqualitygates pass. No feature/hyperparameter reselection basedon2023 outcomes. Final50000isstillnotall6.5millioneligibletrainingflights.

The399budget assumes one imbalancepolicy chosen in advance. If allthree policies are compared during initialscreening,48×3policies×2windows×3models=864fits, then keep top2encoding/policy pairs per family for thesame96gridfits and15finalrefits:975totalfits. Not3×399, since onlytwo pairs advance globally permodel. Alternative27recipebudgets would be273/597fits forone/threepolicies, respectively. Allthese counts exclude optionalqualityretries, timingbenchmarks, calibrationfits or extraconfirmation; none are silentlyincluded.

Planning estimate on the previously measured8worker×1threadCPU configuration: approximately20–45minutes endtoend for399fits with10ktraining/window and50kfinaltraining; approximately45–90minutes if allthree imbalancepolicies are crossed initially(975fits). These are explicitly unmeasured, low-confidence planning ranges, not establishedbounds. Prior4200fitrun took31min10s but16min10s wassearchand~15min wasotherpreparation/refit/export, so totalwalltime cannot scale simply by fitcount. Fixed-core unprojected treecost, baseline/gridtreecounts, larger finalsample, rawZIPscans andprocess/checkpointoverhead differ. Representative cold/warm timing should calibrate estimates before committing to runtime. If allfinaltraining usesmillions ofrows orallsearchfits use50k–100k, these ranges do not apply. Existingcache/checkpoint/parallel machinery shouldbe reused with the newprocedure; sourceimplementation isstillpending.

This recommendation trades coverage for speed deliberately. It cannot guarantee the best mixed encoding/hyperparameter pair. Selection scores remain selection evidence; holdouts muststaynatural andfutureperiodsoutoftraining, consistent with [scikit-learn parameter-search guidance](https://scikit-learn.org/stable/modules/grid_search.html).

## Completed compact run — 6 December 2026

The full local experiment completed: 975 classifier fits, 15 final validation evaluations, 27min46s journal elapsed; 15 local model artifacts and three selected-only VM candidates verified. Five-seed mean macro-F1 changed RF0.339887→0.370414 / XGB0.336346→0.379397 / LGB0.337046→0.374122. Mean severe recall changed 4.03%→49.22% / 3.58%→40.66% / 3.71%→39.07%, respectively. Selected seeds are RF43/ XGB42/ LGB42. The same natural 10k 2023 validation sampling provenance/support is verified; multiple training interventions changed together, so this is not isolated causal evidence. Severe precision remains ~12%, with many false alerts and lower overall accuracy. No new in-sample training evaluation or calibrated operating point was established. [Measured results, per-seed scores, hashes, runtime scope and limitations](experiments/2026-12-06-compact/REPORT.md). No VM transfer, Q4 evaluation or MLflow publication was performed. Earlier pending-run statements record implementation/proposal time and are superseded by this observed completion.
