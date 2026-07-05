# STATE MACHINE
## Runtime State Architecture and Transition Protocol — ALR Blueprint v1.0

---

### 1. Purpose

A formal state machine is the foundational abstraction upon which runtime determinism is built. Without a rigorously defined state machine, the Autonomous Learning Runtime Execution Engine cannot guarantee that execution is repeatable, that failures are recoverable, or that the user's computational intent is preserved across interruptions. The state machine serves five critical purposes:

**Deterministic Execution:** Every state transition is a deterministic function of its inputs — the current state, the triggering event, and the conditions that validate the transition. Given identical starting conditions and identical event sequences, the state machine produces identical trajectories. This property is the bedrock of reproducibility in the ALR system.

**Recovery Boundary:** The state machine defines exactly which states are recoverable, which transitions are safe, and which state combinations constitute a consistent checkpoint. When a failure occurs, the Recovery Manager consults the state machine to determine the nearest valid recovery state and the legal transition path back to operational status. Without this formalization, recovery would be ad hoc and unreliable.

**Observability Contract:** Each state publishes a defined set of events on entry, during residence, and on exit. These events form the observability contract between the Execution Engine and every other subsystem. The Visualization Manager, Runtime Explanation Generator, and Workspace Manager all depend on this contract to produce accurate representations of system behavior.

**Concurrency Guard:** The state machine enforces the rule that only one state transition may occur at any instant. This single-transition constraint prevents race conditions, double-dispatch, and inconsistent state views that would arise if multiple transitions were permitted concurrently. The Execution Engine kernel serializes all transition requests and validates each against the current state before permitting it.

**Audit Trail Foundation:** Every state transition is logged to the decision_log with the originating state, target state, triggering event, timestamp, and version identifier. This audit trail is the basis for post-mortem analysis, user-facing execution explanations, and comparative analysis across multiple execution runs.

In the ALR architecture, where state is the primary citizen and code is merely a mechanism for transforming state, the state machine is the constitution that governs all state transformations. No subsystem may alter execution state except through the transitions defined herein. No transition may occur without satisfying its preconditions. No illegal transition is permitted, regardless of the pressure or incentive to bypass the formal model.

---

### 2. Execution Engine State Machine (Primary)

The Execution Engine state machine governs the lifecycle of a single execution session from the moment the engine is instantiated until the session terminates. Each state is owned exclusively by the Execution Engine subsystem, which serves as the primary writer for the `execution_state` state category. All other subsystems read `execution_state` to determine the current operational phase; none may write to it.

#### 2.1 State Catalog

The following thirteen states constitute the complete Execution Engine state machine. Every possible runtime condition maps to exactly one of these states. There is no undefined or transitional state — the kernel ensures that the engine always resides in a recognized state.

---

#### State: IDLE

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_IDLE` |
| **Description** | The Execution Engine is instantiated but has not been initialized with a pipeline context. No execution resources are claimed. No state is loaded. The engine is dormant and awaiting the first activation signal. This is the initial state upon system startup and the terminal state after a session completes without errors when the engine is not immediately reused. |
| **Owner** | Execution Engine (RT-04) |
| **Entry Conditions** | System startup completes. Engine process is created. No pipeline context exists in the State Repository for this engine instance. Alternatively, a COMPLETED or CANCELLED session terminates cleanly and the engine resets for potential reuse. |
| **Exit Conditions** | An `InitializeEngine` command is received via the Event Bus. The State Repository contains a valid system initialization token. Hardware Profiler has completed its initial scan and the Capability Model has been populated with baseline capacity data. |
| **Allowed Transitions (From)** | (None — IDLE is the initial state.) Also reachable from COMPLETED and CANCELLED when the engine is reset. |
| **Allowed Transitions (To)** | `IDLE → INIT` |
| **Illegal Transitions** | IDLE must never transition directly to READY, RUNNING, PAUSED, CHECKPOINTING, PROFILING, PLANNING, PREPARING, RECOVERING, COMPLETED, FAILED, or CANCELLED. All transitions must pass through INIT first. |
| **Persistence** | Ephemeral. IDLE state exists only in active memory. It is never checkpointed or persisted because no execution context exists to preserve. |
| **OEDEO Phase** | None. The engine is outside the OEDEO cycle while in IDLE. No Observe, Evaluate, Decide, or Execute phase is active. |
| **Active Subsystems** | Execution Engine only (process alive, waiting). All hardware monitors and the Capability Model may be cycling independently, but no runtime subsystems are active. |
| **Events** | **Entry:** None (system startup is not an event). **Exit:** `EngineInitializing` published on transition to INIT. **While in state:** No events are published. |

---

#### State: INIT

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_INIT` |
| **Description** | The Execution Engine is performing initialization procedures. Pipeline context is being loaded or constructed. The engine reads the pipeline structure from the State Repository (written by the Pipeline Planner during the planning phase). Resource budgets are loaded from the Capability Model. Execution parameters are validated for consistency. No computation is performed during INIT — this is a preparation state only. |
| **Owner** | Execution Engine (RT-04) |
| **Entry Conditions** | The engine is in IDLE state. An `InitializeEngine` event is received. The State Repository contains a valid pipeline structure in the `pipeline` state category. The Capability Model reports initialized budgets. The Scheduler has confirmed that pipeline steps are ready for dispatch. |
| **Exit Conditions** | All pipeline steps have been loaded and validated. Resource contracts have been verified against the Capability Model. The engine has registered itself with the Event Bus for relevant event subscriptions. Initial execution context has been allocated. No validation errors were encountered. If validation fails, the engine transitions to FAILED. |
| **Allowed Transitions (From)** | `INIT ← IDLE` |
| **Allowed Transitions (To)** | `INIT → READY`, `INIT → FAILED` |
| **Illegal Transitions** | INIT must never transition directly to RUNNING, PAUSED, CHECKPOINTING, PROFILING, PLANNING, PREPARING, RECOVERING, COMPLETED, or CANCELLED. The engine must pass through READY first. Direct transition to COMPLETED or CANCELLED from INIT is illegal because no execution has occurred. |
| **Persistence** | Session. The fact that initialization occurred is recorded in the session log. The initialized pipeline context exists in session-scoped state in the State Repository. |
| **OEDEO Phase** | Observe (partial). The engine reads pipeline state and capability data. No Evaluate, Decide, or Execute phase activity occurs. |
| **Active Subsystems** | Execution Engine (primary), Pipeline Planner (reads — no writes during INIT), Scheduler (reads — observes initialization). The Checkpoint System is not yet active. |
| **Events** | **Entry:** `EngineInitializing` published. **Exit:** `EngineReady` published on transition to READY; `InitializationFailed` published on transition to FAILED (includes failure reason). **While in state:** `InitializationProgress` may be published for long initialization sequences. |

---

#### State: READY

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_READY` |
| **Description** | The Execution Engine is fully initialized and ready to begin execution. All resources have been validated. The pipeline is loaded and awaiting dispatch. The engine is in a stable, idle-ready state — it is consuming minimal resources (maintaining heartbeat and event subscriptions only) but can commence execution immediately upon receiving the appropriate trigger. READY is also the state to which the engine returns after a successful recovery. |
| **Owner** | Execution Engine (RT-04) |
| **Entry Conditions** | INIT has completed successfully. Pipeline context is valid and loaded in the State Repository. Resource contracts are satisfied. No execution is in progress. The engine is registered on the Event Bus for `StepDispatched` and `CapabilityUpdated` events. For recovery re-entry: the Recovery Manager has restored state from a checkpoint and verified consistency. |
| **Exit Conditions** | A profiling trigger is received (automatic for new pipelines requiring dataset characterization). The pipeline is marked as ready for profiling. For recovery re-entry: the engine may proceed directly to RUNNING if the checkpointed state included an active step. |
| **Allowed Transitions (From)** | `READY ← INIT`, `READY ← RECOVERING`, `READY ← COMPLETED` (on re-initiation), `READY ← CANCELLED` (on re-initiation) |
| **Allowed Transitions (To)** | `READY → PROFILING`, `READY → FAILED`, `READY → CANCELLED` |
| **Illegal Transitions** | READY must never transition directly to RUNNING (must pass through PROFILING → PLANNING → PREPARING first). READY must never transition directly to PAUSED (cannot pause without execution). READY must never transition directly to CHECKPOINTING (no state to checkpoint). |
| **Persistence** | Session + Checkpoint. The READY state is recorded in the session log. If a checkpoint is loaded during recovery, the restored state includes the READY confirmation. |
| **OEDEO Phase** | Observe. The engine is monitoring the Event Bus for the triggering event that will advance the state machine. No Evaluate, Decide, or Execute phases are active. |
| **Active Subsystems** | Execution Engine (primary, monitoring), Scheduler (may be preparing steps), Capability Model (active, providing budgets). The Visualization Manager may be in an idle state awaiting execution start. |
| **Events** | **Entry:** `EngineReady` published. **Exit:** `ProfilingInitiated` published on transition to PROFILING; `EngineFailed` published on transition to FAILED; `ExecutionCancelled` published on transition to CANCELLED. **While in state:** `Heartbeat` events at configurable interval to confirm engine liveness. |

---

#### State: PROFILING

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_PROFILING` |
| **Description** | The Execution Engine has initiated the profiling phase. During PROFILING, the engine ensures that the dataset is characterized by the Profiler subsystem. The engine does not perform profiling directly — it observes the Profiler's progress through the State Repository and coordinates with Dataset Discovery. PROFILING is a composite state that spans the Knowledge Layer's profiling activity. This state exists to provide observability: the user and other subsystems can see that the system is characterizing the data before planning execution. |
| **Owner** | Execution Engine (RT-04), with Profiler (KN-03) as active co-subsystem. |
| **Entry Conditions** | The engine is in READY state. A profiling trigger has been received. The dataset path is known from the goal definition. Dataset Discovery has not yet completed, or the dataset profile requires refresh due to goal changes. The State Repository indicates that no valid profile exists for the current dataset-goal pair. |
| **Exit Conditions** | The Profiler has completed analysis and written the dataset profile to the State Repository. The `ProfileCompleted` event has been published. The dataset profile is valid and consistent. If profiling fails (e.g., corrupt dataset, insufficient disk space), the engine transitions to FAILED. If the user cancels during profiling, the engine transitions to CANCELLED. |
| **Allowed Transitions (From)** | `PROFILING ← READY` |
| **Allowed Transitions (To)** | `PROFILING → PLANNING`, `PROFILING → FAILED`, `PROFILING → CANCELLED` |
| **Illegal Transitions** | PROFILING must never transition directly to RUNNING, PAUSED, CHECKPOINTING, PREPARING, COMPLETED, RECOVERING, or INIT. Direct transition to READY from PROFILING is illegal (cannot un-profile). |
| **Persistence** | Session. The profile state and PROFILING phase marker are persisted in session-scoped state. |
| **OEDEO Phase** | Observe (primary), Evaluate (secondary). The engine observes Profiler progress. The Knowledge Layer's Rule Engine may begin evaluating rules against partial profile data. |
| **Active Subsystems** | Execution Engine (RT-04, monitoring), Profiler (KN-03), Dataset Discovery (KN-02). The Scheduler and Pipeline Planner are on standby. |
| **Events** | **Entry:** `ProfilingInitiated` published with dataset identifier. **Exit:** `PlanningInitiated` published on transition to PLANNING; `ProfilingFailed` on transition to FAILED; `ExecutionCancelled` on user cancellation. **While in state:** `ProfilingProgress` events at profile milestones. |

---

#### State: PLANNING

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_PLANNING` |
| **Description** | The Execution Engine has entered the planning phase. During PLANNING, the Pipeline Planner decomposes the selected strategy (produced by the Knowledge Engine from the dataset profile) into an executable pipeline with ordered steps, dependency graph, and resource estimates. The engine observes the Pipeline Planner's output through the State Repository. PLANNING is a composite state that spans the Knowledge-to-Runtime boundary where abstract strategy becomes concrete pipeline. |
| **Owner** | Execution Engine (RT-04), with Pipeline Planner (RT-01) as active co-subsystem and Knowledge Engine (KN-01) as consulting subsystem. |
| **Entry Conditions** | The engine is in PROFILING state and a valid dataset profile exists in the State Repository. Alternatively, a strategy has been selected (via user mediation) and the Knowledge Engine has written `ranked_strategies` to the State Repository. The Pipeline Planner has received the `StrategySelected` event. The Capability Model has current resource budgets. |
| **Exit Conditions** | The Pipeline Planner has completed pipeline decomposition and written the pipeline structure to the State Repository. The `PipelineGenerated` event has been published. The pipeline has at least one step. Resource estimates for all steps are within the Capability Model budgets (or warnings have been issued for excesses). If the strategy cannot be decomposed into a valid pipeline, the engine transitions to FAILED. If the user cancels during planning, transitions to CANCELLED. |
| **Allowed Transitions (From)** | `PLANNING ← PROFILING` |
| **Allowed Transitions (To)** | `PLANNING → PREPARING`, `PLANNING → CANCELLED`, `PLANNING → FAILED` |
| **Illegal Transitions** | PLANNING must never transition directly to RUNNING, PAUSED, CHECKPOINTING, PROFILING, COMPLETED, RECOVERING, READY, or INIT. The pipeline must be prepared before it can run. |
| **Persistence** | Session + Checkpoint. The pipeline structure is persisted in session state. Checkpoint boundaries include the PLANNING state so that re-execution can skip planning if the strategy is unchanged. |
| **OEDEO Phase** | Observe (primary), Evaluate (secondary). The engine observes pipeline generation. The Pipeline Planner performs its own OEDEO cycle internally. |
| **Active Subsystems** | Execution Engine (RT-04, monitoring), Pipeline Planner (RT-01), Knowledge Engine (KN-01, consulting via State Repository). Scheduler (RT-02) begins reading pipeline structure. Memory Manager (RT-07) begins estimating allocation requirements. |
| **Events** | **Entry:** `PlanningInitiated` published. **Exit:** `PreparationInitiated` published on transition to PREPARING; `PlanningFailed` on transition to FAILED; `ExecutionCancelled` on cancellation. **While in state:** `PlanningProgress` events as pipeline steps are defined. |

---

#### State: PREPARING

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_PREPARING` |
| **Description** | The Execution Engine is preparing the execution environment before the first step runs. During PREPARING, resources are allocated, memory is reserved, caches are initialized, and the Scheduler produces the initial dispatch schedule. This is the final state before active computation. PREPARING ensures that when RUNNING is entered, all required resources are available and no further allocation delays are needed during step execution. |
| **Owner** | Execution Engine (RT-04), with Scheduler (RT-02) and Memory Manager (RT-07) as active co-subsystems. |
| **Entry Conditions** | The engine is in PLANNING state and a valid pipeline exists in the State Repository. The Scheduler has received the `PipelineGenerated` event. Resource budgets are confirmed. Memory Manager has validated that allocation requests are within budget. |
| **Exit Conditions** | The Scheduler has dispatched the first step. The Memory Manager has allocated the initial resource pool. The Execution Engine has loaded the execution context for step one. All pre-execution checks (resource availability, file system access, workspace readiness) have passed. If preparation fails (e.g., insufficient memory for initial allocation), the engine transitions to FAILED. If the user cancels during preparation, transitions to CANCELLED. The engine may also transition to PAUSED if the user requests a pause before execution begins. |
| **Allowed Transitions (From)** | `PREPARING ← PLANNING` |
| **Allowed Transitions (To)** | `PREPARING → RUNNING`, `PREPARING → PAUSED`, `PREPARING → FAILED`, `PREPARING → CANCELLED` |
| **Illegal Transitions** | PREPARING must never transition directly to PROFILING, PLANNING, COMPLETED, CHECKPOINTING, RECOVERING, READY, or INIT. Direct transition to COMPLETED is illegal because no execution has occurred. Direct transition to CHECKPOINTING is illegal because no execution state exists to checkpoint. |
| **Persistence** | Session + Checkpoint. The preparation state and initial resource allocations are recorded. A checkpoint taken during PREPARING captures the ready-to-run state for fast restart. |
| **OEDEO Phase** | Evaluate → Decide → Execute (brief cycle). The engine evaluates resource readiness, decides on execution parameters, and executes the initial resource allocation. |
| **Active Subsystems** | Execution Engine (RT-04), Scheduler (RT-02), Memory Manager (RT-07), Capability Model (HW-02, providing final budget confirmations). Checkpoint System (RT-05) may initialize its state tracking. |
| **Events** | **Entry:** `PreparationInitiated` published. **Exit:** `ExecutionStarted` published on transition to RUNNING; `ExecutionPaused` published on transition to PAUSED; `PreparationFailed` on transition to FAILED; `ExecutionCancelled` on cancellation. **While in state:** `PreparationProgress` events as resources are allocated. |

---

#### State: RUNNING

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_RUNNING` |
| **Description** | The Execution Engine is actively executing pipeline steps. This is the primary computational state of the engine. During RUNNING, the Scheduler dispatches steps, the Execution Engine executes each step's computation, state is updated after each step, and the Visualization Manager receives state updates for progressive rendering. The engine remains in RUNNING as long as there are steps to execute and no pause, failure, cancellation, or completion condition is met. RUNNING is the longest-lived state in typical execution sessions. |
| **Owner** | Execution Engine (RT-04) |
| **Entry Conditions** | The engine is in PREPARING state and all pre-execution checks have passed. The Scheduler has dispatched the first step. Resource allocations are confirmed. The execution context is loaded and valid. The Event Bus is active with all runtime subscribers registered. |
| **Exit Conditions** | All pipeline steps have completed successfully (transitions to COMPLETED). A pause is requested by the user or system (transitions to PAUSED). A checkpoint is triggered (transitions to CHECKPOINTING). A failure is detected (transitions to FAILED). The user cancels execution (transitions to CANCELLED). |
| **Allowed Transitions (From)** | `RUNNING ← PREPARING`, `RUNNING ← PAUSED` (resume), `RUNNING ← CHECKPOINTING` (checkpoint complete) |
| **Allowed Transitions (To)** | `RUNNING → PAUSED`, `RUNNING → CHECKPOINTING`, `RUNNING → COMPLETED`, `RUNNING → FAILED`, `RUNNING → CANCELLED` |
| **Illegal Transitions** | RUNNING must never transition directly to READY, INIT, IDLE, PROFILING, PLANNING, PREPARING, or RECOVERING. Direct transition to READY would imply un-execution which is impossible. Direct transition to PROFILING or PLANNING would require re-execution from a prior phase which is not permitted without going through FAILED → RECOVERING → READY. Direct transition to RECOVERING is illegal — the engine must go through FAILED first. |
| **Persistence** | Session + Checkpoint. Every step completion updates session state. Checkpoints are saved at step boundaries and at user-defined intervals. The RUNNING state itself is checkpointed along with execution context. |
| **OEDEO Phase** | Observe → Evaluate → Decide → Execute (full cycle, repeated per step or micro-step). Each step follows the complete OEDEO lifecycle: observe state and resources, evaluate conditions, decide on parameters, execute computation, observe results. |
| **Active Subsystems** | Execution Engine (RT-04, primary), Scheduler (RT-02, dispatching), Memory Manager (RT-07, monitoring), Resource Observer (RT-03, monitoring), Visualization Manager (RT-08, rendering), Runtime Explanation Generator (RT-09, generating), Checkpoint System (RT-05, on standby or active), Chart Narrative Generator (RT-10, generating narratives). All runtime subsystems are active during RUNNING. |
| **Events** | **Entry:** `ExecutionStarted` published with pipeline identifier and step count. **Exit:** `ExecutionPaused` on transition to PAUSED; `CheckpointInitiated` on transition to CHECKPOINTING; `PipelineCompleted` on transition to COMPLETED; `FailureDetected` on transition to FAILED; `ExecutionCancelled` on transition to CANCELLED. **While in state:** `StepCompleted` per step (with step identifier and status), `StepProgress` per micro-step (with progress percentage), `AdaptationEvent` when execution parameters are adjusted in response to resource conditions. |

---

#### State: PAUSED

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_PAUSED` |
| **Description** | Execution has been suspended at a safe point. The PAUSED state is entered when the user requests a pause or when the system determines that execution should be suspended (e.g., critical resource pressure requiring operator intervention). During PAUSED, all active computations are halted, but the execution context and all state are preserved. The user may inspect intermediate results, modify parameters, or review visualizations. The engine consumes minimal computational resources during PAUSED — only enough to maintain state and respond to resume or cancel commands. A checkpoint is typically created upon entering PAUSED to ensure the paused state is persisted. |
| **Owner** | Execution Engine (RT-04) |
| **Entry Conditions** | The engine is in RUNNING state and a pause request is received (user-initiated via `UserPause` event or system-initiated via `SystemPause` event). The current step has reached a safe suspension point. A checkpoint may be triggered immediately upon entry (transition to CHECKPOINTING) or after pausing. The engine may also enter PAUSED from PREPARING if the user requests a pause before execution begins. |
| **Exit Conditions** | A resume request is received (user-initiated via `UserResume` event). A checkpoint may be saved before resuming. If the pause was triggered by resource pressure and conditions have not improved, the resume may be denied until resources are confirmed sufficient. The user may also choose to cancel from PAUSED (transition to CANCELLED) or modify parameters and resume. |
| **Allowed Transitions (From)** | `PAUSED ← RUNNING`, `PAUSED ← PREPARING`, `PAUSED ← CHECKPOINTING` (if paused after checkpoint save) |
| **Allowed Transitions (To)** | `PAUSED → RUNNING` (resume), `PAUSED → CHECKPOINTING` (save checkpoint while paused), `PAUSED → CANCELLED`, `PAUSED → FAILED` (if state corruption detected during pause) |
| **Illegal Transitions** | PAUSED must never transition directly to COMPLETED, READY, INIT, IDLE, PROFILING, PLANNING, PREPARING, or RECOVERING. Direct transition to COMPLETED is illegal because execution has not finished. Direct transition to RECOVERING is illegal — recovery requires a failure first. |
| **Persistence** | Session + Checkpoint. The PAUSED state is checkpointed to ensure that a system crash during pause does not lose the execution context. The checkpoint includes the full paused execution state. |
| **OEDEO Phase** | Observe (minimal). The engine observes the Event Bus for resume, cancel, or checkpoint events. No Evaluate, Decide, or Execute phases are active. |
| **Active Subsystems** | Execution Engine (RT-04, monitoring events), Visualization Manager (RT-08, may be rendering current state for user inspection), Runtime Explanation Generator (RT-09, may generate explanations of current state on demand). All other runtime subsystems are idle or on standby. |
| **Events** | **Entry:** `ExecutionPaused` published with step identifier and pause reason. **Exit:** `ExecutionResumed` published on transition back to RUNNING; `ExecutionCancelled` on transition to CANCELLED; `CheckpointInitiated` on transition to CHECKPOINTING. **While in state:** `PausedHeartbeat` events to confirm state integrity during pause. |

---

#### State: CHECKPOINTING

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_CHECKPOINTING` |
| **Description** | The Execution Engine is capturing a complete snapshot of execution state for persistence. During CHECKPOINTING, all execution is suspended (if transitioning from RUNNING) or maintained in a paused state (if transitioning from PAUSED). The Checkpoint System captures the execution context, running statistics, cache contents, optimizer state, random number generator state, and runtime metadata. The checkpoint is written to persistent storage, verified for integrity (checksum + consistency check), and indexed in the checkpoint list within the State Repository. CHECKPOINTING is typically brief but its duration depends on the volume of state to capture. |
| **Owner** | Execution Engine (RT-04) owns the state; Checkpoint System (RT-05) performs the capture. |
| **Entry Conditions** | The engine is in RUNNING or PAUSED state. A checkpoint trigger has been received. Valid triggers include: step boundary reached, user-initiated checkpoint request, time-interval checkpoint timer expired, anomaly detected (pre-adaptation checkpoint), or transition into PAUSED. The execution context is consistent and available for capture. |
| **Exit Conditions** | The Checkpoint System has completed the capture, storage, verification, and indexing of the checkpoint. The checkpoint has been verified (checksum matches, consistency checks pass). The checkpoint identifier has been written to the `checkpoint_list` state category in the State Repository. If checkpointing fails (e.g., disk full, write error, checksum mismatch), the engine may transition to FAILED or return to its previous state depending on failure severity. |
| **Allowed Transitions (From)** | `CHECKPOINTING ← RUNNING`, `CHECKPOINTING ← PAUSED` |
| **Allowed Transitions (To)** | `CHECKPOINTING → RUNNING` (checkpoint complete, resume execution), `CHECKPOINTING → PAUSED` (checkpoint complete, remain paused), `CHECKPOINTING → FAILED` (checkpoint failure), `CHECKPOINTING → CANCELLED` (user cancels during checkpoint) |
| **Illegal Transitions** | CHECKPOINTING must never transition directly to COMPLETED, READY, INIT, IDLE, PROFILING, PLANNING, PREPARING, or RECOVERING. Direct transition to COMPLETED is illegal because checkpointing is not execution completion. |
| **Persistence** | Persistent. The checkpoint itself is written to persistent storage and survives system restart. The CHECKPOINTING state marker is session-scoped. |
| **OEDEO Phase** | Execute (Checkpoint System performs capture). The Execution Engine observes the checkpoint progress. |
| **Active Subsystems** | Checkpoint System (RT-05, primary), Execution Engine (RT-04, monitoring). Visualization Manager (RT-08) may be notified of checkpoint progress for UI feedback. |
| **Events** | **Entry:** `CheckpointInitiated` published with checkpoint trigger reason. **Exit:** `CheckpointCreated` published on successful completion (transition to RUNNING or PAUSED); `CheckpointFailed` published on failure (transition to FAILED); `ExecutionCancelled` on cancellation. **While in state:** `CheckpointProgress` events as capture phases complete (MARK, STORE, VERIFY, INDEX). |

---

#### State: RECOVERING

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_RECOVERING` |
| **Description** | The Execution Engine is executing a recovery procedure after a failure. RECOVERING is managed by the Recovery Manager subsystem, which assesses the failure severity, selects the appropriate recovery strategy (rollback to last checkpoint, degrade to simpler strategy, or halt), restores state from the most recent valid checkpoint, verifies restored state consistency, and returns the engine to READY state. During RECOVERING, the engine is unavailable for execution. All runtime subsystems are notified of the recovery in progress and adjust their behavior accordingly (e.g., Visualization Manager displays recovery status rather than execution progress). |
| **Owner** | Execution Engine (RT-04) owns the state; Recovery Manager (RT-06) manages the recovery procedure. |
| **Entry Conditions** | The engine is in any state (INIT, READY, PROFILING, PLANNING, PREPARING, RUNNING, PAUSED, CHECKPOINTING) and a failure has been detected. The failure has been logged with severity, source, and context. The Recovery Manager has been notified via the `FailureDetected` event. A valid checkpoint exists in the checkpoint list that is consistent with the failed execution session. |
| **Exit Conditions** | The Recovery Manager has completed the recovery procedure. A valid checkpoint has been restored and verified. The restored state is consistent. The engine can return to READY state with the restored pipeline context. If recovery itself fails (e.g., checkpoint corruption, insufficient resources for retry), the engine transitions to FAILED permanently. |
| **Allowed Transitions (From)** | `RECOVERING ← FAILED` (only entry path — RECOVERING is an interstitial state reached after FAILED) |
| **Allowed Transitions (To)** | `RECOVERING → READY` (successful recovery), `RECOVERING → FAILED` (recovery failure) |
| **Illegal Transitions** | RECOVERING must never transition directly to RUNNING, PAUSED, CHECKPOINTING, COMPLETED, INIT, IDLE, PROFILING, PLANNING, PREPARING, or CANCELLED. Recovery must always pass through READY before entering any execution phase. Direct transition to RUNNING from RECOVERING would bypass validation. Direct transition to COMPLETED from RECOVERING is illegal because execution has not been completed. Direct transition to CANCELLED would imply user cancellation during recovery, which is not a permitted flow — cancellation is only valid from non-recovery states. |
| **Persistence** | Session. The recovery status and recovery decision are recorded in session-scoped state. |
| **OEDEO Phase** | Observe → Evaluate → Decide → Execute (full cycle, performed by Recovery Manager). The Recovery Manager observes failure context, evaluates recovery options, decides on strategy, and executes restoration. |
| **Active Subsystems** | Recovery Manager (RT-06, primary), Checkpoint System (RT-05, providing checkpoint access), Execution Engine (RT-04, monitoring). Memory Manager (RT-07) may be involved if recovery requires memory reallocation. |
| **Events** | **Entry:** `RecoveryStarted` published with recovery identifier and strategy. **Exit:** `RecoveryCompleted` published on transition to READY (includes recovery result); `RecoveryFailed` published on transition to FAILED (includes failure reason). **While in state:** `RecoveryProgress` events as assessment, restoration, and verification phases complete. |

---

#### State: COMPLETED

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_COMPLETED` |
| **Description** | All pipeline steps have executed successfully. The Execution Engine has completed its execution session. Final state has been written to the State Repository. A final checkpoint has been created (if configured). All runtime resources have been released. The engine is in a stable terminal state. The user may inspect results, generate reports, export artifacts, or start a new goal. COMPLETED is one of two normal terminal states (the other being CANCELLED). |
| **Owner** | Execution Engine (RT-04) |
| **Entry Conditions** | The engine is in RUNNING state. All pipeline steps have completed with success status. No more steps remain in the step queue. The Scheduler has confirmed that no further dispatches are pending. The final state has been written to the State Repository. A final checkpoint may have been triggered. |
| **Exit Conditions** | The engine may be reset for a new session (transition to IDLE or READY depending on reset semantics). The user may initiate a new goal which triggers a new execution session. The engine may be shut down. |
| **Allowed Transitions (From)** | `COMPLETED ← RUNNING` |
| **Allowed Transitions (To)** | `COMPLETED → IDLE` (engine reset), `COMPLETED → READY` (engine retained for new session) |
| **Illegal Transitions** | COMPLETED must never transition to INIT, PROFILING, PLANNING, PREPARING, RUNNING, PAUSED, CHECKPOINTING, RECOVERING, FAILED, or CANCELLED. A completed session cannot resume execution. Transition to FAILED from COMPLETED is illegal — a completed session has no failures. Transition to RECOVERING is illegal — there is nothing to recover. |
| **Persistence** | Persistent. The completion state is recorded in persistent session logs. Final checkpoints are persisted. Execution results are persisted in the workspace. |
| **OEDEO Phase** | None. The OEDEO cycle has terminated. The engine may perform a final Observe to confirm all outputs are written. |
| **Active Subsystems** | Execution Engine (RT-04, minimal — releasing resources). Report Generator (UL-06) may begin report compilation. Workspace Manager (UL-01) updates workspace state to reflection phase. All other runtime subsystems are idle or have been deactivated. |
| **Events** | **Entry:** `PipelineCompleted` published with pipeline identifier, total duration, step count, and final status. **Exit:** `EngineReset` published on transition to IDLE or READY. **While in state:** No events published. |

---

#### State: FAILED

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_FAILED` |
| **Description** | The Execution Engine has encountered an unrecoverable error. FAILED is the universal error state — any state can transition to FAILED when a failure condition is detected. Upon entering FAILED, the engine freezes its current state for diagnostic purposes. The Recovery Manager is notified and assesses whether recovery is possible. If recovery is possible, the engine transitions to RECOVERING. If recovery is not possible, FAILED becomes a terminal state. The user is notified of the failure with diagnostic information. |
| **Owner** | Execution Engine (RT-04) |
| **Entry Conditions** | The engine is in any non-terminal state (INIT, READY, PROFILING, PLANNING, PREPARING, RUNNING, PAUSED, CHECKPOINTING) and a failure is detected. The failure has been classified by severity (recoverable, degradable, fatal). The failure context has been logged. The current execution state has been frozen for diagnostics. |
| **Exit Conditions** | The Recovery Manager determines that recovery is feasible and initiates recovery (transition to RECOVERING). If recovery is not feasible, FAILED is terminal and the engine awaits user acknowledgment or system reset. For fatal failures with no recovery path, the engine may transition to IDLE on reset. |
| **Allowed Transitions (From)** | `FAILED ← INIT`, `FAILED ← READY`, `FAILED ← PROFILING`, `FAILED ← PLANNING`, `FAILED ← PREPARING`, `FAILED ← RUNNING`, `FAILED ← PAUSED`, `FAILED ← CHECKPOINTING`, `FAILED ← RECOVERING` |
| **Allowed Transitions (To)** | `FAILED → RECOVERING` (if recovery is possible), `FAILED → IDLE` (on system reset after unrecoverable failure) |
| **Illegal Transitions** | FAILED must never transition directly to READY, RUNNING, PAUSED, CHECKPOINTING, COMPLETED, INIT, PROFILING, PLANNING, PREPARING, or CANCELLED. All recovery paths must pass through RECOVERING first. Direct transition to READY from FAILED would bypass the Recovery Manager's assessment and verification. Direct transition to COMPLETED from FAILED is illegal — failure cannot be turned into success without recovery. |
| **Persistence** | Persistent. The failure state, failure context, and frozen execution state are persisted for post-mortem analysis. The failure is recorded in the decision_log and error_log. |
| **OEDEO Phase** | Observe (diagnostic). The engine observes and logs failure context. No Evaluate, Decide, or Execute phases are active. The Recovery Manager initiates its own OEDEO cycle upon receiving the `FailureDetected` event. |
| **Active Subsystems** | Execution Engine (RT-04, frozen), Recovery Manager (RT-06, assessing), Checkpoint System (RT-05, providing last valid checkpoint). Workspace Manager (UL-01) displays failure notification to user. |
| **Events** | **Entry:** `FailureDetected` published with failure source, type, severity, and context. **Exit:** `RecoveryStarted` published on transition to RECOVERING; `EngineFailed` published if FAILED is terminal. **While in state:** `FailureHeartbeat` events to confirm failure state is maintained. |

---

#### State: CANCELLED

| Attribute | Specification |
|-----------|--------------|
| **State ID** | `EE_STATE_CANCELLED` |
| **Description** | The execution session has been cancelled by the user. CANCELLED is a user-initiated terminal state. Unlike FAILED, cancellation is not an error — it is a deliberate user decision to stop execution. The engine preserves any partial results that exist at the time of cancellation. A final checkpoint may be created to capture the partial state. The user may inspect partial results, modify their goal, and initiate a new session. Resources are released upon cancellation. |
| **Owner** | Execution Engine (RT-04) |
| **Entry Conditions** | The engine is in READY, PROFILING, PLANNING, PREPARING, RUNNING, or PAUSED state. A cancellation request is received from the user. The cancellation request includes an optional reason. The engine confirms the cancellation and begins an orderly shutdown of active computations. |
| **Exit Conditions** | All active computations have been halted. Partial results have been preserved (if configured). A final checkpoint has been created (if configured). Resources have been released. The engine is ready for reset. The user has been notified of the cancelled state with a summary of partial results. |
| **Allowed Transitions (From)** | `CANCELLED ← READY`, `CANCELLED ← PROFILING`, `CANCELLED ← PLANNING`, `CANCELLED ← PREPARING`, `CANCELLED ← RUNNING`, `CANCELLED ← PAUSED`, `CANCELLED ← CHECKPOINTING` |
| **Allowed Transitions (To)** | `CANCELLED → IDLE` (engine reset for new session), `CANCELLED → READY` (engine retained for new session) |
| **Illegal Transitions** | CANCELLED must never transition directly to INIT, PROFILING, PLANNING, PREPARING, RUNNING, PAUSED, CHECKPOINTING, RECOVERING, FAILED, or COMPLETED. A cancelled session cannot resume or complete. Transition to FAILED from CANCELLED is illegal — cancellation is not a failure. Transition to RECOVERING is illegal — cancellation has nothing to recover. |
| **Persistence** | Session + Checkpoint. The cancellation state is recorded in session logs. Partial checkpoints (if created) are persisted for potential inspection. |
| **OEDEO Phase** | None (terminated). The engine performs an orderly shutdown of its OEDEO cycle. |
| **Active Subsystems** | Execution Engine (RT-04, releasing resources), Checkpoint System (RT-05, creating final partial checkpoint if configured), Workspace Manager (UL-01, updating workspace state). |
| **Events** | **Entry:** `ExecutionCancelled` published with reason and partial results summary. **Exit:** `EngineReset` published on transition to IDLE or READY. **While in state:** No events published. |

---

### 3. State Transition Diagram (Textual)

The following diagram represents the complete set of valid state transitions for the Execution Engine state machine. Arrows indicate the direction of valid transitions. Every transition listed in Section 2 is represented below.

```
                         ┌─────────────────────────────────────────────────────────────┐
                         │                                                             │
                         ▼                                                             │
                    ┌─────────┐                                                        │
            ┌──────→│  IDLE   │←──────────────────────┐                                │
            │       └────┬────┘                       │                                │
            │            │                            │                                │
            │            ▼                            │                                │
            │       ┌─────────┐                       │                                │
            │       │  INIT   │────────────────────┐  │                                │
            │       └────┬────┘                    │  │                                │
            │            │                         │  │                                │
            │            ▼                         │  │                                │
            │       ┌─────────┐                    │  │                                │
            │       │  READY  │←──────┐            │  │                                │
            │       └────┬────┘       │            │  │                                │
            │            │            │            │  │                                │
            │            ▼            │            │  │                                │
            │       ┌───────────┐     │            │  │                                │
            │       │ PROFILING │─────┼────┐       │  │                                │
            │       └─────┬─────┘     │    │       │  │                                │
            │             │           │    │       │  │                                │
            │             ▼           │    │       │  │                                │
            │       ┌───────────┐     │    │       │  │                                │
            │       │ PLANNING  │─────┼────┼──┐    │  │                                │
            │       └─────┬─────┘     │    │  │    │  │                                │
            │             │           │    │  │    │  │                                │
            │             ▼           │    │  │    │  │                                │
            │       ┌────────────┐    │    │  │    │  │                                │
            │       │ PREPARING  │────┼────┼──┼────┼──┼────┐                           │
            │       └─────┬──────┘    │    │  │    │  │    │                           │
            │             │           │    │  │    │  │    │                           │
            │             ▼           │    │  │    │  │    │                           │
            │       ┌───────────┐     │    │  │    │  │    │                           │
            │       │  RUNNING  │─────┼────┼──┼────┼──┼────┼────┐                      │
            │       └─────┬─────┘     │    │  │    │  │    │    │                      │
            │             │           │    │  │    │  │    │    │                      │
            │             ▼           │    │  │    │  │    │    │                      │
            │       ┌───────────┐     │    │  │    │  │    │    │                      │
            │       │  PAUSED   │─────┼────┼──┼────┼──┼────┼────┼────┐                 │
            │       └─────┬─────┘     │    │  │    │  │    │    │    │                 │
            │             │           │    │  │    │  │    │    │    │                 │
            │             ▼           │    │  │    │  │    │    │    │                 │
            │       ┌──────────────┐  │    │  │    │  │    │    │    │                 │
            │       │CHECKPOINTING │──┼────┼──┼────┼──┼────┼────┼────┼────┐            │
            │       └──────┬───────┘  │    │  │    │  │    │    │    │    │            │
            │              │          │    │  │    │  │    │    │    │    │            │
            │              ▼          │    │  │    │  │    │    │    │    │            │
            │       ┌───────────┐     │    │  │    │  │    │    │    │    │            │
            │       │ COMPLETED │     │    │  │    │  │    │    │    │    │            │
            │       └───────────┘     │    │  │    │  │    │    │    │    │            │
            │                        │    │  │    │  │    │    │    │    │            │
            └────────────────────────┼────┼──┼────┼──┼────┼────┼────┼────┘            │
                                     │    │  │    │  │    │    │    │                 │
                                     │    │  │    │  │    │    │    │                 │
                ┌────────────────────┘    │  │    │  │    │    │    │                 │
                ▼                         ▼  ▼    ▼  ▼    ▼    ▼    ▼                 │
          ┌───────────┐            ┌──────────────────────────────────────┐            │
          │ CANCELLED │            │               FAILED                 │            │
          └───────────┘            └─────────────────┬────────────────────┘            │
                                                      │                                  │
                                                      ▼                                  │
                                                ┌────────────┐                          │
                                                │ RECOVERING  │─────────────────────────┘
                                                └────────────┘
```

**Transition Summary by State:**

| State | Incoming From | Outgoing To |
|-------|---------------|-------------|
| IDLE | (initial), COMPLETED, CANCELLED, FAILED (on reset) | INIT |
| INIT | IDLE | READY, FAILED |
| READY | INIT, RECOVERING, COMPLETED, CANCELLED | PROFILING, FAILED, CANCELLED |
| PROFILING | READY | PLANNING, FAILED, CANCELLED |
| PLANNING | PROFILING | PREPARING, FAILED, CANCELLED |
| PREPARING | PLANNING | RUNNING, PAUSED, FAILED, CANCELLED |
| RUNNING | PREPARING, PAUSED, CHECKPOINTING | PAUSED, CHECKPOINTING, COMPLETED, FAILED, CANCELLED |
| PAUSED | RUNNING, PREPARING, CHECKPOINTING | RUNNING, CHECKPOINTING, FAILED, CANCELLED |
| CHECKPOINTING | RUNNING, PAUSED | RUNNING, PAUSED, FAILED, CANCELLED |
| COMPLETED | RUNNING | IDLE, READY |
| FAILED | INIT, READY, PROFILING, PLANNING, PREPARING, RUNNING, PAUSED, CHECKPOINTING, RECOVERING | RECOVERING, IDLE |
| RECOVERING | FAILED | READY, FAILED |
| CANCELLED | READY, PROFILING, PLANNING, PREPARING, RUNNING, PAUSED, CHECKPOINTING | IDLE, READY |

---

### 4. Composite States

Composite states are high-level operational modes that involve multiple subsystems operating concurrently. Each composite state corresponds to a phase in the engine lifecycle and activates a specific set of subsystems. Composite states are not separate states in the state machine — they are aggregate views of which subsystems are active during a given engine state.

#### 4.1 Profiling Composite State

| Aspect | Specification |
|--------|---------------|
| **Engine State** | PROFILING |
| **Active Subsystems** | Execution Engine (RT-04, monitoring), Dataset Discovery (KN-02), Profiler (KN-03) |
| **Description** | During the Profiling composite state, the Knowledge Layer's Dataset Discovery and Profiler subsystems are active. Dataset Discovery scans and categorizes the dataset. The Profiler computes comprehensive statistics, distributions, quality metrics, and task suitability indicators. The Execution Engine observes progress through the State Repository but does not perform profiling itself. The composite state terminates when the Profiler completes and the `ProfileCompleted` event is published. |
| **Subsystem Roles** | **Dataset Discovery:** Locates the dataset file, reads metadata (format, size, row/column count), categorizes by type. Writes to `dataset_metadata` in State Repository. **Profiler:** Reads metadata, computes profile (distributions, correlations, missing values, data types). Writes to `dataset_profile` in State Repository. **Execution Engine:** Reads profiling progress from State Repository. Responds to cancellation or failure. |
| **Events** | **Entry:** `ProfilingInitiated`. **Active:** `DatasetDiscovered` (from Dataset Discovery), `ProfilingProgress` (periodic progress updates). **Exit:** `ProfileCompleted` (success) or `ProfilingFailed` (failure). |
| **Duration Bound** | Expected: seconds to minutes depending on dataset size. Timeout: configurable (default 30 minutes). |

#### 4.2 Planning Composite State

| Aspect | Specification |
|--------|---------------|
| **Engine State** | PLANNING |
| **Active Subsystems** | Execution Engine (RT-04), Pipeline Planner (RT-01), Knowledge Engine (KN-01, consulting) |
| **Description** | During the Planning composite state, the Pipeline Planner decomposes the selected strategy into an executable pipeline. The Knowledge Engine may be consulted for strategy clarification or refinement. The Pipeline Planner reads the strategy from the `ranked_strategies` state category and the dataset profile from `dataset_profile`, then produces a pipeline structure with ordered steps, dependencies, and resource estimates. |
| **Subsystem Roles** | **Knowledge Engine:** Provides strategy context and feasibility warnings. May re-evaluate rules if strategy selection triggers new considerations. **Pipeline Planner:** Decomposes strategy into pipeline steps. Assigns step ordering and dependencies. Estimates resource requirements per step. Writes pipeline to `pipeline` state category. **Execution Engine:** Observes pipeline generation progress. |
| **Events** | **Entry:** `PlanningInitiated`. **Active:** `PipelineGenerated` (from Pipeline Planner). **Exit:** `PreparationInitiated` (success) or `PlanningFailed` (failure). |
| **Duration Bound** | Expected: seconds. Timeout: configurable (default 10 minutes). |

#### 4.3 Running Composite State

| Aspect | Specification |
|--------|---------------|
| **Engine State** | RUNNING |
| **Active Subsystems** | Execution Engine (RT-04), Scheduler (RT-02), Memory Manager (RT-07), Resource Observer (RT-03), Visualization Manager (RT-08), Runtime Explanation Generator (RT-09), Checkpoint System (RT-05), Chart Narrative Generator (RT-10) |
| **Description** | The Running composite state is the primary operational mode of the ALR system. All runtime subsystems are active. The Scheduler dispatches steps, the Execution Engine executes them, the Memory Manager monitors and adjusts allocations, the Resource Observer tracks utilization, the Visualization Manager renders progressive visualizations, and the Explanation Generators produce real-time explanations. This is the most complex composite state, involving all ten runtime subsystems. |
| **Subsystem Roles** | **Execution Engine:** Executes pipeline steps. Writes to `execution_state` and `execution_metrics`. **Scheduler:** Dispatches steps based on dependency graph and resource availability. Writes to `step_status`. **Memory Manager:** Allocates and reclaims memory. Writes to `memory_allocation`. **Resource Observer:** Monitors hardware metrics, detects pressure. Publishes `ResourcePressure` events. **Visualization Manager:** Creates and updates living charts. Writes to `chart_states`. **Runtime Explanation Generator:** Produces explanations for each step and adaptation. Writes to `runtime_explanations`. **Checkpoint System:** Captures checkpoints at step boundaries and intervals. Writes to `checkpoint_list`. **Chart Narrative Generator:** Produces textual annotations for chart updates. Writes to `chart_narratives`. |
| **Events** | **Entry:** `ExecutionStarted`. **Active:** `StepDispatched`, `StepCompleted`, `AdaptationEvent`, `ResourcePressure`, `ChartUpdated`, `CheckpointCreated`. **Exit:** `PipelineCompleted`, `ExecutionPaused`, `FailureDetected`, `ExecutionCancelled`. |
| **Duration Bound** | Expected: minutes to hours depending on pipeline complexity. Timeout: configurable per pipeline (default 72 hours maximum). |

#### 4.4 Recovery Composite State

| Aspect | Specification |
|--------|---------------|
| **Engine State** | RECOVERING |
| **Active Subsystems** | Recovery Manager (RT-06), Checkpoint System (RT-05), Execution Engine (RT-04, monitoring) |
| **Description** | The Recovery composite state is entered after a failure has been detected. The Recovery Manager assesses the failure, determines the appropriate recovery strategy, and executes restoration from the most recent valid checkpoint. The Checkpoint System provides checkpoint access and verification. The Execution Engine monitors recovery progress and prepares to resume operation on successful recovery. |
| **Subsystem Roles** | **Recovery Manager:** Assesses failure severity. Selects recovery strategy (rollback, degrade, halt). Restores checkpoint. Verifies restored state. Writes to `recovery_status`. **Checkpoint System:** Locates and retrieves the most recent valid checkpoint. Verifies checkpoint integrity. **Execution Engine:** Observes recovery progress. Resets internal state upon successful recovery. |
| **Events** | **Entry:** `RecoveryStarted`. **Active:** `RecoveryProgress` (assessment, restoration, verification phases). **Exit:** `RecoveryCompleted` (success) or `RecoveryFailed` (failure). |
| **Duration Bound** | Expected: seconds. Timeout: configurable (default 5 minutes per recovery attempt). |

---

### 5. Subsystem State Machines

Each runtime subsystem (RT-01 through RT-10) operates its own state machine that governs its internal lifecycle. These subsystem state machines are subordinate to the primary Execution Engine state machine — they operate within the context defined by the engine's current state. Subsystem state transitions are internal and do not affect the execution_state state category, but they may be published as events for observability.

#### 5.1 Pipeline Planner (RT-01)

| State ID | Description | Allowed Transitions |
|----------|-------------|---------------------|
| `PP_IDLE` | Pipeline Planner is instantiated but inactive. No strategy has been received. | `PP_IDLE → PP_PLANNING` |
| `PP_PLANNING` | Pipeline Planner is decomposing a strategy into a pipeline. Strategy is read from `ranked_strategies`. Resource estimates are computed against the Capability Model. Dependencies are evaluated. | `PP_PLANNING → PP_COMPLETED`, `PP_PLANNING → PP_FAILED` |
| `PP_COMPLETED` | Pipeline decomposition is complete. Pipeline structure has been written to the `pipeline` state category. The `PipelineGenerated` event has been published. | `PP_COMPLETED → PP_IDLE` (on reset for new strategy) |
| `PP_FAILED` | Pipeline decomposition has failed. Failure reason is logged. The Pipeline Planner cannot produce a valid pipeline from the given strategy. | `PP_FAILED → PP_IDLE` (on reset) |

**State Machine Diagram:**
```
PP_IDLE → PP_PLANNING → PP_COMPLETED → PP_IDLE
              ↓
         PP_FAILED → PP_IDLE
```

**Persistence:** Session. Pipeline structure is session-scoped.

**Owner:** Pipeline Planner (RT-01) — primary writer of `pipeline` state category.

**Active During Engine States:** PLANNING (primary), READY (standby).

---

#### 5.2 Scheduler (RT-02)

| State ID | Description | Allowed Transitions |
|----------|-------------|---------------------|
| `SCH_IDLE` | Scheduler is instantiated but no pipeline is loaded. Waiting for `PipelineGenerated` event. | `SCH_IDLE → SCH_DISPATCHING` |
| `SCH_DISPATCHING` | Scheduler is dispatching a pipeline step to the Execution Engine. Step is selected based on dependency resolution and resource availability. Resource contracts are validated against the Capability Model. | `SCH_DISPATCHING → SCH_WAITING`, `SCH_DISPATCHING → SCH_IDLE` (no more steps) |
| `SCH_WAITING` | Scheduler is waiting for a dispatched step to complete. The `StepCompleted` event is expected. Resource budgets are monitored for changes that may affect future dispatch decisions. | `SCH_WAITING → SCH_DISPATCHING` (next step ready), `SCH_WAITING → SCH_COMPLETED` (all steps dispatched and completed) |
| `SCH_COMPLETED` | All pipeline steps have been dispatched and completed. No further dispatch actions are needed. | `SCH_COMPLETED → SCH_IDLE` (on reset for new pipeline) |

**State Machine Diagram:**
```
SCH_IDLE → SCH_DISPATCHING → SCH_WAITING → SCH_DISPATCHING → ... → SCH_COMPLETED → SCH_IDLE
                               │                                        │
                               └────(no more steps) → SCH_COMPLETED ────┘
```

**Persistence:** Session + Checkpoint. Step dispatch status is checkpointed for recovery.

**Owner:** Scheduler (RT-02) — primary writer of `step_status` state category.

**Active During Engine States:** PREPARING (initial dispatch), RUNNING (continuous dispatching).

---

#### 5.3 Resource Observer (RT-03)

| State ID | Description | Allowed Transitions |
|----------|-------------|---------------------|
| `RO_MONITORING` | Resource Observer is actively monitoring all hardware metric categories (CPU, memory, storage, GPU). Metrics are read from the State Repository at each cycle. Values are compared against defined thresholds. | `RO_MONITORING → RO_ALERTING` (threshold crossed) |
| `RO_ALERTING` | A resource threshold has been crossed. The Resource Observer assesses the severity of the crossing and determines whether escalation is needed. A `ResourcePressure` event is published with the resource type, current value, and threshold. | `RO_ALERTING → RO_ESCALATING` (severe or persistent condition), `RO_ALERTING → RO_MONITORING` (condition resolved) |
| `RO_ESCALATING` | Resource pressure is severe or persistent. The Capability Model is updated with degradation recommendations. Adaptation events are published for the Execution Engine and Memory Manager. The escalation level determines the severity of adaptation required. | `RO_ESCALATING → RO_MONITORING` (condition resolved after escalation), `RO_ESCALATING → RO_ALERTING` (pressure reduced but still above threshold) |

**State Machine Diagram:**
```
RO_MONITORING → RO_ALERTING → RO_ESCALATING → RO_MONITORING
     ↑              │                              │
     └──────────────┘                              │
     └─────────────────────────────────────────────┘
```

**Persistence:** Ephemeral. Resource observations are maintained in rolling windows with TTL-based eviction.

**Owner:** Resource Observer (RT-03) — updates `capability` state category via Capability Model.

**Active During Engine States:** RUNNING (primary), READY (standby monitoring).

---

#### 5.4 Execution Engine (RT-04)

The Execution Engine's state machine is the primary state machine defined in Section 2. This entry documents its subsystem-specific properties.

| State ID | Description |
|----------|-------------|
| `EE_STATE_IDLE` through `EE_STATE_CANCELLED` | As defined in Section 2. |

**Persistence:** Session + Checkpoint (primary). The `execution_state` category is checkpointed at every safe transition.

**Owner:** Execution Engine (RT-04) — primary writer of `execution_state` and `execution_metrics`.

**Active During Engine States:** All states (the Execution Engine defines the engine state).

---

#### 5.5 Checkpoint System (RT-05)

| State ID | Description | Allowed Transitions |
|----------|-------------|---------------------|
| `CS_IDLE` | Checkpoint System is instantiated but no checkpoint operation is in progress. Waiting for checkpoint triggers (step boundary, time interval, user request, anomaly). | `CS_IDLE → CS_SAVING` (trigger received) |
| `CS_SAVING` | Checkpoint System is capturing execution state and persisting it to storage. The MARK phase captures state in memory. The STORE phase writes to persistent storage. | `CS_SAVING → CS_VERIFYING` (capture and storage complete) |
| `CS_VERIFYING` | Checkpoint System is verifying the integrity of the saved checkpoint. Checksum is computed and compared. Consistency checks are performed. | `CS_VERIFYING → CS_COMPLETED` (verification passed), `CS_VERIFYING → CS_IDLE` (verification failed — checkpoint discarded) |
| `CS_COMPLETED` | Checkpoint has been successfully created, stored, and verified. The checkpoint identifier has been added to the `checkpoint_list` in the State Repository. | `CS_COMPLETED → CS_IDLE` (ready for next checkpoint) |

**State Machine Diagram:**
```
CS_IDLE → CS_SAVING → CS_VERIFYING → CS_COMPLETED → CS_IDLE
                          │
                          └────(verification failed) → CS_IDLE
```

**Persistence:** Persistent. Checkpoints survive system restart. The `checkpoint_list` is persisted.

**Owner:** Checkpoint System (RT-05) — primary writer of `checkpoint_list` state category.

**Active During Engine States:** RUNNING (step boundaries, intervals), PAUSED (on pause entry), CHECKPOINTING (active capture).

---

#### 5.6 Recovery Manager (RT-06)

| State ID | Description | Allowed Transitions |
|----------|-------------|---------------------|
| `RM_STANDBY` | Recovery Manager is instantiated and monitoring for failure events. No failure is currently being processed. Standby is the default state. | `RM_STANDBY → RM_ASSESSING` (failure detected) |
| `RM_ASSESSING` | A failure has been detected. The Recovery Manager assesses the failure severity (recoverable, degradable, fatal), evaluates checkpoint availability, and determines the appropriate recovery strategy. | `RM_ASSESSING → RM_RESTORING` (recovery or degradation selected), `RM_ASSESSING → RM_STANDBY` (fatal — no recovery possible) |
| `RM_RESTORING` | The Recovery Manager is restoring state from the selected checkpoint. The checkpoint is loaded from persistent storage, execution context is reconstructed, and consistency is verified. | `RM_RESTORING → RM_VERIFYING` (restoration complete) |
| `RM_VERIFYING` | The recovered state is being verified for consistency and completeness. The same verification checks that were performed at checkpoint creation are re-executed. | `RM_VERIFYING → RM_STANDBY` (verification passed — recovery complete), `RM_VERIFYING → RM_ASSESSING` (verification failed — reassess with different strategy) |

**State Machine Diagram:**
```
RM_STANDBY → RM_ASSESSING → RM_RESTORING → RM_VERIFYING → RM_STANDBY
                  │                                            │
                  └────(fatal) → RM_STANDBY ───────────────────┘
                                                               │
                  └────(verify fail) → RM_ASSESSING ←──────────┘
```

**Persistence:** Session. Recovery status (`recovery_status`) is session-scoped.

**Owner:** Recovery Manager (RT-06) — primary writer of `recovery_status` state category.

**Active During Engine States:** FAILED (assessment), RECOVERING (restoration and verification). Also in STANDBY during RUNNING and PAUSED.

---

#### 5.7 Memory Manager (RT-07)

| State ID | Description | Allowed Transitions |
|----------|-------------|---------------------|
| `MM_MONITORING` | Memory Manager is monitoring memory usage through the State Repository. Current allocation is compared against budget. No reclamation or allocation action is needed. This is the default operational state. | `MM_MONITORING → MM_ALLOCATING` (allocation request received), `MM_MONITORING → MM_PRESSURE` (memory pressure detected), `MM_MONITORING → MM_RECLAIMING` (scheduled reclamation) |
| `MM_ALLOCATING` | Memory Manager is processing an allocation request. The request is validated against available budget. If within budget, allocation is granted. If at or near budget limits, the Memory Manager may trigger reclamation before granting. | `MM_ALLOCATING → MM_MONITORING` (allocation complete), `MM_ALLOCATING → MM_RECLAIMING` (insufficient budget — must reclaim first) |
| `MM_RECLAIMING` | Memory Manager is reclaiming memory from lower-priority holders. Cache entries are evicted. Unused allocations are freed. Compression may be applied. The reclamation target is configured based on pressure severity. | `MM_RECLAIMING → MM_ALLOCATING` (budget restored — resume allocation), `MM_RECLAIMING → MM_MONITORING` (reclamation complete, no pending allocations), `MM_RECLAIMING → MM_PRESSURE` (reclamation insufficient — pressure persists) |
| `MM_PRESSURE` | Memory pressure is active. The Memory Manager has determined that current memory usage exceeds sustainable thresholds. Pressure is communicated to the Execution Engine for adaptation (batch size reduction, cache clearing). The Memory Manager continues reclamation efforts until pressure is resolved. | `MM_PRESSURE → MM_RECLAIMING` (continued reclamation), `MM_PRESSURE → MM_MONITORING` (pressure resolved — usage returned to normal) |

**State Machine Diagram:**
```
MM_MONITORING → MM_ALLOCATING → MM_MONITORING
     │                │
     │                └────(insufficient budget) → MM_RECLAIMING → MM_ALLOCATING
     │                                                              │
     │                                              MM_MONITORING ←─┘
     │
     └────→ MM_PRESSURE → MM_RECLAIMING → MM_MONITORING
                                │
                                └────(pressure persists) → MM_PRESSURE
```

**Persistence:** Session. Memory allocation state (`memory_allocation`) is session-scoped.

**Owner:** Memory Manager (RT-07) — primary writer of `memory_allocation` state category.

**Active During Engine States:** PREPARING (initial allocation), RUNNING (continuous management), PAUSED (monitoring, minimal activity).

---

#### 5.8 Visualization Manager (RT-08)

| State ID | Description | Allowed Transitions |
|----------|-------------|---------------------|
| `VM_IDLE` | Visualization Manager is instantiated but no execution session is active. No charts exist. Waiting for `ExecutionStarted` event. | `VM_IDLE → VM_RENDERING` (execution started) |
| `VM_RENDERING` | Visualization Manager is rendering or updating living charts based on execution state changes. Chart data is read from `execution_state`. New charts are created as needed. Chart configurations are managed. | `VM_RENDERING → VM_UPDATING` (state change detected), `VM_RENDERING → VM_IDLE` (execution completed or cancelled — clean up charts) |
| `VM_UPDATING` | Visualization Manager is processing a state change and updating chart data. Chart narratives are being regenerated by the Chart Narrative Generator. The rendering pipeline is being refreshed. | `VM_UPDATING → VM_RENDERING` (update applied — return to rendering) |

**State Machine Diagram:**
```
VM_IDLE → VM_RENDERING → VM_UPDATING → VM_RENDERING → ... → VM_IDLE
```

**Persistence:** Session + Checkpoint. Chart states (`chart_states`) are checkpointed along with execution state.

**Owner:** Visualization Manager (RT-08) — primary writer of `chart_states` state category.

**Active During Engine States:** RUNNING (active rendering), PAUSED (displaying current charts, no updates), COMPLETED (final rendering).

---

#### 5.9 Runtime Explanation Generator (RT-09)

| State ID | Description | Allowed Transitions |
|----------|-------------|---------------------|
| `RG_IDLE` | Runtime Explanation Generator is instantiated but no execution is active. Waiting for step completion or adaptation events. | `RG_IDLE → RG_GENERATING` (step completed or adaptation event received) |
| `RG_GENERATING` | Runtime Explanation Generator is producing explanations for the current step result or adaptation decision. Execution state is read from the State Repository. Explanation chains are constructed and written to the `runtime_explanations` state category. | `RG_GENERATING → RG_IDLE` (explanation complete — wait for next event) |

**State Machine Diagram:**
```
RG_IDLE → RG_GENERATING → RG_IDLE → RG_GENERATING → ... 
```

**Persistence:** Session + Checkpoint. Runtime explanations (`runtime_explanations`) are checkpointed.

**Owner:** Runtime Explanation Generator (RT-09) — primary writer of `runtime_explanations` state category.

**Active During Engine States:** RUNNING (continuous), PAUSED (on-demand explanation generation), COMPLETED (final explanation compilation).

---

#### 5.10 Chart Narrative Generator (RT-10)

| State ID | Description | Allowed Transitions |
|----------|-------------|---------------------|
| `CN_IDLE` | Chart Narrative Generator is instantiated but no chart updates have occurred. Waiting for chart state change events. | `CN_IDLE → CN_GENERATING` (chart state change detected) |
| `CN_GENERATING` | Chart Narrative Generator is producing auto-generated textual annotations for chart updates. Chart state delta is read from `chart_states`. Narrative context includes dataset characteristics, pipeline step context, and visualization type. The generated narrative is written to `chart_narratives`. | `CN_GENERATING → CN_IDLE` (narrative complete — wait for next chart update) |

**State Machine Diagram:**
```
CN_IDLE → CN_GENERATING → CN_IDLE → CN_GENERATING → ...
```

**Persistence:** Session + Checkpoint. Chart narratives (`chart_narratives`) are checkpointed.

**Owner:** Chart Narrative Generator (RT-10) — primary writer of `chart_narratives` state category.

**Active During Engine States:** RUNNING (continuous narrative generation), PAUSED (on-demand narrative updates), COMPLETED (final narrative compilation).

---

### 6. State Transition Rules

The following global rules govern all state transitions across the Execution Engine state machine and all subsystem state machines. These rules are enforced by the runtime kernel and cannot be overridden by any subsystem.

#### Rule 1: Single Transition Constraint

Only one state transition may occur at any instant across the entire Execution Engine state machine. The kernel serializes all transition requests and processes them sequentially. If two transition requests arrive simultaneously, they are queued and processed in arrival order. The second transition is evaluated against the state resulting from the first transition, not the original state.

**Rationale:** Prevents race conditions where two concurrent transitions could produce inconsistent state, violate transition rules, or create unrecoverable state combinations.

#### Rule 2: Transition Atomicity

Every state transition is atomic — it either completes fully or reverts completely with no observable intermediate state. If any component of the transition fails (event publication, state write, resource allocation), the entire transition is rolled back, and the state machine returns to the original state with a logged failure.

**Rationale:** Ensures that no subsystem ever observes a half-completed transition. State integrity depends on the guarantee that the state machine always resides in a valid, fully-realized state.

#### Rule 3: Observable Transitions

Every state transition must be observable through the Event Bus. At minimum, an exit event is published for the originating state and an entry event is published for the target state. The transition itself may also be published as a dedicated event. Subsystems that subscribe to state changes depend on these events for their own lifecycle management.

**Rationale:** The state machine is not a hidden implementation detail — it is the primary coordination mechanism for all runtime subsystems. Hidden transitions would cause subsystems to operate on stale or incorrect state assumptions.

#### Rule 4: Auditable Transitions

Every state transition must be logged to the `decision_log` with the following information: originating state, target state, triggering event or condition, timestamp (UTC milliseconds), version number of the `execution_state` category, and the identity of the requesting subsystem (if applicable).

**Rationale:** The audit trail is the foundation of post-mortem analysis, user-facing execution explanations, and reproducibility verification. Without a complete audit trail, failures cannot be analyzed and execution paths cannot be verified.

#### Rule 5: Illegal Transition Prevention

The kernel must prevent all illegal transitions as defined in Section 2. If an illegal transition is attempted, the kernel must reject it, log the attempt with the requesting subsystem identity, and remain in the current state. The requesting subsystem is notified of the rejection and may take corrective action.

**Rationale:** Illegal transitions would produce undefined system behavior, potentially corrupting execution state, invalidating checkpoints, or rendering recovery impossible. Prevention is mandatory, not advisory.

#### Rule 6: Recovery Continuity

Recovery can only transition to a state that existed before the failure. Specifically, the Recovery Manager may restore state from a checkpoint that was created in any prior state (RUNNING, PAUSED, PREPARING) and transition the engine to READY. The engine then follows the normal forward path from READY through the intervening states to the restored state.

**Rationale:** Ensures that recovery does not skip validation steps. A checkpoint from RUNNING restores execution context, but the engine still passes through READY to re-validate resources before resuming execution. This prevents recovery from bypassing safety checks.

#### Rule 7: No Self-Transitions

A state may not transition to itself. Every state transition must change the state of the engine. If a subsystem requests a transition to the current state, the kernel rejects it as a no-op.

**Rationale:** Self-transitions would create observable events without actual state change, potentially confusing subscribers and cluttering the audit log. State changes are meaningful only when they represent a change in system condition.

#### Rule 8: Version Monotonicity

The `execution_state` version number must increase monotonically with each state transition. Version numbers never go backward, even during recovery. Recovery restores state content but the version number advances to reflect the recovery event itself.

**Rationale:** Version monotonicity enables subscribers to detect state changes, order events correctly, and identify stale observations. If version numbers could go backward, subscribers could incorrectly treat restored state as stale.

#### Rule 9: Writer Exclusivity

Only the Execution Engine may write to the `execution_state` state category. No other subsystem may directly modify execution state. Other subsystems may request state transitions through the Event Bus (e.g., Scheduler requests pause), but the transition itself is executed and written by the Execution Engine.

**Rationale:** The one-primary-writer rule prevents write conflicts and ensures that all state transitions are validated by the owning subsystem. Multiple writers to `execution_state` would create coordination problems and undermine state integrity.

#### Rule 10: Terminal State Finality

Once in a terminal state (COMPLETED, CANCELLED), the engine may only transition to IDLE or READY for a new session. Terminal states cannot be exited to resume execution. Any attempt to resume from a terminal state must be routed through a new session initialization.

**Rationale:** Terminal states represent session completion. Resuming execution from a completed or cancelled session would undermine the semantics of termination and could produce inconsistent results. A new session provides a clean boundary.

---

### 7. State Transition Timing

Each state has defined expected duration bounds and timeout behavior. These timing specifications are used by the kernel to detect stalled transitions, by the Recovery Manager to assess failure scenarios, and by the Scheduler to plan resource allocation.

#### 7.1 State Duration Bounds

| State | Expected Duration | Soft Timeout | Hard Timeout | Timeout Behavior |
|-------|------------------|--------------|--------------|------------------|
| IDLE | Indefinite (until triggered) | N/A | N/A | No timeout — engine waits indefinitely for initialization. |
| INIT | < 1 second | 30 seconds | 5 minutes | Soft: warning logged. Hard: transition to FAILED with initialization timeout reason. |
| READY | Indefinite (until triggered) | N/A | N/A | No timeout — engine waits indefinitely for profiling trigger. Heartbeat confirms liveness. |
| PROFILING | 1 second – 5 minutes | 15 minutes | 30 minutes | Soft: warning logged, Profiler priority increased. Hard: transition to FAILED with profiling timeout reason. |
| PLANNING | < 5 seconds | 5 minutes | 10 minutes | Soft: warning logged, Pipeline Planner priority increased. Hard: transition to FAILED with planning timeout reason. |
| PREPARING | < 2 seconds | 1 minute | 5 minutes | Soft: warning logged. Hard: transition to FAILED with preparation timeout reason. |
| RUNNING | Minutes to hours | Per-step timeout | 72 hours (total) | Per-step soft: warning logged, resource check triggered. Per-step hard: step marked failed, recovery initiated. Total hard: pipeline terminated, transition to FAILED with total execution timeout. |
| PAUSED | Minutes to hours (user-controlled) | N/A | 24 hours | No automatic timeout — pause duration is user-controlled. If paused for > 24 hours, a session expiry warning is logged. |
| CHECKPOINTING | < 5 seconds | 30 seconds | 2 minutes | Soft: warning logged, I/O priority increased. Hard: transition to FAILED with checkpoint timeout reason. |
| RECOVERING | < 10 seconds | 2 minutes | 5 minutes | Soft: warning logged, recovery priority increased. Hard: transition to FAILED with recovery timeout reason. |
| COMPLETED | Indefinite (until reset) | N/A | N/A | No timeout — terminal state persists until user action. |
| FAILED | Indefinite (until recovery or reset) | N/A | N/A | No automatic timeout — failure state persists until Recovery Manager assesses or user acknowledges. |
| CANCELLED | Indefinite (until reset) | N/A | N/A | No timeout — terminal state persists until user action. |

#### 7.2 Transition Timing

Individual state transitions are expected to complete near-instantaneously (< 100 milliseconds). The transition itself is a metadata operation — updating the `execution_state` category in the State Repository and publishing events. The duration bounds in Section 7.1 apply to the activities performed within a state, not to the transition between states.

**Transition Latency Budget:**

| Transition Component | Budget |
|----------------------|--------|
| State validation (kernel) | < 1 ms |
| State Repository write (`execution_state`) | < 10 ms |
| Event publication (entry event) | < 5 ms |
| Event publication (exit event) | < 5 ms |
| Decision log write | < 10 ms |
| Total transition latency | < 50 ms |

If a transition exceeds 50 ms, a warning is logged. If a transition exceeds 500 ms, the kernel initiates a self-diagnostic to identify the bottleneck.

#### 7.3 Timeout Hierarchy

Timeouts are organized hierarchically to provide clear failure boundaries:

1. **Micro-step timeout:** The smallest execution unit. If a single micro-step exceeds its budget, the step is flagged for resource review.
2. **Step timeout:** A complete pipeline step. If a step exceeds its budget, the step may be degraded or the failure escalated to Recovery Manager.
3. **Pipeline timeout:** The entire pipeline. If total execution exceeds the pipeline timeout, the engine transitions to FAILED.
4. **Session timeout:** The user session. If the session exceeds its configured duration, a session expiry warning is logged but execution is not terminated (the user may extend the session).

---

### 8. Relationship with Runtime Documents

The STATE_MACHINE.md document is one of several interrelated runtime specifications. The following relationships define how this document connects to others in the ALR architectural specification.

#### 8.1 STATE_FLOW.md

**Relationship:** STATE_FLOW.md defines the high-level state categories, ownership rules, mutation rules, and state architecture across all four layers. STATE_MACHINE.md specializes the Execution Engine state machine defined in STATE_FLOW.md Section 5.4, extending it from the six-state model (INIT → READY → RUNNING → PAUSED → CHECKPOINT → COMPLETED, with FAILED → RECOVERING → READY) to the full thirteen-state model (adding IDLE, PROFILING, PLANNING, PREPARING, and CANCELLED, and refining CHECKPOINT to CHECKPOINTING).

**Consistency:** STATE_MACHINE.md does not contradict STATE_FLOW.md. It extends and refines the engine state machine with additional granularity. The six core states (INIT, READY, RUNNING, PAUSED, CHECKPOINT, COMPLETED) map directly: CHECKPOINT in STATE_FLOW corresponds to CHECKPOINTING in STATE_MACHINE.md. The FAILED → RECOVERING → READY path is identical in both documents.

**Referenced Concepts:** State ownership rules (one primary writer per category), state mutation rules (atomicity, monotonic versioning), persistence categories (ephemeral, session, checkpoint, persistent), and the Writer Exclusivity Rule all originate in STATE_FLOW.md.

#### 8.2 OEDEO_RUNTIME.md (AUTONOMOUS_RUNTIME.md)

**Relationship:** AUTONOMOUS_RUNTIME.md defines the universal OEDEO (Observe-Evaluate-Decide-Execute-Observe) lifecycle that governs all subsystems. STATE_MACHINE.md maps each engine state to its active OEDEO phases in the "OEDEO Phase" field of each state specification.

**Consistency:** Every state's OEDEO Phase specification is consistent with AUTONOMOUS_RUNTIME.md's subsystem lifecycles. For example, the RUNNING state's full OEDEO cycle per step aligns with AUTONOMOUS_RUNTIME.md Section 4.6 (Execution Engine OEDEO). The RECOVERING state's OEDEO cycle aligns with Section 4.3 (Recovery Manager OEDEO).

**Referenced Concepts:** The OEDEO lifecycle phases, lifecycle composition patterns (sequential, parallel, hierarchical, feedback), and subsystem lifecycle states (ACTIVE, IDLE, BLOCKED, RECOVERING, TERMINATED).

#### 8.3 RUNTIME_KERNEL.md (Inferred Reference)

**Relationship:** The runtime kernel is the conceptual entity that enforces state transition rules, serializes transition requests, validates transitions against the state machine, and prevents illegal transitions. STATE_MACHINE.md defines what transitions are legal and illegal; the kernel implements those rules. The kernel also provides the timer infrastructure for state timeout detection, the transition serialization mechanism for the Single Transition Constraint, and the atomicity wrapper for transition execution.

**Consistency:** STATE_MACHINE.md assumes the existence of a kernel that enforces the rules defined in Section 6. The kernel's responsibilities are implied by the rules: transition validation, serialization, atomicity, observability, audit logging, illegal transition prevention, and timeout enforcement.

#### 8.4 EXECUTION_LIFECYCLE.md (EXECUTION_ENGINE.md)

**Relationship:** EXECUTION_ENGINE.md specifies the Execution Engine subsystem, its state-driven execution model, adaptive execution, checkpoint system, fault recovery, and execution traceability. STATE_MACHINE.md provides the formal state machine that underlies the Execution Engine's behavior. Every state defined in STATE_MACHINE.md corresponds to a phase in the Execution Engine's lifecycle as described in EXECUTION_ENGINE.md.

**Consistency:** The six-state machine in EXECUTION_ENGINE.md Section 4.1 is a subset of the thirteen-state machine in STATE_MACHINE.md. The additional states (IDLE, PROFILING, PLANNING, PREPARING, CHECKPOINTING, CANCELLED) are refinements that make the state machine more complete without changing the core execution model. The FAILED → RECOVERING → READY path is consistent between both documents.

**Referenced Concepts:** Execution granularity (session, pipeline, step, micro-step, iteration), checkpoint lifecycle (MARK, STORE, VERIFY, INDEX), resource-aware scheduling, degradation path, recovery flow, and execution traceability artifacts (state log, decision log, resource log, error log).

#### 8.5 EVENT_MODEL.md

**Relationship:** EVENT_MODEL.md defines all event types, their publishers, subscribers, triggers, and payloads. STATE_MACHINE.md specifies which events are published during each state's entry, exit, and while-in-state transitions. Every event referenced in STATE_MACHINE.md must exist in the EVENT_MODEL.md catalog.

**Consistency:** The events listed in Section 2 (Events field for each state) align with EVENT_MODEL.md's event catalog. Lifecycle events (ExecutionStarted, StepCompleted, PipelineCompleted, ExecutionPaused, ExecutionResumed), failure events (FailureDetected, RecoveryStarted, RecoveryCompleted, RecoveryFailed), and checkpoint events (CheckpointCreated, CheckpointInitiated) are all defined in EVENT_MODEL.md.

**Referenced Concepts:** Event principles (events notify, repository stores), event schema (id, type, source, timestamp, version, ttl, payload), event propagation rules (direct, cascaded, suppressed), and the subscriber model.

#### 8.6 REFINEMENT_05_RUNTIME_COMMUNICATION.md

**Relationship:** This refinement document defines the communication rules that govern all runtime interactions. STATE_MACHINE.md adheres to these rules: all state transitions are communicated through the State Repository (the `execution_state` category) and the Event Bus (entry/exit events). No direct calls are made between subsystems for state transitions.

**Consistency:** The STATE_MACHINE.md specification satisfies all communication rules from REFINEMENT_05_RUNTIME_COMMUNICATION.md: no direct calls, one primary writer, any can read, events are notifications, observation drives action.

#### 8.7 RUNTIME_INVARIANTS.md (Inferred Reference)

**Relationship:** Runtime invariants are properties that must always hold true during system operation. STATE_MACHINE.md's rules (Section 6) and state specifications contribute to the invariant set. Example invariants derived from STATE_MACHINE.md:

- **Invariant 1:** The Execution Engine is always in exactly one of the thirteen defined states. There is no undefined or transitional state.
- **Invariant 2:** State version numbers are monotonically increasing. No transition causes a version decrease.
- **Invariant 3:** Terminal states (COMPLETED, CANCELLED, FAILED) may only be exited to IDLE or READY for new sessions.
- **Invariant 4:** Recovery always passes through READY before returning to execution. No recovery path bypasses state validation.
- **Invariant 5:** Every state transition is logged to the decision_log with complete provenance.

**Consistency:** STATE_MACHINE.md provides the foundation for runtime invariants. Any invariant enforcement mechanism would reference the state machine as its authoritative source.

#### 8.8 SUBSYSTEM_INTERACTION.md

**Relationship:** SUBSYSTEM_INTERACTION.md defines every subsystem interaction, including inputs, outputs, dependencies, observed events, produced events, and state ownership. STATE_MACHINE.md's subsystem state machines (Section 5) provide the internal lifecycle states for each runtime subsystem. The interaction model in SUBSYSTEM_INTERACTION.md assumes these internal state machines.

**Consistency:** Each runtime subsystem's state machine in Section 5 corresponds to the subsystem definition in SUBSYSTEM_INTERACTION.md. The events produced and observed by each subsystem in SUBSYSTEM_INTERACTION.md align with the events listed in the subsystem state machine specifications.

---

### 9. State Machine Governance

The state machine defined in this document is governed by the following principles:

**Authority:** This document is the authoritative reference for all state transitions in the ALR Execution Engine and all runtime subsystems. No subsystem may define its own state transitions that contradict this specification. Any proposed modification to the state machine must be approved through the architectural change process defined in SYSTEM_BLUEPRINT_SUMMARY.md.

**Versioning:** This document is versioned as part of the ALR Blueprint v1.0 specification. Changes to the state machine that add, remove, or modify states, transitions, or rules require a version bump and documented rationale.

**Completeness:** The state machine is complete for the ALR Blueprint v1.0 scope. All possible runtime conditions are captured by the thirteen engine states and the subsystem states defined in Section 5. Any condition that does not map to a defined state is a specification gap that must be addressed through the architectural change process.

**Correctness:** The state machine has been verified for the following properties:
- **Reachability:** Every state is reachable from IDLE through valid transitions.
- **Termination:** From every non-terminal state, there exists at least one valid path to a terminal state.
- **Determinism:** Given a current state and a triggering event, at most one valid transition exists.
- **No deadlock:** No state has only self-transitions or no outgoing transitions (except terminal states).
- **No livelock:** No cycle of states exists without a terminating condition.

---

*End of STATE_MACHINE.md — ALR Blueprint v1.0, SAS Architecture Frozen.*
