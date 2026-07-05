# REFINEMENT 02: Explanation System Resolution
## Resolving Explanation Generator Location Conflict

---

### 1. Purpose

This document resolves the architectural conflict identified in the Architecture Audit (Critical Issue C2) regarding the Explanation Generator. The audit found that a single Explanation Generator in the Knowledge Layer cannot serve both pre-execution explanations (Knowledge Layer) and real-time runtime explanations (Runtime Layer).

### 2. Resolution

We adopt the **Split Responsibility Model**: four distinct explanation components, each with clear ownership, lifecycle, and interaction patterns.

---

### 3. The Four Explanation Components

#### 3.1 Knowledge Explanation Generator (Knowledge Layer)

| Attribute | Description |
|-----------|-------------|
| **Ownership** | Knowledge Engine (Knowledge Layer) |
| **Purpose** | Explain WHY a strategy was recommended |
| **Input** | Activated rules, score vectors, ranking order, dataset profile |
| **Output** | Pre-execution Explanation Chain (hierarchical: summary → detailed → technical) |
| **Lifecycle** | Planning Phase only, before any execution begins |
| **Triggers** | Knowledge Engine completes ranking |
| **Format** | Template-based, deterministic (may be LLM-polished optionally) |
| **User Interaction** | Review, expand/collapse, compare alternatives |
| **When to use** | During Strategy Selection workspace state |

#### 3.2 Runtime Explanation Generator (Runtime Layer)

| Attribute | Description |
|-----------|-------------|
| **Ownership** | Execution Engine (Runtime Layer) |
| **Purpose** | Explain WHAT is happening during execution and WHY results look the way they do |
| **Input** | Execution state, running statistics, adaptation decisions, checkpoints |
| **Output** | Real-time execution explanations, step completion summaries, adaptation rationales |
| **Lifecycle** | Execution Phase, updated per step or per significant state change |
| **Triggers** | Step completion, adaptation event, checkpoint, metric update |
| **Format** | State-driven, template-based, reflects actual computation |
| **User Interaction** | Inspect during execution, pause and examine, compare with pre-execution expectation |
| **When to use** | During Execution workspace state |

#### 3.3 Chart Narrative Generator (Visualization Layer)

| Attribute | Description |
|-----------|-------------|
| **Ownership** | Visualization Manager (Runtime Layer) |
| **Purpose** | Explain what a living chart is revealing as it updates |
| **Input** | Chart state delta, dataset context, current pipeline step |
| **Output** | Auto-generated textual annotations paired with chart updates |
| **Lifecycle** | Execution Phase, triggered by chart state changes |
| **Triggers** | Chart data update, viewport change, user interaction (hover, click) |
| **Format** | Short, contextual, conversational annotations |
| **User Interaction** | Read alongside chart, request deeper explanation via "Explain" interaction |
| **When to use** | Whenever a living chart is visible |

#### 3.4 Educational Explanation Integrator (User Layer)

| Attribute | Description |
|-----------|-------------|
| **Ownership** | Workspace Manager (User Layer) |
| **Purpose** | Integrate all three lower-level explanation types into a cohesive learning narrative across the full session |
| **Input** | Knowledge explanations + Runtime explanations + Chart narratives + User session history |
| **Output** | Unified learning narrative: "First we chose X because Y, then we saw Z happen, which means..." |
| **Lifecycle** | Reflection Phase (comprehensive) + ongoing during execution (summary) |
| **Triggers** | Session completion, user request for summary, checkpoint comparison |
| **Format** | Structured session report with linked explanations |
| **User Interaction** | Browse, search, export, share |
| **When to use** | During Reflection workspace state |

---

### 4. Architecture Diagram (Conceptual)

```
KNOWLEDGE LAYER                     RUNTIME LAYER                      USER LAYER
┌──────────────────┐              ┌──────────────────┐              ┌──────────────────────┐
│ Knowledge Engine │              │ Execution Engine │              │  Educational Exp.    │
│  ├─ Profiling    │              │  ├─ State Machine│              │  Integrator          │
│  ├─ Rules        │              │  ├─ Adaptation   │              │                      │
│  ├─ Scoring      │              │  ├─ Checkpoint   │              │  - Session narrative │
│  └─ Ranking      │              │  └─ Recovery     │              │  - Cross-component   │
│       │          │              │       │          │              │    synthesis         │
│       ▼          │              │       ▼          │              │  - Learning summary  │
│ Knowledge Exp.   │              │ Runtime Exp.     │              └──────────────────────┘
│ Generator        │              │ Generator        │                       ▲
│  - WHY strategy  │              │  - WHAT/WHY now  │                       │
│  - Pre-execution │              │  - Post-hoc      │                       │
│  - Template-based│              │  - State-driven  │              ┌──────────────────────┐
└──────────────────┘              └──────────────────┘              │  Chart Narrative     │
                                           ▲                        │  Generator           │
                                           │                        │                      │
                                           │                        │  - What chart shows  │
                                           │                        │  - Per-update ann.   │
                                           │                        │  - Contextual        │
                                           │                        └──────────────────────┘
                                           │                                 ▲
                                           └─────────────────────────────────┘
                                                      (state feeds chart)
```

---

### 5. Interaction Rules

| Interaction | Description |
|-------------|-------------|
| Knowledge Exp. → User | Direct: User reviews recommendations and their rationale |
| Knowledge Exp. → Educational Integrator | Indirect via State Repository: pre-execution explanations stored for session summary |
| Runtime Exp. → User | Direct: Real-time explanations shown during execution |
| Runtime Exp. → Educational Integrator | Indirect via State Repository: execution logs stored for reflection |
| Runtime Exp. → Chart Narrative | Never: Chart narratives observe state directly, not through Runtime Exp. |
| Chart Narrative → User | Direct: Annotations rendered alongside charts |
| Educational Integrator → User | Direct: Session summary and reflection view |

---

### 6. Lifecycle Alignment

```
Planning Phase:
  Knowledge Exp. Generator creates explanations → User reviews → Strategy selected

Execution Phase (concurrent):
  Runtime Exp. Generator ← Execution state updates → User
  Chart Narrative Generator ← Chart state updates → User
  Educational Integrator ← (accumulating) → User (summary bar)

Reflection Phase:
  Educational Integrator ← reads all stored explanations → synthesizes → User reviews
```

---

### 7. Quality Attributes

| Component | Determinism | Real-time | Persistence |
|-----------|-------------|-----------|-------------|
| Knowledge Exp. Generator | ✅ Fully deterministic | Not required | Stored with strategy |
| Runtime Exp. Generator | ✅ Deterministic given state | ✅ <100ms latency | Stored with execution log |
| Chart Narrative Generator | ✅ Deterministic given chart state | ✅ <50ms latency | Stored with chart checkpoint |
| Educational Exp. Integrator | ✅ Deterministic given inputs | Not required | Stored as session artifact |

---

### 8. Updates Required

| Document | Change |
|----------|--------|
| ARCHITECTURE.md | Split Explanation Generator into the four components; update subsystem catalog (sections 4.2, 4.3, 4.4) |
| KNOWLEDGE_ENGINE.md | Rename Explanation Generator to "Knowledge Explanation Generator" (section 4.5) |
| EXECUTION_ENGINE.md | Add "Runtime Explanation Generator" as a sub-component (new section 10) |
| PROGRESSIVE_VISUALIZATION.md | Clarify that Chart Narrative Generator is a separate component, not the KE Explanation Generator (section 6.2) |
| UI_UX_GUIDE.md | Add Educational Explanation Integrator to User Layer responsibilities |
