# OEDEO RUNTIME SPECIFICATION
## Observe → Evaluate → Decide → Execute → Observe Again — ALR Runtime Contract v1.0

**Document classification:** Runtime Specification
**Scope:** Autonomous Learning Runtime (ALR) — Runtime Layer (Layer 3 of 4)
**Architecture status:** FROZEN (SAS v1.0)
**Blueprint status:** APPROVED (SBRC v1.0)
**Primary audience:** Runtime subsystem implementers, system architects, verifiers

---

### 1. Purpose

The Autonomous Learning Runtime comprises ten subsystems across the Runtime Layer, each responsible for a distinct concern: pipeline planning, scheduling, resource observation, execution, checkpointing, recovery, memory management, visualization management, runtime explanation generation, and chart narrative generation. These subsystems must coordinate without centralized orchestration, produce deterministic behavior, and guarantee that every action is observable, explainable, and auditable.

The OEDEO (Observe → Evaluate → Decide → Execute → Observe Again) loop exists to satisfy these requirements. It is the universal action pattern that governs every stateful operation within the runtime. Every runtime action — from dispatching a pipeline step to creating a checkpoint to updating a living chart — is an instance of the OEDEO cycle.

This document formalizes OEDEO as a runtime contract. It specifies what each phase requires, guarantees, and produces. It defines how cycles compose, what quality properties the loop enforces, how failures are handled at every phase, and how OEDEO interacts with the broader runtime documents — STATE_FLOW.md, STATE_MACHINE.md, EVENT_MODEL.md, RUNTIME_KERNEL.md, and DECISION_FLOW.md.

The contract is binding. No runtime subsystem may perform a stateful action outside the OEDEO loop. Every cycle must be deterministic given identical input state and identical rules. Every cycle must be observable — any external observer with access to the State Repository can reconstruct what decision was made and why. Every cycle must produce an audit record that persists for the duration of the session.

OEDEO is not an implementation pattern. It is an architectural invariant. Violating the OEDEO contract constitutes a architectural violation and renders the runtime behavior non-deterministic, non-observable, and unsupported.

---

### 2. OEDEO Principles

The following principles govern every OEDEO cycle in the runtime. These principles are immutable for SAS v1.0. Any proposal to modify them requires a formal architectural revision process.

#### Principle 1: Every Runtime Action Is an OEDEO Cycle

No subsystem may read state, make a decision, or write state outside the OEDEO sequence. Trivial operations that do not involve state access (e.g., internal arithmetic, local string formatting) are exempt. Any operation that touches the State Repository, issues an event, or modifies subsystem-external state must occur within a properly initiated and completed OEDEO cycle.

#### Principle 2: No Runtime Action Occurs Outside OEDEO

This principle is the complement of Principle 1. It establishes OEDEO as the exclusive gateway to runtime behavior. If an action cannot be expressed as an OEDEO cycle, it cannot be performed. This constraint ensures that the full set of runtime behaviors is enumerable, verifiable, and auditable.

#### Principle 3: OEDEO Cycles Are Composable

A cycle may contain sub-cycles. When a subsystem's Execute phase requires another subsystem to perform work, the executing subsystem may initiate a child OEDEO cycle. The parent cycle pauses during the child cycle and resumes when the child completes. Nesting depth is bounded to prevent unbounded recursion. The default maximum nesting depth is five levels; exceeding this depth triggers a cycle abort.

#### Principle 4: OEDEO Guarantees Determinism

Given identical input state (the same observed state vector) and identical rules (the same knowledge base entries, thresholds, and decision logic), an OEDEO cycle must produce an identical decision and identical state transition. This principle enables time-travel debugging, replay analysis, and formal verification. Non-determinism is permitted only in phases explicitly designated as non-deterministic by the subsystem's specification — currently, no runtime subsystem has such a designation.

#### Principle 5: OEDEO Guarantees Observability

Every phase of every cycle writes its inputs, outputs, and rationale to the `decision_log` state category in the State Repository. An observer with read access to the decision log can reconstruct the complete chain of reasoning from observation through execution. No subsystem may suppress or truncate its decision log entries.

#### Principle 6: OEDEO Cycles Are Bounded

Every phase within a cycle has a maximum execution time. If a phase exceeds its time bound, the cycle is aborted and the subsystem enters the FAILED state. Phase time bounds are configurable per subsystem and are stored in the subsystem's capability advertisement. Default time bounds are specified in Section 5.

#### Principle 7: Subsystems Own Their Cycles

Each runtime subsystem manages its own OEDEO cycle timing. There is no global clock, no centralized scheduler for OEDEO cycles, and no master-slave relationship between subsystems' cycles. Coordination happens through state observation: the output of one subsystem's Execute phase becomes the observed input for another subsystem's Observe phase. This principle is consistent with the ALR architectural decision against a global clock (see AUTONOMOUS_RUNTIME.md, Design Decision 3).

---

### 3. OEDEO Phase Specification

Each phase of the OEDEO cycle is specified below with its purpose, input, output, state transition behavior, quality guarantees, failure behavior, and ownership rules. These specifications are normative. Every runtime subsystem must implement each phase according to these specifications.

---

#### 3.1 OBSERVE

**Purpose:** Gather the current state snapshot from the State Repository that is relevant to the subsystem's domain of responsibility. The Observe phase is the subsystem's window into system state. No decision can be made, no action can be taken, until the subsystem has observed the state that its decisions depend on.

**Input:** A set of state category keys that the subsystem is authorized to read. Each subsystem declares its required state categories in its capability advertisement. The Observe phase reads the latest version of each required category from the State Repository.

**Output:** An observed state vector — a structured collection of (category, version, value) triples representing a consistent cross-category snapshot at a specific point in the repository's version history.

**State transition:** None. The Observe phase is strictly read-only. It does not write to the State Repository, publish events, or mutate any subsystem-external state.

**Quality guarantees:**

| Guarantee | Specification |
|-----------|--------------|
| Snapshot isolation | All state categories read in a single Observe phase reflect the same repository version. If category A is at version 12 and category B is at version 14, the observed vector uses both at their respective versions as they existed at the moment the snapshot was initiated. The subsystem does not observe intermediate states written during its own Observe phase by other subsystems. |
| Read-your-write prohibition | A subsystem does not read its own writes from a previous Execute phase within the same OEDEO cycle. This prevents feedback loops. The prohibition is enforced by the State Repository, which tags writes with the writing subsystem's identity and suppresses same-subsystem reads until the next OBSERVE. |
| Staleness tolerance | A subsystem may observe state that is slightly stale relative to the real-time system condition. The maximum acceptable staleness is 500 ms for runtime subsystems and 50 ms for the Resource Observer. Subsystems may request a fresh snapshot if staleness exceeds their tolerance. |
| Non-blocking | The Observe phase must complete without blocking other subsystems' Observe phases. The State Repository supports concurrent reads. If a read conflict occurs (a category is being written during the read), the repository returns the pre-write version. |

**Failure behavior:**

| Condition | Behavior |
|-----------|----------|
| State category unavailable | If a required state category is not present in the State Repository (has never been written), the subsystem retries the Observe phase. Retry uses exponential backoff: 10 ms, 20 ms, 40 ms, 80 ms, 160 ms. After five retries, the phase fails. |
| Snapshot consistency violation | If the subsystem detects that its observed state vector contains categories from inconsistent versions (a condition that should not occur under normal operation but could arise from a repository bug), the subsystem discards the snapshot and retries once. If the inconsistency persists, the phase fails. |
| Phase timeout | If the Observe phase exceeds its time bound (default: 100 ms for runtime subsystems, 50 ms for Resource Observer), the phase fails. The subsystem enters the FAILED state. |

**Ownership:** Each subsystem observes its own required state categories. The set of required categories is defined in the subsystem's specification and cannot change dynamically. A subsystem may observe categories it does not write. A subsystem may not observe categories that belong to a different architectural layer unless explicitly authorized by the layer boundary specification.

---

#### 3.2 EVALUATE

**Purpose:** Compare the observed state vector against rules, thresholds, goals, and other evaluative criteria to determine whether action is needed and, if so, what the gap, condition, or pressure level is.

**Input:** The observed state vector from the Observe phase plus the rules, thresholds, and criteria applicable to the subsystem's domain. Rules are drawn from the Knowledge Base (for knowledge-derived criteria) or from the subsystem's internal rule set (for structural criteria such as memory pressure thresholds, checkpoint intervals, or visualization update triggers).

**Output:** An evaluation result that captures:
- Whether a condition requiring action has been detected (yes/no)
- The nature and magnitude of the condition (gap analysis, pressure level, anomaly score)
- The identity of the rule or threshold that triggered the detection
- Confidence in the evaluation (for deterministic rules, confidence is always 1.0)
- Optional: ranked list of candidate responses

**State transition:** None. The Evaluate phase is read-only. It may read additional state from the State Repository beyond what was captured in the observed state vector, but only if the additional state is referenced by a rule that was activated during evaluation. Such supplementary reads must be declared in the subsystem's specification.

**Quality guarantees:**

| Guarantee | Specification |
|-----------|--------------|
| Deterministic | Identical observed state vector plus identical rules produces identical evaluation result. Non-determinism is prohibited. |
| Idempotent | Evaluating the same observed state vector twice, without intervening state changes, produces the same result both times. |
| Bounded complexity | The evaluation algorithm must complete within a bounded number of operations. The bound is subsystem-specific and is declared in the subsystem's capability advertisement. Default maximum: 10,000 rule evaluations per cycle. |
| Traceable | Every rule that contributed to the evaluation result is recorded. The evaluation record includes the rule identifier, the input values that matched the rule's conditions, and the rule's output. |

**Failure behavior:**

| Condition | Behavior |
|-----------|----------|
| Rules unavailable | If the required rules cannot be loaded from the Knowledge Base or internal store, the subsystem uses its cached rule set. If no cache exists, the subsystem uses a safe default — typically an empty evaluation result (no condition detected, no action required). The use of cached or default rules is logged in the decision log. |
| Rule evaluation error | If a rule produces an error (division by zero, type mismatch, missing field), that rule is skipped. The error is logged. Evaluation continues with remaining rules. If all rules error, the evaluation result is the safe default. |
| Phase timeout | If the Evaluate phase exceeds its time bound (default: 50 ms for runtime subsystems, 20 ms for Resource Observer), the phase fails. The subsystem enters the FAILED state. |

**Ownership:** Each subsystem evaluates within its own domain. No subsystem evaluates conditions that belong to another subsystem's domain. For example:
- Resource Observer evaluates hardware metric thresholds
- Scheduler evaluates step readiness and resource sufficiency
- Execution Engine evaluates execution progress and degradation conditions
- Memory Manager evaluates memory pressure against budgets
- Recovery Manager evaluates failure severity and recoverability

---

#### 3.3 DECIDE

**Purpose:** Select the action to execute based on the evaluation result. If no action is needed, the Decide phase produces a null decision, and the cycle terminates after logging the null decision.

**Input:** The evaluation result from the Evaluate phase plus decision rules specific to the subsystem. Decision rules map evaluation outcomes to actions. Each action has preconditions, resource requirements, and expected postconditions.

**Output:** A decision record containing:
- Action identifier (or null if no action is needed)
- Action parameters (if applicable)
- Decision rationale (which evaluation result triggered which decision rule)
- Expected postconditions (what state the subsystem expects to observe after execution)
- Resource budget requested for the action (if applicable)
- Decision version number (monotonic per subsystem)

**State transition:** The Decide phase may write a preliminary decision record to the `decision_log` state category before execution. This is the only state write permitted during the Decide phase. The decision log entry is written before execution begins so that the decision is preserved even if execution fails.

**Quality guarantees:**

| Guarantee | Specification |
|-----------|--------------|
| Deterministic | Identical evaluation result plus identical decision rules produces an identical decision. |
| Conservative default | If no decision rule matches the evaluation result, the decision is null (no action). A subsystem never fabricates an action when no rule applies. |
| Decision atomicity | The decision log entry is written as an atomic operation. If the write fails, the decision is considered not made, and the cycle reverts to the Evaluate phase (re-evaluate). |
| Resource-aware | If the action requires resources (memory, time, disk), the Decide phase verifies that the required budget is within the subsystem's current allocation. If insufficient, the decision is deferred. |

**Failure behavior:**

| Condition | Behavior |
|-----------|----------|
| Decision ambiguity | If multiple decision rules match the evaluation result with equal priority, the subsystem selects the safer action (the one with the least potential for data loss or disruption). The ambiguity is logged. |
| Decision rule error | If a decision rule errors during evaluation, the rule is skipped. If all decision rules error, the decision is null. |
| Decision log write failure | If the decision log entry cannot be written, the cycle is aborted. The subsystem does not proceed to Execute. The cycle restarts from Observe on the next cycle tick. |
| Phase timeout | If the Decide phase exceeds its time bound (default: 30 ms), the phase fails. The subsystem enters the FAILED state. |

**Ownership:** Decision ownership follows the hierarchy defined in DECISION_FLOW.md. Each decision has exactly one owner. No subsystem may make a decision that belongs to another subsystem's domain. Cross-subsystem decisions (e.g., "should execution degrade") are owned by the subsystem whose state is affected (in this case, the Execution Engine), informed by evaluation results from other subsystems (in this case, the Resource Observer's pressure level).

---

#### 3.4 EXECUTE

**Purpose:** Perform the action selected by the Decide phase. Execution transforms state — it is the only phase that mutates subsystem-external state.

**Input:** The decision record from the Decide phase, including the action identifier, parameters, and expected postconditions.

**Output:** A state change written to the State Repository plus, optionally, an event published to the Event Bus. The state change is versioned and immutable (append-new-version). The event carries minimal context; the full state is in the repository.

**State transition:** State is mutated according to the rules in STATE_FLOW.md:
- State is append-only: new versions supersede old versions, old versions are never destroyed.
- The writer is recorded: each state write includes the identity of the executing subsystem.
- Cross-category writes are not transactional: if an action updates two state categories, each update is individually atomic, but the pair is not atomic as a group. Subsystems reading both categories may observe an intermediate state. This is acceptable under the eventual consistency model.
- The subsystem does not read its own write within the same cycle (enforced by the State Repository).

**Quality guarantees:**

| Guarantee | Specification |
|-----------|--------------|
| Atomic from observer perspective | A state write either succeeds entirely (new version visible to all readers) or fails entirely (no new version created). Partial writes are not possible. |
| Exactly one state update | An Execute phase produces exactly one state update per state category it writes. If an action requires updates to two categories, two separate writes occur, each atomic. |
| Event best-effort | Event publication is best-effort. The state write is the authoritative record. If the event cannot be published, execution is still considered successful. |
| Progress reporting | Long-running Execute phases report progress by updating the execution state at definable checkpoints. This enables other subsystems (Visualization Manager, Runtime Exp. Gen.) to observe progress. |

**Failure behavior:**

| Condition | Behavior |
|-----------|----------|
| Execution error | If the action fails during execution, the subsystem writes a failure state to the relevant state category (e.g., `step_status` set to FAILED, `execution_state` set to FAILED) and publishes a `FailureDetected` event. The failure state includes the error type, severity, and context. |
| State write failure | If the state write fails (repository unavailable, version conflict), the action is considered failed. The subsystem retries the write once. If the retry fails, the subsystem enters the FAILED state. |
| Resource exhaustion during execution | If the action exhausts its allocated resource budget (memory, time), the action is terminated. Partial results, if any, are preserved in the state category. The failure is reported. |
| Phase timeout | If the Execute phase exceeds its time bound (subsystem-specific, declared in capability advertisement; typical range: 100 ms for lightweight actions, unbounded for computation steps that report progress), the phase is aborted. The subsystem enters the FAILED state. For computation steps, progress reporting resets the timeout. |

**Ownership:** The executing subsystem owns the state write. If the action affects a state category owned by a different subsystem, the executing subsystem must have explicit authorization to write that category. Such cross-ownership writes are rare and must be documented in the subsystem interaction specification.

---

#### 3.5 OBSERVE AGAIN

**Purpose:** Confirm that the execution produced the expected state change and that no unauthorized or unexpected state modifications occurred during or after execution. This phase closes the OEDEO feedback loop and provides the input state for the next cycle.

**Input:** The new state snapshot (post-execution) from the State Repository. The subsystem reads the same state categories it read in the Observe phase, capturing the versions that reflect its execution output.

**Output:** A confirmation record indicating whether the observed post-execution state matches the expected postconditions declared in the decision record. The confirmation record includes:
- Actual post-execution state vector
- Comparison against expected postconditions (match or mismatch with details)
- Version identifiers for all observed categories
- Any unexpected state changes detected

**State transition:** None. The Observe Again phase is read-only, like Observe.

**Quality guarantees:**

| Guarantee | Specification |
|-----------|--------------|
| Isolation confirmation | Confirms that the snapshot isolation property observed in the first Observe phase is maintained. The post-execution state vector must be internally consistent. |
| Unauthorized change detection | Detects any state changes in the observed categories that were not produced by this subsystem's Execute phase. Such changes may indicate a concurrent write by another subsystem or a repository integrity issue. |
| Deterministic comparison | The comparison between expected and actual state is deterministic and verifiable. Any observer can replay the comparison given the decision record and the post-execution snapshot. |

**Failure behavior:**

| Condition | Behavior |
|-----------|----------|
| State mismatch | If the post-execution state does not match the expected postconditions, the subsystem logs the mismatch. If the mismatch is within acceptable tolerance (defined per subsystem; e.g., a metric value within 1% of expected), the cycle completes normally. If the mismatch exceeds tolerance, the subsystem publishes an `InconsistencyDetected` event and triggers the Recovery Manager. |
| Unauthorized change detected | If a state category was modified by a subsystem other than the executing subsystem during the execution window, the change is logged. This is not necessarily an error — concurrent execution by independent subsystems is allowed. However, if the unauthorized change affects a category that the executing subsystem owns exclusively, an integrity violation is raised. |
| Unavailable post-execution state | If a required state category is unavailable after execution, the subsystem retries once. If still unavailable, the cycle is marked as incomplete. The subsystem enters the FAILED state. |
| Phase timeout | If the Observe Again phase exceeds its time bound (default: 50 ms), the phase fails. However, the cycle itself is still considered complete — the execution already occurred. The timeout is logged. |

**Ownership:** The executing subsystem confirms its own writes. It does not confirm writes made by other subsystems. Each subsystem is responsible for verifying that its own actions produced the intended effect. Cross-subsystem confirmation is handled by the receiving subsystem's next Observe phase.

---

### 4. OEDEO Cycle Composition Rules

Runtime subsystems do not operate in isolation. Their OEDEO cycles interact through well-defined composition rules. These rules govern how cycles relate to each other, how nesting works, and what constraints apply to concurrent cycles.

#### Rule 1: Sequential Composition

One subsystem's Execute phase triggers another subsystem's Observe phase through a state write that the second subsystem observes.

*Example:* The Execution Engine completes a step and writes `step_status` = COMPLETED. The Scheduler's next Observe phase reads the updated `step_status` and evaluates whether to dispatch the next step.

**Constraint:** The triggering subsystem does not control when the triggered subsystem observes the change. The triggered subsystem runs its own cycle on its own schedule.

#### Rule 2: Concurrent Composition

Multiple subsystems observe the same state change and evaluate independently. Each runs its own OEDEO cycle.

*Example:* The Execution Engine writes `execution_state` = RUNNING. Both the Visualization Manager and the Runtime Exp. Gen. observe this change in their respective Observe phases and evaluate whether to update their outputs.

**Constraint:** Concurrent cycles must operate on independent state categories or, if they share categories, must respect the one-primary-writer rule. No two subsystems may write the same state category.

#### Rule 3: Hierarchical Composition (Nesting)

A subsystem's Execute phase may delegate work to another subsystem, initiating a child OEDEO cycle. The parent cycle pauses during the child cycle and resumes when the child completes.

*Example:* The Execution Engine decides to create a checkpoint. It initiates a child cycle for the Checkpoint System. The Checkpoint System runs its own OEDEO: Observe the execution state, Evaluate whether a checkpoint is needed, Decide to capture, Execute the capture, Observe Again. When the child cycle completes, the Execution Engine resumes its own Execute phase.

**Constraints:**
- Nesting depth is bounded at five levels. Exceeding this bound triggers a cycle abort.
- The child cycle inherits the parent's resource budget but may request additional budget from the Memory Manager.
- The child cycle's decision log is linked to the parent cycle's decision log via a parent-cycle identifier.
- The parent cycle is responsible for handling child cycle failures.

#### Rule 4: Feedback Composition

One subsystem's execution produces effects that another subsystem observes, leading to a decision that feeds back to the first subsystem.

*Example:* The Resource Observer detects high memory pressure (its OEDEO: observe memory metrics, evaluate against threshold, decide to publish pressure event, execute the event). The Execution Engine observes the pressure event and decides to degrade (its OEDEO: observe event, evaluate degradation policy, decide to reduce batch size, execute the reduction).

**Constraint:** Feedback loops must be damped. No two subsystems may enter a cycle where each subsystem's decision triggers the other's next decision without bound. The damping mechanism is the evaluate-before-decide rule: a subsystem evaluates the full state before deciding, so it can detect whether it is in a feedback loop and apply hysteresis.

#### Rule 5: Bounded Cycle Completion

Every OEDEO cycle must complete within a bounded time window. The window starts when the Observed phase begins and ends when the Observe Again phase completes. The default maximum cycle time is 5 seconds for lightweight cycles and 30 minutes for computation cycles (with progress reporting resetting the timeout).

If a cycle exceeds its time window:
1. The subsystem attempts to complete the current phase gracefully.
2. If the current phase is Observe or Evaluate, the phase is aborted and the cycle ends with no action.
3. If the current phase is Decide, the decision log entry written so far is finalized as a null decision.
4. If the current phase is Execute, the in-progress action is terminated. Partial results are preserved.
5. If the current phase is Observe Again, the cycle is considered complete but the timeout is logged.
6. In all cases, the subsystem enters the FAILED state and the Recovery Manager is notified.

#### Rule 6: Per-Subsystem Sequentiality

A single subsystem may not run multiple OEDEO cycles concurrently. Each subsystem processes one cycle at a time. This rule prevents self-interference and guarantees that a subsystem's state writes are sequential.

Different subsystems may run cycles concurrently, provided they respect the one-primary-writer rule and operate on independent state categories.

---

### 5. OEDEO Quality Guarantees

#### 5.1 Determinism Table

| Phase | Deterministic? | Source of Determinism |
|-------|---------------|----------------------|
| OBSERVE | Yes | State Repository returns deterministic snapshot for a given version query |
| EVALUATE | Yes | Rule evaluation is a pure function of (state vector, rules) |
| DECIDE | Yes | Decision rules are a pure function of (evaluation result, decision rules) |
| EXECUTE | Yes | Action execution is deterministic for a given input state and parameters |
| OBSERVE AGAIN | Yes | Comparison is a pure function of (expected state, actual state) |

The determinism property holds across all runtime subsystems. If a subsystem's behavior is observed to be non-deterministic, the cause must be one of: (a) a rule that depends on non-deterministic input (e.g., system clock), (b) a state category that changed between the expected and actual Observe phases due to concurrent writes, or (c) a bug in the subsystem's implementation.

#### 5.2 Observability Table

| Artifact | Written By | Written When | Contents |
|----------|-----------|-------------|----------|
| Observed state vector | Subsystem | During OBSERVE | Category keys, versions, and values read |
| Evaluation result | Subsystem | During EVALUATE | Rule matches, gap analysis, pressure levels |
| Decision record | Subsystem | During DECIDE (before EXECUTE) | Action identifier, parameters, rationale, expected postconditions |
| Execution record | Subsystem | During EXECUTE | State writes performed, events published |
| Confirmation record | Subsystem | During OBSERVE AGAIN | Actual post-execution state, comparison against expected |
| Cycle manifest | Runtime Kernel | At cycle start | Subsystem identifier, cycle ID, start timestamp, parent cycle ID |

All artifacts are written to the `decision_log` state category unless otherwise noted. The decision log is append-only and persists for the session duration (or longer if archived). The cycle manifest is maintained by the Runtime Kernel for system-wide observability.

#### 5.3 Audit Trail

Every OEDEO cycle produces an audit trail that enables:

- **Reconstruction:** Given a cycle ID, an observer can read all artifacts produced during that cycle and reconstruct the full reasoning chain.
- **Comparison:** Two cycles with identical observed state vectors and identical rules should produce identical decision records. Discrepancies indicate a determinism violation.
- **Time-travel:** By replaying old state snapshots through the OEDEO phases, an observer can determine what the subsystem would have decided given historical conditions.
- **Failure analysis:** If a subsystem fails, the audit trail shows the last successful phase, the failure point, and the state at the time of failure.

The audit trail is stored in the `decision_log` state category. Each entry is an immutable, versioned record. The decision log is not ephemeral — it persists for the session and is included in session archives.

#### 5.4 Bounded Execution Time per Phase

| Phase | Default Time Bound | Subsystem Variation |
|-------|-------------------|-------------------|
| OBSERVE | 100 ms | Resource Observer: 50 ms; Memory Manager: 75 ms |
| EVALUATE | 50 ms | Pipeline Planner: 100 ms (more rules); Resource Observer: 20 ms |
| DECIDE | 30 ms | Recovery Manager: 50 ms (more complex decisions) |
| EXECUTE | Subsystem-specific | Lightweight actions: 100 ms; Computation steps: unbounded with progress reporting at 5 s intervals |
| OBSERVE AGAIN | 50 ms | All subsystems: 50 ms |

Subsystems may declare different time bounds in their capability advertisement. The declared bounds are enforced by the Runtime Kernel. If a subsystem consistently exceeds its declared bounds, its capability advertisement may be revised during a maintenance cycle.

---

### 6. OEDEO Failure Modes

Every OEDEO phase has defined failure behaviors (detailed in Section 3). This section catalogs the cross-cutting failure modes that can occur across phases and specifies how the runtime responds.

#### 6.1 Phase Timeout

**Description:** A phase exceeds its time bound.

**Detection:** The Runtime Kernel monitors phase duration. If a phase exceeds its bound, the kernel sends a timeout signal to the subsystem.

**Response:**
- OBSERVE timeout: Cycle aborted. No action taken. Subsystem enters FAILED.
- EVALUATE timeout: Cycle aborted. No action taken. Subsystem enters FAILED.
- DECIDE timeout: Decision log entry is finalized as null. Subsystem enters FAILED.
- EXECUTE timeout: In-progress action is terminated. Partial results preserved. Subsystem enters FAILED.
- OBSERVE AGAIN timeout: Cycle considered complete (execution already occurred). Timeout logged. Subsystem continues.

**Recovery:** The Recovery Manager receives a `FailureDetected` event with failure type = `PhaseTimeout`. Recovery proceeds according to the recovery strategy for phase timeouts: typically, checkpoint restoration to the state before the failed cycle.

#### 6.2 State Inconsistency

**Description:** The OBSERVE or OBSERVE AGAIN phase detects that the state vector contains internally inconsistent versions (e.g., category A is at version 10 but category B, which is always updated atomically with A, is at version 8).

**Detection:** The subsystem compares version numbers of related categories during snapshot construction. If related categories have versions that should be equal (because they are always written together) but are not, inconsistency is detected.

**Response:**
- OBSERVE inconsistency: Snapshot is discarded. One retry. If persists, cycle aborted.
- OBSERVE AGAIN inconsistency: Cycle is marked as completed (execution already occurred) but the inconsistency is flagged.

**Recovery:** The Recovery Manager evaluates the inconsistency. If it is a transient repository issue, recovery may not be needed. If it is a persistent integrity violation, the affected state category is restored from the most recent checkpoint.

#### 6.3 Rule Unavailability

**Description:** The rules required for the EVALUATE phase cannot be loaded from the Knowledge Base or internal store.

**Detection:** The EVALUATE phase attempts to load rules and receives an error or empty set.

**Response:** Cached rules are used. If no cache exists, safe default (empty evaluation, no action). The use of cached or default rules is logged.

**Recovery:** The subsystem continues operating with cached rules. The Rule Engine or Knowledge Base is notified to refresh the rule cache. If rules remain unavailable for more than 60 seconds, the subsystem enters a degraded evaluation mode where only structural thresholds (e.g., memory pressure) are evaluated, not knowledge-derived criteria.

#### 6.4 Decision Ambiguity

**Description:** Multiple decision rules match the evaluation result with equal priority, and the safest action cannot be determined.

**Detection:** The DECIDE phase evaluates decision rules and finds two or more rules with identical priority that recommend different actions.

**Response:**
- If the actions can be ordered by safety (least destructive first), the safer action is selected.
- If safety ordering is not possible, the decision is null (no action).
- The ambiguity is logged in the decision record.

**Recovery:** The subsystem's decision rules may need refinement to eliminate ambiguity. During runtime, the conservative (no-action) choice is safe because it prevents unintended state changes.

#### 6.5 Execution Conflict

**Description:** Two subsystems attempt to write the same state category concurrently, violating the one-primary-writer rule.

**Detection:** The State Repository rejects the second write because the category already has a write in progress from a different subsystem. (Under normal operation this should not occur, because each category has exactly one primary writer. An execution conflict indicates a configuration error or a bug.)

**Response:** The second write is rejected. The subsystem that attempted the rejected write receives a write conflict error. It logs the conflict and enters FAILED.

**Recovery:** This is a critical failure. The Recovery Manager investigates which subsystem attempted to write a category it does not own. The subsystem that owns the category is unaffected. The offending subsystem may need to be restarted.

#### 6.6 Observe Again Mismatch

**Description:** The post-execution state observed in OBSERVE AGAIN does not match the expected postconditions declared in the decision record.

**Detection:** The subsystem compares the actual state vector against the expected postconditions. If the difference exceeds the subsystem's tolerance threshold, a mismatch is detected.

**Response:** The mismatch is logged. An `InconsistencyDetected` event is published. The subsystem does not retry — the execution already occurred. The Recovery Manager is notified.

**Recovery:** The Recovery Manager evaluates the mismatch:
- If the mismatch is benign (e.g., a metric value slightly different from expected due to normal variation), no recovery action is taken.
- If the mismatch indicates partial execution failure, the Recovery Manager determines whether to restore from checkpoint or continue with degraded state.
- If the mismatch indicates state corruption, the affected state category is restored from the most recent checkpoint.

---

### 7. OEDEO in Practice: Runtime Scenarios

This section traces OEDEO cycles for key runtime operations. Each scenario shows how the abstract OEDEO specification maps to concrete subsystem interactions. Scenarios assume normal operation unless otherwise noted.

---

#### Scenario 1: Pipeline Step Execution (Scheduler → Execution Engine → Visualization Manager)

**Context:** The Scheduler has a pipeline with steps ready for execution. The Execution Engine is in READY state.

**Scheduler's OEDEO:**

| Phase | Action |
|-------|--------|
| OBSERVE | Read `pipeline` (step queue) and `capability` (resource availability) from State Repository. |
| EVALUATE | Check if first step dependencies are met. Check if available resources meet step requirements. |
| DECIDE | Decide to dispatch step. Set step parameters and resource budget. |
| EXECUTE | Write `step_status` = DISPATCHED for step. Publish `StepDispatched` event. |
| OBSERVE AGAIN | Confirm `step_status` reflects DISPATCHED. Verify no unauthorized changes to pipeline. |

**Execution Engine's OEDEO (triggered by observing DISPATCHED status):**

| Phase | Action |
|-------|--------|
| OBSERVE | Read `step_status` (DISPATCHED), `capability` (resource budget), and pipeline step definition. |
| EVALUATE | Assess whether resources are sufficient for the step. Determine execution parameters. |
| DECIDE | Decide to begin execution. Select batch size, precision, and parallelism level. |
| EXECUTE | Write `execution_state` = RUNNING. Execute step computation. At completion, write `execution_state` = STEP_COMPLETED, `step_status` = COMPLETED. Publish `StepCompleted` event. |
| OBSERVE AGAIN | Confirm `execution_state` reflects STEP_COMPLETED. Verify resource consumption is within budget. |

**Visualization Manager's OEDEO (triggered by observing RUNNING execution state):**

| Phase | Action |
|-------|--------|
| OBSERVE | Read `execution_state`, `execution_metrics` (intermediate results). |
| EVALUATE | Determine which charts need creation or update based on step type and data characteristics. |
| DECIDE | Decide to create or update specific chart instances. Select chart types and update frequency. |
| EXECUTE | Write `chart_states` with chart configurations and data bindings. Publish `ChartUpdated` event. |
| OBSERVE AGAIN | Confirm chart states are consistent with execution state. |

**Composition notes:** This scenario demonstrates sequential composition (Scheduler's Execute triggers Execution Engine's Observe) and concurrent composition (both Visualization Manager and Runtime Exp. Gen. observe the same execution state and evaluate independently).

---

#### Scenario 2: Resource Pressure Response (Resource Observer → Execution Engine)

**Context:** The system is under memory pressure during execution. Memory usage has crossed the warning threshold.

**Resource Observer's OEDEO:**

| Phase | Action |
|-------|--------|
| OBSERVE | Read `memory_metrics` (latest readings) and `capability` (memory budget allocations). |
| EVALUATE | Compare current memory usage against warning threshold (80% of budget). Detect pressure level: WARNING. |
| DECIDE | Decide to publish pressure notification. Set pressure level and affected resource type. |
| EXECUTE | Write `capability` with updated pressure level. Publish `ResourcePressure` event. |
| OBSERVE AGAIN | Confirm `memory_metrics` still reflect pressure. Verify `capability` update is visible. |

**Execution Engine's OEDEO (triggered by observing ResourcePressure event):**

| Phase | Action |
|-------|--------|
| OBSERVE | Read `capability` (updated pressure level) and current `execution_state`. |
| EVALUATE | Assess whether pressure level requires degradation. Evaluate degradation hierarchy: precision reduction available? |
| DECIDE | Decide to reduce precision (first degradation level). Set new precision parameter. |
| EXECUTE | Write `execution_state` with degradation level = PRECISION_REDUCED. Apply precision change to running computation. Publish degradation explanation to `runtime_explanations`. |
| OBSERVE AGAIN | Confirm degradation was applied. Verify memory usage trend (if pressure persists, next cycle may escalate). |

**Composition notes:** This scenario demonstrates feedback composition. Resource Observer's pressure publication feeds into Execution Engine's evaluation, which leads to degradation, which (if pressure subsides) feeds back to Resource Observer's next cycle.

---

#### Scenario 3: Checkpoint Creation (Execution Engine → Checkpoint System)

**Context:** The Execution Engine has completed a pipeline step and has decided to create a checkpoint.

**Execution Engine's OEDEO (DECIDE phase decides to checkpoint):**

| Phase | Action |
|-------|--------|
| OBSERVE | Read `execution_state`, `execution_metrics`, `memory_allocation` to capture pre-checkpoint state. |
| EVALUATE | Determine that checkpoint is needed (step boundary reached, or forced checkpoint due to memory pressure). |
| DECIDE | Decide to create checkpoint. Initiate child cycle for Checkpoint System. |
| EXECUTE | (Child cycle begins — see below.) Upon child cycle completion, write `execution_state` with checkpoint reference. |
| OBSERVE AGAIN | Confirm checkpoint reference is accessible and state is consistent. |

**Checkpoint System's OEDEO (child cycle, initiated by Execution Engine):**

| Phase | Action |
|-------|--------|
| OBSERVE | Read `execution_state` (the state to checkpoint). Read `checkpoint_list` (existing checkpoints for versioning). |
| EVALUATE | Assess whether checkpoint is feasible (disk space available, state size within limits). |
| DECIDE | Decide to capture checkpoint. Assign checkpoint ID and version. |
| EXECUTE | Persist execution state to checkpoint store. Verify checksum. Write `checkpoint_list` with new checkpoint entry. Publish `CheckpointCreated` event. |
| OBSERVE AGAIN | Confirm checkpoint is listed in `checkpoint_list`. Verify checksum matches. |

**Composition notes:** This scenario demonstrates hierarchical composition. The Execution Engine's Execute phase contains a child OEDEO cycle for the Checkpoint System. The child cycle inherits the Execution Engine's resource budget for the checkpoint operation.

---

#### Scenario 4: Recovery (Recovery Manager → Checkpoint System → Execution Engine)

**Context:** The Execution Engine has failed during execution. The Recovery Manager has received a `FailureDetected` event.

**Recovery Manager's OEDEO:**

| Phase | Action |
|-------|--------|
| OBSERVE | Read `execution_state` (FAILED), `checkpoint_list` (available checkpoints), `recovery_status` (prior recovery attempts). |
| EVALUATE | Assess failure severity. Determine whether recovery is feasible. Identify the best checkpoint to restore. |
| DECIDE | Decide to restore from checkpoint. Select checkpoint ID. Select corrective action (if any). |
| EXECUTE | (Child cycle begins — initiate Checkpoint System to load checkpoint. Then initiate Execution Engine with restored state.) Write `recovery_status` = RECOVERING. Publish `RecoveryStarted` event. |
| OBSERVE AGAIN | Confirm `execution_state` reflects restored state. Verify `recovery_status` reflects recovery outcome. |

**Checkpoint System's OEDEO (child cycle 1, restore checkpoint):**

| Phase | Action |
|-------|--------|
| OBSERVE | Read `checkpoint_list` to locate checkpoint. Read execution state file from persistent storage. |
| EVALUATE | Verify checkpoint integrity (checksum match, format validity). |
| DECIDE | Decide to load checkpoint. Determine whether to retain or discard post-failure state. |
| EXECUTE | Write restored state to `execution_state`. Set `execution_state` = RESTORED. Publish `CheckpointLoaded` event. |
| OBSERVE AGAIN | Confirm `execution_state` reflects RESTORED with correct version. |

**Execution Engine's OEDEO (child cycle 2, resume from checkpoint):**

| Phase | Action |
|-------|--------|
| OBSERVE | Read restored `execution_state`. Read `step_status`. |
| EVALUATE | Verify that restored state is consistent. Check that the step to retry still has valid dependencies. |
| DECIDE | Decide to resume execution from checkpoint. |
| EXECUTE | Write `execution_state` = READY (ready for step dispatch). |
| OBSERVE AGAIN | Confirm state is consistent and execution can proceed. |

**Composition notes:** Recovery demonstrates complex hierarchical composition with two child cycles. The Recovery Manager's Execute phase contains a child cycle for checkpoint restoration, followed by a child cycle for execution resumption. The Recovery Manager observes the output of each child cycle before proceeding.

---

#### Scenario 5: Visualization Update (Visualization Manager → Visualization Renderer)

**Context:** New execution metrics have been written by the Execution Engine. The Visualization Manager must update the living charts.

**Visualization Manager's OEDEO:**

| Phase | Action |
|-------|--------|
| OBSERVE | Read `execution_state`, `execution_metrics` (new data points). Read `chart_states` (existing chart configurations). |
| EVALUATE | Determine which charts need data updates. Assess rendering priority. Check if chart type needs to change (e.g., from empty state to histogram). |
| DECIDE | Decide which charts to update and what data to append. Select update mode (append, replace, or full re-render). |
| EXECUTE | Write `chart_states` with updated data bindings and render parameters. Publish `ChartUpdated` event for each updated chart. |
| OBSERVE AGAIN | Confirm `chart_states` reflects updates. Verify that no chart state was corrupted by the update. |

**Visualization Renderer's OEDEO (triggered by ChartUpdated event — note: the Renderer is a reader-only subsystem, so its cycle is simpler):**

| Phase | Action |
|-------|--------|
| OBSERVE | Read `chart_states` (updated configurations). Read `chart_narratives` (if Chart Narrative Gen. has updated). |
| EVALUATE | Determine which visual elements need re-rendering. Assess if the render can complete within the frame budget. |
| DECIDE | Decide to render the updated charts. Select rendering order (priority-based). |
| EXECUTE | Perform the render operation. (Note: The Renderer writes to the display buffer, not to the State Repository. This is an exception to the rule that Execute writes to State Repository — the display buffer is not a state category.) |
| OBSERVE AGAIN | Confirm render completed. Check user interaction queue for any input during render. |

**Composition notes:** The Visualization Manager and Visualization Renderer operate as a producer-consumer pair. The Renderer's Observe phase detects the Manager's chart state writes. The Renderer's Execute phase writes to the display rather than to the State Repository — this is the only such exception in the runtime and is documented as such.

---

### 8. Relationship with Runtime Documents

OEDEO_RUNTIME.md does not exist in isolation. It is one document in the ALR runtime specification suite. This section defines the relationship between OEDEO_RUNTIME.md and each of the other runtime documents.

#### STATE_FLOW.md

STATE_FLOW.md defines every state category, its primary writer, its mutation rules, and its lifecycle. OEDEO_RUNTIME.md specifies *how* state is read and written — through the OEDEO phases. The two documents together define the complete state access protocol:

- STATE_FLOW.md says *what* state exists and *who* writes it.
- OEDEO_RUNTIME.md says *when* and *how* state is read (OBSERVE, OBSERVE AGAIN) and written (EXECUTE).

The read-your-write prohibition in OEDEO (Section 3.1) corresponds to the write-then-read prohibition in STATE_FLOW.md (Section 6, Rule 4). The append-only state model in STATE_FLOW.md (Section 4, Rule 3) is enforced by OEDEO's EXECUTE phase, which produces exactly one atomic state update per category.

#### EVENT_MODEL.md

EVENT_MODEL.md defines every event type, its publisher, subscribers, and schema. OEDEO_RUNTIME.md specifies that events are published during the EXECUTE phase and observed during the OBSERVE phase. Events are never published during EVALUATE or DECIDE (those phases are read-only). Events are best-effort notifications; the authoritative state is always in the State Repository.

The failure events defined in EVENT_MODEL.md (FailureDetected, RecoveryStarted, RecoveryCompleted, RecoveryFailed) correspond to the failure behaviors specified in Section 6 of OEDEO_RUNTIME.md. When a phase fails, the subsystem's EXECUTE phase (or the failure handling logic) publishes the appropriate event.

#### DECISION_FLOW.md

DECISION_FLOW.md maps every architecturally significant decision to its owning subsystem. OEDEO_RUNTIME.md specifies the *process* by which decisions are made (the EVALUATE and DECIDE phases). The two documents together provide complete decision traceability:

- DECISION_FLOW.md says *who* decides *what*.
- OEDEO_RUNTIME.md says *how* the decision is reached and *how* it is recorded.

The decision hierarchy in DECISION_FLOW.md (Section 4) aligns with the ownership rules in OEDEO_RUNTIME.md (Section 3.3): each decision has exactly one owner, and no subsystem may make a decision that belongs to another subsystem's domain.

#### RUNTIME_KERNEL.md

RUNTIME_KERNEL.md defines the Runtime Kernel's role in coordinating runtime subsystems. The Runtime Kernel is responsible for:
- Monitoring OEDEO cycle timing and enforcing phase time bounds.
- Maintaining the cycle manifest (subsystem identifier, cycle ID, start timestamp).
- Detecting stalled cycles and notifying the Recovery Manager.
- Providing the system-wide observability interface for OEDEO audit trails.

OEDEO_RUNTIME.md specifies the behavioral contract that the Kernel enforces. If a subsystem violates the OEDEO contract (e.g., skipping a phase, exceeding a time bound), the Kernel detects the violation and initiates the appropriate response.

#### STATE_MACHINE.md

STATE_MACHINE.md defines the lifecycle states (ACTIVE, IDLE, BLOCKED, RECOVERING, TERMINATED) that each subsystem can occupy. OEDEO_RUNTIME.md specifies what happens when a subsystem is in each state:
- ACTIVE: The subsystem cycles through OEDEO normally.
- IDLE: The subsystem runs OEDEO cycles at minimum frequency (Observe only, Evaluate with safe default if no relevant state change detected).
- BLOCKED: The subsystem cannot complete its OBSERVE phase because required state is unavailable. The cycle stalls until the dependency is resolved.
- RECOVERING: The subsystem is executing a recovery OEDEO cycle (triggered by Recovery Manager).
- TERMINATED: The subsystem does not run OEDEO cycles.

The state transitions in STATE_MACHINE.md are triggered by OEDEO outcomes. For example, a phase timeout causes a transition from ACTIVE to FAILED (handled by the Recovery Manager), which then transitions to RECOVERING and back to ACTIVE upon successful recovery.

---

### Appendix A: OEDEO Phase Summary Table

| Phase | Read/Write | Input | Output | Failure Mode | Time Bound |
|-------|-----------|-------|--------|-------------|------------|
| OBSERVE | Read | State category keys | Observed state vector | State unavailable, snapshot inconsistency | 100 ms (default) |
| EVALUATE | Read | Observed vector + rules | Evaluation result | Rules unavailable, evaluation error | 50 ms (default) |
| DECIDE | Read + write (decision log) | Evaluation result + decision rules | Decision record | Decision ambiguity, rule error | 30 ms (default) |
| EXECUTE | Write (state + optional event) | Decision record | State change + event | Execution error, write failure, resource exhaustion | Subsystem-specific |
| OBSERVE AGAIN | Read | Post-execution snapshot | Confirmation record | State mismatch, unauthorized change | 50 ms (default) |

### Appendix B: Runtime Subsystem OEDEO Profiles

| Subsystem | Primary State Read | Primary State Write | Typical Cycle Trigger | Max Cycle Frequency |
|-----------|-------------------|-------------------|---------------------|-------------------|
| Pipeline Planner (RT-01) | `ranked_strategies`, `capability` | `pipeline` | Strategy selected | 1 Hz |
| Scheduler (RT-02) | `pipeline`, `step_status`, `capability` | `step_status` | Pipeline ready, step complete | 10 Hz |
| Resource Observer (RT-03) | `cpu_metrics`, `memory_metrics`, `storage_metrics` | `capability` | Timer (every 500 ms) | 2 Hz |
| Execution Engine (RT-04) | `step_status`, `capability` | `execution_state`, `execution_metrics` | Step dispatched | Cycle duration bound |
| Checkpoint System (RT-05) | `execution_state`, `checkpoint_list` | `checkpoint_list` | Checkpoint command (child cycle) | Limited by parent |
| Recovery Manager (RT-06) | `execution_state`, `checkpoint_list` | `recovery_status` | FailureDetected event | Event-triggered |
| Memory Manager (RT-07) | `memory_metrics`, `capability` | `memory_allocation` | Timer (every 1 s) + pressure events | 1 Hz |
| Visualization Manager (RT-08) | `execution_state`, `execution_metrics` | `chart_states` | State change detected | 10 Hz |
| Runtime Exp. Gen. (RT-09) | `execution_state`, `execution_metrics` | `runtime_explanations` | State change detected | 5 Hz |
| Chart Narrative Gen. (RT-10) | `chart_states` | `chart_narratives` | ChartUpdated event | 5 Hz |

---

*End of OEDEO_RUNTIME.md — Runtime Contract v1.0*
