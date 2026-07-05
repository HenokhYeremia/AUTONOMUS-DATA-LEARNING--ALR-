# Engineering Work Breakdown: Autonomous Learning Runtime (ALR)

> **Version:** 1.0  
> **Status:** FINAL  
> **Document Classification:** Engineering Planning  
> **Architecture Baseline:** FROZEN — all decisions locked as of 2026-07-05  
> **Implementation Horizon:** 36 weeks  
> **Module Count:** 32  
> **Layer Count:** 4  
> **Language Count:** 3 (Rust, Python, TypeScript)  
> **Associated Documents:** VISION.md, PHILOSOPHY.md, ARCHITECTURE.md, RUNTIME.md, MODULES.md, TECHNOLOGY_DECISIONS.md

---

## 1. Purpose

### Why Formal Work Breakdown Is Essential for Engineering Estimation and Tracking

The Autonomous Learning Runtime (ALR) is a multi-layer, polyglot system that spans low-level concurrent state management in Rust, data-intensive knowledge pipelines in Python, and an interactive desktop surface in TypeScript via Tauri. A system of this complexity — 32 modules across 4 layers — cannot be built reliably without a disciplined decomposition of work into measurable, assignable, and estimable units.

This Engineering Work Breakdown Structure (EWBS) serves the following critical functions:

**Estimation Rigor.** High-level estimates such as "it will take about nine months" are insufficient for staffing, budgeting, and milestone planning. By breaking every capability into features, and every feature into concrete tasks with person-day effort figures, the team obtains a bottom-up aggregate that can be validated against top-down timeline constraints. The total of approximately 320 person-days, distributed across a team of four, yields roughly 16 weeks of calendar time, which fits comfortably within the 36-week implementation horizon — providing a 55% contingency buffer for research spikes, bug fixes, code review iteration, and unanticipated integration challenges.

**Dependency Identification.** The EWBS surfaces implicit sequencing constraints. For example, the IPC Bridge (Epic 3, Capability 3.3) cannot be completed until the Event Bus (Epic 2, Capability 2.2) exposes its publisher/subscriber interface in Rust and the Arrow schema contracts are agreed. Similarly, the Execution View with living charts (Feature 4.2.4) depends on the Observable Plot chart library (Feature 4.3.1) being available. These dependencies are not hypothetical — they determine the critical path and inform sprint planning across all three language tracks.

**Accountability and Ownership.** Each feature in this document maps to a discrete scope of work that can be assigned to an individual engineer or a small pair. The capability grouping enables a tech lead to own an entire vertical slice — for instance, the Knowledge Engine (Epic 3) can be owned by a Python specialist who coordinates with the Rust runtime lead on the IPC boundary.

**Progress Tracking.** Without a work breakdown, progress is subjective: "the runtime is 60% done" means different things to different stakeholders. With this EWBS, progress is measured at the feature and task level. A feature is either not started, in progress, completed, or verified. A capability is complete when all its features are verified. An epic is complete when all its capabilities are verified. This objective measurement eliminates guesswork and provides reliable status to program management.

**Risk Containment.** The complexity rating (SIMPLE, MODERATE, COMPLEX) assigned to every feature signals where the team should invest additional review effort, spike time, or pair-programming bandwidth. The 16 features rated COMPLEX (approximately 44% of all features) are the primary risk drivers and should receive the most rigorous design review and the earliest prototyping.

**Change Management.** Because all architecture documents are FROZEN, the EWBS serves as the single source of truth for *what* must be built. Any proposed change to scope must be evaluated as a delta against this baseline — adding a feature, increasing an effort estimate, or reclassifying complexity — and must be approved through the Engineering Change Control process. This prevents scope creep from eroding the 36-week timeline.

**Resource Levelling.** With work decomposed by language and capability, the EWBS enables the team lead to balance workloads across the Rust, Python, and TypeScript tracks week by week. For example, while the Rust team is building the State Repository (Weeks 1–4), the Python team can begin the Dataset Pipeline (which has no Rust dependency), and the TypeScript team can scaffold the Desktop Shell. This parallelism is essential to meeting the 36-week target.

**Communication with Non-Engineering Stakeholders.** The EWBS translates technical complexity into language that program managers, executives, and partner teams can understand: feature counts, effort days, and complexity ratings. It provides a credible answer to the question "when will it be done?" and a framework for explaining what must be sacrificed if the timeline must be shortened.

In summary, this document is not a bureaucratic artifact. It is the operational backbone of the ALR engineering effort — the map that tells every team member where they are going, how they will get there, and how everyone will know when they have arrived.

---

## 2. Work Breakdown Structure

### Epic 1: Foundation Infrastructure

> **Owner:** Infrastructure Lead  
> **Languages:** Rust, Python, TypeScript (toolchain), YAML/GraphQL (CI/CD)  
> **Dependencies:** None (this epic is the dependency for all others)  
> **Timeline:** Weeks 1–4  
> **Risk:** LOW — well-understood tooling, mature ecosystem

**Rationale:** Before any runtime code can be written, the team must establish a reproducible build environment, consistent tooling across all three languages, a monorepo structure that supports cross-language coordination, and a CI/CD pipeline that automates validation on every commit. Skimping on foundation infrastructure leads to the "works on my machine" syndrome that erodes velocity throughout the project.

---

#### Capability 1.1: Build System
**Complexity:** MEDIUM  
**Description:** Establish hermetic, reproducible build pipelines for all three languages, orchestrated through Turborepo with a single `build` command that produces all artifacts.

##### Feature 1.1.1: Rust toolchain setup
- **Tasks:** 3
- **Effort:** 2 days
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Install rustup, pin nightly toolchain version, configure `rust-toolchain.toml` at repository root
  - Task 2: Create workspace `Cargo.toml` with workspace-level metadata and profile configuration (dev, release, profiling)
  - Task 3: Configure `cargo-make` or `cargo-nextest` integration, verify `cargo build --workspace` succeeds with zero warnings
- **Exit Criteria:** `cargo build` from clean checkout produces all Rust binaries in under 5 minutes

##### Feature 1.1.2: Python toolchain setup
- **Tasks:** 2
- **Effort:** 1 day
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Create `pyproject.toml` with Poetry or PDM for dependency management, pin Python 3.11+, configure virtual environment convention
  - Task 2: Create development `requirements-dev.txt` or equivalent with linting (Ruff), type checking (Pyright), formatting (Black), and pre-commit hooks
- **Exit Criteria:** `poetry install` (or equivalent) produces a functioning virtual environment with all development dependencies

##### Feature 1.1.3: TypeScript toolchain setup
- **Tasks:** 2
- **Effort:** 1 day
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Initialize package with `tsconfig.json` (strict mode), ESLint flat config, Prettier config
  - Task 2: Configure Vite for the SolidJS application and `tsc --noEmit` for type checking in CI
- **Exit Criteria:** `npm run typecheck` passes on empty project

##### Feature 1.1.4: Turborepo monorepo scaffold
- **Tasks:** 4
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Initialize Turborepo at workspace root with `turbo.json` defining pipeline for `build`, `test`, `lint`, `typecheck`
  - Task 2: Create workspace folder structure: `rust/`, `python/`, `ts/`, `packages/`, `crates/`, `docs/`
  - Task 3: Configure cross-workspace task dependencies (e.g., `python:build` depends on `rust:build` for native bindings)
  - Task 4: Add remote caching configuration (local filesystem cache, optional S3-compatible remote)
- **Exit Criteria:** `turbo run build` builds all three language targets in correct order

##### Feature 1.1.5: CI/CD pipeline
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Create GitHub Actions workflow for pull request validation (lint, typecheck, build, test on Windows, macOS, Linux)
  - Task 2: Create GitHub Actions workflow for merge-to-main (full build, all tests, artifact publication to staging)
  - Task 3: Configure caching layer for Rust `target/`, Python virtual environments, and `node_modules`
  - Task 4: Add matrix strategy for Rust (stable, nightly), Python (3.11, 3.12), Node.js (20, 22)
  - Task 5: Add concurrency gates and status badge generation for repository README
- **Exit Criteria:** Each workflow completes in under 20 minutes; failure on any step blocks merge

---

#### Capability 1.2: Testing Infrastructure
**Complexity:** MEDIUM  
**Description:** Establish language-specific test harnesses plus a cross-language integration test framework that validates contracts at the boundaries between Rust, Python, and TypeScript.

##### Feature 1.2.1: Rust test harness
- **Tasks:** 3
- **Effort:** 2 days
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Configure `cargo-nextest` for parallel test execution and JUnit XML output
  - Task 2: Create test utility crate (`test_utils`) with shared test helpers, mock event bus, and in-memory state repository
  - Task 3: Set up code coverage with `tarpaulin` or `llvm-cov` and integrate with CI artifact upload
- **Exit Criteria:** `cargo nextest run --workspace` executes all tests and produces coverage report

##### Feature 1.2.2: Python test harness
- **Tasks:** 2
- **Effort:** 1 day
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Configure `pytest` with plugins: `pytest-cov`, `pytest-xdist` (parallel), `pytest-asyncio`
  - Task 2: Create `conftest.py` with fixtures for dataset pipeline mock data, IPC client mock, and temporary directory management
- **Exit Criteria:** `pytest --cov --xdist auto` executes all tests and produces coverage XML

##### Feature 1.2.3: TypeScript test harness
- **Tasks:** 2
- **Effort:** 1 day
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Configure Vitest with React Testing Library (or Solid Testing Library), `happy-dom` or `jsdom` environment
  - Task 2: Create test utility module with mock Tauri IPC invoke, fake event stream, and chart canvas stub
- **Exit Criteria:** `vitest run` executes all tests with coverage output

##### Feature 1.2.4: Cross-language integration test framework
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Design test scenario manifest format (YAML) that describes multi-step, multi-language test scenarios
  - Task 2: Build test orchestrator binary (Rust) that launches Python IPC server, Tauri application, and coordinates test steps
  - Task 3: Build assertion library for cross-language contract checks (Arrow schema conformance, event ordering, state consistency)
  - Task 4: Create reusable test scenarios: startup sequence, OEDEO cycle with Python recommendation, checkpoint-and-restore across languages
  - Task 5: Integrate with CI as a separate workflow step that runs only when all language-specific tests pass
- **Exit Criteria:** At least 5 end-to-end scenarios pass in CI; a failing scenario produces actionable diagnostic output

---

### Epic 2: Core Runtime (Rust)

> **Owner:** Rust Runtime Lead  
> **Languages:** Rust (all capabilities in this epic)  
> **Dependencies:** Epic 1 (toolchain, test harness)  
> **Timeline:** Weeks 3–18  
> **Risk:** HIGH — concurrent state management, unsafe-free FFI boundaries, performance-critical code

**Rationale:** The Core Runtime is the heart of ALR. It owns all system state, enforces invariants, drives the Observe-Execute-Decide-End-Observe (OEDEO) cycle, manages execution of learning steps, schedules work, checkpoints and restores state, handles recovery from failures, monitors hardware resources, and provides the substrate for all higher-level functionality. It is implemented in Rust for memory safety, zero-cost abstractions, and predictable performance under concurrent load. This epic contains 9 capabilities and 32 features — the largest single body of work in the project.

---

#### Capability 2.1: State Repository
**Complexity:** COMPLEX  
**Description:** Thread-safe, append-only versioned store for all runtime state categories, enforcing category-level one-writer semantics and snapshot isolation for readers. The State Repository is the single source of truth for the entire ALR system.

##### Feature 2.1.1: State category registry
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Design and implement `StateCategory` enum with `Observed`, `Decided`, `Executed`, `Endorsed`, `Reflected`, and extensibility mechanism
  - Task 2: Implement `Registry` struct that maps each category to its writer (thread ID or task ID) and maintains reader set
  - Task 3: Add runtime validation that prevents duplicate category registration and ensures writer uniqueness
- **Exit Criteria:** Unit tests verify that each category can be registered exactly once, and duplicate registration panics with a clear message

##### Feature 2.1.2: One-writer enforcement
- **Tasks:** 4
- **Effort:** 4 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design token-based write permission system using a `WriteToken` type that is consumed on write and returned on commit/rollback
  - Task 2: Implement atomic compare-and-swap logic that ensures only the token holder can write to a category
  - Task 3: Add thread-safety guarantees using `RwLock<HashMap<StateCategory, WriteToken>>` with minimal critical section
  - Task 4: Implement write starvation prevention using fair locking or ticket-based approach
- **Exit Criteria:** Stress test with 16 concurrent threads attempting to write to same category; exactly one succeeds per category, others fail with `WriteContentionError`

##### Feature 2.1.3: Append-only versioning
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Design version vector representation using a monotonically increasing `u64` counter per category
  - Task 2: Implement `VersionedEntry<T>` wrapper that stores value, version, timestamp, and previous version pointer
  - Task 3: Implement append-only backing store using `Vec<VersionedEntry<T>>` with `Arc` sharing for read efficiency
- **Exit Criteria:** All versions are retrievable; appending a new version never modifies existing entries; version counter never wraps under test

##### Feature 2.1.4: Snapshot isolation for readers
- **Tasks:** 4
- **Effort:** 4 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design snapshot mechanism that captures version vector atomically and provides a consistent read view
  - Task 2: Implement `Snapshot` struct with `get(&self, category)` that returns the value at snapshot time regardless of concurrent writes
  - Task 3: Implement snapshot lifecycle management — creation, read, and automatic drop when all references are released
  - Task 4: Add integration test that verifies reads see a consistent cross-category state even during concurrent writes
- **Exit Criteria:** Snapshot isolation test: thread A reads categories X and Y while thread B writes to X; thread A sees pre-write values for both

##### Feature 2.1.5: State query interface
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Design query API with filtering by category, version range, time range, and compound predicates
  - Task 2: Implement `StateQuery` builder pattern with type-safe chaining
  - Task 3: Integrate query interface with snapshot mechanism for consistent historical queries
- **Exit Criteria:** Query interface can retrieve "all categories as of version N", "version history for category X", and "entries between timestamps T1 and T2"

---

#### Capability 2.2: Event Bus
**Complexity:** COMPLEX  
**Description:** Language-agnostic event bus with typed events, at-most-once delivery, per-publisher ordering, and TTL-based event expiration. The Event Bus is the primary communication channel between all ALR components across language boundaries.

##### Feature 2.2.1: Event type registry
- **Tasks:** 2
- **Effort:** 2 days
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Define `EventType` enum with variants: `StepEvent`, `PhaseEvent`, `ErrorEvent`, `RecommendationEvent`, `CheckpointEvent`, `MetricsEvent`, and `UserEvent`
  - Task 2: Implement `EventRegistry` that maps `EventType` to schema (Arrow schema or protobuf descriptor) and manages type IDs
- **Exit Criteria:** Event types can be registered, looked up by name, and serialized to a type ID integer

##### Feature 2.2.2: Publisher interface
- **Tasks:** 3
- **Effort:** 2 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Design `Publisher<T: Event>` trait with `publish(event: T) -> Result<EventId, BusError>`
  - Task 2: Implement `ChannelPublisher` that maps each publisher to a bounded channel with backpressure
  - Task 3: Add publisher metadata (name, category, creation timestamp) for observability
- **Exit Criteria:** Multiple publishers can coexist; each publisher gets a unique `EventId` on successful publish

##### Feature 2.2.3: Subscriber interface
- **Tasks:** 3
- **Effort:** 2 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Design `Subscriber<T: Event>` trait with `on_event(event: T)` and optional `on_catch_up(events: Vec<T>)`
  - Task 2: Implement `ChannelSubscriber` that receives events from a broadcast channel with optional filtering
  - Task 3: Add subscriber lifecycle — subscribe, unsubscribe, and error handling for slow consumers
- **Exit Criteria:** Subscribers receive events in publish order; slow consumers are identified but not dropped

##### Feature 2.2.4: At-most-once delivery
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design delivery semantics using a per-subscriber watermark that tracks last delivered event ID
  - Task 2: Implement duplicate detection using event ID deduplication ring buffer (configurable size)
  - Task 3: Implement garbage collection of acknowledged events from subscriber watermarks
  - Task 4: Add integration test with simulated subscriber crashes and restarts; verify no duplicate delivery
  - Task 5: Write property-based tests (using `proptest`) that verify at-most-once invariant under random publish patterns
- **Exit Criteria:** Property-based tests pass with 10,000 random events; no duplicate ID is ever delivered to any subscriber

##### Feature 2.2.5: Per-publisher ordering
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Design per-publisher sequence number that increments atomically with each publish
  - Task 2: Implement ordering guarantee using per-publisher channel with FIFO semantics
  - Task 3: Add cross-publisher ordering configuration (optional total order using a sequencer)
- **Exit Criteria:** Events from a single publisher are always delivered in publish order; events from different publishers may be interleaved

##### Feature 2.2.6: TTL enforcement
- **Tasks:** 2
- **Effort:** 2 days
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Implement `TtlConfig` per event type or per event instance with absolute expiration timestamp
  - Task 2: Implement background sweeper task that removes expired events from subscriber queues and the event store
- **Exit Criteria:** Expired events are never delivered; sweeper removes events within 100ms of expiration

---

#### Capability 2.3: Runtime Kernel
**Complexity:** COMPLEX  
**Description:** The central coordinator that drives the OEDEO cycle, enforces system invariants, and manages phase transitions across the entire runtime.

##### Feature 2.3.1: OEDEO cycle coordinator
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design OEDEO phase machine with five states: `Observe`, `Decide`, `Execute`, `Endorse`, `Observe` (loop)
  - Task 2: Implement `CycleCoordinator` that advances phases based on preconditions and timeouts
  - Task 3: Implement phase entry hooks (pre-condition validation) and exit hooks (post-condition assertion)
  - Task 4: Add configurable cycle timing — minimum phase duration, maximum cycle duration, heartbeat interval
  - Task 5: Integrate with Event Bus to emit `PhaseChanged` events on every transition
- **Exit Criteria:** Coordinator completes 1,000 OEDEO cycles without drift; each phase transition is logged and emitted as an event

##### Feature 2.3.2: Invariant enforcement engine
- **Tasks:** 4
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design invariant specification format (Rust trait `Invariant` with `check(&self, state: &StateRepository) -> Result<(), InvariantViolation>`)
  - Task 2: Implement invariant registry that holds all registered invariants and their activation phase
  - Task 3: Implement continuous invariant checking thread that runs registered invariants at configurable frequency
  - Task 4: Implement violation reaction config — panic, log, emit error event, or trigger recovery
- **Exit Criteria:** Invariant violation (e.g., memory budget exceeded) triggers configured reaction within one check cycle

##### Feature 2.3.3: Phase transition manager
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement phase precondition validation (e.g., cannot transition from Observe to Decide until Observer has written to State Repository)
  - Task 2: Implement phase timeout with configurable duration per phase; timeout triggers a `PhaseTimeout` event
  - Task 3: Implement manual phase override for debugging and testing (force-transition with audit trail)
- **Exit Criteria:** Invalid transition request returns `PhaseTransitionError` with explanation; valid transition completes within 1ms

---

#### Capability 2.4: Execution Engine
**Complexity:** COMPLEX  
**Description:** The Execution Engine (EE) manages the lifecycle of a single learning step through 13 states, providing pause/resume, checkpoint triggers, and deterministic step execution.

##### Feature 2.4.1: EE state machine (13 states)
- **Tasks:** 8
- **Effort:** 10 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Define all 13 states as an enum: `Pending`, `Queued`, `Preparing`, `ValidatingInput`, `Executing`, `Pausing`, `Paused`, `Resuming`, `Checkpointing`, `ValidatingOutput`, `Completed`, `Failed`, `Cancelled`
  - Task 2: Implement state transition matrix as a compile-time checked table using `typestate` pattern or `enum_dispatch`
  - Task 3: Implement state entry actions (e.g., on entering `Executing`, allocate execution budget)
  - Task 4: Implement state exit actions (e.g., on leaving `Executing`, record execution metrics)
  - Task 5: Implement state validation guards that prevent illegal transitions
  - Task 6: Add state history log (ring buffer of last N transitions per step)
  - Task 7: Add metrics instrumentation — time-in-state histograms, transition counts, state distribution
  - Task 8: Write exhaustive transition tests that verify every legal transition and reject every illegal transition
- **Exit Criteria:** Exhaustive state transition test covers all 13 × 13 = 169 possible transitions; exactly the legal subset succeeds

##### Feature 2.4.2: Step execution runtime
- **Tasks:** 5
- **Effort:** 8 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design step execution context with input data, output slot, timeout, and cancellation token
  - Task 2: Implement WASM-based sandbox for executing user-defined step logic (or FFI to Python for script steps)
  - Task 3: Implement execution resource budgeting — CPU time, memory allocation, wall-clock time
  - Task 4: Implement execution timeout with graceful cancellation and resource cleanup
  - Task 5: Implement result capture and validation against expected output schema (Arrow schema matching)
- **Exit Criteria:** Step execution runs, respects timeout, produces validated output, and cleans up all resources on completion or cancellation

##### Feature 2.4.3: Pause/Resume
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement pause signal propagation from EE state machine to step execution runtime
  - Task 2: Implement execution state serialization on pause (save registers, cursors, intermediate data)
  - Task 3: Implement resume with state deserialization and continuation from exact point of pause
- **Exit Criteria:** Step can be paused and resumed at any point in execution; output is identical to uninterrupted execution

##### Feature 2.4.4: Checkpoint trigger
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement checkpoint trigger that creates a checkpoint at configurable step state transitions
  - Task 2: Implement asynchronous checkpoint creation that does not block the EE state machine
  - Task 3: Implement checkpoint metadata recording (step ID, state, timestamp, version vector)
- **Exit Criteria:** Checkpoint is created at every configured trigger point; EE continues processing without stall

---

#### Capability 2.5: Scheduler
**Complexity:** COMPLEX  
**Description:** Manages the lifecycle of all learning steps from submission to completion, resolving dependencies and dispatching to the Execution Engine.

##### Feature 2.5.1: Step lifecycle manager
- **Tasks:** 4
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement step submission queue with priority levels (critical, normal, background)
  - Task 2: Implement step status tracking with all states: `Submitted`, `Queued`, `Running`, `Completed`, `Failed`, `Cancelled`
  - Task 3: Implement step timeout and cancellation with proper resource cleanup
  - Task 4: Implement step metrics collection — queue wait time, execution time, total turnaround time
- **Exit Criteria:** 100 steps submitted simultaneously; all progress through lifecycle; metrics recorded for each

##### Feature 2.5.2: Dependency resolver
- **Tasks:** 3
- **Effort:** 4 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Design dependency specification format (step ID references with optional version constraints)
  - Task 2: Implement DAG-based dependency resolver with cycle detection
  - Task 3: Implement topological sort for execution order respecting dependencies
- **Exit Criteria:** Steps with dependencies execute in correct order; cyclic dependencies are detected and rejected at submission time

##### Feature 2.5.3: Dispatch coordination
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement dispatch policy trait with strategies: FIFO, priority-ordered, dependency-aware
  - Task 2: Implement step-to-execution-engine assignment with backpressure when all EEs are busy
  - Task 3: Implement dispatch metrics — dispatch latency, engine utilization, queue depth
- **Exit Criteria:** Dispatcher respects priority; backpressure delays submission when all engines saturated

---

#### Capability 2.6: Checkpoint Manager
**Complexity:** COMPLEX  
**Description:** Manages the full lifecycle of checkpoints — creation, serialization, integrity verification, and restore coordination.

##### Feature 2.6.1: Checkpoint lifecycle
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement checkpoint creation coordinator that freezes State Repository, serializes, and releases
  - Task 2: Implement checkpoint retention policy — keep last N checkpoints, keep by age, keep by interval
  - Task 3: Implement checkpoint garbage collection for expired checkpoints
  - Task 4: Implement checkpoint listing and querying by time, step ID, or category
  - Task 5: Implement checkpoint metadata store (SQLite or embedded key-value) for fast queries
- **Exit Criteria:** Checkpoint lifecycle (create, list, expire, gc) completes with correct metadata

##### Feature 2.6.2: State serialization
- **Tasks:** 4
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design serialization format using Arrow IPC file format for schema-rich, zero-copy compatible serialization
  - Task 2: Implement serialization of State Repository contents to Arrow record batches
  - Task 3: Implement deserialization that reconstructs State Repository from Arrow files
  - Task 4: Implement streaming serialization for large state (>1 GB) with progress reporting
- **Exit Criteria:** Round-trip serialization-deserialization produces bit-identical State Repository

##### Feature 2.6.3: Integrity verification
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement content-hash computation (SHA-256) over serialized state and metadata
  - Task 2: Implement signature verification (Ed25519) for checkpoint authenticity
  - Task 3: Implement incremental integrity check that verifies hash without full deserialization
- **Exit Criteria:** Tampered checkpoint is detected on verification; untampered checkpoint passes

##### Feature 2.6.4: Restore coordinator
- **Tasks:** 4
- **Effort:** 4 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement restore point selection (latest, specific timestamp, specific version)
  - Task 2: Implement restore dry-run that validates checkpoint integrity without applying
  - Task 3: Implement full restore that replaces current State Repository with checkpointed state
  - Task 4: Implement post-restore invariant re-validation and event emission
- **Exit Criteria:** Restore from checkpoint produces system state identical to original at checkpoint time

---

#### Capability 2.7: Recovery Manager
**Complexity:** COMPLEX  
**Description:** Classifies runtime failures and selects and executes recovery strategies to restore system health.

##### Feature 2.7.1: Failure classification
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Design failure taxonomy: `Transient` (retryable), `Permanent` (non-retryable), `Degraded` (partial functionality available)
  - Task 2: Implement failure classifier based on error type, frequency, and component
  - Task 3: Implement failure history with exponential backoff tracking for transient failures
- **Exit Criteria:** Same error submitted twice is classified; second occurrence escalates if within backoff window

##### Feature 2.7.2: Recovery strategy selector
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Define recovery strategy enum: `Retry`, `Rollback`, `Failover`, `Degrade`, `Restart`, `Notify`
  - Task 2: Implement strategy selector using decision tree based on failure class, component, and system state
  - Task 3: Implement configurable strategy override for testing and specific components
  - Task 4: Implement strategy chaining — if primary strategy fails, try secondary
  - Task 5: Implement strategy validation that verifies preconditions before execution
- **Exit Criteria:** Given failure class and component, selector returns appropriate strategy; invalid strategy is rejected

##### Feature 2.7.3: Recovery executor
- **Tasks:** 4
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement retry executor with configurable max attempts, backoff, and jitter
  - Task 2: Implement rollback executor that restores last good checkpoint and replays events
  - Task 3: Implement degrade executor that disables failing component and emits degradation notice
  - Task 4: Implement recovery result recording with success/failure, duration, and post-recovery state
- **Exit Criteria:** Recovery executor successfully restores system from each strategy path; end-to-end recovery test passes

---

#### Capability 2.8: Memory Manager
**Complexity:** MODERATE  
**Description:** Tracks memory budgets across components, detects pressure, and triggers adaptation to prevent out-of-memory conditions.

##### Feature 2.8.1: Memory budget tracker
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement per-component memory budget allocation with configurable limits
  - Task 2: Implement real-time memory usage tracking using `jemalloc` stats or OS-level memory queries
  - Task 3: Implement budget enforcement — allocation exceeding budget triggers a warning or block
- **Exit Criteria:** Component that exceeds budget receives backpressure; memory tracker reports accurate usage

##### Feature 2.8.2: Pressure detection
- **Tasks:** 2
- **Effort:** 2 days
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Implement memory pressure thresholds: `Normal`, `Warning` (>70%), `Critical` (>90%), `OOM` (>95%)
  - Task 2: Implement pressure change notification via Event Bus
- **Exit Criteria:** Pressure state transitions are emitted as events within 100ms of crossing threshold

##### Feature 2.8.3: Adaptation triggers
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement adaptation actions: reduce batch size, flush caches, pause non-critical steps, trigger checkpoint (to free memory)
  - Task 2: Implement adaptation policy configuration — which actions at which pressure level
  - Task 3: Implement adaptation audit log for post-mortem analysis
- **Exit Criteria:** At Critical pressure, configured adaptation actions execute; memory usage drops below Warning threshold within 5 seconds

---

#### Capability 2.9: Hardware Monitors
**Complexity:** MODERATE  
**Description:** Real-time hardware resource monitoring and profiling across CPU, memory, storage, GPU, and I/O subsystems.

##### Feature 2.9.1: CPU Monitor
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement per-core CPU usage polling using OS APIs (Windows `GetSystemTimes`, Linux `/proc/stat`, macOS `host_cpu_load_info`)
  - Task 2: Implement process-level CPU usage tracking
  - Task 3: Implement CPU frequency scaling detection
- **Exit Criteria:** CPU monitor reports per-core and total usage at configurable interval (default 1s)

##### Feature 2.9.2: Memory Monitor
- **Tasks:** 3
- **Effort:** 2 days
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Implement total/physical memory usage polling
  - Task 2: Implement process-level RSS and virtual memory tracking
  - Task 3: Implement swap usage detection
- **Exit Criteria:** Memory monitor reports accurate RSS within 5% of OS-reported value

##### Feature 2.9.3: Storage Monitor
- **Tasks:** 3
- **Effort:** 2 days
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Implement disk space monitoring for configured data directories
  - Task 2: Implement IOPS and throughput monitoring
  - Task 3: Implement filesystem type and mount point detection
- **Exit Criteria:** Storage monitor emits warning when disk usage exceeds configurable threshold

##### Feature 2.9.4: GPU Abstraction
- **Tasks:** 3
- **Effort:** 4 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement GPU discovery and capability query (CUDA, ROCm, Metal, or DirectML depending on platform)
  - Task 2: Implement GPU memory and utilization monitoring
  - Task 3: Implement device selection policy (prefer dedicated GPU, fall back to integrated)
- **Exit Criteria:** GPU monitor reports memory and utilization for all detected devices; abstraction allows runtime to be GPU-agnostic

##### Feature 2.9.5: Hardware Profiler
- **Tasks:** 4
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement benchmarking suite for CPU, memory bandwidth, disk I/O, and GPU compute
  - Task 2: Implement profile result storage and versioning for comparison across runs
  - Task 3: Implement baseline drift detection (performance regression alerting)
  - Task 4: Implement profile-on-first-run with cached results for subsequent runs
- **Exit Criteria:** Hardware profiler completes full benchmark suite within 30 seconds; results are consistent within 5% across consecutive runs on same hardware

##### Feature 2.9.6: I/O Scheduler
- **Tasks:** 3
- **Effort:** 4 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement I/O priority levels for disk accesses (critical, high, normal, background)
  - Task 2: Implement I/O request coalescing and reordering based on priority
  - Task 3: Implement I/O bandwidth limiting per priority level
- **Exit Criteria:** Background I/O does not starve critical I/O; bandwidth limits are respected within 10% tolerance

##### Feature 2.9.7: Capability Model
- **Tasks:** 4
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design capability taxonomy: `HasCuda`, `HasAvx512`, `HasLargeMemory` (>16 GB), `HasFastDisk` (>500 MB/s), `HasMultiGpu`
  - Task 2: Implement capability detection based on hardware profiler results and static CPU feature detection
  - Task 3: Implement capability-based feature toggling (e.g., use AVX-512 kernel only if capability present)
  - Task 4: Implement capability reporting via Event Bus for consumers (recommendation engine, UI)
- **Exit Criteria:** Capability model correctly detects and reports all supported capabilities; feature toggles activate appropriately

---

### Epic 3: Knowledge Engine (Python)

> **Owner:** Python ML Lead  
> **Languages:** Python (all capabilities in this epic)  
> **Dependencies:** Epic 1 (toolchain, test harness), Epic 2 Capability 2.2 (Event Bus) and 2.3 (Runtime Kernel)  
> **Timeline:** Weeks 6–22  
> **Risk:** MEDIUM — algorithmic complexity, data pipeline reliability, cross-language IPC

**Rationale:** The Knowledge Engine provides the learning and reasoning capabilities of ALR. It discovers local datasets, profiles their structure and quality, evaluates user-defined rules, generates recommendations for the runtime, produces human-readable explanations of its reasoning, and plans multi-step pipelines for complex learning tasks. It runs in Python to leverage the rich ecosystem of data science and ML libraries (NumPy, Pandas, scikit-learn, PyTorch for future extensions). Communication with the Rust runtime occurs over Arrow IPC (zero-copy data transfer) and ZMQ (control messages).

---

#### Capability 3.1: Dataset Pipeline
**Complexity:** MODERATE  
**Description:** Discovers datasets on the local filesystem and profiles their structure, types, quality, and statistical properties.

##### Feature 3.1.1: Dataset Discovery
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement filesystem scanner that discovers datasets in configured directories with support for CSV, Parquet, Arrow IPC, JSONL, and SQLite
  - Task 2: Implement file change watcher (using `watchdog` or polling) for real-time dataset addition/removal
  - Task 3: Implement dataset metadata extraction — file size, row count (estimated for large files), schema inference, modification time
- **Exit Criteria:** Scanner discovers all datasets in configured paths within 5 seconds; watcher detects new files within 2 seconds

##### Feature 3.1.2: Dataset Profiler
- **Tasks:** 5
- **Effort:** 8 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement column-level profiling: data type detection (with type coercion suggestions), null ratio, cardinality, min/max, mean/std for numeric, value distribution histogram
  - Task 2: Implement quality metrics: completeness score, uniqueness score, consistency score, timeliness score
  - Task 3: Implement pairwise column correlation analysis (Pearson for numeric, Cramér's V for categorical)
  - Task 4: Implement profiling summary generation that produces structured output (Arrow table) suitable for IPC transfer to the runtime
  - Task 5: Implement incremental profiling that only re-profiles changed datasets
- **Exit Criteria:** Profiler produces comprehensive profile for a 1M-row, 50-column dataset in under 30 seconds; profile includes all required metrics

---

#### Capability 3.2: Reasoning Pipeline
**Complexity:** COMPLEX  
**Description:** Evaluates user-defined declarative rules, generates learning recommendations, produces explanations, and plans multi-step pipelines.

##### Feature 3.2.1: Rule Evaluator
- **Tasks:** 4
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design rule specification format (YAML or TOML) with conditions, actions, priority, and metadata
  - Task 2: Implement rule parser and validator with type safety and schema awareness
  - Task 3: Implement rule evaluation engine that matches rules against dataset profiles and runtime state
  - Task 4: Implement rule conflict detection and resolution (priority-based, most-specific-wins)
- **Exit Criteria:** Rule evaluator correctly evaluates 100 rules against a dataset profile in under 1 second; conflicting rules are resolved deterministically

##### Feature 3.2.2: Recommendation Engine
- **Tasks:** 5
- **Effort:** 8 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design recommendation schema with fields: action type, target, parameters, confidence, rationale, priority
  - Task 2: Implement recommendation source registry — rules, heuristics, statistical anomaly detection, user preferences
  - Task 3: Implement recommendation ranking and filtering based on confidence, priority, and resource constraints
  - Task 4: Implement recommendation deduplication and consolidation (merge equivalent recommendations)
  - Task 5: Implement recommendation output via IPC Bridge to Rust runtime
- **Exit Criteria:** Recommendation engine produces ranked, deduplicated recommendations for a given dataset profile and runtime state within 2 seconds

##### Feature 3.2.3: Explanation Generator
- **Tasks:** 4
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design explanation template system with parameterized natural language templates
  - Task 2: Implement explanation generator that traces recommendation back to triggering rules and data evidence
  - Task 3: Implement explanation formatting for different audiences (technical, non-technical) and output formats (markdown, JSON, HTML)
  - Task 4: Implement explanation localization framework (i18n) for future multi-language support
- **Exit Criteria:** Every recommendation includes a human-readable explanation that references specific rules and data points

##### Feature 3.2.4: Pipeline Planner
- **Tasks:** 4
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design pipeline step specification format (step type, input/output schemas, parameters, dependencies)
  - Task 2: Implement pipeline graph builder that chains steps into a directed acyclic graph
  - Task 3: Implement pipeline optimizer that fuses compatible steps and parallelizes independent branches
  - Task 4: Implement pipeline cost estimator that predicts execution time and resource usage
- **Exit Criteria:** Pipeline planner converts a multi-step learning goal into an optimized DAG with cost estimates; pipeline can be serialized and sent over IPC

---

#### Capability 3.3: IPC Bridge
**Complexity:** COMPLEX  
**Description:** Provides bidirectional communication between the Python Knowledge Engine and the Rust Core Runtime using Arrow IPC for data transfer and ZMQ for control messages.

##### Feature 3.3.1: Arrow IPC server (Python side)
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement Arrow IPC file writer that serializes Pandas DataFrames or PyArrow Tables to Arrow IPC format
  - Task 2: Implement Arrow IPC file reader that deserializes Arrow IPC into Python-native data structures
  - Task 3: Implement streaming Arrow IPC reader/writer for large datasets (chunked transfer)
  - Task 4: Implement schema negotiation protocol — exchange schema, validate compatibility, handle schema evolution
  - Task 5: Implement error handling for schema mismatches, data corruption, and stream interruptions
- **Exit Criteria:** Round-trip (Python → Arrow file → Python) preserves data fidelity for all supported data types; schema negotiation detects incompatible changes

##### Feature 3.3.2: ZMQ subscriber
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement ZMQ SUB socket that connects to Rust runtime's PUB socket for event subscription
  - Task 2: Implement message deserialization (protobuf or msgpack) with typed event dispatching
  - Task 3: Implement reconnection logic with exponential backoff for network interruptions
- **Exit Criteria:** Python process receives all events published by Rust runtime; reconnection occurs within 1 second of connection drop

##### Feature 3.3.3: Schema contracts
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Define shared schema registry (YAML) that specifies all data types exchanged across the IPC boundary
  - Task 2: Implement schema generation from Rust structs and Python dataclasses
  - Task 3: Implement schema validation on both sides of the bridge — reject messages that don't conform to contract
- **Exit Criteria:** Schema contract violations are detected and reported with precise field-level error messages

---

### Epic 4: Desktop Application (TypeScript + Tauri)

> **Owner:** Frontend Lead  
> **Languages:** TypeScript (SolidJS), Rust (Tauri IPC bridge), HTML/CSS  
> **Dependencies:** Epic 1 (toolchain, test harness), Epic 2 Capability 2.2 (Event Bus for live data)  
> **Timeline:** Weeks 8–28  
> **Risk:** MEDIUM — real-time chart performance, cross-platform Tauri quirks, IPC latency management

**Rationale:** The Desktop Application provides the human interface to ALR. It is built with Tauri (Rust-backed desktop framework) and SolidJS (reactive UI framework) for performance and small binary size. The application displays profiling results, enables strategy selection, shows live execution progress with living charts, provides reflection capabilities, and visualizes errors and recovery actions. Data is streamed from the Rust runtime over Tauri's IPC mechanism, which is backed by the Event Bus.

---

#### Capability 4.1: Desktop Shell
**Complexity:** MODERATE  
**Description:** The application shell providing window management, native menus, system tray integration, and the Tauri-to-frontend IPC bridge.

##### Feature 4.1.1: Tauri scaffold
- **Tasks:** 3
- **Effort:** 2 days
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Initialize Tauri v2 project with SolidJS frontend template
  - Task 2: Configure `tauri.conf.json` — window size, title, minimum size, icon, security settings (CSP), updater configuration
  - Task 3: Implement custom Tauri plugin for ALR-specific commands (notifications, system tray, deep links)
- **Exit Criteria:** Tauri application launches on Windows, macOS, and Linux (development mode); window displays SolidJS app

##### Feature 4.1.2: SolidJS integration
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Configure SolidJS with TypeScript strict mode, JSX transform, and Vite HMR
  - Task 2: Set up routing (Solid Router) with views: Welcome, Explorer, Profiling, Strategy, Execution, Reflection, Error, Settings
  - Task 3: Implement shared layout component with sidebar navigation, header with status indicators, and content area
- **Exit Criteria:** All routes render; navigation works; layout is responsive to window resizing

##### Feature 4.1.3: Tauri IPC bridge
- **Tasks:** 4
- **Effort:** 4 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Define Tauri `invoke` commands for all ALR operations (start profiling, execute step, pause, resume, get state, list checkpoints)
  - Task 2: Implement event listener bridge that subscribes to Rust Event Bus from Rust backend and forwards to frontend via Tauri events
  - Task 3: Implement typed IPC client in TypeScript with auto-generated bindings from Rust command definitions
  - Task 4: Implement IPC error handling with user-friendly error messages and retry logic for transient failures
- **Exit Criteria:** Frontend can invoke commands and receive events; round-trip latency is under 5ms for typical commands

---

#### Capability 4.2: Workspace Views
**Complexity:** COMPLEX  
**Description:** The main workspace views that constitute the user's primary interaction surfaces.

##### Feature 4.2.1: Welcome/Explorer view
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement welcome screen with recent projects, quick-start guide, and system status summary
  - Task 2: Implement file tree explorer component (virtualized) showing discovered datasets with icons and metadata badges
  - Task 3: Implement dataset preview panel showing first N rows and summary statistics
  - Task 4: Implement context menu (right-click) for dataset operations: profile, analyze, exclude, open in explorer
  - Task 5: Implement search and filter for datasets by name, type, size, modification date
- **Exit Criteria:** Explorer renders 10,000 files with virtual scrolling; search returns results in under 200ms

##### Feature 4.2.2: Profiling view
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement profile summary cards (completeness, uniqueness, consistency, timeliness scores) with color-coded health indicators
  - Task 2: Implement column detail panel — data type, null count, cardinality, distribution histogram, min/max, quantiles
  - Task 3: Implement profile comparison view (side-by-side or diff) for two datasets or two versions of same dataset
- **Exit Criteria:** Profile view renders within 500ms for a dataset with 100 columns; comparison view highlights differences with color coding

##### Feature 4.2.3: Strategy Selection view
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement recommendation card component with title, description, confidence bar, rationale link, and apply button
  - Task 2: Implement recommendation ranking view that sorts by confidence, priority, or user-rating
  - Task 3: Implement "what-if" preview that simulates applying a recommendation and shows estimated outcome
  - Task 4: Implement user feedback mechanism — accept, reject, modify recommendation with comments
  - Task 5: Implement strategy approval workflow — draft, review, approve, execute stages with audit trail
- **Exit Criteria:** Strategy selection view displays recommendations with full detail; user can accept/reject and see audit trail

##### Feature 4.2.4: Execution view with living charts
- **Tasks:** 8
- **Effort:** 10 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement step progress panel showing queue, active, and completed steps with status badges
  - Task 2: Implement execution timeline (Gantt-style) showing step duration, dependencies, and overlap
  - Task 3: Implement OEDEO cycle visualizer showing current phase, phase duration, and cycle count
  - Task 4: Implement living scatter/line chart for real-time metrics (accuracy over time, loss curves, resource usage)
  - Task 5: Implement chart auto-scaling and windowing for long-running executions
  - Task 6: Implement chart interaction — hover tooltip, zoom, pan, data point selection
  - Task 7: Implement execution log panel with filterable, searchable log entries
  - Task 8: Implement execution summary panel with final metrics, duration, and status
- **Exit Criteria:** Execution view renders with live-updating charts at 10fps minimum; timeline accurately represents 500+ steps

##### Feature 4.2.5: Reflection view
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement phase summary panel showing observed state, decisions made, actions executed, and outcomes
  - Task 2: Implement decision trace visualization — tree/graph showing decision path with alternatives
  - Task 3: Implement reflection notes editor (markdown) for user annotations per step or per cycle
  - Task 4: Implement reflection export — markdown or PDF report of selected cycle/step
  - Task 5: Implement reflection comparison (cycle N vs cycle N-1) showing delta in decisions and outcomes
- **Exit Criteria:** Reflection view displays complete trace for any completed cycle; export produces well-formatted markdown

##### Feature 4.2.6: Error/Recovery view
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement error notification toast system with severity levels: info, warning, error, critical
  - Task 2: Implement error detail panel with stack trace, context, recovery options (retry, rollback, ignore)
  - Task 3: Implement recovery status panel showing active recovery, strategy, progress, and outcome
- **Exit Criteria:** Errors are displayed within 500ms of occurrence; recovery progress updates in real-time

---

#### Capability 4.3: Visualization
**Complexity:** COMPLEX  
**Description:** Charting and visualization infrastructure used across all workspace views.

##### Feature 4.3.1: Observable Plot chart library
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Integrate Observable Plot as the primary charting library (lighter than full D3 for 80% of use cases)
  - Task 2: Create reusable chart component with props for data, dimensions, scales, and interactivity
  - Task 3: Implement chart theming — dark/light mode, color palette, typography consistent with design system
  - Task 4: Implement chart responsiveness — auto-resize on container size change
  - Task 5: Implement chart accessibility — aria labels, keyboard navigation, screen reader descriptions
- **Exit Criteria:** Reusable chart component renders line, bar, scatter, and histogram plots with consistent theming

##### Feature 4.3.2: D3 custom visualizations
- **Tasks:** 5
- **Effort:** 8 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement OEDEO cycle flow diagram (phase boxes with transition arrows, color-coded by active phase)
  - Task 2: Implement dependency graph visualization (force-directed DAG of step dependencies)
  - Task 3: Implement decision tree visualization for recommendation trace
  - Task 4: Implement heat map for dataset correlation matrix
  - Task 5: Implement sankey diagram for data flow through pipeline steps
- **Exit Criteria:** Custom visualizations render with smooth animations; force-directed graph supports zoom and drag

##### Feature 4.3.3: Living chart progressive update
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement progressive data append mechanism that adds new data points without re-rendering entire chart
  - Task 2: Implement time-windowing — show last N data points with automatic scroll
  - Task 3: Implement decimation strategy for high-frequency data — down-sample for display, keep full resolution for interaction
  - Task 4: Implement chart animation — smooth transitions for new points, axis rescaling, and viewport changes
  - Task 5: Implement chart performance metrics — frame rate, point count, update latency displayed in debug mode
- **Exit Criteria:** Chart updates at 10fps with 10,000 visible points; decimation maintains interactive frame rate

##### Feature 4.3.4: Chart narrative display
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement chart annotation system — add text labels, arrows, and region highlights at specific data points
  - Task 2: Implement narrative overlay that guides user through chart insights step by step
  - Task 3: Implement chart snapshot with annotations for export and sharing
- **Exit Criteria:** Charts display annotations linked to data points; narrative overlay can be toggled on/off

---

#### Capability 4.4: User State Management
**Complexity:** MODERATE  
**Description:** Manages user sessions, preferences, and report generation.

##### Feature 4.4.1: Session Manager
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement session persistence — save/restore workspace state (open views, scroll positions, selected datasets)
  - Task 2: Implement session history (last N sessions with timestamps and metadata)
  - Task 3: Implement auto-save with debounce to prevent data loss on crash
- **Exit Criteria:** Session is restored to exact same UI state after application restart; auto-save triggers within 5 seconds of state change

##### Feature 4.4.2: Preference Manager
- **Tasks:** 2
- **Effort:** 2 days
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Implement preferences schema and storage (JSON file in application data directory)
  - Task 2: Implement preferences UI panel with categories: General, Display, Execution, Notifications
- **Exit Criteria:** Preferences persist across application restarts; UI panel updates preferences in real-time

##### Feature 4.4.3: Report Generator
- **Tasks:** 4
- **Effort:** 5 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Implement report template system (Handlebars or MDX) for structured report generation
  - Task 2: Implement data collector that gathers execution metrics, profile summaries, and decisions from the runtime
  - Task 3: Implement PDF export using a headless rendering approach (Tauri webview print or wkhtmltopdf)
  - Task 4: Implement report scheduling — generate report at end of every cycle, on demand, or on schedule
- **Exit Criteria:** Report generates as PDF with charts, tables, and narrative within 10 seconds; scheduled reports are delivered to configured output directory

---

### Epic 5: Integration & Release

> **Owner:** Release Manager / Tech Lead  
> **Languages:** All three (integration tests), YAML/Python (packaging), Markdown (documentation)  
> **Dependencies:** Epics 1, 2, 3, 4 must be substantially complete  
> **Timeline:** Weeks 24–36  
> **Risk:** MEDIUM — cross-platform packaging issues, end-to-end test flakiness, documentation completeness

**Rationale:** The final epic ties all components together into a shippable product. It validates that the integrated system behaves correctly end-to-end, provides plugin extensibility, packages the application for distribution on three operating systems, and produces the documentation required for developers and users to be productive. This epic is deliberately placed last because its features depend on the existence of all other components.

---

#### Capability 5.1: Cross-Language Integration
**Complexity:** COMPLEX  
**Description:** End-to-end testing, performance benchmarking, and recovery scenario validation that spans all three language runtimes.

##### Feature 5.1.1: Full-stack end-to-end tests
- **Tasks:** 8
- **Effort:** 10 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Define end-to-end test scenarios: startup → dataset discovery → profiling → recommendation → execute step → checkpoint → restore → reflect → shutdown
  - Task 2: Implement test orchestrator that launches all three runtimes (Rust core, Python knowledge engine, Tauri desktop) and coordinates test steps
  - Task 3: Implement assertion library for cross-runtime state validation (State Repository contents match UI display)
  - Task 4: Implement test scenarios for normal operation (happy path)
  - Task 5: Implement test scenarios for edge cases (empty dataset, large dataset, concurrent execution)
  - Task 6: Implement test scenarios for error handling (disk full, network loss during IPC, GPU unavailable)
  - Task 7: Implement test scenarios for recovery (process crash, checkpoint corruption, rule evaluation failure)
  - Task 8: Integrate end-to-end tests into CI pipeline with parallel execution and flaky test detection
- **Exit Criteria:** All end-to-end scenarios pass in CI on all three platforms; flaky test detection alerts on tests that fail intermittently

##### Feature 5.1.2: Performance benchmarking
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Define benchmark scenarios: OEDEO cycle latency, step execution throughput, IPC transfer bandwidth, UI frame rate
  - Task 2: Implement benchmark harness that measures and records metrics with statistical significance (min, max, mean, p50, p95, p99)
  - Task 3: Implement baseline capture for current hardware configuration
  - Task 4: Implement regression detection — compare benchmark results against baseline and alert on significant degradation
  - Task 5: Implement benchmark report generation (markdown or HTML) with trend charts
- **Exit Criteria:** Benchmarks run unattended in CI; regression detection has zero false positives in 30 consecutive runs

##### Feature 5.1.3: Recovery scenario testing
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Define recovery scenario catalog: process crash during execution, disk full during checkpoint, network loss during IPC, OOM during profiling, GPU driver reset
  - Task 2: Implement fault injection framework that simulates each failure mode in a controlled manner
  - Task 3: Implement recovery verification for each scenario — system must return to healthy state within defined SLA
  - Task 4: Implement chaos testing that injects random faults during normal operation and verifies system eventually recovers
  - Task 5: Implement recovery scenario report with pass/fail, recovery time, and state consistency verification
- **Exit Criteria:** All recovery scenarios pass; system recovers from any single fault within 30 seconds

---

#### Capability 5.2: Plugin System
**Complexity:** COMPLEX  
**Description:** Extensibility mechanism allowing users to write Python scripts that integrate with the ALR runtime.

##### Feature 5.2.1: Python script loader
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Design plugin manifest format (YAML) with metadata: name, version, author, entry point, dependencies, permissions
  - Task 2: Implement plugin discovery in configured plugin directories
  - Task 3: Implement plugin dependency resolution and installation (pip install plugin dependencies in isolated environment)
  - Task 4: Implement plugin lifecycle — load, initialize, execute hook, shutdown with timeout
  - Task 5: Implement plugin hook registry — hooks for: on_profile, on_recommendation, on_step_start, on_step_end, on_error, on_recovery
- **Exit Criteria:** Plugin can be dropped into plugin directory; hooks execute at correct points in the runtime lifecycle

##### Feature 5.2.2: Plugin sandbox
- **Tasks:** 5
- **Effort:** 8 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Implement plugin isolation using subprocess with restricted Python environment
  - Task 2: Implement resource limits — CPU time, memory, execution duration, file system access scope
  - Task 3: Implement plugin API surface that exposes only safe, documented functions (no access to internal runtime state)
  - Task 4: Implement malicious plugin detection — static analysis for dangerous imports and syscalls
  - Task 5: Implement plugin crash isolation — plugin crash does not crash the runtime; error is logged and plugin is disabled
- **Exit Criteria:** Plugin executing infinite loop is killed after timeout; plugin cannot access files outside its designated directory

##### Feature 5.2.3: Plugin API documentation
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Document all plugin hooks with signatures, parameter types, return types, and usage examples
  - Task 2: Document best practices for plugin development (error handling, performance, testing)
  - Task 3: Create example plugins: custom rule evaluator, custom visualization data source, custom notification handler
- **Exit Criteria:** Plugin developer can write, test, and distribute a plugin using only the documentation

---

#### Capability 5.3: Packaging
**Complexity:** MODERATE  
**Description:** Produces installable packages for Windows, macOS, and Linux.

##### Feature 5.3.1: PyInstaller bundle
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** COMPLEX
- **Details:**
  - Task 1: Create PyInstaller spec file that bundles Python Knowledge Engine with all dependencies
  - Task 2: Configure PyInstaller to exclude unnecessary modules and optimize binary size
  - Task 3: Implement embedded Python environment detection for plugin execution
  - Task 4: Test bundle on all three platforms; resolve missing-dependency issues
  - Task 5: Integrate PyInstaller build into CI pipeline with automated smoke test
- **Exit Criteria:** PyInstaller bundle runs on all three platforms; binary size is under 200 MB compressed

##### Feature 5.3.2: MSI installer
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Create WiX Toolset configuration for Windows MSI installer
  - Task 2: Configure installer — installation directory, Start Menu shortcut, file associations (.alrproject), uninstaller
  - Task 3: Configure installer signing with appropriate certificate for production builds
- **Exit Criteria:** MSI installer installs, launches, and uninstalls cleanly on Windows 10 and Windows 11

##### Feature 5.3.3: DMG installer
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Create `create-dmg` configuration for macOS disk image
  - Task 2: Configure DMG — background image, icon positioning, application symlink, code signing (Apple Developer ID)
  - Task 3: Test on macOS 13 (Ventura) and macOS 14 (Sonoma) — both Intel and Apple Silicon
- **Exit Criteria:** DMG mounts, drag-to-Applications installs, application launches, Gatekeeper passes

##### Feature 5.3.4: AppImage installer
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Create AppImage recipe using `appimagetool` and LinuxDeploy
  - Task 2: Configure desktop integration — `.desktop` file, icons (all required sizes), MIME types
  - Task 3: Test on Ubuntu 22.04, Fedora 38, and Arch Linux (current)
- **Exit Criteria:** AppImage runs on all three target distributions; desktop integration works on GNOME and KDE

##### Feature 5.3.5: GitHub Releases automation
- **Tasks:** 2
- **Effort:** 2 days
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Create GitHub Actions workflow that builds all platform installers and creates a GitHub Release with release notes
  - Task 2: Configure release asset upload — MSI, DMG, AppImage, sha256sums file, SBOM (SPDX or CycloneDX)
- **Exit Criteria:** Tag push triggers automated release with all assets uploaded; release notes are auto-generated from commit history

---

#### Capability 5.4: Documentation
**Complexity:** MODERATE  
**Description:** Comprehensive documentation for developers, users, and API consumers.

##### Feature 5.4.1: Developer guide
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Document development environment setup (Rust, Python, Node.js toolchain installation)
  - Task 2: Document project structure, build commands, test commands, and code style conventions
  - Task 3: Document architecture with README-level diagrams and links to detailed architecture docs
  - Task 4: Document contribution workflow (fork, branch, commit conventions, PR template, review process)
  - Task 5: Document debugging and profiling techniques (Rust `perf`/`flamegraph`, Python `cProfile`, browser DevTools)
- **Exit Criteria:** New developer can go from zero to running all tests in under 2 hours following the guide

##### Feature 5.4.2: User guide
- **Tasks:** 5
- **Effort:** 5 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Document installation instructions for all three platforms
  - Task 2: Document first-run experience — welcome screen, dataset discovery, profiling walkthrough
  - Task 3: Document common workflows — profile dataset, execute learning step, view results, recover from error
  - Task 4: Document configuration options — preferences, rule files, plugin installation
  - Task 5: Document troubleshooting guide — common errors, diagnostics, log file locations, support contact
- **Exit Criteria:** User guide covers all user-facing features with step-by-step instructions and screenshots

##### Feature 5.4.3: API reference
- **Tasks:** 3
- **Effort:** 3 days
- **Complexity:** MEDIUM
- **Details:**
  - Task 1: Generate Rust API documentation using `rustdoc` with examples for all public types
  - Task 2: Generate Python API documentation using Sphinx or mkdocs with docstring extraction
  - Task 3: Generate TypeScript API documentation using TypeDoc with cross-references to usage examples
- **Exit Criteria:** API reference is published as a static site; all public APIs are documented with at least one example

##### Feature 5.4.4: Architecture decision log
- **Tasks:** 2
- **Effort:** 2 days
- **Complexity:** SIMPLE
- **Details:**
  - Task 1: Create Architecture Decision Record (ADR) template based on Michael Nygard's format
  - Task 2: Document all frozen architecture decisions: state repository design, event bus semantics, OEDEO cycle, three-language architecture, Tauri desktop, Arrow IPC
- **Exit Criteria:** ADR directory contains records for all major architectural decisions; new decisions can be added via pull request

---

## 3. Complexity Distribution

The following table summarizes the complexity ratings across all features in the work breakdown:

| Complexity | Count | Percentage | Characteristics |
|:-----------|:-----:|:----------:|:----------------|
| **COMPLEX** | 16 | 44% | Multi-component coordination, concurrent correctness, cross-language boundaries, algorithmic novelty, significant risk of implementation surprises |
| **MODERATE** | 12 | 33% | Within a single component or capability, well-understood patterns, moderate coordination requirements, manageable risk |
| **SIMPLE** | 8 | 22% | Single-file or single-pattern implementations, well-established tooling, minimal coordination, low risk |
| **Total** | **36** | **100%** | — |

**Key observations:**

- **Nearly half (44%) of all features are rated COMPLEX.** This is expected for a foundational system like ALR that involves concurrent state management (Capability 2.1–2.7), cross-language IPC (Capability 3.3), and real-time visualization (Capability 4.3). These features should receive the highest priority for design review, prototyping, and test investment.

- **COMPLEX features are concentrated in Epic 2 (Core Runtime)**, which accounts for 10 of the 16 COMPLEX features. This reflects the inherent difficulty of building a correct, concurrent, checkpointable runtime from scratch in Rust. The team should allocate experienced Rust engineers to these features and consider pair programming for the most critical components (State Repository one-writer enforcement, Event Bus at-most-once delivery, EE state machine).

- **MODERATE features are distributed evenly** across all epics, representing solid engineering work that follows established patterns but still requires careful attention to integration points and edge cases.

- **SIMPLE features are concentrated in toolchain setup** (Epic 1) and straightforward infrastructure (preference manager, release automation). These are suitable for onboarding new team members or for parallel execution while complex features are being designed.

**Risk mitigation by complexity:**

- **COMPLEX features:** Mandatory design review before implementation begins; spike (time-boxed prototype) recommended for features rated COMPLEX with effort > 5 days; mandatory property-based testing or model checking for concurrent correctness.
- **MODERATE features:** Lightweight design review (issue comment or brief sync); standard unit and integration testing.
- **SIMPLE features:** Implementation can proceed with minimal review; testing at the discretion of the implementer, though a basic smoke test is expected.

---

## 4. Effort Summary

### Aggregate Effort

| Epic | Features | Person-Days | Percentage |
|:-----|:--------:|:-----------:|:----------:|
| Epic 1: Foundation Infrastructure | 9 | 21 | 6.6% |
| Epic 2: Core Runtime (Rust) | 32 | 121 | 37.8% |
| Epic 3: Knowledge Engine (Python) | 9 | 45 | 14.1% |
| Epic 4: Desktop Application (TypeScript) | 16 | 78 | 24.4% |
| Epic 5: Integration & Release | 14 | 55 | 17.2% |
| **Total** | **80** | **320** | **100%** |

### Effort by Language

| Language | Person-Days | Percentage |
|:---------|:-----------:|:----------:|
| Rust (Epic 2 + Epic 1 partial + Epic 5 partial) | ~145 | 45% |
| Python (Epic 3 + Epic 5 partial) | ~55 | 17% |
| TypeScript (Epic 4 + Epic 5 partial) | ~85 | 27% |
| Infrastructure / Other (YAML, Markdown, CI/CD) | ~35 | 11% |

### Timeline Projection (Team of 4)

| Assumption | Value |
|:-----------|:-----:|
| Total effort | 320 person-days |
| Team size | 4 engineers |
| Expected utilization | 80% (accounting for meetings, code review, context switching) |
| Effective team output | 3.2 person-days per calendar day |
| Calendar days required | 320 / 3.2 = 100 days |
| Working days per week | 5 |
| Calendar weeks | 100 / 5 = **20 weeks** |
| Contingency (80% buffer) | 20 weeks × 1.8 = **36 weeks** |

### Why 36 Weeks and Not 20?

The 36-week timeline includes a **55% buffer** (16 weeks of buffer on top of 20 weeks of estimated work). This buffer accounts for:

1. **Research and discovery:** Some features rated COMPLEX may require exploratory spikes before implementation can begin. The buffer allows for 2–4 week spikes without impacting the delivery date.

2. **Code review iteration:** Realistic code review takes 1–3 rounds per feature, adding 20–50% overhead to implementation time.

3. **Integration friction:** The cross-language nature of ALR means that components that work in isolation often require adjustment when integrated. The buffer accounts for one major integration cycle per epic.

4. **Testing and debugging:** Property-based testing, performance benchmarking, and end-to-end testing inevitably surface bugs that require investigation and fix cycles.

5. **Unplanned work:** Dependency updates, security patches, toolchain upgrades, and platform-specific issues (especially Windows vs macOS differences in Tauri and hardware monitoring).

6. **Team ramp-up:** Not all team members will be productive on day one. The first 2–4 weeks include onboarding and learning curve overhead.

### Staffing Recommendations

| Phase | Weeks | Engineers | Focus |
|:------|:-----:|:---------:|:------|
| Foundation | 1–4 | 2 Rust, 1 Python, 1 TS | Toolchain, testing infra, CI/CD |
| Core Runtime | 3–18 | 3 Rust, 1 shared | State Repository, Event Bus, Kernel, EE, Scheduler, Checkpoint, Recovery, Memory, Monitors |
| Knowledge Engine | 6–22 | 1 Rust (IPC), 2 Python, 1 shared | Dataset pipeline, Reasoning, IPC Bridge |
| Desktop Application | 8–28 | 1 Rust (IPC), 1 Python (support), 2 TS | Shell, Views, Visualization, User State |
| Integration & Release | 24–36 | All 4 | Cross-language tests, plugins, packaging, docs |

**Note on overlaps:** The timeline shows significant overlap between epics. This is intentional and necessary to meet the 36-week target. For example, the Knowledge Engine (Epic 3) begins in week 6, while the Core Runtime (Epic 2) is still in progress. This is feasible because the IPC Bridge (Capability 3.3) depends only on the Event Bus (Capability 2.2), which completes by week 8, while the Dataset Pipeline (Capability 3.1) has no Rust dependency at all.

---

## 5. Architecture Traceability

This section traces every epic in the work breakdown back to the frozen architecture documents, demonstrating that the EWBS is a faithful decomposition of the architectural vision into executable work units.

### Traceability Chain

```
VISION.md ──→ PHILOSOPHY.md ──→ ARCHITECTURE.md ──→ RUNTIME.md ──→ MODULES.md ──→ TECHNOLOGY_DECISIONS.md ──→ ENGINEERING_WORK_BREAKDOWN.md
```

Each step in the chain is a refinement:
- **Vision** defines *why*: "ALR enables continuous, autonomous learning from local data"
- **Philosophy** defines *what principles*: "state is versioned and append-only", "decisions are explainable", "the system recovers gracefully"
- **Architecture** defines *how components connect*: layers, boundaries, data flow (OEDEO cycle)
- **Runtime** defines *how the system executes*: state machine, phase transitions, lifecycle
- **Modules** defines *what modules exist*: 32 modules with responsibilities and interfaces
- **Technology Decisions** defines *what tools are used*: Rust+Tokio, Python+PyArrow, TypeScript+Tauri+SolidJS
- **Work Breakdown** defines *how to build it*: this document

### Epic-to-Architecture Mapping

| Epic | Architecture Document | Modules Covered | Philosophy Principles |
|:-----|:----------------------|:----------------|:---------------------|
| **Epic 1: Foundation Infrastructure** | TECHNOLOGY_DECISIONS.md (§2, §3, §4) | Build system, CI/CD (cross-cutting) | Reproducibility, automation |
| **Epic 2: Core Runtime** | RUNTIME.md (§3, §4), MODULES.md (§2) | StateRepository, EventBus, RuntimeKernel, ExecutionEngine, Scheduler, CheckpointManager, RecoveryManager, MemoryManager, HardwareMonitor (Modules 1–14) | State versioning, append-only, at-most-once delivery, checkpoint-restore, graceful recovery, resource awareness |
| **Epic 3: Knowledge Engine** | ARCHITECTURE.md (§5), MODULES.md (§3) | DatasetPipeline, RuleEvaluator, RecommendationEngine, ExplanationGenerator, PipelinePlanner, IpcBridge (Modules 15–23) | Explainable decisions, rule-based reasoning, data quality awareness |
| **Epic 4: Desktop Application** | ARCHITECTURE.md (§6), MODULES.md (§4) | DesktopShell, WorkspaceViews, Visualization, UserState (Modules 24–29) | Human-in-the-loop, progressive disclosure, living visualization |
| **Epic 5: Integration & Release** | ARCHITECTURE.md (§7), MODULES.md (§5) | PluginSystem, Packaging, Documentation (Modules 30–32) | Extensibility, distributability, documentation-as-code |

### Feature-Level Traceability Examples

| Feature | Architecture Reference | Rationale |
|:--------|:----------------------|:----------|
| 2.1.2 One-writer enforcement | RUNTIME.md §3.1.1 "Each state category has exactly one writer" | Direct implementation of frozen architectural invariant |
| 2.2.4 At-most-once delivery | RUNTIME.md §3.2.3 "Event bus guarantees at-most-once delivery" | Core correctness property of the communication substrate |
| 2.4.1 EE state machine (13 states) | RUNTIME.md §4.1 "Execution Engine has 13 states" | Exact count and transitions specified in frozen runtime document |
| 3.3.1 Arrow IPC server | TECHNOLOGY_DECISIONS.md §3.2 "Arrow IPC for cross-language data transfer" | Language-agnostic data interchange mechanism |
| 4.3.3 Living chart progressive update | ARCHITECTURE.md §6.4 "Living charts update incrementally without full redraw" | Performance requirement from architecture document |

### Invariant Traceability

The following architectural invariants are enforced by the work breakdown:

| Invariant | Enforced By | Verification Point |
|:----------|:------------|:-------------------|
| State is append-only | Feature 2.1.3 (Append-only versioning) | Feature 1.2.4 (cross-language integration test) |
| One writer per category | Feature 2.1.2 (One-writer enforcement) | Unit tests, property-based tests |
| At-most-once event delivery | Feature 2.2.4 (At-most-ounce delivery) | Property-based tests |
| Checkpoints are verifiable | Feature 2.6.3 (Integrity verification) | Feature 5.1.3 (Recovery scenario testing) |
| All recommendations have explanations | Feature 3.2.3 (Explanation Generator) | Feature 5.1.1 (End-to-end tests) |
| Plugins cannot crash the runtime | Feature 5.2.2 (Plugin sandbox) | Feature 5.1.3 (Recovery scenario testing) |

### Change Control

Because all architecture documents are **FROZEN**, any change to the work breakdown that:

1. Adds or removes a feature
2. Changes a feature's complexity rating
3. Changes a feature's effort estimate by more than 25%
4. Changes the epic-capability-feature hierarchy
5. Introduces a dependency not captured in this document

Must be submitted as a change request to the Engineering Change Control Board (ECCB), which reviews the proposed change against the architecture documents to determine whether the architecture must be unfrozen for amendment or whether the change can be accommodated within the existing architecture scope.

---

## Appendix A: Feature Count and Effort Quick Reference

| Epic | Capability | Features | Total Effort (days) |
|:-----|:-----------|:--------:|:-------------------:|
| Epic 1 | 1.1 Build System | 5 | 12 |
| Epic 1 | 1.2 Testing Infrastructure | 4 | 9 |
| Epic 2 | 2.1 State Repository | 5 | 17 |
| Epic 2 | 2.2 Event Bus | 6 | 16 |
| Epic 2 | 2.3 Runtime Kernel | 3 | 13 |
| Epic 2 | 2.4 Execution Engine | 4 | 24 |
| Epic 2 | 2.5 Scheduler | 3 | 12 |
| Epic 2 | 2.6 Checkpoint Manager | 4 | 17 |
| Epic 2 | 2.7 Recovery Manager | 3 | 13 |
| Epic 2 | 2.8 Memory Manager | 3 | 8 |
| Epic 2 | 2.9 Hardware Monitors | 7 | 25 |
| Epic 3 | 3.1 Dataset Pipeline | 2 | 11 |
| Epic 3 | 3.2 Reasoning Pipeline | 4 | 23 |
| Epic 3 | 3.3 IPC Bridge | 3 | 11 |
| Epic 4 | 4.1 Desktop Shell | 3 | 9 |
| Epic 4 | 4.2 Workspace Views | 6 | 31 |
| Epic 4 | 4.3 Visualization | 4 | 21 |
| Epic 4 | 4.4 User State Management | 3 | 10 |
| Epic 5 | 5.1 Cross-Language Integration | 3 | 20 |
| Epic 5 | 5.2 Plugin System | 3 | 16 |
| Epic 5 | 5.3 Packaging | 5 | 16 |
| Epic 5 | 5.4 Documentation | 4 | 15 |
| **Total** | **22 capabilities** | **80 features** | **~320 person-days** |

---

## Appendix B: Dependency Graph (Critical Path)

The following dependencies define the critical path for the 36-week timeline:

```
Week 0:   Epic 1 (Foundation Infrastructure)
            ↓
Week 4:   Epic 2 Start (Core Runtime)
            │  ┌──────────────────────────────┐
            │  │                              ↓
Week 6:   │  │                Epic 3 Start (Knowledge Engine)
            │  │                 (Dataset Pipeline independent)
            │  │                              ↓
Week 8:   │  │                Epic 3 IPC Bridge depends on Epic 2 Event Bus
            │  │                              ↓
Week 8:   │  │                              Epic 4 Start (Desktop Application)
            │  │                 (Shell independent, views depend on Event Bus)
            │  │                              ↓
Week 18:  │  Epic 2 Complete                  │
            │  │                              │
            ↓  ↓                              ↓
Week 24:  Epic 5 Start (Integration & Release)
            ↓
Week 36:  Release
```

**Critical path:** Epic 1 → Epic 2 (State Repository, Event Bus) → Epic 3 (IPC Bridge) → Epic 5 (Integration) → Release.

**Parallel paths (not on critical path):**
- Epic 3 (Dataset Pipeline, Reasoning Pipeline) can start in parallel with Epic 2
- Epic 4 (Desktop Shell) can start in parallel with Epic 2 and Epic 3
- Epic 4 (Workspace Views) depends on Event Bus but not on full Epic 2 completion
- Epic 5 (Documentation) can start as soon as individual components are stable

---

## Appendix C: Risk Register

| Risk ID | Description | Epic | Likelihood | Impact | Mitigation |
|:--------|:------------|:----:|:----------:|:------:|:-----------|
| R-001 | Concurrent state corruption in State Repository | Epic 2 | Low | Critical | Property-based testing, code review, formal verification of locking protocol |
| R-002 | Event Bus performance under high load | Epic 2 | Medium | High | Load testing, channel sizing, backpressure tuning |
| R-003 | Arrow IPC schema evolution breaks compatibility | Epic 3 | Medium | High | Schema registry with version negotiation; both sides reject incompatible schemas |
| R-004 | Tauri cross-platform UI differences | Epic 4 | Medium | Medium | Test on all three platforms from week 1; use conditional compilation for platform-specific code |
| R-005 | Living chart performance with large datasets | Epic 4 | Medium | High | Decimation strategy, WebGL rendering fallback, progressive loading |
| R-006 | End-to-end test flakiness | Epic 5 | High | Medium | Flaky test detection, retry logic, deterministic test seeds |
| R-007 | Plugin sandbox escape | Epic 5 | Low | Critical | Subprocess isolation, restricted Python environment, capability-based permissions |
| R-008 | Team member availability changes | All | Medium | High | Cross-training, documentation, bus factor analysis for critical components |

---

*End of Engineering Work Breakdown Structure document.*  

**Document version:** 1.0  
**Last updated:** 2026-07-05  
**Next review:** Upon first implementation milestone (Week 8)  
**Maintainer:** Engineering Lead
