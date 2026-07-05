# REFINEMENT 01: Pipeline Planner Boundary Resolution
## Resolving Knowledge Engine ↔ Pipeline Planner ↔ Execution Engine Responsibilities

---

### 1. Purpose

This document resolves the architectural ambiguity identified in the Architecture Audit (Critical Issue C1) regarding the boundary between the Knowledge Engine, Pipeline Planner, and Execution Engine. It establishes an explicit responsibility matrix and interface contract.

### 2. Scope

This refinement updates ENGINE_SPEC.md, ARCHITECTURE.md, and KNOWLEDGE_ENGINE.md to reflect the clarified boundaries.

---

### 3. Responsibility Matrix (Who Decides What)

| Concern | Owner | Decides | Input | Output |
|---------|-------|---------|-------|--------|
| **WHAT to do** | Knowledge Engine | Which algorithm family, preprocessing steps, evaluation protocol | Dataset profile + User goal | Strategy = {task_type, algorithm_family, preprocessing_suggestions, evaluation_protocol, priority_weights} |
| **WHETHER it's feasible** | Knowledge Engine (via Capability Model) | Whether strategy fits within execution envelope | Strategy + Capability Model | Feasibility score + constraint warnings |
| **HOW to structure it** | Pipeline Planner | Step decomposition, ordering, dependency graph | Strategy + Resource Budgets | Pipeline = [{step_id, operation, parameters, dependencies, resource_estimate}] |
| **WHEN to run each step** | Scheduler | Execution order, parallelization, resource timing | Pipeline + Capability Model (real-time) | Dispatch schedule |
| **WHERE computation happens** | Execution Engine (via Hardware Abstraction) | CPU/GPU/memory allocation | Step + Resource Contract | Execution allocation |
| **WHY this strategy** | Knowledge Engine (Explanation Generator) | Rule trace, score dimensions, rationale | Activated rules + Score vectors | Explanation Chain (pre-execution) |
| **WHY this result** | Runtime Explanation Generator | State changes, metric delta, comparison to expectations | Execution State + Checkpoints | Runtime Explanation (post-execution) |

---

### 4. Interface Contract: Knowledge Engine → Pipeline Planner

```
┌────────────────────┐         Strategy         ┌────────────────────┐
│  Knowledge Engine  │ ───────────────────────→ │  Pipeline Planner  │
│                    │   {task_type,            │                    │
│  - Profiling       │    algorithm_family,     │  - Step Decomp.    │
│  - Rule Eval       │    preprocessing_steps,  │  - Dependency Map  │
│  - Scoring         │    evaluation_protocol,  │  - Resource Est.   │
│  - Ranking         │    priority_weights,     │                    │
│  - Explanation     │    feasibility_warnings} │                    │
└────────────────────┘                          └────────────────────┘
```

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

---

### 5. Interface Contract: Pipeline Planner → Execution Engine

```
┌────────────────────┐         Pipeline         ┌────────────────────┐
│  Pipeline Planner  │ ───────────────────────→ │  Execution Engine  │
│                    │   [{step_id,             │                    │
│  - Step Decomp.    │     operation,           │  - State Machine   │
│  - Dependency Map  │     parameters,          │  - Step Execution  │
│  - Resource Est.   │     dependencies,        │  - Checkpointing   │
│                    │     resource_estimate}]  │  - Adaptation      │
└────────────────────┘                          └────────────────────┘
```

**Pipeline structure (conceptual):**

```
Pipeline:
  steps:
    - step_id: "impute_001"
      operation: "impute_missing_values"
      parameters: {method: "mean", columns: ["age", "income"]}
      dependencies: []
      resource_estimate: {memory_mb: 50, time_s: 2}
    
    - step_id: "scale_002"
      operation: "standard_scaler"
      parameters: {columns: ["age", "income", "education_years"]}
      dependencies: ["impute_001"]
      resource_estimate: {memory_mb: 30, time_s: 1}
    
    - step_id: "train_003"
      operation: "train_random_forest"
      parameters: {n_estimators: 100, max_depth: 10, random_state: 42}
      dependencies: ["scale_002"]
      resource_estimate: {memory_mb: 200, time_s: 30, compute_cores: 2}
```

---

### 6. Decision Ownership Summary

| Decision | Owner | Time | Rationale |
|----------|-------|------|-----------|
| Algorithm selection | Knowledge Engine | Planning Phase | Requires domain knowledge and rule evaluation |
| Parameter ranges | Knowledge Engine (defaults) + User (overrides) | Planning Phase | Safe defaults proposed; user can refine |
| Exact parameters | Pipeline Planner (within KE-suggested ranges) | Planning Phase | Resource-aware tuning within bounds |
| Step ordering | Pipeline Planner | Planning Phase | Determined by data dependencies |
| Parallelization | Scheduler | Execution Phase | Dynamic based on resource availability |
| Adaptation (degradation) | Execution Engine | Execution Phase | Real-time response to resource pressure |
| Retry/recovery strategy | Recovery Manager | Execution Phase | Determined by failure type |

---

### 7. Layer Compliance

This resolution maintains layer independence:
- **Knowledge Engine** produces abstract strategies (WHAT), not executable pipelines
- **Pipeline Planner** transforms strategies into concrete pipelines (HOW structured)
- **Execution Engine** executes pipelines (WHEN + WHERE), not concerned with strategy correctness

---

### 8. Updates Required

| Document | Change |
|----------|--------|
| ENGINE_SPEC.md | Add section "5.5 Pipeline Responsibility Matrix" incorporating this refinement |
| ARCHITECTURE.md | Update section 4.3 (Pipeline Planner responsibility) to reference this matrix |
| KNOWLEDGE_ENGINE.md | Update section 4.4 (Ranking output) to clarify that KE outputs strategies, not pipelines |
