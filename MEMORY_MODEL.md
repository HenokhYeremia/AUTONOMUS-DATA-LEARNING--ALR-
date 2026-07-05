# MEMORY MODEL
## Formal Memory Specification for the Autonomous Learning Runtime (ALR)

**Document classification:** Runtime Specification
**Architecture status:** FROZEN — SAS v1.0
**Blueprint status:** APPROVED — SBRC v1.0
**Runtime document series:** MEMORY_MODEL.md
**Primary subsystems:** HW-02 Memory Monitor, HW-07 Memory Manager, RT-07 Memory Manager, RT-03 Resource Observer
**Related state categories:** `memory_metrics` (ephemeral), `memory_allocation` (session)

---

## 1. Purpose

The Autonomous Learning Runtime operates on hardware with finite, shared, and dynamically varying memory resources. Unlike a dedicated embedded system, ALR shares physical memory with the host operating system, user applications, and system services. At the same time, ALR must guarantee deterministic execution of learning pipelines, predictable degradation under constraint, and safe recovery from resource exhaustion. These requirements cannot be met without a formal, architecturally enforced memory model.

A formal memory model is necessary for six reasons that are intrinsic to the ALR architecture rather than being mere implementation concerns.

**First, memory is the constraining resource for learning pipelines.** Learning operations — dataset loading, feature matrix construction, model training, hyperparameter search, cross-validation — are memory-dominated. A pipeline that exhausts memory does not simply run slowly; it fails. Unlike CPU time, which can be extended, or storage, which can be paged, memory exhaustion at runtime produces unrecoverable failure. The memory model establishes the architectural boundaries within which all pipeline execution must occur, transforming memory from a operational concern into a first-class architectural constraint.

**Second, memory allocation must be observable and deterministic.** Under the OEDEO paradigm, every runtime action must be observable, explainable, and auditable. Memory allocation is a runtime action. If memory is allocated, freed, or reclaimed outside the observation framework, the runtime's behavioral transparency is compromised. The memory model defines how allocation decisions are made visible through the State Repository, how they are versioned, and how they are audited. Without this formalization, memory behavior would be a hidden variable that undermines the entire observability architecture.

**Third, memory pressure must be detected and communicated without perturbation.** The act of measuring memory usage must not itself allocate memory (INV-RS-001). The Memory Monitor (HW-02) must report utilization without consuming the resource it measures. The memory model defines the observation protocol that satisfies this invariant while providing sufficient accuracy for the Memory Manager (RT-07) to make informed allocation decisions.

**Fourth, memory adaptation must follow defined degradation paths.** When memory becomes constrained, the runtime must adapt without violating architectural boundaries. The degradation path — precision reduction, batch size reduction, feature subset reduction, streaming conversion, algorithm simplification, checkpoint-then-free — is a defined sequence that preserves execution semantics at each step. The memory model defines when each degradation level activates, what guarantees each level provides, and how the system recovers when pressure subsides.

**Fifth, memory isolation prevents cross-subsystem interference.** Multiple runtime concerns — execution, visualization, explanation, state management, event handling — share the same physical memory. Without isolation, a visualization memory spike could starve the Execution Engine, or an event backlog could consume memory needed for checkpoint operations. The memory model defines separate memory domains for each concern, with distinct budgets, eviction policies, and pressure responses.

**Sixth, memory guarantees establish user trust.** Users of an autonomous learning system must be confident that the system will not crash due to memory exhaustion, that their data will not be lost during adaptation, and that checkpoint operations will succeed even under pressure. The memory model codifies these guarantees as architectural invariants, not as aspirational goals. Every guarantee is enforceable, observable, and auditable.

The memory model does not specify data structures, allocator implementations, or memory management algorithms. Those belong to the implementation layer. The model specifies the architectural properties that any compliant implementation must satisfy: how memory is budgeted, observed, adapted, and guaranteed throughout the lifecycle of an execution session.

---

## 2. Memory Lifecycle

Memory within an ALR execution session progresses through six architecturally defined stages. Each stage represents a distinct state of memory with respect to the runtime, with specific ownership, observability, and transition rules. The lifecycle applies uniformly to all memory allocated during a session, regardless of the subsystem that requested it.

### 2.1 Stage Definitions

#### RESERVATION

Reservation is the stage at which memory capacity is claimed from the system but not yet assigned to any specific operation. Reservation occurs at session initialization, after the Capability Model has determined the system's total available memory and the runtime has calculated the pipeline budget. Reserved memory is not allocated — it is a budget entry in the State Repository's `memory_allocation` category that records the upper bound of what the runtime may consume during the session.

The Reservation stage serves as the runtime's commitment boundary. By reserving memory, the runtime declares to all subsystems and to the user that it will operate within a defined ceiling. This ceiling is visible in the State Repository as a budget field within `memory_allocation`. No subsystem may allocate beyond this ceiling, and the Memory Manager enforces this constraint by rejecting allocation requests that would exceed the reserved amount.

Reservation is written by the Memory Manager as part of the PREPARING state of the Execution Engine state machine. It is established once per session and may be adjusted only through the Capability Model's budget recalculation mechanism, which itself is triggered by persistent changes in system memory availability.

#### ALLOCATION

Allocation is the stage at which reserved memory is assigned to a specific pipeline step, visualization buffer, explanation cache, or other runtime operation. Allocation occurs when a subsystem submits a request to the Memory Manager through the State Repository. The Memory Manager evaluates the request against the available budget (reserved minus currently allocated), grants or denies the allocation, and records the grant in `memory_allocation`.

Allocation transitions memory from a budget number to a committed resource. The Memory Manager tracks every active allocation by its owning subsystem, its size, its purpose, and its creation timestamp. This tracking is essential for reclamation, leak detection, and audit.

An allocation is granted only if sufficient unreserved budget remains. If the budget is insufficient, the Memory Manager may trigger reclamation (see Section 5) before denying the request. The requesting subsystem may retry after reclamation completes.

#### ACTIVE

Active memory is memory that is currently in use by an executing operation. A pipeline step that is running has its working set in Active memory. A visualization that is being rendered has its chart data in Active memory. An explanation that is being generated has its template and context in Active memory.

Active memory is the most constrained stage because it cannot be reclaimed without interrupting the operation that owns it. The Memory Manager distinguishes Active memory from other stages by the presence of an active execution context associated with the allocation. When a pipeline step completes, its Active memory transitions to Reclaimable. When a visualization view changes, the prior view's Active memory transitions to Reclaimable.

The system may have multiple Active allocations simultaneously — one per concurrently executing subsystem — but each allocation belongs to exactly one subsystem and one operation. There is no shared Active memory between independent runtime concerns.

#### RECLAIMABLE

Reclaimable memory is memory that is no longer needed by the operation that allocated it but has not yet been returned to the system. Reclaimable memory exists because eager deallocation is not always optimal. Caches, intermediate results that may be useful for explanation generation, and pre-fetched data that has not yet been consumed are all examples of Reclaimable memory.

The Reclaimable stage is the runtime's buffer against unnecessary allocation and deallocation cycles. By keeping memory in the Reclaimable stage rather than freeing it immediately, the runtime can avoid reallocation overhead if the same or a nearby operation requires similar memory again. However, Reclaimable memory is the first target when pressure mounts — the Memory Manager can reclaim it without impacting any executing operation.

Reclaimable memory is tracked in `memory_allocation` with a flag indicating its reclaimable status. The Memory Manager monitors the total amount of Reclaimable memory and uses it as the primary buffer for pressure response.

#### RECLAIMED

Reclaimed memory is memory that was in the Reclaimable stage and has been freed in response to pressure or explicit reclamation policy. Once reclaimed, the memory is no longer associated with any allocation record in `memory_allocation`. It is returned to the operating system or held in a runtime-owned free pool for future allocation requests.

The transition from Reclaimable to Reclaimed is the Memory Manager's primary mechanism for responding to memory pressure without degrading execution quality. Reclamation is logged to the decision log with the amount reclaimed, the owning subsystem, and the trigger condition. This log enables the Runtime Explanation Generator to inform the user that memory was freed and explain why.

#### RELEASED

Released memory is memory that has been freed at pipeline completion. When an execution session ends — either normally through completion or abnormally through cancellation or failure — all memory allocated during the session enters the Released stage. The runtime guarantees that all session-scoped memory is released upon session termination. Persistent memory, such as checkpoints stored on disk, is managed by the Checkpoint System and is outside the scope of the memory lifecycle.

The Released stage is the terminal stage of the memory lifecycle. It is not a state that is tracked in `memory_allocation` — once memory is released, its allocation record is archived and the budget slot is freed. The release of all session memory is verified during the Observe Again phase of the session termination OEDEO cycle.

### 2.2 Lifecycle State Machine

```
RESERVATION ──(step dispatch)──→ ALLOCATION ──(step begins)──→ ACTIVE
     │                                                                │
     │                                                (step completes)
     │                                                                │
     │                                                                ▼
     │                                                          RECLAIMABLE
     │                                                                │
     │                                               (pressure detected)
     │                                                                │
     │                                                                ▼
     │                                                          RECLAIMED
     │                                                                │
     │                                                  (session ends) │
     │                                                                │
     └───────────────────────── RELEASED ←────────────────────────────┘
```

Key properties of the lifecycle:
- Memory advances strictly forward through stages. There is no regression from Reclaimable to Active or from Reclaimed to Reclaimable.
- The transition from Active to Reclaimable occurs automatically when the owning operation completes. No explicit action is required.
- The transition from Reclaimable to Reclaimed is driven by pressure or policy, not by operation completion.
- The transition from any stage to Released occurs only at session termination.

---

## 3. Memory Budget

The memory budget is the architectural mechanism that translates finite physical memory into deterministic allocation limits for pipeline execution. The budget is calculated once per session at initialization and may be recalculated during execution in response to Capability Model updates.

### 3.1 System Memory Discovery

At system startup, the Hardware Profiler (HW-01) discovers the total physical memory installed in the system. This value is written to the Capability Model as `total_ram_mb`. The Memory Monitor (HW-02) independently reads the operating system's reported memory statistics, including:

- **Total physical RAM:** The amount of RAM physically installed and addressable by the operating system.
- **Available RAM at startup:** Memory not in use by the operating system or other processes at the moment of ALR initialization.
- **Swap total:** The amount of swap space configured on the system.
- **Memory architecture:** Dual-channel, quad-channel, or other architectural details that affect bandwidth but not capacity.

The Capability Model interprets these raw values through the lens of the ALR architecture. A machine with 8 GB of total RAM and 2 GB consumed by the operating system is interpreted as having 6 GB of usable memory for ALR purposes. The Capability Model applies a safety margin of 10% to account for OS memory pressure fluctuations that are outside ALR's control.

### 3.2 Reserved Memory

Before any pipeline allocation occurs, the runtime reserves memory for its own essential operations. Reserved memory is subtracted from the usable total before the pipeline budget is calculated. The following reservations are mandatory:

| Reservation | Purpose | Typical Range | Owner |
|---|---|---|---|
| Runtime Kernel | Execution context, OEDEO cycle state, thread stacks | 64–128 MB | Kernel |
| State Repository | In-memory state cache, version index, snapshot buffers | 128–256 MB | State Repository |
| Event Bus | Event queue, subscription registry, routing tables | 16–32 MB | Event Bus |
| Visualization Manager | Chart state metadata, rendering pipeline configuration | 32–64 MB | Visualization Manager |
| Explanation Generators | Template cache, context buffers, generation workspace | 32–64 MB | RT-09 / KN-05 |
| Checkpoint System | Checkpoint metadata index, integrity verification buffers | 16–32 MB | Checkpoint System |
| Recovery Manager | Recovery state, failure context buffers | 8–16 MB | Recovery Manager |
| Memory Manager | Allocation tracking structures, budget tables | 8–16 MB | Memory Manager |
| Runtime overhead | Subsystem communication buffers, timer state, logging | 32–64 MB | All subsystems |
| **Total reserved** | | **336–672 MB** | |

Reservation sizes are determined by the Capability Model at system initialization based on total available memory. On systems with less than 4 GB total RAM, reservations are scaled down to their minimum values. On systems with 16 GB or more, reservations may be scaled up to improve performance.

Reserved memory is not available for pipeline execution. It is the runtime's operational memory and must remain untouched by pipeline operations. The Memory Manager enforces this separation by maintaining reservation boundaries in the allocation tracking structures.

### 3.3 Available Budget

The available budget is calculated as:

```
available_budget = usable_total_memory - total_reserved_memory
```

This is the memory that the runtime may allocate for pipeline execution, visualization, explanation, and all other session-scoped activities. The available budget is written to the `memory_allocation` state category at session initialization.

### 3.4 Pipeline Budget

The pipeline budget is the portion of the available budget that is allocated to pipeline step execution. It is calculated as:

```
pipeline_budget = available_budget × allocation_ratio
```

The allocation ratio is determined by the Capability Model based on the execution strategy and dataset characteristics. The default ratio is 0.75 (75% of available memory for pipeline execution), with the remaining 25% reserved for visualization, explanation, caching, and operational headroom.

The allocation ratio is not fixed. It varies according to:
- **Pipeline complexity:** Pipelines with many steps or memory-intensive operations receive a higher ratio.
- **Visualization requirements:** Sessions with progressive visualization enabled reserve a larger non-pipeline share.
- **Explanation depth:** Deep explanation generation requires additional memory for context retention.
- **User preference:** The user may specify a desired memory allocation profile through preferences.

The Memory Manager publishes the pipeline budget to `memory_allocation` and updates it whenever the Capability Model triggers a budget recalculation.

### 3.5 Step Budget

Within the pipeline budget, individual steps receive allocations through the step budget mechanism. The step budget for step *i* is calculated as:

```
step_budget_i = pipeline_budget × (weight_i / sum_of_all_weights)
```

Where `weight_i` is the estimated memory requirement for step *i* as determined by the Pipeline Planner (RT-01) during pipeline generation. Steps are weighted by their expected memory footprint, with heavier steps receiving proportionally larger budgets.

Step budgets are estimates, not hard limits. A step may request additional memory during execution, subject to the Memory Manager's approval. However, the step budget establishes the baseline expectation for scheduling purposes. The Scheduler uses step budgets to determine execution order and parallelism — two memory-intensive steps are never scheduled concurrently if their combined budgets exceed the pipeline budget.

The Pipeline Planner computes step weights from:
- **Operation type:** Training operations receive higher weights than transformation operations.
- **Dataset dimensions:** Row count, column count, and data types determine base memory requirements.
- **Algorithm profile:** Different algorithms within the same family have different memory profiles.
- **Execution parameters:** Batch size, precision, and model complexity affect per-step memory.

### 3.6 Budget Enforcement

Budget enforcement is the responsibility of the Memory Manager (RT-07). Enforcement follows a strict protocol:

1. **Pre-allocation validation:** Before any allocation is granted, the Memory Manager checks whether the requested amount, added to all currently active allocations, would exceed the pipeline budget. If the budget would be exceeded, the allocation is denied.

2. **Threshold-based warning:** At 60% of the pipeline budget, the Memory Manager enters MONITOR mode. At 75%, it enters WARNING mode and begins proactive reclamation.

3. **Hard ceiling:** At 95% of the pipeline budget, the Memory Manager declares the budget exhausted. No further allocations are granted, and the runtime initiates pressure response (see Section 4).

4. **Post-allocation verification:** After each allocation, the Memory Manager verifies that the total active allocation remains within budget. If a subsystem's actual allocation exceeds its step budget by more than 20%, a warning is logged.

Budget enforcement is observable through the `memory_allocation` state category, which contains the current budget, current usage, and remaining headroom. Any subsystem may read this state to determine whether it can request additional memory.

---

## 4. Memory Pressure Detection

Memory pressure detection is the runtime's mechanism for identifying memory constraint conditions before they become critical. Detection is performed by the Memory Monitor (HW-02) at the hardware layer, interpreted by the Resource Observer (RT-03) at the runtime layer, and acted upon by the Memory Manager (RT-07). The detection system operates continuously throughout the execution session, independent of pipeline step boundaries.

### 4.1 Pressure Levels

The runtime defines five memory pressure levels. Each level represents a distinct operating condition with specific triggers, responses, and guarantees.

#### NORMAL

| Attribute | Specification |
|---|---|
| **Condition** | Current memory usage is below 60% of the pipeline budget. |
| **Trigger** | Usage falls below 60% threshold after having been higher. |
| **Response** | No action. The Memory Manager remains in MM_MONITORING state. |
| **Events Published** | None. |
| **Subsystems Notified** | None. |
| **Subsystem Behavior** | All subsystems operate normally. Allocations proceed without constraint. Caches are free to grow. Visualizations render at full quality. |
| **User Facing** | No indication. |

NORMAL is the default operational level. The runtime is expected to operate at this level for the majority of execution sessions. If the runtime consistently operates at higher levels, the Capability Model may adjust budget calculations to reflect sustained demand.

#### MONITOR

| Attribute | Specification |
|---|---|
| **Condition** | Current memory usage is between 60% and 75% of the pipeline budget. |
| **Trigger** | Memory usage crosses the 60% threshold during a Memory Monitor observation cycle. |
| **Response** | The Memory Manager enters MM_MONITORING state with elevated observation frequency. No active reclamation is initiated. The Memory Manager observes the trend — whether usage is increasing, stable, or decreasing — and records the observation in the decision log. |
| **Events Published** | None (the condition is not yet actionable). |
| **Subsystems Notified** | No direct notification. The `memory_allocation` state category reflects the elevated usage, and any subsystem reading it can observe the condition. |
| **Subsystem Behavior** | Subsystems continue normal operation. The Memory Manager increases its observation cycle frequency from 1 Hz to 2 Hz to detect trend changes more rapidly. |
| **User Facing** | No indication. |

MONITOR is a watchful state. The runtime does not alter its behavior but increases vigilance. The Memory Manager records the duration and magnitude of the MONITOR period in the decision log, providing an audit trail for post-session analysis of memory patterns.

#### WARNING

| Attribute | Specification |
|---|---|
| **Condition** | Current memory usage is between 75% and 85% of the pipeline budget. |
| **Trigger** | Memory usage crosses the 75% threshold, or the MONITOR condition persists for more than 30 seconds with an increasing trend. |
| **Response** | The Memory Manager transitions to MM_PRESSURE state. Proactive reclamation is initiated targeting Reclaimable memory first, then cache entries. The Memory Manager notifies the Execution Engine that pressure is present and adaptation may be required. |
| **Events Published** | `ResourcePressure {resource_type: memory, level: warning, current_value, threshold}` published by the Resource Observer. |
| **Subsystems Notified** | Execution Engine (via event subscription), Memory Manager (via state observation), Visualization Manager (via event subscription). |
| **Subsystem Behavior** | Memory Manager begins reclaiming Reclaimable allocations. Execution Engine evaluates whether degradation is necessary (see Section 5). Visualization Manager freezes non-essential caches. Explanation Generators reduce cache sizes. |
| **User Facing** | The Runtime Explanation Generator may inform the user that memory usage is elevated and that the runtime is taking adaptive measures. |

WARNING is the first level at which the runtime takes proactive action. The goal is to prevent escalation to CRITICAL by reclaiming memory and adapting execution before the budget is severely constrained.

#### CRITICAL

| Attribute | Specification |
|---|---|
| **Condition** | Current memory usage is between 85% and 95% of the pipeline budget. |
| **Trigger** | Memory usage crosses the 85% threshold, or the WARNING condition persists for more than 15 seconds despite reclamation efforts. |
| **Response** | The Memory Manager escalates reclamation to include all non-essential allocations. Degradation is activated if not already in progress. The Memory Manager communicates to the Execution Engine that critical pressure is active and that step execution must adapt immediately. |
| **Events Published** | `ResourcePressure {resource_type: memory, level: critical, current_value, threshold}` published by the Resource Observer. `CapabilityUpdated` published by the Capability Model with reduced budget ceilings. |
| **Subsystems Notified** | Execution Engine, Memory Manager, Visualization Manager, Scheduler, Recovery Manager (standby). |
| **Subsystem Behavior** | Execution Engine activates degradation (Section 5). Visualization Manager releases all non-displayed chart data. Explanation Generators flush all caches. Scheduler pauses step dispatch until pressure is resolved. Checkpoint System enters readiness for emergency checkpoint. |
| **User Facing** | The Runtime Explanation Generator informs the user that memory is critically constrained and explains the adaptive measures being taken. The user may choose to pause execution, close other applications, or reduce the goal scope. |

CRITICAL pressure requires immediate action. The runtime prioritizes execution integrity over performance or feature completeness. All non-essential memory consumers are suspended or reduced.

#### EXHAUSTED

| Attribute | Specification |
|---|---|
| **Condition** | Current memory usage exceeds 95% of the pipeline budget. |
| **Trigger** | Memory usage crosses the 95% threshold, or an allocation request cannot be satisfied within the available budget. |
| **Response** | The Memory Manager declares the budget exhausted. No further allocations are granted. An emergency checkpoint is created if possible. The Execution Engine suspends the current step. The Recovery Manager is engaged. |
| **Events Published** | `ResourcePressure {resource_type: memory, level: exhausted, current_value, threshold}` published by the Resource Observer. `FailureDetected {source: Memory Manager, type: OUT_OF_MEMORY, severity: FATAL}` published if suspension fails. |
| **Subsystems Notified** | All runtime subsystems via the Event Bus. The Recovery Manager is the primary responder. |
| **Subsystem Behavior** | Execution Engine suspends step execution. Memory Manager ceases all non-essential allocations. Checkpoint System creates an emergency checkpoint (if enough memory remains). Recovery Manager assesses recovery options. Visualization Manager preserves last-rendered state and ceases updates. |
| **User Facing** | The user is notified that memory exhaustion has occurred. The runtime explains the condition and presents recovery options: restore from checkpoint with reduced budget, simplify the goal, or terminate the session. |

EXHAUSTED is the terminal pressure level. The runtime can no longer guarantee safe execution and must engage recovery procedures. Graceful degradation — not crash — is the expected outcome.

### 4.2 Pressure Trend Detection

Pressure levels are determined not only by instantaneous usage but also by the trend of usage over time. The Resource Observer maintains a rolling window of the last 10 memory observations (covering approximately 5 seconds at the default 2 Hz observation frequency). Trend detection uses this window to distinguish between transient spikes and sustained pressure.

- **Transient spike:** Usage exceeds the threshold for fewer than 3 consecutive observations. No pressure escalation occurs beyond MONITOR.
- **Sustained increase:** Usage exceeds the threshold for 3 or more consecutive observations with an increasing trend. Pressure level escalates.
- **Stable elevation:** Usage exceeds the threshold but is stable or decreasing. Pressure level is maintained but not escalated.

Trend detection prevents unnecessary adaptation in response to short-lived memory spikes while ensuring that sustained pressure is addressed promptly.

### 4.3 Throttling of Pressure Events

The `ResourcePressure` event is subject to throttling to prevent event storms. A `ResourcePressure` event for a given level may be published at most once per 2 seconds per pressure level. If the pressure level escalates (e.g., from WARNING to CRITICAL), a new event is published immediately regardless of the throttle window. If the pressure level deescalates (e.g., from CRITICAL to WARNING), a new event is published to notify subscribers of the improvement.

---

## 5. Adaptive Allocation

When memory pressure reaches the WARNING level or higher, the Memory Manager and Execution Engine collaborate to adapt memory allocation within the bounds of the current strategy. Adaptation follows a defined degradation path — a sequence of adjustments ordered by their impact on execution quality, from least impactful to most impactful. Each level of degradation is reversible when pressure subsides.

The degradation path is defined by the Capability Model and is consistent with the degradation framework established in the EXECUTION_ENGINE.md specification. The Memory Manager triggers degradation transitions; the Execution Engine implements them.

### 5.1 Degradation Levels

#### Level 1: Precision Reduction

Precision reduction decreases the numerical precision of floating-point data in pipeline steps. The progression is:

1. **float64 to float32:** Halves memory usage for all floating-point arrays. The impact on learning accuracy is typically negligible for most ML algorithms.
2. **float32 to float16:** Halves memory usage again. Impact varies by algorithm — some algorithms maintain accuracy; others show measurable degradation.

Precision reduction is applied to all pipeline data: feature matrices, target vectors, weight matrices, gradient accumulators, and intermediate results. It does not affect integer data, categorical encodings, or control structures.

The Execution Engine may apply precision reduction globally (to all data) or selectively (to the largest arrays only), depending on the pressure level. At WARNING, selective reduction is preferred. At CRITICAL, global reduction is applied.

**Reversibility:** Precision can be restored when pressure subsides. However, data that was computed at reduced precision cannot be magically upgraded — new computations at higher precision must be performed.

#### Level 2: Batch Size Reduction

Batch size reduction decreases the number of samples processed in each training or transformation iteration. Smaller batches consume less memory for gradient computation, activation storage, and intermediate buffers.

The Execution Engine reduces the batch size by halving it at each step, from the configured batch size down to a minimum of 1 (online learning mode). The reduction is applied at the next iteration boundary to avoid interrupting an in-progress batch.

**Impact:** Smaller batch sizes increase training time and may affect convergence behavior. The Runtime Explanation Generator informs the user of the trade-off.

**Reversibility:** Batch size can be increased when pressure subsides. The Execution Engine may gradually restore the original batch size as the Memory Manager confirms that headroom is available.

#### Level 3: Feature Subset Reduction

Feature subset reduction decreases the dimensionality of the data being processed by selecting a subset of features. The Pipeline Planner, in consultation with the Knowledge Engine, selects the subset that preserves the most information relative to the learning goal.

The reduction is applied at the dataset level: only the selected features are loaded into memory. Features are selected based on:
- **Feature importance scores** from the profiling phase.
- **Correlation analysis** to remove redundant features.
- **Goal relevance** as determined by the Knowledge Engine.

**User notification is mandatory.** Feature subset reduction changes the scope of the analysis. The user must be informed of which features were selected, why, and what information may be lost. The Runtime Explanation Generator produces this explanation automatically.

**Reversibility:** Full feature set can be restored when pressure subsides, but previously computed results on the subset are not automatically recomputed on the full set.

#### Level 4: Streaming Conversion

Streaming conversion changes the data loading pattern from full-dataset loading to chunked streaming. Instead of loading the entire dataset into memory, the pipeline loads and processes data in fixed-size chunks, streaming results to disk or to the next pipeline stage.

Streaming conversion is activated when:
- The dataset is too large to fit in available memory, even after precision and batch size reductions.
- The pipeline supports streaming operations (most transformation and training operations can be adapted).

The chunk size is determined by the Memory Manager based on available headroom. Typical chunk sizes range from 1 MB to 100 MB, with smaller chunks used under more severe pressure.

**Impact:** Streaming increases execution time due to repeated I/O operations and the overhead of managing chunk boundaries. Some algorithms require modification to support streaming (e.g., stochastic gradient descent naturally supports streaming; matrix factorization does not).

**Reversibility:** Streaming can be disabled when pressure subsides, allowing the runtime to revert to full-dataset operations.

#### Level 5: Algorithm Simplification

Algorithm simplification replaces the current algorithm with a less memory-intensive alternative within the same algorithm family. The Knowledge Engine selects the simplified algorithm based on its memory profile and expected quality impact.

Examples of algorithm simplifications:
- **Decision tree:** Reduce maximum depth, reduce minimum samples per leaf, reduce the number of trees in an ensemble.
- **Linear model:** Apply regularization that reduces effective parameter count.
- **Clustering:** Reduce the number of clusters, use mini-batch k-means instead of full k-means.
- **Dimensionality reduction:** Use a randomized SVD instead of full SVD.

**User notification is mandatory.** Algorithm simplification changes the learning approach. The user must be informed of the change and its expected impact on results.

**Reversibility:** The original algorithm can be restored when pressure subsides. Results computed with the simplified algorithm are not automatically recomputed.

#### Level 6: Checkpoint-then-Free

Checkpoint-then-free is the most severe degradation level. The Execution Engine creates an intermediate checkpoint of the current execution state, then frees all memory associated with completed pipeline steps and intermediate results. Only the current step's minimum working set is retained.

This level is activated when all other degradation levels have been applied and pressure persists at CRITICAL or EXHAUSTED levels. Checkpoint-then-free is not a permanent operating mode — it is a tactical measure to create enough headroom for the current step to complete.

**Procedure:**
1. The Execution Engine requests an emergency checkpoint from the Checkpoint System.
2. The Checkpoint System captures the current execution state, including all step results computed so far.
3. The Execution Engine releases memory for all completed steps.
4. The Execution Engine releases intermediate results that can be recomputed from checkpointed state.
5. The current step continues with its minimum working set.

**Reversibility:** Once the current step completes, the next step can be loaded from the checkpoint, and memory can be reallocated according to the reduced budget.

### 5.2 Degradation Progression Rules

- Degradation levels are applied in order (1 through 6). No level may be skipped.
- A level is applied only when the previous level has been fully activated and pressure persists.
- Degradation is reversible: when pressure subsides to NORMAL for a sustained period (30 seconds of stable usage below 60%), levels are deactivated in reverse order.
- The Execution Engine logs each degradation transition to the decision log with the level, trigger condition, and memory impact.
- The Runtime Explanation Generator produces a user-facing explanation for each degradation transition.

### 5.3 Adaptation Under No-Pressure Conditions

Adaptation is also used proactively, not only reactively. The Pipeline Planner, during pipeline generation, may select initial parameters that anticipate memory constraints. For example, if the Capability Model indicates that the system has limited memory relative to the dataset, the Pipeline Planner may configure the pipeline with reduced precision or smaller batch sizes from the start, avoiding the need for reactive degradation during execution.

This proactive adaptation is distinct from reactive degradation. It is a planning-time decision that optimizes the initial execution configuration for the available resources. Reactive degradation, by contrast, is a runtime response to conditions that emerge during execution.

---

## 6. Cache Interaction

Memory allocated to caching serves a distinct role in the memory model: it improves performance by retaining data that is likely to be reused, at the cost of holding memory that could otherwise be freed. Cache memory is classified as Reclaimable in the memory lifecycle and is the first target when pressure mounts. The memory model defines four cache domains, each with its own purpose, size limits, and eviction policies.

### 6.1 Cache Domains

#### Visualization Cache

The Visualization Cache retains the last N chart states for quick re-rendering and comparison. When a user switches between views or compares execution stages, the cached chart states avoid recomputation.

**Size limit:** 15% of the available budget (excluding pipeline allocation). On a system with 4 GB available budget, the visualization cache is limited to 600 MB.

**Retention:** The last 10 chart states are retained by default. Each chart state includes the data series, axis configurations, rendering hints, and narrative context.

**Eviction policy:** Least-Recently-Used (LRU). When a new chart state is created and the cache is at capacity, the least-recently-accessed chart state is evicted. Eviction is logged to the decision log.

#### Explanation Cache

The Explanation Cache retains the last M generated explanations to support follow-up questions and comparative analysis. When a user asks for an explanation of a previous step or compares explanations across strategies, the cached explanations avoid regeneration.

**Size limit:** 10% of the available budget. On a system with 4 GB available, the explanation cache is limited to 400 MB.

**Retention:** The last 20 explanations are retained by default. Each explanation includes the explanation text, the context snapshot that produced it, and the version identifiers of the state it describes.

**Eviction policy:** LRU-based. Explanations are evicted in LRU order when the cache reaches capacity.

#### Checkpoint Write Cache

The Checkpoint Write Cache buffers data during checkpoint creation to minimize write latency and ensure atomic writes. When the Checkpoint System creates a checkpoint, it writes data to the write cache first, then flushes to persistent storage. The write cache ensures that a checkpoint write operation can be rolled back if it fails before completion.

**Size limit:** 5% of the available budget, with a minimum of 64 MB and a maximum of 512 MB.

**Retention:** The write cache holds exactly one checkpoint at a time. The previous checkpoint's cache data is discarded once the new checkpoint is verified and committed.

**Eviction policy:** Not LRU-based. The write cache is cleared immediately after each successful checkpoint commit. If a checkpoint write fails, the cache is cleared and the write is retried.

#### Dataset Cache (Read-Only)

The Dataset Cache retains recently accessed dataset chunks or profiling results that may be reused across pipeline steps. This cache is distinct from the dataset working set used during Active execution.

**Size limit:** 10% of the available budget.

**Retention:** Chunks and profiling metadata are retained based on usage frequency and recency.

**Eviction policy:** LRU with frequency weighting. Frequently accessed entries are retained longer than entries accessed only once.

### 6.2 Shared Eviction Policy

All cache domains share a common eviction framework governed by the Memory Manager:

1. **Normal operation:** Caches grow to their individual size limits without interference. Each cache manages its own LRU eviction.

2. **MONITOR pressure:** No cache policy change. The Memory Manager observes cache growth rates.

3. **WARNING pressure:** The Memory Manager reduces cache size limits by 25%. Each cache domain evicts entries to meet its reduced limit. The eviction is performed by each cache's LRU policy, ensuring that the least useful entries are freed first.

4. **CRITICAL pressure:** The Memory Manager reduces cache size limits by 50%. All non-essential cache entries are evicted. The Checkpoint Write Cache is preserved at its full allocation to ensure checkpoint operations can complete.

5. **EXHAUSTED pressure:** All caches except the Checkpoint Write Cache are flushed entirely. The Checkpoint Write Cache is preserved at its minimum size (64 MB) to support emergency checkpointing.

### 6.3 Cache Freezing

Under memory pressure, the Memory Manager may freeze specific caches to prevent further growth. A frozen cache accepts no new entries. Existing entries are retained but are not refreshed on access — a cache hit ages the entry just as a cache miss would. Freezing is applied in the following order:

1. Visualization Cache (frozen first — visualization quality can degrade without affecting execution correctness).
2. Explanation Cache (frozen second — explanation freshness is secondary to execution integrity).
3. Dataset Cache (frozen third — dataset access patterns may be affected but execution can continue).
4. Checkpoint Write Cache (never frozen — checkpoint integrity is always preserved).

Cache freezing is reversible. When pressure returns to NORMAL, caches are thawed in reverse order and allowed to grow back to their configured limits.

---

## 7. Memory Isolation

Memory isolation ensures that the memory consumption of one runtime concern does not degrade the performance or correctness of another concern. Isolation is enforced through separate budgets, separate allocation tracking, and pressure boundaries that prevent cross-contamination.

### 7.1 Isolation Domains

#### Execution Memory

Execution memory is memory allocated to pipeline step data — feature matrices, target vectors, model parameters, intermediate results, gradient accumulators, and evaluation metrics. This is the largest and most critical memory domain.

**Budget:** 60% of the available budget (after reservations). This is the pipeline budget component.

**Owner:** Execution Engine (RT-04), with allocation managed by Memory Manager (RT-07).

**Pressure behavior:** Execution memory is the last domain to be reclaimed. Degradation (Section 5) targets execution memory only after all other domains have been reduced.

**Isolation guarantee:** No visualization or explanation allocation may consume execution memory budget. If visualization or explanation memory is exhausted, execution continues unaffected.

#### Visualization Memory

Visualization memory is memory allocated to chart data, rendering buffers, chart state metadata, and visualization pipeline intermediates.

**Budget:** 15% of the available budget.

**Owner:** Visualization Manager (RT-08).

**Pressure behavior:** Visualization memory is the first domain to be reduced under pressure. Cache entries are evicted, rendering quality is reduced, and non-displayed chart data is released.

**Isolation guarantee:** Visualization memory exhaustion does not affect execution. The Visualization Manager may fail to render a chart or update a visualization, but the Execution Engine continues uninterrupted.

#### Explanation Memory

Explanation memory is memory allocated to generated text buffers, template caches, context snapshots, and explanation generation intermediates.

**Budget:** 10% of the available budget.

**Owner:** Runtime Explanation Generator (RT-09) and Knowledge Explanation Generator (KN-05, cross-layer coordination).

**Pressure behavior:** Explanation memory is reduced after visualization memory but before execution memory. Explanation caches are evicted, template complexity is reduced, and context retention is limited.

**Isolation guarantee:** Explanation memory exhaustion does not affect execution. The runtime may be unable to generate an explanation for a step, but the step itself completes normally.

#### State Repository Memory

State Repository memory is memory allocated to the in-memory state cache, version index, snapshot buffers, and cross-subsystem state storage.

**Budget:** 10% of the available budget. This budget is part of the runtime reservation, not the pipeline budget.

**Owner:** State Repository (kernel-level service).

**Pressure behavior:** State Repository memory is never reclaimed under pressure. The State Repository is essential for runtime correctness. However, the State Repository's internal eviction of historical state versions (beyond the configured retention window) may be accelerated under pressure.

**Isolation guarantee:** State Repository memory is fully protected from pipeline, visualization, and explanation memory pressure. The State Repository's allocation is fixed at session initialization and is not subject to runtime pressure adaptation.

#### Event Bus Memory

Event Bus memory is memory allocated to the event queue, subscription registry, routing tables, and event metadata.

**Budget:** 5% of the available budget. This budget is part of the runtime reservation.

**Owner:** Event Bus (kernel-level service).

**Pressure behavior:** Event Bus memory is never reclaimed under pressure. However, if the event queue grows beyond its budget (indicating an event processing backlog), the Event Bus may drop lower-priority events to protect higher-priority event delivery.

**Isolation guarantee:** Event Bus memory is fully protected. No pipeline or visualization activity can cause the Event Bus to run out of memory for essential lifecycle events.

### 7.2 Isolation Enforcement

Memory isolation is enforced by the Memory Manager through separate allocation tracking per domain. Each domain has:

- A dedicated budget entry in `memory_allocation`.
- A separate allocation counter that tracks current usage against the domain budget.
- A separate pressure threshold that triggers domain-specific adaptation before the domain budget is exhausted.

Cross-domain allocation is prohibited. A request from the Visualization Manager is charged to the visualization memory budget, not the execution memory budget. The Memory Manager rejects any allocation whose domain does not match the requesting subsystem.

The Memory Manager verifies domain isolation during each observation cycle. If a subsystem's actual allocation exceeds its domain budget by more than 10%, the Memory Manager logs a violation and initiates corrective action (domain-specific reclamation or notification to the violating subsystem).

---

## 8. Memory Guarantees

The memory model establishes seven architecturally binding guarantees. These guarantees are invariants that every compliant implementation must satisfy. They are not performance promises or design goals — they are correctness conditions.

### Guarantee 1: Memory Observation Never Allocates Additional Memory

The act of observing memory usage must never allocate memory. This guarantee applies to the Memory Monitor (HW-02), the Resource Observer (RT-03), and any other subsystem that reads memory state for observation purposes.

**Enforcement:** Observation uses pre-allocated, fixed-size buffers that are initialized at subsystem startup and never grow. The Memory Monitor writes observations to the State Repository using a fixed-size write record. The Resource Observer reads from the State Repository without allocating memory for the read operation.

**Rationale:** Violating this guarantee would create a feedback loop — observing memory pressure would increase memory pressure. It would also violate INV-RS-001 (resource observation never allocates resources).

### Guarantee 2: Memory Pressure Is Detected within Bounded Time

Memory pressure detection has a bounded latency from the moment a threshold is crossed to the moment a `ResourcePressure` event is published.

**Bound:** The maximum detection latency is 2 seconds at the default observation frequency. Under MONITOR pressure, the observation frequency doubles, reducing the maximum latency to 1 second.

**Enforcement:** The Memory Monitor writes `memory_metrics` at a fixed interval (default: 500 ms). The Resource Observer reads `memory_metrics` at its configured observation frequency (default: 2 Hz). The worst-case detection latency is the sum of one Memory Monitor write interval and one Resource Observer read interval: 500 ms + 500 ms = 1,000 ms nominal, with implementation overhead accounted for in the 2-second bound.

### Guarantee 3: Memory Adaptation Does Not Cause Data Loss

When the runtime adapts to memory pressure — through reclamation, degradation, or any other mechanism — no user data is lost. User data is defined as: the original dataset, the user's goal specification, user preferences, workspace state, and any checkpointed execution state.

**Enforcement:** Adaptation operates only on runtime memory: cached data, intermediate results, completed step outputs that are also stored in checkpoints, and non-essential buffers. The original dataset is never modified by the runtime. The user's goal and preferences are stored in user-scoped state categories that are excluded from reclamation. Checkpointed state is on persistent storage and is not affected by in-memory adaptation.

**Exception:** If adaptation includes feature subset reduction, the user is notified before the subset is applied. The original dataset remains available for re-profiling if the user chooses to restore the full feature set.

### Guarantee 4: Memory Exhaustion Triggers Graceful Degradation, Not Crash

When memory usage exceeds 95% of the budget, the runtime does not crash. It follows the EXHAUSTED pressure protocol: suspension of current step, emergency checkpoint, recovery assessment, and user notification.

**Enforcement:** The Memory Manager monitors the budget ceiling continuously. Before any allocation that would exceed the budget, the Memory Manager denies the allocation and triggers the EXHAUSTED protocol. The protocol is designed to succeed even under severe memory constraint: the emergency checkpoint requires a minimum of 64 MB of reserved memory that is never released to pipeline allocation.

### Guarantee 5: Checkpoint Memory Is Accounted Separately from Execution Memory

Checkpoint operations use memory that is budgeted separately from the pipeline budget. The Checkpoint Write Cache has its own domain budget. No checkpoint operation may consume execution memory budget.

**Enforcement:** The Memory Manager maintains separate counters for checkpoint-allocated memory and execution-allocated memory. The checkpoint budget is part of the runtime reservation, not the pipeline budget. If the checkpoint budget is exhausted, the Checkpoint System receives a budget exceeded notification and must either reduce its cache size or postpone non-critical checkpoint operations.

### Guarantee 6: Visualization Memory Is Released When View Changes

When the user navigates away from a visualization view, all memory associated with the previous view is transitioned from Active to Reclaimable. The Visualization Manager initiates this transition immediately upon receiving the view change event.

**Enforcement:** The Visualization Manager, upon receiving a view change event from the Workspace Manager, writes a reclamation request to the `memory_allocation` state category. The Memory Manager processes the request in its next observation cycle. Transition to Reclaimable occurs within 1 second of the view change event.

### Guarantee 7: All Session Memory Is Released at Session Termination

When an execution session ends — through completion, cancellation, or failure — all session-scoped memory is released. The runtime verifies that no session memory remains allocated after termination.

**Enforcement:** The Memory Manager maintains a complete inventory of all session-scoped allocations. On session termination, the Memory Manager iterates the inventory, releases each allocation, and verifies that the release was successful. If any allocation cannot be released, the Memory Manager logs the leak and escalates to the Recovery Manager.

---

## 9. Memory Failure Recovery

Memory failures — allocation failures, out-of-memory conditions, and memory leaks — are handled through the Recovery Manager's formal recovery protocol. The memory model defines four failure categories and their corresponding recovery paths.

### 9.1 Out-of-Memory Detection and Response

An out-of-memory (OOM) condition occurs when an allocation request cannot be satisfied by the available budget, and all reclamation and degradation levels have been exhausted. OOM detection follows a defined sequence:

1. A subsystem submits an allocation request to the Memory Manager.
2. The Memory Manager checks the request against the available budget.
3. If the budget is insufficient, the Memory Manager initiates reclamation of Reclaimable memory.
4. If reclamation does not free enough memory, the Memory Manager requests degradation from the Execution Engine.
5. If degradation is already at maximum level, the Memory Manager declares OOM.

Upon OOM declaration:
- The Memory Manager denies the allocation request and records the denial in the decision log.
- The Memory Manager publishes a `FailureDetected` event with `{source: Memory Manager, type: OUT_OF_MEMORY, severity: RECOVERABLE}`.
- The Recovery Manager receives the event and assesses the condition.

**Recovery path for OOM:**
1. The Recovery Manager reads the current `memory_allocation` state and verifies the OOM declaration.
2. The Recovery Manager selects the most recent checkpoint from the checkpoint index.
3. The Recovery Manager verifies checkpoint integrity.
4. The Recovery Manager restores the checkpoint with a reduced memory budget (20% reduction from the original).
5. The Capability Model is updated with the reduced budget.
6. The Recovery Manager publishes `RecoveryCompleted`.
7. The Execution Engine resumes from the checkpoint with the reduced budget.

If the reduced budget still leads to OOM on retry, the Recovery Manager escalates to the FATAL path: the user is notified that the current goal cannot be completed on the available hardware, and recommendations for goal simplification are presented.

### 9.2 Partial Allocation Failure Handling

A partial allocation failure occurs when a subsystem requests memory for multiple sub-operations and some sub-operations succeed while others fail. This condition is distinct from OOM because some memory was allocated before the failure occurred.

Partial allocation failures are the responsibility of the requesting subsystem, not the Memory Manager. The Memory Manager allocates or denies each request atomically; it does not manage partially completed multi-allocation requests.

**Protocol for requesting subsystems:**
1. Before making multiple allocation requests, a subsystem should check that the total required memory is within its step budget or domain budget.
2. If a subsequent allocation request fails after previous requests succeeded, the subsystem must roll back the successfully allocated memory.
3. The subsystem initiates the rollback by releasing each successful allocation through the Memory Manager.
4. The subsystem logs the partial failure to the decision log.
5. The subsystem retries the operation with a reduced allocation pattern.

**Memory Manager support:** The Memory Manager provides a rollback service: a subsystem may submit a list of allocation identifiers to release, and the Memory Manager releases them atomically. If any release fails, the rollback is considered partially failed and the remaining allocations are flagged for investigation.

### 9.3 Memory Leak Detection

A memory leak occurs when memory is allocated but never freed, and the allocation is no longer referenced by any subsystem. The Memory Manager detects leaks through a cross-check between allocated and freed memory.

**Detection mechanism:**
1. The Memory Manager maintains a complete allocation inventory in `memory_allocation`. Every allocation has a creation timestamp, an owning subsystem, and a lifecycle stage.
2. During each observation cycle, the Memory Manager scans the inventory for allocations that have been in the Active stage for longer than the maximum expected operation duration (configurable per operation type, default: 10 minutes for a pipeline step).
3. For each such allocation, the Memory Manager queries the owning subsystem to confirm that the allocation is still in use.
4. If the subsystem does not respond within 1 observation cycle (500 ms), or if the subsystem confirms the allocation is no longer needed, the allocation is flagged as a suspected leak.

**Leak confirmation:**
1. A flagged allocation is observed for 3 additional cycles (approximately 3 seconds).
2. If the allocation remains Active and the owning subsystem does not confirm its use, the leak is confirmed.
3. The Memory Manager logs the leak to the decision log with the allocation identifier, size, owning subsystem, and duration.
4. The Memory Manager publishes a `FailureDetected` event with `{source: Memory Manager, type: MEMORY_LEAK, severity: RECOVERABLE}`.

**Leak recovery:**
1. The Recovery Manager receives the event and reads the allocation details.
2. The Recovery Manager contacts the owning subsystem (through the Event Bus) and requests that it release the leaked allocation.
3. If the subsystem releases the allocation, the leak is resolved and logged.
4. If the subsystem does not release the allocation within 5 seconds, the Recovery Manager may force-release the allocation and restart the subsystem's OEDEO cycle.

### 9.4 Recovery from Memory Exhaustion

Recovery from memory exhaustion follows the EXHAUSTED pressure protocol, which is the most structured recovery path in the memory model.

**Preconditions for recovery:**
- An emergency checkpoint exists (created during the EXHAUSTED pressure response).
- The Recovery Manager has assessed the condition and determined that recovery is possible.

**Recovery procedure:**
1. The Recovery Manager reads the emergency checkpoint index to identify the most recent valid checkpoint.
2. The Recovery Manager verifies the checkpoint's integrity checksum.
3. The Recovery Manager restores the checkpoint to the State Repository, overwriting current execution state but preserving user state.
4. The Recovery Manager updates the `memory_allocation` budget to 70% of the original budget (a 30% reduction from the session's initial allocation).
5. The Recovery Manager requests the Capability Model to recalculate all dependent budgets (pipeline budget, step budgets, domain budgets) based on the new ceiling.
6. The Recovery Manager publishes a `RecoveryCompleted` event with the reduced budget parameters.
7. The Execution Engine transitions to READY state and resumes execution.
8. The Runtime Explanation Generator produces an explanation of the memory exhaustion event and the recovery actions taken.

**If recovery fails** (e.g., checkpoint is corrupted, budget reduction is insufficient):
1. The Recovery Manager escalates to the FATAL path.
2. The Recovery Manager preserves the current execution state as a diagnostic snapshot.
3. The Recovery Manager notifies the user through the Workspace Manager.
4. The user is presented with options: reduce goal scope, close other applications to free system memory, or terminate the session.

---

## 10. Relationship with Runtime Documents

The memory model does not exist in isolation. It is one of several runtime specifications that together define the complete behavior of the Autonomous Learning Runtime. This section documents the relationships between the memory model and each related runtime document.

### RESOURCE_MODEL.md

The Resource Model defines the overall resource framework for the ALR system — how CPU, memory, storage, and network resources are discovered, budgeted, observed, and adapted. The memory model is a specialization of the Resource Model for the memory resource dimension. The budget calculation methodology (Section 3) follows the Resource Model's general budgeting framework. The pressure detection system (Section 4) is an instance of the Resource Model's threshold-based monitoring pattern. The memory model defines memory-specific details — lifecycle stages, isolation domains, cache interactions — that are outside the scope of the general Resource Model.

### CAPABILITY_MODEL.md

The Capability Model interprets raw hardware data into actionable budgets and thresholds. The memory model depends on the Capability Model for four inputs: total usable memory, reserved memory baselines, the allocation ratio, and degradation thresholds. When the Capability Model updates these values (in response to hardware changes or resource observation), the Memory Manager recalculates all derived budgets. The memory model also feeds back into the Capability Model: sustained memory pressure at a given level may trigger a Capability Model recalculation that reduces the allocation ratio or adjusts thresholds.

### RUNTIME_KERNEL.md

The Runtime Kernel is the central coordinator of all runtime behavior. The memory model operates within the kernel's coordination framework. The Memory Manager (RT-07) is one of the ten runtime subsystems that the kernel governs. The memory model defines the Memory Manager's domain-specific behavior — allocation, reclamation, pressure response, isolation — while the kernel defines the coordination mechanisms (State Repository, Event Bus, OEDEO cycles) through which the Memory Manager interacts with other subsystems.

### OEDEO_RUNTIME.md

The OEDEO Runtime specification defines the Observe-Evaluate-Decide-Execute-Observe Again cycle that governs all runtime actions. The memory model is implemented through OEDEO cycles executed by the Memory Manager:

- **Observe:** Read `memory_metrics` from the State Repository, read pending allocation requests from `memory_allocation`.
- **Evaluate:** Compare current usage against budget thresholds, assess pressure level, evaluate reclamation opportunities.
- **Decide:** Select allocations to grant, determine reclamation targets, decide whether to escalate pressure level.
- **Execute:** Write allocation grants to `memory_allocation`, initiate reclamation, publish `ResourcePressure` events if thresholds are crossed.
- **Observe Again:** Read `memory_metrics` to verify that actions had the intended effect.

The OEDEO specification defines the cycle timing (Memory Manager: 1 Hz default, 2 Hz under pressure), the phase boundaries, and the failure behaviors that the memory model operates within.

### STATE_MACHINE.md

The State Machine specification defines the Memory Manager's state machine (MM_MONITORING, MM_ALLOCATING, MM_RECLAIMING, MM_PRESSURE). The memory model defines the conditions that trigger state transitions within this machine. For example, the transition from MM_MONITORING to MM_PRESSURE occurs when memory usage crosses the WARNING threshold (75% of budget). The transition from MM_RECLAIMING to MM_ALLOCATING occurs when sufficient memory has been reclaimed to satisfy a pending allocation request.

### CHECKPOINT_MODEL.md

The Checkpoint Model defines how checkpoints are created, stored, verified, and restored. The memory model interacts with the checkpoint model in three ways:

1. **Checkpoint Write Cache:** The memory model allocates a dedicated cache for checkpoint write operations (Section 6.1).
2. **Emergency checkpointing:** Under EXHAUSTED pressure, the memory model triggers an emergency checkpoint before suspending execution (Section 9.4).
3. **Post-recovery budget:** After checkpoint restoration, the memory model applies a reduced budget to prevent recurrence of the exhaustion condition.

### RECOVERY_MODEL.md

The Recovery Model defines the formal recovery protocol for all runtime failures. The memory model contributes three failure types to the recovery protocol: OUT_OF_MEMORY (Section 9.1), MEMORY_LEAK (Section 9.2), and BUDGET_EXCEEDED (Section 3.6). The Recovery Model defines the general recovery assessment and execution framework; the memory model defines the memory-specific recovery procedures that execute within that framework.

### RUNTIME_INVARIANTS.md

The Runtime Invariants document defines the immutable rules that all runtime behavior must obey. The memory model is directly governed by several invariants:

- **INV-RS-001 (Resource Observation Never Allocates Resources):** Implemented by Guarantee 1 in the memory model.
- **INV-RS-002 (Degradation Never Exceeds Pre-Defined Levels):** Implemented by the degradation path in Section 5.
- **INV-RS-003 (Degradation Never Changes the Selected Strategy):** Enforced by the Memory Manager's degradation coordination with the Execution Engine.
- **INV-RS-004 (Resource Pressure Events Are Observational, Not Prescriptive):** Implemented by the pressure event design in Section 4.

### STATE_FLOW.md

The State Flow specification defines the `memory_metrics` (ephemeral, hardware layer) and `memory_allocation` (session, runtime layer) state categories. The memory model defines the structure, content, and update frequency of these categories:

- **`memory_metrics`:** Contains current RAM usage, swap usage, memory pressure status, and largest contiguous block. Updated by the Memory Monitor at 2 Hz. Ephemeral with a 30-second rolling window.
- **`memory_allocation`:** Contains the pipeline budget, domain budgets, current allocations by domain, allocation inventory, and pressure level. Written by the Memory Manager. Session-scoped with checkpoint persistence.

The memory model also defines the read-write access patterns: the Memory Monitor is the sole writer of `memory_metrics`; the Memory Manager is the sole writer of `memory_allocation`; all subsystems may read both categories.

---

## Appendix A: Memory Budget Calculation Reference

The following table summarizes the memory budget calculation for a reference system with 8 GB total RAM.

| Step | Calculation | Value |
|---|---|---|
| Total physical RAM | Hardware discovery | 8,192 MB |
| OS overhead (estimated) | Capability Model calculation | 1,024 MB |
| ALR safety margin | 10% of remaining | 717 MB |
| Usable total | 8,192 - 1,024 - 717 | 6,451 MB |
| Runtime reservation | Kernel + State Repository + Event Bus + subsystems | 512 MB |
| Available budget | 6,451 - 512 | 5,939 MB |
| Allocation ratio | Default (0.75) | 0.75 |
| Pipeline budget | 5,939 × 0.75 | 4,454 MB |
| Visualization domain | 15% of available (5,939 × 0.15) | 891 MB |
| Explanation domain | 10% of available (5,939 × 0.10) | 594 MB |
| Operational headroom | 5,939 - 4,454 - 891 - 594 | 0 MB (absorbed into pipeline) |

*Note: Actual values vary by system configuration, operating system, and runtime conditions. The Capability Model performs the definitive calculation at session initialization.*

---

## Appendix B: Pressure Level Summary

| Level | Usage Range | Trigger Latency | Primary Response | Events |
|---|---|---|---|---|
| NORMAL | < 60% | N/A | None | None |
| MONITOR | 60–75% | ≤ 1 s | Increased observation frequency | None |
| WARNING | 75–85% | ≤ 2 s | Reclamation, cache reduction, degradation begins | `ResourcePressure` (warning) |
| CRITICAL | 85–95% | ≤ 2 s | Full reclamation, active degradation, scheduler pause | `ResourcePressure` (critical), `CapabilityUpdated` |
| EXHAUSTED | > 95% | Immediate | Execution suspension, emergency checkpoint, recovery | `ResourcePressure` (exhausted), `FailureDetected` |

---

*End of MEMORY_MODEL.md — ALR Blueprint v1.0*
