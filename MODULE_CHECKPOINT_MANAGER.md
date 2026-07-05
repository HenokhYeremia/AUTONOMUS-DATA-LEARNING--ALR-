# MODULE: Checkpoint Manager

## MODULE OVERVIEW
### Purpose
Preserve execution state at deterministic points to enable resume and recovery of pipeline workflows without loss of progress.
### Scope
Owns the end-to-end lifecycle of checkpoints — from trigger qualification through preparation, saving, verification, and completion — for a single pipeline execution session. Acts as the authoritative source for checkpoint-related state queries during normal operation, pause, and recovery flows.
### Responsibilities
1. Qualify checkpoint trigger signals and initiate the checkpoint lifecycle.
2. Transition checkpoint state through TRIGGERED → PREPARING → SAVING → VERIFYING → COMPLETED.
3. Support both full checkpoints (complete execution snapshot) and incremental checkpoints (delta since last full checkpoint).
4. Maintain an immutable, ordered checkpoint list that survives process restarts.
5. Expose checkpoint metadata (timestamp, type, size, integrity hash, dependent node set) to authorized consumers.
6. Coordinate with Execution Engine to freeze and release pipeline state during save windows.
7. Notify Recovery Manager and Storage Monitor of checkpoint outcomes.
8. Enforce configurable retention policies (count-based, age-based, or size-based eviction).
### Non-Responsibilities
1. Execute or advance pipeline computation steps.
2. Detect failures or trigger recovery autonomously.
3. Render or format checkpoint data for user-facing visualization.
4. Compress, encrypt, or replicate checkpoint artifacts to remote storage (delegated to Storage Monitor).
5. Make scheduling decisions about when a checkpoint should occur.

---

## MODULE BOUNDARIES
### Inputs
- Trigger signal (time-based, event-based, or explicit API call)
- Pipeline execution graph snapshot from Execution Engine
- Current session metadata (session_id, pipeline_id, execution_offset)
- Retention policy configuration
- Storage availability status from Storage Monitor
### Outputs
- CheckpointCreated event with checkpoint_id, type, timestamp, and integrity hash
- CheckpointLoaded event with checkpoint_id and restored state reference
- Checkpoint lifecycle state transitions (observable via event stream)
- Checkpoint metadata records written to persistent store
- Eviction notices for expired checkpoint entries
### Dependencies
- Execution Engine — provides frozen pipeline state and coordinates pause/resume windows
- Recovery Manager — consumes checkpoint events for recovery strategy selection
- Storage Monitor — validates available capacity and reports integrity of persisted artifacts
- Time Service — supplies monotonic timestamps for checkpoint ordering
### Dependents
- Recovery Manager — loads checkpoints to restore pipeline state
- Execution Engine — queries checkpoint list for resume scheduling
- Visualization Manager — consumes CheckpointCreated for chart state snapshots
- Audit / Observability pipeline — consumes all checkpoint lifecycle events

---

## MODULE STATE
### Owned State
- checkpoint_list (persistent) — ordered sequence of checkpoint records; each record contains checkpoint_id, type (full|incremental), base_checkpoint_id (if incremental), timestamp, integrity_hash, size_bytes, node_ids, lifecycle_state, retention_tag
### Observed State
- Execution Engine state (running, paused, failed)
- Storage Monitor capacity and health status
- Current session metadata (session_id, pipeline_id)
### Transient State
- In-progress checkpoint buffer (data being serialized but not yet committed)
- Verification digest computed during VERIFYING phase
- Trigger debounce timer state
### Persistent State
- checkpoint_list (survives process restart, backed by durable storage)
- Retention policy counters (number of full checkpoints, total size consumed)
### State Guarantees
- checkpoint_list is append-only: once a checkpoint record reaches COMPLETED it is never mutated in place; eviction removes the entire record atomically.
- At most one checkpoint may be in PREPARING or SAVING at any time.
- A checkpoint_id is never reused.
- Integrity hash covers both the checkpoint metadata and the frozen execution state; any mismatch during load causes the checkpoint to be treated as UNVERIFIED.

---

## MODULE EVENTS
### Produced Events
- CheckpointCreated { checkpoint_id, type, timestamp, integrity_hash, pipeline_id, session_id }
- CheckpointLoaded { checkpoint_id, timestamp, restored_node_ids }
- CheckpointVerificationFailed { checkpoint_id, expected_hash, actual_hash }
- CheckpointEvicted { checkpoint_id, reason, retention_tag }
### Consumed Events
- PipelinePaused (from Execution Engine) — eligible trigger window opened
- PipelineFailed (from Execution Engine) — checkpoint may be used for recovery
- StoragePressure (from Storage Monitor) — triggers retention re-evaluation
- PeriodicTick (from Time Service or scheduler) — time-based trigger evaluation
### Event Guarantees
- CheckpointCreated is emitted after VERIFYING passes and before the checkpoint record is committed to persistent state.
- Events are delivered at-least-once to registered consumers within the same process.
- CheckpointLoaded is emitted after a successful integrity verification and before any dependent module accesses restored state.

---

## MODULE CONTRACTS
### Runtime Contracts
- C1: The module SHALL NOT initiate a new checkpoint while an existing checkpoint is in PREPARING or SAVING.
- C2: The module SHALL complete the VERIFYING phase within a configurable timeout (default 30 s) or transition the lifecycle to FAILED.
- C3: The module SHALL reject a load request for a checkpoint whose lifecycle_state is not COMPLETED.
### Quality Contracts
- Q1: Checkpoint creation (TRIGGERED → COMPLETED) SHALL complete within 5 % of the checkpoint data size in seconds for full checkpoints, and within 2 % for incremental checkpoints.
- Q2: The checkpoint_list query SHALL return results within 100 ms for any session.
### Failure Contracts
- F1: If storage is unavailable during SAVING, the lifecycle SHALL transition to FAILED and the partial artifact SHALL be discarded.
- F2: If integrity verification fails, the module SHALL emit CheckpointVerificationFailed and transition the lifecycle to FAILED; the checkpoint SHALL NOT be added to checkpoint_list.
### Interaction Contracts
- I1: The module SHALL freeze pipeline state within 500 ms of receiving a qualified trigger.
- I2: The module SHALL release pipeline state within 100 ms of reaching COMPLETED or FAILED.

---

## MODULE LIFECYCLE
### Initialization
1. Load persistent checkpoint_list from durable storage.
2. Validate integrity of last-known checkpoint record; mark any UNVERIFIED entries.
3. Register event handlers with Execution Engine and Storage Monitor.
4. Start trigger evaluation loop (timer and event listeners).
5. Emit ModuleReady event with checkpoint count summary.
### Active
- Evaluate checkpoint triggers (time-based, event-based, or explicit API).
- Execute checkpoint lifecycle transitions.
- Serve checkpoint metadata queries.
- Enforce retention policy on checkpoint_list.
### Paused
- Cease new checkpoint trigger evaluation.
- Allow in-flight checkpoint to complete VERIFYING or FAILED.
- Continue serving metadata queries.
- Hold checkpoint_list mutation until resumed.
### Recovery
- On request from Recovery Manager, locate nearest valid checkpoint (full or incremental chain).
- Verify integrity of located checkpoint; if chain, verify all links.
- Emit CheckpointLoaded with restored state reference.
- If no valid checkpoint exists, emit CheckpointLoadFailed.
### Shutdown
1. Complete any in-flight checkpoint that is past VERIFYING phase; abort earlier phases.
2. Persist checkpoint_list and retention counters.
3. Unregister event handlers.
4. Emit ModuleShutdown event.

---

## MODULE QUALITY
### Performance Expectations
- Checkpoint lifecycle throughput: at least 1 checkpoint per 30 s for incremental, 1 per 5 min for full.
- Metadata query latency: p99 < 200 ms.
- Memory overhead: in-progress checkpoint buffer limited to 512 MB; beyond that, streaming serialization is used.
### Reliability
- checkpoint_list write is confirmed only after durable fsync.
- Integrity hash computed with SHA-256; verified on every load.
- Module operates correctly with zero checkpoints (empty list is valid).
### Recoverability
- On process restart, full checkpoint_list is reconstructed from persistent storage.
- Any checkpoint in PREPARING or SAVING at time of crash is discarded (no partial recovery).
- CheckpointLoaded requires a valid integrity chain.
### Observability
- Prometheus / OpenTelemetry metrics: checkpoint_duration_seconds, checkpoint_size_bytes, checkpoint_lifecycle_total by state, checkpoint_verification_results.
- Structured log lines at each lifecycle state transition with checkpoint_id and duration.
### Explainability
- checkpoint_list provides an audit trail of all checkpoints ever created (until evicted).
- Each checkpoint record includes timestamp and trigger reason for full traceability.
- Failure modes are recorded with a reason string and the emitting sub-phase.
### Extensibility
- New checkpoint types can be added by implementing a strategy interface and registering it in the trigger evaluator.
- Retention policies are pluggable via a policy function that receives the current list and returns eviction candidates.

---

## MODULE FAILURE MODEL
### Failure Types
| Type | Description | Detection |
|------|-------------|-----------|
| TRIGGER_OVERFLOW | Trigger received while lifecycle is busy | State guard in trigger evaluator |
| SAVE_FAILURE | Unable to serialize or persist frozen state | Storage Monitor error / I/O exception |
| VERIFICATION_FAILURE | Integrity hash mismatch after save | Computed hash ≠ expected hash |
| TIMEOUT | Lifecycle phase exceeds configured timeout | Wall-clock timer per phase |
| LOAD_FAILURE | Requested checkpoint not found or corrupt | Load-by-id lookup returns empty / hash mismatch |
### Detection
- Synchronous error returns from storage calls.
- Timer-based phase timeout watchers.
- Integrity hash comparison in VERIFYING phase.
- Attempted load of missing or failed checkpoint returns explicit error code.
### Mitigation
- TRIGGER_OVERFLOW: back-pressure via a bounded queue (size 1); excess triggers are dropped with a log warning.
- SAVE_FAILURE: discard partial artifact; allow retry if configured (max 2 retries).
- VERIFICATION_FAILURE: same as SAVE_FAILURE; discard and retry.
- TIMEOUT: abort the lifecycle phase, mark checkpoint as FAILED.
- LOAD_FAILURE: notify Recovery Manager to attempt alternative checkpoint or degrade.
### Escalation
- If two consecutive checkpoints enter FAILED state, emit CriticalCheckpointFailure and notify Recovery Manager for potential DEGRADE_CONTINUE decision.
- If storage is unavailable for more than 60 s, emit StorageUnavailable and pause trigger evaluation.
### Recovery
- On process restart, rebuild checkpoint_list and issue a checkpoint_consistency report.
- Recovery Manager may request CheckpointLoaded with a specific checkpoint_id; module verifies integrity before returning state.

---

## MODULE EXTENSIBILITY
### Extension Points
- CheckpointTriggerStrategy: allows custom trigger logic (e.g., ML model confidence threshold, external webhook).
- RetentionPolicy: pluggable function (checkpoint_list → eviction_set).
- CheckpointSerializer: custom serialization format for frozen state (default: protocol buffers).
### Customization Rules
- A trigger strategy MUST return a boolean and a reason string; it MUST NOT block for longer than 1 s.
- A retention policy MUST NOT mutate checkpoint_list directly; it returns a list of checkpoint_ids to evict.
- Custom serializers MUST implement the read/write/verify interface defined in CHECKPOINT_MODEL.md.
### Future Evolution
- Distributed checkpoint coordination for multi-worker pipelines.
- Tiered checkpoint storage (hot/warm/cold) with automated migration.
- Checkpoint diff visualization for user-facing step comparison.
- Pluggable encryption at rest for checkpoint artifacts.

---

## MODULE TESTABILITY
### Verification Objectives
- Correct lifecycle transitions for all paths (full, incremental, failure, timeout).
- Retention policy eviction produces correct candidate set.
- Concurrent trigger evaluation does not produce duplicate in-flight checkpoints.
- Persistent state survives simulated crash and restart.
### Acceptance Criteria
- AC1: Given a qualified trigger, the lifecycle reaches COMPLETED within the configured timeout.
- AC2: Given a simulated SAVE_FAILURE, the module emits CheckpointVerificationFailed and the record is NOT in checkpoint_list.
- AC3: Given a load request for a COMPLETED checkpoint, the module returns the state reference within 100 ms.
- AC4: Given a full checkpoint followed by two incremental checkpoints, the chain reconstructs fully.
### Observable Behaviors
- Lifecycle state is observable via event stream and status endpoint.
- checkpoint_list size is monotonic non-decreasing (until eviction).
- Trigger overflow is silent-dropped (log warning, no crash).
- Integrity hash is exposed in CheckpointCreated event for external verification.
### Runtime Validation
- Module exposes a /healthz endpoint that reports last successful checkpoint timestamp and count of failed checkpoints.
- A background goroutine periodically verifies a random COMPLETED checkpoint's integrity (audit mode).

---

## MODULE TRACEABILITY
### Architecture Source
- Derived from the Pipeline Resilience & State Management architecture decision record.
- Checkpoint lifecycle states align with the system-wide state machine conventions defined in ARCHITECTURE.md §5.2.
### Blueprint Source
- CHECKPOINT_MODEL.md defines the data structures for checkpoint_list entries and the serializer interface.
- Blueprint ID: CP-BP-001 (Checkpoint Lifecycle), CP-BP-002 (Retention Policy).
### Runtime Source
- Source trace: `modules/checkpoint_manager/` — core lifecycle, trigger evaluator, retention enforcer.
- Test trace: `tests/modules/checkpoint_manager/` — lifecycle, persistence, trigger.
### Research Objectives
- RO-EXEC-003: "The system shall resume from the last valid checkpoint within 30 s of restart."
- RO-RES-001: "No more than 60 s of work shall be lost on unplanned failure."
### Quality Attributes
- Availability: checkpoint_list reads available even during lifecycle failure (degraded but not down).
- Integrity: every checkpoint load is hash-verified before release.
- Maintainability: trigger strategies and retention policies are registered via a plugin interface without modifying core lifecycle code.
