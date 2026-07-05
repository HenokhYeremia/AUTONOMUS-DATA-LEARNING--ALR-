# AUTONOMOUS RUNTIME
## Observe · Evaluate · Decide · Execute · Observe

---

### 1. Purpose

This document specifies the universal lifecycle that governs every subsystem in the Autonomous Learning Runtime (ALR). The OEDEO (Observe-Evaluate-Decide-Execute-Observe) lifecycle is the architectural pattern that makes ALR autonomous. Understanding this pattern is essential for understanding how the system operates without centralized control.

### 2. Scope

This document defines the OEDEO lifecycle, its phases, quality requirements, and application to each ALR subsystem. It also addresses lifecycle composition — how multiple autonomous subsystems interact through their individual lifecycles.

---

### 3. The OEDEO Lifecycle

Every subsystem in ALR follows a continuous cycle of five phases:

```
OBSERVE → EVALUATE → DECIDE → EXECUTE → OBSERVE (again)
```

| Phase | Description | Output |
|-------|-------------|--------|
| **Observe** | Gather information from the subsystem's domain | Observed state, metrics, events |
| **Evaluate** | Assess observed information against goals and rules | Evaluation results, scores, priorities |
| **Decide** | Select an action based on evaluation results | Decision, selected action, parameters |
| **Execute** | Perform the selected action | Action outcome, state changes |
| **Observe** (again) | Gather new information after the action | Updated state, feedback, new observations |

The cycle has no beginning and no end. A subsystem is always in some phase of the cycle. On system startup, each subsystem enters the Observe phase from its initial state.

#### 3.1 Phase Detail: Observe

**Purpose:** Collect relevant information from the subsystem's domain of responsibility.

**Inputs:** Raw data, sensor readings, state repository changes, event notifications.

**Activities:**
- Read relevant state from the State Repository
- Receive events from the Event Bus
- Query hardware sensors or resource monitors
- Accept user input (for user-facing subsystems)
- Detect changes since the last observation cycle

**Quality Requirements:**
- Observation must be non-blocking to subsystem operation
- Observation must be repeatable and produce consistent results
- Observation must respect resource budgets (no excessive polling)

#### 3.2 Phase Detail: Evaluate

**Purpose:** Analyze observed information against established criteria.

**Inputs:** Observation results, rules, heuristics, thresholds, goals.

**Activities:**
- Compare observations against expected ranges
- Apply rules and heuristics to assess significance
- Compute scores or priorities for potential actions
- Detect anomalies, opportunities, or completion conditions
- Determine if a decision is needed or if the subsystem can continue observing

**Quality Requirements:**
- Evaluation must be deterministic
- Evaluation must terminate within bounded time
- Evaluation must produce traceable results for explanation

#### 3.3 Phase Detail: Decide

**Purpose:** Select an action or set of actions based on evaluation.

**Inputs:** Evaluation results, decision rules, preference weights.

**Activities:**
- Rank potential actions by score or priority
- Select the highest-ranked action that fits within resource budgets
- Determine parameters for the selected action
- Log the decision and its rationale

**Quality Requirements:**
- Decisions must be deterministic given identical evaluation results
- Decisions must respect system constraints and resource contracts
- Decision rationale must be storable for later explanation

#### 3.4 Phase Detail: Execute

**Purpose:** Perform the selected action.

**Inputs:** Decision, action parameters, required resources.

**Activities:**
- Claim required resources from the resource pool
- Perform the action (computation, state change, communication)
- Monitor execution for failures or resource violations
- Produce action outputs and state changes

**Quality Requirements:**
- Execution must be interruptible at safe points
- Execution must report progress for observation by other subsystems
- Execution must fail gracefully within resource bounds

#### 3.5 Phase Detail: Observe (Again)

**Purpose:** Close the feedback loop by observing the effects of execution.

**Inputs:** Execution outcomes, new state, sensor readings.

**Activities:**
- Read post-execution state
- Compare actual outcomes with expected outcomes
- Detect new conditions requiring attention
- Update internal models and heuristics based on results

**Quality Requirements:**
- Post-execution observation must detect failures and anomalies
- Observation must update the subsystem's internal state for the next cycle

---

### 4. Subsystem-Specific Lifecycles

While all subsystems follow OEDEO, each applies the cycle to its specific domain.

#### 4.1 Memory Manager

| Phase | Application |
|-------|-------------|
| Observe | Read current memory usage from Memory Monitor; query pending allocations |
| Evaluate | Compare usage against budget; detect pressure; prioritize allocations |
| Decide | Select regions to free, compress, or swap; decide allocation strategy |
| Execute | Perform memory operations; notify Execution Engine of constraints |
| Observe | Read updated memory usage; verify budget compliance |

#### 4.2 Runtime Scheduler

| Phase | Application |
|-------|-------------|
| Observe | Query pipeline step queue; read resource availability from Capability Model |
| Evaluate | Assess step dependencies, resource requirements, and priorities |
| Decide | Select next step to execute; assign resource budget |
| Execute | Dispatch step to Execution Engine; update step status |
| Observe | Receive step completion notification; update queue state |

#### 4.3 Recovery Manager

| Phase | Application |
|-------|-------------|
| Observe | Monitor execution failure events and state integrity signals |
| Evaluate | Determine failure severity; assess state corruption extent |
| Decide | Select recovery strategy: rollback, retry, or degrade |
| Execute | Restore checkpoint state; retry failed operation; notify user |
| Observe | Verify recovery success; confirm state integrity |

#### 4.4 Visualization Manager

| Phase | Application |
|-------|-------------|
| Observe | Read execution state updates from State Repository |
| Evaluate | Determine which visualizations need updating; assess rendering priority |
| Decide | Select visualization updates to render; allocate rendering budget |
| Execute | Update living chart data; trigger re-render; generate chart narrative |
| Observe | Verify rendering completed; check user interaction queue |

#### 4.5 Knowledge Engine

| Phase | Application |
|-------|-------------|
| Observe | Read dataset profile, user goal, and execution feedback |
| Evaluate | Apply rules to profile-goal pair; score candidate strategies |
| Decide | Select ranked strategy list; prepare explanation chains |
| Execute | Output recommendations and explanations to Workspace |
| Observe | Receive user feedback (accept, reject, modify); update model |

#### 4.6 Execution Engine

| Phase | Application |
|-------|-------------|
| Observe | Read pipeline step from Scheduler; load execution context |
| Evaluate | Assess resource requirements against current capability |
| Decide | Select execution parameters (batch size, precision, parallelism) |
| Execute | Run the computation; update state; produce results |
| Observe | Verify completion; check resource consumption; report progress |

---

### 5. Lifecycle Composition

Multiple autonomous subsystems operate concurrently. Their lifecycles interact through:

#### 5.1 Sequential Composition

One subsystem's Execute phase triggers another subsystem's Observe phase.

*Example:* Execution Engine completes a step → Scheduler Observes completion → Scheduler's cycle advances.

#### 5.2 Parallel Composition

Multiple subsystems observe the same state change and evaluate independently.

*Example:* State Repository update → Memory Manager and Visualization Manager both Observe and evaluate in parallel.

#### 5.3 Hierarchical Composition

A subsystem's Decide phase may delegate to a sub-system that runs its own lifecycle.

*Example:* Execution Engine decides to run a pipeline step → delegates to Pipeline Planner → Pipeline Planner runs its own OEDEO to decompose the step.

#### 5.4 Feedback Composition

One subsystem's execution produces effects that another subsystem observes, leading to a decision that flows back to the first.

*Example:* Resource Observer detects high memory pressure → Memory Manager decides to reclaim memory → Execution Engine observes reduced allocation.

---

### 6. Lifecycle Quality Requirements

| Requirement | Description |
|-------------|-------------|
| **Bounded Cycles** | Each OEDEO iteration must complete within a time/memory bound |
| **Non-blocking Observation** | Observe phase must not block other subsystems' execution |
| **Deterministic Decisions** | Same observations must produce same decisions |
| **Traceable Decisions** | Every decision must be logged with its evaluation inputs |
| **Graceful Starvation** | If a subsystem cannot execute, it must report starvation, not hang |
| **Cycle Frequency** | Each subsystem defines its cycle frequency; critical subsystems cycle faster |

---

### 7. Lifecycle States

Each subsystem has a lifecycle state at any moment:

| State | Description |
|-------|-------------|
| ACTIVE | Cycling through OEDEO normally |
| IDLE | Waiting for meaningful observation; cycling at minimum frequency |
| BLOCKED | Cannot proceed due to resource starvation or dependency |
| RECOVERING | Executing recovery procedure after failure |
| TERMINATED | Subsystem shut down |

The subsystem itself manages state transitions through its OEDEO cycle.

---

### 8. Design Decisions

**Decision 1: Uniform Lifecycle Across All Subsystems**
Using the same pattern for every subsystem reduces architectural complexity and enables predictable behavior analysis.

**Decision 2: Observation is Central**
The Observe phase is given primacy because autonomous behavior depends on accurate perception. A subsystem with perfect decision-making but faulty observation will behave incorrectly.

**Decision 3: No Global Clock**
Each subsystem maintains its own cycle timing. Coordination happens through state observation, not synchronized cycles.

**Decision 4: Decision Rationale is Logged**
Every Decide phase records its inputs and reasoning. This supports both explanation generation and post-mortem analysis.

---

### 9. Relationship with Other Documents

| Document | Relationship |
|----------|-------------|
| ARCHITECTURE.md | Every subsystem in the architecture follows this lifecycle |
| EXECUTION_ENGINE.md | The Execution Engine is one instantiation of this lifecycle |
| KNOWLEDGE_ENGINE.md | The Knowledge Engine is another instantiation |
| ENGINE_SPEC.md | The Engine integrates multiple autonomous subsystems |

### 10. Future Considerations

- The lifecycle could be extended with an optional Learn phase for subsystems that adapt their rules over time
- Cycle frequency adaptation could be automated based on system load
- Lifecycle visualization could help users understand what the system is doing
- Formal verification of lifecycle properties could guarantee bounded execution time
