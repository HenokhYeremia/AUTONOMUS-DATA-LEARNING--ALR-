# ENGINE SPECIFICATION
## Autonomous Learning Runtime for Data Science & Artificial Intelligence

---

### 1. Purpose

This document specifies the conceptual architecture of the ALR Engine — the core logical unit that encapsulates the Runtime Layer and its interactions with the Knowledge Layer and Hardware Layer. The Engine is what transforms a user goal into executed computation.

### 2. Scope

This document covers the Engine's high-level specification: its responsibilities, lifecycle, inputs, outputs, and quality attributes. Detailed subsystem specifications are in their respective documents (EXECUTION_ENGINE.md, AUTONOMOUS_RUNTIME.md, KNOWLEDGE_ENGINE.md).

---

### 3. Engine Concept

The Engine is not a single component. It is the integrated system formed by the Runtime Layer subsystems operating under the governance of the universal OEDEO lifecycle. The Engine is what "runs" when a user activates a goal.

The Engine has three distinct modes:

| Mode | Description | When Active |
|------|-------------|-------------|
| **Planning Mode** | Goal is analyzed, dataset is profiled, strategies are generated | Before execution begins |
| **Execution Mode** | Pipeline steps are executed, state evolves, visualizations update | During execution |
| **Reflection Mode** | Results are analyzed, explanations are generated, alternatives are explored | After execution |

These modes are not strictly sequential. The Engine may cycle between modes when adaptive behavior is triggered or when the user requests strategy changes mid-execution.

---

### 4. Engine Inputs and Outputs

#### 4.1 Inputs

| Input | Source | Format |
|-------|--------|--------|
| User Goal | Goal Interface | Formal goal structure |
| Dataset | File System | Raw data file |
| Hardware Profile | Hardware Profiler | Capability model |
| Knowledge Base | Bundled runtime | Rule set, heuristics, scorers |
| User Preferences | Workspace | Preference vectors, history |
| Checkpoint (optional) | Checkpoint System | Previously persisted state |

#### 4.2 Outputs

| Output | Destination | Format |
|--------|-------------|--------|
| Execution Results | User, Workspace | Structured results |
| Explanation Chains | Explanation Renderer | Hierarchical explanations |
| Living Charts | Visualization Manager | Renderable visualization state |
| State Updates | State Repository | Versioned state diffs |
| Checkpoints | Checkpoint System | Persisted state snapshots |
| Session Summary | Report Generator | Learning artifact |

---

### 5. Engine Lifecycle

#### 5.1 Initialization Phase

1. Hardware Profiler detects and reports system configuration
2. Capability Model is initialized with hardware data
3. Knowledge Base is loaded and validated
4. Workspace State is restored from persistence (if any)
5. Engine enters Planning Mode, ready for user goal

#### 5.2 Planning Phase

1. User provides a goal through the Goal Interface
2. Dataset Discovery locates and categorizes the dataset
3. Profiler computes the dataset profile
4. Knowledge Engine generates ranked strategy recommendations
5. User reviews recommendations, selects or refines a strategy
6. Pipeline Planner decomposes the strategy into executable steps
7. Engine transitions to Execution Mode

#### 5.3 Execution Phase

1. Scheduler sequences pipeline steps within resource budgets
2. Execution Engine runs each step, preserving state at checkpoints
3. Memory Manager enforces memory constraints
4. Resource Observer monitors utilization and triggers adaptation if needed
5. Visualization Manager renders progressive visualizations from state
6. Explanation Generator produces real-time explanations
7. User may pause, inspect, modify parameters, and resume
8. On completion or user stop, Engine transitions to Reflection Mode

#### 5.4 Reflection Phase

1. Final results are compiled and presented
2. Comprehensive explanations are generated for the complete pipeline
3. Alternative strategies are offered for comparison
4. User may export the session summary
5. User may start a new goal or modify the existing goal
6. Engine returns to Planning Mode for the next cycle

---

### 6. Quality Attributes

#### 6.1 Determinism

Given identical inputs (dataset, goal, hardware profile, knowledge base version), the Engine must produce identical execution paths and results. This is achieved through:

- Seeded random number generators
- Deterministic rule evaluation order
- Fixed scoring and ranking functions
- Logged decision inputs for reproducibility

#### 6.2 Resource Awareness

The Engine never exceeds its allocated execution envelope. Resource budgets are:

- **Hard:** Cannot be exceeded (memory limit, disk quota)
- **Soft:** Can be negotiated (time limit, iteration count)
- **Adaptive:** Updated in real-time (current CPU load, memory pressure)

#### 6.3 State Integrity

The Engine guarantees:

- Checkpoints are atomic (all or nothing)
- State transitions are logged and versioned
- Recovery from failure restores the last valid checkpoint
- No partial state is presented to the user

#### 6.4 Responsiveness

The Engine must remain responsive during execution:

- User can pause execution at any checkpoint
- User can inspect current state without blocking execution
- Progressive visualizations update without frame drops
- Goal modifications can be submitted at any time

---

### 7. Engine Boundaries

#### 7.1 What the Engine Does

- Interprets user goals into executable strategies
- Manages the full lifecycle of computational pipelines
- Maintains system state with integrity guarantees
- Adapts execution to resource constraints
- Generates explanations and visualizations
- Supports checkpoint, inspect, and resume workflows

#### 7.2 What the Engine Does NOT Do

- Does not implement machine learning algorithms from scratch
- Does not manage user authentication or multi-tenancy
- Does not provide real-time inference serving
- Does not communicate with external AI services (except optional LLM plugins)
- Does not modify user data in-place (works on copies)
- Does not make non-deterministic decisions

---

### 8. Engine Variations

The Engine specification supports multiple conceptual variations:

| Variation | Description | Use Case |
|-----------|-------------|----------|
| Full Engine | Complete pipeline from goal to reflection | Standard learning sessions |
| Evaluation Engine | Knowledge Engine only, no execution | Browsing recommendations without running |
| Execution-Only Engine | Run a predefined pipeline from checkpoint | Resuming interrupted work |
| Minimal Engine | Sampling + simple models only | Very limited hardware |

These are not separate builds but operational modes determined by the execution envelope and user intent.

---

### 9. Relationship with Other Documents

| Document | Relationship |
|----------|-------------|
| ARCHITECTURE.md | Engine is the integrated runtime layer described there |
| AUTONOMOUS_RUNTIME.md | Engine subsystems follow the OEDEO lifecycle |
| EXECUTION_ENGINE.md | Detailed specification of execution mode internals |
| KNOWLEDGE_ENGINE.md | Detailed specification of planning mode internals |
| CORE_PHILOSOPHY.md | Engine behavior is governed by the five philosophical pillars |
| REFINEMENT_01_PIPELINE_BOUNDARY.md | Pipeline responsibility matrix and interface contracts between Knowledge Engine, Pipeline Planner, and Execution Engine |

### 10. Future Considerations

- The Engine may support multiple concurrent goals in future versions
- Distributed execution across multiple machines could extend the execution envelope
- The separation between planning, execution, and reflection modes may become more fluid with adaptive learning pathways
- Engine behavior profiles could be tuned for different user levels (beginner, intermediate, advanced)

---

### 11. Pipeline Responsibility Matrix

This section resolves the Knowledge Engine ↔ Pipeline Planner ↔ Execution Engine boundary by providing an explicit responsibility matrix and interface contracts. For the full refinement specification, see REFINEMENT_01_PIPELINE_BOUNDARY.md.

#### 11.1 Responsibility Matrix (Who Decides What)

| Concern | Owner | Decides | Input | Output |
|---------|-------|---------|-------|--------|
| **WHAT to do** | Knowledge Engine | Which algorithm family, preprocessing steps, evaluation protocol | Dataset profile + User goal | Strategy = {task_type, algorithm_family, preprocessing_suggestions, evaluation_protocol, priority_weights} |
| **WHETHER it's feasible** | Knowledge Engine (via Capability Model) | Whether strategy fits within execution envelope | Strategy + Capability Model | Feasibility score + constraint warnings |
| **HOW to structure it** | Pipeline Planner | Step decomposition, ordering, dependency graph | Strategy + Resource Budgets | Pipeline = [{step_id, operation, parameters, dependencies, resource_estimate}] |
| **WHEN to run each step** | Scheduler | Execution order, parallelization, resource timing | Pipeline + Capability Model (real-time) | Dispatch schedule |
| **WHERE computation happens** | Execution Engine (via Hardware Abstraction) | CPU/GPU/memory allocation | Step + Resource Contract | Execution allocation |
| **WHY this strategy** | Knowledge Engine (Explanation Generator) | Rule trace, score dimensions, rationale | Activated rules + Score vectors | Explanation Chain (pre-execution) |
| **WHY this result** | Runtime Explanation Generator | State changes, metric delta, comparison to expectations | Execution State + Checkpoints | Runtime Explanation (post-execution) |

#### 11.2 Interface Contract: Knowledge Engine → Pipeline Planner

The Knowledge Engine outputs a **Strategy** (abstract plan). The Pipeline Planner consumes strategies and produces **Pipelines** (concrete step sequences).

**Strategy structure (conceptual):**
```
Strategy:
  task_type: classification | regression | clustering | time_series | dimensionality_reduction
  algorithm_family: tree | linear | ensemble | neural | nearest_neighbors | probabilistic
  preprocessing_steps:
    - imputation: {method: mean|median|mode|model}
    - scaling: {method: standard|minmax|robust}
    - encoding: {method: onehot|label|target}
    - feature_selection: {method: variance|correlation|model_based}
  evaluation_protocol:
    - method: holdout|cross_validation|bootstrap
    - primary_metric: accuracy|f1|rmse|silhouette|...
    - secondary_metrics: [...]
  priority_weights:
    interpretability: float (0-1)
    performance: float (0-1)
    resource_efficiency: float (0-1)
    educational_value: float (0-1)
  feasibility_warnings: [string]
```

#### 11.3 Interface Contract: Pipeline Planner → Execution Engine

**Pipeline structure (conceptual):**
```
Pipeline:
  steps:
    - step_id: string
      operation: string
      parameters: {key: value}
      dependencies: [step_id]
      resource_estimate: {memory_mb: int, time_s: int, compute_cores: int}
```

#### 11.4 Decision Ownership Summary

| Decision | Owner | Time | Rationale |
|----------|-------|------|-----------|
| Algorithm selection | Knowledge Engine | Planning Phase | Requires domain knowledge and rule evaluation |
| Parameter ranges | Knowledge Engine (defaults) + User (overrides) | Planning Phase | Safe defaults proposed; user can refine |
| Exact parameters | Pipeline Planner (within KE-suggested ranges) | Planning Phase | Resource-aware tuning within bounds |
| Step ordering | Pipeline Planner | Planning Phase | Determined by data dependencies |
| Parallelization | Scheduler | Execution Phase | Dynamic based on resource availability |
| Adaptation (degradation) | Execution Engine | Execution Phase | Real-time response to resource pressure |
| Retry/recovery strategy | Recovery Manager | Execution Phase | Determined by failure type |

#### 11.5 Layer Compliance

- **Knowledge Engine** produces abstract strategies (WHAT), not executable pipelines
- **Pipeline Planner** transforms strategies into concrete pipelines (HOW structured)
- **Execution Engine** executes pipelines (WHEN + WHERE), not concerned with strategy correctness
