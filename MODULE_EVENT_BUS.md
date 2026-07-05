# MODULE: Event Bus

## MODULE OVERVIEW
### Purpose
Publish-subscribe event routing infrastructure that delivers events from publishers to subscribers with at-most-once semantics, per-publisher ordering, TTL enforcement, and payload schema validation.

### Scope
Owns the transport of events between modules within the Runtime Layer. It does not generate, interpret, or process event payloads.

### Responsibilities
1. Accept event publications from any Runtime Layer module.
2. Route each published event to all subscribers registered for that event type.
3. Enforce at-most-once delivery: each event is delivered zero or one time to each subscriber.
4. Preserve per-publisher event ordering so that events from a single publisher reach subscribers in publication order.
5. Enforce time-to-live (TTL) on every event, discarding expired events before delivery.
6. Validate event payload schema, rejecting events whose payload exceeds 256 bytes or does not conform to the declared schema.
7. Manage subscriber registrations (subscribe, unsubscribe, list).
8. Provide delivery acknowledgements and failure notifications back to the publisher (best-effort).

### Non-Responsibilities
1. Does not generate or emit events on its own initiative.
2. Does not process, transform, enrich, or interpret event payloads.
3. Does not persist events beyond their TTL.
4. Does not guarantee delivery ordering across different publishers.
5. Does not provide exactly-once or at-least-once delivery guarantees.

---

## MODULE BOUNDARIES
### Inputs
- Publish requests containing an event type, a publisher identity, a payload (max 256 bytes), and an optional TTL override.
- Subscribe requests containing a subscriber identity and a list of event types.
- Unsubscribe requests containing a subscriber identity and an optional list of event types (all if omitted).
- List-subscribers query for a given event type.

### Outputs
- Events delivered to subscribers (via callback or channel).
- Delivery acknowledgements returned to the publisher after all subscribers have been served (or TTL expired).
- Error responses for schema violations, TTL override rejection, or invalid subscriber identity.
- Notifications for undeliverable events (e.g., subscriber unavailable).

### Dependencies
- None. Every other module depends on the Event Bus for inter-module communication.

### Dependents
- All Runtime Layer modules (State Repository, Runtime Workspace Manager, Strategy Engine, Execution Engine, Reflection Engine, etc.).
- Any module that requires asynchronous notification of state changes or coordination signals.

---

## MODULE STATE
### Owned State
- Subscriber registry: mapping of event types to sets of subscriber identities.
- Publisher ordering queue: per-publisher FIFO queue of pending events awaiting routing.

### Observed State
- None. The Event Bus does not observe external state; it only transports events produced by others.

### Transient State
- In-flight events being routed to subscribers.
- Backpressure queues when subscribers cannot keep up with publisher throughput.
- Delivery retry state for subscribers that transiently fail.

### Persistent State
- Subscriber registry (persisted across restarts to survive process death).
- Publisher ordering metadata (last routed sequence number per publisher).

### State Guarantees
- **Per-publisher ordering**: events from a single publisher are routed to all subscribers in the order they were published.
- **No cross-publisher ordering**: no ordering guarantee is made between events from different publishers.
- **At-most-once delivery**: no event is delivered more than once to any single subscriber.
- **TTL expiry**: no event is delivered after its TTL has elapsed.

---

## MODULE EVENTS
### Produced Events
- None. The Event Bus transports events but does not produce them.

### Consumed Events
- None. The Event Bus receives publish requests as API calls, not as events.

### Event Guarantees
- N/A — the module does not participate in event production or consumption.

---

## MODULE CONTRACTS
### Runtime Contracts
- Every published event MUST contain a valid event type, a publisher identity, and a payload not exceeding 256 bytes.
- A subscriber MUST acknowledge delivery processing within a configurable timeout to qualify for at-most-once delivery; otherwise the event is dropped for that subscriber.
- TTL SHALL default to a system-configured value unless the publisher provides a valid override (subject to maximum TTL cap).

### Quality Contracts
- Event routing latency (publish to last-subscriber delivery) SHALL be below 5 ms for 99 % of events under nominal load.
- The Event Bus SHALL support at least 500 event publications per second with no more than 1 % dropped due to backpressure.
- Subscriber registration changes SHALL take effect within 1 ms.

### Failure Contracts
- On schema violation, the Event Bus SHALL reject the publication and return a descriptive error to the publisher.
- On subscriber delivery failure, the Event Bus SHALL drop the event for that subscriber (at-most-once semantics) and log the failure.
- On TTL expiry before delivery to all subscribers, the Event Bus SHALL discard the event and notify the publisher of partial delivery.

### Interaction Contracts
- Publishers MUST NOT assume that all subscribers have processed an event upon receiving the acknowledgement; the acknowledgement means the Event Bus has completed its routing pass.
- Subscribers MUST be prepared to receive the same event type from multiple publishers and MUST NOT assume any cross-publisher ordering.

---

## MODULE LIFECYCLE
### Initialization
1. Load subscriber registry from persistent storage.
2. Initialize publisher ordering queues.
3. Set the global TTL default and maximum TTL cap from configuration.
4. Start the TTL expiry sweeper goroutine/task.
5. Enter Active state.

### Active
- Accept publish requests and route events to subscribers.
- Maintain per-publisher ordering queues.
- Sweep and discard expired events at the configured interval.
- Accept subscribe/unsubscribe requests and update the registry.

### Paused
- Buffer incoming publish requests (bounded queue) without routing.
- Continue TTL expiry sweeping so queued events do not outlive their TTL.
- Subscriber registry remains readable; mutations are queued.

### Recovery
1. Rebuild publisher ordering queues from the last persisted metadata.
2. Discard any events that were in-flight but not yet routed to all subscribers (at-most-once semantics preserves no recovery replay).
3. Verify subscriber registry integrity.
4. Resume routing from the buffered publish queue.

### Shutdown
1. Reject all new publish and subscribe requests.
2. Wait for in-flight events to complete routing or expire (with timeout).
3. Flush publisher ordering metadata to persistent storage.
4. Release subscriber registry and queues.

---

## MODULE QUALITY
### Performance Expectations
- Event throughput: minimum 500 publications per second.
- Subscriber fan-out: support up to 50 subscribers per event type with linear latency scaling.
- TTL sweep: a sweep cycle completes within 10 ms for 10 000 queued events.

### Reliability
- Zero duplicate deliveries under normal operation (at-most-once guarantee).
- Subscriber registry is durable across restarts.
- Per-publisher ordering is maintained even under backpressure.

### Recoverability
- Recovery from crash within 1 second by rebuilding queues from persisted metadata.
- No event replay on recovery (consistent with at-most-once semantics).

### Observability
- Exposes metrics: publications per second, deliveries per subscriber, dropped events (by reason: TTL, backpressure, delivery failure), queue depth per publisher.
- Exposes health endpoint: ok, degraded (backpressure active), or failed.

### Explainability
- Every published event has a traceable route: publisher → Event Bus → each subscriber, with timing and outcome logged.
- Every dropped event is logged with a reason code and the affected subscriber identity.

### Extensibility
- New event types can be added without modifying the Event Bus core; any module can publish and subscribe to any type.
- Custom TTL policies can be registered per event type.
- Delivery adapters (e.g., async callback, channel, message queue) are pluggable.

---

## MODULE FAILURE MODEL
### Failure Types
- **Schema violation**: payload exceeds 256 bytes or does not conform to the declared schema.
- **Subscriber unavailability**: subscriber is down or does not acknowledge delivery within timeout.
- **TTL expiry**: event reaches end of life before delivery to all subscribers.
- **Backpressure**: publisher queue exceeds capacity.
- **Registry corruption**: subscriber registry data is inconsistent.

### Detection
- Schema violations are validated synchronously on publish.
- Subscriber unavailability is detected via delivery acknowledgement timeout.
- TTL expiry is detected by the sweeper task comparing event timestamps against current time.
- Backpressure is detected when a per-publisher queue depth exceeds the high-water mark.
- Registry corruption is detected via checksum validation on initialization and periodic integrity checks.

### Mitigation
- Schema violation: event is rejected; publisher is notified; no routing occurs.
- Subscriber unavailability: event is dropped for that subscriber; other subscribers are unaffected.
- TTL expiry: event is discarded; publisher is notified of partial delivery.
- Backpressure: the slowest publisher is rate-limited; operator alert is raised.
- Registry corruption: load the last known good checkpoint; alert operator.

### Escalation
- Repeated subscriber unavailability (three consecutive events to the same subscriber) escalates to Runtime Health Monitor.
- Backpressure persisting beyond 10 seconds escalates to operator alert and triggers throttling of the offending publisher.
- Registry corruption escalates immediately; the Event Bus enters Paused or Recovery state.

### Recovery
- Schema violation: publisher corrects the payload and re-publishes.
- Subscriber unavailability: subscriber recovers and re-subscribes; missed events are not replayed.
- TTL expiry: publisher re-publishes if the event is still relevant.
- Backpressure: publisher reduces publication rate; queue drains automatically.
- Registry corruption: restore from checkpoint; re-register any subscribers that registered since the checkpoint.

---

## MODULE EXTENSIBILITY
### Extension Points
- **Delivery adapter**: register custom delivery mechanisms (in-process callback, channel, external message queue).
- **Payload validator**: inject custom schema validators per event type (payload MUST still respect the 256-byte maximum).
- **TTL policy**: register custom TTL policies that compute TTL dynamically based on event type or publisher.
- **Event type filter**: inject subscriber-side filters to receive only a subset of events within a type.

### Customization Rules
- A custom payload validator MUST NOT raise the 256-byte limit.
- A custom TTL policy MUST NOT override the maximum TTL cap.
- Delivery adapters MUST preserve per-publisher ordering.

### Future Evolution
- Support for event schemas defined via a schema registry (beyond the 256-byte constraint).
- Support for exactly-once delivery semantics (requires persistent subscriber acknowledgement tracking).
- Support for event routing based on payload content (content-based routing).

---

## MODULE TESTABILITY
### Verification Objectives
- Every published event is delivered to all subscribers registered for its type, or the publisher receives a valid failure notification.
- Per-publisher ordering is preserved across all subscribers.
- An event exceeding 256 bytes is rejected with a schema-violation error.
- An event past its TTL is never delivered.
- A subscriber that does not acknowledge delivery causes the event to be dropped for that subscriber only.

### Acceptance Criteria
- Publish → all subscribers receive the event within the latency contract.
- Publish (oversized payload) → error, no delivery.
- Publish (expired TTL) → event discarded, publisher notified.
- Subscribe → subsequent publications of the registered type arrive at the subscriber.
- Unsubscribe → subsequent publications of the type do not arrive at the unsubscribed subscriber.

### Observable Behaviors
- Delivery latency histogram per subscriber.
- Drop rate by reason (TTL, backpressure, subscriber unavailable).
- Per-publisher queue depth over time.

### Runtime Validation
- The Event Bus SHALL periodically publish a heartbeat event to a reserved type and verify that the Runtime Health Monitor receives it (self-test).
- The Event Bus SHALL reject any publish request whose payload fails the 256-byte size check at the boundary.

---

## MODULE TRACEABILITY
### Architecture Source
- Described in the Runtime Layer architecture as the inter-module communication backbone; see EVENT_MODEL.md for the event type catalogue and schema definitions.

### Blueprint Source
- Event type registry and schema constraints specified in EVENT_MODEL.md.
- Delivery and ordering guarantees specified in RUNTIME_INVARIANTS.md.

### Runtime Source
- The module is instantiated as a singleton immediately after the State Repository during Runtime Layer startup.

### Research Objectives
- Supports the research objective of modular observability by enabling decoupled event-driven communication between modules.
- Supports the research objective of fault isolation by preventing event processing failures from cascading across module boundaries.

### Quality Attributes
- **Performance**: low-latency event routing with high throughput designed for inter-module coordination.
- **Reliability**: at-most-once delivery with per-publisher ordering and TTL enforcement prevents event pile-up and stale event processing.
- **Extensibility**: new event types and subscribers are added without modifying the Event Bus core, supporting plug-and-play module integration.
