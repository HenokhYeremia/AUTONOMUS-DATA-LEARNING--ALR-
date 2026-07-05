# SUBSYSTEM INTERACTION
## Complete Interaction Model — Autonomous Learning Runtime Blueprint v1.0

---

### 1. Purpose

This document describes every subsystem interaction in the ALR architecture. For each of the 31 subsystems, it defines inputs, outputs, responsibilities, dependencies, observed events, produced events, and state ownership. This is the definitive reference for how subsystems collaborate.

### 2. Scope

This document covers all subsystems across all four layers. Interactions follow the communication rules defined in REFINEMENT_05_RUNTIME_COMMUNICATION.md: indirect communication through State Repository and Event Bus only.

---

### 3. Interaction Principles

| Principle | Description |
|-----------|-------------|
| **No direct calls** | Subsystems communicate only through State Repository and Event Bus |
| **One primary writer** | Each state category has exactly one subsystem that writes to it |
| **Any can read** | Any subsystem can read any state category |
| **Event = notification** | Events carry identifiers, not payloads; actual data is in State Repository |
| **Observation drives action** | Subsystems react to state changes they observe, not to direct commands |

---

### 4. Hardware Layer Subsystems

#### 4.1 Hardware Profiler

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Detect physical hardware configuration at system startup |
| **Inputs** | Operating system hardware APIs |
| **Outputs** | Raw hardware descriptor written to Capability Model |
| **Dependencies** | Operating system only |
| **Observed Events** | System startup, system resume |
| **Produced Events** | None (writes directly to Capability Model) |
| **State Ownership** | Capability Model (initial write) |
| **Lifecycle** | Runs once at startup; may re-run on resume from sleep |

#### 4.2 Capability Model

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Maintain interpreted, dynamic view of computational capacity; cross-layer service |
| **Inputs** | Raw hardware data (from Hardware Profiler), resource metrics (from monitors), utilization data (from Resource Observer) |
| **Outputs** | Execution Envelope, Resource Budgets, Degradation Thresholds — all written to State Repository |
| **Dependencies** | Hardware Profiler (initial), Resource Observer (updates), all hardware monitors |
| **Observed Events** | `HardwareChanged`, `ResourcePressure` |
| **Produced Events** | `CapabilityUpdated` (when budgets change significantly) |
| **State Ownership** | Primary writer of `capability` state category |
| **Lifecycle** | Always active; updates whenever observed data changes |

#### 4.3 CPU Monitor

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Track CPU utilization, core frequency, thermal state |
| **Inputs** | OS CPU statistics |
| **Outputs** | CPU metrics written to State Repository (`cpu_metrics`) |
| **Dependencies** | Operating system |
| **Observed Events** | Timer (cycle frequency) |
| **Produced Events** | None |
| **State Ownership** | Primary writer of `cpu_metrics` state category |
| **Lifecycle** | Cycles at configurable frequency (default: 1s) |

#### 4.4 Memory Monitor

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Track RAM and VRAM utilization in real-time |
| **Inputs** | OS memory statistics |
| **Outputs** | Memory metrics written to State Repository (`memory_metrics`) |
| **Dependencies** | Operating system |
| **Observed Events** | Timer (cycle frequency) |
| **Produced Events** | None (Memory Manager observes metrics via State Repository) |
| **State Ownership** | Primary writer of `memory_metrics` state category |
| **Lifecycle** | Cycles at configurable frequency (default: 500ms) |

#### 4.5 GPU Abstraction

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Detect GPU, query VRAM, enumerate compute capabilities, provide fallback status |
| **Inputs** | GPU driver APIs (if available) |
| **Outputs** | GPU capability descriptor written to Capability Model: `{present, name, vram_mb, compute_capability, library_available}` |
| **Dependencies** | GPU driver (optional; fallback to "no GPU" is always handled) |
| **Observed Events** | System startup |
| **Produced Events** | None |
| **State Ownership** | Capability Model (GPU portion) |
| **Lifecycle** | Runs at startup; may re-run if GPU hotplug is detected |

#### 4.6 Storage Monitor

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Monitor disk space, I/O throughput, storage type |
| **Inputs** | OS storage statistics |
| **Outputs** | Storage metrics written to State Repository (`storage_metrics`) |
| **Dependencies** | Operating system |
| **Observed Events** | Timer (cycle frequency) |
| **Produced Events** | None |
| **State Ownership** | Primary writer of `storage_metrics` state category |
| **Lifecycle** | Cycles at configurable frequency (default: 5s — less critical) |

#### 4.7 I/O Scheduler

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Coordinate disk I/O to prevent contention; schedule operations within budget |
| **Inputs** | I/O request submission queue (from other subsystems) |
| **Outputs** | I/O completion events, I/O budget status |
| **Dependencies** | Operating system file I/O |
| **Observed Events** | I/O request queued |
| **Produced Events** | `IOCompleted` |
| **State Ownership** | None (transient queue) |
| **Lifecycle** | Event-driven; processes queue as requests arrive |

---

### 5. Knowledge Layer Subsystems

#### 5.1 Knowledge Engine (coordinator)

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Orchestrate the reasoning pipeline: coordinate Profiler, Rule Engine, Scorer, Ranker, Explanation Generator |
| **Inputs** | Dataset Profile (from Profiler), User Goal (from State Repository) |
| **Outputs** | Ranked strategies + explanations written to State Repository |
| **Dependencies** | Dataset Discovery, Profiler, Rule Engine, Scorer, Ranker, Knowledge Explanation Generator, Capability Model |
| **Observed Events** | `GoalDefined`, `ProfileCompleted`, `StrategySelected` (user feedback) |
| **Produced Events** | `StrategyRecommendationsReady` |
| **State Ownership** | Primary writer of `strategy` and `explanation` state categories |
| **Lifecycle** | Planning Mode (pre-execution, independent); Refinement Mode (user-mediated, post-execution) |

#### 5.2 Dataset Discovery

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Locate dataset files, read metadata, categorize by type and structure |
| **Inputs** | File path (from Goal) |
| **Outputs** | Dataset metadata written to State Repository: `{path, format, rows, columns, size_bytes, type_hint}` |
| **Dependencies** | File system |
| **Observed Events** | `GoalDefined` (contains dataset path) |
| **Produced Events** | `DatasetDiscovered` |
| **State Ownership** | Primary writer of `dataset_metadata` state category |
| **Lifecycle** | Triggered once per goal |

#### 5.3 Profiler

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Compute comprehensive dataset profile: statistics, distributions, quality metrics |
| **Inputs** | Dataset (from file), Dataset Metadata (from Dataset Discovery) |
| **Outputs** | Dataset Profile written to State Repository |
| **Dependencies** | Dataset Discovery |
| **Observed Events** | `DatasetDiscovered` |
| **Produced Events** | `ProfileCompleted` |
| **State Ownership** | Primary writer of `dataset_profile` state category |
| **Lifecycle** | Triggered once per dataset |

#### 5.4 Rule Engine

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Match dataset profile and goal against Knowledge Base rules; compute activation weights |
| **Inputs** | Dataset Profile, User Goal, Knowledge Base rules |
| **Outputs** | Activated rules with weights written to State Repository |
| **Dependencies** | Profiler, Knowledge Base (bundled) |
| **Observed Events** | `ProfileCompleted` |
| **Produced Events** | None (output is read by Scorer) |
| **State Ownership** | Primary writer of `activated_rules` state category |
| **Lifecycle** | Triggered once per strategy generation cycle |

#### 5.5 Scorer

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Compute multi-dimensional score vectors for candidate strategies |
| **Inputs** | Activated rules, scoring functions, user preferences |
| **Outputs** | Score vectors written to State Repository |
| **Dependencies** | Rule Engine, User Preferences Manager |
| **Observed Events** | None (reads activated rules directly) |
| **Produced Events** | None |
| **State Ownership** | Primary writer of `score_vectors` state category |
| **Lifecycle** | Triggered after rule evaluation |

#### 5.6 Ranker

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Order strategies by composite score; assign tiers |
| **Inputs** | Score vectors, ranking configuration, user preferences |
| **Outputs** | Ranked strategy list with tiers written to State Repository |
| **Dependencies** | Scorer |
| **Observed Events** | None |
| **Produced Events** | None (KE publishes `StrategyRecommendationsReady` after ranking) |
| **State Ownership** | Primary writer of `ranked_strategies` state category |
| **Lifecycle** | Triggered after scoring |

#### 5.7 Knowledge Explanation Generator

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Produce pre-execution explanation chains for recommended strategies |
| **Inputs** | Activated rules, score vectors, ranked strategies, explanation templates |
| **Outputs** | Hierarchical explanation chains written to State Repository |
| **Dependencies** | Rule Engine, Scorer, Ranker |
| **Observed Events** | None |
| **Produced Events** | None |
| **State Ownership** | Primary writer of `pre_execution_explanations` state category |
| **Lifecycle** | Triggered after ranking |

---

### 6. Runtime Layer Subsystems

#### 6.1 Execution Engine

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Execute pipeline steps in a state-driven manner; manage state machine transitions |
| **Inputs** | Pipeline step (from Scheduler), resource contract, execution context |
| **Outputs** | Execution state updates, metrics, step results written to State Repository |
| **Dependencies** | Scheduler (step dispatch), Memory Manager (budget), Capability Model (resources) |
| **Observed Events** | `StepDispatched`, `ResourcePressure`, `UserPause`, `UserResume`, `UserCancel` |
| **Produced Events** | `ExecutionStarted`, `StepCompleted`, `PipelineCompleted`, `ExecutionPaused`, `CheckpointCreated` (via Checkpoint System), `FailureDetected` |
| **State Ownership** | Primary writer of `execution_state` and `execution_metrics` state categories |
| **Lifecycle** | Active during Execution Phase; cycles through INIT→READY→RUNNING→PAUSED→CHECKPOINT→COMPLETED (or FAILED→RECOVERING→READY) |

#### 6.2 Runtime Explanation Generator

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Produce real-time explanations of execution behavior, step results, and adaptation decisions |
| **Inputs** | Execution state (from State Repository), adaptation decisions (from Execution Engine) |
| **Outputs** | Runtime explanations written to State Repository |
| **Dependencies** | Execution Engine |
| **Observed Events** | `StepCompleted`, adaptation events |
| **Produced Events** | None |
| **State Ownership** | Primary writer of `runtime_explanations` state category |
| **Lifecycle** | Active during Execution Phase; triggered per step/event |

#### 6.3 Pipeline Planner

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Decompose strategies into executable pipelines with dependency graphs and resource estimates |
| **Inputs** | Strategy (from Knowledge Engine), Capability Model (resource budgets) |
| **Outputs** | Pipeline structure written to State Repository |
| **Dependencies** | Knowledge Engine (strategy), Capability Model (resources) |
| **Observed Events** | `StrategySelected` |
| **Produced Events** | `PipelineGenerated` |
| **State Ownership** | Primary writer of `pipeline` state category |
| **Lifecycle** | Triggered once per strategy selection (or re-triggered on strategy change) |

#### 6.4 Memory Manager

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Allocate and deallocate memory within resource budgets; reclaim under pressure |
| **Inputs** | Memory metrics (from Memory Monitor via State Repository), allocation requests (from Execution Engine via State Repository) |
| **Outputs** | Allocation grants, reclamation actions written to State Repository |
| **Dependencies** | Memory Monitor (observation), Capability Model (budgets) |
| **Observed Events** | Memory pressure threshold events |
| **Produced Events** | `MemoryPressure` (when reclamation is needed) |
| **State Ownership** | Primary writer of `memory_allocation` state category |
| **Lifecycle** | Always active; cycles at memory-management frequency |

#### 6.5 Scheduler

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Sequence pipeline steps respecting dependencies and resource constraints |
| **Inputs** | Pipeline (from Pipeline Planner), Capability Model (real-time budgets) |
| **Outputs** | Step dispatch decisions, step status updates written to State Repository |
| **Dependencies** | Pipeline Planner, Capability Model |
| **Observed Events** | `PipelineGenerated`, `StepCompleted`, `CapabilityUpdated` |
| **Produced Events** | `StepDispatched` |
| **State Ownership** | Primary writer of `step_status` state category |
| **Lifecycle** | Active during Execution Phase; event-driven |

#### 6.6 Recovery Manager

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Detect execution failures, assess damage, select and execute recovery strategy |
| **Inputs** | Failure events, execution state, checkpoint list |
| **Outputs** | Recovery decisions, recovery status written to State Repository |
| **Dependencies** | Execution Engine, Checkpoint System |
| **Observed Events** | `FailureDetected` (from any subsystem) |
| **Produced Events** | `RecoveryStarted`, `RecoveryCompleted`, `RecoveryFailed` |
| **State Ownership** | Primary writer of `recovery_status` state category |
| **Lifecycle** | Event-driven; active only when failures occur |

#### 6.7 Resource Observer

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Continuously monitor resource consumption; detect pressure and anomalies |
| **Inputs** | All hardware metrics (CPU, memory, storage, GPU from State Repository) |
| **Outputs** | Resource assessment, threshold alerts, Capability Model updates |
| **Dependencies** | All hardware monitors (via State Repository), Capability Model |
| **Observed Events** | Timer (cycle frequency) |
| **Produced Events** | `ResourcePressure`, `CapabilityUpdated` (via Capability Model) |
| **State Ownership** | Capability Model (update writer) |
| **Lifecycle** | Always active; cycles at configurable frequency (default: 2s) |

#### 6.8 Visualization Manager

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Manage living chart lifecycles; coordinate rendering with Chart Narrative Generator |
| **Inputs** | Execution state (from State Repository), chart configuration |
| **Outputs** | Chart state updates, rendering commands written to State Repository |
| **Dependencies** | Execution Engine (state), Chart Narrative Generator (narratives) |
| **Observed Events** | `StepCompleted`, `ExecutionPaused`, state change events |
| **Produced Events** | None |
| **State Ownership** | Primary writer of `chart_states` and `visualization_state` state categories |
| **Lifecycle** | Active during Execution Phase; cycles at rendering frequency |

#### 6.9 Chart Narrative Generator

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Produce auto-generated textual annotations for living chart updates |
| **Inputs** | Chart state delta, dataset context, pipeline step context |
| **Outputs** | Chart narratives written to State Repository |
| **Dependencies** | Visualization Manager (chart state) |
| **Observed Events** | Chart state change events |
| **Produced Events** | None |
| **State Ownership** | Primary writer of `chart_narratives` state category |
| **Lifecycle** | Active during Execution Phase; triggered per chart update |

#### 6.10 Checkpoint System

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Capture, persist, verify, index, and restore execution state |
| **Inputs** | Execution context (from Execution Engine), checkpoint trigger |
| **Outputs** | Persisted checkpoints (disk), checkpoint index (State Repository) |
| **Dependencies** | Execution Engine (state), File System (storage) |
| **Observed Events** | Checkpoint triggers (step boundary, time interval, user request, anomaly) |
| **Produced Events** | `CheckpointCreated`, `CheckpointLoaded`, `CheckpointVerificationFailed` |
| **State Ownership** | Primary writer of `checkpoint_list` state category |
| **Lifecycle** | Active during Execution Phase; event-driven |

---

### 7. User Layer Subsystems

#### 7.1 Workspace Manager

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Manage session lifecycle, workspace state, navigation, error display |
| **Inputs** | User actions, system state changes |
| **Outputs** | Workspace state, session history written to State Repository |
| **Dependencies** | All other User Layer subsystems (coordinator role) |
| **Observed Events** | All lifecycle events (goal defined, pipeline generated, step completed, etc.) |
| **Produced Events** | `WorkspaceStateChanged` |
| **State Ownership** | Primary writer of `workspace_state` and `user_session` state categories |
| **Lifecycle** | Always active throughout user session |

#### 7.2 Goal Interface

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Transform user intent into formal goal structures; provide templates and validation |
| **Inputs** | User input (goal form), goal templates |
| **Outputs** | Formal goal structure written to State Repository |
| **Dependencies** | Workspace Manager (session context) |
| **Observed Events** | User form submission |
| **Produced Events** | `GoalDefined` |
| **State Ownership** | Primary writer of `current_goal` state category |
| **Lifecycle** | Active during Goal Definition phase |

#### 7.3 Knowledge Explanation Renderer

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Present pre-execution strategy explanations in human-readable form |
| **Inputs** | Pre-execution explanations (from State Repository) |
| **Outputs** | Rendered explanation UI state |
| **Dependencies** | Knowledge Explanation Generator (via State Repository) |
| **Observed Events** | `StrategyRecommendationsReady` |
| **Produced Events** | `ExplanationRequested` (when user clicks "explain more") |
| **State Ownership** | None (reads only) |
| **Lifecycle** | Active during Strategy Selection phase |

#### 7.4 Runtime Explanation Renderer

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Present real-time execution explanations during computation |
| **Inputs** | Runtime explanations (from State Repository) |
| **Outputs** | Rendered explanation UI state |
| **Dependencies** | Runtime Explanation Generator (via State Repository) |
| **Observed Events** | `StepCompleted`, runtime explanation updates |
| **Produced Events** | `ExplanationRequested` |
| **State Ownership** | None (reads only) |
| **Lifecycle** | Active during Execution phase |

#### 7.5 Visualization Renderer

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Render living charts, manage user interactions, display chart narratives |
| **Inputs** | Chart states, chart narratives (from State Repository) |
| **Outputs** | Rendered chart UI state; user interaction events |
| **Dependencies** | Visualization Manager, Chart Narrative Generator |
| **Observed Events** | Chart state updates |
| **Produced Events** | `UserInteraction` (hover, click, zoom, pan, pause) |
| **State Ownership** | None (reads only) |
| **Lifecycle** | Active during Execution and Reflection phases |

#### 7.6 Report Generator

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Compile session summaries, learning artifacts, export outputs |
| **Inputs** | All explanation categories, execution results, visualization snapshots (from State Repository) |
| **Outputs** | Session report written to file system |
| **Dependencies** | All explanation generators (via State Repository) |
| **Observed Events** | `PipelineCompleted`, user export request |
| **Produced Events** | None |
| **State Ownership** | None (reads only; writes to file system) |
| **Lifecycle** | Active during Reflection phase; triggered on completion or user request |

#### 7.7 Onboarding Manager

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Guide new users through first interactions: welcome tour, sample dataset, progressive tips, Explain Mode |
| **Inputs** | User session state (is_new_user, completed_tours) |
| **Outputs** | Tour triggers, tip content, Explain Mode toggle |
| **Dependencies** | Workspace Manager (session context), User Preferences Manager (skill level) |
| **Observed Events** | `WorkspaceStateChanged` |
| **Produced Events** | None |
| **State Ownership** | None (reads only; writes to user session via Workspace Manager) |
| **Lifecycle** | Active during initial sessions; fades as user gains experience |

#### 7.8 User Preferences Manager

| Aspect | Description |
|--------|-------------|
| **Responsibility** | Store, retrieve, and apply user preferences across sessions |
| **Inputs** | User preference changes |
| **Outputs** | Preference profile written to Workspace state |
| **Dependencies** | Workspace Manager (persistence) |
| **Observed Events** | User preference change actions |
| **Produced Events** | `PreferencesUpdated` |
| **State Ownership** | Primary writer of `user_preferences` state category |
| **Lifecycle** | Active throughout session; preferences loaded at startup |

---

### 8. Cross-Cutting Interaction Summary

| From | To | Mechanism | What Moves |
|------|-----|-----------|------------|
| Hardware Monitors | State Repository | Write | Utilization metrics |
| State Repository | Capability Model | Read | Raw metrics |
| Capability Model | State Repository | Write | Interpreted budgets |
| State Repository | All consumers | Read | Current state |
| Knowledge Engine | State Repository | Write | Strategies + explanations |
| Pipeline Planner | State Repository | Write | Pipeline structure |
| Scheduler | Execution Engine | Event (via Bus) | Step dispatch notification |
| Execution Engine | State Repository | Write | Execution state + results |
| Execution Engine | Visualization Manager | State + Event | State updates |
| Visualization Manager | State Repository | Write | Chart states |
| User Layer | State Repository | Write | User decisions + preferences |
| User Layer | Knowledge Engine | State (indirect) | User decisions (mediated) |

### 9. Relationship with SAS Documents

| Document | Relationship |
|----------|-------------|
| ARCHITECTURE.md | This document describes how every subsystem in the architecture collaborates |
| REFINEMENT_05_RUNTIME_COMMUNICATION.md | All interactions follow the communication rules defined here |
| AUTONOMOUS_RUNTIME.md | Every subsystem interaction follows OEDEO lifecycle composition patterns |
