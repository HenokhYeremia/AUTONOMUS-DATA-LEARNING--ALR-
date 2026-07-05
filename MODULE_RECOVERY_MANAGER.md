# MODULE: Recovery Manager

## MODULE OVERVIEW
### Purpose
Handle pipeline execution failures by classifying the failure type, selecting and executing a recovery strategy, and coordinating state restoration so that the pipeline can resume or terminate in a known state.
### Scope
Owns the recovery decision process for all 24 failure types across 6 categories that occur during pipeline execution. Selects among five recovery strategies — RETRY, RESTORE, RESTORE_ADAPT, DEGRADE_CONTINUE, ABANDON — and orchestrates their execution. Operates within a single execution session and does not manage cross-session or cross-pipeline recovery.
### Responsibilities
1. Receive and classify failure events from subsystem detection points.
2. Map each failure type to one of five recovery strategies using a configurable decision matrix.
3. Execute RETRY: re-invoke the failed step with the same inputs and configuration up to a configurable retry limit.
4. Execute RESTORE: request a checkpoint from Checkpoint Manager, restore execution state, and resume from the restored point.
5. Execute RESTORE_ADAPT: restore from checkpoint and apply a configuration or input adaptation before re-execution.
6. Execute DEGRADE_CONTINUE: mark the failed step as degraded, log the failure, and allow the pipeline to continue without the affected output.
7. Execute ABANDON: halt the pipeline, persist the failure context, and notify dependent modules that the session is unrecoverable.
8. Emit lifecycle events (RecoveryStarted, RecoveryCompleted, RecoveryFailed) for observability and dependent coordination.
### Non-Responsibilities
1. Detect failures or classify raw signals into failure types (detection is subsystem-owned).
2. Prevent failures from occurring.
3. Modify or repair the root cause of a failure (e.g., fix a network partition or disk corruption).
4. Render recovery status or history in a user-facing interface.
5. Make cross-session or cross-pipeline recovery decisions.

---

## MODULE BOUNDARIES
### Inputs
- FailureDetected event { failure_type, source_component, timestamp, context_payload }
- Checkpoint availability report from Checkpoint Manager
- Execution Engine state snapshot (current step, retry count, inputs, outputs)
- Recovery decision matrix configuration (strategy per failure type, with overrides)
- Session metadata (session_id, pipeline_id, execution_offset, step_history)
### Outputs
- RecoveryStarted event { recovery_id, failure_type, strategy, timestamp }
- RecoveryCompleted event { recovery_id, strategy, outcome, restored_offset }
- RecoveryFailed event { recovery_id, failure_type, strategy, reason }
- Recovery instruction to Execution Engine (retry, restore, degrade, or abort)
- Updated recovery_status (session-level record of recovery attempts)
### Dependencies
- Checkpoint Manager — provides checkpoint list and loads checkpoint state for RESTORE / RESTORE_ADAPT strategies
- Execution Engine — executes retry instructions, applies restored state, reports step results
- Time Service — supplies monotonic timestamps for recovery sequencing
- Configuration Store — provides the recovery decision matrix and per-strategy limits
### Dependents
- Execution Engine — receives recovery instructions and state
- Visualization Manager — consumes RecoveryStarted / RecoveryCompleted for chart state updates
- Audit / Observability pipeline — consumes all recovery lifecycle events
- Orchestrator / Scheduler — notified on ABANDON for session teardown

---

## MODULE STATE
### Owned State
- recovery_status (session) — current recovery record containing recovery_id, failure_type, strategy, attempt_count, state_before, state_after, started_at, completed_at, outcome; persists for the duration of the session and is checkpointed after each recovery attempt
### Observed State
- Execution Engine step state (pending, running, completed, failed)
- Checkpoint Manager checkpoint list and COMPLETED checkpoint availability
- FailureDetected event stream
### Transient State
- In-progress adaptation payload (for RESTORE_ADAPT — not persisted until recovery completes)
- Retry attempt counter (reset per failure type within a session)
- Decision evaluation cache (avoids re-evaluating the decision matrix for duplicate signals)
### Persistent State
- recovery_status is persisted to the session checkpoint after each recovery attempt completes; survives process restart within the same session
- Decision matrix configuration (persistent, loaded at initialization)
### State Guarantees
- recovery_status is append-only within a session; each recovery attempt gets a unique recovery_id.
- The module SHALL NOT mutate recovery_status while a recovery attempt is in progress.
- recovery_status entries are never evicted during a session; on ABANDON the final entry is written before module shutdown.

---

## MODULE EVENTS
### Produced Events
- RecoveryStarted { recovery_id, session_id, failure_type, strategy, attempt_count, timestamp }
- RecoveryCompleted { recovery_id, session_id, strategy, outcome, duration_ms, restored_offset }
- RecoveryFailed { recovery_id, session_id, failure_type, strategy, reason, attempt_count }
- RecoveryStrategyChanged { recovery_id, previous_strategy, new_strategy, reason } (when strategy escalates)
### Consumed Events
- FailureDetected { failure_type, source_component, timestamp, context_payload } (primary trigger)
- CheckpointLoaded { checkpoint_id, timestamp, restored_node_ids } (from Checkpoint Manager during RESTORE)
- StepCompleted { step_id, output } (from Execution Engine after RETRY)
- StepFailed { step_id, failure_type, context } (from Execution Engine when retry also fails)
### Event Guarantees
- RecoveryStarted is emitted before any strategy action is taken; RecoveryCompleted or RecoveryFailed is always emitted as the terminal event for each attempt.
- FailureDetected events are consumed at-most-once per unique (session_id, failure_type, step_id, offset) tuple; duplicates are silently deduplicated.
- All recovery events include a monotonically increasing recovery_id for ordering.

---

## MODULE CONTRACTS
### Runtime Contracts
- C1: The module SHALL select a strategy for every received FailureDetected event within 50 ms.
- C2: The module SHALL NOT execute RETRY more than the configured retry limit (default 3) for a single (session_id, step_id, failure_type) combination.
- C3: The module SHALL NOT emit RecoveryCompleted for ABANDON; it SHALL emit RecoveryFailed only.
- C4: The module SHALL complete strategy execution (excluding pipeline re-execution time) within 10 s for non-ABANDON strategies.
### Quality Contracts
- Q1: Strategy selection resolution SHALL complete in p99 < 100 ms from event receipt.
- Q2: Recovery decision matrix reload (on configuration change) SHALL complete within 5 s without dropping in-flight recovery attempts.
### Failure Contracts
- F1: If Checkpoint Manager fails to load a requested checkpoint, the module SHALL escalate from RESTORE to ABANDON after one retry.
- F2: If Execution Engine is unavailable during a recovery action, the module SHALL retry once after 5 s; if still unavailable, emit RecoveryFailed and escalate to ABANDON.
### Interaction Contracts
- I1: The module SHALL wait for Execution Engine to confirm step completion before marking a RETRY recovery as completed.
- I2: The module SHALL send a restore instruction to Execution Engine only after receiving CheckpointLoaded.

---

## MODULE LIFECYCLE
### Initialization
1. Load recovery decision matrix from Configuration Store.
2. Initialize retry counters for all failure types to zero.
3. Register event handler for FailureDetected.
4. Recover recovery_status from session checkpoint if resuming after restart.
5. Emit ModuleReady with loaded strategy count.
### Active
- Listen for FailureDetected events and classify the failure type.
- Select and execute recovery strategy.
- Emit lifecycle events for each recovery attempt.
- Update recovery_status after each recovery attempt completes.
- Monitor retry counters and enforce limits.
### Paused
- Buffer incoming FailureDetected events (up to capacity 100); do not execute strategies.
- Allow in-flight recovery attempt to reach a terminal event (RecoveryCompleted or RecoveryFailed).
- Do not update recovery_status until resumed.
### Recovery
- On session resume after process restart, read most recent recovery_status entry.
- If the last recovery was in-progress (no terminal event), treat the session state as UNKNOWN and execute RESTORE to the most recent valid checkpoint.
- If no checkpoint is available, escalate to ABANDON.
### Shutdown
1. Allow any in-flight recovery to reach a terminal event (max 30 s wait).
2. Persist recovery_status to session checkpoint.
3. Unregister event handlers.
4. Emit ModuleShutdown event with final recovery count summary.

---

## MODULE QUALITY
### Performance Expectations
- Strategy selection: p99 < 100 ms.
- Recovery instruction dispatch: < 50 ms from decision.
- recovery_status write: p99 < 50 ms.
- No measurable impact on pipeline step execution latency during idle (no failure).
### Reliability
- Decision matrix is validated at load time; invalid entries cause a startup error.
- Duplicate FailureDetected events are idempotently handled (dedup key: session + step + failure_type + offset).
- recovery_status is fsynced before any recovery event is emitted externally.
### Recoverability
- On restart, recovery_status is reconstructed; any in-progress attempt is resolved to ABANDON.
- The module itself is stateless with respect to pipeline data; only metadata is persisted.
- Checkpoint Manager availability is verified at startup; if unavailable, the module starts in DEGRADE-only mode.
### Observability
- Metrics: recovery_attempts_total by strategy and outcome, recovery_duration_seconds, strategy_selection_latency_ms.
- Structured logs at every lifecycle event with recovery_id, strategy, and duration.
- recovery_status provides a session-scoped audit trail of all recovery attempts.
### Explainability
- Each RecoveryStarted/RecoveryFailed event includes the failure type, selected strategy, and reason for the decision.
- The decision matrix is human-readable configuration (YAML/JSON) and can be dumped at runtime.
- strategy escalation (e.g., RETRY→RESTORE→ABANDON) is recorded in RecoveryStrategyChanged events.
### Extensibility
- New failure types can be added to the decision matrix without code changes.
- Custom strategy logic can be injected via the RecoveryStrategy interface (see RECOVERY_MODEL.md).
- Degradation policies are configurable per failure type (e.g., which outputs are marked degraded).

---

## MODULE FAILURE MODEL
### Failure Types (6 categories, 24 total)
| Category | Example Types |
|----------|---------------|
| Transient Infrastructure | NETWORK_TIMEOUT, RATE_LIMIT_EXCEEDED, RESOURCE_CONTENTION |
| Persistent Infrastructure | DISK_FULL, NODE_FAILURE, NETWORK_PARTITION |
| Data Quality | SCHEMA_MISMATCH, NULL_VIOLATION, OUTLIER_DETECTED |
| Computation | MEMORY_OVERFLOW, DIVISION_BY_ZERO, TIMEOUT_EXCEEDED |
| Dependency | API_DOWN, DATABASE_UNAVAILABLE, CACHE_MISS |
| Logical | INVARIANT_VIOLATION, STATE_CONFLICT, DEADLOCK |
### Detection
- FailureDetected events are consumed from subsystem detection points; the module does not perform raw detection.
- Detection is validated: an unrecognized failure_type string causes a configuration error at startup, not a runtime crash.
### Mitigation
- Strategy selection is the primary mitigation mechanism: each failure type maps to a strategy in the decision matrix.
- RETRY includes exponential backoff (base 1 s, multiplier 2, cap 60 s).
- RESTORE_ADAPT applies a per-failure-type adaptation template (e.g., schema coerce, null fill) before re-execution.
- DEGRADE_CONTINUE records the degraded output in recovery_status and notifies downstream nodes.
### Escalation
- RETRY → RESTORE after retry limit exhausted.
- RESTORE → ABANDON if checkpoint load fails.
- RESTORE_ADAPT → ABANDON if adaptation produces invalid state.
- If three consecutive recovery attempts in a single session result in RecoveryFailed, emit CriticalRecoveryFailure and escalate to ABANDON regardless of strategy.
### Recovery
- Module's own recovery (self-healing): on restart, replay recovery_status and resolve in-progress entries.
- The module itself can be recovered from a checkpointed recovery_status; no external restore needed for its own metadata.

---

## MODULE EXTENSIBILITY
### Extension Points
- RecoveryStrategy interface: implement RETRY, RESTORE, RESTORE_ADAPT, DEGRADE_CONTINUE, ABANDON; new strategies can be added.
- FailureClassifier: maps raw failure signals to the 24 canonical failure types.
- AdaptationTemplate: per-failure-type transformation applied during RESTORE_ADAPT.
### Customization Rules
- A custom strategy MUST return one of the five canonical outcomes (success, retry_needed, restore_needed, degrade, abandon).
- An adaptation template MUST NOT modify the checkpoint state; it produces a derived input set.
- The decision matrix can be overridden per session via runtime configuration.
### Future Evolution
- Machine-learning-guided strategy selection based on historical recovery outcomes.
- Cross-session failure pattern analysis to recommend decision matrix updates.
- Dry-run mode for recovery strategy validation without side effects.
- Multi-pipeline recovery coordination (e.g., cascading failure handling).

---

## MODULE TESTABILITY
### Verification Objectives
- Every failure type maps to exactly one strategy per the decision matrix.
- RETRY exhausts its limit and escalates to the next strategy.
- RESTORE_ADAPT applies the correct template and produces valid adapted inputs.
- DEGRADE_CONTINUE correctly marks affected nodes and allows pipeline progression.
- ABANDON halts the pipeline and writes the final recovery_status entry.
- Duplicate FailureDetected events are correctly deduplicated.
### Acceptance Criteria
- AC1: Given a FailureDetected event with a transient failure type, the module executes RETRY at least once.
- AC2: Given a RETRY that exhausts its limit followed by a valid checkpoint, the module executes RESTORE.
- AC3: Given an ABANDON decision, the module emits RecoveryFailed and the pipeline does not advance.
- AC4: Given a restart during an in-progress RETRY, the module resolves to ABANDON after reconstructing recovery_status.
### Observable Behaviors
- RecoveryStarted is always followed by RecoveryCompleted or RecoveryFailed (terminal).
- recovery_status entries grow monotonically within a session.
- Duplicate FailureDetected events for the same (session, step, type, offset) produce no new recovery attempt.
- Strategy escalation is visible via RecoveryStrategyChanged events.
### Runtime Validation
- Module exposes a /healthz endpoint with last recovery outcome, total attempts, and current strategy.
- A diagnostic endpoint /recovery/status returns the current recovery_status for the session.
- Configurable recovery dry-run mode: evaluates strategy and logs decision but does not execute.

---

## MODULE TRACEABILITY
### Architecture Source
- Derived from the Failure Handling & Recovery architecture decision record (ARC-FR-002).
- Five-strategy model aligns with the system-wide resilience patterns defined in ARCHITECTURE.md §6.3.
### Blueprint Source
- RECOVERY_MODEL.md defines the 24 failure types, decision matrix structure, and strategy interfaces.
- Blueprint ID: RC-BP-001 (Strategy Selection), RC-BP-002 (Failure Classification).
### Runtime Source
- Source trace: `modules/recovery_manager/` — strategy selector, strategy executors, status tracker.
- Test trace: `tests/modules/recovery_manager/` — strategy logic, escalation, persistence.
### Research Objectives
- RO-EXEC-004: "The system shall recover from transient infrastructure failures within 60 s without operator intervention."
- RO-RES-002: "No single failure type shall cause unrecoverable data loss without an operator-visible escalation."
### Quality Attributes
- Resilience: the module itself fails safely — if it cannot load its decision matrix, it defaults to ABANDON for all failure types.
- Maintainability: failure type mapping and strategy logic are separated; failure types are data, not code.
- Auditability: every recovery decision and outcome is recorded in recovery_status with full context.
