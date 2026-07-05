# RUNTIME INTERACTION MODEL
## Complete Runtime Subsystem Interaction Specification — Autonomous Learning Runtime v1.0

**Document classification:** Runtime Specification
**Architecture status:** FROZEN — SAS v1.0
**Blueprint status:** APPROVED — SBRC v1.0
**Runtime document series:** RUNTIME_INTERACTION.md
**Primary audience:** Runtime subsystem architects, implementers, verifiers, integrators
**Writing style:** Professional Runtime Specification
**Governing paradigm:** OEDEO (Observe → Evaluate → Decide → Execute → Observe Again)

---

### 1. Purpose

The Autonomous Learning Runtime (ALR) comprises ten runtime subsystems that must coordinate their behavior to achieve deterministic, observable, and explainable execution. Each subsystem is an autonomous OEDEO-driven agent with its own state ownership, event production, and observation frequency. They do not call one another. They do not share memory. They do not exchange messages directly. Every interaction between runtime subsystems is mediated through exactly one of three architectural mechanisms: the State Repository (persistent, versioned state storage), the Event Bus (publish-subscribe event notification), or Observation (subsystem-initiated state reading). This document specifies every interaction path between every pair of runtime subsystems, the exact mechanism by which each interaction occurs, the guarantees that each interaction provides, and the failure modes that each interaction must handle.

This document is the definitive reference for runtime subsystem interaction. It is derived from the frozen System Architecture Specification (SAS v1.0) and the approved System Blueprint (SBRC v1.0). It is consistent with and extends the interaction model defined in SUBSYSTEM_INTERACTION.md, the communication rules defined in REFINEMENT_05_RUNTIME_COMMUNICATION.md, the state categories defined in STATE_FLOW.md, and the event types defined in EVENT_MODEL.md.

---

### 2. Architectural Foundations

Before specifying individual interaction pairs, this section establishes the architectural rules that govern every runtime interaction without exception.

#### 2.1 The Three Communication Mechanisms

| Mechanism | Role | Directionality | Timing |
|-----------|------|----------------|--------|
| **State Repository** | Persistent, versioned state storage; single source of truth | Write (one primary writer per category); Read (any subsystem) | Synchronous per operation; eventually consistent across categories |
| **Event Bus** | Lifecycle event notification; signals that state has changed | Publish (one publisher per event type); Subscribe (zero or more subscribers) | Best-effort delivery; at-most-once; no ordering guarantees |
| **Observation** | Subsystem-initiated state reading; the Observe phase of OEDEO | Read-only; initiated by the observing subsystem | Synchronous (polling) or event-triggered; non-blocking |

#### 2.2 The OEDEO Constraint

Every runtime interaction is an instance of the OEDEO (Observe → Evaluate → Decide → Execute → Observe Again) cycle. No subsystem performs a stateful action outside of an OEDEO cycle. This means:

- **Observe:** The subsystem reads state from the State Repository or receives an event from the Event Bus.
- **Evaluate:** The subsystem evaluates the observed state against its internal rules and thresholds.
- **Decide:** The subsystem selects a course of action based on evaluation results.
- **Execute:** The subsystem writes new state to the State Repository and may publish an event on the Event Bus.
- **Observe Again:** The subsystem reads the state it just wrote to confirm consistency (optional for non-critical writes).

#### 2.3 The One-Primary-Writer Rule

Every state category in the State Repository has exactly one subsystem designated as its primary writer. This rule prevents write conflicts, eliminates ownership ambiguity, and ensures that every state mutation is traceable to a single authoritative source. No subsystem may write to a state category that it does not own. No subsystem may read and write the same state category within a single OEDEO cycle, preventing feedback loops.

#### 2.4 The No-Direct-Calls Invariant

No runtime subsystem may invoke another runtime subsystem directly. There are no function calls, no method invocations, no remote procedure calls, no shared memory segments, and no direct message channels between any pair of runtime subsystems. All communication flows through the State Repository, the Event Bus, or Observation. This invariant is enforced by the Runtime Kernel at the architectural boundary and is auditable through the decision log. Any violation of this invariant constitutes an architectural violation of the frozen SAS v1.0 specification.

#### 2.5 The Bounded-Duration Guarantee

Every interaction between runtime subsystems has a bounded duration. No interaction may block indefinitely. The State Repository imposes read and write timeouts. The Event Bus imposes delivery timeouts and TTL-based event expiration. Observation operations (state reads) have configurable timeouts per subsystem. These bounds ensure that no single interaction can stall runtime progress: if an interaction exceeds its time budget, it fails in a defined manner, and the initiating subsystem handles the failure through its OEDEO cycle.

#### 2.6 The Detectable-Failure Requirement

Every interaction between runtime subsystems has a defined failure mode that is detectable by at least one participating subsystem. Failures are not silent. If a state write fails, the writing subsystem detects the failure and may retry or escalate. If an event is not delivered, the subscriber detects the missing event through its next Observe phase. If an observation times out, the observing subsystem detects the timeout and applies its configured retry or fallback policy.

---

### 3. Scheduler (RT-02) ↔ Execution Engine (RT-04)

The Scheduler and Execution Engine form the central dispatch-execute pair in the runtime. The Scheduler determines which pipeline step executes next and when; the Execution Engine performs the computation and reports results. Their interaction is the most frequent and most time-critical pair in the runtime.

#### 3.1 Step Dispatch: Scheduler → Execution Engine

The Scheduler dispatches a step by writing to the `step_status` state category in the State Repository. The Scheduler transitions the step's status from READY to DISPATCHED. This state write is the dispatch signal. There is no direct call, no message, and no event payload containing step data. The entire step definition — operation type, parameters, resource budget, dependency metadata — resides in the `pipeline` state category, which the Scheduler read during its Observe phase and which the Execution Engine reads during its own Observe phase.

Upon committing the DISPATCHED state, the Scheduler publishes a `StepDispatched` event on the Event Bus. The event carries the step identifier and the operation type. The event is a notification, not a data transfer. The Execution Engine, having subscribed to `StepDispatched`, receives the event and initiates its OEDEO cycle for step execution.

**OEDEO flow:**
1. Scheduler Observe: reads `step_status`, `pipeline`, `capability` from State Repository.
2. Scheduler Evaluate: determines dependencies satisfied and resources sufficient.
3. Scheduler Decide: selects the next step for dispatch.
4. Scheduler Execute: writes `step_status` = DISPATCHED for the selected step; publishes `StepDispatched`.
5. Execution Engine Observe: receives `StepDispatched` event; reads `step_status` and `pipeline` from State Repository to obtain full step definition.
6. Execution Engine Evaluate: validates step parameters, resource contract, and execution context.
7. Execution Engine Decide: confirms readiness to execute.
8. Execution Engine Execute: transitions internal state machine to RUNNING; writes `execution_state` = RUNNING.

#### 3.2 Step Completion Signal: Execution Engine → Scheduler

When a step completes successfully, the Execution Engine writes the completed state to the State Repository. It updates `step_status` to COMPLETED for the executed step, writes results to `execution_metrics`, and updates `execution_state` to reflect the pipeline's progress. After the state write is committed, the Execution Engine publishes a `StepCompleted` event on the Event Bus. The event carries the step identifier and the outcome status.

The Scheduler receives the `StepCompleted` event as a subscriber. Upon receipt, the Scheduler initiates its OEDEO cycle: it reads the updated `step_status` and `pipeline` state to determine which step dependencies are now satisfied, evaluates the next steps in the pipeline, and decides whether to dispatch the next step.

**Key property:** The Scheduler does not acknowledge the `StepCompleted` event. The Execution Engine does not wait for a response. The interaction is fire-and-forget from the Execution Engine's perspective and event-driven from the Scheduler's perspective.

#### 3.3 State Observation: Scheduler Observes Execution Engine

Between dispatch events, the Scheduler observes the Execution Engine's state through the `execution_state` and `execution_metrics` state categories. The Scheduler reads these categories during its OEDEO cycle to monitor whether the dispatched step is making progress, whether resource consumption is within bounds, and whether any anomalies are developing. This observation is read-only and non-blocking.

The Scheduler does not intervene during step execution under normal conditions. Intervention occurs only under defined conditions: resource pressure (observed through `capability` state category), user pause request (observed through `workspace_state`), or failure detection (received through `FailureDetected` event).

#### 3.4 Pause/Resume Coordination

Pause and resume are initiated by the user through the Workspace Manager, which writes the pause request to the `workspace_state` category and publishes `ExecutionPaused`. The Execution Engine, having subscribed to `ExecutionPaused`, observes the event, reads the updated workspace state, and transitions its state machine from RUNNING to PAUSED at the next safe pause point. The Execution Engine writes the PAUSED state to `execution_state` and publishes `ExecutionPaused` (confirming the pause).

The Scheduler observes the Execution Engine's PAUSED state through `execution_state` and halts further dispatch decisions. Steps in READY remain READY; steps in QUEUED remain QUEUED. No new steps are dispatched until the Execution Engine transitions back to RUNNING.

Resume follows the reverse path: the user initiates resume through the Workspace Manager, which writes the resume request to `workspace_state` and publishes `ExecutionResumed`. The Execution Engine observes the event, transitions from PAUSED to RUNNING, and publishes `ExecutionResumed`. The Scheduler observes the RUNNING state and resumes dispatch.

#### 3.5 Failure Notification Flow

When the Execution Engine detects a failure during step execution, it freezes the execution state, writes the failure context to `execution_state` (transitioning to FAILED), and publishes a `FailureDetected` event on the Event Bus. The event carries the failure source, type, severity, and contextual information. The Scheduler receives the `FailureDetected` event and marks the failed step's status as FAILED in `step_status`. The Scheduler does not dispatch further steps until the Recovery Manager completes recovery and returns the system to a valid state.

The Scheduler's role during failure is passive: it observes recovery progress through `recovery_status` and resumes dispatch only when the Recovery Manager publishes `RecoveryCompleted` and the Execution Engine transitions back to READY.

---

### 4. Execution Engine (RT-04) ↔ Checkpoint System (RT-05)

The Checkpoint System preserves runtime state at architecturally defined moments. The Execution Engine is both a trigger source for checkpoint creation and a consumer of checkpoint restoration.

#### 4.1 Checkpoint Creation: Execution Engine → Checkpoint System

The Execution Engine initiates checkpoint creation at step boundaries, pause entry, and anomaly-triggered events. The initiation mechanism is not a direct call to the Checkpoint System but a state transition: the Execution Engine transitions its state machine from RUNNING to CHECKPOINTING, writes the CHECKPOINTING state to `execution_state`, and publishes the triggering event (such as `StepCompleted` with a checkpoint flag).

The Checkpoint System, having subscribed to the triggering event, observes the CHECKPOINTING state through `execution_state` and initiates its own OEDEO cycle for checkpoint creation. The Checkpoint System reads all checkpoint-persistent state categories from the State Repository during its PREPARING stage, writes the checkpoint data to persistent storage during SAVING, verifies integrity and consistency during VERIFYING, and adds the checkpoint to the `checkpoint_list` index during COMPLETED.

**Key property:** The Execution Engine does not wait for checkpoint completion. The Checkpoint System operates concurrently with the Execution Engine's transition back to RUNNING (or PAUSED). The CHECKPOINTING state is released as soon as the state capture phase completes, not when the full checkpoint lifecycle finishes.

#### 4.2 Checkpoint Completion Signal: Checkpoint System → Execution Engine

When a checkpoint is successfully created, the Checkpoint System publishes a `CheckpointCreated` event on the Event Bus. The event carries the checkpoint identifier and the step identifier at which the checkpoint was captured. The Execution Engine receives this event and logs the checkpoint reference for potential future restore operations.

If checkpoint creation fails, the Checkpoint System does not publish an event. The Execution Engine detects checkpoint failure through the CHECKPOINTING → RUNNING transition without a corresponding `CheckpointCreated` event within the expected time window. The Execution Engine logs the failed checkpoint and continues execution. The checkpoint is simply not available for future recovery; execution is unaffected.

#### 4.3 Checkpoint Restoration: Execution Engine ← Checkpoint System

Restoration is initiated by the Recovery Manager, not the Execution Engine directly. However, the Execution Engine is the recipient of restored state. When the Recovery Manager selects a checkpoint for restore, it requests the Checkpoint System to load the checkpoint. The Checkpoint System retrieves the checkpoint from persistent storage, verifies its integrity, and writes the restored state to the State Repository's checkpoint-persistent categories.

The Execution Engine observes the state change through its OEDEO cycle. Upon observing that `execution_state` now reflects the restored state (which includes the checkpoint's execution context, step position, and metrics), the Execution Engine transitions from RECOVERING to READY and prepares to resume execution from the restored point.

#### 4.4 Checkpoint Consistency Coordination

The Checkpoint System ensures that every checkpoint captures a consistent cross-section of runtime state. During the PREPARING stage, the Checkpoint System records version numbers of all checkpoint-persistent categories and verifies cross-category consistency. The Execution Engine contributes to this consistency by ensuring that its state machine is in a stable state (CHECKPOINTING) when state capture begins, meaning no execution state writes are in progress.

The Execution Engine guarantees that during the CHECKPOINTING state, no step-level computation occurs. The execution context is frozen. Metrics are not being updated. This freeze window is bounded and short — it covers only the state capture phase, not the full checkpoint write and verify phases. The Checkpoint System guarantees that it reads all categories within this frozen window, achieving cross-category consistency without pausing the entire runtime.

---

### 5. Execution Engine (RT-04) ↔ Recovery Manager (RT-06)

The Recovery Manager is the authority for failure response. The Execution Engine is the primary source of failure detections and the primary consumer of recovery actions.

#### 5.1 Failure Reporting: Execution Engine → Recovery Manager

When the Execution Engine detects a failure during step execution, it freezes execution state and writes the failure context to `execution_state` (transitioning to FAILED). The failure context includes the failure type, severity, the step identifier, the phase within the step where failure occurred, and any diagnostic data captured at the failure moment. After committing the state write, the Execution Engine publishes a `FailureDetected` event on the Event Bus.

The Recovery Manager receives the `FailureDetected` event as a subscriber. It reads the failure context from `execution_state` and the affected step status from `step_status`. It also reads the checkpoint list from `checkpoint_list` and the pipeline structure from `pipeline` to assess the full scope of the failure.

#### 5.2 Recovery Coordination: Recovery Manager → Execution Engine

After assessing the failure, the Recovery Manager selects a recovery strategy: RETRY, RESTORE, RESTORE_ADAPT, FALLBACK_STRATEGY, DEGRADE_CONTINUE, ABANDON_STEP, or ABANDON_PIPELINE. The Recovery Manager writes the selected strategy to `recovery_status` and publishes `RecoveryStarted`.

If the selected strategy involves state restoration, the Recovery Manager coordinates with the Checkpoint System (see Section 7) to load the target checkpoint. The Execution Engine observes the RECOVERING state written to `recovery_status`. During the RECOVERING state, the Execution Engine remains in its FAILED state machine state. It performs no computation. It waits for restored state to appear in the State Repository.

When the restored state is written to the State Repository by the Checkpoint System, the Execution Engine observes the updated `execution_state` during its OEDEO cycle. It validates the restored state for consistency: the step identifier matches the expected recovery target, the execution context is well-formed, and the metrics are internally consistent. Upon validation, the Execution Engine transitions from FAILED to READY and updates `execution_state` accordingly.

#### 5.3 State Restoration: Execution Engine Recovers

The Execution Engine's transition from FAILED to READY is the signal that recovery is complete from the Execution Engine's perspective. The Execution Engine writes the READY state to `execution_state` and awaits the next step dispatch from the Scheduler. The Recovery Manager observes this transition through `execution_state`, confirms that the Execution Engine is in a valid state, writes `recovery_status` = COMPLETED, and publishes `RecoveryCompleted`.

#### 5.4 Recovery Verification Coordination

After the Execution Engine resumes operation from restored state, the Recovery Manager performs a verification observation. It reads `execution_state`, `step_status`, and `execution_metrics` to confirm that the Execution Engine is operating on the correct step, that the step status is consistent with the recovery checkpoint, and that metrics reflect the restored state rather than corrupted pre-failure data. This verification is performed through observation only — the Recovery Manager does not interact with the Execution Engine directly.

If verification fails, the Recovery Manager re-assesses the failure. The failure may have originated from the restored checkpoint (a consistency failure not detected during restore), from the Execution Engine's state machine (an incorrect transition), or from a cascading failure in another subsystem. The Recovery Manager selects an alternative recovery strategy or escalates to ABANDON_PIPELINE.

---

### 6. Execution Engine (RT-04) ↔ Visualization Manager (RT-08)

The Visualization Manager transforms execution state into living visual representations. It is a read-only consumer of execution state that never mutates the state it observes.

#### 6.1 Execution Data Availability: Execution Engine → Visualization Manager

The Execution Engine makes execution data available for visualization by writing it to the State Repository as a normal part of its OEDEO cycle. Every state write to `execution_state`, `execution_metrics`, and `step_status` is implicitly a data publication for the Visualization Manager. The Execution Engine takes no special action to format or prepare data for visualization — it writes state in its canonical form, and the Visualization Manager reads it in that same form.

The Execution Engine also publishes lifecycle events that the Visualization Manager uses as update triggers: `ExecutionStarted`, `StepCompleted`, `ExecutionPaused`, `ExecutionResumed`, `CheckpointLoaded`, and `PipelineCompleted`. These events signal the Visualization Manager to initiate its OEDEO cycle for chart updates.

#### 6.2 State Observation: Visualization Manager → Execution Engine

The Visualization Manager observes execution state by reading `execution_state`, `execution_metrics`, and `step_status` from the State Repository. This observation occurs during the Observe phase of the Visualization Manager's OEDEO cycle. The Visualization Manager defines its own observation frequency, which is independent of the Execution Engine's state write frequency.

The Visualization Manager reads state on two types of triggers: event-driven (upon receiving a lifecycle event from the Event Bus) and timer-driven (at its configured rendering cycle frequency). Event-driven reads are used for high-priority state changes (step completion, pause, resume). Timer-driven reads are used for continuous metrics that change incrementally (progress percentages, loss curves, resource utilization).

#### 6.3 Update Trigger Coordination

The coordination between execution updates and visualization updates follows a strict non-blocking protocol:

1. **Execution Engine** completes a state write to `execution_state` and publishes `StepCompleted`.
2. **Visualization Manager** receives `StepCompleted` event and initiates its OEDEO cycle.
3. **Visualization Manager** reads the updated `execution_state` and `execution_metrics` from State Repository.
4. **Visualization Manager** evaluates whether chart updates are needed (which charts exist, which data has changed, whether the change is significant enough to trigger a visual refresh).
5. **Visualization Manager** writes updated `chart_states` to State Repository (if updates are needed).

The Visualization Manager's OEDEO cycle is independent of the Execution Engine's cycle. The Visualization Manager does not block or delay execution. If the Visualization Manager is still processing a previous update when a new state change occurs, it queues the update for its next cycle rather than interrupting the current cycle.

#### 6.4 Non-Blocking Guarantee Enforcement

The non-blocking guarantee — that visualization never delays or alters execution — is enforced at three levels:

1. **State Repository access control:** The Visualization Manager has read-only access to `execution_state`, `execution_metrics`, and `step_status`. It cannot write to these categories and therefore cannot affect execution state.
2. **Resource governance:** The Visualization Manager operates within a reserved resource budget (default: 5% of total compute and memory). This budget is enforced by the Memory Manager and the Capability Model. The Visualization Manager cannot consume resources needed by the Execution Engine.
3. **OEDEO cycle isolation:** The Visualization Manager's OEDEO cycle runs independently of the Execution Engine's cycle. The Visualization Manager does not produce events that the Execution Engine subscribes to (except `UserInteraction` events, which are handled by the Workspace Manager, not the Execution Engine).

---

### 7. Execution Engine (RT-04) ↔ Runtime Explanation Generator (RT-09)

The Runtime Explanation Generator produces real-time narrative explanations of execution behavior. Like the Visualization Manager, it is a read-only consumer of execution state.

#### 7.1 State Change Trigger: Execution Engine → Runtime Explanation Generator

Every execution state change that the Execution Engine writes to the State Repository is a potential trigger for explanation generation. The Runtime Explanation Generator subscribes to `ExecutionStarted`, `StepCompleted`, `ExecutionPaused`, `ExecutionResumed`, adaptation events, and `CheckpointLoaded`. Upon receiving any of these events, the Runtime Explanation Generator initiates its OEDEO cycle.

During the Observe phase, the Runtime Explanation Generator reads the updated `execution_state`, `execution_metrics`, and the decision log (`decision_log`) to understand what happened and why. It reads the adaptation history if the state change was caused by an adaptation decision.

#### 7.2 Explanation Generation: How Explanations Reference Execution State

The Runtime Explanation Generator writes generated explanations to the `runtime_explanations` state category. Each explanation carries a reference to the execution state version it describes, the step identifier, and the event that triggered generation. The explanation references execution state by version number and timestamp, creating a binding between the narrative and the specific state it describes.

An explanation for a step completion, for example, references the execution state version at the moment of completion, the step's output metrics, and the comparison with expected values or historical baselines. An explanation for a degradation adaptation references the resource pressure level that triggered the adaptation, the adaptation action taken, and the expected impact on execution quality.

#### 7.3 Non-Interference Guarantee

The Runtime Explanation Generator operates under the invariant INV-EX-006: runtime explanations never change execution behavior. This invariant is enforced through:

1. **Read-only access:** The Runtime Explanation Generator has read-only access to `execution_state`, `execution_metrics`, and `step_status`. It writes only to `runtime_explanations`, which no runtime subsystem reads for execution decisions.
2. **No execution-affecting events:** The Runtime Explanation Generator publishes no events that any runtime subsystem subscribes to. If it published an event, it would be logged but no runtime subsystem would react to it.
3. **Resource isolation:** The Runtime Explanation Generator operates within a defined resource budget. Under resource pressure, explanation detail level is reduced before execution quality is affected (following the degradation hierarchy defined in the Explanation Runtime specification).
4. **Asynchronous generation:** Explanation generation is asynchronous with respect to execution. The Execution Engine does not wait for explanations to be generated. If the Runtime Explanation Generator is backlogged, explanations are produced in best-effort order and made available when ready.

---

### 8. Scheduler (RT-02) ↔ Resource Observer (RT-03)

The Resource Observer provides the resource awareness that the Scheduler uses for dispatch decisions. Their interaction is entirely state-mediated.

#### 8.1 Resource Condition Observation: Scheduler ← Resource Observer

The Resource Observer continuously monitors hardware metrics through `cpu_metrics`, `memory_metrics`, `storage_metrics`, and the Capability Model. It evaluates these metrics against pressure thresholds and writes updated capability data to the `capability` state category in the State Repository. When resource conditions change significantly, the Resource Observer publishes a `ResourcePressure` event or the Capability Model publishes `CapabilityUpdated`.

The Scheduler reads the `capability` state category during every OEDEO cycle as part of its dispatch decision. The Scheduler also subscribes to `CapabilityUpdated` and `ResourcePressure` events to trigger immediate re-evaluation of dispatch readiness.

#### 8.2 Scheduling Decisions Under Resource Conditions

When the Scheduler observes a resource condition that affects dispatch, it adjusts its behavior according to defined policies:

- **Normal conditions:** Steps are dispatched in pipeline order with standard resource allocation.
- **Resource pressure detected:** The Scheduler may delay dispatch of resource-intensive steps until conditions improve. It reads the pressure level from `capability` and applies the corresponding dispatch policy: under moderate pressure, resource-light steps are prioritized; under severe pressure, dispatch is paused until the Execution Engine completes its current step and resources are released.
- **Capability updated:** When the Capability Model recalculates budgets (e.g., memory budget reduced due to thermal throttling), the Scheduler re-evaluates all READY steps against the new budgets. Steps whose resource requirements exceed the new budget remain in READY until budgets increase or the Scheduler applies a degradation strategy.

The Scheduler does not communicate its dispatch decisions back to the Resource Observer. The Resource Observer independently detects changes in resource consumption through the hardware monitors and adjusts its assessments accordingly. The feedback loop is indirect: Scheduler dispatches step → Execution Engine executes → resource consumption changes → Resource Observer detects change → capability updated → Scheduler reads new capability.

#### 8.3 Resource State Observation Protocol

The Scheduler observes resource state through the `capability` state category. The observation is performed during the Observe phase of the Scheduler's OEDEO cycle. The Scheduler defines its own observation frequency, which is configurable with a default value aligned to the Resource Observer's update frequency.

The Scheduler also reads hardware metric categories directly (`cpu_metrics`, `memory_metrics`, `storage_metrics`) when it needs finer-grained resource information than the Capability Model's interpreted budgets provide. This direct observation is read-only and is used for diagnostic purposes, not for primary dispatch decisions.

---

### 9. Checkpoint System (RT-05) ↔ Recovery Manager (RT-06)

The Checkpoint System and Recovery Manager form the runtime's fault tolerance backbone. Their interaction is critical for reliable recovery.

#### 9.1 Checkpoint Selection for Restore: Recovery Manager ← Checkpoint System

When the Recovery Manager selects the RESTORE or RESTORE_ADAPT strategy, it must choose a checkpoint to restore from. The Recovery Manager reads the `checkpoint_list` state category to obtain the index of all available checkpoints. For each candidate checkpoint, the Recovery Manager evaluates:

1. **Recency:** The most recent checkpoint before the failure point minimizes re-execution.
2. **Integrity:** The checkpoint must have passed integrity verification at creation time and must not be marked as CORRUPTED.
3. **Consistency:** The checkpoint's cross-category version relationships must satisfy consistency invariants.
4. **Recovery suitability:** The checkpoint must capture state at a point from which the selected recovery strategy can succeed. For RESTORE, any valid checkpoint is suitable. For RESTORE_ADAPT, the checkpoint must predate the failure condition (to allow parameter adjustment before re-execution).

The Recovery Manager selects the checkpoint with the highest recency that satisfies all criteria. It records the selected checkpoint identifier in `recovery_status` and proceeds to request restoration.

#### 9.2 Checkpoint Restoration: Recovery Manager → Checkpoint System

The Recovery Manager does not access checkpoint storage directly. Instead, it requests restoration through the Checkpoint System by writing the restore request to a dedicated communication channel. The Recovery Manager writes the target checkpoint identifier and the requesting subsystem identifier to a well-known location in the State Repository that the Checkpoint System observes.

The Checkpoint System, having observed the restore request, retrieves the target checkpoint from persistent storage, verifies its integrity (checksum and consistency), and writes the restored state categories to the State Repository. The Checkpoint System publishes `CheckpointLoaded` upon successful restore. If the checkpoint fails integrity verification, the Checkpoint System marks it as CORRUPTED in `checkpoint_list` and does not write the restored state. The Recovery Manager detects the absence of restored state through its OEDEO cycle and falls back to the next candidate checkpoint.

#### 9.3 Checkpoint Integrity Verification During Recovery

Before restoring from a checkpoint, the Checkpoint System performs integrity verification that is independent of the verification performed at creation time. This verification includes:

1. **Checksum re-computation:** The checkpoint data is read from persistent storage, and its checksum is computed. The computed checksum is compared against the checksum stored in the checkpoint index entry.
2. **Cross-category consistency re-evaluation:** The version relationships between categories in the checkpoint are re-evaluated. A checkpoint that was consistent at creation time may have been affected by concurrent category writes if the checkpoint spans storage boundaries.
3. **Schema validation:** Each state category in the checkpoint is validated against its expected schema. Fields that were added, removed, or modified by an architectural revision would be detected here.

If verification fails, the checkpoint is not restored. The Checkpoint System marks the checkpoint as CORRUPTED. The Recovery Manager receives no restored state, detects the absence through timeout or direct observation, and selects an alternative checkpoint. If no valid checkpoint exists, the failure escalates to ABANDON_PIPELINE.

---

### 10. Visualization Manager (RT-08) ↔ Chart Narrative Generator (RT-10)

The Chart Narrative Generator produces textual annotations for visualizations. It is a read-only consumer of chart state, operating as a delegated concern within the visualization lifecycle.

#### 10.1 Chart Update Trigger: Visualization Manager → Chart Narrative Generator

When the Visualization Manager completes a chart update — writing new `chart_states` to the State Repository — it may publish a `ChartUpdated` event on the Event Bus. The event carries the chart identifier and the update type (new chart, data append, data replacement, visual property change, or chart destruction).

The Chart Narrative Generator subscribes to `ChartUpdated` and `ChartCreated` events. Upon receiving an event, the Chart Narrative Generator initiates its OEDEO cycle. During the Observe phase, it reads the updated `chart_states` for the affected chart, including the chart type, data series, annotations, and metadata. It also reads the associated execution context from `execution_state` and `execution_metrics` to understand what the chart represents.

#### 10.2 Narrative Generation: How Narratives Reference Chart State

The Chart Narrative Generator writes generated narratives to the `chart_narratives` state category. Each narrative carries a reference to the chart identifier, the chart state version it describes, and the update type that triggered generation. The narrative is bound to a specific chart state version, ensuring that the narrative describes exactly the chart state the user sees.

A narrative for a training loss chart update, for example, references the current loss value, the rate of change since the last update, the comparison with the validation loss, and the progress relative to the convergence criterion. The narrative does not reference execution state directly — it references the chart state, which itself is derived from execution state. This indirection ensures that narratives remain consistent with what is displayed.

#### 10.3 Non-Blocking Synchronization

The Chart Narrative Generator operates under invariant INV-EX-007: chart narratives never change visualization data. The synchronization between chart updates and narrative generation follows the same non-blocking protocol as the Execution Engine-Visualization Manager interaction:

1. The Visualization Manager writes chart state and publishes an event.
2. The Chart Narrative Generator receives the event and generates a narrative asynchronously.
3. The Chart Narrative Generator writes the narrative to `chart_narratives`. This write does not trigger any runtime subsystem reaction — it is consumed only by the User Layer's Chart Narrative Renderer.
4. The Visualization Manager does not wait for narratives. If the Chart Narrative Generator is backlogged, narratives are produced in best-effort order and made available when ready. The user may see a chart update without an accompanying narrative if the narrative is still being generated.

The resource budget for narrative generation is separate from the visualization budget. Under resource pressure, narrative detail is reduced (shorter annotations, omitted comparisons) before chart update frequency is reduced. This degradation hierarchy ensures that the user always sees current visualizations, even if narrative quality is temporarily reduced.

---

### 11. Knowledge Engine (KE-01 through KE-07) ↔ Runtime Layer (Boundary)

The boundary between the Knowledge Layer and the Runtime Layer is one of the most architecturally significant interfaces in the ALR. It separates planning from execution, recommendation from operation, and explanation from computation.

#### 11.1 Information Crossing the Knowledge-to-Runtime Boundary

The following information crosses from the Knowledge Layer to the Runtime Layer:

| Information | Source (KE Subsystem) | Destination (RT Subsystem) | Mechanism |
|-------------|----------------------|---------------------------|-----------|
| Selected strategy | KE Coordinator → `ranked_strategies` | Pipeline Planner (RT-01) reads `ranked_strategies` | State Repository read |
| Dataset profile | Profiler (KE-02) → `dataset_profile` | Pipeline Planner reads `dataset_profile` | State Repository read |
| Pre-execution explanations | Knowledge Exp. Gen. (KE-06) → `pre_execution_explanations` | User Layer (UL-03) reads explanations; Runtime Layer does not consume | State Repository read (Runtime does not consume) |

The following information crosses from the Runtime Layer to the Knowledge Layer:

| Information | Source (RT Subsystem) | Destination (KE Subsystem) | Mechanism |
|-------------|----------------------|---------------------------|-----------|
| Execution results (metrics) | Execution Engine (RT-04) → `execution_metrics` | KE Coordinator (KE-01) reads for post-execution refinement | State Repository read |
| User decisions and feedback | Workspace Manager (UL-07) → `user_session`, `workspace_state` | KE Coordinator reads for strategy refinement | State Repository read (Runtime mediates) |
| Checkpoint-restored execution context | Checkpoint System → State Repository → KE (if needed) | KE reads restored goal and context | State Repository read |

#### 11.2 Pre-Execution Explanations to Runtime

The Knowledge Explanation Generator writes pre-execution explanations to the `pre_execution_explanations` state category before the Runtime Layer becomes active. These explanations are consumed by the User Layer's Knowledge Explanation Renderer (UL-03), not by any runtime subsystem. The Runtime Layer does not read, process, or depend on pre-execution explanations. The boundary is strictly maintained: knowledge artifacts inform the user, not the runtime.

The pre-execution explanations are written during the Strategy Selection phase, which precedes the Execution phase. By the time the Runtime Layer begins execution, the explanations are already committed to the State Repository and are immutable for the duration of the session.

#### 11.3 Runtime State Observation by Knowledge Engine

The Knowledge Engine observes runtime state exclusively through the State Repository. It reads the following state categories during the post-execution refinement cycle:

- `execution_metrics` — to understand what happened during execution.
- `step_status` — to understand which steps completed successfully, which failed, and which were skipped.
- `runtime_explanations` — to understand the runtime's own explanation of its behavior.
- `user_session` and `workspace_state` — to understand user decisions during execution.
- `decision_log` — to understand every decision made by every runtime subsystem.

The Knowledge Engine reads these categories through its OEDEO cycle's Observe phase. It subscribes to `PipelineCompleted` to trigger the post-execution refinement cycle. When it receives the event, it reads all relevant runtime state categories and evaluates whether strategy refinement is warranted.

#### 11.4 What Knowledge Engine Must NOT Observe

The Knowledge Engine must not observe execution internals that would compromise the separation of concerns between planning and execution. Specifically, the Knowledge Engine must not read:

- **Live execution state (`execution_state` during RUNNING):** The Knowledge Engine must not observe the Execution Engine's internal state machine transitions during active execution. It may read `execution_state` only after `PipelineCompleted` is published.
- **Memory allocation state (`memory_allocation`):** Memory management is a runtime concern. The Knowledge Engine has no legitimate need to observe memory allocation decisions.
- **Checkpoint data (`checkpoint_list` contents beyond availability):** The Knowledge Engine may read the checkpoint count for diagnostic purposes but must not inspect checkpoint content.
- **Resource metrics (`cpu_metrics`, `memory_metrics`, `storage_metrics`):** Resource observation is a runtime concern. The Knowledge Engine uses the Capability Model's interpreted budgets, not raw metrics.
- **Event Bus events during execution:** The Knowledge Engine subscribes to lifecycle events that mark phase boundaries (`PipelineCompleted`, `StrategySelected`) but must not subscribe to execution-internal events (`StepCompleted`, `ExecutionPaused`, `FailureDetected`).

These observation restrictions are enforced by the State Repository's access control mechanism. Any violation is logged as an architectural boundary violation.

---

### 12. Workspace Manager (UL-07) ↔ Runtime Layer (Boundary)

The Workspace Manager is the user's interface to the runtime. It translates user actions into state changes that the runtime observes, and it reflects runtime state for the user to see.

#### 12.1 Workspace Phase Changes Affecting Runtime

The Workspace Manager writes workspace phase transitions to the `workspace_state` state category. The following phase changes affect runtime behavior:

| Workspace Phase Change | Effect on Runtime | Mechanism |
|------------------------|-------------------|-----------|
| PROFILING → STRATEGY_SELECT | Pipeline Planner observes `StrategySelected` from Goal Interface | Event: `StrategySelected` |
| STRATEGY_SELECT → EXECUTION | Scheduler observes `PipelineGenerated` from Pipeline Planner | Event: `PipelineGenerated` |
| EXECUTION → PAUSED | Execution Engine observes `ExecutionPaused` | Event: `ExecutionPaused` |
| PAUSED → EXECUTION | Execution Engine observes `ExecutionResumed` | Event: `ExecutionResumed` |
| EXECUTION → REFLECTION | All runtime subsystems observe `PipelineCompleted` | Event: `PipelineCompleted` |
| Any phase → CANCELLED | Execution Engine, Scheduler observe `UserCancelled` | Event: `UserCancelled` |

The Workspace Manager does not issue commands to the runtime. It writes state and publishes events. The runtime subsystems observe these state changes and events through their OEDEO cycles and respond according to their own decision logic.

#### 12.2 Runtime State Reflected in Workspace Views

The Workspace Manager reads the following runtime state categories to construct workspace views:

- `execution_state` — to display the current execution phase (running, paused, completed, failed, recovering).
- `step_status` — to display the progress of each pipeline step.
- `execution_metrics` — to display quantitative progress indicators.
- `runtime_explanations` — to display generated explanations.
- `chart_states` and `chart_narratives` — to display living charts and their annotations.
- `checkpoint_list` — to display checkpoint availability and restore points.
- `recovery_status` — to display recovery progress during failure handling.
- `pipeline` — to display the pipeline structure and step sequence.

The Workspace Manager reads these categories during its OEDEO cycle. It refreshes workspace views on each state change it detects. The Workspace Manager does not poll at a fixed frequency for runtime state — it relies primarily on event-driven observation, with timer-driven observation as a fallback for state changes that may not produce events.

#### 12.3 User Action → Runtime Action Flow (Through State Repository)

The complete flow from user action to runtime action follows a strict state-mediated path:

1. **User performs an action** through the User Layer (clicking a button, entering a goal, pausing execution).
2. **Workspace Manager writes the action** to the appropriate state category (`workspace_state`, `current_goal`, `user_session`, `user_preferences`).
3. **Workspace Manager publishes an event** on the Event Bus (`GoalDefined`, `StrategySelected`, `ExecutionPaused`, `ExecutionResumed`, `UserCancelled`, `WorkspaceStateChanged`, `PreferencesUpdated`).
4. **Runtime subsystem observes the event** through its Event Bus subscription.
5. **Runtime subsystem reads the updated state** from the State Repository during its OEDEO cycle's Observe phase.
6. **Runtime subsystem evaluates, decides, and executes** its response according to its own decision logic.
7. **Runtime subsystem writes response state** to its owned state categories and publishes response events.
8. **Workspace Manager observes the response** through state observation and updates workspace views for the user.

The user action → runtime action flow is unidirectional from the Workspace Manager's perspective. The Workspace Manager initiates actions; the runtime responds. The Workspace Manager never reads runtime state to determine what actions to initiate — it responds to user input, not to runtime conditions (with the exception of displaying error state and recovery progress, which inform the user but do not trigger automatic actions).

---

### 13. State Repository ↔ All Runtime Subsystems (Cross-Cutting)

The State Repository is the central state storage mechanism for the entire runtime. Every subsystem writes to it, reads from it, and depends on its guarantees.

#### 13.1 Read Protocol (Observation)

Every subsystem reads state from the State Repository during the Observe phase of its OEDEO cycle. The read protocol is:

1. **Category identification:** The subsystem identifies the state category it needs to read (e.g., `execution_state`, `capability`, `step_status`).
2. **Version awareness:** The subsystem records the version number of the last read for each category. On the next read, it may request only the state if the version has changed (optimized read) or read the full state regardless (full read).
3. **Non-blocking guarantee:** The read operation has a configurable timeout. If the read does not complete within the timeout, the subsystem treats the read as failed and applies its configured fallback (retry, skip cycle, use stale state).
4. **Idempotency:** Reading the same state category at the same version produces the same result every time. This property holds because state is append-only — old versions are never modified.
5. **No side effects:** A read does not modify any state, trigger any event, or produce any observable effect beyond the data returned to the reading subsystem.

**Observation rules:**
- Any subsystem may read any state category. There are no read restrictions (except the architectural convention that the Knowledge Engine must not read execution internals during active execution).
- A subsystem must not read a category it wrote in the same OEDEO cycle. This prevents feedback loops.
- A subsystem defines its own observation frequency. No global clock determines when reads occur.
- Observation must respect resource budgets. Subsystems implement backoff under resource pressure.

#### 13.2 Write Protocol (One Primary Writer)

Every state category has exactly one primary writer. The write protocol is:

1. **Ownership verification:** The subsystem confirms that it is the designated primary writer for the category it intends to write. This verification is performed against the state ownership matrix defined in STATE_FLOW.md.
2. **Version increment:** The subsystem writes the new state with a version number that is exactly one greater than the current version of the category. The State Repository rejects writes with incorrect version numbers.
3. **Atomic write:** The write is atomic within the category — either all fields of the category are updated, or none are. No observer ever sees a partially written state.
4. **Append-only semantics:** The write creates a new version of the state. Previous versions are preserved. Old versions are never destroyed (except under TTL-based eviction for ephemeral categories).
5. **No cross-category transactions:** A subsystem that writes to multiple categories does so in separate atomic writes. There is no transactional guarantee across categories. Subsystems that read multiple categories must handle eventually consistent reads.

**Write rules:**
- Only the designated primary writer may write to a category. Unauthorized write attempts are rejected.
- A subsystem must not read a category it wrote until the next OEDEO cycle.
- Writes are synchronous from the writing subsystem's perspective — the subsystem waits for confirmation that the write was committed.
- Writes are bounded in duration. If a write exceeds the configured timeout, the subsystem treats it as failed.

#### 13.3 Consistency Guarantees

The State Repository provides the following consistency guarantees:

| Guarantee | Scope | Description |
|-----------|-------|-------------|
| **Write atomicity** | Per category | A write to a category either fully succeeds or fully fails. No partial writes are observable. |
| **Monotonic versioning** | Per category | Version numbers never go backward. Each write increments the version by exactly one. |
| **Eventually consistent reads** | Across categories | A subsystem reading multiple categories may observe different versions if the writes were not simultaneous. The subsystem must handle this case. |
| **No stale reads on owned categories** | Per category (writer) | A subsystem that wrote a category in a prior OEDEO cycle reads the latest version in the current cycle. |
| **TTL consistency** | Ephemeral categories | Ephemeral categories have consistent TTL-based eviction. All entries older than the TTL window are evicted atomically. |

#### 13.4 Version Monotonicity Enforcement

Version monotonicity is the guarantee that state category version numbers form a strictly increasing sequence with no gaps and no reversals. The State Repository enforces this by:

1. **Rejecting out-of-order writes:** If a subsystem submits a write with version number N but the current version is M (where M > N), the write is rejected. The subsystem must re-read the current version and re-attempt the write with version M+1.
2. **Non-deletable version history:** Versions are never deleted. The complete version history is preserved (subject to TTL for ephemeral categories) to enable audit trail, time-travel debugging, and checkpoint comparison.
3. **Version gap detection:** If a subsystem reads a category at version N and later reads at version N+2 but never at N+1, the subsystem can detect that a version was skipped (due to TTL eviction or concurrent writes from the same subsystem) and handle the gap appropriately.

Version monotonicity is the foundation of the runtime's ability to detect state changes, order events, and verify checkpoint consistency. Without monotonic versioning, the Event Bus's lack of ordering guarantees would make it impossible to determine the sequence of state changes.

---

### 14. Event Bus ↔ All Runtime Subsystems (Cross-Cutting)

The Event Bus provides timely notifications of state changes. It complements the State Repository by providing push-based notification, reducing the need for polling.

#### 14.1 Publish Protocol

Every subsystem that publishes events follows this protocol:

1. **Event type selection:** The subsystem identifies the event type from the event catalog defined in EVENT_MODEL.md. Each event type has exactly one designated publisher.
2. **Event construction:** The subsystem constructs the event with: a unique event identifier, the event type, the subsystem identifier as source, the current UTC timestamp, a monotonic sequence number from the publisher, a TTL value, and a minimal payload containing identifiers only (no state data).
3. **State write first:** The subsystem writes the updated state to the State Repository before publishing the event. This ordering ensures that subscribers who read the State Repository upon receiving the event observe the latest state.
4. **Event publication:** The subsystem publishes the event on the Event Bus. Publication is asynchronous and non-blocking from the publisher's perspective.
5. **No acknowledgment:** The publisher does not wait for acknowledgment from subscribers. The publisher does not track delivery status.

**Publish rules:**
- Each event type has exactly one designated publisher. No other subsystem may publish that event type.
- Events carry identifiers, not payloads. The payload is limited to 256 bytes and contains only identifiers and minimal context.
- Events are published after the corresponding state write is committed. This ordering is critical for consistency.
- Events have TTL. Expired events are dropped by the Event Bus.

#### 14.2 Subscribe Protocol

Subsystems subscribe to event types that are relevant to their responsibilities. The subscription protocol is:

1. **Subscription declaration:** At initialization, the subsystem declares the event types it subscribes to. The subscription is registered with the Event Bus.
2. **Event receipt:** The Event Bus delivers events to the subscriber. Delivery is best-effort and at-most-once. The subscriber may not receive every event.
3. **State verification:** Upon receiving an event, the subscriber reads the corresponding state from the State Repository. The subscriber does not trust the event payload as authoritative — the State Repository is the source of truth.
4. **Version check:** The subscriber compares the event's version reference against its current state version. If the event's version is older than the subscriber's current state, the event is ignored (suppressed propagation).
5. **OEDEO initiation:** If the event indicates a relevant state change, the subscriber initiates an OEDEO cycle to process the change.

**Subscribe rules:**
- Any subsystem may subscribe to any event type. There are no subscription restrictions.
- Subscribers must not produce side effects from events without consulting the State Repository. Events are notifications, not commands.
- Subscribers handle out-of-order events using version numbers from the State Repository.
- Subscribers define their own event processing frequency. High-frequency events may be batched or throttled.

#### 14.3 Delivery Guarantees

The Event Bus provides the following delivery guarantees:

| Guarantee | Description |
|-----------|-------------|
| **Best-effort delivery** | Events are delivered if possible but may be lost. The Event Bus does not guarantee delivery. |
| **At-most-once delivery** | An event is delivered at most once. It may be delivered zero times (lost) or one time, but never more than once. |
| **No ordering guarantees** | Events from different publishers may arrive in any order. Events from the same publisher maintain source order but may be interleaved with events from other publishers. |
| **TTL enforcement** | Events whose TTL has expired are dropped and not delivered to any subscriber. |
| **No delivery confirmation** | Publishers do not receive confirmation that an event was delivered. |

These guarantees are deliberately weak. The system is designed to function correctly even without reliable event delivery. The State Repository provides the authoritative state; events provide opportunistic notification. A subsystem that misses an event will detect the state change on its next scheduled OEDEO cycle.

#### 14.4 Event Ordering

The Event Bus does not guarantee total order across events. Subsystems manage ordering through:

1. **Version comparison:** Every event carries a reference to the state category version that triggered it. Subscribers compare versions to determine the correct order of events.
2. **Source ordering:** Events from the same publisher are delivered in the order they were published. This provides at least partial ordering for related events.
3. **Idempotent processing:** Subscribers design their event processing to be idempotent — processing the same event twice produces the same outcome as processing it once.
4. **State convergence:** Because the State Repository maintains monotonic versioning, the system state converges to the correct value regardless of event order. Event order affects only the timing of subsystem reactions, not the final state.

---

### 15. Interaction Quality Guarantees

Every interaction between runtime subsystems is governed by a set of quality guarantees that define the minimum acceptable behavior. These guarantees are derived from the runtime invariants defined in RUNTIME_INVARIANTS.md and the quality attributes defined in RUNTIME_QUALITY_MODEL.md.

#### 15.1 Every Interaction Is Observable

There is no hidden interaction between runtime subsystems. Every state write, every event publication, and every observation is recorded in a manner that can be inspected by authorized observers.

| Interaction Type | Observable Through |
|------------------|-------------------|
| State write | State Repository (version history) |
| Event publication | Event Bus (logged delivery attempts) |
| State observation | Decision log (subsystem records what it observed) |
| OEDEO cycle | Decision log (subsystem records each phase) |

Observability enables debugging, auditing, replay analysis, and educational transparency. A user or auditor can reconstruct the complete interaction history of any execution session.

#### 15.2 Every Interaction Follows OEDEO

No interaction occurs outside the OEDEO cycle. Every state write is the Execute phase of an OEDEO cycle. Every event publication is part of an Execute phase. Every state observation is part of an Observe phase. This property ensures that:

- Every interaction has a defined context: the subsystem, the cycle, the input state, the evaluation, the decision rationale, and the output state.
- Every interaction is bounded: the cycle has defined phases with timeout guarantees.
- Every interaction is deterministic: given identical input state and identical rules, the same interaction produces the same outcome.

#### 15.3 No Direct Calls Between Any Runtime Subsystems

All runtime subsystem interactions are mediated through the State Repository, the Event Bus, or Observation. The no-direct-calls invariant is absolute. A direct call includes:

- Function or method invocation across subsystem boundaries.
- Shared memory or direct memory access between subsystems.
- Remote procedure calls or inter-process communication channels.
- File-based communication where one subsystem writes and another reads in an ad-hoc manner without using the State Repository.
- Any form of synchronous blocking communication between subsystems.

The State Repository, Event Bus, and Observation are the only permitted interaction mechanisms. This invariant is enforced by the Runtime Kernel and is auditable through the system's interaction log.

#### 15.4 Interactions Are Bounded in Duration

Every interaction has a defined maximum duration. Bounds are set at levels that prevent any single interaction from stalling the runtime while accommodating the expected operation time.

| Interaction | Bound | Exceeded Behavior |
|-------------|-------|-------------------|
| State Repository read | Configurable per subsystem (default: 100ms) | Subsystem treats as failed; may retry or skip cycle |
| State Repository write | Configurable per writer (default: 200ms) | Writer treats as failed; may retry or escalate |
| Event publication | 10ms | Publisher does not wait; publication is asynchronous |
| Event delivery | TTL-based (default: 5s) | Event is dropped; subscriber detects via OEDEO cycle |
| OEDEO cycle | Configurable per subsystem (default: 1s) | Cycle is aborted; subsystem handles abort |

#### 15.5 Interaction Failures Are Detectable

Every interaction failure produces a detectable signal. No failure is silent. The failure detection mechanisms are:

| Failure Type | Detection Mechanism | Detected By |
|--------------|---------------------|-------------|
| State read timeout | Timer expires before read completes | Reading subsystem |
| State write failure | Write returns error or times out | Writing subsystem |
| Event not delivered | Missing expected state change on next OEDEO cycle | Subscribing subsystem |
| Event delivery after TTL | Event dropped; detected by absence | Subscribing subsystem |
| Inconsistent state read | Version mismatch across categories | Reading subsystem |
| Checkpoint integrity failure | Checksum mismatch | Checkpoint System |

When a failure is detected, the detecting subsystem logs the failure, updates the `decision_log`, and applies its configured failure response (retry, fallback, escalate to Recovery Manager, or degrade).

---

### 16. Relationship with Runtime Documents

This document is part of the runtime specification series. It does not exist in isolation — it references, extends, and is constrained by every other runtime document.

#### 16.1 Runtime Document Catalog

The following seventeen runtime documents, plus four cross-cutting specification documents, together define the complete runtime architecture. RUNTIME_INTERACTION.md specifies how the subsystems defined in these documents interact at runtime.

**Runtime subsystem documents (ten documents, one per RT subsystem):**

| Document | Subsystem | Role in Interaction Model |
|----------|-----------|--------------------------|
| PIPELINE_RUNTIME.md | RT-01 Pipeline Planner | Defines pipeline structure consumed by Scheduler and Execution Engine |
| SCHEDULER_MODEL.md | RT-02 Scheduler | Defines dispatch decisions referenced in Scheduler↔Execution Engine interaction |
| RESOURCE_MODEL.md | RT-03 Resource Observer | Defines resource observation consumed by Scheduler and Memory Manager |
| EXECUTION_ENGINE.md | RT-04 Execution Engine | Defines execution state machine central to all EE interactions |
| CHECKPOINT_MODEL.md | RT-05 Checkpoint System | Defines checkpoint lifecycle central to EE↔CKPT and CKPT↔RM interactions |
| RECOVERY_MODEL.md | RT-06 Recovery Manager | Defines recovery taxonomy and lifecycle central to EE↔RM and CKPT↔RM interactions |
| MEMORY_MODEL.md | RT-07 Memory Manager | Defines memory governance; referenced in resource-aware interactions |
| VISUALIZATION_RUNTIME.md | RT-08 Visualization Manager | Defines visualization lifecycle central to EE↔VZ and VZↆCN interactions |
| EXPLANATION_RUNTIME.md | RT-09 Runtime Exp. Gen. | Defines explanation lifecycle central to EE↔EX interaction |
| (VISUALIZATION_RUNTIME.md covers RT-10) | RT-10 Chart Narrative Gen. | Chart narrative lifecycle central to VZↆCN interaction |

**Runtime cross-cutting documents:**

| Document | Role in Interaction Model |
|----------|--------------------------|
| RUNTIME_KERNEL.md | Defines the runtime kernel that enforces interaction rules and invariants |
| OEDEO_RUNTIME.md | Defines the OEDEO cycle that governs every interaction |
| STATE_MACHINE.md | Defines state machines for all runtime subsystems |
| RUNTIME_INVARIANTS.md | Defines architectural invariants that constrain all interactions |
| RUNTIME_QUALITY_MODEL.md | Defines quality attributes observed in interaction behavior |
| EXECUTION_LIFECYCLE.md | Defines the execution lifecycle within which interactions occur |
| SYSTEM_FLOW.md | Defines system-level flows that compose subsystem interactions |

**Architecture and communication documents:**

| Document | Role in Interaction Model |
|----------|--------------------------|
| SUBSYSTEM_INTERACTION.md | Defines overall subsystem interaction model for all four layers; RUNTIME_INTERACTION.md extends the runtime-specific portions |
| REFINEMENT_05_RUNTIME_COMMUNICATION.md | Defines communication rules (State Repository, Event Bus, Observation) that this document operationalizes |
| STATE_FLOW.md | Defines state categories, ownership, and mutation rules that this document references |
| EVENT_MODEL.md | Defines event types, ownership, and propagation that this document references |

#### 16.2 Document Hierarchy

The relationship between this document and the reference documents is hierarchical:

```
ARCHITECTURE.md (system architecture)
├── SUBSYSTEM_INTERACTION.md (all subsystem interactions)
│   └── RUNTIME_INTERACTION.md (runtime-specific interactions) ◄── THIS DOCUMENT
├── REFINEMENT_05_RUNTIME_COMMUNICATION.md (communication rules)
│   └── (this document operationalizes these rules for runtime)
├── STATE_FLOW.md (state categories and ownership)
│   └── (this document references specific categories for each interaction)
├── EVENT_MODEL.md (event catalog and propagation)
│   └── (this document references specific events for each interaction)
└── Individual subsystem documents (RT-01 through RT-10)
    └── (this document references subsystem-specific state machines, lifecycles)
```

#### 16.3 How This Document Extends SUBSYSTEM_INTERACTION.md

SUBSYSTEM_INTERACTION.md defines the complete interaction model for all 31 subsystems across all four layers. It specifies inputs, outputs, responsibilities, dependencies, observed events, produced events, and state ownership for each subsystem. RUNTIME_INTERACTION.md extends this by specifying the dynamic interaction behavior between runtime subsystems — the precise sequence of state writes, event publications, observations, and OEDEO cycles that constitute each interaction. Where SUBSYSTEM_INTERACTION.md defines what interactions exist, RUNTIME_INTERACTION.md defines how those interactions proceed at runtime.

#### 16.4 How This Document Implements REFINEMENT_05_RUNTIME_COMMUNICATION.md

REFINEMENT_05_RUNTIME_COMMUNICATION.md defines the three communication mechanisms (State Repository, Event Bus, Observation) and their rules. RUNTIME_INTERACTION.md implements these rules by specifying, for each interaction pair, which mechanism is used, in what sequence, with what guarantees, and under what failure conditions. Every interaction in this document conforms to the read/write responsibility matrix, the one-primary-writer rule, the event-as-notification principle, and the observation strategies defined in the refinement document.

#### 16.5 References to STATE_FLOW.md

Every state category referenced in this document is defined in STATE_FLOW.md. The ownership rules, mutation rules, versioning semantics, and persistence scopes specified in STATE_FLOW.md apply to every state interaction in this document. When this document specifies that subsystem A writes to a state category and subsystem B reads it, the write and read semantics are those defined in STATE_FLOW.md Section 6 (State Mutation Rules).

#### 16.6 References to EVENT_MODEL.md

Every event referenced in this document is defined in EVENT_MODEL.md. The event schema, payload size limits, TTL rules, propagation patterns, and frequency budgets specified in EVENT_MODEL.md apply to every event interaction in this document. When this document specifies that subsystem A publishes an event and subsystem B subscribes to it, the delivery guarantees and ordering semantics are those defined in EVENT_MODEL.md Section 8 (Event Ordering and Guarantees).

---

### 17. Summary of Interaction Paths

The following table provides a quick-reference summary of every runtime interaction path specified in this document.

| Interaction | Primary Mechanism | Secondary Mechanism | Direction |
|-------------|-------------------|---------------------|-----------|
| Scheduler dispatches step to EE | State Repository (`step_status` = DISPATCHED) | Event Bus (`StepDispatched`) | Scheduler → EE |
| EE signals step completion | State Repository (`step_status` = COMPLETED) | Event Bus (`StepCompleted`) | EE → Scheduler |
| Scheduler observes EE state | State Repository (`execution_state`, `execution_metrics`) | Observation (OEDEO Observe) | Scheduler ← EE |
| Pause/resume coordination | State Repository (`workspace_state`, `execution_state`) | Event Bus (`ExecutionPaused`, `ExecutionResumed`) | Workspace Mgr → EE → Scheduler |
| Failure notification | State Repository (`execution_state` = FAILED) | Event Bus (`FailureDetected`) | EE → Recovery Mgr |
| EE triggers checkpoint | State Repository (`execution_state` = CHECKPOINTING) | Event Bus (`StepCompleted` with checkpoint flag) | EE → Checkpoint System |
| Checkpoint completion signal | Checkpoint System writes to `checkpoint_list` | Event Bus (`CheckpointCreated`) | Checkpoint System → EE |
| EE restores from checkpoint | State Repository (restored categories written) | Event Bus (`CheckpointLoaded`) | Checkpoint System → EE |
| Failure reporting and recovery | State Repository (`recovery_status`) | Event Bus (`RecoveryStarted`, `RecoveryCompleted`) | EE ↔ Recovery Mgr |
| EE data for visualization | State Repository (`execution_state`, `execution_metrics`) | Observation | EE → Viz Mgr (read-only) |
| Viz Manager observes EE | State Repository (all execution categories) | Observation (OEDEO Observe) | Viz Mgr ← EE |
| Chart update triggers narrative | State Repository (`chart_states` updated) | Event Bus (`ChartUpdated`) | Viz Mgr → Chart Narrative |
| Scheduler observes resources | State Repository (`capability`) | Event Bus (`CapabilityUpdated`, `ResourcePressure`) | Scheduler ← Resource Obs. |
| Recovery selects checkpoint | State Repository (`checkpoint_list`) | Observation | Recovery Mgr ← Checkpoint System |
| KE observes runtime | State Repository (post-execution categories) | Observation (OEDEO Observe) | KE ← Runtime |
| Workspace Mgr affects runtime | State Repository (`workspace_state`) | Event Bus (lifecycle events) | Workspace Mgr → Runtime |
| All subsystems read state | State Repository (Observe phase) | Observation | Subsystem ← State Repo |
| All subsystems write state | State Repository (Execute phase) | (Ownership-verified write) | Subsystem → State Repo |
| All subsystems publish events | Event Bus (Execute phase) | (After state write) | Subsystem → Event Bus |
| All subsystems receive events | Event Bus (trigger for Observe phase) | (Subscription) | Subsystem ← Event Bus |

---

### 18. Invariant Cross-Reference

Every interaction in this document is constrained by runtime invariants from RUNTIME_INVARIANTS.md. The following table maps the most critical invariants to the interactions they govern.

| Invariant | Description | Interactions Governed |
|-----------|-------------|----------------------|
| INV-ST-004 | State versions are monotonic | All State Repository read/write interactions |
| INV-ST-005 | State writes are atomic per category | All State Repository write interactions |
| INV-CO-001 | No direct calls between subsystems | All interactions (enforcement mechanism) |
| INV-CO-002 | Events carry identifiers, not payloads | All Event Bus interactions |
| INV-CO-003 | Observation is non-blocking | All Observation interactions |
| INV-CK-004 | Checkpoint creation is non-blocking | EE ↔ Checkpoint System interaction |
| INV-EX-006 | Runtime explanations never change execution behavior | EE ↔ Runtime Exp. Gen. interaction |
| INV-EX-007 | Chart narratives never change visualization data | Viz Mgr ↔ Chart Narrative interaction |
| INV-RS-001 | Resource observation does not perturb resources | Scheduler ↔ Resource Observer interaction |
| INV-RS-002 | Resource exhaustion does not cause data loss | Recovery Manager ↔ all failure interactions |

---

*End of RUNTIME_INTERACTION.md — Runtime Subsystem Interaction Specification for Autonomous Learning Runtime v1.0.*
