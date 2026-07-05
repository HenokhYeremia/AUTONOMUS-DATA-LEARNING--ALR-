# CHECKPOINT MODEL
## Checkpoint Architecture for Execution State Persistence, Resume, and Recovery — Autonomous Learning Runtime v1.0

**Document classification:** Runtime Specification
**Architecture status:** FROZEN — SAS v1.0
**Blueprint status:** APPROVED — SBRC v1.0
**Runtime document series:** CHECKPOINT_MODEL.md
**Primary subsystem:** Checkpoint System (RT-05)
**Related state categories:** `checkpoint_list` (persistent), `execution_state` (session + checkpoint), `step_status` (session + checkpoint), `execution_metrics` (session + checkpoint), `runtime_explanations` (session + checkpoint), `chart_states` (session + checkpoint), `chart_narratives` (session + checkpoint)
**Consistency anchor:** RUNTIME_INVARIANTS.md — Section 2.4 (Checkpoint Invariants)

---

## 1. Purpose

Execution integrity in the Autonomous Learning Runtime depends on the ability to preserve, restore, and audit the complete state of an executing pipeline at architecturally defined moments. Without a formal checkpoint model, every interruption — whether caused by a user pause, a system failure, a hardware change, or a deliberate suspension of work — results in irreversible loss of computational progress. The checkpoint model exists to eliminate this fragility.

The checkpoint model serves six foundational purposes in the ALR architecture, each corresponding to a distinct architectural requirement that cannot be satisfied through any other mechanism.

**Execution Continuity.** Learning pipelines operate over extended durations. A single pipeline may execute for minutes, hours, or days, depending on dataset size, algorithm complexity, and hardware capability. Without checkpoints, any interruption — a user closing the application, a power loss, an operating system update — destroys all progress and forces the user to restart from the beginning. Checkpoints transform execution from a fragile, continuous process into a resilient, interruptible process where progress is preserved across boundaries. This continuity is the minimum requirement for a system that claims to respect user time and effort.

**Recovery Foundation.** When a failure occurs during execution — a numerical divergence, a memory exhaustion, a storage error — the runtime must return to a known valid state and retry the failed operation. Without checkpoints, the only valid state is the initial state, which discards all progress. Checkpoints provide the Recovery Manager with a dense set of valid prior states from which recovery can proceed with minimal progress loss. The density of checkpoints directly determines the granularity of recovery: more checkpoints mean less re-execution after recovery.

**User Autonomy.** The user of an autonomous learning system must retain control over their computational work. This includes the right to pause execution, inspect intermediate results, modify parameters, and resume from the suspension point. It includes the right to interrupt long-running work and return to it later. It includes the right to explore alternative branches of execution and return to a previous checkpoint if the exploration proves unproductive. Checkpoints are the architectural mechanism that transforms these rights from abstract aspirations into concrete guarantees. Without checkpoints, user autonomy is limited to completing or abandoning an execution — a binary choice that is inconsistent with the ALR commitment to user sovereignty.

**Deterministic Replay.** Educational integrity requires that a learner can retrace their analytical journey. Checkpoints enable deterministic replay by preserving the exact state from which each subsequent operation was executed. An educator can inspect a checkpoint to understand the precise conditions under which a particular result was produced. A learner can return to a checkpoint and explore alternative analytical paths from an identical starting state. This replay fidelity is foundational to the ALR mission as an educational platform — it transforms execution from a black box into a transparent, inspectable process.

**Partial Results Preservation.** Not all executions run to completion. A user may cancel a long-running pipeline upon discovering that the initial strategy was suboptimal. A resource constraint may force premature termination. A hardware change may make continued execution impractical. In all of these cases, the work performed up to the interruption point has value. Partial results — trained models at intermediate iteration counts, accumulated metrics, generated explanations — can inform future execution decisions. Checkpoints preserve these partial results as first-class artifacts that can be inspected, compared, and used as starting points for refined execution.

**Audit and Accountability.** Every checkpoint is a permanent record of runtime state at a specific moment in time. The checkpoint index constitutes an append-only history of the execution session's state evolution. This history is indispensable for post-mortem analysis, for verifying that execution followed the prescribed lifecycle, and for establishing accountability in the event of unexpected outcomes. The checkpoint model guarantees that this history is immutable — once a checkpoint is written and verified, its content cannot be altered without detection.

The checkpoint model does not specify storage formats, serialization protocols, or compression algorithms. Those belong to the implementation layer. The model specifies the architectural properties that any compliant checkpoint system must satisfy: consistency, atomicity, verifiability, recoverability, and determinism. These properties are derived from the frozen System Architecture Specification (SAS v1.0) and the approved System Blueprint (SBRC v1.0). They are not implementation guidelines — they are architectural contracts.

---

## 2. Checkpoint Ownership

Checkpoint ownership is distributed across three tiers: the Checkpoint System as the primary authority, the runtime subsystems as state providers, and the Event Bus as the notification mechanism. This tiered ownership model ensures clear accountability, well-defined boundaries, and auditable operations.

### 2.1 Primary Owner: Checkpoint System (RT-05)

The Checkpoint System is the exclusive owner of checkpoint lifecycle management. It is the only subsystem that may initiate, execute, verify, or prune checkpoint operations. No other subsystem may write to the `checkpoint_list` state category, which is the persistent index of all checkpoints in the system. The Checkpoint System's authority encompasses five domains:

**Checkpoint Creation.** The Checkpoint System determines when a checkpoint is created. It responds to triggers from multiple sources — step boundary signals from the Execution Engine, pause events from the Workspace Manager, time-interval expirations from its own checkpoint timer, user-initiated checkpoint requests through the Workspace Manager, and anomaly detection from the Resource Observer. In all cases, the Checkpoint System is the final arbiter of whether a checkpoint is created. It may decline a checkpoint request if insufficient resources are available, if a checkpoint is already in progress, or if the runtime is in a state that does not permit checkpoint capture.

**Checkpoint Verification.** Every checkpoint must be verified before it is considered valid and added to the checkpoint index. Verification encompasses two dimensions: integrity verification (the checkpoint data matches its checksum and has not been corrupted during write) and consistency verification (the checkpoint captures a consistent cross-section of runtime state where all category versions are mutually consistent). The Checkpoint System owns both verification procedures. A checkpoint that fails either verification is discarded and does not appear in the checkpoint index.

**Checkpoint Restoration.** When a restore is requested — either by the Recovery Manager during failure recovery, by the Execution Engine during resume, or by the user through the Workspace Manager — the Checkpoint System locates the target checkpoint in the index, retrieves it from persistent storage, verifies its integrity before delivery, and delivers the restored state to the requesting subsystem. The Checkpoint System does not apply the restored state to the State Repository; that responsibility belongs to the requesting subsystem. The Checkpoint System's role ends at delivery of verified checkpoint data.

**Checkpoint Pruning.** The Checkpoint System enforces the checkpoint retention policy. It monitors the number, age, and total storage consumption of checkpoints and prunes checkpoints that exceed policy limits. Pruning follows the retention policy defined in Section 9 of this document. The Checkpoint System never prunes a checkpoint that is referenced by an active restore session, a pending recovery operation, or a user-designated pinned checkpoint.

**Checkpoint Index Management.** The `checkpoint_list` state category is the authoritative index of all checkpoints in the system. The Checkpoint System is the sole writer of this index. It adds entries when checkpoints are completed, removes entries when checkpoints are pruned, and rebuilds the index from the checkpoint catalog if corruption is detected. The index is the system's source of truth for checkpoint availability.

### 2.2 State Providers: Runtime Subsystems

The Checkpoint System does not own the state data that is captured in checkpoints. That state belongs to the runtime subsystems that produce it. The relationship between the Checkpoint System and state-providing subsystems follows the one-primary-writer rule defined in STATE_FLOW.md Section 4: the Checkpoint System reads state from the State Repository but never writes to the state categories it captures.

Each runtime subsystem that owns checkpoint-persistent state categories is responsible for ensuring that its state is consistent and ready for capture when the Checkpoint System initiates a checkpoint operation. The following state categories are designated as checkpoint-persistent and are included in every checkpoint:

- `execution_state` — primary writer: Execution Engine (RT-04). Contains the current engine state, execution context, and pipeline progress.
- `step_status` — primary writer: Scheduler (RT-02). Contains the dispatch status of each pipeline step.
- `execution_metrics` — primary writer: Execution Engine (RT-04). Contains accumulated performance and quality metrics.
- `runtime_explanations` — primary writer: Runtime Explanation Generator (RT-09). Contains explanations generated for execution steps and adaptations.
- `chart_states` — primary writer: Visualization Manager (RT-08). Contains visualization state for living charts.
- `chart_narratives` — primary writer: Chart Narrative Generator (RT-10). Contains narrative annotations for visualizations.
- `pipeline` — primary writer: Pipeline Planner (RT-01). Contains the pipeline structure, step definitions, and dependency graph.

The set of checkpoint-persistent categories is fixed and defined in the state ownership matrix (STATE_FLOW.md Section 8). No category may be added to or removed from this set without a formal architectural revision. Every checkpoint includes all categories in this set. A checkpoint that omits a checkpoint-persistent category is invalid and must be discarded.

State providers write their state to the State Repository as part of normal OEDEO cycles. The Checkpoint System reads from the State Repository during the PREPARING stage of checkpoint creation. State providers do not need to take special action when a checkpoint is in progress — their normal state writes proceed concurrently because checkpoint creation is non-blocking (INV-CK-004).

### 2.3 Notification: Event Bus

The Checkpoint System publishes two event types on the Event Bus, each with a specific notification purpose:

**CheckpointCreated.** Published when a checkpoint has been successfully created, verified, and added to the checkpoint index. The event carries the checkpoint identifier and the step identifier at which the checkpoint was captured. Subscribers include the Workspace Manager (which updates workspace state to reflect the new checkpoint) and the Visualization Manager (which may update visual indicators of checkpoint progress).

**CheckpointLoaded.** Published when a checkpoint has been successfully restored and its state has been loaded into the State Repository. The event carries the checkpoint identifier. Subscribers include the Execution Engine (which resumes execution from the restored state) and the Visualization Manager (which updates visualizations to reflect the restored state).

These events follow the event principles defined in EVENT_MODEL.md Section 3: they carry identifiers only, are delivered at most once, and subscribers must verify state from the State Repository upon receipt.

### 2.4 Read/Write Boundaries

The checkpoint ownership model establishes strict read/write boundaries that govern all checkpoint-related state access:

**Checkpoint System Write Authority.**
- Writes to: `checkpoint_list` (exclusive)
- Reads from: All checkpoint-persistent state categories (read-only during checkpoint creation)
- Reads from: Checkpoint storage (during restore operations)

**Checkpoint System Read Authority.**
- No other subsystem writes to `checkpoint_list`
- No other subsystem directly accesses checkpoint storage
- No other subsystem initiates checkpoint creation, verification, or pruning

**Subsystem State Provider Boundaries.**
- Write their owned state categories through normal OEDEO cycles
- Do not initiate or control checkpoint timing
- Do not access checkpoint storage directly
- May read from `checkpoint_list` to determine checkpoint availability

**Recovery Manager Boundary.**
- Requests checkpoint restoration through the Checkpoint System
- Does not directly access checkpoint storage
- Verifies restored state after delivery but does not alter checkpoint data

These boundaries are enforced by the State Repository's write-access control map. Any violation — a subsystem writing to `checkpoint_list`, a subsystem bypassing the Checkpoint System to access checkpoint storage — is logged as an invariant violation and triggers a system alert. The boundaries are not implementation conventions; they are architectural constraints derived from the frozen SAS v1.0 architecture.

---

## 3. Checkpoint Lifecycle

Every checkpoint in the ALR system progresses through a defined sequence of stages. Each stage represents a distinct operational phase with specific entry and exit criteria, ownership, duration bounds, and quality guarantees. The lifecycle applies uniformly to all checkpoints regardless of their trigger source (step boundary, time interval, user request, or anomaly detection) and regardless of whether the checkpoint is full or incremental.

The lifecycle is a state machine within the Checkpoint System's own subsystem state machine (defined in STATE_MACHINE.md Section 5.5). The Checkpoint System transitions through its internal states (CS_IDLE, CS_SAVING, CS_VERIFYING, CS_COMPLETED) as it manages each checkpoint stage. The stages defined below correspond to the conceptual lifecycle of a single checkpoint entity, which encompasses but extends beyond the Checkpoint System's internal states to include stages that occur before the system enters CS_SAVING and after it exits CS_COMPLETED.

---

### Stage: TRIGGERED

**Definition.** TRIGGERED is the stage at which a checkpoint creation request has been received by the Checkpoint System but no capture activity has begun. The request is in a queue awaiting processing. The Checkpoint System evaluates whether a checkpoint can be created at this time, considering factors such as whether a checkpoint is already in progress, whether sufficient storage resources are available, and whether the runtime is in a state that permits checkpoint capture.

**Entry.** The Checkpoint System receives a checkpoint trigger from one of five sources: a step boundary signal from the Execution Engine via the Event Bus (`StepCompleted` event with a checkpoint flag), a pause event from the Execution Engine (`ExecutionPaused` event), a time-interval expiration from the Checkpoint System's internal timer, a user-initiated checkpoint request through the Workspace Manager, or an anomaly-triggered checkpoint request from the Recovery Manager.

**Exit.** The stage exits when the Checkpoint System accepts the trigger and begins the PREPARING stage, or when the Checkpoint System declines the trigger and returns to CS_IDLE. A declined trigger is logged with the reason for declination (resource insufficient, checkpoint in progress, invalid runtime state).

**Owner.** Checkpoint System (RT-05).

**Events Published.** None. The TRIGGERED stage is internal to the Checkpoint System. External subsystems learn that a checkpoint has been triggered when the Checkpoint System transitions to PREPARING and begins interacting with the State Repository.

**Quality Guarantees.**
- Every checkpoint trigger is evaluated within a bounded time window. The evaluation must complete within a defined fraction of the total checkpoint time budget.
- A trigger that is accepted is guaranteed to proceed to PREPARING. There is no preemption once a trigger is accepted.
- A trigger that is declined is permanently declined for that trigger event. The trigger source must issue a new trigger to initiate a new checkpoint attempt.

---

### Stage: PREPARING

**Definition.** PREPARING is the stage at which the Checkpoint System gathers all checkpoint-persistent state categories from the State Repository and initiates a consistency check. The Checkpoint System reads the current version of each checkpoint-persistent category from the State Repository. It records the version number of each category and evaluates whether all category versions are consistent with a single logical time — meaning that no category was being written to while the checkpoint capture was in progress, and that the captured versions represent a state that actually existed during execution.

**Entry.** The Checkpoint System accepts a checkpoint trigger and begins the capture preparation sequence. The entry is instantaneous from the perspective of external observers — the Checkpoint System is in CS_SAVING (its internal state machine) and the MARK phase is commencing.

**Exit.** The stage exits when all checkpoint-persistent categories have been read from the State Repository, version records have been created, and the cross-category consistency check has passed. If the consistency check fails — indicating that category versions are not mutually consistent — the checkpoint operation fails and transitions to FAILED.

**Owner.** Checkpoint System (RT-05) — reading from the State Repository. State-providing subsystems (Execution Engine, Scheduler, Visualization Manager, etc.) are passive during this stage; their normal state writes continue concurrently.

**Events Published.** None during PREPARING. The Checkpoint System's progress through PREPARING is internal.

**Quality Guarantees.**
- All checkpoint-persistent categories are read within a single logical time window. The Checkpoint System coordinates with the State Repository to ensure that the read set is consistent.
- Category versions are recorded and compared for cross-category consistency. Inconsistency detection is deterministic and immediate.
- The PREPARING stage has a bounded duration. If the consistency check cannot complete within the defined time budget, the checkpoint transitions to FAILED.
- State providers continue normal operation during PREPARING. No subsystem is paused or blocked during state capture.

---

### Stage: SAVING

**Definition.** SAVING is the stage at which the gathered state data is serialized and written to persistent storage. The Checkpoint System takes the in-memory snapshot of state data that was captured during PREPARING and writes it to a temporary storage location. The data is written to a temporary location rather than the final checkpoint location to preserve atomicity — if the write fails partway through, no partial checkpoint appears in the final checkpoint location.

**Entry.** The PREPARING stage has completed successfully. All checkpoint-persistent categories have been captured in memory and their consistency has been verified. The Checkpoint System initiates the write operation.

**Exit.** The stage exits when all state data has been successfully written to the temporary storage location. If any write operation fails — due to storage exhaustion, storage device error, or system interruption — the SAVING stage transitions to FAILED, and the temporary storage location is cleaned up entirely.

**Owner.** Checkpoint System (RT-05).

**Events Published.** None during SAVING. The Checkpoint System's progress is internal. External observers detect checkpoint progress through the `checkpoint_list` state category, which is not updated until the checkpoint is completed.

**Quality Guarantees.**
- State data is written to a temporary location that is isolated from the checkpoint index. No observer can access a partial checkpoint through the index.
- The write operation is monitored for progress. If the write stalls or exhibits zero progress for a defined timeout period, the checkpoint transitions to FAILED.
- The temporary location is cleaned up on failure. No residual data remains that could be mistaken for a valid checkpoint.
- The write is structured such that the CHECKPOINTING state in the Execution Engine state machine (STATE_MACHINE.md Section 2.1) is maintained for the minimum required duration. Execution is suspended only during the brief window of state capture, not during the full SAVING duration.

---

### Stage: VERIFYING

**Definition.** VERIFYING is the stage at which the written checkpoint data is verified for integrity and consistency before it is promoted to a valid checkpoint. Verification has two dimensions. Integrity verification computes a checksum of the written data and compares it against a checksum computed during the SAVING stage, ensuring that no data corruption occurred during the write process. Consistency verification re-evaluates the cross-category version consistency that was performed during PREPARING, this time against the written data rather than the in-memory snapshot, ensuring that the act of writing did not introduce inconsistency.

**Entry.** The SAVING stage has completed successfully. All state data has been written to the temporary storage location. The Checkpoint System initiates the verification sequence.

**Exit.** The stage exits when both integrity verification and consistency verification have passed. If either verification fails — checksum mismatch, version inconsistency, data size mismatch — the checkpoint transitions to FAILED, and the temporary storage location is cleaned up.

**Owner.** Checkpoint System (RT-05).

**Events Published.** None during VERIFYING. External observers remain unaware of the checkpoint until it transitions to COMPLETED and is added to the checkpoint index.

**Quality Guarantees.**
- Integrity verification is deterministic and produces no false positives or false negatives under normal operating conditions.
- Consistency verification confirms that the written checkpoint represents a valid cross-section of runtime state that could have existed during execution.
- Verification completes within a bounded duration. Extended verification times are logged but do not cause checkpoint failure unless they exceed the maximum verification time budget.
- A checkpoint that passes verification is guaranteed to be restorable to the exact state captured.

---

### Stage: COMPLETED

**Definition.** COMPLETED is the stage at which the checkpoint has been successfully written, verified, and added to the checkpoint index. The checkpoint is now available for restore operations. The Checkpoint System moves the checkpoint data from the temporary storage location to its permanent location within the checkpoint catalog, and adds an entry to the `checkpoint_list` state category in the State Repository. The entry includes the checkpoint identifier, the step identifier, the timestamp, the version records of all captured categories, the checksum, and the checkpoint type (full or incremental).

**Entry.** Both integrity verification and consistency verification have passed. The Checkpoint System promotes the checkpoint to permanent status.

**Exit.** The stage is terminal for the checkpoint creation lifecycle. The Checkpoint System publishes the `CheckpointCreated` event and returns to CS_IDLE, ready for the next checkpoint trigger. The checkpoint remains in COMPLETED status in the index until it is restored, pruned, or discovered to be corrupted.

**Owner.** Checkpoint System (RT-05).

**Events Published.** `CheckpointCreated` — published with the checkpoint identifier and the step identifier at which the checkpoint was captured. The Workspace Manager subscribes to this event to update workspace state. The Visualization Manager subscribes to update visual indicators.

**Quality Guarantees.**
- The checkpoint is guaranteed to be consistent, atomic, and verifiable. Any consumer can independently verify the checkpoint's integrity using the checksum stored in the index.
- The checkpoint is guaranteed to be restorable. A checkpoint that reaches COMPLETED has passed all verification checks and is in a known-good state.
- The `checkpoint_list` entry is guaranteed to be consistent with the checkpoint data in permanent storage. The index entry and the checkpoint data are verified together.
- The checkpoint is guaranteed to persist across system restarts. Checkpoint permanent storage and the `checkpoint_list` state category are both persistent.

---

### Stage: FAILED

**Definition.** FAILED is the stage that a checkpoint enters when any stage of the creation lifecycle encounters an unrecoverable error. The checkpoint is not created. No entry is added to the checkpoint index. Any temporary data written during SAVING is cleaned up entirely. The failure is logged with the failing stage, the error type, and the error context.

**Entry.** The checkpoint lifecycle enters FAILED from PREPARING (consistency check failure), SAVING (write failure), or VERIFYING (verification failure). Entry from TRIGGERED is not a failure — if a trigger is declined, the checkpoint simply does not proceed.

**Exit.** FAILED is terminal for the checkpoint creation attempt. The Checkpoint System logs the failure, performs cleanup of any temporary data, and returns to CS_IDLE. The Checkpoint System is then ready for new trigger events. No retry is automatic — the trigger source must issue a new trigger.

**Owner.** Checkpoint System (RT-05).

**Events Published.** None. Failure events related to checkpointing are logged in the system event log but are not published as Event Bus events. The Execution Engine detects checkpoint failure through the state transition CHECKPOINTING → FAILED (STATE_MACHINE.md Section 2.1) when the checkpoint is created during execution.

**Quality Guarantees.**
- No partial checkpoint remains in any storage location after failure. Temporary data is cleaned up completely.
- The failure is logged with sufficient context (stage, error type, error data, category versions) to enable post-mortem analysis.
- The failure does not affect the integrity of existing checkpoints. The checkpoint index is not modified during a failed checkpoint attempt.
- The runtime state is not modified by the checkpoint failure. State categories remain exactly as they were before the checkpoint attempt.

---

### Stage: CORRUPTED

**Definition.** CORRUPTED is a status applied to a previously COMPLETED checkpoint that has been discovered to be no longer intact. A checkpoint becomes CORRUPTED when its integrity checksum does not match its data, when its data is partially or wholly unreadable from persistent storage, or when the checkpoint index entry is inconsistent with the stored data. CORRUPTED is a post-creation status — it applies to checkpoints that were valid at creation time but have been degraded by storage errors, hardware faults, or software malfunctions.

**Entry.** A COMPLETED checkpoint is discovered to be corrupted during a routine integrity scan, during a restore attempt, or during a catalog consistency check. The Checkpoint System or the Recovery Manager may detect the corruption. Upon detection, the checkpoint's status in the `checkpoint_list` is updated to CORRUPTED.

**Exit.** CORRUPTED is terminal for the affected checkpoint. The corrupted checkpoint may be pruned during the next retention pruning cycle, or it may be retained for diagnostic analysis. It is never restorable. The only transition from CORRUPTED is to PRUNED (when the checkpoint is removed).

**Owner.** Checkpoint System (RT-05) — status update. Recovery Manager (RT-06) — detection during restore attempts.

**Events Published.** None. Corruption events are logged in the system event log. If a restore attempt fails due to checkpoint corruption, the Recovery Manager publishes a recovery failure event.

**Quality Guarantees.**
- A CORRUPTED checkpoint is never restorable. Any attempt to restore a CORRUPTED checkpoint is rejected by the Checkpoint System.
- Corruption detection is deterministic. The same checksum verification that was performed at creation time is re-performed. Any mismatch is definitive.
- The `checkpoint_list` is updated to reflect the CORRUPTED status immediately upon detection. No subsequent operation references the corrupted checkpoint as a valid restore target.
- The CORRUPTED checkpoint remains in storage until pruned, allowing diagnostic analysis of the corruption.

---

### Stage: PRUNED

**Definition.** PRUNED is a status applied to a checkpoint that has been removed from the checkpoint catalog under the retention policy. The checkpoint data has been deleted from persistent storage, and the checkpoint's entry has been removed from the `checkpoint_list`. PRUNED checkpoints are no longer available for restore. They exist only in historical logs as records of past checkpoint activity.

**Entry.** The Checkpoint System initiates a pruning operation. The pruning operation may be triggered by space-based pruning (total checkpoint storage exceeds the defined limit), age-based pruning (a checkpoint exceeds the maximum retention age), count-based pruning (the number of checkpoints exceeds the defined maximum), or user-initiated pruning (the user requests removal of specific checkpoints). The Checkpoint System evaluates each checkpoint against the retention policy. Checkpoints that exceed policy limits are selected for pruning.

**Exit.** The stage is terminal for the checkpoint. The checkpoint data is deleted, the index entry is removed, and the pruning operation is logged. No further transitions are possible.

**Owner.** Checkpoint System (RT-05).

**Events Published.** None. Pruning is a maintenance operation that does not require notification. The reduced checkpoint set is visible through the `checkpoint_list` state category.

**Quality Guarantees.**
- A PRUNED checkpoint is permanently removed. No recovery mechanism can restore a pruned checkpoint.
- Pruning never removes a checkpoint that is referenced by an active restore operation, a pending recovery, or a user-designated pin.
- Pruning never removes a checkpoint that is the most recent valid checkpoint for the active execution session. At least one valid checkpoint always remains.
- The pruning operation is atomic with respect to each checkpoint: either the checkpoint is fully removed (data deleted and index entry removed) or neither action occurs.
- Pruning is logged with the checkpoint identifier, the reason for pruning, and the timestamp of removal.

---

### Stage: RESTORED

**Definition.** RESTORED is a status applied to a checkpoint when it has been successfully loaded and its state has been delivered to the requesting subsystem. The checkpoint transitions from COMPLETED to RESTORED in the checkpoint index, recording that a restore operation has occurred. The checkpoint data is not modified by the restore operation — it remains intact in permanent storage and may be restored again if needed.

**Entry.** A restore request is received by the Checkpoint System from the Recovery Manager, the Execution Engine, or the Workspace Manager. The Checkpoint System locates the target checkpoint in the index, retrieves it from permanent storage, verifies its integrity, and delivers the state data to the requesting subsystem.

**Exit.** The stage is terminal in terms of status transition for the checkpoint within the index. The checkpoint retains its RESTORED marker for audit purposes. The checkpoint may be restored again (additional RESTORED events are recorded) but its status remains RESTORED to indicate that it has been used at least once.

**Owner.** Checkpoint System (RT-05) — delivery. Requesting subsystem (Recovery Manager, Execution Engine, or Workspace Manager) — state application.

**Events Published.** `CheckpointLoaded` — published with the checkpoint identifier. The Execution Engine subscribes to resume execution from the restored state. The Visualization Manager subscribes to update visualizations.

**Quality Guarantees.**
- The checkpoint integrity is verified before delivery. A corrupt checkpoint is never delivered.
- The restored state is an exact replica of the state captured at checkpoint creation time. No transformation, interpolation, or synthesis is applied.
- The restore operation does not modify the checkpoint data in permanent storage. The checkpoint remains available for subsequent restore operations.
- The `CheckpointLoaded` event is published after successful delivery and before the state is applied to the State Repository. Subscribers receive notification before the runtime state changes.

---

## 4. Consistency Guarantees

Checkpoint consistency is the most critical quality attribute of the checkpoint model. An inconsistent checkpoint — one that captures state categories whose versions do not correspond to a single logical time — cannot be restored safely. Restoration from an inconsistent checkpoint would produce a runtime state that never existed during normal execution, violating the determinism guarantee that is foundational to the ALR architecture.

The checkpoint model provides four layers of consistency guarantees, each addressing a distinct dimension of cross-category and cross-time consistency.

### 4.1 Consistent Cross-Section of Runtime State

A checkpoint captures a complete snapshot of all checkpoint-persistent state categories at a single logical moment in the execution timeline. The Checkpoint System coordinates with the State Repository to ensure that the captured versions of all categories correspond to the same logical time — meaning that there exists a moment in the execution sequence at which all captured category versions were simultaneously active.

This guarantee is enforced by the State Repository's versioning architecture. Every state category carries a monotonically increasing version number (INV-ST-004). The Checkpoint System records the version number of each category at the moment of capture. After all categories have been captured, the Checkpoint System verifies that the set of version numbers is consistent — that no category version combination could only arise from a state that never existed. If inconsistency is detected, the checkpoint transitions to FAILED.

A consistent cross-section is not necessarily the most recent version of every category. Some categories may have been updated between the capture of one category and the capture of another. The consistency check accounts for this by evaluating whether the captured version set is realizable through some valid execution path. If it is, the checkpoint is consistent even if it does not reflect the most recent state.

### 4.2 Atomic Category Capture

While the checkpoint as a whole captures a consistent cross-section of all categories, each individual category is captured atomically (INV-ST-005). A state read for a single category always returns a fully written version — never a partial write in progress. This guarantee is provided by the State Repository's write atomicity: every state write either fully succeeds or fully fails, and no observer ever sees a partially written category.

Atomic category capture means that within each category, the checkpoint contains a complete, internally consistent state. The execution state category includes all fields of the execution context. The step status category includes the complete status of every pipeline step. No category is captured mid-transition.

### 4.3 Cross-Category Consistency

Cross-category consistency is the guarantee that the relationship between categories in the checkpoint is meaningful. This is stronger than individual category atomicity and stronger than a consistent version set. Cross-category consistency verifies that the semantics of the captured state are coherent across category boundaries.

For example, if the execution state indicates that step seven is currently executing (RUNNING), the step status must indicate that steps one through six are COMPLETED and that step seven is DISPATCHED or RUNNING. A combination where execution state is RUNNING on step seven but step status shows step five as RUNNING would be cross-category inconsistent — it describes a runtime state that could not have existed.

Cross-category consistency is evaluated during the PREPARING stage by the Checkpoint System. The evaluation uses the version records and category semantics to confirm that the captured combination is semantically valid. If cross-category inconsistency is detected, the checkpoint transitions to FAILED.

### 4.4 Consistency Verification on Creation

Every checkpoint undergoes explicit consistency verification before it is added to the checkpoint index. This verification occurs during the VERIFYING stage and has two components:

**Intra-Category Consistency Verification.** For each category in the checkpoint, the data is verified to be internally consistent. This involves checking that category-specific constraints are satisfied — for example, that step statuses form a valid progression, that execution state is a recognized state identifier, that metric values fall within expected ranges.

**Cross-Category Consistency Verification.** The relationship between categories is verified as described in Section 4.3. The version records and semantic relationships are evaluated to confirm that the checkpoint represents a valid runtime state.

A checkpoint that passes both verifications is guaranteed to be consistent. A checkpoint that fails either verification is discarded. The verification process is deterministic and auditable — the verification results are logged as part of the checkpoint record.

### 4.5 No Partial Checkpoints Visible to Observers

At no point during the checkpoint lifecycle is a partial checkpoint visible to any observer. The checkpoint index is updated only after the checkpoint has been fully written and verified. The temporary storage location used during SAVING is isolated from all subsystem access. The checkpoint data is moved to permanent storage only after VERIFYING succeeds.

This guarantee ensures that no subsystem can ever read a checkpoint that is incomplete, inconsistent, or unverified. Every checkpoint accessible through the `checkpoint_list` index is guaranteed to be complete, consistent, and verified. This guarantee extends to all observers — the Execution Engine, the Recovery Manager, the Workspace Manager, and any hypothetical external audit tool.

---

## 5. Atomicity

Atomicity in the checkpoint model means that a checkpoint either exists in its entirety — fully written, fully verified, fully indexed — or it does not exist at all. There is no intermediate state where a checkpoint is partially present, partially verifiable, or partially available for restore. Atomicity is the architectural guarantee that prevents partial checkpoints from being mistaken for valid recovery points.

### 5.1 Checkpoint Write Is Atomic

The checkpoint write operation is structured as an all-or-nothing sequence. The Checkpoint System writes all state data to a temporary storage location that is isolated from the checkpoint index. The write proceeds category by category, with each category's data being written and its checksum computed incrementally. If any write operation fails — due to storage exhaustion, device error, or system interruption — the entire temporary location is discarded. No partial data remains.

Only after all categories have been successfully written to the temporary location does the Checkpoint System initiate the verification stage. If verification passes, the checkpoint data is moved to its permanent location and the index entry is created. The move operation is the point of commitment. Before the move, the checkpoint does not exist in the index. After the move, the checkpoint is fully present. There is no window during which the checkpoint is partially visible.

### 5.2 Partial Checkpoint Treated as Non-Existent

A partial checkpoint — one that was interrupted during SAVING, that failed verification, or that was written to a temporary location but never moved — is treated as if it never existed. The checkpoint index contains no entry for it. The temporary storage location is cleaned up immediately upon failure. No subsystem can discover or reference a partial checkpoint.

This treatment extends to the Execution Engine state machine. When a checkpoint operation fails, the engine transitions from CHECKPOINTING back to RUNNING or PAUSED (STATE_MACHINE.md Section 2.1). The failed checkpoint leaves no trace in the runtime state. Execution resumes as if the checkpoint attempt had never occurred, with the previous valid checkpoint still being the most recent in the index.

### 5.3 Atomicity Across Storage Boundaries

Checkpoint data may span multiple storage boundaries — for example, metadata in the State Repository and bulk state data in the checkpoint catalog. Atomicity across these boundaries is achieved through a two-phase commitment protocol. In the first phase, the checkpoint data is written and verified in the checkpoint catalog. In the second phase, the index entry is written to the State Repository.

If the first phase fails, the second phase is never initiated. If the second phase fails — the index entry cannot be written — the first phase is rolled back by removing the checkpoint data from the catalog. The checkpoint never becomes observable because the index entry is the sole gateway to checkpoint discovery. This protocol ensures that atomicity is maintained even when the checkpoint spans independent storage systems.

### 5.4 Atomicity Verification

Atomicity is not assumed; it is verified. Every checkpoint operation includes explicit atomicity checks as part of the VERIFYING stage. The Checkpoint System confirms that all categories are present in the written data, that the category count matches the expected count, that no category data is truncated or missing, and that the integrity checksum computed over the complete checkpoint matches the expected value.

Size validation is performed as an additional atomicity check. The Checkpoint System records the expected size of each category's data during the PREPARING stage and compares it against the actual written size during VERIFYING. A size mismatch indicates a partial or truncated write and causes the checkpoint to transition to FAILED.

Checksum verification is the definitive atomicity check. The Checkpoint System computes a checksum over all checkpoint data during SAVING and re-computes it during VERIFYING. A checksum mismatch is definitive evidence that the checkpoint data does not match what was captured, and the checkpoint is discarded.

---

## 6. Incremental Checkpoints

The ALR checkpoint model supports two types of checkpoints: full checkpoints that capture all checkpoint-persistent state categories, and incremental checkpoints that capture only the categories that have changed since the last checkpoint. Incremental checkpoints reduce storage consumption and write time while preserving the recovery semantics of full checkpoints.

### 6.1 Full Checkpoint

A full checkpoint captures the complete state of every checkpoint-persistent category. It is a self-contained snapshot that can be restored without reference to any other checkpoint. Full checkpoints are the foundation of the checkpoint model — every incremental chain is rooted in a full checkpoint.

A full checkpoint includes all seven checkpoint-persistent categories: `execution_state`, `step_status`, `execution_metrics`, `runtime_explanations`, `chart_states`, `chart_narratives`, and `pipeline`. Each category is captured in its entirety, without reference to any previous checkpoint.

Full checkpoints are created at session initialization, at user-defined intervals, after a configurable number of incremental checkpoints, and whenever the checkpoint index is rebuilt. They serve as recovery anchors — a restore operation from a full checkpoint requires no additional data.

### 6.2 Incremental Checkpoint

An incremental checkpoint captures only the state categories that have changed since the last checkpoint (full or incremental). The set of changed categories is determined through version comparison. For each checkpoint-persistent category, the Checkpoint System compares the category's current version number against its version number at the time of the last checkpoint. If the version has changed, the category is included in the incremental checkpoint. If the version has not changed, the category is omitted.

An incremental checkpoint is not self-contained. Restoring from an incremental checkpoint requires the base full checkpoint and all intervening incremental checkpoints. The recovery process reconstructs the full state by starting with the base full checkpoint and applying each incremental checkpoint in sequence.

### 6.3 Change Tracking Mechanism

Change tracking is based on version numbers, not content comparison. Each checkpoint-persistent category maintains a monotonically increasing version number in the State Repository. Any write to the category increments its version number. The Checkpoint System records the version number of each category in every checkpoint entry (both full and incremental). When determining which categories to include in an incremental checkpoint, the Checkpoint System compares the current version of each category against its version in the most recent checkpoint entry.

Version-based change tracking has three properties that make it suitable for the ALR architecture:

**Deterministic.** Version comparison produces a definitive result. Two subsystems examining the same version records will always identify the same set of changed categories.

**Efficient.** Version comparison requires reading a single integer per category from the State Repository. No content comparison, no diff computation, and no hash evaluation is needed.

**Auditable.** Version records are stored in every checkpoint entry, providing a complete history of when each category changed and which checkpoints captured those changes.

### 6.4 Reconstruction from Base and Increments

Reconstruction is the process of combining a base full checkpoint with a sequence of incremental checkpoints to produce a complete runtime state. Reconstruction proceeds as follows:

Starting with the base full checkpoint, the Checkpoint System loads all checkpoint-persistent categories. For each incremental checkpoint in sequence, the Checkpoint System reads the set of changed categories and overwrites the corresponding categories in the reconstructed state. After all increments have been applied, the reconstructed state reflects the exact runtime state at the time of the most recent incremental checkpoint.

Reconstruction is deterministic. Given the same base checkpoint and the same set of incremental checkpoints, reconstruction always produces the same result. The order of application is critical — increments must be applied in the exact order in which they were created. The Checkpoint System enforces this ordering through the `checkpoint_list` index, which stores checkpoints in creation order.

Reconstruction may fail if an incremental checkpoint is missing from the sequence. If any increment in the chain between the base and the target is unavailable, reconstruction cannot proceed for a checkpoint that depends on that increment. The Checkpoint System detects missing increments during the restore preparation and selects the nearest available checkpoint for restore.

### 6.5 When Full versus Incremental Is Used

The choice between full and incremental checkpoint is governed by a policy that balances storage efficiency against reconstruction complexity. The following rules determine which type of checkpoint is created:

**Session Initialization.** The first checkpoint of any execution session is always a full checkpoint. This establishes the base state from which all subsequent incremental checkpoints are derived.

**Step Boundaries.** Checkpoints at step boundaries are incremental unless the number of consecutive incremental checkpoints has reached a configurable threshold (the full checkpoint interval). When the interval is reached, the next step-boundary checkpoint is a full checkpoint.

**User-Initiated Checkpoints.** A user-initiated checkpoint is a full checkpoint unless the user explicitly requests an incremental checkpoint. Users working with constrained storage may prefer incremental checkpoints to conserve space.

**Pause Checkpoints.** A checkpoint created upon pause entry (when the Execution Engine transitions from RUNNING to PAUSED) is a full checkpoint. The pause checkpoint serves as a potential resume point and must be self-contained.

**Anomaly-Triggered Checkpoints.** A checkpoint created in response to resource pressure, hardware change, or anomaly detection is a full checkpoint. These checkpoints are created as safety measures and must be self-contained for reliable recovery.

**Periodic Checkpoints.** Checkpoints created on a time-interval basis alternate between incremental and full according to the configured full checkpoint interval.

The full checkpoint interval is user-configurable within defined bounds. A shorter interval provides faster recovery (fewer increments to apply) at the cost of greater storage consumption. A longer interval reduces storage consumption but increases reconstruction time. The default interval is defined to balance these concerns for typical pipeline execution profiles.

---

## 7. Checkpoint Index

The checkpoint index is the authoritative catalog of all checkpoints in the system. It is stored in the `checkpoint_list` state category and is the sole gateway through which checkpoints are discovered, referenced, and restored. The index is owned by the Checkpoint System and is the only persistent record of checkpoint availability.

### 7.1 Checkpoint Metadata Structure

Every entry in the checkpoint index contains the metadata necessary to locate, verify, and restore the checkpoint. The metadata is structured as a fixed set of fields that is consistent across all checkpoints:

**Checkpoint Identifier.** A unique identifier assigned at checkpoint creation time. The identifier is globally unique across all sessions and all checkpoints. It is the primary key for all checkpoint operations.

**Session Identifier.** The identifier of the execution session in which the checkpoint was created. This field enables session-scoped checkpoint queries and prevents cross-session checkpoint confusion.

**Step Identifier.** The identifier of the pipeline step that was executing when the checkpoint was created. For checkpoints created between steps, this is the step that has just completed. For checkpoints created during steps, this is the currently executing step.

**Timestamp.** The system timestamp at which the checkpoint was created. Timestamps are monotonic and consistent with the execution session timeline.

**Checkpoint Type.** An indicator of whether the checkpoint is a full checkpoint or an incremental checkpoint. This field determines how the checkpoint must be restored.

**Category Version Records.** For each checkpoint-persistent category, the version number of that category at the time of checkpoint creation. These records enable change tracking, consistency verification, and incremental checkpoint determination.

**Checksum.** The integrity checksum computed over the complete checkpoint data. This checksum is used for integrity verification at creation time, during routine scans, and before restore operations.

**Status.** The current status of the checkpoint in its lifecycle: COMPLETED, CORRUPTED, RESTORED, or PRUNED. The status field is the authoritative indicator of checkpoint availability. Only COMPLETED and RESTORED checkpoints are available for restore.

**Size.** The total storage size of the checkpoint data. This field enables space-based retention policy evaluation without reading checkpoint data.

**Dependencies.** For incremental checkpoints, the checkpoint identifier of the base checkpoint (the checkpoint from which this increment diverged). For full checkpoints, this field is empty.

### 7.2 Index Consistency

The checkpoint index is maintained as a consistent, append-only structure within the `checkpoint_list` state category. Consistency is ensured through three mechanisms:

**Write Atomicity.** Index entries are written atomically. An entry either fully exists in the index or does not exist. No partial entries are possible.

**Monotonic Entries.** Index entries are appended in creation order. No entry is inserted out of sequence, and no entry is removed from the middle of the sequence without adjusting the sequence ordering.

**Status Integrity.** A checkpoint's status in the index must be consistent with its actual condition. A checkpoint marked COMPLETED must have valid data in the checkpoint catalog. A checkpoint marked CORRUPTED must have been verified as corrupted. The Checkpoint System enforces this through periodic index consistency scans.

The index is the authoritative source of truth for checkpoint availability. If the index and the checkpoint catalog disagree, the index takes precedence for availability decisions. A checkpoint that exists in the catalog but is not in the index is treated as non-existent. A checkpoint that exists in the index but is missing from the catalog is marked CORRUPTED.

### 7.3 Index Recovery

The checkpoint index may become corrupted due to storage errors, system failures, or software malfunctions. Index corruption is detectable through checksum mismatches, sequence ordering violations, or consistency failures during routine scans.

When index corruption is detected, the Checkpoint System initiates index recovery. Recovery proceeds by scanning the checkpoint catalog — the actual checkpoint data in permanent storage — to discover all available checkpoints. For each discovered checkpoint, the Checkpoint System reads its embedded metadata and reconstructs the index entry. Index recovery produces a new index that reflects the actual checkpoint catalog.

Index recovery is a restoration process, not a repair process. The recovered index is a fresh construction from the catalog. Any entries that existed only in the corrupted index and did not correspond to actual checkpoint data are lost. Any checkpoint data that exists in the catalog but was missing from the corrupted index is included in the recovered index.

After index recovery, the Checkpoint System performs a consistency scan of all recovered checkpoints. Any checkpoint whose data does not match its embedded checksum is marked CORRUPTED. The recovered index is then validated for structural consistency — sequence ordering, dependency chains, and cross-references are verified.

### 7.4 Lookup by Step, Time, or Version

The checkpoint index supports lookup by three primary access patterns, each corresponding to a distinct restore scenario:

**Lookup by Step.** The most common lookup pattern. The requesting subsystem specifies a step identifier, and the index returns the most recent checkpoint at or before that step boundary. This pattern is used for step-level rollback, where the recovery target is a known pipeline step.

**Lookup by Time.** The requesting subsystem specifies a timestamp or time range, and the index returns checkpoints within that range. This pattern is used for time-based recovery, where the user or system wants to restore to the state nearest to a specific moment in time.

**Lookup by Version.** The requesting subsystem specifies a version combination for one or more checkpoint-persistent categories, and the index returns the checkpoint whose category version records match the specified versions. This pattern is used for version-consistent recovery, where the restore target is defined by specific state versions rather than by step or time.

All three lookup patterns return the nearest matching checkpoint when an exact match is not found. The lookup precision is logged as part of the restore operation record. If no checkpoint matches any of the three lookup criteria, the index returns an empty result and the requesting subsystem is notified that no suitable checkpoint exists.

---

## 8. Resume Guarantees

The resume guarantee is the most important user-facing property of the checkpoint model. When a user resumes execution from a checkpoint, the runtime must return to the exact state that existed at the checkpoint creation moment, produce identical subsequent behavior, and provide a seamless continuation of the learning experience. The resume guarantees defined in this section establish the architectural commitments that make this possible.

### 8.1 Exact State Restoration

Resume from a checkpoint restores the exact runtime state that was captured at checkpoint creation time. Every component of the runtime state is restored to its captured value, including the execution context, the pipeline progress, the accumulated metrics, and the explanation artifacts.

Exact state restoration means that after a resume, the runtime is in a state that is indistinguishable from a runtime that continued execution past the checkpoint without interruption. Every state category — `execution_state`, `step_status`, `execution_metrics`, `runtime_explanations`, `chart_states`, `chart_narratives`, and `pipeline` — contains exactly the values that were present at the checkpoint moment.

This guarantee extends to the internal state of the Execution Engine. The engine's step counter, dispatch history, adaptation adjustments, and resource contracts are all restored to their checkpoint-time values. The engine resumes execution as if no interruption occurred.

### 8.2 Deterministic Resume

Deterministic resume means that two resume operations from the same checkpoint, under identical system conditions, produce identical resumed state. The checkpoint data fully determines the resumed state — no external factors, no ambient system conditions, and no runtime-wide state outside the checkpoint influences the restoration result.

Deterministic resume is achieved through two architectural mechanisms. First, the checkpoint captures all state that could influence future execution. No relevant state is left outside the checkpoint. Second, the restore operation is a pure load-and-apply process with no transformation, interpolation, or decision-making. The Checkpoint System delivers the stored data exactly as captured, and the requesting subsystem applies it exactly as received.

Deterministic resume is essential for educational reproducibility. A learner who resumes from a checkpoint and explores a different analytical path can be confident that the starting state is identical to the state from which any other exploration would begin. The checkpoint eliminates the ambient variability that would otherwise make comparative analysis impossible.

### 8.3 Scope of Resume

A checkpoint resume restores the full scope of execution-relevant state. The resume encompasses five categories of state:

**Execution State.** The Execution Engine's state machine status (RUNNING, PAUSED, CHECKPOINTING, etc.), the current step identifier, the step dispatch order, the dependency resolution state, and the execution context for each active or recently completed step.

**Pipeline State.** The pipeline structure, step definitions, resource budgets per step, dependency graph, and any checkpoint markers embedded in the pipeline plan. The pipeline is restored to the exact state it had when the checkpoint was created.

**Accumulated Metrics.** All execution metrics that have been accumulated up to the checkpoint moment. This includes per-step execution times, resource consumption measurements, quality indicators, and any derived metrics that the Execution Engine maintains.

**Partial Results.** Any partial results that exist at the checkpoint moment. Partial results include intermediate model states (for multi-step training pipelines), accumulated statistics, cached computations, and any work-in-progress data that would be lost without checkpoint capture.

**Explanation and Visualization State.** Runtime explanations generated up to the checkpoint moment, chart states capturing the visualization at that moment, and chart narratives describing the execution progress. These artifacts are restored to enable the user to inspect the state before continuing.

### 8.4 Resume Verification

Before a resume operation proceeds, the checkpoint integrity is verified. This verification is identical to the integrity verification performed at checkpoint creation time: the checksum is computed over the checkpoint data and compared against the stored checksum. If the checksums match, the checkpoint is confirmed intact and the restore proceeds. If the checksums do not match, the checkpoint is marked CORRUPTED and the restore operation is aborted.

Resume verification protects against storage degradation, media errors, and any form of data corruption that may have occurred since the checkpoint was created. It ensures that no resume operation proceeds from corrupted data. The verification is deterministic and definitive — a checksum match guarantees that the checkpoint data is exactly as written.

After state restoration, the requesting subsystem performs a secondary verification by comparing key state indicators against expected values. For example, the Execution Engine may verify that the restored step status is consistent with the restored execution state. This secondary verification catches any inconsistencies that may have arisen during the state application process.

### 8.5 Resume Timing Bounds

A resume operation completes within defined timing bounds. The Checkpoint System guarantees that the restore operation — from checkpoint identification through integrity verification through state delivery — completes within a maximum duration. This bound depends on checkpoint size, storage throughput, and system load, but the checkpoint model defines the architectural expectation that restore operations are at least as fast as the original checkpoint creation.

The resume timing bound is a soft guarantee under normal operating conditions. Under resource pressure, the bound may be extended, but the Checkpoint System is required to report the extension and estimate the expected completion time. The user is notified of resume progress through the Workspace Manager.

---

## 9. Checkpoint Retention

Checkpoint retention defines the policies and mechanisms that govern how long checkpoints are kept, when they are removed, and what control the user has over checkpoint lifecycle. Retention is a critical resource management concern — without retention policies, checkpoint storage would grow without bound, consuming storage capacity needed for other runtime operations.

### 9.1 Retention Policy

The retention policy is a set of rules that determines which checkpoints are retained and which are eligible for pruning. The policy has three dimensions, each representing an independent criterion for checkpoint retention:

**Count-Based Retention.** A maximum number of checkpoints is maintained. When the checkpoint count exceeds this maximum, the oldest checkpoints are pruned until the count is within the limit. The maximum count is configurable and has a default value that balances storage consumption against recovery granularity.

**Age-Based Retention.** A maximum age for checkpoints is enforced. Any checkpoint older than the maximum age is eligible for pruning regardless of the current count. Age is measured from the checkpoint creation timestamp to the current system time. The maximum age is configurable.

**Space-Based Retention.** A maximum total storage consumption for checkpoints is enforced. When the total size of all checkpoint data exceeds this limit, checkpoints are pruned starting from the oldest until the total size is within the limit. The maximum storage limit is configurable.

The retention policy is evaluated at each of three trigger points: after a new checkpoint is created (creation-triggered pruning), at a periodic interval (scheduled pruning), and when storage pressure is detected by the Resource Observer (pressure-triggered pruning).

### 9.2 Pruning Triggers

Pruning is initiated by three distinct triggers, each corresponding to a different operational context:

**Creation-Triggered Pruning.** After every successful checkpoint creation, the Checkpoint System evaluates the retention policy. If the policy limits are exceeded, pruning is initiated immediately. This ensures that checkpoint storage consumption never exceeds policy limits for more than the brief window between checkpoint creation and pruning evaluation.

**Scheduled Pruning.** The Checkpoint System performs periodic retention evaluation on a configurable schedule. This catch-all pruning captures any retention conditions that may not have been triggered at checkpoint creation (such as age-based retention for checkpoints that become old between creations).

**Pressure-Triggered Pruning.** When the Resource Observer publishes a `ResourcePressure` event indicating storage pressure, the Checkpoint System evaluates the retention policy and performs aggressive pruning if needed. Pressure-triggered pruning may exceed normal retention policy limits, pruning checkpoints that would otherwise be retained, in order to alleviate storage pressure. The user is notified if pressure-triggered pruning removes checkpoints that would have been retained under normal policy.

### 9.3 Retention Exceptions

Not all checkpoints are subject to the retention policy. Three categories of checkpoints are exempt from automatic pruning:

**Pinned Checkpoints.** The user may designate any checkpoint as pinned. Pinned checkpoints are exempt from all automatic pruning — count-based, age-based, and space-based. The user must explicitly unpin a checkpoint before it becomes eligible for pruning. The number of pinned checkpoints is limited to prevent storage exhaustion through pinning.

**Most Recent Checkpoint.** The most recent valid checkpoint for the active execution session is never pruned. This ensures that at least one valid checkpoint always exists for the current session, enabling resume and recovery even under aggressive pruning.

**Checkpoints Referenced by Active Operations.** Any checkpoint that is referenced by an active restore operation, a pending recovery, or a user-facing inspection session is protected from pruning until the referencing operation completes.

### 9.4 User-Controlled Retention

The user has direct control over checkpoint retention through three mechanisms:

**Policy Configuration.** The user may configure the count-based, age-based, and space-based retention limits within defined bounds. These bounds prevent the user from setting retention policies that would compromise system safety — for example, setting the maximum count to zero (which would disable checkpointing entirely) is prevented.

**Manual Pruning.** The user may manually prune individual checkpoints or checkpoint ranges through the Workspace Manager. Manual pruning bypasses the retention policy but respects pinned checkpoints and active operation protections.

**Pin and Unpin.** The user may pin individual checkpoints for indefinite retention and unpin them when retention protection is no longer needed. Pinning is a user-side declaration that a checkpoint has value beyond its role in the retention policy.

### 9.5 Automatic Checkpoint Cleanup

Automatic cleanup is the process by which the Checkpoint System removes checkpoint data that is no longer needed. Cleanup proceeds in two phases: index entry removal and data deletion. The index entry is removed from the `checkpoint_list` first, ensuring that no new operation can reference the checkpoint. The checkpoint data is then deleted from permanent storage.

Cleanup is performed as a background operation that does not interfere with checkpoint creation or restore. The cleanup operation has low priority and yields to higher-priority checkpoint operations. If cleanup falls behind — for example, during a period of frequent checkpoint creation — the Checkpoint System may increase cleanup priority or defer new checkpoint creation until cleanup catches up.

Cleanup operations are logged for audit. Each cleanup entry records the checkpoint identifier, the pruning reason, the size of the reclaimed storage, and the timestamp of removal.

---

## 10. Checkpoint Failure Recovery

Failures in the checkpoint system — whether during creation, during restore, or in the management of stored checkpoints — must be handled according to defined protocols that preserve runtime integrity and maximize the likelihood of successful recovery. This section defines the failure recovery protocols for each category of checkpoint failure.

### 10.1 Checkpoint Creation Failure — Retry

A checkpoint creation failure occurs when the checkpoint lifecycle enters the FAILED stage. The failure may originate in PREPARING (consistency check failure), SAVING (write failure), or VERIFYING (verification failure). In all cases, the protocol is the same:

The Checkpoint System cleans up all temporary data and returns to CS_IDLE. It logs the failure with the failing stage, error type, and error context. The triggering subsystem is notified that the checkpoint was not created. The runtime continues execution using the most recent valid checkpoint as the active recovery point.

The trigger source may retry the checkpoint operation. The retry decision is made by the trigger source, not by the Checkpoint System. The Execution Engine, for example, may retry a checkpoint at the next step boundary. The user may manually request a checkpoint retry through the Workspace Manager.

Retry is subject to a rate limit. If checkpoint creation fails consecutively beyond a configurable threshold, the Checkpoint System escalates the issue by alerting the Recovery Manager. The Recovery Manager may then assess whether the persistent checkpoint failure is symptomatic of a broader system issue.

### 10.2 Checkpoint Corruption — Use Previous Valid Checkpoint

When a checkpoint is discovered to be corrupted — either during a routine integrity scan, during a restore attempt, or during index recovery — the protocol depends on the context of the discovery:

**During Restore.** The restore operation is aborted. The Checkpoint System marks the checkpoint as CORRUPTED in the index. The requesting subsystem is notified that the target checkpoint is corrupted. The subsystem may then request restore from the next most recent valid checkpoint. The Recovery Manager, for example, upon encountering a corrupted checkpoint during recovery, selects the previous valid checkpoint and retries the restore.

**During Routine Scan.** The corrupted checkpoint is marked as CORRUPTED in the index. A corruption event is logged. If the corrupted checkpoint is the most recent valid checkpoint for the active session, the Checkpoint System selects the previous valid checkpoint as the active recovery point. The user is notified that the most recent checkpoint has been corrupted and that recovery will use an earlier checkpoint.

**During Index Recovery.** The corrupted checkpoint is not added to the recovered index. It is logged as a discovery of corrupted data during recovery. The checkpoint data may be retained for diagnostic analysis but is no longer referenced as a valid checkpoint.

In all cases, the previous valid checkpoint (the checkpoint immediately preceding the corrupted one in the index sequence) becomes the active recovery point. The system never loses access to all checkpoints — at least one valid checkpoint is always retained under the retention policy.

### 10.3 Storage Exhaustion During Checkpoint — Alert and Cleanup

Storage exhaustion during checkpoint creation is a specific failure mode that requires a distinct protocol. When the Checkpoint System attempts to write checkpoint data during the SAVING stage and encounters a storage exhaustion error, the following protocol is executed:

The SAVING stage transitions to FAILED. The Checkpoint System cleans up all temporary data. A storage exhaustion event is published on the Event Bus with the available storage, required storage, and checkpoint size information.

The Checkpoint System initiates pressure-triggered pruning (Section 9.2), aggressively removing eligible checkpoints to reclaim storage. If pressure-triggered pruning reclaims sufficient storage, the checkpoint may be retried by the trigger source.

The user is notified of the storage exhaustion condition through the Workspace Manager. The notification includes the amount of storage required, the amount reclaimed by pruning, and options for freeing additional storage — including manual pruning of additional checkpoints, clearing workspace caches, and expanding storage capacity.

If storage exhaustion persists and no additional checkpoints can be pruned, checkpoint creation is suspended. The runtime continues execution without new checkpoints. The existing most recent valid checkpoint remains available for recovery. The user is advised to resolve the storage condition before attempting to create new checkpoints.

### 10.4 Index Corruption — Rebuild from Checkpoint Catalog

Index corruption is detected during routine index consistency scans, during checkpoint creation, or during restore operations. The index corruption protocol is as follows:

The Checkpoint System detects that the index is corrupted — a checksum mismatch on the index data, a sequence ordering violation, a dependency chain inconsistency, or a reference to a checkpoint that does not exist in the catalog.

The Checkpoint System immediately suspends all checkpoint operations that depend on index integrity (restore, lookup, pruning). Checkpoint creation proceeds but with a warning that the index may be inconsistent.

The Checkpoint System initiates an index rebuild by scanning the checkpoint catalog. For each checkpoint found in the catalog, the embedded metadata is read and a new index entry is constructed. The new index is validated for structural consistency.

After the new index is built and validated, it replaces the corrupted index in the `checkpoint_list` state category. The Checkpoint System resumes normal operation with the rebuilt index. Any checkpoints that were discovered to be corrupted during the rebuild are marked as CORRUPTED in the new index.

Index corruption events are logged with full context. If index corruption is detected multiple times within a configurable window, the Checkpoint System alerts the Recovery Manager, as repeated index corruption may indicate a storage subsystem issue that requires broader diagnostic attention.

---

## 11. Relationship with Runtime Documents

The checkpoint model does not exist in isolation. It is an integral component of the ALR runtime specification and has defined relationships with every other runtime document. These relationships are bidirectional: the checkpoint model depends on concepts defined in other documents, and other documents depend on properties guaranteed by the checkpoint model.

---

### RUNTIME_KERNEL.md

**Document ID:** ALR-RT-BL-001

**Relationship:** RUNTIME_KERNEL.md defines the runtime kernel as the central coordinator of all runtime behavior, governing the ten runtime subsystems including the Checkpoint System (RT-05). The checkpoint model specifies the checkpoint system's responsibilities within the kernel's coordination regime. The kernel enforces the boundaries within which the checkpoint system operates — the State Repository access rules, the Event Bus publication protocol, and the OEDEO cycle discipline. The checkpoint model provides the kernel with the state persistence mechanism that is essential for recovery, resume, and audit. The kernel's integrity guarantee depends on the checkpoint model's consistency and atomicity guarantees.

**Specific Cross-References:**
- RUNTIME_KERNEL.md Section 2.1: Runtime layer responsibilities include state persistence — creating consistent checkpoints and recovering from them. CHECKPOINT_MODEL.md specifies how this responsibility is fulfilled.
- RUNTIME_KERNEL.md Section 2.2: Runtime layer reads from but does not write to the Knowledge Layer. Checkpoint data is runtime-layer state, not knowledge-layer state.
- RUNTIME_KERNEL.md Section 3: Kernel coordinates ten runtime subsystems. Checkpoint System (RT-05) is one of these ten.

---

### OEDEO_RUNTIME.md

**Document ID:** ALR-OEDEO-RT-001

**Relationship:** OEDEO_RUNTIME.md defines the Observe-Evaluate-Decide-Execute loop that governs every stateful operation in the runtime. The checkpoint system operates within this loop. Checkpoint creation is an OEDEO cycle where the Checkpoint System Observes state categories from the State Repository, Evaluates consistency, Decides on verification status, and Executes the checkpoint write. Checkpoint restore is similarly an OEDEO cycle where the Checkpoint System Observes the checkpoint index and catalog, Evaluates integrity, Decides on restore eligibility, and Executes state delivery. The checkpoint model's deterministic and observable properties are derived from the OEDEO contract.

**Specific Cross-References:**
- OEDEO_RUNTIME.md Section 2, Principle 1: Every runtime action is an OEDEO cycle. Checkpoint creation and restore are OEDEO cycles.
- OEDEO_RUNTIME.md Section 2, Principle 7: Subsystems own their cycles. The Checkpoint System owns its checkpoint creation and restore cycles.
- OEDEO_RUNTIME.md Section 3: Phase specification for Observe, Evaluate, Decide, and Execute. The checkpoint lifecycle stages (PREPARING, SAVING, VERIFYING, COMPLETED) map to these phases.

---

### STATE_MACHINE.md

**Document ID:** ALR-SM-001

**Relationship:** STATE_MACHINE.md defines the Execution Engine state machine, including the CHECKPOINTING state from which checkpoints are created. The CHECKPOINTING state is entered from RUNNING (when a step boundary checkpoint is triggered) or from PAUSED (when a pause-time checkpoint is triggered). The checkpoint model specifies what happens during the CHECKPOINTING state — the Checkpoint System captures state, writes it to persistent storage, verifies integrity, and indexes the checkpoint. The state machine defines the allowable transitions into and out of CHECKPOINTING, and the checkpoint model defines the operational behavior within those transitions.

STATE_MACHINE.md Section 5.5 also defines the Checkpoint System's internal state machine (CS_IDLE, CS_SAVING, CS_VERIFYING, CS_COMPLETED). The checkpoint lifecycle stages defined in CHECKPOINT_MODEL.md Section 3 map to these internal states and extend them with pre-creation and post-completion stages.

**Specific Cross-References:**
- STATE_MACHINE.md Section 2.1, CHECKPOINTING state: Defines entry conditions (from RUNNING, PAUSED), exit conditions (to RUNNING, PAUSED, FAILED, CANCELLED), and the description of what occurs during checkpointing. CHECKPOINT_MODEL.md Section 3 provides the detailed lifecycle.
- STATE_MACHINE.md Section 5.5: Checkpoint System (RT-05) internal state machine. CHECKPOINT_MODEL.md Section 3 maps lifecycle stages to these states.
- STATE_MACHINE.md Section 5.6: Recovery Manager state machine references checkpoint restore as the mechanism for recovery.

---

### RECOVERY_MODEL.md

**Relationship:** RECOVERY_MODEL.md defines the recovery protocols that the Recovery Manager uses to restore runtime integrity after failures. The recovery model depends on the checkpoint model for its fundamental mechanism: restoration from a valid checkpoint. Without the checkpoint model's consistency, atomicity, and integrity guarantees, the recovery model would lack a reliable foundation. The checkpoint model provides the Recovery Manager with the assured state snapshots that make recovery deterministic. Conversely, the recovery model defines the conditions under which checkpoint restore is initiated, the strategy for selecting which checkpoint to restore, and the verification steps that follow state restoration.

**Specific Cross-References:**
- RECOVERY_MODEL.md: Checkpoint selection strategy, restore initiation protocol, post-restore verification.
- CHECKPOINT_MODEL.md Section 8: Resume guarantees that the Recovery Model depends on for deterministic recovery.
- CHECKPOINT_MODEL.md Section 10: Checkpoint failure recovery protocols that the Recovery Model references for failure handling.

---

### MEMORY_MODEL.md

**Document ID:** ALR-MM-001

**Relationship:** MEMORY_MODEL.md defines how memory is budgeted, allocated, observed, adapted, and reclaimed during execution. The checkpoint model intersects with the memory model at two points. First, checkpoint creation consumes memory — the state data must be held in memory during the SAVING stage. The memory model defines how this memory is budgeted and how the Checkpoint System requests memory for checkpoint operations. Second, the memory model's most severe degradation level is checkpoint-then-free (MEMORY_MODEL.md Section 5), where an emergency checkpoint is created before freeing memory for other uses. This degradation path depends on the checkpoint model's ability to create checkpoints under constrained conditions.

**Specific Cross-References:**
- MEMORY_MODEL.md Section 2.1, RESERVATION: Memory budget includes allocation for checkpoint operations.
- MEMORY_MODEL.md Section 5, Degradation Paths: Checkpoint-then-free is the most severe degradation level.
- MEMORY_MODEL.md Section 4, Pressure Levels: Critical memory pressure may trigger emergency checkpoint creation.
- CHECKPOINT_MODEL.md Section 10.3: Storage exhaustion protocol for checkpoint operations.

---

### RESOURCE_MODEL.md

**Document ID:** ALR-RM-001

**Relationship:** RESOURCE_MODEL.md defines how computational resources — CPU, memory, storage, bandwidth — are observed, budgeted, adapted, and governed. Storage is the resource most directly relevant to the checkpoint model. The resource model defines how storage capacity is monitored by the Storage Monitor (HW-03), how storage pressure is detected and communicated by the Resource Observer, and how the Capability Model budgets storage for checkpoint operations. The checkpoint model depends on the resource model for storage availability information and for pressure-triggered pruning cues. The resource model depends on the checkpoint model for predictable storage consumption patterns.

**Specific Cross-References:**
- RESOURCE_MODEL.md Section 2.3, Storage: Defines storage resource monitoring and pressure levels.
- RESOURCE_MODEL.md Section 4, Pressure Detection: Resource Observer detects storage pressure and publishes ResourcePressure events.
- RESOURCE_MODEL.md Section 5, Adaptation: Storage pressure triggers checkpoint pruning and potential checkpoint frequency reduction.
- CHECKPOINT_MODEL.md Section 9.2: Pressure-triggered pruning responds to ResourcePressure events.

---

### RUNTIME_INVARIANTS.md

**Document ID:** ALR-RI-001

**Relationship:** RUNTIME_INVARIANTS.md defines the immutable rules that all runtime behavior must obey. Section 2.4 (Checkpoint Invariants) defines five invariants that are directly enforced by the checkpoint model. These invariants are not guidelines — they are architectural contracts that the checkpoint model must satisfy at all times. The checkpoint model is the operational specification that implements these invariants. Conversely, the invariants constrain the checkpoint model's design by establishing fixed boundaries that cannot be violated.

**Specific Cross-References:**
- INV-CK-001: Checkpoint Always Captures Consistent Runtime State. CHECKPOINT_MODEL.md Section 4 specifies how consistency is achieved and verified.
- INV-CK-002: Checkpoint Is Atomic. CHECKPOINT_MODEL.md Section 5 specifies how atomicity is achieved and verified.
- INV-CK-003: Checkpoint Includes All Persistent Categories. CHECKPOINT_MODEL.md Section 6.1 defines full checkpoint scope.
- INV-CK-004: Checkpoint Creation Is Non-Blocking. CHECKPOINT_MODEL.md Section 3 specifies concurrent state capture without pausing execution.
- INV-CK-005: Checkpoint Before Irreversible Operation. CHECKPOINT_MODEL.md Section 3 defines the TRIGGERED stage that responds to checkpoint-before-irreversible signals.

---

### STATE_FLOW.md

**Document ID:** ALR-SF-001

**Relationship:** STATE_FLOW.md defines every state category in the ALR system, their ownership rules, mutation rules, and persistence characteristics. The checkpoint model references STATE_FLOW.md for the authoritative list of checkpoint-persistent state categories, the ownership matrix, and the state mutation rules that govern how state is read during checkpoint creation. STATE_FLOW.md Section 5.6 defines the high-level checkpoint state lifecycle (MARK → STORE → VERIFY → INDEX → RESTORE) that the checkpoint model extends into the full nine-stage lifecycle. STATE_FLOW.md also defines the `checkpoint_list` state category that the checkpoint model uses as its index.

**Specific Cross-References:**
- STATE_FLOW.md Section 3: State categories overview — identifies which categories are checkpoint-persistent.
- STATE_FLOW.md Section 4: State ownership rules — one primary writer per category, no self-read within same cycle.
- STATE_FLOW.md Section 5.6: Checkpoint state lifecycle — the high-level MARK → STORE → VERIFY → INDEX → RESTORE flow.
- STATE_FLOW.md Section 8: State ownership matrix — Checkpoint System writes `checkpoint_list`, reads from checkpoint-persistent categories.

---

### EVENT_MODEL.md

**Document ID:** ALR-EM-001

**Relationship:** EVENT_MODEL.md defines the event types, ownership, propagation rules, and subscriber model for the ALR event system. The checkpoint model publishes two event types: `CheckpointCreated` and `CheckpointLoaded`. These events notify subscribers that a checkpoint has been created or restored, respectively. The event model's principles — events carry identifiers only, best-effort delivery, no guaranteed ordering — govern how these events are published and how subscribers must process them.

**Specific Cross-References:**
- EVENT_MODEL.md Section 4.4: `CheckpointCreated` and `CheckpointLoaded` event definitions.
- EVENT_MODEL.md Section 3: Event principles — identifiers only, best-effort delivery, no guaranteed ordering.
- EVENT_MODEL.md Section 6: Subscriber responsibilities — subscribers verify state from the State Repository upon event receipt.

---

### EXECUTION_LIFECYCLE.md

**Document ID:** ALR-ELC-001

**Relationship:** EXECUTION_LIFECYCLE.md defines the complete execution lifecycle from goal definition through reflection and completion. The checkpoint model is referenced in multiple lifecycle phases. In the PIPELINE_PLANNING phase, checkpoint directives are inserted at step boundaries based on the checkpoint model's policies. In the EXECUTION phase, checkpoints are created at step boundaries and at lifecycle transition points. In the CHECKPOINT_RESTORE alternative path, the checkpoint model's restore protocol is used to resume execution from a saved state. The execution lifecycle depends on the checkpoint model for its resilience and controllability guarantees — a lifecycle without checkpoints could not survive interruption.

**Specific Cross-References:**
- EXECUTION_LIFECYCLE.md Section 2.5, PIPELINE_PLANNING: Checkpoint directives inserted at step boundaries following CHECKPOINT_MODEL.md guidelines.
- EXECUTION_LIFECYCLE.md Section 2.7, EXECUTION: Checkpoints created on step completion following checkpoint model policies.
- EXECUTION_LIFECYCLE.md Section 3.6, CHECKPOINT_RESTORE: Complete restore protocol that references checkpoint model for checkpoint location, verification, and state application.
- EXECUTION_LIFECYCLE.md Section 7.6: Cross-reference to CHECKPOINT_MODEL.md as the specification for checkpoint operations within the lifecycle.

---

*End of CHECKPOINT_MODEL.md — Autonomous Learning Runtime v1.0*
