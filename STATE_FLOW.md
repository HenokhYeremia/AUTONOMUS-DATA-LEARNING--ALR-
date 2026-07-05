# STATE FLOW
## State Architecture and Transitions — Autonomous Learning Runtime Blueprint v1.0

---

### 1. Purpose

This document describes every state category in the ALR system, how state transitions occur, who owns each state, and how state is persisted. State is the central architectural concept — understanding state flow is essential for understanding system behavior.

### 2. Scope

This document covers all state categories across all four layers. It defines state ownership, mutation rules, persistence, and the relationships between state categories.

---

### 3. State Categories Overview

| Category | Primary Writer | Layer | Persistence | Scope |
|----------|---------------|-------|-------------|-------|
| `cpu_metrics` | CPU Monitor | Hardware | Ephemeral | Rolling window |
| `memory_metrics` | Memory Monitor | Hardware | Ephemeral | Rolling window |
| `storage_metrics` | Storage Monitor | Hardware | Ephemeral | Rolling window |
| `capability` | Capability Model | Hardware (cross) | Updated on change | System |
| `dataset_metadata` | Dataset Discovery | Knowledge | Session | Per dataset |
| `dataset_profile` | Profiler | Knowledge | Session | Per dataset |
| `activated_rules` | Rule Engine | Knowledge | Session | Per recommendation cycle |
| `score_vectors` | Scorer | Knowledge | Session | Per recommendation cycle |
| `ranked_strategies` | Ranker | Knowledge | Session | Per recommendation cycle |
| `pre_execution_explanations` | Knowledge Exp. Gen. | Knowledge | Session | Per recommendation cycle |
| `current_goal` | Goal Interface | User | Workspace | Per goal |
| `pipeline` | Pipeline Planner | Runtime | Session + Checkpoint | Per strategy |
| `step_status` | Scheduler | Runtime | Session + Checkpoint | Per execution |
| `execution_state` | Execution Engine | Runtime | Session + Checkpoint | Per execution |
| `execution_metrics` | Execution Engine | Runtime | Session + Checkpoint | Per execution |
| `runtime_explanations` | Runtime Exp. Gen. | Runtime | Session + Checkpoint | Per execution |
| `chart_states` | Visualization Manager | Runtime | Session + Checkpoint | Per execution |
| `chart_narratives` | Chart Narrative Gen. | Runtime | Session + Checkpoint | Per execution |
| `checkpoint_list` | Checkpoint System | Runtime | Persistent | System |
| `memory_allocation` | Memory Manager | Runtime | Session | Per execution |
| `recovery_status` | Recovery Manager | Runtime | Session | Per failure |
| `user_session` | Workspace Manager | User | Workspace | Per session |
| `workspace_state` | Workspace Manager | User | Workspace | Per session |
| `user_preferences` | User Preferences Mgr. | User | Workspace | Cross-session |
| `user_action_history` | Workspace Manager | User | Workspace | Per user |
| `decision_log` | All subsystems (Decide) | Runtime | Persistent | System-wide |

---

### 4. State Ownership Rules

| Rule | Description |
|------|-------------|
| **One primary writer per category** | Prevents write conflicts. Multiple subsystems may read, but only one may write. |
| **Writers write, readers read** | A subsystem that writes a category does not read its own writes in the same cycle (prevents feedback loops). |
| **State is append-only** | New state supersedes old; old versions are never destroyed (enables audit trail, time-travel, comparison). |
| **Version monotonicity** | Per-category version numbers increase monotonically (never go backward). |
| **Ephemeral state has TTL** | Hardware metrics use rolling windows with time-based eviction. |
| **Persistent state has integrity checks** | Checkpoints and workspace state are checksummed. |

---

### 5. State Transition Diagrams

#### 5.1 Hardware Metrics State (Example: `memory_metrics`)

```
STARTUP → [Memory Monitor observes OS] → MEMORY_METRICS_UPDATED → [Timer expires] → MEMORY_METRICS_UPDATED → ...
                                                                    │
                                                                    ▼
                                                            [TTL Expiry] → MEMORY_METRICS_EVICTED (old entries)
```

**Ownership:** Memory Monitor (write) → State Repository (storage) → All readers (read)
**Versioning:** Each write increments version counter
**TTL:** Configurable window (default: last 60 samples at 500ms intervals = 30s window)

#### 5.2 Capability Model State

```
STARTUP → [Hardware Profiler writes raw data] → CAPABILITY_INITIALIZED
    → [Resource Observer feeds metrics] → CAPABILITY_UPDATED (budgets recalculated)
    → [Resource pressure detected] → CAPABILITY_UPDATED (degradation thresholds adjusted)
    → [Conditions improve] → CAPABILITY_UPDATED (escalation)
```

**Ownership:** Capability Model (write) → State Repository (storage)
**Versioning:** Each budget recalculation increments version
**Readers:** All layers (most-read state category)

#### 5.3 Dataset Profile State

```
NOT_PROFILED → [Dataset Discovery finds file] → METADATA_WRITTEN
    → [Profiler analyzes] → PROFILING_IN_PROGRESS
    → [Profiling complete] → PROFILE_COMPLETE (written to State Repository)
    → [Goal changes] → PROFILE_STALE → [Re-profile] → PROFILE_COMPLETE (updated)
```

**Ownership:** Profiler (write) → State Repository (storage)
**Key invariant:** Profile is immutable once written; new goal triggers new profile

#### 5.4 Execution Engine State Machine

```
┌──────────┐
│  INIT    │  Initial state on startup
└────┬─────┘
     │ Pipeline loaded
     ▼
┌──────────┐
│  READY   │  Waiting for step dispatch
└────┬─────┘
     │ Step dispatched
     ▼
┌──────────┐
│ RUNNING  │──── Step completed ──→ ┌───────────┐
└────┬─────┘                        │ COMPLETED │
     │ User pause                   └───────────┘
     ▼
┌──────────┐
│  PAUSED  │──── User resume ──→ RUNNING
└────┬─────┘
     │ Checkpoint triggered
     ▼
┌────────────┐
│ CHECKPOINT │──── Capture complete ──→ RUNNING (or PAUSED if user-initiated)
└────────────┘

All states can transition to:
    ┌────────┐
    │ FAILED │──→ ┌────────────┐──→ ┌──────────┐
    └────────┘    │ RECOVERING │    │  READY   │
                  └────────────┘    └──────────┘
```

**Ownership:** Execution Engine (write) → State Repository (`execution_state`)
**Versioning:** Each state transition increments version
**Checkpoints saved:** At PAUSED, CHECKPOINT, COMPLETED, and FAILED (pre-recovery)

#### 5.5 Workspace State

```
┌─────────┐
│ WELCOME │  Initial state; goal templates shown
└────┬────┘
     │ Goal defined
     ▼
┌───────────┐
│ PROFILING │  Dataset being analyzed
└────┬──────┘
     │ Profile complete
     ▼
┌──────────────────┐
│ STRATEGY_SELECT   │  Recommendations shown; user selects
└─────┬────────────┘
      │ Strategy selected
      ▼
┌───────────┐
│ EXECUTION │  Pipeline running; living charts active
└────┬──────┘
     │ Execution complete (or user pause → inspect → resume)
     ▼
┌────────────┐
│ REFLECTION │  Results, explanations, comparison
└────┬───────┘
     │ New goal / modify goal → return to PROFILING or GOAL_DEFINITION
     │ Exit → session saved
```

**Ownership:** Workspace Manager (write) → State Repository (`workspace_state`)
**Persistence:** Workspace (cross-session)

#### 5.6 Checkpoint State Lifecycle

```
MARK (capture state in memory)
  → STORE (persist to disk)
  → VERIFY (checksum + consistency check)
  → INDEX (add to checkpoint list in State Repository)
  → (future) RESTORE (load from disk on resume)
```

**Ownership:** Checkpoint System → File System (persisted) + State Repository (`checkpoint_list`)
**Persistence:** Persistent (disk; survives system restart)

---

### 6. State Mutation Rules

| Rule | Applies To | Rationale |
|------|-----------|-----------|
| Write atomicity per category | All categories | A write succeeds or fails atomically within a category |
| No cross-category transactions | All categories | Avoid distributed transaction complexity |
| Eventually consistent reads | All readers | Subsystems must handle slightly stale state |
| Write-then-read prohibition | Same subsystem | Prevents feedback within a single OEDEO cycle |
| Monotonic versioning | All versioned categories | Enables ordering and change detection |
| TTL-based eviction | Ephemeral categories | Prevents unbounded storage growth |
| Checksum on write + verify on read | Persistent categories | Preserves integrity across restarts |

---

### 7. State Category Interactions

```
Hardware Metrics (ephemeral)
    │ (observed by)
    ▼
Capability Model (updated on change)
    │ (read by)
    ▼
Knowledge Engine → Dataset Profile → Strategies → Explanations (session)
    │
    ▼
Pipeline Planner → Pipeline (session)
    │
    ▼
Scheduler → Step Status (session + checkpoint)
    │
    ▼
Execution Engine → Execution State (session + checkpoint)
    │                       │
    │ (observed by)          │ (observed by)
    ▼                       ▼
Runtime Explanations      Visualization Manager → Chart States (session + checkpoint)
    │                       │
    ▼                       ▼
User Layer (runtime explanations rendered)    Chart Narratives (session + checkpoint)
    │
    ▼
Workspace Manager → User Session + Workspace State + Action History (persistent)
```

---

### 8. State Ownership Matrix

| Subsystem | Writes | Reads |
|-----------|--------|-------|
| CPU Monitor | `cpu_metrics` | Nothing |
| Memory Monitor | `memory_metrics` | Nothing |
| Storage Monitor | `storage_metrics` | Nothing |
| GPU Abstraction | `capability` (GPU portion) | Nothing |
| Hardware Profiler | `capability` (initial) | Nothing |
| Capability Model | `capability` (interpreted) | All hardware metric categories |
| Resource Observer | `capability` (updates) | All hardware metric categories |
| Dataset Discovery | `dataset_metadata` | File system |
| Profiler | `dataset_profile` | `dataset_metadata` |
| Rule Engine | `activated_rules` | `dataset_profile`, `current_goal` |
| Scorer | `score_vectors` | `activated_rules`, `user_preferences` |
| Ranker | `ranked_strategies` | `score_vectors` |
| Knowledge Exp. Gen. | `pre_execution_explanations` | `ranked_strategies`, `activated_rules`, `score_vectors` |
| Knowledge Engine (coordinator) | — (sub-components write) | `dataset_profile`, `current_goal`, `user_action_history` |
| Goal Interface | `current_goal` | User input |
| Pipeline Planner | `pipeline` | `ranked_strategies`, `capability` |
| Scheduler | `step_status` | `pipeline`, `capability` |
| Execution Engine | `execution_state`, `execution_metrics` | `step_status`, `capability` |
| Memory Manager | `memory_allocation` | `memory_metrics`, `capability` |
| Recovery Manager | `recovery_status` | `execution_state`, `checkpoint_list` |
| Checkpoint System | `checkpoint_list` | `execution_state` |
| Visualization Manager | `chart_states` | `execution_state` |
| Chart Narrative Gen. | `chart_narratives` | `chart_states` |
| Runtime Exp. Gen. | `runtime_explanations` | `execution_state` |
| Workspace Manager | `workspace_state`, `user_session`, `user_action_history` | All session state |
| User Preferences Mgr. | `user_preferences` | User input |
| Onboarding Manager | (reads only) | `workspace_state`, `user_preferences` |
| Knowledge Exp. Renderer | (reads only) | `pre_execution_explanations` |
| Runtime Exp. Renderer | (reads only) | `runtime_explanations` |
| Visualization Renderer | (reads only) | `chart_states`, `chart_narratives` |
| Report Generator | (reads only; writes files) | All explanation categories |

### 9. Relationship with SAS Documents

| Document | Relationship |
|----------|-------------|
| EXECUTION_ENGINE.md | Section 4.1 defines the execution engine state machine detailed here |
| ARCHITECTURE.md | Section 8 defines the five-tier state architecture |
| REFINEMENT_05_RUNTIME_COMMUNICATION.md | State Repository rules govern all state access |
| AUTONOMOUS_RUNTIME.md | Observe phase reads state; Execute phase writes state |
```
