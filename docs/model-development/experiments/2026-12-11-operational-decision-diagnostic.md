# Operational cascade decision diagnostic

Requested by José Nuno Monsanto on 11 December 2026. This is a local
diagnostic, not a released model, a new training run, or a Q4 test.

## Scope and provenance

The saved seed-42 operational cascade was loaded using the candidate
verifier and report SHA-256
`88c639d13bf70c9294dcdd24ff6cfe8296a537cc75c6dbd9ee233414306ba134`.
The verifier checked the report, model, configuration, source and runtime.
The recovered replay evidence checksum matched the candidate report, and
the decision partition checksum and count matched that evidence. The
original interrupted run's operational source hash was not persisted;
recovery overlap checks and other limitations are in the replay evidence.

This diagnostic used the 10,000-flight chronological **decision**
partition, not Q4 and not the validation partition. The decision partition
was already used to choose the model's policy, so results on it are
optimistic for choosing a new policy. No fitting, data replay, model
modification or deployment occurred.

## What happened

There are 845 severe cases (8.45%) in the decision partition. Its severe
average precision is 0.16365, above the 0.0845 prevalence baseline; this
indicates some ranking signal, not proof of adequate operational quality.

The final policy multiplies calibrated probabilities by `[1, 2, 1]` for
on-time, moderate and severe respectively, then selects the maximum. With
that policy, it raised **no severe alerts on the decision partition**,
as it also did on the 10,000-flight validation sample. The original
macro-F1 decision grid allowed only 0.5, 1 or 2 as the severe multiplier
and imposed no minimum severe recall. With the moderate multiplier fixed
at 2, all three choices raised no severe alerts on the decision set.

The severe class was 4.65% of the earlier calibration partition and
8.45% of the decision partition. On the decision partition, mean
calibrated severe probability was 5.27%; observed severe prevalence was
8.45%. The following descriptive bins show underestimation on this
population:

| Calibrated severe probability | Flights | Mean probability | Observed severe rate |
| --- | ---: | ---: | ---: |
| [0, 0.05) | 5,589 | 3.27% | 5.22% |
| [0.05, 0.10) | 3,647 | 6.91% | 10.94% |
| [0.10, 0.20) | 764 | 12.08% | 20.16% |

These are descriptive bins, not proof of a particular cause. Calibration
period differences, model behavior, feature availability and their
interactions require further investigation.

## Illustrative policy sensitivity

Keeping on-time and moderate multipliers at 1 and 2, respectively, and
changing only the severe multiplier produces these **decision-set**
results. These values were explored on the same data used for policy
selection and must not be presented as validation performance:

| Severe multiplier | Macro-F1 | Severe true alerts | All severe alerts | Severe precision | Severe recall | Accuracy |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.3151 | 0 | 0 | undefined | 0.00% | 76.38% |
| 4 | 0.3280 | 19 | 51 | 37.25% | 2.25% | 76.41% |
| 6 | 0.3611 | 104 | 461 | 22.56% | 12.31% | 75.34% |
| 8 | 0.3722 | 218 | 1,121 | 19.45% | 25.80% | 72.63% |
| 12 | 0.3517 | 423 | 2,754 | 15.36% | 50.06% | 63.47% |

This demonstrates a potential decision-policy trade-off without refitting;
it does not establish that any row is suitable for production. Selecting a
policy requires an explicit recall/false-alert objective, a frozen rule
and evaluation on a separate chronological population. The existing 2023
validation has already been used iteratively and is not an independent
final test; Q4 is reserved for the VM and has also been examined in prior
work. Do not select or deploy a new policy solely from this table.

## Frozen-rule local validation

On 11 December José requested testing the previously recommended
`[1, 2, 8]` rule. The rule was fixed before scoring the existing
10,000-flight January–September 2023 validation partition. The same saved
candidate was used without refitting or modifying its artifacts; its
original `[1, 2, 1]` confusion matrix was independently reproduced.
Candidate and validation partition checksums were verified. Q4 was not
accessed. This validation population has been used iteratively in the
project and is not an independent final test.

| Metric | Original `[1, 2, 1]` | Proposed `[1, 2, 8]` |
| --- | ---: | ---: |
| Macro-F1 | 0.35143 | 0.35741 |
| Accuracy | 76.62% | 63.19% |
| Severe precision | undefined (no alerts) | 13.57% |
| Severe recall | 0.00% | 50.99% |
| Severe true alerts / total alerts | 0 / 0 | 385 / 2,838 |
| Severe false alerts | 0 | 2,453 |
| Moderate recall | 13.02% | 3.51% |

Proposed-rule confusion matrix, with actual classes as rows and predicted
classes as columns, in on-time/moderate/severe order:
`[[5883, 53, 1857], [805, 51, 596], [362, 8, 385]]`.
The 2,453 false severe alerts include 1,857 on-time and 596 moderate-delay
flights. The rule finds many more severe cases but misses 370 of 755 and
substantially reduces accuracy and moderate recall. It was not installed,
approved for deployment or tested on a VM.

## Balanced-rule exploratory comparison and validation

José requested an adjustment after the `[1, 2, 8]` test. On the already
used decision partition, nine moderate multipliers (1, 1.5, 2, 2.5, 3,
4, 5, 6, 8) and severe multipliers from 4 to 16 in steps of 0.25 were
compared with the on-time multiplier fixed at 1. The highest macro-F1 in
this exploratory grid was 0.41457 at `[1, 5, 9.25]`; its decision-set
moderate recall was 36.59% and severe recall 14.44%. The candidate was
recorded before validation. This is not a globally optimal rule, and the
decision set has already been used for multiple choices.

The same saved candidate and validation examples were checksum-verified,
and the original model policy's confusion matrix was reproduced. These
are repeated results on an iteratively used validation set, not an
independent final test:

| Metric | `[1, 2, 8]` | `[1, 5, 9.25]` |
| --- | ---: | ---: |
| Macro-F1 | 0.35741 | 0.39580 |
| Accuracy | 63.19% | 54.39% |
| Moderate recall | 3.51% | 40.63% |
| Severe recall | 50.99% | 37.48% |
| Severe precision | 13.57% | 14.14% |
| Severe true alerts / total alerts | 385 / 2,838 | 283 / 2,002 |
| Severe false alerts | 2,453 | 1,719 |

The adjusted confusion matrix in actual-row/predicted-column
on-time/moderate/severe order is
`[[4566, 1866, 1361], [504, 590, 358], [249, 223, 283]]`.
The adjusted rule improves macro-F1 and moderate recall at the cost of
lower accuracy and severe recall. No policy was installed, no model was
retrained and Q4 was not accessed.

## Precision-prioritized rule with a recall constraint

José requested prioritizing precision and specified a minimum **50%
severe recall on the decision set**. Using the saved model, moderate
multipliers 0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6 and 8 were crossed with severe
multipliers 4 through 24 in steps of 0.25, keeping the on-time multiplier
at 1. Of 417 qualifying grid points, `[1, 2, 12]` had the highest severe
precision on the decision set: 15.36%, at 50.06% severe recall, with
2,331 false severe alerts among 10,000 flights. This is a grid-limited,
in-sample selection, not a global optimum.

The candidate was fixed before another local validation calculation, and
the candidate, replay evidence and validation partition hashes were
checked. The baseline confusion matrix matched the candidate report.
These validation examples have been repeatedly used, so results are not
an independent final test:

| Metric | `[1, 2, 8]` | `[1, 5, 9.25]` | `[1, 2, 12]` |
| --- | ---: | ---: | ---: |
| Severe recall | 50.99% | 37.48% | 71.79% |
| Severe precision | 13.57% | 14.14% | 10.74% |
| Severe false alerts | 2,453 | 1,719 | 4,505 |
| Moderate recall | 3.51% | 40.63% | 0.90% |
| Accuracy | 63.19% | 54.39% | 47.88% |
| Macro-F1 | 0.35741 | 0.39580 | 0.29002 |

For `[1, 2, 12]`, the actual-row/predicted-column confusion matrix in
on-time/moderate/severe order is
`[[4233, 11, 3549], [483, 13, 956], [209, 4, 542]]`.
The 50% recall constraint was met on validation, but precision, false
alerts, moderate recall and accuracy all worsened against `[1, 2, 8]`.
It does not satisfy the requested precision improvement on this
validation set. No policy was installed, the model was not retrained, and
Q4 was not accessed.

## Validation exploration for `[1, 5, 9.25]`

At José's request, the fixed candidate was evaluated again on the same
10,000 local validation records to break down its existing results. The
candidate, replay evidence and partition hashes were verified, and its
confusion matrix reproduced the result above. This is descriptive
analysis of repeatedly used validation data, not a new independent test
or evidence that any particular feature caused the result.

| Class | Support | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| On time | 7,793 | 85.84% | 58.59% | 0.6965 |
| Moderate delay | 1,452 | 22.02% | 40.63% | 0.2856 |
| Severe delay | 755 | 14.14% | 37.48% | 0.2053 |

The class F1 scores average to macro-F1 0.3958. Of the 7,793 on-time
flights, 1,866 were predicted moderate and 1,361 severe: 3,227 false
delay predictions. Among severe predictions, 1,361 were actually on time,
358 moderate and 283 severe.

| Validation month 2023 | Flights | Severe cases | Macro-F1 | Severe precision | Severe recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| January | 1,085 | 98 | 0.3968 | 16.97% | 28.57% |
| February | 999 | 51 | 0.3497 | 4.64% | 13.73% |
| March | 1,125 | 86 | 0.3810 | 14.69% | 30.23% |
| April | 1,110 | 84 | 0.3902 | 14.17% | 40.48% |
| May | 1,138 | 48 | 0.3803 | 8.24% | 31.25% |
| June | 1,093 | 101 | 0.4244 | 19.60% | 38.61% |
| July | 1,136 | 124 | 0.3733 | 16.92% | 54.03% |
| August | 1,203 | 83 | 0.3752 | 11.95% | 49.40% |
| September | 1,111 | 80 | 0.4373 | 17.45% | 32.50% |

Monthly scores vary and each severe subgroup is small; these numbers do
not establish statistical significance or identify the cause of the
variation. The retrospective simulation and feature availability
limitations remain applicable.

In the validation feature records, `origin_departure_delay_mean_2h` was
null in all 10,000 examples. By contrast, the route, carrier-origin and
origin-hour severe-prior fields were non-null in all 10,000 examples, and
the 14-day origin-arrival-volatility field was null in one. Non-null
does not prove a specific history level was populated or predictive, and
the all-null field's cause and effect require further investigation.
No new policy was selected and Q4 was not accessed.

## Exploratory macro-F1 tuning on validation

On 11 December José requested adjusting the rule to maximize F1 after
removing the earlier 50% severe-recall constraint. The saved candidate
was verified and evaluated without fitting. This search **directly used
the 2023 validation labels to select weights**: 4,608 grid combinations
with on-time fixed at 1, moderate from 0.25 to 12 in steps of 0.25, and
severe from 0.25 to 24 in steps of 0.25. The original candidate policy's
confusion matrix was reproduced before the search.

| Metric on tuning data | `[1, 5, 9.25]` | Grid maximum `[1, 3.5, 6.5]` |
| --- | ---: | ---: |
| Macro-F1 | 0.39580 | 0.42633 |
| Accuracy | 54.39% | 66.40% |
| On-time F1 | 0.69646 | 0.80250 |
| Moderate F1 | 0.28565 | 0.26946 |
| Severe F1 | 0.20530 | 0.20704 |
| Moderate recall | 40.63% | 27.89% |
| Severe recall | 37.48% | 26.89% |
| Severe precision | 14.14% | 16.83% |
| Severe false alerts | 1,719 | 1,003 |

The grid maximum's actual-row/predicted-column confusion matrix in
on-time/moderate/severe order is
`[[6032, 999, 762], [806, 405, 241], [402, 150, 203]]`. Most of the
macro-F1 increase is due to the on-time class; moderate and severe
recall both decrease. This is a grid-limited in-sample optimum and its
score is not independent validation or guaranteed future performance.
An independent temporal evaluation remains necessary, and Q4 has already
been used in earlier project work. No policy was installed, the model was
not retrained and Q4 was not accessed.

## Finer local weight grid

At José's request, a further grid searched the strongest coarse-grid
region using the same fixed model and reused validation labels. On-time
weight was 1, moderate weights ranged from 3.000 to 4.000, and severe
weights from 5.750 to 7.500, both in increments of 0.025: 2,911
combinations. Candidate, replay-evidence and validation-partition hashes
were checked, and the original policy's confusion matrix was reproduced.
No fitting or Q4 access took place.

The best combination in this finer grid was `[1, 3.5, 6.475]`:

| Metric on tuning data | Result |
| --- | ---: |
| Macro-F1 | 0.426367 |
| Accuracy | 66.46% |
| Moderate recall | 27.96% |
| Severe recall / precision | 26.62% / 16.86% |
| Severe true / false alerts | 201 / 991 |

Its actual-row/predicted-column confusion matrix in
on-time/moderate/severe order was
`[[6039, 1002, 752], [807, 406, 239], [403, 151, 201]]`.
The previous coarse-grid maximum `[1, 3.5, 6.5]` scored 0.426333,
only 0.000034 lower. The finer result is the best observed in the tested
grid, not a proven global maximum or an independently validated score.
The rule was not installed.

## Wider programmatic weight search

José requested a programmatic search to compare several results. On the
same previously reused validation examples, the on-time multiplier was
fixed at 1 and 640 moderate multipliers from 0.025 through 16 were
searched in steps of 0.025. For each moderate multiplier, the search
examined all distinct severe-weight intervals that change a prediction
on these examples. This evaluated 6,400,640 decision regions without
refitting the model. A small synthetic test, including tied thresholds,
checked the threshold enumeration against direct predictions; the
candidate and inputs were hash-verified and the original confusion
matrix was reproduced.

The maximum and illustrative minimum-severe-recall alternatives below
maximize macro-F1 **on the searched validation examples**. The recall
thresholds in this table are descriptive alternatives, not requirements
or evidence of performance on another population:

| Minimum severe recall in search | Weights `[on-time, moderate, severe]` | Macro-F1 | Severe recall | Severe precision | False severe alerts | Accuracy |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| None | `[1, 3.5, 6.481417095341909]` | 0.42689 | 26.89% | 16.94% | 995 | 66.46% |
| 30% | `[1, 3.5, 6.818764927002524]` | 0.42430 | 31.13% | 16.39% | 1,199 | 65.66% |
| 40% | `[1, 3.5, 7.696000922245364]` | 0.41387 | 40.26% | 14.87% | 1,741 | 63.21% |
| 50% | `[1, 3.45, 8.67680572456333]` | 0.40021 | 50.07% | 13.89% | 2,344 | 60.18% |

The first rule's confusion matrix is
`[[6037, 1000, 756], [807, 406, 239], [402, 150, 203]]`,
with actual classes as rows and predicted classes as columns in
on-time/moderate/severe order. Its score is only 0.00053 higher than
the preceding finer grid's 0.42637.

These are grid-limited, **in-sample tuned results**, not independent
validation. Moderate weights between grid points and outside the searched
range were not exhaustively examined. Weights can sit near decision
boundaries, so rounding them can alter predictions. No genetic algorithm
was needed for this deterministic finite-example search. No policy was
installed, no fitting occurred and Q4 was not accessed.

## Recorded stopping point

On 11 December José chose to stop further weight tuning at the observed
grid maximum `[1, 3.5, 6.481417095341909]`, with in-sample macro-F1
0.42689, severe recall 26.89% and severe precision 16.94%. This is a
record of the tuning outcome at that point, not evidence of performance
on new flights.

## Local policy installation

José subsequently requested installation. A new local candidate at
[`artifacts/operational-policy-2026-12-11/`](../../../artifacts/operational-policy-2026-12-11/)
contains the exact selected multipliers; the original recovered candidate
was preserved. The already fitted predictor was not retrained.

The new report SHA-256, to be supplied independently to the trusted
candidate loader, is
`87919eb3e2f2b63329698b2c5589603a7e4ea2cf9568923b1c01cb48ff59dae0`.
Its model SHA-256 is
`94918c0f41ef8693f6427b3c0832cc7f319c2d4f3ad6ebef7fb3806844c51c4e`;
the report records the original report and model hashes and explicitly
labels the policy-selection population. Validation and the three coverage
scenarios were rescored without fitting.

The new candidate was reloaded with the trusted loader. Its multipliers,
unchanged validation probabilities and the selected rule's full
confusion matrix were verified; the original candidate's report and model
hashes were checked again. The 0.42689 macro-F1 is **in-sample policy
selection**, not independent validation. Recovery provenance limitations
still apply. No Q4 evaluation, VM transfer, deployment or publication
occurred; existing serving defaults were not changed.
