# MODULE: Dataset Profiler — KE-02

## MODULE OVERVIEW

### Purpose
Compute a comprehensive statistical profile of a discovered dataset, including column-level statistics, missing-value analysis, distribution summaries, correlation analysis, and representative sample extraction.

### Scope
The module operates on a dataset that has already been discovered and validated. It reads the full content (or a statistically significant sample for large datasets), computes descriptive statistics, and produces a profile record. It does not interpret the profile or recommend any downstream action.

### Responsibilities
- Compute per-column statistics: data type, cardinality, missing count and ratio, min/max/mean/median/std for numeric columns, top-K frequent values for categorical columns.
- Generate distribution summaries: histogram bins (numeric), frequency tables (categorical).
- Compute pairwise correlation matrix for numeric columns.
- Extract a representative sample of rows (deterministic or random, configurable size).
- Detect constant columns, near-constant columns, and columns with high missingness above a configurable threshold.
- Flag columns with a single value or with cardinality equal to row count (candidate keys).
- Emit a structured profile-completed event with the full profile record.

### Non-Responsibilities
- Does not recommend data cleaning strategies or transformation rules.
- Does not score or rank datasets.
- Does not evaluate business rules or domain constraints.
- Does not persist profiles beyond the active session (caching aside).
- Does not determine dataset suitability for any specific use case.

---

## MODULE BOUNDARIES

### Inputs
- Dataset metadata record from Dataset Discovery (KE-01): rows, columns, format, encoding, footprint estimate.
- Full dataset content (read from file system or stream).
- Configuration: sampling strategy, histogram bin count, correlation method, missingness threshold, sample size.

### Outputs
- Per-column statistics: type, count, missing count and ratio, unique count, min, max, mean, median, std deviation, top-K values with frequencies.
- Histogram bins for each numeric column.
- Pairwise correlation matrix (numeric columns only).
- Representative sample extract (set of rows, configurable size).
- Flags: constant column, high-missingness column, candidate key column.
- Diagnostics: data-type coercion warnings, truncation warnings.

### Dependencies
- Dataset Discovery (KE-01): provides validated dataset metadata record.
- File System (external): full dataset content access.
- Math / Statistics Library (external): histogram binning, correlation coefficient, standard deviation, median.

### Dependents
- Knowledge Engine (KE-03/KE-04/KE-05): consumes profile to activate rules and score strategies.
- Rule Evaluator (KE-03): refers to profile column statistics during condition matching.

---

## MODULE STATE

### Owned State
- `dataset_profile` — session-scoped map of dataset identifier to full profile record (column statistics, histograms, correlations, sample, flags).

### Observed State
- Dataset metadata record (from KE-01) for the dataset being profiled.
- Dataset content stream.

### Transient State
- In-flight profile computation: partial statistics, incremental histograms, row buffer for sampling.
- Intermediate correlation accumulator (pairwise sums).

### Persistent State
- None. Profile is scoped to the session. A short-lived cache may be retained for the duration of the session to avoid re-profiling the same dataset if requested again.

### State Guarantees
- A profile is computed at most once per dataset per session (cache hit serves subsequent requests).
- Profile is immutable after the `ProfileCompleted` event is emitted.
- Sample rows are deterministic if a fixed seed is configured; otherwise non-deterministic.

---

## MODULE EVENTS

### Produced Events
- `ProfileCompleted` — payload: dataset_id, full profile record, session_id, timestamp, profile version.

### Consumed Events
- `DatasetDiscovered` (from KE-01) — triggers profiling of the referenced dataset.
- `ProfileRequested` — user- or system-initiated request to profile a specific dataset.
- `SessionStarted` — resets owned state and cache.

### Event Guarantees
- `ProfileCompleted` is emitted exactly once per unique dataset per session.
- If profiling fails, an error event is emitted; no `ProfileCompleted` is produced for that dataset.
- Events are emitted after the full profile is computed and written to owned state.

---

## MODULE CONTRACTS

### Runtime Contracts
- Full scan of a dataset is performed only when necessary; for datasets exceeding a configurable row threshold, a statistical sample is profiled instead.
- Sampling must be representative: random sampling with a minimum of 10 000 rows or 10 % of the dataset, whichever is larger (configurable).
- Correlation matrix computation is limited to numeric columns only; non-numeric columns are excluded silently.

### Quality Contracts
- Column statistics error (for numeric columns) must be within ±5 % of the true value when sampling is used.
- Missing-value ratio must be exact (computed over the full dataset or over the sample; must be clearly labelled).
- Profile computation for a 1-million-row, 50-column dataset must complete in under 5 minutes on commodity hardware.

### Failure Contracts
- If the dataset content cannot be read (file deleted, permission revoked after discovery), an error is emitted and profiling is aborted for that dataset.
- If a column cannot be coerced to its declared type, a warning is logged and the column is profiled as its observed type.
- Out-of-memory during profile computation causes the module to abort the current profile and emit a system-level error; preceding profiles are unaffected.

### Interaction Contracts
- Profiling begins only after `DatasetDiscovered` or `ProfileRequested` is consumed.
- The profile record references the dataset metadata record via `dataset_id`.
- Dependents read `dataset_profile` after `ProfileCompleted` is consumed.

---

## MODULE LIFECYCLE

### Initialization
1. Load configuration: sampling strategy, histogram bins, correlation method, thresholds.
2. Clear owned state and cache from any prior session.
3. Subscribe to `DatasetDiscovered`, `ProfileRequested`, and `SessionStarted` events.
4. Initialise statistics library bindings.

### Active
- On `DatasetDiscovered` or `ProfileRequested`: retrieve dataset metadata, read content or sample, compute column statistics, generate histograms, compute correlations, extract sample, write `dataset_profile`, emit `ProfileCompleted`.
- Maintain per-session profile cache to avoid redundant computation.

### Paused
- In-flight profiling is suspended; partial results are discarded.
- No new `ProfileCompleted` events are emitted until resumed.
- Cache is preserved across pause/resume.

### Recovery
- On crash during profiling, the current dataset profile is lost; it will be re-profiled on next request.
- No persistent state exists to recover.

### Shutdown
- Release content stream handles.
- Clear owned state and cache.
- Unsubscribe from all events.

---

## MODULE QUALITY

### Performance Expectations
- Profile computation for datasets under 100 MB completes in under 10 seconds.
- Profile computation for datasets up to 10 GB (sampled) completes in under 5 minutes.
- Correlation matrix for up to 200 numeric columns computes in under 30 seconds.
- Memory overhead: under 200 MB peak during profiling of large datasets.

### Reliability
- Deterministic with fixed seed: same dataset and configuration produce an identical profile.
- Graceful handling of non-numeric, null, or malformed cell values.
- Type coercion warnings are logged but do not abort profiling.

### Recoverability
- No persistent state; crash recovery requires re-requesting profile.
- A per-dataset timeout prevents runaway profiling from blocking the session.

### Observability
- Log every profiling start and completion with timing.
- Log per-column warnings (type coercion, high missingness, constant detection).
- Expose `dataset_profile` for live inspection.
- Publish profiling progress as a session metric.

### Explainability
- Each statistic in the profile is traceable to its computation method (exact vs. sampled).
- Warnings include a human-readable explanation (e.g., "Column 'age' contains negative values").
- Histogram bin boundaries and frequency counts are transparent.

### Extensibility
- Additional statistics can be added as plugin computations without modifying the core pipeline.
- Custom distribution tests (normality, skew, kurtosis) can be injected.
- Alternative sampling strategies (stratified, reservoir) can be plugged in.

---

## MODULE FAILURE MODEL

### Failure Types
| Type | Example |
|---|---|
| Content read failure | Dataset file deleted or modified after discovery. |
| Type coercion error | Column declared as numeric contains non-numeric values. |
| Out of memory | Dataset is larger than available heap for in-memory computation. |
| Timeout | Profile computation exceeds configured per-dataset limit. |
| Correlation failure | Insufficient numeric columns or zero-variance columns produce degenerate matrix. |

### Detection
- File read returns EOF, permission error, or checksum mismatch.
- Type parser returns failure count above threshold.
- Memory allocator throws or host monitoring detects high watermark.
- Wall-clock timer exceeds threshold.
- Correlation computation detects zero-variance input.

### Mitigation
- Content read failure: abort dataset, emit error event; do not retry automatically.
- Type coercion: coerce to observed type, log warning, continue.
- Out of memory: abort current profile, emit system-level error; preceding profiles remain valid.
- Timeout: abort dataset, emit error event with timeout reason.
- Correlation failure: return empty correlation matrix, log warning.

### Escalation
- Repeated out-of-memory conditions (two or more) trigger a session-level alert and reduce the maximum sample size.
- Repeated timeouts trigger a configuration review recommendation.
- If the dataset content is unavailable at profile time, the Discoverer may be asked to re-validate on next session.

### Recovery
- A failed profile can be re-requested by the consumer after the root cause is addressed.
- No automatic retry; the module waits for a new `ProfileRequested` event.

---

## MODULE EXTENSIBILITY

### Extension Points
- **Statistic Plugin**: add custom column-level statistics (e.g., skewness, entropy, sparsity).
- **Sampling Strategy**: implement alternative sampling algorithms (stratified, reservoir, adaptive).
- **Distribution Test**: inject normality, uniformity, or custom distribution tests per column.

### Customization Rules
- Statistic plugins receive the column vector and return a key-value pair appended to the profile.
- Sampling strategies must conform to a contract: accept dataset handle and size, return row set.
- Distribution tests run after histogram generation and are non-blocking on failure.

### Future Evolution
- Incremental profiling: update profile after data append without full recomputation.
- Streaming profile: produce intermediate statistics before the full dataset is read.
- Profile diff: compare two profiles of the same dataset across time to detect drift.

---

## MODULE TESTABILITY

### Verification Objectives
- Given a known dataset, computed column statistics match expected values.
- Missing-value ratios are correct.
- Histogram bins cover the full range and sum to total non-missing rows.
- Correlation matrix is symmetric with ones on the diagonal.
- Sample extract contains valid rows from the dataset.
- Constant and high-missingness columns are correctly flagged.

### Acceptance Criteria
- 100 % agreement between profiler statistics and hand-computed statistics on test datasets.
- Profile computation on a 100 000-row dataset completes in under 30 seconds.
- All columns with >90 % missingness are flagged.
- Correlation matrix for 50 numeric columns has correct dimensions and properties.

### Observable Behaviors
- Profile is written to `dataset_profile` before `ProfileCompleted` is emitted.
- Sampling logs indicate whether sampling was used and what fraction of the dataset was read.
- Warnings are logged for every type coercion event.

### Runtime Validation
- Assert profile contains entries for all columns in metadata.
- Assert missing ratio is in [0, 1].
- Assert histogram bin counts sum to non-missing count.
- Assert correlation matrix is symmetric and square.

---

## MODULE TRACEABILITY

### Architecture Source
- KE-02 as defined in the Knowledge Engine architecture decomposition.

### Blueprint Source
- Dataset Profiler design document, requirements section 3.1–3.6.

### Runtime Source
- Dataset ID, session ID, profile version, and sampling configuration embedded in every event.

### Research Objectives
- Enable data-driven rule activation and strategy scoring.
- Provide sufficient signal to assess dataset quality without manual inspection.

### Quality Attributes
- Performance: sub-5-minute profiling for datasets up to 10 GB.
- Reliability: deterministic profiles with fixed seed.
- Observability: full warning and timing logs.
