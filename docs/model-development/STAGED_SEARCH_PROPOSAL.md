# Staged feature and parameter search — proposal, 6 December 2026

Requester: José Nuno Monsanto. Status: historical design discussion, followed by implementation in
[STAGED_SEARCH.md](STAGED_SEARCH.md). That guide defines actual behavior and
differences, including explicit tree budgets rather than per-iteration stopping.

Use a fixed baseline per model, shortlist feature/projection combinations, tune
several survivors, recheck local feature alternatives under tuned parameters,
then freeze one complete recipe per model before final seeded fits/validation.
This is a budgeted heuristic; fixed-baseline screening and resource pruning can
miss feature/parameter interactions. Keeping a shortlist reduces that risk but
does not eliminate it. All semantic-valid combinations can remain eligible
without all combinations being evaluated. Evaluating all591871subsets for three
models/fiveprojectionarms still requires8878065tasks even with one seed/fold and
one parameter setting. Batches do not make that count disappear.

Suggested initial budgets, to benchmark and pre-register rather than treat as
paper-derived constants:500subset/projection candidates per model, random valid
combinations plus predeclared coverage controls, common season-spanning2022
sample and chronological cutoff, one screening seed. Promote50candidates to
larger samples/three chronological folds, keeping5–10structurally diverse
survivors per model and near-ties instead of a single noisy winner. Keep existing
encoding conflicts/atomic cycles and none/PCA/LDA alternatives. No univariate
ranking filter or raw-source ablation is reintroduced. Promotions are compared
within a common resource rung; do not compare scores across different temporal
windows as though identical tests. Preserve minority-class support.

Hyperparameter stage: up to40trials per survivor/model initially, batches10,
random search followed by focused small grids if useful. Fixed temporal folds
and macro-F1 determine selection. Require at least30trials total before plateau stopping; measure patience over
the last three completed batches (including batches before that minimum), with
no0.002absolute macro-F1 improvement, or stop at a
hard predeclared trial/time budget. These thresholds are proposed engineering
choices, not guarantees or prescribed paper values. Recheck near-tied subsets
and limited add/drop/representation swaps with tuned settings; permit a bounded
second alternation. Do not equate no recent improvement with proof no better
configuration exists.

Boosters may stop after30–50non-improving rounds on an inner chronological slice
of the fold training rows. The ranking fold/2023validation must not set the
boosting stopping iteration. Learn/freeze final iteration policy from2022 only.
Random forests have no direct boosting-style early stopping; use an explicit
tree-count budget and stability checks instead. Any low-resource tree budget is
an approximation and must be reconfirmed at larger budgets.

Candidate literature anchors:

- Random forest: sqrt(p) sampled variables, bootstrap, leafsize1 for classification;
  Probst/Wright/Boulesteix2019review Table1 gives typical500/1000tree defaults.
  A2025flight-delay study used200RFtrees, providing a cheaper domain anchor.
- XGBoost: Chen/Guestrin2016section6.2 uses depth8, shrinkage0.1 and no column
  subsampling; the2025flight-delay study used100estimators/depth5. These are
  alternative published baselines, not interchangeable proofs of optimality.
- LightGBM: Ke etal2017 includes a10Mrow flight-delay binary benchmark, but most
  parameter details are delegated to its supplement. A2025flight-delay study
  reports leaves31, unlimiteddepth, min_child_weight1. Other settings/iteration
  caps must be explicitly sourced from defaults or labelled our budget choices.

Suggested initial screening implementations: RF200trees/sqrt/leaf1/bootstrap;
XGBoost100rounds/depth8/learningrate0.1/columnfraction1; LightGBM100rounds,
31leaves/unlimiteddepth/min_child_weight1/learningrate0.1. RF200 and XGB100 have
study precedents; LightGBM100rounds/0.1 follow library defaults/our budget, not
an asserted result from the2017paper. Objective must adapt to our three classes,
not copy binary objectives, shuffled splits, weather inputs or balancing from
other studies. Exact comprehensive parameter manifests need pinning before
implementation; no parameter choice is proven optimal for this project.

Final stage: confirm shortlisted recipes on five2022chronologicalfolds and
three common search seeds, freeze features/projection/parameters/iteration
policy, then five final classifier seeds on the declared full2022training
population and once-only January–September2023validation. Q4 stays VM-only.
If all eligible rows are meant by fulltraining, benchmark finalist memory/time
first: dense PCA/LDA workspaces and current dense caps may prevent that scale.
Do not silently substitute the10k benchmark sample. Prefer a fixed finaltraining
population when isolating classifier-seed variation; current sample+classifier
seed coupling measures both. Changes to seed policy/export contract require
explicit implementation and tests. Three finalseeds are an exploratory compromise,
not universally reliable. Five are recommended because3families×5=15finalfits
versus9withthree, only six more after the expensive search. Seeds do not replace
calendar generalization checks or constitute independent temporal datasets.

Primary sources consulted:
- https://arxiv.org/pdf/1804.03515 (RF review)
- https://arxiv.org/pdf/1603.02754 (XGBoost)
- https://proceedings.neurips.cc/paper/2017/file/6449f44a102fde848669bdd9eb6b76fa-Paper.pdf (LightGBM)
- https://www.ki-it.com/_PR/view/?aidx=45841&bidx=4154 (Kim etal2025 flight study)
- https://lightgbm.readthedocs.io/en/v4.6.0/Parameters.html (library defaults)
- https://jmlr.org/papers/v13/bergstra12a.html (random search)
- https://jmlr.org/papers/v18/16-558.html (Hyperband/resource allocation)
- https://arxiv.org/abs/1912.12912 (joint feature/parameter interactions)

The LightGBM supplement link returned an inaccessible-ZIP error in the browser
tool; its contents were not read or cited as evidence. Papers motivate methods
and baseline anchors; exact batch sizes/patience/thresholds above remain proposals.
No code/config/README operational instructions were changed; no new fits/tests,
downloads, commits, pushes or remote writes performed for this assessment.

## All selectable models and explicit counting budget — follow-up proposal

José Nuno Monsanto requested coverage of every choosable model and a run count.
The registry has14 selectable families, including logistic regression. The current
experiment selects only random forest, XGBoost and LightGBM; logistic regression
is not selected for this experiment and requires no capability re-enablement. Baselines below are proposals, **not current factory defaults
and not activated configurations**. Shared controls: fixed training-only robust
preprocessing, seed42 where meaningful in screening, declared class ordering,
CPU-portable recipes and execution-owned thread/device policy. Unlisted values
inherit the pinned sklearn1.7.2/XGBoost3.1.2/LightGBM4.6.0 defaults; a future
implementation must serialize the complete effective parameter manifest.

| Model | Proposed baseline anchors | Model tuning? |
| --- | --- | --- |
| mdc | Euclidean nearest class mean, equal class treatment | No exposed model parameters |
| mahalanobis | Pooled within-class Ledoit–Wolf covariance, equal class treatment | No exposed model parameters; shrinkage fitted on training data |
| lda | solver=lsqr, shrinkage=auto, empirical training priors | Yes; solver/shrinkage compatibility required |
| fisher_lda | components=2 (clamped to available directions), tol=1e-4; equal priors then centroid | Small finite space |
| gaussian_nb | var_smoothing=1e-9, empirical training priors | Smoothing |
| qda | reg_param=0.1, tol=1e-4, empirical training priors | Regularization |
| knn | neighbors=5, uniform weights, Euclidean p=2 | Neighbors/weights/metric |
| svm | RBF, C=1, gamma=scale, probability=false | C/gamma/kernel; avoid hidden probability-calibration fits |
| tree | Gini, depth6, minimum leaf10 | Capacity/pruning |
| forest | 200 trees, sqrt features, leaf1, unlimited depth, bootstrap | Capacity/subsampling |
| adaboost | 50 depth1 stumps, rate1, SAMME | Ensemble size/rate/weak learner where exposed |
| xgboost | 100 rounds, depth8, rate0.1, columnfraction1, hist | Depth/rate/regularization/subsampling |
| lightgbm | 100 rounds,31leaves,unlimiteddepth,rate0.1,min_child_weight1 | Leaves/regularization/subsampling/rate |
| logistic (selectable; not selected here) | C=1,L2,lbfgs,max_iter1500 | Tunable when included in an experiment |

Constructors accepted all14 proposed parameter dictionaries in a read-only
factory check; no estimator was fitted. The model/foundation source is distinct
from the source of a specific numeric baseline. Classical model definitions
are supported by the relevant original methods/textbook references; current
software defaults are implementation anchors, not empirical proof of optimality.
In particular QDA0.1 and tree6/10 are proposed stability/resource choices.
Do not claim papers establish those exact constants for our BTS problem.

Additional source mapping:

- Euclidean centroid, LDA/Fisher, GaussianNB, QDA, tree, SVM, logistic: classical
  statistical-learning definitions, with exact implementation controls from
  pinned sklearn documentation and the actual custom registry implementation.
  The author-hosted ESL landing page was reachable but its PDF returned an
  access error, so no unread page-specific claim is made.
- Mahalanobis shrinkage: Ledoit/Wolf2004 covariance estimator, combined with the
  repository's custom within-class centroid rule. It is not generic sklearn LDA.
- QDA regularization: Friedman regularized-discriminant work motivates stabilizing
  covariance estimates; it does not prescribe reg_param0.1.
- KNN: Cover/Hart1967 supports nearest-neighbor classification; k=5 is a software
  baseline, not a theoretically optimal k for these flights.
- AdaBoost: Zhu/Rosset/Zou/Hastie SAMME multiclass method;50stumps/rate1 are pinned
  sklearn defaults. Do not copy removed SAMME.R options from older versions.
- Forest/XGBoost/LightGBM retain the paper/domain/default distinctions above.

Primary references/docs verified during this follow-up:
- https://www.ledoit.net/ole1a.pdf
- https://statistics.stanford.edu/technical-reports/regularized-discriminant-analysis
- https://isl.stanford.edu/~cover/papers/transIT/0021cove.pdf
- https://hastie.su.domains/Papers/samme.pdf
- https://scikit-learn.org/1.7/modules/generated/sklearn.discriminant_analysis.LinearDiscriminantAnalysis.html
- https://scikit-learn.org/1.7/modules/generated/sklearn.naive_bayes.GaussianNB.html
- https://scikit-learn.org/1.7/modules/generated/sklearn.ensemble.AdaBoostClassifier.html
- https://scikit-learn.org/1.7/modules/generated/sklearn.linear_model.LogisticRegression.html

### Worked fit-count cap

The earlier prose did not specify every stage cap; its exact total was therefore
underdetermined. The following **new worked budget** resolves those choices for
counting; it remains a proposal, not an implemented run plan.

- Five survivors per model. The initial500candidates are **subset/projection
  pairs total**, with all five arms represented, not500subsets×fivearms.
- Promote50candidates to3folds/1seed on a larger common training sample.
- Up to40additional unique parameter configurations per survivor,3folds/1seed.
  Skip this stage for mdc/mahalanobis; other finite spaces may have fewer trials.
- Up to10additional feature/projection alternatives per survivor,3folds/1seed.
  For parameterless models this is feature-only refinement.
- Confirm the best3complete recipes per model with5folds×3seeds.
- Freeze one recipe per model,5finalrefits and5held-out validation evaluations.

| Stage | Per-model classifier fits |
| --- | ---: |
| Screen500pairs×1fold×1seed | 500 |
| Promote50pairs×3folds×1seed | 150 |
| Tune5survivors×40settings×3folds×1seed | 600 (0 for parameterless models) |
| Recheck5survivors×10variants×3folds×1seed | 150 |
| Confirm3recipes×5folds×3seeds | 45 |
| Final5refits | 5 |
| Total for a tunable family | 1450 |
| Total for mdc or mahalanobis under the same feature budget | 850 |

For M selected families and T with exposed tunable parameters, the cap is
**850M +600T classifier fits**. Current3families:4350; all13non-logistic:
17650(M13,T11); all14ifselectedinanexperiment:19100(M14,T12).
For10survivors instead of5, keeping confirmation at3recipes, the formula is
1000M+1200T:6600(current3),26200(all13),28400(all14).

These are caps before duplicate reuse, finite-space limits, early pruning,
inapplicable projections and cached completed work. Assume no extra fold refit
after choosing boosting iterations: early stopping uses an inner chronological
slice in the single fitting call; final refit uses the frozen iteration policy.
Any extra alternation/learning-curve refits/CPU retries must receive additional
explicit budget and are not silently included. GPU probes and fitted PCA/LDA are
additional computations; they are not counted as classifier fits. Held-out
validation performs inference and adds5M evaluations, not training fits.

A seeded CV evaluation is not the same as a fit: one5fold evaluation costs5fits.
The corresponding maximum seeded candidate/fidelity evaluations are614M+200T
(including final fits):2442forcurrent3,10182forall13,10996forall14. Counting
unique search configurations gives at most750per tunable family before duplicate
removal; promotions/confirmation reevaluate existing recipes at greater resources.
Operational batch count depends on batching outside parameter search and cannot
be inferred from the40trial cap alone.

For deterministic models with a fixed final population, repeating identical
final fits under different nominal seeds adds no stability evidence. The uniform
five-refit cap is conservative: later implementation should reuse identical
fits, or explicitly define training resamples if sampling variability is the
intended measurement. Keep that distinction from stochastic classifier variation.
Any final3vs5seed policy still requires adapting the current five-seed export
contract; it is not already supported by this proposal document.

No runtime promise follows from total fits: baselines differ from the64tree
benchmark, new models have unmeasured costs, and dataset sizes grow between
stages. Benchmark this specific plan before assigning a duration.
