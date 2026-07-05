# PIPELINE RUNTIME
## Pipeline Execution, Synchronization, Adaptation, and Completion Model — Autonomous Learning Runtime Blueprint v1.0

| Attribute | Value |
|---|---|
| **Document ID** | ALR-RT-PR-001 |
| **Revision** | v1.0 |
| **Status** | APPROVED |
| **Architecture Baseline** | SAS v1.0 (FROZEN) |
| **Blueprint Reference** | SBRC v1.0 (APPROVED) |
| **Architecture Layer** | Runtime (RT-01 Pipeline Planner, RT-02 Scheduler, RT-04 Execution Engine, RT-06 Recovery Manager) |
| **Governing Paradigm** | OEDEO (Observe → Evaluate → Decide → Execute → Observe Again) |
| **Writing Style** | Professional Runtime Specification |
| **Cross-References** | SCHEDULER_MODEL.md, EXECUTION_LIFECYCLE.md, STATE_MACHINE.md, OEDEO_RUNTIME.md, RUNTIME_KERNEL.md, CHECKPOINT_MODEL.md, RECOVERY_MODEL.md, RUNTIME_INVARIANTS.md, STATE_FLOW.md, DECISION_FLOW.md, SYSTEM_FLOW.md, SUBSYSTEM_INTERACTION.md |

---

## 1. Purpose

Pipeline execution is the central operational concern of the Autonomous Learning Runtime. Every learning goal, once decomposed by the Knowledge Engine into a ranked set of strategies and selected by the user, must be realized as an executable sequence of computational steps. The pipeline is the bridge between strategic intent and operational reality — it transforms what should be done into a concrete, ordered, observable sequence of what will be done. Formal specification of pipeline runtime behavior is required for five architecturally significant reasons.

**First, pipeline execution spans multiple runtime subsystems with distinct responsibilities.** The Pipeline Planner (RT-01) creates the pipeline structure. The Scheduler (RT-02) dispatches individual steps. The Execution Engine (RT-04) executes each step and produces results. The Recovery Manager (RT-06) handles failures that occur during execution. These four subsystems must operate under a shared model of pipeline state, ownership, and lifecycle. Without a formal runtime specification, the handoffs between these subsystems would be governed by implicit assumptions rather than architecturally defined contracts. Implicit assumptions produce race conditions, deadlocks, and unrecoverable state inconsistencies.

**Second, pipeline execution is not instantaneous.** A pipeline may execute for seconds, minutes, or hours depending on the complexity of the strategy, the size of the dataset, and the computational resources available. During this extended execution window, conditions change. Resources become constrained. The user may pause, cancel, or request strategy changes. Failures may occur. The runtime must handle all of these conditions without compromising execution integrity. This requires a formally defined state machine that governs every pipeline-level state transition, every allowed path, and every recovery route.

**Third, pipeline execution must be deterministic and reproducible.** The same pipeline, operating on the same data under the same initial conditions, must produce the same sequence of step executions and the same final results. Determinism is the foundation of the ALR's educational mission: a learner must be able to retrace an analytical journey, understand why each step occurred, and trust that the outcomes are not artifacts of timing, resource fluctuations, or non-deterministic scheduling decisions. Pipeline runtime specification enforces this determinism by fixing the execution order, the synchronization points, and the state transition rules.

**Fourth, pipeline execution is the primary user-observable activity.** During execution, the user sees living charts, reads runtime explanations, and observes step-by-step progress. The pipeline runtime model determines what the user sees, when they see it, and how they can interact with the ongoing computation. Every user interaction — pause, resume, cancel, inspect, modify — maps to a well-defined pipeline runtime state transition. The runtime model must define these mappings explicitly so that user expectations and system behavior remain aligned.

**Fifth, pipeline execution is the boundary between recoverable and non-recoverable system states.** Before a pipeline step executes, the system state is purely representational — goals, strategies, plans. After a step executes, the system state includes computational results, learned parameters, and transformed data. These artifacts have cost and value. Preserving them through failures and enabling recovery from the last consistent checkpoint is a runtime responsibility that cannot be fulfilled without a formal model of pipeline progression, checkpoint placement, and rollback semantics.

This document specifies the pipeline runtime model in its entirety: the lifecycle of a pipeline from creation through completion, the ownership model that governs which subsystem controls each phase, the step execution model that defines how individual steps are performed, the synchronization protocol that enforces ordering and data flow, the adaptation mechanisms that allow pipelines to respond to changing conditions, the completion detection and signaling protocol, the formal state machine that governs pipeline-level transitions, the quality guarantees that every pipeline execution must satisfy, and the relationships between this document and the other runtime specifications that together define the ALR execution substrate.

---

## 2. Pipeline Execution Lifecycle

A pipeline progresses through nine named stages from its creation by the Pipeline Planner to its terminal disposition. Each stage is a distinct phase of the pipeline runtime model with defined entry conditions, operational behavior, exit conditions, ownership, and failure modes. Stages are sequential and non-overlapping — a pipeline exists in exactly one stage at any moment. The transition between stages is atomic and observable through the `pipeline` state category in the State Repository.

---

### 2.1 CREATED

**Definition:** The pipeline has been defined by the Pipeline Planner (RT-01) from the selected strategy. The planner has decomposed the strategy into an ordered sequence of steps, each with an operation type, parameter set, resource budget, dependency declarations, and checkpoint directives. The complete pipeline structure has been written to the `pipeline` state category in the State Repository. The pipeline exists as a structured plan — it has not yet been validated, queued, or executed.

**Entry Condition:** The Pipeline Planner (RT-01) completes its decomposition of the selected strategy. The planner reads the strategy definition from the Knowledge Engine's ranked strategy output, reads the current capability model to obtain resource budgets, and produces a step sequence that satisfies the strategy's operational requirements. The planner writes the full pipeline structure — steps, dependencies, parameters, resource budgets, checkpoint markers — to the `pipeline` state category. The `PipelineGenerated` event is published on the Event Bus.

**Operational Behavior:** During the CREATED stage, no runtime subsystem acts upon the pipeline. The pipeline structure is stored but not loaded by the Scheduler. No resources are allocated. No computation occurs. The pipeline is in a quiescent state awaiting transition to the next stage. The Pipeline Planner may re-read the pipeline structure for verification purposes but does not modify it — the pipeline is immutable from the moment it is written until it enters the VALIDATED stage.

**Exit Condition:** The Scheduler (RT-02) observes the `PipelineGenerated` event, reads the pipeline structure from the State Repository, and initiates the validation process. The pipeline transitions from CREATED to VALIDATED.

**Ownership:** Pipeline Planner (RT-01) owns the CREATED stage as the writer of the `pipeline` state category. No other subsystem writes to the pipeline during this stage.

**Failure Modes:** The CREATED stage has no failure modes within the stage itself. The pipeline was successfully created and written. Failures that occur during pipeline creation — such as strategy decomposition failure or resource budget overrun — prevent the pipeline from reaching the CREATED stage and are handled by the Pipeline Planner's internal error handling before the pipeline is ever committed to the State Repository.

---

### 2.2 VALIDATED

**Definition:** The pipeline has been checked for structural and semantic consistency. Validation confirms that step dependencies form a resolvable graph with no circular references, that data flow between steps is consistent with declared input and output contracts, that resource budgets are within available capacity, and that checkpoint placement follows the checkpoint model guidelines. A validated pipeline is guaranteed to be executable in principle — all architecturally preventable execution-time failures have been ruled out.

**Entry Condition:** The Scheduler (RT-02) reads the pipeline structure from the State Repository and performs validation. The Scheduler examines the dependency graph for cycles, verifies that each step's declared inputs correspond to a prior step's declared outputs, checks that the sum of resource budgets does not exceed the capability model's current allocation, and confirms that the checkpoint plan is consistent with the step sequence.

**Operational Behavior:** Validation is a read-only operation on the pipeline structure. The Scheduler does not modify the pipeline during validation. Validation proceeds deterministically: given the same pipeline structure and the same capability model state, validation always produces the same result. No external state is consulted during validation — only the pipeline structure and the capability model are referenced.

**Exit Condition:** Validation completes successfully. The Scheduler updates the `pipeline` state category to reflect the VALIDATED status, or writes the validated status to a separate validation field within the pipeline record. The pipeline transitions from VALIDATED to QUEUED. If validation fails, the pipeline transitions to FAILED with a validation error record.

**Ownership:** Scheduler (RT-02) owns the VALIDATED stage. The Scheduler is the sole authority for pipeline validation. No other subsystem participates in or overrides the validation decision.

**Failure Modes:** Two validation failure modes are defined. **Circular dependency:** The dependency graph contains a cycle. The Scheduler records the cycle participants in the validation error and transitions the pipeline to FAILED. Recovery requires regeneration of the pipeline by the Pipeline Planner with corrected dependencies. **Resource budget overrun:** The sum of step resource budgets exceeds the capability model's available allocation. The Scheduler records the overrun amount and transitions the pipeline to FAILED. Recovery may involve reducing step budgets, changing the strategy, or waiting for resource availability. In both cases, the pipeline is not discarded — it remains in FAILED state with diagnostic information for the user.

---

### 2.3 QUEUED

**Definition:** The pipeline has been validated and accepted into the execution queue. It is awaiting resource availability for its first step. The pipeline is in a holding state where it is known to the Scheduler, its steps are tracked in the internal dispatch map, but no step has yet been dispatched. Multiple pipelines may exist in the QUEUED stage simultaneously — the Scheduler manages queue ordering according to the priority model defined in SCHEDULER_MODEL.md.

**Entry Condition:** Validation completes successfully. The Scheduler adds the pipeline to its internal dispatch queue and writes the QUEUED status to the `pipeline` state category. The Scheduler evaluates the first step's dependencies (which for the first step are trivially satisfied — no prior step outputs are required) and begins monitoring resource availability for dispatch.

**Operational Behavior:** During the QUEUED stage, the Scheduler evaluates the first step's readiness on each OEDEO cycle or on each relevant state change event. Readiness evaluation considers: are all dependencies satisfied? Are sufficient resources available according to the capability model? Is the pipeline at the head of the dispatch queue? Is any pause or cancellation request in effect? If all conditions are satisfied, the Scheduler prepares to dispatch the first step. The pipeline remains in QUEUED until the first step transitions to DISPATCHED.

**Exit Condition:** The Scheduler determines that the first step's dependencies are satisfied and sufficient resources are available. The Scheduler dispatches the first step by writing its status to DISPATCHED in the `step_status` state category and publishing the `StepDispatched` event. The pipeline transitions from QUEUED to EXECUTING.

**Ownership:** Scheduler (RT-02) owns the QUEUED stage. The Scheduler manages the queue ordering, evaluates dispatch readiness, and controls the transition to EXECUTING.

**Failure Modes:** **Resource starvation:** A pipeline remains in QUEUED indefinitely because resources are never sufficient for its first step. The Scheduler implements a starvation timeout (default: 30 seconds). If the first step cannot be dispatched within the timeout, the Scheduler publishes a `ResourceStarvation` event and transitions the pipeline to FAILED with a starvation record. The user is notified that the pipeline could not start due to resource constraints. **Cancellation during queue:** The user may cancel the pipeline while it is in QUEUED. The Scheduler removes the pipeline from the dispatch queue, marks all steps as CANCELLED, and transitions the pipeline to CANCELLED. No step is dispatched.

---

### 2.4 EXECUTING

**Definition:** The pipeline is actively executing. At least one step has been dispatched, and the pipeline has not yet reached completion. Steps are executing sequentially — the first step is running, has completed, or has failed, and the Scheduler is dispatching subsequent steps as dependencies are resolved. The EXECUTING stage is the longest stage in the pipeline lifecycle and the stage during which the most runtime activity occurs: steps execute, checkpoints are created, visualizations update, runtime explanations are generated, and the user may interact with the running pipeline through pause, inspection, and modification.

**Entry Condition:** The first step transitions from QUEUED (pipeline-level) to DISPATCHED (step-level). The `StepDispatched` event is published. The Execution Engine acknowledges the dispatch and transitions to RUNNING. The pipeline-level state is set to EXECUTING.

**Operational Behavior:** During EXECUTING, the Scheduler, Execution Engine, and supporting runtime subsystems operate in concert. The Scheduler monitors step completion and dispatches subsequent steps according to the pipeline's dependency graph and sequential ordering. The Execution Engine executes each dispatched step, writing results to the State Repository and publishing completion events. The Checkpoint System (RT-05) creates checkpoints at step boundaries and at architecturally defined intervals. The Visualization Manager (RT-08) updates living charts based on execution state changes. The Runtime Explanation Generator (RT-09) produces narrative explanations of step results and adaptation decisions. The Resource Observer (RT-03) monitors hardware conditions and publishes pressure events if thresholds are crossed.

The pipeline remains in EXECUTING as long as steps are being dispatched and completed. During EXECUTING, the pipeline may experience transient conditions — pauses, degradations, or step failures — without leaving the EXECUTING stage. These are sub-states or parallel conditions that do not require a pipeline-level stage transition. Only terminal conditions (all steps completed, unrecoverable failure, user cancellation, or rollback initiation) cause the pipeline to leave EXECUTING.

**Exit Condition:** One of four conditions causes the pipeline to exit the EXECUTING stage. **All steps completed successfully:** The last step transitions to COMPLETED. The Execution Engine publishes `PipelineCompleted`. The pipeline transitions to COMPLETED. **Unrecoverable step failure:** A step fails and the Recovery Manager determines that recovery is not possible. The pipeline transitions to FAILED. **User or system cancellation:** A cancellation request is processed. All remaining steps are marked CANCELLED. The pipeline transitions to CANCELLED. **Rollback initiation:** A step failure triggers recovery that requires rolling back to a checkpoint. The pipeline transitions to ROLLED_BACK while the rollback is executed.

**Ownership:** The EXECUTING stage is co-owned by the Scheduler (RT-02), Execution Engine (RT-04), and Recovery Manager (RT-06). The Scheduler controls step dispatch. The Execution Engine controls step execution. The Recovery Manager controls failure handling. All three subsystems read and write their respective state categories during this stage.

**Failure Modes:** All failure modes in the EXECUTING stage are step-level failures that are handled by the step execution model and the recovery model. Pipeline-level failures — conditions that require terminating the entire pipeline — are limited to unrecoverable step failures where no checkpoint is available and no recovery action is defined.

---

### 2.5 PAUSED

**Definition:** Pipeline execution has been temporarily suspended. No steps are being dispatched or executed. The current execution state — the state of the last completed step, the checkpoint that was created at the last step boundary, and the Scheduler's dispatch position — has been preserved for resumption. The pipeline is in a quiescent state where the user may inspect intermediate results, modify parameters, or initiate other actions before choosing to resume or cancel.

**Entry Condition:** A pause request is received and processed. The pause request may originate from the user (through the Workspace Manager) or from the system (due to resource pressure crossing the pause threshold). The pause protocol is: (a) the current step, if any, completes its current atomic operation; (b) the Execution Engine transitions to PAUSED state; (c) the Checkpoint System creates a checkpoint capturing all execution state at the pause boundary; (d) the Scheduler pauses dispatch of any subsequent steps; (e) the pipeline-level state is set to PAUSED.

**Operational Behavior:** During PAUSED, no pipeline computation occurs. The Execution Engine is in a low-power state — it maintains event bus subscriptions and heartbeat signals but does not process steps. The Scheduler holds the dispatch queue at its current position. The Checkpoint System has preserved the state at the pause boundary. The Visualization Manager and Runtime Explanation Generator may continue to operate on the paused state, rendering the last available results and explanations for user inspection. The user may interact with the paused pipeline through the user interface: inspecting results, viewing explanations, modifying parameters for remaining steps, or choosing to resume or cancel.

**Exit Condition:** One of two conditions causes the pipeline to exit the PAUSED stage. **Resume request:** The user or system requests resumption. The Checkpoint System loads the paused state. The Execution Engine transitions from PAUSED to READY and then to RUNNING. The Scheduler resumes dispatch from the paused position. The pipeline transitions from PAUSED to EXECUTING. **Cancellation request:** The user or system cancels the pipeline during pause. The pipeline transitions from PAUSED to CANCELLED. No execution state is lost — the checkpoint created at pause time preserves all results.

**Ownership:** The PAUSED stage is co-owned by the Execution Engine (RT-04) — which manages the paused execution state — and the Scheduler (RT-02) — which manages the paused dispatch queue. The Checkpoint System (RT-05) owns the persisted state that enables resumption.

**Failure Modes:** **Pause failure:** If the checkpoint creation during pause fails, the pipeline enters a FAILED state because resumption cannot be guaranteed. The user is notified that pause could not be completed and that the pipeline has been terminated at the last successful checkpoint boundary. **Resume failure:** If the checkpoint loaded during resume is corrupted or inconsistent, the Execution Engine fails to transition to READY. The pipeline remains in PAUSED. The user is notified and may choose to cancel or retry with an earlier checkpoint.

---

### 2.6 COMPLETED

**Definition:** All pipeline steps have finished successfully. Every step in the pipeline has been dispatched, executed, and has produced its output. All output artifacts have been written to the State Repository or workspace. All checkpoints have been created. The pipeline has reached its intended terminal state — the strategy has been fully realized.

**Entry Condition:** The last step in the pipeline completes successfully. The Execution Engine publishes `StepCompleted` for the final step. The Scheduler determines that no further steps remain in the dispatch queue. The Execution Engine transitions to COMPLETED state and publishes `PipelineCompleted`. The pipeline-level state is set to COMPLETED.

**Operational Behavior:** Upon entering COMPLETED, the runtime initiates the completion protocol. The Checkpoint System creates a final checkpoint capturing the complete execution state. The Execution Engine releases all allocated resources — memory, compute handles, temporary storage. The Scheduler clears its internal dispatch queue. The Visualization Manager renders the final state of all living charts. The Runtime Explanation Generator compiles the complete narrative of execution events. The Educational Experience Integrator (UL-06) begins the Reflection and Completion phase, reading all execution results, metrics, and explanations to produce the integrated learning report.

During COMPLETED, the pipeline structure in the `pipeline` state category is marked as completed but preserved in full — all steps, their parameters, execution metrics, and output references remain available for inspection, audit, and comparison. The pipeline is immutable after completion. No further modifications are permitted.

**Exit Condition:** COMPLETED is a terminal stage. The pipeline remains in COMPLETED for the duration of the session. The user may initiate a new goal, which triggers a new lifecycle with a new pipeline. The completed pipeline's state is archived in the session workspace for later reference.

**Ownership:** Execution Engine (RT-04) owns the COMPLETED stage as the writer of the `execution_state` and `execution_metrics` state categories. The Scheduler (RT-02) observes completion and clears its queue. The Checkpoint System (RT-05) creates the final checkpoint.

**Failure Modes:** The COMPLETED stage has no internal failure modes because all steps have already completed successfully. The final checkpoint creation may fail — if so, the pipeline is still reported as COMPLETED, but the final checkpoint is absent. The user is notified that the final checkpoint is unavailable for potential future restore.

---

### 2.7 FAILED

**Definition:** One or more pipeline steps have failed, and the pipeline cannot continue. Recovery has been attempted — through step retry, parameter adjustment, or checkpoint restore — and all recovery options have been exhausted. The pipeline has reached an unrecoverable terminal state. Partial results produced before the failure are preserved.

**Entry Condition:** A step fails during execution. The Execution Engine publishes `FailureDetected`. The Recovery Manager (RT-06) assesses the failure and attempts recovery actions. If all recovery actions are exhausted without success, the Recovery Manager declares the failure unrecoverable. The pipeline-level state is set to FAILED.

**Operational Behavior:** Upon entering FAILED, the runtime initiates the failure protocol. The Execution Engine freezes the execution state at the moment of failure — the failed step's status, the last successful checkpoint, and all partial results are preserved. The Checkpoint System creates a failure checkpoint that captures the state at failure for diagnostic purposes. The Recovery Manager writes a detailed failure record to the `recovery_status` state category, including failure type, failure context, attempted recovery actions, and the reason recovery was unsuccessful. The runtime notifies the user through the Workspace Manager that the pipeline has failed.

During FAILED, the runtime preserves all state for inspection. The user may view the failed step's error context, the execution trajectory that led to the failure, and any partial results produced. The user may choose to restart the pipeline from the last successful checkpoint, select an alternative strategy, modify the goal, or abandon the session.

**Exit Condition:** FAILED is a terminal stage from the perspective of the current execution session. The pipeline remains in FAILED. The user may initiate a new pipeline (from the same or different strategy), which creates a new lifecycle instance. Alternatively, the user may request a checkpoint restore to a previous successful checkpoint, which effectively rolls back execution state and creates a new execution trajectory from that checkpoint.

**Ownership:** Recovery Manager (RT-06) owns the FAILED stage as the writer of the `recovery_status` state category. The Execution Engine (RT-04) owns the frozen execution state. The Scheduler (RT-02) holds the dispatch queue at the point of failure.

**Failure Modes:** The FAILED stage is itself a failure mode — it is the terminal outcome of unrecoverable step failure. No secondary failure modes are defined for this stage.

---

### 2.8 CANCELLED

**Definition:** The pipeline has been terminated by deliberate decision before reaching its natural completion. Cancellation is not a failure — it is an intentional act by the user or the system to stop execution. Partial results produced before cancellation are preserved according to the cancellation protocol. The pipeline is in a terminal state from which no further execution is possible.

**Entry Condition:** A cancellation request is received and processed. The request may originate from the user (through the Workspace Manager) or from the system (due to resource exhaustion, unrecoverable failure in a critical step, or strategy change). The Scheduler processes the cancellation: if a step is currently running, the Execution Engine completes the current atomic operation and terminates; all remaining steps are marked as CANCELLED in the `step_status` state category. The Checkpoint System creates a final cancellation checkpoint preserving all results up to the cancellation point. The pipeline-level state is set to CANCELLED.

**Operational Behavior:** Upon entering CANCELLED, the runtime initiates the cancellation completion protocol. All runtime resources allocated to the pipeline are released — memory, compute handles, temporary storage. The Scheduler clears its dispatch queue. The Execution Engine transitions to a terminal state. The final cancellation checkpoint is indexed in the checkpoint list for potential future inspection.

The cancelled pipeline's structure and partial results remain available in the State Repository. The user may view what was completed, what was cancelled, and the cancellation reason. The user may choose to export partial results, initiate a new goal, or modify the existing goal and restart.

**Exit Condition:** CANCELLED is a terminal stage. The pipeline remains in CANCELLED for the duration of the session. A new pipeline must be created for any further execution.

**Ownership:** Scheduler (RT-02) owns the CANCELLED stage as the primary writer of the cancellation decision. The Execution Engine (RT-04) coordinates step termination. The Checkpoint System (RT-05) creates the final cancellation checkpoint.

**Failure Modes:** **Orphaned step:** If a step fails to terminate within the cancellation timeout (default: 5 seconds), the step is force-terminated with a warning. The partial results up to the last atomic operation are preserved. The cancellation is still considered successful, but the orphaned step event is logged. **Checkpoint failure during cancellation:** If the final cancellation checkpoint cannot be created, cancellation still proceeds. Partial results are preserved in the State Repository but are not checkpointed to persistent storage.

---

### 2.9 ROLLED_BACK

**Definition:** Post-failure recovery has been initiated, and the pipeline has been restored to the last valid checkpoint. The ROLLED_BACK stage represents a transitional state between the failed execution and the resumed execution. The pipeline's state has been reverted to a previous consistent state, and the pipeline is prepared for re-execution from that point. Steps that were completed after the checkpoint are marked as ROLLED_BACK in the step status.

**Entry Condition:** A step failure triggers recovery. The Recovery Manager (RT-06) determines that recovery is possible by restoring the last successful checkpoint. The Recovery Manager initiates the rollback: (a) the checkpoint is loaded; (b) the `pipeline` state category is reverted to the checkpointed structure; (c) all `step_status` entries for steps after the checkpoint are set to ROLLED_BACK; (d) the `execution_state` category is restored to the checkpointed engine state; (e) the pipeline-level state is set to ROLLED_BACK.

**Operational Behavior:** During ROLLED_BACK, the runtime is in a transitional state. The Execution Engine has been restored to the checkpointed state and is preparing to resume execution. The Scheduler has identified the first step after the checkpoint and is evaluating its dispatch readiness. The Checkpoint System has verified the integrity of the restored checkpoint. The Visualization Manager and Runtime Explanation Generator are reset to match the checkpointed state.

The ROLLED_BACK stage is inherently transient. The runtime moves through this stage as quickly as possible — the goal is to return to EXECUTING. The duration of ROLLED_BACK is determined by the time required to load and verify the checkpoint and to reset the runtime subsystems to the checkpointed state.

**Exit Condition:** The rollback is complete. The Execution Engine is in READY state. The Scheduler has identified the next step to dispatch. The pipeline transitions from ROLLED_BACK to EXECUTING. Re-execution begins from the step immediately after the checkpoint boundary.

**Ownership:** Recovery Manager (RT-06) owns the ROLLED_BACK stage. The Recovery Manager initiates the rollback, selects the checkpoint, and verifies the restored state. The Execution Engine (RT-04) loads the checkpointed state. The Scheduler (RT-02) resets the dispatch queue to the restored position.

**Failure Modes:** **Checkpoint corruption:** If the selected checkpoint is found to be corrupted during loading, the Recovery Manager attempts the next most recent checkpoint. If no valid checkpoint exists, the rollback fails and the pipeline transitions to FAILED. **State inconsistency after rollback:** If the restored state is internally inconsistent — for example, the `pipeline` state and `step_status` state refer to different step versions — the Recovery Manager detects the inconsistency during verification and transitions the pipeline to FAILED with a consistency violation record.

---

## 3. Pipeline Ownership

Pipeline ownership defines which runtime subsystem is authorized to mutate pipeline state at each stage of the lifecycle. Ownership is not shared — at any moment, exactly one runtime subsystem holds write authority over the pipeline-level state. This single-writer model prevents conflicting state transitions and ensures that every pipeline state change is attributable to a specific subsystem.

### 3.1 Pipeline Planner (RT-01)

The Pipeline Planner is the sole creator of pipeline structures. It holds write authority over the `pipeline` state category during the CREATED stage. The planner decomposes the selected strategy into steps, assigns dependencies, allocates resource budgets, and inserts checkpoint directives. After the pipeline is committed to the State Repository, the planner's write authority is relinquished. The planner does not participate in execution, does not modify the pipeline during execution, and does not influence step dispatch or resource allocation. Its responsibility begins with strategy selection and ends with pipeline creation.

The Pipeline Planner is the only subsystem that writes step composition decisions. It determines which steps are included, in what order they execute, what parameters each step receives, and where checkpoints are placed. These decisions are made during the Planning Mode of the Knowledge Engine's lifecycle (as defined in ENGINE_SPEC.md) and are never revisited during execution without explicit user authorization for strategy modification.

### 3.2 Scheduler (RT-02)

The Scheduler holds write authority over the `step_status` state category from the moment the pipeline is loaded until the last step reaches a terminal state. The Scheduler manages the dispatch lifecycle: it transitions steps from CREATED through QUEUED, READY, DISPATCHED, and to their terminal states (COMPLETED, FAILED, or CANCELLED). The Scheduler also writes the rollback status for steps that are reverted during recovery.

The Scheduler's ownership of step dispatch includes the authority to delay, hold, or cancel step dispatch based on resource availability, dependency resolution, and pipeline priority. The Scheduler does not execute steps — it dispatches them. Execution ownership belongs to the Execution Engine.

### 3.3 Execution Engine (RT-04)

The Execution Engine holds write authority over the `execution_state` and `execution_metrics` state categories during the EXECUTING, PAUSED, COMPLETED, and FAILED stages. The engine controls all execution-related state: whether a step is running, paused, completed, or failed; what computational resources are consumed; and what output artifacts are produced.

The Execution Engine's ownership is confined to execution state. It does not modify the pipeline structure, does not alter step sequencing, and does not change resource budgets. It operates within the contracts established by the Pipeline Planner and enforced by the Scheduler. If the engine encounters a condition that requires deviation from the pipeline plan — such as resource exhaustion or numerical instability — it does not modify the pipeline directly. Instead, it publishes a failure event or degradation signal that triggers the appropriate recovery or adaptation response from the subsystems that own those responsibilities.

### 3.4 Recovery Manager (RT-06)

The Recovery Manager holds write authority over the `recovery_status` state category and temporary authority over the `pipeline` and `step_status` categories during rollback operations. When the Recovery Manager initiates a rollback, it temporarily assumes write authority to restore the pipeline structure and step statuses to their checkpointed values. This temporary authority is bounded — it lasts only for the duration of the rollback operation, after which authority returns to the Scheduler (for dispatch) and the Execution Engine (for execution).

The Recovery Manager does not modify the pipeline during normal execution. It does not alter step parameters, change resource budgets, or influence step dispatch. Its role is purely restorative: when failures occur, the Recovery Manager assesses whether recovery is possible and executes the recovery action, which may include rollback to a checkpoint.

### 3.5 Ownership Boundaries and Non-Violation

No subsystem other than the four listed above may modify pipeline state at any stage. The Knowledge Engine does not modify pipelines — it produces strategies, which the Pipeline Planner consumes. The Workspace Manager does not modify pipelines — it observes pipeline state and translates user commands (pause, cancel, modify) into events that the runtime subsystems process. The Visualization Manager and Runtime Explanation Generator are read-only observers of pipeline state — they never write to pipeline-related state categories.

This ownership model is enforced by the Runtime Kernel through the State Repository's access control mechanism. Every write to a pipeline-related state category is validated against the writer's identity. Unauthorized writes are rejected and logged as architectural violations. The ownership boundaries are frozen in SAS v1.0 and are not subject to modification without a formal architectural revision.

---

## 4. Step Execution Model

Individual step execution is the atomic unit of pipeline work. Each step in the pipeline represents a discrete computational operation — a data transformation, a model training procedure, an evaluation computation, or a result serialization step. The step execution model defines how steps receive input, perform their operation, produce output, and signal completion.

### 4.1 Step Input Acquisition

A step begins execution when the Execution Engine receives a dispatch notification from the Scheduler. The step's input contract specifies which state categories and workspace artifacts the step requires. These inputs are the outputs of previous steps in the pipeline, as declared by the dependency graph.

The Execution Engine reads the step's required inputs from the State Repository. For steps that depend on the output of a prior step, the input is the state category that the prior step wrote during its execution. For the first step in the pipeline, inputs are the initial data artifacts — the dataset profile, the goal specification, and any user-provided parameters.

Input acquisition is a read operation only. The Execution Engine does not transform or validate inputs during acquisition — it reads them as they exist in the State Repository. If required inputs are not present (because a prior step failed to write its output), the step enters the FAILED state with a missing-input error.

### 4.2 Step Operation Execution

The step operation is the core computational activity. The Execution Engine invokes the operation specified by the step's operation type, using the parameters declared in the pipeline structure. The operation executes synchronously within the Execution Engine's OEDEO cycle — the engine does not dispatch parallel sub-operations within a single step in the v1 architecture.

During execution, the Execution Engine monitors resource consumption against the step's declared resource budget. If consumption approaches the budget ceiling, the engine may apply degradation measures as defined in the adaptation model (Section 6). If consumption exceeds the budget ceiling, the engine terminates the step with a resource overrun error.

The step operation is opaque to the pipeline runtime model. The runtime does not prescribe how operations are implemented — it defines the contract within which operations execute: the input acquisition, the output production, the resource monitoring, and the completion signaling. The internal behavior of the operation — the algorithms it uses, the data structures it manipulates, the libraries it invokes — is outside the scope of the pipeline runtime model.

### 4.3 Step Output Production

Upon successful completion of the operation, the Execution Engine writes the step's output to the State Repository. The output contract — declared during pipeline creation — specifies which state category or categories receive the output, the schema of the output data, and any metadata that must accompany the output.

Output production is an atomic write operation within the State Repository's atomicity guarantees. The step's output is either fully written and observable, or not written at all. Partial output states are not permitted. After the output is written, the step's resource allocation is released — memory pages are freed, compute handles are closed, and temporary files are deleted.

### 4.4 Step Completion Signaling

After output production, the Execution Engine updates the step's status in the `step_status` state category to COMPLETED and publishes the `StepCompleted` event on the Event Bus. The event carries the step identifier, the completion timestamp, and references to the output state categories.

The Scheduler receives the `StepCompleted` event and updates its internal dependency map. Steps that declared a dependency on the completed step's output are re-evaluated — if all their dependencies are now satisfied, they transition from QUEUED to READY. The Scheduler then applies the dispatch logic to determine which READY step to dispatch next.

### 4.5 Synchronous Execution Within the OEDEO Cycle

Step execution is synchronous within the OEDEO cycle of the Execution Engine. The engine's cycle proceeds as follows:

**Observe:** The engine observes the `step_status` category and detects a step in DISPATCHED state. It reads the step's operation type, parameters, resource budget, and input contracts from the `pipeline` state category.

**Evaluate:** The engine evaluates whether all preconditions for execution are satisfied: required inputs are present in the State Repository, resource budget is within the capability model's allocation, and the step's execution context is valid.

**Decide:** The engine decides to proceed with execution. It transitions its internal state machine to RUNNING and prepares the execution environment.

**Execute:** The engine performs the step operation: acquires inputs, invokes the operation, monitors resource consumption, produces output, and writes results to the State Repository.

**Observe Again:** The engine observes the completed execution state, verifies that outputs were written correctly, and updates the `step_status` category to COMPLETED. It publishes the `StepCompleted` event and returns to the READY state to await the next dispatch.

This synchronous cycle ensures that the Execution Engine is always in a known state. There is no overlapping execution of multiple steps within a single engine instance. The engine completes one step fully before acknowledging the next dispatch.

---

## 5. Pipeline Synchronization

Synchronization is the mechanism that ensures orderly progression of pipeline steps. In the v1 architecture, synchronization is governed by three principles: sequential execution, data dependency enforcement, and resource dependency management. Synchronization is enforced by the Scheduler (RT-02), which acts as the gatekeeper between steps.

### 5.1 Sequential Execution

Pipeline steps execute sequentially in the v1 architecture. Step N+1 begins only after step N has completed — either successfully (COMPLETED) or in a manner that allows the pipeline to proceed (SKIPPED or SUBSTITUTED, as determined by the recovery model). No parallel execution of pipeline steps is permitted within a single pipeline.

Sequential execution is an architectural choice, not a limitation. It eliminates the class of concurrency bugs that arise from parallel step execution — race conditions on shared state, deadlocks on resource contention, and non-deterministic output ordering. It simplifies the state model: only one step can be in an active execution state at any time. It ensures that the user can follow the pipeline's progress step by step without ambiguity.

Sequential execution does not mean that the system as a whole is single-threaded. The Visualization Manager, Runtime Explanation Generator, Chart Narrative Generator, Resource Observer, and Memory Manager all operate concurrently with step execution. These subsystems observe execution state and produce their outputs without blocking or being blocked by the step execution cycle. The sequential constraint applies only to pipeline step dispatch — the critical path of step N completing before step N+1 begins.

### 5.2 Data Dependency Enforcement

Each step in the pipeline declares its data dependencies as part of the pipeline structure created by the Pipeline Planner. A data dependency specifies that the step requires the output of a prior step as its input. The dependency is expressed as a reference to the output state category of the prior step.

The Scheduler enforces data dependencies by maintaining a dependency satisfaction map. When a step completes and writes its output, the Scheduler marks all downstream dependencies that reference that output as SATISFIED. A step whose dependencies are all SATISFIED becomes eligible for dispatch — it transitions from QUEUED to READY.

Data dependency enforcement is strict. A step whose data dependencies are not satisfied cannot be dispatched, regardless of resource availability or pipeline priority. This strictness ensures that no step ever executes with incomplete or stale inputs. If a step's data dependency can never be satisfied — because the upstream step failed and recovery is not possible — the dependent step is marked as FAILED with an unsatisfied-dependency error.

### 5.3 Resource Dependency Management

Each step also declares its resource dependencies as part of the pipeline structure. Resource dependencies specify the computational resources required for the step to execute — memory capacity, compute time, storage space, and any specialized hardware (such as GPU acceleration).

The Scheduler manages resource dependencies by consulting the capability model before dispatch. The capability model maintains current resource budgets — the amount of each resource type available for allocation. The Scheduler compares the step's declared resource requirements against the current budgets. If all requirements are within budget, the step is eligible for dispatch. If any requirement exceeds budget, the step remains in READY until budgets are sufficient.

Resource dependency management is conservative. The Scheduler does not dispatch steps optimistically, hoping that resources will become available during execution. It dispatches only when resources are confirmed available. This conservative approach prevents resource exhaustion failures during step execution and ensures that the Execution Engine can always allocate the resources it was promised.

### 5.4 Synchronization Enforcement by the Scheduler

The Scheduler enforces all synchronization constraints through its OEDEO cycle. On each cycle — triggered by state changes or by timer — the Scheduler evaluates the dispatch readiness of each step in the QUEUED state. The evaluation checks three conditions in order:

1. **Sequential ordering:** Is it this step's turn in the pipeline sequence? (The step immediately after the last COMPLETED step.)

2. **Data dependencies:** Are all data dependencies satisfied? (All upstream outputs are present in the State Repository.)

3. **Resource dependencies:** Are sufficient resources available? (The capability model confirms budget availability.)

If all three conditions are satisfied, the Scheduler dispatches the step. If any condition is not satisfied, the Scheduler holds the step in QUEUED (for sequential or data dependency violations) or in READY (for resource insufficiency). The Scheduler re-evaluates on the next cycle or on the next relevant state change event.

This triple-condition evaluation ensures that synchronization is deterministic and observable. At any time, the user can inspect the `step_status` state category to see which step is currently executing, which steps are ready but awaiting resources, and which steps are queued awaiting dependencies.

---

## 6. Pipeline Adaptation

Adaptation is the runtime's ability to modify pipeline behavior in response to changing conditions. The v1 architecture defines four categories of adaptation: step-level, pipeline-level, degradation, and recovery. Each category has distinct triggers, ownership, constraints, and user visibility. Adaptation is governed by the principle that the user's strategic intent is preserved — no adaptation changes the fundamental learning strategy without explicit user approval.

### 6.1 Step-Level Adaptation

Step-level adaptation modifies execution parameters within a single step without altering the pipeline structure. The adaptation is confined to the step's parameter set and does not affect other steps, the step sequence, or the overall strategy.

**Triggers:** Step-level adaptation may be triggered by resource pressure (reducing precision or batch size to conserve memory), by execution feedback (adjusting convergence criteria based on observed loss trajectory), or by user request (changing a visualization parameter during execution).

**Scope of adaptation:** Execution parameters are adjusted within ranges defined by the Pipeline Planner during pipeline creation. Precision may be reduced from float64 to float32. Batch size may be reduced within a defined minimum. Convergence tolerance may be relaxed. Feature subset size may be reduced. The adaptation ranges are part of the pipeline structure and are established during strategy decomposition.

**Ownership:** The Execution Engine (RT-04) owns step-level adaptation. The engine monitors execution conditions and applies parameter adjustments within the defined ranges. The engine does not need approval from the Pipeline Planner or the user for adaptation within the defined ranges — the ranges were approved during pipeline creation.

**Observability:** All step-level adaptations are recorded in the `execution_metrics` state category and are reported to the Runtime Explanation Generator, which produces narrative explanations of why the adaptation occurred and what effect it had.

### 6.2 Pipeline-Level Adaptation

Pipeline-level adaptation modifies the structure of the pipeline — steps may be added, removed, or reordered. This is a significant change that affects the execution trajectory and the eventual results. Pipeline-level adaptation is never performed autonomously by the runtime. It requires user approval.

**Triggers:** Pipeline-level adaptation may be triggered by the user requesting a strategy change during execution, by the Knowledge Engine determining that the current strategy is underperforming relative to predictions, or by the failure of a critical step that cannot be recovered but can be substituted.

**Process:** When pipeline-level adaptation is indicated, the runtime pauses execution at the next safe boundary (step completion or checkpoint). The user is presented with the adaptation proposal: which steps would be added, removed, or reordered, and what the impact on results would be. The user may approve, modify, or reject the proposal. If approved, the Pipeline Planner generates a new pipeline structure for the remaining steps. The Scheduler loads the new structure. Execution resumes from the point of adaptation.

**Ownership:** The user owns the approval decision. The Pipeline Planner (RT-01) owns the generation of the adapted pipeline structure. The Scheduler (RT-02) owns the transition from the old structure to the new.

**Constraint on autonomy:** No runtime subsystem may autonomously modify the pipeline structure. The Knowledge Engine may recommend adaptation. The Execution Engine may detect conditions that suggest adaptation. The Recovery Manager may determine that adaptation is necessary for recovery. But only the user — through explicit approval — can authorize pipeline-level adaptation. This constraint preserves the user's ownership of the analytical strategy.

### 6.3 Degradation Adaptation

Degradation adaptation reduces the resource footprint of executing steps without altering the pipeline structure or the strategy. Degradation is a response to resource pressure — the system is consuming more resources than are comfortably available, and degradation prevents resource exhaustion failures while allowing execution to continue.

**Degradation levels:** Degradation proceeds through hierarchical levels, each representing a more aggressive resource reduction:

- **Level 1 — Precision reduction:** Reduce numerical precision from float64 to float32. This reduces memory consumption by approximately 50% for numerical arrays with minimal impact on result quality.
- **Level 2 — Batch size reduction:** Reduce the batch size for iterative algorithms. This reduces peak memory consumption at the cost of increased iteration count.
- **Level 3 — Feature subset reduction:** Reduce the number of features used in modeling steps. This reduces both memory and compute consumption. The feature subset is selected by the step's feature importance heuristics.
- **Level 4 — Algorithm simplification:** Substitute a simpler algorithm with lower resource requirements. For example, replace a neural network with a linear model, or replace ensemble methods with a single learner.

**Activation and deactivation:** Degradation levels are activated by the Execution Engine when resource pressure crosses predefined thresholds (monitored by the Resource Observer). Activation is automatic within the execution context — the engine does not require approval for degradation because the adaptation ranges were established during pipeline creation. Deactivation is gradual: when resource pressure subsides, degradation levels are reduced one at a time, with a stabilization period between reductions to prevent oscillation.

**Ownership:** The Execution Engine (RT-04) owns degradation activation and deactivation. The Resource Observer (RT-03) provides the resource pressure signals that trigger degradation. The Capability Model provides the thresholds that define degradation boundaries.

**Constraint on degradation:** Degradation never changes the strategy. Level 4 (algorithm simplification) substitutes algorithms within the same strategy family — it does not change the learning goal or the analytical approach. If degradation reaches a point where the current strategy cannot be sustained, the runtime initiates a pause and notifies the user, rather than autonomously switching to a different strategy.

### 6.4 Recovery Adaptation

Recovery adaptation modifies pipeline behavior in response to step failure. Recovery adaptation is governed by the Recovery Manager (RT-06) and follows the recovery model defined in RECOVERY_MODEL.md.

**Recovery actions:** When a step fails, the Recovery Manager classifies the failure and selects a recovery action from the following catalog:

- **Retry:** The failed step is retried with the same parameters. Retry is appropriate for transient failures (timeout, temporary resource contention, I/O retry).
- **Retry with modified parameters:** The failed step is retried with adjusted parameters (reduced precision, smaller batch size, relaxed convergence criteria). Modified-parameter retry is appropriate for failures caused by resource constraints or numerical instability.
- **Skip:** The failed step is skipped. Downstream steps receive default or null inputs, which are flagged in their parameters. Skip is appropriate for optional steps whose output is not critical for the pipeline outcome.
- **Substitute:** The failed step is replaced with an alternative operation from a predefined substitution list. Substitute is appropriate when the step's operation is not available (library missing, hardware unsupported) but an equivalent operation exists.
- **Rollback:** Execution rolls back to the last checkpoint. All steps after the checkpoint are re-executed. Rollback is appropriate for failures that indicate state corruption or when the failure context suggests that re-execution with the same parameters will succeed.

**Ownership:** The Recovery Manager (RT-06) owns the selection and execution of recovery actions. The Execution Engine (RT-04) provides the failure context. The Scheduler (RT-02) manages the re-dispatch of recovered steps.

**Observability:** All recovery adaptations are recorded in the `recovery_status` state category and are explained to the user through the Runtime Explanation Generator. The user sees what failed, why the recovery action was selected, and what the impact on results will be.

### 6.5 User-Initiated Adaptation: Strategy Change

The most significant form of pipeline adaptation is user-initiated strategy change. When the user requests a strategy change during execution, the runtime pauses at the next safe boundary, discards the remaining steps of the current strategy, and initiates a new pipeline planning cycle for the new strategy.

The process follows the lifecycle defined in EXECUTION_LIFECYCLE.md Section 3.3 (STRATEGY_CHANGE). The Knowledge Engine re-evaluates the remaining work against the new strategy, the Pipeline Planner generates a new pipeline structure, and execution resumes with the new strategy. All results produced before the strategy change are preserved for comparison.

User-initiated strategy change is the only adaptation path that modifies the fundamental strategic direction of the pipeline. It requires explicit user intent and cannot be triggered by any runtime subsystem autonomously.

---

## 7. Pipeline Completion

Completion is the process by which the runtime detects that all pipeline steps have reached their terminal states and signals the successful conclusion of the pipeline. Completion is not a single event — it is a protocol involving detection, verification, notification, and archival.

### 7.1 Completion Detection

Completion is detected by the Scheduler. After each step completion, the Scheduler evaluates the pipeline's dispatch position. If the step that just completed is the last step in the pipeline sequence, and no steps remain in QUEUED or READY state, then the pipeline is complete.

The Scheduler confirms completion by scanning the `step_status` state category for all steps in the pipeline. If every step is in a terminal state (COMPLETED, SKIPPED, or SUBSTITUTED) and no step is in FAILED or CANCELLED state, the pipeline is considered successfully completed. If some steps are in FAILED or CANCELLED state, the pipeline is considered partially completed.

### 7.2 Partial Completion Preservation

When a pipeline completes with some steps in FAILED or CANCELLED state, the partial results are preserved. The `pipeline` state category retains the complete execution record — which steps succeeded, which failed, which were skipped, and which were cancelled. All output artifacts from successful steps are available in the State Repository.

Partial completion is not treated as a failure. The pipeline is still reported as COMPLETED (with a partial flag) rather than FAILED, because the pipeline made progress and produced useful results. The decision to treat partial completion as completion rather than failure is determined by the pipeline's recovery policy, which is established during pipeline creation.

### 7.3 Completion Verification

Before signaling completion, the runtime performs a verification step. The Scheduler confirms that all state categories that were expected to be written by pipeline steps have been written. The Execution Engine confirms that the `execution_metrics` category contains complete records for all executed steps. The Checkpoint System confirms that all required checkpoints have been created and indexed.

If verification fails — for example, if a step's output is missing from the State Repository despite the step being marked COMPLETED — the runtime does not signal completion. Instead, it enters a diagnostic state, logs the inconsistency, and notifies the user. The pipeline is marked as PARTIALLY_COMPLETED with an inconsistency warning.

### 7.4 Completion Notification

After successful verification, the runtime signals completion through two mechanisms:

**Event publication:** The Execution Engine publishes the `PipelineCompleted` event on the Event Bus. The event carries the pipeline identifier, the completion timestamp, the number of steps executed, the total execution duration, and a completion status (COMPLETED or PARTIALLY_COMPLETED). The `PipelineCompleted` event is consumed by the Workspace Manager (which transitions the workspace to the Reflection state), the Runtime Explanation Generator (which compiles the execution narrative), the Visualization Manager (which renders the final chart states), and the Report Generator (which prepares the session summary).

**State update:** The `pipeline` state category is updated with the completion status. The pipeline structure, all step records, all execution metrics, and all output references remain in the State Repository for inspection, audit, and comparison.

### 7.5 Completion Notification to the User Layer

The completion notification reaches the User Layer through the Workspace Manager. The Workspace Manager observes the `PipelineCompleted` event and transitions the workspace state from EXECUTION to REFLECTION (as defined in SYSTEM_FLOW.md Section 3.8). The user interface displays the completion status, the execution summary, and the available actions: inspect results, view explanations, compare with alternative strategies, export the session report, or initiate a new goal.

The completion notification includes runtime explanations generated throughout execution, compiled into a coherent narrative. The user sees not only the final results but the complete analytical journey — the strategy that was selected, the steps that were executed, the adaptations that occurred, and the reasoning behind every decision.

---

## 8. Pipeline State Machine

The pipeline-level state machine defines the valid states and transitions for a pipeline throughout its lifecycle. This state machine operates at the pipeline level, distinct from the step-level state machine (defined in SCHEDULER_MODEL.md) and the execution engine state machine (defined in STATE_MACHINE.md). The pipeline state machine governs the lifecycle of the pipeline as a whole.

### 8.1 State Definitions

The pipeline state machine comprises nine states:

| State | Classification | Description |
|-------|---------------|-------------|
| CREATED | Initial | Pipeline has been defined by the Pipeline Planner from the selected strategy |
| VALIDATED | Preparatory | Pipeline has been checked for structural and semantic consistency |
| QUEUED | Preparatory | Pipeline is awaiting resource availability for first step |
| EXECUTING | Active | Pipeline steps are being dispatched and executed |
| PAUSED | Suspended | Pipeline execution has been temporarily suspended |
| COMPLETED | Terminal (success) | All steps finished successfully |
| FAILED | Terminal (error) | One or more steps failed and recovery was unsuccessful |
| CANCELLED | Terminal (user/system) | Pipeline terminated by deliberate decision |
| ROLLED_BACK | Transitional | Pipeline restored to last valid checkpoint post-failure |

### 8.2 State Transition Diagram

```
                     ┌──────────┐
                     │ CREATED  │  (Pipeline Planner writes pipeline)
                     └────┬─────┘
                          │ Scheduler validates
                          ▼
                     ┌────────────┐
                     │ VALIDATED  │
                     └────┬───────┘
                          │ Validation passed
                          ▼
                     ┌──────────┐
                     │  QUEUED  │
                     └────┬─────┘
                          │ First step dispatched
                          ▼
                     ┌────────────┐
              ┌─────→│ EXECUTING  │←────────────────────────────────────┐
              │      └─────┬──────┘                                      │
              │            │                                              │
              │            ├─────────────── All steps completed ─────────→ COMPLETED (terminal)
              │            │                                              │
              │            ├─── User pause ──────────────────────────────→ PAUSED
              │            │        │                                        │
              │            │        │ User resume or system resume          │
              │            │        ├────────────────────────────────────────┘
              │            │        │ User cancel
              │            │        ├────────────────────────────────────────→ CANCELLED (terminal)
              │            │                                              │
              │            ├─── Unrecoverable step failure ───────────────→ FAILED (terminal)
              │            │                                              │
              │            └─── Recovery rollback initiated ──────────────→ ROLLED_BACK
              │                         │                                      │
              │                         │ Rollback complete                   │
              │                         └────────────────────────────────────┘
              │                                              │
              │                                              │
              └─────────────────── Re-execution from checkpoint──────────────┘
```

### 8.3 Transition Rules

The following rules govern all pipeline state transitions:

**Rule 1 — Sequential progression:** States progress in the defined sequence: CREATED → VALIDATED → QUEUED → EXECUTING. No state may be skipped. No state may be entered out of order.

**Rule 2 — Terminal state irreversibility:** Once a pipeline enters a terminal state (COMPLETED, FAILED, or CANCELLED), it cannot leave that state within the same execution session. A new execution session must be initiated for further work.

**Rule 3 — PAUSED is reversible:** The PAUSED state exists only for temporary suspension. A pipeline in PAUSED must transition either to EXECUTING (resume) or to CANCELLED (cancel). It cannot transition to COMPLETED or FAILED directly from PAUSED.

**Rule 4 — ROLLED_BACK is transitional:** The ROLLED_BACK state is inherently transitional. A pipeline in ROLLED_BACK must transition to EXECUTING (re-execution from checkpoint). It cannot remain in ROLLED_BACK indefinitely. If the rollback fails, the pipeline transitions to FAILED.

**Rule 5 — Cancellation is permitted from any non-terminal state:** A pipeline may be cancelled from VALIDATED, QUEUED, EXECUTING, PAUSED, or ROLLED_BACK. Cancellation from CREATED is not defined because the pipeline has not yet been loaded by the Scheduler — a pipeline in CREATED may simply be discarded without entering the state machine.

**Rule 6 — FAILED is reachable from VALIDATED and EXECUTING:** A pipeline may fail during validation (if validation discovers circular dependencies or resource budget overruns) or during execution (if a step failure is unrecoverable).

**Rule 7 — ROLLED_BACK is reachable only from EXECUTING:** Rollback can only occur during execution, when a step failure triggers recovery. Rollback is not applicable to pipelines in VALIDATED, QUEUED, or PAUSED states.

### 8.4 State Machine Enforcement

The pipeline state machine is enforced by the Runtime Kernel. All transitions are validated against the transition diagram before being committed to the State Repository. An invalid transition — such as attempting to transition directly from QUEUED to COMPLETED without passing through EXECUTING — is rejected by the kernel and logged as an architectural violation.

The kernel maintains the invariant that the pipeline is always in exactly one of the nine defined states. There is no transitional or intermediate state between the defined states. Every state write is atomic — the pipeline is either in the new state or the old state, never in between.

---

## 9. Pipeline Quality Guarantees

Every pipeline execution in the ALR runtime is subject to five quality guarantees. These guarantees are architectural invariants — they hold for every pipeline, every strategy, and every execution session. They are enforced by the Runtime Kernel and verified by the runtime's diagnostic system.

### 9.1 Deterministic Execution

Pipeline execution is deterministic: given the same strategy, the same dataset profile, the same capability model state, and the same user parameters, the pipeline produces the same step sequence, the same intermediate outputs, and the same final results on every execution.

Determinism is achieved through three mechanisms: (a) the pipeline structure is created once and is immutable during execution; (b) step dispatch order is determined exclusively by the pipeline's dependency graph and sequential ordering — no timing-based or heuristic-based dispatch decisions alter the order; (c) state transitions at both the pipeline level and the step level follow deterministic rules that depend only on observable state, not on wall-clock time, event arrival order, or resource fluctuation.

Determinism does not mean that all executions produce numerically identical floating-point results — numerical computation is inherently non-deterministic across hardware platforms. Determinism means that the architectural behavior — the sequence of steps, the state transitions, the decisions made — is identical across executions. Numerical variations are contained within step boundaries and do not affect the structural execution trajectory.

### 9.2 Ordered Step Execution

Pipeline steps execute in the order defined by the Pipeline Planner and verified by the Scheduler. No step is dispatched before its declared dependencies are satisfied. No step is executed before the step that precedes it in the pipeline sequence has completed.

Ordered execution is guaranteed by the Scheduler's triple-condition evaluation (sequential ordering, data dependencies, resource dependencies). The Scheduler cannot and does not reorder steps within a pipeline. The pipeline order is the execution order.

### 9.3 Observable Completion

Pipeline completion is observable. Every pipeline reaching a terminal state publishes a corresponding event (PipelineCompleted, PipelineFailed, PipelineCancelled). The event payload includes the pipeline identifier, the terminal state, the step execution summary, and the total execution duration.

Observable completion extends to intermediate states. The pipeline state machine is fully observable through the `pipeline` state category. Any subsystem — or the user, through the Workspace Manager — can read the current pipeline state at any time. The user never needs to infer whether a pipeline is still executing, is paused, has failed, or has completed. The state is explicit and accessible.

### 9.4 Recoverable Failure

Pipeline failure is recoverable to the last checkpoint. When a step failure occurs and recovery is possible, the pipeline is restored to the most recent checkpoint that predates the failed step. All steps after the checkpoint are re-executed. The user does not lose any work that was completed before the checkpoint.

Recoverability depends on checkpoint availability. The pipeline quality guarantee is not that every failure is recoverable — some failures (semantic errors, data corruption, hardware failure) may not be recoverable. The guarantee is that when recovery is possible, it proceeds according to a defined protocol (checkpoint restore, state reversion, step re-execution) and that partial results are never lost due to recoverable failures.

The checkpoint placement policy — established by the Pipeline Planner during pipeline creation and governed by CHECKPOINT_MODEL.md — ensures that checkpoints are available at architecturally defined intervals. The maximum distance between a failure point and the nearest preceding checkpoint is bounded by the checkpoint placement interval (default: one checkpoint per step boundary).

### 9.5 Preserved Partial Results on Cancellation

Pipeline cancellation preserves partial results. When a pipeline is cancelled — by the user or by the system — all results produced before the cancellation point are preserved in the State Repository. The cancellation checkpoint captures the complete execution state at the moment of cancellation. The user can inspect, export, or discard the partial results after cancellation.

Partial result preservation is governed by the atomic operation boundary. If a step is running at the time of cancellation, the runtime completes the current atomic operation before terminating. This ensures that the partial results are consistent — no checkpoint contains data that was being written during an interruption, and no model is saved with partially updated parameters. The user's partial results are always at a step boundary or an atomic operation boundary, never in the middle of an inconsistent state.

---

## 10. Relationship with Runtime Documents

The pipeline runtime model defined in this document is one component of the comprehensive ALR runtime specification suite. It interacts with and depends upon the following documents:

### SCHEDULER_MODEL.md
SCHEDULER_MODEL.md defines the step-level state machine (CREATED, QUEUED, READY, DISPATCHED, RUNNING, COMPLETED, FAILED, CANCELLED, ROLLED_BACK) and the dispatch protocol that the Scheduler follows. The pipeline runtime model depends on the Scheduler model for step dispatch semantics. The pipeline-level EXECUTING stage corresponds to the period during which the Scheduler is actively dispatching steps. The pipeline-level PAUSED stage corresponds to the Scheduler's pause state. The pipeline-level ROLLED_BACK stage corresponds to the Scheduler's rollback state. Every pipeline state transition at the pipeline level has a corresponding set of step-level state transitions at the Scheduler level.

### EXECUTION_LIFECYCLE.md
EXECUTION_LIFECYCLE.md defines the eight-phase primary execution lifecycle (Goal Definition through Reflection and Completion) and the alternative paths (Pause, Cancel, Strategy Change, Degradation, Failure Recovery, Checkpoint Restore, Offline Mode, LLM Enhancement). The pipeline runtime model operates within phases 5 (Pipeline Planning), 6 (Scheduling), and 7 (Execution) of the primary lifecycle. The pipeline CREATED stage corresponds to the Pipeline Planning phase. The pipeline VALIDATED, QUEUED, and EXECUTING stages correspond to the Scheduling and Execution phases. The pipeline COMPLETED stage triggers the Reflection and Completion phase.

### STATE_MACHINE.md
STATE_MACHINE.md defines the thirteen-state Execution Engine state machine (IDLE, INIT, READY, PROFILING, PLANNING, PREPARING, RUNNING, PAUSED, CHECKPOINTING, COMPLETED, FAILED, RECOVERING, CANCELLED). The pipeline runtime model's EXECUTING and PAUSED stages correspond to the Execution Engine's RUNNING and PAUSED states. The pipeline ROLLED_BACK stage corresponds to the Execution Engine's RECOVERING state. The pipeline COMPLETED stage corresponds to the Execution Engine's COMPLETED state. Each pipeline state transition is reflected in the Execution Engine's state machine.

### OEDEO_RUNTIME.md
OEDEO_RUNTIME.md defines the Observe-Evaluate-Decide-Execute-Observe Again cycle that governs every stateful runtime operation. The pipeline runtime model operates within the OEDEO framework. The Scheduler's dispatch decisions follow the OEDEO cycle. The Execution Engine's step execution follows the OEDEO cycle. Every pipeline state transition is the result of an OEDEO decision by the owning subsystem.

### RUNTIME_KERNEL.md
RUNTIME_KERNEL.md defines the central coordination model for all runtime subsystems. The pipeline runtime model depends on the kernel for state coordination, event routing, and boundary enforcement. The kernel validates all pipeline state transitions, enforces the single-writer model, and ensures that pipeline state is observable to authorized readers.

### CHECKPOINT_MODEL.md
CHECKPOINT_MODEL.md defines the checkpoint creation, storage, verification, and restoration protocol. The pipeline runtime model depends on the checkpoint model for the PAUSED and ROLLED_BACK stages — paused pipelines are preserved via checkpoints, and rolled-back pipelines are restored from checkpoints. The checkpoint placement policy, established by the Pipeline Planner during pipeline creation, follows the guidelines defined in CHECKPOINT_MODEL.md.

### RECOVERY_MODEL.md
RECOVERY_MODEL.md defines the failure classification, recovery action selection, and recovery execution protocol. The pipeline runtime model depends on the recovery model for the FAILED and ROLLED_BACK stages. When a step fails during the EXECUTING stage, the Recovery Manager applies the recovery model to determine whether recovery is possible, whether rollback is required, and which corrective action to take.

### RUNTIME_INVARIANTS.md
RUNTIME_INVARIANTS.md defines the immutable rules that govern all runtime behavior. The pipeline runtime model is subject to the state invariants (one active execution state, one primary writer per category, no self-read within the same OEDEO cycle), the execution invariants (Knowledge Engine never executes runtime tasks, Pipeline Planner does not schedule steps), and the communication invariants (no direct calls, state-only communication). Every pipeline state transition must satisfy all applicable invariants.

### STATE_FLOW.md
STATE_FLOW.md defines the complete state architecture of the ALR system, including the `pipeline`, `step_status`, and `execution_state` state categories. The pipeline runtime model operates on these three state categories. The pipeline-level state machine uses the `pipeline` category. The step-level state machine uses the `step_status` category. The execution engine state machine uses the `execution_state` category. All three categories are written by their respective owners and read by the subsystems that depend on them.

### DECISION_FLOW.md
DECISION_FLOW.md defines the decision hierarchy across all subsystems, including Pipeline Planner decisions (step composition, checkpoint placement), Scheduler decisions (step dispatch), Execution Engine decisions (checkpoint trigger, degradation activation, pause/resume, retry), and Recovery Manager decisions (recoverability assessment, corrective action selection). The pipeline runtime model implements the decision framework — every pipeline state transition is the result of a decision made by the owning subsystem according to the rules defined in DECISION_FLOW.md.

### SYSTEM_FLOW.md
SYSTEM_FLOW.md defines the complete end-to-end system lifecycle. The pipeline runtime model corresponds to phases 5 (Pipeline Planning), 6 (Scheduling), and 7 (Execution) of the primary flow. The pipeline stages described in this document are the runtime realization of those system flow phases. The pipeline quality guarantees complement the lifecycle quality guarantees defined in SYSTEM_FLOW.md.

### SUBSYSTEM_INTERACTION.md
SUBSYSTEM_INTERACTION.md defines the inputs, outputs, responsibilities, dependencies, and state ownership for every subsystem in the ALR architecture. The pipeline runtime model is grounded in the subsystem interactions defined therein. The Pipeline Planner (RT-01), Scheduler (RT-02), Execution Engine (RT-04), and Recovery Manager (RT-06) — the four subsystems that own the pipeline lifecycle — have their interaction contracts defined in SUBSYSTEM_INTERACTION.md. The pipeline runtime model does not modify these contracts; it composes them into a coherent lifecycle.

---

*End of PIPELINE_RUNTIME.md — ALR Runtime Specification v1.0*
