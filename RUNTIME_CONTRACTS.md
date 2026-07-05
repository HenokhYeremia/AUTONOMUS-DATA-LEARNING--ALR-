# RUNTIME CONTRACTS
## Formal Inter-Subsystem Guarantees — Autonomous Learning Runtime Blueprint v1.0

**Document classification:** Runtime Specification
**Architecture status:** FROZEN — SAS v1.0
**Blueprint status:** APPROVED — SBRC v1.0
**Runtime document series:** RUNTIME_CONTRACTS.md
**Writing style:** Professional Runtime Specification
**Communication paradigm:** State Repository, Event Bus, Observation only — no direct calls

---

## 1. Purpose

The Autonomous Learning Runtime (ALR) is composed of multiple autonomous subsystems that operate concurrently under the OEDEO lifecycle, communicating exclusively through the State Repository, Event Bus, and Observation mechanisms. In this architecture, deterministic, auditable behavior cannot be achieved through trust alone. Each subsystem must know precisely what it can rely on from every other subsystem and what it must provide in return. Formal contracts between runtime subsystems serve this foundational need.

Runtime contracts are necessary for five architecturally significant reasons:

**Elimination of Implicit Assumptions.** In an architecture where subsystems never call each other directly, every reliance on another subsystem's output is mediated through state or events. Without formal contracts, subsystems would develop implicit assumptions about the guarantees provided by their peers — that a checkpoint is atomic, that a state write is complete, that an event will be delivered. Implicit assumptions are the leading source of integration failures in autonomous systems. Contracts make every assumption explicit, verifiable, and auditable.

**Deterministic Cross-Subsystem Behavior.** Given identical inputs and identical initial state, every cross-subsystem interaction must produce identical outcomes. This determinism is the foundation of ALR's reproducibility guarantee. Contracts specify the exact conditions under which a provider's guarantee applies, ensuring that consumers can rely on consistent behavior across executions. A contract violation is a determinism violation, and the violation protocol defined in this document ensures that violations are detected, reported, and handled consistently.

**Failure Mode Isolation.** When a subsystem fails, the impact on other subsystems must be bounded and predictable. Contracts define what happens when a guarantee cannot be met — not as an afterthought, but as a first-class element of the contract specification. Every contract includes an explicit failure mode that tells consumers what to expect when the provider cannot fulfill its guarantee. This failure mode isolation prevents cascading failures: a consumer that knows the failure mode of its provider can respond appropriately without itself entering an undefined state.

**Observability and Auditability.** Contracts define how each guarantee is verified at runtime through the Observability clause. This enables automated cross-checks, integrity monitors, and audit tools to verify that subsystems are honoring their commitments. A contract that cannot be observed is a contract that cannot be enforced. By specifying the observability mechanism for every guarantee, this document transforms contracts from paper abstractions into runtime-checkable properties.

**Architectural Accountability.** Contracts assign clear responsibility for every cross-subsystem dependency. The provider is accountable for meeting the guarantee. The consumer is accountable for respecting the preconditions. When something goes wrong, the contract establishes whether the provider failed to deliver its guarantee or the consumer failed to satisfy the preconditions. This accountability is essential for post-mortem analysis, invariant restoration, and architectural evolution.

This document defines every contract between the runtime subsystems that constitute the ALR Runtime Layer and between runtime subsystems and cross-cutting infrastructure (State Repository, Event Bus). Contracts are organized by provider subsystem. Each section groups the contracts that a specific subsystem provides to its consumers. Cross-cutting contracts — those provided by the State Repository and Event Bus to all subsystems — are defined in a dedicated section.

---

## 2. Contract Structure

Every contract in this document follows a uniform eight-field structure. This structure is designed to be unambiguous, verifiable, and traceable. No contract omits any field. Every field is specified at a level of precision sufficient for independent verification.

### 2.1 Contract Fields

| Field | Description |
|-------|-------------|
| **Contract ID** | A unique, permanent identifier of the form `{PREFIX}-{NNN}` where `PREFIX` is a four-character code indicating the provider and primary domain, and `NNN` is a three-digit sequence number. Contract IDs are never reused. |
| **Provider** | The subsystem that guarantees the contract. This is the subsystem responsible for fulfilling the guarantee. |
| **Consumer** | The subsystem or set of subsystems that depends on the guarantee. This is the subsystem that relies on the provider's commitment. |
| **Guarantee** | The specific, measurable, observable commitment that the provider makes to the consumer. The guarantee is stated in positive terms: what the provider will do or ensure. |
| **Precondition** | Conditions that must be true before the guarantee applies. If a precondition is not satisfied, the provider is not obligated to fulfill the guarantee. Preconditions are stated in terms of state, events, or temporal conditions. |
| **Postcondition** | Conditions that are true after the guarantee has been fulfilled. The postcondition describes the observable state or behavior that confirms the guarantee was met. |
| **Failure mode** | What happens if the provider cannot fulfill the guarantee. The failure mode describes the provider's behavior under failure, including any events published, state written, or escalation paths triggered. |
| **Observability** | How the guarantee is verified at runtime. This specifies the state categories, events, or monitoring mechanisms through which an observer can confirm that the guarantee is being honored. |

### 2.2 Contract Identification

Contract IDs use the following prefix conventions:

| Prefix | Provider Domain |
|--------|----------------|
| SCH | Scheduler (RT-02) |
| EE | Execution Engine (RT-04) |
| CKP | Checkpoint System (RT-05) |
| REC | Recovery Manager (RT-06) |
| VIZ | Visualization Manager (RT-08) |
| EXP | Runtime Experience Generator (RT-09) |
| RSO | Resource Observer (RT-03) |
| MEM | Memory Manager (RT-07) |
| PLN | Pipeline Planner (RT-01) |
| SR | State Repository |
| EB | Event Bus |

### 2.3 Contract Enforcement

Contracts are enforced through three complementary mechanisms. First, each provider is responsible for fulfilling its guarantees through its internal OEDEO cycle. Second, each consumer is responsible for verifying that preconditions are satisfied before relying on a guarantee. Third, the Runtime Kernel and cross-cutting infrastructure perform automated cross-checks that detect contract violations at runtime. These enforcement mechanisms are detailed in Section 13 (Contract Violation Protocol) and Section 14 (Contract Verification).

---

## 3. Scheduler Contracts

The Scheduler (RT-02) is the subsystem responsible for sequencing pipeline steps, enforcing dependencies, and managing resource-aware dispatch. It provides four contracts that govern its interactions with the Execution Engine, Resource Observer, and Pipeline Planner.

### 3.1 SCH-CLK-001: Deterministic Step Dispatch Order

| Field | Specification |
|-------|---------------|
| **Contract ID** | SCH-CLK-001 |
| **Provider** | Scheduler (RT-02) |
| **Consumer** | Execution Engine (RT-04) |
| **Guarantee** | The Scheduler guarantees that steps are dispatched to the Execution Engine in a deterministic order that is a function of three and only three inputs: the pipeline sequence defined by the Pipeline Planner, the step dependency map derived from the pipeline structure, and the current state of step completion as recorded in `step_status`. No timing variation, event arrival order, or external condition alters the dispatch sequence. Given identical pipeline definitions and identical completion states, the dispatch order is identical across all executions. |
| **Precondition** | The Pipeline Planner has written a complete pipeline structure to the `pipeline` state category, and the `PipelineGenerated` event has been published on the Event Bus. The Scheduler has completed its initialization cycle and is in the Operational phase. The `step_status` state category is initialized with all steps in CREATED state. |
| **Postcondition** | Every step in the pipeline transitions through the lifecycle states (CREATED, QUEUED, READY, DISPATCHED) in the order defined by the pipeline sequence. At each dispatch decision point, exactly one step is transitioned to DISPATCHED, and a `StepDispatched` event is published with the step identifier. No step is dispatched before its dependencies are satisfied. |
| **Failure mode** | If the Scheduler detects an inconsistency in the pipeline structure — such as a missing step definition, an unresolvable dependency, or a step that references a non-existent operation — it does not dispatch any step. The Scheduler publishes a `FailureDetected` event with type `SCHEDULING_INCONSISTENCY` and severity `FATAL`. The pipeline transitions to FAILED, and the Recovery Manager is engaged. |
| **Observability** | The dispatch order is observable through the `step_status` state category, which records the current state and transition history of every step. An observer can verify deterministic ordering by comparing the sequence of `StepDispatched` events in the Event Bus log against the pipeline sequence defined in `pipeline`. |

### 3.2 SCH-RES-002: Resource-Sufficient Dispatch

| Field | Specification |
|-------|---------------|
| **Contract ID** | SCH-RES-002 |
| **Provider** | Scheduler (RT-02) |
| **Consumer** | Resource Observer (RT-03), Execution Engine (RT-04) |
| **Guarantee** | The Scheduler guarantees that no step is dispatched unless the resources required for its execution — as declared in the pipeline step definition and validated against the current `capability` state — are available within the current resource budget. Dispatch is conditional on resource sufficiency. The Scheduler never dispatches optimistically, never dispatches without verification, and never dispatches when the Resource Observer has declared CRITICAL pressure for a resource that the step requires. |
| **Precondition** | The `capability` state category contains current resource budgets for memory, compute, storage, and any specialized resources (e.g., GPU) that the step requires. The step's resource requirements are recorded in its pipeline definition within the `pipeline` state category. The step is in READY state with all dependencies satisfied. |
| **Postcondition** | The dispatched step has a verified resource contract: the Scheduler has confirmed that the required resources are within budget at the moment of dispatch. The resource contract is recorded in the `step_status` state category as part of the dispatch metadata. The Execution Engine may begin execution with the assurance that resources have been committed for the step's duration. |
| **Failure mode** | If resources are insufficient at the dispatch decision point, the Scheduler does not dispatch the step. The step remains in READY state. The Scheduler publishes no failure event — this is not a failure condition but a scheduling hold. The Scheduler re-evaluates resource sufficiency on each subsequent OEDEO cycle and on receipt of each `CapabilityUpdated` event. If the step remains in READY for longer than a configurable starvation threshold (default: 30 seconds), the Scheduler publishes a `ResourcePressure` event with the step identifier and the specific resource shortfall. |
| **Observability** | Resource sufficiency at dispatch is observable through the `step_status` state category, which records the resource budget snapshot at the moment of dispatch. An observer can compare the recorded budget against the step's declared requirements to verify that dispatch was resource-sufficient. |

### 3.3 SCH-PLN-003: Circular Dependency Prevention

| Field | Specification |
|-------|---------------|
| **Contract ID** | SCH-PLN-003 |
| **Provider** | Scheduler (RT-02) |
| **Consumer** | Pipeline Planner (RT-01) |
| **Guarantee** | The Scheduler guarantees that it will detect any circular dependency in the pipeline dependency graph before attempting dispatch. A circular dependency exists when there is a path through the dependency graph from a step back to itself — meaning step A depends on step B, which depends on step C, which depends on step A. The Scheduler performs cycle detection as part of pipeline validation, before any step transitions from CREATED to QUEUED. If a cycle is detected, no step is dispatched, and the Pipeline Planner is notified through the FailureDetected event path. |
| **Precondition** | The Pipeline Planner has written the pipeline structure to the `pipeline` state category, including the dependency declarations for each step. The `PipelineGenerated` event has been published. The Scheduler reads the pipeline structure during its next OEDEO cycle after receiving the event. |
| **Postcondition** | If no circular dependency exists, all steps proceed through the lifecycle normally. If a circular dependency is detected, the pipeline enters FAILED state, and no step is dispatched. The Scheduler publishes a `FailureDetected` event with type `CIRCULAR_DEPENDENCY` and severity `FATAL`. The Recovery Manager is notified. |
| **Failure mode** | This contract has no failure mode — the Scheduler either detects the cycle or confirms its absence. The detection algorithm is deterministic and complete. If the Scheduler's own state is corrupted and it cannot reliably evaluate the dependency graph, it publishes a `FailureDetected` event with type `SCHEDULER_INTEGRITY_FAILURE` and severity `FATAL`. |
| **Observability** | The dependency graph is observable through the `pipeline` state category. An external auditor can independently perform cycle detection on the same graph and verify that the Scheduler's conclusion (cycle detected or cycle absent) is correct. |

### 3.4 SCH-PSE-004: Clean Pause and Resume

| Field | Specification |
|-------|---------------|
| **Contract ID** | SCH-PSE-004 |
| **Provider** | Scheduler (RT-02) |
| **Consumer** | Execution Engine (RT-04) |
| **Guarantee** | The Scheduler guarantees that when a pause is requested — either by the user through an `ExecutionPaused` event or by the system due to resource pressure — the Scheduler completes the current dispatch cycle cleanly and then ceases further dispatch activity. No step is dispatched after the pause request is processed. The Scheduler preserves the full dispatch state — including the current step position, the dependency satisfaction status, and the resource allocation state — so that execution can resume exactly where it was paused. When a resume is requested, the Scheduler guarantees that it resumes dispatch from the exact point at which it paused, with no steps skipped, repeated, or reordered. |
| **Precondition** | The Scheduler is in an active dispatch cycle with at least one step in QUEUED, READY, or DISPATCHED state. A valid checkpoint exists that captures the execution state at the pause point. |
| **Postcondition** | On pause: the Scheduler writes the pause state to `step_status`, publishes no further `StepDispatched` events, and enters a suspended dispatch mode. On resume: the Scheduler reads the pause state from `step_status`, verifies consistency with the restored checkpoint, and resumes dispatch from the preserved position. |
| **Failure mode** | If the pause request arrives while a step is in DISPATCHED state (already dispatched but not yet RUNNING), the Scheduler completes the dispatch handshake and then pauses. The dispatched step is allowed to begin execution normally — it is not orphaned. The pause takes effect after the current step completes or reaches its next checkpoint boundary. If resume state is inconsistent with the checkpoint state, the Scheduler does not resume dispatch and publishes a `FailureDetected` event with type `PAUSE_RESUME_INCONSISTENCY` and severity `RECOVERABLE`. |
| **Observability** | Pause and resume are observable through the `step_status` state category, which records the pause position, the dispatch state at pause, and the resume position. The `ExecutionPaused` and `ExecutionResumed` events provide notification of state transitions. |

---

## 4. Execution Engine Contracts

The Execution Engine (RT-04) is the subsystem responsible for executing pipeline steps, managing state machine transitions, and maintaining execution context. It provides six contracts that govern its interactions with the Scheduler, Checkpoint System, Visualization Manager, Runtime Experience Generator, Recovery Manager, and Memory Manager.

### 4.1 EE-SCH-001: Deterministic Step Execution

| Field | Specification |
|-------|---------------|
| **Contract ID** | EE-SCH-001 |
| **Provider** | Execution Engine (RT-04) |
| **Consumer** | Scheduler (RT-02) |
| **Guarantee** | The Execution Engine guarantees that every dispatched step is executed deterministically. Given identical step definitions, identical execution context, identical random state (from checkpoint seed), and identical resource conditions, the step produces identical outputs and identical state changes on every execution. The Execution Engine preserves all state transformations as versioned, immutable entries in the `execution_state` and `execution_metrics` state categories. No timing variation, scheduling delay, or external condition influences the computational result of a step. |
| **Precondition** | A step is in DISPATCHED state in `step_status`. The `capability` state category indicates sufficient resources for the step's declared requirements. The step's execution context — including random seed, parameter bindings, and data references — is fully defined in the `pipeline` state category. |
| **Postcondition** | The step has transitioned to COMPLETED, FAILED, or CANCELLED in `step_status`. Execution results have been written to `execution_state` and `execution_metrics`. A `StepCompleted` event has been published (on success) or a `FailureDetected` event (on failure). The execution context has been updated to reflect the step's outcome. |
| **Failure mode** | If the Execution Engine cannot execute the step deterministically — due to a corrupted execution context, an undefined operation, or a violation of its own internal invariants — it transitions the step to FAILED, preserves the current state as a diagnostic snapshot, and publishes a `FailureDetected` event with type `EXECUTION_DETERMINISM_VIOLATION` and severity `FATAL`. The Recovery Manager is engaged. |
| **Observability** | Deterministic execution is observable through the `execution_state` and `execution_metrics` state categories. Given the same inputs, the same outputs must be produced. An auditor can replay a step from the same checkpoint and compare the output state against the recorded state. |

### 4.2 EE-CKP-002: Checkpoint Trigger at Step Boundaries

| Field | Specification |
|-------|---------------|
| **Contract ID** | EE-CKP-002 |
| **Provider** | Execution Engine (RT-04) |
| **Consumer** | Checkpoint System (RT-05) |
| **Guarantee** | The Execution Engine guarantees that a checkpoint trigger is issued at every step boundary. A step boundary is defined as the transition from RUNNING to COMPLETED, from RUNNING to PAUSED, or from any state to FAILED (before recovery). The trigger is issued after the step's state has been written to the State Repository but before the Execution Engine processes the next step or enters a waiting state. The trigger ensures that the Checkpoint System receives the notification at the architecturally correct moment for capturing consistent state. |
| **Precondition** | The Execution Engine has completed execution of a pipeline step and has written the updated `execution_state` and `execution_metrics` to the State Repository. The step's state in `step_status` has been transitioned to COMPLETED, PAUSED, or FAILED. |
| **Postcondition** | The Checkpoint System has received the checkpoint trigger (through the `StepCompleted` event with checkpoint flag, or through the `ExecutionPaused` event) and has initiated its checkpoint creation lifecycle. The checkpoint, when completed, captures the state at the step boundary — including all checkpoint-persistent state categories. |
| **Failure mode** | If the Execution Engine cannot issue a checkpoint trigger due to an internal failure, it transitions to FAILED state. The Recovery Manager assesses whether checkpointing is possible from the FAILED state. If the failure occurred before the trigger, the most recent valid checkpoint is the one from the previous step boundary. |
| **Observability** | Checkpoint triggers are observable through the sequence of `StepCompleted` events followed by `CheckpointCreated` events on the Event Bus. An observer can verify that every step boundary is followed by a checkpoint creation within the expected latency window. |

### 4.3 EE-VIZ-003: Execution State Observable at Step Boundaries

| Field | Specification |
|-------|---------------|
| **Contract ID** | EE-VIZ-003 |
| **Provider** | Execution Engine (RT-04) |
| **Consumer** | Visualization Manager (RT-08) |
| **Guarantee** | The Execution Engine guarantees that its execution state is fully observable by the Visualization Manager at every step boundary. The Execution Engine writes all state changes resulting from a step's execution to the `execution_state` and `execution_metrics` state categories before publishing the `StepCompleted` event. The Visualization Manager, reading these state categories after receiving the event, always sees a consistent, committed snapshot of execution state that reflects the completed step's outcome. There is no window during which the Visualization Manager reads state that is being mutated by an in-progress step. |
| **Precondition** | The Execution Engine has completed a step and has committed its state writes to the State Repository. The `StepCompleted` event has not yet been published. |
| **Postcondition** | The `execution_state` and `execution_metrics` state categories contain the complete and consistent state resulting from the completed step. The Visualization Manager can read this state and update living charts without observing partial or in-progress state. |
| **Failure mode** | If the Execution Engine's state write fails before completion, the write is rolled back atomically (per INV-ST-005). The step transitions to FAILED, and the `execution_state` remains at its pre-step value. The Visualization Manager observes no state change for the failed step. |
| **Observability** | State observability at step boundaries is confirmed by comparing the version of `execution_state` before and after each `StepCompleted` event. The version must increment exactly once per step boundary. |

### 4.4 EE-EXP-004: State Changes Observable for Explanation

| Field | Specification |
|-------|---------------|
| **Contract ID** | EE-EXP-004 |
| **Provider** | Execution Engine (RT-04) |
| **Consumer** | Runtime Experience Generator (RT-09) |
| **Guarantee** | The Execution Engine guarantees that all state changes relevant to runtime explanation are observable through the `execution_state` and `execution_metrics` state categories. This includes every adaptation decision (degradation level change, parameter adjustment, resource reallocation), every state machine transition (INIT, READY, RUNNING, PAUSED, CHECKPOINT, COMPLETED, FAILED, RECOVERING), and every execution metric update (loss values, accuracy, throughput, resource consumption). The Execution Engine does not hide, compress, or omit any state change that has explanatory value. Every state change is versioned, timestamped, and associated with the step and action that produced it. |
| **Precondition** | The Execution Engine has performed an action — either executing a step, adapting execution parameters, or transitioning its internal state machine. |
| **Postcondition** | The state changes resulting from the action have been written to the appropriate state categories in the State Repository. The Runtime Experience Generator can read these changes and generate explanations that reference current, committed state values. |
| **Failure mode** | If the Execution Engine cannot write state changes due to a State Repository failure, it transitions to FAILED. The Runtime Experience Generator detects the absence of expected state changes through its Observe phase and may publish a warning event, but the failure to generate explanations does not affect execution. |
| **Observability** | The completeness of state exposure is verified by comparing the decision log entries (which record every decision the Execution Engine makes) against the state categories that should reflect those decisions. Every decision must have a corresponding state update. |

### 4.5 EE-REC-005: Clean State for Recovery

| Field | Specification |
|-------|---------------|
| **Contract ID** | EE-REC-005 |
| **Provider** | Execution Engine (RT-04) |
| **Consumer** | Recovery Manager (RT-06) |
| **Guarantee** | The Execution Engine guarantees that when it transitions to a FAILED state, the execution state is frozen in place and preserved for diagnostic access. No automatic retry, state rollback, or state modification occurs after a failure without explicit direction from the Recovery Manager. The frozen state includes the complete execution context, the step identifier and position at which the failure occurred, the failure classification (timeout, numerical, resource, I/O, internal), and any diagnostic data produced by the step before failure. The Recovery Manager can read this frozen state to assess the failure, select a recovery strategy, and determine whether checkpoint restoration is necessary. |
| **Precondition** | The Execution Engine detects a failure condition during step execution or during its internal state machine operation. |
| **Postcondition** | The `execution_state` category reflects the FAILED state of the Execution Engine. The failure context — including step identifier, failure type, severity, and diagnostic data — is written to `execution_metrics`. A `FailureDetected` event has been published with the failure context. The Execution Engine takes no further action until directed by the Recovery Manager. |
| **Failure mode** | This contract has no failure mode. If the Execution Engine cannot write the frozen failure state (due to a catastrophic failure), the State Repository still holds the last committed pre-failure state, which serves as the recovery baseline. The Recovery Manager detects the absence of a failure event and the unexpected halt of execution state updates. |
| **Observability** | The frozen failure state is observable through `execution_state` and `execution_metrics`. An observer can read the failure context, verify that no state changes occurred after the failure, and confirm that the Execution Engine is in a passive, recovery-waiting state. |

### 4.6 EE-RSR-006: Resource Usage Within Budget

| Field | Specification |
|-------|---------------|
| **Contract ID** | EE-RSR-006 |
| **Provider** | Execution Engine (RT-04) |
| **Consumer** | Memory Manager (RT-07), Resource Observer (RT-03) |
| **Guarantee** | The Execution Engine guarantees that it will not exceed the resource budget allocated to the currently executing step. Resource budgets are defined in the `capability` state category and are verified by the Scheduler before dispatch. During execution, the Execution Engine monitors its own resource consumption and, if consumption approaches the budget boundary, it initiates internal adaptation — reducing precision, reducing batch size, or releasing cache memory — to remain within budget. The Execution Engine never silently exceeds a resource budget. If adaptation cannot keep consumption within budget, the Execution Engine voluntarily transitions to FAILED rather than violating the resource contract. |
| **Precondition** | A step has been dispatched with a declared resource budget recorded in `step_status`. The budget reflects the current `capability` values at the time of dispatch. |
| **Postcondition** | During execution, resource consumption remains within the declared budget. If consumption cannot be kept within budget through adaptation, the step transitions to FAILED with a resource exhaustion failure type. The `execution_metrics` category records peak resource consumption and any adaptation actions taken. |
| **Failure mode** | If resource consumption exceeds the budget and adaptation fails to reduce it, the Execution Engine transitions to FAILED with type `RESOURCE_BUDGET_EXCEEDED`. The Memory Manager and Resource Observer receive the `FailureDetected` event and may adjust budgets or trigger broader resource reclamation. |
| **Observability** | Resource consumption is observable through `execution_metrics`, which records peak and average resource usage per step. An observer can compare recorded consumption against the declared budget to verify compliance. Adaptation actions are recorded in the decision log. |

---

## 5. Checkpoint System Contracts

The Checkpoint System (RT-05) is the subsystem responsible for capturing, persisting, verifying, indexing, and restoring execution state. It provides four contracts that govern its interactions with the Execution Engine, Recovery Manager, all subsystems, and the Storage Monitor.

### 5.1 CKP-EE-001: Atomic Checkpoint Creation

| Field | Specification |
|-------|---------------|
| **Contract ID** | CKP-EE-001 |
| **Provider** | Checkpoint System (RT-05) |
| **Consumer** | Execution Engine (RT-04) |
| **Guarantee** | The Checkpoint System guarantees that every checkpoint is created atomically. Atomicity means that a checkpoint either exists in its entirety — fully captured, fully verified, fully indexed — or it does not exist at all. There is no intermediate state where a checkpoint is partially present, partially verifiable, or partially available for restore. The checkpoint is written to a temporary storage location, verified for integrity and consistency, and only promoted to permanent status when all checks pass. If any stage of creation fails, the temporary data is cleaned up completely, and the checkpoint index is not modified. The Execution Engine can rely on every checkpoint in the index being complete, consistent, and restorable. |
| **Precondition** | The Checkpoint System has received a checkpoint trigger from the Execution Engine (via `StepCompleted` with checkpoint flag, `ExecutionPaused`, or explicit checkpoint request). The State Repository contains committed state for all checkpoint-persistent categories. |
| **Postcondition** | A new entry has been added to the `checkpoint_list` state category containing the checkpoint identifier, timestamp, step identifier, category version records, integrity checksum, and checkpoint type (full or incremental). The checkpoint data has been written to permanent storage. A `CheckpointCreated` event has been published. |
| **Failure mode** | If any stage of checkpoint creation fails — consistency check failure during PREPARING, write failure during SAVING, or verification failure during VERIFYING — the checkpoint transitions to FAILED. No entry is added to `checkpoint_list`. Temporary data is cleaned up. No `CheckpointCreated` event is published. The Execution Engine continues execution using the most recent valid checkpoint. |
| **Observability** | Atomicity is observable through the `checkpoint_list` state category. An observer can verify that every checkpoint in the index is complete by reading its metadata and confirming that all fields are present. Failed checkpoint attempts leave no trace in the index — they are observable only through the system event log. |

### 5.2 CKP-REC-002: Consistent State Restore

| Field | Specification |
|-------|---------------|
| **Contract ID** | CKP-REC-002 |
| **Provider** | Checkpoint System (RT-05) |
| **Consumer** | Recovery Manager (RT-06) |
| **Guarantee** | The Checkpoint System guarantees that every checkpoint restoration delivers a consistent, exact replica of the runtime state that was captured at checkpoint creation time. The restored state is bit-for-bit identical to the captured state across all checkpoint-persistent categories. No transformation, interpolation, synthesis, or modification is applied to the state data during restoration. The Checkpoint System verifies the checkpoint's integrity checksum before delivery and confirms that all checkpoint-persistent categories are present and internally consistent. The Recovery Manager receives the state in a form that can be written directly to the State Repository without further verification or transformation. |
| **Precondition** | A restore request has been received from the Recovery Manager (via `RecoveryStarted` event or explicit restore command). The target checkpoint identifier exists in the `checkpoint_list` and has status COMPLETED. |
| **Postcondition** | The checkpoint data has been read from permanent storage, its integrity has been verified against the stored checksum, and the state has been delivered to the Recovery Manager. A `CheckpointLoaded` event has been published with the checkpoint identifier. The checkpoint's entry in `checkpoint_list` is updated to reflect the restore operation. |
| **Failure mode** | If the checkpoint data fails integrity verification — checksum mismatch, missing categories, or data corruption — the Checkpoint System does not deliver the state. It publishes a `CheckpointVerificationFailed` event and transitions the checkpoint's status to CORRUPTED in the `checkpoint_list`. The Recovery Manager must select an alternative checkpoint or declare recovery impossible. |
| **Observability** | Restore operations are observable through the `checkpoint_list` state category, which records the timestamp of each restore. The `CheckpointLoaded` event provides real-time notification. An observer can verify that restored state matches checkpoint data by comparing checksums. |

### 5.3 CKP-ALL-003: Checkpoint Integrity Verification

| Field | Specification |
|-------|---------------|
| **Contract ID** | CKP-ALL-003 |
| **Provider** | Checkpoint System (RT-05) |
| **Consumer** | All runtime subsystems |
| **Guarantee** | The Checkpoint System guarantees that every checkpoint in the index has undergone and passed both integrity verification and consistency verification. Integrity verification confirms that the checkpoint data on permanent storage matches the checksum computed at creation time. Consistency verification confirms that the captured state categories form a valid cross-section of runtime state — meaning that there exists a moment in the execution timeline at which all captured category versions were simultaneously active. No checkpoint is admitted to the index without passing both verifications. The Checkpoint System performs periodic integrity scans on all checkpoints in the index and updates the status of any checkpoint that fails a scan to CORRUPTED. Every subsystem can rely on any checkpoint in the index being both internally consistent and externally verifiable. |
| **Precondition** | A checkpoint has been written to temporary storage and is undergoing the verification stage of its creation lifecycle. Alternatively, a routine integrity scan is in progress on an existing checkpoint. |
| **Postcondition** | If verification passes, the checkpoint is added to the index with status COMPLETED. If verification fails, the checkpoint is discarded (during creation) or marked as CORRUPTED (during routine scan). In either case, the verification result is logged with full context. |
| **Failure mode** | If a routine integrity scan detects corruption, the checkpoint's status in `checkpoint_list` is updated to CORRUPTED. The Checkpoint System does not publish an event for routine corruption detection but logs the finding. If the corruption is detected during a restore attempt, the Checkpoint System publishes a `CheckpointVerificationFailed` event. |
| **Observability** | Integrity status is observable through each checkpoint's entry in `checkpoint_list`. The integrity checksum is stored with the entry, allowing any observer to independently verify the checkpoint data. Periodic scan results are recorded in the system event log. |

### 5.4 CKP-STR-004: Storage-Efficient Checkpoint Management

| Field | Specification |
|-------|---------------|
| **Contract ID** | CKP-STR-004 |
| **Provider** | Checkpoint System (RT-05) |
| **Consumer** | Storage Monitor (HW-06) |
| **Guarantee** | The Checkpoint System guarantees that it manages checkpoint storage within configured retention policies and storage budgets. It never consumes storage without bound. The Checkpoint System enforces two constraints: a maximum number of checkpoints retained (count-based retention) and a maximum total storage consumption (space-based retention). When either constraint is approached, the Checkpoint System prunes the oldest eligible checkpoints — those that are not explicitly pinned by the user and are not the most recent checkpoint for the active session. Pruning is atomic per checkpoint, logged, and never removes a checkpoint that is referenced by an active recovery or restore operation. |
| **Precondition** | The checkpoint retention policy has been initialized from system configuration and is recorded in the checkpoint lifecycle policy. The `checkpoint_list` contains one or more checkpoints that are eligible for pruning. |
| **Postcondition** | When a retention constraint is triggered, eligible checkpoints are pruned atomically. The checkpoint data is deleted from permanent storage, and the corresponding entry is removed from `checkpoint_list`. The pruning operation is logged with the checkpoint identifier and the reason for pruning. The total storage consumption is reduced below the configured threshold. |
| **Failure mode** | If a pruning operation fails — due to a storage error, a permissions issue, or an interruption — the Checkpoint System logs the failure and retries on the next pruning cycle. Pruning failures do not affect the integrity of remaining checkpoints. If storage exhaustion is severe (less than 5% of checkpoint storage budget remaining), the Checkpoint System publishes a `FailureDetected` event with type `CHECKPOINT_STORAGE_CRITICAL` and severity `CRITICAL`. |
| **Observability** | Storage management is observable through the `checkpoint_list` state category (which shows the current set of checkpoints) and through `storage_metrics` (which records total checkpoint storage consumption). Pruning operations are recorded in the decision log with the checkpoint identifier and reason. |

---

## 6. Recovery Manager Contracts

The Recovery Manager (RT-06) is the subsystem responsible for detecting execution failures, assessing damage, selecting recovery strategies, and executing recovery operations. It provides four contracts that govern its interactions with the Execution Engine, Workspace Manager, Checkpoint System, and Visualization Manager.

### 6.1 REC-EE-001: Valid Prior State Restoration

| Field | Specification |
|-------|---------------|
| **Contract ID** | REC-EE-001 |
| **Provider** | Recovery Manager (RT-06) |
| **Consumer** | Execution Engine (RT-04) |
| **Guarantee** | The Recovery Manager guarantees that every state restoration it performs returns the runtime to a state that is valid according to all runtime invariants (defined in RUNTIME_INVARIANTS.md) and that has actually existed at some prior point in the current execution session. The Recovery Manager never creates new state, never synthesizes state values, and never patches incomplete state with inferred values. The restored state is exactly the state captured in the selected checkpoint, written to the State Repository without transformation. After restoration, the Recovery Manager verifies that all invariants hold before declaring the recovery complete. The Execution Engine can resume execution from the restored state with the certainty that it is operating from a known-valid baseline. |
| **Precondition** | A failure has been detected and assessed. The Recovery Manager has selected a target checkpoint from the `checkpoint_list`. The checkpoint has been verified for integrity by the Checkpoint System. |
| **Postcondition** | The `execution_state`, `step_status`, `execution_metrics`, `runtime_explanations`, `chart_states`, `chart_narratives`, and `pipeline` state categories have been restored to the values captured in the target checkpoint. A `RecoveryCompleted` event has been published. The runtime is in READY state, prepared to resume execution from the checkpoint position. |
| **Failure mode** | If the restored state fails invariant verification — any invariant from RUNTIME_INVARIANTS.md is violated — the Recovery Manager does not declare recovery complete. It selects the next available earlier checkpoint from the index and retries the restoration. If no checkpoint passes invariant verification, the Recovery Manager publishes a `RecoveryFailed` event with type `INVARIANT_VIOLATION_AFTER_RESTORE` and severity `FATAL`. The runtime transitions to FAILED and awaits user intervention. |
| **Observability** | State restoration is observable through the `recovery_status` state category, which records the selected checkpoint, the restoration timestamp, and the invariant verification result. An observer can compare post-recovery state against checkpoint data to verify exact restoration. |

### 6.2 REC-ALL-002: No Data Loss of User Artifacts

| Field | Specification |
|-------|---------------|
| **Contract ID** | REC-ALL-002 |
| **Provider** | Recovery Manager (RT-06) |
| **Consumer** | Workspace Manager (UL-01) |
| **Guarantee** | The Recovery Manager guarantees that recovery operations never overwrite, delete, or modify user data artifacts. User data categories — including `user_session`, `workspace_state`, `user_preferences`, `user_action_history`, and `current_goal` — are excluded from the checkpoint restoration scope. The Recovery Manager's write permissions in the State Repository do not extend to these categories. When a checkpoint is restored, the user data categories remain at their pre-recovery values. This guarantee is absolute and is enforced at the State Repository access control level. The user never loses their goal, preferences, workspace layout, or session history as a result of a recovery operation. |
| **Precondition** | A recovery operation is in progress. The Recovery Manager has selected a checkpoint and is preparing to write restored state to the State Repository. |
| **Postcondition** | All runtime state categories have been restored from the checkpoint. All user data categories retain their pre-recovery values. The Workspace Manager can read `workspace_state` and confirm that user context — current view, active goal, session history — is intact. |
| **Failure mode** | This contract has no failure mode at the Recovery Manager level because the Recovery Manager has no write access to user data categories. Any attempt to write to a user data category is rejected by the State Repository. If a State Repository access control failure were to occur (a kernel-level defect), the Runtime Kernel's integrity monitoring would detect the unauthorized write and initiate a system-level response. |
| **Observability** | User data preservation is observable through the `workspace_state`, `user_session`, `user_preferences`, `user_action_history`, and `current_goal` state categories. An observer can verify that these categories are unchanged after a recovery operation by comparing their version numbers before and after recovery. |

### 6.3 REC-CKP-003: Checkpoint Preservation During Recovery

| Field | Specification |
|-------|---------------|
| **Contract ID** | REC-CKP-003 |
| **Provider** | Recovery Manager (RT-06) |
| **Consumer** | Checkpoint System (RT-05) |
| **Guarantee** | The Recovery Manager guarantees that recovery operations never delete, modify, invalidate, or alter the status of any checkpoint in the `checkpoint_list` index. The checkpoint index is read-only during recovery. All checkpoints that existed before recovery continue to exist after recovery with their original data, checksums, and status values intact. The Recovery Manager reads checkpoint data from the Checkpoint System but never writes to the `checkpoint_list` category. This guarantee ensures that the full history of checkpoint states is preserved across recovery events — the user can always fall back to an earlier checkpoint even after a recovery from a later checkpoint fails. |
| **Precondition** | A recovery operation is in progress. The Recovery Manager has read the `checkpoint_list` to select a target checkpoint. |
| **Postcondition** | The `checkpoint_list` is unchanged from its pre-recovery state. The restored checkpoint retains its original status in the index. No checkpoints are added, removed, or modified as a result of recovery. |
| **Failure mode** | This contract has no failure mode at the Recovery Manager level, as the Recovery Manager has no authorization to modify the `checkpoint_list` category. Any attempt to do so is rejected by the State Repository. |
| **Observability** | Checkpoint preservation is observable by comparing the `checkpoint_list` state category before and after a recovery operation. The list must be identical — same count, same entries, same status values. |

### 6.4 REC-VIZ-004: Visualization State Restored with Execution

| Field | Specification |
|-------|---------------|
| **Contract ID** | REC-VIZ-004 |
| **Provider** | Recovery Manager (RT-06) |
| **Consumer** | Visualization Manager (RT-08) |
| **Guarantee** | The Recovery Manager guarantees that when runtime state is restored from a checkpoint, the visualization state — including `chart_states` and `chart_narratives` — is restored alongside execution state. Because checkpoint-persistent categories include `chart_states` and `chart_narratives`, a recovery operation restores the visualization timeline to the exact point captured in the checkpoint. The Visualization Manager, upon receiving the `RecoveryCompleted` event, observes the restored `chart_states` and finds them consistent with the restored `execution_state`. The user sees charts that correspond exactly to the execution state at the checkpoint, with no discontinuity, no stale data, and no mismatch between visual and computational state. |
| **Precondition** | A recovery operation has been initiated. The selected checkpoint is a full checkpoint (or the base checkpoint of an incremental chain) that includes `chart_states` and `chart_narratives` as part of its persistent state set. |
| **Postcondition** | The `chart_states` and `chart_narratives` state categories have been restored to their values at the time of checkpoint capture. The Visualization Manager can read these categories and resume chart rendering from the restored state. The restored chart state is consistent with the restored execution state — both reflect the same logical time in the execution timeline. |
| **Failure mode** | If the selected checkpoint is an incremental checkpoint that does not include `chart_states` (because no chart state change occurred between increments), the visualization state is reconstructed from the base full checkpoint and the intervening incremental checkpoints that do contain chart state changes. The Checkpoint System handles this reconstruction during the restore operation. The Recovery Manager delivers the fully reconstructed state — including all visualization categories — to the State Repository. |
| **Observability** | Visualization state restoration is observable through the `chart_states` and `chart_narratives` state categories. An observer can verify that the post-recovery chart state matches the pre-recovery checkpoint data by comparing version numbers and content checksums. |

---

## 7. Visualization Manager Contracts

The Visualization Manager (RT-08) is the subsystem responsible for managing living chart lifecycles, rendering coordination, and maintaining chart state consistency. It provides three contracts that govern its interactions with the Execution Engine, Chart Narrative Generator, and User Layer.

### 7.1 VIZ-EE-001: Never Blocks Execution

| Field | Specification |
|-------|---------------|
| **Contract ID** | VIZ-EE-001 |
| **Provider** | Visualization Manager (RT-08) |
| **Consumer** | Execution Engine (RT-04) |
| **Guarantee** | The Visualization Manager guarantees that its operations — including chart creation, data transformation, state updates, narrative generation triggers, and any internal processing — never block, delay, or otherwise interfere with the Execution Engine's pipeline step execution. The Visualization Manager operates on its own independent OEDEO cycle, reading state from the State Repository and writing chart state updates. It does not communicate with the Execution Engine through any synchronous path. If the Visualization Manager experiences a processing delay, resource constraint, or internal failure, the Execution Engine continues execution unaffected. The user may observe stale or frozen charts during a Visualization Manager delay, but pipeline progress is never impacted by visualization lag. |
| **Precondition** | The Execution Engine is executing pipeline steps and writing state to the State Repository. The Visualization Manager is actively reading execution state and updating chart states. |
| **Postcondition** | The Execution Engine's execution timeline is independent of the Visualization Manager's processing timeline. No visualization operation — including those initiated by `ExecutionStarted`, `StepCompleted`, or `ExecutionPaused` events — introduces a synchronous dependency on the Execution Engine. |
| **Failure mode** | If the Visualization Manager experiences a critical internal failure, it may stop updating chart states altogether. In this scenario, the `chart_states` category remains at its last successfully written value. The Execution Engine continues execution. The Visualization Manager publishes a `FailureDetected` event, but execution is not halted. Recovery of the Visualization Manager's internal state is handled through its own lifecycle, not through the pipeline recovery mechanism. |
| **Observability** | Non-blocking behavior is observable through the execution timeline. An observer can confirm that `StepCompleted` events are published at the expected cadence regardless of whether chart state updates are keeping pace. The synchronization lag between execution state and chart state is recorded in `chart_states` metadata. |

### 7.2 VIZ-EXP-002: Chart State Observable for Narrative

| Field | Specification |
|-------|---------------|
| **Contract ID** | VIZ-EXP-002 |
| **Provider** | Visualization Manager (RT-08) |
| **Consumer** | Chart Narrative Generator (RT-10) |
| **Guarantee** | The Visualization Manager guarantees that every chart state write is fully observable by the Chart Narrative Generator. When the Visualization Manager updates a chart's state — adding data points, modifying visual parameters, transitioning lifecycle stages — it writes the complete updated chart state to the `chart_states` state category before the `ChartUpdated` event is published. The Chart Narrative Generator, reading `chart_states` after receiving the event, always sees a consistent, committed chart state that reflects all changes since the last update. State deltas — the specific changes from the previous chart state to the current one — are derivable from the versioned `chart_states` entries, enabling the Chart Narrative Generator to produce descriptions of what changed. |
| **Precondition** | The Visualization Manager has observed a change in `execution_state` or has received a `StepCompleted` event that warrants a chart update. The Visualization Manager has completed its internal data transformation and is committing the updated chart state. |
| **Postcondition** | The `chart_states` category contains the updated chart data, versioned with an incremented version number. The chart state metadata includes the logical execution time (step identifier and execution state version) that the chart represents. A `ChartUpdated` event has been published with the chart identifier. |
| **Failure mode** | If the Visualization Manager cannot write a complete chart state — due to a transformation error, a resource constraint, or an internal failure — it does not publish a `ChartUpdated` event. The `chart_states` category remains at its previous version. The Chart Narrative Generator detects no state change and does not generate a narrative for the failed update. |
| **Observability** | Chart state observability is confirmed by comparing the version of each chart in `chart_states` before and after each `ChartUpdated` event. The version must increment with each update, and the state data must be complete and self-consistent. |

### 7.3 VIZ-USR-003: Chart State Consistent with Execution State

| Field | Specification |
|-------|---------------|
| **Contract ID** | VIZ-USR-003 |
| **Provider** | Visualization Manager (RT-08) |
| **Consumer** | User Layer (via Visualization Renderer UL-03) |
| **Guarantee** | The Visualization Manager guarantees that every chart state committed to `chart_states` is consistent with the execution state it claims to represent. Consistency means that the chart's data, visual parameters, and annotations correspond to a committed execution state that existed at a specific logical time. The chart state carries metadata — the execution state version number and the pipeline step identifier — that explicitly identifies which execution state it reflects. The user never sees a chart that represents execution state that has not yet occurred, that has been superseded by a later state, or that diverges from the actual execution state. The Visualization Manager enforces this guarantee by reading execution state from the State Repository only in its Observe phase and writing chart state only in its Execute phase, with no mutation of execution state at any point. |
| **Precondition** | The Execution Engine has committed an execution state change to `execution_state`. The Visualization Manager's Observe phase has read the latest `execution_state` version. |
| **Postcondition** | The chart state written to `chart_states` carries the execution state version number that it represents. An observer reading both `execution_state` and `chart_states` can verify that the chart state corresponds to either the current or a previous execution state — never to a future or non-existent state. |
| **Failure mode** | If the Visualization Manager reads an execution state that is inconsistent with its internal expectations — for example, a version gap that suggests it missed an update — it does not update chart states. It logs the anomaly and waits for the next consistent observation. The previous chart state remains in effect, representing the last known consistent state. |
| **Observability** | Consistency is observable by comparing the execution state version recorded in each chart state's metadata against the version history of `execution_state`. Every chart state must map to an existing, committed execution state version. |

---

## 8. Runtime Experience Generator Contracts

The Runtime Experience Generator (RT-09) is the subsystem responsible for producing real-time explanations of execution behavior, step results, and adaptation decisions. It provides three contracts that govern its interactions with the Execution Engine, Visualization Manager, and Educational Experience Integrator.

### 8.1 EXP-EE-001: Never Affects Execution

| Field | Specification |
|-------|---------------|
| **Contract ID** | EXP-EE-001 |
| **Provider** | Runtime Experience Generator (RT-09) |
| **Consumer** | Execution Engine (RT-04) |
| **Guarantee** | The Runtime Experience Generator guarantees that its explanation generation activities never affect execution behavior, state, or decisions. The RG reads state from the State Repository and writes explanation output to `runtime_explanations`. It has no write access to any execution-affecting state category — including `execution_state`, `step_status`, `execution_metrics`, `pipeline`, `capability`, or any resource allocation category. The act of generating an explanation is a pure observational side effect. The Execution Engine is entirely unaware of whether explanations are being generated. This guarantee is invariant INV-EX-006 and is enforced at the State Repository access control level. |
| **Precondition** | The Execution Engine has committed execution state changes to the State Repository. The Runtime Experience Generator has observed these changes through its OEDEO cycle. |
| **Postcondition** | The `runtime_explanations` state category contains explanation entries for the observed execution events. No execution-affecting state category has been modified. No event that influences execution has been published by the Runtime Experience Generator. |
| **Failure mode** | This contract has no failure mode at the Runtime Experience Generator level because the generator has no write access to execution-affecting categories. Any attempt to write to such a category is rejected by the State Repository. If the generator's internal processing fails, it writes no explanation entry and logs the failure internally. Execution continues unaffected. |
| **Observability** | Non-interference is observable through the State Repository access control logs. An auditor can verify that the Runtime Experience Generator's writes are confined to the `runtime_explanations` category and that no writes to execution categories originate from the generator. |

### 8.2 EXP-VIZ-002: Explanations Reference Valid State

| Field | Specification |
|-------|---------------|
| **Contract ID** | EXP-VIZ-002 |
| **Provider** | Runtime Experience Generator (RT-09) |
| **Consumer** | Visualization Manager (RT-08) |
| **Guarantee** | The Runtime Experience Generator guarantees that every explanation it generates references state values that are valid, committed, and consistent at the time of generation. An explanation that references an execution metric — such as loss value, accuracy, or resource consumption — references the actual value recorded in `execution_metrics` at the time the explanation was generated. An explanation that references an adaptation decision references the decision as recorded in the decision log and reflected in `execution_state`. The Visualization Manager can display explanations alongside charts with the certainty that the explanation's factual claims match the runtime state represented in the charts. |
| **Precondition** | The Runtime Experience Generator's Observe phase has read the latest state from `execution_state`, `execution_metrics`, and `step_status`. The observed state is committed and versioned. |
| **Postcondition** | The generated explanation entries in `runtime_explanations` include references to specific state category version numbers. An observer can verify that the referenced version numbers correspond to committed, non-superseded state entries. |
| **Failure mode** | If the Runtime Experience Generator observes stale state — state that has been superseded by a newer version before the explanation is written — the explanation may reference state that is no longer current. This is not a failure as defined by this contract, because the explanation referenced valid state at the time of observation. The Visualization Manager detects the version gap through its own Observe phase and may defer displaying the explanation until consistency is confirmed. |
| **Observability** | Explanation-to-state correspondence is observable by comparing the version numbers embedded in each explanation entry against the version history of the referenced state categories. Every explanation should reference state versions that existed (or still exist) in the repository. |

### 8.3 EXP-EDU-003: Explanations Available for Educational Integration

| Field | Specification |
|-------|---------------|
| **Contract ID** | EXP-EDU-003 |
| **Provider** | Runtime Experience Generator (RT-09) |
| **Consumer** | Educational Experience Integrator (UL-05) |
| **Guarantee** | The Runtime Experience Generator guarantees that all runtime explanations it produces are persisted in the `runtime_explanations` state category and are available for consumption by the Educational Experience Integrator during the Reflection phase. Explanations are retained for the duration of the session (session scope) and are included in checkpoints (checkpoint scope) so that they survive recovery operations and session restarts. The Educational Experience Integrator reads the complete set of runtime explanations from `runtime_explanations` at the conclusion of the execution phase and compiles them into the educational session narrative. No explanation that was generated during execution is discarded before the Reflection phase completes. |
| **Precondition** | The Runtime Experience Generator has produced explanation entries during the execution phase. The execution phase has completed (pipeline completed, cancelled, or failed). |
| **Postcondition** | The `runtime_explanations` state category contains the complete set of explanations generated during the execution session. The explanations are organized by step identifier and timestamp. The Educational Experience Integrator can read this category and access every explanation for compilation into the session report. |
| **Failure mode** | If the `runtime_explanations` category exceeds its allocated size budget during execution, the Runtime Experience Generator prunes the oldest, least-relevant explanations to stay within budget. Pruning follows a defined policy: step-level explanations are retained in preference to iteration-level explanations; adaptation explanations are retained in preference to status explanations. The pruning decision is logged. The Educational Experience Integrator is notified of the pruning through the explanation metadata. |
| **Observability** | Explanation availability is observable through the `runtime_explanations` state category. The category's size, entry count, and version history are visible. Any pruning events are recorded in the decision log. |

---

## 9. Resource Observer Contracts

The Resource Observer (RT-03) is the subsystem responsible for continuously monitoring resource consumption, detecting pressure and anomalies, and updating the Capability Model. It provides three contracts that govern its interactions with the Execution Engine, Scheduler, and Memory Manager.

### 9.1 RSO-EE-001: Timely Pressure Detection

| Field | Specification |
|-------|---------------|
| **Contract ID** | RSO-EE-001 |
| **Provider** | Resource Observer (RT-03) |
| **Consumer** | Execution Engine (RT-04) |
| **Guarantee** | The Resource Observer guarantees that it detects and reports resource pressure conditions within a bounded latency from the moment the pressure threshold is crossed. The observation cycle frequency is configurable but deterministic: the Resource Observer reads hardware metrics from the State Repository at a fixed interval (default: 2 seconds). When a metric crosses a pressure threshold defined in the resource model, the Resource Observer detects the crossing on its next observation cycle and publishes a `ResourcePressure` event within the same OEDEO cycle. The latency from threshold crossing to event publication is bounded by one observation cycle interval plus the processing time within the Observer's Evaluate and Execute phases. The Execution Engine can rely on receiving resource pressure notifications with sufficient timeliness to respond before the pressure condition escalates to a failure level. |
| **Precondition** | The Resource Observer is in an active OEDEO cycle. The hardware monitors (CPU Monitor, Memory Monitor, Storage Monitor) are writing metrics to the State Repository. The pressure thresholds are defined in the Capability Model and recorded in the `capability` state category. |
| **Postcondition** | When a resource metric crosses a pressure threshold (WARNING, CRITICAL), the Resource Observer publishes a `ResourcePressure` event with type, level, current value, and threshold. The event is published within one observation cycle of the threshold crossing. |
| **Failure mode** | If the Resource Observer fails to meet its observation cycle deadline — due to resource starvation of its own — it logs the missed cycle and re-enters its Observe phase immediately. If consecutive cycles are missed, the Resource Observer publishes a `FailureDetected` event with type `OBSERVER_CYCLE_MISSED` and severity `RECOVERABLE`. The system continues operating with the last known resource state, which may be stale. |
| **Observability** | Pressure detection latency is observable through the Event Bus log. An observer can compare the timestamp of a resource metric crossing a threshold (derived from hardware metric state changes) with the timestamp of the subsequent `ResourcePressure` event. The delta is the detection and publication latency. |

### 9.2 RSO-SCH-002: Accurate Resource State

| Field | Specification |
|-------|---------------|
| **Contract ID** | RSO-SCH-002 |
| **Provider** | Resource Observer (RT-03) |
| **Consumer** | Scheduler (RT-02) |
| **Guarantee** | The Resource Observer guarantees that the resource state it publishes through the `capability` state category accurately reflects the actual resource availability at the time of observation. Accuracy means that the resource budgets reported in `capability` are derived from the most recent hardware metric readings and incorporate any pending resource allocations and deallocations known to the Memory Manager. The Scheduler can rely on the `capability` state as the definitive source of resource availability for making dispatch decisions. The Resource Observer does not introduce artificial margins, safety buffers, or estimation errors beyond those explicitly defined in the resource model. |
| **Precondition** | The hardware monitors have written recent metric values to the State Repository. The Memory Manager has recorded current allocations in `memory_allocation`. |
| **Postcondition** | The `capability` state category has been updated with current resource budgets: memory budget (available RAM, VRAM), compute budget (CPU threads, GPU availability), storage budget (available disk space). The budgets reflect the most recent observations and allocations. |
| **Failure mode** | If the Resource Observer cannot read hardware metrics — because the monitors have not written recent data, or the State Repository is unresponsive — it does not update the `capability` category. The last known resource state remains in effect. The observer logs the read failure and retries on the next cycle. If read failures persist for more than three consecutive cycles, the Resource Observer publishes a `FailureDetected` event with type `RESOURCE_OBSERVATION_FAILURE` and severity `CRITICAL`. |
| **Observability** | Resource state accuracy is observable by comparing the `capability` values against the raw hardware metrics in `cpu_metrics`, `memory_metrics`, and `storage_metrics`. An auditor can independently compute resource budgets from the raw metrics and verify that the `capability` values match the expected output of the budget computation function. |

### 9.3 RSO-MEM-003: Non-Allocating Observation

| Field | Specification |
|-------|---------------|
| **Contract ID** | RSO-MEM-003 |
| **Provider** | Resource Observer (RT-03) |
| **Consumer** | Memory Manager (RT-07) |
| **Guarantee** | The Resource Observer guarantees that its observation activities never allocate memory or other resources beyond a pre-allocated, fixed-size working set. The observer reads hardware metrics from the State Repository (which requires no allocation), evaluates pressure conditions (which operates on stack-allocated data), and publishes events (which are fixed-size payloads). The observer does not allocate memory for data aggregation, history tracking, or predictive computation. It does not cache observations across cycles. It does not spawn threads, open file handles, or acquire locks beyond those required for its OEDEO cycle. This guarantee satisfies invariant INV-RS-001 (Resource Observation Never Allocates Resources) and ensures that the act of observation does not perturb the resource state being measured. |
| **Precondition** | The Resource Observer is entering its Observe phase. All data structures used for observation are pre-allocated at initialization. |
| **Postcondition** | The observation and evaluation cycle has completed without allocating additional memory. The Resource Observer's memory footprint is unchanged from its pre-observation state. |
| **Failure mode** | If the Resource Observer's pre-allocated working set is insufficient for its observation cycle — a condition that should not occur under correct operation — the observer does not dynamically allocate additional resources. Instead, it skips the current observation cycle, logs the condition, and re-enters its Observe phase on the next cycle. It publishes a `FailureDetected` event with type `OBSERVER_WORKING_SET_EXCEEDED` and severity `RECOVERABLE`. |
| **Observability** | Non-allocating behavior is observable through the `memory_allocation` state category. An auditor can verify that the Resource Observer's allocation record remains constant — no new allocations, no increase in working set size — during observation cycles. |

---

## 10. Memory Manager Contracts

The Memory Manager (RT-07) is the subsystem responsible for allocating and deallocating memory within resource budgets and detecting and responding to memory pressure. It provides two contracts that govern its interactions with the Execution Engine and Resource Observer.

### 10.1 MEM-EE-001: Allocation Within Budget

| Field | Specification |
|-------|---------------|
| **Contract ID** | MEM-EE-001 |
| **Provider** | Memory Manager (RT-07) |
| **Consumer** | Execution Engine (RT-04) |
| **Guarantee** | The Memory Manager guarantees that it will grant allocation requests from the Execution Engine only when sufficient budget is available in the appropriate memory domain (execution, visualization, explanation, or system). The Memory Manager tracks all active allocations in the `memory_allocation` state category and computes the remaining available budget as the difference between the current budget ceiling (from `capability`) and the sum of all active allocations. When the Execution Engine requests an allocation, the Memory Manager evaluates the request against the available budget. If sufficient budget exists, the allocation is granted and recorded. If insufficient budget exists, the Memory Manager may trigger reclamation of reclaimable memory (Section 5 of MEMORY_MODEL.md) and retry the evaluation before denying the request. The Execution Engine can rely on granted allocations being available for the duration of the allocating step's execution. |
| **Precondition** | The Execution Engine has submitted a memory allocation request to the Memory Manager through the State Repository. The `capability` category contains the current memory budget. The `memory_allocation` category records all currently active allocations. |
| **Postcondition** | If the allocation is granted, a new entry is added to `memory_allocation` with the allocation size, owning subsystem, purpose, and timestamp. If the allocation is denied, no entry is added, and the Execution Engine receives a denial signal through the State Repository. |
| **Failure mode** | If the Memory Manager cannot grant an allocation request even after reclamation, it denies the request and publishes a `ResourcePressure` event with type `MEMORY_ALLOCATION_DENIED` and severity `WARNING` or `CRITICAL` depending on the pressure level. The Execution Engine is expected to handle the denial by adapting its memory usage (reducing batch size, releasing caches) or by failing the current step gracefully. |
| **Observability** | Allocation decisions are observable through the `memory_allocation` state category, which records every grant, denial, and reclamation action. An observer can verify that total allocated memory never exceeds the budget ceiling defined in `capability`. |

### 10.2 MEM-RSO-002: Pressure Notification

| Field | Specification |
|-------|---------------|
| **Contract ID** | MEM-RSO-002 |
| **Provider** | Memory Manager (RT-07) |
| **Consumer** | Resource Observer (RT-03) |
| **Guarantee** | The Memory Manager guarantees that it notifies the Resource Observer of memory pressure conditions that require attention. The Memory Manager monitors the ratio of allocated memory to available budget. When the ratio exceeds the WARNING threshold (75% of budget) or the CRITICAL threshold (90% of budget), the Memory Manager publishes a `ResourcePressure` event with resource type `MEMORY`, the pressure level, the current allocation and budget values, and the recommended response (reclaim, degrade, or halt). The Resource Observer receives this event and may update the `capability` category or initiate broader system-level responses. The Memory Manager also notifies the Resource Observer when pressure is relieved — when allocations are released and the ratio falls below the recovery threshold — enabling the system to restore normal operation. |
| **Precondition** | The Memory Manager's OEDEO cycle has completed its Evaluate phase, determining that memory pressure has crossed a notification threshold. Alternatively, a previously elevated pressure condition has been relieved. |
| **Postcondition** | A `ResourcePressure` event has been published with the current pressure level, allocation ratio, and recommended response. The `memory_allocation` category has been updated to reflect any reclamation actions taken in response to the pressure. |
| **Failure mode** | If the Memory Manager cannot publish a pressure notification due to an Event Bus failure, it continues to monitor pressure internally. On the next OEDEO cycle, it re-evaluates pressure and attempts to publish again. If pressure escalates to the CRITICAL level without successful notification, the Memory Manager writes a critical pressure indicator to `memory_allocation` that the Resource Observer can read during its next observation cycle. |
| **Observability** | Pressure notifications are observable through the Event Bus log (`ResourcePressure` events) and through the `memory_allocation` state category, which records the allocation ratio at each notification. An observer can verify that notifications are published when thresholds are crossed and that the notified levels match the actual allocation state. |

---

## 11. Pipeline Planner Contracts

The Pipeline Planner (RT-01) is the subsystem responsible for decomposing selected strategies into executable pipeline structures with dependency graphs, resource estimates, and checkpoint placement plans. It provides two contracts that govern its interactions with the Scheduler and Checkpoint System.

### 11.1 PLN-SCH-001: Valid Pipeline Structure

| Field | Specification |
|-------|---------------|
| **Contract ID** | PLN-SCH-001 |
| **Provider** | Pipeline Planner (RT-01) |
| **Consumer** | Scheduler (RT-02) |
| **Guarantee** | The Pipeline Planner guarantees that every pipeline structure it writes to the `pipeline` state category is internally valid. Validity means that the pipeline satisfies five structural properties: (a) every step has a defined operation type drawn from the set of operations recognized by the Execution Engine; (b) every step has declared resource requirements — memory footprint, compute estimate, storage estimate, and any specialized resource needs; (c) the dependency graph is acyclic — no step depends on itself directly or transitively; (d) the pipeline has at least one step and at most the maximum step count defined in system configuration; and (e) the first step in the pipeline has no unresolved dependencies (all its inputs are either initial data or user-provided). The Scheduler can rely on the pipeline structure being structurally sound and ready for dispatch without additional validation beyond cycle detection. |
| **Precondition** | A strategy has been selected by the user (via `StrategySelected` event). The Pipeline Planner has completed its OEDEO cycle, transforming the strategy into a step sequence. |
| **Postcondition** | The `pipeline` state category contains the complete pipeline structure: an ordered list of steps, each with operation type, parameters, resource requirements, and dependency declarations. A `PipelineGenerated` event has been published with the step count. |
| **Failure mode** | If the Pipeline Planner cannot produce a valid pipeline — because the strategy cannot be decomposed into recognized operations, because the resource requirements exceed the `capability` budget at planning time, or because the strategy definition is incomplete — it does not write to the `pipeline` category. It publishes a `FailureDetected` event with type `PIPELINE_PLANNING_FAILURE` and severity `FATAL`. The user is notified through the Workspace Manager. |
| **Observability** | Pipeline validity is observable through the `pipeline` state category. An observer can independently verify each of the five validity properties by reading the pipeline structure. The step count, operation types, and dependency graph are all explicitly recorded and verifiable. |

### 11.2 PLN-CKP-002: Checkpoint Placement Plan

| Field | Specification |
|-------|---------------|
| **Contract ID** | PLN-CKP-002 |
| **Provider** | Pipeline Planner (RT-01) |
| **Consumer** | Checkpoint System (RT-05) |
| **Guarantee** | The Pipeline Planner guarantees that the pipeline structure includes a complete checkpoint placement plan. The checkpoint plan specifies, for each step in the pipeline, whether a checkpoint should be created after that step completes. The plan follows placement rules: a checkpoint is placed after every step that performs an irreversible operation (model training commit, data transformation that modifies workspace copy, parameter save); a checkpoint is placed at natural pipeline boundaries (after preprocessing, after model training, after evaluation); a checkpoint is placed before any step whose estimated execution duration exceeds 30 minutes; and at least one checkpoint exists in every pipeline, regardless of step count. The Checkpoint System can rely on the checkpoint plan as its guide for step-boundary checkpoint triggers, supplementing it with time-interval and event-triggered checkpoints as needed. |
| **Precondition** | The Pipeline Planner has completed its pipeline decomposition. The step sequence and step parameters are defined. The estimated duration per step is computed from the strategy definition and dataset profile. |
| **Postcondition** | The `pipeline` state category includes a checkpoint plan — an annotation on each step indicating whether a checkpoint is expected after that step's completion. The plan satisfies the minimum checkpoint density requirements defined in the checkpoint placement policy (CHECKPOINT_MODEL.md Section 8). |
| **Failure mode** | This contract has no failure mode. The checkpoint placement plan is an advisory output that the Checkpoint System may supplement or override. If the Pipeline Planner cannot determine placement for a particular step — for example, because the step's estimated duration is unknown — it defaults to placing a checkpoint after that step (conservative default). |
| **Observability** | The checkpoint plan is observable through the `pipeline` state category. Each step's metadata includes a `checkpoint_after` flag. An auditor can verify that the plan satisfies the minimum checkpoint density requirements independently. |

---

## 12. Cross-Cutting Contracts

The State Repository and Event Bus are cross-cutting infrastructure components that provide guarantees to every subsystem in the ALR. These contracts are enforced by the Runtime Kernel and are not owned by any single runtime subsystem.

### 12.1 SR-ALL-001: Snapshot Isolation for Observers

| Field | Specification |
|-------|---------------|
| **Contract ID** | SR-ALL-001 |
| **Provider** | State Repository (kernel-owned infrastructure) |
| **Consumer** | All subsystems |
| **Guarantee** | The State Repository guarantees that every read operation — whether performed as part of a subsystem's Observe phase, as a checkpoint capture, or as an audit query — returns a consistent snapshot of the requested state categories at a single logical point in time. Snapshot isolation means that a reader never observes partial writes, cross-category version mismatches, or in-progress state transitions. When a subsystem reads multiple state categories in a single Observe phase, all returned values are from the same logical time — there exists a moment at which all returned category versions were simultaneously the active versions. The State Repository achieves this through version-based snapshot reads: a read request specifies the desired snapshot version (or requests the latest), and the repository returns state as of that version, with the guarantee that no write in progress at the time of the request affects the returned data. |
| **Precondition** | A subsystem initiates a read operation on one or more state categories during its Observe phase, or the Checkpoint System initiates a read for checkpoint capture. |
| **Postcondition** | The returned state values represent a consistent, committed snapshot. All categories read in a single request are from the same logical time. No partially written or in-progress state is visible. |
| **Failure mode** | If the State Repository cannot provide a consistent snapshot — due to a corruption of the version index or an internal inconsistency — it returns an error to the requesting subsystem instead of returning potentially inconsistent data. The subsystem handles the read failure as an observation failure, logs the event, and retries on its next OEDEO cycle. If read failures persist, the subsystem may publish a `FailureDetected` event. |
| **Observability** | Snapshot isolation is observable through the version metadata attached to every state category. An observer can verify that a snapshot read returned state from a consistent version set by examining the version numbers. |

### 12.2 SR-ALL-002: One-Writer Enforcement

| Field | Specification |
|-------|---------------|
| **Contract ID** | SR-ALL-002 |
| **Provider** | State Repository (kernel-owned infrastructure) |
| **Consumer** | All subsystems |
| **Guarantee** | The State Repository guarantees that every state category has exactly one designated primary writer and that writes from any other subsystem are silently rejected. The write-access control map is established at system initialization from the state ownership matrix (defined in STATE_FLOW.md Section 8) and is immutable during system operation. When a write request arrives, the State Repository verifies the requester's identity against the access control map for the target category. If the requester is the designated primary writer, the write proceeds atomically and is committed. If the requester is not the designated writer, the write is rejected, a violation is logged with full context (source subsystem, target category, attempted write, timestamp), and no state is modified. This guarantee enforces invariant INV-ST-002 (One Primary Writer Per State Category) at the kernel level and prevents write conflicts, race conditions, and state corruption from unauthorized writes. |
| **Precondition** | A subsystem submits a write request to the State Repository for a specific state category. |
| **Postcondition** | If the subsystem is the designated primary writer, the write is committed, the category version is incremented, and observers see the updated state. If the subsystem is not the designated primary writer, the write is rejected, the category state is unchanged, and a violation is logged. |
| **Failure mode** | This contract has no failure mode. The access control mechanism is absolute and cannot be overridden. If the access control map itself is corrupted — a kernel-level failure — the Runtime Kernel detects the corruption during its OEDEO cycle and initiates recovery from the most recent checkpoint that contains a valid access control map. |
| **Observability** | One-writer enforcement is observable through the State Repository access control logs. Every rejected write is logged with the source subsystem, target category, and timestamp. An auditor can verify that no category has been written by more than one subsystem by examining the write history. |

### 12.3 EB-ALL-001: At-Most-Once Delivery

| Field | Specification |
|-------|---------------|
| **Contract ID** | EB-ALL-001 |
| **Provider** | Event Bus (kernel-owned infrastructure) |
| **Consumer** | All subsystems |
| **Guarantee** | The Event Bus guarantees that every event published to the bus is delivered to each subscriber at most once. Delivery is best-effort: the Event Bus does not guarantee delivery, does not retry failed deliveries, and does not provide acknowledgment of receipt. An event may be lost if a subscriber's event queue is full, if the subscriber is not actively listening, or if a transient failure occurs between publication and delivery. Subscribers must not assume that they will receive every event; they must verify state from the State Repository upon receipt of any event and must be prepared to detect missed events through observation polling. This guarantee satisfies invariant INV-CM-004 (At-Most-Once Event Delivery) and ensures that the Event Bus remains a lightweight notification mechanism without the complexity of delivery guarantees, retransmission protocols, or acknowledgment tracking. |
| **Precondition** | A subsystem publishes an event to the Event Bus. The event conforms to the event schema defined in EVENT_MODEL.md Section 5: it has a unique identifier, a valid event type from the catalog, a source identifier, a timestamp, a version number, a TTL, and a payload not exceeding 256 bytes. |
| **Postcondition** | The Event Bus has attempted to deliver the event to every subscriber registered for that event type. Each subscriber that receives the event receives it exactly once. No subscriber receives the event more than once. |
| **Failure mode** | If the Event Bus itself experiences a failure — a queue overflow, a routing table corruption, or an internal error — events in transit may be lost. The Event Bus does not attempt to recover lost events; they are simply not delivered. The bus self-recovers by transitioning to its next OEDEO cycle, where it resumes normal operation with the remaining queued events. Subscribers detect missed events through state observation on their next cycle. |
| **Observability** | At-most-once delivery is observable through the Event Bus delivery logs, which record each delivery attempt and its outcome (delivered, queued full, subscriber unavailable). An auditor can verify that no event is delivered more than once to any subscriber by examining the delivery records. |

### 12.4 EB-ALL-002: Event Ordering Per Publisher

| Field | Specification |
|-------|---------------|
| **Contract ID** | EB-ALL-002 |
| **Provider** | Event Bus (kernel-owned infrastructure) |
| **Consumer** | All subsystems |
| **Guarantee** | The Event Bus guarantees that events published by a single publisher are delivered to each subscriber in the order in which they were published. If publisher A publishes event X followed by event Y, every subscriber that receives both X and Y receives X before Y. This guarantee applies within each publisher-subscriber pair: events from different publishers may be interleaved in any order, but the per-publisher sequence is preserved. The Event Bus achieves this by maintaining per-publisher sequence queues and delivering events from each queue in FIFO order. Subscribers can rely on the event sequence from any single publisher reflecting the temporal order of the publisher's state changes. This guarantee satisfies the per-publisher partial ordering property defined in EVENT_MODEL.md Section 8. |
| **Precondition** | A publisher submits multiple events to the Event Bus in sequence. Each event carries the publisher's monotonically increasing version number. |
| **Postcondition** | Events are delivered to each subscriber in the order of their version numbers within each publisher's sequence. A subscriber that receives events from publisher A with version N and N+1 always receives version N before version N+1. |
| **Failure mode** | If the per-publisher queue is corrupted or if events must be re-routed due to a routing table update, the Event Bus may temporarily suspend delivery from the affected publisher's queue. During suspension, no events from that publisher are delivered. Once the queue is restored, delivery resumes from the first undelivered event in sequence order. Events are never delivered out of sequence from a single publisher. |
| **Observability** | Event ordering is observable through the version numbers carried by each event. A subscriber that receives events from publisher A can verify ordering by checking that the version numbers are monotonically increasing within the received sequence. |

---

## 13. Contract Violation Protocol

When a contract is violated — a provider fails to deliver its guarantee, or a consumer operates outside the preconditions — the runtime follows a formal five-stage protocol that ensures consistent handling across all contracts, all subsystems, and all severity levels. This protocol is derived from and extends the Invariant Violation Protocol defined in RUNTIME_INVARIANTS.md Section 4.

### 13.1 Stage 1: Violation Detection

A contract violation may be detected through three distinct paths, each mapped to a specific detection mechanism:

**Consumer Detection.** The consumer of a contract detects that the provider's guarantee has not been met. For example, the Execution Engine (consumer of SCH-CLK-001) detects that steps are being dispatched out of order. The consumer performs this detection during its Observe Again phase by reading the state categories that reflect the provider's behavior and comparing the observed state against the expected state defined by the contract's postcondition.

**Cross-Check Detection.** An independent monitoring subsystem — typically the Runtime Kernel during its OEDEO cycle — performs cross-checks that verify contracts between pairs of subsystems. The kernel reads the state categories of both provider and consumer and evaluates whether the contract's postcondition holds. For example, the kernel can verify EE-RSR-006 by comparing the Execution Engine's resource consumption (from `execution_metrics`) against the resource budget (from `capability` and `step_status`).

**Self-Detection.** The provider detects that it cannot fulfill its guarantee before the consumer relies on it. For example, the Checkpoint System detects that a checkpoint write is failing and transitions to FAILED before any consumer attempts to read the incomplete checkpoint. Self-detection is the preferred detection path because it enables the provider to fail gracefully before violating the contract externally.

Upon detection, the detecting entity produces a structured violation record containing: the contract ID of the violated contract, the detecting subsystem, the observed state at detection time, the violated guarantee (with specific references to the contract's guarantee clause), and a timestamp.

### 13.2 Stage 2: Event Publication

Upon detecting a contract violation, the detecting entity publishes a `FailureDetected` event on the Event Bus. The event payload, which must not exceed 256 bytes (INV-CM-003), includes:

- **source**: The detecting subsystem identifier.
- **type**: `CONTRACT_VIOLATION`.
- **severity**: One of `RECOVERABLE` (the violation can be resolved through standard recovery), `DEGRADABLE` (execution can continue with reduced guarantees), or `FATAL` (execution cannot continue safely).
- **context**: The contract ID (e.g., `SCH-CLK-001`) and a brief description of the observed violation. Detailed violation data is written to the decision log and the State Repository's violation tracking category.

The severity determination follows these guidelines: a violation that prevents the consumer from making progress (e.g., no step dispatch) is FATAL. A violation that produces incorrect but non-catastrophic behavior (e.g., stale resource state) is DEGRADABLE. A violation that can be resolved by retry or recovery (e.g., a failed checkpoint write) is RECOVERABLE.

### 13.3 Stage 3: Recovery Manager Assessment

The Recovery Manager receives the `FailureDetected` event and initiates a structured assessment of the contract violation:

1. **Confirm the violation.** The Recovery Manager reads the relevant state categories from the State Repository to confirm that the violation is genuine — not a false positive from stale observation or a transient condition that has self-resolved.

2. **Classify the violation.** The Recovery Manager determines whether the violation is a provider failure (the provider could not deliver its guarantee), a precondition violation (the consumer operated outside the contract's preconditions), or an infrastructure failure (the State Repository or Event Bus failed to deliver a cross-cutting guarantee).

3. **Determine affected contracts.** Some contract violations cascade. A violation of SR-ALL-002 (one-writer enforcement) may cause violations of every contract that depends on state integrity. The Recovery Manager traces the dependency graph of affected contracts.

4. **Select a response path.** Based on the severity, classification, and cascade analysis, the Recovery Manager selects one of the three paths defined in Stage 4.

### 13.4 Stage 4: Violation Handling

The Recovery Manager selects one of three handling paths based on its assessment:

**Retry Path (RECOVERABLE severity).** The provider is asked to retry the failed operation. For example, if CKP-EE-001 (atomic checkpoint creation) failed due to a transient storage error, the Checkpoint System retries the checkpoint creation. The retry uses the same preconditions and the same state snapshot. If the retry succeeds, the violation is resolved. If three consecutive retries fail, the violation escalates to the Degrade path.

**Degrade Path (DEGRADABLE severity).** The affected contract is temporarily relaxed or replaced with a weaker guarantee. For example, if RSO-SCH-002 (accurate resource state) cannot be fulfilled because hardware monitors are not updating, the Scheduler operates with stale resource state, applying a conservative margin to all dispatch decisions. The degradation is logged and the user is notified through the Workspace Manager. The contract is restored to full strength when the underlying condition is resolved.

**Fail Path (FATAL severity).** Execution cannot continue safely. The Recovery Manager transitions the runtime to FAILED state, preserves the current state as a diagnostic snapshot, publishes a `RecoveryFailed` event with full context, and notifies the user through the Workspace Manager. The runtime halts and awaits user intervention. The user may choose to restore from a previous checkpoint or abandon the current session.

### 13.5 Stage 5: Post-Violation Audit

After the violation is resolved — through retry, degradation, or fatal transition — a permanent record is preserved in the runtime's decision log. The record includes:

- Contract ID and description (from the contract definition in this document)
- Detection timestamp and detecting subsystem
- Classification (provider failure, precondition violation, or infrastructure failure)
- Severity determination and rationale
- Handling path taken (retry, degrade, or fail)
- Resolution outcome (resolved, degraded, or fatal)
- Post-resolution state verification result
- Checkpoint identifier (if a checkpoint was used for recovery)

These audit records are accessible through the Explanation Renderer, are included in session reports generated by the Report Generator (UL-06), and are available for post-mortem analysis by system architects and maintainers.

---

## 14. Contract Verification

Contracts are not theoretical commitments — they are verified at runtime through a layered verification architecture that ensures every guarantee is observable, checkable, and enforceable.

### 14.1 Automated Cross-Checks

The Runtime Kernel performs automated cross-checks during its OEDEO cycle. Each cross-check reads the state categories of the provider and consumer, evaluates whether the contract's postcondition holds, and logs the result. Cross-checks are executed for all contracts where the kernel has access to the relevant state categories. The cross-check schedule is deterministically defined: high-criticality contracts (those with FATAL failure modes) are checked every cycle; standard contracts are checked every N cycles (configurable, default: 10); low-criticality contracts are checked on a sampling basis.

If a cross-check fails, the kernel follows the Contract Violation Protocol (Section 13) with the kernel as the detecting entity.

### 14.2 OEDEO Observe Again Verification

Every subsystem performs contract verification during its Observe Again phase — the final phase of each OEDEO cycle. After executing its action, the subsystem reads the post-execution state and verifies that any guarantees it relies on are still intact. For example, after dispatching a step, the Scheduler's Observe Again phase reads `capability` to confirm that the resource contract is still valid. After writing chart state, the Visualization Manager's Observe Again phase reads `execution_state` to confirm that the chart state is still consistent with execution state.

Observe Again verification is the primary defense against contract violations because it catches failures early — before the next OEDEO cycle — and because every subsystem participates in it automatically as part of its lifecycle.

### 14.3 State Consistency Audits

The State Repository's version-based architecture enables automated state consistency audits. An audit tool — which may be the Runtime Kernel or an external verification system — reads the version histories of all state categories and verifies that cross-category consistency holds. For example, an audit can verify that every chart state in `chart_states` references an `execution_state` version that exists in the `execution_state` version history. If a chart state references a non-existent execution state version, the audit flags a violation of VIZ-USR-003.

State consistency audits can be performed online (during execution, as a background process) or offline (after execution, on the full state history). Online audits run at reduced frequency to avoid interfering with execution.

### 14.4 Event Delivery Confirmation

The Event Bus's delivery logs are periodically audited to verify that events were delivered according to the contracts EB-ALL-001 (at-most-once) and EB-ALL-002 (per-publisher ordering). An audit tool reads the delivery log and verifies that no event is recorded as delivered more than once to any subscriber, and that events from each publisher are delivered in sequence order. Violations of these contracts are rare and indicate a kernel-level defect that requires immediate attention.

---

## 15. Relationship with Runtime Documents

This document is part of a family of runtime specification documents that collectively define the behavior of the Autonomous Learning Runtime. Each document addresses a distinct architectural concern, and all documents are mutually consistent and traceable to the frozen SAS v1.0 architecture and the approved SBRC v1.0 blueprint.

### 15.1 Runtime Contract Dependencies

The following table lists every document that this document references or that references this document, together with the nature of the relationship.

| Document | Relationship |
|----------|-------------|
| **ARCHITECTURE.md** | Defines the subsystem decomposition and layer boundaries within which all contracts operate. Every provider and consumer in this document is a subsystem identified in ARCHITECTURE.md Section 4. |
| **RUNTIME_KERNEL.md** | The kernel is the enforcement authority for cross-cutting contracts (Section 12) and the executor of the Contract Violation Protocol (Section 13). Kernel guarantees (Section 4 of RUNTIME_KERNEL.md) are the foundation upon which runtime contracts are built. |
| **RUNTIME_INVARIANTS.md** | Contracts enforce invariants. Every contract in this document is traceable to one or more invariants in RUNTIME_INVARIANTS.md. For example, EE-RSR-006 enforces INV-RS-001, and SR-ALL-002 enforces INV-ST-002. The Contract Violation Protocol (Section 13) extends the Invariant Violation Protocol (RUNTIME_INVARIANTS.md Section 4). |
| **SUBSYSTEM_INTERACTION.md** | Defines every subsystem's responsibilities, dependencies, observed events, and produced events. Contracts formalize the guarantees implicit in these interactions. The provider-consumer pairs in this document are derived from the dependency relationships documented in SUBSYSTEM_INTERACTION.md. |
| **STATE_FLOW.md** | Defines state categories, ownership, and mutation rules. Contracts reference state categories as the mechanism through which guarantees are observed and verified. The one-writer enforcement contract (SR-ALL-002) directly implements the state ownership matrix defined in STATE_FLOW.md Section 8. |
| **EVENT_MODEL.md** | Defines event types, publishers, subscribers, and delivery semantics. Contracts reference events as notification mechanisms and as verification points. The Event Bus contracts (EB-ALL-001, EB-ALL-002) formalize the delivery properties defined in EVENT_MODEL.md Section 8. |
| **DECISION_FLOW.md** | Defines decision ownership across subsystems. Contracts provide the guarantee framework within which decisions are made. A subsystem that owns a decision (DECISION_FLOW.md) also owns the contracts that govern how that decision is executed and observed. |
| **OEDEO_RUNTIME.md** | Defines the universal OEDEO lifecycle. Contracts specify what each subsystem guarantees during its Execute phase and what it observes during its Observe and Observe Again phases. |
| **SCHEDULER_MODEL.md** | Defines the scheduling architecture, task lifecycle, and dispatch protocol. The Scheduler contracts (Section 3) formalize guarantees that are implicit in the scheduling model. |
| **EXECUTION_ENGINE.md** | Defines the execution state machine and adaptive execution model. The Execution Engine contracts (Section 4) formalize the engine's commitments to other subsystems. |
| **CHECKPOINT_MODEL.md** | Defines checkpoint lifecycle, consistency, and atomicity. The Checkpoint System contracts (Section 5) formalize the guarantees defined in CHECKPOINT_MODEL.md. |
| **RECOVERY_MODEL.md** | Defines failure taxonomy, recovery strategies, and lifecycle. The Recovery Manager contracts (Section 6) formalize recovery guarantees that are architectural commitments in RECOVERY_MODEL.md. |
| **VISUALIZATION_RUNTIME.md** | Defines visualization lifecycle, timelines, and synchronization. The Visualization Manager contracts (Section 7) formalize the non-blocking and consistency guarantees from VISUALIZATION_RUNTIME.md. |
| **EXPLANATION_RUNTIME.md** | Defines explanation generation, delivery, and governance. The Runtime Experience Generator contracts (Section 8) formalize the non-interference and state-reference guarantees from EXPLANATION_RUNTIME.md. |
| **RESOURCE_MODEL.md** | Defines resource types, budgets, pressure levels, and adaptation. The Resource Observer contracts (Section 9) formalize resource observation guarantees. |
| **MEMORY_MODEL.md** | Defines memory lifecycle, allocation, and reclamation. The Memory Manager contracts (Section 10) formalize allocation and pressure notification guarantees. |
| **PIPELINE_RUNTIME.md** | Defines pipeline decomposition and step composition. The Pipeline Planner contracts (Section 11) formalize pipeline validity and checkpoint placement guarantees. |
| **STATE_MACHINE.md** | Defines the global state machine and subsystem state machines. Contracts reference state machine transitions as preconditions and postconditions. |
| **SYSTEM_FLOW.md** | Defines the flow of control and data during operation. Contracts specify the guarantees at each flow boundary. |
| **SYSTEM_BLUEPRINT_SUMMARY.md** | The SBRC v1.0 blueprint is the approving authority for all architectural contracts. Every contract in this document is consistent with the blueprint summary. |
| **ARCHITECTURE_FREEZE_REPORT.md** | Documents the frozen state of SAS v1.0. All contracts in this document operate within the frozen architecture and would require an architectural revision to modify. |
| **ENGINE_SPEC.md** | Provides the engine-level specification that the Execution Engine contracts operationalize. |
| **SYSTEM_CONTEXT.md** | Defines the system boundaries. Contracts operate within the Runtime Layer and cross-cutting infrastructure, consistent with the layer definitions in SYSTEM_CONTEXT.md. |
| **QUALITY_ATTRIBUTES.md** | Defines quality attributes (reliability, recoverability, determinism). Contracts are the mechanism through which these quality attributes are guaranteed at the inter-subsystem level. |
| **TERMINOLOGY.md** | Defines the consistent vocabulary used throughout all documents. This document uses terminology consistent with TERMINOLOGY.md. |

### 15.2 Document Classification

This document is classified as a Runtime Specification in the ALR document series. It is authoritative for all inter-subsystem contracts within the Runtime Layer and for the cross-cutting contracts provided by the State Repository and Event Bus. Contracts defined in this document are frozen under SAS v1.0 and approved under SBRC v1.0. Any modification to a contract — including changes to guarantees, preconditions, postconditions, or failure modes — requires a formal architectural revision through the ALR document governance process.

---

*End of RUNTIME_CONTRACTS.md — Document ID: ALR-RT-CT-001 | Revision: v1.0 | Status: APPROVED | Architecture: SAS v1.0 FROZEN | Blueprint: SBRC v1.0 APPROVED*
