# INFORMATION FLOW
## How Data Moves Through the System — Autonomous Learning Runtime Blueprint v1.0

---

### 1. Purpose

This document describes how information moves through the ALR system — from raw data to learning outcomes. It identifies what information moves, why it moves, who owns it at each stage, and what triggers state changes.

### 2. Scope

This document traces information along seven conceptual flows: Goal, Knowledge, Pipeline, Execution, Visualization, Learning, and Feedback. Each flow crosses multiple architectural layers.

---

### 3. Information Flow Architecture

```
  GOAL FLOW          KNOWLEDGE FLOW      PIPELINE FLOW       EXECUTION FLOW
(User → System)     (Data → Strategy)   (Strategy → Steps)  (Steps → Results)

User Intent         Raw Dataset         Strategy Object     Pipeline Step
    │                    │                    │                   │
    ▼                    ▼                    ▼                   ▼
Goal Structure      Dataset Profile     Pipeline Structure   Execution State
    │                    │                    │                   │
    ▼                    ▼                    ▼                   ▼
[Goal Interface]    [Knowledge Engine]  [Pipeline Planner]  [Execution Engine]
    │                    │                    │                   │
    └────────┬───────────┘                    │                   │
             │                                │                   │
             ▼                                ▼                   ▼
      Formal Goal                        Pipeline              Results/Metrics


  VISUALIZATION FLOW     LEARNING FLOW         FEEDBACK FLOW
(State → Charts)       (Results → Knowledge) (User → System)

Execution State        All Explanations       User Decisions
    │                    │                    │
    ▼                    ▼                    ▼
Chart States           Session Summary     User Action History
    │                    │                    │
    ▼                    ▼                    ▼
[Vis. Manager]       [Educational Integ.] [Workspace Manager]
    │                    │                    │
    ▼                    ▼                    ▼
Living Charts         Learning Artifact     KE User Model
```

---

### 4. Flow 1: Goal Flow

**Path:** User Intent → Goal Interface → Workspace Manager → State Repository → Knowledge Engine

| Step | Information | Owner | Format | Trigger |
|------|-------------|-------|--------|---------|
| 1.1 | User selects goal template | User | UI selection | User action |
| 1.2 | User specifies dataset path and target variable | Goal Interface | Form fields | User input |
| 1.3 | Goal structure is validated | Goal Interface | Structured object | Form submission |
| 1.4 | Validated goal is written to State Repository | Goal Interface | `Goal {dataset_path, task_type, target_variable, constraints, preferences}` | Validation pass |
| 1.5 | Goal is read by Knowledge Engine | Knowledge Engine | Same structure | Event `GoalDefined` |

**Ownership:** Goal Interface → State Repository (`current_goal`)
**Mutability:** Goal is immutable once written (user must create new goal to change)
**Persistence:** Stored in workspace state (cross-session)

#### 4.1 Goal Structure (Conceptual)

```
Goal {
  dataset_path: string           // Local file path
  task_type: enum                // classification | regression | clustering | time_series | exploration
  target_variable: string|null   // Column name (null for unsupervised)
  constraints: {
    max_execution_time_min: number
    max_memory_mb: number
    preferred_interpretability: enum  // high | medium | low
  }
  preferences: {
    explanation_depth: enum      // beginner | intermediate | advanced
    primary_concern: enum       // accuracy | speed | interpretability | learning
  }
}
```

---

### 5. Flow 2: Knowledge Flow

**Path:** Dataset (File) → Dataset Discovery → Profiler → Rule Engine → Scorer → Ranker → Explanation Generator → State Repository

| Step | Information | Owner | Format | Trigger |
|------|-------------|-------|--------|---------|
| 2.1 | Raw file metadata | Dataset Discovery | `{format, size, rows}` | Goal defined |
| 2.2 | Dataset statistics | Profiler | `DatasetProfile {columns, types, stats, missing, outliers, correlations}` | Dataset discovered |
| 2.3 | Activated rules | Rule Engine | `[{rule_id, weight, category}]` | Profile complete |
| 2.4 | Score vectors | Scorer | `{strategy_id: {appropriateness, interpretability, resource_efficiency, educational_value, performance, robustness}}` | Rules activated |
| 2.5 | Ranked strategies | Ranker | `{tier: strategy_id[]}` | Scores computed |
| 2.6 | Explanation chains | Knowledge Exp. Gen. | `{strategy_id: {summary, detail, technical}}` | Ranking complete |

**Ownership:** Knowledge Engine (via sub-components) → State Repository
**Mutability:** Read-only after generation (explanations are cached for session)
**Persistence:** Session-scoped (regenerated if goal changes)
**Key property:** Fully deterministic — same input always produces same knowledge output

---

### 6. Flow 3: Pipeline Flow

**Path:** Strategy (State Repository) → Pipeline Planner → Scheduler Step Queue → State Repository

| Step | Information | Owner | Format | Trigger |
|------|-------------|-------|--------|---------|
| 3.1 | Strategy object | Knowledge Engine | `Strategy {...}` | Strategy selected |
| 3.2 | Resource budgets | Capability Model | `{memory_mb, time_s, compute_cores}` | Continuous |
| 3.3 | Pipeline step list | Pipeline Planner | `Pipeline {steps: [{step_id, operation, params, deps, resources}]}` | Strategy received |
| 3.4 | Step dispatch order | Scheduler | `[{step_id, scheduled_time, assigned_resources}]` | Pipeline ready |

**Ownership:** Pipeline Planner (pipeline), Scheduler (dispatch status) → State Repository
**Mutability:** Pipeline may be re-planned if user modifies strategy mid-execution
**Persistence:** Session-scoped (part of execution context)

---

### 7. Flow 4: Execution Flow

**Path:** Step Dispatch → Execution Engine → Memory Manager → Resource Observer → Checkpoint System → State Repository

| Step | Information | Owner | Format | Trigger |
|------|-------------|-------|--------|---------|
| 4.1 | Step with resource contract | Scheduler (via Event) | `{step_id, operation, params, resource_budget}` | Step dispatched |
| 4.2 | Execution context | Execution Engine | `{active_params, intermediate_vars, rng_state, iteration_counter}` | Step started |
| 4.3 | Running statistics | Execution Engine | `{loss, accuracy, gradient_norm, elapsed_time}` | Updated per iteration |
| 4.4 | Resource utilization | Memory/CPU/GPU Monitors | `{ram_used, cpu_percent, vram_used}` | Continuous |
| 4.5 | Checkpoint snapshot | Checkpoint System | `{execution_context, statistics, optimizer_state, cache}` | Per checkpoint trigger |
| 4.6 | Step results | Execution Engine | `{step_id, status, metrics, artifacts}` | Step completed |

**Ownership:** Execution Engine (execution state), Monitors (metrics), Checkpoint System (checkpoints)
**Mutability:** Execution state is append-only; each update creates a new version
**Persistence:** Session + Checkpoint + Decision Log

---

### 8. Flow 5: Visualization Flow

**Path:** Execution State → Visualization Manager → Chart State → Chart Narrative Generator → State Repository → Visualization Renderer → User

| Step | Information | Owner | Format | Trigger |
|------|-------------|-------|--------|---------|
| 5.1 | Execution state delta | Execution Engine → State Repository | State diff | Per update |
| 5.2 | Chart data update | Visualization Manager | `{chart_id: {data, layout, style}}` | State change observed |
| 5.3 | Chart narrative | Chart Narrative Generator | `{chart_id, narrative_text}` | Chart data updated |
| 5.4 | Rendered chart + narrative | Visualization Renderer | UI rendering | State change event |

**Ownership:** Visualization Manager (chart state), Chart Narrative Generator (narratives)
**Mutability:** Chart state is append-only (enables time-travel and rewind)
**Persistence:** Session + Checkpoint (chart state preserved across pause/resume)

---

### 9. Flow 6: Learning Flow

**Path:** All Explanations + Execution Results → Educational Explanation Integrator → Report Generator → State Repository → User

| Step | Information | Owner | Format | Trigger |
|------|-------------|-------|--------|---------|
| 6.1 | Pre-execution explanations | Knowledge Exp. Gen. → State Repository | Hierarchical chains | Strategy ranked |
| 6.2 | Runtime explanations | Runtime Exp. Gen. → State Repository | Step-level rationales | Steps completed |
| 6.3 | Chart narratives | Chart Narrative Gen. → State Repository | Per-update annotations | Charts updated |
| 6.4 | Integrated session narrative | Educational Exp. Integrator | `SessionNarrative {timeline, decisions, outcomes}` | Pipeline completed |
| 6.5 | Session report | Report Generator | Stored artifact | User request / auto |

**Ownership:** Educational Exp. Integrator (integrated narrative), Report Generator (artifact)
**Mutability:** Learning artifacts are append-only; reports are exportable
**Persistence:** Session + Persistent (reports saved to workspace)

---

### 10. Flow 7: Feedback Flow

**Path:** User Action → Workspace Manager → State Repository → Knowledge Engine (Refinement Mode)

| Step | Information | Owner | Format | Trigger |
|------|-------------|-------|--------|---------|
| 7.1 | User accepts/rejects/modifies strategy | User → Knowledge Exp. Renderer | User action event | User decision |
| 7.2 | User decision recorded | Workspace Manager | `{goal_id, strategy_id, action, timestamp}` | Action received |
| 7.3 | Decision stored in user session | Workspace Manager → State Repository | User action history | — |
| 7.4 | Knowledge Engine observes decision | Knowledge Engine | Read from State Repository | Next OEDEO cycle |
| 7.5 | User model updated (local only) | Knowledge Engine | Confidence weights adjusted | Decision observed |

**Ownership:** Workspace Manager (history), Knowledge Engine (user model)
**Mutability:** Append-only history; mutable user model
**Persistence:** Workspace (cross-session history)
**Key rule:** Feedback never flows directly from Runtime Layer to Knowledge Layer

---

### 11. Flow Ownership Summary

| Flow | Primary Owner | Key State Category | Persistence |
|------|---------------|-------------------|-------------|
| Goal | Goal Interface | `current_goal` | Workspace |
| Knowledge | Knowledge Engine | `strategy`, `dataset_profile` | Session |
| Pipeline | Pipeline Planner | `pipeline` | Session |
| Execution | Execution Engine | `execution_state` | Session + Checkpoint |
| Visualization | Visualization Manager | `chart_states` | Session + Checkpoint |
| Learning | Educational Exp. Integrator | `session_narrative` | Session + Persistent |
| Feedback | Workspace Manager → KE | `user_action_history` | Workspace |

### 12. Information Flow Rules

| Rule | Rationale |
|------|-----------|
| Information flows forward by default (Goal → Knowledge → Pipeline → Execution → Visualization → Learning) | Linear progression enables clean state management |
| Feedback flows backward only through User Layer | Preserves layer independence |
| No information bypasses the State Repository | All communication is indirect |
| Information mutability decreases along the flow (earlier stages are more read-only) | Later stages can be checkpointed and restored; earlier stages are frozen after use |
| The Knowledge Engine is the only source of strategic information | Preserves determinism and the Knowledge Engine's authority |
| The Execution Engine is the only source of execution state | Prevents state conflicts |

### 13. Relationship with SAS Documents

| Document | Relationship |
|----------|-------------|
| ARCHITECTURE.md | Information flows connect the four architectural layers |
| ENGINE_SPEC.md | The three engine modes correspond to information flow phases |
| REFINEMENT_03_FEEDBACK_ARCHITECTURE.md | Feedback flow follows the user-mediated model |
| STATE_FLOW.md | Information flows cause state transitions |
