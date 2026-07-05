# EXECUTION_LIFECYCLE.md — Autonomous Learning Runtime (ALR)

**Document ID:** ALR-ELC-001  
**Revision:** 1.0  
**Status:** APPROVED  
**Architecture Baseline:** SAS v1.0 (FROZEN)  
**Blueprint Reference:** SBRC v1.0 (APPROVED)  
**Scope:** Complete execution lifecycle specification for the Autonomous Learning Runtime

---

## Table of Contents

1. Purpose  
2. Primary Execution Lifecycle  
   2.1 Goal Definition  
   2.2 Dataset Discovery & Profiling  
   2.3 Knowledge Engine Reasoning  
   2.4 Strategy Selection  
   2.5 Pipeline Planning  
   2.6 Scheduling  
   2.7 Execution  
   2.8 Reflection & Completion  
3. Alternative Paths  
   3.1 PAUSE/RESUME  
   3.2 CANCELLATION  
   3.3 STRATEGY_CHANGE  
   3.4 DEGRADATION  
   3.5 FAILURE_RECOVERY  
   3.6 CHECKPOINT_RESTORE  
   3.7 OFFLINE_MODE  
   3.8 LLM_ENHANCEMENT  
   3.9 HARDWARE_CHANGE  
4. Lifecycle Quality Guarantees  
5. Lifecycle State Map  
6. Lifecycle Events Summary  
7. Relationship with Runtime Documents  

---

## 1. Purpose

A formal execution lifecycle is the foundation of runtime determinism in the Autonomous Learning Runtime (ALR). Without an explicitly defined lifecycle, every execution becomes an ad-hoc sequence of operations whose behavior cannot be predicted, replicated, or audited. The lifecycle transforms the runtime from a collection of loosely coupled subsystems into a deterministic engine where every transition is governed, every state is observable, and every failure has a prescribed recovery path.

The lifecycle serves six foundational purposes:

**Determinism.** By fixing the sequence of phases, the order of state transitions, and the conditions under which each phase begins and ends, the runtime guarantees that identical goals processed through identical system conditions produce identical execution paths. This is the bedrock requirement for educational reproducibility: a learner must be able to retrace their analytical journey.

**Observability.** Every phase transition publishes an event. Every state write is timestamped and attributed. Every decision point logs its inputs, evaluation criteria, and outcome. The lifecycle makes the runtime fully transparent — no operation occurs without leaving an audit trace.

**Resilience.** Because every phase defines its own failure modes and recovery paths, failures are contained within phase boundaries. A profiling failure does not corrupt the execution engine state. A scheduling failure does not invalidate the strategy selection. This containment is the architectural mechanism that prevents cascading failures.

**Controllability.** The user — or an automated supervisor — can pause, cancel, or redirect execution at any phase boundary. The lifecycle guarantees that these control operations are safe: no handles are leaked, no state is left inconsistent, and resumption is always possible from the last committed checkpoint.

**Resource Governance.** Each phase declares its resource requirements and bounded duration. The scheduler and execution engine use these declarations to allocate compute, memory, and storage proportionally. Degradation paths activate automatically when resources fall below phase requirements.

**Educational Integrity.** The lifecycle preserves the pedagogical intent of every learning goal. Reflection and completion phases ensure that raw execution results are transformed into intelligible educational artifacts. The lifecycle does not merely execute — it teaches.

The remainder of this document specifies every phase, every transition, and every alternative path that constitutes the ALR execution lifecycle.

---

## 2. Primary Execution Lifecycle

The primary lifecycle consists of eight sequential phases. Each phase is fully specified with its identifier, description, owning subsystem, state repository writes, published events, OEDEO cycle mapping, entry and exit criteria, and failure behavior.

The phases execute in order: Goal Definition → Dataset Discovery & Profiling → Knowledge Engine Reasoning → Strategy Selection → Pipeline Planning → Scheduling → Execution → Reflection & Completion. No phase may be entered until its predecessor has met its exit criteria. No phase may exit until its own exit criteria are satisfied or a terminal failure is declared.

---

### 2.1 Goal Definition

**Phase ID:** GOAL_DEFINITION  
**Description:** The user specifies a learning goal, identifies the target dataset, and defines any constraints or preferences that govern the execution. This is the single entry point into the lifecycle.  
**Owner:** Goal Interface (Subsystem UL-01)  
**State Written:** `current_goal` — a structured record containing goal type, target dataset identifier, constraints (temporal, resource, accuracy), and user preferences.  
**Events Published:** `GoalDefined` — carries the validated goal payload for downstream subscribers.  
**OEDEO Mapping:** The user action triggers the Observe phase of the Knowledge Engine's OEDEO cycle. The KE observes the goal definition event to begin dataset discovery.  

#### Entry Criteria
- The runtime is in the READY state (see STATE_FLOW.md: EE state machine).
- No other goal is currently active. If a prior goal exists and is incomplete, the runtime must be in CANCELLATION or COMPLETED state before a new goal can be defined.
- The Goal Interface (UL-01) is initialized and connected to the State Repository.

#### Process
1. The user selects a goal template from the available catalog, or constructs a custom goal specification. Goal templates include: Exploratory Analysis, Hypothesis Testing, Model Building, Concept Learning, and Skill Practice.
2. The user provides the target dataset identifier. The system validates that the identifier is well-formed and that the dataset is accessible (basic connectivity check; full profiling occurs in the next phase).
3. The user optionally specifies constraints: maximum execution time, memory limit, accuracy threshold, privacy level, or specific algorithms to include or exclude.
4. The Goal Interface validates the complete goal specification against the Goal Schema. Validation checks include: required fields present, data types correct, constraints internally consistent (e.g., no contradictory bounds), and dataset identifier format valid.
5. Upon successful validation, the Goal Interface writes the goal record to the `current_goal` state key in the State Repository.
6. The `GoalDefined` event is published to the runtime event bus.

#### Exit Criteria
- `current_goal` is written and confirmed in the State Repository.
- `GoalDefined` event has been published and acknowledged by the event bus.
- The runtime transitions to DATASET_PROFILING phase.

#### Failure Modes
- **Invalid Goal Specification:** The goal fails schema validation. The user is prompted with specific validation errors and invited to correct. No state is written. No event is published.
- **Dataset Identifier Not Resolvable:** The dataset identifier format is valid but the system cannot establish basic connectivity. The user is notified and may correct the identifier or select an alternative dataset.
- **Runtime Not Ready:** The runtime is in a state that does not accept new goals (e.g., RECOVERING, RUNNING). The Goal Interface returns a status message indicating the current state and estimated time to readiness.

---

### 2.2 Dataset Discovery & Profiling

**Phase ID:** DATASET_PROFILING  
**Description:** The runtime discovers the referenced dataset, reads its metadata, computes a comprehensive profile, and writes the profile for downstream consumption. This phase transforms raw dataset references into actionable intelligence.  
**Owner:** Dataset Discovery (Subsystem KE-01) and Profiler (Subsystem KE-02)  
**States Written:**  
- `dataset_metadata` — schema, column types, row count, source format, access path.  
- `dataset_profile` — statistical summaries (distributions, null counts, cardinalities, correlations), data quality indicators, and inferred semantic types.  
**Events Published:** `DatasetDiscovered`, `ProfileCompleted`  
**OEDEO Mapping:** Full OEDEO cycle: KE-Observe (observes goal from GoalDefined event), KE-Evaluate (assesses dataset accessibility and discovery requirements), KE-Decide (determines profiling depth based on goal type), KE-Execute (runs profiler), KE-Observe (verifies profile completeness).  

#### Entry Criteria
- `current_goal` is present and validated (GOAL_DEFINITION phase exit criterion met).
- Dataset identifier is extracted from the goal record.
- Dataset Discovery (KE-01) and Profiler (KE-02) are initialized.

#### Process
1. Dataset Discovery (KE-01) resolves the dataset identifier to a concrete access path. This may involve filesystem traversal, database connection string resolution, or cloud storage URI parsing.
2. KE-01 reads the dataset metadata: schema inference, column names and data types, row count estimation, and source format detection (CSV, Parquet, database table, etc.).
3. KE-01 writes `dataset_metadata` to the State Repository and publishes `DatasetDiscovered`.
4. Profiler (KE-02) consumes the metadata and begins profiling. Profiling depth is determined by the goal type and any explicit constraints in the goal record.
5. KE-02 computes: per-column statistics (mean, median, standard deviation, min, max, quantiles for numeric columns; frequency distributions for categorical columns; length distributions for text columns); null value counts and percentages; cardinality estimates; correlation matrix for numeric columns; data quality metrics (completeness, consistency, uniqueness); inferred semantic types (e.g., "this column appears to be a date" or "this column appears to be a foreign key").
6. For large datasets, profiling proceeds in a streaming or sampled fashion to bound memory usage. The profile includes a confidence indicator reflecting the sampling ratio.
7. KE-02 writes `dataset_profile` and publishes `ProfileCompleted`.

#### Exit Criteria
- `dataset_metadata` and `dataset_profile` are written and confirmed.
- `ProfileCompleted` event published.
- The runtime transitions to KE_REASONING phase.

#### Failure Modes
- **Dataset Inaccessible:** The dataset cannot be reached (network error, permissions denied, file not found). The user is notified with the specific error. No profile is written. The lifecycle may either terminate (user must correct and restart) or enter a waiting state if the issue is transient.
- **Corruption Detected:** The dataset has structural issues (schema mismatches, encoding errors, corrupted rows). The profiler computes a partial profile with all available data and attaches warnings to the profile record. The partial profile is written. Downstream phases receive the profile with warning flags and may adjust their behavior.
- **Profiling Timeout:** Profiling exceeds its bounded duration. The partial profile available at timeout is captured and written with a timeout warning. The phase exits with a degraded profile.

---

### 2.3 Knowledge Engine Reasoning

**Phase ID:** KE_REASONING  
**Description:** The Knowledge Engine (KE) activates applicable rules, scores potential learning strategies, ranks them by suitability, and generates pre-execution explanations for each recommendation. This phase embodies the runtime's educational intelligence.  
**Owner:**  
- Rule Engine (KE-03) — activates rules matching the goal and profile.  
- Scorer (KE-04) — computes suitability scores for each strategy.  
- Ranker (KE-05) — orders strategies by combined score vector.  
- Knowledge Explanation Generator (KE-06) — produces human-readable explanations for each recommended strategy.  
**States Written:**  
- `activated_rules` — rules that matched the current goal-profile context.  
- `score_vectors` — multi-dimensional scores (relevance, complexity, resource fit, pedagogical alignment) for each evaluated strategy.  
- `ranked_strategies` — strategies ordered by composite score with metadata.  
- `pre_execution_explanations` — explanations generated for each ranked strategy.  
**Events Published:** `StrategyRecommendationsReady`  
**OEDEO Mapping:** Full OEDEO cycle: KE-Observe (observes profile from ProfileCompleted), KE-Evaluate (activates rules against profile), KE-Decide (selects scoring regime and ranking algorithm), KE-Execute (runs scorer, ranker, explanation generator), KE-Observe (validates recommendation coherence).  

#### Entry Criteria
- `dataset_profile` is present (DATASET_PROFILING phase exit criterion met).
- Rule Engine (KE-03), Scorer (KE-04), Ranker (KE-05), and Knowledge Explanation Generator (KE-06) are initialized.

#### Process
1. The Rule Engine (KE-03) loads the rule set from the Knowledge Base. Rules are matched against the combination of goal type and dataset profile characteristics.
2. For each matching rule, KE-03 records the rule identifier, match confidence, and activation context. All activated rules are written to `activated_rules`.
3. The Scorer (KE-04) evaluates the activated rules to produce candidate strategies. Each strategy receives a score vector with dimensions: relevance to goal, pedagogical complexity, resource consumption fit, and algorithmic diversity.
4. Score vectors are normalized onto a common scale (0.0–1.0) and written to `score_vectors`.
5. The Ranker (KE-05) computes a composite score for each strategy using the configured weighting function (default: weighted arithmetic mean with tunable coefficients). Strategies are sorted by composite score descending.
6. The top-N strategies (configurable; default N=5) are written to `ranked_strategies`. Each strategy record includes: strategy identifier, composite score, individual score vector, required capabilities, estimated resource consumption, and risk indicators.
7. The Knowledge Explanation Generator (KE-06) produces human-readable explanations for each ranked strategy. Explanations describe why the strategy is appropriate for the goal, what dataset features drove the recommendation, what trade-offs exist, and what the learner should expect.
8. All four state keys are written. `StrategyRecommendationsReady` is published.

#### Exit Criteria
- `activated_rules`, `score_vectors`, `ranked_strategies`, and `pre_execution_explanations` all written and confirmed.
- `StrategyRecommendationsReady` published.
- The runtime transitions to STRATEGY_SELECTION phase.

#### Failure Modes
- **No Applicable Rules:** The rule engine finds zero rules matching the goal-profile context. A fallback strategy is activated: a generic default strategy applicable to any goal type (e.g., "Basic Statistical Exploration"). The fallback is flagged in `ranked_strategies` with an explanatory note.
- **Rule Conflict:** Two or more rules produce contradictory recommendations for the same strategy dimension. The conflict resolution policy applies: the rule with the highest priority (determined by rule metadata) wins. The conflict and resolution are recorded in `activated_rules` metadata for auditability.
- **Explanation Generation Failure:** KE-06 fails to generate explanations (e.g., template rendering error). `ranked_strategies` is still written, and `pre_execution_explanations` contains an empty or default explanation. The event is still published.

---

### 2.4 Strategy Selection

**Phase ID:** STRATEGY_SELECTION  
**Description:** The user reviews the Knowledge Engine's recommendations, examines explanations, and selects a strategy for execution. This is the primary user decision point in the lifecycle.  
**Owner:** Knowledge Explanation Renderer (UL-02) and the User  
**State Read:** `ranked_strategies` (from KE_REASONING)  
**Events Published:** `StrategySelected` — carries the selected strategy identifier and any user modifications.  

#### Entry Criteria
- `ranked_strategies` and `pre_execution_explanations` are present (KE_REASONING phase exit criterion met).
- Knowledge Explanation Renderer (UL-02) is initialized and connected to the user interface channel.

#### Process
1. The Knowledge Explanation Renderer (UL-02) reads `ranked_strategies` and `pre_execution_explanations` from the State Repository.
2. UL-02 renders the recommendations in the user interface: strategy names, composite scores, score breakdowns, explanations, and risk indicators.
3. The user reviews the recommendations. The user may select one of the ranked strategies as-is, select a strategy with modifications (e.g., adjusting a parameter), or request a completely custom strategy.
4. If the user selects a strategy, the selection is validated: the strategy identifier must exist in `ranked_strategies` (or be a well-formed custom strategy), and any modifications must pass schema validation.
5. Upon validation, `StrategySelected` is published. The selected strategy is recorded as the active strategy for the remainder of the lifecycle.

#### Exit Criteria
- Strategy selected and validated.
- `StrategySelected` event published.
- The runtime transitions to PIPELINE_PLANNING phase.

#### Failure Modes
- **User Does Not Select:** The user takes no action within the configured timeout period (default: 5 minutes). A default strategy is automatically selected: the highest-ranked strategy from `ranked_strategies`. The `StrategySelected` event is published with an `auto_selected: true` flag.
- **User Selects Invalid Strategy:** The user specifies a strategy identifier not in `ranked_strategies` and not recognizable as a custom strategy. The system notifies the user and requests a valid selection. The phase does not exit until a valid selection is made.
- **User Cancels:** The user explicitly cancels the selection dialog. This triggers the CANCELLATION alternative path (see Section 3.2).

---

### 2.5 Pipeline Planning

**Phase ID:** PIPELINE_PLANNING  
**Description:** The selected strategy is decomposed into an ordered sequence of executable steps. The planner constructs a directed acyclic graph (DAG) of operations, assigns resource budgets per step, and inserts checkpoint directives at appropriate boundaries.  
**Owner:** Pipeline Planner (Subsystem RT-01)  
**State Written:** `pipeline` — a structured plan containing steps, dependencies, resource budgets, checkpoint markers, and estimated duration.  
**Events Published:** `PipelineGenerated`  

#### Entry Criteria
- Strategy selected (STRATEGY_SELECTION phase exit criterion met).
- Pipeline Planner (RT-01) is initialized.
- The selected strategy's capability requirements are known and verifiable against available runtime capabilities.

#### Process
1. RT-01 loads the strategy definition from the Knowledge Base. Each strategy encodes a template of operations, permissible ordering constraints, and parameterization rules.
2. RT-01 instantiates the template for the specific goal and dataset: operation nodes are bound to concrete algorithms and parameters derived from the goal constraints and dataset profile.
3. Dependencies between nodes are resolved. Operations that depend on output of prior operations are linked. Independent operations are identified for potential parallel execution.
4. Resource budgets are assigned per step: estimated CPU time, memory ceiling, temporary storage, and expected output size.
5. Checkpoint directives are inserted at step boundaries where the state size is manageable and the operation is idempotent. Checkpoint placement follows the CHECKPOINT_MODEL.md guidelines.
6. The complete pipeline is serialized to the `pipeline` state key. Each step record contains: step identifier, operation type, parameters, dependencies, resource budget, checkpoint flag, and estimated duration.
7. `PipelineGenerated` is published.

#### Exit Criteria
- `pipeline` written and confirmed.
- `PipelineGenerated` event published.
- The runtime transitions to SCHEDULING phase.

#### Failure Modes
- **Strategy Cannot Be Decomposed:** The selected strategy's template is incompatible with the goal or dataset (e.g., the strategy requires labeled data but the dataset is unlabeled). The user is notified with a description of the incompatibility. The system returns to STRATEGY_SELECTION to allow an alternative strategy.
- **Insufficient Resources for Pipeline:** The sum of resource budgets exceeds the runtime's current capacity. RT-01 attempts to produce a reduced pipeline (e.g., fewer iterations, smaller sample). If reduction is impossible, the user is notified and may adjust constraints or select a different strategy.

---

### 2.6 Scheduling

**Phase ID:** SCHEDULING  
**Description:** Pipeline steps are dispatched to the execution engine one at a time (or in parallel, where the pipeline indicates independent operations). The scheduler maintains step status, enforces ordering constraints, and manages dispatch timing.  
**Owner:** Scheduler (Subsystem RT-02)  
**State Written:** `step_status` — current status (PENDING, DISPATCHED, RUNNING, COMPLETED, FAILED, SKIPPED) for each step.  
**Events Published:** `StepDispatched` — published each time a step is dispatched to the execution engine.  

#### Entry Criteria
- `pipeline` is present (PIPELINE_PLANNING phase exit criterion met).
- Scheduler (RT-02) is initialized.
- Execution Engine (RT-04) is in READY state.

#### Process
1. RT-02 reads the pipeline and initializes `step_status` for all steps to PENDING.
2. RT-02 identifies steps whose dependencies are all satisfied (initially, steps with no dependencies).
3. For each ready step, RT-02 checks resource availability against the step's budget. If resources are sufficient, the step is dispatched.
4. Upon dispatch, RT-02 writes the step status to DISPATCHED and publishes `StepDispatched` with the step identifier and dispatch timestamp.
5. RT-02 monitors step completion via the `StepCompleted` event from the Execution Engine. On completion, RT-02 marks the step as COMPLETED and evaluates downstream dependencies.
6. Steps whose dependencies are now satisfied move from PENDING to dispatch-ready status.
7. If the pipeline allows parallel execution, RT-02 dispatches multiple independent steps concurrently, subject to resource capacity.
8. Scheduling continues until all steps have reached COMPLETED or FAILED status.

#### Exit Criteria
- All steps have terminal status (COMPLETED or FAILED).
- If all steps COMPLETED, the runtime transitions to REFLECTION_COMPLETION.
- If one or more steps FAILED and recovery is not possible, the runtime enters FAILURE_RECOVERY or terminates.

#### Failure Modes
- **Step Cannot Be Dispatched:** A step is ready (dependencies satisfied) but resources are insufficient. RT-02 retries dispatch after a backoff interval (1s, 2s, 4s, 8s — max 5 retries). If all retries are exhausted, the step is marked FAILED.
- **Scheduler Queue Overflow:** The number of ready steps exceeds the scheduler's dispatch capacity. Steps are queued and dispatched in FIFO order within priority tiers.
- **Orphaned Step:** A step's dependencies are satisfied but the step itself is undefined in the pipeline (data corruption). The step is marked FAILED with a corruption flag.

---

### 2.7 Execution

**Phase ID:** EXECUTION  
**Description:** Each dispatched pipeline step is executed by the Execution Engine. The EE manages the computational lifecycle of each step: parameter binding, resource allocation, execution monitoring, output capture, and cleanup.  
**Owner:** Execution Engine (Subsystem RT-04)  
**States Written:**  
- `execution_state` — the current state of the EE state machine (see STATE_FLOW.md).  
- `execution_metrics` — per-step and aggregate metrics: CPU time, memory peak, I/O bytes, elapsed wall time.  
**Events Published:**  
- `ExecutionStarted` — published when the EE begins executing a step.  
- `StepCompleted` — published when a step finishes successfully.  
- `PipelineCompleted` — published when all steps in the pipeline are complete.  
- `ExecutionPaused` — published when execution is paused (see Section 3.1).  
- `ExecutionResumed` — published when execution resumes from pause.  

#### Entry Criteria
- Step is in DISPATCHED status (SCHEDULING phase).
- Execution Engine is in READY or RESUMED state.
- Required resources (compute, memory, storage) are allocated and reserved.

#### Process
1. EE receives the dispatched step from the Scheduler. The step includes its operation type, parameters, resource budget, and checkpoint flag.
2. EE transitions from READY to RUNNING state. `ExecutionStarted` is published.
3. EE binds the operation parameters — resolving any late-bound values from the pipeline context or the State Repository.
4. EE allocates the resources specified in the step budget: CPU cores, memory ceiling, temporary workspace.
5. EE executes the operation. During execution, EE monitors resource consumption and compares against the budget. If consumption approaches the budget ceiling, EE may throttle or, if the DEGRADATION threshold is crossed, activate the degradation path.
6. Upon operation completion, EE captures output artifacts: result files, metrics, log excerpts, and any intermediate state required for checkpointing.
7. EE writes the output artifacts to the State Repository or workspace. `execution_metrics` is updated with the step's resource consumption.
8. EE transitions to READY state. `StepCompleted` is published.
9. After the final step, EE transitions to COMPLETED state and publishes `PipelineCompleted`.

#### Exit Criteria
- All steps executed (terminal state: COMPLETED or FAILED).
- `PipelineCompleted` published (if all steps succeeded).
- The runtime transitions to REFLECTION_COMPLETION.

#### Failure Modes
- **Step Execution Failure:** The operation throws an error, produces invalid output, or violates a constraint. The EE captures the error context, marks the step as FAILED, and evaluates the failure against the RECOVERY_MODEL.md policy. Depending on policy: retry the step, skip the step, enter FAILURE_RECOVERY, or abort the pipeline.
- **Resource Budget Exceeded:** The step exceeds its allocated resources without crossing into degradation territory. The EE terminates the step with an out-of-budget error. Recovery follows the FAILURE_RECOVERY path if configured.
- **Checkpoint Failure:** If the step has a checkpoint flag and checkpointing fails, the EE continues execution but logs the checkpoint failure. The pipeline remains valid but loses the ability to restore to the failed checkpoint boundary.

---

### 2.8 Reflection & Completion

**Phase ID:** REFLECTION_COMPLETION  
**Description:** Execution results are compiled, explanations from the Knowledge Engine are integrated with actual execution outcomes, a comprehensive report is generated, and the user is invited to export results or initiate a new goal. This phase closes the learning loop.  
**Owner:** Educational Experience Integrator (Subsystem UL-06) and Report Generator (Subsystem UL-07)  
**States Written:** (workspace state changes — reports and artifacts are written to the user's workspace; no new persistent runtime state is created)  
**Events Published:** (no lifecycle events; workspace state changes are monitored by the user interface)  

#### Entry Criteria
- Pipeline execution completed (all steps COMPLETED) or partially completed (some steps FAILED but pipeline policy allows continuation).
- Execution Engine is in COMPLETED state.

#### Process
1. UL-06 reads the pipeline, step statuses, execution metrics, and all output artifacts from the State Repository and workspace.
2. UL-06 retrieves the pre-execution explanations generated in KE_REASONING (phase 2.3) and reconciles them with actual outcomes: which predictions held, which diverged, and what unexpected phenomena occurred.
3. UL-06 compiles the integrated educational narrative: goal statement, dataset summary, strategy rationale, execution journey, key findings, and learning moments.
4. UL-07 (Report Generator) transforms the narrative into a structured report. The report format depends on the goal type and user preferences: markdown document, interactive notebook, slide deck, or data package.
5. UL-07 writes the report to the user workspace. Supporting artifacts (charts, summary tables, log extracts) are included or referenced.
6. The user interface signals completion to the user. Options are presented: export report, view detailed step logs, share results, or define a new goal.

#### Exit Criteria
- Report generated and written to workspace.
- User acknowledges completion or initiates a new goal.
- The runtime transitions back to READY state for the next lifecycle.

#### Failure Modes
- **Report Generation Failure:** UL-07 encounters an error (template failure, data serialization error, disk full). A partial report is generated with all available data and a warning header describing the limitation.
- **Explanation Reconciliation Failure:** Pre-execution explanations cannot be matched to execution outcomes (e.g., strategy changed mid-execution). UL-06 produces a simplified narrative that omits the compare-contrast section.
- **User Does Not Acknowledge:** The user closes the interface without exporting or acknowledging. The report remains in the workspace. The runtime eventually transitions to READY after a grace period.

---

## 3. Alternative Paths

The primary lifecycle describes the ideal execution flow. Real-world conditions — user interventions, resource fluctuations, hardware events, and environmental changes — require alternative paths that deviate from the primary flow while maintaining system integrity. Each alternative path is defined below with its trigger, deviation description, entry and exit criteria, involved subsystems, and published events.

---

### 3.1 PAUSE/RESUME

**Trigger Conditions:**
- User explicitly requests pause via the user interface.
- System-initiated pause due to resource pressure crossing the PAUSE threshold (below DEGRADATION but above normal operating range).
- Supervisor pause for maintenance or higher-priority workload.

**Deviation from Primary Flow:**
- Pause is permitted only at phase boundaries (after phase exit criteria are met, before next phase entry criteria). Exception: during the EXECUTION phase, pause is permitted at step boundaries (after StepCompleted, before next StepDispatched).

**Entry Criteria:**
- Runtime is in a pause-permissible state.
- No atomic operation is in progress (e.g., no current step execution, no profiling loop, no rule engine evaluation).

**Process:**
1. Pause request is received by the Runtime Kernel (RT-00).
2. RT-00 evaluates whether the current state is pause-permissible. If not, the request is queued until the next permissible boundary.
3. If permissible, the current phase's owning subsystem is notified. The subsystem completes any in-flight atomic operation and then suspends.
4. The EE state machine transitions to PAUSED (see STATE_FLOW.md).
5. `ExecutionPaused` event is published with pause reason and timestamp.

**Resume Process:**
1. Resume request is received (user, supervisor, or automatic after resource pressure subsides).
2. RT-00 validates that the runtime is in PAUSED state and that all required resources are available.
3. The EE state machine transitions from PAUSED to RUNNING.
4. The phase that was active at pause time resumes from its entry point (not from the middle of an atomic operation).
5. `ExecutionResumed` event is published.

**Exit Criteria:**
- Runtime returns to the phase it was in when paused, at a clean entry point.

**Involved Subsystems:** Runtime Kernel (RT-00), Execution Engine (RT-04), all subsystems of the active phase.

**Events Published:** `ExecutionPaused`, `ExecutionResumed`

---

### 3.2 CANCELLATION

**Trigger Conditions:**
- User explicitly cancels the current goal from the user interface.
- User closes the application without completing the goal.
- Administrator or supervisor cancellation.
- Critical failure that renders the goal impossible to complete (e.g., dataset permanently unavailable, strategy fundamentally incompatible).
- Timeout at the GOAL_DEFINITION or STRATEGY_SELECTION phase where the user does not respond and auto-selection is not configured.

**Deviation from Primary Flow:**
- Cancellation is permitted at any phase boundary and, in the case of critical failure, at any point (with appropriate state cleanup).

**Entry Criteria:**
- Runtime is executing a lifecycle (has an active goal).
- Cancellation trigger is valid and authenticated.

**Process:**
1. Cancellation request is received by the Runtime Kernel (RT-00).
2. RT-00 initiates the cancellation protocol:
   a. The active phase's owning subsystem is instructed to abort gracefully. Any in-flight atomic operation is allowed to complete or is rolled back to the last consistent state.
   b. The scheduler (if active) is instructed to cancel all pending and dispatched steps. Steps already running are allowed to finish their current atomic operation and then terminate.
   c. The Execution Engine transitions to COMPLETED (if execution was underway) with a `cancelled: true` flag. Note: COMPLETED with cancellation is distinct from COMPLETED with success.
3. Temporary state (step statuses, in-memory caches, partial results) is cleaned up.
4. Persistent state (`current_goal`, `pipeline`, `ranked_strategies`) is preserved for audit but marked with `cancelled: true`.
5. `ExecutionPaused` (if running) is not published; instead, a `LifecycleCancelled` event is published.

**Exit Criteria:**
- Runtime returns to READY state.
- No active goal.
- All ephemeral state released.

**Involved Subsystems:** Runtime Kernel (RT-00), all lifecycle subsystems.

**Events Published:** `LifecycleCancelled`

---

### 3.3 STRATEGY_CHANGE

**Trigger Conditions:**
- User requests a strategy change during execution (after STRATEGY_SELECTION has completed).
- The active strategy encounters repeated failures that suggest fundamental incompatibility.
- Dataset characteristics discovered during execution invalidate the original strategy assumptions.

**Deviation from Primary Flow:**
- Strategy change requires rolling back to the STRATEGY_SELECTION phase boundary. The pipeline, any partial execution results, and step statuses are discarded. The goal and profile remain intact.

**Entry Criteria:**
- Runtime is in SCHEDULING or EXECUTION phase.
- A valid alternative strategy exists in the original `ranked_strategies` (ranked strategies from KE_REASONING are retained for this purpose).
- Strategy change is permitted by the current checkpoint policy (i.e., no irreversible operations have been performed that would make the original strategy results unreproducible).

**Process:**
1. The strategy change request is validated: the target strategy must exist in `ranked_strategies` or be a newly generated strategy from the Knowledge Engine.
2. The active scheduler and execution engine are instructed to halt. Any running step is allowed to complete its atomic operation and then terminate.
3. The `pipeline` state key is cleared. All step statuses are cleared. Partial execution results are preserved as "historical" but are not used in the new pipeline.
4. The runtime state is rolled back to the PIPELINE_PLANNING entry criteria (strategy selected, goal present, profile present).
5. A new pipeline is generated using the new strategy (re-entering PIPELINE_PLANNING phase).
6. `StrategyChanged` event is published with old and new strategy identifiers.

**Exit Criteria:**
- New pipeline generated from the new strategy.
- Runtime transitions to SCHEDULING with the new pipeline.
- All partial state from the old strategy is archived.

**Involved Subsystems:** Runtime Kernel (RT-00), Pipeline Planner (RT-01), Scheduler (RT-02), Execution Engine (RT-04), Knowledge Explanation Renderer (UL-02).

**Events Published:** `StrategyChanged`

---

### 3.4 DEGRADATION

**Trigger Conditions:**
- CPU load exceeds the degradation threshold (configurable; default: 80% sustained over 30 seconds).
- Available memory falls below the degradation threshold (default: 20% of total available).
- Disk I/O latency exceeds the degradation threshold (default: 500ms average over 60 seconds).
- GPU temperature or memory approaches critical limits.

**Deviation from Primary Flow:**
- The runtime does not halt but adaptively reduces its resource footprint. Degradation is a modification of the current phase's behavior, not a transition to a different phase.

**Entry Criteria:**
- Runtime is in EXECUTION phase (degradation monitoring is active throughout, but adaptation actions are only taken during execution).
- One or more resource metrics cross the degradation threshold.
- The resource pressure is not severe enough to trigger a PAUSE.

**Process:**
1. The Resource Monitor (part of the Runtime Kernel, RT-00) detects threshold crossing and publishes `ResourceDegradationDetected`.
2. The Execution Engine evaluates the degradation level (mild, moderate, severe).
3. Adaptation actions are applied proportionally to the degradation level:
   - Mild: Reduce parallelism (fewer concurrent steps), increase checkpoint interval.
   - Moderate: Reduce batch sizes, switch to lower-precision computation, release caches.
   - Severe: Suspend non-critical background tasks, reduce to single-step execution, request pause if degradation continues.
4. The Scheduler adjusts dispatch behavior: longer backoff, lower concurrency, preference for less resource-intensive steps.
5. Throughout degradation, the runtime continues to make forward progress. No state is rolled back. No events are lost.

**Exit Criteria:**
- Resource metrics return below the degradation threshold for a sustained period (default: 60 seconds).
- Normal execution parameters are restored gradually (not instantly) to avoid oscillation.
- `ResourceDegradationResolved` event is published.

**Involved Subsystems:** Runtime Kernel (RT-00, Resource Monitor), Execution Engine (RT-04), Scheduler (RT-02).

**Events Published:** `ResourceDegradationDetected`, `ResourceDegradationResolved`

---

### 3.5 FAILURE_RECOVERY

**Trigger Conditions:**
- A pipeline step fails with a retryable error (e.g., network timeout, transient resource contention, temporary file system error).
- A non-retryable failure occurs but the recovery policy defines a recovery action (e.g., skip step, substitute algorithm, use default values).
- The Execution Engine detects an inconsistent state that can be resolved by rolling back to the last checkpoint.

**Deviation from Primary Flow:**
- Failure recovery suspends the normal step progression. Depending on the recovery policy, the runtime may: retry the step (immediately or after delay), skip the step, substitute an alternative step, or roll back to a checkpoint and re-execute from there.

**Entry Criteria:**
- A step has been marked FAILED.
- The failure has been classified as recoverable by the RECOVERY_MODEL.md policy classification.
- A valid recovery action exists in the recovery policy table.

**Process:**
1. The Execution Engine captures the full failure context: step identifier, error type, error message, stack trace (if available), resource state at failure, and any partial output.
2. The failure context is passed to the Recovery Manager (part of RT-00).
3. The Recovery Manager classifies the failure against the recovery policy:
   - **Retryable (transient):** Step is retried. Retry count is incremented. If maximum retries exceeded, escalation to non-retryable.
   - **Skippable:** Step is marked SKIPPED. Downstream steps that depend on this step's output receive default or null inputs (flagged in their parameters).
   - **Substitutable:** An alternative operation is selected from a predefined substitution list. The pipeline is updated with the substitute step.
   - **Rollback:** Execution is rolled back to the last checkpoint. All steps after the checkpoint are marked PENDING. Execution resumes from the checkpoint.
4. The recovery action is executed. `RecoveryActionTaken` event is published with the action type and step identifier.
5. If recovery succeeds, the lifecycle returns to the active phase (SCHEDULING or EXECUTION). If recovery fails, the step is marked as terminal FAILED.

**Exit Criteria:**
- The failed step has been recovered (retried and succeeded, skipped, or substituted).
- Or the failure is declared non-recoverable, and the lifecycle either continues (with the failed step marked terminal and pipeline adjusted) or terminates.

**Involved Subsystems:** Execution Engine (RT-04), Runtime Kernel (RT-00, Recovery Manager), Scheduler (RT-02), Pipeline Planner (RT-01).

**Events Published:** `RecoveryActionTaken`, `RecoverySucceeded`, `RecoveryFailed`

---

### 3.6 CHECKPOINT_RESTORE

**Trigger Conditions:**
- User explicitly requests a restore to a previous checkpoint via the user interface.
- System-initiated restore due to unrecoverable failure in the current execution segment (the checkpoint is the nearest consistent state).
- Audit or replay requirement (user wants to retrace or replay from a known good state).

**Deviation from Primary Flow:**
- Checkpoint restore removes all execution state after the target checkpoint and re-enters the SCHEDULING phase from that checkpoint forward.

**Entry Criteria:**
- At least one checkpoint exists in the checkpoint store for the current pipeline.
- The target checkpoint is valid (not corrupted, consistent).
- The runtime is in a state that permits checkpoint restore (PAUSED, FAILED, or COMPLETED states are permissible; RUNNING is not — the runtime must pause or fail first).

**Process:**
1. The restore request specifies the target checkpoint identifier. If not specified, the most recent valid checkpoint is used.
2. The Checkpoint Manager (part of RT-00, see CHECKPOINT_MODEL.md) locates the checkpoint in the checkpoint store.
3. Checkpoint integrity is verified: checksums, state completeness, and temporal consistency with the pipeline.
4. If valid, the runtime state is rolled back: all state keys written after the checkpoint timestamp are reverted. The pipeline step statuses are reset to PENDING for all steps after the checkpoint.
5. The Execution Engine state machine is reset to READY.
6. The checkpoint manifest is updated to record the restore event.
7. `CheckpointRestored` event is published with the checkpoint identifier and restore timestamp.
8. The Scheduler resumes dispatching from the first step after the checkpoint.

**Exit Criteria:**
- Runtime state is consistent with the target checkpoint.
- Pipeline step statuses reflect the post-checkpoint state (steps before the checkpoint are COMPLETED; steps after are PENDING).
- Runtime transitions to SCHEDULING.

**Involved Subsystems:** Runtime Kernel (RT-00, Checkpoint Manager), Scheduler (RT-02), Pipeline Planner (RT-01), State Repository.

**Events Published:** `CheckpointRestored`

---

### 3.7 OFFLINE_MODE

**Trigger Conditions:**
- No network connectivity is available when the runtime starts (start-of-lifecycle offline).
- Network connectivity is lost during execution (mid-lifecycle offline).
- User explicitly selects offline mode to conserve bandwidth or ensure data privacy.

**Deviation from Primary Flow:**
- Offline mode affects the Knowledge Engine (KE-03, KE-04, KE-05, KE-06 may rely on remote rule repositories or cloud-based scorers), the Dataset Discovery subsystem (KE-01 if the dataset is remote), and the LLM_ENHANCEMENT path (Section 3.8). The rest of the lifecycle is unaffected.

**Entry Criteria (start-of-lifecycle):**
- Runtime initializes with no network connectivity.
- Dataset Discovery confirms that the dataset is accessible locally.
- The Knowledge Base has a local rule cache sufficient for the goal type.

**Entry Criteria (mid-lifecycle):**
- Network connectivity is lost during KE_REASONING, STRATEGY_SELECTION, or EXECUTION.
- The active operation can continue without network (or has a local fallback).

**Process (offline adaptation):**
1. The Runtime Kernel detects offline status via connectivity probes.
2. `OfflineModeActivated` event is published.
3. For each subsystem that requires network:
   - **Knowledge Engine:** Falls back to local rule cache. If the local cache does not contain applicable rules, a generic fallback strategy is used. Rule updates and remote scoring are deferred.
   - **Dataset Discovery:** If the dataset is remote, discovery fails with an offline error. If the dataset is local, profiling proceeds normally.
   - **LLM Enhancement:** Disabled. Explanations are generated from templates only (see Section 3.8).
   - **Report Generation:** If report templates are stored remotely, local fallback templates are used.
4. All deferred operations are queued for execution when connectivity is restored.
5. When connectivity is restored, `OnlineModeActivated` is published, and deferred operations are processed.

**Exit Criteria:**
- Connectivity restored and deferred operations processed.
- Or lifecycle completes entirely in offline mode with locally available resources.

**Involved Subsystems:** Runtime Kernel (RT-00, Connectivity Monitor), Knowledge Engine (KE-03–KE-06), Dataset Discovery (KE-01), Report Generator (UL-07).

**Events Published:** `OfflineModeActivated`, `OnlineModeActivated`

---

### 3.8 LLM_ENHANCEMENT

**Trigger Conditions:**
- LLM integration is configured and enabled in the runtime profile.
- The Knowledge Explanation Generator (KE-06) determines that LLM enhancement would add value (e.g., complex dataset, unusual goal type, user preference for detailed explanations).
- User explicitly requests LLM-enhanced explanations.
- Note: This is an optional enhancement path, not a requirement. The runtime operates correctly without LLM integration.

**Deviation from Primary Flow:**
- LLM enhancement is a parallel augmentation of the KE_REASONING phase (pre-execution) and the REFLECTION_COMPLETION phase (post-execution). It does not alter the fundamental phase sequence.

**Entry Criteria:**
- LLM service is available and responsive.
- The Knowledge Explanation Generator has completed its primary (template-based) explanations.
- The LLM enhancement budget (tokens, time, cost) has not been exhausted for the current lifecycle.

**Process (pre-execution enhancement):**
1. KE-06 packages the goal context, dataset profile summary, activated rules, and ranked strategies into an LLM prompt.
2. The prompt is submitted to the configured LLM service.
3. The LLM response is parsed and validated: response structure, factual consistency with the profile, and alignment with activated rules.
4. If valid, the LLM-enhanced explanations are appended to `pre_execution_explanations` as an alternative rendering. The original template-based explanations are preserved.
5. If invalid (hallucination, inconsistency), the LLM response is discarded. The template-based explanations remain as the default.

**Process (post-execution enhancement):**
1. After execution, UL-06 packages the execution results, metrics, and pre-execution explanations into an LLM prompt for reflective analysis.
2. The LLM response is used to augment the report narrative with natural-language insights, comparisons, and learning recommendations.
3. As with pre-execution, invalid responses are discarded.

**Exit Criteria:**
- LLM-enhanced explanations generated (or skipped due to failure/budget).
- No change to lifecycle phase state.

**Involved Subsystems:** Knowledge Explanation Generator (KE-06), Educational Experience Integrator (UL-06), LLM Service Interface.

**Events Published:** `LLMEnhancementRequested`, `LLMEnhancementCompleted`, `LLMEnhancementSkipped`

---

### 3.9 HARDWARE_CHANGE

**Trigger Conditions:**
- GPU disconnected or became unavailable during execution (e.g., physically removed, driver failure, or claimed by another process).
- GPU connected or became available during execution (e.g., newly available compute accelerator).
- CPU core count changes (e.g., hot-plug in virtualized environments).
- Memory capacity changes (e.g., balloon driver adjustment in virtual machine).

**Deviation from Primary Flow:**
- Hardware changes trigger a re-evaluation of resource availability. The runtime may continue, degrade, pause, or cancel depending on the severity of the change.

**Entry Criteria:**
- Runtime is in any phase (hardware change is an asynchronous event).
- The hardware change is detected by the Resource Monitor (RT-00).

**Process (hardware loss — e.g., GPU disconnect):**
1. The Resource Monitor detects the hardware configuration change and publishes `HardwareConfigurationChanged`.
2. The Runtime Kernel evaluates the impact:
   a. Is the lost hardware required by the current operation? (e.g., a GPU-accelerated training step that has no CPU fallback).
   b. Is the lost hardware required by any pending step in the pipeline?
3. If the lost hardware is required and no fallback exists:
   a. If in EXECUTION, the current step is paused at the next safe boundary.
   b. The pipeline is re-planned (return to PIPELINE_PLANNING) to remove or substitute operations that require the lost hardware.
   c. If re-planning is impossible, the user is notified and the lifecycle enters the CANCELLATION path.
4. If the lost hardware has a CPU fallback, the operation is retried with CPU-only parameters (enters DEGRADATION).
5. If no current or pending step requires the lost hardware, execution continues uninterrupted.

**Process (hardware gain — e.g., GPU connected):**
1. The Resource Monitor detects the new hardware and publishes `HardwareConfigurationChanged`.
2. The Runtime Kernel evaluates whether the new hardware can improve performance for pending steps.
3. If the pipeline is still in SCHEDULING or PENDING steps remain, the scheduler may re-prioritize to leverage the new hardware.
4. If the pipeline is complete, the new hardware is noted for the next lifecycle.

**Exit Criteria:**
- The runtime has adapted to the hardware change (continued, degraded, re-planned, or cancelled).
- The hardware configuration is recorded in the runtime's hardware inventory.

**Involved Subsystems:** Runtime Kernel (RT-00, Resource Monitor), Execution Engine (RT-04), Scheduler (RT-02), Pipeline Planner (RT-01).

**Events Published:** `HardwareConfigurationChanged`, `HardwareAdapted`, `HardwareFallbackActivated`

---

## 4. Lifecycle Quality Guarantees

The following quality guarantees apply to every phase and every alternative path in the execution lifecycle. These guarantees are architectural invariants — they are enforced by the Runtime Kernel and verified by the runtime's self-diagnostic system.

### 4.1 Every Phase Transition Is Observable

Each phase transition (entry and exit) publishes exactly one event to the runtime event bus. Downstream subsystems, monitoring tools, and user interfaces can observe the lifecycle's progression without polling or state inspection. The event bus guarantees at-least-once delivery; idempotent handlers ensure correctness on redelivery.

Observability extends to alternative paths: every deviation from the primary flow publishes a distinct event with the deviation type, cause, and scope.

### 4.2 Every Phase Has Bounded Duration

Each phase declares a maximum expected duration at planning time. The Runtime Kernel enforces these bounds:
- If a phase exceeds its bound, a timeout warning is published.
- If a phase exceeds 2× its bound, the Runtime Kernel may escalate to the PAUSE or CANCELLATION path.
- Bounds are configurable per goal type and may be overridden by user constraints.

Duration bounds are not hard deadlines — they are adaptive thresholds informed by historical execution data and current resource conditions.

### 4.3 Every Phase Can Be Cancelled Cleanly

Cancellation is safe at any phase boundary. For phases that contain atomic operations (e.g., EXECUTION steps), cancellation waits for the current atomic operation to complete or roll back before proceeding. No resource leaks, no orphaned processes, no inconsistent state.

The cancellation protocol is idempotent: if cancellation is requested during an ongoing cancellation, the second request is acknowledged as a no-op.

### 4.4 Every Phase Can Be Checkpointed at Boundaries

Phase boundaries are natural checkpoint locations. The state repository, pipeline plan, and step statuses are always consistent at these points. Checkpoints at non-boundary locations (e.g., mid-step) are supported by the CHECKPOINT_MODEL.md but are the responsibility of the individual operation, not the lifecycle.

The lifecycle guarantees that at every phase boundary, the state is internally consistent and sufficient to resume execution from that point.

### 4.5 Every Phase Failure Has Defined Recovery Path

Failure modes are specified for each phase (Sections 2.1–2.8 and 3.1–3.9). No phase can encounter an "unexpected error" that is not classified against a known failure mode. Unclassified errors are captured, logged with full context, and escalated to the user or administrator with a clear description of the gap.

Recovery paths are hierarchical: phase-local recovery (retry, skip) is attempted first; phase-escalation recovery (re-plan, change strategy) is attempted second; lifecycle-level recovery (cancel, restart) is the final resort.

---

## 5. Lifecycle State Map

This section maps the eight lifecycle phases to the Execution Engine state machine (defined in STATE_FLOW.md) and the runtime's overall operational state. The mapping clarifies which state machine governs each phase and how state transitions propagate between the lifecycle and the execution engine.

| Lifecycle Phase | EE State (initial) | EE State (during) | EE State (exit) | Runtime State |
|---|---|---|---|---|
| GOAL_DEFINITION | READY | READY | READY | ACTIVE |
| DATASET_PROFILING | READY | READY | READY | ACTIVE |
| KE_REASONING | READY | READY | READY | ACTIVE |
| STRATEGY_SELECTION | READY | READY | READY | ACTIVE |
| PIPELINE_PLANNING | READY | READY | READY | ACTIVE |
| SCHEDULING | READY | READY / RUNNING | READY | ACTIVE |
| EXECUTION | READY | RUNNING | COMPLETED | ACTIVE |
| REFLECTION_COMPLETION | COMPLETED | COMPLETED | READY | ACTIVE |

**Notes on the state map:**

- The EE remains in READY state through DATASET_PROFILING and KE_REASONING because these phases are owned by the Knowledge Engine, not the Execution Engine. The EE only activates during SCHEDULING and EXECUTION phases.
- During SCHEDULING, the EE may briefly transition to RUNNING when a step is executing, then return to READY between steps.
- The EE transitions to COMPLETED only after the final pipeline step succeeds. Partial completion (some steps failed) results in FAILED state.
- The runtime state is ACTIVE throughout the lifecycle. The runtime's operational states (INIT, READY, ACTIVE, SHUTDOWN) are orthogonal to the lifecycle phases and are governed by RUNTIME_KERNEL.md.

**Alternative path state mappings:**

| Alternative Path | EE State Transition | Runtime State |
|---|---|---|
| PAUSE | RUNNING → PAUSED | ACTIVE (PAUSED) |
| RESUME | PAUSED → RUNNING | ACTIVE |
| CANCELLATION | any → READY | READY |
| STRATEGY_CHANGE | RUNNING → READY (rollback) | ACTIVE |
| FAILURE_RECOVERY | RUNNING → READY (retry) | ACTIVE |
| CHECKPOINT_RESTORE | READY → READY (rollback) | ACTIVE |

---

## 6. Lifecycle Events Summary

### 6.1 Primary Lifecycle Event Sequence

The following events are published in order during a successful primary lifecycle execution:

| Order | Event | Publisher | Phase Boundary |
|---|---|---|---|
| 1 | `GoalDefined` | Goal Interface (UL-01) | GOAL_DEFINITION → DATASET_PROFILING |
| 2 | `DatasetDiscovered` | Dataset Discovery (KE-01) | Within DATASET_PROFILING |
| 3 | `ProfileCompleted` | Profiler (KE-02) | DATASET_PROFILING → KE_REASONING |
| 4 | `StrategyRecommendationsReady` | KE subsystems (KE-03–06) | KE_REASONING → STRATEGY_SELECTION |
| 5 | `StrategySelected` | Knowledge Exp. Renderer (UL-02) | STRATEGY_SELECTION → PIPELINE_PLANNING |
| 6 | `PipelineGenerated` | Pipeline Planner (RT-01) | PIPELINE_PLANNING → SCHEDULING |
| 7 | `StepDispatched` (repeated per step) | Scheduler (RT-02) | Within SCHEDULING/EXECUTION |
| 8 | `ExecutionStarted` | Execution Engine (RT-04) | Within EXECUTION |
| 9 | `StepCompleted` (repeated per step) | Execution Engine (RT-04) | Within EXECUTION |
| 10 | `PipelineCompleted` | Execution Engine (RT-04) | EXECUTION → REFLECTION_COMPLETION |

### 6.2 Alternative Path Event Sequences

#### PAUSE/RESUME
1. `ExecutionPaused` (pause trigger recognized)
2. ... (runtime in PAUSED state)
3. `ExecutionResumed` (resume trigger recognized)

#### CANCELLATION
1. `LifecycleCancelled` (cancellation trigger recognized, with reason code)

#### STRATEGY_CHANGE
1. `StrategyChanged` (old strategy identifier, new strategy identifier)
2. (PipelineGenerated, StepDispatched, etc. — re-enters primary sequence from PIPELINE_PLANNING)

#### DEGRADATION
1. `ResourceDegradationDetected` (with resource type and severity level)
2. ... (degraded execution continues)
3. `ResourceDegradationResolved` (with duration of degradation episode)

#### FAILURE_RECOVERY
1. (Step failures detected — no dedicated event; failure is captured in step status)
2. `RecoveryActionTaken` (action type: RETRY, SKIP, SUBSTITUTE, ROLLBACK)
3. `RecoverySucceeded` or `RecoveryFailed` (outcome of recovery action)

#### CHECKPOINT_RESTORE
1. `CheckpointRestored` (checkpoint identifier, restore timestamp)
2. (StepDispatched for steps after checkpoint — re-enters primary sequence from SCHEDULING)

#### OFFLINE_MODE
1. `OfflineModeActivated` (with timestamp and scope of offline impact)
2. ... (offline execution continues)
3. `OnlineModeActivated` (with timestamp and deferred operation summary)

#### LLM_ENHANCEMENT
1. `LLMEnhancementRequested` (phase: PRE_EXECUTION or POST_EXECUTION)
2. `LLMEnhancementCompleted` or `LLMEnhancementSkipped` (with reason if skipped)

#### HARDWARE_CHANGE
1. `HardwareConfigurationChanged` (device type, change type: CONNECTED or DISCONNECTED)
2. `HardwareAdapted` (adaptation type: CONTINUE, DEGRADE, REPLAN, CANCEL)
3. (if fallback activated) `HardwareFallbackActivated` (device type, fallback device type)

---

## 7. Relationship with Runtime Documents

This section explicitly references the companion runtime documents that together define the complete ALR architecture. `EXECUTION_LIFECYCLE.md` is the top-level behavioral specification; each referenced document provides deeper technical detail for a specific subsystem or concern.

### 7.1 SYSTEM_FLOW.md

**Relationship:** SYSTEM_FLOW.md defines the 8-phase primary lifecycle and the 9 alternative paths at a system-flow abstraction level. EXECUTION_LIFECYCLE.md is the detailed specification of those phases and paths. SYSTEM_FLOW.md provides the "big picture" — the sequence diagram level of abstraction. EXECUTION_LIFECYCLE.md provides the "phase internals" — the entry criteria, exit criteria, process steps, and failure modes for each block in the system flow.

**Key links:**
- SYSTEM_FLOW.md: 8-phase primary lifecycle → EXECUTION_LIFECYCLE.md: Sections 2.1–2.8
- SYSTEM_FLOW.md: 9 alternative paths → EXECUTION_LIFECYCLE.md: Sections 3.1–3.9

### 7.2 STATE_MACHINE.md

**Relationship:** STATE_MACHINE.md provides the formal state machine specification for the Execution Engine, including all states, transitions, guards, and actions. EXECUTION_LIFECYCLE.md references the EE state machine extensively in Section 5 (Lifecycle State Map) and in the EXECUTION phase specification (Section 2.7). While EXECUTION_LIFECYCLE.md describes what the EE does at each lifecycle phase, STATE_MACHINE.md describes the precise state transition rules that govern EE behavior.

### 7.3 OEDEO_RUNTIME.md

**Relationship:** OEDEO_RUNTIME.md specifies the Observe-Evaluate-Decide-Execute-Observe cycle that governs all Knowledge Engine operations. EXECUTION_LIFECYCLE.md maps the OEDEO cycle onto the DATASET_PROFILING and KE_REASONING phases (Sections 2.2 and 2.3). The OEDEO cycle is the KE's internal execution model; the lifecycle is the runtime's external execution model. They are harmonized but describe different layers of the system.

### 7.4 RUNTIME_KERNEL.md

**Relationship:** RUNTIME_KERNEL.md defines the Runtime Kernel (RT-00) — the central orchestrator that manages lifecycle transitions, event routing, resource monitoring, and subsystem lifecycle. EXECUTION_LIFECYCLE.md defines what phases the kernel orchestrates; RUNTIME_KERNEL.md defines how the kernel performs that orchestration (threading model, inter-process communication, health monitoring). All references to "Runtime Kernel (RT-00)" in this document are detailed in RUNTIME_KERNEL.md.

### 7.5 SCHEDULER_MODEL.md

**Relationship:** SCHEDULER_MODEL.md specifies the internal scheduling algorithms, priority queues, dependency resolution, and dispatch mechanics of the Scheduler (RT-02). EXECUTION_LIFECYCLE.md (Section 2.6) defines the scheduling phase at the lifecycle level — when scheduling occurs, what events it publishes, and how it interacts with adjacent phases. SCHEDULER_MODEL.md provides the algorithmic detail.

### 7.6 CHECKPOINT_MODEL.md

**Relationship:** CHECKPOINT_MODEL.md defines the checkpoint data structures, storage backend, integrity verification, and restoration protocol. EXECUTION_LIFECYCLE.md references checkpoints in the PIPELINE_PLANNING phase (checkpoint insertion), the EXECUTION phase (checkpoint on step boundaries), and the CHECKPOINT_RESTORE alternative path (Section 3.6). CHECKPOINT_MODEL.md provides the implementation specification for these operations.

### 7.7 RECOVERY_MODEL.md

**Relationship:** RECOVERY_MODEL.md specifies the failure classification taxonomy, the recovery action table, retry policies, and the rollback protocol. EXECUTION_LIFECYCLE.md defines the FAILURE_RECOVERY alternative path at the lifecycle level (Section 3.5) and references recovery in each phase's failure modes. RECOVERY_MODEL.md provides the recovery policy engine that the lifecycle invokes.

### 7.8 PIPELINE_RUNTIME.md

**Relationship:** PIPELINE_RUNTIME.md specifies the pipeline data model, step serialization format, dependency graph representation, and runtime pipeline execution mechanics. EXECUTION_LIFECYCLE.md defines the PIPELINE_PLANNING phase (Section 2.5) at the lifecycle level — when a pipeline is created, what state it writes, and how it transitions to scheduling. PIPELINE_RUNTIME.md provides the structural and execution detail of pipeline objects.

### 7.9 EVENT_MODEL.md

**Relationship:** EVENT_MODEL.md defines the runtime event bus architecture, event schema, delivery guarantees, subscription model, and event retention policy. EXECUTION_LIFECYCLE.md references events throughout (every phase publishes events; Section 6 summarizes the event sequences). EVENT_MODEL.md provides the transport and schema layer that makes lifecycle observability possible.

### 7.10 STATE_FLOW.md

**Relationship:** STATE_FLOW.md defines the Execution Engine state machine (INIT → READY → RUNNING → PAUSED → CHECKPOINT → COMPLETED → FAILED → RECOVERING) — the EE's internal states. EXECUTION_LIFECYCLE.md maps this state machine onto the lifecycle (Section 5). STATE_FLOW.md is the detailed state specification; EXECUTION_LIFECYCLE.md is the lifecycle context in which those states are meaningful.

### 7.11 EXECUTION_SCENARIOS.md

**Relationship:** EXECUTION_SCENARIOS.md defines 8 end-to-end scenarios that exercise the lifecycle under various conditions (successful execution, cancellation mid-execution, hardware change during training, etc.). EXECUTION_LIFECYCLE.md provides the normative specification; EXECUTION_SCENARIOS.md provides the illustrative walks through that specification. Every scenario in EXECUTION_SCENARIOS.md traces a path through the phases and alternative paths defined in this document.

---

## Document Governance

**Owner:** Runtime Architecture Working Group  
**Review Cycle:** Semi-annual or coincident with SAS version changes  
**Change Control:** All changes to this document require:
1. Approved change request referencing the affected phase(s) or alternative path(s).
2. Impact analysis on all referenced companion documents.
3. Ratification by the Runtime Architecture Working Group.

**Cross-Reference Integrity:** The phase identifiers (e.g., GOAL_DEFINITION, DATASET_PROFILING), event names (e.g., GoalDefined, ProfileCompleted), and subsystem identifiers (e.g., UL-01, KE-01, RT-01) in this document are normative. All companion documents must use identical identifiers.

---

*End of EXECUTION_LIFECYCLE.md*
