# SCHEDULER MODEL
## Scheduling Architecture, Task Lifecycle, and Dispatch Protocol — Autonomous Learning Runtime Blueprint v1.0

| Attribute | Value |
|---|---|
| **Document ID** | ALR-RT-SC-001 |
| **Revision** | v1.0 |
| **Status** | APPROVED |
| **Architecture Layer** | Runtime (RT-02 Scheduler) |
| **Governing Paradigm** | OEDEO (Observe → Evaluate → Decide → Execute → Observe Again) |
| **Writing Style** | Professional Runtime Specification |
| **Cross-References** | RUNTIME_KERNEL.md, OEDEO_RUNTIME.md, STATE_MACHINE.md, EXECUTION_LIFECYCLE.md, RESOURCE_MODEL.md, CAPABILITY_MODEL.md, PIPELINE_RUNTIME.md, DECISION_FLOW.md, EVENT_MODEL.md, STATE_FLOW.md, SYSTEM_FLOW.md, RUNTIME_INVARIANTS.md |

---

### 1. Purpose

A formal scheduling model is necessary for deterministic execution in the Autonomous Learning Runtime because the Scheduler (RT-02) occupies the architectural boundary between planning and execution. The Pipeline Planner (RT-01) produces a static, dependency-resolved sequence of steps. The Execution Engine (RT-04) consumes individual steps and transforms them into computation. The Scheduler stands between them as the gatekeeper that determines when each step crosses from the planned domain into the executing domain.

Without a formal scheduling model, the following failure modes would be architecturally possible, and in practice inevitable:

**Non-deterministic dispatch ordering.** If the Scheduler's dispatch decisions depended on timing, resource availability at arbitrary moments, or heuristics that are not fully specified, identical pipelines executed against identical initial state could produce different step execution orders. This would violate the determinism invariant (INV-DT-001) that is the foundation of ALR's reproducibility guarantee. A student executing the same analysis on the same dataset must observe the same step sequence, the same intermediate results, and the same final outcome regardless of when or under what system conditions the execution occurs.

**Unbounded queuing without progress guarantee.** If the Scheduler accepted steps into its queue but lacked a formal dispatch policy, steps could remain queued indefinitely while the system appears idle. The user would observe no progress, no error, and no explanation. This condition — silent starvation — is architecturally unacceptable in a system that prides itself on observability and explainability. Every READY step must have a bounded path to DISPATCHED, and the user must be able to observe why a step has not yet been dispatched.

**Unmanaged resource contention leading to execution failure.** If the Scheduler dispatched steps without verifying resource sufficiency, the Execution Engine would repeatedly fail with resource exhaustion errors. Each failure would trigger recovery, checkpoint restoration, and retry — a cycle that could repeat indefinitely without making progress. The Scheduler must verify that the required resources are available before dispatch, and it must coordinate with the Resource Observer (RT-03) and the Capability Model to obtain reliable resource guarantees.

**Undetected circular dependencies producing deadlock.** If the dependency graph produced by the Pipeline Planner contained a circular dependency — step A requires step B's output, step B requires step A's output — and the Scheduler had no mechanism to detect this condition, both steps would remain in a WAITING state forever. The pipeline would never progress, and the system would provide no explanation for the stall. Deadlock detection is a non-negotiable property of any scheduling model that accepts dependency graphs.

**Loss of cancellation semantics.** If the user cancelled a pipeline, the Scheduler must ensure that no orphaned steps are dispatched after the cancellation is processed. Without a formal cancellation model, dispatched steps could continue executing after the user believes the pipeline has been terminated, producing partial results that the user neither requested nor expects.

The scheduling model defined in this document prevents all of these failure modes by establishing a formal, deterministic, observable dispatch protocol. Every state of every step is defined. Every transition between states has entry conditions, exit conditions, and an owner. Every priority decision follows explicit rules. Every cancellation path is specified. The Scheduler is not a black box that "figures out" what to do next — it is a deterministic state machine that applies architecturally defined policies to architecturally defined inputs.

---

### 2. Scheduling Philosophy

The scheduling model is governed by five architectural principles that shape every aspect of its behavior. These principles are derived from the SAS v1.0 architecture and the SBRC v1.0 blueprint, and they are frozen for the current revision.

#### 2.1 Sequential Execution (v1)

In the v1 architecture, pipeline steps execute one at a time in pipeline order. The Scheduler dispatches exactly one step at any given moment. No parallel execution of pipeline steps is permitted. This constraint is deliberate and architectural: it eliminates the class of concurrency bugs that arise from parallel step execution, it simplifies the state model (only one step can be in RUNNING at any time), and it ensures that the user can follow the execution sequence step by step without ambiguity.

Sequential execution does not mean that the system as a whole is single-threaded. While the Execution Engine processes one step, other runtime subsystems operate concurrently: the Visualization Manager (RT-08) updates living charts, the Runtime Explanation Generator (RT-09) produces narrative explanations, the Resource Observer (RT-03) monitors hardware conditions, and the Memory Manager (RT-07) governs allocation. Concurrency exists at the subsystem level, but the pipeline step dispatch is strictly serialized.

Future architecture revisions may introduce parallel step execution within a pipeline or across multiple pipelines. Such revisions would require a corresponding revision of this scheduling model, adding parallel dispatch semantics, resource partitioning strategies, and concurrency control mechanisms. For v1, sequential execution is the only permitted dispatch mode.

#### 2.2 Deterministic Ordering

The Scheduler guarantees that the same pipeline, when executed against the same initial state, the same resource conditions, and the same configuration parameters, produces the same step dispatch order on every execution. This guarantee holds regardless of external factors such as system load, wall-clock time, or the order in which events arrive at the Scheduler's Event Bus subscription.

Deterministic ordering is achieved through three mechanisms:

1. **Pipeline order as primary key.** The Pipeline Planner assigns each step a position in the pipeline sequence. The Scheduler uses this position as the primary ordering key. Steps are dispatched in increasing position order. No priority inversion, no resource-based reordering, and no heuristic adjustment can alter the fundamental sequence defined by the pipeline plan.

2. **Deterministic tie-breaking.** In the rare case where two steps have the same pipeline position — a condition that should not occur under correct Pipeline Planner operation but must be handled defensively — the Scheduler breaks the tie using the step identifier, which is assigned deterministically by the Pipeline Planner. The step identifier is a monotonically increasing value within the pipeline scope, and it is unique per step.

3. **State-driven dispatch decisions.** The Scheduler makes no dispatch decision based on timing, polling intervals, or event arrival order. Every dispatch decision is a deterministic function of the current state of the `step_status`, `pipeline`, and `capability` state categories. If these three state categories have identical values across two executions, the Scheduler will make identical dispatch decisions.

#### 2.3 Resource-Aware Dispatch

A step is dispatched only when the Scheduler has verified that sufficient resources are available to complete the step without triggering resource exhaustion. The Scheduler does not dispatch optimistically and rely on the Execution Engine to degrade; it verifies resource sufficiency before dispatch and refuses to dispatch if resources are insufficient.

Resource awareness is not a performance optimization; it is a correctness property. Dispatching a step without resource verification would violate the runtime invariant that execution must not fail due to insufficient resource planning (INV-RS-001, INV-RS-002). The Scheduler must guarantee that every dispatched step has a resource contract — a reservation of the resources it requires — before the step leaves the READY state.

The Scheduler reads resource availability from the `capability` state category, which is maintained by the Capability Model (HW-02) and updated by the Resource Observer (RT-03). The `capability` category includes:

- **Memory budget:** Available RAM and VRAM for the execution session, updated in real time by the Memory Monitor and Memory Manager.
- **Compute budget:** Available CPU cores and GPU compute capacity, accounting for thermal state and frequency scaling.
- **Storage budget:** Available disk space for temporary files, checkpoints, and workspace artifacts.
- **Time budget:** The expected execution time window, which may be constrained by user preferences or system policies.

The Scheduler compares the step's declared resource requirements — which are computed by the Pipeline Planner during pipeline decomposition and stored in the `pipeline` state category — against the current resource budgets in `capability`. If all requirements are within budget, the step is eligible for dispatch. If any requirement exceeds budget, the step remains in the READY state until budgets are sufficient.

#### 2.4 Dependency Resolution

A step is dispatched only when all of its dependencies are satisfied. Dependencies are declared by the Pipeline Planner as part of the pipeline structure and are stored in the `pipeline` state category. The Scheduler evaluates each dependency type independently and does not dispatch until all types are satisfied.

Dependency resolution is the Scheduler's most complex responsibility because dependencies are not homogeneous. A step may depend on another step's data output (DATA dependency), on another step having completed execution in sequence (ORDER dependency), or on resources that become available only after another step completes (RESOURCE dependency). The Scheduler must evaluate each dependency type according to its own semantics and must not dispatch until all are satisfied.

The Scheduler tracks the satisfaction state of each dependency in its internal dependency map, which is derived from the pipeline structure at pipeline initialization time. When a `StepCompleted` event is received, the Scheduler updates its dependency map and re-evaluates the next step's dependency status. This evaluation is triggered by state changes, not by polling — the Scheduler operates in event-driven mode during execution.

---

### 3. Task Lifecycle

Every pipeline step managed by the Scheduler exists in exactly one of nine defined states at any time. These states constitute the complete lifecycle of a step from creation through terminal disposition. No step exists in an undefined or ambiguous state. Every state transition is atomic, deterministic, and observable through the `step_status` state category.

#### 3.1 State: CREATED

| Attribute | Specification |
|---|---|
| **Definition** | The pipeline step has been defined by the Pipeline Planner and written to the `pipeline` state category. The step exists as a node in the pipeline structure with its operation type, parameters, resource requirements, and dependency declarations. The step has not yet been considered by the Scheduler for execution. |
| **Entry Condition** | The Pipeline Planner completes decomposition of the selected strategy and writes the full pipeline structure to the `pipeline` state category. The `PipelineGenerated` event is published on the Event Bus. Every step in the pipeline structure enters the CREATED state simultaneously at the moment the pipeline is committed to the State Repository. |
| **Exit Condition** | The Scheduler reads the pipeline structure from the State Repository, validates its structure, and adds the step to its internal dispatch queue. The step transitions from CREATED to QUEUED. This transition occurs during the Scheduler's first OEDEO cycle after receiving the `PipelineGenerated` event. |
| **Owner** | Pipeline Planner (RT-01) is the primary writer of the `pipeline` state category. The Scheduler (RT-02) reads from this category but does not write to it. The step's state within the `pipeline` category is set to CREATED by the Pipeline Planner. |
| **Event Published** | None. The CREATED state is internal to the pipeline structure and is not broadcast as a separate event. The `PipelineGenerated` event signals that all steps have been created. |

#### 3.2 State: QUEUED

| Attribute | Specification |
|---|---|
| **Definition** | The step has been accepted into the Scheduler's dispatch queue. It is awaiting satisfaction of its dependencies. The step is known to the Scheduler and is tracked in the internal dependency map. The Scheduler evaluates the step's dependencies on each OEDEO cycle or on each relevant state change event. |
| **Entry Condition** | The Scheduler reads the pipeline structure, validates step integrity, and adds the step to its internal queue. A step enters QUEUED when it is initially loaded from the pipeline. A step remains in QUEUED until all its dependencies are satisfied. For the first step in a pipeline, which has no dependencies, the QUEUED state is transient — the step transitions immediately to READY. |
| **Exit Condition** | All dependencies declared by the step are satisfied. The Scheduler evaluates the dependency map and determines that DATA dependencies are resolved (output data exists), ORDER dependencies are resolved (preceding steps completed), and RESOURCE dependencies are resolved (required resources are released). The step transitions from QUEUED to READY. |
| **Owner** | Scheduler (RT-02). The Scheduler owns the `step_status` state category and writes the QUEUED state for each step as it is loaded into the dispatch queue. |
| **Event Published** | None. QUEUED is an internal scheduling state that is observable through the `step_status` state category but does not trigger a separate event. |

#### 3.3 State: READY

| Attribute | Specification |
|---|---|
| **Definition** | All dependencies are satisfied. The step is eligible for dispatch. No dependency-related reason prevents execution. The Scheduler must now evaluate resource sufficiency before dispatching. The step may remain in READY for an extended period if resources are constrained or if a higher-priority step is being dispatched. |
| **Entry Condition** | The Scheduler's dependency map shows all dependencies for this step as SATISFIED. The Scheduler transitions the step's state in `step_status` from QUEUED to READY. This transition occurs immediately upon dependency satisfaction detection, which may happen during an OEDEO cycle or in response to a `StepCompleted` event that resolves a dependency. |
| **Exit Condition** | Two exit paths exist. (a) The Scheduler evaluates resource sufficiency and determines that sufficient resources are available. The step transitions from READY to DISPATCHED. (b) The pipeline is cancelled by the user or the system. The step transitions from READY to CANCELLED. |
| **Owner** | Scheduler (RT-02). The Scheduler owns all transitions involving READY, including the decision to dispatch or to hold. |
| **Event Published** | None. READY is an observable state in `step_status` but does not generate an event. The transition from READY to DISPATCHED generates the `StepDispatched` event. |

#### 3.4 State: DISPATCHED

| Attribute | Specification |
|---|---|
| **Definition** | The step has been dispatched to the Execution Engine. The Scheduler has written the dispatch decision to the `step_status` state category, published the `StepDispatched` event, and transferred responsibility for the step's execution to the Execution Engine. The step is no longer under the Scheduler's control — the Scheduler's role is now to await completion or failure notification. |
| **Entry Condition** | The Scheduler's OEDEO cycle produces a decision to dispatch. The Decide phase has confirmed that dependencies are satisfied, resources are sufficient, and no cancellation or pause is in effect. The Execute phase writes `step_status` = DISPATCHED for the step and publishes `StepDispatched`. The step enters DISPATCHED at the moment the state write is committed to the State Repository. |
| **Exit Condition** | The Execution Engine acknowledges the dispatch and transitions the step to RUNNING. In the v1 architecture, the interval between DISPATCHED and RUNNING is bounded and short — the Execution Engine processes dispatch immediately upon observing `step_status` = DISPATCHED. If the Execution Engine fails before acknowledging dispatch, the step may return to READY or transition to FAILED, depending on the failure type and recovery strategy. |
| **Owner** | Scheduler (RT-02) writes the DISPATCHED state. Execution Engine (RT-04) reads the DISPATCHED state and assumes ownership for execution. |
| **Event Published** | `StepDispatched` is published by the Scheduler with payload `{step_id, operation}`. This event is received by the Execution Engine (which begins execution), the Visualization Manager (which prepares chart updates), and the Workspace Manager (which updates workspace state). |

#### 3.5 State: RUNNING

| Attribute | Specification |
|---|---|
| **Definition** | The step is actively executing. The Execution Engine has received the dispatch, allocated resources, and begun computation. The Scheduler does not interact with the step during RUNNING — it observes progress through the `execution_state` and `execution_metrics` state categories but takes no action until the step completes or fails. |
| **Entry Condition** | The Execution Engine reads `step_status` = DISPATCHED, performs pre-execution validation, allocates resources, and begins computation. The Execution Engine writes `execution_state` = RUNNING for the pipeline session. The step enters RUNNING when the Execution Engine's state machine transitions to RUNNING. |
| **Exit Condition** | One of four terminal conditions: (a) the step completes successfully — execution_state transitions to STEP_COMPLETED and step_status transitions to COMPLETED; (b) the step fails during execution — execution_state transitions to FAILED and step_status transitions to FAILED; (c) the user cancels execution — step_status transitions to CANCELLED; (d) the system initiates cancellation due to resource exhaustion or unrecoverable failure — step_status transitions to CANCELLED. |
| **Owner** | Execution Engine (RT-04). The Scheduler is a passive observer during RUNNING. |
| **Event Published** | None during RUNNING. The `StepCompleted` event is published upon exit to COMPLETED. The `FailureDetected` event is published upon exit to FAILED. |

#### 3.6 State: COMPLETED

| Attribute | Specification |
|---|---|
| **Definition** | The step finished successfully. All operations within the step completed without error. Output data was written to the workspace or state repository as specified by the step's output contract. The step's resource allocation has been released. The step is in a terminal state — no further transitions are possible. |
| **Entry Condition** | The Execution Engine completes the step's computation, writes step results, releases resources, and writes `step_status` = COMPLETED in the State Repository. The `StepCompleted` event is published. The Scheduler receives the event and updates its internal dependency map, marking the completed step's outputs as available for dependent steps. |
| **Exit Condition** | None. COMPLETED is a terminal state. The step remains in COMPLETED for the duration of the pipeline session. If the pipeline is resumed after a pause, completed steps remain marked as COMPLETED. If the pipeline is cancelled after some steps have completed, the completed steps retain their COMPLETED status. |
| **Owner** | Execution Engine (RT-04) writes the COMPLETED state. Scheduler (RT-02) reads COMPLETED to trigger dependency resolution. Checkpoint System (RT-05) observes COMPLETED to trigger step-boundary checkpointing. |
| **Event Published** | `StepCompleted` is published by the Execution Engine with payload `{step_id, status}`. This event drives the Scheduler's next dispatch decision. |

#### 3.7 State: FAILED

| Attribute | Specification |
|---|---|
| **Definition** | The step failed during execution. The failure may be due to resource exhaustion, numerical instability, I/O error, timeout, or any other execution error. The step's state is frozen for diagnostic purposes at the moment of failure. Partial results produced before the failure are preserved. |
| **Entry Condition** | The Execution Engine detects a failure condition during step execution. The Engine writes `step_status` = FAILED, publishes `FailureDetected` with failure context, and transitions its own state machine to FAILED. The step enters FAILED at the moment the state write is committed. |
| **Exit Condition** | Two exit paths exist. (a) The Recovery Manager determines that recovery is possible from the last checkpoint. The step transitions from FAILED to ROLLED_BACK as part of the recovery procedure. (b) The Recovery Manager determines that recovery is not possible. FAILED becomes a terminal state, and the pipeline is marked as failed. |
| **Owner** | Execution Engine (RT-04) writes the FAILED state. Recovery Manager (RT-06) determines the exit path. |
| **Event Published** | `FailureDetected` is published by the Execution Engine with payload `{source, type, severity, context}`. This event is received by the Recovery Manager, which initiates failure assessment. |

#### 3.8 State: CANCELLED

| Attribute | Specification |
|---|---|
| **Definition** | The step was cancelled before completion. Cancellation is a deliberate decision — either by the user or by the system — to terminate the step. It is not a failure. Partial results produced before cancellation are preserved if the cancellation was orderly. |
| **Entry Condition** | A cancellation request is received. The request may originate from the user (through the Workspace Manager) or from the system (due to resource exhaustion, unrecoverable failure in another step, or strategy change). The Scheduler processes the cancellation: (a) if the step is in QUEUED or READY, the cancellation is immediate — the step is removed from the dispatch queue; (b) if the step is in DISPATCHED or RUNNING, the Scheduler requests the Execution Engine to terminate the step; (c) the step transitions to CANCELLED upon confirmation of termination. |
| **Exit Condition** | None. CANCELLED is a terminal state. The step remains in CANCELLED for the duration of the pipeline session. A new execution session may reuse the pipeline definition, but the step's cancelled status is specific to the session in which it was cancelled. |
| **Owner** | Scheduler (RT-02) writes the CANCELLED state. If the step was RUNNING, the Execution Engine coordinates with the Scheduler for orderly termination before the state write occurs. |
| **Event Published** | `ExecutionCancelled` is published with the cancellation reason. For user-initiated cancellation, the reason includes the user's stated rationale. For system-initiated cancellation, the reason includes the triggering condition. |

#### 3.9 State: ROLLED_BACK

| Attribute | Specification |
|---|---|
| **Definition** | The step was rolled back due to the failure of a downstream step or as part of a recovery procedure. ROLLED_BACK indicates that the step's outputs have been invalidated by a subsequent failure and that the step's state has been restored to the most recent checkpoint before the step began. The step may be re-executed after rollback. |
| **Entry Condition** | A downstream step (a step that declared a DATA, ORDER, or RESOURCE dependency on this step's output) has failed. The Recovery Manager determines that recovery requires rolling back the downstream step's dependency chain. The Scheduler marks each affected step as ROLLED_BACK. Alternatively, a recovery procedure restores state from a checkpoint that predates this step, effectively rolling back the step. |
| **Exit Condition** | The step is re-queued for execution after rollback. The Scheduler transitions the step from ROLLED_BACK to QUEUED. The step will proceed through the lifecycle again: QUEUED → READY → DISPATCHED → RUNNING → COMPLETED (or FAILED, or CANCELLED on subsequent attempts). |
| **Owner** | Recovery Manager (RT-06) initiates the rollback. Scheduler (RT-02) writes the ROLLED_BACK state and manages the re-queuing. |
| **Event Published** | A recovery-related event is published by the Recovery Manager (`RecoveryStarted`, `RecoveryCompleted`, or `RecoveryFailed`). The ROLLED_BACK state is observable through `step_status`. |

#### 3.10 State Transition Summary

```
                           ┌─────────────────────────────────────────────────────┐
                           │                                                     │
                           ▼                                                     │
                     ┌──────────┐                                                │
                     │ CREATED  │  (by Pipeline Planner)                         │
                     └────┬─────┘                                                │
                          │ Scheduler loads pipeline                             │
                          ▼                                                      │
                     ┌──────────┐                                                │
                     │  QUEUED  │──────────────────────────────────────────┐     │
                     └────┬─────┘                                          │     │
                          │ All dependencies satisfied                     │     │
                          ▼                                                │     │
                     ┌──────────┐                                          │     │
                     │  READY   │──────────────────────────────────────┐    │     │
                     └────┬─────┘                                      │    │     │
                          │ Resources sufficient                       │    │     │
                          ▼                                            │    │     │
                     ┌────────────┐                                    │    │     │
                     │ DISPATCHED │                                    │    │     │
                     └─────┬──────┘                                    │    │     │
                           │ Execution Engine acknowledges              │    │     │
                           ▼                                            │    │     │
                     ┌──────────┐                                       │    │     │
                ┌───→│ RUNNING  │───────┐                               │    │     │
                │    └────┬─────┘       │                               │    │     │
                │         │             │                               │    │     │
                │         │    ┌────────────────┐                       │    │     │
                │         │    │  COMPLETED     │  (terminal)           │    │     │
                │         │    └────────────────┘                       │    │     │
                │         │                                             │    │     │
                │         │    ┌────────────────┐                       │    │     │
                │         └───→│    FAILED      │──────┐                │    │     │
                │              └────────────────┘      │                │    │     │
                │                                      │                │    │     │
                │              ┌────────────────┐      │                │    │     │
                │         ┌───→│  ROLLED_BACK   │←─────┘                │    │     │
                │         │    └────────┬───────┘                       │    │     │
                │         │             │ Re-queue (new execution)      │    │     │
                │         │             ▼                               │    │     │
                │         │        ┌──────────┐                         │    │     │
                │         └────────│  QUEUED  │←────────────────────────┘    │     │
                │                  └──────────┘                              │     │
                │                                                            │     │
                │    ┌────────────────┐                                      │     │
                └───→│   CANCELLED    │←─────────────────────────────────────┘─────┘
                     └────────────────┘  (terminal)
```

---

### 4. Priority Model

The v1 scheduling model uses a priority system that is deliberately simple but architecturally complete. Priority is not used to reorder steps within a single pipeline — the pipeline order is fixed and sequential. Instead, priority governs the Scheduler's behavior in three specific areas: strategy-level selection when multiple strategies could produce pipelines, step-level priority for resource allocation within a pipeline, and resource-based adjustments that prevent priority inversion.

#### 4.1 Strategy-Level Priority

Strategy-level priority determines which of multiple available strategies receives pipeline planning and execution resources first. The user assigns priority explicitly during strategy selection, or the Knowledge Engine recommends a strategy with an implicit priority based on its tier ranking: Recommended (highest priority), Alternative (medium priority), Available (lowest priority).

When the user selects a strategy, that strategy acquires the highest execution priority for the current session. If the user selects multiple strategies for comparison or sequential execution, the order of selection determines priority — the first selected strategy has the highest priority, the second selected strategy has the next priority, and so on.

Strategy-level priority is not visible to step scheduling within a pipeline. Once a strategy is selected and its pipeline is generated, the internal step scheduling follows pipeline order independent of which tier the strategy occupies.

#### 4.2 Step-Level Priority Within Pipeline

Within a single pipeline, all steps have the same logical priority. The dispatch order is determined exclusively by the pipeline sequence defined by the Pipeline Planner. However, the Scheduler recognizes that different step types have different resource profiles and different criticality levels for the overall pipeline outcome.

The Scheduler categorizes steps into three implicit priority bands:

- **Evaluation steps (highest implicit priority).** Evaluation steps include model validation, metric computation, and result assessment. These steps are short, resource-light, and produce the outputs that the user ultimately sees. The Scheduler prioritizes evaluation steps for resource allocation when resources are constrained, because an evaluation step that cannot run blocks the user from seeing results even if earlier modeling steps completed successfully.

- **Modeling steps (medium implicit priority).** Modeling steps include algorithm training, parameter optimization, and model selection. These steps are typically resource-intensive, long-running, and produce the core learning artifacts. The Scheduler allocates the majority of the resource budget to modeling steps but does not let them starve evaluation.

- **Preprocessing steps (lower implicit priority).** Preprocessing steps include data cleaning, transformation, feature engineering, and dimensionality reduction. These steps are necessary but their resource consumption can often be reduced or their execution deferred without compromising the pipeline outcome. The Scheduler may delay preprocessing steps under resource pressure, provided that no downstream step depends on their output.

These implicit priority bands do not override pipeline order. If a preprocessing step precedes a modeling step in the pipeline, the preprocessing step must complete before the modeling step is dispatched. However, within the constraints of pipeline order, the Scheduler uses the priority bands to make resource allocation decisions: if two steps with no mutual dependencies become READY simultaneously (a condition that does not occur in v1's sequential execution but may occur in future parallel versions), the higher-priority step is dispatched first.

#### 4.3 Resource-Based Priority Adjustment

The Scheduler may adjust step dispatch priority based on current resource conditions. Resource-based adjustment is not a reordering of the pipeline; it is a decision about which step to dispatch when multiple pipelines are executing or when resource constraints require selective allocation.

Resource-based adjustment follows these rules:

- **Low-resource step prioritization.** When the system is under resource pressure, the Scheduler prioritizes steps that require fewer resources. A step that requires 10 MB of memory and 1 second of compute time is dispatched before a step that requires 1 GB of memory and 10 minutes of compute time, provided that dispatching the low-resource step does not violate the pipeline order of a higher-priority pipeline. This rule ensures that progress continues even under constraint: small steps complete, freeing resources for larger steps.

- **Resource release awareness.** The Scheduler tracks which steps release significant resources upon completion. A modeling step that consumes GPU memory may be given priority when the Scheduler determines that its completion will release enough resources to enable multiple downstream evaluation steps. This is not a priority inversion — it is a forward-looking optimization that maximizes throughput.

- **Starvation prevention.** Resource-based adjustment must not cause indefinite starvation. If a high-resource step remains in READY for longer than a configurable threshold (default: 30 seconds), the Scheduler escalates its priority regardless of current resource conditions. The escalation triggers a resource pressure notification to the Resource Observer and the Memory Manager, which may initiate degradation to free resources for the starving step.

#### 4.4 Priority Inversion Prevention

Priority inversion occurs when a lower-priority step prevents a higher-priority step from executing. In the v1 scheduling model, priority inversion cannot occur within a single pipeline because steps execute strictly in order — there is no opportunity for a later step to be blocked by a lower-priority earlier step.

Priority inversion can occur across pipelines when multiple pipelines are executed sequentially. If a low-priority pipeline contains a long-running step that consumes resources needed by a high-priority pipeline waiting to start, the high-priority pipeline is effectively blocked by the low-priority step. The Scheduler prevents this by enforcing a rule: before dispatching any step of a lower-priority pipeline, the Scheduler checks whether a higher-priority pipeline's first step could be dispatched instead. If the higher-priority pipeline's resources are available, it is dispatched before the lower-priority pipeline continues.

This rule applies only at pipeline boundaries — once a step is running, it is not preempted by a higher-priority pipeline. The Scheduler waits for the running step to complete before switching to the higher-priority pipeline. This is a v1 limitation that future revisions may address through preemption support.

#### 4.5 Priority Inheritance

Priority inheritance is a mechanism that temporarily elevates the priority of a step that holds a resource needed by a higher-priority step. In the v1 scheduling model, priority inheritance applies specifically to RESOURCE dependencies.

When step B (higher priority) requires a resource held by step A (lower priority), step A temporarily inherits step B's priority. The Scheduler adjusts its resource allocation decisions to favor step A, recognizing that completing step A is necessary to make progress on step B.

Priority inheritance is bounded: the inherited priority applies only while step A holds the resource that step B requires. Once step A releases the resource (by completing or being rolled back), its priority returns to its original level. The Scheduler tracks inheritance duration and reports it in the step status metadata for observability.

---

### 5. Fairness

The v1 scheduling model operates in a single-user context. There is no competition between users for scheduling resources. Fairness, in this context, refers to the distribution of computational and observational resources among the runtime subsystems that execute, visualize, and explain the pipeline simultaneously.

#### 5.1 Single-User Fairness Model

In a single-user system, fairness is not about equal time among users. It is about proportional resource distribution between three categories of runtime activity: execution (running pipeline steps), visualization (updating living charts and visual representations), and explanation (generating narrative explanations of behavior and results).

The Scheduler, through its coordination with the Resource Observer and the Memory Manager, ensures that no single category of activity starves the others. The specific fairness policy is:

- **Execution receives primary allocation.** The pipeline step currently being executed receives the majority of computational resources (CPU, GPU, memory). This is the primary mission of the runtime, and it must not be delayed.

- **Visualization receives a guaranteed minimum allocation.** Visualization updates must occur within a bounded latency of the state change they represent. The Scheduler ensures that the Visualization Manager's resource requests for rendering updates are honored within a maximum latency of 500 ms from the triggering state change.

- **Explanation receives a guaranteed minimum allocation.** Explanation generation must not delay execution, but it must also not be indefinitely postponed. The Scheduler ensures that the Runtime Explanation Generator's resource requests are honored within a maximum latency of 1 second from the triggering step completion.

#### 5.2 Visualization Refresh Fairness

Living charts — the progressive visualizations that update as pipeline steps complete — require regular refresh cycles. If the Visualization Manager cannot obtain resources for refresh, charts become stale, and the user sees outdated information. Stale visualization violates the observability principle and undermines user trust.

The Scheduler enforces visualization refresh fairness through a reserved resource policy. A small, fixed fraction of the memory and compute budget is reserved for visualization operations. This reservation is not available for pipeline step execution — it is dedicated to visualization even under extreme resource pressure. The reservation size is configurable but defaults to 5% of the total resource budget.

When the system is under resource pressure, the Scheduler releases the visualization reservation only as a last resort, after all degradation levels have been exhausted. This ensures that visualization updates continue even when pipeline execution is degraded.

#### 5.3 Explanation Generation Fairness

The Runtime Explanation Generator produces narrative explanations of step results, adaptation decisions, and resource events. Explanation generation is computationally lighter than visualization but still requires resources. If explanation generation is starved, the user receives no narrative context for observed behavior.

The Scheduler enforces explanation fairness through a latency budget rather than a resource reservation. The Scheduler tracks the time elapsed since the last explanation was generated for the current step. If the latency exceeds 1 second — meaning an explanation should have been produced but was not — the Scheduler allocates a burst of resources to the Runtime Explanation Generator to catch up.

Explanation generation is explicitly non-blocking with respect to step execution. The Scheduler never delays a step dispatch to wait for explanation generation to complete. Explanations are produced asynchronously and are made available when ready.

#### 5.4 Resource Pressure Fairness

When the system experiences resource pressure — memory usage approaching capacity, CPU utilization at maximum, storage filling — all subsystems experience degradation. Fairness under pressure means that no subsystem bears a disproportionate share of the degradation.

The Scheduler enforces proportional degradation. When resource pressure is detected (via `ResourcePressure` event from the Resource Observer), the Scheduler computes a pressure ratio: current usage divided by available budget. Each subsystem's resource allocation is reduced by this ratio, subject to minimum guarantees:

- Execution minimum: 70% of original budget
- Visualization minimum: 50% of original budget (or 5% of total, whichever is smaller)
- Explanation minimum: 30% of original budget (or 3% of total, whichever is smaller)

If proportional reduction is insufficient to relieve pressure, the Scheduler escalates to the next degradation level, which may include pausing visualization updates or reducing explanation detail level. The Scheduler never reduces the Execution Engine's allocation below 70% without initiating a formal degradation sequence through the Execution Engine's degradation controller.

---

### 6. Cancellation

Cancellation is the orderly termination of a pipeline step or the entire pipeline before it reaches its natural completion. The scheduling model defines two cancellation sources, three cancellation targets, and a cancellation protocol that guarantees no partial state and no orphaned steps.

#### 6.1 User-Initiated Cancellation

The user may cancel a pipeline at any time through the Workspace Manager. User-initiated cancellation is the most common cancellation type and is treated as a normal operational path — not an error condition.

When the user initiates cancellation:

1. **The Workspace Manager publishes a `UserCancelled` event** on the Event Bus. The event payload includes the cancellation reason if provided by the user.

2. **The Scheduler receives the event and evaluates the current step state.** If the current step is in QUEUED or READY, the Scheduler marks it as CANCELLED immediately — no dispatch occurs. If the current step is in DISPATCHED or RUNNING, the Scheduler sends an internal cancellation request to the Execution Engine.

3. **The Execution Engine completes the current atomic operation** — the smallest unit of work that cannot be interrupted without producing partial or corrupted state. In a training step, this is the current iteration (batch). In a preprocessing step, this is the current data transformation. The atomic operation is defined by the step's execution contract.

4. **The Execution Engine writes `step_status` = CANCELLED** for the current step and publishes `ExecutionCancelled`. The step's partial results up to the last atomic operation are preserved in the State Repository.

5. **The Scheduler marks all remaining steps** (not yet dispatched) as CANCELLED in the `step_status` state category.

6. **The Checkpoint System creates a final checkpoint** capturing the state at cancellation. This checkpoint preserves the partial results of the cancelled pipeline for potential inspection or resume.

#### 6.2 System-Initiated Cancellation

The system may initiate cancellation in three circumstances:

- **Resource exhaustion.** When resource pressure reaches a critical level and all degradation levels have been exhausted without relief, the Scheduler may cancel the running step to free resources. This is a last resort — degradation is always attempted first.

- **Unrecoverable failure in a critical step.** If the Recovery Manager determines that a step failure is unrecoverable and that the pipeline cannot continue without that step's output, the Scheduler cancels all remaining steps. This prevents the system from attempting to execute steps whose inputs will never be available.

- **Strategy change.** If the user requests a strategy change during execution, the Scheduler cancels the remaining steps of the current strategy. The knowledge engine re-evaluates the remaining work against the new strategy, and a new pipeline is generated.

System-initiated cancellation follows the same protocol as user-initiated cancellation, except the `UserCancelled` event is replaced by a system-originated cancellation event. The system cancellation reason is recorded in the event payload and in the step status metadata.

#### 6.3 Cancellation Behavior

The core cancellation behavior is consistent across all cancellation types:

**Complete the current atomic operation, then stop.** The Scheduler and Execution Engine guarantee that cancellation never interrupts an atomic operation mid-execution. This guarantee prevents partial state corruption — no checkpoint contains data that was being written during an interruption, no model is saved with partially updated weights, and no file is truncated mid-write.

The atomic operation boundary is defined per step type. For training steps, the atomic operation is a single training iteration (batch forward pass, backward pass, parameter update). For preprocessing steps, the atomic operation is the transformation of a single data chunk. For evaluation steps, the atomic operation is the computation of a single metric.

If the step's computation cannot be partitioned into atomic operations smaller than the step itself, the entire step is treated as a single atomic operation, and cancellation waits for the step to complete naturally. This is a rare case and is documented in the step's execution contract.

#### 6.4 Cancellation Guarantees

The scheduling model provides four guarantees for all cancellation operations:

- **No partial state.** No state is left partially written. Every state write that was in progress at the time of cancellation either completes atomically or is rolled back. The State Repository's atomic write semantics ensure this guarantee.

- **Data preserved to checkpoint.** All results produced up to the last completed atomic operation are included in the final cancellation checkpoint. The user can inspect these partial results after cancellation.

- **No orphaned steps.** No step is left in DISPATCHED or RUNNING after the cancellation protocol completes. The Scheduler verifies that every step has reached a terminal state (COMPLETED, FAILED, or CANCELLED) before acknowledging cancellation completion.

- **Cancellation is observable.** Every cancellation is recorded in the decision log with the cancellation source, reason, timestamp, and affected step list. The user can view the cancellation record through the Explanation Renderer.

#### 6.5 Cancellation Event Flow

```
User clicks Cancel (or system detects cancellation condition)
    ↓
Workspace Manager publishes UserCancelled {reason}
    ↓
Scheduler receives UserCancelled
    ↓
Scheduler evaluates current step:
    ├── QUEUED/READY: Mark CANCELLED immediately
    └── DISPATCHED/RUNNING: Request Execution Engine to terminate
            ↓
        Execution Engine completes current atomic operation
            ↓
        Execution Engine writes step_status = CANCELLED
            ↓
        Execution Engine publishes ExecutionCancelled {reason, partial_results}
            ↓
        Scheduler marks all remaining steps CANCELLED
            ↓
        Checkpoint System creates final checkpoint with partial state
            ↓
        Scheduler acknowledges cancellation complete
```

---

### 7. Pause and Resume

Pause and resume are lifecycle operations that suspend and restore pipeline execution while preserving all state. Unlike cancellation, which terminates execution, pause preserves the execution context for later resumption. The scheduling model defines pause and resume as state transitions of the pipeline, not of individual steps.

#### 7.1 Pause Triggers

Three conditions may trigger a pause:

- **User-initiated pause.** The user clicks "Pause" in the user interface. The Workspace Manager publishes an `ExecutionPaused` event. This is the most common pause trigger and is handled as a normal operational path.

- **Resource pressure pause.** The Resource Observer detects resource pressure at a level that exceeds the degradation threshold but does not yet require cancellation. The system may initiate a pause to prevent resource exhaustion while preserving execution state. This is a protective pause — it prevents the condition from escalating to cancellation.

- **Strategy change request.** The user requests a strategy change during execution. The system pauses execution at the next safe point, evaluates the remaining work against the new strategy, and presents recommendations to the user. The user may then choose to resume with the modified strategy or cancel.

#### 7.2 Pause Behavior

The pause behavior is designed to minimize disruption while guaranteeing state integrity:

1. **Complete the current OEDEO cycle.** The Execution Engine does not interrupt the currently executing OEDEO cycle. It completes the current Observe → Evaluate → Decide → Execute → Observe Again cycle for the running step. This ensures that the step's state is consistent at the pause point.

2. **Persist state to checkpoint.** After completing the current cycle, the Execution Engine triggers a checkpoint. The checkpoint captures the complete runtime state: execution context, step position within the pipeline, running statistics, random number generator state, and all runtime metadata. The checkpoint is verified for integrity before the pause is acknowledged.

3. **Enter PAUSED state.** The Execution Engine writes `execution_state` = PAUSED. The Scheduler marks the current step's status to reflect that it is paused (the step state is preserved — it does not change from RUNNING; the pipeline-level pause is reflected in `execution_state`). The Workspace Manager updates the workspace state to reflect the pause.

4. **Release non-essential resources.** During PAUSED, the Execution Engine releases resources that are not needed for state preservation. GPU memory may be released, CPU cores may be yielded, and cache memory may be flushed. Only the memory required to maintain the paused state is retained. This allows other system activities to proceed while the pipeline is paused.

#### 7.3 Resume Triggers

Resume may be triggered by two conditions:

- **User-initiated resume.** The user clicks "Resume" in the user interface. The Workspace Manager publishes an `ExecutionResumed` event. The Scheduler and Execution Engine process the resume request.

- **Resource recovery resume.** If the pause was system-initiated due to resource pressure, the system automatically resumes when the Resource Observer confirms that resource conditions have returned to normal for a sustained period (default: 10 seconds of below-threshold utilization). The automatic resume publishes an `ExecutionResumed` event with source = SYSTEM.

#### 7.4 Resume Behavior

Resume restores the pipeline to its pre-pause state and continues execution:

1. **Verify state integrity.** The Execution Engine reads the checkpoint created at pause time and verifies its integrity. The verification includes checksum validation, consistency checks across all checkpointed state categories, and validation that the checkpoint corresponds to the current pipeline session.

2. **Restore from checkpoint if needed.** If the runtime was fully suspended (not just paused), the state is restored from the checkpoint. If the runtime was paused in place and the Execution Engine continued running, restoration may not be needed — the state is already in memory.

3. **Reacquire resources.** The Execution Engine requests resource allocation from the Memory Manager based on the step's declared requirements. If the resource landscape has changed during the pause, resources are reacquired at current availability levels. Degradation may be applied if resources are insufficient.

4. **Write `execution_state` = RUNNING.** The Execution Engine transitions back to RUNNING. The Scheduler confirms that the pipeline state is consistent and that the current step is ready to continue.

5. **Continue execution from pause point.** The step resumes from the exact point at which it was paused. For modeling steps, this means continuing from the last completed iteration. For preprocessing steps, this means continuing from the last completed data chunk. The step's internal state (optimizer state, random state, accumulated statistics) is exactly as it was at the pause point.

#### 7.5 Pause/Resume Guarantees

The scheduling model provides two guarantees for all pause and resume operations:

- **Deterministic restoration.** Restoring from a pause checkpoint produces exactly the same state as existed at the pause point. The restored state is identical to the state that would have existed if execution had never been paused. This guarantee follows from the checkpoint consistency invariants (INV-CK-001, INV-CK-002, INV-CK-003).

- **No data loss.** All progress made before the pause is preserved. No step results are lost. No running statistics are reset. The user observes the same state after resume as before pause, including all visualizations, explanations, and intermediate results that had been generated up to the pause point.

---

### 8. Dependency Scheduling

The Scheduler manages three types of step dependencies. Each type has its own resolution semantics, and a step may declare dependencies of multiple types. The step is not dispatched until all declared dependencies of all types are satisfied.

#### 8.1 Dependency Types

**DATA Dependency.** Step B requires the output data of Step A as its input. DATA dependencies are the most common dependency type and arise naturally from the pipeline structure: a feature engineering step produces a transformed dataset that a modeling step consumes, and a modeling step produces a trained model that an evaluation step evaluates.

A DATA dependency is satisfied when:

1. Step A has reached the COMPLETED state.
2. Step A's output data has been written to the workspace or the State Repository.
3. The output data has passed integrity verification (checksums match, schema valid).

The Scheduler verifies DATA dependency satisfaction by reading the `step_status` state category for Step A and, if COMPLETED, confirming that the output data path or reference is present and valid.

**ORDER Dependency.** Step B must execute after Step A, but Step B does not directly consume Step A's output. ORDER dependencies exist for structural reasons: a preprocessing step must complete before a data exploration step can access the cleaned dataset, even though the exploration step does not consume the preprocessing step's output in a computational sense.

An ORDER dependency is satisfied when:

1. Step A has reached the COMPLETED state.
2. No additional conditions beyond Step A's completion are required.

ORDER dependencies are satisfied by the same `step_status` = COMPLETED check as DATA dependencies, but no data validation is performed.

**RESOURCE Dependency.** Step B requires resources that are currently held by Step A and will become available only when Step A completes. RESOURCE dependencies exist when the total resource footprint of a pipeline exceeds the available budget, requiring sequential resource usage.

A RESOURCE dependency is satisfied when:

1. Step A has released its resources (either by completing or by being preempted).
2. The `capability` state category reflects the released resources as available.
3. The Scheduler's resource budget tracker confirms that sufficient resources are now free.

RESOURCE dependencies are satisfied by monitoring the `capability` state category and the Memory Manager's allocation records. The Scheduler does not dispatch until both conditions are met.

#### 8.2 Dependency Graph Resolution

The Scheduler constructs a dependency graph from the pipeline structure at pipeline initialization time. The graph is a directed acyclic graph (DAG) where nodes are steps and edges are dependencies. The Scheduler's dependency resolution algorithm follows these rules:

1. **Initialize.** For each step, create a dependency counter set to the number of unsatisfied dependencies. Steps with zero dependencies are immediately eligible for QUEUED → READY transition.

2. **Process completion events.** When a `StepCompleted` event is received for a step S, the Scheduler identifies all steps that declared a dependency on S. For each such dependent step, the dependency counter is decremented by one for each dependency type that S satisfies.

3. **Evaluate READY eligibility.** When a step's dependency counter reaches zero, the step transitions from QUEUED to READY. The step is now eligible for dispatch, subject to resource availability.

4. **Handle failure and cancellation.** If a step fails or is cancelled, the Scheduler evaluates whether its failure invalidates dependent steps. Steps with DATA dependencies on a failed step cannot be satisfied — they are marked as FAILED (unrecoverable). Steps with only ORDER or RESOURCE dependencies on a failed step may still be satisfiable, depending on the recovery strategy.

#### 8.3 Deadlock Detection

Deadlock occurs when the dependency graph contains a cycle: Step A depends on Step B, Step B depends on Step C, and Step C depends on Step A. In a correctly formed pipeline, the Pipeline Planner guarantees acyclic dependency graphs. However, the Scheduler performs defensive deadlock detection at pipeline initialization time and when modifications to the dependency graph occur.

The Scheduler detects deadlock by performing a topological sort of the dependency graph. If the topological sort fails (produces fewer nodes than the number of steps in the pipeline), a circular dependency exists. The Scheduler:

1. **Identifies the cycle.** The Scheduler traces the dependency edges to identify all steps participating in the cycle.

2. **Publishes a deadlock event.** The Scheduler publishes a `SchedulingDeadlockDetected` event with the list of steps in the cycle. This event is received by the Recovery Manager and the Workspace Manager.

3. **Refuses to dispatch.** The Scheduler does not dispatch any step that is part of the deadlock cycle. Steps outside the cycle may continue execution if they are not dependent on steps in the cycle.

4. **Waits for resolution.** The deadlock must be resolved by the Pipeline Planner (which must regenerate a valid dependency graph) or by the user (who may cancel the affected steps). The Scheduler does not attempt heuristic deadlock resolution.

Deadlock detection occurs at pipeline initialization for the static dependency graph. Dynamic deadlock detection (detecting a deadlock that forms during execution) is not required in v1 because the dependency graph is static — it does not change after pipeline initialization.

#### 8.4 Dependency Visualization

The Scheduler makes the dependency graph available for visualization through the `step_status` state category. The graph is represented as an adjacency list: for each step, the list of its dependencies and the type of each dependency are recorded. The Visualization Manager reads this representation and renders it as a visual dependency graph for the user.

The dependency visualization shows:

- Each step as a node, labeled with its step ID and operation type.
- Each dependency as a directed edge, labeled with the dependency type (DATA, ORDER, RESOURCE).
- The current status of each step, color-coded by state (CREATED, QUEUED, READY, DISPATCHED, RUNNING, COMPLETED, FAILED, CANCELLED, ROLLED_BACK).
- The critical path through the dependency graph (the longest chain of dependencies that determines the minimum pipeline duration).
- Any dependency that is currently blocking dispatch, highlighted with the blocking reason.

---

### 9. Scheduler Quality Guarantees

The scheduling model provides five quality guarantees that are enforceable, observable, and auditable. These guarantees are architectural commitments — they constrain all current and future implementations of the Scheduler.

#### 9.1 Deterministic Dispatch Order

Given identical pipeline structure, identical resource state, and identical event sequence, the Scheduler produces an identical dispatch order for every execution. This guarantee holds across all operational conditions, including resource pressure, pause/resume cycles, and failure recovery.

The deterministic dispatch order is enforced by the Scheduler's dispatch policy, which uses the pipeline order as the sole ordering key. No dispatch decision depends on timing, event arrival order, or heuristic evaluation. The dispatch order is a pure function of the pipeline structure, the dependency resolution state, and the resource availability state.

#### 9.2 Bounded Dispatch Latency

The interval between a step becoming READY (all dependencies satisfied) and the step being DISPATCHED is bounded. The bound is determined by the resource verification time plus the Scheduler's OEDEO cycle time.

- **Resource verification time:** The time required for the Scheduler to read the `capability` state category and compare step requirements against available budgets. Under normal conditions, this time does not exceed 50 ms.

- **Scheduler OEDEO cycle time:** The Scheduler operates on a maximum OEDEO cycle time of 200 ms when steps are in QUEUED or READY state. The cycle time is measured from Observe phase start to Observe Again phase completion.

The total bounded dispatch latency is therefore 250 ms under normal conditions. Under resource pressure, the dispatch latency may increase if the Scheduler must wait for resources to become available. The upper bound on dispatch latency under resource pressure is 30 seconds, after which the starvation prevention mechanism (Section 4.3) activates.

#### 9.3 No Starvation

Every step that reaches the READY state is eventually dispatched. Starvation — a condition where a step remains READY indefinitely while other steps are dispatched — is prevented by the following mechanisms:

1. **Sequential dispatch.** Within a single pipeline, steps are dispatched in order. No step can be bypassed by a later step.

2. **Cross-pipeline starvation prevention.** When multiple pipelines are executing sequentially, the Scheduler applies priority inheritance to prevent a higher-priority pipeline from indefinitely blocking lower-priority pipelines.

3. **Resource-based escalation.** If a step remains in READY for more than 30 seconds, the Scheduler escalates its resource allocation priority and triggers resource pressure notification.

4. **Observable queuing.** The Scheduler exposes the dispatch queue state through the `step_status` state category. If a step remains in READY for an unusual duration, the user can observe the condition and investigate. The Runtime Explanation Generator produces a narrative explanation for any READY step that exceeds 10 seconds without dispatch.

#### 9.4 No Deadlock

The Scheduler guarantees that no pipeline execution reaches a deadlock state where steps are waiting for dependencies that can never be satisfied. This guarantee is enforced by:

1. **Static dependency graph validation.** At pipeline initialization, the Scheduler performs a topological sort of the dependency graph. If the sort fails (cycle detected), the Scheduler refuses to begin execution and requires the Pipeline Planner to regenerate the graph.

2. **Dynamic dependency tracking.** During execution, the Scheduler monitors dependency satisfaction. If a dependency remains unsatisfied after its source step reaches a terminal state without producing the required output (e.g., a step fails and recovery is not possible), the Scheduler marks the dependent step as FAILED with reason "dependency cannot be satisfied."

3. **Defensive detection.** Even though the static graph is validated, the Scheduler maintains a watchdog timer for each dependency. If a dependency remains unsatisfied beyond a configurable timeout (default: 300 seconds), the Scheduler publishes a `DependencyTimeout` event and escalates to the Recovery Manager for assessment.

#### 9.5 Graceful Cancellation

Every cancellation operation leaves the pipeline in a consistent, well-defined state. No step is left in an orphaned or ambiguous state. Graceful cancellation is guaranteed by:

1. **Atomic operation completion.** The running step completes its current atomic operation before termination. No step is terminated mid-operation.

2. **Sequential step marking.** Remaining steps are marked CANCELLED in pipeline order, not simultaneously. This ensures that the cancellation record preserves the pipeline structure.

3. **Checkpoint preservation.** A final checkpoint is created before the cancellation is acknowledged, preserving all partial results.

4. **Cancellation audit trail.** Every cancellation is recorded in the decision log with full context: cancellation source, reason, step states at cancellation, and post-cancellation checkpoint reference.

---

### 10. Scheduler State Machine

The Scheduler itself operates as a state machine with five states. These states govern the Scheduler's lifecycle from initialization through pipeline completion. Each state has defined entry conditions, operational behavior, and exit conditions.

#### 10.1 State: IDLE

| Attribute | Specification |
|---|---|
| **Definition** | The Scheduler is initialized but no pipeline is loaded. No steps are queued. No dispatch activity is occurring. The Scheduler is consuming minimal resources — maintaining its Event Bus subscription and heartbeat only. |
| **Entry Condition** | The Scheduler completes its initialization sequence and registers with the Runtime Kernel. No pipeline structure exists in the `pipeline` state category. Alternatively, a pipeline has completed or been cancelled, and no new pipeline is pending. |
| **Operational Behavior** | The Scheduler monitors the Event Bus for `PipelineGenerated` events. It performs no scheduling activity and writes no state. Its OEDEO cycle is reduced to minimum frequency (default: 1 second observation interval). |
| **Exit Condition** | The Scheduler receives a `PipelineGenerated` event and reads the pipeline structure from the State Repository. If the pipeline is valid, the Scheduler transitions to DISPATCHING. |

#### 10.2 State: DISPATCHING

| Attribute | Specification |
|---|---|
| **Definition** | The Scheduler is actively dispatching pipeline steps. Steps are moving through the CREATED → QUEUED → READY → DISPATCHED lifecycle. The Scheduler is processing `StepCompleted` events and dispatching subsequent steps. |
| **Entry Condition** | A valid pipeline is loaded from the State Repository. The Scheduler validates the pipeline structure and begins dispatching the first step. DISPATCHING is entered from IDLE when the first step is dispatched. |
| **Operational Behavior** | The Scheduler runs full OEDEO cycles at maximum frequency (default: 100 ms observation interval). Each cycle observes `step_status` and `capability`, evaluates dependency and resource conditions, and decides whether to dispatch a step. The Scheduler also processes `StepCompleted`, `CapabilityUpdated`, and `ResourcePressure` events as they arrive. |
| **Exit Condition** | Three exit paths exist. (a) All steps reach COMPLETED — the Scheduler transitions to COMPLETED. (b) A step reaches FAILED and recovery is not possible — the Scheduler transitions to FAILED. (c) The pipeline is cancelled — the Scheduler transitions to IDLE after marking all remaining steps CANCELLED. |

#### 10.3 State: WAITING

| Attribute | Specification |
|---|---|
| **Definition** | The Scheduler has no steps to dispatch because the next step's dependencies are not satisfied or resources are insufficient. This is a temporary state — the Scheduler remains in WAITING until conditions change. |
| **Entry Condition** | The Scheduler evaluates the next step and determines that it cannot be dispatched. The step is in QUEUED (dependencies pending) or READY (resources insufficient). The Scheduler transitions to WAITING because no action is possible at this time. |
| **Operational Behavior** | The Scheduler continues OEDEO cycles at a reduced frequency (default: 500 ms observation interval) to conserve resources while waiting. On each cycle, the Scheduler re-evaluates the blocking condition. If the condition resolves, the Scheduler transitions back to DISPATCHING. If a `StepCompleted` event arrives (satisfying a dependency), the Scheduler immediately transitions to DISPATCHING without waiting for the next cycle. |
| **Exit Condition** | The blocking condition resolves. A dependency is satisfied by a `StepCompleted` event, or resources become available as indicated by a `CapabilityUpdated` event. The Scheduler transitions to DISPATCHING. |

#### 10.4 State: COMPLETED

| Attribute | Specification |
|---|---|
| **Definition** | All pipeline steps have been dispatched and have reached the COMPLETED state. The Scheduler has no further work for this pipeline. |
| **Entry Condition** | The last step in the pipeline transitions to COMPLETED. The Scheduler verifies that no steps remain in non-terminal states (QUEUED, READY, DISPATCHED, RUNNING). The Scheduler writes the final dispatch summary to the `step_status` state category. |
| **Operational Behavior** | The Scheduler performs a final audit of all step states to confirm consistency. It generates a dispatch summary including total steps dispatched, total dispatch time, and any anomalies encountered. This summary is written to the decision log. The Scheduler then reduces its OEDEO cycle frequency and prepares to receive the next pipeline. |
| **Exit Condition** | The Scheduler transitions to IDLE, ready for the next pipeline. |

#### 10.5 State: FAILED

| Attribute | Specification |
|---|---|
| **Definition** | The Scheduler has encountered a condition that prevents further dispatching. This is distinct from a step failure — the Scheduler itself is in a failed state. |
| **Entry Condition** | Two conditions may trigger Scheduler FAILED. (a) The Scheduler detects an internal inconsistency, such as a corrupted dependency map or a step state that violates the scheduler state machine rules. (b) A step failure is determined to be unrecoverable by the Recovery Manager, and the pipeline cannot continue. |
| **Operational Behavior** | The Scheduler freezes its state for diagnostic purposes. It publishes a `FailureDetected` event with source = SCHEDULER. The Recovery Manager assesses the failure and determines whether recovery is possible. |
| **Exit Condition** | The Recovery Manager determines that recovery is possible and initiates checkpoint restoration. The Scheduler resumes from the restored checkpoint and transitions to IDLE or DISPATCHING depending on the pipeline state at the checkpoint. If recovery is not possible, FAILED is terminal. |

#### 10.6 Scheduler State Transition Diagram

```
                         ┌─────────────────────────────────────────┐
                         │                                         │
                         ▼                                         │
                    ┌─────────┐                                     │
                    │  IDLE   │←──────────────────────┐             │
                    └────┬────┘                       │             │
                         │ PipelineGenerated          │             │
                         ▼                           │             │
                    ┌────────────┐                    │             │
              ┌────→│ DISPATCHING│────┐               │             │
              │     └─────┬──────┘    │               │             │
              │           │           │               │             │
              │           ▼           │               │             │
              │     ┌───────────┐     │               │             │
              │     │  WAITING  │     │               │             │
              │     └─────┬─────┘     │               │             │
              │           │           │               │             │
              │           ▼           │               │             │
              │     ┌────────────┐    │               │             │
              │     │ DISPATCHING│────┘               │             │
              │     └─────┬──────┘                     │             │
              │           │                            │             │
              │           ├── All steps COMPLETED ─────┼──→ COMPLETED│
              │           │                            │             │
              │           └── Unrecoverable failure ───┼──→ FAILED ──┘
              │                                        │
              └────────────────────────────────────────┘
```

---

### 11. Relationship with Runtime Documents

The scheduling model does not exist in isolation. It is one component of the ALR runtime specification suite and is consistent with all other runtime documents. This section defines the relationship between SCHEDULER_MODEL.md and each of the referenced runtime documents.

#### 11.1 RUNTIME_KERNEL.md

RUNTIME_KERNEL.md defines the Runtime Kernel that coordinates all ten runtime subsystems, including the Scheduler (RT-02). The kernel manages the global phase variable, the Event Bus, and the State Repository — all of which the Scheduler depends on for its operation. The Scheduler is registered with the kernel during initialization, declares its state categories (`step_status`), and subscribes to events (`PipelineGenerated`, `StepCompleted`, `CapabilityUpdated`). The kernel enforces the Scheduler's write ownership of `step_status` and ensures that no other subsystem writes to this category.

The kernel's determinism enforcement (Section 3.10 of RUNTIME_KERNEL.md) is the architectural guarantee that underlies the Scheduler's deterministic dispatch order. The kernel ensures that the Scheduler's OEDEO cycles are deterministic, that event delivery order is consistent, and that the Scheduler's decisions are purely functions of observable state.

#### 11.2 OEDEO_RUNTIME.md

OEDEO_RUNTIME.md specifies the OEDEO cycle that governs every stateful operation in the runtime. The Scheduler is a direct consumer of the OEDEO contract — every dispatch decision follows the Observe → Evaluate → Decide → Execute → Observe Again pattern. The Scheduler's Observe phase reads `pipeline`, `step_status`, and `capability` from the State Repository. Its Evaluate phase checks dependency satisfaction and resource sufficiency. Its Decide phase selects the step to dispatch (or decides to wait). Its Execute phase writes the DISPATCHED state and publishes `StepDispatched`. Its Observe Again phase confirms the state write and verifies that the dispatch was recorded correctly.

The OEDEO composition rules (Section 4 of OEDEO_RUNTIME.md) govern how the Scheduler interacts with other subsystems. The Scheduler's Execute phase triggers the Execution Engine's Observe phase through sequential composition — the `StepDispatched` event and the updated `step_status` state category are the communication mechanisms. The Scheduler and the Visualization Manager operate through concurrent composition — both observe the same `StepCompleted` event and evaluate independently.

#### 11.3 STATE_MACHINE.md

STATE_MACHINE.md defines the Execution Engine's state machine with thirteen states. The Scheduler does not own the Execution Engine's state machine, but it depends on it. The Scheduler reads `execution_state` to determine when a dispatched step begins running, when it completes, and when it fails. The Scheduler specifically monitors the RUNNING, COMPLETED, FAILED, and PAUSED states of the Execution Engine.

The transition PREPARING → RUNNING (Section 2, State: PREPARING in STATE_MACHINE.md) is triggered by the Scheduler's dispatch. The Scheduler dispatches the first step, which causes the Execution Engine to transition from PREPARING to RUNNING. This coupling between scheduling and the engine state machine is the critical handoff point between planning and execution.

#### 11.4 EXECUTION_LIFECYCLE.md

The Execution Lifecycle document (referenced but declared separately) defines the end-to-end lifecycle of a pipeline step from the Execution Engine's perspective. The Scheduler's task lifecycle (Section 3 of this document) is the complement of the Execution Engine's execution lifecycle. The Scheduler manages the step from CREATED through DISPATCHED; the Execution Engine manages the step from DISPATCHED through COMPLETED, FAILED, or CANCELLED.

The handoff between the two lifecycles occurs at the DISPATCHED state. The Scheduler writes DISPATCHED and publishes `StepDispatched`; the Execution Engine reads DISPATCHED and begins its execution lifecycle.

#### 11.5 RESOURCE_MODEL.md

The Resource Model (referenced but declared separately) defines how resources are categorized, measured, and budgeted in the ALR. The Scheduler is a primary consumer of resource information. It reads the `capability` state category to determine resource availability and compares step requirements against budgets.

The resource-based priority adjustment (Section 4.3 of this document), the resource pressure fairness model (Section 5.4), and the resource dependency type (Section 8.1) all derive their semantics from the Resource Model. Any change to the Resource Model — such as adding a new resource category or changing budget calculation — would require corresponding changes to the Scheduler's resource verification logic.

#### 11.6 CAPABILITY_MODEL.md

The Capability Model (referenced but declared separately) provides the interpreted, dynamic view of computational capacity that the Scheduler uses for resource verification. The Scheduler reads the `capability` state category to obtain memory budgets, compute budgets, storage budgets, and degradation thresholds.

The Capability Model's `CapabilityUpdated` event is one of the Scheduler's three triggering events. When the Capability Model updates budgets — for example, due to resource detection or degradation activation — the Scheduler re-evaluates READY steps whose dispatch was delayed due to resource insufficiency.

#### 11.7 PIPELINE_RUNTIME.md

The Pipeline Runtime specification (referenced but declared separately) defines how pipelines are structured, how steps are composed, and how the pipeline state is represented in the State Repository. The Scheduler reads the pipeline structure from the `pipeline` state category, which is written by the Pipeline Planner.

The pipeline structure includes the step sequence, the dependency graph, and the resource requirements per step. The Scheduler uses all three of these elements for its dispatch decisions. The dependency graph is used for dependency resolution (Section 8). The resource requirements are used for resource verification (Section 2.3). The step sequence is used for deterministic dispatch ordering.

#### 11.8 DECISION_FLOW.md

DECISION_FLOW.md Section 7 defines the Scheduler's decision responsibilities. The Scheduler owns exactly three decisions: when to dispatch each step, which resources to allocate, and how to handle dependencies. These three decisions are fully specified in this document:

- **When to dispatch each step:** Sections 3 (Task Lifecycle) and 9.1 (Deterministic Dispatch Order).
- **Which resources to allocate:** Section 2.3 (Resource-Aware Dispatch) and Section 4 (Priority Model).
- **How to handle dependencies:** Section 8 (Dependency Scheduling).

The decision rules in DECISION_FLOW.md are consistent with the specifications in this document. The Scheduler's decision principle — "Steps execute in pipeline order; no parallel execution in v1; dispatch only when Resource Monitor reports SUFFICIENT capacity" — is the guiding rule for all dispatch decisions.

#### 11.9 EVENT_MODEL.md

EVENT_MODEL.md defines the events that the Scheduler publishes and subscribes to. The Scheduler is the publisher of `StepDispatched` and the subscriber of `PipelineGenerated`, `StepCompleted`, and `CapabilityUpdated`. These event relationships are central to the Scheduler's operation:

- `PipelineGenerated` triggers the Scheduler to load a new pipeline and begin dispatching.
- `StepCompleted` triggers the Scheduler to update its dependency map and evaluate the next step.
- `CapabilityUpdated` triggers the Scheduler to re-evaluate steps waiting for resources.

The Scheduler also subscribes to `ExecutionPaused`, `ExecutionResumed`, and `UserCancelled` for lifecycle management. The `StepDispatched` event that the Scheduler publishes is received by the Execution Engine (to begin execution), the Visualization Manager (to prepare charts), and the Workspace Manager (to update workspace state).

#### 11.10 STATE_FLOW.md

STATE_FLOW.md defines the `step_status` state category as the primary writer domain of the Scheduler. Every state transition in the task lifecycle (Section 3 of this document) corresponds to a write to `step_status`. The Scheduler writes the step's current state to this category, and all other subsystems read it to observe dispatch progress.

The `pipeline` state category, written by the Pipeline Planner and read by the Scheduler, contains the pipeline structure that drives all dispatch decisions. The `capability` state category, written by the Capability Model and read by the Scheduler, provides the resource availability data for resource-aware dispatch.

STATE_FLOW.md's state ownership matrix (Section 8) confirms that the Scheduler writes exclusively to `step_status` and reads from `pipeline` and `capability`. This document extends STATE_FLOW.md by specifying the semantics of each state value in `step_status` and the transition rules that govern state changes.

#### 11.11 SYSTEM_FLOW.md

SYSTEM_FLOW.md Section 3.6 (Phase 6: Scheduling) describes the scheduling phase at the system level. The scheduling phase is the bridge between pipeline planning (Phase 5) and execution (Phase 7). The Scheduler reads the pipeline produced in Phase 5, sequences the steps, assigns resource budgets, and dispatches the first step.

Phase 6 is a thin phase in the system flow — the Scheduler dispatches the first step and enters DISPATCHING state. The bulk of scheduling activity occurs concurrently with execution (Phase 7), as the Scheduler dispatches subsequent steps in response to `StepCompleted` events. This concurrent model is consistent with the SYSTEM_FLOW.md description: "On step completion: checkpoint is created → Event `StepCompleted` published → Scheduler dispatches next step."

#### 11.12 RUNTIME_INVARIANTS.md

RUNTIME_INVARIANTS.md defines the immutable rules that constrain all runtime behavior, including scheduling. The following invariants are directly relevant to the scheduling model:

- **INV-ST-002 (One Primary Writer Per State Category):** The Scheduler is the sole primary writer of `step_status`. No other subsystem may write to this category.
- **INV-ST-004 (Monotonically Increasing State Versions):** The Scheduler's state writes to `step_status` must increment version numbers monotonically. This ensures that all observers can detect state changes.
- **INV-ST-005 (Atomic State Transitions):** The Scheduler's state writes are atomic — a step either transitions fully to a new state, or it does not transition at all.
- **INV-DT-001 (Identical Inputs Produce Identical Outputs):** The Scheduler's dispatch decisions must be deterministic, as specified in Section 9.1 of this document.
- **INV-DT-004 (All Decisions Are Deterministic Functions):** Every Scheduler decision is a function of observed state and scheduling rules, as specified in Section 2.2 of this document.

---

### Document Control

| Version | Date | Author | Change Description |
|---|---|---|---|
| v1.0 | 2026-07-05 | ALR Architecture Team | Initial approved specification. Consistent with SAS v1.0 (FROZEN) and SBRC v1.0 (APPROVED). |
