# Runtime Blueprint — RUNTIME_KERNEL.md

| Attribute | Value |
|---|---|
| **Document ID** | ALR-RT-BL-001 |
| **Revision** | v1.0 |
| **Status** | APPROVED |
| **Frozen By** | System Blueprint SBRC v1.0 |
| **Architecture Layer** | Runtime (RT-01 through RT-10) |
| **Governing Paradigm** | OEDEO (Observe → Evaluate → Decide → Execute → Observe Again) |
| **Writing Style** | Professional Runtime Specification |

---

## 1. Purpose

The Runtime Kernel is the central coordinator of all runtime behavior within the Autonomous Learning Runtime (ALR). It exists to provide a deterministic, observable, explainable, auditable, and traceable execution substrate upon which all runtime subsystems operate. The kernel is not an application, not a framework, and not an operating system in the traditional sense. It is a specification-level abstraction that governs the interaction, lifecycle, and integrity of the ten runtime subsystems defined in the SAS v1.0 architecture: Pipeline Planner (RT-01), Scheduler (RT-02), Resource Observer (RT-03), Execution Engine (RT-04), Checkpoint System (RT-05), Recovery Manager (RT-06), Memory Manager (RT-07), Visualization Manager (RT-08), Runtime Experience Generator (RT-09), and Chart Narrative Generator (RT-10).

The kernel exists because runtime behavior in an autonomous learning system cannot be left to ad-hoc coordination. Without a central kernel, subsystems would inevitably develop implicit dependencies, direct call chains, and hidden state-sharing arrangements that violate the architectural principle of observable determinism. Such arrangements would render the system's behavior non-explainable, untraceable, and ultimately unverifiable. The kernel prevents this by enforcing a single coordination model — the OEDEO loop — and by providing a minimal set of coordination services that all subsystems must use for any cross-subsystem interaction.

The kernel is the guarantor of runtime integrity. It does not perform learning, does not execute pipelines, does not generate visualizations, and does not manage knowledge. It coordinates the conditions under which those activities occur. It is the architectural boundary between the chaotic potential of autonomous behavior and the disciplined reality of a verifiable system. Every runtime action, from the smallest state transition to the most complex pipeline execution, occurs under the kernel's coordination regime.

The kernel is also the system's structural defense against non-determinism. Because the ALR is intended to operate in contexts where its behavior must be auditable and repeatable, the kernel enforces a strict discipline: given identical inputs and identical prior state, every runtime action must produce identical outcomes. This determinism is not a performance optimization; it is a correctness criterion. The kernel exists to make that criterion enforceable.

Finally, the kernel exists to encapsulate complexity. The ten runtime subsystems each have specialized responsibilities, but their interactions — the state handoffs, the event flows, the lifecycle transitions — constitute a complexity that, if distributed, would become unmanageable. The kernel centralizes the coordination logic while leaving the domain-specific execution to the subsystems. This separation of concerns is the foundational design decision of the ALR runtime layer.

---

## 2. Runtime Boundaries

The Runtime Kernel operates within the Runtime Layer (RT-01 through RT-10) of the four-layer SAS v1.0 architecture. Its boundaries are defined by what belongs to the runtime layer and what belongs to adjacent layers. These boundaries are strict, enforced by the kernel, and must not be violated by any subsystem or external agent.

### 2.1 What Belongs to the Runtime Layer

The runtime layer owns all behavior related to the execution, coordination, observation, and completion of learning pipelines and their supporting activities. Specifically, the runtime layer is responsible for:

- **Pipeline orchestration**: Planning the sequence of operations in a learning pipeline, scheduling those operations, executing them, and handling their completion or failure.
- **Resource observation**: Monitoring the computational and memory resources available to the runtime, detecting anomalies, and reporting resource state to the kernel.
- **Execution integrity**: Ensuring that every pipeline operation runs to completion or produces a deterministically recoverable failure, and that no operation produces undefined or unreported outcomes.
- **State persistence**: Creating consistent checkpoints of runtime state at architecturally defined intervals, and recovering from those checkpoints when necessary.
- **Memory management**: Tracking memory allocation, detecting leaks or exhaustion, and coordinating with the scheduler to prevent resource deadlock.
- **Visualization and explanation**: Generating visual representations and narrative explanations of runtime activity, pipeline results, and system state, without mutating the state being observed.

The runtime layer also owns the State Repository and Event Bus, which are the two communication mechanisms through which all runtime coordination occurs. The kernel manages these mechanisms, but the data flowing through them belongs to the subsystems that produce and consume it.

### 2.2 What Belongs to the Knowledge Layer

The Knowledge Layer owns all persistent, structured knowledge about the learning domain, the pipeline library, the configuration catalog, and the historical record of runtime activity. The runtime layer may read from the knowledge layer, but it must never write to it directly. The following belong exclusively to the knowledge layer:

- **Domain models**: Representations of the learning domain, including feature definitions, label spaces, evaluation metrics, and domain constraints.
- **Pipeline definitions**: The static, versioned specifications of pipelines that the runtime layer instantiates and executes.
- **Configuration catalogs**: The set of valid configurations for pipeline operations, resource limits, checkpoint policies, and other runtime parameters.
- **Historical execution records**: The persistent log of completed pipeline executions, including their inputs, outputs, parameters, resource consumption, and outcomes.
- **Learned artifacts**: Models, parameters, embeddings, and any other artifacts produced by learning operations.

The runtime layer interacts with the knowledge layer through observation: the runtime reads configuration, pipeline definitions, and domain models from the knowledge layer, and writes execution records and learned artifacts to it. However, the runtime layer never initiates knowledge-layer operations. Knowledge layer operations are triggered by the runtime layer through the kernel, which ensures that all such triggers are observable and traceable.

### 2.3 What Belongs to the User Layer

The User Layer owns all behavior related to human interaction with the ALR system. The runtime layer does not directly interact with users. Instead, it exposes state through the Visualization Manager (RT-08), the Runtime Experience Generator (RT-09), and the Chart Narrative Generator (RT-10), which the user layer consumes. The following belong exclusively to the user layer:

- **User interface**: Any graphical, textual, or interactive surface through which a human operator views or controls the system.
- **User authentication and authorization**: The mechanisms that determine which users may observe which runtime state or trigger which runtime actions.
- **User-initiated commands**: Requests to start, stop, pause, or reconfigure pipeline executions, which are translated by the user layer into events on the Event Bus.
- **User preferences**: Display preferences, notification settings, dashboard configurations, and other user-specific settings that do not affect runtime determinism.

The runtime layer never reaches into the user layer. The user layer reads runtime state through the visualization and narrative subsystems, and it sends commands to the runtime layer through the Event Bus. The kernel ensures that all user-originated events are validated, logged, and processed deterministically.

### 2.4 What Belongs to the Hardware Layer

The Hardware Layer owns all physical and virtual computational resources. The runtime layer does not directly address hardware. Instead, the Resource Observer (RT-03) monitors hardware through the observation interface, and the Memory Manager (RT-07) coordinates memory usage through the same observation and governance mechanisms. The following belong exclusively to the hardware layer:

- **Computational processors**: CPUs, GPUs, TPUs, or any other processing units used for computation.
- **Memory**: Physical and virtual memory, including RAM, VRAM, and any other volatile storage.
- **Storage**: Persistent storage devices and filesystems.
- **Network**: Network interfaces, bandwidth, and connectivity.
- **Power**: Power supply and thermal management.

The runtime layer observes hardware state through the Resource Observer, which feeds observations into the State Repository. The kernel then uses these observations to inform scheduling and execution decisions. However, the kernel never directly controls hardware. Hardware control is mediated through the operating system or hypervisor, which is outside the ALR architecture.

### 2.5 Boundary Enforcement

The kernel enforces runtime boundaries through three mechanisms:

1. **State Repository access control**: Every state category in the State Repository has a single primary writer and a well-defined set of readers. The kernel ensures that no subsystem writes to a state category it does not own, and that no subsystem reads a state category it is not authorized to observe.

2. **Event Bus routing**: All cross-subsystem communication must pass through the Event Bus. Direct calls between subsystems are prohibited. The kernel routes events to only those subscribers that are authorized to receive them.

3. **Observation-only constraint**: No subsystem may mutate the state of another subsystem. All state mutations are performed by the owning subsystem, triggered by events it receives from the Event Bus. Observations of another subsystem's state are read-only and are conducted through the State Repository.

---

## 3. Kernel Responsibilities

The Runtime Kernel bears ten distinct responsibilities. Each responsibility is a behavioral commitment that the kernel makes to every subsystem and to every adjacent layer. These responsibilities are not delegable; they are intrinsic to the kernel's role as the central runtime coordinator.

### 3.1 State Coordination

The kernel coordinates access to and consistency of the State Repository. The State Repository is the single source of truth for all runtime state, and the kernel ensures that every state transition is atomic from the perspective of any observer. When a subsystem writes to its owned state category, the kernel guarantees that the write completes before any other subsystem reads that state. When a subsystem reads a state category, it receives the most recent committed value. The kernel never caches state values across observation cycles; every read reflects the current committed state.

State coordination also includes conflict detection. If two subsystems attempt to write to the same state category — a violation of the single-writer rule — the kernel detects this condition, logs it as a critical integrity event, and halts the offending subsystem until the condition is resolved. The kernel does not attempt to merge conflicting writes; the single-writer rule makes conflicts impossible under correct operation.

### 3.2 Event Routing

The kernel operates the Event Bus, which is the sole communication channel between subsystems. Every event published to the Event Bus is validated by the kernel for structural correctness and routing authorization. The kernel then delivers each event to every subscriber that has registered interest in that event type, subject to at-most-once delivery semantics.

Event routing includes event persistence semantics. Some events are transient — they exist only as messages and are lost if not delivered before a crash. Other events are persistent — they are recorded in the State Repository before delivery and survive kernel restarts. The kernel determines the persistence class of each event type based on its role in runtime integrity. Events that trigger state transitions, checkpoint operations, or recovery actions are always persistent. Events that carry observational data, metrics, or status updates may be transient, at the discretion of the kernel's event classification policy.

### 3.3 Lifecycle Management

The kernel manages the lifecycle of the runtime layer as a whole and of each individual subsystem. Lifecycle management covers the transition between the following states: Initializing, Operational, Suspended, Recovering, and Shutdown. The kernel owns the global phase variable that records the current lifecycle state of the runtime, and it coordinates the entry and exit conditions for each phase transition.

For individual subsystems, the kernel manages registration and deregistration. When a subsystem initializes, it registers with the kernel and declares its state categories, event subscriptions, and resource requirements. When a subsystem shuts down, it deregisters and relinquishes its state categories and subscriptions. The kernel ensures that no subsystem operates without registration and that no subsystem's state remains in the State Repository after deregistration.

### 3.4 Resource Governance

The kernel aggregates resource observations from the Resource Observer (RT-03) and uses them to inform resource governance decisions. Resource governance includes:

- **Allocation limits**: The kernel maintains a global view of resource allocation across all subsystems. If a subsystem requests resources beyond its allocation, the kernel denies the request and logs the denial.

- **Contention resolution**: When multiple subsystems require the same limited resource — such as a GPU or a memory region — the kernel resolves contention based on priority, fairness, and the current global phase. Contention resolution follows a deterministic policy that is observable and auditable.

- **Degradation detection**: When resource availability falls below operational thresholds, the kernel detects the degradation and initiates the appropriate escalation procedure. Degradation escalation may include reducing allocation limits, pausing non-critical subsystems, or entering a recovery phase.

- **Deadlock prevention**: The kernel monitors resource acquisition patterns across subsystems. If a circular wait condition is detected or predicted, the kernel intervenes by preempting one of the involved subsystems according to a deterministic preemption policy.

### 3.5 Execution Integrity

The kernel is the ultimate guarantor of execution integrity for every pipeline operation executed by the Execution Engine (RT-04). Execution integrity means that every operation that begins execution reaches a well-defined terminal state — Completed, Failed, or Cancelled — and that no operation remains in an ambiguous or undefined state indefinitely.

The kernel enforces execution integrity through:

- **Execution monitoring**: The kernel receives execution state events from the Execution Engine and verifies that state transitions follow the allowed state machine. If an illegal transition occurs, the kernel logs the violation and halts the pipeline.

- **Timeout enforcement**: The kernel maintains timeout bounds for every pipeline operation. If an operation exceeds its timeout without reporting completion or failure, the kernel marks it as timed out and initiates recovery. Timeout bounds are deterministic and are read from the configuration catalog in the knowledge layer.

- **Cancellation coordination**: When cancellation is requested — by a user, by another subsystem, or by the kernel itself — the kernel coordinates the orderly cancellation of the affected pipeline operations. Cancellation follows a deterministic sequence: suspension, resource release, state checkpoint, and termination confirmation.

### 3.6 Recovery Coordination

The kernel coordinates all recovery operations through the Recovery Manager (RT-06). Recovery is the process of restoring runtime state to a valid prior state after a failure. The kernel determines when recovery is necessary, which checkpoint to restore, and which subsystems must participate in the recovery.

Recovery coordination includes:

- **Failure classification**: When a failure event is received, the kernel classifies it by severity. Minor failures may be handled by the affected subsystem without kernel intervention. Major failures require recovery. Critical failures require full runtime recovery from the most recent consistent checkpoint.

- **Checkpoint selection**: The kernel selects the checkpoint to restore based on the failure type, the time since the checkpoint was created, and the consistency requirements of the affected pipelines. The kernel never selects a checkpoint that violates the consistency invariants of the runtime.

- **Recovery sequencing**: The kernel sequences the recovery operations so that subsystems are restored in dependency order. No subsystem is marked as recovered until all subsystems it depends on have been restored. This sequencing is deterministic and is specified in the recovery policy.

- **Recovery verification**: After all subsystems have been restored from the selected checkpoint, the kernel verifies that the restored state satisfies all runtime invariants. If verification fails, the kernel selects an earlier checkpoint and retries.

### 3.7 Checkpoint Orchestration

The kernel orchestrates checkpoint creation through the Checkpoint System (RT-05). Checkpoints are consistent snapshots of runtime state that enable recovery after failure. The kernel determines when checkpoints are created, what state they include, and how they are verified.

Checkpoint orchestration includes:

- **Checkpoint triggering**: The kernel triggers checkpoints at architecturally defined points in the OEDEO loop. Checkpoints may also be triggered by specific events, such as the completion of a pipeline stage or the detection of a pre-failure condition.

- **Consistency coordination**: The kernel ensures that all state categories included in a checkpoint are captured at a single logical instant. This requires coordination across subsystems: the kernel signals all subsystems to pause their state mutations, waits for confirmation, then signals the Checkpoint System to capture the state.

- **Checkpoint verification**: After a checkpoint is created, the kernel verifies its integrity by comparing cryptographic hashes of the captured state with hashes computed before the checkpoint. If the hashes do not match, the checkpoint is marked as invalid and the kernel triggers a new checkpoint.

- **Checkpoint lifecycle**: The kernel manages the lifecycle of each checkpoint: pending, active, verified, superseded, or retired. Retired checkpoints — those that have been superseded by newer checkpoints or that fall outside the retention window — are released for garbage collection.

### 3.8 Visualization Synchronization

The kernel ensures that visualization activities conducted by the Visualization Manager (RT-08) are synchronized with the state they represent. The kernel guarantees that every visualization reflects a committed, consistent runtime state and that no visualization is generated while the state is being mutated.

Visualization synchronization includes:

- **Read isolation**: The kernel ensures that the Visualization Manager reads state from the State Repository only when no mutations are in progress. This provides snapshot isolation: every visualization sees a consistent, point-in-time view of the runtime.

- **Timestamp correlation**: Every visualization is annotated with the timestamp of the state it represents. This enables observers — human or automated — to correlate visualizations with event logs, checkpoints, and other traces.

- **Non-mutation guarantee**: The kernel enforces the invariant that visualization never mutates runtime state. The Visualization Manager is granted read-only access to the State Repository, and the kernel monitors for any write attempts.

### 3.9 Explanation Synchronization

The kernel ensures that narrative explanations generated by the Runtime Experience Generator (RT-09) and the Chart Narrative Generator (RT-10) are synchronized with the runtime state they describe. Explanation synchronization follows the same principles as visualization synchronization: read isolation, timestamp correlation, and non-mutation.

Additionally, the kernel coordinates the relationship between explanation and visualization. When a chart is generated by the Chart Narrative Generator, the kernel ensures that the corresponding narrative explanation references the same runtime state and the same timestamp. This ensures that explanations and visualizations are mutually consistent and that they form an auditable record of runtime behavior.

### 3.10 Determinism Enforcement

The kernel is the final arbiter of determinism within the runtime layer. Every kernel decision — every event route, every state coordination action, every lifecycle transition — must be deterministic given identical inputs and identical prior state. The kernel enforces determinism through:

- **Deterministic scheduling**: When the kernel must choose between multiple valid actions — such as which of two ready pipelines to schedule — it uses a deterministic policy that depends only on observable, recorded state. No random or pseudo-random choices are made. If randomness is required for a pipeline operation, it is provided by the pipeline itself through a seeded random number generator that is part of the pipeline's configuration and is recorded in the execution log.

- **Deterministic event ordering**: The kernel delivers events in a deterministic order. When two events are published simultaneously, the kernel orders them by their publisher's registration order, which is itself deterministic. No event is delivered before all events with a higher deterministic priority are delivered.

- **Deterministic failure handling**: When a failure occurs, the kernel's response is determined entirely by the failure type, the current state, and the recovery policy. There is no discretionary behavior in failure handling. Two identical failures in identical states produce identical recovery actions.

- **Deterministic lifecycle transitions**: All lifecycle transitions are governed by deterministic conditions. The kernel does not transition between phases unless the transition conditions — which are observable and recorded — are satisfied. There is no time-based or heuristic transition logic.

---

## 4. Kernel Guarantees

The Runtime Kernel provides ten guarantees to all subsystems and adjacent layers. These guarantees are invariants that the kernel maintains at all times while the runtime is operational. They are not aspirational; they are enforceable and auditable.

### 4.1 Exactly One Execution State at Any Time

The kernel guarantees that the runtime layer exists in exactly one execution state at any given time. This state is recorded in the global phase variable, which is owned by the kernel and written only during lifecycle transitions. There is no intermediate, ambiguous, or superposition state. At any instant, the runtime is either Initializing, Operational, Suspended, Recovering, or Shutdown. Each subsystem may have its own finer-grained state, but the global phase is singular and unambiguous.

### 4.2 No Direct Subsystem-to-Subsystem Calls

The kernel guarantees that no runtime subsystem ever calls another subsystem directly. All cross-subsystem communication passes through the Event Bus, and all cross-subsystem data access passes through the State Repository. The kernel enforces this guarantee by monitoring the registration and authorization records of every subsystem. If a subsystem attempts a direct call — which would be a violation of the architecture — the kernel detects it and terminates the operation.

### 4.3 State Transitions Are Atomic from Observer Perspective

The kernel guarantees that every state transition in the State Repository appears atomic to any observer. When a subsystem writes a new value to its state category, the old value is replaced instantaneously from the perspective of any reader. There is no window during which a reader can observe a partial or inconsistent state. This guarantee holds for single-value updates and for multi-value updates that are coordinated by the kernel as part of a single OEDEO cycle.

### 4.4 Events Are Delivered At-Most-Once

The kernel guarantees that every event published to the Event Bus is delivered to each subscriber no more than once. If an event is lost due to a failure before delivery, it is not retransmitted. Subscribers that require guaranteed delivery must use persistent events, which are written to the State Repository before publication and can be re-read after recovery. The at-most-once guarantee applies to transient events; persistent events are recorded in the State Repository and survive failures, but the delivery of the notification itself is still at-most-once.

### 4.5 Checkpoints Are Consistent and Atomic

The kernel guarantees that every checkpoint captured by the Checkpoint System represents a consistent state of the runtime layer and that the checkpoint is written atomically. A consistent checkpoint is one in which all included state categories reflect a single logical instant. An atomic checkpoint is one that is either fully written and verified, or not written at all. There is no partially written checkpoint and no inconsistent checkpoint.

### 4.6 Recovery Restores a Valid Prior Runtime State

The kernel guarantees that every recovery operation restores the runtime layer to a state that is valid according to all runtime invariants. Recovery never produces a state that has not existed before. The restored state is a state that was captured by a prior checkpoint, and the kernel verifies that all invariants hold before declaring the recovery complete. If the most recent checkpoint fails invariant verification, the kernel falls back to an earlier checkpoint. Recovery never creates a new state; it only restores a previous one.

### 4.7 Visualization Never Mutates Runtime State

The kernel guarantees that no visualization activity conducted by the Visualization Manager, the Runtime Experience Generator, or the Chart Narrative Generator ever mutates runtime state. These subsystems are granted read-only access to the State Repository, and the kernel monitors all write operations. If a visualization subsystem attempts to write to the State Repository, the kernel blocks the write and logs the violation. This guarantee is absolute and is not conditional on the correctness of any visualization subsystem.

### 4.8 Knowledge Layer Never Executes Runtime Tasks

The kernel guarantees that no knowledge-layer subsystem ever executes a runtime task. The knowledge layer is a passive provider of data and persistent storage. It does not schedule, execute, monitor, or coordinate any runtime activity. Any interaction between the knowledge layer and the runtime layer is initiated by the runtime layer and coordinated by the kernel. The knowledge layer never initiates interactions with the runtime layer.

### 4.9 Every Runtime Action Follows OEDEO

The kernel guarantees that every action taken by any runtime subsystem follows the OEDEO loop: Observe, Evaluate, Decide, Execute, Observe Again. No subsystem performs an action outside this cycle. The Observe phase ensures that the subsystem is aware of the current state. The Evaluate phase ensures that the action is justified by the observed state. The Decide phase ensures that the action is chosen deterministically. The Execute phase performs the action. The Observe Again phase confirms that the action had the expected effect. If any phase is missing, the kernel detects the omission and logs the violation.

### 4.10 All Runtime Behavior Is Deterministic Given Identical Inputs and State

The kernel guarantees that all runtime behavior is deterministic. Given identical inputs, identical initial state, and identical configuration, the runtime produces identical outcomes across every execution. This guarantee covers pipeline execution order, resource allocation decisions, failure responses, checkpoint timing, event delivery order, lifecycle transitions, and every other runtime behavior. Non-determinism is a correctness defect, and the kernel is the mechanism that detects and prevents it.

---

## 5. Kernel Services

The Runtime Kernel provides seven conceptual services that subsystems and adjacent layers use to interact with each other and with the kernel itself. These are not APIs, endpoints, or interfaces; they are behavioral abstractions that describe what the kernel offers. The concrete mechanisms for accessing these services — events, state categories, and observation channels — are specified in the SYSTEM_FLOW.md and EVENT_MODEL.md documents.

### 5.1 State Repository Coordination

The State Repository Coordination service manages access to the shared state space. Subsystems use this service to read state categories owned by other subsystems and to write their own state categories. The kernel ensures that all reads observe committed state and all writes are atomic. This service also enforces the single-writer rule: each state category has exactly one subsystem designated as its primary writer, and the kernel rejects writes from any other subsystem.

The State Repository Coordination service also provides state subscription: a subsystem can register interest in a state category and receive notifications when that category is updated. State subscriptions are distinct from event subscriptions; they notify the subscriber of state changes, not of events. The kernel delivers state change notifications as part of the Observe phase of the OEDEO loop.

### 5.2 Event Bus Routing

The Event Bus Routing service manages the publication and delivery of events. Subsystems use this service to publish events when they have information to share and to subscribe to events when they need to react to information from other subsystems. The kernel routes each event to all registered subscribers, subject to at-most-once delivery semantics and authorization constraints.

The Event Bus Routing service also provides event persistence classification. When a subsystem publishes an event, it may request persistent delivery, in which case the event is recorded in the State Repository before being routed. Persistent events survive kernel restarts and are available for replay after recovery. The kernel determines whether a requested persistence class is appropriate for the event type and the current runtime phase.

### 5.3 Phase Transition Coordination

The Phase Transition Coordination service manages transitions between the runtime layer's global phases: Initializing, Operational, Suspended, Recovering, and Shutdown. Subsystems use this service to request phase transitions — for example, a subsystem may request a transition to Suspended when it detects a resource shortage. The kernel evaluates the request against the current phase, the requesting subsystem's authorization, and the transition conditions defined in the lifecycle policy.

The Phase Transition Coordination service also notifies all subsystems of impending and completed phase transitions. Every subsystem receives a notification before a transition begins and after it completes. This allows subsystems to prepare for the transition — for example, by flushing buffers, completing in-flight operations, or releasing resources — and to confirm that they are ready for the new phase.

### 5.4 Resource Observation Aggregation

The Resource Observation Aggregation service collects resource observations from the Resource Observer (RT-03) and makes them available to other subsystems through the State Repository. This service does not perform resource allocation; it only provides the data that the Scheduler (RT-02), Memory Manager (RT-07), and kernel use for allocation decisions.

The Resource Observation Aggregation service also computes derived resource metrics: utilization ratios, trend vectors, anomaly scores, and saturation indicators. These derived metrics are stored in the State Repository alongside the raw observations. The kernel uses derived metrics for degradation detection and escalation decisions.

### 5.5 Degradation Escalation

The Degradation Escalation service manages the runtime layer's response to resource degradation and other operational anomalies. When the Resource Observation Aggregation service detects a degradation condition — such as memory pressure exceeding a threshold or GPU temperature approaching a critical limit — the Degradation Escalation service determines the appropriate response.

Degradation responses follow an escalation ladder. Level 1 responses are notification-only: the degradation is logged and reported, but no action is taken. Level 2 responses are adaptive: the kernel reduces allocation limits or adjusts scheduling priorities. Level 3 responses are protective: the kernel suspends non-critical subsystems or pipelines. Level 4 responses are recovery-oriented: the kernel initiates a controlled shutdown and recovery from the most recent checkpoint. The escalation level is determined deterministically based on the degradation type, severity, duration, and trend.

### 5.6 Checkpoint Lifecycle Management

The Checkpoint Lifecycle Management service oversees the creation, verification, retention, and retirement of checkpoints. Subsystems use this service to be notified of checkpoint events and to provide checkpoint data for their owned state categories. The kernel uses this service to trigger checkpoints at architecturally defined points in the OEDEO loop and to select checkpoints for recovery.

Checkpoint Lifecycle Management also enforces the retention policy. Older checkpoints that fall outside the retention window are marked for retirement and eventual garbage collection. The retention policy is deterministic and is read from the configuration catalog in the knowledge layer. The kernel never retains checkpoints beyond the retention window, and it never deletes checkpoints within the retention window.

### 5.7 Recovery Orchestration

The Recovery Orchestration service manages the end-to-end recovery process. When a failure is detected and classified, this service selects the recovery checkpoint, sequences the subsystem restorations, verifies the restored state, and transitions the runtime back to the Operational phase.

Recovery Orchestration also manages partial recovery: when only a subset of subsystems is affected by a failure, the kernel may perform a partial recovery that restores only the affected subsystems while leaving the rest of the runtime operational. Partial recovery requires that the affected subsystems can be restored independently without violating the consistency of the unaffected subsystems. The kernel determines partial recovery feasibility based on the dependency graph of the runtime subsystems.

---

## 6. Kernel Lifecycle

The Runtime Kernel itself has a lifecycle, separate from the lifecycle of the runtime layer and the lifecycle of individual subsystems. The kernel lifecycle describes how the kernel starts, operates, and stops.

### 6.1 Kernel Initialization Sequence

The kernel initialization sequence proceeds as follows, in order, with each step completing before the next begins:

1. **Boot state establishment**: The kernel reads its boot configuration from a predefined location in the knowledge layer. The boot configuration includes the set of subsystems to initialize, their registration parameters, and the initial global phase.

2. **State Repository initialization**: The kernel allocates the State Repository structure and initializes it to the empty state. No state categories exist at this point. The State Repository is empty and consistent.

3. **Event Bus initialization**: The kernel allocates the Event Bus structure and initializes it to the idle state. No event subscriptions exist. The Event Bus is ready to accept subscriptions and publications.

4. **Subsystem registration**: The kernel iterates through the subsystem list from the boot configuration and registers each subsystem. Registration includes allocating state categories, establishing event subscriptions, and setting initial resource allocations. Registration is sequential: subsystem RT-01 is registered before RT-02, and so on.

5. **Initial checkpoint**: After all subsystems are registered, the kernel triggers the creation of the initial checkpoint. This checkpoint represents the state of the runtime immediately after initialization, before any pipeline activity has occurred.

6. **Phase transition to Operational**: The kernel transitions the global phase from Initializing to Operational. All subsystems receive the phase transition notification and begin their operational activity.

The initialization sequence is deterministic and observable. Every step produces events that are recorded in the State Repository and can be audited.

### 6.2 Operational Phase (Steady-State OEDEO Loop)

During the Operational phase, the kernel operates the runtime layer through continuous OEDEO cycles. Each OEDEO cycle proceeds as follows:

1. **Observe**: The kernel reads the current state of all state categories in the State Repository. This includes subsystem states, pipeline states, resource observations, and any pending events. The kernel does not interpret the state; it only observes it.

2. **Evaluate**: The kernel evaluates the observed state against the runtime invariants and the current global phase. If any invariant is violated, the kernel determines the appropriate response. If the global phase should change — for example, because a suspension condition is met — the kernel evaluates that as well.

3. **Decide**: Based on the evaluation, the kernel decides on actions. Decisions include routing pending events, triggering checkpoints, initiating phase transitions, and escalating degradation. Every decision is deterministic and is recorded in the decision log.

4. **Execute**: The kernel executes its decisions. Events are routed, checkpoints are triggered, phase transitions are initiated, and degradation escalations are performed. Subsystems receive the outputs of the kernel's decisions as events or state updates.

5. **Observe Again**: The kernel observes the state again to confirm that the executed decisions had the expected effects. If the effects are not as expected — for example, if a routed event did not produce the expected state change — the kernel logs the anomaly and may initiate a recovery.

The OEDEO cycle runs continuously while the runtime is Operational. The cycle frequency is determined by the kernel's observation interval, which is read from the configuration catalog and is deterministic.

### 6.3 Kernel Suspension (System Idle)

When the runtime layer has no active pipelines and no pending work, the kernel may transition to the Suspended phase. Suspension is not a shutdown; it is a power-conserving idle state from which the runtime can resume quickly.

The suspension sequence proceeds as follows:

1. **Idle detection**: The kernel detects that no pipelines are active, no events are pending, and no recovery operations are in progress. Idle detection is deterministic: the kernel checks the pipeline state and event queue state at the end of each OEDEO cycle.

2. **Pre-suspension checkpoint**: The kernel triggers a checkpoint to capture the idle state. This checkpoint serves as the recovery point if the runtime needs to resume from a failure during suspension.

3. **Suspension notification**: The kernel notifies all subsystems of impending suspension. Each subsystem confirms that it is ready to suspend.

4. **Phase transition to Suspended**: The kernel transitions the global phase to Suspended. All subsystems enter their suspended states, releasing non-essential resources and reducing observation activity.

5. **Kernel observation reduction**: The kernel reduces its OEDEO cycle frequency to the minimum required for suspension monitoring. During suspension, the kernel only observes the Event Bus for wake events and the Resource Observer for critical degradation.

The runtime exits suspension when a wake event is received — either from a user command, a scheduled start, or an external trigger. The kernel transitions from Suspended to Operational and resumes normal OEDEO cycling.

### 6.4 Kernel Shutdown Sequence

The kernel shutdown sequence is the orderly termination of the runtime layer. Shutdown proceeds as follows:

1. **Shutdown trigger**: The kernel receives a shutdown event. The shutdown event may come from a user command, from a system administrator, or from the kernel itself if a critical unrecoverable failure is detected.

2. **Shutdown checkpoint**: The kernel triggers a final checkpoint. This checkpoint captures the complete state of the runtime at shutdown and is stored in the knowledge layer for future reference.

3. **Pipeline termination**: The kernel instructs the Execution Engine to terminate all active pipelines. Each pipeline is terminated in its current state, and the termination is recorded in the execution log.

4. **Subsystem deregistration**: The kernel begins subsystem deregistration in reverse order: RT-10, RT-09, RT-08, RT-07, RT-06, RT-05, RT-04, RT-03, RT-02, RT-01. Each subsystem confirms deregistration and releases its state categories and event subscriptions.

5. **Event Bus shutdown**: The kernel flushes any remaining events in the Event Bus and closes the bus. No new events are accepted after the flush begins.

6. **State Repository finalization**: The kernel finalizes the State Repository, writing any remaining state changes to the persistent log in the knowledge layer.

7. **Phase transition to Shutdown**: The kernel transitions the global phase to Shutdown and records the final timestamp.

The shutdown sequence is deterministic and auditable. If the shutdown is interrupted by a failure, the kernel initiates recovery from the shutdown checkpoint.

### 6.5 Kernel Failure Behavior

The kernel itself may fail. Kernel failure is distinct from subsystem failure and is treated as a critical event. The kernel's failure behavior is defined as follows:

- **Kernel hang detection**: The kernel maintains a heartbeat state category that it updates at every OEDEO cycle. If the heartbeat stops updating, the runtime layer detects the kernel failure and initiates recovery. The heartbeat is observed by the Resource Observer (RT-03).

- **Kernel state corruption**: If the kernel detects corruption in its own state — for example, an inconsistent global phase or a corrupted registration table — it initiates an immediate recovery from the most recent checkpoint. The kernel does not attempt to repair its own state in place; it restores a known-good state.

- **Kernel event loop failure**: If the kernel's event loop encounters an unrecoverable error, the kernel logs the error, captures a diagnostic snapshot, and initiates a shutdown. The shutdown sequence is executed even in the presence of errors, unless the error prevents any further execution, in which case the kernel transitions directly to a failed state.

- **Kernel recovery after failure**: After a kernel failure, the runtime layer restarts the kernel initialization sequence from the boot state establishment step. The kernel loads the most recent consistent checkpoint and resumes operation. The reboot is observable and auditable; all events leading to the failure are preserved in the persistent log.

---

## 7. Kernel Ownership

The Runtime Kernel owns specific aspects of the runtime layer, while subsystems own their domain-specific aspects. This ownership boundary is strict and must not be crossed.

### 7.1 What the Kernel Owns

The kernel owns:

- **Global phase**: The variable that records the current lifecycle phase of the runtime layer. This is the only state category that the kernel writes directly. All other state categories are written by their owning subsystems.

- **Runtime-wide invariants**: The set of conditions that must hold for the runtime layer to be in a valid state. The kernel owns the invariant definitions, the invariant monitoring process, and the invariant violation response. The kernel may consult the configuration catalog for invariant parameters, but the invariants themselves are defined in RUNTIME_INVARIANTS.md and are owned by the kernel.

- **OEDEO cycle coordination**: The kernel owns the OEDEO cycle. It determines when each phase of the cycle begins and ends, and it coordinates the cycle across all subsystems. Subsystems participate in the OEDEO cycle but do not control it.

- **Event Bus**: The kernel owns the Event Bus structure, including the routing tables, subscription registry, and delivery queues. Subsystems publish and subscribe through the Event Bus, but the bus itself is kernel-owned.

- **State Repository structure**: The kernel owns the State Repository structure, including the access control registry, the category schema, and the consistency verification mechanisms. Subsystems own the data within their categories, but the repository itself is kernel-owned.

- **Checkpoint lifecycle policy**: The kernel owns the policy that determines when checkpoints are created, how long they are retained, and when they are retired. Subsystems participate in checkpoint creation by providing their state, but the lifecycle policy is kernel-owned.

- **Recovery policy**: The kernel owns the policy that determines how recovery is performed, which checkpoints are valid, and which sequencing rules apply. The specific recovery actions are performed by the Recovery Manager (RT-06), but the policy is kernel-owned.

- **Subsystem registration**: The kernel owns the registry of active subsystems, including their state categories, event subscriptions, and resource allocations. Subsystems register with the kernel during initialization and deregister during shutdown.

### 7.2 What Subsystems Own

Each runtime subsystem owns:

- **Its specific state categories**: Each subsystem is the primary writer of one or more state categories in the State Repository. For example, the Pipeline Planner (RT-01) owns the pipeline plan state, the Scheduler (RT-02) owns the schedule state, and so on. No other subsystem may write to these categories.

- **Its decisions**: Within the OEDEO cycle, each subsystem makes decisions in its domain. The Pipeline Planner decides the pipeline structure. The Scheduler decides the execution order. The Execution Engine decides how to execute each operation. These decisions are owned by the subsystems and are recorded in their respective state categories.

- **Its events**: Each subsystem publishes events that describe its activities, decisions, and state changes. The events belong to the publishing subsystem and are routed by the kernel. The kernel does not modify the content of events; it only routes them.

- **Its internal state**: Each subsystem may maintain internal state that is not exposed through the State Repository. This internal state is owned by the subsystem and is not accessible to other subsystems. Internal state must be recoverable from the subsystem's state categories if it is needed for correct recovery.

- **Its internal invariants**: Each subsystem may define internal invariants that govern its own behavior. These invariants must not contradict the runtime-wide invariants owned by the kernel. If a subsystem's internal invariant conflicts with a runtime-wide invariant, the runtime-wide invariant takes precedence.

### 7.3 Ownership Enforcement

The kernel enforces ownership through the State Repository access control mechanism. Every state category is tagged with the identifier of its primary writer. The kernel rejects any write to a category that does not originate from the tag's owner. Reads are permitted according to the access policy: some categories are world-readable, some are readable by a specified set of subsystems, and some are readable only by the owning subsystem.

Ownership enforcement is absolute. No subsystem may write to a category it does not own, regardless of the reason. If a subsystem needs to communicate information to another subsystem, it must publish an event, not write to the other subsystem's state category.

---

## 8. Relationship with Blueprint Documents

The Runtime Kernel specification is one document in a family of blueprint documents that collectively define the ALR architecture. Each document addresses a specific aspect of the system, and all documents are consistent with each other and with the SAS v1.0 architecture. The following relationships define how RUNTIME_KERNEL.md interacts with other blueprint documents.

### 8.1 SYSTEM_CONTEXT.md

SYSTEM_CONTEXT.md defines the overall system context, including the four architectural layers, the external actors, and the system boundaries. RUNTIME_KERNEL.md is the document that specifies the behavior of the Runtime Layer within that context. The kernel's boundaries, as defined in Section 2 of this document, are derived from the layer boundaries defined in SYSTEM_CONTEXT.md. Any change to the layer boundaries in SYSTEM_CONTEXT.md would require a corresponding change to the kernel boundaries in this document.

### 8.2 SYSTEM_FLOW.md

SYSTEM_FLOW.md defines the flow of control and data through the system during operation. RUNTIME_KERNEL.md specifies the kernel's role in coordinating that flow, particularly through the OEDEO cycle coordination service. The flow diagrams in SYSTEM_FLOW.md show the kernel as the central coordinator, with events flowing through the Event Bus and state transitions flowing through the State Repository. This document provides the behavioral specification that those diagrams illustrate.

### 8.3 SUBSYSTEM_INTERACTION.md

SUBSYSTEM_INTERACTION.md defines how subsystems interact with each other. RUNTIME_KERNEL.md specifies the kernel's role in enabling and constraining those interactions. The kernel guarantees that all interactions follow the OEDEO model, use the Event Bus, and respect the single-writer rule. SUBSYSTEM_INTERACTION.md may describe specific interaction patterns — such as how the Pipeline Planner communicates with the Scheduler — but the coordination mechanism is specified in this document.

### 8.4 STATE_FLOW.md

STATE_FLOW.md defines the flow of state through the system, including state categories, state transitions, and state lifecycles. RUNTIME_KERNEL.md specifies the kernel's role in state coordination: maintaining the State Repository, enforcing the single-writer rule, ensuring atomic transitions, and providing read isolation for observers. The state flow diagrams in STATE_FLOW.md show the state categories that each subsystem owns; this document specifies the kernel's responsibility for protecting those ownership boundaries.

### 8.5 EVENT_MODEL.md

EVENT_MODEL.md defines the event types, event structures, and event flow through the Event Bus. RUNTIME_KERNEL.md specifies the kernel's role in event routing: validating events, determining persistence classes, routing to subscribers, and enforcing at-most-once delivery. The event catalog in EVENT_MODEL.md lists the events that subsystems may publish; this document specifies how the kernel delivers those events.

### 8.6 OEDEO_RUNTIME.md

OEDEO_RUNTIME.md provides a detailed specification of the OEDEO loop as it applies to the runtime layer. RUNTIME_KERNEL.md references the OEDEO loop throughout, particularly in the kernel responsibilities and the kernel lifecycle sections. OEDEO_RUNTIME.md provides the detailed mechanics of each OEDEO phase — what observations are made, how evaluations are conducted, how decisions are reached, and how execution is confirmed. This document specifies the kernel's role as the OEDEO cycle coordinator, while OEDEO_RUNTIME.md specifies the cycle mechanics.

### 8.7 STATE_MACHINE.md

STATE_MACHINE.md defines the state machines that govern runtime behavior, including the global phase state machine and the subsystem-specific state machines. RUNTIME_KERNEL.md specifies the kernel's ownership of the global phase and its role in enforcing state machine transitions. The state machine definitions in STATE_MACHINE.md are the source of truth for allowed transitions; this document specifies the kernel's responsibility for ensuring that transitions follow those definitions.

### 8.8 RUNTIME_INVARIANTS.md

RUNTIME_INVARIANTS.md defines the set of invariants that the runtime layer must satisfy at all times. RUNTIME_KERNEL.md specifies the kernel's ownership of runtime-wide invariants and its responsibility for monitoring and enforcing them. The invariant definitions in RUNTIME_INVARIANTS.md are the source of truth; this document specifies the kernel's role in detecting violations and initiating responses. Every invariant listed in RUNTIME_INVARIANTS.md is an invariant that the kernel is responsible for maintaining.

---

## Document Version History

| Version | Date | Author | Changes |
|---|---|---|---|
| v1.0 | 2026-07-05 | ALR Architecture Team | Initial approved release — frozen per SBRC v1.0 |

---

*End of RUNTIME_KERNEL.md — Runtime Kernel Specification v1.0*
