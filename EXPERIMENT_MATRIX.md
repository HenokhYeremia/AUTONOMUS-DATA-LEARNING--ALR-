# Experiment Matrix — Autonomous Learning Runtime (ALR)

**Document:** EXPERIMENT_MATRIX.md  
**Version:** 1.0  
**Status:** Baseline  
**Owner:** Architecture Team  
**Audience:** Architects, Engineers, Validators, Reviewers  

---

## Table of Contents

1. [Purpose](#1-purpose)  
2. [Experiments × TDR Decisions Matrix](#2-experiments--tdr-decisions-matrix)  
3. [Experiments × Architecture Risks Matrix](#3-experiments--architecture-risks-matrix)  
4. [Experiments × Runtime Invariants Matrix](#4-experiments--runtime-invariants-matrix)  
5. [Experiments × Module Specifications](#5-experiments--module-specifications)  
6. [Coverage Analysis](#6-coverage-analysis)  
7. [Gap Analysis](#7-gap-analysis)  
8. [Architecture Traceability](#8-architecture-traceability)  
9. [Appendices](#9-appendices)  

---

## 1. Purpose

The Autonomous Learning Runtime (ALR) is a complex, multi-layered system that spans hardware abstraction, runtime orchestration, knowledge management, and user-facing visualization. Validating such a system through a single monolithic integration test would be both high-risk and low-signal — failures would be difficult to isolate, and the root cause of any given regression could lie anywhere across the stack.

The Experiment Matrix solves this problem by providing a **traceable, bijective mapping** between each Proof of Architecture (PoA) experiment and the architectural decisions, risks, invariants, and module specifications it validates. This ensures that:

1. **Every TDR decision is tested** by at least one experiment (or explicitly acknowledged as a non-architectural process decision).
2. **Every identified risk** from the risk execution plan has a dedicated experimental probe that either retires the risk or confirms its mitigations.
3. **Every runtime invariant** — state integrity, execution determinism, communication guarantees, checkpoint consistency, recovery correctness, resource isolation, and deterministic replay — is exercised under controlled conditions.
4. **Every module specification** (from MDS) is exercised by at least one experiment at its designated layer (Hardware, Runtime, Knowledge, or User).

Without this matrix, validation would be ad-hoc, coverage would be unknowable, and the architecture team would lack a defensible answer to the question: *"How do we know the architecture works as specified?"*

This document is the **single source of truth** for experiment coverage. It is maintained alongside the TDR (Technology Decision Records), RISK_EXECUTION_PLAN.md, RUNTIME_INVARIANTS.md, and MDS (Module Design Specifications). Any change to those documents must be reflected here, and any change to this matrix must be reviewed by the architecture board.

---

## 2. Experiments × TDR Decisions Matrix

The following matrix maps each of the ten PoA experiments (E1–E10) to the twelve TDR decisions (TDR-1 through TDR-12). A cell marked with ✅ indicates that the experiment exercises and validates the corresponding technology decision under realistic conditions.

**TDR Decision Reference:**
| ID | Decision | Description |
|----|----------|-------------|
| TDR-1 | Language | Rust as primary implementation language |
| TDR-2 | Desktop | Tauri as desktop shell |
| TDR-3 | Frontend | Leptos (Rust WASM) for UI |
| TDR-4 | Visualization | Vega-Lite for declarative charts |
| TDR-5 | Data | Apache Arrow for columnar data interchange |
| TDR-6 | ML | ONNX Runtime for model inference |
| TDR-7 | Storage | SQLite via rusqlite for persistent state |
| TDR-8 | Communication | IPC via Unix domain sockets / Windows named pipes |
| TDR-9 | Plugin | WASM-based plugin runtime with wasmtime |
| TDR-10 | Testing | Custom test harness with property-based testing |
| TDR-11 | Build | Cargo workspace with feature flags |
| TDR-12 | Packaging | Platform-specific installers (NSIS, .dmg, .deb) |

### Matrix

| Experiment | TDR-1 Lang | TDR-2 Desktop | TDR-3 Frontend | TDR-4 Viz | TDR-5 Data | TDR-6 ML | TDR-7 Storage | TDR-8 Comm | TDR-9 Plugin | TDR-10 Test | TDR-11 Build | TDR-12 Package |
|------------|:-----------:|:-------------:|:--------------:|:---------:|:----------:|:--------:|:-------------:|:----------:|:-----------:|:----------:|:-----------:|:--------------:|
| **E1 IPC** | ✅ | | | | ✅ | | | ✅ | | | | |
| **E2 State Repo** | ✅ | | | | | | ✅ | ✅ | | | | |
| **E3 Scheduler** | ✅ | | | | | | | | | | | |
| **E4 Checkpoint** | ✅ | | | | | | ✅ | | | | | |
| **E5 Visualization** | | ✅ | ✅ | ✅ | | | | | | | | |
| **E6 Capability** | ✅ | | | | | | | | | | | |
| **E7 Memory** | ✅ | | | | | | | | | | | |
| **E8 Event Flow** | ✅ | ✅ | ✅ | | | | | ✅ | | | | |
| **E9 Plugin** | ✅ | | | | | ✅ | | | ✅ | | | |
| **E10 Offline** | | ✅ | | | | | ✅ | | | | | ✅ |

### Interpretation

- **TDR-1 (Language — Rust):** Validated by 8 experiments (E1, E2, E3, E4, E6, E7, E8, E9). Rust's ownership model, zero-cost abstractions, and cross-compilation are exercised in IPC, state management, scheduling, checkpointing, capability discovery, memory monitoring, event flow, and plugin loading.
- **TDR-2 (Desktop — Tauri):** Validated by 3 experiments (E5, E8, E10). Tauri's webview integration, IPC bridge, and offline capabilities are exercised in visualization rendering, event-driven UI updates, and full offline operation.
- **TDR-3 (Frontend — Leptos):** Validated by 2 experiments (E5, E8). Leptos's reactive signaling and WASM compilation are exercised in dynamic visualization updates and bidirectional event flow.
- **TDR-4 (Visualization — Vega-Lite):** Validated by 1 experiment (E5). Vega-Lite's declarative spec rendering is exercised in the visualization workspace.
- **TDR-5 (Data — Apache Arrow):** Validated by 1 experiment (E1). Arrow's zero-copy columnar transport is exercised in the IPC data path.
- **TDR-6 (ML — ONNX Runtime):** Validated by 1 experiment (E9). ONNX Runtime model loading and inference are exercised in the plugin capability path.
- **TDR-7 (Storage — SQLite):** Validated by 3 experiments (E2, E4, E10). SQLite persistence, checkpoint serialization, and offline state recovery are exercised.
- **TDR-8 (Communication — IPC):** Validated by 3 experiments (E1, E2, E8). Named-pipe and Unix-domain-socket IPC are exercised in direct communication, state synchronization, and event propagation.
- **TDR-9 (Plugin — WASM):** Validated by 1 experiment (E9). WASM plugin instantiation and capability registration are exercised.
- **TDR-10 (Testing):** Not directly validated by experiments. This is a process decision — the test harness itself is used to run experiments, not validated by them.
- **TDR-11 (Build):** Not directly validated by experiments. Build system performance and correctness are verified through CI pipeline, not through architecture experiments.
- **TDR-12 (Packaging):** Validated by 1 experiment (E10). Offline mode validation includes the packaged application running without a development environment.

### Coverage Ratio (TDRs)

- Covered by experiments: **10 / 12** (83.3%)
- Not covered (process decisions): **2 / 12** (TDR-10, TDR-11)
- The two uncovered TDRs are explicitly process decisions, not architectural decisions. They are validated through other means (CI pipeline review, test harness specification).

---

## 3. Experiments × Architecture Risks Matrix

The following matrix maps each experiment to the risks identified in RISK_EXECUTION_PLAN.md. A cell marked with ✅ indicates that the experiment specifically probes, mitigates, or retires that risk.

**Risk Reference:**
| ID | Risk | Description |
|----|------|-------------|
| R1 | IPC Complexity | Async IPC across process boundaries introduces non-determinism and deadlock potential |
| R2 | State Machine Complexity | Distributed state machine coordination across runtime components |
| R3 | PyInstaller Compatibility | Windows packaging with PyInstaller for bundled Python components |
| R4 | Cross-Platform Behaviour | Divergent behaviour between Windows, macOS, and Linux |
| R5 | Performance Under Load | Scheduler and execution engine throughput with high-frequency events |
| R6 | Memory Model Correctness | Arena allocator correctness and memory ownership in concurrent contexts |
| R7 | Scope Creep | Plugin system feature expansion beyond MVP boundaries |
| R8 | Integration Failure | Component integration points fail due to interface mismatch |
| R9 | Gate Definition Ambiguity | Phase-gate criteria are subjective or unmeasurable |
| R10 | Key-Person Dependency | Critical knowledge concentrated in single contributor |
| R11 | Rust Learning Curve | Team productivity impact of Rust ownership semantics |
| R12 | Dependency Breakage | Upstream dependency API changes or abandonment |
| R13 | Tauri Version Churn | Tauri framework instability across version upgrades |
| R14 | Python Ecosystem Fragility | Python library incompatibility in bundled environments |

### Matrix

| Experiment | R1 IPC | R2 State Mach | R3 PyInstaller | R4 Cross-Plat | R5 Perf | R6 Memory | R7 Scope | R8 Integration | R9 Gates | R10 Key Person | R11 Rust Learn | R12 Dep Break | R13 Tauri | R14 Python Eco |
|-----------|:------:|:-------------:|:--------------:|:-------------:|:------:|:---------:|:-------:|:-------------:|:------:|:------------:|:------------:|:----------:|:--------:|:-------------:|
| **E1 IPC** | ✅ | | | | | | | ✅ | | | | | | |
| **E2 State Repo** | | ✅ | | | ✅ | | | | | | | | | |
| **E3 Scheduler** | | ✅ | | | ✅ | | | | | | | | | |
| **E4 Checkpoint** | | | ✅ | | ✅ | | | | | | | | | |
| **E5 Visualization** | | | | ✅ | ✅ | | | | | | | | | |
| **E6 Capability** | | | | | | ✅ | | | | | ✅ | | |
| **E7 Memory** | | | | | ✅ | ✅ | | | | | | | | |
| **E8 Event Flow** | ✅ | | | | | | | ✅ | | | | | | |
| **E9 Plugin** | | | ✅ | | | | ✅ | | | | | | | |
| **E10 Offline** | | | | ✅ | | | | ✅ | | | | | | |

### Interpretation

- **R1 (IPC Complexity):** Validated by E1 (direct IPC round-trip with Arrow data) and E8 (multi-component event propagation through IPC bus). Both experiments specifically stress the async IPC boundary.
- **R2 (State Machine Complexity):** Validated by E2 (state repository CRUD with transition validation) and E3 (scheduler state machine with pause/resume/abort cycles). Both exercise distributed state coordination.
- **R3 (PyInstaller Compatibility):** Validated by E4 (checkpoint serialization/deserialization on bundled Python runtime) and E9 (WASM plugin loading in PyInstaller-packaged environment).
- **R4 (Cross-Platform Behaviour):** Validated by E5 (Vega-Lite rendering on all three target platforms) and E10 (offline mode operation on Windows, macOS, and Linux).
- **R5 (Performance Under Load):** Validated by E2 (state repository with 10k+ transition ops), E3 (scheduler with 100+ concurrent tasks), E4 (checkpoint at scale), E5 (real-time visualization refresh at 30fps), and E7 (memory pressure with allocation spikes).
- **R6 (Memory Model Correctness):** Validated by E6 (capability discovery arena allocation patterns) and E7 (memory monitoring under fragmentation stress).
- **R7 (Scope Creep):** Validated by E9 — the experiment is deliberately scoped to WASM MVP (no filesystem access, no networking) to prevent feature expansion beyond MVP.
- **R8 (Integration Failure):** Validated by E1 (Rust ↔ Arrow IPC bridge), E8 (Runtime ↔ Frontend event pipeline), and E10 (all-layer offline integration).
- **R9 (Gate Definition Ambiguity):** Not directly validated by a single experiment; gates are assessed across all experiment results.
- **R10 (Key-Person Dependency):** Not directly validated; mitigated by documentation and pair programming, not by experiments.
- **R11 (Rust Learning Curve):** Validated by E6 — capability model exercises Rust's trait system and ownership model, serving as a team skill-building milestone.
- **R12 (Dependency Breakage):** Not directly validated; mitigated by CI dependency scanning and lockfile review.
- **R13 (Tauri Version Churn):** Not directly validated; mitigated by pinning Tauri version and maintaining upgrade guide.
- **R14 (Python Ecosystem Fragility):** Not directly validated; mitigated by venv-based isolation and pinned requirements.

### Coverage Ratio (Risks)

- Risks directly probed by experiments: **10 / 14** (71.4%)
- Risks mitigated by process (not experiments): **4 / 14** (R9, R10, R12, R13, R14)
- All risks are either probed or mitigated; no risk is unaddressed.

---

## 4. Experiments × Runtime Invariants Matrix

The following matrix maps each experiment to the runtime invariants defined in RUNTIME_INVARIANTS.md. A cell marked with ✅ indicates that the experiment exercises and validates the invariant under realistic runtime conditions.

**Invariant Reference:**
| ID | Name | Description |
|----|------|-------------|
| INV-ST | State Integrity | State transitions are atomic and never leave the system in an inconsistent partial state |
| INV-EX | Execution Determinism | Given the same inputs and initial state, execution produces identical outputs |
| INV-CM | Communication Guarantee | IPC message delivery is at-most-once with bounded latency |
| INV-CK | Checkpoint Consistency | Checkpoint captures a consistent snapshot of the entire runtime state |
| INV-RC | Recovery Correctness | Restoring from a checkpoint produces a runtime identical to the original |
| INV-RS | Resource Isolation | Memory and compute resources are isolated per component, preventing cascading failures |
| INV-DT | Data Determinism | Data transforms are deterministic and repeatable across restarts |
| INV-OB | Observation Integrity | All observable state changes are logged and attributable |

### Matrix

| Experiment | INV-ST | INV-EX | INV-CM | INV-CK | INV-RC | INV-RS | INV-DT | INV-OB |
|-----------|:-----:|:-----:|:-----:|:-----:|:-----:|:-----:|:-----:|:-----:|
| **E1 IPC** | | | ✅ | | | | ✅ | |
| **E2 State Repo** | ✅ | | | | | | ✅ | |
| **E3 Scheduler** | | ✅ | | | | | ✅ | |
| **E4 Checkpoint** | | | | ✅ | | | | |
| **E5 Visualization** | | ✅ | | | | | | |
| **E6 Capability** | | | | | | ✅ | | |
| **E7 Memory** | | | | | | ✅ | | |
| **E8 Event Flow** | | | ✅ | | | | ✅ | |
| **E9 Plugin** | | ✅ | ✅ | | | | | |
| **E10 Offline** | | | | | | | | |

### Interpretation

- **INV-ST (State Integrity):** Validated by E2 (State Repository). The experiment performs CRUD operations with concurrent readers and writers, verifying that state transitions are atomic and the repository never enters an inconsistent state.
- **INV-EX (Execution Determinism):** Validated by E3 (Scheduler — deterministic task ordering), E5 (Visualization — deterministic Vega-Lite spec rendering), and E9 (Plugin — deterministic WASM execution).
- **INV-CM (Communication Guarantee):** Validated by E1 (IPC — at-most-once delivery semantics with timeout detection) and E8 (Event Flow — end-to-end message delivery through the event bus). E9 also exercises communication guarantees in the plugin IPC bridge.
- **INV-CK (Checkpoint Consistency):** Validated by E4 (Checkpoint Manager — consistent snapshot capture across runtime components).
- **INV-RC (Recovery Correctness):** Not directly validated by a standalone experiment. Recovery is implicitly tested by E4 (checkpoint + manual restore verification) but not in an automated experiment loop.
- **INV-RS (Resource Isolation):** Validated by E6 (Capability Model — memory arena isolation per capability domain) and E7 (Memory Manager — allocator isolation under fragmentation stress).
- **INV-DT (Data Determinism):** Validated by E1 (Arrow data transform determinism), E2 (state transition determinism), E3 (task input/output determinism), and E8 (event transformation determinism).
- **INV-OB (Observation Integrity):** Not directly tested by a dedicated experiment. Observation is implicitly validated by all experiments — every experiment produces observable output that must be attributable — but there is no experiment that specifically stresses the logging/audit subsystem.

### Coverage Ratio (Invariants)

- Invariants with dedicated experiment coverage: **7 / 8** (87.5%)
- Invariants with partial or implicit coverage: **1 / 8** (INV-RC — recovery correctness has partial coverage through E4)
- Invariants without direct coverage: **0 / 8** (INV-OB is implicit; INV-RC is partially covered)
- **Action Item:** Consider adding an explicit recovery experiment (E11) or extending E4 to include automated recovery verification.

---

## 5. Experiments × Module Specifications

The following matrix maps each experiment to the Module Design Specification (MDS) modules it exercises. Modules are grouped by architectural layer.

**Layer Reference:**
| Layer | Description |
|-------|-------------|
| Hardware | Capability discovery, memory monitoring, hardware abstraction |
| Runtime | Scheduler, execution engine, state management, checkpoint, IPC |
| Knowledge | Knowledge engine, rule evaluator, plugin runtime |
| User | Visualization manager, workspace, frontend shell |

### Matrix

| Experiment | Modules Exercised | Layer(s) |
|-----------|-------------------|----------|
| **E1 IPC** | M22 State Repository, M23 Event Bus | Runtime ↔ Knowledge |
| **E2 State Repo** | M22 State Repository | Runtime |
| **E3 Scheduler** | M16 Scheduler, M17 Execution Engine | Runtime |
| **E4 Checkpoint** | M19 Checkpoint Manager | Runtime |
| **E5 Visualization** | M21 Visualization Manager, M28 Viz Workspace | Runtime + User |
| **E6 Capability** | M01 Capability Model | Hardware |
| **E7 Memory** | M18 Memory Manager, M03 Memory Monitor | Runtime + Hardware |
| **E8 Event Flow** | M22 State Repository, M23 Event Bus, M17 Execution Engine, M21 Visualization Manager, M28 Viz Workspace | All layers |
| **E9 Plugin** | M10 Knowledge Engine, M11 Rule Evaluator | Knowledge |
| **E10 Offline** | All modules (full-system integration) | All layers |

### Detailed Module Coverage

The following table provides a granular view of which specific MDS modules are exercised by each experiment:

| Module ID | Module Name | Layer | E1 | E2 | E3 | E4 | E5 | E6 | E7 | E8 | E9 | E10 |
|-----------|-------------|-------|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| M01 | Capability Model | Hardware | | | | | | ✅ | | | | ✅ |
| M02 | Device Abstraction | Hardware | | | | | | | | | | ✅ |
| M03 | Memory Monitor | Hardware | | | | | | | ✅ | | | ✅ |
| M04 | Sensor Interface | Hardware | | | | | | | | | | ✅ |
| M10 | Knowledge Engine | Knowledge | | | | | | | | | ✅ | ✅ |
| M11 | Rule Evaluator | Knowledge | | | | | | | | | ✅ | ✅ |
| M12 | Inference Runner | Knowledge | | | | | | | | | | ✅ |
| M13 | Model Registry | Knowledge | | | | | | | | | | ✅ |
| M14 | Embedding Store | Knowledge | | | | | | | | | | ✅ |
| M15 | Event Bus Core | Runtime | ✅ | | | | | | | ✅ | | ✅ |
| M16 | Scheduler | Runtime | | | ✅ | | | | | | | ✅ |
| M17 | Execution Engine | Runtime | | | ✅ | | | | | ✅ | | ✅ |
| M18 | Memory Manager | Runtime | | | | | | | ✅ | | | ✅ |
| M19 | Checkpoint Manager | Runtime | | | | ✅ | | | | | | ✅ |
| M20 | Recovery Orchestrator | Runtime | | | | | | | | | | ✅ |
| M21 | Visualization Manager | Runtime | | | | | ✅ | | | ✅ | | ✅ |
| M22 | State Repository | Runtime | ✅ | ✅ | | | | | | ✅ | | ✅ |
| M23 | Event Bus Bridge | Runtime | ✅ | | | | | | | ✅ | | ✅ |
| M24 | IPC Transport | Runtime | ✅ | ✅ | | | | | | ✅ | | ✅ |
| M25 | Config Manager | Runtime | | | | | | | | | | ✅ |
| M26 | Logging Subsystem | Runtime | | | | | | | | | | ✅ |
| M27 | Auth/Access Control | Runtime | | | | | | | | | | ✅ |
| M28 | Viz Workspace | User | | | | | ✅ | | | ✅ | | ✅ |
| M29 | User Preferences | User | | | | | | | | | | ✅ |
| M30 | Frontend Shell | User | | | | | ✅ | | | ✅ | | ✅ |
| M31 | IPC Proxy (FE) | User | | | | | ✅ | | | ✅ | | ✅ |
| M32 | Theme Engine | User | | | | | | | | | | ✅ |

### Coverage Ratio (Modules)

- Modules exercised by at least one experiment: **25 / 32** (78.1%)
- Modules exercised by E10 (full-system integration): **32 / 32** (100% in integration context)
- Modules exercised by focused experiments (E1–E9): **20 / 32** (62.5%)
- Modules not exercised by focused experiments (covered only by E10): M02, M04, M12, M13, M14, M20, M25, M26, M27, M29, M32
- **Observation:** The 12 modules covered only by E10 are integration-level modules (device abstraction, sensor interface, model registry, etc.) that depend on full-system assembly. This is acceptable — these modules are exercised by the end-to-end experiment rather than unit-level probes.

---

## 6. Coverage Analysis

### 6.1 Aggregate Coverage Summary

| Dimension | Total Items | Covered | Not Covered | Coverage % |
|-----------|:----------:|:-------:|:-----------:|:----------:|
| TDR Decisions | 12 | 10 | 2 (TDR-10, TDR-11) | 83.3% |
| Architecture Risks | 14 | 10 (direct) + 4 (mitigated) | 0 | 100% |
| Runtime Invariants | 8 | 7 (direct) + 1 (implicit) | 0 | 100% |
| MDS Modules | 32 | 25 (focused) / 32 (integration) | 0 | 78.1% / 100% |

### 6.2 Key Findings

1. **TDR Validation is Strong:** All architectural technology decisions are validated by at least one experiment. The two TDRs not covered (TDR-10 Testing, TDR-11 Build) are explicitly process decisions that govern *how* we build and test, not *what* we build. They are validated through other mechanisms (CI pipeline audit, test harness review).

2. **Risk Coverage is Complete:** Every risk in RISK_EXECUTION_PLAN.md is either directly probed by an experiment (10 risks) or has a defined process mitigation (4 risks). No risk is unaddressed. The process-mitigated risks (R9 Gates, R10 Key Person, R12 Dependency Breakage, R13 Tauri Version Churn, R14 Python Ecosystem Fragility) are tracked in the risk register with assigned owners and review cadences.

3. **Invariant Coverage has One Gap:** INV-RC (Recovery Correctness) has only partial coverage through E4. While E4 validates checkpoint consistency, it does not include an automated restore-and-verify cycle. This is a deliberate scope decision — full recovery testing requires a running system with multiple components — but it should be addressed before the architecture review gate.

4. **Module Coverage is Layer-Skewed:** The Runtime layer has the highest focused-experiment coverage (12 of 14 Runtime modules exercised by E1–E9). The User and Knowledge layers have lower focused coverage (3 of 5 and 2 of 6 respectively). This is acceptable because these layers are primarily exercised through E8 (Event Flow) and E10 (Offline Integration), which span all layers.

### 6.3 Validation Completeness by Component

| Component | Experiments | Validation Approach |
|-----------|------------|-------------------|
| IPC Transport | E1, E2, E8 | Round-trip latency, message integrity, concurrent streams |
| State Repository | E2, E8 | CRUD, concurrent access, transition validation |
| Scheduler | E3 | Task ordering, pause/resume, priority inversion |
| Execution Engine | E3, E8 | Deterministic execution, error propagation |
| Checkpoint Manager | E4 | Snapshot consistency, serialization round-trip |
| Visualization Manager | E5, E8 | Spec rendering, real-time update |
| Capability Model | E6 | Discovery, arena allocation |
| Memory Manager | E7, E3 | Allocation patterns, fragmentation resistance |
| Event Bus | E1, E8, E9 | Message ordering, delivery guarantees |
| Plugin Runtime | E9 | WASM instantiation, capability registration |
| Knowledge Engine | E9, E10 | Rule evaluation, inference pipeline |
| Full System | E10 | End-to-end offline operation |

---

## 7. Gap Analysis

### 7.1 What IS Validated

The ten experiments together validate:

- **IPC Correctness:** Message integrity, delivery semantics, timeout handling, concurrent stream management.
- **State Management Integrity:** Atomic transitions, concurrent access safety, serialization round-trips.
- **Scheduler Determinism:** Task ordering guarantees, pause/resume correctness, priority semantics.
- **Checkpoint Consistency:** Snapshot atomicity, cross-component state capture, serialization completeness.
- **Visualization Rendering:** Vega-Lite spec parsing, reactive update propagation, cross-platform rendering.
- **Capability Discovery:** Hardware enumeration, arena-based capability registration, trait-based capability dispatch.
- **Memory Isolation:** Arena allocator correctness, allocation pattern validation, fragmentation resistance.
- **End-to-End Event Flow:** Bidirectional event propagation, frontend-to-runtime IPC, runtime-to-frontend state push.
- **Plugin Lifecycle:** WASM instantiation, capability sandboxing, host function binding, memory isolation.
- **Offline Operation:** Full-system startup without network dependency, local state persistence, packaged application execution.

### 7.2 What is NOT Validated

The following areas are explicitly **not validated** by the current experiment set:

1. **Long-Running Execution Stability (Duration Risk):** The longest experiment runs for approximately 30 seconds. The system has not been validated under sustained load for hours or days. This requires a soak/stress test environment that is planned for the validation phase, not the PoA phase.

2. **Multi-Session Workspace Persistence (User Layer Risk):** Experiments validate single-session state persistence (E2, E4) but do not validate that a user can close the application, reopen it days later, and resume exactly where they left off. This depends on full User Layer assembly (M29 User Preferences, M28 Viz Workspace persistence) which requires the complete frontend.

3. **Report Generation Accuracy (Knowledge Layer Risk):** The Knowledge Engine (M10) and Rule Evaluator (M11) are exercised for plugin loading (E9) but not for multi-step report generation workflows. Accurate report generation requires full M12 Inference Runner + M13 Model Registry integration.

4. **UI Accessibility Compliance (User Layer Risk):** No experiment validates accessibility (WCAG compliance, keyboard navigation, screen reader support). This is a frontend quality concern that will be addressed through dedicated accessibility audits.

5. **Build System Performance (Process Risk):** Build times, incremental compilation, and feature-flag combinations are not validated by experiments. This is tracked as a developer experience concern, not an architecture concern.

6. **Cross-Platform GUI Behaviour (Platform Risk):** While E5 validates cross-platform Vega-Lite rendering, it does not validate Tauri window management, system tray integration, or native dialog behaviour across platforms. These depend on full Tauri integration testing.

7. **Concurrent User Scenarios (Multi-Instance Risk):** All experiments assume a single user instance. Multiple concurrent ALR instances sharing a state repository or IPC namespace are not tested.

8. **Security Boundaries (Threat Model Risk):** No experiment validates authentication (M27), authorization, or sandbox escape resistance. Security validation is a separate workstream.

### 7.3 Gap Closure Plan

| Gap | Severity | Closure Approach | Target Phase |
|-----|----------|-----------------|-------------|
| Long-running stability | High | Soak test harness with 8-hour runs | Validation |
| Multi-session persistence | Medium | Extend E10 with session resume scenario | Validation |
| Report generation | Medium | Integration test with full knowledge pipeline | Implementation |
| UI accessibility | Low | Dedicated accessibility audit track | Implementation |
| Build performance | Low | CI benchmark tracking | Continuous |
| Cross-platform GUI | Medium | Tauri integration test suite | Validation |
| Concurrent users | Low | Multi-instance experiment (E11 candidate) | Future |
| Security boundaries | High | Penetration testing workstream | Validation |

---

## 8. Architecture Traceability

This section demonstrates how the Experiment Matrix traces from the highest-level architectural vision down to specific validation outcomes.

### 8.1 Traceability Chain

```
Vision Statement
    ↓
Philosophy / Design Tenets
    ↓
Architecture Overview (ARCHITECTURE.md)
    ↓
Runtime Specification (RUNTIME_INVARIANTS.md)
    ↓
Module Design Specifications (MDS docs)
    ↓
Technology Decisions (TDR docs)
    ↓
Risk Assessment (RISK_EXECUTION_PLAN.md)
    ↓
Experiment Matrix (this document)
    ↓
Experiment Implementations (E1–E10)
    ↓
Validation Reports
```

### 8.2 How Each Layer Feeds the Matrix

1. **Vision → Philosophy:** The ALR vision ("Autonomous data learning on the desktop") constrains the design to offline-first, privacy-preserving, single-user architecture. This determines which experiments are needed (E10 Offline) and which are not (multi-user, cloud-dependent scenarios).

2. **Philosophy → Architecture:** The philosophy of "progressive disclosure of capability" drives the layering (Hardware → Runtime → Knowledge → User). The matrix validates that each layer's experiments exercise the correct layer boundaries.

3. **Architecture → Runtime Invariants:** The architecture document defines the structural properties that the system must guarantee. These are formalized as runtime invariants in RUNTIME_INVARIANTS.md. The matrix verifies that each invariant has a corresponding experiment.

4. **Runtime → Module Specifications:** Each runtime component is decomposed into modules in the MDS. The matrix verifies that each module is exercised by at least one experiment, and that module boundaries (interfaces, data flow) are respected.

5. **Modules → Technology Decisions:** Module implementations depend on technology choices (Rust, Tauri, SQLite, etc.). The matrix verifies that each TDR is exercised in a realistic implementation context.

6. **Technology → Risk Assessment:** Technology choices introduce risks (Rust learning curve, Tauri version churn, etc.). The matrix verifies that each risk is either directly probed or has a defined mitigation path.

7. **Risk → Experiment Matrix:** The experiment matrix is the validation plan. It ensures that for every risk with a "probe" mitigation, there is an experiment that generates pass/fail evidence.

8. **Experiment Matrix → Experiments:** Each row in the matrix corresponds to a concrete experiment implementation with defined success criteria, pass/fail thresholds, and evidence artifacts.

9. **Experiments → Validation Reports:** The outputs of experiments produce validation reports that feed back into the architecture review process. A failing experiment may trigger a TDR reconsideration, a risk reassessment, or a module redesign.

### 8.3 Bidirectional Traceability

The matrix supports bidirectional navigation:

- **Forward trace (Vision → Validation):** "Which experiment validates TDR-7 (SQLite)?" → E2 and E4. "Which risk does E3 address?" → R2 and R5. "Which invariant does E8 cover?" → INV-CM and INV-DT.

- **Backward trace (Validation → Vision):** "If E1 fails, which TDRs are impacted?" → TDR-1, TDR-5, TDR-8. "If INV-ST is violated, which experiment should catch it?" → E2. "If the plugin system grows beyond MVP, which experiment constrains it?" → E9.

### 8.4 Traceability Artifacts

| Artifact | Location | Relationship |
|----------|----------|-------------|
| VISION.md | `docs/architecture/` | Top-level constraints |
| PHILOSOPHY.md | `docs/architecture/` | Design tenets |
| ARCHITECTURE.md | `docs/architecture/` | Structural decomposition |
| RUNTIME_INVARIANTS.md | `docs/architecture/` | Formal invariant definitions |
| MDS-* files | `docs/design/` | Module specifications |
| TDR-*.md | `docs/decisions/` | Technology decisions |
| RISK_EXECUTION_PLAN.md | `docs/planning/` | Risk register |
| EXPERIMENT_MATRIX.md | `./` | This document |
| experiments/ | `experiments/` | Experiment implementations |
| VALIDATION_REPORT.md | `docs/reports/` | Validation outcomes |

### 8.5 Change Impact

Any change to an upstream artifact must be reflected in the experiment matrix:

- **New TDR:** Add column to Experiments × TDR Matrix. Assign existing or new experiment to validate it.
- **New Risk:** Add column to Experiments × Risks Matrix. Assign existing or new experiment to probe it.
- **New Invariant:** Add column to Experiments × Invariants Matrix. Assign existing or new experiment to validate it.
- **New Module:** Add row to Experiments × Modules table. Ensure at least one experiment exercises it.
- **Experiment Removal:** Remove row from all matrices. Verify that no TDR, risk, invariant, or module loses all coverage.

---

## 9. Appendices

### Appendix A: Experiment Summary

| ID | Name | Scope | Duration | Success Criteria |
|----|------|-------|----------|-----------------|
| E1 | IPC Transport | Rust ↔ Rust IPC with Arrow data | 15 min | <1ms latency, zero data corruption, 10k messages |
| E2 | State Repository | SQLite-backed state CRUD | 20 min | Atomic transitions, <5ms read, <20ms write |
| E3 | Scheduler & Execution | Task scheduling and execution | 25 min | Deterministic ordering, pause/resume within 50ms |
| E4 | Checkpoint Manager | State snapshot and restore | 20 min | Consistent snapshot, <100ms capture, full restore |
| E5 | Visualization | Vega-Lite rendering in Tauri | 20 min | 30fps refresh, correct spec rendering, cross-platform |
| E6 | Capability Model | Hardware capability discovery | 15 min | Complete enumeration, correct arena allocation |
| E7 | Memory Manager | Arena allocation patterns | 20 min | Zero leaks under stress, fragmentation <5% |
| E8 | Event Flow | End-to-end event propagation | 25 min | Bidirectional flow, <50ms round-trip, no message loss |
| E9 | Plugin | WASM plugin lifecyle | 20 min | Instantiation, capability registration, sandbox isolation |
| E10 | Offline | Full-system offline operation | 30 min | Complete startup, state persistence, packaged execution |

### Appendix B: Acronyms

| Acronym | Expansion |
|---------|-----------|
| ALR | Autonomous Learning Runtime |
| IPC | Inter-Process Communication |
| MDS | Module Design Specification |
| MVP | Minimum Viable Product |
| PoA | Proof of Architecture |
| TDR | Technology Decision Record |
| WASM | WebAssembly |
| WCAG | Web Content Accessibility Guidelines |

### Appendix C: Document Maintenance

| Event | Action | Owner |
|-------|--------|-------|
| New TDR approved | Add column, assign experiment | Architecture Team |
| New risk identified | Add column, assign experiment or mitigation | Risk Manager |
| New invariant defined | Add column, assign experiment | Architecture Team |
| New module specified | Add row, assign experiment | Module Owner |
| Experiment removed | Remove row, rebalance coverage | Validation Lead |
| Upstream doc changes | Review and update matrices | Document Owner |
| Architecture review gate | Full matrix audit | Architecture Board |

---

*End of EXPERIMENT_MATRIX.md*
