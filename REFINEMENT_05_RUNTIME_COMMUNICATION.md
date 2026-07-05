# REFINEMENT 05: Runtime Communication Architecture
## Event Bus, State Repository, and Observation Patterns

---

### 1. Purpose

This document formally defines the communication philosophy among ALR subsystems. While the original ARCHITECTURE.md introduced State Repository and Event Bus concepts, this refinement provides precise definitions, ownership rules, and interaction patterns to prevent implementation ambiguity.

### 2. Communication Philosophy

ALR subsystems communicate through **three indirect mechanisms only**. No direct subsystem-to-subsystem calls are permitted.

| Mechanism | Purpose | Analogy |
|-----------|---------|---------|
| **State Repository** | Persistent, versioned state storage | Database / shared memory |
| **Event Bus** | Lifecycle event notification | Message queue / pub-sub |
| **Observation** | Subsystems read and react to state changes | Polling / reactive streams |

---

### 3. State Repository

#### 3.1 Purpose

A shared, versioned store where subsystems persist their state and read other subsystems' state. The State Repository is the single source of truth for all non-ephemeral system state.

#### 3.2 State Categories

| Category | Contents | Writer(s) | Reader(s) | Persistence |
|----------|----------|-----------|-----------|-------------|
| Hardware Metrics | CPU, RAM, Storage, GPU utilization | Monitors (Hardware Layer) | Capability Model, Resource Observer, Visualization | Ephemeral (rolling window) |
| Capability | Resource budgets, execution envelope | Capability Model, Resource Observer | All layers | Updated on change |
| Execution | Pipeline state, step progress, metrics | Execution Engine | Visualization Manager, Runtime Exp. Generator, Scheduler | Session + Checkpoint |
| Checkpoint | Persisted state snapshots | Checkpoint System | Recovery Manager, Execution Engine (resume) | Persistent (disk) |
| User Session | Workspace, goals, history, preferences | Workspace Manager, Goal Interface | Knowledge Engine (via Observe), Explanation Renderer | Persistent (disk) |
| Knowledge | Rules, scoring functions, templates | Knowledge Base (bundled) | Knowledge Engine | Bundled (read-only at runtime) |
| Visualization | Chart states, rendering data | Visualization Manager | Chart Renderer, Narrative Generator | Session + Checkpoint |
| Decision Log | All decisions with rationale | All subsystems with Decide phase | Explanation Generators, Educational Integrator | Persistent (log) |

#### 3.3 Access Rules

| Rule | Rationale |
|------|-----------|
| **One primary writer per state category** | Prevents write conflicts and ownership ambiguity |
| **Any subsystem can read any category** | Enables autonomous observation |
| **No subsystem may write to its own primary category and read it in the same OEDEO cycle** | Prevents feedback loops within a single cycle |
| **State is append-only; updates create new versions** | Enables audit trail and checkpoint comparison |
| **Ephemeral state uses TTL-based eviction** | Prevents unbounded storage growth |

#### 3.4 State Mutation

- Writes are **atomic** per category (all-or-nothing within a category)
- Writes across categories are **not transactional** (avoid distributed transaction complexity)
- Subsystems must handle eventually consistent reads
- State versions are **monotonic integers** per category

---

### 4. Event Bus

#### 4.1 Purpose

A publish-subscribe channel for lifecycle events that require immediate awareness but not state retrieval. Events are **notifications**, not data transfers.

#### 4.2 Event Types

| Event Category | Examples | Publisher | Subscribers |
|---------------|----------|-----------|-------------|
| Lifecycle | `CHECKPOINT_CREATED`, `STEP_COMPLETED`, `PIPELINE_FINISHED` | Execution Engine | Recovery Manager, Scheduler, Visualization Manager |
| Failure | `OUT_OF_MEMORY`, `TIMEOUT`, `NUMERICAL_ERROR` | Execution Engine, Memory Manager | Recovery Manager |
| Adaptation | `DEGRADATION_STARTED`, `RESOURCE_BUDGET_CHANGED` | Execution Engine | Memory Manager, Visualization Manager |
| User Action | `GOAL_MODIFIED`, `STRATEGY_SELECTED`, `SESSION_PAUSED` | Workspace Manager | Knowledge Engine, Scheduler |
| State | `HARDWARE_CHANGED`, `CAPABILITY_UPDATED` | Resource Observer | Scheduler, Execution Engine |

#### 4.3 Event Rules

| Rule | Rationale |
|------|-----------|
| **Events carry identifiers, not payloads** | Actual data is in State Repository; events just say "something changed" |
| **Event delivery is best-effort** | Subscribers must verify state from Repository on receipt |
| **Event ordering is not guaranteed** | Subscribers must handle out-of-order events |
| **Events have TTL** | Stale events are dropped after bounded time |
| **Subscribers must not produce side effects from events without consulting State Repository** | Ensures consistency between event and state |

#### 4.4 Event Schema (Conceptual)

```
Event:
  id: unique_identifier
  type: event_type_enum
  source: subsystem_id
  timestamp: UTC_millis
  category: state_category_reference
  category_version: integer
  ttl_ms: integer
  payload: {}  // empty for most events; minimal context for events like FAILURE
```

---

### 5. Observation Pattern

#### 5.1 Purpose

The primary mechanism by which autonomous subsystems learn about state changes. Observation is the "O" in OEDEO.

#### 5.2 Observation Strategies

| Strategy | Description | When Used |
|----------|-------------|-----------|
| **Polling** | Subsystem reads State Repository at its cycle frequency | Default for most subsystems |
| **Event-triggered** | Subsystem receives event → reads updated state | Time-sensitive reactions (failure, adaptation) |
| **Reactive subscription** | Subsystem registers interest in a state category | Visualization Manager (needs every update) |

#### 5.3 Observation Rules

| Rule | Rationale |
|------|-----------|
| **Observation must be non-blocking** | A subsystem must never wait for state to appear |
| **Observation is idempotent** | Reading same state twice produces same result |
| **Subsystems define their own observation frequency** | No global clock (per AUTONOMOUS_RUNTIME.md) |
| **Observation must respect resource budgets** | No excessive polling; implement backoff |

---

### 6. Read/Write Responsibility Matrix

| Subsystem | Reads | Writes | Observes Via |
|-----------|-------|--------|-------------|
| Hardware Profiler | Nothing | Capability Model (initial) | Startup trigger |
| CPU Monitor | Nothing | State Repository (cpu_metrics) | Timer |
| Memory Monitor | Nothing | State Repository (memory_metrics) | Timer |
| GPU Abstraction | Nothing | Capability Model (gpu_status) | Startup trigger |
| Storage Monitor | Nothing | State Repository (storage_metrics) | Timer |
| I/O Scheduler | I/O Request Queue | State Repository (io_completion) | Queue event |
| Capability Model | State Repository (all metrics) | State Repository (capability) | Event (metrics updated) |
| Resource Observer | State Repository (all metrics) | State Repository (capability updates) | Timer + Event |
| Knowledge Engine | State Repository (user_session, dataset_profile) | State Repository (strategy, explanations) | User action event |
| Pipeline Planner | State Repository (strategy, capability) | State Repository (pipeline) | Strategy ready event |
| Scheduler | State Repository (pipeline, capability) | State Repository (step_status) | Pipeline ready event |
| Execution Engine | State Repository (step, capability) | State Repository (execution_state, metrics) | Step assigned event |
| Memory Manager | State Repository (memory_metrics, capability) | State Repository (memory_allocation) | Memory pressure event |
| Recovery Manager | Event Bus (failure events) | State Repository (recovery_status) | Failure event |
| Checkpoint System | State Repository (execution_state) | State Repository (checkpoint_list) + Disk | Checkpoint trigger event |
| Visualization Manager | State Repository (execution_state) | State Repository (chart_states) | State change event |
| Workspace Manager | State Repository (user_session) | State Repository (user_session) | User action |
| Goal Interface | State Repository (user_session) | State Repository (goal) | User input |
| Knowledge Exp. Generator | State Repository (strategy, ranking) | State Repository (explanations) | Ranking complete event |
| Runtime Exp. Generator | State Repository (execution_state) | State Repository (runtime_explanations) | Step complete event |
| Chart Narrative Generator | State Repository (chart_states) | State Repository (narratives) | Chart update event |
| Educational Exp. Integrator | State Repository (all explanation categories) | State Repository (session_summary) | Session end event |

---

### 7. Guarantees and Non-Guarantees

| Property | Guaranteed? | Notes |
|----------|-------------|-------|
| Eventually consistent reads | ✅ Yes | State Repository may serve slightly stale data; subsystems must handle |
| Write atomicity per category | ✅ Yes | A write to a category succeeds or fails atomically |
| Cross-category transactions | ❌ No | Not needed; complexity not justified for this architecture |
| Ordered event delivery | ❌ No | Subsystems must check version numbers from State Repository |
| Exactly-once event delivery | ❌ No | At-most-once delivery; subsystems must verify from Repository |
| Bounded observation frequency | ✅ Yes | Each subsystem defines max polling rate |
| State version monotonicity | ✅ Yes | Per-category version numbers never go backward |

---

### 8. Design Decision: Why Three Mechanisms?

| Alternative | Rejected Because |
|-------------|-----------------|
| Single shared database | Creates bottleneck; couples all subsystems to one schema |
| Pure event-driven | Events lost if subscriber not listening; no state history |
| Pure polling | High overhead; sub-second reaction times impossible |
| Direct method calls | Violates subsystem autonomy; creates tight coupling |
| Message broker only | Adds deployment dependency; offline-first concern |

**Three mechanisms chosen because:**
1. **State Repository** provides authoritative state for subsystems that need current values
2. **Event Bus** provides timely notifications without polling overhead
3. **Observation** bridges the gap for subsystems that need their own timing
4. The combination supports all four lifecycle composition patterns from AUTONOMOUS_RUNTIME.md

---

### 9. Updates Required

| Document | Change |
|----------|--------|
| ARCHITECTURE.md | Replace section 6 with refined communication model; add Read/Write Responsibility Matrix |
| AUTONOMOUS_RUNTIME.md | Reference this document for communication details in lifecycle composition patterns |
