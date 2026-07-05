# DECISION FLOW
## Decision Hierarchy Across Subsystems — Autonomous Learning Runtime Blueprint v1.0

---

### 1. Purpose

This document maps every decision made within ALR, identifying which subsystem owns which decision, what information informs the decision, and what the outputs are.

### 2. Scope

Covers all subsystems that make autonomous decisions. Excludes user decisions (the user owns their own choices) and trivial operational choices (e.g., which thread to use). Only architecturally significant decisions are included.

---

### 3. Decision Principles

| Principle | Description |
|-----------|-------------|
| **Local autonomy** | No subsystem makes a decision that belongs to another subsystem |
| **Traceability** | Every decision can be traced to its input state and rules |
| **Explainability** | Every decision must be explainable to the user |
| **Reversibility** | Decisions should be reversible where possible (via checkpoint restore) |
| **Conservative defaults** | When uncertain, choose the option that preserves data and progress |

---

### 4. Decision Hierarchy

```
Level 1: Knowledge Engine Decisions
├── Which strategy to recommend
├── How to rank strategies
├── Which rules to activate
├── How to explain recommendations
└── When to re-evaluate (mid-execution)

Level 2: Pipeline Planner Decisions
├── Which pipeline steps to include
├── How to order steps
├── Which parameters to set
└── Where to insert checkpoints

Level 3: Scheduler Decisions
├── When to dispatch each step
├── Which resources to allocate
└── How to handle dependencies

Level 4: Execution Engine Decisions
├── When to checkpoint
├── When to pause/resume
├── When to degrade
├── When to retry
└── When to fail

Level 5: Recovery Manager Decisions
├── Whether recovery is possible
├── Which checkpoint to restore
├── Which corrective action to take
└── Whether to notify user

Level 6: Visualization Manager Decisions
├── Which chart type to use
├── When to update charts
├── How to handle layout
└── Which annotations to include

Level 7: Workspace Manager Decisions
├── When to save workspace state
├── Which view to present
└── How to handle workspace switching
```

---

### 5. Knowledge Engine Decisions

#### 5.1 Strategy Recommendation

| Aspect | Detail |
|--------|--------|
| **Owner** | Ranker (subsystem KE-04) |
| **Inputs** | Activated rules from Rule Engine, scores from Scorer, dataset profile |
| **Process** | Ranker applies tiering logic: Recommended (score ≥ 0.8), Alternative (0.6–0.79), Available (< 0.6) |
| **Outputs** | Ranked strategy list with tiers |
| **Informed by** | Dataset profile, user skill level, hardware capability, activated rules |
| **Decision rule** | "Recommended" tier must have at least 1 strategy; if no strategy scores ≥ 0.8, the highest-scoring strategy is shown as Recommended with a caveat |
| **Reversibility** | Irreversible — but user can change selection (triggers re-evaluation) |
| **Explainability** | Full: every tier assignment includes reason |

#### 5.2 Rule Activation

| Aspect | Detail |
|--------|--------|
| **Owner** | Rule Engine (subsystem KE-02) |
| **Inputs** | Dataset profile, user goal, user skill level, hardware profile |
| **Process** | Rule Engine matches conditions against current state |
| **Outputs** | Set of activated rule IDs |
| **Informed by** | Knowledge Base (rules), current state |
| **Decision rule** | All matching rules are activated; conflicts are resolved by priority (higher priority wins) |
| **Reversibility** | Reversible — rules can be deactivated if state changes |
| **Explainability** | Full: each activation includes rule ID and matching condition |

#### 5.3 Scoring

| Aspect | Detail |
|--------|--------|
| **Owner** | Scorer (subsystem KE-03) |
| **Inputs** | Activated rules, dataset profile, hardware constraints |
| **Process** | Each strategy is scored across dimensions (Performance, Interpretability, Educational Value, Resource Efficiency, Robustness) |
| **Outputs** | Score vector per strategy |
| **Informed by** | Knowledge Base (scoring functions), dataset characteristics |
| **Decision rule** | Weights vary by user skill level: beginners weight Interpretability higher; advanced users weight Performance higher |
| **Reversibility** | Reversible — scores can be recomputed with different weights |
| **Explainability** | Full: each dimension score includes contributing factors |

#### 5.4 Explanation Content (Knowledge Engine)

| Aspect | Detail |
|--------|--------|
| **Owner** | Knowledge Exp. Gen. (subsystem KE-06) |
| **Inputs** | Activated rules, scores, user skill level, dataset highlights |
| **Process** | Template-based selection + optional LLM enrichment |
| **Outputs** | Explanation text (summary, details, technical layers) |
| **Informed by** | User skill level (determines depth), strategy rationale |
| **Decision rule** | Beginner → summary + example; Intermediate → details + trade-offs; Advanced → technical + mathematical |
| **Reversibility** | Reversible — user can request different depth |
| **Explainability** | Self-documenting: explanation explains itself |

---

### 6. Pipeline Planner Decisions

#### 6.1 Step Composition

| Aspect | Detail |
|--------|--------|
| **Owner** | Pipeline Planner (subsystem RT-01) |
| **Inputs** | Selected strategy, dataset profile, user goal |
| **Process** | Decomposes strategy into atomic steps with input/output contracts |
| **Outputs** | Ordered step sequence with step parameters |
| **Informed by** | Strategy definition (from Knowledge Base), dataset characteristics (columns, types, missing values) |
| **Decision rule** | Steps are added for preprocessing, transformation, modeling, evaluation in that order; optional steps (feature selection, dimensionality reduction) are included only if dataset profile indicates need |
| **Reversibility** | Reversible — user can modify pipeline before execution |
| **Explainability** | Full: each step includes "why this step" and "what it does" |

#### 6.2 Checkpoint Placement

| Aspect | Detail |
|--------|--------|
| **Owner** | Pipeline Planner (subsystem RT-01) |
| **Inputs** | Pipeline step count, estimated duration per step, memory profile |
| **Process** | Checkpoints placed at natural boundaries (after preprocessing, after model training, after evaluation) |
| **Outputs** | Checkpoint plan with step indices |
| **Informed by** | Execution time estimates, memory pressure history |
| **Decision rule** | Minimum 1 checkpoint; maximum 1 per step; additional checkpoints inserted for steps exceeding estimated 30 minutes |
| **Reversibility** | Reversible — checkpoint plan can be regenerated |
| **Explainability** | Partial: checkpoints are hidden from default view but visible in advanced mode |

---

### 7. Scheduler Decisions

#### 7.1 Step Dispatch

| Aspect | Detail |
|--------|--------|
| **Owner** | Scheduler (subsystem RT-02) |
| **Inputs** | Pipeline order, current resource state, step dependencies |
| **Process** | Dispatches each step when its dependencies are met and resources are available |
| **Outputs** | Step dispatch events |
| **Informed by** | Resource Monitor state, pipeline dependency graph |
| **Decision rule** | Steps execute in pipeline order; no parallel execution in v1; dispatch only when Resource Monitor reports SUFFICIENT capacity |
| **Reversibility** | Irreversible (step dispatched) — but step itself may be reversible |
| **Explainability** | Minimal: dispatch is internal |

---

### 8. Execution Engine Decisions

#### 8.1 Checkpoint Trigger

| Aspect | Detail |
|--------|--------|
| **Owner** | Execution Engine (subsystem RT-04) |
| **Inputs** | Step completion signal, timer, memory pressure signal |
| **Process** | On step completion → checkpoint automatically; on memory pressure → intermediate checkpoint if possible |
| **Outputs** | Checkpoint command to Checkpoint System |
| **Informed by** | Step boundaries, memory monitor, scheduler signals |
| **Decision rule** | Always checkpoint at step boundaries; forced checkpoint when ResourceObserver reports CRITICAL memory pressure (if time allows) |
| **Reversibility** | Self-documenting (checkpoint is a point of reversal) |
| **Explainability** | Minimal: checkpoint events are shown in advanced state inspector |

#### 8.2 Degradation Activation

| Aspect | Detail |
|--------|--------|
| **Owner** | Execution Engine (subsystem RT-04) |
| **Inputs** | Resource pressure events (from Resource Observer) |
| **Process** | Degradation level increases as resource pressure persists |
| **Outputs** | Degradation: precision reduction, batch size reduction, feature subset reduction, algorithm simplification |
| **Informed by** | Resource Monitor state, degradation thresholds, pipeline step type |
| **Decision rule** | Degradation levels are hierarchical: precision → batch size → features → algorithm; each level activates only if previous level insufficient; degradation NEVER changes strategy without user approval |
| **Reversibility** | Reversible — degradation levels can decrease if pressure subsides |
| **Explainability** | Full: every degradation level change includes explanation |

#### 8.3 Pause/Resume

| Aspect | Detail |
|--------|--------|
| **Owner** | Execution Engine (subsystem RT-04) |
| **Inputs** | User command (pause/resume), failure signal |
| **Process** | Pause: complete current operation → save state → enter PAUSED; Resume: load state → verify → enter RUNNING |
| **Outputs** | State transition (PAUSED or RUNNING) |
| **Informed by** | User input, pipeline state, checkpoint availability |
| **Decision rule** | Pause completes current atomic operation (e.g., current tree in Random Forest) before stopping; Resume always restores from latest checkpoint |
| **Reversibility** | N/A (pause/resume are state transitions) |
| **Explainability** | Partial: pause/resume events are shown in runtime log |

#### 8.4 Retry Decision

| Aspect | Detail |
|--------|--------|
| **Owner** | Execution Engine (subsystem RT-04) |
| **Inputs** | Failure signal, failure type, retry count |
| **Process** | On failure: if retry count < max retries and failure is transient → retry; otherwise → fail |
| **Outputs** | Retry command or Failure event |
| **Informed by** | Failure type classification, retry history |
| **Decision rule** | Max 3 retries; only transient failures (timeout, OOM, race condition) are retried; semantic failures (NaN, dimension mismatch) go to Recovery Manager |
| **Reversibility** | N/A |
| **Explainability** | Minimal: retries are logged |

---

### 9. Recovery Manager Decisions

#### 9.1 Recoverability Assessment

| Aspect | Detail |
|--------|--------|
| **Owner** | Recovery Manager (subsystem RT-06) |
| **Inputs** | Failure type, checkpoint availability, failure context |
| **Process** | Evaluates whether recovery is feasible and which checkpoint to use |
| **Outputs** | Recovery decision: restore + corrective action, or abort |
| **Informed by** | Checkpoint index, failure type, resource state |
| **Decision rule** | Recovery is attempted if: (a) checkpoint exists AND (b) failure is recoverable (numerical, resource-related) AND (c) corrective action is known; otherwise → abort and notify user |
| **Reversibility** | Self-documenting (recovery restores prior state) |
| **Explainability** | Full: recovery actions include explanation of cause and fix |

#### 9.2 Corrective Action Selection

| Aspect | Detail |
|--------|--------|
| **Owner** | Recovery Manager (subsystem RT-06) |
| **Inputs** | Failure type, pipeline step context |
| **Process** | Selects corrective action from pre-defined catalog |
| **Outputs** | Corrective action (e.g., gradient clipping, precision reduction, feature subset reduction) |
| **Informed by** | Failure type → corrective action mapping, current resource state |
| **Decision rule** | Each failure type maps to exactly one corrective action; if corrective action fails after 1 retry, recovery is abandoned |
| **Reversibility** | Reversible — corrective actions can be undone by further recovery |
| **Explainability** | Full: corrective action is explained to user |

---

### 10. Visualization Manager Decisions

#### 10.1 Chart Type Selection

| Aspect | Detail |
|--------|--------|
| **Owner** | Visualization Manager (subsystem RT-08) |
| **Inputs** | Data characteristics (numeric, categorical, temporal), pipeline step type, user preferences |
| **Process** | Maps data type + step type to chart type |
| **Outputs** | Chart type for each visualization slot |
| **Informed by** | Chart type mapping rules, user preference history |
| **Decision rule** | Numeric features → histogram/scatter; categorical → bar chart; correlation → heatmap; classification → confusion matrix; regression → residual plot |
| **Reversibility** | Reversible — user can change chart type |
| **Explainability** | Self-documenting: chart axis labels and titles describe content |

---

### 11. Workspace Manager Decisions

#### 11.1 Workspace Save

| Aspect | Detail |
|--------|--------|
| **Owner** | Workspace Manager (subsystem UL-07) |
| **Inputs** | Workspace state, user action (close), timer, phase transitions |
| **Process** | Serializes workspace state to persistent storage |
| **Outputs** | Workspace state file |
| **Informed by** | Current workspace snapshot |
| **Decision rule** | Auto-save on: phase transition, checkpoint creation, user close, timer (every 5 minutes of inactivity); always save before destructive actions |
| **Reversibility** | N/A (save is always beneficial) |
| **Explainability** | Minimal: save indicator in UI |

---

### 12. Cross-Cutting Decision Constraints

| Constraint | Affected Decisions | Rationale |
|------------|-------------------|-----------|
| **No strategy change without user approval** | KE recommendation, EE degradation | User autonomy |
| **No data modification without user awareness** | Pipeline Planner preprocessing | Transparency |
| **Checkpoint before any irreversible action** | EE checkpoint trigger, Scheduler dispatch | Recovery |
| **Explanations must precede user decision prompts** | KE explanation, Workspace Manager view selection | Informed consent |
| **Degradation never changes strategy** | EE degradation activation | User intent preservation |
| **Recovery must be explainable** | Recovery Manager all decisions | Trust |
| **KE is sole source of strategy decisions** | All other subsystems | Architectural boundary |

---

### 13. Decision Traceability

Every decision in ALR produces:
1. **Input state snapshot** (what was known before the decision)
2. **Decision rule** (which rule was applied)
3. **Output** (what changed)
4. **Explanation** (why the decision was made)

These are stored in the State Repository under the decision-maker's state category and are available for the Educational Exp. Integrator to compile into the session report.

### 14. Relationship with SAS Documents

| Document | Relationship |
|----------|-------------|
| STATE_FLOW.md | Every decision transition changes state; decisions are state writers |
| INFORMATION_FLOW.md | Decisions consume information flows and produce new information |
| EVENT_MODEL.md | Decisions publish events (e.g., StrategyRecommended, PipelineReady) |
| SUBSYSTEM_INTERACTION.md | Each decision maps to a subsystem's decision responsibility |
