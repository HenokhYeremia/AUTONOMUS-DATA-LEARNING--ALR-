# SYSTEM FLOW
## Complete Lifecycle — Autonomous Learning Runtime Blueprint v1.0

---

### 1. Purpose

This document describes the complete end-to-end lifecycle of an ALR session — from user goal to learning outcome. It covers the primary flow and all significant alternative paths: resume, recovery, failure, cancellation, and adaptation.

### 2. Scope

This document traces the lifecycle across all four architectural layers. It does NOT describe subsystem internals (see SUBSYSTEM_INTERACTION.md) or state transitions (see STATE_FLOW.md).

---

### 3. Primary Flow

```
GOAL DEFINITION
      ↓
DATASET DISCOVERY & PROFILING
      ↓
KNOWLEDGE ENGINE REASONING
      ↓
STRATEGY SELECTION (User Review)
      ↓
PIPELINE PLANNING
      ↓
SCHEDULING
      ↓
EXECUTION (with progressive visualization)
      ↓
EXPLANATION GENERATION (pre-execution + runtime)
      ↓
REFLECTION & COMPLETION
```

#### 3.1 Phase 1: Goal Definition

| Step | Description | Owner | Duration |
|------|-------------|-------|----------|
| 1.1 | User launches ALR; Workspace Manager restores previous session (if any) or creates new workspace | Workspace Manager | Startup |
| 1.2 | Goal Interface presents goal templates: "Classify data," "Predict values," "Find groups," "Analyze time series," "Explore data" | Goal Interface | < 1 min |
| 1.3 | User selects or customizes a goal; specifies dataset path (local file) and target variable (if supervised) | Goal Interface | < 2 min |
| 1.4 | Goal Interface validates the goal structure and writes to State Repository | Goal Interface | Instant |
| 1.5 | Workspace transitions to "Profiling" state | Workspace Manager | — |

**Alternative:** If no dataset is specified, ALR offers built-in sample datasets for exploration.

#### 3.2 Phase 2: Dataset Discovery & Profiling

| Step | Description | Owner | Duration |
|------|-------------|-------|----------|
| 2.1 | Dataset Discovery locates the file, reads metadata (size, format, row count) | Dataset Discovery | < 1s |
| 2.2 | File is copied into workspace working directory (original is never modified) | Workspace Manager | File-size dependent |
| 2.3 | Profiler analyzes the dataset: column types, statistics, missing values, outliers, correlations, distributions | Profiler | < 2s (1M rows) |
| 2.4 | Dataset Profile is written to State Repository | Profiler | — |
| 2.5 | Capability Model is consulted for the execution envelope (can this dataset fit in memory?) | Knowledge Engine (via Capability Model) | Instant |

**Alternative (dataset too large):** Profiler detects dataset exceeds memory budget → suggests sampling → user accepts → profile computed on sample.

#### 3.3 Phase 3: Knowledge Engine Reasoning

| Step | Description | Owner | Duration |
|------|-------------|-------|----------|
| 3.1 | Knowledge Engine reads Dataset Profile + User Goal from State Repository | Knowledge Engine | — |
| 3.2 | Rule Engine evaluates all rules matching the profile-goal pair | Rule Engine | < 500ms |
| 3.3 | Scorer computes multi-dimensional score vectors for candidate strategies | Scorer | < 200ms |
| 3.4 | Ranker orders strategies by composite score and tiers | Ranker | < 100ms |
| 3.5 | Knowledge Explanation Generator produces hierarchical explanation chains | Knowledge Explanation Generator | < 300ms |
| 3.6 | Ranked strategies + explanations are written to State Repository | Knowledge Engine | — |
| 3.7 | Event `StrategyRecommendationsReady` is published on Event Bus | Knowledge Engine | — |

**Key behavior:** This phase is fully deterministic. Same dataset + goal + profile = same recommendations every time.

#### 3.4 Phase 4: Strategy Selection

| Step | Description | Owner | Duration |
|------|-------------|-------|----------|
| 4.1 | Knowledge Explanation Renderer reads recommendations and explanations from State Repository | Knowledge Explanation Renderer | — |
| 4.2 | User is presented with ranked strategies: "Recommended," "Alternative," "Available" | Knowledge Explanation Renderer | Variable |
| 4.3 | User reviews explanations, compares strategies, selects one | User | 1-5 min |
| 4.4 | User may adjust parameters within safe ranges (sliders, toggles) | Goal Interface | — |
| 4.5 | Selected strategy is written to State Repository | Goal Interface | — |
| 4.6 | Event `StrategySelected` is published | Goal Interface | — |

**Alternative (no selection timeout):** If user does not select within configurable time, the top-ranked strategy is auto-selected with notification.

**Alternative (rejection):** If user rejects all strategies → KE offers refinement options → user adjusts goal → KE re-evaluates.

#### 3.5 Phase 5: Pipeline Planning

| Step | Description | Owner | Duration |
|------|-------------|-------|----------|
| 5.1 | Pipeline Planner reads selected strategy + Capability Model | Pipeline Planner | — |
| 5.2 | Strategy is decomposed into executable steps with dependency graph | Pipeline Planner | < 500ms |
| 5.3 | Resource estimates are computed per step (memory, time, compute) | Pipeline Planner | — |
| 5.4 | Pipeline structure is written to State Repository | Pipeline Planner | — |
| 5.5 | Event `PipelineGenerated` is published | Pipeline Planner | — |

#### 3.6 Phase 6: Scheduling

| Step | Description | Owner | Duration |
|------|-------------|-------|----------|
| 6.1 | Scheduler reads pipeline + Capability Model (current real-time state) | Scheduler | — |
| 6.2 | Steps are sequenced: dependencies first, parallel where safe | Scheduler | < 100ms |
| 6.3 | Resource budgets are assigned per step | Scheduler | — |
| 6.4 | First step is dispatched to Execution Engine | Scheduler | — |
| 6.5 | Event `StepDispatched` is published | Scheduler | — |

#### 3.7 Phase 7: Execution

| Step | Description | Owner | Duration |
|------|-------------|-------|----------|
| 7.1 | Execution Engine receives step + resource contract | Execution Engine | — |
| 7.2 | Execution Engine enters RUNNING state | Execution Engine | — |
| 7.3 | Step executes; Memory Manager enforces budget; Resource Observer monitors utilization | Execution Engine, Memory Manager, Resource Observer | Variable |
| 7.4 | Visualization Manager reads execution state, creates/updates living charts | Visualization Manager | Concurrent |
| 7.5 | Runtime Explanation Generator reads execution state, produces real-time explanations | Runtime Explanation Generator | Concurrent |
| 7.6 | Chart Narrative Generator reads chart state, produces per-update annotations | Chart Narrative Generator | Concurrent |
| 7.7 | On step completion: checkpoint is created (step boundary) | Checkpoint System | < 1s |
| 7.8 | Event `StepCompleted` is published → Scheduler dispatches next step | Scheduler | — |
| 7.9 | Repeat 7.1-7.8 for all steps | — | — |
| 7.10 | On final step completion: Event `PipelineCompleted` published | Execution Engine | — |

**Throughout Phase 7:** User can:
- Pause execution (at any checkpoint)
- Inspect intermediate state
- View living charts that grow progressively
- Read real-time explanations
- Request deeper explanations via "Explain" interaction

#### 3.8 Phase 8: Reflection & Completion

| Step | Description | Owner | Duration |
|------|-------------|-------|----------|
| 8.1 | Educational Explanation Integrator reads all stored explanations (knowledge + runtime + chart) | Educational Exp. Integrator | — |
| 8.2 | Comprehensive session summary is compiled | Report Generator | < 2s |
| 8.3 | Final results are presented to user with complete explanation chain | Knowledge Exp. Renderer + Runtime Exp. Renderer | — |
| 8.4 | User may compare with alternative strategies (from Phase 3 ranking) | Knowledge Exp. Renderer | Variable |
| 8.5 | User may export session report (PDF, summary) | Report Generator | — |
| 8.6 | User may start new goal or modify existing goal | Goal Interface | — |

---

### 4. Alternative Paths

#### 4.1 Resume from Checkpoint

```
User starts ALR → Workspace Manager detects existing workspace with checkpoints
→ Workspace Manager presents checkpoint list
→ User selects checkpoint to resume
→ Checkpoint System loads state
→ Execution Engine restores execution context
→ Scheduler determines next step from checkpoint position
→ Execution resumes from exact point of interruption
→ Visualizations and explanations are restored from checkpoint
```

**Trigger:** User-initiated (manual resume from workspace) or system-initiated (on restart after unexpected shutdown).

#### 4.2 Recovery Path

```
Execution Engine detects failure (OOM, timeout, NaN, I/O error)
→ Execution Engine freezes execution state
→ Event `FailureDetected` published
→ Recovery Manager reads failure event + current state
→ Recovery Manager assesses severity:
    → RECOVERABLE: Restore last checkpoint → adjust parameters → retry
    → DEGRADABLE: Restore checkpoint → simplify strategy → continue
    → FATAL: Create error report → preserve partial results → notify user
→ Recovery Manager executes selected action
→ Event `RecoveryCompleted` or `RecoveryFailed` published
```

#### 4.3 User-Initiated Pause and Modify

```
User clicks "Pause" → Execution Engine completes current micro-step
→ Execution Engine enters PAUSED state
→ Checkpoint System captures state
→ User inspects current results, visualizations, explanations
→ User may modify parameters (within safe ranges defined by KE)
→ Modified parameters → Pipeline Planner re-evaluates remaining steps
→ User clicks "Resume" → Execution Engine loads checkpoint
→ Execution continues with modified parameters
```

#### 4.4 User-Initiated Strategy Change Mid-Execution

```
User clicks "Change Strategy" during execution
→ Execution Engine pauses at next checkpoint
→ Knowledge Engine re-evaluates remaining pipeline against execution results so far
→ New strategy recommendations presented
→ User selects alternative
→ Pipeline Planner re-decomposes remaining work
→ Execution Engine resumes with new strategy
```

#### 4.5 Goal Modification Mid-Session

```
User modifies goal (e.g., changes target variable)
→ Workspace Manager stores new goal
→ Knowledge Engine re-evaluates with new goal + existing dataset profile
→ New strategy recommendations presented
→ (continues from Phase 4: Strategy Selection)
```

#### 4.6 Cancellation

```
User clicks "Cancel" → Execution Engine completes current micro-step safely
→ Checkpoint System creates final checkpoint with partial results
→ Runtime Explanation Generator summarizes what was completed
→ Workspace transitions to Reflection state with partial results
→ User can export partial results or discard
```

#### 4.7 Hardware Degradation During Execution

```
Resource Observer detects: memory pressure crossing threshold
→ Event `ResourcePressure` published
→ Execution Engine reads event → initiates degradation
→ Degradation path (in order):
    1. Reduce precision (float64 → float32)
    2. Reduce batch size
    3. Switch to data sampling
    4. Simplify model
    5. Substitute algorithm
→ Checkpoint created before each degradation step
→ Runtime Explanation Generator explains why degradation occurred
→ Visualizations update to reflect new strategy parameters
```

#### 4.8 Offline Mode (Default)

All phases operate identically. No step requires network access. The LLM plugin is absent — explanation templates are used directly without polish. Knowledge Base is loaded from local bundle.

#### 4.9 Optional LLM Enhancement

If LLM plugin is configured, it operates only on explanation text after Phase 3 (pre-execution) and Phase 7 (runtime). The flow is:

```
Knowledge Explanation Generator → template explanation (deterministic)
→ LLM Plugin (if available) → polished explanation
→ User

Runtime Explanation Generator → template explanation (deterministic)
→ LLM Plugin (if available) → polished explanation
→ User
```

The LLM NEVER blocks the primary flow. If the LLM is slow or unavailable, template explanations are delivered directly.

---

### 5. Flow Governance Rules

| Rule | Rationale |
|------|-----------|
| No phase starts before its inputs are available in State Repository | Prevents race conditions |
| User can cancel at any phase | User control principle |
| Checkpoints are created at every phase boundary | Maximizes resume points |
| All phase transitions are logged to Decision Log | Audit trail and reproducibility |
| Knowledge Engine is consulted exactly once per goal by default (unless user modifies goal) | Determinism and performance |
| Execution Engine may adapt within Phase 7 without reconsulting KE | Real-time responsiveness |

### 6. Relationship with SAS Documents

| Document | Relationship |
|----------|-------------|
| ENGINE_SPEC.md | The three engine modes (planning, execution, reflection) correspond to phases 2-3, 5-7, and 8 |
| EXECUTION_ENGINE.md | Phase 7 is the Execution Engine state machine in operation |
| KNOWLEDGE_ENGINE.md | Phase 3 is the Knowledge Engine reasoning pipeline |
| AUTONOMOUS_RUNTIME.md | Every subsystem in every phase follows the OEDEO lifecycle |
| PROGRESSIVE_VISUALIZATION.md | Living charts are active during Phase 7 |
