# MODULE: Scheduler

## MODULE OVERVIEW
### Purpose
Dispatch pipeline steps in correct dependency order, managing the step lifecycle from creation through completion or failure, while respecting resource availability and pipeline constraints.

### Scope
The Scheduler operates within the runtime orchestration layer. It governs step state transitions but delegates step execution to the Execution Engine. It interacts with the Pipeline Planner for step topology and the Resource Observer for resource availability signals.

### Responsibilities [5-8]
1. Maintain step lifecycle state machine: CREATED → QUEUED → READY → DISPATCHED → RUNNING → COMPLETED / FAILED.
2. Determine dispatch order based on dependency graph provided by the Pipeline Planner.
3. Dispatch steps to the Execution Engine when all dependencies are satisfied and resources are available.
4. Track step status across sessions using checkpoint persistence.
5. Block dispatch when resource pressure exceeds configured thresholds.
6. Handle step retry logic for transient failures within configured limits.
7. Report scheduling progress and stalled steps to the Runtime Kernel.
8. Rebuild step dispatch state from checkpoint on recovery.

### Non-Responsibilities [3-5]
1. Does not execute pipeline steps or perform business logic.
2. Does not allocate or manage memory.
3. Does not monitor hardware resources (delegates to Resource Observer).
4. Does not define or validate pipeline step dependencies (delegates to Pipeline Planner).
5. Does not manage checkpoint data content (only step_status is persisted).

---

## MODULE BOUNDARIES
### Inputs
- Pipeline plan from Pipeline Planner (step list, dependency edges, step metadata).
- Resource availability status from Resource Observer (pressure level, capacity).
- Execution completion notifications from Execution Engine (step_id, outcome, result metadata).
- Recovery completion signal from Recovery Manager.
- Kernel state transition commands (pause, resume, shutdown).

### Outputs
- Step dispatch commands to Execution Engine (step_id, step_config, dependency_ack).
- Scheduling status reports to Runtime Kernel (step_status map, stalled_step list).
- Step lifecycle events (see Produced Events).
- Checkpoint data for step_status persistence.

### Dependencies
- Pipeline Planner: provides the step dependency graph and step definitions.
- Execution Engine: receives dispatch commands and returns completion notifications.
- Resource Observer: provides resource pressure signals that may block dispatch.
- Checkpoint Manager: persists step_status for recovery.

### Dependents
- Execution Engine depends on the Scheduler for dispatch order and step sequencing.
- Runtime Kernel depends on the Scheduler for scheduling status and stalled-step detection.
- Recovery Manager depends on Scheduler checkpoint data to rebuild step state.

---

## MODULE STATE
### Owned State
- step_status: mapping of step_id to current lifecycle state (CREATED, QUEUED, READY, DISPATCHED, RUNNING, COMPLETED, FAILED). Persisted at session and checkpoint boundaries.
- dispatch_queue: ordered collection of READY steps awaiting dispatch. Not persisted.
- blocked_steps: set of steps whose dependencies are not yet satisfied. Not persisted.
- retry_counters: per-step retry attempt count for transient failure handling. Session-scoped.

### Observed State
- Pipeline plan structure (read-only from Pipeline Planner).
- Resource pressure level (read-only from Resource Observer).
- Execution Engine state (read-only, used to confirm capacity before dispatch).
- Kernel runtime state (read-only, used to pause/resume scheduling).

### Transient State
- dispatch_queue ordering (recalculated on each dependency resolution change).
- blocked_steps set (recalculated when step_status changes).
- Current scheduling iteration context (steps considered in the current cycle).

### Persistent State
- step_status map (session plus checkpoint): persisted to allow recovery of scheduling state after restart.
- Pipeline plan reference (stored plan ID, not the plan itself).

### State Guarantees
- step_status transitions follow the strict lifecycle: no step skips a state or transitions backward.
- A step is DISPATCHED only when all its dependencies are COMPLETED and resources are sufficient.
- Once COMPLETED or FAILED, a step_status is terminal and cannot be reverted.
- Persistent step_status is write-consistent: a checkpoint write includes all step states at that moment.
- On recovery, step_status is rebuilt from the latest checkpoint and reconciled with Execution Engine state.

---

## MODULE EVENTS
### Produced Events
- StepDispatched: emitted when a step is sent to the Execution Engine. Payload: step_id, step_type, dispatcher_timestamp, dependency_ack.
- StepCompleted: emitted when Execution Engine confirms step completion. Payload: step_id, outcome, completion_timestamp, result_summary.
- StepFailed: emitted when a step reaches FAILED state. Payload: step_id, failure_reason, attempt_count, is_terminal.
- StepRetrying: emitted when a transient failure triggers a retry. Payload: step_id, attempt_count, max_attempts, backoff_interval.
- DispatchBlocked: emitted when dispatch is paused due to resource pressure. Payload: reason, current_pressure_level, blocked_step_count.
- SchedulingProgress: periodic event summarizing scheduling state. Payload: total_steps, dispatched, completed, failed, stalled.

### Consumed Events
- PlanReady (from Pipeline Planner): signals that the pipeline plan is available for scheduling.
- ResourcePressureChanged (from Resource Observer): signals change in resource availability that may unblock or block dispatch.
- ExecutionStarted (from Execution Engine): confirms that a dispatched step has begun execution.
- ExecutionCompleted (from Execution Engine): confirms step execution result.
- ExecutionFailed (from Execution Engine): signals step execution failure.
- RuntimeStateChanged (from Runtime Kernel): used to pause or resume scheduling activity.

### Event Guarantees
- StepDispatched is emitted exactly once per step dispatch, before the step begins execution.
- StepCompleted and StepFailed are mutually exclusive for a given step_id.
- Events are delivered in order within a scheduling cycle; no reordering across cycles unless explicitly documented.
- All events are logged and observable via the runtime event stream.

---

## MODULE CONTRACTS
### Runtime Contracts
- The Scheduler shall dispatch steps in strict dependency order as defined by the Pipeline Planner.
- The Scheduler shall not dispatch a step whose dependencies are not all in COMPLETED state.
- The Scheduler shall respect the Resource Observer pressure threshold and block dispatch when exceeded.
- The Scheduler shall transition each step through every intermediate state in the lifecycle without skipping.

### Quality Contracts
- Dispatch decision latency shall not exceed 50 ms per step under normal load.
- Step lifecycle state transitions shall be recorded within 10 ms of the transition trigger.
- The Scheduler shall sustain a dispatch rate of at least 500 steps per second.
- Checkpoint writes for step_status shall complete within 100 ms.

### Failure Contracts
- On step execution failure, the Scheduler shall transition step_status to FAILED or initiate retry within 100 ms of notification.
- On resource pressure block, the Scheduler shall resume dispatch within 50 ms of the unblock signal.
- On checkpoint write failure, the Scheduler shall retry once; if persistent, escalate to Runtime Kernel.
- The Scheduler shall never dispatch the same step_id more than once concurrently.

### Interaction Contracts
- The Scheduler communicates with the Execution Engine exclusively via dispatch commands and completion events.
- The Scheduler reads but does not modify Pipeline Planner data.
- The Scheduler reports scheduling status to the Runtime Kernel on every state change and periodically.
- The Scheduler honors pause and resume commands from the Runtime Kernel within one scheduling cycle.

---

## MODULE LIFECYCLE
### Initialization
1. Load step_status from the latest checkpoint via Checkpoint Manager.
2. Request pipeline plan from Pipeline Planner; confirm plan ID matches checkpoint reference.
3. Reconcile loaded step_status with any in-flight execution reports from Execution Engine.
4. Rebuild dispatch_queue from READY steps whose dependencies are satisfied.
5. Rebuild blocked_steps set from steps whose dependencies are not yet met.
6. Register event listeners for consumed event types.
7. Report initialization complete to Runtime Kernel.

### Active
- Continuously evaluate the dispatch_queue:
  - For each READY step, verify resource availability via Resource Observer.
  - Issue dispatch command to Execution Engine for each qualifying step.
  - Emit StepDispatched event.
  - On Execution Engine completion notification, transition step_status to COMPLETED or FAILED.
  - Evaluate newly unblocked steps and add them to dispatch_queue.
- Periodically emit SchedulingProgress.
- Remain active until pipeline is fully dispatched or Kernel commands pause or shutdown.

### Paused
- Halt all dispatch activity immediately upon receiving pause command.
- Preserve dispatch_queue and blocked_steps in their current state.
- Continue to accept and log events but do not process them.
- On resume, re-evaluate resource availability and dependency satisfaction before resuming dispatch.

### Recovery
- Reload step_status from the latest checkpoint.
- Request in-flight step status from Execution Engine for any DISPATCHED or RUNNING steps.
- Reconcile differences: steps completed during downtime are moved to COMPLETED; steps lost are moved to FAILED or retried.
- Rebuild dispatch_queue and blocked_steps from reconciled state.
- Report recovery completion to Kernel.

### Shutdown
- Complete the current dispatch cycle gracefully (no new dispatches).
- Accept no new pipeline plans.
- Persist final step_status to checkpoint.
- Emit final SchedulingProgress event.
- Unregister event listeners.
- Report shutdown complete to Kernel.

---

## MODULE QUALITY
### Performance Expectations
- Dispatch decision per step: under 50 ms.
- Step state transition recording: under 10 ms.
- Checkpoint write for 10,000 steps: under 100 ms.
- Scheduling cycle (evaluate queue, dispatch ready steps, process completions): under 200 ms.

### Reliability
- Step lifecycle state machine is deterministic; given identical inputs, transitions are identical.
- No single event loss can cause an incorrect step dispatch.
- The Scheduler recovers dispatch state correctly from checkpoint after an unclean shutdown.

### Recoverability
- Full scheduling state can be reconstructed from the latest step_status checkpoint.
- In-flight dispatches at time of failure are reconciled with Execution Engine on recovery.
- Retry mechanism handles transient step failures up to the configured maximum attempt count.

### Observability
- All step state transitions are logged with step_id, previous_state, new_state, and timestamp.
- SchedulingProgress events provide a periodic summary of pipeline scheduling status.
- Stalled steps (in READY for more than a threshold duration) are reported.
- Metrics: dispatch rate, step completion rate, failure rate, average dispatch latency, queue depth.

### Explainability
- Every step dispatch has a traceable dependency satisfaction record.
- Step failures include the failure reason, attempt count, and whether retry was attempted.
- Dispatch blocks due to resource pressure include the current pressure level and affected step count.
- Scheduling decisions are auditable via the event stream.

### Extensibility
- New step lifecycle state transitions can be added by extending the state machine definition.
- Custom dispatch policies (e.g., priority-based, topology-aware) can be injected.
- Additional event consumers can be registered for StepDispatched and StepCompleted events.
- The retry strategy (backoff, max attempts) is configurable and can be replaced.

---

## MODULE FAILURE MODEL
### Failure Types
- Dependency resolution failure: a step's dependencies cannot be satisfied due to a cycle or missing step.
- Resource pressure deadlock: sustained resource pressure prevents any dispatch.
- Step execution stall: a dispatched step does not report completion or failure within the timeout.
- Checkpoint write failure: persistent step_status cannot be written.
- Pipeline plan mismatch: checkpoint plan ID does not match current pipeline plan.

### Detection
- Dependency cycle detected by graph cycle analysis during initialization and after plan load.
- Resource pressure deadlock detected by monitoring consecutive dispatch blocks exceeding a threshold.
- Step execution stall detected by a watchdog timer per dispatched step.
- Checkpoint write failure detected by error return from Checkpoint Manager.
- Pipeline plan mismatch detected by comparing persisted plan ID with current plan ID.

### Mitigation
- Dependency cycle: report to Pipeline Planner and Kernel; block affected steps and flag as stalled.
- Resource deadlock: escalate to Kernel for system-wide evaluation; consider pause and recovery.
- Step stall: query Execution Engine for step status; if unresponsive, mark as FAILED and escalate.
- Checkpoint failure: retry once; if failed, log warning and continue without checkpoint until recovery.
- Plan mismatch: discard checkpoint step_status; rebuild from current plan with all steps in CREATED state.

### Escalation
- Level 1 (Warning): single step stall or retry; logged and monitored.
- Level 2 (Degraded): multiple stalled steps or resource pressure block affecting > 50 % of pipeline.
- Level 3 (Critical): dependency cycle detected or checkpoint failure; escalate to Kernel for possible pause.
- Level 4 (Fatal): scheduler state corruption or unrecoverable plan mismatch; transition to FAILED.

### Recovery
- Rebuild step_status from latest valid checkpoint.
- Reconcile in-flight steps with Execution Engine.
- Re-evaluate all dependencies from the current pipeline plan.
- Rebuild dispatch_queue and blocked_steps.
- If plan mismatch is detected, discard old checkpoint and rebuild from CREATED state for all steps.
- Report recovery completion to Kernel and resume scheduling.

---

## MODULE EXTENSIBILITY
### Extension Points
- Dispatch policy: the algorithm selecting the next step from READY queue can be replaced (FIFO, priority, topology-aware, resource-aware).
- Retry strategy: the backoff calculation and maximum retry logic can be customized per pipeline or step type.
- Step filter: pre-dispatch and post-dispatch hooks can inspect or modify step metadata.
- Stalled-step detector: the threshold and detection logic for stalled steps are configurable.

### Customization Rules
- Custom dispatch policies must respect the dependency satisfaction guarantee; no step may be dispatched before its dependencies.
- Retry strategies must be idempotent and must not cause duplicate step execution.
- Step filters must not mutate step lifecycle state and must complete within 10 ms.
- Extensions must be registered at scheduler initialization and may not be swapped at runtime.

### Future Evolution
- Dynamic priority scheduling based on pipeline critical path analysis.
- Predictive dispatch that pre-loads resources for anticipated steps.
- Multi-pipeline scheduling with cross-pipeline dependency coordination.
- Distributed scheduling for multi-node pipeline execution.

---

## MODULE TESTABILITY
### Verification Objectives
- All legal step lifecycle transitions produce the correct step_status and events.
- A step is dispatched only when all dependencies are COMPLETED and resources are available.
- Dependency cycles are correctly detected and reported.
- Checkpoint save and load correctly preserve and restore step_status.
- Retry logic respects max attempt count and backoff intervals.

### Acceptance Criteria
- A pipeline with 100 linear steps dispatches all steps in dependency order without error.
- A step whose dependency fails is correctly blocked and reported as stalled.
- Resource pressure above threshold blocks dispatch; dispatch resumes when pressure drops below threshold.
- After simulated scheduler crash, step_status is correctly recovered from checkpoint.
- A step that fails transiently is retried up to the configured max attempts before moving to FAILED.

### Observable Behaviors
- StepDispatched events confirm correct dispatch order.
- step_status is observable via scheduler status report and health endpoint.
- Dispatch blocks due to resource pressure are observable via DispatchBlocked events.
- Stalled steps are observable via scheduling status reports.
- Retry attempts are observable via StepRetrying events.

### Runtime Validation
- Continuous monitoring of step_status against pipeline plan for orphaned or duplicate steps.
- Health endpoint exposes: total steps, dispatched count, completed count, failed count, stalled count, current queue depth.
- Self-check: scheduler periodically verifies that no step in DISPATCHED or RUNNING state lacks a corresponding Execution Engine heartbeat.
- Cross-validation: scheduler compares its step_status with Execution Engine's active step list on each scheduling cycle.

---

## MODULE TRACEABILITY
### Architecture Source
- SCHEDULER_MODEL.md: defines the Scheduler module architecture, step lifecycle, and dispatch model.
- RUNTIME_KERNEL.md: establishes the Kernel as the coordinator to which the Scheduler reports.
- EXECUTION_LIFECYCLE.md: documents the Execution Engine lifecycle that the Scheduler interacts with.

### Blueprint Source
- Step lifecycle state machine diagram: defines all legal step_status transitions.
- Dispatch flow sequence diagram: documents the handoff from Scheduler to Execution Engine.
- Dependency resolution algorithm specification: defines how blocked_steps are evaluated.

### Runtime Source
- Scheduling event stream: StepDispatched, StepCompleted, StepFailed, StepRetrying, DispatchBlocked, SchedulingProgress.
- Scheduler health endpoint: exposes current step_status summary and queue metrics.
- Checkpoint store: snapshots of step_status for recovery.

### Research Objectives
- RTO-4: Dependency-driven dispatch — scheduling guarantees topological execution order.
- RTO-5: Resource-aware scheduling — dispatch respects resource pressure signals from Resource Observer.
- RTO-6: Checkpointed resilience — scheduling state survives restarts via step_status persistence.

### Quality Attributes
- Correctness: steps dispatched in strict dependency order; no step skipped.
- Resilience: scheduling state recovers from checkpoint after failure.
- Performance: dispatch latency under 50 ms; throughput at least 500 steps/second.
- Observability: full step lifecycle visibility via events and health endpoint.
- Extensibility: dispatch policy and retry strategy are pluggable.
