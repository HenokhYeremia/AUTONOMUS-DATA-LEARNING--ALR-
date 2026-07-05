# MODULE: I/O Scheduler (HW-06)

## MODULE OVERVIEW

### Purpose
Manage and prioritize I/O request ordering across system modules to ensure predictable and efficient disk access, reduce contention, and respect storage pressure signals without directly executing any I/O operations.

### Scope
Covers read and write request queue management, priority-level assignment (critical, high, normal, low), queue depth regulation, request reordering and merging, back-pressure signaling, and coordination with storage pressure indicators. Does not extend to I/O execution, data transfer initiation, or block device driver interaction.

### Responsibilities
- Accept I/O requests from producer modules with an associated priority level and deadline hint
- Maintain separate queues per priority level (critical, high, normal, low) per storage device or volume
- Reorder and merge compatible requests within queues to maximize sequential access patterns
- Regulate dispatch rate from queues based on observed storage pressure and queue depth limits
- Provide back-pressure signals to request producers when queues exceed configurable depth thresholds
- Coordinate with Storage Monitor (HW-04) to adapt scheduling policy under capacity or performance pressure
- Respect deadline hints for time-sensitive I/O requests (e.g., checkpoint writes, critical reads)
- Expose queue depth, wait times, and throughput statistics for observability
- Preempt lower-priority in-flight dispatches when a critical-priority request is admitted and resources are saturated
- Support fair-share scheduling across multiple request producers when operating under normal pressure

### Non-Responsibilities
- Does not execute, submit, or initiate I/O operations to any storage device
- Does not manage I/O completion or error handling from the storage layer
- Does not allocate or manage data buffers for I/O operations
- Does not perform data transformation, compression, or encryption on I/O payloads
- Does not persist queued requests across module restarts or system reboots

---

## MODULE BOUNDARIES

### Inputs
- I/O request submissions from producer modules (Checkpoint Manager, Dataset Discovery, and other authorized consumers), each containing: operation type (read/write), storage target identifier, byte range or block list, priority level, deadline hint, and producer identifier
- Storage pressure indicators from Storage Monitor (HW-04) — per-device pressure level (normal, warning, critical)
- Queue depth regulation hints from the operating system or storage device layer

### Outputs
- Ordered I/O request dispatch stream to the configured I/O execution layer (requests emitted one at a time or in batches with associated ordering constraints)
- Back-pressure signals to each request producer (pause, slow, resume) reflecting queue depth and pressure conditions per storage target
- Queue statistics (depth per priority level, average wait time, throughput, number of requests merged, number of requests preempted, deadline miss rate) for observability and monitoring

### Dependencies
- Storage Monitor (HW-04) — consumed for per-device pressure indicators to inform scheduling policy adjustments
- Operating system or execution layer I/O dispatch interface — the downstream consumer of scheduled requests (interface only, not the executor of I/O)
- Clock or timer service for deadline tracking and fairness time-slicing

### Dependents
- Checkpoint Manager — submits checkpoint writes and reads; receives back-pressure signals and scheduling guarantees for critical-priority operations
- Dataset Discovery — submits dataset scan reads; receives back-pressure signals and fair-share scheduling under normal pressure
- Any other system module that requires coordinated, prioritized I/O access to storage resources

---

## MODULE STATE

### Owned State
- Per-device priority queues (critical, high, normal, low) — in-memory request lists with ordering and merge metadata
- Per-producer back-pressure state (paused, slowed, normal) — tracks the current back-pressure signal sent to each request producer
- Queue depth limits per priority level and per device — configurable thresholds that trigger back-pressure when exceeded
- Scheduling policy configuration — current policy mode (normal, pressure-adaptive, deadline-driven)
- Dispatch rate limiters per device — tokens or credits regulating how many requests are dispatched per time window
- Merged request tracking — mapping from original requests to merged composite requests for completion notification routing

### Observed State
- Per-device storage pressure level from Storage Monitor (HW-04)
- Current wall-clock time for deadline comparison and fairness accounting
- Producer request submission rates (implicitly observed via queue inflow)

### Transient State
- In-flight dispatch batch being prepared for handoff to the I/O execution layer
- Deadline comparison results during a single scheduling decision cycle
- Merge candidate evaluation results for newly admitted requests
- Preemption decision state (determining whether to suspend a lower-priority dispatch)

### Persistent State
- None. All queues, scheduling state, and back-pressure signals are ephemeral and reconstructed on module initialization. Persistent I/O ordering is not required because pending requests are drained before shutdown or re-queued by producers.

### State Guarantees
- Requests within a given priority level are dispatched in FIFO order with respect to admission time, except when merging or deadline hints justify reordering
- A critical-priority request is dispatched before any pending normal or low-priority request on the same device, subject to in-flight preemption rules
- Back-pressure signals are eventually consistent with queue depth within one scheduling cycle (under 100 ms)
- Queue state is not persisted; producers are responsible for re-submitting requests after module restart or failure
- Merged requests preserve the completion semantics of each constituent request

---

## MODULE EVENTS

### Produced Events
- `SchedulingBackpressure` — raised when a producer's queue depth crosses a configurable threshold for a storage target; payload includes producer identifier, storage target, action (pause / slow / resume), and current queue depth
- `SchedulingPolicyChanged` — raised when the active scheduling policy mode changes (e.g., normal → pressure-adaptive); payload includes previous mode, new mode, and trigger reason
- `DeadlineMissWarning` — raised when a request with a deadline hint is predicted to miss its deadline based on current queue depth and dispatch rate; payload includes request identifier, producer identifier, deadline, and expected dispatch time

### Consumed Events
- `StoragePressure` (from Storage Monitor HW-04) — triggers scheduling policy adjustment (e.g., reduce low-priority dispatch rate when pressure is critical)
- `StorageChanged` (from Storage Monitor HW-04) — triggers re-initialization of per-device queues and dispatch rate limiters when a storage device is added or removed
- System shutdown or module lifecycle pause events — triggers queue drain or suspension

### Event Guarantees
- `SchedulingBackpressure` is emitted at most once per transition; repeated emissions for the same producer-device pair occur only when the back-pressure level changes
- `DeadlineMissWarning` is emitted at most once per request; a warning does not guarantee that the deadline will actually be missed
- All events are delivered asynchronously and non-blocking for the scheduling cycle
- Events are not persisted; consumers that depend on back-pressure signals must handle brief transient states gracefully

---

## MODULE CONTRACTS

### Runtime Contracts
- Scheduling decision cycle (admission, reordering, dispatch selection) completes in under 10 ms under normal load with up to 10 000 queued requests across all producers
- Request admission to queue completes in under 1 ms per request
- Dispatch handoff from queue to I/O execution layer occurs within 5 ms of the scheduling decision
- Back-pressure signal delivery is actionable by the producer within 100 ms of the triggering condition
- Deadline hint evaluation is performed on every scheduling cycle for all queued requests with deadlines

### Quality Contracts
- Critical-priority requests are dispatched before any normal or low-priority request on the same device, with a maximum preemption delay of 50 ms
- Fair-share scheduling across producers at the same priority level ensures no producer is starved for more than 200 ms under normal pressure
- Request merging rate: at least 10 % of compatible sequential requests are merged within the same priority queue under steady load
- Deadline miss rate for requests with deadline hints: less than 1 % when the storage device is operating within normal pressure and the deadline is at least 2× the expected dispatch latency

### Failure Contracts
- If the Storage Monitor is unavailable, the module defaults to the most conservative scheduling policy (treats all devices as warning pressure) until the dependency is restored
- If a producer submits a malformed request (missing required fields, invalid storage target), the request is rejected and an error is returned to the producer; no request is enqueued
- If queue depth exceeds the maximum configured capacity (per-device or per-priority), the oldest non-critical request is dropped and the producer is notified via a back-pressure action=pause signal
- In the event of a scheduling cycle timeout, the current dispatch selection is abandoned; no requests are dispatched until the next successful cycle

### Interaction Contracts
- Request producers must include a valid priority level and may include an optional deadline hint; requests without deadlines are assumed to have no time constraint
- Producers must handle back-pressure signals by pausing or slowing their submission rate; failure to do so may result in request rejection or dropping
- The module guarantees request ordering only within the same storage target; ordering across different devices is not preserved
- Merged requests are dispatched as a single I/O operation; producers receive completion notifications for each constituent request separately as if they had been dispatched individually

---

## MODULE LIFECYCLE

### Initialization
- Create empty priority queues (critical, high, normal, low) for each known storage device
- Configure per-device queue depth limits, dispatch rate limiters, and scheduling policy mode from preset or provided configuration
- Register as a consumer of StorageMonitor events (StoragePressure, StorageChanged)
- Initialize back-pressure state map for all known request producers
- Start the scheduling cycle timer (fixed interval, default: 10 ms)
- Emit a `SchedulingPolicyChanged` event reflecting the initial scheduling policy mode

### Active
- On each scheduling cycle tick:
  - Evaluate current storage pressure per device; adjust dispatch rate limiters and policy mode if needed
  - Check deadline hints for all queued requests; emit DeadlineMissWarning for predicted misses
  - Perform request reordering and merging within each priority queue
  - Select dispatch candidates from non-empty priority queues, respecting priority order and dispatch rate limits
  - Handoff selected requests to the I/O execution layer
  - Update queue statistics and re-evaluate back-pressure signals for each producer
- Respond to StoragePressure events: adjust scheduling policy (e.g., reduce low-priority dispatch rate, increase critical-priority allocation)
- Respond to StorageChanged events: create or destroy per-device queues and rate limiters
- Accept and enqueue new requests from producers throughout the active phase

### Paused
- Stop the scheduling cycle timer; no requests are dispatched
- In-flight dispatches that have already been handed off to the I/O execution layer continue to completion or are managed by the execution layer
- New requests from producers continue to be admitted into queues up to configured depth limits
- StoragePressure and StorageChanged events continue to be consumed and recorded but do not trigger immediate policy changes
- Back-pressure signals are not evaluated or emitted during the paused period

### Recovery
- Resume the scheduling cycle timer
- Re-evaluate storage pressure for all devices from the latest Storage Monitor data
- Apply any policy adjustments that were deferred during the paused period
- Resume dispatching from queues; no requests are reordered retroactively
- Emit updated back-pressure signals to all producers reflecting current queue depths
- Emit a `SchedulingPolicyChanged` event if the policy mode was changed during the pause

### Shutdown
- Dispatch or drain all pending requests in priority order (critical first) within a configurable deadline; any requests that cannot be dispatched within the deadline are returned to producers with a `shutdown_drained` notification
- Stop the scheduling cycle timer and release timer resources
- Unregister from StorageMonitor events
- Discard all queue state, back-pressure state, and statistics
- Permit I/O execution layer handoff completions to drain before module unload completes

---

## MODULE QUALITY

### Performance Expectations
- Scheduling cycle duration: under 10 ms at 10 000 queued requests across all producers
- Request admission latency (submit to enqueue): under 1 ms per request under normal load
- Dispatch handoff latency (decision to execution layer): under 5 ms
- Memory footprint: under 50 MB for queue storage, merge metadata, and state tracking at 10 000 queued requests
- Back-pressure signal evaluation: under 1 ms per producer per scheduling cycle

### Reliability
- Scheduling cycle continues to run despite individual request admission failures or producer errors
- A single misbehaving producer (submitting malformed requests or ignoring back-pressure) does not affect scheduling for other producers
- Deadline hint evaluation is robust against clock adjustments or timer drift
- Module operates correctly with zero producers and zero storage targets (idle state)

### Recoverability
- After a scheduling cycle timeout, the next cycle resumes normally; no partial dispatches are lost
- After a module reset, all queues are emptied and producers are expected to re-submit pending requests; in-flight dispatches handed off before the reset are not affected
- If the Storage Monitor becomes temporarily unavailable, the module operates under conservative pressure defaults and resumes adaptive behavior when the dependency is restored

### Observability
- Exposes per-queue statistics: current depth, average wait time, throughput (requests dispatched per second), number of merges, number of preemptions, and deadline miss rate
- Exposes per-producer back-pressure state (pause, slow, normal) and the triggering queue depth
- Logs every scheduling cycle with duration, count of requests admitted, dispatched, merged, and dropped
- Logs every back-pressure transition with producer identifier, storage target, action, and queue depth
- All logs and statistics include timestamps and are structured for machine parsing

### Explainability
- Every scheduling decision (ordering, merging, preemption, drop) includes a traceable reason (e.g., "merged with adjacent request R-42", "preempted by critical request R-99", "dropped: queue depth exceeded limit")
- Back-pressure signals include the exact queue depth that triggered the action and the threshold that was crossed
- Deadline miss warnings include the predicted dispatch time, the deadline, and the current queue depth for the target device
- Scheduling policy mode transitions include the trigger event and the current storage pressure level

### Extensibility
- Additional priority levels can be added by extending the queue set and updating the dispatch selection rules; no core scheduling logic needs to change
- Alternative scheduling policies (e.g., completely fair, weighted fair queuing, earliest deadline first) can be implemented as pluggable strategy components behind the standard scheduling interface
- Request merge strategies can be extended with additional merge criteria (e.g., logical offset proximity, producer identity) without affecting queue management
- Back-pressure evaluation rules can be customized per producer or per storage target through configuration profiles

---

## MODULE FAILURE MODEL

### Failure Types
- Scheduling cycle timer fires but the cycle fails to complete (hang, exception, deadlock)
- Request admission encounters a malformed or invalid request from a producer
- Queue depth exceeds the configured maximum for any priority level
- Storage Monitor dependency becomes unavailable or returns stale pressure data
- I/O execution layer rejects a dispatched request or becomes unresponsive
- Deadline hint is unreachable due to queue backlog or storage device degradation
- Merge operation produces an incorrect byte range exceeding the original request extents

### Detection
- Scheduling cycle duration is monitored by a watchdog timer; a cycle exceeding 10× the expected duration is flagged as a hang and aborted
- Request validation runs on every admission; malformed requests are detected and rejected with an error code returned to the producer
- Queue depth is checked after every admission and after every dispatch; depth exceeding the configured maximum triggers an alert
- Storage Monitor dependency health is checked on every scheduling cycle via a health probe; unavailability is detected within one cycle
- I/O execution layer rejection is detected when the handoff call returns an error; the request is re-queued or the producer is notified based on the error type
- Deadline feasibility is evaluated on every cycle; an unreachable deadline triggers a `DeadlineMissWarning` (not a failure mode in itself, but a detection mechanism)

### Mitigation
- A scheduling cycle that hangs is aborted and restarted on the next tick; no requests are dispatched from the aborted cycle
- Malformed requests are rejected at admission; the producer receives a structured error response and no request is enqueued
- When queue depth exceeds the maximum, the oldest non-critical request is dropped; the dropped request's producer is notified via a back-pressure signal
- If the Storage Monitor is unavailable, the module defaults to treating all devices as warning pressure; no adaptive policy changes are attempted
- When the I/O execution layer rejects a dispatched request, the request is either re-queued at the same priority (if the rejection is transient) or returned to the producer (if the rejection is permanent)
- Unreachable deadline hints are handled by dispatching the request at the earliest possible opportunity; the deadline is recorded as missed in statistics

### Escalation
- Repeated scheduling cycle hangs (3 consecutive) escalate to the lifecycle manager for potential module reset
- Persistent Storage Monitor unavailability (more than 30 seconds) escalates to the system health aggregator as a dependency failure
- Critical-priority requests that cannot be dispatched within a configurable timeout escalate to the system alert bus
- Queue depth overflow affecting critical requests escalates immediately to the lifecycle manager

### Recovery
- After a scheduling cycle hang, the next cycle resumes normally; the module does not need to restart
- After a module reset, queues are reinitialized as empty; producers re-submit pending requests
- When the Storage Monitor becomes available again, pressure data is re-fetched and policy mode is adjusted accordingly on the next scheduling cycle
- Dropped requests are not automatically re-queued; producers are expected to re-submit based on back-pressure signals
- I/O execution layer transient errors self-recover on the next dispatch attempt; permanent errors require producer intervention

---

## MODULE EXTENSIBILITY

### Extension Points
- Scheduling policy implementation: the core dispatch selection algorithm is replaceable. Alternative policies (e.g., weighted fair queuing, earliest deadline first, completely fair scheduling) can be implemented as strategy classes that conform to the scheduling interface
- Merge strategy implementation: the request merging logic is replaceable. Custom merge rules (e.g., logical byte proximity, producer-specific merge windows, encryption-block alignment) can be plugged in
- Back-pressure evaluation rules: the logic that maps queue depth and pressure level to a back-pressure action can be customized per producer or per storage target via configuration profiles or custom rule modules
- Priority level set: the number and semantics of priority levels can be reconfigured (e.g., adding a "bulk" priority below "low") by extending the queue set and updating the dispatch selection weights

### Customization Rules
- Custom scheduling policies must respect the priority ordering guarantee for critical requests and must not introduce unbounded starvation for any producer
- Merge strategies must not create merged requests that exceed the original request's byte range or alter the logical order of completion notifications
- Back-pressure evaluation rules must define actions for all queue depth ranges; undefined ranges default to `pause`
- Priority level extensions must maintain a total ordering across all levels and must not create circular priorities

### Future Evolution
- Distributed I/O scheduling across multiple nodes can be introduced by extending the scheduling policy interface to accept cluster-wide pressure and queue state
- I/O request classification (random vs. sequential, metadata vs. data) can be added as an additional dimension for scheduling and merging decisions without changing the core queue architecture
- Adaptive dispatch rate control based on observed I/O completion latency (closed-loop feedback) can be added as a new scheduling policy without changing the request admission or queue management interfaces
- Support for I/O fencing and atomic multi-request operations can be introduced as a new request type in the existing priority queue framework

---

## MODULE TESTABILITY

### Verification Objectives
- Requests submitted at different priorities are dispatched in the correct order (critical first, then high, normal, low)
- Requests from different producers at the same priority level receive fair-share dispatch time
- Compatible sequential requests are merged before dispatch
- Back-pressure signals are emitted when queue depth exceeds configured thresholds
- Critical-priority requests preempt lower-priority in-flight dispatches
- Deadline hint evaluation correctly identifies requests at risk of missing their deadline
- Queue depth limits prevent unbounded memory growth
- Module handles zero producers and zero storage targets without errors

### Acceptance Criteria
- Given three requests R1 (critical), R2 (normal), R3 (high) submitted in that order to the same device, the dispatch order is R1, R3, R2
- Given two producers submitting normal-priority requests at equal rates, each producer's requests are interleaved such that neither is starved for more than 200 ms
- Given two adjacent sequential read requests (offset 0–4 KB and offset 4–8 KB), they are merged into a single 8 KB read request
- Given a queue depth exceeding the threshold, a back-pressure signal with action=pause is sent to the producer whose request caused the overflow
- Given a pending normal-priority dispatch and a new critical-priority request, the normal-priority dispatch is preempted within 50 ms
- Given a request with a deadline hint that is unreachable, a `DeadlineMissWarning` event is emitted

### Observable Behaviors
- Dispatch order as a function of submitted request priority and arrival time
- Queue depth over time under varying producer submission rates
- Back-pressure signal timing and duration relative to queue depth changes
- Merge rate as a function of request arrival pattern (sequential vs. random)
- Preemption frequency under mixed-priority workloads
- Deadline miss rate under varying storage pressure conditions

### Runtime Validation
- Module exposes a `/queues` endpoint returning current depth, wait time, and throughput per priority level for each storage target
- A built-in self-check during initialization verifies that all queue data structures are consistent and that the scheduling cycle timer is operational
- Guard assertions in debug builds verify that queue depths are non-negative, merge ranges are valid, and dispatch order respects priority
- Scheduling cycle logs include a verification checksum of queue state before and after each cycle for consistency auditing

---

## MODULE TRACEABILITY

### Architecture Source
- I/O coordination and resource management layer; derived from system architecture requirements for predictable and prioritized storage access across concurrent system activities

### Blueprint Source
- HW-06 module specification; responsibilities and boundaries defined in the hardware services blueprint for I/O scheduling and queue management

### Runtime Source
- I/O request submissions from producer modules (Checkpoint Manager, Dataset Discovery), storage pressure and device change events from Storage Monitor (HW-04), operating system clock or timer service

### Research Objectives
- Prevent I/O contention from degrading checkpoint write performance during concurrent dataset discovery scans
- Enable predictable storage access latency for time-sensitive operations through priority scheduling and deadline awareness
- Provide fair resource sharing across producers to avoid starvation and ensure system-level throughput stability

### Quality Attributes
- Determinism: dispatch order is strictly governed by priority level and admission time; scheduling decisions are reproducible for the same input sequence
- Fairness: equal-priority producers receive comparable dispatch opportunities under normal pressure, with bounded starvation
- Responsiveness: back-pressure signals reach producers within 100 ms of the triggering condition, enabling timely adaptation
- Observability: every scheduling decision, queue transition, and policy change is logged with full context for diagnosis and tuning
