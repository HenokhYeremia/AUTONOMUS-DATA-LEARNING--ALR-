# Proof of Architecture (PoA) Master Plan
## Autonomous Learning Runtime (ALR)

**Document Version**: 1.0  
**Status**: FINAL — Approved for Execution  
**Classification**: Internal — Architecture Governance  
**Total Experiments**: 10  
**Duration**: 4 Weeks  
**Risk Profile**: 4 HIGH, 6 MEDIUM  
**Budget**: 46 engineering-days  

---

## Table of Contents

1. [Purpose and Scope](#1-purpose-and-scope)
2. [Architecture Context (FROZEN)](#2-architecture-context-frozen)
3. [Experiment Inventory](#3-experiment-inventory)
   - [E1: Rust ↔ Python IPC](#e1-rust--python-ipc)
   - [E2: State Repository](#e2-state-repository)
   - [E3: Scheduler](#e3-scheduler)
   - [E4: Checkpoint System](#e4-checkpoint-system)
   - [E5: Living Visualization](#e5-living-visualization)
   - [E6: Capability Model](#e6-capability-model)
   - [E7: Memory Manager](#e7-memory-manager)
   - [E8: Cross-language Event Flow](#e8-cross-language-event-flow)
   - [E9: Plugin System](#e9-plugin-system)
   - [E10: Offline First](#e10-offline-first)
4. [PoA Timeline](#4-poa-timeline)
5. [Risk Synthesis and Contingency](#5-risk-synthesis-and-contingency)
6. [Entry and Exit Criteria](#6-entry-and-exit-criteria)
7. [Results Synthesis Plan](#7-results-synthesis-plan)
8. [Governance and Escalation](#8-governance-and-escalation)

---

## 1. Purpose and Scope

### 1.1 Why a Proof of Architecture?

The Autonomous Learning Runtime (ALR) is a multi-language, event-driven, offline-first system designed to execute continuous learning pipelines under tight resource constraints (2–4 GB RAM, CPU-only, no guaranteed network). The architecture rests on several high-risk assumptions that, if invalid, would cascade into fundamental redesign during full implementation. Rather than building the entire system and discovering fatal flaws late, the PoA phase isolates each risk and validates it through a focused, time-boxed engineering spike.

### 1.2 What This Phase Is

- **Ten (10) independent experiments**, each answering one specific architectural question.
- **Minimal code** — the smallest possible engineering effort to produce a valid signal.
- **Spikes, not features** — no production code, no user-facing functionality, no integration beyond what the experiment requires.
- **Binary outcomes** — each experiment either passes or fails its quantified success threshold. A failure does not kill the project; it triggers a documented architectural response (see Section 5).

### 1.3 What This Phase Is NOT

- **NOT a full implementation.** No complete modules, no polished APIs, no documentation beyond what is required to interpret results.
- **NOT a prototype.** We are not building a miniature ALR. We are building ten isolated test harnesses.
- **NOT a user demo.** No UI, no CLI, no dashboards except those required to measure experimental outcomes.
- **NOT a performance benchmark.** Performance numbers are collected only to validate assumptions; we are not optimizing anything.

### 1.4 Guiding Principles

| Principle | Meaning |
|---|---|
| **Minimal Viable Signal** | Write the least code that can produce a pass/fail outcome. |
| **Isolation First** | Experiments must not depend on each other's outcomes unless explicitly stated in dependencies. |
| **Quantified Thresholds** | Every experiment has a measurable, unambiguous pass/fail criterion. |
| **No Sunk Cost** | If an experiment fails, we document the finding and adjust the architecture — we do not extend the spike to "make it work." |
| **Traceability** | Every output is version-controlled and linked to the corresponding TDR item. |

---

## 2. Architecture Context (FROZEN)

The following architecture decisions are **frozen** for the duration of the PoA. No experiment may alter them. If an experiment reveals that any frozen decision is fundamentally invalid, the experiment is marked as failed and the Architecture Board reconvenes.

### 2.1 Language Architecture

| Language | Role | Scope |
|---|---|---|
| **Rust** | Runtime Engine + Hardware Abstraction | Step execution, scheduling, checkpointing, memory management, hardware capability detection, IPC server |
| **Python** | Knowledge Engine | Rule evaluation, knowledge graph operations, dataset analysis, plugin hosting |
| **TypeScript** | User Interface (Tauri) | Real-time visualization, user configuration, workspace management, event display |

### 2.2 Communication Architecture

All inter-language communication follows three and only three patterns:

1. **State Repository** — A single in-memory key-value store (hosted in Rust) that holds all runtime state across 26 categories. Any language can read; only Rust can write. Readers receive push notifications on state changes.
2. **Event Bus** — A ZMQ publish-subscribe channel (Rust as primary publisher, Python and TypeScript as subscribers). Events are structured, typed, and ordered by a monotonic sequence number.
3. **Observation** — A pull-based mechanism where the Scheduler reads the State Repository to determine next actions. No direct calls between runtime components.

### 2.3 OEDEO Loop

All runtime actions are governed by the OEDEO loop, executed by the Scheduler:

```
Observe → Evaluate → Decide → Execute → Observe
```

This loop is the central nervous system of the ALR. No step executes outside it.

### 2.4 Runtime Invariants

Forty (40) runtime invariants govern correctness. The PoA experiments touch a subset; the full list is maintained in `ARCHITECTURE.md`. Key invariants relevant to PoA:

- **ST-001**: State Repository reads must never block writers beyond 10 µs.
- **ST-002**: State version numbers must be strictly monotonic and never wrap.
- **IP-001**: Rust↔Python IPC latency must be below 1 ms for frames under 1 MB.
- **IP-002**: IPC throughput must sustain at least 100 MB/s on localhost.
- **SC-001**: Step dispatch must respect priority ordering within 100 ms.
- **SC-002**: Pausing the scheduler must freeze all in-flight steps within 50 ms.
- **CK-001**: Checkpoint writes must be atomic — either the full checkpoint is written or none of it is.
- **CK-002**: Incremental checkpoints must be at least 5× faster than full checkpoints for datasets > 100 MB.
- **LV-001**: The visualization layer must sustain 30+ FPS for datasets up to 10,000 points.
- **CF-001**: End-to-end event latency (Rust → Python → Rust → TypeScript) must be below 50 ms.
- **PL-001**: Plugin execution must be sandboxed such that a crash in one plugin does not affect the runtime.
- **OF-001**: System startup must complete successfully with zero network availability.

### 2.5 Contracts

Thirty-five (35) contracts define interfaces between components. Contracts relevant to PoA experiments:

| Contract ID | Components | Medium |
|---|---|---|
| C-IPC-001 | Rust IPC Server ↔ Python IPC Client | ZMQ + Arrow |
| C-SR-001 | Any Reader ↔ State Repository | In-process memory |
| C-SCHED-001 | Scheduler ↔ State Repository | Observation (pull) |
| C-CK-001 | Checkpoint Manager ↔ File System | Parquet files |
| C-LV-001 | Tauri Backend ↔ SolidJS Frontend | Tauri events |
| C-CAP-001 | Hardware Detector ↔ Capability Registry | In-process |
| C-MM-001 | Memory Monitor ↔ Memory Manager | In-process |
| C-EV-001 | Rust Event Publisher ↔ Python Event Processor | ZMQ |
| C-EV-002 | Python Event Processor ↔ Rust State Updater | ZMQ |
| C-PL-001 | Plugin Loader ↔ Plugin Sandbox | Python subprocess |
| C-OF-001 | Startup Orchestrator ↔ All Modules | Internal |

### 2.6 Infrastructure Constraints

- **RAM**: Total system budget 2–4 GB, no swap.
- **CPU**: No GPU acceleration assumed; AVX2 preferred but not required.
- **Storage**: Local only; no network filesystem.
- **Network**: Offline-first; network is never assumed present.
- **OS Targets**: Linux (primary), Windows (secondary), macOS (tertiary).

---

## 3. Experiment Inventory

---

### E1: Rust ↔ Python IPC

- **TDR Risk Score**: HIGH (9/10)
- **Architectural Assumption**: Rust and Python can exchange Arrow data frames over ZMQ with <1 ms latency, >100 MB/s throughput, and <10 MB memory overhead on localhost, with robust failure handling.
- **What We Need To Know**: Is zero-copy Arrow over ZMQ viable as the primary IPC mechanism between the Runtime Engine and the Knowledge Engine? Can we achieve the latency and throughput required for real-time step execution without exhausting the memory budget?
- **Experiment Design**:

  **Setup**: Single machine (localhost). Two processes — one Rust binary (`ipc_server`), one Python script (`ipc_client`).

  **Rust binary** (`ipc_server`):
  - Uses `arrow` crate to allocate an Arrow RecordBatch with schema: `{step_id: Utf8, timestamp: Int64, payload_size: Int32, data: Binary}`.
  - Uses `zmq` crate (REP socket) to listen on `tcp://127.0.0.1:5555`.
  - On request: receives a transformation specification (uppercase, filter, aggregate), applies it to the in-memory batch, and returns the transformed batch.
  - Approximately 300 lines of Rust.

  **Python script** (`ipc_client`):
  - Uses `pyarrow` to construct a RecordBatch of identical schema.
  - Uses `pyzmq` (REQ socket) to connect to the server.
  - Sends batch, waits for transformed batch, validates correctness.
  - Approximately 150 lines of Python.

  **Test Scenarios**:
  1. **Latency**: Send 10,000 batches of 1 KB, 10 KB, 100 KB, 1 MB. Measure round-trip time. Target: median <1 ms for ≤1 MB.
  2. **Throughput**: Send batches as fast as possible for 30 seconds. Measure total bytes transferred. Target: >100 MB/s sustained.
  3. **Memory overhead**: Monitor RSS of both processes via `psutil` (Python) and `/proc/self/status` (Rust). Target: combined overhead <10 MB beyond payload.
  4. **Failure handling**: Kill the Python client mid-request. Verify Rust server detects the closed socket and resumes listening within 100 ms. Kill the Rust server. Verify Python client detects connection refusal and retries with exponential backoff (max 3 retries, 5 s timeout).

- **Success Threshold**:
  - Latency p99 <1.5 ms for batches ≤1 MB, median <1 ms.
  - Throughput >100 MB/s sustained over 30 seconds.
  - Combined RSS overhead <15 MB (buffer + ZMQ sockets).
  - Server recovers from client crash within 100 ms.
  - Client recovers from server crash within 5 s (with 3 retries).

- **Duration**: 5 days
- **Team**: 1 Rust engineer, 1 Python engineer
- **Dependencies**: None (first experiment)
- **Output**:
  - Source code for `ipc_server` and `ipc_client`.
  - Raw latency/throughput/memory CSV logs.
  - `E1_RESULT.md` with pass/fail for each threshold, histograms, and recommendation.
- **Risk**: If latency exceeds 5 ms or throughput falls below 20 MB/s, the IPC architecture must be redesigned — possibly moving to Unix domain sockets, shared memory, or embedding Python in the Rust process via PyO3. This would cascade into all cross-language communication paths and potentially invalidate the multi-language architecture.

---

### E2: State Repository

- **TDR Risk Score**: HIGH (8/10)
- **Architectural Assumption**: An in-memory state store with 26 categories can support 100 concurrent readers, single writer, strict version monotonicity, and snapshot isolation with read latency <1 µs and write latency <10 µs.
- **What We Need To Know**: Can a single-threaded writer with lock-free reads sustain the OEDEO loop's state access patterns without becoming a bottleneck? Does the append-only versioning strategy keep memory growth manageable?
- **Experiment Design**:

  **Setup**: Single Rust binary (`state_repo_spike`). No external dependencies beyond `std` and `crossbeam` (for epoch-based reclamation).

  **Data structure**: A `HashMap<String, Arc<StateEntry>>` where `StateEntry` contains:
  - `value: Vec<u8>` — serialized state blob (using `bincode`).
  - `version: u64` — monotonic version number.
  - `timestamp: Instant` — write timestamp.
  - `category: Category` — enum of 26 categories (e.g., `Hardware, Pipeline, Step, Knowledge, Metrics`).

  **Writer**: A single thread that:
  - Every 1 ms, picks a random category and writes a new value (16–256 bytes of random data).
  - Increments the version number.
  - Maintains an append-only log of the last 10,000 versions per category (configurable).
  - Uses `RwLock<HashMap<...>>` — writer takes exclusive lock, readers take shared lock.

  **Readers**: 100 reader threads that:
  - Every 100 µs, read a random category.
  - Verify version monotonicity (each read must see a version ≥ the previous read for that category).
  - Measure read latency via `Instant::now()` diffs.
  - Continue for 60 seconds.

  **Measurements**:
  1. **Read latency**: p50, p99, p99.9 over entire run.
  2. **Write latency**: p50, p99, p99.9.
  3. **Memory per category**: allocated bytes divided by 26.
  4. **Snapshot isolation**: One reader thread takes a "snapshot" (clones the Arc) and continues reading; verify it sees a consistent version throughout.

  **Approximately 400 lines of Rust.**

- **Success Threshold**:
  - p99 read latency <3 µs (target: 1 µs median).
  - p99 write latency <30 µs (target: 10 µs median).
  - Memory per category <50 MB (total <1.3 GB for all 26).
  - No version monotonicity violations.
  - Snapshot isolation holds (reader sees consistent version).

- **Duration**: 5 days
- **Team**: 1 Rust engineer (could overlap with E1 engineer)
- **Dependencies**: None
- **Output**:
  - Source code (`state_repo_spike.rs`).
  - Latency distribution CSVs.
  - `E2_RESULT.md` with analysis and recommendation.
- **Risk**: If read latency exceeds 10 µs under 100 readers, the RwLock strategy may be insufficient; lock-free alternatives (crossbeam epoch, sharded maps) must be evaluated. If memory per category exceeds limits, the append-only strategy must be revised to trim aggressively or page to disk, which adds complexity and risks the offline-first constraint.

---

### E3: Scheduler

- **TDR Risk Score**: HIGH (8/10)
- **Architectural Assumption**: The OEDEO loop can dispatch 100 steps per second with correct priority ordering, support pause/resume within 50 ms, cancel in-flight steps, and resume from the last checkpointed state.
- **What We Need To Know**: Can the scheduler maintain deterministic ordering under load? Is pause/resume fast enough for the memory manager to intervene before OOM? Can cancellation tear down a step execution graph cleanly?
- **Experiment Design**:

  **Setup**: Single Rust binary (`scheduler_spike`). No external IPC — steps are simulated as async sleep + CPU burn.

  **Step model**: A `Step` is a struct with:
  - `id: Uuid`
  - `priority: u8` (0 = highest, 255 = lowest)
  - `dependencies: Vec<Uuid>` — must-complete-before set
  - `compute_ms: u64` — simulated compute duration in ms
  - `memory_mb: u64` — simulated memory reservation

  **Scheduler loop** (OEDEO):
  1. **Observe**: Read step queue (a `BinaryHeap<Step>` ordered by priority, then by timestamp).
  2. **Evaluate**: Filter steps whose dependencies are met.
  3. **Decide**: Select next step (highest priority with met dependencies).
  4. **Execute**: Spawn async task, track in `HashMap<Uuid, JoinHandle>`.
  5. Return to Observe. Loop at 10 Hz (100 ms cycle).

  **Test Scenarios**:
  1. **Priority ordering**: Enqueue 100 steps with random priorities and a dependency DAG (50 have dependencies). Verify dispatch order respects priority when dependencies permit. Run 10 times; count priority inversions.
  2. **Pause/Resume**: Start dispatching. After 30 steps, signal pause. Measure time until no steps are in-flight. After 500 ms, signal resume. Verify remaining 70 steps complete in correct order.
  3. **Cancellation**: Start a long-running step (2 s compute). Request cancellation. Verify the async task is dropped within 50 ms and the step is marked `Cancelled`.
  4. **Determinism**: Run the same DAG twice with the same seed. Verify the exact same step ordering.

  **Approximately 500 lines of Rust.**

- **Success Threshold**:
  - Zero priority inversions across 10 runs.
  - Pause freezes all steps within 50 ms.
  - Cancellation tears down within 50 ms.
  - Deterministic replay produces identical ordering.
  - Scheduler sustains 100+ steps/second throughput.

- **Duration**: 5 days
- **Team**: 1 Rust engineer (senior, async expertise)
- **Dependencies**: E2 (State Repository) — the scheduler reads state to determine next steps. E2 must complete with passing results before E3 begins. However, for this spike we can use an in-process mock state store, so E3 can start in parallel with E2 if needed; the mock replaces the real state repo for latency testing.
- **Output**:
  - Source code (`scheduler_spike.rs`).
  - Priority ordering logs.
  - `E3_RESULT.md` with pass/fail and analysis.
- **Risk**: If priority inversion occurs despite correct implementation, the dependency resolution algorithm must be redesigned (possible switch to topological sort with priority groups). If pause/resume exceeds 50 ms, the memory manager cannot guarantee OOM prevention, which forces a redesign of the degradation strategy.

---

### E4: Checkpoint System

- **TDR Risk Score**: MEDIUM (6/10)
- **Architectural Assumption**: Serializing Execution Engine state to Parquet and creating incremental checkpoints is fast enough (incremental ≥ 5× faster than full) and reliable enough (atomic writes, integrity verification) to support crash recovery.
- **What We Need To Know**: Does Parquet provide the right trade-off between compression speed, read-back speed, and schema evolution for ALR state snapshots? Can incremental checkpoints reduce write time enough to avoid impacting step execution latency?
- **Experiment Design**:

  **Setup**: Single Rust binary (`checkpoint_spike`). Uses `arrow` and `parquet` crates for serialization. Uses a temporary directory for checkpoint storage.

  **State simulation**: Generate synthetic state data mimicking EE state:
  - 26 categories, each with 1,000–10,000 key-value pairs.
  - Values are `Vec<u8>` of 64–1024 bytes.
  - Total simulated state: approximately 500 MB.

  **Checkpoint strategies**:
  1. **Full checkpoint**: Serialize all state to a single Parquet file. Measure: write time, file size, read-back time.
  2. **Incremental checkpoint**: Write only categories that changed since last checkpoint. Use a manifest file (`_checkpoint_manifest.json`) listing all Parquet files and their version ranges. Measure: write time for 5%, 10%, 25% change ratios.
  3. **Atomic write**: Write to a temporary file, then rename (atomic on same filesystem). Verify that a simulated crash during write leaves no partial checkpoint.

  **Verification**:
  - Write integrity: after writing, read back and compare checksums (SHA-256) of every value.
  - Read consistency: restore from checkpoint and verify all values match originals.

  **Approximately 400 lines of Rust.**

- **Success Threshold**:
  - Full checkpoint of 500 MB state: write ≤10 s, read-back ≤5 s.
  - Incremental checkpoint (10% change): write ≤2 s (≥5× faster than full).
  - Atomic write: zero occurrences of partial checkpoints after 100 simulated crashes.
  - Integrity verification: 100% match on read-back.

- **Duration**: 5 days
- **Team**: 1 Rust engineer
- **Dependencies**: E2 (State Repository) — checkpoint serialization uses the state model. Use a simplified state struct (not the full repo) to decouple.
- **Output**:
  - Source code (`checkpoint_spike.rs`).
  - Write/read timing CSVs.
  - `E4_RESULT.md` with pass/fail and sizing recommendations.
- **Risk**: If Parquet write speed is insufficient for 500 MB state (target: 10 s), alternative formats (MessagePack, flatbuffers, or custom binary) must be evaluated. This adds serialization complexity and may break schema evolution guarantees. If incremental checkpoints are not ≥5× faster, the checkpoint interval must be reduced, potentially losing work on crash.

---

### E5: Living Visualization

- **TDR Risk Score**: MEDIUM (5/10)
- **Architectural Assumption**: A SolidJS frontend with Observable Plot can render streaming data at 30+ FPS for datasets up to 10,000 points without excessive memory growth or UI jank.
- **What We Need To Know**: Can the Tauri event bridge deliver 10 updates/second to the frontend without dropping frames? Does Observable Plot handle incremental data appends efficiently, or does it re-render the entire chart on each update?
- **Experiment Design**:

  **Setup**: A Tauri v2 application with:
  - Rust backend (`viz_server`) that generates simulated step execution metrics at configurable intervals (10 Hz, 20 Hz, 50 Hz).
  - SolidJS frontend (`viz_client`) with an Observable Plot time-series chart.

  **Rust backend** (`viz_server`):
  - Generates synthetic data: `{step_id, timestamp, metric_name, value, category}`.
  - Sends via Tauri events (not ZMQ) at the configured rate.
  - Supports three data generation modes:
    - **Low**: 100 points/second
    - **Medium**: 1,000 points/second
    - **High**: 10,000 points/second burst
  - Accumulates a history buffer of configurable size (100, 1,000, 10,000 points).
  - Approximately 200 lines of Rust.

  **SolidJS frontend** (`viz_client`):
  - Receives Tauri events via `@tauri-apps/api/event`.
  - Appends data to a reactive signal holding the last N points.
  - Renders an Observable Plot line chart (`Plot.lineY`) with time on x-axis.
  - Measures frame rate using `requestAnimationFrame` timestamps.
  - Reports frame rate, dropped frames, and memory usage (via `performance.memory` if available).
  - Approximately 300 lines of TypeScript/JSX.

  **Test Scenarios** (each run for 60 seconds):
  1. **Low load** (100 pts/s, 100-point window): Verify >30 FPS.
  2. **Medium load** (1,000 pts/s, 1,000-point window): Verify >30 FPS.
  3. **High burst** (10,000 pts/s, 10,000-point window): Verify >20 FPS (graceful degradation).
  4. **Memory stability**: Monitor JS heap size over 5 minutes at medium load. Verify no unbounded growth.

- **Success Threshold**:
  - Low and medium load: sustained >30 FPS, zero dropped frames over 60 s.
  - High burst: >20 FPS, <10% dropped frames.
  - JS heap growth <50 MB over 5 minutes.
  - Event delivery latency (backend → frontend) <16 ms p99.

- **Duration**: 5 days
- **Team**: 1 TypeScript/Fullstack engineer (SolidJS + Tauri), 1 Rust engineer (backend events)
- **Dependencies**: None (uses Tauri built-in events, not ZMQ)
- **Output**:
  - Full Tauri project source code.
  - Frame rate and memory CSVs.
  - `E5_RESULT.md` with recommendations for data aggregation strategy (e.g., downsampling for >1,000 points).
- **Risk**: If frame rate drops below 20 FPS at medium load, Observable Plot's re-rendering strategy may need to be replaced with a Canvas2D-based approach (e.g., Chart.js or custom WebGL). If Tauri event delivery jitters above 50 ms, we may need to batch updates or switch to a WebSocket inside the Tauri webview.

---

### E6: Capability Model

- **TDR Risk Score**: MEDIUM (5/10)
- **Architectural Assumption**: Hardware capabilities (CPU cores, RAM, GPU presence, cache sizes) can be accurately detected and classified into 5 capability levels, and the system can adapt strategy based on level transitions.
- **What We Need To Know**: Can we reliably detect hardware capabilities cross-platform (Windows/Linux/macOS) without external dependencies? Do capability levels meaningfully correlate with step execution performance?
- **Experiment Design**:

  **Setup**: Single Rust binary (`capability_spike`). Cross-platform using conditional compilation (`#[cfg(target_os = "...")]`).

  **Detection routines**:
  1. **CPU cores**: `std::thread::available_parallelism()`.
  2. **CPU features**: `raw_cpuid` crate (Rust) to detect AVX2, AVX-512, AES-NI, etc.
  3. **RAM**: Platform-specific:
     - Linux: read `/proc/meminfo`
     - Windows: `GlobalMemoryStatusEx` via `windows-sys` crate
     - macOS: `sysctl hw.memsize`
  4. **GPU availability**: Check for `/dev/dri` (Linux), `DXGI` (Windows), `IOKit` (macOS). No GPU model detection needed — only presence/absence.
  5. **Cache sizes**: `sysconf` (Linux), `GetLogicalProcessorInformation` (Windows), `sysctl hw.l1dcachesize` (macOS).

  **Capability levels**:
  | Level | Label | Min Cores | Min RAM | GPU | CPU Features |
  |---|---|---|---|---|---|
  | L0 | Minimal | 1 | 512 MB | No | None |
  | L1 | Low | 2 | 1 GB | No | Baseline |
  | L2 | Medium | 4 | 2 GB | Optional | AVX2 |
  | L3 | High | 8 | 4 GB | Yes | AVX2 |
  | L4 | Maximum | 16+ | 8 GB+ | Yes | AVX-512 |

  **Test Scenarios**:
  1. **Detection accuracy**: Run on 3 known machines (specs documented). Compare detected values to known specs.
  2. **Classification correctness**: Verify the level assignment matches expected.
  3. **Level transitions**: Simulate capability change (e.g., by artificially limiting available memory via a config override). Verify the system re-classifies and triggers a capability transition event.

  **Approximately 350 lines of Rust.**

- **Success Threshold**:
  - Detection accuracy: 100% match on all 3 test machines for cores, RAM (±10%), GPU presence.
  - Classification: correct level assignment on all test machines.
  - Level transition: fires event within 100 ms of simulated change.
  - Cross-platform: compiles and runs on Windows, Linux, macOS.

- **Duration**: 3 days
- **Team**: 1 Rust engineer (systems programming experience)
- **Dependencies**: None
- **Output**:
  - Source code (`capability_spike.rs`).
  - Detection logs from test machines.
  - `E6_RESULT.md` with level definitions and recommendation.
- **Risk**: If detection is unreliable (e.g., RAM detection fails on exotic Linux distros or Windows versions), the capability model must fall back to conservative defaults (L1) and log warnings. If GPU detection is too fragile, we may defer it to a best-effort basis and default to CPU-only.

---

### E7: Memory Manager

- **TDR Risk Score**: MEDIUM (6/10)
- **Architectural Assumption**: A Rust-based memory monitor can detect pressure early enough (at 80% usage) to trigger degradation actions (evict caches, reduce checkpoint frequency, pause non-essential steps) and recover before OOM.
- **What We Need To Know**: Can we reliably measure process RSS from within the process on all target platforms? Do threshold-based degradation triggers fire early enough to prevent OOM? Can the system recover (free memory) when pressure subsides?
- **Experiment Design**:

  **Setup**: Single Rust binary (`memory_spike`). Platform-specific memory queries (same approach as E6).

  **Memory pressure simulation**:
  - Allocate `Vec<Vec<u8>>` in controlled increments.
  - Each allocation: 10 MB of initialized data (`vec![0u8; 10_000_000]`).
  - After each allocation, measure: process RSS, system available memory, allocation latency.

  **Pressure thresholds**:
  | Zone | Memory Usage | Action |
  |---|---|---|
  | Green | <60% | Normal operation |
  | Yellow | 60–75% | Reduce cache TTL, log warning |
  | Orange | 75–85% | Evict non-essential caches, reduce checkpoint frequency |
  | Red | 85–95% | Pause non-critical steps, drop low-priority caches |
  | Critical | >95% | Emergency flush, abort optional operations |

  **Test Scenarios**:
  1. **Pressure detection**: Allocate memory slowly (10 MB every 100 ms). Verify the monitor detects each threshold crossing within 200 ms.
  2. **Degradation triggers**: At Yellow, verify a "reduce cache" signal is sent. At Orange, verify eviction fires. At Red, verify pause signal fires.
  3. **Recovery**: After reaching Red, free half the allocated memory (drop `Vec`s). Verify the monitor detects pressure dropping back to Yellow within 500 ms and sends "resume normal" signal.
  4. **OOM prevention**: Allocate as fast as possible (10 MB every 10 ms). Verify the monitor triggers Critical before the process is killed by the OS. (Run on a system with at least 2 GB free RAM.)

  **Approximately 400 lines of Rust.**

- **Success Threshold**:
  - Threshold detection latency: <200 ms for all zones.
  - Degradation signals fire correctly at each zone boundary.
  - Recovery detection: pressure drop detected within 500 ms of freeing memory.
  - OOM prevention: Critical zone triggers before RSS reaches 100% of system RAM (or before OS OOM killer activates).
  - Monitor overhead: <1% CPU, <5 MB RSS.

- **Duration**: 5 days
- **Team**: 1 Rust engineer (could overlap with E6)
- **Dependencies**: E6 (Capability Model) — memory manager may use the total RAM detection from E6 to calibrate thresholds. However, a hard-coded limit can be used as fallback, so E7 can start in parallel.
- **Output**:
  - Source code (`memory_spike.rs`).
  - Pressure/response time CSVs.
  - `E7_RESULT.md` with threshold recommendations.
- **Risk**: If OOM prevention fails (i.e., the process gets killed before Critical triggers), the memory manager cannot guarantee safety, and the degradation strategy must be redesigned — possibly with a separate watchdog process or pre-allocated emergency reserve. If platform-specific memory APIs are unreliable, we may need to vendor or wrap multiple detection backends.

---

### E8: Cross-language Event Flow

- **TDR Risk Score**: HIGH (9/10)
- **Architectural Assumption**: An event traveling Rust → Python (ZMQ) → Rust (ZMQ) → TypeScript (Tauri) completes in under 50 ms end-to-end, preserves ordering under concurrent load, and degrades gracefully (no cascade failure) when any component fails.
- **What We Need To Know**: Does the multi-hop event path meet the real-time requirements of the OEDEO loop? Can we guarantee ordered delivery when Python acts as both consumer and producer? What happens when the TypeScript frontend is slow or disconnected?
- **Experiment Design**:

  **Setup**: Four process roles on a single machine:

  1. **Rust Publisher** (`event_source`): Publishes events on ZMQ PUB socket (`tcp://127.0.0.1:5560`). Each event: `{event_id: u64, source: "rust", timestamp_ms: i64, payload: Vec<u8>}`. Publishes at configurable rate (10 Hz, 50 Hz, 100 Hz).
  2. **Python Processor** (`event_processor`): Subscribes to Rust publisher (ZMQ SUB). On each event, simulates Knowledge Engine processing (1–5 ms sleep), then publishes a processed event on a second ZMQ PUB socket (`tcp://127.0.0.1:5561`). Approximately 100 lines of Python.
  3. **Rust State Updater** (`state_updater`): Subscribes to Python processor (ZMQ SUB). On each event, updates an in-memory state store (simplified version from E2). Then emits a Tauri event. Approximately 150 lines of Rust.
  4. **TypeScript Listener** (`event_listener`): A Tauri app that listens for events from the Rust backend and logs them with timestamps. Measures end-to-end latency. Approximately 100 lines of TypeScript.

  **Test Scenarios**:
  1. **Latency at low load**: 10 events/second, measure e2e latency for 1,000 events. Target: median <30 ms, p99 <50 ms.
  2. **Latency at high load**: 100 events/second, measure e2e latency for 5,000 events. Target: median <40 ms, p99 <60 ms.
  3. **Ordering preservation**: Inject 10,000 events with sequential IDs. Verify the TypeScript listener receives them in order. Measure number of out-of-order events.
  4. **Failure cascade**: Kill the Python processor. Verify Rust publisher continues (events queued in ZMQ). Restart Python processor. Verify events resume flowing (those in ZMQ buffer are processed). Kill TypeScript listener. Verify Rust state updater continues without blocking.

  **Approximately 350 lines across Rust, Python, TypeScript.**

- **Success Threshold**:
  - Low load: e2e latency median <30 ms, p99 <50 ms.
  - High load: e2e latency median <40 ms, p99 <60 ms.
  - Ordering: zero out-of-order events.
  - Failure cascade: no component blocks or crashes when any other component is killed; resume within 5 s of restart.
  - No memory growth in any component over 5 minutes.

- **Duration**: 5 days
- **Team**: 1 Rust engineer, 1 Python engineer, 1 TypeScript engineer
- **Dependencies**: E1 (IPC) — validates ZMQ latency assumptions. E5 (Visualization) — validates Tauri event path. Both must pass for E8 thresholds to be achievable.
- **Output**:
  - Source code for all four roles.
  - Latency CSVs from each hop.
  - `E8_RESULT.md` with per-hop latency breakdown and recommendation.
- **Risk**: If e2e latency exceeds 100 ms at low load, the multi-hop event architecture is not suitable for real-time OEDEO. Alternatives include:
  - Merging Python processing into the Rust process via PyO3 (eliminates one ZMQ hop).
  - Using a single shared ZMQ bus with topic filtering instead of chained PUB/SUB.
  - Moving event processing to the TypeScript layer (if the logic is simple enough).
  This is a HIGH-risk experiment and a failure would trigger an architectural review.

---

### E9: Plugin System

- **TDR Risk Score**: MEDIUM (6/10)
- **Architectural Assumption**: Python plugins can be loaded dynamically from a directory, registered with the Rule Evaluator, executed in isolation (sandbox), and any plugin crash or resource abuse does not affect the runtime or other plugins.
- **What We Need To Know**: Can we sandbox Python plugin execution effectively without heavy-weight containerization? Is the load → register → invoke lifecycle fast enough for real-time rule evaluation (target: <50 ms total)?
- **Experiment Design**:

  **Setup**: Python 3.11+ script (`plugin_host.py`) that:
  - Watches a `plugins/` directory for `.py` files (using `watchdog` or manual scan).
  - Loads each plugin using `importlib` with a restricted `__dict__` (no `os`, `subprocess`, `sys` access allowed).
  - Registers each plugin's `evaluate(context) → RuleResult` function in a registry.
  - Invokes registered plugins in a round-robin fashion at a configurable rate.

  **Plugin sandbox**:
  - Use a `types.ModuleType` with a restricted builtins set (only `abs`, `all`, `any`, `bool`, `dict`, `enumerate`, `filter`, `float`, `int`, `len`, `list`, `map`, `max`, `min`, `range`, `round`, `set`, `sorted`, `str`, `sum`, `tuple`, `type`, `zip`).
  - Execute each plugin in a `multiprocessing.Process` with a timeout (default 1 second). If the process exceeds the timeout, it is killed and the plugin is marked as failed.
  - Measure resource usage via `resource` module (Unix) or `psutil` (cross-platform).

  **Test Plugins** (3 provided):
  1. **Valid plugin**: Checks if `context["step_count"] > 10` and returns `RuleResult(pass=True, message="Threshold met")`.
  2. **Infinite loop plugin**: `while True: pass` — should be killed by timeout.
  3. **Memory hog plugin**: Allocates a large list — should be killed by memory limit.

  **Test Scenarios**:
  1. **Loading time**: Load 10, 25, 50 plugins. Measure total load time. Target: <100 ms per plugin.
  2. **Invocation latency**: Invoke a valid plugin 10,000 times. Measure p50, p99 latency. Target: <10 ms per invocation.
  3. **Isolation**: Run the infinite loop plugin while 10 valid plugins are running. Verify: valid plugins continue unaffected; infinite loop is killed after 1 s timeout; runtime does not hang.
  4. **Resource limits**: Run memory hog plugin. Verify it is killed when memory exceeds limit (set to 50 MB for test).

  **Approximately 300 lines of Python.**

- **Success Threshold**:
  - Loading: ≤100 ms per plugin for up to 50 plugins.
  - Invocation: p99 <20 ms, median <5 ms.
  - Isolation: malicious plugin does not affect runtime or other plugins (zero false failures in valid plugins).
  - Timeout: infinite loop killed within 1,100 ms (1 s timeout + 100 ms grace).
  - Memory limit: hog killed within 200 ms of exceeding limit.

- **Duration**: 5 days
- **Team**: 1 Python engineer (security-conscious)
- **Dependencies**: None (standalone experiment)
- **Output**:
  - Source code (`plugin_host.py`, test plugins).
  - Invocation latency CSVs.
  - `E9_RESULT.md` with sandbox effectiveness assessment and recommendation.
- **Risk**: If Python-level sandboxing proves insufficient (e.g., plugin escapes restricted builtins via `__builtins__` or `ctypes`), we must either use OS-level process isolation (which adds latency and complexity) or restrict plugins to a DSL (which limits expressiveness). If subprocess-per-plugin overhead exceeds 50 ms, we may need a plugin pool.

---

### E10: Offline First

- **TDR Risk Score**: MEDIUM (5/10)
- **Architectural Assumption**: The ALR starts, discovers datasets, runs the Knowledge Engine, executes pipelines, and saves workspace without any network connectivity — and without throwing network-related errors.
- **What We Need To Know**: Are there hidden network dependencies in any component (e.g., DNS resolution, telemetry, license checks, time sync, PyPI imports)? Does the Knowledge Engine function correctly when it cannot fetch external data or models?
- **Experiment Design**:

  **Setup**: A test script (`offline_test.py`) that:
  1. Disables networking: `iptables -A OUTPUT -j DROP` (Linux) or equivalent Windows firewall rule. We will use software loopback only — no physical or virtual network adapter connected.
  2. Starts the integrated spike: a single Python script that orchestrates minimal versions of:
     - Dataset discovery (scans a local `datasets/` directory for CSV/Parquet files).
     - Knowledge Engine minimal (loads a local `knowledge_base.json`, recommends a pipeline based on dataset schema).
     - Pipeline executor (runs a hard-coded pipeline of 3 steps: load → filter → summarize).
     - Workspace save (writes results to `workspace/output.json`).
  3. Monitors all log output for network-related errors (DNS, timeout, connection refused, etc.).
  4. Verifies that all steps complete successfully.

  **No Rust or TypeScript needed** — this experiment validates Python-only startup flow. The full offline story involves all three languages, but the Python Knowledge Engine is the component most likely to have hidden network dependencies.

  **Test Scenarios**:
  1. **Clean startup**: Start with network disabled. Verify all components initialize without errors.
  2. **Graceful degradation**: If any component attempts a network call, it must log a warning and continue (not crash). Verify this behavior.
  3. **Workspace persistence**: After pipeline execution, save workspace. Disable network, restart. Verify workspace loads correctly.
  4. **No silent failures**: All network attempts must be logged. Use monkey-patching of `urllib.request`, `requests`, `socket`, and `http.client` to detect any unhandled network calls.

  **Approximately 200 lines of Python orchestration + 200 lines of test infrastructure.**

- **Success Threshold**:
  - Startup completes without errors or warnings in zero-network mode.
  - Pipeline executes successfully (load → filter → summarize produces correct output).
  - Workspace save/load round-trip succeeds.
  - Zero unhandled network exceptions — every network attempt is either avoided or gracefully caught and logged.
  - No component crashes or hangs waiting for network timeout.

- **Duration**: 3 days
- **Team**: 1 Python engineer + 1 DevOps engineer (networking)
- **Dependencies**: E9 (Plugin System) — if plugins have network dependencies, they need to be tested here. However, E10 can use a simplified plugin loader if E9 is not yet complete.
- **Output**:
  - Test script (`offline_test.py`).
  - Network call audit log.
  - `E10_RESULT.md` with list of any hidden network dependencies found and remediation.
- **Risk**: If the Knowledge Engine has hard network dependencies (e.g., it calls an external LLM API or downloads models on startup), the offline-first assumption is violated. Remediation: either bundle all required models/data, implement a "offline knowledge" mode that uses only local rules, or accept that certain features are online-only. If Python's import system attempts network calls (unusual but possible with remote `sys.path` entries), the startup must be hardened.

---

## 4. PoA Timeline

### 4.1 Week-by-Week Schedule

```
Week 1 ─────────────────────────────────────────────────────────────
Mon   Tue   Wed   Thu   Fri   Sat   Sun
│     │     │     │     │     │     │
├─E1──┼─E1──┼─E1──┼─E1──┼─E1──┤     │   E1: Rust ↔ Python IPC
├─E2──┼─E2──┼─E2──┼─E2──┼─E2──┤     │   E2: State Repository
│     │     │     │     │     │     │

Week 2 ─────────────────────────────────────────────────────────────
Mon   Tue   Wed   Thu   Fri   Sat   Sun
│     │     │     │     │     │     │
├─E3──┼─E3──┼─E3──┼─E3──┼─E3──┤     │   E3: Scheduler
│     │├E4──┼─E4──┼─E4──┼─E4──┤     │   E4: Checkpoint System
│     │     │     │├E5──┼─E5──┤     │   E5: Living Visualization
│     │     │     │     │     │     │

Week 3 ─────────────────────────────────────────────────────────────
Mon   Tue   Wed   Thu   Fri   Sat   Sun
│     │     │     │     │     │     │
├─E6──┼─E6──┼─E6──┤     │     │     │   E6: Capability Model
│     │├E7──┼─E7──┼─E7──┼─E7──┤     │   E7: Memory Manager
│     │     │     │├E8──┼─E8──┼─E8──┤   E8: Cross-language Event Flow
│     │     │     │     │     │     │

Week 4 ─────────────────────────────────────────────────────────────
Mon   Tue   Wed   Thu   Fri   Sat   Sun
│     │     │     │     │     │     │
├─E9──┼─E9──┼─E9──┼─E9──┼─E9──┤     │   E9: Plugin System
│     │├E10─┼─E10─┼─E10─┤     │     │   E10: Offline First
│     │     │     │     ├─SYN─┼─SYN─┤   Results Synthesis
│     │     │     │     │     │     │
```

### 4.2 Critical Path

The critical path runs through experiments that produce foundational data for later experiments:

```
E1 (IPC) ──→ E8 (Event Flow)
                │
                └──→ depends on E1 (ZMQ latency validated)
                └──→ depends on E5 (Tauri events validated)

E2 (State) ──→ E3 (Scheduler)
                │
                └──→ depends on E2 for state access patterns
                └──→ E3 can use mock if E2 is delayed

E6 (Capability) ──→ E7 (Memory Manager)
                     │
                     └──→ depends on E6 for RAM detection
                     └──→ can use hard-coded fallback if E6 delayed
```

**No experiment is a hard blocker for any other** — each can proceed with mock/simplified dependencies. However, E8 and E3 produce weaker signals if their upstream experiments have not passed.

### 4.3 Resource Allocation

| Engineer | Week 1 | Week 2 | Week 3 | Week 4 |
|---|---|---|---|---|
| Rust Engineer A | E1 (lead) | E3 (lead) | E6 (lead) | E8 Results |
| Rust Engineer B | E2 (lead) | E4 (lead) | E7 (lead) | E9 Support |
| Python Engineer | E1 (support) | E5 (support) | E8 (support) | E9 (lead), E10 (lead) |
| TypeScript Engineer | — | E5 (lead) | E8 (support) | Results Synthesis |
| DevOps Engineer | — | — | E10 (support) | E10 (support), Results |

**Note**: This assumes 2 Rust engineers available. If only 1 Rust engineer is available, E2 and E4 shift to Week 1–2 sequential with E1, extending the timeline by 1 week.

---

## 5. Risk Synthesis and Contingency

### 5.1 Risk Matrix

| Experiment | Risk Score | Impact If Failed | Contingency |
|---|---|---|---|
| E1 (IPC) | HIGH (9) | Multi-language architecture invalid | Evaluate PyO3 embedding or shared memory |
| E2 (State) | HIGH (8) | OEDEO loop bottleneck | Sharded state or lock-free structures |
| E3 (Scheduler) | HIGH (8) | Determinism or pause/resume failure | Redesign dependency resolution; priority groups |
| E4 (Checkpoint) | MEDIUM (6) | Slow or unreliable checkpoints | Alternative serialization format; reduced frequency |
| E5 (Visualization) | MEDIUM (5) | Low FPS or memory leak | Canvas2D/WebGL renderer; data downsampling |
| E6 (Capability) | MEDIUM (5) | Unreliable hardware detection | Conservative defaults; manual override |
| E7 (Memory) | MEDIUM (6) | OOM prevention fails | Watchdog process; emergency reserve |
| E8 (Event Flow) | HIGH (9) | Cascade failure; high latency | Merge Python into Rust; single ZMQ bus |
| E9 (Plugin) | MEDIUM (6) | Sandbox escape or high overhead | OS-level isolation; plugin pool |
| E10 (Offline) | MEDIUM (5) | Hidden network dependencies | Bundle models; offline fallback mode |

### 5.2 Failure Response Protocol

If any experiment fails its success threshold:

1. **Immediate**: The experiment lead notifies the Architecture Board within 24 hours.
2. **Analysis**: The lead produces a `FAILURE_ANALYSIS.md` within 48 hours, identifying root cause and whether the failure is fundamental or implementation-specific.
3. **Decision**: The Architecture Board convenes within 72 hours to decide one of:
   - **Override**: The threshold was too aggressive; adjust and re-run.
   - **Mitigate**: The architecture can be adapted without full redesign (documented in TDR).
   - **Redesign**: The frozen assumption is invalid; architecture changes required.
4. **Escalation**: A redesign decision automatically escalates to the Technical Steering Committee.

### 5.3 Aggregate Risk

The PoA is considered a **success** if at least 8 of 10 experiments pass their success thresholds. If 3 or more experiments fail, the Architecture Board must recommend either a revised architecture or a second PoA phase addressing the failures.

---

## 6. Entry and Exit Criteria

### 6.1 Entry Criteria (must be met before PoA begins)

- [ ] All architecture documents (ARCHITECTURE.md, MODULES.md, RISK_EXECUTION_PLAN.md) are FROZEN and version-tagged.
- [ ] TDR (Technical Decision Records) for all 10 experiments are approved.
- [ ] Engineering team is allocated and available.
- [ ] Development environment is provisioned (Rust 1.75+, Python 3.11+, Node.js 20+, Tauri v2 CLI).
- [ ] Repository (`alr-poa`) is created with branch protection, CI pipeline, and artifact storage.
- [ ] Measurement infrastructure (CSV logging, timing utilities) is implemented as a shared crate/module.
- [ ] Three test machines are available: 2-core/2GB, 4-core/4GB, 8-core/8GB.
- [ ] This POA_PLAN.md is reviewed and signed off by Architecture Board.

### 6.2 Exit Criteria (must be met for PoA to be complete)

- [ ] All 10 experiments have completed execution.
- [ ] Each experiment has produced `E{N}_RESULT.md` with pass/fail determination.
- [ ] Raw data (CSVs, logs) are archived and linked from results documents.
- [ ] Results Synthesis document (see Section 7) is complete.
- [ ] Architecture Board has reviewed all results and updated TDRs accordingly.
- [ ] Go/No-Go decision is documented: proceed to full implementation, revise architecture, or conduct PoA phase 2.

---

## 7. Results Synthesis Plan

### 7.1 Synthesis Week (Week 4, Days 4–5)

The final two days of Week 4 are reserved for results synthesis. The synthesis produces:

1. **`POA_RESULTS_SUMMARY.md`**: A single-page dashboard showing pass/fail for all 10 experiments.
2. **`ARCHITECTURE_IMPACT.md`**: For each experiment, a statement of whether the architecture is validated, requires adjustment, or requires redesign.
3. **Updated TDRs**: Each TDR is updated with the experimental evidence.
4. **Updated Risk Scores**: Risk scores in RISK_EXECUTION_PLAN.md are adjusted based on experimental outcomes.
5. **Implementation Recommendations**: For the full implementation phase, specific recommendations derived from PoA findings:
   - Which serialization formats to use (from E4).
   - Optimal checkpoint strategy (from E4).
   - Scheduler design decisions (from E3).
   - Visualization data aggregation strategy (from E5).
   - Plugin sandbox architecture (from E9).
   - Offline-first hardening list (from E10).
   - IPC buffer sizes and ZMQ socket configurations (from E1, E8).
   - Memory threshold calibration (from E7).
   - Capability level definitions (from E6).
   - State Repository sharding strategy if needed (from E2).

### 7.2 Artifact Repository

All PoA artifacts (source code, raw data, results documents) are stored in:

```
alr-poa/
├── experiments/
│   ├── e1-ipc/
│   │   ├── src/
│   │   ├── data/
│   │   ├── E1_RESULT.md
│   │   └── README.md
│   ├── e2-state-repo/
│   │   └── ...
│   └── ...
├── synthesis/
│   ├── POA_RESULTS_SUMMARY.md
│   ├── ARCHITECTURE_IMPACT.md
│   └── IMPLEMENTATION_RECOMMENDATIONS.md
└── POA_PLAN.md (this file)
```

---

## 8. Governance and Escalation

### 8.1 Roles

| Role | Person | Responsibility |
|---|---|---|
| PoA Lead | TBD | Overall coordination, timeline management, escalation point |
| Architecture Board | TBD (3 members) | Reviews results, approves architecture changes |
| Experiment Lead | Per experiment | Delivers experiment on time, produces results document |
| Quality Advocate | TBD | Audits measurement methodology, validates thresholds |
| Technical Steering Committee | TBD (executive) | Decides on redesign escalations |

### 8.2 Communication Cadence

| Event | Frequency | Audience | Format |
|---|---|---|---|
| Daily Standup | Daily | All engineers | 15 min, async updates in channel |
| Experiment Review | Per experiment completion | Architecture Board | 30 min, results walkthrough |
| Weekly Synthesis | Every Friday | All stakeholders | Email summary of week's results |
| Final Review | End of Week 4 | All stakeholders + TSC | Presentation + document handoff |

### 8.3 Change Management

This POA_PLAN.md may only be amended by a vote of the Architecture Board. Amendments must be documented as an appendix with rationale and vote result. No experiment may be added, removed, or substantially re-scoped without Board approval.

---

## Appendix A: Technology Versions

| Tool | Version | Notes |
|---|---|---|
| Rust | 1.75+ | Edition 2021 |
| Python | 3.11+ | CPython |
| Node.js | 20+ LTS | For Tauri/SolidJS |
| Tauri | v2 (2.0+) | With SolidJS template |
| Arrow | 52.0+ (Rust), 16.0+ (Python) | IPC format |
| ZMQ | 4.3+ (native), pyzmq 25+ | Messaging |
| SolidJS | 1.8+ | UI framework |
| Observable Plot | 0.6+ | Charting |
| crossbeam | 0.8+ | Lock-free structures (Rust) |
| bincode | 1.3+ | Serialization (Rust) |
| parquet | 52.0+ | Columnar format (Rust) |
| psutil | 5.9+ | Python resource monitoring |
| watchdog | 4.0+ | Python file watching |

## Appendix B: Measurement Infrastructure

All experiments must use the shared measurement utilities for consistency:

- **Timing**: `Instant::now()` (Rust), `time.perf_counter_ns()` (Python), `performance.now()` (TypeScript). All timestamps recorded in microseconds (µs) with nanosecond precision where available.
- **Memory**: `/proc/self/status` (Linux), `psutil.Process().memory_info()` (Python), `performance.memory` (TypeScript/Chrome).
- **Logging**: Structured JSON logs with fields: `timestamp, experiment, component, metric, value, unit, tags`.
- **Artifact naming**: `{experiment_id}_{scenario_name}_{timestamp}.csv`.

## Appendix C: Test Machines

| Machine | CPU | RAM | OS | GPU | Role |
|---|---|---|---|---|---|
| ALR-T1 | 2-core Intel Celeron | 2 GB | Ubuntu 24.04 LTS | No | Minimum spec |
| ALR-T2 | 4-core Intel i5 | 4 GB | Windows 11 | Intel UHD | Target spec |
| ALR-T3 | 8-core AMD Ryzen 7 | 16 GB | Ubuntu 24.04 LTS | NVIDIA GTX 1660 | Maximum spec |

---

*End of POA_PLAN.md — Approved for execution on [Date]. Next review: upon completion of all 10 experiments.*
