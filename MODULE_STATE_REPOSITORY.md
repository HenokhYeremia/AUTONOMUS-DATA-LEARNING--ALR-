# MODULE: State Repository

## MODULE OVERVIEW
### Purpose
Central state store for all runtime state categories, providing append-only versioning, snapshot isolation for readers, and enforcement of the one-primary-writer rule.

### Scope
Owns the storage and retrieval of all runtime state across every module. It is the single source of truth for state but does not interpret or own any domain-level state itself.

### Responsibilities
1. Provide a unified storage interface for all runtime state categories.
2. Enforce the one-primary-writer rule so that only one module may write a given state category at a time.
3. Maintain append-only version history for every state mutation.
4. Deliver snapshot-isolated reads so that readers see a consistent point-in-time view.
5. Support efficient state queries by identifier, category, and version.
6. Expose change notifications so that subscribers can observe state transitions.
7. Guarantee write atomicity for each state mutation.
8. Reject writes that violate schema or writer-ownership constraints.

### Non-Responsibilities
1. Does not interpret, validate semantically, or derive meaning from stored state.
2. Does not generate state entries on its own initiative.
3. Does not perform cross-state consistency checks beyond writer ownership.
4. Does not manage state lifecycle (expiry, archiving) — that belongs to owning modules.
5. Does not expose state directly to the User Layer.

---

## MODULE BOUNDARIES
### Inputs
- Write requests bearing a state category, writer identity, payload, and parent version.
- Read requests bearing a state category, optional identifier, and optional version (or "latest").
- Subscribe/unsubscribe requests for state-change notifications.
- Snapshot requests for a full point-in-time view of one or more categories.

### Outputs
- Acknowledged write receipts with new version identifiers.
- Retrieved state snapshots or individual entries.
- Error responses for ownership violations, version conflicts, or schema mismatches.
- Change-notification signals routed to registered subscribers.

### Dependencies
- None. Every other module depends on the State Repository.

### Dependents
- All Runtime Layer modules (Event Bus, Runtime Workspace Manager, Strategy Engine, Execution Engine, Reflection Engine, etc.).
- Any infrastructure component that requires durable state storage.

---

## MODULE STATE
### Owned State
- The repository owns no domain-level state. It owns only the storage infrastructure itself: version logs, reader snapshots, writer locks per category, and subscriber registrations.

### Observed State
- None. The repository does not observe external state; it is the substrate on which all state is stored.

### Transient State
- Active write transactions that have not yet been committed.
- In-memory snapshot caches for active readers.
- Pending subscriber notification queues.

### Persistent State
- Append-only version history for every state category.
- Writer-ownership registry mapping each category to its current primary writer.
- Subscriber registry for change-notification routing.

### State Guarantees
- **Write atomicity**: every write is all-or-nothing.
- **Read isolation**: readers always see a consistent snapshot as of the requested version.
- **Version linearity**: within a category, versions form a strict total order.
- **Ownership exclusivity**: only the registered primary writer may mutate a category.
- **Durability**: committed writes survive process restarts (backed by persistent store).

---

## MODULE EVENTS
### Produced Events
- None directly. State changes are observable via the subscriber notification mechanism but are not emitted as routed events on the Event Bus.

### Consumed Events
- None. The repository does not consume events.

### Event Guarantees
- N/A — the module does not participate in event production or consumption.

---

## MODULE CONTRACTS
### Runtime Contracts
- Every write request MUST include a valid category, writer identity, and parent version.
- A read request without an explicit version returns the latest committed snapshot.
- The repository SHALL reject any write whose parent version does not match the current head of the category.

### Quality Contracts
- Write latency SHALL be below 10 ms in the average case under nominal load.
- Read latency for latest-version requests SHALL be below 5 ms for any single-entity read.
- The repository SHALL support at least 1000 concurrent readers with no degradation of isolation guarantees.

### Failure Contracts
- On version conflict, the repository SHALL return a clear conflict error with the current head version.
- On ownership violation, the repository SHALL reject the write and report the registered writer.
- On storage backend failure, the repository SHALL fail open for reads (serve cached snapshots) and fail closed for writes.

### Interaction Contracts
- Writers MUST register before their first write and MUST use the same identity for all subsequent writes.
- Readers MUST NOT hold snapshots across an indefinite wall-clock period; snapshots are best-effort and may be invalidated after a configured timeout.

---

## MODULE LIFECYCLE
### Initialization
1. Load persistent version logs from the storage backend.
2. Rebuild the writer-ownership registry.
3. Initialize subscriber registrations.
4. Validate version-log integrity (no gaps or corrupt entries).
5. Enter Active state.

### Active
- Accept writes and reads under the contracts above.
- Maintain append-only version log.
- Broadcast change notifications to subscribers.
- Enforce writer ownership and version ordering.

### Paused
- Suspend write acceptance; continue serving read-only snapshots.
- Queue incoming write requests (bounded queue) for later processing.
- Maintain subscriber registrations; defer notifications until active.

### Recovery
1. Replay the append-only log from the last known good checkpoint.
2. Discard any partially committed writes.
3. Rebuild in-memory indices and caches.
4. Verify writer-ownership consistency against the recovered log.
5. Resume accepting reads; accept writes only after full recovery.

### Shutdown
1. Reject all new write and read requests.
2. Flush any pending write transactions to persistent storage.
3. Persist version-log metadata.
4. Notify subscribers of impending shutdown.
5. Release all locks and caches.

---

## MODULE QUALITY
### Performance Expectations
- Write throughput: minimum 10 000 mutations per second per category.
- Read throughput: minimum 100 000 isolated reads per second.
- Snapshot creation: under 50 ms for a category with up to 10 000 entries.

### Reliability
- Zero silent data corruption. Every read returns data that exactly matches the corresponding committed write.
- No single-point-of-failure within the storage backend; the module supports backend redundancy.

### Recoverability
- Full recovery from persistent log within 5 seconds under normal conditions.
- Partial recovery (read-only mode) within 2 seconds.

### Observability
- Exposes metrics: write/read latency histograms, version-log depth, active reader count, writer-ownership table.
- Exposes health endpoint: ok, degraded (read-only), or failed.

### Explainability
- Every write carries a parent version, writer identity, and timestamp, forming a fully auditable lineage.
- Every rejection includes a machine-readable reason code and human-readable explanation.

### Extensibility
- New state categories can be added without modifying the repository core.
- Custom serialization can be injected per category via a registry.
- Notification subscribers are pluggable; no core change required to add a new subscriber type.

---

## MODULE FAILURE MODEL
### Failure Types
- **Version conflict**: write attempted with stale parent version.
- **Ownership violation**: write attempted by non-primary writer.
- **Storage backend failure**: persistent store unavailable or corrupt.
- **Schema violation**: write payload does not conform to category schema.
- **Resource exhaustion**: version log exceeds allocated capacity.

### Detection
- Version conflicts and ownership violations are detected synchronously at write time via the writer-ownership registry and version-head comparison.
- Storage failures are detected via health checks and write-time errors from the backend.
- Schema violations are detected via a pluggable validator invoked before write commit.

### Mitigation
- Version conflict: return current head version to the caller for retry.
- Ownership violation: reject; log incident; alert operator.
- Storage failure: switch to read-only snapshot mode; buffer writes up to a configured limit.
- Schema violation: reject with a descriptive error; no state mutation is performed.
- Resource exhaustion: reject new writes; alert operator; trigger archival workflow.

### Escalation
- A recurring ownership violation escalates to an operator alert after three occurrences within one minute.
- Storage backend failure escalates immediately to the Runtime Health Monitor.
- Resource exhaustion escalates when capacity drops below 10 % of the limit.

### Recovery
- Version conflict: caller re-reads the latest state and re-issues the write.
- Ownership violation: operator reassigns writer ownership or corrects the offending module.
- Storage failure: restore backend from redundant copy; replay buffered writes.
- Schema violation: fix the caller's write payload; no automated recovery.
- Resource exhaustion: trigger archival; if insufficient, escalate for capacity planning.

---

## MODULE EXTENSIBILITY
### Extension Points
- **Category schema validators**: plug in per-category validation logic.
- **Serializer/deserializer**: inject custom serialization per state category.
- **Notification subscriber**: register new subscriber types without altering core dispatch.
- **Backend adapter**: swap the persistent storage backend via a defined interface.

### Customization Rules
- All extensions MUST be registered before the module enters Active state.
- An extension MUST NOT compromise writer-ownership exclusivity or version linearity.
- Custom validators MUST be pure functions with no side effects on state.

### Future Evolution
- Support for multi-category atomic writes (batch transactions).
- Support for time-to-live (TTL) expiration of state entries.
- Support for cross-category read snapshots in a single operation.

---

## MODULE TESTABILITY
### Verification Objectives
- Every write that passes validation is durably recorded and assigned a monotonically increasing version.
- A read returns exactly the data that was last committed for the requested version.
- A write from a non-owner is always rejected.
- A write with a stale parent version is always rejected with the current head version.
- Two concurrent readers of different versions see correct, independent snapshots.

### Acceptance Criteria
- Write → read-after-write returns committed data (immediate consistency within a category).
- Ownership violation → error, no state mutation.
- Version conflict → error with current head version in the response.
- Storage backend offline → reads served from snapshot cache, writes rejected.
- Concurrent readers (100) all receive correct isolated snapshots.

### Observable Behaviors
- Write latency histogram (p50, p95, p99).
- Rejection counters by failure type (version conflict, ownership violation, schema violation).
- Snapshot staleness: maximum wall-clock time a snapshot has been served since the last write.

### Runtime Validation
- The module SHALL run a self-check on initialization that writes a known value to a test category and reads it back.
- The module SHALL periodically verify the append-only log integrity via checksum.
- The module SHALL validate at runtime that every incoming write carries a valid parent version.

---

## MODULE TRACEABILITY
### Architecture Source
- Described in the Runtime Layer architecture as the central state store; see STATE_FLOW.md for the state categories and their ownership.

### Blueprint Source
- State-category registry specified in STATE_FLOW.md.
- Writer-ownership rules specified in RUNTIME_INVARIANTS.md.

### Runtime Source
- The module is instantiated as a singleton within the Runtime Layer and is the first module activated at startup.

### Research Objectives
- Supports the research objective of auditability by providing an append-only, versioned lineage for all state mutations.
- Supports the research objective of determinism by enforcing writer ownership and version ordering.

### Quality Attributes
- **Consistency**: append-only versioning and snapshot isolation guarantee linearizable state access per category.
- **Durability**: all committed writes survive restart via the persistent backend.
- **Performance**: designed for high-throughput concurrent reads with minimal write latency.
