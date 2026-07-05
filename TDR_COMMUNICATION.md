# TDR: Communication

- **TDR ID:** TDR-COMM-001
- **Status:** Accepted
- **Date:** 2026-07-05
- **Author:** ALR Architecture Team
- **Supersedes:** None

---

## Context

The Autonomous Learning Runtime (ALR) is a multi-language, multi-process system that must coordinate deterministic, observable, and bounded-latency communication across three distinct runtime environments. The system comprises a Rust-based Runtime and Hardware Abstraction Layer, a Python-based Knowledge Layer, and a TypeScript-based User Interface (Tauri desktop application). These three components run on the same physical machine and must exchange state snapshots, event notifications, and bulk data without introducing coupling, hidden dependencies, or unbounded latency.

The ALR operates under the OEDEO (Observe–Evaluate–Decide–Execute–Observe) governance loop, which mandates that every runtime action is observable, every decision is traceable, and no subsystem may bypass the communication architecture by calling another subsystem directly. Communication must therefore be mediated through three and only three mechanisms: the **State Repository**, the **Event Bus**, and the **Observation** channel. These mechanisms must be implemented with technology choices that respect the multi-language nature of the system while maintaining the architectural invariant of zero direct subsystem-to-subsystem calls.

The performance envelope for the ALR targets single-user desktop-class hardware (consumer-grade CPUs, 16–64 GB RAM, SSD storage). No network-reachable server, cloud dependency, or external message broker is permissible. The system must function fully offline after initial installation. Latency requirements vary by domain: in-process Rust communication tolerates microsecond-level latency; cross-process Rust-to-Python communication tolerates low-millisecond latency; Rust-to-TypeScript communication via the Tauri bridge tolerates single-digit milliseconds, dominated by JSON serialization and webview round-trips.

The State Repository is a Rust-owned data structure holding twenty-six discrete state categories, each with exactly one primary writer assigned at architecture time. Writers produce state; readers consume state. The repository must support concurrent reads from any number of subsystems while a single writer updates its assigned category, without blocking unrelated categories. This is a textbook read-write lock pattern at the category level, not at the repository level.

The Event Bus routes approximately twenty-eight distinct event types across the system. Delivery semantics are at-most-once: events may be lost but must never be duplicated. Events carry only identifiers (subsystem, origin, timestamp, event kind, correlation token) with a maximum payload of 256 bytes. Bulk data must never be embedded in events; bulk data travels exclusively through the State Repository or dedicated Arrow IPC transfers. The Event Bus is a pure signalling mechanism.

Observation is a unidirectional channel through which any subsystem may publish structured observations about its internal state for monitoring, debugging, and governance visibility. Observations are not part of the control loop — they are advisory and may be sampled or discarded by the consumer.

---

## Requirements (per domain)

### Domain 1: Rust Runtime ↔ Rust Runtime (in-process)

| Requirement | Specification |
|---|---|
| Latency | < 10 µs per message |
| Throughput | > 1,000,000 messages/sec per channel pair |
| Concurrency | Multiple readers, single writer per state category |
| Delivery | Reliable (no loss within process) |
| Serialization | None — direct memory access |
| Thread safety | Must not require unsafe blocks in application code |
| State Repository access | Category-level locking (not global lock) |
| Event Bus topology | Arbitrary channel mesh; no circular deadlock |

### Domain 2: Rust Runtime ↔ Python Knowledge Layer (cross-process)

| Requirement | Specification |
|---|---|
| Latency | < 5 ms for events; < 50 ms for bulk state transfer |
| Throughput | > 10,000 events/sec; > 100 MB/sec for bulk data |
| Delivery (events) | At-most-once |
| Delivery (state) | Best-effort eventual consistency; snapshot semantics |
| Serialization | Zero-copy for columnar data; minimal copy for events |
| Language bindings | Rust (native) ↔ Python (CPython) |
| Memory model | Shared memory preferred for bulk; socket for events |
| Broker dependency | Zero — no external server |
| Error handling | Graceful degradation on Python process restart |

### Domain 3: Rust Runtime ↔ TypeScript Frontend (Tauri bridge)

| Requirement | Specification |
|---|---|
| Latency | < 10 ms round-trip for invoke commands |
| Throughput | > 1,000 commands/sec |
| Delivery | Reliable (Tauri IPC transport guarantees delivery) |
| Serialization | JSON (Tauri native); potential future switch to MessagePack |
| API surface | Typed invoke commands + emitted events |
| Network | None — local webview only |
| Startup | Bridge initialised at application launch |
| Security | Commands are sandboxed; no arbitrary Rust code from frontend |

---

## Alternatives Evaluated

The following communication technologies were evaluated before arriving at the final decision. Each was assessed against the requirements of all three domains. The evaluation criteria were: latency, throughput, language support, operational complexity (broker requirement), serialisation overhead, ecosystem maturity, alignment with at-most-once delivery, and fitness for an offline single-user desktop application.

### gRPC

gRPC offers strong typed contracts via Protocol Buffers, bidirectional streaming, and mature bindings for Rust (tonic), Python (grpcio), and TypeScript. However, gRPC introduces HTTP/2 overhead that is disproportionate for in-process or local-machine communication. The streaming model requires lifecycle management (stream open/close, keepalive) that adds complexity without benefit for short event signals. gRPC's serialization is efficient but still requires a serialization step for every message; for Rust↔Rust in-process communication this is an unnecessary tax. For the Tauri bridge, gRPC cannot replace the existing Tauri IPC mechanism without rewriting the Tauri core — a non-starter. **Rejected for all three domains.**

### Apache Kafka

Kafka is a distributed event-streaming platform with durable logs, replay capability, and strong ordering guarantees. It is entirely inappropriate for a single-user desktop application. Kafka requires a running server (ZooKeeper/KRaft), imposes multi-millisecond latency floor even for local producers, and consumes significant memory and disk resources. The offline requirement alone disqualifies Kafka. **Rejected for all three domains.**

### RabbitMQ

RabbitMQ is a mature message broker supporting AMQP 0-9-1, MQTT, and STOMP. Like Kafka, it requires a running server process, consumes resources disproportionate to a desktop application, and introduces an additional failure domain. The at-most-once requirement does not justify a broker's delivery guarantees. **Rejected for all three domains.**

### Cap'n Proto

Cap'n Proto is a serialisation framework that enables zero-copy deserialisation by encoding data in a way that allows direct memory access. It has Rust and Python bindings (capnp, pycapnp). While attractive for the Rust↔Python bulk data channel, it lacks the columnar layout and zero-copy cross-process shared memory capabilities that Apache Arrow provides natively. Cap'n Proto also has a smaller community and fewer integrations with numerical/ML tooling (Pandas, NumPy, PyTorch) that the Knowledge Layer depends on. **Rejected in favour of Arrow IPC for bulk data.**

### FlatBuffers

FlatBuffers, by Google, offers zero-copy deserialisation and is optimised for game and mobile contexts. It has Rust and TypeScript support but weak Python bindings. For the Tauri bridge, FlatBuffers could reduce JSON serialisation overhead, but the benefit is marginal for the low message volumes the frontend handles, and it would require a custom Tauri IPC adapter. **Rejected due to weak Python support and marginal benefit over JSON in the Tauri domain.**

### MQTT

MQTT is a lightweight pub/sub protocol designed for IoT. It supports at-most-once QoS level 0, which matches our requirement. However, standard MQTT requires a broker (e.g., Mosquitto), introducing a server dependency. MQTT-over-WebSockets could bridge Rust and TypeScript, but Tauri's built-in IPC is simpler and already available. For Rust↔Python, ZeroMQ provides a similar pub/sub pattern without a broker. **Rejected in favour of ZeroMQ for brokerless pub/sub.**

---

## Decision

The ALR shall use a **three-tier communication architecture** where each domain is served by a technology chosen specifically for its constraints:

| Domain | Technology | Mechanism |
|---|---|---|
| Rust ↔ Rust (in-process) | Rust channels + `Arc<RwLock>` | `std::sync::mpsc`, `crossbeam::channel`, `tokio::sync` for channels; `Arc<RwLock<HashMap<Category, State>>>` for State Repository |
| Rust ↔ Python (cross-process) | Apache Arrow IPC + ZeroMQ | Arrow IPC (memory-mapped shared memory) for state/bulk data; ZeroMQ `PUB`/`SUB` sockets for event signalling |
| Rust ↔ TypeScript (Tauri bridge) | Tauri invoke + Tauri events | `#[tauri::command]` for request–response; `Window::emit` for push events |

### Rust Runtime ↔ Rust Runtime (in-process): Rust Channels and Shared State

The State Repository is implemented as a single Rust struct owned by the Runtime core, wrapped in `Arc<RwLock<Repository>>`. However, to avoid global lock contention, the repository internally partitions state into twenty-six categories, each with its own `RwLock`. A writer acquires the write lock only for its assigned category; readers acquire read locks per category. This design is sometimes called a "striped lock" or "sharded lock" pattern and is well-established in concurrent Rust.

```rust
// Conceptual structure — not production code
struct Repository {
    categories: [RwLock<CategoryState>; 26],
}
```

The Event Bus in the Rust domain is a mesh of typed channels. Each subsystem that produces events of type `E` holds a `mpsc::Sender<E>` or `crossbeam::Sender<E>`. Each subsystem that consumes events holds the corresponding `Receiver`. The bus topology is wired at initialisation time by the Runtime orchestrator, which connects producers to consumers according to the architecture-level event routing table. Deadlock is prevented by ensuring that no subsystem both sends and receives on the same channel in a re-entrant pattern; the OEDEO loop's sequential phase structure (Observe → Evaluate → Decide → Execute → Observe) provides a natural ordering guarantee.

Channel selection within the Rust tier depends on threading model:
- **`std::sync::mpsc`** for simple one-producer, one-consumer channels where the producer does not need to know when the message is received.
- **`crossbeam::channel`** when multiple producers or multiple consumers are required, or when `select!` over multiple channels is needed.
- **`tokio::sync::mpsc`** within async tasks running on the Tokio runtime, ensuring backpressure and cancellation safety.

All channels are bounded. A bounded channel enforces backpressure: if a consumer cannot keep up, the producer blocks (for synchronous channels) or the send fails (for `try_send`), providing a natural throttle. The Runtime health monitor watches channel depths and reports incipient congestion as an Observation.

### Rust Runtime ↔ Python Knowledge Layer: Arrow IPC + ZeroMQ

This domain is the most technically demanding because it crosses process boundaries with different memory managers and runtime models. The decision is to separate concerns: **bulk data travels via Arrow IPC**; **event signals travel via ZeroMQ**.

**Apache Arrow IPC** is chosen for bulk state transfer because:
- Arrow defines a standard columnar memory format that can be shared between processes via memory-mapped files or shared memory without copying.
- The Rust `arrow` crate can write an `Arrow IPC File` or `Arrow IPC Stream` to a memory-mapped region; the Python `pyarrow` library can read the same region with zero-copy access.
- The Knowledge Layer processes state data for learning, inference, and knowledge graph operations. This data is inherently columnar: time series observations, state vectors, embedding matrices. Arrow is the native format for this workload.
- Integration with Pandas, NumPy, and PyTorch is trivial through PyArrow's zero-copy conversion.
- Arrow's schema-on-read design allows the Rust and Python sides to evolve independently as long as they agree on schema contracts (enforced by a shared schema registry in the State Repository metadata).

The data flow for a state transfer is:
1. Rust Runtime produces a new snapshot for a state category (e.g., `SensorReadings`).
2. The Runtime writer serialises the snapshot into an Arrow record batch in a pre-allocated shared memory region (memory-mapped file in `%TEMP%\alr_shm\`).
3. Rust sets a volatile flag (or writes to a ZeroMQ notification socket) to signal "new data available."
4. Python's Knowledge Layer, which has the same shared memory region mapped, reads the new record batch on receiving the signal.
5. The shared memory region is double-buffered to allow the writer to prepare the next snapshot while the reader processes the current one.

**ZeroMQ** is chosen for cross-process event signalling because:
- ZeroMQ is a brokerless messaging library with bindings for Rust (`zmq`) and Python (`pyzmq`).
- The `PUB`/`SUB` socket pattern maps directly to the Event Bus's at-most-once delivery requirement. A publisher sends; zero or more subscribers receive. If a subscriber is not ready, the message is dropped — no queue, no replay. This is the correct semantic for event notifications where missing an occasional event is acceptable.
- ZeroMQ's `TCP` transport is sufficient for localhost communication (no serialisation overhead beyond the ZeroMQ framing layer).
- Latency is consistently below 100 µs for localhost `PUB`/`SUB`, well within the 5 ms requirement.
- No broker, no server, no configuration beyond socket addresses — ZeroMQ sockets are created programmatically.

The Event Bus across the Rust–Python boundary uses a well-known port range (e.g., 5555–5560) reserved for ALR. Each event type may have its own `PUB` socket, or event types may be multiplexed onto a single socket with a topic prefix filter. The decision to multiplex or separate is an operational tuning choice that does not affect the architecture.

Observation data (the third communication mechanism) is carried on a separate ZeroMQ `PUB`/`SUB` socket pair to avoid interference with event signalling traffic. Observations are higher volume but lower priority; they can be sampled or discarded by the subscriber.

### Rust Runtime ↔ TypeScript Frontend: Tauri Invoke and Events

This domain is the simplest because Tauri provides its own IPC bridge between the Rust backend and the webview frontend. No additional dependency is required.

**Tauri invoke commands** (`#[tauri::command]`) handle request–response interactions: the frontend calls `invoke('get_state', { category: 'SensorReadings' })` and receives a JSON-serialised response. These commands are typed on both sides — Tauri generates TypeScript bindings from the Rust command signatures using `tauri::generate_handler!` and the `@tauri-apps/api` package.

**Tauri events** (`Window::emit`) handle push notifications: Rust emits `window.emit("state-changed", payload)` and the frontend subscribes with `listen('state-changed', callback)`. This is used for live visualisation updates, progress notifications, and state change events that the UI must react to in real time.

Serialisation is JSON, handled by `serde_json` on the Rust side and `JSON.parse` on the TypeScript side. For the ALR's frontend traffic volumes (tens to low hundreds of messages per second), JSON is entirely adequate. If profiling shows JSON serialisation to be a bottleneck in the future, a migration to MessagePack or FlatBuffers can be considered without changing the Tauri bridge architecture, because the `#[tauri::command]` interface is serialisation-agnostic at the adapter level.

The Tauri bridge is initialised once at application launch and remains connected for the lifetime of the process. There is no reconnection logic because the webview is in-process; if the webview crashes, the entire application terminates. Error handling on the frontend follows standard Tauri patterns: `invoke` returns a `Promise` that rejects on error, and event listeners receive errors in the callback parameter.

---

## Key Justification

The three-tier decision is justified by a single overarching principle: **each communication domain has fundamentally different constraints, and a single technology cannot optimally serve all three without introducing unnecessary complexity or sacrificing performance.**

### Separation of concerns by domain

- **In-process Rust communication** requires zero serialisation, microsecond latency, and memory-safe concurrency. Rust's standard library and ecosystem channels provide this without any external dependency. Using Arrow IPC or ZeroMQ for in-process communication would add serialisation overhead, increase latency by two orders of magnitude, and introduce unnecessary complexity.

- **Cross-process Rust↔Python communication** is the hardest problem because it spans two runtimes with distinct memory models (Rust's ownership model vs. Python's garbage collector). Arrow IPC solves the bulk data problem with zero-copy shared memory — no existing serialisation framework achieves this for columnar data. ZeroMQ solves the signalling problem with a brokerless pub/sub that respects at-most-once semantics. Attempting to use a single technology for both bulk data and signalling would force a compromise: gRPC would serialise both, adding latency; a message broker would introduce a server dependency; raw TCP sockets would lack pub/sub semantics.

- **Tauri bridge communication** is already solved by Tauri's own IPC layer. Adding an additional technology (e.g., a WebSocket server running alongside Tauri) would duplicate infrastructure, increase the attack surface, and complicate lifecycle management. Tauri's invoke/events model is purpose-built for this exact scenario.

### Alignment with architecture invariants

- **No direct subsystem-to-subsystem calls:** All three mechanisms are mediated — the State Repository via shared state, the Event Bus via channels/sockets, Observation via dedicated pub/sub. No subsystem holds a reference to another subsystem's API.
- **At-most-once delivery:** ZeroMQ PUB/SUB and Rust bounded channels both drop messages when the consumer is not ready. This is the correct semantic for the ALR: events are notifications, not commands.
- **Deterministic, bounded latency:** Bounded channels and shared memory transfers have predictable timing. No garbage collection pauses (Rust), no broker queue buildup, no network retransmission.
- **Observability:** The Event Bus and Observation channels provide explicit, instrumented pathways for monitoring. The State Repository can be introspected through its read locks without affecting writers.

### Ecosystem fit

Arrow is the de facto standard for columnar data in the Python data science and ML ecosystem. Choosing Arrow means the Knowledge Layer can pass data to Pandas, NumPy, PyTorch, and JAX with zero copy, no conversion step, and no additional serialisation. Choosing anything else would force an impedance mismatch at every Python library boundary.

ZeroMQ is the most widely deployed brokerless messaging library, with stable bindings for Rust and Python. It is used in production systems ranging from Jupyter (ZeroMQ is the kernel communication protocol) to high-frequency trading systems. Its maturity and simplicity provide confidence that it will not become a maintenance burden.

---

## Consequences

### Positive consequences

1. **Optimal performance per domain:** Each communication path uses the technology best suited to its latency, throughput, and serialisation requirements. No domain pays the cost of a general-purpose transport.

2. **Reduced dependency surface:** Three technologies (Rust channels, Arrow IPC, ZeroMQ) cover all three domains. Tauri IPC is already present. No external server or broker is introduced.

3. **Clear ownership boundaries:** The State Repository is a Rust-owned resource; Python reads from shared memory; TypeScript reads through Tauri commands. Each language's runtime manages its own memory with no cross-heap references.

4. **Future-proofing for columnar ML pipelines:** Arrow IPC directly supports the Knowledge Layer's anticipated workload: time-series analysis, embedding lookups, tensor operations, and graph analytics.

5. **Minimal code in the critical path:** The Rust↔Rust path has zero serialisation or framing overhead. The Rust↔Python path serialises only at the Arrow IPC boundary (zero-copy at read time). The Tauri bridge serialises JSON, which is unavoidable when crossing from native to web runtime.

### Negative consequences

1. **Three technologies to maintain:** Each of the three domains has its own library, API patterns, and failure modes. Developers must be familiar with Rust channels, Arrow IPC, ZeroMQ, and Tauri IPC. This raises the onboarding cost.

2. **Memory management complexity for shared memory:** Arrow IPC via memory-mapped files requires careful lifecycle management — ensuring the writer does not overwrite a region the reader is still accessing, and cleaning up shared memory segments on crash. Double-buffering mitigates this but adds complexity.

3. **No cross-process ordering guarantees:** ZeroMQ's at-most-once delivery means that events may arrive out of order, or not at all, across the Rust↔Python boundary. The ALR architecture handles this through the State Repository's snapshot semantics (state is authoritative; events are advisory), but subsystem implementations must not rely on event ordering.

4. **Port reservation:** ZeroMQ sockets use TCP ports (5555–5560). Port conflicts with other applications are possible, though unlikely on a desktop machine. The ALR should attempt binding and fall back to an alternative port range, logging the chosen ports for diagnostics.

5. **Debugging and tracing overhead:** With three communication mechanisms, distributed tracing becomes more complex. Each mechanism has its own observability hooks — channel depths for Rust channels, ZeroMQ monitoring sockets, Tauri event timestamps. A unified tracing layer (e.g., `tracing` crate with OpenTelemetry export) is recommended but not yet decided.

---

## Migration Strategy

The ALR is a greenfield project; there is no legacy communication infrastructure to migrate from. However, the following staged approach applies as the system evolves from prototype to production:

### Phase 1 (current prototype)
- Rust channels and `Arc<RwLock>` for all in-process communication.
- Tauri invoke/events for the frontend bridge (Rust↔TypeScript).
- Python stub that communicates via stdin/stdout JSON (temporary; replaced in Phase 2).

### Phase 2 (integration)
- Introduce ZeroMQ for Rust↔Python event signalling. The stdin/stdout JSON bridge is removed.
- Implement Arrow IPC for bulk state transfer. Python Knowledge Layer gains access to live state snapshots.

### Phase 3 (optimisation)
- Profile channel contention in the State Repository. If global `Arc<RwLock>` becomes a bottleneck, migrate to per-category locking (category-level sharding).
- Evaluate ZeroMQ socket multiplexing vs. per-event-type sockets. Tune buffer sizes and high-water marks.
- Consider MessagePack for Tauri invoke serialisation if JSON proves too slow for the UI update rate.

### Phase 4 (hardening)
- Add health monitoring for all three communication pathways.
- Implement crash recovery for the Python process: ZeroMQ subscription reconnection; shared memory cleanup on restart.
- Formalise the schema registry for Arrow IPC to ensure forward and backward compatibility.

No phase requires rewriting the communication architecture; each phase refines an existing mechanism within the three-tier structure.

---

## Rejected Alternatives

This section expands on the alternatives evaluation with specific rejection rationale for each technology not selected.

| Technology | Rejected for | Rationale |
|---|---|---|
| **gRPC** | All domains | HTTP/2 overhead; streaming lifecycle complexity; cannot replace Tauri IPC; unnecessary serialisation for in-process. |
| **Apache Kafka** | All domains | Requires server; multi-millisecond latency floor; resource-heavy; violates offline requirement. |
| **RabbitMQ** | All domains | Requires server; introduces broker failure domain; at-most-once does not justify broker guarantees. |
| **Cap'n Proto** | Rust↔Python bulk | Lacks columnar layout; weaker Python ecosystem; no zero-copy cross-process shared memory. |
| **FlatBuffers** | Rust↔Python bulk; Tauri | Weak Python bindings; marginal benefit over JSON for frontend; custom Tauri adapter required. |
| **MQTT** | Rust↔Python signalling; Tauri | Requires broker (Mosquitto); ZeroMQ provides equivalent pub/sub without broker. |
| **Protocol Buffers (protobuf)** | All domains | Serialisation step required; no zero-copy; gRPC dependency if used with streaming. |
| **WebSockets (raw)** | Rust↔TypeScript | Tauri IPC already provides the same semantics with tighter integration; raw WebSockets would duplicate lifecycle management and introduce separate port. |
| **Unix domain sockets** | Rust↔Python (Windows) | Not portable to Windows (ALR target). ALR must support Windows as a first-class platform. |
| **Named pipes** | Rust↔Python | Windows-specific; no Linux/macOS portability; less ecosystem support than ZeroMQ. |
| **Redis Pub/Sub** | Rust↔Python signalling | Requires Redis server; violates offline/no-broker requirement. |
| **D-Bus** | All domains | Linux-specific; no Windows support; designed for desktop IPC, not columnar data transfer. |
| **Shared memory (raw, via `shm_open`)** | Rust↔Python bulk | Arrow IPC is built on shared memory but provides schema, zero-copy columnar access, and language bindings; raw shared memory would require reimplementing Arrow's capabilities in-house. |

---

## Architecture Traceability

| Architecture element | Technology mapping | Verified invariant |
|---|---|---|
| State Repository | Rust `Arc<RwLock<ShardedState>>`; Arrow IPC for cross-process snapshots | Category-level locking; one primary writer per category |
| Event Bus | Rust channels (in-process); ZeroMQ PUB/SUB (cross-process); Tauri events (frontend) | At-most-once delivery; ≤256 byte payload; identifiers only |
| Observation | Rust `crossbeam::broadcast` (in-process); ZeroMQ PUB/SUB (cross-process, separate socket range) | Advisory; sampled or discarded; no control-loop impact |
| OEDEO loop governance | All communication mediated through the three mechanisms | No direct subsystem-to-subsystem calls |
| Multi-language boundary | Arrow IPC (Rust↔Python state); ZeroMQ (Rust↔Python events); Tauri IPC (Rust↔TypeScript) | Each language runtime owns its memory |
| Bounded latency | Bounded channels (in-process); ZeroMQ high-water mark (cross-process); JSON serialisation time (Tauri) | No operation blocks indefinitely |
| Offline operation | No broker, no server, no network dependency | All IPC is localhost or in-process |
| At-most-once delivery | Rust `try_send` / bounded channel drop; ZeroMQ PUB/SUB (no queue for slow subscribers) | Duplicate-free; loss acceptable |

---

## References

1. Apache Arrow IPC Specification — https://arrow.apache.org/docs/format/Columnar.html#serialization-and-interprocess-communication-ipc
2. ZeroMQ Guide (zguide) — https://zguide.zeromq.org/
3. Tauri IPC Documentation — https://v2.tauri.app/develop/calling-rust/
4. Rust `std::sync::mpsc` — https://doc.rust-lang.org/std/sync/mpsc/
5. Crossbeam Channels — https://docs.rs/crossbeam/latest/crossbeam/channel/
6. ALR Architecture Overview (TDR-ARCH-001) — State Repository category definitions and primary writer assignment table
7. OEDEO Loop Specification (TDR-OEDEO-001) — Phase ordering and communication window definitions
8. ALR Event Catalogue (TDR-EVENTS-001) — Complete event type registry with payload schemas

---

*This Technology Decision Record is a living document. Updates to the communication architecture must be reviewed by the ALR Architecture Team and recorded as amendments with new TDR-COMM identifiers.*
