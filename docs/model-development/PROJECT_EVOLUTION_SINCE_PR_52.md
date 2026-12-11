# Project evolution since the last merged PR

Prepared for José Nuno Monsanto on 10 December 2026. This is a technical
account of the work, rationale, evidence and intended direction; it is not a
claim that the proposed architecture is implemented or deployed.

## 1. Reference point and provenance

The latest merged GitHub PR observed on 10 December was
[#52](https://github.com/LAIA-Project/LAIA/pull/52), merging `develop` into
`main` on 8 December at 16:36:01 UTC (merge `82d0a021...`). The latest PR
merged into `develop` was
[#51](https://github.com/LAIA-Project/LAIA/pull/51), the Delivery feature
schema fix, at 16:08:52 UTC (merge `264dc083...`). The #52 PR record includes
that #51 merge.

The working branch observed for this account was
`feat/probabilistic-delay-features`, HEAD `264dc083...`: it starts from the
develop merge, **not** from the later main merge commit. The history-related
source, tests and documentation described below are local worktree changes;
they were not established as part of a later PR, commit or deployment.
Existing local changes were preserved. The exact author of every line cannot
be inferred from a dirty working tree; decisions and requests below are
attributed to José where the interaction records establish them.

Sources: [8 December interaction log](../memory/interactions/2026-12-08.md),
[9 December interaction log](../memory/interactions/2026-12-09.md),
[10 December interaction log](../memory/interactions/2026-12-10.md),
[project state](../memory/PROJECT_STATE.md), current local source and
local experiment artifacts. Logs include backfills and concurrent entries;
their file order is not always chronological. Times and claims below are
limited to what these sources establish.

## 2. Where we came from

The project already had a configurable flight-delay training and delivery
pipeline. Eligible BTS flights were labelled `on_time` for arrival delay
under 15 minutes, `moderate_delay` for 15 to under 60, and `severe_delay`
for 60 or more. Training and validation used pre-departure predictors and
chronological splits.

The completed [four-model study](experiments/2026-12-07-four-models/REPORT.md)
retained a 200,000-row LightGBM candidate using the selected mixed encoding
and class weighting. Its selected seed scored macro-F1 **0.386320**, severe
precision **12.657%** and severe recall **41.325%** on its saved 2023
validation sample. This was development/model-selection evidence, not an
independent final result. The sample has the same reported class supports
as the later history study, but exact per-row identity has not been
independently established across those two artifacts.

The motivation for exploring historical features was the limited ability of
schedule-only inputs to identify delayed flights without creating many false
severe alerts. The work sought to incorporate the outcomes of earlier
flights while preventing future labels from leaking into predictions. It was
not evidence that existing LightGBM was proven to be live or that a specific
new feature would solve the problem.

## 3. The development path

### Historical probability and availability

On 8 December José requested a probability-based feature approach and a
feature-store plan. Work progressed from synthetic calculations to
timezone-aware BTS preparation, chronological sampling and natural-population
history. A central question was **when an earlier flight's label could be
used**. The chosen retrospective simulation admits a historical label after
the estimated actual arrival instant, not at the target's outcome time or
before the prior flight lands. Real `/labels` callbacks instead become
available when received. Simulated receipt is an assumption, not proof that
the BTS label was historically published at that instant.

The local work addressed airport timezone mapping, DST ambiguity,
arrival-date rollover, stable identities, self-exclusion and model-fit
cutoffs. Other flights' outcomes are usable only when available strictly
before a prediction cutoff. Class weighting applies to training, not to
validation prevalence or historical counts. Early-arrival cases and
invalid or contradictory arrival timing exposed important edge cases; the
later user-approved handling counts and excludes unverifiable historical
outcomes rather than inventing times.

### Store, training and serving foundations

The research work added local store, seed, callback/outbox, replay, backup
and recovery foundations, along with opt-in history-aware training and
serving paths. Paired-study checks bind the relevant populations, protocol,
runtime and source evidence so comparisons cannot silently use different
flights or ignore a changed implementation.

These are **local research implementations**, not a production feature
platform. The history-aware runtime is loopback-only/research-oriented and
the ordinary production entry point is not wired to it. Standalone
history-aware release remains gated; operational readiness, source
freshness, model/seed binding, access controls, realistic load and recovery
evidence still require review. Existing capabilities must be evaluated for
reuse, rather than assuming either that everything is production-ready or
that all prior work should be discarded.

### Simplification and the current kernel design

José expressed concern that too many model features had been introduced and
asked for a much simpler historical-probability concept. Subsequent
clarification required **a classification for every flight**, including
cold-start cases where no historical probability exists. José supplied a
continuous-time, duration-aware hierarchical smoothing proposal and clarified
that the three class probabilities represent one normalized distribution;
scheduled duration, not actual elapsed duration, is the predictive context.
The earlier multi-feature historical design was superseded; its detailed
results are not repeated here in accordance with José's request.

The current local design computes a three-class probability vector using a
route/time/weekday/month hierarchy and duration-aware kernel with broad
backoff. It adds three probability columns to the history model. The
`MatchedHistoryPredictor` fits a base model and a history model: complete
history rows use the latter; rows without history use the base model. This
is a **routing pair**, not the proposed disruption/severity cascade. José
later noted that two probabilities determine the third; this is
mathematically true, though it does not prove that a tree model trained on
two columns will perform identically.

### How the historical probabilities were calculated

The initial paired arm used ten smoothed route and route/time aggregates. The
simplified arm predicts one normalized three-class distribution from prior
eligible flights under the simulated arrival/receipt cutoff. The target flight
is excluded. For each tier, sum the observed class counts weighted by the
applicable Gaussian kernels. Departure time uses the shortest circular distance
on a 1,440-minute clock with a 60-minute bandwidth. Scheduled duration uses the
ordinary difference with a 20-minute bandwidth. Use the product when both
kernels apply. If the effective class counts are `C[c]` and their sum is `N`,
the first populated tier gives `C[c]/N`. Each subsequent populated tier gives
`(C[c] + 10 * p_broader[c]) / (N + 10)`. The ladder starts with global and
origin duration estimates, adds origin/month, then route, route/time,
route/weekday/time and route/weekday/month/time with duration at the final tier.
Empty tiers pass through the broader estimate. When no estimate exists, the
router uses its schedule-only member. These are historical probability
features, not the later cascade's own calibrated class probabilities.
[Calculator source](../../laia_flights/features/probabilistic_history.py).

The controlled comparison reused the selected LightGBM recipe and training
policy without reopening feature or hyperparameter search. Both arms fitted
fresh weights on matched rows. The enriched arm fitted a schedule-only
fallback and a history-aware member with three probability columns. This
controls the starting recipe and preserves coverage for cold-start flights.
The later two-stage experiment changed the prediction factorization itself:
it tested whether the delay and conditional severity tasks would benefit
from separate estimators, using matched flat LightGBM as a control.

### The matched real-data comparison

José requested training and validation of the current probabilistic model
without another feature-combination search, retaining the chosen LightGBM
recipe. The final local comparison used:

- The same fixed numeric-calendar/numeric-departure/cyclic-arrival recipe,
  class weighting, 2022 chronological windows and five seeds.
- Identical, verified 200,000-row training populations and the same 10,000
  January–September 2023 validation flights for baseline and history.
- A history kernel with the existing default settings, not tuned values.
  The local archives were hash-identified, but the explicit local-data
  override is **not DVC lineage**.

The first attempts uncovered BTS midnight `2400`, contradictory
actual-arrival timing and invalid scheduled duration. Focused fixes and
counted exclusions were applied under the documented approval and scope;
existing outputs were retained and the paired baseline was rerun when
source identity changed. The completed v4 history run verified its
population pairing, and all five checksum-verified artifacts contained
both trained classifier members.

Five-seed means on the identical validation sample:

| Metric | Baseline | History |
|---|---:|---:|
| Macro-F1 | 0.383985 | 0.386398 |
| Accuracy | 53.41% | 54.334% |
| Severe precision | 12.824% | 13.256% |
| Severe recall | 43.311% | 43.841% |
| Severe average precision | 0.128582 | 0.135935 |

For the selected seed, history detected **331 versus 327** severe flights
and produced **2,166 versus 2,223** false severe alerts. Approximately
86.7% of history's severe alerts remained false. The history run took
1h31m08s versus 34m47.74s for the baseline, on this machine and protocol.
This is a modest observed improvement, not proof of generalization or
operational usefulness. Five classifier seeds do not measure temporal or
data-sampling uncertainty. Validation history coverage by route and
cold-start/fallback distribution were not measured.

The completed local artifacts are
[`kernel-study-baseline-2026-12-10-v4`](../../artifacts/kernel-study-baseline-2026-12-10-v4/)
and [`kernel-study-history-2026-12-10-v4`](../../artifacts/kernel-study-history-2026-12-10-v4/).
They are ignored local research outputs and may not exist in another
checkout. Q4 was not used for this study. The 2023 sample has been inspected
and used for model/seed selection, so it is not a pristine final test.

### Validation and deployment boundaries

During the current implementation work, **365 targeted integration tests**
passed in one run and **133 focused history/timing tests** passed after the
duration fix; these are not a claim that the full suite passed for the final
tree. Other earlier validation results are recorded in the interaction logs
and have their own scope.

The last verified deployment record used for the comparison identified a
**tree**, not the prepared LightGBM candidate. Its checksum-verified artifact
was evaluated on the matched 10,000 validation flights: macro-F1 **0.324825**,
accuracy **75.96%**, severe precision **16.67%** and severe recall **1.19%**.
That is historical workflow/artifact evidence, **not** a fresh live-service
inspection. No history-model deployment, VM transfer or MLflow publication
was performed by the comparison.

## 4. Where we are heading

José has requested a plan for a broader architecture that separates:

1. **Historical priors** for stable route/carrier/airport delay patterns.
2. **Operational state** for aircraft propagation and airport load.
3. **Point-in-time alignment** of schedules, events and weather forecasts.
4. A **two-stage probabilistic classifier**, calibration and decision policy.

The proposed cascade first estimates the probability of any arrival delay
of at least 15 minutes, then the probability of severe delay conditional on
being delayed. Their probabilities combine into the same three exclusive
classes. This is a proposed alternative to—not proof of superiority over—a
flat multiclass classifier or the existing cold-start router.

The requested inputs also include aircraft chain, scheduled airport load,
recent origin departure delays, route/carrier/origin prior groups, airport
volatility, forecast weather and calendar signals. This is a substantial
feature expansion compared with the earlier one- or two-probability
preference. Each block needs an explicit catalog, measurable ablations and
evidence that its data was available at prediction time. In particular,
retrospective BTS tail numbers can reflect later aircraft swaps, and weather
must be the forecast issued before the cutoff rather than later observations.

The complete [implementation plan](HIERARCHICAL_FLIGHT_DELAY_IMPLEMENTATION_PLAN.md)
sets out the source/clock decisions, feature definitions, leakage controls,
model equations, calibration, evaluation, DVC/MLflow, CI, serving, monitoring
and release gates. It is a **plan**, not implementation authorization.

## 5. What we are trying to achieve

The goal is not merely a higher single score. It is to produce a
reproducible, time-safe and operationally understandable prediction system
that:

- Separates on-time, moderate and severe arrival delays under the assignment's
  exact thresholds.
- Uses only information actually available at the requested prediction time.
- Evaluates whether historical and operational signals improve predictions
  on matched populations without hiding false alerts or minority-class loss.
- Supplies useful probability estimates and a reviewable decision policy,
  with calibration and performance tested on later, naturally distributed
  data.
- Can be versioned, monitored, recovered and deployed only after its data,
  model and runtime contracts have been verified and separately approved.

Prediction horizon, historical/live data availability, the policy for
pre-arrival departure observations, and acceptable alert costs remain open
decisions. Until those are resolved and evaluated, the proposed gains,
real-time coverage and production readiness remain unproven.

## 6. Subsequent two-stage research and operational adaptation

The preceding architecture discussion describes an earlier planning point.
José subsequently approved a reduced-input implementation and a local
paired study. The cascade uses LightGBM for any delay, CatBoost for severe
delay conditional on delay, then calibration and decision multipliers. Its
six historical prior probabilities and other engineered context were
calculated from BTS data under simulated schedule and event availability;
no weather, aircraft-chain or live-queue data was used.

The [full-scale report](experiments/2026-12-10-hierarchical-full.md) records
the populations, all five seeds, provenance, failures and trade-offs.
On the shared 10,000-flight validation sample the cascade averaged 0.404415
macro-F1 and 8.77% severe recall, versus 0.406953 and 7.95% for the matched
flat LightGBM. These are repeatedly used development data, not independent
test scores. Final schedules and event availability were simulated; the
results do not prove live feature parity.

The original cascade artifacts were saved locally, then registered in a
local DVC cache for a separate, opt-in research CI path. No DVC upload or
VM transfer has been verified. After the evaluator's `/classify` and
`/labels` payloads became clearer, José requested a new operationally
adapted cascade, trained and validated locally. A conservative prior-day
replay is planned because actual prediction lead times and callback
coverage are unknown. VM CI may run synthetic validation but no fitting;
the intended real Q4 test is on the VM. Q4 has been inspected in earlier
project evaluations and is not an untouched holdout.

The operational implementation now includes day-ordered replay and a
standalone inference API sharing feature assembly. A single monitoring
database records predictions, delayed callbacks and an indexed event
history; it separates live/sandbox and receipt/event clocks. Missing
schedule information uses explicit missing features rather than fabricated
timezones. Candidate loading verifies a separately trusted report hash,
source and runtime identity before deserialization. Synthetic parity,
retry, null and 1,000-row cascade/API checks passed locally, not on the VM.

An authorized local operational replay/train run started around 21:50 UTC
on 10 December; no fit or validation result was available at the last
check. An inference-only chronological Q4 evaluator has a synthetic test
and checks its DVC target; a real DVC 3.67.1 check rejected a modified
synthetic dataset. A no-fit local candidate packager and manual VM Q4
workflow were subsequently added, but neither has been exercised on an
actual candidate or VM. Retention and populated-history latency remain
open. The VM Delivery job is still disabled because its existing path
targets older models; the new cascade has not been tested on Q4, deployed
or published.

A separate Gunicorn image path now stages only explicitly listed runtime
files and keeps the model and monitoring database outside the image. It
loads a candidate through the trusted verifier and is included in no-fit
CI with a fail-closed unconfigured-startup check, an unfitted synthetic
1,000-row request and a callback/restart check. A local container request
with 100,001 synthetic history events took 12.94 seconds; this does not
establish real-model or VM latency. At 500,001 synthetic events, a
64-MiB temporary filesystem caused SQLite to fail its history query with
`database or disk is full` and the API returned 503. With 1 GiB of
temporary space the request completed in 65.439 seconds, exceeding the
30-second target. The test used concentrated synthetic history, not a
real candidate or VM; the serving path remains unfit for release until
the issue is addressed and verified.

Parallel work exposed another production concern: the existing generic
monitoring shipper prunes by server receipt age, which can remove a
callback still inside the flight-event feature window. The operational
CLI shipping mode now disables that generic cleanup and requires a
separately initialized feature database; a synthetic local test ships
predictions and delayed labels to a separate monitoring receiver without
deleting history. A safe bounded-retention policy, VM wiring, recovery and
actual-model performance are still open. See the
[operational work plan](OPERATIONAL_CASCADE_WORKPLAN.md) for constraints.

The operational inference API's durable ledger does not record failed
classifications. An optional authenticated process-local HTTP status and
latency exporter was therefore added outside the source-hashed training
modules, with queue availability exposed separately. It is not a durable
failure ledger and is not yet configured or verified on the VM. Locally,
Prometheus rules for server errors, slow classifications and unavailable
queues passed firing and resolution tests. Scraping, routing and alert
thresholds remain release work. The exact local CI image build and no-fit
smoke subsequently verified unauthenticated metrics rejection, initial zero
counters, a synthetic 1,000-row request and callback retry after restart.
CI now also selects the monitoring configuration regression tests.

An unintegrated materialized-event codec was prototyped to avoid repeating
validated schedule inference after restart. A small synthetic SQLite
round-trip and a 2,000-event decoding microbenchmark showed potential, but
do not establish full request latency. The work plan records timings and
the transactional integration, integrity, migration and scale limitations.
The prototype was then extended with an isolated bounded SQLite index and
small tests for history selection parity, atomic retries, concurrent writers
and backup during an uncommitted write. No automatic pruning was added;
safe future-query and late-callback bounds remain unknown.

Prepared a separate local operational Compose template with explicit
candidate/state/metrics mounts and resource limits, plus an optional
operational-store HTTPS shipper override. The API template passed a
synthetic 1,000-row local Compose smoke and restart; the shipper override
was configuration-validated only. Neither has been commissioned on a VM.
