# BTS dataset acquisition, field selection and ground-truth plan

> **25 October 2026 — jnmonsanto revision:** acquire all columns in the 24 official 2022–2023 monthly archives, retaining raw outcomes for audit while selecting predictors through a shared configuration. The compact-download recommendation below is historical. The implemented feature contract, strict API conventions and fixed disjoint train/validation/test periods are documented in [2_FEATURE_CONTRACT.md](2_FEATURE_CONTRACT.md).

Created: 13 October 2026. Planning only: no dataset was downloaded and no browser selections were changed during this review.

Sources inspected: the user's open [field dictionary](https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ) and [download form](https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr). Both identify **Reporting Carrier On-Time Performance (1987-present)**. The download form lists all the selectable field families, including the diversion fields beyond the dictionary's first page. The two tabs were read without clicking, scrolling, selecting fields or submitting downloads in the final inspection.

The [BTS table profile](https://www.transtats.bts.gov/TableInfo.asp?QO_fu146_anzr=b0-gvzr&gnoyr_VQ=FGJ) describes individual domestic flight records from reporting carriers. This is reporting-carrier coverage, not a claim to cover every airline/operation in the United States. Preserve the same table across all monthly downloads; do not substitute the separate marketing-carrier dataset or combine tables without a justified reconciliation.

## 1. Scope and recommendation

Acquire January–December 2022 and January–December 2023: **24 monthly partitions**. Keep geography set to **All** for the full project population. A single-state or airline subset is useful only as an explicitly labeled development sample. Preserve source records before applying the assignment's eligibility filters.

Download a compact but sufficiently broad set once, then evaluate smaller feature subsets locally. Downloading a column does not authorize using it as a predictor. Separate fields into predictor candidates, label/eligibility fields, identifiers/audit fields and optional diagnostics.

The final inspection showed geography All, year 2026, period January, and six airport ID/sequence/market fields checked. These are not a complete project selection: arrival delay, eligibility flags and principal schedule/carrier fields were unchecked. No changes were made. Before acquisition, explicitly choose 2022/2023 and verify the complete checklist for every monthly request.

Companion documents: [overall plan](../planning/0_IMPLEMENTATION_PLAN.md), [CI/CD plan](../cicd/0_implementation_plan_cicd.md). The latter governs reproducible data handoffs to training and two-/three-VM execution.

## 2. Names: page label, field identifier and actual export

The download page displays friendly names but its checkboxes expose upper-case field identifiers. Examples observed directly are `FlightDate` → `FL_DATE`, `Reporting_Airline` → `OP_UNIQUE_CARRIER`, and `ArrDelay` → `ARR_DELAY`. The tables below use those observed identifiers as our proposed canonical names. Confirm actual CSV headers and types from the first download; pre-zipped and custom exports may use different naming conventions.

Maintain an explicit versioned alias map when normalization is needed. Preserve the original archive/header and stop on unknown or conflicting aliases. Do not blindly uppercase/snake-case every header or rename the evaluator's public contract. Training normalization and API normalization must resolve the same semantic fields; instructor-provided payload examples remain authoritative for inference coverage.

## 3. Recommended first download checklist

### 3.1 Main predictor candidates

| Checkbox label | Observed identifier | Proposed treatment and rationale |
| --- | --- | --- |
| FlightDate | `FL_DATE` | Required date source; derive month, weekday and calendar features consistently |
| Reporting_Airline | `OP_UNIQUE_CARRIER` | Main operating/reporting-carrier category and required subgroup dimension |
| Origin | `ORIGIN` | Origin category; airport interactions and subgroup monitoring |
| Dest | `DEST` | Destination category; route interactions |
| CRSDepTime | `CRS_DEP_TIME` | Scheduled departure input; test hour buckets and circular time features |
| CRSArrTime | `CRS_ARR_TIME` | Scheduled arrival candidate; compare its additional value through ablation |
| CRSElapsedTime | `CRS_ELAPSED_TIME` | Planned duration candidate; useful without reconstructing cross-zone duration |
| Distance | `DISTANCE` | Numeric route characteristic; assess redundancy with planned duration |

These are sensible starting candidates based on availability and engineering utility, not an empirically established importance ranking. Verify they are available before scheduled departure and present in the evaluator payload. The first production model should not depend on a download-only field missing from inference.

Date-derived seasonality, carrier/airport interactions and departure time may help, but cannot reveal an unpredictable later disruption. Expect honest pre-departure prediction to be harder than a model using actual departure delay.

### 3.2 Mandatory labels and eligibility

| Checkbox label | Observed identifier | Role |
| --- | --- | --- |
| ArrDelay | `ARR_DELAY` | Ground-truth severity construction; prohibited predictor |
| Cancelled | `CANCELLED` | Eligibility filter/audit; prohibited predictor |
| Diverted | `DIVERTED` | Eligibility filter/audit; prohibited predictor |

These are necessary for preparing supervised development data even though they are unavailable to the pre-departure predictor. Download them with the legal fields so filtering/label construction is reproducible, then separate them before feature engineering.

### 3.3 Recommended identifiers and audit fields

| Checkbox label | Observed identifier | Initial role |
| --- | --- | --- |
| Flight_Number_Reporting_Airline | `OP_CARRIER_FL_NUM` | Record matching; optional categorical model experiment later |
| DOT_ID_Reporting_Airline | `OP_CARRIER_AIRLINE_ID` | Carrier identity reconciliation and reporting; alternate representation to test if supported |
| OriginAirportID | `ORIGIN_AIRPORT_ID` | Stable airport identity/audit; alternate category to test |
| DestAirportID | `DEST_AIRPORT_ID` | Stable airport identity/audit; alternate category to test |
| Year | `YEAR` | Partition/date consistency audit; not automatically a predictor |
| Month | `MONTH` | Date consistency audit; model can derive month from `FL_DATE` |
| DayofMonth | `DAY_OF_MONTH` | Date consistency audit and optional calendar feature |
| DayOfWeek | `DAY_OF_WEEK` | Date consistency audit; verify code convention before comparison |

**Recommended compact download: 19 fields**, comprising the eight predictor candidates, three label/eligibility columns and eight identity/audit columns above. A minimum 12-field prototype can omit the DOT/airport IDs and four redundant calendar columns, retaining the eight candidates, three label/eligibility fields and flight number. The 19-field acquisition gives more audit capability without requiring 19 model inputs.

Use airline/airport identity variants as alternatives or carefully justified feature groups; do not feed every equivalent code/ID to the model automatically. Treat numerical IDs and flight numbers as nominal identities, not continuous quantities. Keep a verified matching key outside `X`; a proposed composite key is date + operating carrier + flight number + origin + destination + scheduled departure. Check collisions rather than assuming it is unique.

## 4. Optional extensions and low-priority fields

| Fields on the page | Download/use recommendation |
| --- | --- |
| OriginCityMarketID, DestCityMarketID | Optional broader geographic categories; test whether they help sparse/new-airport handling |
| OriginState, DestState | Optional regional categories; test incremental value after airport/route inputs |
| DepTimeBlk, ArrTimeBlk, DistanceGroup | Optional audit/coarse representations; usually derive comparable model bins from existing schedule/distance fields |
| IATA_CODE_Reporting_Airline | Optional reconciliation; prefer unique reporting-carrier identity as the baseline |
| OriginAirportSeqID, DestAirportSeqID | Useful for versioned airport lookup work; lower priority for a compact first model |
| Quarter | Usually redundant with the date/month; derive when needed |
| City/state names, FIPS and WAC variants | Descriptive/audit uses; avoid multiple duplicate encodings without demonstrated value |
| Tail_Number | Exclude from the initial predictor; verify aircraft-assignment availability and evaluator support before any experiment |
| Flights | Investigate whether it varies meaningfully per flight; do not retain a constant/count field merely because it is numeric |

The first optional geographic expansion is city-market IDs and state codes, producing a controlled feature-family ablation. Stable airport IDs are preferable to sequence IDs for the initial identity representation, while sequence IDs can be valuable for time-versioned metadata. None guarantees robustness for genuinely unseen airports; unknown-category behavior still needs testing.

Tail-number history and external airport/weather metadata add availability and maintenance burdens. Current aircraft assignment in retrospective records need not match what was known before departure. A weather-delay field is not a weather forecast. Defer these extensions until static schedule models and the required pipeline work.

## 5. Exclude post-cutoff information from model inputs

Keep the predictor allowlist small and explicit. The cutoff is **before scheduled departure**, not actual takeoff. Do not include:

- Actual operations: DepTime, DepDelay, DepDelayMinutes, DepDel15, DepartureDelayGroups, TaxiOut, WheelsOff, WheelsOn, TaxiIn, ArrTime, ActualElapsedTime and AirTime.
- Arrival outcomes/encodings: ArrDelay, ArrDelayMinutes, ArrDel15 and ArrivalDelayGroups.
- Retrospective causes: CarrierDelay, WeatherDelay, NASDelay, SecurityDelay and LateAircraftDelay.
- Cancellation/diversion/gate-return outcomes: Cancelled, CancellationCode, Diverted, FirstDepTime, TotalAddGTime, LongestAddGTime and the diversion-related fields.

`CANCELLED`/`DIVERTED` and `ARR_DELAY` have permitted preparation roles, but remain outside predictors. Optional cause/operation fields can be stored separately for retrospective diagnostics, never selected by numeric dtype or admitted through PCA/LDA, ratios, missingness flags or encodings.

The dictionary's schedule-block fields describe scheduled time, despite being grouped under performance; assess semantics rather than excluding every column in that page section. Conversely, scheduled arrival is a future event whose plan can already be known before departure. Its legality depends on information availability, not event occurrence.

Published aggregate on-time percentages are not per-flight inputs. If building historical carrier/airport rates later, compute them only from earlier outcomes actually available at the prediction cutoff, with temporal training construction, smoothing, count/fallback features and a versioned serving lookup. Do not use full-2023 delay averages to predict early-2023 flights.

## 6. Ground truth and population rules

Apply these rules to historical data and released evaluation labels:

1. Validate cancellation/diversion flag encoding and require known noncancelled/nondiverted status.
2. Require a recorded arrival delay that parses as a finite valid numeric value. Missing target values are exclusions, not on-time labels.
3. Construct classes from `ARR_DELAY` without rounding before thresholding:

| Arrival delay in minutes | Target |
| --- | --- |
| Less than 15, including negative values | `on_time` |
| At least 15 and less than 60 | `moderate_delay` |
| At least 60 | `severe_delay` |

4. Fix class/probability-column ordering in model artifacts and metrics. Any internal integer codes must map consistently back to the three strings.
5. Record mutually exclusive exclusion reasons and counts; also report overlapping raw-quality flags where useful. Eligibility defines a conditional completed-flight task, not cancellation prediction.

BTS's recorded delay retains early arrivals, whereas its nonnegative delay variant clips them. Prefer the signed original for transparent audit; clipping early values to zero would leave these three class boundaries unchanged, but avoid mixing definitions silently. The binary 15-minute indicator cannot distinguish moderate from severe, so it is not enough ground truth by itself.

Example: scheduled departure at 10:00 and eventual arrival delay 72 minutes. Train using legal pre-10:00 information paired with `severe_delay`; the 72-minute value is supervision. At inference, record the prediction before any outcome is known, then compare it with the released label. Never rescore after learning the outcome and call it the original prediction.

Use the recorded delay rather than subtracting raw local HHMM arrival clocks. Date rollovers and origin/destination time zones make naive clock arithmetic unsafe. Preserve extreme but valid delays; do not clip targets/remove severe cases to improve metrics.

## 7. Download options and decision

### Option A — Manual custom field selection

Best initial route for transparency and a compact dataset.

1. Open the user's download page and confirm the reporting-carrier table.
2. Set geography All, year 2022 and the first monthly period. Use the 19-field checklist and record exact selections.
3. Download one pilot month. Verify file/archive integrity, actual headers, types, row/date coverage and required target/filter fields before repeating.
4. Repeat all 12 months for 2022, then all 12 for 2023, confirming fields remain selected after form updates. Preserve each original download filename and map it to a project partition.
5. Record selected fields, filters, download timestamp, source/table, bytes and SHA-256 checksum in the manifest. Download documentation/lookup files separately if useful.

Advantages: small files, clear acquisition decisions, easy pilot. Costs: manual repetition and risk of inconsistent selections. Mitigate through a 24-partition checklist and automated post-download validation. Manual acquisition does not prevent reproducible training if source snapshots/manifests are retained.

### Option B — The page's Prezipped File option

The option is visibly available. Evaluate it with one pilot month as a potential route for retaining a broader official raw snapshot, then project our selected columns locally. Read its help and inspect actual results in a later authorized interaction; its field/filter behavior and resulting schema were not tested in this read-only review.

Advantages if a suitable full monthly archive is supplied: fewer selection mistakes, easier later feature experiments, original broad source retained. Costs: greater transfer/storage, potentially different headers, many prohibited fields requiring strict separation. Choose it only after comparing contents/date coverage with a custom sample. Do not assume custom checkbox selections govern pre-zipped output.

### Option C — Scripted retrieval of official archive links

If Option B exposes stable official monthly download links, use those verified links to build a resumable acquisition job on VM1. Record a 24-item download manifest, retry with backoff and low concurrency, verify ZIP/content integrity and stage complete files atomically. Validate that a response is an actual archive rather than an HTML error page. Pin acquired bytes by checksum and retain changes as new snapshots.

No direct URL pattern or bulk endpoint was verified here; do not implement one from a guessed filename convention. Confirm official link behavior before scripting. This can offer the best repeatability once validated.

### Option D — Automating the custom download form

If stable archives are unavailable, a future acquisition script/browser workflow could repeat verified field/year/month selections. Session-dependent forms may require stateful request parameters and change over time, so a simple GET to the page is not a download API. Choose this only if its maintenance cost is justified; for 24 fixed historical months, manual acquisition plus automated validation may be simpler.

Keep interface automation separate from production training: CI should consume already validated snapshots, not depend on a live BTS form responding on every commit. Respect rate limits and access controls; no bypass of browser/security challenges.

### Option E — Third-party mirrors

Fallback only if the official acquisition route is persistently unavailable and the instructor accepts the substitute. Verify exact table, years, schema, population, labels, transformations and provenance against official samples. Mirrors often omit columns or mix marketing/reporting tables. Do not use them as the default solely because they are convenient.

**Recommended order:** pilot Option A; assess Option B; choose A for compact one-time acquisition or B/C for broad raw archives and repeatable retrieval. D is a maintenance tradeoff; E is the last resort. No downloads are authorized or performed by this planning document itself.

## 8. Storage, quality checks and data products

Store immutable original files on VM1 in either infrastructure layout, outside ordinary Git. Convert a selected typed view to Parquet partitioned by year/month. Keep independent views for predictors, labels/eligibility and identity/provenance, linked by verified internal keys. Use DVC optionally for snapshot pointers/remotes; log data hashes in MLflow regardless.

Planned outputs: source manifest, explicit header alias map/data dictionary, normalized eligible Parquet, exclusions/quality report, temporal split manifest, small deterministic CI fixture and monitoring reference snapshot. Raw archival data can include outcomes; model packages cannot expose them as predictors.

Checks after each acquisition/normalization:

- Required columns, expected datatypes and no unknown/conflicting header aliases.
- File checksum/integrity and date/year/month agreement with the requested partition.
- All 24 expected partitions present; no accidental current-year or duplicated-month input.
- Raw/eligible/excluded counts and missing target/filter flags reconciled.
- Category counts and missingness by month/carrier/airport; unfamiliar categories flagged, not discarded automatically.
- Date/calendar consistency with verified weekday encoding; valid scheduled HHMM parsing, including a documented midnight convention.
- Nonnegative/sensible distance and planned duration rules; quarantine impossible values without silently changing targets.
- Exact-source duplicates and composite-key collisions investigated. Distinct flights may share identical legal feature values; do not deduplicate `X` vectors.
- Class support and negative/extreme arrival delays inspected without leaking final-holdout outcomes into model choices.

Capture sample bytes/row count/memory from the first month to size full storage/processing. Do not assume two years fit entirely into pandas RAM. Use column projection, monthly processing and PyArrow/DuckDB scans as needed. Benchmark disk space for raw files, Parquet, experiments, event history and off-host backups.

## 9. Feature experiments and chronological evaluation

Download choice is an acquisition decision; model feature selection is a separate experiment. Start with date-derived month/weekday, operating carrier, origin, destination, scheduled departure, distance and planned duration. Compare scheduled arrival, route interactions and flight number later. Compare airport codes versus stable IDs with consistent unknown handling and evaluator availability.

Use Lab 3-style plots/correlations, H-tests/effect sizes, scaling, PCA/LDA and feature ablations only after legal-feature separation. Fit transformations/selection within chronological training folds. Nominal airline/airport IDs must not be treated as continuous sensors in correlation/PCA. Preserve original variables for a tree baseline; retain projections only if temporal performance/cost justifies them.

Use the overall plan's 2022 training and successive 2023 development windows, with October–December 2023 protected initially. Report macro-F1, per-class metrics/support, severe recall/AP, ROC-AUC from probabilities, subgroup results and resource costs. Keep final-holdout outcomes out of exploratory selection. Later centralized rounds remain prospective; use released labels for retraining only under the instructor's rules.

## 10. Inference and monitoring compatibility

The model accepts raw pre-departure records, not label/eligibility fields or a client-computed PCA vector. Resolve approved aliases and apply the same preprocessing package offline and in the API. Do not require all 19 downloaded fields: several are audit/target columns and will not appear at inference.

Preserve original event IDs/request-row positions and actual loaded release identity. Join later labels through a supplied stable ID or validated composite key; report collisions, unmatched records and label coverage. Do not join by incidental file order. Reference distributions need versions and seasonality context; airline/origin monitoring requires consistent operating identity throughout acquisition, serving and reports.

Unknown airports/carriers must produce valid predictions through fitted fallback rules. Retrospective reporting metadata can support audit, but never assume a current lookup reflects an earlier prediction-time state. Monitoring runs on VM3 in the three-VM layout or a separate VM2 project in the two-VM layout; acquisition/training data remain on VM1.

## 11. First implementation iteration and completion criteria

1. Confirm evaluator-supported legal fields and retain the acquisition checklist.
2. Acquire a single 2022 pilot month through the chosen route and validate headers/content.
3. Freeze the alias map, schemas, eligibility/target rules and manifest format.
4. Acquire and verify the remaining historical months; version the complete snapshot.
5. Build separate predictor/label/identity views, temporal manifests and a deterministic CI fixture.
6. Run EDA/baseline experiments with recorded legal-feature choices, then connect the validated snapshot to CI/CD delivery.

Dataset preparation is complete when the same snapshot/configuration reproduces the same eligible flights, class labels and temporal splits; prohibited fields cannot enter the predictor; and source-to-model-to-prediction lineage remains inspectable. The best final feature subset is selected by documented future-period evidence, not by the apparent informativeness of retrospective outcomes.
