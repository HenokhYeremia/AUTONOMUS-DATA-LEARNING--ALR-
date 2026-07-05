# RECOVERY MODEL
## Failure Classification, Recovery Taxonomy, and Execution Integrity — Autonomous Learning Runtime v1.0

**Document classification:** Runtime Specification
**Architecture status:** FROZEN — SAS v1.0
**Blueprint status:** APPROVED — SBRC v1.0
**Runtime document series:** RECOVERY_MODEL.md
**Primary subsystem:** RT-06 Recovery Manager
**Related state categories:** `recovery_status` (session), `execution_state` (session + checkpoint), `checkpoint_list` (persistent)
**Related events:** FailureDetected, RecoveryStarted, RecoveryCompleted, RecoveryFailed
**Writing style:** Professional Runtime Specification

---

## 1. Purpose

A formal recovery model is necessary for the Autonomous Learning Runtime because failure in an autonomous system is not exceptional — it is inevitable. The ALR executes learning pipelines across diverse hardware configurations, on variable datasets, under resource constraints that change during execution, and through a multi-layered architecture of loosely coupled subsystems. Every layer, every communication path, and every state transition is a potential failure surface. Without a formally defined recovery model, each failure would require ad-hoc handling, producing inconsistent behavior, unrecoverable state corruption, and ultimately untrustworthy operation.

The recovery model serves seven foundational purposes in the ALR architecture:

**Deterministic Failure Response.** Every failure, regardless of type, source, or severity, must trigger a response that is a deterministic function of the failure classification, the current runtime state, and the recovery policy. Given identical failure conditions and identical runtime state, the recovery response must be identical across every occurrence. This determinism is the foundation of predictable autonomous behavior — users and auditors must be able to understand exactly what the runtime will do when a specific failure occurs, and the runtime must do it every time.

**Execution Integrity Preservation.** The recovery model is the architectural mechanism that preserves execution integrity across failure events. Integrity means that after recovery, the runtime is in a state that is valid, consistent, and traceable to a prior correct state. Recovery never creates new state, never loses user data, and never produces a runtime configuration that did not exist before the failure. Integrity preservation is the non-negotiable guarantee that distinguishes the ALR from systems that treat recovery as a best-effort repair operation.

**Bounded Recovery Duration.** Every recovery operation has a defined maximum duration. The recovery time objective (RTO) is specified per failure type, per recovery strategy, and per runtime state size. The runtime must achieve recovery within this bound or declare the recovery failed. Bounded recovery ensures that users are never left waiting indefinitely for a recovery operation and that the runtime can escalate to alternative recovery strategies when the primary strategy exceeds its time budget.

**Observable Recovery Process.** Every stage of the recovery lifecycle — detection, assessment, decision, preparation, execution, verification, completion, and failure — publishes events and updates state categories in the State Repository. The recovery process is fully observable by the user, by monitoring subsystems, and by audit tools. Recovery is not a hidden internal process; it is a transparent operation that the user can inspect, understand, and, where the recovery policy permits, influence.

**Explainable Recovery Decisions.** Every recovery decision — which strategy was selected, why it was selected, what checkpoint was restored, what corrective action was taken — must be explainable to the user in plain language. The Recovery Manager produces explanations through the Runtime Explanation Generator, ensuring that the user understands what went wrong, what the runtime did about it, and what the implications are for their learning goal. Recovery explainability is a component of the Learning Bridge principle: every autonomous action must be comprehensible to the learner.

**Failure Containment.** The recovery model defines failure boundaries that prevent cascading failures. A failure in one subsystem, one state category, or one pipeline step must not automatically propagate to unrelated subsystems or state categories. The recovery model defines containment zones — sets of subsystems and state categories that are affected by a failure — and ensures that recovery within a containment zone does not affect systems outside the zone. Containment is the architectural mechanism that limits the blast radius of every failure.

**Architectural Accountability.** The recovery model assigns clear ownership for every aspect of failure handling. The Recovery Manager owns recovery coordination. Subsystems own failure detection within their domain. The Checkpoint System owns state restoration. The Execution Engine owns re-execution. This ownership structure ensures that every recovery action has a designated responsible subsystem, that no recovery action falls through a gap between subsystem responsibilities, and that the Recovery Manager serves as the coordinating authority rather than the executor of all recovery actions.

The recovery model does not specify implementation details, data structures, APIs, or code. It defines the conceptual architecture of recovery — the failure taxonomy, the recovery taxonomy, the recovery lifecycle, the ownership model, the boundaries, the guarantees, the quality attributes, and the cascading failure protocol.

---

## 2. Failure Taxonomy

Every failure that the runtime may encounter is classified according to a two-dimensional taxonomy: failure category (the domain in which the failure occurs) and failure type (the specific failure condition within that category). Each failure type is assigned a severity level, a detection method, the set of affected state categories, the set of affected subsystems, and a set of applicable recovery strategies. This taxonomy ensures that every possible failure maps to a defined recovery response with no ambiguity and no unhandled cases.

### 2.1 Resource Failures

Resource failures arise when the hardware resources required for execution are insufficient, unavailable, or degraded below the minimum threshold for safe operation. These failures are distinguished from normal resource pressure by severity — resource failures represent conditions that prevent execution from proceeding, whereas resource pressure represents conditions that trigger adaptive degradation.

#### Out of Memory

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_RES_OOM` |
| **Severity** | FATAL |
| **Detection method** | The Memory Manager (RT-07) detects that an allocation request cannot be satisfied from the available memory budget, or the Memory Monitor (HW-02) reports that system-wide available memory has fallen below the EXHAUSTED threshold (5% of total RAM). The Memory Manager publishes a `FailureDetected` event with type `OUT_OF_MEMORY` when it cannot grant an allocation request even after triggering all available reclamation and degradation measures. |
| **Affected state categories** | `execution_state` (current step context may be lost), `memory_allocation` (budget exhausted), `step_status` (current step fails), `recovery_status` (updated with failure context) |
| **Affected subsystems** | Execution Engine (RT-04) — current step fails; Memory Manager (RT-07) — budget exhausted; Scheduler (RT-02) — step dispatch blocked; Visualization Manager (RT-08) — may lose chart data |
| **Recovery strategy** | RESTORE from last checkpoint with reduced memory budget, or DEGRADE_CONTINUE if degradation was not yet at maximum. If no checkpoint exists or memory pressure is system-wide and unrecoverable, the failure is irrecoverable and requires ABANDON_PIPELINE with user notification. |

#### CPU Exhaustion (Starvation)

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_RES_CPU_STARVATION` |
| **Severity** | CRITICAL |
| **Detection method** | The CPU Monitor (HW-01) reports that the runtime's allocated threads are not making progress for a sustained period despite having work to dispatch. The Resource Observer (RT-03) detects that the OEDEO cycle heartbeat has missed two consecutive deadlines. The Execution Engine detects that a step's execution duration has exceeded its maximum allowed wall-clock time by a factor of three or more without completing. |
| **Affected state categories** | `execution_state` (step execution stalls), `execution_metrics` (elapsed time exceeds budget), `recovery_status` (updated with failure context) |
| **Affected subsystems** | Execution Engine (RT-04) — stalled step; Scheduler (RT-02) — dispatch blocked; Runtime Kernel — OEDEO cycle may stall |
| **Recovery strategy** | DEGRADE_CONTINUE by reducing thread count, disabling parallel operations, and reducing observation frequency. If starvation persists, RETRY with increased resource allocation after a backoff period. If starvation is caused by external process contention, NOTIFY_USER to close competing applications. |

#### Storage Full

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_RES_STORAGE_FULL` |
| **Severity** | FATAL |
| **Detection method** | The Storage Monitor (HW-03) reports that available disk space has fallen below the EXHAUSTED threshold (1 GB or 5% of partition, whichever is smaller). A write operation to persistent storage (checkpoint, log, workspace artifact) fails with a disk-full error. The Checkpoint System reports that it cannot complete a checkpoint write. |
| **Affected state categories** | `storage_metrics` (capacity exhausted), `checkpoint_list` (may be incomplete), `recovery_status` (updated with failure context) |
| **Affected subsystems** | Checkpoint System (RT-05) — cannot write checkpoints; Workspace Manager (UL-01) — cannot save workspace state; Recovery Manager (RT-06) — may not be able to create recovery checkpoints |
| **Recovery strategy** | ABANDON_PIPELINE with preservation of all in-memory results. The runtime cannot safely continue without storage for checkpoints and logs. NOTIFY_USER with storage reclamation options. If sufficient space is reclaimed externally, RESTORE from last valid checkpoint. |

#### GPU Unavailable

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_RES_GPU_UNAVAILABLE` |
| **Severity** | CRITICAL |
| **Detection method** | The GPU Abstraction (HW-05) detects that a previously available GPU is no longer accessible — driver failure, physical disconnection, or resource contention from another process. The Resource Observer (RT-03) detects that GPU metrics have ceased updating. A pipeline step that requires GPU acceleration fails to initialize its GPU context. |
| **Affected state categories** | `capability` (GPU capability removed), `execution_state` (current step may fail or require fallback), `recovery_status` (updated with failure context) |
| **Affected subsystems** | Execution Engine (RT-04) — GPU-dependent steps fail; Pipeline Planner (RT-01) — may need to re-plan without GPU; Scheduler (RT-02) — must avoid dispatching GPU steps |
| **Recovery strategy** | FALLBACK_STRATEGY with user approval. The Recovery Manager determines whether a CPU-based fallback exists for the affected pipeline steps. If a fallback exists, the user is notified and asked to approve the strategy change to CPU-only execution. If no fallback exists or the user declines, ABANDON_PIPELINE. |

#### Bandwidth Exhaustion

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_RES_BANDWIDTH_EXHAUSTION` |
| **Severity** | RECOVERABLE |
| **Detection method** | The I/O Scheduler (HW-06) reports that I/O queues are saturated and pending operations are accumulating faster than they can be completed. The Storage Monitor (HW-03) reports that I/O latency exceeds 10x the baseline for a sustained period. A pipeline step that depends on I/O throughput is making no measurable progress. |
| **Affected state categories** | `storage_metrics` (latency and queue depth), `execution_metrics` (step duration exceeds estimate), `step_status` (current step blocked on I/O), `recovery_status` (updated with failure context) |
| **Affected subsystems** | Execution Engine (RT-04) — I/O-bound step stalls; Dataset Discovery (KE-01) — dataset loading delayed; Checkpoint System (RT-05) — checkpoint writes delayed |
| **Recovery strategy** | DEGRADE_CONTINUE by reducing I/O intensity: increase checkpoint interval, reduce logging verbosity, defer non-essential write operations. If bandwidth exhaustion is caused by external processes, NOTIFY_USER. If the condition persists, RETRY with extended timeout at the next step boundary. |

### 2.2 Execution Failures

Execution failures occur during the computational execution of pipeline steps. These failures arise from the data being processed, the algorithms being applied, or the computational environment in which execution occurs.

#### Numerical Instability (NaN, Divergence)

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_EXEC_NUMERICAL` |
| **Severity** | CRITICAL |
| **Detection method** | The Execution Engine (RT-04) detects that a computation has produced NaN (Not a Number) or Inf (Infinity) values in model parameters, loss functions, or evaluation metrics. The Execution Engine detects that a convergence monitor has exceeded its maximum iteration bound without converging, or that loss values are increasing monotonically beyond a defined threshold. The detection occurs during the Execute phase of the OEDEO cycle, before the values propagate to downstream steps. |
| **Affected state categories** | `execution_state` (current step produces invalid numerical state), `execution_metrics` (metrics contain NaN or Inf), `step_status` (current step may be marked as failed), `recovery_status` (updated with failure context) |
| **Affected subsystems** | Execution Engine (RT-04) — executing step produces invalid output; Runtime Explanation Generator (RT-09) — may attempt to explain invalid metrics |
| **Recovery strategy** | RESTORE_ADAPT from last checkpoint with corrective action: gradient clipping, precision reduction, or algorithm parameter adjustment. The Recovery Manager selects the corrective action based on the failure context — if the NaN originated from a gradient explosion, gradient clipping is applied; if from a division by zero in a normalization step, a stability epsilon is added. Recovery is attempted once with the corrective action; if the failure recurs, the strategy escalates to FALLBACK_STRATEGY with user approval. |

#### Algorithm Timeout

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_EXEC_TIMEOUT` |
| **Severity** | RECOVERABLE |
| **Detection method** | The Execution Engine (RT-04) maintains a per-step deadline derived from the step's estimated duration and a configurable timeout multiplier (default: 3x estimated duration). If the step has not completed by the deadline, the Execution Engine declares a timeout. The Runtime Kernel also enforces a global execution timeout per pipeline phase. |
| **Affected state categories** | `execution_state` (step exceeds time budget), `execution_metrics` (elapsed time recorded), `step_status` (step marked as timed out), `recovery_status` (updated with failure context) |
| **Affected subsystems** | Execution Engine (RT-04) — step timed out; Scheduler (RT-02) — downstream steps delayed; Runtime Kernel — timeout enforcement triggered |
| **Recovery strategy** | RETRY with extended timeout (2x original timeout). If the step times out again, the Recovery Manager evaluates whether the step is skippable (ABANDON_STEP) or whether the algorithm needs simplification (DEGRADE_CONTINUE). If the timeout is caused by resource contention, the Scheduler is instructed to reduce concurrent operations. After three consecutive timeouts on the same step, the strategy escalates to ABANDON_PIPELINE. |

#### Data Corruption

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_EXEC_DATA_CORRUPTION` |
| **Severity** | FATAL |
| **Detection method** | The Execution Engine (RT-04) detects that a dataset read operation returned data that fails structural validation — schema violations, encoding errors, unexpected null values in non-nullable fields, or checksum mismatches for cached data. The Profiler (KE-02) detects that previously valid profiling results are no longer consistent with the source dataset. The State Repository detects that a checksum-verified state category has been read with a checksum mismatch. |
| **Affected state categories** | `dataset_profile` (profile may be invalid), `execution_state` (current step consumes corrupted data), `step_status` (step may be marked as failed), `recovery_status` (updated with failure context) |
| **Affected subsystems** | Execution Engine (RT-04) — step consumes corrupted input; Dataset Discovery (KE-01) — dataset validation fails; Profiler (KE-02) — profile may be stale or invalid; State Repository — checksum verification fails |
| **Recovery strategy** | RESTORE from last checkpoint, then re-read and re-validate the dataset. If data corruption is persistent (the same corruption is detected after restore), the failure is irrecoverable by the runtime — the dataset has been externally modified. NOTIFY_USER with details of the corruption. The runtime preserves the corrupted-state diagnostic snapshot for user inspection. |

#### Dimension Mismatch

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_EXEC_DIMENSION` |
| **Severity** | CRITICAL |
| **Detection method** | The Execution Engine (RT-04) detects that the dimensionality of input data does not match the dimensionality expected by the current pipeline step. Common examples: feature matrix has 47 columns but the model expects 50; target vector length does not match the number of samples in the feature matrix; a matrix multiplication encounters incompatible inner dimensions. Detection occurs during parameter binding at step dispatch. |
| **Affected state categories** | `execution_state` (step fails to bind parameters), `step_status` (step marked as failed), `pipeline` (dimension expectations may be incorrect), `recovery_status` (updated with failure context) |
| **Affected subsystems** | Execution Engine (RT-04) — step fails on dimension check; Pipeline Planner (RT-01) — pipeline specification may have incorrect dimensions; Scheduler (RT-02) — dispatch blocked for affected step |
| **Recovery strategy** | RESTORE_ADAPT from last checkpoint with corrected dimension parameters. The Recovery Manager consults the Pipeline Planner to determine whether the dimension expectation or the actual data is correct. If the pipeline specification is incorrect, it is corrected and execution retried. If the data dimensions have changed (indicating potential data corruption), the failure escalates to RESTORE with data re-validation. |

#### Invalid Operation

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_EXEC_INVALID_OP` |
| **Severity** | CRITICAL |
| **Detection method** | The Execution Engine (RT-04) detects that a pipeline step has been requested to perform an operation that is invalid given its current inputs or context. Examples: applying a classification algorithm to a regression target, requesting a train/test split when the dataset has only one sample, or attempting to compute a correlation matrix on a dataset with zero variance in all features. Detection occurs during input validation at step start. |
| **Affected state categories** | `execution_state` (step aborted before execution), `step_status` (step marked as invalid), `pipeline` (operation may be invalid for the data), `recovery_status` (updated with failure context) |
| **Affected subsystems** | Execution Engine (RT-04) — step aborted; Pipeline Planner (RT-01) — pipeline step may be incorrectly specified; Knowledge Engine — strategy may be incompatible with dataset |
| **Recovery strategy** | ABANDON_STEP if the step is non-essential and downstream steps can proceed with default or null inputs. If the step is essential, RESTORE_ADAPT from checkpoint with corrected pipeline specification. If the operation represents a fundamental incompatibility between the selected strategy and the dataset, the failure escalates to FALLBACK_STRATEGY requiring user approval. |

### 2.3 State Failures

State failures occur when the runtime's state — the central architectural concept — becomes inconsistent, corrupted, or inaccessible. These failures are among the most critical because state integrity is the foundation of all runtime correctness.

#### State Inconsistency (Cross-Category Mismatch)

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_STATE_INCONSISTENCY` |
| **Severity** | FATAL |
| **Detection method** | The Observe Again phase of any OEDEO cycle detects that the versions of related state categories are inconsistent. For example, `execution_state` is at version 47 but `step_status` is at version 45, indicating that a step completed without updating execution state. The State Repository's cross-category consistency check detects that a checkpoint contains state categories whose timestamps differ by more than the allowed skew window. The Runtime Kernel detects that the global execution state category has a version that does not match the expected version based on recent events. |
| **Affected state categories** | Any state categories with version mismatches. Most commonly: `execution_state`, `step_status`, `pipeline`, `checkpoint_list`. The `recovery_status` category is updated with the inconsistency context. |
| **Affected subsystems** | All subsystems that read the affected state categories. The Execution Engine, Scheduler, and Checkpoint System are most critically affected because they depend on consistent version relationships. |
| **Recovery strategy** | RESTORE from the most recent consistent checkpoint. The Recovery Manager selects the checkpoint whose cross-category version relationships satisfy all consistency invariants. If no consistent checkpoint exists in the checkpoint list, the Recovery Manager attempts to reconstruct a consistent state from the most recent valid individual category states. If reconstruction is impossible, the failure is irrecoverable and transitions to ABANDON_PIPELINE with diagnostic state preservation. |

#### State Corruption

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_STATE_CORRUPTION` |
| **Severity** | FATAL |
| **Detection method** | A read from the State Repository returns data that fails checksum verification. A state category contains values that violate its schema (e.g., a string field where an integer is expected, a null value in a non-nullable field). The State Repository's internal consistency check detects that a state category's byte-level representation is malformed. The Recovery Manager's pre-recovery state inspection detects values in a state category that are outside the valid domain for that category. |
| **Affected state categories** | Any state category whose checksum or schema validation fails. The `recovery_status` category is updated with corruption context. |
| **Affected subsystems** | All subsystems that read the corrupted state category. The specific impact depends on which category is corrupted, but execution cannot proceed safely with corrupted state. |
| **Recovery strategy** | RESTORE from the most recent uncorrupted checkpoint. The Recovery Manager scans the checkpoint list in reverse chronological order, verifying the integrity of each checkpoint before selecting it for restoration. If all checkpoints are corrupted, the failure is irrecoverable and the runtime transitions to ABANDON_PIPELINE with preserved diagnostic state. The Recovery Manager logs the identity of the corrupted checkpoints for external analysis. |

#### State Version Conflict

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_STATE_VERSION_CONFLICT` |
| **Severity** | CRITICAL |
| **Detection method** | A subsystem attempts to write to a state category with a version number that is not exactly one greater than the current version for that category. The State Repository rejects the write and logs the version conflict. The conflict may arise from a retry mechanism that attempts to re-write an already-committed state, or from a race condition where two subsystems believe they own the same category. |
| **Affected state categories** | The specific category on which the version conflict occurred. Most commonly: `execution_state`, `step_status`, `recovery_status`. |
| **Affected subsystems** | The subsystem that attempted the conflicting write, and any subsystem that depends on the affected category's version ordering. |
| **Recovery strategy** | RETRY after re-reading the current state version. The writing subsystem re-acquires the current version and re-attempts the write with the correct version number. If the conflict recurs, the Recovery Manager assesses whether the writing subsystem is the correct owner of the category. If ownership is ambiguous, RESTORE from the last checkpoint to reset version sequences. |

#### State Read Failure

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_STATE_READ_FAILURE` |
| **Severity** | RECOVERABLE |
| **Detection method** | A subsystem's Observe phase attempts to read a state category from the State Repository, but the read fails to return data within the configured timeout. The State Repository reports that the requested state category is not found (has not been initialized or has been deleted). The State Repository reports that the requesting subsystem does not have read authorization for the requested category. |
| **Affected state categories** | The category that the subsystem attempted to read. The `recovery_status` category is updated with the read failure context. |
| **Affected subsystems** | The subsystem that experienced the read failure. The impact depends on the criticality of the unreadable state to the subsystem's OEDEO cycle. |
| **Recovery strategy** | RETRY with backoff (1s, 2s, 4s). If the category is not found, the Recovery Manager determines whether the category should exist (based on the current lifecycle phase) and, if so, initializes it to a default safe state. If the category is authorization-blocked, the Recovery Manager verifies the subsystem's authorization and corrects it if necessary. After three consecutive read failures, the strategy escalates to RESTORE. |

### 2.4 Checkpoint Failures

Checkpoint failures occur when the Checkpoint System cannot successfully create, verify, or restore a checkpoint. These failures are critical because checkpoints are the foundation of the recovery guarantee — without reliable checkpoints, all RESTORE-based recovery strategies are unavailable.

#### Checkpoint Write Failure

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_CKPT_WRITE` |
| **Severity** | CRITICAL |
| **Detection method** | The Checkpoint System (RT-05) attempts to persist a checkpoint but encounters an I/O error during the write operation. The write fails at any stage: MARK (state capture), STORE (persist to disk), VERIFY (checksum computation), or INDEX (checkpoint list update). The Storage Monitor (HW-03) reports insufficient capacity for the checkpoint. The Checkpoint System's write cache encounters an unrecoverable error. |
| **Affected state categories** | `checkpoint_list` (may be missing the new checkpoint entry), `execution_state` (checkpoint boundary may need to be re-established), `recovery_status` (updated with failure context) |
| **Affected subsystems** | Checkpoint System (RT-05) — checkpoint creation fails; Execution Engine (RT-04) — checkpoint boundary not persisted; Recovery Manager (RT-06) — may not have a recent checkpoint for future recovery |
| **Recovery strategy** | RETRY the checkpoint write once after a 1-second backoff. If the retry fails, the runtime continues execution without the checkpoint. The Execution Engine marks the step boundary as "uncheckpointed" and triggers another checkpoint attempt at the next step boundary. If checkpoint writes fail persistently across three consecutive step boundaries, the severity escalates to FATAL and the runtime transitions to DEGRADE_CONTINUE with reduced checkpoint frequency. |

#### Checkpoint Corruption

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_CKPT_CORRUPTION` |
| **Severity** | FATAL |
| **Detection method** | The Checkpoint System (RT-05) reads an existing checkpoint and its checksum verification fails. The checkpoint's integrity checksum, computed at creation time, does not match the checksum computed at read time. The State Repository's consistency verification detects that the checkpoint's state categories have version relationships that violate cross-category consistency invariants. |
| **Affected state categories** | `checkpoint_list` (corrupted checkpoint must be invalidated), `recovery_status` (updated with corruption context) |
| **Affected subsystems** | Checkpoint System (RT-05) — checkpoint is invalid; Recovery Manager (RT-06) — corrupted checkpoint cannot be used for recovery; all subsystems that depend on recoverability |
| **Recovery strategy** | RESTORE from the next valid checkpoint preceding the corrupted one. The Recovery Manager scans the checkpoint list in reverse chronological order from the corrupted entry, testing each checkpoint's integrity until a valid checkpoint is found. The corrupted checkpoint is marked as INVALID in the `checkpoint_list` and is excluded from future recovery consideration. If no valid checkpoint exists before the corrupted one, the failure is irrecoverable and the runtime transitions to ABANDON_PIPELINE. |

#### Checkpoint Read Failure

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_CKPT_READ` |
| **Severity** | CRITICAL |
| **Detection method** | The Checkpoint System (RT-05) attempts to read a checkpoint from persistent storage for restoration, but the read operation fails. The checkpoint file is not found at the expected location. The file system reports an I/O error during the read. The checkpoint data is truncated and cannot be fully deserialized. |
| **Affected state categories** | `checkpoint_list` (attempted checkpoint may be marked as unreadable), `recovery_status` (updated with failure context) |
| **Affected subsystems** | Checkpoint System (RT-05) — restore operation blocked; Recovery Manager (RT-06) — cannot execute RESTORE strategy |
| **Recovery strategy** | RETRY the read operation once with a 1-second backoff. If the retry fails, the checkpoint is marked as UNREADABLE in the checkpoint list. The Recovery Manager falls back to the next valid checkpoint in the list. If no checkpoint is readable, the failure is irrecoverable and the runtime transitions to ABANDON_PIPELINE with diagnostic state capture. |

#### Checkpoint Index Corruption

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_CKPT_INDEX_CORRUPTION` |
| **Severity** | FATAL |
| **Detection method** | The `checkpoint_list` state category in the State Repository has been corrupted — entries are missing, have incorrect ordering, contain invalid checkpoint identifiers, or have version numbers that do not match the checkpoint files on disk. The Checkpoint System detects that the in-memory index differs from the on-disk index after a consistency scan. The Recovery Manager detects that the checkpoint list points to checkpoint files that do not exist on disk. |
| **Affected state categories** | `checkpoint_list` (index is corrupted), `recovery_status` (updated with corruption context) |
| **Affected subsystems** | Checkpoint System (RT-05) — checkpoint index is unreliable; Recovery Manager (RT-06) — recovery decisions based on corrupted index are unsafe |
| **Recovery strategy** | RESTORE by reconstructing the checkpoint index from on-disk checkpoint files. The Checkpoint System scans the checkpoint storage directory, reads metadata from each valid checkpoint file, and rebuilds the `checkpoint_list` index. If the on-disk files are also corrupted, the Recovery Manager selects the last known valid checkpoint from the reconstructed index. If no valid checkpoint can be reconstructed, the failure is irrecoverable. |

### 2.5 Communication Failures

Communication failures occur when the runtime's three communication mechanisms — State Repository, Event Bus, and Observation — fail to deliver data or notifications between subsystems.

#### Event Delivery Failure

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_COMM_EVENT_DELIVERY` |
| **Severity** | RECOVERABLE |
| **Detection method** | A subscriber that was expected to react to an event does not produce the expected state change within the expected timeframe. The publishing subsystem observes that its event was not acknowledged by the Event Bus within the delivery timeout. The Event Bus reports that a subscriber's event queue has overflowed and events are being dropped. An event's TTL has expired before delivery. |
| **Affected state categories** | Any state category whose update depends on the undelivered event. The `recovery_status` category is updated with the delivery failure context. |
| **Affected subsystems** | The subscriber that missed the event, and any subsystem that depends on the subscriber's reaction to the event. The specific impact depends on which event was not delivered. |
| **Recovery strategy** | RETRY by republishing the event. If the event is transient (not persisted in the State Repository), the publishing subsystem re-publishes the event once. If delivery fails again, the subscriber is expected to detect the missed event during its next OEDEO cycle through state observation (the Observe phase). Persistent events (recorded in the State Repository) are detected on the next Observe cycle regardless of delivery. No further recovery action is needed for isolated event delivery failures. |

#### State Repository Unavailability

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_COMM_SR_UNAVAILABLE` |
| **Severity** | FATAL |
| **Detection method** | A subsystem's read or write request to the State Repository fails to complete within the configured timeout. The State Repository reports that it has entered a fault state (internal error, storage backend failure, or resource exhaustion). The Runtime Kernel detects that the State Repository's heartbeat has stopped updating. Multiple subsystems report concurrent failures to access the State Repository. |
| **Affected state categories** | All state categories are potentially affected because the State Repository is the single source of truth for all runtime state. |
| **Affected subsystems** | All subsystems. The State Repository is the central state storage for the entire runtime. Its unavailability halts all runtime activity. |
| **Recovery strategy** | RESTORE from the most recent checkpoint. The runtime cannot recover without the State Repository. The Recovery Manager coordinates a full runtime restart from the last valid checkpoint. The State Repository is re-initialized from the checkpoint data. If the unavailability is caused by a persistent storage failure, the runtime transitions to ABANDON_PIPELINE with preserved in-memory state (if a crash dump can be created). |

#### Observation Timeout

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_COMM_OBSERVATION_TIMEOUT` |
| **Severity** | RECOVERABLE |
| **Detection method** | A subsystem's Observe phase does not complete within the configured observation timeout. The Observation mechanism (state read or event polling) blocks for longer than the maximum allowed duration. The subsystem's OEDEO cycle is stalled waiting for observation data. |
| **Affected state categories** | The category being observed when the timeout occurred. The `recovery_status` category is updated with the timeout context. |
| **Affected subsystems** | The subsystem whose Observe phase timed out. The impact depends on the criticality of the observation to the subsystem's OEDEO cycle. |
| **Recovery strategy** | RETRY the observation once. If the timeout recurs, the subsystem skips the current OEDEO cycle and retries on the next cycle. If observation timeouts persist, the subsystem enters a reduced-functionality mode where it operates on its most recently observed state (stale but safe). After five consecutive timeouts, the subsystem reports a `FailureDetected` event with severity CRITICAL. |

### 2.6 External Failures

External failures originate outside the runtime's direct control. They arise from the environment in which the runtime operates — the file system, external services, and user actions.

#### Dataset File Modification During Execution

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_EXT_DATASET_MODIFIED` |
| **Severity** | FATAL |
| **Detection method** | The Dataset Discovery (KE-01) detects that the dataset file's modification timestamp has changed since the dataset was profiled. The Profiler (KE-02) detects that the dataset's schema or content no longer matches the profile. The Execution Engine detects that a re-read of the dataset returns different data than was read during profiling. The checksum of the dataset file no longer matches the checksum recorded in `dataset_metadata`. |
| **Affected state categories** | `dataset_metadata` (metadata may be stale), `dataset_profile` (profile may be invalid), `pipeline` (pipeline may be based on stale profile), `execution_state` (current step may consume modified data), `recovery_status` (updated with modification context) |
| **Affected subsystems** | Dataset Discovery (KE-01) — dataset changed; Profiler (KE-02) — profile invalidated; Pipeline Planner (RT-01) — pipeline may be invalid for modified data; Execution Engine (RT-04) — execution may produce incorrect results |
| **Recovery strategy** | ABANDON_PIPELINE. The runtime cannot continue safely because the foundation of all decisions — the dataset profile — has been invalidated. The runtime preserves all partial results computed before the modification was detected. The Recovery Manager NOTIFY_USER with details of the modification, including the before-and-after timestamps. The user must re-initiate the goal with the modified dataset to proceed. |

#### Dataset File Deletion

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_EXT_DATASET_DELETED` |
| **Severity** | FATAL |
| **Detection method** | The Dataset Discovery (KE-01) attempts to re-read the dataset file and receives a file-not-found error. A pipeline step that requires dataset access finds that the dataset path no longer exists. The file system returns an error indicating the file has been deleted. |
| **Affected state categories** | `dataset_metadata` (dataset reference is now invalid), `dataset_profile` (profile has no backing data), `pipeline` (pipeline cannot execute without data), `execution_state` (current step fails on data access), `recovery_status` (updated with deletion context) |
| **Affected subsystems** | Dataset Discovery (KE-01) — dataset not found; Profiler (KE-02) — profile is orphaned; Execution Engine (RT-04) — step fails on data access; Pipeline Planner (RT-01) — pipeline is not executable |
| **Recovery strategy** | ABANDON_PIPELINE. The runtime cannot operate without the dataset. All execution is halted. A checkpoint of the current state is created if the dataset deletion was detected during execution (to preserve any results computed before the deletion). The Recovery Manager NOTIFY_USER with details of the deletion. The user must restore the dataset file or select an alternative dataset. |

#### Knowledge Pack Corruption

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_EXT_KNOWLEDGE_PACK_CORRUPTION` |
| **Severity** | CRITICAL |
| **Detection method** | The Knowledge Engine (KE-01) loads a knowledge pack (rule set, strategy template, or configuration) and detects that its integrity checksum does not match the expected value. A knowledge pack file fails to parse or deserialize correctly. A rule in the knowledge pack references a strategy or configuration that does not exist. A knowledge pack version is incompatible with the current runtime version. |
| **Affected state categories** | `activated_rules` (rules may be incomplete or invalid), `ranked_strategies` (strategies may reference corrupted templates), `recovery_status` (updated with corruption context) |
| **Affected subsystems** | Knowledge Engine (all sub-subsystems: Rule Engine, Scorer, Ranker, Knowledge Explanation Generator) — knowledge base is compromised; Pipeline Planner (RT-01) — strategy templates may be invalid |
| **Recovery strategy** | FALLBACK_STRATEGY. The runtime falls back to a built-in default knowledge pack that provides a minimal set of rules and strategies. The Knowledge Engine is re-initialized with the fallback pack. The user is NOTIFY_USER about the knowledge pack corruption and the fallback activation. If the fallback pack is also unavailable or corrupted, the runtime cannot operate and transitions to ABANDON_PIPELINE. |

#### LLM Unavailability (Non-Critical)

| Attribute | Specification |
|-----------|---------------|
| **Failure ID** | `F_EXT_LLM_UNAVAILABLE` |
| **Severity** | WARNING |
| **Detection method** | The Knowledge Explanation Generator (KE-06) or Runtime Explanation Generator (RT-09) attempts to submit an LLM enhancement request, but the LLM service does not respond within the configured timeout. The LLM service returns an HTTP error (5xx, 429 rate limit). The LLM service is not configured or not reachable at startup. The LLM enhancement budget (tokens, time, cost) has been exhausted. |
| **Affected state categories** | `pre_execution_explanations` (LLM-enhanced explanations are missing; template-based explanations are still present), `runtime_explanations` (LLM-enhanced runtime explanations are missing) |
| **Affected subsystems** | Knowledge Explanation Generator (KE-06) — LLM enhancement unavailable; Runtime Explanation Generator (RT-09) — LLM enhancement unavailable; Educational Experience Integrator (UL-06) — LLM-enhanced report content missing |
| **Recovery strategy** | DEGRADE_CONTINUE by using template-based explanations only. The LLM enhancement path is disabled for the remainder of the session. The runtime continues normal operation with reduced explanation quality. The Runtime Explanation Generator informs the user that LLM-enhanced explanations are unavailable. No checkpoint restoration or pipeline modification is needed. This failure is non-critical and does not affect execution correctness. |

---

## 3. Recovery Taxonomy

The recovery taxonomy classifies every recovery strategy that the Recovery Manager may select. Each strategy is defined by its operational semantics, the conditions under which it is selected, its success criteria, its failure behavior, its user notification requirements, and the events it publishes.

### 3.1 RETRY

| Attribute | Specification |
|-----------|---------------|
| **Strategy ID** | `S_RETRY` |
| **Description** | Re-execute the failed operation without modification. The operation is retried with identical parameters, on identical data, using the same algorithm configuration. RETRY is the simplest recovery strategy and is applicable only to transient failures — failures caused by temporary conditions that are unlikely to persist across retry attempts. |
| **When used** | RETRY is selected when the failure is classified as transient and the retry count for the current operation has not exceeded the maximum retry limit (default: 3). Transient failures include: communication timeouts, temporary resource contention, transient I/O errors, race conditions, and temporary service unavailability. RETRY is the default strategy for all RECOVERABLE-severity failures unless the failure type explicitly requires a different strategy. |
| **Success criteria** | The operation completes successfully within the retry attempt. The operation produces output that passes all validation checks (structural validation, dimension checks, numerical stability checks). The operation completes within the retry timeout (1.5x the original timeout). |
| **Failure behavior** | The retry count for the operation is incremented. If the retry count is below the maximum, the operation is retried after a backoff interval (1s, 2s, 4s — exponential backoff). If the maximum retry count is reached, the failure is escalated from RECOVERABLE to CRITICAL severity, and the Recovery Manager selects an alternative recovery strategy (typically RESTORE or ABANDON_STEP). |
| **User notification** | No user notification for the first retry. After the second retry, the Runtime Explanation Generator may inform the user that a transient failure is being retried. After all retries are exhausted and the failure escalates, mandatory user notification is triggered by the escalated strategy. |
| **Events published** | No events are published for individual retry attempts. If the RETRY strategy is the primary strategy selected by the Recovery Manager, a `RecoveryStarted {strategy: RETRY}` event is published. If RETRY succeeds, `RecoveryCompleted` is published. If RETRY fails and escalation occurs, the escalated strategy publishes its own events. |

### 3.2 RESTORE

| Attribute | Specification |
|-----------|---------------|
| **Strategy ID** | `S_RESTORE` |
| **Description** | Restore the runtime state from the most recent valid checkpoint, then re-execute all operations from the checkpoint forward. RESTORE is the primary recovery strategy for state-related failures — state corruption, state inconsistency, and state version conflicts. RESTORE undoes all execution progress made after the checkpoint and re-executes it from a known-good state. |
| **When used** | RESTORE is selected when the failure involves state corruption, state inconsistency, or any condition where the current runtime state is invalid or suspect. RESTORE is also selected as the fallback for RETRY when transient failures persist beyond the maximum retry count. RESTORE is selected for all FATAL-severity state failures unless the failure type explicitly requires a different strategy. |
| **Success criteria** | The checkpoint is successfully read from persistent storage. The checkpoint passes integrity verification (checksum match) and consistency verification (cross-category version consistency). The restored state is accepted by the State Repository. Re-execution from the checkpoint proceeds without encountering the original failure. |
| **Failure behavior** | If the primary checkpoint (most recent) fails integrity or consistency verification, the Recovery Manager falls back to the next most recent checkpoint. This fallback chain continues until a valid checkpoint is found or the checkpoint list is exhausted. If no valid checkpoint exists, RESTORE fails and the strategy escalates to ABANDON_PIPELINE. |
| **User notification** | Mandatory. The Runtime Explanation Generator informs the user that a failure occurred, that the runtime has restored state from a checkpoint, and what progress has been lost (the difference between the checkpoint and the failure point). The explanation includes the checkpoint identifier and timestamp. |
| **Events published** | `RecoveryStarted {strategy: RESTORE, checkpoint_id}` is published when RESTORE is selected. `RecoveryProgress` events are published during checkpoint restoration and re-execution. `RecoveryCompleted {checkpoint_id, steps_recovered}` is published on success. `RecoveryFailed {reason: checkpoint_not_found | checkpoint_corrupted | re_execution_failed}` is published on failure. |

### 3.3 RESTORE_ADAPT

| Attribute | Specification |
|-----------|---------------|
| **Strategy ID** | `S_RESTORE_ADAPT` |
| **Description** | Restore the runtime state from the most recent valid checkpoint, apply one or more corrective actions to the execution parameters, then re-execute the failed operation with the adapted parameters. RESTORE_ADAPT differs from RESTORE in that it modifies execution parameters before re-execution — it does not simply repeat the same operation. The corrective actions are selected from a pre-defined catalog based on the failure context. |
| **When used** | RESTORE_ADAPT is selected when the failure is caused by a parameter configuration that is unsuitable for the current data or resource conditions, and the corrective action is known to address the specific failure type. Common use cases: numerical instability (add gradient clipping, add stability epsilon), dimension mismatch (correct dimension parameters), resource exhaustion (reduce batch size, reduce precision), and algorithm timeout (increase iteration limit, simplify algorithm parameters). |
| **Success criteria** | The checkpoint is successfully restored. The corrective action is applied without error. Re-execution of the failed operation with the adapted parameters completes successfully and produces valid output. The corrective action does not introduce new failures in downstream operations. |
| **Failure behavior** | If the checkpoint restoration fails, RESTORE_ADAPT falls back to standard RESTORE behavior (attempt next checkpoint). If checkpoint restoration succeeds but the corrected re-execution fails with the same failure type, the Recovery Manager may attempt an alternative corrective action (if one exists for the failure type). If the corrected re-execution fails with a different failure type, the Recovery Manager re-classifies the failure and selects a new strategy. After one retry with the same corrective action fails, RESTORE_ADAPT escalates to FALLBACK_STRATEGY. |
| **User notification** | Mandatory. The user is informed of the failure, the checkpoint being restored, the corrective action being applied, and the expected impact of the correction. The explanation is produced by the Runtime Explanation Generator in coordination with the Recovery Manager. |
| **Events published** | `RecoveryStarted {strategy: RESTORE_ADAPT, checkpoint_id, corrective_action}` is published when RESTORE_ADAPT is selected. `RecoveryProgress` events during restoration and adaptation. `RecoveryCompleted {checkpoint_id, corrective_action, result}` on success. `RecoveryFailed {reason}` on failure. |

### 3.4 DEGRADE_CONTINUE

| Attribute | Specification |
|-----------|---------------|
| **Strategy ID** | `S_DEGRADE_CONTINUE` |
| **Description** | Reduce the quality or resource consumption of the current operation and continue execution without restoring from a checkpoint. DEGRADE_CONTINUE does not undo progress — it adapts forward from the current state. Degradation follows the defined degradation path: precision reduction, batch size reduction, feature subset reduction, streaming conversion, algorithm simplification. The degradation level is determined by the severity of the failure and the current resource conditions. |
| **When used** | DEGRADE_CONTINUE is selected when the failure is resource-related (memory pressure, CPU starvation, bandwidth exhaustion) and the runtime has not yet reached the maximum degradation level. DEGRADE_CONTINUE is also selected for LLM unavailability (degrade explanation quality) and for non-critical performance degradation that does not affect correctness. DEGRADE_CONTINUE is never selected for state corruption, data corruption, or any failure that requires state restoration. |
| **Success criteria** | The degradation action is applied without error. The current operation continues to make progress after degradation. Resource consumption after degradation is within the available budget. The operation produces valid output at the degraded quality level. No new failures are introduced by the degradation. |
| **Failure behavior** | If the degradation action fails to reduce resource consumption to within budget, the next degradation level is applied. If all degradation levels are exhausted and resource pressure persists, the strategy escalates to RESTORE (if state is valid) or ABANDON_STEP (if only the current step is affected). If degradation introduces a new failure (e.g., precision reduction causes numerical instability), the Recovery Manager reverts the degradation and selects an alternative strategy. |
| **User notification** | Required for degradation levels that affect result quality (Level 2 and above). The Runtime Explanation Generator explains what was degraded, why, and the expected impact on results. Level 1 degradation (precision, batch size) may be communicated silently or with a brief notification. |
| **Events published** | `RecoveryStarted {strategy: DEGRADE_CONTINUE, degradation_level}` is published when DEGRADE_CONTINUE is selected. `RecoveryProgress` events at each degradation level transition. `RecoveryCompleted {degradation_level, resource_impact}` on success. `RecoveryFailed {reason}` if degradation fails to resolve the condition. |

### 3.5 ABANDON_STEP

| Attribute | Specification |
|-----------|---------------|
| **Strategy ID** | `S_ABANDON_STEP` |
| **Description** | Skip the failed pipeline step and continue execution with the remaining pipeline. The failed step's outputs are replaced with default or null values, and downstream steps that depend on those outputs are notified of the substitution. ABANDON_STEP preserves all progress made before the failed step and allows the pipeline to complete with reduced scope. |
| **When used** | ABANDON_STEP is selected when the failed step is non-essential — the pipeline can produce meaningful results without it. Steps that are typically skippable: optional preprocessing steps (feature selection, dimensionality reduction), diagnostic or visualization steps, model comparison steps when a primary model already exists. ABANDON_STEP is never selected for essential steps that produce core pipeline outputs (model training, primary evaluation). |
| **Success criteria** | The failed step is marked as SKIPPED in the `step_status` state category. Default or null outputs are generated for the step's output contracts. Downstream steps that depend on the abandoned step receive the default outputs and adjust their behavior accordingly. The pipeline continues execution without re-executing the abandoned step. |
| **Failure behavior** | If downstream steps cannot proceed with the default outputs from the abandoned step, those steps may fail in turn. Each downstream failure is handled independently by the Recovery Manager. If a critical downstream step fails due to the abandonment, the strategy may escalate to ABANDON_PIPELINE. |
| **User notification** | Mandatory. The user is informed that a pipeline step was skipped, why it was skipped, and what the impact on results will be. The explanation includes the step identifier, the failure that caused the abandonment, and the default values substituted for the step's outputs. |
| **Events published** | `RecoveryStarted {strategy: ABANDON_STEP, step_id}` is published when ABANDON_STEP is selected. `RecoveryProgress` during step status update and downstream notification. `RecoveryCompleted {step_id, substitution_details}` on success. |

### 3.6 ABANDON_PIPELINE

| Attribute | Specification |
|-----------|---------------|
| **Strategy ID** | `S_ABANDON_PIPELINE` |
| **Description** | Terminate the entire pipeline execution, preserve all partial results that were computed before the failure, and return the runtime to a quiescent state. ABANDON_PIPELINE is the terminal recovery strategy — it is selected only when no other strategy can succeed. The runtime preserves the state at the point of failure for diagnostic purposes. |
| **When used** | ABANDON_PIPELINE is selected when: a FATAL-severity failure has no valid checkpoint for recovery (all checkpoints corrupted or absent), an external failure (dataset modification, dataset deletion) invalidates the foundation of the pipeline, a critical pipeline step fails and the step is essential (cannot be skipped), all recovery strategies have been exhausted without success, or the Recovery Manager determines that recovery would produce a state that never existed before the failure. |
| **Success criteria** | All active pipeline steps are halted at safe stopping points. Partial results from completed steps are preserved in the workspace. A final diagnostic checkpoint is created (if possible). The runtime transitions to a state where the user can inspect results, export partial artifacts, and initiate a new goal. |
| **Failure behavior** | If the pipeline cannot be halted cleanly (e.g., a step is in an unrecoverable computation), the runtime performs an emergency halt that may lose the current step's in-memory state. If the diagnostic checkpoint cannot be created, the runtime preserves whatever state is available and transitions to FAILED state. |
| **User notification** | Mandatory and detailed. The user is informed that the pipeline has been abandoned, the reason for abandonment, the list of completed and failed steps, the location of preserved partial results, and the available options (inspect partial results, modify goal, select new strategy, start new session). |
| **Events published** | `RecoveryStarted {strategy: ABANDON_PIPELINE, reason}` is published. `RecoveryProgress` during pipeline halt and state preservation. `RecoveryFailed {pipeline_id, partial_results_location}` — note that ABANDON_PIPELINE publishes a `RecoveryFailed` event even when successful because the pipeline itself was not recovered; the recovery operation "failed" in the sense that the pipeline could not be saved. |

### 3.7 FALLBACK_STRATEGY

| Attribute | Specification |
|-----------|---------------|
| **Strategy ID** | `S_FALLBACK_STRATEGY` |
| **Description** | Switch to an alternative strategy that is different from the currently executing strategy. The alternative strategy may involve a different algorithm family, a different execution approach, or a different set of assumptions about the data. FALLBACK_STRATEGY requires user approval before execution because it changes the fundamental approach to the learning goal. |
| **When used** | FALLBACK_STRATEGY is selected when: the current strategy is fundamentally incompatible with the data (invalid operation failure), numerical instability persists after RESTORE_ADAPT with corrective actions, a required hardware resource (GPU) is unavailable and CPU fallback is possible but represents a strategy change, or the Knowledge Pack used for recommendations is corrupted and the fallback pack activates a different set of strategies. FALLBACK_STRATEGY requires user approval per INV-EX-004 (Recovery Manager Never Changes Strategy Without User Approval). |
| **Success criteria** | The user approves the strategy change. The alternative strategy is loaded and validated. The pipeline is re-planned for the alternative strategy. Execution of the alternative strategy proceeds without encountering the original failure. |
| **Failure behavior** | If the user does not approve the strategy change within the configured timeout (default: 2 minutes), the Recovery Manager defaults to ABANDON_PIPELINE. If the alternative strategy also fails with the same failure type, the Recovery Manager may select a second alternative strategy (if available) or default to ABANDON_PIPELINE. |
| **User notification** | Mandatory and requires user action. The Recovery Manager, through the Runtime Explanation Generator and the Workspace Manager, presents the user with: a description of the failure, the proposed alternative strategy, an explanation of why the alternative strategy is expected to avoid the failure, the expected impact on results and resource consumption, and explicit approval buttons. |
| **Events published** | `RecoveryStarted {strategy: FALLBACK_STRATEGY, proposed_strategy}` is published. `RecoveryProgress` during user notification and approval waiting. `RecoveryCompleted {new_strategy_id}` on user approval and successful transition. `RecoveryFailed {reason: user_declined | timeout | alternative_failed}` if the fallback is not adopted or fails. |

### 3.8 NOTIFY_USER

| Attribute | Specification |
|-----------|---------------|
| **Strategy ID** | `S_NOTIFY_USER` |
| **Description** | The runtime has determined that it cannot recover from the failure autonomously. The runtime notifies the user, presents the available options, and awaits user direction. NOTIFY_USER is the ultimate escalation — it transfers decision authority from the runtime to the user. |
| **When used** | NOTIFY_USER is selected when: the failure is irrecoverable by all available recovery strategies, the failure involves external factors that the runtime cannot control (dataset modification, dataset deletion, storage full requiring external cleanup), the failure requires user judgment that the runtime cannot replicate (e.g., a corrupted knowledge pack: the user must decide whether to continue with the fallback pack or terminate), or the recovery strategy selected requires user approval (FALLBACK_STRATEGY) and presents multiple options. |
| **Success criteria** | The user acknowledges the notification and selects an option. The runtime executes the user's chosen option. If the user selects "retry" (after addressing the external cause), the runtime re-attempts the operation. If the user selects "abandon," the runtime executes ABANDON_PIPELINE. If the user selects "inspect," the runtime preserves state and enters an inspection mode. |
| **Failure behavior** | If the user does not respond within the configured timeout (default: 5 minutes), the runtime may execute a default action (typically ABANDON_PIPELINE) or repeat the notification at a lower frequency. If the user's chosen action fails, the runtime returns to NOTIFY_USER with updated context. |
| **User notification** | Mandatory and comprehensive. The notification includes: the failure type and severity, the recovery strategies attempted and their outcomes, the reason why autonomous recovery is not possible, and a set of actionable options for the user to choose from. |
| **Events published** | `RecoveryStarted {strategy: NOTIFY_USER}` is published. `RecoveryProgress` during user notification and option display. `RecoveryCompleted {user_choice}` on user response. `RecoveryFailed {reason: timeout | user_disconnect}` if the user does not respond. |

---

## 4. Recovery Lifecycle

The recovery lifecycle defines the sequential stages through which every recovery operation passes. Each stage has defined entry conditions, process, exit conditions, ownership, and observability requirements. The lifecycle ensures that recovery is systematic, auditable, and deterministic.

### 4.1 DETECTION

| Attribute | Specification |
|-----------|---------------|
| **Stage ID** | `RL_DETECTION` |
| **Description** | A failure is identified by a subsystem or by the Runtime Kernel. Detection is the entry point into the recovery lifecycle. No recovery action occurs before detection. Detection may be synchronous (the detecting subsystem immediately recognizes the failure condition) or asynchronous (the failure condition is discovered during a subsequent observation cycle). |
| **Entry conditions** | A subsystem is executing its OEDEO cycle and encounters a condition that meets one of the failure type definitions in Section 2. The Runtime Kernel's invariant monitoring detects a violation of a runtime invariant. The Recovery Manager's own monitoring (during idle cycles) detects a state anomaly. |
| **Process** | The detecting subsystem captures the failure context: the failure type identifier, the severity level, the state of the affected categories at the time of detection, the operation being performed when the failure occurred, and any diagnostic data (error messages, stack traces, metric values). The detecting subsystem publishes a `FailureDetected` event on the Event Bus with the payload constrained to 256 bytes (per INV-CM-003). The detailed failure context is written to the `recovery_status` state category and to the Decision Log. |
| **Exit conditions** | The `FailureDetected` event has been published. The failure context has been written to the State Repository. The Recovery Manager has received (or will receive on its next Observe cycle) the `FailureDetected` event. The detecting subsystem has transitioned to a safe state (typically FAILED state in the Execution Engine state machine, or paused execution for non-execution subsystems). |
| **Ownership** | The detecting subsystem owns the detection stage. The Recovery Manager is not involved until the event is published. |
| **Observability** | The `FailureDetected` event is observable by all subscribers. The failure context in `recovery_status` is readable from the State Repository. The Decision Log contains the full diagnostic context. |

### 4.2 ASSESSMENT

| Attribute | Specification |
|-----------|---------------|
| **Stage ID** | `RL_ASSESSMENT` |
| **Description** | The Recovery Manager evaluates the failure and determines the set of viable recovery strategies. Assessment is the analytical stage — no recovery actions are performed, but the foundation for the recovery decision is established. |
| **Entry conditions** | The Recovery Manager has observed the `FailureDetected` event (either through event delivery or through its next Observe cycle). The failure context is available in the State Repository. |
| **Process** | The Recovery Manager performs the following steps in order: (1) Confirm the failure by reading the affected state categories from the State Repository, ensuring the failure is genuine and not a false positive from stale observation. (2) Classify the failure against the taxonomy in Section 2, confirming the failure type and severity. (3) Determine the containment zone — which subsystems and state categories are affected by the failure and must participate in recovery. (4) Evaluate checkpoint availability — scan the `checkpoint_list` for valid checkpoints that precede the failure point. (5) Test checkpoint integrity — verify checksums and cross-category consistency for candidate checkpoints. (6) Identify viable recovery strategies from the mapping of failure types to recovery strategies defined in Section 2. (7) Rank the viable strategies by preference: the strategy with the least impact on execution progress and the highest probability of success is preferred. |
| **Exit conditions** | A ranked list of viable recovery strategies has been produced. The preferred strategy has been identified. The assessment context (failure confirmation, containment zone, checkpoint availability, viable strategies) has been written to `recovery_status`. |
| **Ownership** | The Recovery Manager (RT-06) owns the assessment stage exclusively. |
| **Observability** | The assessment results are written to `recovery_status` and are readable from the State Repository. No events are published during assessment (the assessment is internal to the Recovery Manager). |

### 4.3 DECISION

| Attribute | Specification |
|-----------|---------------|
| **Stage ID** | `RL_DECISION` |
| **Description** | The Recovery Manager selects the recovery strategy to execute. If the preferred strategy requires user approval (FALLBACK_STRATEGY), the Decision stage includes user notification and approval waiting. |
| **Entry conditions** | Assessment is complete. The ranked list of viable strategies is available in `recovery_status`. |
| **Process** | The Recovery Manager selects the highest-ranked strategy from the viable strategies list. If the selected strategy requires user approval (only FALLBACK_STRATEGY requires user approval per INV-EX-004), the Recovery Manager initiates the user notification and approval process through the Workspace Manager and Runtime Explanation Generator. If the selected strategy does not require user approval, the Recovery Manager records the decision and proceeds to the Preparation stage. The decision is recorded in `recovery_status` with the strategy identifier, the rationale for selection (why this strategy was preferred over alternatives), and the expected outcome. |
| **Exit conditions** | A recovery strategy has been selected and recorded. If user approval is required, the approval has been received or the approval waiting process has been initiated. |
| **Ownership** | The Recovery Manager (RT-06) owns the decision stage. No other subsystem participates in the decision. |
| **Observability** | The decision is written to `recovery_status`. A `RecoveryStarted` event is published with the strategy identifier. The decision rationale is available through the Runtime Explanation Generator. |

### 4.4 PREPARATION

| Attribute | Specification |
|-----------|---------------|
| **Stage ID** | `RL_PREPARATION` |
| **Description** | Resources are allocated and state is prepared for the recovery execution. Preparation ensures that the recovery operation has the resources it needs (memory, storage, checkpoint access) and that the runtime environment is ready for recovery actions. |
| **Entry conditions** | A recovery strategy has been selected and recorded. The decision has been communicated (or user approval received for FALLBACK_STRATEGY). |
| **Process** | The Recovery Manager performs the following actions based on the selected strategy: For RESTORE and RESTORE_ADAPT: verify that the target checkpoint is accessible and its integrity is confirmed, allocate memory for the restored state, notify the Checkpoint System that a restore operation is beginning, and ensure that the State Repository is ready to accept restored state. For DEGRADE_CONTINUE: verify that the degradation action is safe to apply, notify the Execution Engine that degradation parameters will be modified, and allocate any resources needed for the degradation transition. For ABANDON_STEP: verify that the step can be safely skipped (its outputs are non-essential), prepare default output values, and notify downstream subsystems. For ABANDON_PIPELINE: prepare workspace for partial results storage, allocate diagnostic checkpoint resources, and notify all subsystems of impending pipeline termination. For RETRY: verify that the retry count is below the maximum, prepare the execution context for re-execution, and clear any residual state from the failed attempt. For FALLBACK_STRATEGY: load the alternative strategy definition, validate it against the current dataset profile, and prepare the pipeline re-planning context. For NOTIFY_USER: prepare the user notification payload and the available option list. |
| **Exit conditions** | All preparation actions for the selected strategy have completed. The runtime is ready to execute the recovery. |
| **Ownership** | The Recovery Manager (RT-06) owns the preparation stage. The Checkpoint System (RT-05), Execution Engine (RT-04), and Workspace Manager (UL-01) participate as needed based on the selected strategy. |
| **Observability** | Preparation progress is written to `recovery_status`. `RecoveryProgress` events may be published for long-running preparation operations. |

### 4.5 EXECUTION

| Attribute | Specification |
|-----------|---------------|
| **Stage ID** | `RL_EXECUTION` |
| **Description** | The recovery actions are performed. This stage executes the selected recovery strategy and transforms the runtime state from the failed condition to either a recovered condition or a terminal failure condition. |
| **Entry conditions** | Preparation is complete. All resources for recovery execution are allocated. |
| **Process** | The Recovery Manager executes the selected strategy: For RETRY: the Recovery Manager instructs the Execution Engine to re-dispatch the failed step. The Execution Engine re-executes the step with identical parameters. For RESTORE: the Recovery Manager instructs the Checkpoint System to load the selected checkpoint. The Checkpoint System reads the checkpoint from persistent storage, verifies its integrity, and writes the restored state to the State Repository. For RESTORE_ADAPT: same as RESTORE, but after state restoration, the Recovery Manager applies the corrective action to the execution parameters before re-execution. For DEGRADE_CONTINUE: the Recovery Manager instructs the Execution Engine to apply the selected degradation level. The Execution Engine adjusts its execution parameters (precision, batch size, feature subset, etc.) and continues the current operation. For ABANDON_STEP: the Recovery Manager marks the step as SKIPPED in `step_status`, generates default outputs for the step's output contracts, and notifies the Scheduler to proceed to the next step. For ABANDON_PIPELINE: the Recovery Manager instructs the Execution Engine to halt all active steps, instructs the Checkpoint System to create a final diagnostic checkpoint, preserves partial results in the workspace, and transitions the runtime to a quiescent state. For FALLBACK_STRATEGY: the Recovery Manager instructs the Pipeline Planner to re-plan the pipeline with the alternative strategy. The new pipeline is generated, scheduled, and execution begins with the alternative strategy. For NOTIFY_USER: no execution action beyond user interface presentation. The runtime waits for user input. |
| **Exit conditions** | The recovery strategy has been fully executed. The runtime is in a post-recovery state. |
| **Ownership** | The Recovery Manager (RT-06) owns the execution stage. Execution actions are delegated to the appropriate subsystems: Checkpoint System for state restoration, Execution Engine for re-execution, Pipeline Planner for re-planning, Scheduler for step dispatch resumption. |
| **Observability** | `RecoveryProgress` events are published during execution. State changes are written to affected state categories. |

### 4.6 VERIFICATION

| Attribute | Specification |
|-----------|---------------|
| **Stage ID** | `RL_VERIFICATION` |
| **Description** | The post-recovery state is verified for consistency, integrity, and operational readiness. Verification ensures that the recovery operation produced a valid runtime state before the runtime resumes normal operation. |
| **Entry conditions** | Recovery execution is complete. The runtime is in a post-recovery state. |
| **Process** | The Recovery Manager performs the following verification checks, depending on the recovery strategy executed: For RESTORE and RESTORE_ADAPT: verify that the restored state matches the checkpoint checksum, verify cross-category version consistency (all related categories have consistent version relationships), verify that the restored state satisfies all runtime invariants (INV-ST-001 through INV-ST-005, INV-RC-001 through INV-RC-005), and verify that user data categories (`user_session`, `workspace_state`, `user_preferences`, `user_action_history`, `current_goal`) are unchanged and valid. For DEGRADE_CONTINUE: verify that resource consumption after degradation is within budget, verify that the current operation is making progress, and verify that no invariants are violated by the degradation. For ABANDON_STEP: verify that the step is correctly marked as SKIPPED, verify that default outputs are correctly generated and propagated, and verify that downstream steps can proceed with the substituted inputs. For ABANDON_PIPELINE: verify that all active steps have been halted, verify that partial results are correctly preserved in the workspace, and verify that the runtime can transition to a quiescent state. For RETRY: verify that the retried operation completed successfully and its output passes validation. For FALLBACK_STRATEGY: verify that the alternative strategy is correctly loaded and the pipeline is valid. For NOTIFY_USER: verify that the user notification has been delivered and user input is awaited. |
| **Exit conditions** | All applicable verification checks have passed. The post-recovery state is confirmed valid. |
| **Ownership** | The Recovery Manager (RT-06) owns the verification stage. The State Repository kernel service participates by providing integrity verification services. |
| **Observability** | Verification results are written to `recovery_status`. If verification fails, a `FailureDetected` event is published to initiate a new recovery lifecycle (secondary recovery). |

### 4.7 COMPLETION

| Attribute | Specification |
|-----------|---------------|
| **Stage ID** | `RL_COMPLETION` |
| **Description** | Recovery has succeeded. The runtime returns to normal operation. The completion stage makes the recovery outcome visible to all subsystems and to the user. |
| **Entry conditions** | Verification has passed. The post-recovery state is valid and consistent. |
| **Process** | The Recovery Manager writes the final recovery outcome to `recovery_status`: the strategy that was executed, the checkpoint that was restored (if applicable), the corrective actions that were applied (if applicable), the recovery duration, and the verification results. The Recovery Manager publishes a `RecoveryCompleted` event on the Event Bus. The Recovery Manager notifies the Runtime Explanation Generator to produce a user-facing recovery explanation. The Recovery Manager transitions the runtime to the appropriate post-recovery state: for RESTORE, RESTORE_ADAPT, and DEGRADE_CONTINUE — transition to READY state for resumption; for ABANDON_STEP — transition back to SCHEDULING or EXECUTION phase with the remaining pipeline; for ABANDON_PIPELINE — transition to FAILED or COMPLETED (with abandoned flag) depending on partial results status; for RETRY — transition back to RUNNING state; for FALLBACK_STRATEGY — transition to PIPELINE_PLANNING or PREPARING phase with the new strategy; for NOTIFY_USER — remain in a waiting state until user input is received. |
| **Exit conditions** | The `RecoveryCompleted` event has been published. The recovery explanation has been generated. The runtime has transitioned to the appropriate post-recovery operational state. |
| **Ownership** | The Recovery Manager (RT-06) owns the completion stage. The Runtime Explanation Generator (RT-09) participates in explanation generation. The Workspace Manager (UL-01) updates the workspace state. |
| **Observability** | `RecoveryCompleted` event is published. The recovery outcome is readable from `recovery_status`. The user-facing explanation is available through the Runtime Explanation Renderer. |

### 4.8 FAILURE

| Attribute | Specification |
|-----------|---------------|
| **Stage ID** | `RL_FAILURE` |
| **Description** | Recovery has failed. The runtime cannot restore valid operation through any available recovery strategy. The Recovery Manager escalates the failure to the next level — either a secondary recovery attempt or user notification. |
| **Entry conditions** | A recovery strategy has been executed and verification has failed. Alternatively, the assessment stage determined that no viable recovery strategy exists. |
| **Process** | The Recovery Manager determines the escalation path: If the recovery attempt was the first for this failure, the Recovery Manager may attempt a secondary recovery with an alternative strategy (the next strategy in the ranked list from the assessment stage). The secondary recovery returns to the Decision stage and selects the next strategy. If all strategies in the ranked list have been exhausted, the Recovery Manager escalates to NOTIFY_USER. The failure context from the primary recovery attempt is preserved and included in the `RecoveryFailed` event. The Recovery Manager checks for cascading failures (see Section 9) before declaring the recovery failure terminal. |
| **Exit conditions** | Either a secondary recovery has been initiated (return to stage RL_DECISION), or the user has been notified (execution of NOTIFY_USER strategy), or the runtime has transitioned to a terminal FAILED state (if NOTIFY_USER is also not possible). |
| **Ownership** | The Recovery Manager (RT-06) owns the failure stage and all escalation decisions. |
| **Observability** | `RecoveryFailed` event is published with the recovery ID, the failed strategy, the reason for failure, and the secondary recovery plan (if applicable). The failure outcome is written to `recovery_status`. |

---

## 5. Recovery Ownership

Recovery ownership defines which subsystem is responsible for each aspect of failure handling and recovery execution. Ownership is strict — no subsystem may perform a recovery action that belongs to another subsystem.

### 5.1 Recovery Manager (RT-06)

The Recovery Manager owns recovery coordination. This includes ownership of:

- **Recovery lifecycle management:** The Recovery Manager controls the transition through all eight recovery lifecycle stages. It determines when assessment begins, when a decision is made, when preparation is complete, when execution starts, and when verification is required. No other subsystem may initiate, modify, or terminate a recovery lifecycle.

- **Failure classification:** The Recovery Manager is the definitive classifier of failures. While any subsystem may detect a failure and publish a `FailureDetected` event, the Recovery Manager confirms the classification during the assessment stage and has the authority to re-classify a failure based on additional context.

- **Recovery strategy selection:** The Recovery Manager selects the recovery strategy from the ranked list of viable strategies. No other subsystem may override or influence this selection except through the user approval mechanism (FALLBACK_STRATEGY).

- **Escalation decisions:** The Recovery Manager determines when a recovery has failed and whether to attempt secondary recovery, escalate to NOTIFY_USER, or transition to a terminal FAILED state. Escalation decisions are exclusive to the Recovery Manager.

- **Recovery state management:** The Recovery Manager is the sole writer of the `recovery_status` state category. All recovery-related state — failure context, assessment results, strategy selection, execution progress, verification results — is written by the Recovery Manager.

### 5.2 Subsystems (Failure Detection)

Every subsystem owns failure detection within its domain. This includes:

- **Domain-specific failure detection:** Each subsystem is responsible for detecting failures that fall within its operational domain. The Memory Manager detects out-of-memory failures. The Execution Engine detects numerical instability. The Checkpoint System detects checkpoint corruption. The Resource Observer detects resource exhaustion. The State Repository detects state inconsistency.

- **Failure context capture:** When a subsystem detects a failure, it is responsible for capturing the full failure context — the state of the affected categories, the operation being performed, the metric values that triggered the detection, and any diagnostic data — and writing it to the Decision Log.

- **Safe state transition:** Upon detecting a failure, the detecting subsystem must transition itself to a safe state. For the Execution Engine, this means transitioning to FAILED state. For other subsystems, this means pausing active operations and awaiting recovery instructions.

- **Failure event publication:** The detecting subsystem must publish a `FailureDetected` event with the correct failure type, severity, and context within the 256-byte payload limit.

### 5.3 Checkpoint System (RT-05)

The Checkpoint System owns state restoration. This includes:

- **Checkpoint location and retrieval:** The Checkpoint System is the sole subsystem that can read checkpoint data from persistent storage. It locates the requested checkpoint by identifier, reads the checkpoint data, and verifies its integrity.

- **Checkpoint integrity verification:** The Checkpoint System verifies that a checkpoint's checksum matches the expected value. It also verifies that the checkpoint's state categories have consistent version relationships.

- **State transition to State Repository:** The Checkpoint System writes the restored state from the checkpoint into the State Repository. This write is coordinated with the State Repository kernel service to ensure atomicity and consistency.

- **Checkpoint index management:** The Checkpoint System updates the `checkpoint_list` to mark recovered checkpoints and to invalidate corrupted checkpoints.

### 5.4 Execution Engine (RT-04)

The Execution Engine owns re-execution. This includes:

- **Step re-dispatch:** Upon receiving a RETRY or RESTORE recovery instruction, the Execution Engine re-dispatches the failed step with the specified parameters (original or adapted).

- **Degradation implementation:** Upon receiving a DEGRADE_CONTINUE instruction, the Execution Engine applies the specified degradation level — precision reduction, batch size reduction, feature subset reduction, streaming conversion, or algorithm simplification.

- **Step abandonment:** Upon receiving an ABANDON_STEP instruction, the Execution Engine marks the step as SKIPPED and generates default outputs for the step's output contracts.

- **Pipeline halt:** Upon receiving an ABANDON_PIPELINE instruction, the Execution Engine halts all active steps at safe stopping points.

### 5.5 Recovery Manager (Escalation Decisions)

The Recovery Manager owns all escalation decisions. This includes:

- **Secondary recovery initiation:** When a primary recovery strategy fails, the Recovery Manager decides whether to attempt a secondary recovery with an alternative strategy.

- **Maximum recovery attempt enforcement:** The Recovery Manager enforces the maximum number of recovery attempts before declaring a failure irrecoverable (see Section 9.3).

- **User notification triggering:** The Recovery Manager decides when to escalate to NOTIFY_USER, transferring decision authority from the runtime to the user.

- **Terminal failure declaration:** The Recovery Manager declares when a failure is terminal and transitions the runtime to a FAILED state from which only user intervention or system restart can recover.

---

## 6. Recovery Boundaries

Recovery boundaries define what the recovery process must not do. These boundaries are architectural invariants — they are not guidelines, recommendations, or best practices. They are binding constraints that the Recovery Manager and all participating subsystems must obey at all times during recovery.

### 6.1 Recovery Cannot Change the Selected Strategy Without User Approval

The Recovery Manager may adapt execution parameters within the bounds of the current strategy — reduce precision, adjust batch size, modify algorithm parameters, or change the feature subset. It must not change the strategy itself — the algorithm family, the target variable, the evaluation protocol, or the fundamental approach to the learning goal. Any change to the strategy requires user approval through the FALLBACK_STRATEGY mechanism and re-evaluation by the Knowledge Engine.

*Rationale:* Changing the strategy during recovery bypasses the user's informed consent and the Knowledge Engine's recommendation pipeline. The user selected a specific strategy based on recommendations and explanations. Changing it without user awareness violates the user sovereignty architectural commitment (INV-EX-004).

*Enforcement:* The Recovery Manager's recovery strategy catalog excludes strategy-change operations from all strategies except FALLBACK_STRATEGY. The FALLBACK_STRATEGY path requires explicit user approval before any strategy modification is applied. The State Repository's write-access control prevents the Recovery Manager from modifying strategy-level state categories.

### 6.2 Recovery Cannot Modify User Data

Recovery must not modify, delete, or overwrite user data — the user's goals, preferences, workspace state, action history, or any user-created artifacts. Recovery operates exclusively on runtime execution state. User data categories are excluded from checkpoint restoration and recovery adaptation.

*Rationale:* User data represents the user's intent and personalization of the runtime. Overwriting user data during recovery would destroy user settings, goal history, and workspace configuration. This violates the user sovereignty principle and the Learning Bridge commitment (INV-RC-005).

*Enforcement:* The Recovery Manager's write permissions in the State Repository explicitly exclude user data categories (`user_session`, `workspace_state`, `user_preferences`, `user_action_history`, `current_goal`). The checkpoint restoration process restores only runtime execution state categories, leaving user data categories untouched.

### 6.3 Recovery Cannot Delete Checkpoints

Recovery must not delete, modify, or invalidate checkpoints. All checkpoints that existed before recovery continue to exist after recovery. The checkpoint index is read-only during recovery operations. The only exception is marking a checkpoint as corrupted or unreadable when integrity verification fails, but this is a metadata update, not a deletion.

*Rationale:* Checkpoints are the user's safety net. Deleting or invalidating checkpoints during recovery would remove the user's ability to return to earlier states. It would also violate INV-CK-005 (Checkpoint Before Irreversible Operation) by potentially removing the only checkpoint that protects against future failures (INV-RC-004).

*Enforcement:* The Checkpoint System's persistent storage is read-only during recovery operations. The Recovery Manager has no authorization to modify checkpoint storage or the checkpoint index. The `checkpoint_list` state category is readable by the Recovery Manager but writable only by the Checkpoint System.

### 6.4 Recovery Cannot Bypass OEDEO

Recovery actions must follow the OEDEO cycle. The Recovery Manager must Observe the failure context, Evaluate the recovery options, Decide on a strategy, Execute the recovery actions, and Observe Again to verify the outcome. No recovery action may be performed outside this cycle. Direct state manipulation without OEDEO discipline is prohibited.

*Rationale:* The OEDEO cycle is the fundamental behavioral pattern of the ALR architecture. Bypassing it during recovery would produce recovery actions that are not observable, not explainable, and not auditable. It would also violate INV-EX-008 and the Runtime Kernel's determinism enforcement (RUNTIME_KERNEL.md Section 3.10).

*Enforcement:* The Runtime Kernel enforces OEDEO compliance for all runtime subsystems, including the Recovery Manager. Any state change performed outside an OEDEO cycle is detected and logged as a violation.

### 6.5 Recovery Cannot Create States That Never Existed Before Failure

Recovery must always restore a runtime state that existed at some prior point in time. The restored state must be exactly the state captured in the selected checkpoint. No new state may be synthesized during recovery. No state values may be inferred, interpolated, or generated during the restoration process.

*Rationale:* Creating new state during recovery would produce a runtime state that never existed during normal execution, potentially masking the root cause of the failure and producing unreproducible behavior. Recovery is a restoration operation, not a creation operation (INV-RC-001, INV-RC-002).

*Enforcement:* The Recovery Manager loads checkpoint data directly into the State Repository without transformation. The State Repository verifies that the restored state matches the checkpoint checksum before accepting it. Any write during recovery that is not a direct checkpoint restoration is rejected by the State Repository's access control.

---

## 7. Recovery Guarantees

The recovery model establishes seven architecturally binding guarantees. These guarantees are invariants that every compliant implementation must satisfy. They are not performance promises or design goals — they are correctness conditions.

### 7.1 Recovery Always Restores a Valid Prior Runtime State

Every recovery operation that completes successfully restores the runtime to a state that is valid according to all runtime invariants (defined in RUNTIME_INVARIANTS.md). The restored state is a state that was captured by a prior checkpoint and that existed during normal execution. Recovery never produces a state that has not existed before.

*Rationale:* This guarantee is the foundation of execution integrity. If recovery could produce invalid or unprecedented states, the runtime's behavior after recovery would be unpredictable and unreproducible.

*Source:* INV-RC-001 (Recovery Restores Valid Prior State), INV-RC-002 (Recovery Never Creates New State).

### 7.2 Recovery Is Idempotent

Multiple recovery operations from the same checkpoint must produce identical runtime state. Recovering once, then recovering again from the same checkpoint, yields the same state as a single recovery. Recovery is a pure function of the checkpoint — given the same checkpoint identifier, the recovery operation always produces the same result.

*Rationale:* Idempotent recovery ensures that the recovery process itself is deterministic. If recovery were not idempotent, repeated recovery attempts (which may occur during automated fault handling) could diverge. It also ensures that partial recovery followed by full recovery from the same checkpoint produces a consistent state.

*Source:* INV-RC-003 (Recovery Is Idempotent).

### 7.3 Recovery Preserves All User Data

Recovery does not modify, delete, or overwrite any user data. User goals, preferences, workspace state, action history, and user-created artifacts are preserved across all recovery operations. Only runtime execution state is affected by recovery.

*Rationale:* User data represents the user's intent and personalization of the runtime. Preserving user data across recovery is essential for user trust and for the Learning Bridge principle. The user must be confident that their settings and work are safe regardless of runtime failures.

*Source:* INV-RC-005 (Recovery Preserves User Data).

### 7.4 Recovery Has Bounded Duration

Every recovery strategy has a defined maximum duration for each stage of the recovery lifecycle. The Recovery Manager enforces timeouts at each stage. If a stage exceeds its time budget, the recovery strategy is considered to have failed, and the Recovery Manager escalates accordingly.

The recovery time objectives are:

| Recovery Strategy | Maximum Duration | Measurement Basis |
|-------------------|------------------|-------------------|
| RETRY | 1.5x original step timeout | Time from retry dispatch to step completion |
| RESTORE | 30 seconds + 2x checkpoint loading time | Time from selection to verification completion |
| RESTORE_ADAPT | 30 seconds + 2x checkpoint loading time + corrective action time | Time from selection to verification completion |
| DEGRADE_CONTINUE | 10 seconds | Time from selection to degradation application |
| ABANDON_STEP | 5 seconds | Time from selection to step status update |
| ABANDON_PIPELINE | 30 seconds | Time from selection to runtime quiescence |
| FALLBACK_STRATEGY | 2 minutes (user approval) + 60 seconds (re-planning) | User decision time plus pipeline re-planning |
| NOTIFY_USER | 5 minutes (user response timeout) | Time from notification to user response |

*Rationale:* Bounded recovery prevents the runtime from being stalled indefinitely by a recovery operation. It also enables the Recovery Manager to detect when a recovery strategy is not making progress and to escalate to an alternative strategy.

### 7.5 Recovery Is Observable

Every stage of the recovery lifecycle publishes events and updates state categories in the State Repository. The recovery process is fully observable by all subsystems, by the user through the Workspace Manager and Visualization Manager, and by external monitoring and audit tools.

The following observability points are guaranteed:
- `FailureDetected` event at detection stage completion.
- `RecoveryStatus` state category (`recovery_status`) updated at every stage transition.
- `RecoveryStarted` event at decision stage completion.
- `RecoveryProgress` events during execution and verification stages.
- `RecoveryCompleted` event at completion stage.
- `RecoveryFailed` event at failure stage.

*Rationale:* Observable recovery is essential for transparency, debugging, and user trust. Without observability, recovery would be a hidden internal process whose outcomes are unavailable for inspection.

### 7.6 Recovery Decisions Are Explainable

Every recovery decision — the failure classification, the selected strategy, the checkpoint restored, the corrective actions applied, the verification results — must be explainable to the user in plain language. The Recovery Manager produces explanations through the Runtime Explanation Generator.

The explanation must include: what failure occurred, what the runtime determined as the cause, what recovery strategy was selected and why, what actions were taken during recovery, what progress was lost (if any), and what the post-recovery state means for the user's learning goal.

*Rationale:* Explainable recovery is a component of the Learning Bridge principle. Users must understand what went wrong and what the runtime did about it. Without explanation, recovery appears as arbitrary system behavior that undermines user trust.

*Source:* DECISION_FLOW.md Section 9 (Recovery decisions must be explainable).

### 7.7 Recovery Preserves Checkpoint Integrity

Recovery does not modify, delete, or invalidate checkpoints. All checkpoints that exist before recovery continue to exist after recovery with their integrity intact. The only exception is the marking of a checkpoint as corrupted or unreadable during the assessment stage, which is a metadata update that does not modify the checkpoint data itself.

*Rationale:* Checkpoints are the foundation of the recoverability guarantee. Preserving checkpoint integrity across recovery operations ensures that future recovery attempts have access to the full history of valid states.

*Source:* INV-RC-004 (Recovery Preserves All Checkpoints).

---

## 8. Recovery Quality Attributes

Recovery quality attributes define the measurable properties of the recovery system. These attributes are used to evaluate recovery effectiveness, guide implementation decisions, and establish user expectations.

### 8.1 Recovery Time Objective (RTO) per Failure Type

The Recovery Time Objective is the maximum duration from failure detection to successful recovery completion. RTOs vary by failure type and recovery strategy:

| Failure Type | Primary Strategy | RTO |
|--------------|------------------|-----|
| Out of Memory | DEGRADE_CONTINUE | 15 seconds |
| CPU Starvation | DEGRADE_CONTINUE | 15 seconds |
| Storage Full | ABANDON_PIPELINE | 30 seconds |
| GPU Unavailable | FALLBACK_STRATEGY | 3 minutes |
| Bandwidth Exhaustion | DEGRADE_CONTINUE | 10 seconds |
| Numerical Instability | RESTORE_ADAPT | 60 seconds |
| Algorithm Timeout | RETRY | 2x step timeout |
| Data Corruption | RESTORE | 45 seconds |
| Dimension Mismatch | RESTORE_ADAPT | 45 seconds |
| Invalid Operation | ABANDON_STEP | 10 seconds |
| State Inconsistency | RESTORE | 30 seconds |
| State Corruption | RESTORE | 30 seconds |
| State Version Conflict | RETRY | 5 seconds |
| State Read Failure | RETRY | 15 seconds |
| Checkpoint Write Failure | RETRY | 10 seconds |
| Checkpoint Corruption | RESTORE | 45 seconds |
| Checkpoint Read Failure | RESTORE | 30 seconds |
| Checkpoint Index Corruption | RESTORE | 60 seconds |
| Event Delivery Failure | RETRY | 5 seconds |
| State Repository Unavailability | RESTORE | 60 seconds |
| Observation Timeout | RETRY | 10 seconds |
| Dataset Modified | ABANDON_PIPELINE | 30 seconds |
| Dataset Deleted | ABANDON_PIPELINE | 30 seconds |
| Knowledge Pack Corruption | FALLBACK_STRATEGY | 3 minutes |
| LLM Unavailable | DEGRADE_CONTINUE | 5 seconds |

RTOs are measured from the publication of `FailureDetected` to the publication of `RecoveryCompleted` or `RecoveryFailed`. Time spent waiting for user input (in FALLBACK_STRATEGY and NOTIFY_USER) is excluded from the RTO but is bounded by the user response timeout.

### 8.2 Recovery Point Objective (RPO)

The Recovery Point Objective defines the maximum amount of execution progress that may be lost as a result of recovery. RPO is expressed in terms of pipeline steps lost. For RESTORE and RESTORE_ADAPT strategies, the RPO is the number of pipeline steps executed since the most recent valid checkpoint. For all other strategies, the RPO is zero (no progress is lost because the runtime does not roll back state).

| Recovery Strategy | RPO | Typical Maximum |
|-------------------|-----|-----------------|
| RETRY | 0 steps | 0 steps (the failed step is retried, not lost) |
| RESTORE | Steps since last checkpoint | 1–5 steps (typical checkpoint interval) |
| RESTORE_ADAPT | Steps since last checkpoint | 1–5 steps |
| DEGRADE_CONTINUE | 0 steps | 0 steps (no rollback) |
| ABANDON_STEP | 1 step (the abandoned step) | 1 step |
| ABANDON_PIPELINE | All uncompleted steps | Steps remaining in pipeline |
| FALLBACK_STRATEGY | All steps executed under the failed strategy | Full pipeline (re-planned with new strategy) |
| NOTIFY_USER | 0 steps (no autonomous recovery) | 0 steps (user decides) |

The RPO is bounded by the checkpoint frequency. The Pipeline Planner inserts checkpoint boundaries at intervals that ensure the RPO does not exceed the configured maximum (default: maximum 5 steps of lost progress). Users may configure the maximum acceptable RPO, which affects checkpoint frequency.

### 8.3 Recovery Success Rate Targets

The runtime targets the following recovery success rates for each recovery strategy. These targets are measured as the fraction of recovery attempts for a given strategy that result in successful verification:

| Recovery Strategy | Target Success Rate |
|-------------------|---------------------|
| RETRY | 95% (transient failures only) |
| RESTORE | 99.9% (checkpoint integrity guaranteed) |
| RESTORE_ADAPT | 90% (corrective actions are heuristic) |
| DEGRADE_CONTINUE | 95% (resource conditions may be systemic) |
| ABANDON_STEP | 99% (step dependency failures may cascade) |
| ABANDON_PIPELINE | 100% (always succeeds in halting) |
| FALLBACK_STRATEGY | 80% (alternative strategy may also fail) |
| NOTIFY_USER | 100% (user always receives notification) |

Overall runtime recovery success rate target: 97% across all failure types and recovery strategies. This target excludes irrecoverable failures (external failures, complete checkpoint loss) which are expected to be less than 1% of all failures.

### 8.4 Recovery Verification Completeness

Recovery verification is measured by the fraction of runtime invariants that are checked during the verification stage. The target is 100% — every invariant defined in RUNTIME_INVARIANTS.md that could be affected by the recovery operation must be verified.

The verification scope per recovery strategy:

| Recovery Strategy | Invariants Verified |
|-------------------|---------------------|
| RETRY | INV-ST-001, INV-ST-004, INV-ST-005 (state integrity of retried step) |
| RESTORE | INV-ST-001 through INV-ST-005, INV-RC-001 through INV-RC-005 (full state and recovery invariants) |
| RESTORE_ADAPT | INV-ST-001 through INV-ST-005, INV-RC-001 through INV-RC-005, INV-EX-004 (strategy unchanged) |
| DEGRADE_CONTINUE | INV-RS-002, INV-RS-003 (degradation boundaries), INV-ST-001 (state consistency) |
| ABANDON_STEP | INV-ST-001, INV-ST-004, INV-ST-005 (state integrity after step removal) |
| ABANDON_PIPELINE | INV-ST-001 (terminal state), INV-RC-005 (user data preserved) |
| FALLBACK_STRATEGY | INV-EX-004 (user approval), INV-ST-001 through INV-ST-005 (new pipeline state) |
| NOTIFY_USER | INV-RC-005 (user data preserved), INV-ST-001 (runtime in safe state) |

---

## 9. Cascading Failures

Cascading failures occur when a failure in one subsystem or operation triggers secondary failures in other subsystems or operations. The recovery model defines mechanisms to detect, contain, and recover from cascading failures.

### 9.1 Secondary Failures During Recovery

A secondary failure is a failure that occurs during the execution of a recovery operation. Secondary failures are distinct from the primary failure that triggered the recovery — they arise from the recovery actions themselves, not from the original fault condition.

**Common secondary failure scenarios:**

*Checkpoint restoration failure:* During RESTORE or RESTORE_ADAPT, the checkpoint that was selected for restoration fails integrity verification. The checkpoint data is corrupted or inconsistent. The Recovery Manager must fall back to an earlier checkpoint (if available) or escalate.

*Re-execution failure:* After RESTORE or RESTORE_ADAPT, the re-executed operation fails with the same failure type or a different failure type. The Recovery Manager must re-assess the failure — if the same failure recurs, the corrective action was insufficient; if a different failure occurs, the recovery may have introduced a new problem.

*Degradation failure:* During DEGRADE_CONTINUE, the applied degradation level causes a new failure — precision reduction may cause numerical instability, or batch size reduction may cause algorithm divergence. The Recovery Manager must revert the degradation and select an alternative approach.

*Step abandonment cascade:* During ABANDON_STEP, the default outputs substituted for the abandoned step cause a downstream step to fail because it cannot process the substituted values. Each downstream failure is handled independently, potentially leading to multiple concurrent recovery operations.

**Handling protocol for secondary failures:**

1. The secondary failure is detected by the affected subsystem or by the Recovery Manager's verification process.
2. The secondary failure is classified independently from the primary failure. It receives its own failure type, severity, and context.
3. If the secondary failure occurs during the same recovery lifecycle stage as the primary recovery, the primary recovery is paused, and the secondary failure is assessed.
4. The Recovery Manager evaluates whether the secondary failure is a consequence of the recovery action or an independent failure. If it is a consequence, the Recovery Manager reverts the recovery action (if possible) and selects an alternative strategy.
5. If the secondary failure is independent, the Recovery Manager initiates a parallel recovery lifecycle for the secondary failure while the primary recovery continues. Parallel recovery lifecycles are managed by a single Recovery Manager instance, which must ensure that recovery actions from parallel lifecycles do not conflict.

### 9.2 Recovery Failure Escalation

When a recovery operation fails, the Recovery Manager follows a defined escalation path. The escalation path ensures that failure handling is systematic and that the runtime does not attempt the same failing strategy repeatedly.

**Escalation levels:**

| Level | Condition | Action |
|-------|-----------|--------|
| Level 0 | Primary recovery strategy fails | Select next strategy from the ranked list (secondary recovery) |
| Level 1 | Secondary recovery strategy fails | Select next strategy from the ranked list (tertiary recovery) |
| Level 2 | All strategies in the ranked list exhausted | Escalate to NOTIFY_USER with full recovery history |
| Level 3 | NOTIFY_USER cannot be delivered | Runtime transitions to terminal FAILED state |
| Level 4 | Terminal FAILED state cannot be entered | Emergency halt — preserve in-memory state and terminate |

**Maximum recovery attempts per failure event:** Three distinct recovery strategies may be attempted. Each strategy may be attempted once (RETRY may have multiple sub-attempts, but they count as one strategy attempt). After three failed strategy attempts, the recovery is declared irrecoverable and the user is notified.

### 9.3 Maximum Recovery Attempts Before Abort

The runtime enforces an absolute limit on recovery attempts within a single execution session:

| Scope | Maximum Recovery Attempts | Rationale |
|-------|---------------------------|-----------|
| Per pipeline step | 5 recovery attempts | Prevents infinite loops on a single step |
| Per pipeline | 15 recovery attempts across all steps | Prevents session-long recovery cycling |
| Per session | 25 recovery attempts | Prevents resource exhaustion from repeated recovery |

When a limit is reached, the Recovery Manager escalates to ABANDON_PIPELINE regardless of the individual failure classifications. The user is notified with a summary of all recovery attempts made during the session.

### 9.4 Irrecoverable Failure Handling

An irrecoverable failure is a failure for which no recovery strategy can produce a valid runtime state. Irrecoverable failures are distinct from failures that exceed the maximum recovery attempt count — an irrecoverable failure is one where recovery is structurally impossible, not one where attempts have been exhausted.

**Classes of irrecoverable failure:**

*Complete checkpoint loss:* No valid checkpoint exists for the current execution session. All checkpoints have been corrupted, deleted, or rendered unreadable. Without a valid checkpoint, RESTORE and RESTORE_ADAPT strategies are unavailable, and the remaining strategies cannot recover lost state.

*Persistent external data corruption:* Dataset file modification or deletion has invalidated the foundation of the pipeline. The dataset profile, the strategy recommendations, and the pipeline structure are all based on data that no longer exists or has changed. The runtime cannot recover because the external data is the root of all derived state.

*Knowledge base destruction:* The knowledge pack that defines all available rules, strategies, and configurations has been corrupted and the fallback pack is also unavailable. The runtime cannot recommend strategies, score alternatives, or plan pipelines because its reasoning foundation is destroyed.

*Kernel state corruption:* The Runtime Kernel's own state — the global phase, the subsystem registration table, the State Repository's access control map — has been corrupted. The kernel cannot coordinate recovery because its own coordination infrastructure is compromised.

**Handling protocol for irrecoverable failures:**

1. The Recovery Manager determines that the failure is irrecoverable during the assessment stage (no viable strategies exist) or after all strategy attempts have been exhausted.
2. The Recovery Manager captures a comprehensive diagnostic snapshot of the runtime state at the point of irrecoverability.
3. The Recovery Manager attempts to create a final checkpoint of whatever state is available (partial state is better than no state).
4. The Recovery Manager transitions the runtime to terminal FAILED state with the diagnostic snapshot and final checkpoint identifiers stored in `recovery_status`.
5. The Recovery Manager publishes `RecoveryFailed` with severity FATAL and reason `IRRECOVERABLE`.
6. The Workspace Manager notifies the user with full details: what happened, why it cannot be recovered, what state has been preserved, and what options are available (contact support, start new session, restore from external backup).
7. The runtime ceases all execution and awaits user intervention or system restart.

---

## 10. Relationship with Runtime Documents

The recovery model does not exist in isolation. It is one document in a family of runtime specifications that collectively define the behavior of the Autonomous Learning Runtime. The following relationships define how RECOVERY_MODEL.md interacts with related documents.

### 10.1 RUNTIME_KERNEL.md

The Runtime Kernel is the central coordinator of all runtime behavior. The recovery model defines the behavior of the Recovery Manager (RT-06), which is one of ten runtime subsystems coordinated by the kernel. The kernel's responsibilities include recovery coordination (RUNTIME_KERNEL.md Section 3.6), checkpoint orchestration (Section 3.7), and the Recovery Orchestration service (Section 5.7). The recovery model specifies the detailed behavior of the Recovery Manager, which operates under the kernel's coordination. The kernel ensures that recovery follows the OEDEO cycle, that recovery events are routed through the Event Bus, and that recovery state is written to the State Repository under the kernel's access control.

### 10.2 OEDEO_RUNTIME.md

The OEDEO lifecycle is the behavioral pattern for all runtime subsystems. The Recovery Manager's recovery lifecycle (Section 4 of this document) is an instantiation of the OEDEO pattern — Observe (DETECTION), Evaluate (ASSESSMENT), Decide (DECISION), Execute (PREPARATION + EXECUTION), Observe Again (VERIFICATION). The Recovery Manager's OEDEO cycle is triggered by `FailureDetected` events and produces `RecoveryStarted`, `RecoveryCompleted`, and `RecoveryFailed` events as outputs.

### 10.3 STATE_MACHINE.md

The Execution Engine state machine defines the RECOVERING state (STATE_MACHINE.md Section 2.1, State: RECOVERING). The recovery model specifies what happens during the RECOVERING state: the Recovery Manager executes the recovery lifecycle, transitions the runtime through the recovery stages, and either returns to READY state (successful recovery) or transitions to FAILED state (recovery failure). The RECOVERING state is the runtime's state while the recovery lifecycle is in progress.

### 10.4 CHECKPOINT_MODEL.md

The checkpoint model defines how checkpoints are created, stored, verified, and indexed. The recovery model depends on checkpoints for RESTORE and RESTORE_ADAPT strategies. The Checkpoint System (RT-05) provides checkpoint storage and retrieval services to the Recovery Manager. The checkpoint's integrity, consistency, and atomicity guarantees (defined in the checkpoint model and in INV-CK-001 through INV-CK-005) are the foundation of the recovery model's guarantee that recovery always restores a valid prior state.

### 10.5 RESOURCE_MODEL.md

The resource model defines resource observation, budgeting, pressure detection, and adaptation. Resource failures (Section 2.1 of this document) are detected by the hardware monitors and resource observers defined in the resource model. The DEGRADE_CONTINUE recovery strategy (Section 3.4 of this document) applies degradation levels defined in the resource model (RESOURCE_MODEL.md Section 6). The resource model's pressure levels and adaptation triggers inform the Recovery Manager's strategy selection for resource-related failures.

### 10.6 MEMORY_MODEL.md

The memory model defines memory lifecycle, budgeting, pressure detection, and adaptive allocation. Memory failures (F_RES_OOM, Section 2.1 of this document) are detected by the Memory Manager as defined in the memory model. The memory model's degradation path (MEMORY_MODEL.md Section 5) is used by the DEGRADE_CONTINUE recovery strategy when memory pressure is the failure cause. The memory model's isolation guarantees ensure that recovery operations have sufficient memory to execute without competing with pipeline execution for resources.

### 10.7 PIPELINE_RUNTIME.md

The pipeline runtime specification defines how pipelines are planned, scheduled, and executed. Pipeline execution failures are detected by the Execution Engine during step execution and are classified according to the failure taxonomy in Section 2 of this document. The ABANDON_STEP and ABANDON_PIPELINE recovery strategies directly affect pipeline execution by skipping steps or terminating the pipeline. The RESTORE strategy rolls back pipeline execution to a checkpoint boundary.

### 10.8 RUNTIME_INVARIANTS.md

The runtime invariants (RUNTIME_INVARIANTS.md Section 2.5, INV-RC-001 through INV-RC-005) are the architectural constraints that govern recovery behavior. The recovery model is the specification that implements these invariants — the recovery lifecycle, the recovery boundaries, and the recovery guarantees are all derived from and constrained by the recovery invariants. The invariant enforcement mechanisms defined in RUNTIME_INVARIANTS.md Section 3 (kernel-level enforcement, subsystem-level self-enforcement, Observe Again detection) are the mechanisms that ensure the recovery model is correctly implemented.

### 10.9 STATE_FLOW.md

The state flow document defines the `recovery_status` state category and its ownership by the Recovery Manager (STATE_FLOW.md Section 3, state category `recovery_status`; Section 8, State Ownership Matrix). The recovery model specifies the structure and content of `recovery_status` — the failure context, assessment results, strategy selection, execution progress, and verification outcomes that the Recovery Manager writes to this category. The state flow's state mutation rules (Section 6) — atomic writes, version monotonicity, checksum verification — apply to all state categories written during recovery.

### 10.10 EVENT_MODEL.md

The event model defines the four failure and recovery events (EVENT_MODEL.md Section 4.2): `FailureDetected`, `RecoveryStarted`, `RecoveryCompleted`, and `RecoveryFailed`. The recovery model specifies when each event is published, what payload it carries, and which subsystems are the publishers and subscribers. The event model's principles — best-effort delivery, at-most-once semantics, TTL enforcement — govern how recovery events are delivered, and the recovery model's RETRY strategy handles event delivery failures.

### 10.11 EXECUTION_LIFECYCLE.md

The execution lifecycle defines the FAILURE_RECOVERY alternative path (EXECUTION_LIFECYCLE.md Section 3.5). The recovery model is the detailed specification of that alternative path — it defines the failure classification, the recovery strategies, the recovery lifecycle, and the recovery guarantees that the FAILURE_RECOVERY path implements. The execution lifecycle's phase structure and state transitions are the context within which recovery occurs, and the recovery model ensures that recovery actions respect lifecycle boundaries.

### 10.12 DECISION_FLOW.md

The decision flow document defines the Recovery Manager's two decisions (DECISION_FLOW.md Section 9): Recoverability Assessment (Section 9.1) and Corrective Action Selection (Section 9.2). The recovery model is the detailed specification that implements these decisions — the assessment stage (Section 4.2 of this document) implements the Recoverability Assessment decision, and the RESTORE_ADAPT strategy (Section 3.3) implements the Corrective Action Selection decision. The decision flow's cross-cutting constraints — particularly the constraint that recovery must be explainable — are satisfied by the recovery model's guarantee that recovery decisions are explainable (Section 7.6).

---

**Document Version:** 1.0
**Document ID:** ALR-RECOVERY-MODEL-001
**Status:** APPROVED
**Architecture Baseline:** SAS v1.0 (FROZEN)
**Blueprint Reference:** SBRC v1.0 (APPROVED)
**Next Review Date:** At next architecture revision
