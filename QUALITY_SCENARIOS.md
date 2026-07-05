# QUALITY SCENARIOS

## Operational Quality Attribute Scenarios — Autonomous Learning Runtime Blueprint v1.0

---

### 1. Purpose

This document defines operational quality-attribute scenarios for the Autonomous Learning Runtime (ALR). Each scenario describes how the system behaves when a specific quality attribute is exercised — under normal conditions, under stress, or in the presence of faults. Scenarios serve as a shared vocabulary between architects, developers, testers, and stakeholders to evaluate whether the architecture satisfies its quality goals.

These scenarios are **conceptual and system-level**. They describe externally observable behaviour and trace every interaction to the 31 subsystems defined in the architecture. No code, pseudocode, API design, database schema, or technology selection appears in this document.

Scenarios are derived from the quality attributes defined in **QUALITY_ATTRIBUTES.md** and the architectural blueprints in **ARCHITECTURE.md**, **SYSTEM_FLOW.md**, **STATE_FLOW.md**, **SUBSYSTEM_INTERACTION.md**, **EVENT_MODEL.md**, and **EXECUTION_SCENARIOS.md**.

---

### 2. Quality Attribute Scenario Template

Every scenario in this document follows a consistent template:

| Field | Description |
|-------|-------------|
| **Scenario Name** | Short, descriptive name that identifies the scenario unambiguously |
| **Goal** | The quality objective this scenario validates (what we want to achieve) |
| **Context** | Operating conditions, environment, and relevant system state when the scenario occurs |
| **Trigger** | The event or condition that initiates the scenario |
| **Preconditions** | System state that must be true before the scenario can begin |
| **Participating Subsystems** | The ALR subsystems involved (by ID: HW-01 through UL-08) |
| **Expected Behavior** | How the system should respond under ideal conditions |
| **Failure Behavior** | How the system behaves if the expected path cannot be completed |
| **Recovery Behavior** | How the system returns to a valid state after failure |
| **Educational Impact** | What the user learns or observes as a result of this scenario |
| **Related Philosophy** | The ALR philosophical pillar(s) that govern this scenario |
| **Related Quality Attribute** | The quality attribute(s) from QUALITY_ATTRIBUTES.md exercised here |
| **Traceability** | References to architectural documents that specify the relevant behavior |

---

### 3. Performance Scenarios

#### 3.1 Pipeline Startup Latency

| Field | Description |
|-------|-------------|
| **Scenario Name** | Pipeline Startup Latency |
| **Goal** | Ensure that from the moment a user selects a strategy, the pipeline begins execution within a bounded time so the user does not experience an idle wait. |
| **Context** | User has completed goal definition, dataset profiling (KE-03), and strategy selection via UL-02. The system is on a low-end laptop (4 GB RAM, HDD, no GPU). Dataset is small (~10 MB, 50K rows). |
| **Trigger** | Goal Interface (UL-02) publishes `StrategySelected` event on the Event Bus. |
| **Preconditions** | `current_goal` and `ranked_strategies` are written to State Repository. Capability Model (HW-02) holds a current execution envelope. No other pipeline is being planned. |
| **Participating Subsystems** | UL-02 (Goal Interface), KE-01 (Knowledge Engine), RT-03 (Pipeline Planner), HW-02 (Capability Model), RT-05 (Scheduler), RT-01 (Execution Engine), State Repository, Event Bus |
| **Expected Behavior** | RT-03 reads `ranked_strategies` and `capability`, decomposes the selected strategy into steps (< 500 ms), writes the pipeline to state, and publishes `PipelineGenerated`. RT-05 sequences the steps, assigns resource budgets, and publishes `StepDispatched` for the first step (< 100 ms). RT-01 transitions from READY to RUNNING. Total wall-clock time from `StrategySelected` to `StepDispatched`: **under 1 second** for a small dataset. |
| **Failure Behavior** | If RT-03 cannot decompose the strategy (e.g., an unrecognised combination of goal and dataset profile), it writes an error status into `pipeline` state and publishes no event. RT-05 times out waiting for `PipelineGenerated`; the Workspace Manager (UL-01) detects the stalled state and surfaces a diagnostic message to the user. |
| **Recovery Behavior** | UL-01 reverts workspace state to `STRATEGY_SELECT`. The user may refine the goal or dataset choice. No checkpoint is needed because no execution has begun. |
| **Educational Impact** | The user sees the system move transparently from strategy selection to execution; any delay is explained by the Runtime Explanation Generator (RT-02). |
| **Related Philosophy** | Goal Driven (user should not wait idly); Hardware First (resource budgets are computed upfront). |
| **Related Quality Attribute** | Performance; Availability |
| **Traceability** | SYSTEM_FLOW.md §3.5–3.6 (Pipeline Planning, Scheduling); SUBSYSTEM_INTERACTION.md §6.3, §6.5; STATE_FLOW.md §5.4 (Execution Engine state machine); EVENT_MODEL.md §4.1 (`PipelineGenerated`, `StepDispatched`) |

#### 3.2 Profile Computation Throughput

| Field | Description |
|-------|-------------|
| **Scenario Name** | Profile Computation Throughput |
| **Goal** | Dataset profiling (KE-03) must complete within a predictable time window proportional to dataset size so that the Knowledge Engine can begin reasoning without blocking the user. |
| **Context** | The user has specified a large dataset (2M rows, 50 columns, 800 MB CSV) on a 4 GB RAM laptop with an HDD. Capability Model (HW-02) has flagged that the dataset exceeds the in-memory budget. |
| **Trigger** | Dataset Discovery (KE-02) publishes `DatasetDiscovered` after reading file metadata. |
| **Preconditions** | `dataset_metadata` is written to State Repository. Capability Model (HW-02) contains current resource budgets. Profiler (KE-03) is in idle state. |
| **Participating Subsystems** | KE-02 (Dataset Discovery), KE-03 (Profiler), HW-02 (Capability Model), HW-06 (Storage Monitor), HW-07 (I/O Scheduler), RT-07 (Resource Observer), State Repository, Event Bus |
| **Expected Behavior** | KE-03 reads `dataset_metadata` and `capability`, determines the dataset is too large for full in-memory profiling, and proposes a stratified sample (10 %, 200K rows). Profiling begins on the sample: column statistics, missing-value detection, correlation estimates, and outlier identification. HW-07 coordinates sequential I/O reads to avoid starving other subsystems. Profiling completes on the sample within **under 5 seconds**. The profile is written to `dataset_profile`. Event `ProfileCompleted` is published. |
| **Failure Behavior** | If the sample itself causes memory pressure, HW-04 (Memory Monitor) detects crossing thresholds; RT-07 publishes `ResourcePressure`. KE-03 reduces sample size further (5 %), logs the adaptation to `decision_log`, and continues. If the dataset is unreadable (corrupted format, permission denied), KE-03 writes a `profile_error` status and publishes no completion event. |
| **Recovery Behavior** | For memory pressure: KE-03 retries with a smaller sample; no checkpoint is needed. For corrupted data: the Workspace Manager (UL-01) transitions workspace to `ERROR` state and displays the I/O diagnostic, suggesting the user verify the file. |
| **Educational Impact** | If sampling is used, RT-02 generates an explanation: "The dataset is large; I analysed a representative sample to keep memory safe." The user learns about memory-aware profiling. |
| **Related Philosophy** | Hardware First (execution adapts to hardware limits); Deterministic Intelligence (sample-based profile is deterministic given the same random seed). |
| **Related Quality Attribute** | Performance; Reliability |
| **Traceability** | SYSTEM_FLOW.md §3.2 (Dataset Discovery & Profiling); SUBSYSTEM_INTERACTION.md §5.3 (Profiler); KNOWLEDGE_ENGINE.md §4.1 (Profiling stage); STATE_FLOW.md §5.3 (Dataset Profile state) |

#### 3.3 Strategy Recommendation Throughput

| Field | Description |
|-------|-------------|
| **Scenario Name** | Strategy Recommendation Throughput |
| **Goal** | The Knowledge Engine (KE-01 through KE-07) must generate ranked strategy recommendations fast enough that the user perceives the system as responsive, even on low-resource hardware. |
| **Context** | A medium-sized dataset (500K rows, 20 columns) has just been profiled. The user goal is "Predict values" (regression). Hardware is a typical consumer laptop. |
| **Trigger** | Event `ProfileCompleted` is published by KE-03. |
| **Preconditions** | `dataset_profile` and `current_goal` are present in State Repository. Knowledge Base rules are loaded. Capability Model (HW-02) is current. |
| **Participating Subsystems** | KE-04 (Rule Engine), KE-05 (Scorer), KE-06 (Ranker), KE-07 (Knowledge Explanation Generator), KE-01 (Knowledge Engine, coordinator), HW-02 (Capability Model), State Repository, Event Bus |
| **Expected Behavior** | KE-04 reads `dataset_profile` and `current_goal`, evaluates all matching rules, and writes `activated_rules` (< 500 ms). KE-05 reads `activated_rules` and `user_preferences`, computes score vectors (< 200 ms). KE-06 reads `score_vectors` and writes `ranked_strategies` (< 100 ms). KE-07 reads all three categories and produces hierarchical explanation chains (< 300 ms). KE-01 publishes `StrategyRecommendationsReady`. Total end-to-end time from `ProfileCompleted`: **under 1.2 seconds**. |
| **Failure Behavior** | If the Knowledge Base has no rules matching the profile–goal pair, KE-04 writes an empty `activated_rules` set. KE-06 produces an empty `ranked_strategies` with a single fallback tier labelled "No matching strategy — would you like to explore a different goal?" |
| **Recovery Behavior** | UL-01 transitions workspace to `GOAL_DEFINITION` and prompts the user to refine the goal. There is no execution state to recover. |
| **Educational Impact** | The user sees a ranked list with explanations. If no match is found, the system explains why (e.g., "No classification strategy matches a dataset with no target variable"). |
| **Related Philosophy** | Deterministic Intelligence (identical inputs yield identical recommendations); Learning Bridge (every recommendation carries an explanation). |
| **Related Quality Attribute** | Performance; Explainability |
| **Traceability** | SYSTEM_FLOW.md §3.3 (Knowledge Engine Reasoning); KNOWLEDGE_ENGINE.md §4 (Reasoning Pipeline); SUBSYSTEM_INTERACTION.md §5.4–§5.7; EVENT_MODEL.md §4.1 (`StrategyRecommendationsReady`) |

---

### 4. Reliability Scenarios

#### 4.1 Dataset Integrity Failure

| Field | Description |
|-------|-------------|
| **Scenario Name** | Dataset Integrity Failure |
| **Goal** | The system must detect and report corrupted or malformed datasets without crashing and without propagating invalid data into downstream phases. |
| **Context** | A user specifies a CSV file that has structural issues: inconsistent column counts across rows, embedded null bytes, or encoding mismatches. |
| **Trigger** | Dataset Discovery (KE-02) attempts to read file metadata after `GoalDefined` is published. |
| **Preconditions** | `current_goal` is written to State Repository. The file path points to an existing file. |
| **Participating Subsystems** | KE-02 (Dataset Discovery), KE-03 (Profiler), UL-01 (Workspace Manager), RT-01 (Execution Engine — not yet active), HW-06 (Storage Monitor), HW-07 (I/O Scheduler), State Repository, Event Bus |
| **Expected Behavior** | KE-02 reads the header row, detects inconsistent column count on row 50, and does **not** write `dataset_metadata`. Instead, it writes a `dataset_error` status to a new state category (under the `dataset_metadata` ownership, containing `{error_type, description, line_number}`). It does **not** publish `DatasetDiscovered`. The Knowledge Engine never begins reasoning. |
| **Failure Behavior** | If KE-02 attempts to read beyond a corrupt region and encounters an I/O error, HW-07 intercepts the failing I/O operation and returns an error descriptor. KE-02 handles the OS-level error identically: it writes `dataset_error` and halts. |
| **Recovery Behavior** | UL-01 observes the error state (via `dataset_metadata` status) and transitions the workspace to an error view. The user is shown the specific error (e.g., "Row 50 has 7 columns; expected 5") and given options: edit the file, choose a different dataset, or use a built-in sample dataset. No execution state is created, so no checkpoint recovery is needed. |
| **Educational Impact** | The user learns about common data quality issues. The error message is pedagogical — it explains what was expected, what was found, and why it matters. |
| **Related Philosophy** | Learning Bridge (errors are teaching moments); Deterministic Intelligence (invalid input is detected deterministically, not silently accepted). |
| **Related Quality Attribute** | Reliability |
| **Traceability** | SYSTEM_FLOW.md §3.2 (alternative for corrupted data); SUBSYSTEM_INTERACTION.md §5.2 (Dataset Discovery); STATE_FLOW.md §5.3 (profile error path) |

#### 4.2 Numerical Instability in Execution

| Field | Description |
|-------|-------------|
| **Scenario Name** | Numerical Instability in Execution |
| **Goal** | The system must detect numerical instability (NaN, Inf, singular matrix) during execution, contain the fault to the affected step, and either recover or report the failure with a clear explanation. |
| **Context** | During gradient-based training, the loss diverges and produces NaN values. This occurs on step 3 of a 6-step pipeline. |
| **Trigger** | Execution Engine (RT-01) detects NaN during a floating-point computation. |
| **Preconditions** | RT-01 is in RUNNING state executing step 3. A checkpoint from step 2 exists. |
| **Participating Subsystems** | RT-01 (Execution Engine), RT-06 (Recovery Manager), RT-10 (Checkpoint System), RT-02 (Runtime Explanation Generator), RT-04 (Memory Manager), HW-03 (CPU Monitor), State Repository, Event Bus |
| **Expected Behavior** | RT-01 detects the NaN, freezes execution state, and publishes `FailureDetected {source: execution_engine, type: numerical_error, severity: recoverable}`. RT-06 reads the failure event and current `execution_state`, assesses that the failure is recoverable (checkpoint exists, parameter adjustment is possible), and selects recovery: restore checkpoint from step 2, enable gradient clipping with a safe threshold (1.0). RT-06 writes `recovery_status {action: restore_and_clip, checkpoint_id}` and publishes `RecoveryStarted`. RT-10 loads the checkpoint. RT-01 retries the step with gradient clipping. On success, `RecoveryCompleted` is published. |
| **Failure Behavior** | If gradient clipping also produces NaN, RT-06 escalates severity to `degradable`: restores checkpoint, switches to a simplified optimiser (SGD instead of Adam), and retries. If that also fails, severity becomes `fatal`: an error report is created, partial results from steps 1–2 are preserved, and `RecoveryFailed` is published. |
| **Recovery Behavior** | For fatal failures, UL-01 transitions to `REFLECTION` with partial results. The preserved checkpoint from step 2 allows the user to resume from that point after correcting the issue. |
| **Educational Impact** | RT-02 generates an explanation: "Gradients became too large (NaN). The system detected this and automatically applied gradient clipping, which limits extreme updates. This is a common technique to stabilise training." The user learns about numerical stability. |
| **Related Philosophy** | Learning Bridge (failures are explained); Hardware First (resource limits can cause numerical issues). |
| **Related Quality Attribute** | Reliability; Recoverability |
| **Traceability** | EXECUTION_SCENARIOS.md §9 (Recovery from Failure); SYSTEM_FLOW.md §4.2 (Recovery Path); SUBSYSTEM_INTERACTION.md §6.6 (Recovery Manager); STATE_FLOW.md §5.4 (FAILED→RECOVERING→READY) |

#### 4.3 Deterministic Re-execution Verification

| Field | Description |
|-------|-------------|
| **Scenario Name** | Deterministic Re-execution Verification |
| **Goal** | Given identical inputs, the system must produce identical outputs every time, enabling reproducible science and debugging. |
| **Context** | A user runs the same goal, same dataset, same hardware configuration, and same ALR version twice. |
| **Trigger** | User submits the identical goal via UL-02 for the second time. |
| **Preconditions** | The first execution completed successfully. The dataset has not changed. The Knowledge Base version is identical. No configuration or preference has changed. |
| **Participating Subsystems** | All 31 subsystems are involved, but the critical ones are: KE-04 (Rule Engine), KE-05 (Scorer), KE-06 (Ranker), RT-01 (Execution Engine), RT-05 (Scheduler), State Repository |
| **Expected Behavior** | The entire lifecycle from `GoalDefined` through `PipelineCompleted` produces bit-for-bit identical intermediate state and final results. `activated_rules`, `score_vectors`, `ranked_strategies`, `pipeline`, `step_status`, `execution_metrics`, and all explanation categories contain identical values. The `decision_log` entries match exactly, including timestamps (relative to start). |
| **Failure Behavior** | If the second run produces different results, the difference is detected by an automated post-hoc comparison (using `decision_log` versioning). The system flags the deviation and reports which state category diverged first. |
| **Recovery Behavior** | The system has no automatic recovery for non-determinism — this is a design defect. The deviation is logged for forensic analysis. |
| **Educational Impact** | The user learns that scientific results are reproducible. The system reinforces the Deterministic Intelligence pillar by design. |
| **Related Philosophy** | Deterministic Intelligence (output must be reproducible); Learning Bridge (trust is built on consistency). |
| **Related Quality Attribute** | Reliability |
| **Traceability** | CORE_PHILOSOPHY.md Pillar IV (Deterministic Intelligence); STATE_FLOW.md §4 (append-only versioning enables comparison); KNOWLEDGE_ENGINE.md §3 (deterministic identity) |

---

### 5. Recoverability Scenarios

#### 5.1 Recovery from Execution Engine Crash

| Field | Description |
|-------|-------------|
| **Scenario Name** | Recovery from Execution Engine Crash |
| **Goal** | If the Execution Engine fails mid-step, the system must detect the failure, restore the last valid checkpoint, and resume execution with minimal data loss. |
| **Context** | RT-01 is executing step 4 of a 10-step pipeline. An unexpected process-level error (e.g., segfault in a native computation library) terminates the engine. |
| **Trigger** | RT-06 (Recovery Manager) detects absence of the expected periodic heartbeat from RT-01. |
| **Preconditions** | Checkpoints exist for steps 1–3. RT-01 was in RUNNING state. `checkpoint_list` contains valid, verified entries. |
| **Participating Subsystems** | RT-01 (Execution Engine), RT-06 (Recovery Manager), RT-10 (Checkpoint System), RT-02 (Runtime Explanation Generator), UL-01 (Workspace Manager), RT-05 (Scheduler), State Repository, Event Bus |
| **Expected Behavior** | RT-06 detects the heartbeat timeout, reads the last known `execution_state` and `checkpoint_list`. It selects the most recent verified checkpoint (step 3 boundary). RT-06 publishes `RecoveryStarted {strategy: restore_last_checkpoint}`. RT-10 loads the checkpoint from disk, verifies the checksum, and writes the restored state into `execution_state`. RT-01 restarts (if needed), transitions to READY, reads the restored state, and continues from the step-3 checkpoint. RT-05 re-dispatches step 4. Total recovery time: **under 30 seconds**. Data loss: at most one step's worth of computation. |
| **Failure Behavior** | If the checkpoint checksum verification fails, RT-06 falls back to the previous checkpoint (step 2). If all checkpoints fail verification, RT-06 declares `fatal` failure and publishes `RecoveryFailed`. |
| **Recovery Behavior** | For fatal failure: UL-01 transitions workspace to `ERROR` with a diagnostic report. The user can attempt manual checkpoint inspection or restart the session from scratch. |
| **Educational Impact** | RT-02 explains: "The execution was interrupted. I restored the last saved checkpoint (step 3) so only a small amount of work needs to be redone." The user learns the value of checkpointing. |
| **Related Philosophy** | Learning Bridge (recovery is explained); Hardware First (crashes from resource exhaustion are expected on low-end hardware). |
| **Related Quality Attribute** | Recoverability; Reliability |
| **Traceability** | SYSTEM_FLOW.md §4.2 (Recovery Path); SUBSYSTEM_INTERACTION.md §6.6 (Recovery Manager), §6.10 (Checkpoint System); STATE_FLOW.md §5.4 (FAILED→RECOVERING→READY); QUALITY_ATTRIBUTES.md §3.4 (Recoverability) |

#### 5.2 Recovery from Power Loss

| Field | Description |
|-------|-------------|
| **Scenario Name** | Recovery from Power Loss |
| **Goal** | After an unexpected system shutdown (power loss, battery depletion), the system must restore the user's workspace and offer to resume from the most recent checkpoint with a clear explanation of what was preserved. |
| **Context** | A student is running a Random Forest training (100 trees) on a laptop. After 42 trees, the battery dies. |
| **Trigger** | System restart. ALR launches and HW-01 (Hardware Profiler) detects a cold start. |
| **Preconditions** | A workspace directory exists on disk containing persisted checkpoint data and workspace state. The last checkpoint was created at tree 37 (every 10 trees). |
| **Participating Subsystems** | HW-01 (Hardware Profiler), UL-01 (Workspace Manager), RT-10 (Checkpoint System), RT-01 (Execution Engine), RT-05 (Scheduler), RT-02 (Runtime Explanation Generator), RT-08 (Visualization Manager), UL-05 (Visualization Renderer), State Repository, Event Bus |
| **Expected Behavior** | UL-01, on startup, detects an existing workspace from the previous session with a `workspace_state` indicating an interrupted execution. UL-01 reads `checkpoint_list` and displays a resume prompt: "I found a saved workspace from your previous session. You were training a Random Forest on iris.csv and had completed 37 of 100 trees. Would you like to resume?" The user selects "Resume". RT-10 loads the checkpoint from disk, verifies checksum integrity, and writes restored state. RT-01 transitions to READY with the restored context (37 trees, RNG state, accumulated feature importance). RT-05 dispatches the next step (tree 38). Visualization Manager (RT-08) restores the partial feature-importance chart and loss curve. Execution continues. |
| **Failure Behavior** | If the checkpoint file is corrupt (checksum mismatch), RT-10 attempts the previous checkpoint (tree 27). If all checkpoints are damaged, UL-01 displays: "Your previous session could not be recovered. Checkpoints are damaged. You can start a new session with the same goal." |
| **Recovery Behavior** | If the user declines to resume, UL-01 creates a fresh workspace. The old checkpoint data is retained for a configurable period (in case the user wants to attempt manual recovery later). |
| **Educational Impact** | The user sees that their work is not lost after an unexpected shutdown. RT-02 summarises what was preserved: "Your model was 37 % trained. All feature importance data up to that point is intact." |
| **Related Philosophy** | Offline First (recovery requires no network); Learning Bridge (interruptions are explained). |
| **Related Quality Attribute** | Recoverability; Availability |
| **Traceability** | SYSTEM_FLOW.md §4.1 (Resume from Checkpoint); EXECUTION_SCENARIOS.md §5 (Interrupted Execution and Resume); STATE_FLOW.md §5.6 (Checkpoint State Lifecycle) |

---

### 6. Availability Scenarios

#### 6.1 Cold Start Availability

| Field | Description |
|-------|-------------|
| **Scenario Name** | Cold Start Availability |
| **Goal** | The system must become operational and present a usable workspace to the user within a short time from a cold start (no previous state), even on low-end hardware. |
| **Context** | A user launches ALR for the first time on a 4 GB RAM laptop with an HDD. There is no existing workspace. |
| **Trigger** | User executes the ALR application. |
| **Preconditions** | The ALR software is installed. No workspace directory exists (first launch). The system has no internet connectivity. |
| **Participating Subsystems** | HW-01 (Hardware Profiler), HW-02 (Capability Model), HW-03 (CPU Monitor), HW-04 (Memory Monitor), HW-05 (GPU Abstraction), HW-06 (Storage Monitor), RT-07 (Resource Observer), UL-01 (Workspace Manager), UL-07 (Onboarding Manager), UL-08 (User Preferences Manager), State Repository, Event Bus |
| **Expected Behavior** | Hardware Profiler (HW-01) detects CPU model, core count, RAM size, and disk type — all within 1 second. HW-02 initialises the Capability Model with these values. HW-03, HW-04, HW-05, HW-06 begin their monitoring cycles. UL-01 creates a new workspace, writes initial `workspace_state`, and checks for new-user status. UL-07 detects a first-time user and loads the onboarding tour. UL-08 loads default preferences. The Welcome view is displayed with goal templates and a "Welcome to ALR" tour prompt. Total time from launch to usable workspace: **under 5 seconds**. |
| **Failure Behavior** | If any hardware probe fails (e.g., OS API returns unexpected data), HW-01 writes best-effort defaults (e.g., 2 cores, 2 GB RAM, HDD) and continues. HW-02 flags these as "estimated" in the capability model. The system never blocks on a hardware probe. |
| **Recovery Behavior** | Not applicable (cold start — no prior state). |
| **Educational Impact** | Onboarding Manager (UL-07) guides the new user through the interface. The hardware information is available for inspection but does not overwhelm the initial view. |
| **Related Philosophy** | Hardware First (hardware is profiled first, before any user interaction); Offline First (no network needed). |
| **Related Quality Attribute** | Availability |
| **Traceability** | SYSTEM_FLOW.md §3.1 (Phase 1 startup); SUBSYSTEM_INTERACTION.md §4.1 (Hardware Profiler), §4.2 (Capability Model); ARCHITECTURE.md §7 (System Boundaries) |

#### 6.2 Availability During Optional LLM Failure

| Field | Description |
|-------|-------------|
| **Scenario Name** | Availability During Optional LLM Failure |
| **Goal** | The system must remain fully available and functional when an optional LLM plugin is configured but unavailable (network outage, plugin crash, resource exhaustion). The user must not perceive any degradation of core runtime capability. |
| **Context** | A user has configured ALR with a local Ollama LLM plugin for enhanced explanations. During execution, the Ollama service becomes unresponsive (crashed or out of memory). |
| **Trigger** | The Knowledge Explanation Generator (KE-07) or Runtime Explanation Generator (RT-02) attempts to call the LLM plugin and receives a timeout or error. |
| **Preconditions** | The LLM plugin is configured but is NOT required for core operation. Template explanations are always available. KE-07 has produced deterministic template explanations before attempting LLM enhancement. |
| **Participating Subsystems** | KE-07 (Knowledge Explanation Generator), RT-02 (Runtime Explanation Generator), UL-03 (Knowledge Explanation Renderer), UL-04 (Runtime Explanation Renderer), State Repository |
| **Expected Behavior** | KE-07 completes template explanation generation (deterministic) and writes to `pre_execution_explanations`. It then attempts LLM enhancement. The call fails or times out (configurable: default 5 s). KE-07 catches the failure, discards the LLM result, and does **not** block the primary flow. The template explanations are already present in the State Repository; UL-03 renders them immediately. The user sees a fully functional explanation view — identical to offline mode — with no error message about the LLM. A subtle indicator might read "Explanation mode: standard" instead of "LLM-enhanced". |
| **Failure Behavior** | If the LLM plugin causes a resource leak (e.g., memory not freed), HW-04 detects the leak, and RT-07 publishes `ResourcePressure`. RT-04 (Memory Manager) can terminate the LLM plugin process if it exceeds its budget. The core runtime remains unaffected. |
| **Recovery Behavior** | The LLM plugin can be restarted independently. On the next explanation cycle, KE-07 or RT-02 will attempt the call again. If the user toggles "Enhanced explanations" off and on, the system retries. |
| **Educational Impact** | The user is unaware of the LLM failure — the educational value is fully preserved through deterministic template explanations. If the user inspects the explanation style, they see a clear indicator of the current mode. |
| **Related Philosophy** | Offline First (online features are optional); Deterministic Intelligence (template explanations are the primary mechanism). |
| **Related Quality Attribute** | Availability; Offline Operation |
| **Traceability** | SYSTEM_FLOW.md §4.9 (Optional LLM Enhancement); EXECUTION_SCENARIOS.md §8 (Optional LLM Enhancement); CORE_PHILOSOPHY.md Pillar III (Offline First) |

---

### 7. Offline Operation Scenarios

#### 7.1 Full Offline Session Lifecycle

| Field | Description |
|-------|-------------|
| **Scenario Name** | Full Offline Session Lifecycle |
| **Goal** | Every phase of the ALR lifecycle — from goal definition through exploration to report export — must function identically with zero network access. |
| **Context** | A student in a remote area with no internet connectivity uses ALR on a laptop. No network interfaces are active. |
| **Trigger** | User launches ALR and defines a goal. |
| **Preconditions** | No internet connectivity. ALR is installed with bundled Knowledge Base and documentation. No LLM plugin is configured. |
| **Participating Subsystems** | All 31 subsystems. No subsystem makes an external network call. |
| **Expected Behavior** | All eight lifecycle phases execute exactly as specified in SYSTEM_FLOW.md. Hardware profiling (HW-01 through HW-06) uses only OS APIs. Dataset discovery (KE-02) reads local files. KE-04 evaluates rules from the bundled Knowledge Base. KE-07 generates template explanations without LLM enhancement. RT-10 persists checkpoints to the local filesystem. UL-06 exports reports to the local filesystem. UL-07 loads onboarding content from bundled resources. No network request is attempted at any point. The user cannot distinguish the offline experience from an online experience. |
| **Failure Behavior** | Not applicable — the system does not attempt any network operation. There is no "offline mode" toggle because the system is always offline-first. |
| **Recovery Behavior** | Not applicable. |
| **Educational Impact** | The user receives the full educational experience, including explanations, living charts, checkpoints, and export. |
| **Related Philosophy** | Offline First (the primary experience is offline); Hardware First (no cloud dependency). |
| **Related Quality Attribute** | Offline Operation |
| **Traceability** | SYSTEM_FLOW.md §4.8 (Offline Mode); EXECUTION_SCENARIOS.md §7 (Full Offline Operation); CORE_PHILOSOPHY.md Pillar III; QUALITY_ATTRIBUTES.md §3.10 (Offline Capability) |

#### 7.2 Knowledge Pack Update While Offline

| Field | Description |
|-------|-------------|
| **Scenario Name** | Knowledge Pack Update While Offline |
| **Goal** | The system must handle the scenario where a newer Knowledge Pack version is available but the system is offline — gracefully deferring the update without affecting current functionality or misleading the user. |
| **Context** | ALR has an optional mechanism for loading updated Knowledge Packs (rule sets, heuristics). The system is offline, but the user has downloaded a Knowledge Pack file to a USB drive and wants to install it. |
| **Trigger** | User copies a Knowledge Pack file into the designated directory (e.g., USB stick copy to `~/.alr/packs/`). Workspace Manager (UL-01) detects a new pack file via file-system observation. |
| **Preconditions** | The existing Knowledge Base is loaded and operational. The new pack file is present on the local filesystem. The system is offline. |
| **Participating Subsystems** | UL-01 (Workspace Manager), KE-01 (Knowledge Engine), KE-04 (Rule Engine), KE-05 (Scorer), KE-07 (Knowledge Explanation Generator), UL-08 (User Preferences Manager), State Repository |
| **Expected Behavior** | UL-01 detects the new pack file and writes a notification to `workspace_state`. On the next `GoalDefined`, KE-01 checks for available Knowledge Pack updates. It reads the new pack, validates its integrity (checksum) and version compatibility, and presents the user with an option: "A new Knowledge Pack is available: 'Advanced Regression Techniques v2.1'. It adds 12 new rules for regression tasks. Would you like to activate it?" The user accepts. The new rules are loaded into KE-04's active rule set. All subsequent recommendations use the extended Knowledge Base. |
| **Failure Behavior** | If the pack file is corrupt (checksum mismatch), UL-01 displays: "The Knowledge Pack could not be loaded because it appears to be damaged. Please download it again." The existing Knowledge Base remains unchanged. |
| **Recovery Behavior** | The user can remove the corrupt file and use a known-good copy. The old Knowledge Base is always preserved as a fallback. |
| **Educational Impact** | The user learns that the system's knowledge can be extended modularly. The update process is transparent and user-controlled. |
| **Related Philosophy** | Offline First (pack installation works without internet); Deterministic Intelligence (new rules extend, not replace). |
| **Related Quality Attribute** | Offline Operation; Extensibility |
| **Traceability** | ARCHITECTURE.md §7.2 (Package Manager boundary); QUALITY_ATTRIBUTES.md §3.5 (Extensibility); EVOLUTION_STRATEGY.md (Knowledge Pack extension mechanism) |

---

### 8. Hardware Adaptation Scenarios

#### 8.1 GPU Unavailability Fallback

| Field | Description |
|-------|-------------|
| **Scenario Name** | GPU Unavailability Fallback |
| **Goal** | The system must detect that no GPU is available and adapt all pipeline steps, recommendations, and explanations accordingly — as though GPU support were never expected. |
| **Context** | A user has a laptop with an integrated GPU that has no compute capability (or no GPU driver installed). HW-05 detects "no GPU" or "GPU present but no compute API available". |
| **Trigger** | HW-05 (GPU Abstraction) runs during startup and reports `{present: false}` or `{present: true, library_available: false}`. |
| **Preconditions** | System is starting up. HW-01 (Hardware Profiler) has enumerated hardware. |
| **Participating Subsystems** | HW-05 (GPU Abstraction), HW-02 (Capability Model), HW-01 (Hardware Profiler), KE-01 (Knowledge Engine), RT-03 (Pipeline Planner), RT-01 (Execution Engine), RT-02 (Runtime Explanation Generator), State Repository, Event Bus |
| **Expected Behavior** | HW-05 writes `capability.gpu = {available: false, reason: "no_compute_api"}`. HW-02 incorporates this into the execution envelope: all strategy budgets assume CPU-only computation. KE-04 never activates GPU-accelerated strategies. RT-03 never generates pipeline steps that require GPU libraries. RT-01 executes all steps on CPU. The user never sees GPU-related options or error messages. |
| **Failure Behavior** | If HW-05 crashes during detection (e.g., driver API hang), HW-01 detects the monitor failure and HW-02 assumes "no GPU" as a safe default. |
| **Recovery Behavior** | If a GPU becomes available mid-session (e.g., driver installed), HW-05 re-runs via event `HardwareChanged`. HW-02 recalculates the capability model. The current pipeline continues with CPU execution; new pipelines may use GPU. |
| **Educational Impact** | The user is never confused by GPU references. If they inspect the hardware profile, they see "CPU-only mode — your system does not have a compatible GPU." |
| **Related Philosophy** | Hardware First (capability determines strategy, not aspiration). |
| **Related Quality Attribute** | Hardware Adaptation |
| **Traceability** | SUBSYSTEM_INTERACTION.md §4.5 (GPU Abstraction), §4.2 (Capability Model); ARCHITECTURE.md §4.1 (Hardware Layer); REFINEMENT_04_HARDWARE_LAYER.md |

#### 8.2 CPU Thermal Throttling Adaptation

| Field | Description |
|-------|-------------|
| **Scenario Name** | CPU Thermal Throttling Adaptation |
| **Goal** | When the CPU reduces its frequency due to thermal limits, the system must detect the change and adapt execution to prevent further degradation and maintain progress within the reduced capacity. |
| **Context** | A pipeline with compute-intensive steps (e.g., Random Forest training) is running on a laptop with inadequate cooling. The CPU temperature exceeds the throttle threshold. |
| **Trigger** | HW-03 (CPU Monitor) detects a frequency drop from 3.0 GHz to 1.5 GHz and writes updated `cpu_metrics` to the State Repository. |
| **Preconditions** | RT-01 is in RUNNING state. HW-03 is cycling at its default 1 s interval. |
| **Participating Subsystems** | HW-03 (CPU Monitor), HW-02 (Capability Model), RT-07 (Resource Observer), RT-01 (Execution Engine), RT-04 (Memory Manager), RT-05 (Scheduler), RT-02 (Runtime Explanation Generator), State Repository, Event Bus |
| **Expected Behavior** | HW-03 writes `cpu_metrics {frequency_ghz: 1.5, thermal_throttling: true}`. RT-07 reads the updated metrics, detects a significant capacity reduction, and publishes `ResourcePressure {type: cpu, level: medium}`. HW-02 recalculates budgets with reduced CPU capacity. RT-01 reads the updated budgets and initiates degradation: reduces thread count, increases step duration estimates. RT-05 adjusts the remaining schedule. RT-02 generates an explanation: "Your CPU is thermal-throttling — it has reduced speed to stay cool. I've adjusted the computation to work within the available capacity. This will take longer but will not overheat your system." |
| **Failure Behavior** | If the CPU continues to heat despite throttling (e.g., blocked fan), HW-03 detects further frequency drops. RT-01 escalates degradation: switches from multi-threaded to single-threaded computation, reduces precision, or switches to a simpler algorithm via strategy re-evaluation. |
| **Recovery Behavior** | When the CPU cools and frequency returns to normal, HW-03 writes the updated metrics. RT-07 detects improvement, and HW-02 recalculates upward. RT-01 may escalate (increase thread count) at the next checkpoint boundary. |
| **Educational Impact** | The user learns about thermal management in computing and sees how the system adapts to hardware constraints. |
| **Related Philosophy** | Hardware First (execution adapts to hardware state in real time). |
| **Related Quality Attribute** | Hardware Adaptation; Performance |
| **Traceability** | SUBSYSTEM_INTERACTION.md §4.3 (CPU Monitor), §6.7 (Resource Observer); SYSTEM_FLOW.md §4.7 (Hardware Degradation During Execution) |

---

### 9. Memory Pressure Scenarios

#### 9.1 Gradual Memory Pressure During Training

| Field | Description |
|-------|-------------|
| **Scenario Name** | Gradual Memory Pressure During Training |
| **Goal** | The system must detect gradual memory consumption increases during training and proactively degrade before an out-of-memory (OOM) condition occurs, avoiding process termination. |
| **Context** | A Random Forest with 500 trees is being trained on a dataset with 500K rows and 30 columns. Each tree accumulator increases memory usage. The system has 4 GB RAM total, ~2.5 GB available after OS overhead. |
| **Trigger** | HW-04 (Memory Monitor) detects that total ALR memory usage crosses 70 % of the allocated budget (1.75 GB of 2.5 GB). |
| **Preconditions** | RT-01 is in RUNNING state, executing step "train_random_forest". RT-07 is active with a 2 s cycle. |
| **Participating Subsystems** | HW-04 (Memory Monitor), RT-07 (Resource Observer), HW-02 (Capability Model), RT-04 (Memory Manager), RT-01 (Execution Engine), RT-02 (Runtime Explanation Generator), RT-08 (Visualization Manager), State Repository, Event Bus |
| **Expected Behavior** | HW-04 writes `memory_metrics {usage_pct: 72, available_mb: 700}`. RT-07 reads the metrics, computes a trend (usage increasing 3 % per cycle), and publishes `ResourcePressure {type: memory, level: medium}`. RT-04 reads the event and initiates reclamation: clears cached intermediate results that are no longer needed, reduces the pre-fetch buffer size. If usage continues to rise, RT-01 triggers degradation at the next tree boundary: reduces tree depth (max_depth: 15 → 10), or switches from 500 to 300 trees. RT-02 explains each step. |
| **Failure Behavior** | If memory consumption reaches 95 %, RT-04 performs emergency reclamation: flushes all non-essential caches, pauses chart narrative generation (RT-09), and reduces rendering resolution (RT-08). If OOM is imminent (< 50 MB free), RT-01 publishes `FailureDetected {type: oom_imminent}` and pauses execution at the next safe point, creating an emergency checkpoint. |
| **Recovery Behavior** | If execution pauses due to OOM risk, the user is offered options: continue with further degradation, switch to a lighter strategy via KE-01 re-evaluation, or resume later with more memory available. |
| **Educational Impact** | The user sees a real-time memory gauge and receives explanations about each memory-conservation step, learning about the memory footprint of different algorithms. |
| **Related Philosophy** | Hardware First (system adapts within hardware limits); Learning Bridge (degradation is explained). |
| **Related Quality Attribute** | Memory Pressure; Recoverability |
| **Traceability** | EXECUTION_SCENARIOS.md §4 (Low Memory — Graceful Handling), §2 (Huge Dataset); SUBSYSTEM_INTERACTION.md §4.4 (Memory Monitor), §6.4 (Memory Manager); STATE_FLOW.md §5.1 (Hardware Metrics) |

#### 9.2 Sudden Memory Spike (Allocation Burst)

| Field | Description |
|-------|-------------|
| **Scenario Name** | Sudden Memory Spike (Allocation Burst) |
| **Goal** | The system must survive a sudden, transient memory spike (e.g., a large intermediate matrix allocation) without crashing or corrupting state. |
| **Context** | A pipeline step allocates a large temporary matrix for a covariance computation. The matrix size (100 MB) exceeds the remaining memory budget (80 MB). |
| **Trigger** | RT-01's current step requests an allocation of 100 MB through RT-04. |
| **Preconditions** | RT-04 (Memory Manager) holds the current `memory_allocation` budget. The allocation will exceed the remaining headroom. |
| **Participating Subsystems** | RT-04 (Memory Manager), RT-01 (Execution Engine), HW-04 (Memory Monitor), RT-02 (Runtime Explanation Generator), HW-02 (Capability Model), State Repository, Event Bus |
| **Expected Behavior** | RT-04 evaluates the allocation request against the remaining budget. It denies the allocation and returns a "budget exceeded" signal to RT-01. RT-01 does not attempt the allocation. Instead, it selects an alternative approach: computes the covariance in blocks (block size = 50 MB) and accumulates results. If blocking is not possible, RT-01 requests a strategy adaptation: publishes a request that reaches KE-01 via state observation. KE-01 suggests a memory-efficient alternative algorithm (e.g., incremental covariance). |
| **Failure Behavior** | If the step cannot proceed without the allocation and no alternative is available, RT-01 publishes `FailureDetected {type: memory_budget_exceeded, severity: degradable}`. RT-06 (Recovery Manager) restores the previous checkpoint and retries with a modified approach. |
| **Recovery Behavior** | RT-06 coordinates with KE-01 to find a memory-safe equivalent step. If none exists, the strategy is changed at the pipeline level. |
| **Educational Impact** | RT-02 explains: "This computation needed a large temporary matrix that would have exceeded available memory. I'm computing it in smaller blocks instead." The user learns about memory-efficient computation patterns. |
| **Related Philosophy** | Hardware First (budgets are enforced); Learning Bridge (adaptation is explained). |
| **Related Quality Attribute** | Memory Pressure; Reliability |
| **Traceability** | SUBSYSTEM_INTERACTION.md §6.4 (Memory Manager); STATE_FLOW.md §5.1 (memory metrics); DECISION_FLOW.md §6.3 (Memory Manager decisions) |

---

### 10. CPU Saturation Scenarios

#### 10.1 CPU Saturation from Competing Processes

| Field | Description |
|-------|-------------|
| **Scenario Name** | CPU Saturation from Competing Processes |
| **Goal** | When the system CPU is saturated by external processes (browser, compiler, OS updates), ALR must detect the reduced available capacity and adapt its parallelism and scheduling to avoid exacerbating contention. |
| **Context** | A user is training a model with ALR while their web browser has 20 tabs open and an OS update is running in the background. CPU is at 95 % utilisation across all cores. |
| **Trigger** | HW-03 (CPU Monitor) writes `cpu_metrics {utilization_pct: 95, available_cores: 0.3}`. |
| **Preconditions** | RT-01 is in RUNNING state. Multi-threaded computation is active (4 threads on a 4-core system). |
| **Participating Subsystems** | HW-03 (CPU Monitor), RT-07 (Resource Observer), HW-02 (Capability Model), RT-01 (Execution Engine), RT-05 (Scheduler), RT-02 (Runtime Explanation Generator), State Repository, Event Bus |
| **Expected Behavior** | RT-07 reads the utilmetrics, detects saturation, and publishes `ResourcePressure {type: cpu, level: high, current_value: 95}`. HW-02 recalculates the effective CPU budget downward (e.g., from 4 cores to 1.5 cores effective). RT-05 reads the update and adjusts resource allocations for remaining steps. RT-01 reduces thread count from 4 to 2 at the next safe point. If saturation persists, RT-01 switches to single-threaded execution. RT-02 explains: "Your CPU is busy with other tasks. I've reduced parallelism to share resources fairly." |
| **Failure Behavior** | If even single-threaded execution cannot make progress (CPU 100 % for sustained period), RT-01 pauses execution and publishes `ExecutionPaused {reason: cpu_saturation}`. The user is notified: "Your CPU is fully occupied. I'll wait until resources are available and then resume automatically." |
| **Recovery Behavior** | When CPU utilisation drops below 70 % for three consecutive monitoring cycles, RT-01 detects the improvement (via HW-02 budget recalculation) and resumes execution. Thread count is gradually increased. |
| **Educational Impact** | The user learns that CPU resources are shared across processes and that parallelism must be adaptive. |
| **Related Philosophy** | Hardware First (the system observes and adapts to resource contention). |
| **Related Quality Attribute** | CPU Saturation; Performance |
| **Traceability** | SUBSYSTEM_INTERACTION.md §4.3 (CPU Monitor), §6.7 (Resource Observer); SYSTEM_FLOW.md §4.7 (Hardware Degradation) |

#### 10.2 Single-Core Execution on Severely Limited CPU

| Field | Description |
|-------|-------------|
| **Scenario Name** | Single-Core Execution on Severely Limited CPU |
| **Goal** | The system must operate correctly — albeit slowly — on a single-core CPU or when ALR is restricted to a single core (e.g., via CPU affinity or container limit). |
| **Context** | ALR is running on a single-core virtual machine, or a Raspberry Pi-class device with one core. |
| **Trigger** | HW-01 (Hardware Profiler) detects `core_count: 1` during startup. |
| **Preconditions** | System is starting up. No multi-core capability is available. |
| **Participating Subsystems** | HW-01 (Hardware Profiler), HW-02 (Capability Model), KE-01 (Knowledge Engine), RT-03 (Pipeline Planner), RT-05 (Scheduler), RT-01 (Execution Engine), RT-08 (Visualization Manager), State Repository, Event Bus |
| **Expected Behavior** | HW-02 initialises with `effective_cores: 1`. KE-04 never activates strategies that require parallel execution. RT-03 generates pipelines with single-threaded steps only. RT-05 assigns conservative time estimates (3× single-core factor). RT-01 executes all computation serially. RT-08 (Visualization Manager) reduces rendering frequency to avoid competing for the single core. The system proceeds through all lifecycle phases; only execution speed is affected. |
| **Failure Behavior** | If a strategy that requires parallelism is accidentally selected (edge case in rule matching), RT-01 detects the constraint mismatch at execution time and falls back to serial execution automatically, logging a rule engine issue. |
| **Recovery Behavior** | Not applicable — the system operates within its known constraint. |
| **Educational Impact** | The user sees that ALR works on any hardware, but time estimates reflect the single-core limitation. RT-02 may note: "Running on a single core — computations will take longer but will complete correctly." |
| **Related Philosophy** | Hardware First (the system never assumes more resources than detected). |
| **Related Quality Attribute** | CPU Saturation; Portability |
| **Traceability** | SUBSYSTEM_INTERACTION.md §4.1 (Hardware Profiler), §4.3 (CPU Monitor); QUALITY_ATTRIBUTES.md §3.7 (Portability); ARCHITECTURE.md §4.1 |

---

### 11. Storage Limitation Scenarios

#### 11.1 Insufficient Disk Space for Checkpoint

| Field | Description |
|-------|-------------|
| **Scenario Name** | Insufficient Disk Space for Checkpoint |
| **Goal** | When the disk has insufficient free space to persist a checkpoint, the system must detect the condition, notify the user, and preserve execution state in memory while awaiting resolution — without crashing or losing progress. |
| **Context** | A long-running pipeline has created several large checkpoints. The disk now has only 50 MB free, but the next checkpoint requires approximately 100 MB. |
| **Trigger** | RT-10 (Checkpoint System) attempts to write a checkpoint and receives an insufficient-space error from the OS. |
| **Preconditions** | RT-01 is at a step boundary. RT-10 has computed the checkpoint data in memory. |
| **Participating Subsystems** | RT-10 (Checkpoint System), HW-06 (Storage Monitor), RT-01 (Execution Engine), UL-01 (Workspace Manager), RT-02 (Runtime Explanation Generator), RT-06 (Recovery Manager), State Repository, Event Bus |
| **Expected Behavior** | RT-10 detects the write failure. It preserves the checkpoint data in memory (does not discard it). HW-06 writes updated `storage_metrics {free_mb: 50}`. RT-10 publishes `CheckpointCreationFailed {reason: disk_space, required_mb: 100, available_mb: 50}`. RT-01 pauses execution at the step boundary. UL-01 displays a non-blocking notification: "Running low on disk space. The system needs 100 MB to save a checkpoint. You have 50 MB free. Options: Free up disk space, or continue without checkpoints (progress may be lost if interrupted)." |
| **Failure Behavior** | If memory is also constrained and the in-memory checkpoint data must be discarded, RT-10 logs a warning. Execution can continue without the checkpoint, but the step will need to be re-executed on recovery. |
| **Recovery Behavior** | When the user frees disk space (or selects "continue without checkpoint"), RT-10 retries the write. If successful, execution resumes from the current state. Old checkpoints may be intelligently pruned (oldest first) to free space, with user notification. |
| **Educational Impact** | The user learns about storage management in data science workflows. RT-02 explains the checkpoint size and why it's needed. |
| **Related Philosophy** | Hardware First (storage is a resource like memory); Learning Bridge (storage issues are explained). |
| **Related Quality Attribute** | Storage Limitation; Recoverability |
| **Traceability** | SUBSYSTEM_INTERACTION.md §4.6 (Storage Monitor), §6.10 (Checkpoint System); STATE_FLOW.md §5.6 (Checkpoint State Lifecycle) |

#### 11.2 Large Dataset Exceeds Storage Workspace

| Field | Description |
|-------|-------------|
| **Scenario Name** | Large Dataset Exceeds Storage Workspace |
| **Goal** | If the dataset is too large to copy into the workspace working directory, the system must detect this, explain the limitation, and offer alternatives (sample, use subset, or reference external storage). |
| **Context** | A user specifies a dataset of 50 GB on a system with 60 GB of free disk space. The workspace working directory has a 10 GB quota (or the user wants to preserve space). |
| **Trigger** | KE-02 (Dataset Discovery) or UL-01 (Workspace Manager) detects that the dataset copy would exceed the available workspace budget. |
| **Preconditions** | `GoalDefined` contains a file path. Workspace is active. |
| **Participating Subsystems** | KE-02 (Dataset Discovery), HW-06 (Storage Monitor), HW-02 (Capability Model), UL-01 (Workspace Manager), KE-03 (Profiler), UL-02 (Goal Interface), State Repository, Event Bus |
| **Expected Behavior** | HW-06 writes `storage_metrics {free_mb: 60000}`. UL-01 computes that copying the 50 GB dataset + 5 GB overhead for checkpoints would leave insufficient free space. It does NOT copy the file. Instead, it writes a note to `workspace_state`: "Dataset exceeds workspace budget." The user is presented with options via UL-02: (a) Use a representative sample (automatically generated), (b) Reference the dataset in-place (no copy — requires user confirmation that the file won't be modified), or (c) Choose a different dataset. |
| **Failure Behavior** | If the user attempts to run without sufficient space and without choosing an alternative, RT-10 will eventually fail to create checkpoints (Scenario 11.1). |
| **Recovery Behavior** | If the user frees disk space, UL-01 re-evaluates the budget and may allow the copy to proceed. |
| **Educational Impact** | The user learns about storage budgeting in data analysis and the concept of working directories versus original data. |
| **Related Philosophy** | Hardware First (storage is part of the execution envelope). |
| **Related Quality Attribute** | Storage Limitation; Availability |
| **Traceability** | SUBSYSTEM_INTERACTION.md §4.6 (Storage Monitor); SYSTEM_FLOW.md §3.2 (dataset copy to workspace); WORKSPACE_MODEL.md |

---

### 12. Checkpoint Recovery Scenarios

#### 12.1 Checkpoint Integrity Verification Failure

| Field | Description |
|-------|-------------|
| **Scenario Name** | Checkpoint Integrity Verification Failure |
| **Goal** | When a persisted checkpoint fails integrity verification (checksum mismatch or structural inconsistency), the system must detect the corruption, fall back to the most recent valid checkpoint, and report the issue without losing more state than necessary. |
| **Context** | During a resume operation, RT-10 loads the latest checkpoint (step 7 of 12) and verifies its checksum. The checksum does not match. |
| **Trigger** | RT-10 (Checkpoint System) reads a checkpoint file from disk and computes its checksum, which differs from the stored value. |
| **Preconditions** | A resume or recovery operation is in progress. `checkpoint_list` contains three checkpoints (steps 5, 7, 9). |
| **Participating Subsystems** | RT-10 (Checkpoint System), RT-06 (Recovery Manager), UL-01 (Workspace Manager), RT-01 (Execution Engine), RT-02 (Runtime Explanation Generator), State Repository, Event Bus |
| **Expected Behavior** | RT-10 detects the checksum mismatch. It does NOT load the corrupted checkpoint. Instead, it publishes `CheckpointVerificationFailed {checkpoint_id, step_id: 7}`. RT-10 selects the previous checkpoint (step 5) and verifies its integrity. If valid, it loads step 5. RT-06 coordinates: the state is restored to step 5, and RT-05 re-dispatches steps 6 and 7. RT-02 explains: "The most recent checkpoint (step 7) was corrupted. I've restored the previous checkpoint (step 5). Steps 6 and 7 will be re-executed." |
| **Failure Behavior** | If ALL checkpoints fail verification, RT-06 declares a fatal recovery failure. UL-01 displays a diagnostic: "All saved checkpoints are damaged. You can start a new session. Previous checkpoints are available for forensic analysis." |
| **Recovery Behavior** | For a single corrupted checkpoint: the system automatically falls back and continues. The corrupted checkpoint is quarantined (not deleted) for debugging. |
| **Educational Impact** | The user learns about data integrity and the importance of multiple checkpoints. The explanation is transparent about the failure. |
| **Related Philosophy** | Deterministic Intelligence (integrity checks are deterministic); Learning Bridge (corruption is explained). |
| **Related Quality Attribute** | Checkpoint Recovery; Reliability |
| **Traceability** | STATE_FLOW.md §5.6 (MARK→STORE→VERIFY→INDEX); SUBSYSTEM_INTERACTION.md §6.10 (Checkpoint System); QUALITY_ATTRIBUTES.md §3.4 (Recoverability, 100 % checkpoint integrity) |

#### 12.2 Checkpoint at Every Step Boundary

| Field | Description |
|-------|-------------|
| **Scenario Name** | Checkpoint at Every Step Boundary |
| **Goal** | The system must create a verified checkpoint at every pipeline-step boundary so that no more than one step of work can be lost in any failure scenario. |
| **Context** | A six-step classification pipeline is executing. After each step completes, the system creates a checkpoint. |
| **Trigger** | RT-01 (Execution Engine) publishes `StepCompleted` after step N. |
| **Preconditions** | RT-01 is in RUNNING state. Step N has completed. Scope for the next checkpoint has been prepared in memory. |
| **Participating Subsystems** | RT-01 (Execution Engine), RT-10 (Checkpoint System), HW-06 (Storage Monitor), HW-07 (I/O Scheduler), State Repository, Event Bus |
| **Expected Behavior** | When `StepCompleted` is published, RT-10 initiates the checkpoint lifecycle: MARK (capture current execution state from State Repository), STORE (write to disk), VERIFY (compute and match checksum), INDEX (add entry to `checkpoint_list` in State Repository). RT-10 publishes `CheckpointCreated {checkpoint_id, step_id}`. Total checkpoint creation time: **under 1 second** for a standard step. HW-07 coordinates the I/O to minimise latency impact on the next step. |
| **Failure Behavior** | If checkpoint creation exceeds the time budget (1 s), RT-10 logs a warning but does NOT block the next step. The checkpoint continues in the background. If it succeeds eventually, it is added to the list. If it fails, an integrity failure scenario (12.1) applies on resume. |
| **Recovery Behavior** | Not applicable (checkpoint creation is the recovery enabler). |
| **Educational Impact** | The user may observe checkpoint indicators in the UI (e.g., a checkpoint icon next to completed steps), reinforcing the concept of state preservation. |
| **Related Philosophy** | Learning Bridge (checkpoints enable learning from failures); Hardware First (I/O budget is considered). |
| **Related Quality Attribute** | Checkpoint Recovery; Reliability |
| **Traceability** | SYSTEM_FLOW.md §3.7 (Step 7.7: checkpoint at step boundary); STATE_FLOW.md §5.6 (Checkpoint lifecycle); EVENT_MODEL.md §4.4 (`CheckpointCreated`) |

---

### 13. Long-running Execution Scenarios

#### 13.1 Multi-hour Training Session

| Field | Description |
|-------|-------------|
| **Scenario Name** | Multi-hour Training Session |
| **Goal** | The system must maintain stable execution, periodic checkpointing, and responsive visualisations over training sessions lasting several hours without resource leak or degradation of interactivity. |
| **Context** | A user is training a deep learning model (or ensemble of many trees) expected to run for 6–8 hours on a consumer laptop. |
| **Trigger** | RT-01 begins executing a long pipeline step: "train_ensemble" with estimated duration 6 hours. |
| **Preconditions** | All pre-execution phases completed. Checkpoint system is configured for time-based checkpoints (every 30 min) in addition to step boundaries. |
| **Participating Subsystems** | RT-01 (Execution Engine), RT-10 (Checkpoint System), HW-03 (CPU Monitor), HW-04 (Memory Monitor), RT-08 (Visualization Manager), RT-09 (Chart Narrative Generator), RT-02 (Runtime Explanation Generator), RT-07 (Resource Observer), UL-05 (Visualization Renderer), State Repository, Event Bus |
| **Expected Behavior** | RT-01 executes the ensemble training. Time-based checkpoints are created every 30 minutes (RT-10). RT-08 updates living charts at a reduced frequency (every 60 s instead of every step) to avoid overloading the renderer on a long-running step. RT-09 generates periodic narrative summaries (e.g., "Training progress: 45 % complete. Current loss: 0.32. Estimated remaining time: 3h 12m."). HW-03 and HW-04 continue monitoring; any resource pressure triggers adaptation. The UI remains responsive: user can pan/zoom charts, read explanations, and pause at any checkpoint. |
| **Failure Behavior** | If a checkpoint fails after 4 hours of training (disk full), RT-10 falls back to preserving state in memory (see Scenario 11.1). If memory degrades over hours (fragmentation), RT-04 performs periodic compaction. |
| **Recovery Behavior** | If the system survives but resource leaks accumulate, periodic checkpointing ensures that at most 30 minutes of work is lost on recovery. |
| **Educational Impact** | The user sees progressive visualisations and periodic narrative summaries that explain what the model is learning over time. |
| **Related Philosophy** | Learning Bridge (long-running processes are explained, not black-boxed); Hardware First (resource monitoring remains active). |
| **Related Quality Attribute** | Long-running Execution; Visualization Responsiveness |
| **Traceability** | SYSTEM_FLOW.md §3.7 (Execution Phase); PROGRESSIVE_VISUALIZATION.md (living charts); SUBSYSTEM_INTERACTION.md §6.8 (Visualization Manager), §6.9 (Chart Narrative Generator) |

#### 13.2 Overnight Execution with User Absence

| Field | Description |
|-------|-------------|
| **Scenario Name** | Overnight Execution with User Absence |
| **Goal** | When the user is not monitoring execution (e.g., overnight run), the system must handle any failure autonomously — degrading, checkpointing, or pausing as needed — and present a complete summary when the user returns. |
| **Context** | A user starts a large pipeline before leaving for the day. The pipeline is expected to take 10 hours. |
| **Trigger** | User selects a strategy, confirms execution, and closes the laptop lid (system enters sleep) or walks away. |
| **Preconditions** | Pipeline is executing. The user is not present to respond to prompts. |
| **Participating Subsystems** | RT-01 (Execution Engine), RT-06 (Recovery Manager), RT-10 (Checkpoint System), RT-02 (Runtime Explanation Generator), RT-07 (Resource Observer), UL-01 (Workspace Manager), UL-06 (Report Generator), State Repository, Event Bus |
| **Expected Behavior** | Execution proceeds. If a recoverable failure occurs, RT-06 handles it autonomously (restore checkpoint, adjust parameters, retry). If resource pressure occurs, RT-01 degrades autonomously. If a decision requires user input (e.g., "Strategy change recommended"), RT-01 pauses at the next checkpoint and waits. When the user returns and opens ALR, UL-01 displays a status summary: "Your pipeline completed at 03:42 AM. Accuracy: 0.87. Three automatic adaptations occurred: memory pressure at 22:15 (batch size reduced), checkpoint created every 30 min (19 total). A full session report is ready." |
| **Failure Behavior** | If an unrecoverable failure occurs while the user is away, RT-01 creates an emergency checkpoint (with partial results), publishes `RecoveryFailed`, and pauses. UL-01 displays the failure prominently when the user returns. |
| **Recovery Behavior** | For paused-autonomous mode: when the user returns, they are prompted to resolve the decision point. For completed execution: the report is ready. |
| **Educational Impact** | The user receives a comprehensive session report that includes not just results, but a narrative of everything that happened during execution, including adaptations. |
| **Related Philosophy** | Learning Bridge (autonomous execution is still explained); Goal Driven (the system works toward the goal without requiring supervision). |
| **Related Quality Attribute** | Long-running Execution; Availability |
| **Traceability** | SYSTEM_FLOW.md §4.6 (Cancellation — similar autonomous handling); EXECUTION_SCENARIOS.md §5 (Interrupted Execution); DECISION_FLOW.md §4 (decision hierarchy for autonomous choices) |

---

### 14. Visualization Responsiveness Scenarios

#### 14.1 Living Chart Update During Compute-intensive Step

| Field | Description |
|-------|-------------|
| **Scenario Name** | Living Chart Update During Compute-intensive Step |
| **Goal** | Visualisations must remain responsive and update progressively even when the CPU is fully occupied by a compute-intensive step (e.g., training a large model). |
| **Context** | RT-01 is executing a compute-intensive training step using 100 % of one CPU core. The pipeline has five living charts (loss curve, feature importance, accuracy, confusion matrix, learning rate schedule) that should update every 5 seconds. |
| **Trigger** | A periodic timer in RT-08 (Visualization Manager) fires for the next chart update cycle. |
| **Preconditions** | RT-01 is in RUNNING state. RT-08 has active chart instances. HW-03 shows high CPU utilisation. |
| **Participating Subsystems** | RT-08 (Visualization Manager), RT-09 (Chart Narrative Generator), UL-05 (Visualization Renderer), HW-03 (CPU Monitor), RT-07 (Resource Observer), RT-01 (Execution Engine), State Repository |
| **Expected Behavior** | RT-08 reads the latest `execution_state` from the State Repository. It computes chart deltas (not full redraws) and writes incremental updates to `chart_states`. RT-09 reads the deltas and produces short narrative annotations. UL-05 renders the updates. If CPU is saturated, RT-08 dynamically reduces update frequency (5 s → 15 s) and writes only the most important chart deltas (loss curve > feature importance > others in priority order). The UI never freezes; charts always respond to user interaction (hover, zoom) within 200 ms. |
| **Failure Behavior** | If RT-08's update cycle takes longer than the configured interval (backlog builds), it skips intermediate updates and renders only the latest state. |
| **Recovery Behavior** | When CPU utilisation drops, RT-08 restores the normal update frequency. |
| **Educational Impact** | The user sees charts that always feel alive, even if updates are slightly slower during intensive computation. |
| **Related Philosophy** | Learning Bridge (visualisations are a primary learning mechanism and must remain usable). |
| **Related Quality Attribute** | Visualization Responsiveness; Performance |
| **Traceability** | PROGRESSIVE_VISUALIZATION.md (living chart concept); SUBSYSTEM_INTERACTION.md §6.8 (Visualization Manager), §6.9 (Chart Narrative Generator); UI_UX_GUIDE.md |

#### 14.2 Chart Narrative Delay During Rapid Step Completion

| Field | Description |
|-------|-------------|
| **Scenario Name** | Chart Narrative Delay During Rapid Step Completion |
| **Goal** | Chart narratives (RT-09) must not delay chart rendering (RT-08) — narratives are generated asynchronously and appended to charts after they are displayed. |
| **Context** | Multiple pipeline steps complete in rapid succession (each under 2 seconds). Each step triggers a chart update and a narrative. |
| **Trigger** | Steps 3, 4, and 5 complete within 4 seconds. RT-08 publishes three chart updates, each triggering RT-09. |
| **Preconditions** | RT-01 is executing a fast pipeline (e.g., data preprocessing steps). RT-08 is cycling at default frequency. |
| **Participating Subsystems** | RT-08 (Visualization Manager), RT-09 (Chart Narrative Generator), UL-05 (Visualization Renderer), State Repository, Event Bus |
| **Expected Behavior** | RT-08 writes chart deltas immediately for each step and publishes chart-update events. UL-05 renders the updated charts without waiting for narratives. RT-09 processes each chart update asynchronously. If narrative generation is slower than chart update frequency, RT-09 coalesces pending narratives for the same chart into a single combined narrative (e.g., "Steps 3–5 completed: features were normalised, split into train/test (80/20), and a Decision Tree was trained. Accuracy: 0.93."). Narratives appear in the UI slightly after the chart renders (within 2 seconds). |
| **Failure Behavior** | If RT-09 falls behind significantly (10+ pending updates), it drops intermediate narratives and generates a summary narrative for the batch. |
| **Recovery Behavior** | RT-09 catches up during idle periods. |
| **Educational Impact** | The user always sees up-to-date charts immediately. Narratives arrive shortly after, providing context for what changed. |
| **Related Philosophy** | Learning Bridge (narratives explain what charts show, but charts are the primary communication). |
| **Related Quality Attribute** | Visualization Responsiveness; Performance |
| **Traceability** | SUBSYSTEM_INTERACTION.md §6.9 (Chart Narrative Generator); EVENT_MODEL.md §4.5 (visualization events) |

---

### 15. Explainability Scenarios

#### 15.1 Hierarchical Explanation Drill-down

| Field | Description |
|-------|-------------|
| **Scenario Name** | Hierarchical Explanation Drill-down |
| **Goal** | Every explanation in the system must be hierarchically explorable — from a one-line summary to a full technical derivation — allowing users of all skill levels to understand at their own depth. |
| **Context** | The Knowledge Engine recommends a Decision Tree for a classification task. The user sees the one-line explanation and wants to understand why Decision Tree was preferred over Neural Network. |
| **Trigger** | The user clicks "Explain more" on the recommendation card in UL-03. |
| **Preconditions** | KE-07 has generated pre-execution explanations with three levels: summary, reasoning, and technical derivation. These are stored in `pre_execution_explanations`. |
| **Participating Subsystems** | KE-07 (Knowledge Explanation Generator), UL-03 (Knowledge Explanation Renderer), UL-08 (User Preferences Manager), State Repository, Event Bus |
| **Expected Behavior** | UL-03 publishes `ExplanationRequested {entity_id, depth_level: 2}`. KE-07 (or a cached response from State Repository) returns the level-2 explanation: "Your dataset has 150 rows and 4 features, which is small. Decision Trees perform well on such data without overfitting, and they provide clear visual rules. Neural Networks typically require thousands of examples to learn meaningful patterns, so they are not recommended here." If the user clicks "Explain more" again (depth_level: 3), KE-07 returns the technical derivation with rule weights, score vectors, and data statistics. Each level is self-contained and does not require reading previous levels. |
| **Failure Behavior** | If the requested depth level does not exist (e.g., level 4), UL-03 displays the deepest available level with a note: "This is the most detailed explanation available." |
| **Recovery Behavior** | Not applicable. |
| **Educational Impact** | The user controls the depth of learning. Beginners read the summary; advanced users explore the technical derivation. |
| **Related Philosophy** | Learning Bridge (explanations adapt to user curiosity); Deterministic Intelligence (explanations are rule-based, not generated ad-hoc). |
| **Related Quality Attribute** | Explainability; Transparency |
| **Traceability** | KNOWLEDGE_ENGINE.md §4.5 (Explanation Generation); SUBSYSTEM_INTERACTION.md §5.7 (Knowledge Explanation Generator), §7.3 (Knowledge Explanation Renderer); REFINEMENT_02_EXPLANATION_SYSTEM.md |

#### 15.2 Runtime Adaptation Explanation

| Field | Description |
|-------|-------------|
| **Scenario Name** | Runtime Adaptation Explanation |
| **Goal** | Every runtime adaptation — degradation, recovery, strategy change — must be accompanied by an immediate, contextual explanation that tells the user what happened, why, and what the consequence is. |
| **Context** | During execution, memory pressure triggers a degradation step: batch size is reduced from 1024 to 256. |
| **Trigger** | RT-01 initiates degradation level 2 (reduce batch size). |
| **Preconditions** | RT-01 is executing a gradient-based training step. RT-02 is subscribed to RT-01 adaptation events. |
| **Participating Subsystems** | RT-01 (Execution Engine), RT-02 (Runtime Explanation Generator), UL-04 (Runtime Explanation Renderer), RT-07 (Resource Observer), State Repository, Event Bus |
| **Expected Behavior** | When RT-01 reduces batch size, it writes a structured description of the adaptation to `execution_state.adaptation_log`. RT-02 observes the change (via state observation or event) and generates an explanation: "Memory usage reached 85 %. I reduced the batch size from 1024 to 256. This reduces memory consumption by 75 % and will allow training to continue safely. The training may take slightly longer, but the final model quality should be similar." RT-02 writes this to `runtime_explanations`. UL-04 renders it within 500 ms of the adaptation. |
| **Failure Behavior** | If RT-02 is backlogged (multiple adaptations in quick succession), explanations are queued and displayed in order. The most recent adaptation always includes a summary of all prior unacknowledged adaptations. |
| **Recovery Behavior** | Not applicable (explanations are generated per adaptation). |
| **Educational Impact** | The user learns the cause–effect relationship between resource constraints and algorithmic decisions. |
| **Related Philosophy** | Learning Bridge (every adaptation is explained, never silent). |
| **Related Quality Attribute** | Explainability; Transparency |
| **Traceability** | SUBSYSTEM_INTERACTION.md §6.2 (Runtime Explanation Generator); SYSTEM_FLOW.md §4.7 (degradation path with explanations); REFINEMENT_02_EXPLANATION_SYSTEM.md |

---

### 16. Learning Continuity Scenarios

#### 16.1 Cross-session Learning (User Skill Progression)

| Field | Description |
|-------|-------------|
| **Scenario Name** | Cross-session Learning Continuity |
| **Goal** | The system must recognise returning users across sessions and adapt its explanations, recommendations, and onboarding to match the user's demonstrated skill level — neither oversimplifying for experienced users nor overwhelming beginners. |
| **Context** | A user completes three ALR sessions over two weeks. By the third session, they have demonstrated understanding of basic concepts (train/test split, accuracy, overfitting). |
| **Trigger** | User launches ALR for the fourth session. UL-01 loads the existing workspace. |
| **Preconditions** | Previous sessions are complete. `user_session` and `user_preferences` contain history of completed goals, strategies selected, explanations expanded, and time spent per view. |
| **Participating Subsystems** | UL-01 (Workspace Manager), UL-08 (User Preferences Manager), KE-01 (Knowledge Engine), KE-07 (Knowledge Explanation Generator), UL-07 (Onboarding Manager), UL-03 (Knowledge Explanation Renderer), State Repository |
| **Expected Behavior** | UL-08 reads `user_action_history` and computes a proficiency estimate. UL-07 detects that the user is no longer a beginner (completed 3+ sessions, viewed level-2 explanations on previous sessions). It suppresses the full onboarding tour and shows only a concise "Welcome back" view. KE-01 adjusts the explanation depth: default explanations become slightly more technical (e.g., mentioning "bias–variance trade-off" instead of "balancing simple vs. complex"). The user can always request simpler explanations (depth_level: 1). |
| **Failure Behavior** | If `user_action_history` is corrupted or missing, UL-07 defaults to "new user" mode (safe choice). |
| **Recovery Behavior** | The user can manually adjust their proficiency level in preferences (UL-08). Manual preference overrides automated estimates. |
| **Educational Impact** | The user feels the system grows with them — explanations become progressively richer, never repetitive. |
| **Related Philosophy** | Learning Bridge (the system teaches adaptively); Goal Driven (user control overrides automation). |
| **Related Quality Attribute** | Learning Continuity; Explainability |
| **Traceability** | STATE_FLOW.md §3 (`user_action_history`, `user_preferences`); SUBSYSTEM_INTERACTION.md §7.8 (User Preferences Manager), §7.7 (Onboarding Manager); UI_UX_GUIDE.md |

#### 16.2 Explanation Refinement Through Feedback

| Field | Description |
|-------|-------------|
| **Scenario Name** | Explanation Refinement Through Feedback |
| **Goal** | When a user consistently requests deeper explanations in a specific topic area, the system must adapt the default explanation depth for that topic in future sessions, demonstrating learning continuity. |
| **Context** | Over multiple sessions, a user always expands explanations related to "gradient descent" to depth level 3, but accepts depth level 1 for "data preprocessing". |
| **Trigger** | The Knowledge Engine (KE-07) generates explanations for a strategy that includes gradient-based training. |
| **Preconditions** | `user_action_history` contains the drill-down pattern for previous gradient-descent explanations. |
| **Participating Subsystems** | KE-07 (Knowledge Explanation Generator), UL-03 (Knowledge Explanation Renderer), UL-08 (User Preferences Manager), KE-01 (Knowledge Engine), State Repository, Event Bus |
| **Expected Behavior** | KE-07 reads the user's topic-level preference profile from UL-08's state. For the gradient-descent portion of the explanation, it generates depth level 2 (one level above the default of 1) as the initial display. For data-preprocessing portions, it defaults to level 1. The user sees richer content for their area of interest immediately, without clicking "Explain more". A subtle indicator shows the depth level, and the user can still drill down or simplify. |
| **Failure Behavior** | If the preference profile is empty or unused, KE-07 uses system defaults (level 1 for all topics). |
| **Recovery Behavior** | The user can reset topic preferences to defaults via UL-08. |
| **Educational Impact** | The user receives personalised explanations that focus on areas where they want to learn more, saving time and maintaining engagement. |
| **Related Philosophy** | Learning Bridge (teaching adapts to the learner); Goal Driven (user feedback shapes system behaviour). |
| **Related Quality Attribute** | Learning Continuity; Explainability |
| **Traceability** | REFINEMENT_03_FEEDBACK_ARCHITECTURE.md (user-mediated feedback routing); SUBSYSTEM_INTERACTION.md §5.7 (Knowledge Explanation Generator); QUALITY_ATTRIBUTES.md §3.9 (Educational Value) |

---

### 17. Maintainability Scenarios

#### 17.1 Adding a New Algorithm Rule

| Field | Description |
|-------|-------------|
| **Scenario Name** | Adding a New Algorithm Rule |
| **Goal** | A developer must be able to add a new algorithm recommendation rule to the Knowledge Base without modifying any existing rules, scoring functions, or subsystem code. |
| **Context** | The development team wants to add support for "XGBoost" as a strategy for large classification tasks. |
| **Trigger** | A developer creates a new rule file in the Knowledge Pack format and places it in the rules directory. |
| **Preconditions** | The Knowledge Base uses a pluggable rule format. KE-04 (Rule Engine) reads all rule files at startup (or on pack reload). |
| **Participating Subsystems** | KE-04 (Rule Engine), KE-05 (Scorer), KE-06 (Ranker), KE-07 (Knowledge Explanation Generator), KE-01 (Knowledge Engine, coordinator), UL-08 (User Preferences Manager), State Repository |
| **Expected Behavior** | The new rule file defines: trigger conditions (e.g., "dataset rows > 10,000 AND task == classification AND features > 20"), strategy template ("XGBoost with hyperparameter ranges"), scoring dimensions (Performance: 0.85, Interpretability: 0.4, Educational Value: 0.6), and explanation template. KE-04 loads the rule at the next Knowledge Base reload (or startup). When a matching dataset–goal pair is encountered, the rule activates. KE-05 computes a score vector that includes the new strategy. KE-06 ranks it alongside existing strategies. KE-07 generates explanations referencing the new rule. No existing code is modified. |
| **Failure Behavior** | If the new rule has syntax errors or references undefined scoring dimensions, KE-04 logs an error during load, skips the rule, and continues with existing rules. |
| **Recovery Behavior** | The developer corrects the rule file and triggers a Knowledge Base reload. No system restart is required. |
| **Educational Impact** | Not user-facing. Measured by developer satisfaction: new rule added without touching core subsystems. |
| **Related Philosophy** | Deterministic Intelligence (rules extend without replacing); Goal Driven (developers are users of the Knowledge Base). |
| **Related Quality Attribute** | Maintainability; Extensibility |
| **Traceability** | QUALITY_ATTRIBUTES.md §3.5 (Extensibility target: new algorithm family requires only new rules + new step type); QUALITY_ATTRIBUTES.md §3.3 (Maintainability target: rule addition does not modify existing rules); KNOWLEDGE_ENGINE.md §4.2 (Rule Evaluation) |

#### 17.2 Subsystem Replacement Without Side Effects

| Field | Description |
|-------|-------------|
| **Scenario Name** | Subsystem Replacement Without Side Effects |
| **Goal** | A core subsystem (e.g., the Scorer) must be replaceable with a new implementation without requiring changes to any other subsystem, given the same interface contracts (state categories read/written, events produced/consumed). |
| **Context** | The team decides to replace KE-05 (Scorer) with a more sophisticated scoring engine that supports custom user-defined scoring dimensions. |
| **Trigger** | The new Scorer implementation is deployed. It writes to `score_vectors` (same state category) and reads from `activated_rules` and `user_preferences` (same as the old Scorer). |
| **Preconditions** | The new Scorer implements the same contract: reads `activated_rules` (KE-04's output), reads `user_preferences` (UL-08's output), writes `score_vectors`. It produces no events (same as old). It observes no events. |
| **Participating Subsystems** | KE-05 (Scorer — new implementation), KE-04 (Rule Engine), KE-06 (Ranker), KE-07 (Knowledge Explanation Generator), UL-08 (User Preferences Manager), State Repository |
| **Expected Behavior** | The new Scorer reads `activated_rules` from State Repository, computes enhanced score vectors (including user-defined dimensions), and writes to `score_vectors`. KE-06 reads `score_vectors` as before — the format is backward-compatible (new dimensions are simply ignored by the old Ranker, or the Ranker is updated in a separate change). The system operates identically from the perspective of all other subsystems. |
| **Failure Behavior** | If the new Scorer writes malformed `score_vectors` (missing required dimensions), KE-06 detects the anomaly and reverts to the last valid `score_vectors` version. A diagnostic is logged. |
| **Recovery Behavior** | The team can roll back to the previous Scorer implementation by reverting the deployment. The State Repository schema guarantees backward compatibility. |
| **Educational Impact** | Not user-facing. Measured by architecture metrics: number of unchanged subsystems = 30 out of 31. |
| **Related Philosophy** | Goal Driven (subsystem autonomy is maintained); Deterministic Intelligence (interface contracts guarantee behaviour). |
| **Related Quality Attribute** | Maintainability; Modularity |
| **Traceability** | QUALITY_ATTRIBUTES.md §3.6 (Modularity: any subsystem can be replaced without affecting others); ARCHITECTURE.md §6 (communication model enables replacement); SUBSYSTEM_INTERACTION.md (contracts defined for every subsystem) |

---

### 18. Extensibility Scenarios

#### 18.1 New Visualization Type

| Field | Description |
|-------|-------------|
| **Scenario Name** | New Visualization Type |
| **Goal** | A developer must be able to add a new chart type (e.g., 3D scatter plot or parallel coordinates) by adding a new renderer in the User Layer without modifying any Runtime Layer subsystem. |
| **Context** | The team wants to add a "parallel coordinates" chart for visualising high-dimensional data during profiling. |
| **Trigger** | Developer implements a new chart renderer component in UL-05 (Visualization Renderer). |
| **Preconditions** | UL-05 uses a plugin-based architecture for chart types. RT-08 writes chart states in a generic format (`chart_states` state category) that includes `chart_type` as a discriminator. |
| **Participating Subsystems** | UL-05 (Visualization Renderer — new chart type added), RT-08 (Visualization Manager), RT-09 (Chart Narrative Generator), KE-03 (Profiler — provides data for the new chart), State Repository |
| **Expected Behavior** | The new renderer registers itself as handling `chart_type: "parallel_coordinates"`. During profiling, KE-03 writes high-dimensional data summaries. RT-08 reads `execution_state` or `dataset_profile`, determines that a parallel-coordinates chart would be informative, and creates a chart instance with `chart_type: "parallel_coordinates"`. RT-09 generates appropriate narratives for the new chart type. UL-05 renders the parallel-coordinates view. The new visualisation appears in the profiling view without any changes to RT-08, RT-09, or KE-03. |
| **Failure Behavior** | If the new renderer has a bug, only the parallel-coordinates chart fails to render. Other chart types are unaffected. RT-08 continues to create chart instances; UL-05 silently skips unrenderable types. |
| **Recovery Behavior** | The developer debugs the renderer independently. No rollback of RT-08 or KE-03 is needed. |
| **Educational Impact** | Users gain a new way to explore data. The addition is seamless — no update to the runtime layer is needed. |
| **Related Philosophy** | Goal Driven (the system grows through user-facing additions, not core rewrites). |
| **Related Quality Attribute** | Extensibility; Maintainability |
| **Traceability** | QUALITY_ATTRIBUTES.md §3.5 (Extensibility target: new visualization type requires only a new chart renderer); PROGRESSIVE_VISUALIZATION.md; SUBSYSTEM_INTERACTION.md §6.8 (Visualization Manager), §7.5 (Visualization Renderer) |

#### 18.2 New Dataset Format Support

| Field | Description |
|-------|-------------|
| **Scenario Name** | New Dataset Format Support |
| **Goal** | The system must support adding a new dataset format reader by extending the Dataset Discovery subsystem (KE-02) without modifying any other subsystem, including the Profiler (KE-03). |
| **Context** | The team wants to add support for reading Parquet files (columnar storage format). Currently ALR supports CSV and JSON. |
| **Trigger** | A developer implements a Parquet reader module that conforms to the KE-02 extension interface. |
| **Preconditions** | KE-02 uses a reader-plugin architecture. `dataset_metadata` has a `format` field that downstream subsystems use to adjust behaviour. |
| **Participating Subsystems** | KE-02 (Dataset Discovery — new reader), KE-03 (Profiler), UL-01 (Workspace Manager), KE-01 (Knowledge Engine), State Repository |
| **Expected Behavior** | The new reader is placed in the readers directory. When a user specifies a `.parquet` file, KE-02 selects the Parquet reader (based on file extension). It reads metadata (row count, columns, schema), writes `dataset_metadata {format: "parquet", ...}`, and publishes `DatasetDiscovered`. KE-03 reads the profile: the `format` field does not change profiling logic — KE-03 reads data through a generic data-access interface that the Parquet reader provides. All downstream subsystems (KE-04, RT-03, etc.) are format-agnostic. |
| **Failure Behavior** | If the Parquet reader fails on a malformed file, KE-02 writes `dataset_error` (same as for CSV in Scenario 4.1). The user receives the same error-handling experience. |
| **Recovery Behavior** | The user can fall back to CSV export from the original data source. |
| **Educational Impact** | The user can work with industry-standard columnar formats without any change to their workflow. |
| **Related Philosophy** | Offline First (format support is bundled); Goal Driven (user goal, not file format, drives the interaction). |
| **Related Quality Attribute** | Extensibility; Maintainability |
| **Traceability** | SUBSYSTEM_INTERACTION.md §5.2 (Dataset Discovery — reads file system); ARCHITECTURE.md §7.2 (File System boundary); KNOWLEDGE_ENGINE.md §4.1 (profiling is format-agnostic) |

---

### 19. Scenario Coverage Summary

#### 19.1 Quality Attribute Matrix

The following table maps every scenario to the quality attributes it exercises.

| # | Scenario | Performance | Reliability | Recoverability | Availability | Offline Operation | Hardware Adaptation | Memory Pressure | CPU Saturation | Storage Limitation | Checkpoint Recovery | Long-running Execution | Visualization Responsiveness | Explainability | Learning Continuity | Maintainability | Extensibility |
|---|----------|:-----------:|:-----------:|:--------------:|:------------:|:-----------------:|:------------------:|:---------------:|:--------------:|:------------------:|:-------------------:|:----------------------:|:---------------------------:|:--------------:|:------------------:|:--------------:|:-------------:|
| 3.1 | Pipeline Startup Latency | ✓ | | | ✓ | | | | | | | | | | | | |
| 3.2 | Profile Computation Throughput | ✓ | ✓ | | | | | | | | | | | | | | |
| 3.3 | Strategy Recommendation Throughput | ✓ | | | | | | | | | | | | ✓ | | | |
| 4.1 | Dataset Integrity Failure | | ✓ | | | | | | | | | | | | | | |
| 4.2 | Numerical Instability in Execution | | ✓ | ✓ | | | | | | | | | | | | | |
| 4.3 | Deterministic Re-execution Verification | | ✓ | | | | | | | | | | | | | | |
| 5.1 | Recovery from Execution Engine Crash | | | ✓ | | | | | | | ✓ | | | | | | |
| 5.2 | Recovery from Power Loss | | | ✓ | ✓ | | | | | | ✓ | | | | | | |
| 6.1 | Cold Start Availability | | | | ✓ | | | | | | | | | | | | |
| 6.2 | Availability During Optional LLM Failure | | | | ✓ | ✓ | | | | | | | | | | | |
| 7.1 | Full Offline Session Lifecycle | | | | | ✓ | | | | | | | | | | | |
| 7.2 | Knowledge Pack Update While Offline | | | | | ✓ | | | | | | | | | | | ✓ |
| 8.1 | GPU Unavailability Fallback | | | | | | ✓ | | | | | | | | | | |
| 8.2 | CPU Thermal Throttling Adaptation | ✓ | | | | | ✓ | | ✓ | | | | | | | | |
| 9.1 | Gradual Memory Pressure During Training | | | ✓ | | | | ✓ | | | | | | | | | |
| 9.2 | Sudden Memory Spike | | ✓ | | | | | ✓ | | | | | | | | | |
| 10.1 | CPU Saturation from Competing Processes | ✓ | | | | | | | ✓ | | | | | | | | |
| 10.2 | Single-Core Execution on Limited CPU | | | | | | ✓ | | ✓ | | | | | | | | |
| 11.1 | Insufficient Disk Space for Checkpoint | | | ✓ | | | | | | ✓ | ✓ | | | | | | |
| 11.2 | Large Dataset Exceeds Storage Workspace | | | | ✓ | | | | | ✓ | | | | | | | |
| 12.1 | Checkpoint Integrity Verification Failure | | ✓ | | | | | | | | ✓ | | | | | | |
| 12.2 | Checkpoint at Every Step Boundary | | | ✓ | | | | | | | ✓ | | | | | | |
| 13.1 | Multi-hour Training Session | | | | | | | | | | | ✓ | ✓ | | | | |
| 13.2 | Overnight Execution with User Absence | | | | ✓ | | | | | | | ✓ | | | | | |
| 14.1 | Living Chart Update During Compute Step | | | | | | | | | | | | ✓ | | | | |
| 14.2 | Chart Narrative Delay During Rapid Steps | | | | | | | | | | | | ✓ | | | | |
| 15.1 | Hierarchical Explanation Drill-down | | | | | | | | | | | | | ✓ | | | |
| 15.2 | Runtime Adaptation Explanation | | | | | | | | | | | | | ✓ | | | |
| 16.1 | Cross-session Learning Continuity | | | | | | | | | | | | | ✓ | ✓ | | |
| 16.2 | Explanation Refinement Through Feedback | | | | | | | | | | | | | ✓ | ✓ | | |
| 17.1 | Adding a New Algorithm Rule | | | | | | | | | | | | | | | ✓ | ✓ |
| 17.2 | Subsystem Replacement Without Side Effects | | | | | | | | | | | | | | | ✓ | |
| 18.1 | New Visualization Type | | | | | | | | | | | | | | | | ✓ |
| 18.2 | New Dataset Format Support | | | | | | | | | | | | | | | ✓ | ✓ |

#### 19.2 Subsystem Coverage

All 31 subsystems are referenced across the scenarios:

| Layer | Subsystem ID | Scenarios |
|-------|-------------|-----------|
| **Hardware** | HW-01 Hardware Profiler | 3.2, 5.2, 6.1, 8.1, 8.2, 10.2 |
| | HW-02 Capability Model | 3.1, 3.2, 3.3, 6.1, 8.1, 8.2, 9.1, 10.1, 10.2, 11.2 |
| | HW-03 CPU Monitor | 4.2, 6.1, 8.2, 10.1, 10.2, 13.1, 14.1 |
| | HW-04 Memory Monitor | 4.2, 6.1, 6.2, 9.1, 9.2, 13.1 |
| | HW-05 GPU Abstraction | 6.1, 8.1 |
| | HW-06 Storage Monitor | 3.2, 4.1, 6.1, 11.1, 11.2, 12.2 |
| | HW-07 I/O Scheduler | 3.2, 4.1, 12.2 |
| **Knowledge** | KE-01 Knowledge Engine | 3.1, 3.3, 7.2, 8.1, 10.2, 16.1, 16.2, 17.1, 18.2 |
| | KE-02 Dataset Discovery | 3.2, 4.1, 11.2, 18.2 |
| | KE-03 Profiler | 3.2, 4.1, 11.2, 18.1, 18.2 |
| | KE-04 Rule Engine | 3.3, 4.3, 7.2, 17.1, 17.2 |
| | KE-05 Scorer | 3.3, 4.3, 7.2, 17.1, 17.2 |
| | KE-06 Ranker | 3.3, 4.3, 17.1, 17.2 |
| | KE-07 Knowledge Explanation Generator | 3.3, 6.2, 7.2, 15.1, 16.1, 16.2, 17.1, 17.2 |
| **Runtime** | RT-01 Execution Engine | 3.1, 4.1, 4.2, 4.3, 5.1, 5.2, 8.1, 8.2, 9.1, 9.2, 10.1, 10.2, 11.1, 12.1, 12.2, 13.1, 13.2, 14.1, 15.2 |
| | RT-02 Runtime Explanation Generator | 4.2, 5.1, 5.2, 8.1, 8.2, 9.1, 9.2, 10.1, 11.1, 12.1, 13.1, 13.2, 15.2 |
| | RT-03 Pipeline Planner | 3.1, 8.1, 10.2 |
| | RT-04 Memory Manager | 4.2, 6.2, 9.1, 9.2 |
| | RT-05 Scheduler | 3.1, 4.3, 5.1, 5.2, 8.2, 10.1, 10.2 |
| | RT-06 Recovery Manager | 4.2, 5.1, 11.1, 12.1, 13.2 |
| | RT-07 Resource Observer | 3.2, 6.1, 8.2, 9.1, 10.1, 13.1, 13.2, 14.1, 15.2 |
| | RT-08 Visualization Manager | 5.2, 9.1, 10.2, 13.1, 14.1, 14.2, 18.1 |
| | RT-09 Chart Narrative Generator | 9.1, 13.1, 14.1, 14.2, 18.1 |
| | RT-10 Checkpoint System | 4.2, 5.1, 5.2, 11.1, 12.1, 12.2, 13.1, 13.2 |
| **User** | UL-01 Workspace Manager | 3.1, 3.2, 4.1, 4.2, 5.1, 5.2, 6.1, 7.2, 11.1, 11.2, 12.1, 13.2, 16.1, 18.2 |
| | UL-02 Goal Interface | 3.1, 4.1, 11.2 |
| | UL-03 Knowledge Explanation Renderer | 6.2, 15.1, 16.1, 16.2 |
| | UL-04 Runtime Explanation Renderer | 6.2, 15.2 |
| | UL-05 Visualization Renderer | 5.2, 13.1, 14.1, 14.2, 18.1 |
| | UL-06 Report Generator | 7.1, 13.2 |
| | UL-07 Onboarding Manager | 6.1, 16.1 |
| | UL-08 User Preferences Manager | 6.1, 7.2, 15.1, 16.1, 16.2, 17.1, 17.2 |

#### 19.3 Key Architectural Properties Validated

| Property | Validated By |
|----------|-------------|
| Indirect communication only (no direct calls) | All scenarios — every interaction goes through State Repository or Event Bus |
| Event payload ≤ 256 bytes | All scenarios — events carry only identifiers; data lives in State Repository |
| One primary writer per state category | Scenario 17.2 (subsystem replacement without side effects) |
| Checkpoint at every step boundary | Scenario 12.2 |
| Degradation before failure | Scenarios 9.1, 10.1, 8.2 |
| Offline as primary experience | Scenarios 7.1, 7.2, 6.2 |
| Deterministic recommendations | Scenario 4.3 |
| Explanation as first-class output | Scenarios 15.1, 15.2, 16.2 |
| User-mediated feedback routing | Scenarios 16.1, 16.2 |
| Autonomous recovery without user intervention | Scenarios 5.1, 13.2, 4.2 |

#### 19.4 Relationship with Other Documents

| Document | Relationship |
|----------|-------------|
| SYSTEM_FLOW.md | Every scenario traces phases and alternative paths defined in the system flow |
| SUBSYSTEM_INTERACTION.md | Scenarios reference subsystem IDs (HW-01 through UL-08) and their defined interactions |
| STATE_FLOW.md | State transitions are exercised in failure, recovery, and adaptation scenarios |
| EVENT_MODEL.md | Events drive all scenario triggers; payloads stay within the ≤ 256-byte budget |
| EXECUTION_SCENARIOS.md | Quality scenarios complement execution scenarios by exercising non-functional requirements |
| QUALITY_ATTRIBUTES.md | Each scenario traces to quality attribute definitions and targets |
| CORE_PHILOSOPHY.md | "Related Philosophy" field ties every scenario to the five immutable pillars |
| ARCHITECTURE.md | Architectural properties (indirect communication, state ownership, etc.) are validated across scenarios |
| REFINEMENT_05_RUNTIME_COMMUNICATION.md | Communication rules are respected in every inter-subsystem interaction |
| DECISION_FLOW.md | Decision hierarchy is respected: KE owns strategy decisions, RT-01 owns execution decisions, etc. |

---

*End of QUALITY_SCENARIOS.md — 34 scenarios covering 16 quality attributes across all 31 subsystems of the ALR Blueprint v1.0.*

*Document generated from the ALR Blueprint v1.0 architecture. The SAS v1.0 architecture is frozen — this document describes operational scenarios within the existing architecture without modifying it.*
