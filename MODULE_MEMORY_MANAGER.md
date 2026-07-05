# MODULE: Memory Manager

## MODULE OVERVIEW
### Purpose
Govern memory allocation across pipeline steps within a defined budget, detect memory pressure conditions, and trigger adaptive responses to prevent out-of-memory failures while ensuring fair distribution among active steps.

### Scope
The Memory Manager operates within the runtime resource management layer. It controls logical memory allocation budgets and responds to pressure signals. It does not monitor physical hardware memory directly—that responsibility is delegated to the Memory Monitor. It interacts with the Resource Observer and the Scheduler to coordinate memory-aware dispatch decisions.

### Responsibilities [5-8]
1. Maintain a global memory budget and allocate portions to pipeline steps and system components.
2. Track per-step memory allocation and enforce per-step budget limits.
3. Detect memory pressure conditions (allocation approaching budget limits).
4. Trigger adaptation responses when memory pressure is detected (e.g., throttle dispatch, request step suspension).
5. Report memory allocation status and pressure levels to the Resource Observer.
6. Release memory allocations on step completion or failure.
7. Support memory budget renegotiation during pipeline execution.
8. Provide memory allocation data for checkpoint and recovery operations.

### Non-Responsibilities [3-5]
1. Does not monitor physical hardware memory usage (delegated to Memory Monitor).
2. Does not execute garbage collection or manage heap memory.
3. Does not allocate or manage disk storage.
4. Does not determine step dispatch order (delegated to Scheduler).
5. Does not enforce kernel-level memory protection or isolation.

---

## MODULE BOUNDARIES
### Inputs
- Memory allocation requests from pipeline steps (via execution context).
- Memory release notifications from steps or the Execution Engine on step completion or failure.
- Memory pressure signals from Memory Monitor (hardware-level pressure information).
- Budget renegotiation requests from the Runtime Kernel or Resource Observer.
- Pipeline plan memory requirements from Pipeline Planner (estimated per-step memory needs).

### Outputs
- Memory allocation grants or denials to requesting steps.
- Memory pressure notifications to Resource Observer (pressure level, suggested actions).
- Budget allocation reports to Runtime Kernel and observability infrastructure.
- Memory usage metrics to the monitoring and alerting system.
- Adaptation triggers to Scheduler (throttle recommendation) and Execution Engine (step suspension).

### Dependencies
- Memory Monitor: provides hardware-level memory pressure data.
- Resource Observer: receives memory pressure notifications and coordinates cross-resource adaptation.
- Pipeline Planner: provides per-step memory requirement estimates for budget planning.
- Checkpoint Manager: preserves memory allocation state across sessions.

### Dependents
- Execution Engine depends on Memory Manager for per-step memory budget enforcement.
- Scheduler depends on Memory Manager for dispatch-throttle signals under pressure.
- Resource Observer depends on Memory Manager for memory-specific pressure data.
- Runtime Kernel depends on Memory Manager for overall memory budget status.

---

## MODULE STATE
### Owned State
- memory_allocation: mapping of step_id or component_id to allocated budget (bytes). Persisted at session boundaries for recovery continuity.
- global_budget: total memory budget available for allocation across all steps. Configurable and adjustable at runtime.
- reserved_budget: portion of global_budget reserved for system-critical operations. Not available for step allocation.
- pressure_level: current memory pressure classification (NONE, LOW, MEDIUM, HIGH, CRITICAL). Derived from allocation ratio.
- allocation_policy: current allocation strategy (FAIR, PRIORITY, STRICT). Configurable.

### Observed State
- Hardware memory pressure (read-only from Memory Monitor).
- Active step count and step phases (read-only from Scheduler and Execution Engine).
- Pipeline memory requirements (read-only from Pipeline Planner).
- Kernel runtime state (read-only, used to honor pause and shutdown).

### Transient State
- Pending allocation requests awaiting budget availability.
- Temporary pressure evaluation results (recalculated on each allocation or release).
- Adaptation cooldown timers (prevent thrashing between pressure levels).

### Persistent State
- memory_allocation map: persisted at session boundaries to allow recovery of allocation state.
- global_budget and reserved_budget: persisted to maintain configuration across sessions.
- Last pressure_level: persisted to detect pressure transitions across restarts.

### State Guarantees
- Total allocated memory shall never exceed global_budget minus reserved_budget.
- Each step's allocation shall not exceed its individually configured maximum.
- Memory is released atomically on step completion or failure; no unreleased allocations are retained.
- Pressure level transitions follow a defined hysteresis curve to prevent oscillation.
- Persistent allocation state is consistent at checkpoint boundaries.

---

## MODULE EVENTS
### Produced Events
- MemoryAllocated: emitted when a step receives a memory budget grant. Payload: step_id, amount_allocated, total_step_allocation, remaining_global_budget.
- MemoryReleased: emitted when a step releases allocated memory. Payload: step_id, amount_released, total_step_allocation_after, remaining_global_budget.
- PressureLevelChanged: emitted when the pressure level transitions to a new value. Payload: previous_level, new_level, allocation_ratio, trigger.
- BudgetNegotiated: emitted when a budget renegotiation changes the global_budget. Payload: previous_budget, new_budget, reason.
- StepBudgetExceeded: emitted when a step exceeds its allocated budget. Payload: step_id, allocated_budget, requested_amount, enforcement_action.

### Consumed Events
- StepStarted (from Execution Engine): triggers initial budget allocation for the step.
- StepCompleted (from Execution Engine): triggers memory release for the step.
- StepFailed (from Execution Engine): triggers forced memory release for the step.
- MemoryPressureExternal (from Memory Monitor): provides hardware-level pressure context.
- DispatchBlocked (from Scheduler): may adjust allocation strategy during backpressure.
- RuntimeStateChanged (from Kernel): used to adjust allocation behavior during pause or recovery.
- CheckpointRestored (from Checkpoint Manager): triggers reload of persisted memory_allocation.

### Event Guarantees
- MemoryAllocated is emitted before the step begins execution with the granted budget.
- MemoryReleased is emitted immediately upon step completion or failure, before any dependent step is dispatched.
- PressureLevelChanged is emitted on every transition, with hysteresis to prevent rapid oscillation.
- StepBudgetExceeded is emitted before any enforcement action is taken, allowing coordinated response.

---

## MODULE CONTRACTS
### Runtime Contracts
- The Memory Manager shall grant memory allocations up to the global_budget minus reserved_budget.
- The Memory Manager shall reject allocation requests that would exceed a step's individual maximum.
- The Memory Manager shall release all allocations for a step upon its completion or failure.
- The Memory Manager shall recalculate pressure level on every allocation and release event.

### Quality Contracts
- Allocation grant or denial decision shall complete within 5 ms.
- Pressure level recalculation shall complete within 10 ms of the triggering event.
- Memory release on step completion shall complete within 5 ms.
- Budget renegotiation shall complete within 50 ms.

### Failure Contracts
- On allocation request exceeding budget, the Memory Manager shall deny the request and emit StepBudgetExceeded within 5 ms.
- On detection of CRITICAL pressure level, the Memory Manager shall notify Resource Observer within 10 ms.
- On step failure, all memory for that step shall be released within 20 ms.
- The Memory Manager shall never overallocate memory beyond the defined budget.

### Interaction Contracts
- The Memory Manager communicates allocation decisions exclusively through grant/deny responses and events.
- The Memory Manager reads but does not modify Memory Monitor data.
- The Memory Manager reports pressure levels to Resource Observer but does not directly control dispatch.
- The Memory Manager honors budget renegotiation requests from the Runtime Kernel.

---

## MODULE LIFECYCLE
### Initialization
1. Load persisted memory_allocation, global_budget, and reserved_budget from durable storage.
2. Verify that loaded allocations do not exceed global_budget minus reserved_budget.
3. Initialize pressure level to NONE.
4. Register event listeners for consumed event types.
5. Confirm connectivity to Memory Monitor and Resource Observer.
6. Report initialization complete to Runtime Kernel.

### Active
- Continuously process allocation and release requests:
  - On allocation request: verify budget availability, grant or deny, update memory_allocation, emit MemoryAllocated or StepBudgetExceeded.
  - On release: free allocation, update memory_allocation, emit MemoryReleased.
- Recalculate pressure level on every allocation and release:
  - Compare allocation_ratio (total_allocated / global_budget) against pressure thresholds.
  - If level changed, emit PressureLevelChanged and notify Resource Observer.
- If pressure level reaches HIGH or CRITICAL:
  - Notify Resource Observer with suggested actions (throttle dispatch, suspend low-priority steps).
  - Apply allocation policy adjustments (e.g., switch to STRICT mode).
- Remain active until Kernel commands pause or shutdown.

### Paused
- Continue to accept and log allocation and release events but do not grant new allocations.
- Maintain current memory_allocation state frozen.
- Continue pressure level monitoring and reporting.
- On resume, re-evaluate all pending allocation requests against current budget availability.

### Recovery
- Load persisted memory_allocation from the latest session checkpoint.
- Poll Execution Engine for active steps to reconcile allocation state.
- Release memory for any steps that are no longer active.
- Recalculate global_budget and reserved_budget from persisted configuration.
- Recalculate pressure level from restored allocation data.
- Report recovery completion to Kernel.

### Shutdown
- Process all pending release events from completing or failing steps.
- Persist final memory_allocation, global_budget, and reserved_budget.
- Emit final PressureLevelChanged event.
- Unregister event listeners.
- Release all internal data structures.
- Report shutdown complete to Kernel.

---

## MODULE QUALITY
### Performance Expectations
- Allocation decision latency: under 5 ms.
- Pressure recalculation: under 10 ms per event.
- Memory release: under 5 ms per step.
- Budget renegotiation: under 50 ms.
- Event emission overhead: less than 1 ms per event.

### Reliability
- Allocation accounting is deterministic; given identical inputs, budget calculations are identical.
- Budget enforcement prevents overallocation under all conditions.
- No single allocation request can corrupt the global budget state.
- Pressure level detection uses hysteresis to prevent oscillation between levels.

### Recoverability
- Full allocation state can be reconstructed from persisted memory_allocation data.
- Orphaned allocations (steps that failed without proper release) can be identified and freed on recovery.
- Budget configuration survives restarts via persisted global_budget and reserved_budget.

### Observability
- Every allocation and release is logged with step_id, amount, and resulting budget state.
- Pressure level transitions are logged with allocation ratio and trigger event.
- Health endpoint exposes: global_budget, total_allocated, reserved_budget, pressure_level, active_allocation_count.
- Metrics: allocation rate, release rate, current pressure level, denied request count, average grant size.

### Explainability
- Every allocation grant or denial has a traceable budget calculation.
- Pressure level changes include the allocation ratio and the specific event that triggered the transition.
- Budget renegotiations include the reason and the requesting authority.
- Step budget violations include the allocated amount, requested amount, and enforcement action taken.

### Extensibility
- Allocation policies (FAIR, PRIORITY, STRICT) are pluggable and can be swapped at configuration time.
- Pressure level thresholds and hysteresis curves are configurable.
- Custom enforcement actions for budget violations can be registered.
- Additional memory budget categories can be defined beyond step and reserved budgets.

---

## MODULE FAILURE MODEL
### Failure Types
- Budget overallocation: memory_allocation incorrectly exceeds global_budget due to accounting error.
- Orphaned allocation: step completes or fails but memory is not released.
- Pressure level oscillation: rapid cycling between pressure levels due to insufficient hysteresis.
- Allocation deadlock: multiple steps waiting for memory that will never be released.
- Persistence failure: memory_allocation cannot be saved or loaded from storage.

### Detection
- Budget overallocation detected by periodic reconciliation of sum of allocations against global_budget.
- Orphaned allocation detected by comparing active step list from Execution Engine against memory_allocation keys.
- Pressure oscillation detected by monitoring pressure level transition frequency within a time window.
- Allocation deadlock detected by monitoring pending allocation request age exceeding a threshold.
- Persistence failure detected by error return from Checkpoint Manager.

### Mitigation
- Overallocation: trigger immediate pressure evaluation; if confirmed, force release from the largest consumer.
- Orphaned allocation: periodic sweep releases allocations for steps not in the active step list.
- Pressure oscillation: increase hysteresis band or extend cooldown timer between transitions.
- Allocation deadlock: escalate to Kernel; consider forced step termination to free memory.
- Persistence failure: retry once; if persistent, continue in-memory and log warning.

### Escalation
- Level 1 (Warning): single orphaned allocation or brief pressure spike; logged and self-corrected.
- Level 2 (Degraded): sustained HIGH pressure or multiple orphaned allocations; notify Resource Observer.
- Level 3 (Critical): overallocation detected or allocation deadlock; escalate to Kernel for possible pause.
- Level 4 (Fatal): persistent budget corruption or unrecoverable persistence failure; transition to FAILED.

### Recovery
- Reload persisted memory_allocation from the latest checkpoint.
- Reconcile allocations against active step list from Execution Engine.
- Release any orphaned allocations.
- Recalculate pressure level from reconciled allocation data.
- Verify that total_allocated does not exceed global_budget minus reserved_budget.
- If budget is exceeded, force release from largest consumer until compliance is reached.
- Report recovery completion to Kernel.

---

## MODULE EXTENSIBILITY
### Extension Points
- Allocation policy: the strategy for distributing memory among competing steps can be replaced (FAIR, PRIORITY, WEIGHTED, RESERVATION).
- Pressure threshold configuration: the allocation_ratio thresholds for each pressure level (LOW, MEDIUM, HIGH, CRITICAL) are configurable.
- Hysteresis curve: the upward and downward transition thresholds and cooldown periods are adjustable.
- Enforcement action: custom actions when a step exceeds its budget (e.g., throttle, suspend, terminate, warn).
- Budget categories: additional allocation categories (e.g., system cache, temporary buffers) can be defined.

### Customization Rules
- Custom allocation policies must guarantee that total_allocated never exceeds global_budget minus reserved_budget.
- Pressure thresholds must form a monotonic sequence (LOW < MEDIUM < HIGH < CRITICAL).
- Enforcement actions must not block the allocation response for more than 5 ms.
- New budget categories must declare their maximum and whether they can be borrowed from step allocations.
- Extensions must be registered at initialization and cannot be swapped mid-session without a pause.

### Future Evolution
- Dynamic budget rebalancing based on step priority and execution phase.
- Predictive memory pressure forecasting using allocation trend analysis.
- Hierarchical memory budgets for multi-tenant or multi-pipeline scenarios.
- Integration with hardware-level memory partitioning for guaranteed isolation.
- Machine learning-driven allocation policy that adapts to historical step memory patterns.

---

## MODULE TESTABILITY
### Verification Objectives
- Allocation grants and denials correctly respect global_budget and per-step limits.
- Pressure level transitions follow the defined thresholds with hysteresis.
- Memory is correctly released on step completion, failure, and recovery.
- Budget persistence save and load correctly preserve and restore allocation state.
- Orphaned allocation detection correctly identifies and releases stale allocations.

### Acceptance Criteria
- A step requesting memory within budget receives a grant and MemoryAllocated is emitted.
- A step requesting memory exceeding the remaining budget receives a denial and StepBudgetExceeded is emitted.
- Pressure level transitions from NONE to LOW, MEDIUM, HIGH, and CRITICAL as allocation_ratio crosses configured thresholds.
- After step completion, memory is released and the allocation count decreases accordingly.
- After simulated crash, memory_allocation is correctly restored from persisted state and reconciled with active steps.
- An orphaned allocation is detected and released within one sweep cycle.

### Observable Behaviors
- Allocation grants and denials are observable via MemoryAllocated and StepBudgetExceeded events.
- Pressure level changes are observable via PressureLevelChanged events.
- Memory releases are observable via MemoryReleased events.
- Health endpoint exposes: global_budget, total_allocated, reserved_budget, pressure_level, active_allocation_count, denied_request_count.
- Budget utilization is observable via metrics stream.

### Runtime Validation
- Continuous budget reconciliation: sum of all allocations is verified against total_allocated on every event.
- Health endpoint exposure enables external monitoring of budget state and pressure level.
- Self-check: Memory Manager periodically compares its allocation state against the active step list from Execution Engine.
- Cross-validation: allocation totals are cross-checked against Resource Observer's resource usage reports.

---

## MODULE TRACEABILITY
### Architecture Source
- MEMORY_MODEL.md: defines the Memory Manager architecture, budget model, and allocation policies.
- RESOURCE_MODEL.md: contextualizes memory within the broader resource management framework.
- RUNTIME_KERNEL.md: establishes the Kernel as the coordinator for resource-related escalation.

### Blueprint Source
- Memory budget allocation flow diagram: documents the request-grant-release lifecycle.
- Pressure level state machine diagram: defines pressure level transitions with hysteresis thresholds.
- Interaction diagram: Memory Manager ↔ Memory Monitor ↔ Resource Observer ↔ Scheduler.

### Runtime Source
- Memory event stream: MemoryAllocated, MemoryReleased, PressureLevelChanged, BudgetNegotiated, StepBudgetExceeded.
- Health endpoint: exposes budget state, pressure level, and allocation summary.
- Metrics stream: allocation rate, release rate, denied requests, current pressure level.

### Research Objectives
- RTO-10: Budget-driven allocation — memory is managed through a global budget guaranteeing predictable resource usage.
- RTO-11: Pressure-driven adaptation — memory pressure triggers coordinated responses across Scheduler and Execution Engine.
- RTO-12: Checkpointed allocation state — memory allocation survives restarts via persistent snapshots.

### Quality Attributes
- Correctness: allocation never exceeds the defined global budget; all releases are atomic.
- Resilience: allocation state recovers from persistence after failure; orphaned allocations are cleaned.
- Performance: allocation decisions complete within 5 ms; pressure recalculation within 10 ms.
- Observability: full allocation lifecycle visibility via events, metrics, and health endpoint.
- Extensibility: allocation policy, pressure thresholds, and enforcement actions are pluggable.
