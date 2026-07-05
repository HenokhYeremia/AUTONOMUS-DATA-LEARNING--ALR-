# EVENT MODEL
## Conceptual Events, Ownership, and Propagation — ALR Blueprint v1.0

---

### 1. Purpose

This document defines the conceptual event model for the Autonomous Learning Runtime. Events are notifications that flow through the Event Bus to signal state changes, lifecycle transitions, and anomalies. Events complement the State Repository — they notify, while the Repository holds the actual data.

### 2. Scope

This document covers all event types, their ownership, propagation rules, subscriber model, and event lifecycle. Events are purely conceptual — no implementation details.

---

### 3. Event Principles

| Principle | Description |
|-----------|-------------|
| **Events notify; Repository stores** | Events carry identifiers and minimal context; actual data lives in State Repository |
| **Best-effort delivery** | Subscribers must verify state from Repository on receipt |
| **No guaranteed ordering** | Subscribers handle out-of-order events using version numbers |
| **TTL-bound** | Events expire after a configurable time-to-live |
| **One publisher per event type** | Each event type has a designated primary publisher |
| **Zero or more subscribers** | Any subsystem can subscribe to any event type |

---

### 4. Event Catalog

#### 4.1 Lifecycle Events

| Event | Publisher | Subscribers | Trigger | Payload |
|-------|-----------|-------------|---------|---------|
| `GoalDefined` | Goal Interface | KE, Dataset Discovery, Workspace Mgr. | User submits goal | `{goal_id}` |
| `DatasetDiscovered` | Dataset Discovery | Profiler, Workspace Mgr. | File metadata read | `{dataset_id, format}` |
| `ProfileCompleted` | Profiler | Rule Engine, Workspace Mgr. | Profiling finished | `{profile_id, row_count, col_count}` |
| `StrategyRecommendationsReady` | Knowledge Engine | Knowledge Exp. Renderer, Workspace Mgr. | Ranking complete | `{strategy_count}` |
| `StrategySelected` | Goal Interface | Pipeline Planner, Workspace Mgr. | User selects strategy | `{strategy_id}` |
| `PipelineGenerated` | Pipeline Planner | Scheduler, Workspace Mgr. | Pipeline decomposition done | `{step_count}` |
| `StepDispatched` | Scheduler | Execution Engine, Vis. Manager | Step ready for execution | `{step_id, operation}` |
| `ExecutionStarted` | Execution Engine | Vis. Manager, Runtime Exp. Gen. | First step begins | `{pipeline_id}` |
| `StepCompleted` | Execution Engine | Scheduler, Vis. Manager, Runtime Exp. Gen., Checkpoint System | Step finishes | `{step_id, status}` |
| `PipelineCompleted` | Execution Engine | Educational Exp. Integrator, Report Gen., Workspace Mgr. | All steps done | `{pipeline_id, duration_s}` |
| `ExecutionPaused` | Execution Engine | Vis. Manager, Checkpoint System | User pause or system pause | `{step_id, reason}` |
| `ExecutionResumed` | Execution Engine | Vis. Manager, Runtime Exp. Gen. | User resume | `{step_id}` |
| `UserCancelled` | Workspace Manager | Execution Engine, Checkpoint System | User cancel action | `{reason}` |

#### 4.2 Failure and Recovery Events

| Event | Publisher | Subscribers | Trigger | Payload |
|-------|-----------|-------------|---------|---------|
| `FailureDetected` | Any subsystem | Recovery Manager, Workspace Mgr. | Error condition | `{source, type, severity, context}` |
| `RecoveryStarted` | Recovery Manager | Workspace Mgr., Vis. Manager | Recovery action begins | `{recovery_id, strategy}` |
| `RecoveryCompleted` | Recovery Manager | Scheduler, Execution Engine, Workspace Mgr. | Recovery successful | `{recovery_id, result}` |
| `RecoveryFailed` | Recovery Manager | Workspace Mgr. | Recovery unsuccessful | `{recovery_id, reason}` |

#### 4.3 Resource Events

| Event | Publisher | Subscribers | Trigger | Payload |
|-------|-----------|-------------|---------|---------|
| `ResourcePressure` | Resource Observer | Execution Engine, Memory Manager, Vis. Manager | Threshold crossing | `{resource_type, level, current_value, threshold}` |
| `CapabilityUpdated` | Capability Model | Scheduler, Pipeline Planner, Execution Engine | Budget recalculation | `{capability_version}` |
| `HardwareChanged` | Hardware Profiler | Capability Model | Thermal state, frequency change | `{component, old_state, new_state}` |

#### 4.4 User Interaction Events

| Event | Publisher | Subscribers | Trigger | Payload |
|-------|-----------|-------------|---------|---------|
| `PreferencesUpdated` | User Preferences Mgr. | Knowledge Engine, Workspace Mgr. | Preference change | `{changed_keys}` |
| `ExplanationRequested` | Exp. Renderer (Knowledge/Runtime) | Corresponding Exp. Generator | User clicks "explain" | `{entity_id, depth_level}` |
| `CheckpointCreated` | Checkpoint System | Workspace Mgr., Vis. Manager | Checkpoint saved | `{checkpoint_id, step_id}` |
| `CheckpointLoaded` | Checkpoint System | Execution Engine, Vis. Manager | Checkpoint restored | `{checkpoint_id}` |
| `WorkspaceStateChanged` | Workspace Manager | Onboarding Manager, Vis. Renderer | State transition | `{old_state, new_state}` |

#### 4.5 Visualization Events

| Event | Publisher | Subscribers | Trigger | Payload |
|-------|-----------|-------------|---------|---------|
| `ChartCreated` | Visualization Manager | Chart Narrative Gen., Vis. Renderer | New chart instance | `{chart_id, chart_type}` |
| `ChartUpdated` | Visualization Manager | Chart Narrative Gen., Vis. Renderer | Chart data changed | `{chart_id, update_type}` |
| `UserInteraction` | Visualization Renderer | Visualization Manager | User hover, click, zoom, pan | `{chart_id, interaction_type, coordinates}` |

---

### 5. Event Schema (Conceptual)

```
Event {
  id: string              // Unique identifier (e.g., "evt_001a2b3c")
  type: string            // Event type from catalog
  source: string          // Publisher subsystem ID
  timestamp: int64        // UTC milliseconds
  version: int            // Monotonic sequence from publisher
  ttl_ms: int             // Time-to-live in milliseconds
  payload: {              // Minimal context; identifiers only
    key: value
  }
}
```

#### 5.1 Event ID Format (Conceptual)

Events are identified by a unique string: `{source}_{type}_{sequence}`.

Examples:
- `goal_interface_goal_defined_042`
- `execution_engine_step_completed_107`
- `resource_observer_resource_pressure_003`

#### 5.2 Event Size Budget

| Property | Budget | Rationale |
|----------|--------|-----------|
| Event ID | ≤ 64 chars | Uniqueness without verbosity |
| Payload | ≤ 256 bytes | Events notify; Repository stores data |
| Total event size | ≤ 512 bytes | Minimal overhead for Event Bus |

---

### 6. Event Propagation

#### 6.1 Direct Propagation

Publisher → Event Bus → All subscribers (default)

```
[Publisher] → (write) → [Event Bus] → (fan-out) → [Subscriber A]
                                                   → [Subscriber B]
                                                   → [Subscriber C]
```

#### 6.2 Cascaded Propagation

One event triggers a subscriber to produce a new event.

```
[Publisher] → Event A → [Subscriber] → processes → Event B → [Next Subscriber]
```

*Example:* `StepCompleted` → [Scheduler] → `StepDispatched` → [Execution Engine]

#### 6.3 Suppressed Propagation

If a subscriber determines an event is not actionable (e.g., already processed, version is older than current state), it silently ignores the event.

#### 6.4 Event Frequency Budget

| Category | Max Frequency | Example |
|----------|---------------|---------|
| Lifecycle events | Per phase transition | `GoalDefined`: once per goal |
| Step events | Per pipeline step | `StepCompleted`: per step |
| Resource events | At most 1 per 2 seconds per category | `ResourcePressure`: throttled |
| Visualization events | Per chart update cycle | `ChartUpdated`: at rendering frequency |
| User interaction events | Per user action | `ExplanationRequested`: per click |

---

### 7. Subscriber Model

| Subsystem | Subscribes To | Reaction |
|-----------|---------------|----------|
| Dataset Discovery | `GoalDefined` | Begin file scanning |
| Profiler | `DatasetDiscovered` | Begin profiling |
| Rule Engine | `ProfileCompleted` | Evaluate rules |
| Knowledge Engine | `GoalDefined`, `StrategySelected` (user feedback) | Begin/refine reasoning |
| Pipeline Planner | `StrategySelected` | Decompose strategy |
| Scheduler | `PipelineGenerated`, `StepCompleted`, `CapabilityUpdated` | Dispatch steps |
| Execution Engine | `StepDispatched`, `ResourcePressure`, `ExecutionPaused`, `ExecutionResumed`, `UserCancelled` | Execute/adapt/pause/resume |
| Memory Manager | `ResourcePressure` (memory) | Reclaim memory |
| Recovery Manager | `FailureDetected` | Execute recovery |
| Checkpoint System | `StepCompleted`, `ExecutionPaused`, `UserCancelled` | Save checkpoint |
| Visualization Manager | `ExecutionStarted`, `StepCompleted`, `ExecutionPaused`, `CheckpointLoaded` | Update/create charts |
| Chart Narrative Gen. | `ChartCreated`, `ChartUpdated` | Generate narrative |
| Runtime Exp. Gen. | `StepCompleted`, `ExecutionStarted`, adaptation events | Generate explanation |
| Knowledge Exp. Renderer | `StrategyRecommendationsReady` | Render strategies |
| Runtime Exp. Renderer | `StepCompleted`, runtime explanation updates | Render explanations |
| Visualization Renderer | `ChartCreated`, `ChartUpdated`, `UserInteraction` | Render/update charts |
| Workspace Manager | All lifecycle events | Update workspace state |
| Onboarding Manager | `WorkspaceStateChanged` | Trigger tours/tips |
| Educational Exp. Integrator | `PipelineCompleted` | Compile session narrative |
| Report Generator | `PipelineCompleted`, user request | Generate report |

---

### 8. Event Ordering and Guarantees

| Property | Guarantee | Implication |
|----------|-----------|-------------|
| At-most-once delivery | ✅ | Events may be lost; subscribers must verify |
| No cross-publisher ordering | ✅ | Events from different publishers may arrive out of order |
| Per-publisher partial ordering | ✅ | Events from the same publisher maintain source order |
| TTL enforcement | ✅ | Expired events are dropped |
| No delivery confirmation | ✅ | Publishers do not wait for subscribers |

---

### 9. Event-Driven Flow Example: Step Completion

```
1. Execution Engine completes step "train_003"
2. Execution Engine writes updated execution_state to State Repository (version 47)
3. Execution Engine publishes `StepCompleted {step_id: "train_003", status: "success"}` on Event Bus
4. Event Bus fans out to subscribers:
   a. Scheduler receives → reads updated pipeline state → dispatches next step
   b. Visualization Manager receives → reads execution_state → updates living charts
   c. Runtime Exp. Gen. receives → reads execution_state → generates explanation
   d. Checkpoint System receives → captures checkpoint at step boundary
   e. Workspace Manager receives → updates workspace state indicator
```

### 10. Relationship with SAS Documents

| Document | Relationship |
|----------|-------------|
| REFINEMENT_05_RUNTIME_COMMUNICATION.md | Event Bus is one of three communication mechanisms defined here |
| SUBSYSTEM_INTERACTION.md | Every subsystem's observed and produced events are listed here |
| STATE_FLOW.md | Events signal state transitions |
| SYSTEM_FLOW.md | Events drive phase transitions in the primary flow |
