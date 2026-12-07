# Local BTS training benchmark — 6 December 2026

Requested by José Nuno Monsanto; measured on the shared local checkout by Codex.
This is a runtime/resource experiment, not model selection or a release export.
No application source, default training settings, safety caps or dependencies
were changed. No Q4 2023 observations were read.

## Data, machine and measurement

The existing official BTS downloader acquired and verified January, April, July
and October **2022** archives: 112,808,091 compressed bytes, 109 columns each.
The local manifest records official URLs, SHA-256, CRC/schema/date checks and
acquisition timestamps. These four seasonal months are a benchmark subset, not
the complete 21-month development snapshot required by the release notebook.
Files remain compressed under ignored `data/raw/bts/`; no members were extracted.

The production reservoir sampler scanned 2,261,648 rows in **117.96 seconds**:
2,194,683 eligible with valid predictors, 61,676 cancelled, 5,285 diverted and
4 invalid predictors. Seed42 selected 10,000 flights without balancing: 7,984
on-time, 1,368 moderate and 648 severe. Only pre-departure predictors were used.
All timed settings consumed the same records/labels and five chronological folds.

Machine: Intel Core i9-9900K, 8 physical cores/16 logical CPUs, affinity16;
62.7 GiB total RAM, approximately42.5 GiB available at intake. No cgroup-v2 quota
file was visible; no quota was invented. The current environment's `nvidia-smi`
could not communicate with a driver, and installed booster capability checks
select CPU. **No GPU performance or GPU-to-CPU artifact transfer was measured.**

Each case used the existing spawned-fold/cache/checkpoint implementation, robust
scaling, 64-tree models and the actual declared grid values. CPU budget8, total
admission budget12GiB, parent reserve2GiB, worker reserve1GiB, private cache128MiB
/256entries and dense-array limit256MiB were fixed. No training process was run
concurrently with another case. Cache contexts were cold at each new pool;
OS file/library caches may be warm. Small external machine activity was not
controlled, so differences of a few percent should not be overinterpreted.

An external supervisor polled the case's entire process tree at0.2seconds,
including parent, workers and resource tracker. **RSS sums shared pages more
than once; PSS apportions them.** Sampled peaks can miss brief allocation spikes.
These are measured process memory, not configured reservations or GPU memory.
Timing includes pool startup, extraction, fold-fitted scaling/PCA/LDA, classifier
fits, prediction, subgroup/normality/correlation diagnostics, JSON/IPC and durable
journal commits. `wall_training_seconds` excludes initial archive download,
reservoir sampling, interpreter import and benchmark-spec generation. Full
subprocess wall time, CPU time and RSS/PSS are also saved in the raw results.

## Worker/thread comparison

The fixed stress mix contains six candidates: forest none/broad and PCA-all/broad;
XGBoost PCA-numeric/medium and LDA-all/broad; LightGBM LDA-numeric/medium and
none/narrow. It covers all five projection arms, three subset widths, three
families and low/high declared grid corners, with5folds = **30fits per case**.
It is deliberately stratified, not a random estimate of the full search.

| Workers × threads | Fold workload (s) | Peak tree RSS (GiB) | Peak tree PSS (GiB) |
| --- | ---: | ---: | ---: |
| 1 × 1 | 66.53 | 0.794 | 0.732 |
| 2 × 1 | 35.63 | 0.989 | 0.865 |
| 2 × 2 | 31.55 | 1.002 | 0.877 |
| 4 × 1 | 19.82 | 1.431 | 1.193 |
| 4 × 2 | 19.27 | 1.586 | 1.337 |
| 8 × 1 | 15.02 | 2.134 | 1.665 |
| 8 × 1 repeat | 14.77 | 2.018 | 1.545 |

**Recommendation for bounded studies on this machine:8workers ×1thread** when
training is the main workload; **4×1** when keeping the machine responsive or
running other work. The eight-worker repeat was14.77s versus15.02s initially,
about4.5× faster than one worker. Four workers with two threads took19.27s,
only about3% faster than4×1 while using significantly more CPU time. Prefer
parallel independent fits over extra native threads for this measured workload.
The portable checked-in default remains2×1; it was not silently changed for
other machines. The example machine profile is in [recommended-execution.json](recommended-execution.json).
It is appropriate for **bounded candidate batches**, not the eager full catalog.
No16-worker/SMT, alternate cache-budget or GPU setting was benchmarked, so no
claim is made that8×1 is a global optimum.

## Full-search runtime and storage estimate

A separate calibration drew12 distinct subsets uniformly without replacement
from all591,871 valid subsets, using sampling seed20261206. They were assigned
without sorting to all12 family/grid entries and cycled across the five
representation arms (2–3candidates per arm). This covers all grid entries and
arms, but is a **very small sample**, not a statistical confidence interval.
The same60fold tasks took:

| Calibration | Fold workload | Throughput | Conditional exhaustive time |
| --- | ---: | ---: | ---: |
| 4×1 | 26.63s | 2.25 tasks/s | 12.49 years |
| 8×1 | 17.24s | 3.48 tasks/s | 8.08 years |

Formula: `887,806,515 base fits / measured fold-task throughput`. Five seeds are
already included in that full count; do not multiply by five again. There are
887,806,500CVfits plus15finalrefits, whose marginal time is negligible here.
The fixed broad-feature stress mix extrapolates to approximately14years at8×1.
A useful planning statement is therefore **order-of-years, roughly8–14years at
these measured throughputs**, not a days/weeks promise. This is a conditional
scenario range, **not lower/upper confidence bounds**. All12training months,
other seeds/folds, feature/parameter distributions, projection failures, cache
locality, per-seed pool restarts, actual long-lived journal growth, contention
and thermal behavior can change it. Download/sampling and one-off generation
costs are not multiplied per fit. GPU retries are not included: measured CPU
execution requires no accelerator retry. GPU speedups cannot be inferred.

More serious limits appear **before** such a full run can complete:

- A metadata-only experiment materialized the first1,000 actual exhaustive
  candidates and traced24,489,034allocated bytes, about24.5kB/candidate.
  Multiplying by35,512,260candidates suggests **about810GiB for candidate
  objects alone**, before reports and data. This is an indicative extrapolation
  from the first1,000, not a peak-RSS guarantee or a uniform catalog sample.
  The current driver eagerly lists all candidate settings and retains reports;
  it cannot safely launch the full search on this64GBmachine by raising caps.
- The uniformly sampled calibration averaged116,757bytes of compact JSON per
  completed fold record: **about104TB** over887,806,500folds, before SQLite
  indexes/page overhead, WAL, duplicate aggregate JSON, manifests or models.
  The broad-feature stress mix averaged2.35MB/record, a **2.09PB stress scenario**.
  Its largest record was14.68MB; most bytes were detailed Gaussian diagnostics,
  not classifier scores. These very different samples demonstrate sensitivity
  to projected dimension; neither is a reliable full-catalog storage forecast.
  The local filesystem had only approximately96GiB free at intake.

The full search is therefore **not feasible with the current eager driver and
per-fold diagnostic storage**, even though bounded worker execution itself fits
comfortably. Before a full study, stream candidate enumeration and per-family
aggregation, compact/deduplicate diagnostic evidence, estimate journal growth
and benchmark again. Those optimizations can retain every valid combination;
they were **not implemented or claimed** by this measurement request. Faster
workers alone cannot resolve the full search's combinatorial fit count.

## Validation and evidence

Nine cases completed **330foldfits with zero failed candidates**. All60uniform
fold-result checksums were identical between4×1 and8×1. All30fixed-workload
checksums were identical between1×1 and the8×1 repeat, including metrics and
diagnostics. No release-quality conclusions were drawn from those scores, no
final family was selected, and no release predictor was exported. Existing
software was exercised rather than changed; a redundant full regression run
was not needed for this data/documentation-only task.

- [Protocol, archive hashes, population/harness digests and machine facts](protocol.json)
- [Raw case timings, sampled process-tree memory, settings and storage extrapolations](results.json)
- [Candidate-allocation measurement](candidate-memory.json)
- [Cross-worker result verification](validation.json)

Full local operational evidence remains in ignored
`artifacts/benchmark-2026-12-06/`: population, per-case SQLite journals/logs,
benchmark JSON and the one-off harness copies. The harness is a local experiment,
not an installed/reusable application CLI. Its executable source remains outside
tracked documentation. Scripts were originally executed under `/tmp` with the
existing `/tmp/laia-ablation-venv/bin/python`; artifact copies preserve them and
their hashes for this machine. A fresh checkout must reacquire data and recreate
that local environment; the four-month manifest is not a full notebook release
input. No package/driver installation, source/config change, full exhaustive
training, remote/VMwrite, commit or push was performed.
