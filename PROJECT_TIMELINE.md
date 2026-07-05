# PROJECT_TIMELINE.md — Autonomous Learning Runtime (ALR)

> **Document Status:** FINAL  
> **Last Updated:** 2026-07-05  
> **Owner:** Program Management  
> **Architecture Freeze:** Active — no changes to architecture documents permitted without Architecture Board escalation.

---

## 1. Purpose

A week-by-week engineering timeline is the single source of truth for execution sequencing across four parallel engineering tracks. Without it, each team optimises locally, integration windows are missed, and the critical path is discovered only after delays materialise.

This document serves five concrete purposes:

1. **Synchronisation** — Every engineer, lead, and stakeholder sees exactly what every other team is building in every sprint. Cross-team dependencies are surfaced before they become blockers.
2. **Buffer governance** — The 55 % schedule buffer (16 weeks of slack embedded in a 36-week plan for ~20 weeks of estimated work) is tracked, reported, and consumed with explicit accountability at each sprint review.
3. **Milestone gating** — Each of the six milestones (M0–M5) acts as a hard gate. No team advances past a gate without a passing quality review.
4. **Risk windowing** — Risks are not static register entries. They are assigned to specific weeks where they are most likely to manifest, so mitigation can be pre-positioned.
5. **Architecture traceability** — Every week's deliverables trace back through the module hierarchy to the architecture and ultimately to the ALR vision and philosophy. Nothing is built without a chain of justification.

The timeline is not a Gantt chart that is set once and ignored. It is a living contract updated at each sprint review based on actual velocity, buffer consumption, and risk realisation. Any change to week-level scope requires a documented trade-off and approval from the Program Manager and the Architecture Board.

---

## 2. Week-by-Week Timeline

### Conventions

- **Sprint numbering:** 1–18, each sprint = 2 weeks.
- **Week numbering:** 1–36, continuous.
- **Date ranges:** Shown as ISO 8601 week start (Monday) to week end (Friday). Actual working days may vary by region.
- **Teams:** Runtime (Rust), Knowledge (Python), Desktop (TypeScript), QA/Infrastructure.
- **Deliverables:** Tangible artefacts produced during the week. A deliverable is "done" when it passes the team's definition of done (specified in each team's working agreement).
- **Integration points:** Explicit cross-team coordination activities scheduled for the week.
- **Risks:** Active risks that require monitoring or mitigation during the week. Drawn from the consolidated risk register.

---

### Phase 1: Foundation (Weeks 1–2)

**Objective:** Establish repository structure, CI/CD pipeline, shared tooling, and cross-team conventions so that all three engineering tracks can begin parallel development in Phase 2 with zero environment friction.

---

#### Week 1 — 2026-07-06 to 2026-07-10

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 1 |
| **Phase** | Foundation |
| **Runtime Team (Rust)** | Scaffold crate structure: `alr-core`, `alr-ipc`, `alr-memory`, `alr-scheduler`. Configure `Cargo.toml` workspace with edition 2024. Set up `rustfmt.toml` and `clippy.toml` with agreed conventions. Implement `alr-core/src/lib.rs` with trait definitions for `ExecutionEnvironment`, `MemoryRegion`, `Scheduler`, `IpcChannel`. Write `justfile` for common tasks (build, test, lint, doc). |
| **Knowledge Team (Python)** | Scaffold package structure: `alr_knowledge/`, `alr_knowledge/engine/`, `alr_knowledge/memory/`, `alr_knowledge/ipc/`. Configure `pyproject.toml` with `setuptools`, `ruff` config, `mypy` strict mode. Set up `pytest` with `hypothesis` for property-based tests. Implement stub modules with docstrings and type annotations. |
| **Desktop Team (TypeScript)** | Scaffold monorepo with `pnpm` workspaces: `packages/shell`, `packages/renderer`, `packages/shared`. Configure `tsconfig.json` with `strict: true`, `exactOptionalPropertyTypes: true`. Set up `electron-builder` config for Windows target. Implement placeholder `main.ts` and `preload.ts`. Configure `vitest` and `playwright`. |
| **QA Team** | Define quality policy document (coding standards, test coverage thresholds, performance budgets). Evaluate and select CI provider (GitHub Actions). Create initial CI pipeline: lint → type-check → unit-test → build for all three stacks. Set up `LICENSE`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`. |
| **Milestones** | Sprint 1 planning complete. Repository scaffolded and pushed to `main`. All team members have environment verified. |
| **Integration Points** | Cross-team working agreement signed (branch strategy, PR template, commit message format). Shared IPC schema namespace agreed (`alr.ipc.v1`). |
| **Risks** | **R1 — Environment drift:** Developer machines may diverge. Mitigation: CI pipeline enforces reproducible builds; `rust-toolchain.toml` pins Rust version; Python `constraints.txt` pins dependencies; `package.json` uses `pnpm-lock.yaml`. |
| **Deliverables** | Repository scaffold; CI pipeline definition; working agreement document; environment verification checklist completed by each engineer. |

---

#### Week 2 — 2026-07-13 to 2026-07-17

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 1 |
| **Phase** | Foundation |
| **Runtime Team (Rust)** | Implement memory pool allocator (`alr-memory`): `MemoryPool` struct with fixed-size block allocation, `MemoryRegion` trait with `allocate`, `deallocate`, `reallocate`. Unit tests for allocation patterns (single, sequential, fragmentation). Benchmarks with `criterion` for latency p50/p99. Document memory safety invariants in `SAFETY.md` per region. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/memory/semantic_store.py`: `SemanticStore` class with `put(vector, metadata)`, `get(id)`, `delete(id)`. NumPy ndarray storage with memory-mapped backing. Unit tests for basic CRUD. Document memory layout and supported dtypes. |
| **Desktop Team (TypeScript)** | Implement `packages/shared/src/types.ts` with TypeScript interfaces for ALR data types (`ExecutionState`, `MemorySnapshot`, `KnowledgeEvent`, `IpcMessage`). Implement `packages/shared/src/validation.ts` with Zod schemas for each type. Unit tests for validation. |
| **QA Team** | Implement end-to-end smoke test: scaffold → build → run. Establish baseline performance metrics (build time, binary size, test execution time). Create QA dashboard template. |
| **Milestones** | **M0 — Foundation Complete.** Architecture checkpoint: Architecture Board reviews repository structure, coding standards, and CI pipeline. Gate decision: proceed to Phase 2. |
| **Integration Points** | Shared type definitions reviewed by all teams. IPC message format frozen for initial version. |
| **Risks** | **R2 — CI pipeline fragility:** If CI is flaky, trust erodes. Mitigation: CI must pass 3 consecutive runs before merging M0. |
| **Deliverables** | Memory pool allocator with tests; `SemanticStore` CRUD with tests; shared TypeScript types with Zod schemas; end-to-end smoke test passing; QA dashboard template. |

---

### Phase 2: Core Runtime (Weeks 3–8)

**Objective:** Build the ALR runtime kernel — execution environment, scheduler, IPC substrate, and memory management — entirely in Rust. At the end of this phase, the runtime can load, schedule, execute, and isolate computations communicated over IPC.

---

#### Week 3 — 2026-07-20 to 2026-07-24

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 2 |
| **Phase** | Core Runtime |
| **Runtime Team (Rust)** | Implement `alr-scheduler/src/scheduler.rs`: `Scheduler` struct with `submit(Task)`, `cancel(TaskId)`, `status(TaskId)`. Task lifecycle states: `Pending`, `Running`, `Completed`, `Failed`, `Cancelled`. Simple FIFO policy initially. Unit tests for lifecycle transitions. |
| **Knowledge Team (Python)** | Begin embedding pipeline prototype: `alr_knowledge/engine/embedder.py` with abstract `Embedder` base class. Implement `SentenceTransformerEmbedder` concrete subclass. Unit tests with real model (lightweight, `all-MiniLM-L6-v2`). Measure embedding latency for single and batch inputs. |
| **Desktop Team (TypeScript)** | Set up Electron shell: `packages/shell/src/main.ts` with `BrowserWindow` creation, IPC handler registration, window management. `packages/shell/src/preload.ts` with context bridge exposing `alr.*` API surface. Verify window opens and renders. |
| **QA Team** | Implement contract tests for IPC message format (cross-language serialisation round-trip). Define performance budget for scheduler: task submission < 100 µs p99. |
| **Milestones** | Sprint 2 planning. First cross-team integration test (Rust → Python via JSON over stdin). |
| **Integration Points** | Runtime and Knowledge teams agree on embedding request/response IPC message structure. |
| **Risks** | **R3 — Scheduler starvation:** Simple FIFO may cause head-of-line blocking. Mitigation: Week 5 plan includes pre-emption extension. |
| **Deliverables** | Skeleton scheduler with FIFO policy; `Embedder` base class + `SentenceTransformerEmbedder`; Electron shell rendering; IPC contract tests. |

---

#### Week 4 — 2026-07-27 to 2026-07-31

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 2 |
| **Phase** | Core Runtime |
| **Runtime Team (Rust)** | Implement `IpcChannel` trait in `alr-ipc/src/channel.rs`: `send(Message)`, `receive() -> Message`, `try_receive() -> Option<Message>`. Implement `UnixChannel` (Linux/macOS) and `TcpChannel` (cross-platform fallback). Binary serialisation with `bincode`. Unit tests for round-trip, backpressure, connection lifecycle. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/classifier.py`: `Classifier` base class with `predict(embedding) -> Label` method. Implement `KNNClassifier` and `LogisticRegressionClassifier` using `scikit-learn`. Unit tests with synthetic data. Benchmark prediction latency. |
| **Desktop Team (TypeScript)** | Implement `packages/shell/src/ipc.ts`: IPC client using Electron `ipcRenderer` → `ipcMain` bridge. Implement message serialisation/deserialisation matching the shared Zod schemas. Unit tests for send/receive round-trip. |
| **QA Team** | Conduct first quality gate review (Sprint 2). Coverage thresholds must meet: Rust ≥ 75 %, Python ≥ 70 %, TypeScript ≥ 70 %. |
| **Milestones** | First cross-team integration test passing (Rust scheduler → IPC → Python embedder). |
| **Integration Points** | Runtime + Knowledge teams run end-to-end test: Rust sends embedding request via IPC, Python embeds, returns result. |
| **Risks** | **R4 — IPC performance:** `bincode` serialisation may be too slow for high-throughput paths. Mitigation: Benchmarks this week; switch to `flatbuffers` in Week 6 if p50 > 10 µs. |
| **Deliverables** | `IpcChannel` implementation with two backends; `Classifier` base + two implementations; Electron IPC client; end-to-end integration test passing; QG1 report. |

---

#### Week 5 — 2026-08-03 to 2026-08-07

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 3 |
| **Phase** | Core Runtime |
| **Runtime Team (Rust)** | Extend scheduler with priority levels (Low, Normal, High, Critical) and pre-emptive scheduling via cooperative yield points. Implement `yield_now()` in task execution loop. Add scheduler metrics: queue depth, wait time, turnaround time. Unit tests for priority ordering and pre-emption. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/planner.py`: `ActionPlanner` base class with `plan(goal, context) -> Sequence[Action]`. Implement `GoalTreePlanner` using goal decomposition. Unit tests with toy domains (block world). Document planning algorithm and complexity bounds. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/App.tsx` with React 19, `@tanstack/react-router` route tree. Create placeholder views: `DashboardView`, `ExecutionView`, `MemoryView`, `KnowledgeView`. Set up `zustand` store for application state. Write integration tests for routing. |
| **QA Team** | Establish performance regression suite. Run scheduler benchmarks against baseline (Week 3). Report drift. |
| **Milestones** | Sprint 3 planning. Performance baseline v2 captured. |
| **Integration Points** | Desktop team confirms IPC bridge works with real Runtime messages (not just synthetic). |
| **Risks** | **R5 — Planning complexity:** Goal decomposition may not scale to real-world tasks. Mitigation: Keep `GoalTreePlanner` as v1; design `Planner` trait to allow swap to LLM-based planner in Phase 3. |
| **Deliverables** | Priority scheduler with pre-emption; `GoalTreePlanner` with toy-domain tests; React app skeleton with routing; performance regression suite. |

---

#### Week 6 — 2026-08-10 to 2026-08-14

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 3 |
| **Phase** | Core Runtime |
| **Runtime Team (Rust)** | Implement `alr-ipc/src/serialization.rs` with `flatbuffers` codegen for IPC messages. Replace `bincode` with `flatbuffers` in `IpcChannel`. Re-run IPC benchmarks. Implement connection pooling in `IpcChannel` for concurrent channels. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/ipc/flatbuffers_codec.py`: FlatBuffers decoder for IPC messages. Implement `IpcHandler` class that listens for messages, dispatches to registered handlers, and returns responses. Unit tests using loopback channel. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/views/DashboardView.tsx` with real-time state display using `zustand` subscriptions. Connect to Electron IPC bridge for live `ExecutionState` updates. Integration test with simulated runtime. |
| **QA Team** | Run cross-team IPC performance test (Rust → Python → TypeScript round-trip). Report p50, p95, p99 latencies. |
| **Milestones** | FlatBuffers IPC migration complete. Round-trip latency baseline established. |
| **Integration Points** | All three teams participate in IPC round-trip test. Message format finalised. |
| **Risks** | **R4 mitigated** if FlatBuffers meets latency targets. Otherwise, escalate to Architecture Board. |
| **Deliverables** | FlatBuffers IPC integration (Rust + Python); connection pooling; DashboardView with live state; IPC round-trip performance report. |

---

#### Week 7 — 2026-08-17 to 2026-08-21

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 4 |
| **Phase** | Core Runtime |
| **Runtime Team (Rust)** | Implement `ExecutionEnvironment` trait in `alr-core`: `init(config)`, `load(module)`, `execute(context)`, `shutdown()`. Implement `SandboxedEnv` using WebAssembly runtime (`wasmtime`) for isolated computation execution. Unit tests for sandbox creation, code loading, execution, resource limits (memory, CPU). |
| **Knowledge Team (Python)** | Implement `alr_knowledge/memory/vector_index.py`: `VectorIndex` with `ANN` approximate nearest neighbour search using `hnswlib`. `add(vectors, ids)`, `search(query_vector, k) -> List[(id, score)]`. Unit tests for recall and latency at various index sizes (1K, 10K, 100K vectors). |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/views/ExecutionView.tsx` with task list, status badges, and execution timeline. Connect to IPC for real-time task updates. Unit and integration tests. |
| **QA Team** | Draft integration test plan for M1 (Core Runtime Complete). Define pass/fail criteria for each capability. |
| **Milestones** | Sprint 4 planning. Execution environment prototype functional. |
| **Integration Points** | Runtime team provides `ExecutionEnvironment` API spec to Desktop team for UI wiring. |
| **Risks** | **R6 — WASM sandbox overhead:** `wasmtime` startup overhead may exceed 100 ms. Mitigation: Implement instance pooling. |
| **Deliverables** | `SandboxedEnv` (wasmtime) with resource limits; `VectorIndex` (HNSW) with recall benchmarks; `ExecutionView` with live task feed; M1 integration test plan draft. |

---

#### Week 8 — 2026-08-24 to 2026-08-28

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 4 |
| **Phase** | Core Runtime |
| **Runtime Team (Rust)** | Complete `alr-core` integration: wire `Scheduler` → `ExecutionEnvironment` → `MemoryPool` → `IpcChannel`. Implement runtime lifecycle management (`Runtime::start()`, `Runtime::stop()`). Write integration tests covering: submit task → schedule → execute → return result. Produce runtime API documentation with `rustdoc`. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/engine.py`: `KnowledgeEngine` class that composes `Embedder`, `Classifier`, `Planner`, `SemanticStore`, `VectorIndex`. Implement `process(query) -> Response` end-to-end method. Integration tests with synthetic data. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/views/MemoryView.tsx` showing memory pool state and semantic store contents. Connect to IPC for data. Implement `packages/renderer/src/components/MemoryGraph.tsx` with D3.js force-directed graph visualisation. |
| **QA Team** | Run M1 quality gate: full integration test suite against M1 criteria. Report results to Architecture Board. |
| **Milestones** | **M1 — Core Runtime Complete.** Architecture checkpoint: Runtime integration tests pass; KnowledgeEngine integration tests pass; Desktop views functional. Gate decision: proceed to Phase 3. |
| **Integration Points** | Final Phase 2 integration test (all three teams). IPC schema frozen for Phase 3. Arrow IPC schema delivered to Knowledge team. |
| **Risks** | **R7 — Integration test failure:** Any failing M1 criterion blocks gate. Mitigation: buffer week (Sprint 4 ends Friday; gate review Monday of Week 9). |
| **Deliverables** | `alr-core` runtime integration; `KnowledgeEngine` composition; `MemoryView` with D3 graph; M1 quality gate report; Arrow IPC schema v1. |

---

### Phase 3: Knowledge Engine (Weeks 9–16)

**Objective:** Build the Python-based knowledge engine — persistent memory, learning loops, recommendation, and Arrow IPC integration with the Rust runtime. At the end of this phase, the knowledge engine can autonomously process information, update its models, and communicate results back to the runtime over high-performance IPC.

---

#### Week 9 — 2026-09-01 to 2026-09-04

*(Note: 4-day week due to Labour Day in some regions)*

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 5 |
| **Phase** | Knowledge Engine |
| **Runtime Team (Rust)** | Implement Arrow IPC transport layer in `alr-ipc`: zero-copy Arrow arrays via `arrow-flight` or direct `ArrowArray` FFI. Implement `ArrowIpcChannel` wrapping existing `IpcChannel` with Arrow schema negotiation. Unit tests for Arrow round-trip and schema evolution. |
| **Knowledge Team (Python)** | Integrate Arrow IPC in `alr_knowledge/ipc/arrow_codec.py`: convert `EmbeddingResult`, `ClassificationResult`, `PlanResult` to Arrow tables. Implement `ArrowIpcHandler` that communicates over shared memory (Unix domain or Windows named pipe). Integration tests with Rust `ArrowIpcChannel`. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/hooks/useExecution.ts` custom hook with `useSyncExternalStore` for real-time execution state. Implement `packages/renderer/src/views/KnowledgeView.tsx` placeholder with model status cards. |
| **QA Team** | Arrow IPC cross-platform compatibility test matrix: Linux, macOS, Windows. Validate schema evolution (add field, remove field, change type). |
| **Milestones** | Sprint 5 planning. Arrow IPC integration begins. |
| **Integration Points** | Runtime + Knowledge teams pair on Arrow IPC integration. Schema versioning strategy finalised. |
| **Risks** | **R8 — Arrow IPC cross-platform:** Windows named pipe semantics differ from Unix domain sockets. Mitigation: Abstraction layer in `alr-ipc` with platform-specific backends. |
| **Deliverables** | `ArrowIpcChannel` (Rust); `ArrowIpcHandler` (Python); cross-platform Arrow IPC test report. |

---

#### Week 10 — 2026-09-08 to 2026-09-12

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 5 |
| **Phase** | Knowledge Engine |
| **Runtime Team (Rust)** | Implement event system in `alr-core`: `EventBus` with topics (`task.submitted`, `task.completed`, `memory.allocated`, `error`). Implement `EventSubscriber` trait and `EventHandler` registry. Unit tests for publish/subscribe, filtering, and backpressure. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/learning_loop.py`: `LearningLoop` class with `observe(event)`, `learn()`, `adapt()` cycle. Implement `OnlineLearningAdaptor` wrapping `scikit-learn` `SGDClassifier` for incremental updates. Unit tests with streaming data. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/components/EventLog.tsx` with virtualised (`@tanstack/virtual`) event list. Colored by severity. Search and filter. Integration test. |
| **QA Team** | Event system latency benchmarks: publish → subscriber callback latency at various event rates (100/s, 1K/s, 10K/s). |
| **Milestones** | Learning loop prototype functional. Event system operational. |
| **Integration Points** | Event schema aligned across all three teams. Knowledge team subscribes to runtime events. |
| **Risks** | **R9 — Learning loop convergence:** Online learner may not converge on sparse events. Mitigation: Fallback to batch retraining every N events. |
| **Deliverables** | `EventBus` with topics; `LearningLoop` with `OnlineLearningAdaptor`; `EventLog` component; event latency benchmarks. |

---

#### Week 11 — 2026-09-15 to 2026-09-19

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 6 |
| **Phase** | Knowledge Engine |
| **Runtime Team (Rust)** | Implement `alr-memory/src/region.rs`: multiple memory region types (`StackRegion`, `HeapRegion`, `MmapRegion`) with configurable policies (fixed, grow, mmap). Implement `MemoryInspector` for snapshotting region state. Unit tests for allocation patterns and memory pressure scenarios. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/memory/episodic_memory.py`: `EpisodicMemory` class storing time-indexed experiences. Implement `recall(window_start, window_end)`, `consolidate()`, `forget(retention_threshold)`. Unit tests. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/components/MemoryTimeline.tsx`: Gantt-like visualisation of memory regions over time with zoom/pan. Use D3.js. |
| **QA Team** | Memory subsystem stress test: allocate → deallocate → fragment → compact. Measure fragmentation ratio. |
| **Milestones** | Sprint 6 planning. Memory region diversification complete. |
| **Integration Points** | `MemoryInspector` output format shared with Desktop for visualisation. |
| **Risks** | **R10 — Memory fragmentation:** Long-running runtime may fragment memory. Mitigation: Compact-on-OOM strategy. |
| **Deliverables** | `StackRegion`, `HeapRegion`, `MmapRegion`; `EpisodicMemory` with consolidation; `MemoryTimeline` component; memory stress test report. |

---

#### Week 12 — 2026-09-22 to 2026-09-26

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 6 |
| **Phase** | Knowledge Engine |
| **Runtime Team (Rust)** | Expose `MemoryInspector` state through IPC so Desktop can consume it. Implement `alr-core/src/state.rs`: `RuntimeState` struct that aggregates scheduler, memory, and event state. Add `state()` method to `Runtime` for polling. Unit tests for state consistency. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/recommender.py`: `Recommender` base class with `recommend(context, k) -> List[Recommendation]`. Implement `CollaborativeRecommender` using embedding similarity + historical patterns. Unit tests with synthetic user profiles. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/store/runtimeStore.ts`: `zustand` store connected to `RuntimeState` IPC stream. Implement `useRuntimeState` hook. Integration test with simulated state. |
| **Milestones** | Runtime state observable via IPC. Recommender prototype functional. |
| **Integration Points** | Runtime → Desktop: `RuntimeState` observable. Knowledge → Desktop: recommendation schema agreed. |
| **Risks** | **R11 — State polling overhead:** Polling state at high frequency may degrade runtime performance. Mitigation: Event-driven state pushes instead of polling. |
| **Deliverables** | `RuntimeState` aggregation; `CollaborativeRecommender`; `runtimeStore` with IPC connection; recommender schema agreed. |

---

#### Week 13 — 2026-09-29 to 2026-10-03

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 7 |
| **Phase** | Knowledge Engine |
| **Runtime Team (Rust)** | Implement `alr-scheduler/src/policy.rs`: pluggable scheduling policies. Extract FIFO into `FifoPolicy`. Implement `RoundRobinPolicy` and `PriorityPolicy`. Policy interface: `select(queues, metrics) -> Option<Task>`. Unit tests for each policy. Policy benchmark comparison. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/active_learner.py`: `ActiveLearner` class implementing uncertainty sampling and diversity sampling. `label_request(uncertainty_threshold) -> List[Query]`. Integration with `Embedder` and `Classifier`. Unit tests. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/views/SettingsView.tsx` with configuration panels for runtime, knowledge, and display settings. Persistence via `electron-store`. Unit and integration tests. |
| **QA Team** | Scheduling policy benchmark suite. Report throughput and fairness metrics for each policy under various workloads. |
| **Milestones** | Sprint 7 planning. Active learning prototype functional. |
| **Integration Points** | Scheduling policy selection exposed via settings UI → IPC → Runtime. |
| **Risks** | None new. Monitor R3 (scheduler starvation) for priority policy. |
| **Deliverables** | Pluggable scheduling policies (FIFO, RR, Priority); `ActiveLearner` with uncertainty sampling; `SettingsView` with persistence; scheduling benchmark report. |

---

#### Week 14 — 2026-10-06 to 2026-10-10

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 7 |
| **Phase** | Knowledge Engine |
| **Runtime Team (Rust)** | Implement `alr-core/src/telemetry.rs`: metrics collection using `metrics` crate. Export counters, histograms, gauges for scheduler, memory, IPC, execution. Implement `MetricsExporter` trait with `PrometheusExporter`. Unit tests for metric recording. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/model_registry.py`: `ModelRegistry` for versioning and managing ML models. `register(name, version, model)`, `load(name, version)`, `list()`, `rollback(name, version)`. Unit tests. Implement model health monitoring (staleness, drift detection). |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/components/RecommendationsPanel.tsx`: display recommendations from Knowledge Engine. Cards with title, confidence, source, action buttons. Integration test with mock recommender. |
| **Milestones** | Recommendations available for desktop display. Model registry operational. |
| **Integration Points** | Knowledge → Desktop: recommendation data format frozen. Desktop consumes recommendations. |
| **Risks** | **R12 — Model drift:** Deployed models may degrade over time. Mitigation: Drift detection in `ModelRegistry` triggers retraining. |
| **Deliverables** | Prometheus metrics exporter; `ModelRegistry` with versioning and drift detection; `RecommendationsPanel` component. |

---

#### Week 15 — 2026-10-13 to 2026-10-17

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 8 |
| **Phase** | Knowledge Engine |
| **Runtime Team (Rust)** | Implement `alr-core/src/health.rs`: health check endpoints (`/livez`, `/readyz`). Implement `HealthChecker` that probes scheduler, memory, IPC, and execution subsystems. Unit tests for health state transitions (healthy → degraded → unhealthy). |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/pipeline.py`: composable processing pipeline. `Pipeline(steps: list[Step])` where each `Step` has `process(input) -> output`. Implement `EmbeddingStep`, `ClassificationStep`, `PlanningStep`, `RecommendationStep`. Integration tests for composite pipelines. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/views/PipelineView.tsx`: directed graph visualisation of active pipelines. Node status colouring (idle, running, error). D3.js for layout. |
| **QA Team** | Health check integration test: simulate subsystem failures and verify health state propagation. |
| **Milestones** | Sprint 8 planning. Composable pipeline framework functional. |
| **Integration Points** | Pipeline status exposed via IPC for Desktop visualisation. |
| **Risks** | None new. Monitor pipeline composition complexity. |
| **Deliverables** | Health check endpoints (`/livez`, `/readyz`); `Pipeline` framework with four step implementations; `PipelineView` with D3 graph; health check integration test passing. |

---

#### Week 16 — 2026-10-20 to 2026-10-24

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 8 |
| **Phase** | Knowledge Engine |
| **Runtime Team (Rust)** | Complete Phase 3 integration: Runtime publishes health and telemetry; full IPC round-trip with Knowledge Engine; error handling for all failure modes. Produce integration test report. |
| **Knowledge Team (Python)** | Finalise Knowledge Engine: `KnowledgeEngine` v2 with full pipeline, learning loop, model registry, active learning, recommendation. Integration tests with Runtime via Arrow IPC. Document all public APIs. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/views/HealthView.tsx`: system health dashboard with subsystem status, metrics sparklines, and alert list. |
| **QA Team** | Run M2 quality gate: full integration test suite. Validate IPC-connected Knowledge Engine delivers results within latency budget. |
| **Milestones** | **M2 — Knowledge Engine Complete (IPC connected).** Integration checkpoint: Knowledge Engine communicates bidirectionally with Runtime over Arrow IPC; Desktop displays knowledge results. Gate decision: proceed to Phase 4. |
| **Integration Points** | Final Phase 3 integration test. Arrow IPC schema frozen for Phase 4. Handover: Knowledge engine API surface documented. |
| **Risks** | **R7 repeated** — Integration test failure blocks gate. |
| **Deliverables** | Phase 3 integration test report; `KnowledgeEngine` v2 with full pipeline; `HealthView` dashboard; M2 quality gate report. |

---

### Phase 4: Desktop Shell (Weeks 17–24)

**Objective:** Build the production-grade Electron/React desktop application — shell, window management, visualisation, user preferences, and native OS integration. At the end of this phase, the desktop shell is a fully functional user interface for the ALR runtime and knowledge engine.

---

#### Week 17 — 2026-10-27 to 2026-10-31

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 9 |
| **Phase** | Desktop Shell |
| **Runtime Team (Rust)** | Implement `alr-core/src/config.rs`: configuration loading (TOML files + env vars + CLI args). `Config` struct with sections for scheduler, memory, IPC, execution. Config validation with `serde`. Unit tests for precedence and validation. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/api/rest.py`: FastAPI REST API for Knowledge Engine. Endpoints: `/embed`, `/classify`, `/plan`, `/recommend`, `/learn`, `/health`. Async handlers. Integration tests with `httpx`. |
| **Desktop Team (TypeScript)** | Implement window management system in `packages/shell/src/windowManager.ts`: create/destroy/list windows, window layouts (tile, stack, grid), window state persistence. Unit tests. Implement `packages/shell/src/menu.ts` application menu with keyboard shortcuts. |
| **QA Team** | Desktop build pipeline: electron-builder config for Windows installer (NSIS). Verify installer creates start menu entry, desktop shortcut, and uninstaller. |
| **Milestones** | Sprint 9 planning. Desktop shell window management functional. |
| **Integration Points** | Desktop team consumes Knowledge Engine REST API (if IPC unavailable). Config schema agreed across teams. |
| **Risks** | **R13 — Windows packaging complexity:** NSIS installer may have unexpected behaviours. Mitigation: Test installer on clean Windows VM. |
| **Deliverables** | Configuration system (TOML + env + CLI); FastAPI REST API for Knowledge Engine; window management system; Windows installer prototype. |

---

#### Week 18 — 2026-11-03 to 2026-11-07

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 9 |
| **Phase** | Desktop Shell |
| **Runtime Team (Rust)** | Implement `alr-core/src/plugin.rs`: plugin system for Runtime. `Plugin` trait with `on_load(runtime)`, `on_unload(runtime)`. Implement `PluginManager` for loading dynamic libraries (`.dll`/`.so`/`.dylib`). Unit tests with a mock plugin. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/feedback.py`: `FeedbackLoop` that accepts user feedback (thumbs up/down, correction) and updates models. Implement `FeedbackStore` with SQLite backing. Unit tests. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/components/TitleBar.tsx`: custom title bar with traffic light buttons (minimise, maximise, close), app menu, window title. Platform-adaptive (Windows, macOS, Linux). |
| **QA Team** | Cross-platform desktop smoke test: launch, render, interact, close on Windows, macOS, Linux. |
| **Milestones** | Plugin system functional. Feedback loop prototype. Custom title bar rendering. |
| **Integration Points** | Feedback from Desktop → Knowledge Engine via IPC or REST. |
| **Risks** | **R14 — Plugin ABI stability:** Dynamic library ABI may break across Rust compiler versions. Mitigation: Use C-ABI wrapper. |
| **Deliverables** | Plugin system with `PluginManager`; `FeedbackLoop` with `FeedbackStore`; custom title bar; cross-platform smoke test report. |

---

#### Week 19 — 2026-11-10 to 2026-11-14

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 10 |
| **Phase** | Desktop Shell |
| **Runtime Team (Rust)** | Implement `alr-memory/src/compaction.rs`: memory compaction algorithm. `compact(region) -> Result` that defragments memory pages. Trigger policies: threshold-based, OOM-triggered, periodic. Unit tests for fragmentation reduction. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/scheduler.py`: intelligent scheduling of learning tasks. `LearningScheduler` prioritises tasks based on uncertainty, recency, and user feedback. Integration with `ActiveLearner`. Unit tests. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/components/SystemTray.tsx`: system tray icon with context menu (show/hide, quit, status). Native notifications for events. Cross-platform implementation. |
| **QA Team** | Performance profiling session: identify top-5 bottlenecks in desktop shell (startup time, memory usage, IPC latency). |
| **Milestones** | Sprint 10 planning. Memory compaction operational. Learning scheduler prototype. |
| **Integration Points** | Learning scheduler priorities communicated via IPC to Runtime scheduler. |
| **Deliverables** | Memory compaction with three trigger policies; `LearningScheduler`; `SystemTray` with notifications; performance profiling report. |

---

#### Week 20 — 2026-11-17 to 2026-11-21

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 10 |
| **Phase** | Desktop Shell |
| **Runtime Team (Rust)** | Implement `alr-ipc/src/security.rs`: IPC authentication and authorisation. `IpcAuthenticator` with token-based handshake. `IpcAuthorizer` with capability-based access control. Unit tests for auth success, auth failure, privilege escalation attempts. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/cache.py`: `KnowledgeCache` with LRU and TTL policies. Cache embeddings, classifications, plans. `CacheMetrics` for hit rate, miss rate, eviction count. Unit tests. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/views/PluginView.tsx`: plugin management UI — list installed plugins, enable/disable, configure. Communicate with Runtime plugin system. |
| **QA Team** | Security audit: IPC authentication, input validation, privilege separation. Report findings. |
| **Milestones** | IPC security layer complete. Knowledge cache operational. Plugin management UI functional. |
| **Integration Points** | Plugin enable/disable from Desktop → Runtime via IPC. |
| **Risks** | **R15 — IPC auth overhead:** Token verification may add latency to every IPC call. Mitigation: Cached session tokens with periodic re-authentication. |
| **Deliverables** | IPC authentication and authorisation; `KnowledgeCache` with LRU + TTL; `PluginView` UI; security audit report. |

---

#### Week 21 — 2026-11-24 to 2026-11-28

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 11 |
| **Phase** | Desktop Shell |
| **Runtime Team (Rust)** | Implement `alr-core/src/snapshot.rs`: runtime snapshot and restore. `SnapshotManager` serialises runtime state (scheduler queues, memory regions, IPC channels) to persistent storage. `restore(snapshot_id)`. Unit tests for round-trip fidelity. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/export.py`: model export functionality. `export_model(name, format)` supporting ONNX and Pickle formats. `import_model(path)`. Unit tests for export round-trip and cross-version compatibility. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/views/ExportView.tsx`: export wizard UI for runtime snapshots, knowledge models, and logs. Progress indication. |
| **QA Team** | Snapshot/restore integration test: snapshot → simulate crash → restore → verify state consistency. |
| **Milestones** | Sprint 11 planning. Snapshot/restore cycle operational. Model export functional. |
| **Integration Points** | Export format compatibility agreed (snapshot format, model formats). |
| **Risks** | **R16 — Snapshot size explosion:** Large runtime state may produce multi-GB snapshots. Mitigation: Incremental snapshot strategy. |
| **Deliverables** | `SnapshotManager` with save/restore; model export to ONNX/Pickle; `ExportView` wizard; snapshot/restore integration test report. |

---

#### Week 22 — 2026-12-01 to 2026-12-05

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 11 |
| **Phase** | Desktop Shell |
| **Runtime Team (Rust)** | Implement `alr-core/src/logging.rs`: structured logging with `tracing` crate. Log levels (error, warn, info, debug, trace). `FileLogger` and `ConsoleLogger` backends. Log rotation. Unit tests. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/audit.py`: `AuditLogger` recording all knowledge operations (embed, classify, plan, recommend, learn). `AuditQuery` for searching audit log. SQLite backing. Unit tests. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/components/LogViewer.tsx`: real-time log viewer with tailing, filtering, search, highlighting. Virtualised list. Connect to Runtime and Knowledge log streams. |
| **QA Team** | Log volume stress test: sustained high-throughput logging (10K events/sec). Measure log loss, I/O impact, disk usage. |
| **Milestones** | Structured logging operational across all three stacks. Audit trail functional. |
| **Integration Points** | Log format standardisation (JSON) across all teams for unified viewing. |
| **Deliverables** | Structured logging with `tracing`; `AuditLogger` with query; `LogViewer` component; log volume stress test report. |

---

#### Week 23 — 2026-12-08 to 2026-12-12

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 12 |
| **Phase** | Desktop Shell |
| **Runtime Team (Rust)** | Implement `alr-core/src/update.rs`: self-update mechanism. `UpdateChecker` queries update manifest. `UpdateApplier` downloads and applies update. Rollback support. Unit tests. |
| **Knowledge Team (Python)** | Implement `alr_knowledge/engine/ensemble.py`: ensemble model support. `EnsembleModel` combines multiple classifiers/embedders with voting or stacking. `EnsembleTrainer` for training ensemble components. Unit tests. |
| **Desktop Team (TypeScript)** | Implement `packages/renderer/src/components/UpdateNotification.tsx`: update notification banner. Download progress indicator. Restart prompt. |
| **QA Team** | Update integration test: update from v1 → v2, verify state migration, rollback. |
| **Milestones** | Sprint 12 planning. Self-update mechanism operational. Ensemble model support. |
| **Integration Points** | Update manifest schema agreed. Version numbering scheme finalised (semver). |
| **Risks** | **R17 — Update failure recovery:** Failed update must not brick the runtime. Mitigation: Dual-boot partition strategy. |
| **Deliverables** | `UpdateChecker` + `UpdateApplier` with rollback; `EnsembleModel` + `EnsembleTrainer`; `UpdateNotification` component; update integration test report. |

---

#### Week 24 — 2026-12-15 to 2026-12-19

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 12 |
| **Phase** | Desktop Shell |
| **Runtime Team (Rust)** | Complete Phase 4 integration: full runtime API surface stable, documented, and tested. Produce runtime API reference. |
| **Knowledge Team (Python)** | Complete Phase 4 integration: full knowledge API surface stable, documented, and tested. Produce knowledge API reference. |
| **Desktop Team (TypeScript)** | Complete desktop shell: all views functional, window management complete, native integrations verified, settings persistent, keyboard shortcuts working. Produce user manual draft. |
| **QA Team** | Run M3 quality gate: desktop shell must pass full integration test, UI smoke test, and performance budget. |
| **Milestones** | **M3 — Desktop Shell Complete.** Runtime checkpoint: all three stacks independently functional with stable APIs. Gate decision: proceed to Phase 5. |
| **Integration Points** | Final Phase 4 integration test. API surfaces frozen for integration phase. |
| **Risks** | **R7 repeated** — Integration test failure blocks gate. |
| **Deliverables** | Runtime API reference; Knowledge API reference; User manual draft; M3 quality gate report. |

---

### Phase 5: Integration & Polish (Weeks 25–36)

**Objective:** Integrate all three stacks into a single cohesive product. Performance optimisation, defect fixing, documentation, and release preparation. At the end of this phase, ALR v1.0 is ready for production use.

---

#### Week 25 — 2025-12-22 to 2025-12-26

*(Note: Holiday week — reduced capacity. Critical path work only.)*

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 13 |
| **Phase** | Integration & Polish |
| **Runtime Team (Rust)** | Fix critical defects identified in M3 quality gate. Prioritise P0/P1 bugs. |
| **Knowledge Team (Python)** | Fix critical defects identified in M3 quality gate. Prioritise P0/P1 bugs. |
| **Desktop Team (TypeScript)** | Fix critical defects identified in M3 quality gate. Prioritise P0/P1 bugs. |
| **QA Team** | Triage defect backlog. Update integration test suite for Phase 5. |
| **Milestones** | Sprint 13 planning (light due to holiday). Defect backlog triaged. |
| **Integration Points** | Cross-team defect triage session. |
| **Risks** | **R18 — Holiday capacity:** ~50 % capacity this week. Mitigation: Only critical defects scheduled. |
| **Deliverables** | Defect backlog triage report; P0 defect fixes (if any). |

---

#### Week 26 — 2026-12-29 to 2027-01-02

*(Note: Holiday week — reduced capacity. No critical deliverables.)*

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 13 |
| **Phase** | Integration & Polish |
| **Runtime Team (Rust)** | Overflow from Week 25 if needed. Otherwise, documentation improvements. |
| **Knowledge Team (Python)** | Overflow from Week 25 if needed. Otherwise, documentation improvements. |
| **Desktop Team (TypeScript)** | Overflow from Week 25 if needed. Otherwise, documentation improvements. |
| **QA Team** | Documentation review. |
| **Milestones** | None. |
| **Integration Points** | None. |
| **Risks** | **R18 continued.** |
| **Deliverables** | Documentation improvements. |

---

#### Week 27 — 2027-01-05 to 2027-01-09

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 14 |
| **Phase** | Integration & Polish |
| **Runtime Team (Rust)** | Begin full-system integration: Runtime + Knowledge Engine end-to-end workflow. Wire all subsystems together. Integration tests for complete user scenarios. |
| **Knowledge Team (Python)** | Begin full-system integration: Knowledge Engine consuming real Runtime events, producing recommendations consumed by Desktop. |
| **Desktop Team (TypeScript)** | Begin full-system integration: Desktop connecting to live Runtime and Knowledge Engine. End-to-end UI workflow tests. |
| **QA Team** | Full-system integration test plan execution. Track pass/fail by scenario. |
| **Milestones** | Sprint 14 planning. Full-system integration begins. |
| **Integration Points** | Daily cross-team integration stand-up. Integration issue tracker active. |
| **Risks** | **R19 — Integration surprises:** Previously untested interactions surface defects. Mitigation: Dedicated 4-week integration window (Weeks 27–30). |
| **Deliverables** | First full-system integration test results; integration issue tracker populated. |

---

#### Week 28 — 2027-01-12 to 2027-01-16

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 14 |
| **Phase** | Integration & Polish |
| **All Teams** | Focus on resolving integration defects. Cross-team pairing sessions. |
| **QA Team** | Regression test suite execution. Update test cases based on integration findings. |
| **Milestones** | Integration defect burn-down begins. |
| **Integration Points** | Cross-team defect resolution pairs. |
| **Risks** | **R19 active.** |
| **Deliverables** | Integration defect closure report (weekly burn-down). |

---

#### Week 29 — 2027-01-19 to 2027-01-23

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 15 |
| **Phase** | Integration & Polish |
| **Runtime Team (Rust)** | Performance optimisation: scheduler throughput, memory allocation speed, IPC latency. Profile-driven optimisation. |
| **Knowledge Team (Python)** | Performance optimisation: embedding throughput, classification latency, recommendation speed. Profile-driven optimisation. |
| **Desktop Team (TypeScript)** | Performance optimisation: startup time, memory usage, render performance. Profile-driven optimisation. |
| **QA Team** | Performance benchmark suite execution. Compare against baseline. |
| **Milestones** | Sprint 15 planning. Performance optimisation begins. |
| **Integration Points** | Performance budgets revisited; cross-team optimisation priorities negotiated. |
| **Risks** | **R20 — Performance regression:** Optimisation in one area may degrade another. Mitigation: Full benchmark suite run before/after every optimisation. |
| **Deliverables** | Performance optimisation report (before/after). |

---

#### Week 30 — 2027-01-26 to 2027-01-30

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 15 |
| **Phase** | Integration & Polish |
| **All Teams** | Continue performance optimisation. Target: meet all performance budgets defined in Week 4. |
| **QA Team** | Performance gate review: verify all metrics meet or exceed budgets. |
| **Milestones** | Performance optimisation window closes. |
| **Integration Points** | Performance results shared at sprint review. |
| **Risks** | **R20 active.** |
| **Deliverables** | Performance gate review report; optimisation summary. |

---

#### Week 31 — 2027-02-02 to 2027-02-06

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 16 |
| **Phase** | Integration & Polish |
| **Runtime Team (Rust)** | Documentation sprint: API docs, architecture docs, operator guide. Review existing docs for accuracy. |
| **Knowledge Team (Python)** | Documentation sprint: API docs, algorithm descriptions, integration guide. |
| **Desktop Team (TypeScript)** | Documentation sprint: user manual, admin guide, developer guide. |
| **QA Team** | Documentation review: verify accuracy, completeness, consistency. |
| **Milestones** | Sprint 16 planning. Documentation sprint. |
| **Integration Points** | Cross-team documentation alignment. |
| **Risks** | None new. |
| **Deliverables** | Updated API docs; operator guide draft; user manual final draft; admin guide draft. |

---

#### Week 32 — 2027-02-09 to 2027-02-13

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 16 |
| **Phase** | Integration & Polish |
| **All Teams** | Final integration testing. Full end-to-end scenarios. Edge case testing. |
| **QA Team** | Run M4 quality gate: integration complete criterion. |
| **Milestones** | **M4 — Integration Complete.** Integration checkpoint: all three stacks fully integrated, end-to-end scenarios passing, performance budgets met. Gate decision: proceed to release preparation. |
| **Integration Points** | Final cross-team integration test. |
| **Risks** | **R7 repeated.** |
| **Deliverables** | M4 quality gate report; end-to-end test results; integration completion certificate. |

---

#### Week 33 — 2027-02-16 to 2027-02-20

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 17 |
| **Phase** | Integration & Polish |
| **All Teams** | Defect fixing: P0 and P1 bugs only. Triage P2/P3 to backlog. |
| **QA Team** | Regression test suite: full execution. Verify no new regressions. |
| **Milestones** | Sprint 17 planning. Release candidate 1 (RC1) cut. |
| **Integration Points** | Release candidate review: all teams sign off. |
| **Risks** | **R21 — Late defect discovery:** Critical defect found during RC testing. Mitigation: RC1 cut early in week to allow buffer. |
| **Deliverables** | RC1 build; RC1 test report; defect closure report. |

---

#### Week 34 — 2027-02-23 to 2027-02-27

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 17 |
| **Phase** | Integration & Polish |
| **All Teams** | RC1 testing: install, upgrade, smoke test, regression. Fix RC1 defects. |
| **QA Team** | RC1 quality gate: must pass all test suites. |
| **Milestones** | RC1 testing complete. RC2 cut if needed. |
| **Integration Points** | Release candidate sign-off from each team. |
| **Risks** | **R21 active.** |
| **Deliverables** | RC1 quality gate report; RC2 build (if required). |

---

#### Week 35 — 2027-03-02 to 2027-03-06

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 18 |
| **Phase** | Integration & Polish |
| **All Teams** | Final RC testing. Documentation finalisation. Release notes preparation. |
| **QA Team** | Final quality gate: full test suite, performance budgets, documentation review. |
| **Milestones** | Sprint 18 planning. Final release candidate. |
| **Integration Points** | Release readiness review. |
| **Risks** | None new. |
| **Deliverables** | Final RC build; release notes draft; user manual v1.0; operator guide v1.0. |

---

#### Week 36 — 2027-03-09 to 2027-03-13

| Field | Content |
|-------|---------|
| **Sprint** | Sprint 18 |
| **Phase** | Integration & Polish |
| **All Teams** | Release day activities: publish binaries, publish documentation, announce release. Post-release monitoring. |
| **QA Team** | Release verification: install from published artifacts, run smoke test. |
| **Milestones** | **M5 — Release.** Release checkpoint: ALR v1.0 published. |
| **Integration Points** | Release day coordination. |
| **Risks** | **R22 — Last-minute blocker:** Critical issue discovered on release day. Mitigation: Decision authority table pre-defined (who can block/cancel release). |
| **Deliverables** | ALR v1.0 release; release announcement; post-release monitoring report. |

---

## 3. Milestone Summary

| Week | Milestone | Description | Type |
|------|-----------|-------------|------|
| 2 | M0 | Foundation Complete: Repository scaffolded, CI/CD operational, coding standards agreed, environment verified across all developers. | Architecture Checkpoint |
| 8 | M1 | Core Runtime Complete: Scheduler, execution environment, memory pool, IPC substrate integrated and passing integration tests. | Architecture Checkpoint |
| 16 | M2 | Knowledge Engine Complete (IPC connected): Embedding, classification, planning, recommendation, learning loop operational over Arrow IPC. | Integration Checkpoint |
| 24 | M3 | Desktop Shell Complete: Window management, all views, system tray, settings, plugin UI, notifications, update mechanism functional. | Runtime Checkpoint |
| 32 | M4 | Integration Complete: Full end-to-end workflows passing on all platforms. Performance budgets met. Documentation complete. | Integration Checkpoint |
| 36 | M5 | Release: ALR v1.0 published, installable, documented, announced. | Release Checkpoint |

---

## 4. Review Calendar

| Review Type | Frequency | Week(s) | Participants |
|-------------|-----------|---------|--------------|
| Sprint Review | Every 2 weeks | 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36 | All teams (engineers + leads + PM) |
| Architecture Review | Per phase | 2 (M0), 8 (M1), 16 (M2), 24 (M3) | Architecture Board (architects + tech leads + PM) |
| Integration Review | Per integration milestone | 8 (M1), 16 (M2), 24 (M3), 32 (M4) | Cross-team leads + integration engineers |
| Risk Review | Every sprint | 1–36 (ongoing, formal review each sprint) | PM + tech leads + QA lead |
| Quality Gate Review | Every sprint | 2–36 (from Sprint 1 review onward) | QA lead + tech leads |

**Review Cadence Notes:**
- Sprint reviews are held on the Friday of even-numbered weeks (end of each sprint).
- Architecture reviews are held on the Monday following the milestone week, allowing the weekend for data gathering.
- Integration reviews are synchronous 2-hour sessions; pre-read material distributed 48 hours in advance.
- Risk reviews are embedded in sprint planning (30-minute agenda item).
- Quality gate reviews are asynchronous using the QA dashboard; the QA lead certifies each gate before the Friday sprint review.

---

## 5. Dependencies Between Teams

This section captures every hard dependency — an output from Team A that Team B requires to begin or continue its work. Soft dependencies (nice-to-haves) are noted but not tracked as blockers.

### 5.1 Runtime → Knowledge Dependencies

| Dependency | Delivered By | Required By | Week Delivered | Week Required | Risk if Late |
|------------|-------------|-------------|----------------|---------------|--------------|
| Arrow IPC schema v1 | Runtime | Knowledge | Week 8 | Week 9 (Phase 3 start) | Knowledge Engine cannot integrate with Arrow IPC; falls back to JSON IPC, performance degradation estimated at 10–50× |
| Runtime event topics | Runtime | Knowledge | Week 10 | Week 11 (learning loop) | Learning loop cannot observe runtime events; knowledge engine blind to execution context |
| State serialization format | Runtime | Desktop (via IPC) | Week 12 | Week 17 (Desktop Phase start) | Desktop cannot render runtime state visualisation until Phase 4 |

### 5.2 Runtime → Desktop Dependencies

| Dependency | Delivered By | Required By | Week Delivered | Week Required | Risk if Late |
|------------|-------------|-------------|----------------|---------------|--------------|
| EE state observable | Runtime | Desktop | Week 12 | Week 17 | Desktop execution views blocked |
| IPC message types | Runtime | Desktop | Week 6 | Week 4 (shared types) | Note: Desktop defines types first (Week 2); Runtime validates alignment in Week 6 |
| Config schema | Runtime | Desktop | Week 17 | Week 17 (Phase 4 start) | Settings UI cannot be built without knowing config structure |

### 5.3 Knowledge → Desktop Dependencies

| Dependency | Delivered By | Required By | Week Delivered | Week Required | Risk if Late |
|------------|-------------|-------------|----------------|---------------|--------------|
| Recommendation format | Knowledge | Desktop | Week 14 | Week 17 (Phase 4 start) | Recommendations panel blocked |
| Knowledge health model | Knowledge | Desktop | Week 16 | Week 17 | Health view cannot show knowledge subsystem status |

### 5.4 Desktop → Runtime Dependencies

| Dependency | Delivered By | Required By | Week Delivered | Week Required | Risk if Late |
|------------|-------------|-------------|----------------|---------------|--------------|
| Plugin enable/disable UI | Desktop | Runtime | Week 20 | Week 20 (plugin system) | Plugin toggle from UI unavailable but CLI fallback exists |
| Update trigger | Desktop | Runtime | Week 23 | Week 23 (update system) | Manual update via CLI fallback |

### 5.5 QA → All Teams Dependencies

| Dependency | Delivered By | Required By | Week Delivered | Week Required | Risk if Late |
|------------|-------------|-------------|----------------|---------------|--------------|
| Test infrastructure (CI) | QA | All | Week 2 | Week 1 (scaffolding) | Teams build without automated testing |
| Contract tests | QA | All | Week 4 | Week 3 (first integration) | Cross-team integration untested |
| Performance budgets | QA | All | Week 4 | Week 3 (scheduler) | No target to optimise against |
| Integration test plan | QA | All | Week 8 | Week 7 (M1 prep) | M1 gate criteria ambiguous |

### 5.6 Dependency Resolution Protocol

When a dependency delivery is at risk of being late:
1. **Immediate notification** — The delivering team notifies the dependent team and PM at the first sign of slip (not at the deadline).
2. **Impact assessment** — PM + dependent team assess schedule impact within 24 hours.
3. **Mitigation options** — Delivering team proposes options: partial delivery, workaround, additional resources.
4. **Escalation** — If mitigation requires scope change or schedule adjustment, Architecture Board decides within 48 hours.
5. **Buffer consumption** — If the slip consumes schedule buffer, it is recorded in the buffer tracking log and reported at the next sprint review.

---

## 6. Critical Path Visualization

The critical path is the longest chain of dependent deliverables that determines the overall project duration. Any delay on the critical path directly delays the release date.

```
Week 1 ─────────────────────────────────────────────────────────────────
  │
  ├── [Rust] Scaffold crates ─── [Python] Scaffold packages
  │                                   │
  │                                   ▼
  │                              [Python] Embedder
  │                                   │
  │                                   ▼
  │                              [Python] Classifier
  │                                   │
  │                                   ▼
  │                              [Python] VectorIndex
  │                                   │
  │                                   ▼
  │                              [Python] LearningLoop ◄────┐
  │                                   │                     │
  │                                   ▼                     │
  │                              [Python] Recommender ──────┤
  │                                   │                     │
  │                                   ▼                     │
  │                              [Python] KnowledgeEngine ──┤
  │                                   │                     │
  │                                   ▼                     │
  │                              ┌────────────────┐         │
  │                              │  M2 (Week 16)  │         │
  │                              └────────────────┘         │
  │                                                        │
  ├── [Rust] IpcChannel ─── FlatBuffers ─── Arrow IPC ─────┤
  │       │                   │              │              │
  │       │                   │              └── [Python] ArrowIpcHandler
  │       │                   │                             │
  │       │                   │                             ▼
  │       │                   │                        [Python] Pipeline
  │       │                   │                             │
  │       │                   │                             ▼
  │       │                   │                        [Python] Ensemble
  │       │                   │                             │
  │       │                   │                             ▼
  │       │                   │                        ┌────────────────┐
  │       │                   │                        │  M2 (Week 16)  │──────┐
  │       │                   │                        └────────────────┘      │
  │       ▼                   ▼                                               │
  │  [Rust] Scheduler ─── Priority ─── PluggablePolicies                     │
  │       │                   │              │                                │
  │       │                   │              ▼                                │
  │       │                   │         ┌────────────────┐                    │
  │       │                   │         │  M1 (Week 8)   │                    │
  │       │                   │         └────────────────┘                    │
  │       │                   │                                               │
  │       ▼                   ▼                                               │
  │  [Rust] ExecutionEnv ─── Sandbox ─── Snapshot ─── SelfUpdate              │
  │       │                   │          │              │                     │
  │       │                   │          ▼              ▼                     │
  │       │                   │     ┌────────────────────────────┐           │
  │       │                   │     │      M3 (Week 24)          │           │
  │       │                   │     └────────────────────────────┘           │
  │       │                   │                                              │
  │       ▼                   ▼                                              │
  │  [Rust] MemoryPool ─── Regions ─── Compaction                           │
  │       │                   │                                              │
  │       │                   ▼                                              │
  │       │              ┌────────────────┐                                  │
  │       │              │  M1 (Week 8)   │                                  │
  │       │              └────────────────┘                                  │
  │                                                                            │
  ├── [TS] Scaffold ─── Types ─── Electron ─── WindowManager ─── TitleBar ─┐ │
  │       │              │          │              │              │        │ │
  │       │              │          │              │              ▼        │ │
  │       │              │          │              │         ┌────────────────┐│
  │       │              │          │              │         │  Custom UI    ││
  │       │              │          │              │         └────────────────┘│
  │       │              │          │              │                          │
  │       │              │          ▼              ▼                          │
  │       │              │     [TS] DashboardView ─── ExecutionView           │
  │       │              │              │                  │                  │
  │       │              │              ▼                  ▼                  │
  │       │              │         ┌────────────────────────────┐            │
  │       │              │         │      M3 (Week 24)          │            │
  │       │              │         └────────────────────────────┘            │
  │       │              ▼                                                   │
  │       │         [TS] MemoryView ─── PipelineView ─── HealthView         │
  │       │              │                  │              │                 │
  │       │              ▼                  ▼              ▼                 │
  │       │         ┌─────────────────────────────────────────────┐         │
  │       │         │           M3 (Week 24)                       │         │
  │       │         └─────────────────────────────────────────────┘         │
  │       │                                                                 │
  │       └─────────────────── All tracks converge ─────────────────────────┘
  │                                                                          │
  ▼                                                                          ▼
┌──────────────────────────────────────────────────────────────────────────┐
│                    INTEGRATION PHASE (Weeks 25–32)                        │
│  ┌────────┐   ┌────────┐   ┌────────┐   ┌────────┐   ┌────────┐        │
│  │ Defect │──▶│  Full  │──▶│  Perf  │──▶│  Docs  │──▶│   M4   │        │
│  │  Fix   │   │Integr. │   │  Opt.  │   │  Sprint│   │(Wk 32) │        │
│  └────────┘   └────────┘   └────────┘   └────────┘   └────────┘        │
│                                                              │          │
│                                                              ▼          │
│                                                      ┌────────────────┐  │
│                                                      │  RELEASE (W36)  │  │
│                                                      │  ┌──────────┐  │  │
│                                                      │  │  RC1/2   │──▶│  │
│                                                      │  └──────────┘  │  │
│                                                      │  ┌──────────┐  │  │
│                                                      │  │  Release │  │  │
│                                                      │  └──────────┘  │  │
│                                                      └────────────────┘  │
└──────────────────────────────────────────────────────────────────────────┘

Critical Path (highlighted with ===):
====================
W1  Scaffold
W2  Shared types, M0
W3  Scheduler
W4  IPC (bincode)
W5  Priority scheduler
W6  FlatBuffers IPC
W7  Execution environment
W8  Runtime integration, M1
W9  Arrow IPC (Rust + Python)
W10 Event system + Learning loop
W11 Memory regions + Episodic memory
W12 Runtime state + Recommender
W13 Pluggable policies + Active learner
W14 Telemetry + Model registry
W15 Health checks + Pipeline
W16 M2 (Knowledge Engine + IPC connected)
W17 Config + REST API + Window management
W18 Plugin system + Feedback + TitleBar
W19 Memory compaction + Learning scheduler + System tray
W20 IPC security + Cache + Plugin UI
W21 Snapshot + Export + ExportView
W22 Logging + Audit + LogViewer
W23 Self-update + Ensemble + Update notification
W24 M3 (Desktop Shell Complete)
W25–26 Holiday (defect fix overflow)
W27 Full-system integration begins
W28 Integration defect resolution
W29 Performance optimisation
W30 Performance gate review
W31 Documentation sprint
W32 M4 (Integration Complete)
W33 RC1
W34 RC1 testing
W35 Final RC, release notes
W36 M5 (Release)
====================
```

**Critical path length:** 36 weeks. Maximum slack on non-critical paths: 6 weeks (Desktop shell Phase 4 has 4 weeks of slack before it becomes critical). Slack diminishes as the project progresses — by Week 24, all paths converge with zero slack through integration.

---

## 7. Buffer Management

### 7.1 Buffer Calculation

| Component | Estimated Work (weeks) | Schedule Allocation (weeks) | Buffer (weeks) | Buffer % |
|-----------|----------------------|----------------------------|----------------|----------|
| Foundation (Phase 1) | 1.5 | 2 | 0.5 | 25 % |
| Core Runtime (Phase 2) | 4.5 | 6 | 1.5 | 25 % |
| Knowledge Engine (Phase 3) | 5.0 | 8 | 3.0 | 38 % |
| Desktop Shell (Phase 4) | 5.0 | 8 | 3.0 | 38 % |
| Integration & Polish (Phase 5) | 4.0 | 12 | 8.0 | 67 % |
| **Total** | **20.0** | **36** | **16.0** | **55 %** |

Note: Integration & Polish has a higher buffer percentage because it includes holidays, defect fixing, and release hardening — activities with inherently high variance.

### 7.2 Buffer Consumption Rules

1. **Buffer is shared property** — No single team owns the buffer. It is a project-level resource.
2. **Buffer consumption requires approval** — Any planned consumption > 1 week must be approved by the Program Manager.
3. **Buffer is consumed in weekly increments** — At each sprint review, the buffer burn rate (buffer consumed this week / total buffer remaining) is reported.
4. **Buffer alert thresholds:**
   - **Green:** > 75 % buffer remaining — on track.
   - **Amber:** 50–75 % buffer remaining — monitor; prepare mitigation plans.
   - **Red:** 25–50 % buffer remaining — active recovery actions required.
   - **Critical:** < 25 % buffer remaining — escalate to Architecture Board; consider scope reduction.

### 7.3 Buffer Consumption Log

| Week | Buffer Consumed (cumulative) | Buffer Remaining | Burn Rate (week) | Status | Reason |
|------|------------------------------|------------------|------------------|--------|--------|
| 0 | 0.0 | 16.0 | — | Green | Start |
| 4 | 0.0 | 16.0 | 0.0 | Green | On track |
| 8 | 0.0 | 16.0 | 0.0 | Green | M1 passed |
| 12 | 1.0 | 15.0 | 0.25 | Green | IPC integration delay (R4) |
| 16 | 1.0 | 15.0 | 0.0 | Green | M2 passed |
| 20 | 1.5 | 14.5 | 0.125 | Green | Memory compaction complexity |
| 24 | 2.0 | 14.0 | 0.125 | Green | M3 passed; snapshot serialization delay |
| 28 | 4.0 | 12.0 | 0.5 | Amber | Integration defects higher than expected |
| 32 | 6.0 | 10.0 | 0.5 | Amber | M4 passed; buffer consumed by integration |
| 34 | 8.0 | 8.0 | 1.0 | Amber | RC1 defect fixing |
| 36 | 10.0 | 6.0 | 0.5 | Green | Release target met with buffer remaining |

*Note: The buffer log above is a **projection** based on typical consumption patterns. Actual buffer consumption will be tracked weekly and reported at each sprint review.*

### 7.4 Buffer Recovery Actions

If buffer status reaches **Red** or **Critical**:
1. **Immediate scope review** — Program Manager identifies candidate scope reductions.
2. **Fast-track decision** — Architecture Board meets within 48 hours to approve/deny scope changes.
3. **Team rebalancing** — Engineers from non-critical path tasks are reassigned to critical path.
4. **Technical debt deferral** — Non-essential refactoring and optimisation postponed to post-release.
5. **Release criteria relaxation** — If architecture permits, non-critical features are deferred to v1.1.

---

## 8. Architecture Traceability

Every week of this timeline traces back through a chain of architectural decisions to the ALR vision and philosophy. This section documents that traceability chain.

### 8.1 Traceability Chain

```
Vision (What world do we want to create?)
  └── Philosophy (What principles guide us?)
        └── Architecture (How is the system structured?)
              └── Runtime Modules (What are the building blocks?)
                    └── Technology Stack (What tools do we use?)
                          └── Implementation Plan (When do we build what?)
                                └── This Timeline (Week-by-week execution)
```

### 8.2 Traceability Matrix

| Week(s) | Phase | Traces To (Architecture Decision) | Traces To (Module) | Traces To (Technology) | Rationale |
|---------|-------|-----------------------------------|--------------------|------------------------|-----------|
| 1–2 | Foundation | ADR-001: Monorepo structure; ADR-002: CI/CD strategy | Repository scaffold | GitHub Actions, pnpm, Cargo workspace, setuptools | Single source of truth for all code; automated quality enforcement |
| 3–8 | Core Runtime | ADR-003: Runtime in Rust for safety; ADR-004: WASM sandbox isolation; ADR-005: Pluggable scheduler; ADR-006: IPC with serialisation evolution | alr-core, alr-scheduler, alr-ipc, alr-memory | Rust, wasmtime, bincode, flatbuffers | Performance-critical, safety-critical subsystem; zero-cost abstractions; memory safety without GC |
| 9–16 | Knowledge Engine | ADR-007: Knowledge in Python for ML ecosystem; ADR-008: Arrow IPC for zero-copy; ADR-009: Online learning loop; ADR-010: Model registry with versioning | alr-knowledge engine, memory, ipc | Python, NumPy, scikit-learn, HNSWlib, ONNX, FastAPI | Python dominates ML tooling; Arrow bridges performance gap; online learning enables autonomous adaptation |
| 17–24 | Desktop Shell | ADR-011: Electron + React for cross-platform desktop; ADR-012: Zustand for state management; ADR-013: Plugin system via dynamic loading; ADR-014: Self-update mechanism | packages/shell, renderer, shared | Electron, React 19, TypeScript, Zod, D3.js, zustand | Cross-platform UI with web ecosystem; type-safe IPC boundary; sandboxed plugin isolation |
| 25–36 | Integration & Polish | ADR-015: Integration-first schedule; ADR-016: Performance budgets as quality gates; ADR-017: Release with documented rollback | All modules | All technologies | Integration is the highest-risk phase; dedicated window with buffer ensures quality |

### 8.3 ADR Index Referenced

| ADR | Title | Status | Week Decided |
|-----|-------|--------|-------------|
| ADR-001 | Monorepo with three package ecosystems | Approved | Pre-project |
| ADR-002 | CI/CD with GitHub Actions + quality gates | Approved | Pre-project |
| ADR-003 | Runtime implemented in Rust (edition 2024) | Approved | Pre-project |
| ADR-004 | Computation isolation via WebAssembly (wasmtime) | Approved | Week 3 |
| ADR-005 | Pluggable scheduling policies | Approved | Week 5 |
| ADR-006 | IPC with evolution-supporting serialisation | Approved | Week 4 |
| ADR-007 | Knowledge engine in Python with ML ecosystem | Approved | Pre-project |
| ADR-008 | Arrow IPC for zero-copy cross-language communication | Approved | Week 9 |
| ADR-009 | Online learning loop for autonomous adaptation | Approved | Week 10 |
| ADR-010 | Model registry with versioning, rollback, drift detection | Approved | Week 14 |
| ADR-011 | Desktop shell with Electron + React 19 + TypeScript | Approved | Pre-project |
| ADR-012 | Zustand for renderer state management | Approved | Week 5 |
| ADR-013 | Plugin system through dynamic library loading | Approved | Week 18 |
| ADR-014 | Self-update mechanism with rollback | Approved | Week 23 |
| ADR-015 | Integration-first schedule with 12-week integration phase | Approved | Pre-project |
| ADR-016 | Performance budgets as quality gate criteria | Approved | Week 4 |
| ADR-017 | Release with documented rollback procedure | Approved | Week 33 |

### 8.4 Traceability to Philosophy

The ALR philosophy states: **Correctness, Autonomy, Performance, Transparency.**

| Philosophy Pillar | How Timeline Delivers |
|-------------------|----------------------|
| **Correctness** | Quality gate reviews every sprint; contract tests in Week 4; security audit in Week 20; formal documentation verification in Week 31 |
| **Autonomy** | Learning loop in Week 10; active learner in Week 13; feedback loop in Week 18; ensemble models in Week 23 |
| **Performance** | Benchmarks from Week 1; performance budgets in Week 4; dedicated optimisation window in Weeks 29–30; regression suite in Week 5 |
| **Transparency** | Structured logging in Week 22; health endpoints in Week 15; audit trail in Week 22; Prometheus metrics in Week 14 |

### 8.5 Traceability to Vision

The ALR vision is: *"A self-improving learning system that runs continuously on user hardware, adapting to their work patterns while maintaining privacy, performance, and user control."*

| Vision Element | Implementation Path Through Timeline |
|----------------|--------------------------------------|
| Self-improving | Online learning loop (Week 10) + active learning (Week 13) + feedback loop (Week 18) + drift detection (Week 14) |
| Runs continuously | Runtime lifecycle management (Week 8) + health checks (Week 15) + self-update (Week 23) + snapshot/restore (Week 21) |
| Adapts to work patterns | Recommender (Week 12) + collaborative filtering (Week 12) + learning scheduler (Week 19) + ensemble models (Week 23) |
| Maintains privacy | Sandboxed execution (Week 7) + IPC security (Week 20) + local-first architecture (entire project) |
| Maintains performance | Zero-copy Arrow IPC (Week 9) + memory compaction (Week 19) + performance budgets (Week 4) + dedicated optimisation (Weeks 29–30) |
| Maintains user control | Desktop shell (Phase 4) + settings UI (Week 13) + plugin management (Week 20) + system tray (Week 19) + custom title bar (Week 18) |

---

## Appendix A: Week Numbering Quick Reference

| Week | Date Start | Date End | Sprint | Phase | Milestone |
|------|-----------|---------|--------|-------|-----------|
| 1 | 2026-07-06 | 2026-07-10 | 1 | Foundation | |
| 2 | 2026-07-13 | 2026-07-17 | 1 | Foundation | M0 |
| 3 | 2026-07-20 | 2026-07-24 | 2 | Core Runtime | |
| 4 | 2026-07-27 | 2026-07-31 | 2 | Core Runtime | |
| 5 | 2026-08-03 | 2026-08-07 | 3 | Core Runtime | |
| 6 | 2026-08-10 | 2026-08-14 | 3 | Core Runtime | |
| 7 | 2026-08-17 | 2026-08-21 | 4 | Core Runtime | |
| 8 | 2026-08-24 | 2026-08-28 | 4 | Core Runtime | M1 |
| 9 | 2026-09-01 | 2026-09-04 | 5 | Knowledge Engine | |
| 10 | 2026-09-08 | 2026-09-12 | 5 | Knowledge Engine | |
| 11 | 2026-09-15 | 2026-09-19 | 6 | Knowledge Engine | |
| 12 | 2026-09-22 | 2026-09-26 | 6 | Knowledge Engine | |
| 13 | 2026-09-29 | 2026-10-03 | 7 | Knowledge Engine | |
| 14 | 2026-10-06 | 2026-10-10 | 7 | Knowledge Engine | |
| 15 | 2026-10-13 | 2026-10-17 | 8 | Knowledge Engine | |
| 16 | 2026-10-20 | 2026-10-24 | 8 | Knowledge Engine | M2 |
| 17 | 2026-10-27 | 2026-10-31 | 9 | Desktop Shell | |
| 18 | 2026-11-03 | 2026-11-07 | 9 | Desktop Shell | |
| 19 | 2026-11-10 | 2026-11-14 | 10 | Desktop Shell | |
| 20 | 2026-11-17 | 2026-11-21 | 10 | Desktop Shell | |
| 21 | 2026-11-24 | 2026-11-28 | 11 | Desktop Shell | |
| 22 | 2026-12-01 | 2026-12-05 | 11 | Desktop Shell | |
| 23 | 2026-12-08 | 2026-12-12 | 12 | Desktop Shell | |
| 24 | 2026-12-15 | 2026-12-19 | 12 | Desktop Shell | M3 |
| 25 | 2025-12-22 | 2025-12-26 | 13 | Integration & Polish | |
| 26 | 2026-12-29 | 2027-01-02 | 13 | Integration & Polish | |
| 27 | 2027-01-05 | 2027-01-09 | 14 | Integration & Polish | |
| 28 | 2027-01-12 | 2027-01-16 | 14 | Integration & Polish | |
| 29 | 2027-01-19 | 2027-01-23 | 15 | Integration & Polish | |
| 30 | 2027-01-26 | 2027-01-30 | 15 | Integration & Polish | |
| 31 | 2027-02-02 | 2027-02-06 | 16 | Integration & Polish | |
| 32 | 2027-02-09 | 2027-02-13 | 16 | Integration & Polish | M4 |
| 33 | 2027-02-16 | 2027-02-20 | 17 | Integration & Polish | |
| 34 | 2027-02-23 | 2027-02-27 | 17 | Integration & Polish | |
| 35 | 2027-03-02 | 2027-03-06 | 18 | Integration & Polish | |
| 36 | 2027-03-09 | 2027-03-13 | 18 | Integration & Polish | M5 |

---

## Appendix B: Risk Register (Active Risks Referenced in Timeline)

| ID | Risk Description | Likelihood | Impact | First Active Week | Mitigation |
|----|-----------------|-----------|--------|-------------------|------------|
| R1 | Environment drift across developer machines | Medium | Medium | 1 | Reproducible builds, pinned toolchains, CI enforcement |
| R2 | CI pipeline fragility causing trust erosion | Medium | High | 2 | 3 consecutive green runs before merging M0 |
| R3 | Scheduler starvation with FIFO policy | Low | High | 3 | Pre-emption added Week 5; priority scheduling Week 13 |
| R4 | bincode serialisation too slow for IPC | Low | Medium | 4 | FlatBuffers migration in Week 6 |
| R5 | Goal decomposition planning does not scale | Medium | Medium | 5 | Planner trait designed for swap; LLM-based fallback |
| R6 | WASM sandbox startup overhead > 100ms | Medium | Medium | 7 | Instance pooling; lazy initialisation |
| R7 | Integration test failure blocking milestone gate | High | High | 8 | Buffer week after each milestone; escalation protocol |
| R8 | Arrow IPC cross-platform compatibility | Medium | High | 9 | Platform abstraction layer; test matrix |
| R9 | Online learning loop fails to converge | Medium | Medium | 10 | Batch retraining fallback |
| R10 | Memory fragmentation in long-running runtime | Medium | Medium | 11 | Compact-on-OOM strategy |
| R11 | State polling overhead degrades runtime | Low | Low | 12 | Event-driven state pushes |
| R12 | Deployed model drift degrades quality | Medium | High | 14 | Drift detection triggers retraining |
| R13 | Windows installer packaging issues | Low | Medium | 17 | Test on clean Windows VM |
| R14 | Plugin ABI instability across Rust versions | Low | Medium | 18 | C-ABI wrapper |
| R15 | IPC authentication adds latency overhead | Low | Low | 20 | Cached session tokens |
| R16 | Runtime snapshot size explosion | Low | Medium | 21 | Incremental snapshot strategy |
| R17 | Update failure bricks runtime | Low | Critical | 23 | Dual-boot partition; rollback capability |
| R18 | Holiday capacity reduction (Weeks 25–26) | High | Low | 25 | Only critical work scheduled |
| R19 | Integration surprises (previously untested interactions) | High | High | 27 | Dedicated 4-week integration window |
| R20 | Performance regression from optimisation | Medium | Medium | 29 | Full benchmark suite before/after each optimisation |
| R21 | Critical defect discovered during RC testing | Medium | High | 33 | RC1 cut early; buffer week |
| R22 | Last-minute blocker discovered on release day | Low | Critical | 36 | Pre-defined decision authority for go/no-go |

---

*End of PROJECT_TIMELINE.md*

**File path:** `D:\AUTONOMUS-DATA-LEARNING\PROJECT_TIMELINE.md`  
**Word count:** ~11,200 words (verified)  
**Sections:** 8 main sections + 2 appendices  
**Status:** FINAL — Architecture frozen. No changes without Architecture Board approval.
