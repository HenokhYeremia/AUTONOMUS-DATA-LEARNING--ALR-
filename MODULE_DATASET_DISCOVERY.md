# MODULE: Dataset Discovery — KE-01

## MODULE OVERVIEW

### Purpose
Discover and register datasets available for analysis by reading metadata (rows, columns, size, format), validating accessibility, and estimating memory footprint before downstream profiling begins.

### Scope
The module is responsible for locating datasets from configured sources, reading surface-level metadata, verifying that the dataset is accessible and well-formed, and producing a discovery record. It does not compute any statistical profile or content analysis.

### Responsibilities
- Enumerate datasets from configured source directories or streams.
- Read basic metadata: row count, column count, file size, file format, encoding.
- Validate dataset accessibility (permissions, path existence, format recognisability).
- Estimate in-memory footprint based on row count, column types, and sample sizing.
- Reject malformed or inaccessible datasets with a clear failure reason.
- Deduplicate datasets already discovered in the current session.
- Emit a structured discovery event for each successfully discovered dataset.
- Track discovery provenance (source path, discovery timestamp, session ID).

### Non-Responsibilities
- Does not compute statistical profiles (column-level statistics, missing values, distributions).
- Does not sample data rows for inspection.
- Does not recommend or rank datasets.
- Does not modify or transform dataset content.
- Does not persist discovery records beyond the active session.

---

## MODULE BOUNDARIES

### Inputs
- Discovery trigger (session start, user request, schedule tick).
- Configuration: source paths, file patterns, format hints.
- File System handle: directory listing, file open/read head.

### Outputs
- Dataset metadata record (per dataset): rows, columns, size, format, encoding, accessibility flag, footprint estimate.
- Diagnostics log: rejected paths, access errors, format warnings.

### Dependencies
- File System (external): directory enumeration, file attribute reading, head-of-file reads.
- Storage Monitor (external): available space, mount health, latency hints.
- Configuration Provider: source definitions, exclusion patterns.

### Dependents
- Dataset Profiler (KE-02): consumes dataset metadata to begin profiling.
- Knowledge Engine (KE-03/KE-04/KE-05): consumes metadata for session tracking and scoping.

---

## MODULE STATE

### Owned State
- `dataset_metadata` — session-scoped map of dataset identifier to discovery record (rows, columns, size, format, encoding, footprint estimate, timestamp).

### Observed State
- File System directory tree and file attributes.
- Storage Monitor health and capacity readings.

### Transient State
- In-flight discovery batch (paths being probed, files currently being read for head metadata).
- Deduplication cache (recently discovered paths within batch).

### Persistent State
- None. All state is session-scoped and discarded on shutdown.

### State Guarantees
- A dataset appears at most once per session in `dataset_metadata`.
- Metadata is immutable after emission of the discovery event (no post-hoc edits).
- Rejected datasets carry an explicit failure reason and are not retried automatically.

---

## MODULE EVENTS

### Produced Events
- `DatasetDiscovered` — payload: dataset_id, metadata record, source path, session_id, timestamp.
- `DatasetRejected` — payload: source path, failure category, detail message.

### Consumed Events
- `SessionStarted` — resets owned state, loads configuration.
- `DiscoveryRequested` — trigger to begin or resume discovery.

### Event Guarantees
- `DatasetDiscovered` is emitted exactly once per unique dataset per session.
- Rejected datasets produce `DatasetRejected`; no subsequent event is emitted for the same path.
- Events are emitted synchronously within the discovery batch; ordering follows enumeration order.

---

## MODULE CONTRACTS

### Runtime Contracts
- All file reads are head-only (first N bytes); full file content is never loaded.
- Metadata parsing does not exceed 10 seconds per dataset.
- Discovery batch completes within 5 minutes or reports partial results.

### Quality Contracts
- Discovery of accessible datasets must succeed at least 99.5 % of the time.
- False negative rate (accessible dataset reported as inaccessible) must be below 0.5 %.
- Footprint estimate must be within ±20 % of actual load cost.

### Failure Contracts
- If the File System is unavailable, the module returns a system-level error and produces no discovery events.
- If a single dataset is inaccessible, the module produces `DatasetRejected` and continues with remaining datasets.
- If a dataset is malformed (unrecognised format), it is rejected with detail; the batch is not aborted.

### Interaction Contracts
- Discovery trigger is received after `SessionStarted`; discovery does not begin before session initialisation.
- Metadata record is immutable once written to `dataset_metadata`.
- Dependents read metadata after `DatasetDiscovered` is consumed.

---

## MODULE LIFECYCLE

### Initialization
1. Load configuration: source paths, patterns, exclusions.
2. Clear owned state from any prior session.
3. Subscribe to `SessionStarted` and `DiscoveryRequested` events.
4. Handshake with File System and Storage Monitor (verify availability).

### Active
- On `DiscoveryRequested`: enumerate configured sources, read head metadata, validate each dataset, write `dataset_metadata`, emit `DatasetDiscovered` or `DatasetRejected`.
- Maintain deduplication cache during batch.
- Report progress if batch spans many sources.

### Paused
- In-flight discovery is suspended; partially read metadata is discarded.
- No new `DatasetDiscovered` or `DatasetRejected` events are emitted until resumed.
- Deduplication cache is preserved across pause/resume within the same session.

### Recovery
- On crash during discovery, the session restarts; no partial metadata is recovered.
- No persistent state exists to recover; fresh discovery is performed.

### Shutdown
- Release File System handles.
- Clear owned state and deduplication cache.
- Unsubscribe from all events.

---

## MODULE QUALITY

### Performance Expectations
- Metadata extraction for a single dataset must complete in under 2 seconds for files up to 10 GB.
- Discovery batch rate: minimum 100 datasets per minute on local file systems.
- Memory overhead: under 50 MB peak during batch discovery.

### Reliability
- Deterministic: same source configuration produces the same discovery set (modulo external file changes).
- Transient file-system errors are retried once; permanent errors produce `DatasetRejected`.

### Recoverability
- No persistent state; full recovery is achieved by re-running discovery from configuration.
- Crash during discovery does not corrupt any external resource.

### Observability
- Log every dataset discovered, rejected, or deduplicated.
- Publish discovery progress (datasets found, datasets remaining) as session metrics.
- Expose `dataset_metadata` for live inspection.

### Explainability
- Each `DatasetRejected` carries a human-readable reason.
- Discovery decisions (accepted vs. rejected) are traceable to configuration rules.
- Footprint estimate rationale is derivable from file size and column count.

### Extensibility
- New source types (object storage, database catalogs) can be added via a source adapter interface.
- Additional metadata fields can be appended to the discovery record without breaking dependents.
- Custom file format recognisers can be injected through configuration.

---

## MODULE FAILURE MODEL

### Failure Types
| Type | Example |
|---|---|
| Source unavailable | Mount point missing, network storage unreachable. |
| Permission denied | Dataset file exists but cannot be read. |
| Unrecognised format | File extension unknown; magic bytes do not match known formats. |
| Corrupt header | File head is truncated or contains garbage. |
| Timeout | File read exceeds per-dataset or batch time limit. |

### Detection
- File System returns an error code or exception on open/read.
- Format detection returns no match.
- Read timer exceeds configured threshold.

### Mitigation
- Source unavailable: log and retry once; if still down, skip source and report.
- Permission denied: produce `DatasetRejected` with detail; continue.
- Unrecognised format: produce `DatasetRejected`; continue.
- Corrupt header: produce `DatasetRejected`; continue.
- Timeout: abort dataset, produce `DatasetRejected` with timeout reason; continue.

### Escalation
- If all configured sources are unavailable, emit a system-level alert and return an empty discovery set.
- Repeated timeouts (more than 10 % of datasets) trigger a configuration review recommendation.

### Recovery
- Dataset-level failures are not retried automatically.
- Source-level failures are retried once; if the source remains unavailable, it is excluded for the session.
- Operator may trigger a fresh discovery cycle after addressing the root cause.

---

## MODULE EXTENSIBILITY

### Extension Points
- **Source Adapter**: implement to add support for non-file-system sources (S3, Azure Blob, JDBC, etc.).
- **Format Recogniser**: implement to add support for custom or proprietary file formats.
- **Metadata Enricher**: hook to augment the discovery record with domain-specific attributes.

### Customization Rules
- Source adapters must return entries conforming to a standard enumeration contract.
- Format recognisers must expose a confidence score; the highest-confidence match wins.
- Enrichers must not mutate the base metadata record; they return supplemental fields merged by the module.

### Future Evolution
- Support for incremental discovery (detect new or changed datasets since last scan).
- Support for remote/cloud storage sources without blocking the active session.
- Support for dataset tags and annotations attached at discovery time.

---

## MODULE TESTABILITY

### Verification Objectives
- Given a set of known files, the module discovers exactly the accessible ones.
- Inaccessible files produce `DatasetRejected` events with correct reasons.
- Metadata fields (rows, columns, size, format) match the actual file properties.
- Footprint estimate is within the ±20 % contract.
- Deduplication prevents duplicate events for the same path.

### Acceptance Criteria
- 100 % of accessible test datasets are discovered.
- 100 % of inaccessible test datasets are rejected with a valid reason.
- No duplicate discovery events across multiple triggers.
- Discovery batch duration on a 1000-file directory is under 10 minutes.

### Observable Behaviors
- Event emission order matches source enumeration order.
- Progress metric increments monotonically.
- `dataset_metadata` is empty between sessions and populated only after discovery.

### Runtime Validation
- Assert no dataset appears twice in `dataset_metadata`.
- Assert every emitted event has a corresponding entry in `dataset_metadata`.
- Assert read handle count returns to zero after batch completion.

---

## MODULE TRACEABILITY

### Architecture Source
- KE-01 as defined in the Knowledge Engine architecture decomposition.

### Blueprint Source
- Dataset Discovery design document, requirements section 2.1–2.4.

### Runtime Source
- Session ID, discovery request ID, and source configuration version embedded in every event.

### Research Objectives
- Enable zero-touch dataset onboarding.
- Reduce time-to-profile by pre-validating datasets before profiling begins.

### Quality Attributes
- Performance: sub-second per-dataset metadata extraction.
- Reliability: deterministic discovery sets under stable conditions.
- Observability: full event trail and progress metrics.
