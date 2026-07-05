# MODULE: Runtime Kernel

## MODULE OVERVIEW
### Purpose
Serve as the central coordinator of the runtime system, enforcing the OEDEO (Observe-Evaluate-Decide-Execute-Observe) control loop, governing state machine transitions across all subordinate modules, and ensuring invariant compliance throughout the execution lifecycle.

### Scope
The Runtime Kernel spans the entire runtime orchestration layer. It is the sole authority for transitioning the global runtime state machine and validating cross-module invariants. It does not execute pipeline steps, manage memory, or interact with hardware resources directly.

### Responsibilities [5-8]
1. Enforce the OEDEO loop sequence: Observe → Evaluate → Decide → Execute → Observe.
2. Govern global runtime state machine transitions (INIT → RUNNING → PAUSED → RECOVERING → SHUTDOWN).
3. Validate invariant compliance before and after every state transition.
4. Coordinate communication and data flow among all runtime modules.
5. Detect and report invariant violations, triggering appropriate escalation paths.
6. Maintain the authoritative runtime clock and iteration counter.
7. Authorize pause, resume, recovery, and shutdown requests from subordinate modules.
8. Log all state transitions and invariant checks for observability and audit.

### Non-Responsibilities [3-5]
1. Does not execute pipeline steps or business logic.
2. Does not allocate or manage memory.
3. Does not monitor hardware resources or system metrics.
4. Does not publish domain-level events (coordinates, does not emit).
5. Does not perform step scheduling or dispatch.

---

## MODULE BOUNDARIES
### Inputs
- State transition requests from subordinate modules (pause, resume, recover, shutdown).
- Invariant evaluation results from the Invariant Checker.
- OEDEO loop trigger signals (observation complete, evaluation complete, etc.).
- System clock and iteration counter sources.
- Module health and status reports.

### Outputs
- Authorized state transition commands to subordinate modules.
- OEDEO loop control signals (proceed to next phase, hold, abort).
- Invariant compliance verdicts (pass / violation with details).
- Runtime state notifications to all observing modules.
- Audit log entries for state transitions and invariant checks.

### Dependencies
- All runtime modules (Scheduler, Execution Engine, Memory Manager, Resource Observer, Checkpoint Manager, Recovery Manager, Pipeline Planner).
- Invariant Checker service.
- Runtime logging and observability infrastructure.

### Dependents
- Every runtime module depends on the Runtime Kernel for state coordination and invariant enforcement.
- The OEDEO loop phases depend on Kernel signals to advance.
- External monitoring and alerting systems depend on Kernel audit logs.

---

## MODULE STATE
### Owned State
- kernel_state: one of INIT, RUNNING, PAUSED, RECOVERING, SHUTDOWN, FAILED. Persisted to allow recovery.
- oedoo_phase: current OEDEO loop phase (OBSERVE, EVALUATE, DECIDE, EXECUTE, OBSERVE_FOLLOWUP).
- iteration_count: monotonically increasing loop iteration number.
- invariant_violations: ordered list of detected violations with timestamps.

### Observed State
- Scheduling state (from Scheduler).
- Execution state (from Execution Engine).
- Memory allocation state (from Memory Manager).
- Resource pressure state (from Resource Observer).
- Checkpoint state (from Checkpoint Manager).
- Recovery state (from Recovery Manager).
- Pipeline plan state (from Pipeline Planner).

### Transient State
- Current OEDEO loop phase context (evaluation results, decision parameters).
- Pending transition requests awaiting validation.
- Temporary invariant evaluation snapshots.

### Persistent State
- kernel_state (survives restarts for recovery).
- iteration_count (maintained across sessions for continuity).
- invariant_violations log (retained for audit and debugging).

### State Guarantees
- kernel_state transitions follow a strict, validated state machine; no illegal transitions are permitted.
- OEDEO loop phases execute in strict sequence; no phase is skipped.
- Invariant violations cause an immediate transition to FAILED or RECOVERING, never ignored.
- The kernel state is the single source of truth for runtime lifecycle authority.
- Persistent state writes are atomic and verified before acknowledgment.

---

## MODULE EVENTS
### Produced Events
- RuntimeStateChanged: emitted when kernel_state transitions to a new value. Payload: previous_state, new_state, trigger, timestamp.
- OEDEOPhaseChanged: emitted when the OEDEO loop advances to a new phase. Payload: previous_phase, current_phase, iteration.
- InvariantViolationDetected: emitted when an invariant check fails. Payload: invariant_id, severity, details, timestamp.
- TransitionAuthorized: emitted when a requested state transition is approved. Payload: module_id, requested_state, authorization_token.

### Consumed Events
- ModuleStateChanged (from all subordinate modules): used to update observed state.
- ResourcePressure (from Resource Observer): used to trigger evaluation phase.
- RecoveryCompleted (from Recovery Manager): used to evaluate return to RUNNING.
- ShutdownRequested (from any module or external signal): used to initiate shutdown sequence.

### Event Guarantees
- RuntimeStateChanged is emitted exactly once per valid state transition on the authoritative transition path.
- InvariantViolationDetected is emitted before any compensating action begins.
- All consumed events are processed in order within a single OEDEO loop iteration.
- No event is dropped without logging; queue overflow results in a FAILED state.

---

## MODULE CONTRACTS
### Runtime Contracts
- The Kernel shall validate every state transition against the runtime state machine before applying it.
- The Kernel shall complete one OEDEO loop iteration before accepting the next trigger.
- The Kernel shall log every invariant check outcome with a severity classification.
- The Kernel shall not advance the OEDEO phase until all required inputs for that phase are received.

### Quality Contracts
- State transition validation must complete within 50 ms.
- Invariant evaluation must complete within 100 ms of trigger.
- The Kernel shall sustain a minimum of 1000 OEDEO iterations per second under normal load.
- Audit logging shall impose no more than 5 % overhead on critical path latency.

### Failure Contracts
- On invariant violation, the Kernel shall transition to FAILED or RECOVERING within 200 ms.
- On subordinate module unresponsiveness, the Kernel shall escalate within 500 ms.
- On kernel state corruption, the Kernel shall halt all transitions and emit a fatal alert.
- The Kernel shall never silently ignore a consumed event.

### Interaction Contracts
- The Kernel communicates with subordinate modules exclusively via authorized commands and observed state.
- The Kernel shall not bypass module boundaries to access internal module state directly.
- The Kernel shall respect module-level pause requests after validating system-wide impact.
- Any module may report a condition; only the Kernel may authorize a state transition.

---

## MODULE LIFECYCLE
### Initialization
1. Load persistent kernel_state from durable storage.
2. Verify integrity of persisted iteration_count and invariant log.
3. Transition owned state to INIT.
4. Ping each subordinate module to confirm availability.
5. Run initial invariant validation across all modules.
6. If all checks pass, transition to RUNNING and begin first OEDEO iteration.
7. If checks fail, remain in INIT and emit InvariantViolationDetected.

### Active
- Continuously execute the OEDEO loop:
  - OBSERVE: collect observed state from all modules.
  - EVALUATE: run invariant checks against collected state.
  - DECIDE: determine next action (continue, pause, recover, shutdown).
  - EXECUTE: authorize and dispatch transition commands.
  - OBSERVE_FOLLOWUP: verify transition effects.
- Increment iteration_count on each completed loop.
- Remain in RUNNING state unless a pause, recovery, or shutdown condition arises.

### Paused
- Halt OEDEO loop advancement after completing the current phase.
- Maintain observed state frozen at pause moment.
- Accept and log events but do not act on them.
- Await Resume or Recover command.
- On Resume, revalidate invariants and resume loop from the next phase.

### Recovery
- Triggered by InvariantViolationDetected or subordinate module failure.
- Suspend normal OEDEO loop execution.
- Coordinate with Recovery Manager to restore consistent state.
- Revalidate all invariants after recovery actions.
- On success, transition to RUNNING.
- On failure, transition to FAILED.

### Shutdown
- Initiated by ShutdownRequested or fatal condition.
- Complete the current OEDEO phase gracefully if possible.
- Issue shutdown commands to all subordinate modules in dependency order.
- Persist final kernel_state and iteration_count.
- Emit final RuntimeStateChanged event.
- Halt all kernel activity.

---

## MODULE QUALITY
### Performance Expectations
- OEDEO loop iteration latency: under 500 ms under normal load (excluding step execution time).
- State transition validation: under 50 ms.
- Invariant evaluation: under 100 ms per check set.
- Event processing throughput: at least 5000 events per second.

### Reliability
- Kernel state machine is deterministic; given identical inputs, identical transitions occur.
- No single subordinate module failure can cause kernel state corruption.
- The Kernel operates with no single point of failure within its own logic.

### Recoverability
- Kernel state can be reconstructed from persistent state after an unclean shutdown.
- Invariant violations are recoverable via the Recovery Manager coordination path.
- The Kernel supports replay of OEDEO loop phases for audit and debugging.

### Observability
- All state transitions are logged with full context (previous, new, trigger, timestamp).
- Invariant check outcomes are recorded with severity and trace identifiers.
- Kernel health is exposed via a dedicated health endpoint (state, phase, iteration count, last violation).
- Metrics: loop iteration duration, state transition count, invariant check count, violation count.

### Explainability
- Every state transition has a documented trigger and validation record.
- OEDEO loop progress can be traced iteration by iteration.
- Invariant violations include the specific rule violated and the observed state snapshot.
- Kernel decisions are auditable via the persistent invariant_violations log.

### Extensibility
- New invariant checks can be registered without modifying kernel core logic.
- Additional observed state categories can be added through module interfaces.
- OEDEO loop phases can be extended with pre- and post-hooks.
- Custom transition validation rules can be injected via extension points.

---

## MODULE FAILURE MODEL
### Failure Types
- Kernel state corruption: owned state becomes inconsistent due to storage error or logic bug.
- Subordinate module timeout: a module fails to respond within the configured deadline.
- Invariant violation: a cross-module invariant evaluates to false.
- Illegal transition request: a module requests a state transition not permitted by the state machine.
- OEDEO loop stall: a phase fails to complete within the maximum allowed time.

### Detection
- State corruption detected via checksum verification on persistent state load.
- Subordinate timeout detected via watchdog timer per module.
- Invariant violation detected by periodic and on-transition invariant evaluation.
- Illegal transition detected by state machine validation logic before any transition is applied.
- Loop stall detected via phase completion deadline monitoring.

### Mitigation
- State corruption: reload from last known good persistent state; if unavailable, transition to FAILED.
- Subordinate timeout: retry once; if still unresponsive, escalate to RECOVERING.
- Invariant violation: trigger OEDEO EVALUATE phase immediately; if confirmed, authorize recovery.
- Illegal transition request: reject with error detail; log and continue.
- Loop stall: abort the current OEDEO iteration; evaluate system state; attempt recovery.

### Escalation
- Level 1 (Warning): invariant violation logged, iteration continues if severity is low.
- Level 2 (Degraded): subordinate module unavailable; kernel transitions to PAUSED.
- Level 3 (Critical): kernel state corruption or repeated violation; kernel transitions to RECOVERING.
- Level 4 (Fatal): recovery fails or unrecoverable invariant; kernel transitions to FAILED.

### Recovery
- Reload persistent kernel state from durable storage.
- Re-establish observed state by polling all subordinate modules.
- Re-run invariant validation across the reloaded state.
- If all invariants pass and subordinate modules confirm readiness, transition to RUNNING.
- If recovery fails, transition to FAILED and emit fatal alert.

---

## MODULE EXTENSIBILITY
### Extension Points
- Invariant registry: new invariant checks can be registered by identifier, condition function, severity level, and scope.
- Transition validation hooks: pre- and post-validation logic can be injected for custom rules.
- OEDEO phase observers: external modules can register to observe specific phase transitions.
- State persistence adapter: the persistence mechanism for kernel_state can be swapped (file, database, in-memory) via a defined interface.

### Customization Rules
- Custom invariants must declare their severity (INFO, WARNING, CRITICAL) and may not alter kernel state.
- Transition hooks must be idempotent and may not block the transition for more than 100 ms.
- Phase observers must not mutate kernel state or consume events meant for the Kernel.
- Persistence adapters must guarantee atomic writes and verifiable reads.

### Future Evolution
- Support for distributed runtime kernels with consensus-based state coordination.
- Pluggable OEDEO loop strategies (e.g., adaptive loop rates based on system load).
- Machine learning-assisted invariant threshold tuning.
- Hierarchical kernels for multi-pipeline orchestration.

---

## MODULE TESTABILITY
### Verification Objectives
- All legal state machine transitions produce the correct kernel_state and events.
- All illegal transitions are correctly rejected.
- Invariant checks trigger violations for known-bad state combinations.
- OEDEO loop phases execute in the correct sequence without skipping.
- Recovery from persisted state correctly restores kernel_state and iteration_count.

### Acceptance Criteria
- Kernel initializes to INIT, transitions to RUNNING after all modules confirm readiness.
- Kernel rejects a transition from RUNNING to SHUTDOWN without going through PAUSED if policy requires it.
- Kernel detects a simulated subordinate module timeout within 500 ms.
- Kernel emits InvariantViolationDetected within 200 ms of a violated invariant evaluation.
- Kernel completes 10,000 OEDEO iterations without state corruption or invariant violation.

### Observable Behaviors
- kernel_state changes are visible via RuntimeStateChanged events and health endpoint.
- OEDEO loop phase advancement is observable via OEDEOPhaseChanged events.
- Invariant violations are observable via audit log and health endpoint.
- Module coordination can be traced via command acknowledgment timing.

### Runtime Validation
- Continuous invariant checking runs on every OEDEO loop iteration.
- Health endpoint exposes kernel_state, current_phase, iteration_count, and last_violation.
- Self-check: kernel periodically re-reads its own persisted state and verifies checksum.
- Cross-validation: observed state from modules is cross-checked against expected ranges.

---

## MODULE TRACEABILITY
### Architecture Source
- RUNTIME_KERNEL.md: defines the Kernel as the central coordinator of runtime state.
- OEDEO_RUNTIME.md: specifies the Observe-Evaluate-Decide-Execute-Observe loop enforced by the Kernel.
- RUNTIME_INVARIANTS.md: catalogs the invariants that the Kernel must validate.

### Blueprint Source
- Runtime state machine diagram: defines all legal kernel_state transitions.
- OEDEO loop sequence diagram: defines phase ordering and handoff points.
- Module dependency graph: documents which modules depend on the Kernel.

### Runtime Source
- Kernel audit log: records every state transition, invariant check, and phase advancement.
- Health endpoint snapshots: captured at regular intervals for external monitoring.
- Event stream: RuntimeStateChanged and InvariantViolationDetected events.

### Research Objectives
- RTO-1: Deterministic runtime orchestration — Kernel state machine guarantees reproducible behavior.
- RTO-2: Invariant-driven resilience — Kernel enforces invariants as the primary resilience mechanism.
- RTO-3: Observable autonomy — Kernel decisions are fully auditable and explainable.

### Quality Attributes
- Correctness: state transitions follow a validated, deterministic state machine.
- Resilience: invariant violations trigger recovery, not silent degradation.
- Performance: loop iteration latency meets sub-500 ms target.
- Observability: all decisions are logged and exposed via health endpoint.
- Extensibility: invariants, hooks, and persistence are pluggable.
