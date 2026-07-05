# SYSTEM ARCHITECTURE
## Autonomous Learning Runtime for Data Science & Artificial Intelligence

---

### 1. Purpose

This document describes the top-level architecture of the Autonomous Learning Runtime (ALR). It defines the major subsystems, their responsibilities, and the information flows between them. This is the central reference from which all other architectural documents derive their context.

### 2. Scope

This document covers the conceptual architecture only. Subsystem internals are specified in their respective documents. Implementation details, technology choices, and deployment concerns are outside scope.

---

### 3. Architectural Overview

ALR is organized as a collection of autonomous subsystems that communicate through well-defined information flows. There is no central orchestrator. Each subsystem governs its own domain through the universal Observe-Evaluate-Decide-Execute-Observe (OEDEO) lifecycle.

The architecture can be understood through three conceptual layers:

```
┌─────────────────────────────────────────────────────────┐
│                    USER LAYER                            │
│  Workspace · Goal Definition · Visualization · Reports  │
├─────────────────────────────────────────────────────────┤
│                  KNOWLEDGE LAYER                         │
│  Knowledge Engine · Dataset Discovery · Profiling ·     │
│  Rule Evaluation · Scoring · Ranking · Explanation      │
├─────────────────────────────────────────────────────────┤
│                  RUNTIME LAYER                           │
│  Execution Engine · Pipeline Planner · Memory Manager   │
│  Scheduler · Recovery Manager · Resource Observer       │
│  Visualization Manager · Checkpoint System              │
├─────────────────────────────────────────────────────────┤
│                  HARDWARE LAYER                          │
│  Hardware Profiler · Capability Model · GPU Abstraction │
│  I/O Scheduler · Memory Monitor                         │
└─────────────────────────────────────────────────────────┘
```

**Key architectural properties:**

- **Loose coupling:** Subsystems interact through state changes and events, not direct calls
- **Autonomous governance:** Each subsystem manages its own lifecycle
- **State centrality:** State is the primary communication mechanism
- **Deterministic interfaces:** All subsystem inputs and outputs are deterministic
- **Resource awareness:** Every subsystem operates within resource budgets derived from hardware capability

---

### 4. Subsystem Catalog

### 4.1 Hardware Layer

| Subsystem | Responsibility |
|-----------|---------------|
| Hardware Profiler | Detects and reports physical hardware configuration at startup |
| Capability Model | Maintains interpreted, dynamic view of available computational capacity; cross-layer service |
| CPU Monitor | Tracks CPU utilization, core frequency, thermal state in real-time |
| Memory Monitor | Tracks RAM and VRAM utilization in real-time; reports to State Repository |
| GPU Abstraction | Provides unified interface for GPU detection, capability querying, and fallback status |
| Storage Monitor | Monitors disk space, I/O throughput, storage type (SSD/HDD/NVMe) |
| I/O Scheduler | Coordinates disk I/O to prevent contention; schedules operations within budget |

**Key design:** All hardware monitors write to the State Repository. The Capability Model reads from the State Repository and publishes interpreted resource budgets. Consumers read from the Capability Model, never directly from monitors. See REFINEMENT_04_HARDWARE_LAYER.md for full specification.

#### 4.2 Knowledge Layer

| Subsystem | Responsibility |
|-----------|---------------|
| Knowledge Engine | Generates deterministic recommendations through profiling, rule evaluation, scoring, and ranking |
| Dataset Discovery | Scans and categorizes datasets by type, structure, and task suitability |
| Profiler | Computes dataset profiles including statistics, distributions, and metadata |
| Rule Engine | Evaluates knowledge rules against dataset profiles and goals |
| Scorer | Computes multi-dimensional score vectors for candidate strategies |
| Ranker | Orders strategies by composite score and user preferences |
| Knowledge Explanation Generator | Produces hierarchical explanation chains for every recommendation |

The Knowledge Layer operates independently of the Runtime Layer during Planning Mode. Recommendations are generated before execution begins. During and after execution, the Knowledge Engine may receive user-mediated feedback through the User Layer (not directly from the Runtime Layer). This preserves layer independence while enabling personalization. See REFINEMENT_03_FEEDBACK_ARCHITECTURE.md for the complete feedback routing specification.

#### 4.3 Runtime Layer

| Subsystem | Responsibility |
|-----------|---------------|
| Execution Engine | Manages state-driven execution of pipeline strategies |
| Runtime Explanation Generator | Produces real-time explanations of execution behavior, adaptation decisions, and step completion |
| Pipeline Planner | Decomposes user goals into executable pipeline steps |
| Memory Manager | Allocates and deallocates memory within resource budgets |
| Scheduler | Sequences pipeline steps respecting dependencies and resource constraints |
| Recovery Manager | Detects failures, assesses state integrity, and initiates recovery |
| Resource Observer | Continuously monitors resource consumption during execution |
| Visualization Manager | Manages living chart lifecycles, progressive rendering, and chart narrative generation |
| Checkpoint System | Captures, persists, and restores execution state |

The Runtime Layer is where strategies become computations. It is responsible for adaptive execution, fault recovery, and state preservation.

### 4.4 User Layer

| Subsystem | Responsibility |
|-----------|---------------|
| Workspace Manager | Maintains the user's workspace state, session lifecycle, history, error rendering, and navigation |
| Goal Interface | Transforms user intent into formal goal structures; provides templates and validation |
| Knowledge Explanation Renderer | Presents pre-execution strategy explanations (from Knowledge Explanation Generator) |
| Runtime Explanation Renderer | Presents real-time execution explanations (from Runtime Explanation Generator) |
| Visualization Renderer | Renders living charts, manages user interactions, displays chart narratives |
| Report Generator | Produces session summaries, learning artifacts, and export functionality |
| Onboarding Manager | Guides new users through welcome tour, sample dataset, progressive tips, and Explain Mode |
| User Preferences Manager | Manages display, learning, runtime, accessibility, and privacy preferences |

See REFINEMENT_06_UX_OWNERSHIP.md for complete UX-to-subsystem mapping.

---

### 5. Information Flows

#### 5.1 Primary Flow: Dataset to Learning Outcome

```
Dataset → [Dataset Discovery] → Dataset Profile
Dataset Profile → [Knowledge Engine] → Recommended Strategy
User Goal + Recommended Strategy → [Pipeline Planner] → Executable Pipeline
Executable Pipeline → [Execution Engine] → Results + State Updates
Execution State → [Visualization Manager] → Progressive Visualizations
Execution State + Knowledge → [Explanation Generator] → Learning Explanations
```

#### 5.2 Feedback Flow: Execution to Knowledge

```
Execution Engine → (intermediate results) → Knowledge Engine
Knowledge Engine → (refined recommendations) → Execution Engine
```

This feedback loop enables the Knowledge Engine to refine its recommendations based on observed execution behavior.

#### 5.3 Resource Flow: Hardware to Runtime

```
Hardware Profiler → Capability Model
Capability Model → (resource budgets) → Scheduler, Memory Manager, Execution Engine
Resource Observer → (utilization data) → Capability Model
Capability Model → (updated budgets) → Runtime Subsystems
```

This closed-loop resource management enables adaptive execution.

#### 5.4 Teaching Flow: Runtime to User

```
Execution State → Explanation Generator → Explanation Chain
Explanation Chain → Explanation Renderer → User
Execution State → Visualization Manager → Living Charts
Living Charts → Visualization Renderer → User
```

The teaching flow is a pipeline from computational state to human understanding.

---

### 6. Subsystem Communication Model

ALR subsystems communicate through three indirect mechanisms. No direct subsystem-to-subsystem calls are permitted.

| Mechanism | Purpose | Analogy |
|-----------|---------|---------|
| **State Repository** | Persistent, versioned state storage for all non-ephemeral state | Shared database |
| **Event Bus** | Publish-subscribe channel for lifecycle event notifications | Message queue |
| **Observation** | Subsystems read and react to state changes at their own cycle frequency | Reactive streams |

**Rules:**
- One primary writer per state category (prevents write conflicts)
- Any subsystem can read any category (enables autonomous observation)
- State is append-only; updates create new versions (enables audit trail)
- Events carry identifiers only; actual data is in State Repository (decouples notification from data)
- Subsystems must not produce side effects from events without consulting State Repository (ensures consistency)

**Read/Write Responsibility:** See REFINEMENT_05_RUNTIME_COMMUNICATION.md for the complete read/write responsibility matrix covering all 24 subsystems.

**Why indirect communication?**
- Enables independent subsystem evolution
- Supports subsystem testing in isolation
- Allows hot-swapping subsystem implementations
- Prevents cascading failures
- Maintains the autonomous runtime principle

---

### 7. System Boundaries

#### 7.1 Internal Boundaries

| Boundary | Separates | Enforcement |
|----------|-----------|-------------|
| Hardware-Knowledge | Raw capability data vs. interpreted profile | Hardware layer outputs only to Capability Model |
| Knowledge-Runtime | Strategy design vs. strategy execution | Knowledge Engine produces strategies; Execution Engine consumes them |
| Runtime-User | Computational state vs. user interface | Renderers transform internal state to user-facing representations |

#### 7.2 External Boundaries

| Boundary | Interaction |
|----------|-------------|
| File System | Dataset Discovery reads datasets; Checkpoint System writes state |
| LLM Plugin | Optional; Explanation Generator may send explanation chains for rewording |
| Package Manager | Knowledge Packs may be loaded from external sources |
| Export | Report Generator may produce artifacts for external consumption |

---

### 8. State Architecture

State in ALR has tiers:

| Tier | Scope | Persistence | Examples |
|------|-------|-------------|----------|
| Ephemeral | Single operation | Not persisted | Intermediate computation values |
| Session | Single user session | In-memory | Current pipeline state, active visualizations |
| Checkpoint | User-initiated snapshots | Persisted to disk | Execution context at decision points |
| Workspace | Cross-session | Persisted to disk | User preferences, goal history, knowledge pack selections |
| Knowledge Base | System-wide | Bundled with runtime | Rules, heuristics, scoring functions |

---

### 9. Design Decisions

**Decision 1: No Central Orchestrator**
Each subsystem manages its own lifecycle. This prevents single points of failure and supports the autonomous runtime concept. The cost is more complex coordination, but this is managed through the State Repository and Event Bus.

**Decision 2: State as Primary Artifact**
State is more important than code. The architecture prioritizes state capture, state inspection, and state restoration over execution speed. This is a deliberate trade-off favoring learning over performance.

**Decision 3: Knowledge Before Execution**
The Knowledge Engine generates recommendations before any execution begins. This ensures that execution is always goal-directed and explained in advance. The user never sees unexplained computation.

**Decision 4: Resource Contracts, Not Queries**
Subsystems declare their resource needs through contracts rather than querying system state. This prevents race conditions and supports deterministic scheduling.

**Decision 5: Explanation as a First-Class Output**
Explanations are not metadata attached to results. They are a parallel output stream from the Knowledge Engine and Execution Engine, equal in importance to numerical results.

---

### 10. Relationship with Other Documents

| Document | Relationship |
|----------|-------------|
| ENGINE_SPEC.md | Specifies the Runtime Layer in detail |
| AUTONOMOUS_RUNTIME.md | Specifies the OEDEO lifecycle that every subsystem follows |
| EXECUTION_ENGINE.md | Specifies the Execution Engine internals |
| KNOWLEDGE_ENGINE.md | Specifies the Knowledge Layer in detail |
| PROGRESSIVE_VISUALIZATION.md | Specifies the Visualization Manager and living chart concepts |
| UI_UX_GUIDE.md | Specifies the User Layer in detail |
| REFINEMENT_01_PIPELINE_BOUNDARY.md | Defines KE ↔ PP ↔ EE responsibility matrix |
| REFINEMENT_02_EXPLANATION_SYSTEM.md | Splits explanation into four components |
| REFINEMENT_03_FEEDBACK_ARCHITECTURE.md | Defines user-mediated feedback routing |
| REFINEMENT_04_HARDWARE_LAYER.md | Specifies complete hardware subsystem details |
| REFINEMENT_05_RUNTIME_COMMUNICATION.md | Defines communication mechanisms and rules |
| REFINEMENT_06_UX_OWNERSHIP.md | Maps UX concepts to architectural subsystems |
| ARCHITECTURAL_DECISIONS.md | Records key architectural decisions (ADRs) |
| QUALITY_ATTRIBUTES.md | Defines architectural quality requirements |
| EVOLUTION_STRATEGY.md | Documents extensibility and future-proofing |

### 11. Future Considerations

- As the system scales, the State Repository may need distribution across multiple stores
- The Event Bus could be extended with guaranteed delivery for critical lifecycle events
- New subsystems may be added without modifying existing ones, following the open-closed principle
- The boundary between Knowledge and Runtime layers may blur with the introduction of execution feedback loops
