# IMPLEMENTATION_SEQUENCE.md — Autonomous Learning Runtime (ALR)

> **Document purpose:** Define the EXACT implementation order for the Autonomous Learning Runtime (ALR). This is the master sequencing document that translates frozen architecture into an executable build plan across 32 modules, 4 layers, 3 languages, and 12 TDR decisions. This document contains NO code, NO implementation instructions, and NO architecture changes.
>
> **Status:** Final — Sequencing Reference
> **Architecture status:** FROZEN (2026-07-05)
> **Total modules:** 32 (Hardware: 7, Knowledge: 7, Runtime: 10, User: 8)
> **Languages:** Rust (Runtime + Hardware), Python (Knowledge), TypeScript (User)
> **Technologies:** Tauri v2, SolidJS, Polars, scikit-learn, SQLite, Arrow IPC, ZeroMQ

---

## 1. Purpose

### 1.1 Why Precise Sequencing Is Critical

The Autonomous Learning Runtime (ALR) is a multi-language, multi-layer system with hard cross-layer dependencies. Sequencing errors — building a module before its dependencies exist — produce integration cascades where one missing interface blocks multiple downstream modules. In a single-language, single-process system, sequencing is relaxed because all modules share memory and can be linked in any order. In the ALR, sequencing is a hard constraint:

**Cross-language boundaries.** Rust modules compile to native binaries; Python modules run in a separate interpreter; TypeScript modules execute inside a Tauri WebView. These three runtimes communicate through Arrow IPC (Rust ↔ Python) and Tauri invoke/events (Rust ↔ TypeScript). The IPC bridges must exist before cross-language module integration can be tested. Building a Python Knowledge module before the Arrow IPC bridge is defined produces a module that cannot exchange data with the runtime — it must be retrofitted, costing rework.

**Multi-layer state ownership.** The State Repository (M22) in the Runtime Layer is the single source of truth for all 26 state categories. Every module in every layer reads from or writes to the State Repository. If the State Repository does not exist when a hardware monitor or knowledge module is built, that module must be built against a stub, then re-integrated when the real repository appears. Stub-based development introduces interface drift and integration risk.

**12 TDR decisions must be adopted in order.** Each TDR specifies a technology that depends on earlier TDRs. TDR-2 (Tauri v2) depends on TDR-1 (Rust + TypeScript). TDR-6 (scikit-learn) depends on TDR-5 (Polars + PyArrow). Adopting technologies in the wrong order forces rework: if the Desktop Shell (Phase 3) is built before the Knowledge Engine (Phase 2), the UI has no data to display and no runtime events to consume.

**Integration is the dominant cost.** Research on multi-language systems shows that integration consumes 40–60% of total development time. Precise sequencing minimises integration surface by ensuring that when two modules are connected for the first time, both are stable and their interfaces are tested. Each phase in this document ends with an integration gate that validates cross-module contracts before the next phase begins.

### 1.2 What This Document Provides

- A **phase-by-phase build order** with module IDs, technologies, dependencies, critical paths, parallel opportunities, integration points, and rollback strategies
- **Dependency reasoning** that explains why Phase 1 precedes Phase 2, why Phase 2 precedes Phase 3, and why Phase 4 is last
- A **critical path analysis** that identifies the longest dependency chain through the entire project
- **Parallel tracks** that identify work that can proceed concurrently to compress the schedule
- **Rollback strategies** per phase so that a failing phase can be reversed without destabilising completed work
- **Architecture traceability** from Vision → Philosophy → Architecture → Runtime → Modules → Technology → Implementation

---

## 2. Implementation Phases

### 2.1 Phase 0: Foundation (Weeks 1–2)

#### Goal
Establish the development environment, build pipeline, monorepo structure, and CI infrastructure so that every subsequent phase can produce and test code immediately. Phase 0 delivers zero application functionality — it delivers the factory in which all modules will be built.

#### Modules Implemented
**None.** Phase 0 implements no ALR modules. It establishes the build infrastructure for all 32 modules. However, the following module scaffolding (directory structure, crate templates, build configuration) is created:

| Scaffolding | Layer | Purpose |
|---|---|---|
| `packages/rust-core/` | All (Rust) | Cargo workspace with crate stubs for all 17 Rust modules (M01–M07, M15–M24) |
| `packages/python-engine/` | Knowledge | uv-managed Python project with package stubs for all 7 Knowledge modules (M08–M14) |
| `packages/desktop-shell/` | User | pnpm workspace with Tauri v2 scaffold and SolidJS template for all 8 User modules (M25–M32) |
| `packages/rust-core/arrow-bridge/` | Cross-layer | IPC bridge crate (interface definitions only, no implementation) |
| CI pipeline | All | GitHub Actions workflow for lint, build, test across all three languages |

#### Technologies Adopted

| Technology | TDR | Role in This Phase |
|---|---|---|
| Rust toolchain (rustup, cargo, rust-analyzer, Nightly) | TDR-1 | Language runtime for all Rust modules |
| Python 3.12+ via uv | TDR-1 | Language runtime for all Python modules |
| Node.js ≥20 LTS + pnpm ≥9 | TDR-1 | Language runtime for TypeScript modules |
| Turborepo | TDR-11 | Monorepo build orchestration across languages |
| Git + GitHub | — | Version control and CI/CD |

#### Dependencies
- TDR-1 (Programming Languages) and TDR-11 (Build System) are ratified and frozen
- All team members have baseline tooling installed per the developer environment guide
- GitHub repository exists with admin access

#### Critical Path
```
rustup install → cargo build hello-world → turborepo scaffold → 
pnpm install → uv venv create → turbo run build (all languages) → 
CI pipeline validation → Phase 0 exit gate
```

**Estimated duration:** 5 working days (compressed); 10 working days (with toolchain troubleshooting).

#### Parallel Opportunities
| Track | Activity | Duration | Notes |
|---|---|---|---|
| Track A | Rust toolchain + Cargo workspace | Days 1–3 | Nightly Rust for Tauri v2 compatibility |
| Track B | Python toolchain + uv workspace | Days 1–2 | Independent of Rust setup |
| Track C | Node.js/pnpm + Turborepo config | Days 1–2 | Can proceed alongside Track A |
| Track D | CI pipeline definition | Days 2–5 | Requires all three toolchains verified first |

Tracks A, B, and C can run concurrently on Day 1. Track D begins after at least two toolchains are verified.

#### Integration Points
- **None within ALR modules** (no modules exist yet)
- **External:** CI pipeline integrates with GitHub for status checks and PR gating

#### Rollback Strategy
| Trigger | Rollback To | Preserved | Recovery |
|---|---|---|---|
| Toolchain incompatibility on a target OS | Drop target OS from CI matrix | Monorepo structure, other OS configs | Add OS back when toolchain resolves |
| Turborepo build failure | Revert to Turborepo starter template | Git history, CI config | Fix pipeline config and re-verify |
| Failed CI pipeline | Revert last CI config change | All toolchain installations | Debug pipeline step by step |

---

### 2.2 Phase 1: Core Runtime (Weeks 3–8)

#### Goal
Build the deterministic runtime core — the state machine, state repository, event bus, scheduler, execution engine, and checkpoint manager that form the heart of the ALR. By the end of this phase, the runtime can load a task plan, execute it step-by-step, persist checkpoints, and recover state. Hardware monitors (CPU, memory, storage) provide the baseline environmental awareness that downstream phases depend on.

#### Modules Implemented

| ID | Module Name | Layer | Language | Priority | Complexity |
|---|---|---|---|---|---|
| M22 | State Repository | Runtime | Rust | HIGH | COMPLEX |
| M23 | Event Bus | Runtime | Rust | HIGH | COMPLEX |
| M15 | Runtime Kernel | Runtime | Rust | HIGH | COMPLEX |
| M16 | Scheduler | Runtime | Rust | HIGH | COMPLEX |
| M17 | Execution Engine | Runtime | Rust | HIGH | COMPLEX |
| M19 | Checkpoint Manager | Runtime | Rust | HIGH | COMPLEX |
| M02 | CPU Monitor | Hardware | Rust | HIGH | SIMPLE |
| M03 | Memory Monitor | Hardware | Rust | HIGH | SIMPLE |
| M05 | Storage Monitor | Hardware | Rust | HIGH | SIMPLE |
| M07 | Hardware Profiler | Hardware | Rust | HIGH | MODERATE |
| M01 | Capability Model | Hardware | Rust | HIGH | MODERATE |

**Total: 11 modules** (6 Runtime, 5 Hardware)

#### Technologies Adopted

| Technology | TDR | Role in This Phase |
|---|---|---|
| Rust | TDR-1 | Sole implementation language for Runtime + Hardware modules |
| SQLite via `rusqlite` | TDR-7 | Workspace metadata storage, checkpoint index, session journal |
| ZeroMQ via `zmq` crate | TDR-8 | Event Bus backbone — pub/sub and push/pull sockets |
| Rust `std::sync::mpsc` | TDR-8 | In-process communication within Runtime Kernel |
| `cargo test` + `proptest` | TDR-10 | Unit testing and property-based state machine verification |

#### Dependencies
- **Phase 0 complete** — monorepo builds Rust hello-world, CI pipeline validates on push
- TDR-7 (Storage), TDR-8 (Communication), TDR-10 (Testing Strategy) ratified
- Rust crate templates exist for all 11 modules (scaffolded in Phase 0)

#### Critical Path
```
M22 (State Repository / SQLite schema) → 
  M23 (Event Bus / ZeroMQ sockets) → 
    M15 (Runtime Kernel / OEDEO loop) → 
      M16 (Scheduler / step dispatch) → 
        M17 (Execution Engine / state machine) → 
          M19 (Checkpoint Manager / persistence) →
            Integration test: Scheduler → EE → Checkpointer full pipeline →
              Phase 1 exit gate
```

**Estimated duration:** 4 weeks (critical path); 6 weeks with buffer.

The critical path runs through the six Runtime modules in dependency order. Hardware monitors (M02, M03, M05, M07, M01) are off the critical path because they have no dependencies on Runtime modules and can be built concurrently.

#### Parallel Opportunities

| Track | Modules | Duration | Prerequisites |
|---|---|---|---|
| **Track A (Critical Path)** | M22 → M23 → M15 → M16 → M17 → M19 | Weeks 3–8 | Must be sequential |
| **Track B (Hardware Monitors)** | M02 CPU Monitor, M03 Memory Monitor, M05 Storage Monitor | Weeks 3–4 | Rust crate templates only |
| **Track C (Hardware Profiler)** | M07 Hardware Profiler, M01 Capability Model | Weeks 3–5 | Requires M02, M03, M05 complete |
| **Track D (Testing Infra)** | proptest strategies, integration test harness | Weeks 3–4 | State machine spec (M15) |
| **Track E (Documentation)** | Crate-level docs, module API references | Weeks 3–8 | Ongoing |

Tracks B and C are fully independent of Track A. Track D begins when the state machine specification is stable (Week 3–4).

#### Integration Points
| Integration | Source Module | Target Module | Interface |
|---|---|---|---|
| State → Events | M22 State Repository | M23 Event Bus | State change notification via Event Bus |
| Kernel → Scheduler | M15 Runtime Kernel | M16 Scheduler | OEDEO loop dispatches ready tasks |
| Scheduler → EE | M16 Scheduler | M17 Execution Engine | Task plan submitted for execution |
| EE → Checkpointer | M17 Execution Engine | M19 Checkpoint Manager | State snapshot after each step |
| Checkpointer → Repository | M19 Checkpoint Manager | M22 State Repository | Checkpoint blob persistence |
| Hardware → Capability | M02–M07 (all monitors) | M01 Capability Model | Metric aggregation → capability estimation |
| Capability → Kernel | M01 Capability Model | M15 Runtime Kernel | Resource budget constraints on execution |

All integrations are in-process Rust (same process, same address space), communicating through direct function calls or `std::sync::mpsc` channels. No IPC is required within Phase 1.

#### Rollback Strategy
| Trigger | Rollback To | Preserved | Recovery Path |
|---|---|---|---|
| State machine fails property tests (>10k sequences with illegal transitions) | M15 state machine spec (revert to design) | M22, M23 (stable infrastructure) | Fix transition table, re-run proptest |
| ZeroMQ delivery fails at-most-once guarantee | Fall back to Rust `std::sync::mpsc` channels for Event Bus | All other modules | Replace ZMQ with channels, re-test |
| SQLite checkpoint corruption under load | M22 schema v1 (simpler schema) | All other modules | Add WAL mode, re-benchmark |
| Scheduler → EE pipeline fails end-to-end | M16/M17 individual crate tests | M22, M23, M15 | Debug pipeline step isolation |

**Full phase rollback** (worst case): Revert all crate directories to Phase 0 scaffold state, preserving working toolchain and CI. Recovery rebuilds each crate with corrected interfaces.

---

### 2.3 Phase 2: Knowledge Engine (Weeks 9–16)

#### Goal
Build the ML-based reasoning pipeline that makes ALR intelligent — dataset profiling, rule evaluation, strategy scoring and ranking, explanation generation, and pipeline planning. This phase introduces Python as a first-class runtime language and establishes the Rust ↔ Python Arrow IPC bridge. By the end of this phase, the system can ingest a dataset, profile it, recommend a ranked set of strategies with explanations, and decompose a selected strategy into an executable pipeline plan.

#### Modules Implemented

| ID | Module Name | Layer | Language | Priority | Complexity |
|---|---|---|---|---|---|
| M08 | Dataset Discovery | Knowledge | Python | HIGH | SIMPLE |
| M09 | Dataset Profiler | Knowledge | Python | HIGH | COMPLEX |
| M10 | Knowledge Engine | Knowledge | Python | HIGH | COMPLEX |
| M11 | Rule Evaluator | Knowledge | Python | HIGH | MODERATE |
| M12 | Recommendation Engine | Knowledge | Python | HIGH | COMPLEX |
| M13 | Explanation Generator | Knowledge | Python | HIGH | MODERATE |
| M14 | Pipeline Planner | Knowledge | Python | HIGH | MODERATE |
| M18 | Memory Manager | Runtime | Rust | HIGH | MODERATE |
| M20 | Recovery Manager | Runtime | Rust | HIGH | COMPLEX |
| M24 | Runtime Workspace Manager | Runtime | Rust | HIGH | MODERATE |

**Total: 10 modules** (7 Knowledge, 3 Runtime)

#### Technologies Adopted

| Technology | TDR | Role in This Phase |
|---|---|---|
| Python | TDR-1 | Implementation language for all Knowledge modules |
| Polars + PyArrow | TDR-5 | Dataset profiling — column types, null ratios, distributions, correlations |
| scikit-learn | TDR-6 | Algorithm taxonomy feature vectors, strategy knowledge base |
| Arrow IPC | TDR-8 | Rust ↔ Python zero-copy data exchange |
| DuckDB | TDR-5 | SQL-based ad-hoc queries over workspace metadata |
| pytest + hypothesis | TDR-10 | Python testing and property-based rule evaluation |
| Rust `libpolars` | TDR-5 | Rust-side Polars bindings for Arrow IPC bridge |

#### Dependencies
- **Phase 1 complete** — State Repository (M22), Event Bus (M23), and Runtime Kernel (M15) are operational and expose IPC endpoints
- TDR-5 (Data Processing) and TDR-6 (Machine Learning) ratified
- Arrow IPC crate scaffold exists (from Phase 0)
- Python workspace (`packages/python-engine/`) is buildable (from Phase 0)

#### Critical Path
```
Arrow IPC bridge (Rust crate + PyArrow bindings) →
  M08 Dataset Discovery (Polars file reader) →
    M09 Dataset Profiler (column stats, distributions) →
      M11 Rule Evaluator (profile → activated rules) →
        M10 Knowledge Engine (orchestration) →
          M12 Recommendation Engine (scoring → ranking) →
            M13 Explanation Generator (templates → explanations) →
              M14 Pipeline Planner (strategy → step plan) →
                M18 Memory Manager (resource budget enforcement) →
                  M20 Recovery Manager (failure handling) →
                    M24 Runtime Workspace Manager (phase coordination) →
                      End-to-end integration: Profile → Rule → Recommend → Explain → Plan →
                        Phase 2 exit gate
```

**Estimated duration:** 6 weeks (critical path); 8 weeks with buffer.

The critical path runs through all seven Knowledge modules sequentially (each depends on the previous), then through the three Runtime modules that integrate with the Knowledge pipeline.

#### Parallel Opportunities

| Track | Modules | Duration | Prerequisites |
|---|---|---|---|
| **Track A (Critical Path)** | Arrow IPC → M08 → M09 → M11 → M10 → M12 → M13 → M14 | Weeks 9–16 | Sequential |
| **Track B (Runtime Resilience)** | M18 Memory Manager, M20 Recovery Manager | Weeks 9–12 | Phase 1 core runtime |
| **Track C (Workspace Management)** | M24 Runtime Workspace Manager | Weeks 11–14 | M15, M22, M23 stable |
| **Track D (DuckDB Integration)** | Embedded query engine for workspace metadata | Weeks 12–14 | M08, M09 available |
| **Track E (Test Suite Expansion)** | Python hypothesis strategies, integration test scenarios | Weeks 9–16 | Ongoing parallel work |

Tracks B and C are independent of the Knowledge critical path and can proceed as soon as Phase 1 modules are stable. Track D depends on Dataset Discovery (M08) being functional.

#### Integration Points

| Integration | Source Module | Target Module | Interface |
|---|---|---|---|
| Dataset Metadata → Profile | M08 Dataset Discovery | M09 Dataset Profiler | Polars DataFrame (in-process Python) |
| Profile → Rules | M09 Dataset Profiler | M11 Rule Evaluator | Profile dictionary (Python) |
| Rules + Profile → Recommendations | M11 Rule Evaluator | M12 Recommendation Engine | Activated rule set (Python) |
| Recommendations → Explanations | M12 Recommendation Engine | M13 Explanation Generator | Ranked strategy list (Python) |
| Strategy → Pipeline | M13/M12 | M14 Pipeline Planner | Selected strategy object (Python) |
| Rust ↔ Python IPC | Arrow IPC bridge (Rust) | M10 Knowledge Engine (Python) | Arrow tables via IPC channel |
| Knowledge → Runtime | M12 Recommendation Engine | M22 State Repository (via Arrow IPC) | Recommendations stored as checkpoint data |
| Runtime → Knowledge | M22 State Repository | M09 Dataset Profiler (via Arrow IPC) | Dataset bytes streamed for profiling |
| Memory Budget → Execution | M18 Memory Manager | M17 Execution Engine | Resource contract (Rust) |
| Failure → Recovery | M20 Recovery Manager | M17 Execution Engine | Recovery plan (Rust) |

The most critical integration is the **Arrow IPC bridge** — the first cross-language boundary in the system. This bridge is built and tested in isolation before any Python module depends on it.

#### Rollback Strategy

| Trigger | Rollback To | Preserved | Recovery Path |
|---|---|---|---|
| Arrow IPC schema mismatch (Rust vs Python) | Arrow IPC crate v1 schema (simpler schema) | All Python modules (adaptable) | Version schemas, add validation tests on both sides |
| Polars ↔ scikit-learn type coercion failures | M09 profiler output using standardised Arrow schema | All other modules | Add type mapping layer at Knowledge Engine boundary |
| Knowledge Engine latency >5s for 1M-row dataset | Profile caching enabled; scikit-learn step replaced with precomputed lookups | All modules | Benchmark hot paths; move critical computation to Rust |
| Recommendation quality below threshold | Rule set reduced to core rules (fewer edge cases) | All other modules | Expand rule set iteratively with validation tests |
| DuckDB integration unstable | Revert to direct Polars queries | All other modules | Debug DuckDB schema mapping |

**Full phase rollback:** Revert all Python modules to crate stubs, revert Rust modules (M18, M20, M24) to Phase 1 baseline. Preserve Arrow IPC bridge for future retry.

---

### 2.4 Phase 3: Desktop Shell (Weeks 17–24)

#### Goal
Build the user-facing desktop application — the Tauri v2 window, SolidJS reactive UI, Observable Plot visualisations, and all 8 User module views. This is where the ALR becomes visible and interactive. By the end of this phase, a user can launch the application, define a goal, browse dataset profiles, select a recommended strategy, watch execution through living charts, inspect explanations, and export a session report — all fully offline.

#### Modules Implemented

| ID | Module Name | Layer | Language | Priority | Complexity |
|---|---|---|---|---|---|
| M21 | Visualization Manager | Runtime | Rust | MEDIUM | COMPLEX |
| M26 | Explorer | User | TypeScript | HIGH | MODERATE |
| M25 | User Workspace | User | TypeScript | HIGH | MODERATE |
| M31 | Session Manager | User | TypeScript | HIGH | MODERATE |
| M27 | Learning Workspace | User | TypeScript | MEDIUM | MODERATE |
| M28 | Visualization Workspace | User | TypeScript | MEDIUM | MODERATE |
| M29 | Explanation Workspace | User | TypeScript | MEDIUM | MODERATE |
| M30 | Report Generator | User | TypeScript | LOW | SIMPLE |
| M32 | Preference Manager | User | TypeScript | LOW | SIMPLE |

**Total: 9 modules** (1 Runtime, 8 User)

#### Technologies Adopted

| Technology | TDR | Role in This Phase |
|---|---|---|
| Tauri v2+ | TDR-2 | Desktop window, system webview, OS integration, IPC bridge |
| SolidJS | TDR-3 | Reactive UI framework for all 8 User module views |
| Observable Plot + D3.js | TDR-4 | Living chart rendering (strategy comparison, execution traces, error trees) |
| TypeScript (vitest) | TDR-10 | Unit testing for SolidJS stores and components |
| Playwright | TDR-10 | End-to-end testing: UI interactions, Tauri command mocking |
| Tauri invoke/events | TDR-8 | Rust ↔ TypeScript bridge (JSON + binary payloads) |

#### Dependencies
- **Phase 1 complete** — Runtime is operational and exposes commands via Tauri IPC endpoints
- **Phase 2 complete** — Knowledge Engine produces recommendations and pipeline plans that the UI can display
- TDR-2 (Desktop Runtime), TDR-3 (Frontend Framework), TDR-4 (Visualization) ratified
- TypeScript workspace (`packages/desktop-shell/`) is buildable (from Phase 0)

#### Critical Path
```
Tauri v2 project scaffold → 
  SolidJS app shell (router + layout) →
    M26 Explorer (goal definition, dataset selection) →
      M25 User Workspace (workspace persistence) →
        M31 Session Manager (session lifecycle) →
          M28 Visualization Workspace (chart rendering) →
            M29 Explanation Workspace (explanation display) →
              M27 Learning Workspace (educational synthesis) →
                M30 Report Generator (export) →
                  M32 Preference Manager (settings) →
                    M21 Visualization Manager (Rust-side chart lifecycle) →
                      End-to-end: Launch → Define goal → Profile → Select → Execute → Reflect →
                        Phase 3 exit gate
```

**Estimated duration:** 6 weeks (critical path); 8 weeks with buffer.

The critical path runs through the User modules in an order that reflects user workflow dependency. M21 (Visualization Manager) is on the critical path because it provides the chart state management that the Visualization Workspace consumes.

#### Parallel Opportunities

| Track | Modules | Duration | Prerequisites |
|---|---|---|---|
| **Track A (Critical Path)** | Tauri scaffold → SolidJS shell → M26 → M25 → M31 → M28 → M29 → M27 → M30 → M32 | Weeks 17–24 | Sequential through user workflow |
| **Track B (Visualization Engine)** | M21 Visualization Manager (Rust) — chart lifecycle, data transforms, rendering budget | Weeks 17–19 | Phase 1 runtime, Observable Plot spec |
| **Track C (Explanation Rendering)** | M29 Explanation Workspace, explanation drill-down UI | Weeks 19–21 | M13 Explanation Generator (Phase 2) |
| **Track D (Report System)** | M30 Report Generator, export formats, session compilation | Weeks 20–22 | M31 Session Manager |
| **Track E (E2E Test Suite)** | Playwright test scenarios for all 6 primary views | Weeks 18–24 | Progressive (requires views to exist) |

Track B can start immediately (parallel with Track A). Tracks C–D merge into Track A as dependencies complete.

#### Integration Points

| Integration | Source Module | Target Module | Interface |
|---|---|---|---|
| Rust ↔ TypeScript (commands) | M15–M17, M19 (Runtime) | M26 Explorer, M25 User Workspace | Tauri `#[tauri::command]` → `invoke()` |
| Rust → TypeScript (events) | M15 Runtime Kernel, M23 Event Bus | M28 Visualization Workspace | Tauri event emitter → listener |
| Recommendation → Display | M12 Recommendation Engine (Python, via Arrow IPC) | M29 Explanation Workspace | Ranked strategies JSON → SolidJS store |
| Execution State → Charts | M17 Execution Engine → M21 Visualization Manager | M28 Visualization Workspace | Chart state snapshots via Tauri IPC |
| Checkpoint → Timeline | M19 Checkpoint Manager | M27 Learning Workspace | Checkpoint list JSON |
| Session → Persist | M31 Session Manager | M22 State Repository (via Tauri IPC) | Session metadata JSON |
| Preferences → Store | M32 Preference Manager | M22 State Repository | User preferences JSON |

All integrations between TypeScript and Rust go through the **Tauri IPC bridge**. Integrations between TypeScript and Python are indirect — data flows Python → Arrow IPC → Rust → Tauri IPC → TypeScript.

#### Rollback Strategy

| Trigger | Rollback To | Preserved | Recovery Path |
|---|---|---|---|
| Tauri v2 system webview incompatibility | Fallback to Tauri v1 or basic WebView window | SolidJS UI components, Rust backend | Debug per-OS webview issue; use `withGlobalTauri` |
| SolidJS + D3.js integration failures | Pure Observable Plot (no custom D3) | All SolidJS components | Isolate D3 to data computation only |
| Tauri IPC serialisation overhead >100ms | Stream large payloads via Arrow IPC (skip JSON) | All Rust/TypeScript modules | Add binary transfer for datasets |
| UI view missing or broken in e2e tests | Revert last component change | All other views | Fix component in isolation, re-test |
| Playwright test flakiness | Reduce test scope to core workflow only | All other tests | Stabilise selectors and async waits |

**Full phase rollback:** Revert `packages/desktop-shell/` to Tauri scaffold state. All Runtime (Phase 1) and Knowledge (Phase 2) modules remain intact and testable via CLI.

---

### 2.5 Phase 4: Integration & Polish (Weeks 25–36)

#### Goal
Complete the system with plugin extensibility, production packaging, cross-platform hardening, and full-system validation. This is the longest phase because it consolidates all earlier work, adds no-regret features (custom Rust ML, plugin systems), and readies the application for distribution. By the end of this phase, the ALR is packaged as platform-specific installers, extensible via Python and Rust plugins, and tested across all three target operating systems.

#### Modules Implemented

| ID | Module Name | Layer | Language | Priority | Complexity |
|---|---|---|---|---|---|
| M04 | GPU Abstraction | Hardware | Rust | MEDIUM | MODERATE |
| M06 | I/O Scheduler | Hardware | Rust | MEDIUM | MODERATE |
| — | Python Plugin System | Knowledge | Python | MEDIUM | MODERATE |
| — | Rust Plugin System | Runtime | Rust | MEDIUM | MODERATE |
| — | Rust ML Crate | Runtime | Rust | MEDIUM | COMPLEX |
| — | PyInstaller Bundle | Knowledge | Python | HIGH | MODERATE |
| — | Tauri Installers | User | Multi | HIGH | MODERATE |

**Total: 2 existing modules (enhanced) + 5 new subsystems**

#### Technologies Adopted

| Technology | TDR | Role in This Phase |
|---|---|---|
| Rust ML implementations | TDR-6 | Custom Rust algorithms (decision trees, k-means, linear regression) for performance-critical paths |
| Python script plugins | TDR-9 | Knowledge Layer plugin system — user Python scripts extend Rule Evaluator / Recommendation Engine |
| Rust shared libraries | TDR-9 | Runtime Layer plugin system — `.so`/`.dylib`/`.dll` loaded at runtime via `libloading` |
| PyInstaller | TDR-12 | Bundle Python Knowledge Engine into standalone executable |
| Tauri bundler | TDR-12 | Platform-specific installers: MSI (Windows), DMG (macOS), AppImage (Linux) |
| GitHub Releases | TDR-12 | Automated release pipeline with versioned assets |
| Full test suite | TDR-10 | Rust proptest + Python hypothesis + TypeScript vitest + Playwright e2e + integration tests |

#### Dependencies
- **Phases 1–3 complete** — Runtime, Knowledge Engine, and Desktop Shell operate as an integrated system
- TDR-9 (Plugin System) and TDR-12 (Packaging) ratified
- All 32 modules are implemented and individually tested

#### Critical Path
```
M04 GPU Abstraction (hardware GPU discovery) →
  M06 I/O Scheduler (disk I/O optimisation) →
    Rust Plugin System (trait definitions, dynamic loading) →
      Python Plugin System (entry points, sandboxing) →
        Rust ML Crate (algorithm implementations) →
          PyInstaller bundle (Python → standalone binary) →
            Tauri bundler (MSI + DMG + AppImage) →
              GitHub Releases workflow (automated publishing) →
                Full test suite (all platforms) →
                  Performance benchmarks →
                    User acceptance testing →
                      Phase 4 exit gate → RELEASE
```

**Estimated duration:** 10 weeks (critical path); 12 weeks with buffer.

Parallel work is abundant in this phase because the enhancements are largely independent of each other.

#### Parallel Opportunities

| Track | Activity | Duration | Prerequisites |
|---|---|---|---|
| **Track A (GPU + I/O)** | M04 GPU Abstraction, M06 I/O Scheduler | Weeks 25–27 | Phase 1 hardware layer |
| **Track B (Rust ML)** | Algorithm implementations (decision tree, k-means, regression) | Weeks 25–29 | Phase 1 runtime, Phase 2 Knowledge (for validation) |
| **Track C (Python Plugins)** | Plugin API design, sandbox, hot-reload | Weeks 25–30 | Phase 2 Knowledge Engine |
| **Track D (Rust Plugins)** | Trait definitions, dynamic loading, ABI | Weeks 25–30 | Phase 1 runtime |
| **Track E (Packaging)** | PyInstaller config, Tauri bundler config, GitHub Releases | Weeks 28–32 | All modules stable |
| **Track F (Testing + Benchmarks)** | Full test suite, performance benchmarks, cross-platform testing | Weeks 27–36 | All modules implemented |
| **Track G (Hardening)** | Security audit, error message review, accessibility | Weeks 30–36 | All modules stable |

#### Integration Points

| Integration | Source | Target | Interface |
|---|---|---|---|
| GPU capability → Capability Model | M04 GPU Abstraction | M01 Capability Model | Capability struct update |
| I/O scheduling → Checkpointer | M06 I/O Scheduler | M19 Checkpoint Manager | I/O priority queue |
| Rust plugin → Execution Engine | Rust Plugin (`.so`/`.dylib`/`.dll`) | M17 Execution Engine | Trait-based plugin interface |
| Python plugin → Rule Evaluator | Python Plugin (`.py` script) | M11 Rule Evaluator | `plugin_rules()` entry point |
| Rust ML → Scheduler | Rust ML Crate | M16 Scheduler | Native algorithm execution |
| PyInstaller → Arrow IPC | Python standalone binary | Rust Arrow IPC bridge | Same IPC protocol as Phase 2 |
| Installer → OS | Tauri bundler | Windows/macOS/Linux | MSI, DMG, AppImage |
| Release → Distribution | GitHub Releases | End users | Versioned assets + release notes |

#### Rollback Strategy

| Trigger | Rollback To | Preserved | Recovery Path |
|---|---|---|---|
| Plugin sandboxing vulnerability | Disable Python plugin hot-reload; require manual restart | Plugin API, Rust plugins | Add subprocess isolation with restricted FS |
| PyInstaller bundle >150 MB or fails to start | Fall back to `uv run` from source distribution | All Python modules | Debug bundle dependencies; reduce scope |
| Cross-platform installer failure on one OS | Release for working OSes only | All other OS configs | Debug single-OS issue in CI matrix |
| Rust ML correctness mismatch vs scikit-learn | Keep scikit-learn as reference; Rust ML as optional | All other Rust modules | Property-test Rust ML against scikit-learn outputs |
| Performance benchmarks below target | Defer optimisation to post-release (v1.1) | All features | Document known limitations; publish performance guide |

**Full phase rollback:** Revert plugin crates, ML crate, and packaging config. Release as v1.0 without plugins or custom ML — core ALR functionality is complete and functional. Plugin and ML enhancements ship as v1.1.

---

## 3. Dependency Reasoning

### 3.1 Why Phase 0 First

Phase 0 establishes the **build system and toolchain** — the factory in which all modules are built. Without a working multi-language monorepo, every subsequent phase would waste time on toolchain debugging. The 12 TDR decisions specify technologies (Rust, Python, TypeScript, Turborepo) that must coexist in a single build pipeline. Phase 0 proves this coexistence works before any application code is written.

**Risk prevented:** A developer in Phase 1 discovers that Rust Nightly (required for Tauri v2) breaks the Python workspace. Without Phase 0, this blocks both languages simultaneously. With Phase 0, the toolchain conflict is caught and resolved in Week 1–2, not Week 10.

### 3.2 Why Phase 1 Before Phase 2

The Runtime Layer (Rust) must exist before the Knowledge Layer (Python) can connect to it for three reasons:

1. **IPC bridge is Rust-hosted.** The Arrow IPC bridge (Rust ↔ Python) is a Rust crate that binds to the Python interpreter. The Rust side of the bridge must be built first because it defines the shared memory channel, schema contracts, and serialisation format that the Python side implements.

2. **State Repository is the data plane.** The Knowledge Engine writes recommendations to the State Repository and reads dataset metadata from it. The State Repository (M22) is a Phase 1 module. Without it, the Knowledge Engine has no persistence backend and no way to communicate results to the Runtime.

3. **Event Bus is the control plane.** The Knowledge Engine receives lifecycle notifications (e.g., "new dataset available for profiling") through the Event Bus. The Event Bus (M23) is a Phase 1 module. Without it, the Knowledge Engine cannot be triggered asynchronously.

**Sequence violation consequence:** Building Phase 2 before Phase 1 produces a Python Knowledge Engine that cannot exchange data with the runtime, cannot persist recommendations, and cannot receive lifecycle triggers. It would be an isolated, untestable island of functionality requiring full rework when Phase 1 completes.

### 3.3 Why Phase 1 Before Phase 3

The Desktop Shell (Tauri + SolidJS) is fundamentally a **visualisation and interaction layer** over the Runtime. Every Tauri command invoked from the frontend executes a Rust backend function. Without a working Runtime:

- Tauri `invoke('list_datasets')` has no data to return (no State Repository)
- Tauri `invoke('run_strategy')` has no execution engine to dispatch
- Tauri event `runtime:task-completed` is never emitted (no Scheduler → EE pipeline)
- The UI is a beautiful empty shell with no backend to connect to

**Sequence violation consequence:** Building Phase 3 before Phase 1 requires mocking every Tauri command and event. The mock layer becomes technical debt that must be replaced when Phase 1 modules arrive. The mock interface inevitably diverges from the real interface, causing integration failures.

### 3.4 Why Phase 2 Before Phase 3

The User Layer displays Knowledge Engine outputs — ranked strategies, explanations, dataset profiles. Without Phase 2:

- The Strategy Selection view (M29) has no recommendations to display
- The Profiling view (M28) has no profile data to render
- The Explanation Workspace (M29) has no explanation chains to show
- The entire user workflow (define goal → profile → recommend → execute → reflect) is broken at step 3

**Sequence violation consequence:** Building Phase 3 before Phase 2 produces a beautiful UI with no intelligent content. Every view would require placeholder data, and the recommendation display logic would be built against mock data that does not reflect real Knowledge Engine output. Replacing mocks with real data always reveals interface mismatches that require UI refactoring.

### 3.5 Why Phase 4 Last

Phase 4 depends on every module in every layer being implemented and stable:

- **Plugin system (TDR-9)** requires the Knowledge Engine API (Phase 2) and Runtime Execution API (Phase 1) to be frozen so that plugin interfaces have stable targets
- **Rust ML crate** requires the Execution Engine (Phase 1) to call it and the Knowledge Engine (Phase 2) to validate its output against scikit-learn baselines
- **PyInstaller bundling** requires all Python modules (Phase 2) to be complete and tested
- **Tauri bundler** requires the full Desktop Shell (Phase 3) to be stable
- **GitHub Releases** requires all platform-specific binaries to be producible

**Sequence violation consequence:** Starting Phase 4 before Phases 1–3 are complete creates a situation where packaging must be continuously updated as modules change. Every module change breaks the installer, wastes CI time, and erodes confidence in the release pipeline.

---

## 4. Critical Path Analysis

### 4.1 Definition

The critical path is the **longest dependency chain** through the entire project. Every activity on this chain is a predecessor of the next activity with zero slack. Any delay on any activity on the critical path delays the entire project by the same amount.

### 4.2 The Critical Path

```
Week 1:  Rust toolchain installation
Week 2:  Turborepo monorepo scaffold
Week 3:  M22 State Repository (SQLite schema, CRUD operations)
Week 4:  M23 Event Bus (ZeroMQ pub/sub sockets)
Week 5:  M15 Runtime Kernel (OEDEO coordination loop)
Week 6:  M16 Scheduler (step dispatch, dependency resolution)
Week 7:  M17 Execution Engine (state machine, task execution)
Week 8:  M19 Checkpoint Manager (state persist/restore)
         → Phase 1 exit gate (integration test: Scheduler → EE → Checkpointer)
Week 9:  Arrow IPC bridge (Rust side: shared memory channel)
Week 10: Arrow IPC bridge (Python side: PyArrow bindings, schema validation)
Week 11: M08 Dataset Discovery → M09 Dataset Profiler
Week 12: M11 Rule Evaluator → M10 Knowledge Engine orchestration
Week 13: M12 Recommendation Engine (scoring, ranking)
Week 14: M13 Explanation Generator → M14 Pipeline Planner
Week 15: End-to-end Knowledge integration test
Week 16: → Phase 2 exit gate
Week 17: Tauri v2 scaffold → SolidJS app shell
Week 18: M26 Explorer (goal definition, dataset selection)
Week 19: M25 User Workspace (persistence, metadata)
Week 20: M31 Session Manager (lifecycle, restore)
Week 21: M28 Visualization Workspace (chart rendering via Observable Plot)
Week 22: M29 Explanation Workspace (recommendation display, drill-down)
Week 23: M27 Learning Workspace (reflection, educational synthesis)
Week 24: End-to-end UI test → Phase 3 exit gate
Week 25: M04 GPU Abstraction → M06 I/O Scheduler
Week 26: Rust ML crate (algorithm implementations)
Week 27: Python Plugin System (API, sandbox, hot-reload)
Week 28: Rust Plugin System (trait ABI, dynamic loading)
Week 29: Plugin integration tests
Week 30: PyInstaller bundle (Python standalone binary)
Week 31: Tauri bundler (MSI, DMG, AppImage configuration)
Week 32: GitHub Releases workflow (automated publishing)
Week 33: Full cross-platform test suite
Week 34: Performance benchmarks and optimisation
Week 35: User acceptance testing
Week 36: → Phase 4 exit gate → v1.0 RELEASE
```

**Total critical path duration:** 36 weeks (assuming no delays).

### 4.3 Activities Off the Critical Path

The following activities have **positive slack** and can absorb limited delays without affecting the project end date:

| Activity | Slack (weeks) | Notes |
|---|---|---|
| Hardware monitors (M02, M03, M05) | 4 weeks | Can be built Weeks 3–4, slack until Week 8 |
| Hardware Profiler (M07) | 3 weeks | Depends on M02/M03/M05; slack until Week 8 |
| Capability Model (M01) | 3 weeks | Depends on M07; slack until Week 8 |
| Memory Manager (M18) | 5 weeks | Can be built Weeks 9–12; slack until Week 16 |
| Recovery Manager (M20) | 5 weeks | Can be built Weeks 9–12; slack until Week 16 |
| Runtime Workspace Manager (M24) | 4 weeks | Can be built Weeks 11–14; slack until Week 16 |
| M30 Report Generator | 6 weeks | Can be built Weeks 20–22; slack until Week 24 |
| M32 Preference Manager | 6 weeks | Can be built Weeks 20–22; slack until Week 24 |

### 4.4 Critical Path Risks

| Risk | Impact on Critical Path | Mitigation |
|---|---|---|
| Rust Nightly toolchain breaking change | Week 1–2 delay | Pin toolchain version; use stable where possible |
| SQLite schema design incomplete | Week 3–4 delay | Schema review in Phase 0; freeze schema before Phase 1 |
| ZeroMQ integration failure | Week 4–5 delay | Fallback to `std::sync::mpsc` channels (off critical path) |
| Arrow IPC schema mismatch | Week 9–10 delay | Formal schema contract with version negotiation |
| Knowledge Engine latency >5s | Week 13–14 delay | Profile caching; precomputed strategy scores |
| Tauri v2 breaking change | Week 17–18 delay | Pin Tauri version; track upstream changelog |
| Cross-platform test failure | Week 33–34 delay | CI matrix from Phase 0; fix per-OS issues early |

---

## 5. Parallel Tracks

### 5.1 Track A: Critical Path (Weeks 1–36)

This track executes the longest dependency chain through the entire project. It has zero slack and must be staffed with the most experienced engineers.

**Languages:** Rust → Rust → Rust → Python → Python → TypeScript → Multi

**Key milestones:**
- Week 8: Phase 1 complete (Core Runtime operational)
- Week 16: Phase 2 complete (Knowledge Engine operational)
- Week 24: Phase 3 complete (Desktop Shell operational)
- Week 36: Phase 4 complete (Production release)

### 5.2 Track B: Hardware Monitors (Weeks 3–8)

Hardware monitors are independent Rust modules that can be built alongside the Runtime Core. They have no dependencies on each other or on the Runtime modules.

**Modules:** M02 (CPU Monitor), M03 (Memory Monitor), M05 (Storage Monitor), M07 (Hardware Profiler), M01 (Capability Model)

**Staffing:** 1 Rust engineer (can be junior/mid-level)

**Integration point:** M01 Capability Model → M15 Runtime Kernel (provides resource budgets)

**Buffer:** 3–4 weeks slack before integration is required.

### 5.3 Track C: Testing Infrastructure (Weeks 1–36)

Testing infrastructure is built incrementally across all phases. It is never finished; it grows as modules are added.

**Phase 0 (Weeks 1–2):**
- CI pipeline scaffold (GitHub Actions)
- Basic lint + build validation for all three languages

**Phase 1 (Weeks 3–8):**
- `proptest` strategies for state machine verification
- Integration test harness for Scheduler → EE → Checkpointer pipeline
- Hardware monitor unit tests

**Phase 2 (Weeks 9–16):**
- `hypothesis` strategies for rule evaluation property tests
- Arrow IPC bridge integration tests
- End-to-end Knowledge pipeline test

**Phase 3 (Weeks 17–24):**
- `vitest` unit tests for SolidJS stores and components
- Playwright e2e tests for all 6 primary UI views
- Tauri IPC command mocking

**Phase 4 (Weeks 25–36):**
- Cross-platform test suite (Windows, macOS, Linux)
- Performance benchmarks
- Plugin integration tests
- Coverage targets (≥80% line coverage on production crates)

**Staffing:** 1 QA engineer (dedicated) + each module engineer writes their own tests

### 5.4 Track D: Plugin System & Advanced Features (Weeks 25–36)

This track starts after Phase 3 completes and runs alongside Phase 4. It is isolated from the critical path and can be deferred to a post-1.0 release if necessary.

**Sub-tracks:**
- Python plugin system (API design, hot-reload, sandbox)
- Rust plugin system (trait definitions, dynamic loading, ABI versioning)
- Rust ML crate (algorithm implementations validated against scikit-learn)

**Staffing:** 2 engineers (1 Rust, 1 Python)

**Risk:** If plugin system development reveals fundamental design issues, defer to v1.1. Core ALR functionality (Phases 1–3) is unaffected.

### 5.5 Track E: Documentation (Weeks 1–36)

Documentation is produced continuously, not in a dedicated phase.

| Week | Document | Source |
|---|---|---|
| 2 | Developer environment guide (DEVELOPER.md) | Phase 0 toolchain setup |
| 8 | Runtime API reference | Phase 1 crate docs |
| 16 | Knowledge Engine API reference | Phase 2 module docs |
| 24 | User guide, UI interaction reference | Phase 3 component docs |
| 36 | Plugin SDK documentation, release notes | Phase 4 deliverables |
| 36+ | ARCHITECTURE.md update, deployment guide | Post-release |

---

## 6. Rollback Strategy

### 6.1 Rollback Principles

1. **Module-level rollback** is preferred over phase-level rollback. Revert a single crate or package rather than an entire phase.
2. **Data preservation.** Never destroy user data (workspaces, checkpoints, preferences) during a rollback. User data is stored in SQLite and is schema-versioned.
3. **Interface preservation.** When rolling back a module, keep its interface (public API) stable so that dependents do not break. Only the implementation changes.
4. **Versioned rollbacks.** Use Git tags and crate versioning to identify rollback points. Every phase gate produces a Git tag (`v0.1.0` after Phase 1, `v0.2.0` after Phase 2, etc.).

### 6.2 Per-Phase Rollback Details

#### Phase 0 Rollback

| Dimension | Detail |
|---|---|
| **Trigger** | Toolchain cannot be made to work on a required OS after 5 days of effort; Turborepo build cannot be resolved |
| **Rollback scope** | Revert monorepo scaffold to initial git commit (empty repo with README) |
| **What is preserved** | Git history, CI config concept, developer environment guide draft |
| **Recovery** | Restart Phase 0 with simplified toolchain (drop problematic OS, use stable Rust instead of Nightly, reduce to single-language build) |

#### Phase 1 Rollback

| Dimension | Detail |
|---|---|
| **Trigger** | State machine fails property tests with illegal transitions after 3 fix attempts; Event Bus cannot guarantee at-most-once delivery; Scheduler → EE → Checkpointer pipeline fails end-to-end |
| **Trigger threshold** | 3 consecutive sprint failures on the same module |
| **Rollback scope** | Revert affected crate(s) to Phase 0 scaffold state. Minimum: revert the failing crate. Maximum: revert all Phase 1 crates. |
| **What is preserved** | Phase 0 toolchain and monorepo; all non-failing crates; test harness scaffolding; crate documentation |
| **Recovery path** | 1. Isolate the failing module specification 2. Review design document for errors 3. Reimplement with simpler approach 4. Verify against same exit criteria |

#### Phase 2 Rollback

| Dimension | Detail |
|---|---|
| **Trigger** | Arrow IPC schema mismatch cannot be resolved after 2 schema revisions; Knowledge Engine produces incorrect recommendations for benchmark datasets; Polars ↔ scikit-learn integration fails on production data shapes |
| **Trigger threshold** | 2 weeks of failed integration attempts |
| **Rollback scope** | Minimum: revert the Arrow IPC bridge to a JSON-serialisation fallback. Medium: revert all Python Knowledge modules to crate stubs. Maximum: revert all Phase 2 changes. |
| **What is preserved** | Phase 1 runtime (fully operational); Phase 0 toolchain; Arrow IPC crate (as reference); Python virtual environment |
| **Recovery path** | 1. Verify Phase 1 runtime still passes all tests 2. Reduce Knowledge Engine scope to a single-threaded Python process with JSON IPC 3. Add Polars and scikit-learn incrementally 4. Re-verify at each step |

#### Phase 3 Rollback

| Dimension | Detail |
|---|---|
| **Trigger** | Tauri v2 fails to produce a working window on a required OS; SolidJS app shell crashes on runtime event; Observable Plot rendering causes webview memory exhaustion |
| **Trigger threshold** | 2 weeks without a passing Playwright e2e test |
| **Rollback scope** | Minimum: revert the failing view/component to a placeholder. Medium: revert the Tauri project to scaffold state (keep SolidJS components as static HTML). Maximum: reverting all Phase 3 changes, falling back to CLI-only operation. |
| **What is preserved** | Phases 1 and 2 (runtime and knowledge are fully functional via CLI); Tauri scaffold configuration; SolidJS component designs as reference |
| **Recovery path** | 1. Confirm runtime CLI still works (`cargo run -- list-datasets`, `cargo run -- profile`) 2. Rebuild Tauri shell with simpler view set (3 views instead of 6) 3. Add views incrementally, verifying e2e after each |

#### Phase 4 Rollback

| Dimension | Detail |
|---|---|
| **Trigger** | PyInstaller bundle exceeds 200 MB or crashes on startup; Plugin sandboxing vulnerability found during security audit; Cross-platform installer fails on 2+ platforms; Performance benchmarks below 50% of target |
| **Trigger threshold** | Any security vulnerability with CVSS >7.0; any showstopper bug in installer |
| **Rollback scope** | Minimum: disable the failing subsystem (plugins, GPU abstraction). Medium: revert to Phase 3 state + Phases 1–2. Maximum: ship as v1.0 without plugins or custom ML, with source-only distribution. |
| **What is preserved** | All 32 modules implemented and tested (even if disabled); GitHub Actions workflow; platform-specific build scripts; plugin API specifications |
| **Recovery path** | 1. Ship v1.0 with disabled plugins and scikit-learn (not Rust ML) 2. Document known limitations in release notes 3. Release v1.1 when plugin sandboxing is hardened or PyInstaller size is reduced |

### 6.3 Phase Rollback Decision Flow

```
Failure detected → 
  Is it a single module failure? → 
    YES → Revert module only → Re-verify → Continue phase
    NO  → Is it an integration failure between modules? →
      YES → Identify which module has the incorrect interface → 
        Revert that module → Fix interface → Re-verify → Continue
      NO  → Is it a phase-level failure (multiple modules, fundamental design)? →
        YES → Initiate phase rollback committee →
          Assess: Is rollback necessary? →
            YES → Execute phase rollback per strategy above
            NO  → Document as known issue → Add to Phase 4 hardening scope
```

### 6.4 Rollback Communication

Every rollback produces:

1. **Rollback commit** — Git commit with message format: `rollback: <module/phase> — <reason> — <recovery plan>`
2. **Rollback report** — Short document explaining what failed, what was reverted, what is preserved, and the recovery path
3. **Exit criteria re-check** — The phase exit gate is re-validated after rollback before proceeding

---

## 7. Architecture Traceability

### 7.1 Traceability Chain

The ALR architecture flows from vision through to concrete implementation in a traceable chain. This implementation sequence document is the final link in that chain.

```
PROJECT_VISION.md
  │
  ▼
CORE_PHILOSOPHY.md (7 pillars: Learning Bridge, Hardware First, Offline First,
  │                  Deterministic Intelligence, Goal Driven, User Sovereignty,
  │                  Educational Transparency)
  │
  ▼
ARCHITECTURE.md (4 layers: Hardware, Knowledge, Runtime, User)
  │
  ▼
SYSTEM_FLOW.md / STATE_FLOW.md / DECISION_FLOW.md / INFORMATION_FLOW.md
  │  (Operational lifecycles, state ownership, decision hierarchy)
  │
  ▼
RUNTIME_KERNEL.md / EXECUTION_ENGINE.md / KNOWLEDGE_ENGINE.md
  │  (OEDEO runtime, state machine, reasoning pipeline)
  │
  ▼
MODULE_INDEX.md (32 modules across 4 layers with IDs, priorities, risks)
  │
  ▼
TDR_INDEX.md + TDR-01 through TDR-12 (Specific technology decisions)
  │
  ▼
TECHNOLOGY_ROADMAP.md (Phased adoption, exit criteria, risk mitigation)
  │
  ▼
IMPLEMENTATION_SEQUENCE.md ← YOU ARE HERE (This document)
```

### 7.2 Phase-to-Architecture Traceability Matrix

| Phase | Vision Element | Philosophy Principle | Architecture Layer | Modules Realised | TDRs Adopted |
|---|---|---|---|---|---|
| **Phase 0** | Enable multi-language development | Convention over configuration | Scaffolding (all layers) | None (infrastructure only) | TDR-1, TDR-11 |
| **Phase 1** | Deterministic, auditable execution; hardware-aware adaptation | Fail-fast; state-isolation; checkpoint-everything | Hardware + Runtime | M01, M02, M03, M05, M07, M15, M16, M17, M19, M22, M23 (11 modules) | TDR-1, TDR-7, TDR-8, TDR-10 |
| **Phase 2** | Data-driven strategy recommendation; explain-every-decision | Profile-before-execute; explain-every-recommendation | Knowledge + Runtime | M08, M09, M10, M11, M12, M13, M14, M18, M20, M24 (10 modules) | TDR-1, TDR-5, TDR-6, TDR-8, TDR-10 |
| **Phase 3** | Interactive user workspace; visible-state | Visible-state; inspect-any-checkpoint; learning-first | User + Runtime | M21, M25, M26, M27, M28, M29, M30, M31, M32 (9 modules) | TDR-1, TDR-2, TDR-3, TDR-4, TDR-8, TDR-10 |
| **Phase 4** | Extensible, distributable platform; offline-first distribution | Plugin-isolation; ship-once-run-anywhere; offline-primary | All layers | M04, M06 enhancement + Plugin SDKs + Packaging (7 subsystems) | TDR-1, TDR-6, TDR-9, TDR-10, TDR-12 |

### 7.3 Module-to-Phase Mapping

```
LAYER          MODULES                          PHASE
──────         ───────                          ─────
Hardware       M01 Capability Model             1
               M02 CPU Monitor                  1
               M03 Memory Monitor               1
               M04 GPU Abstraction               4 (enhancement)
               M05 Storage Monitor              1
               M06 I/O Scheduler                 4 (enhancement)
               M07 Hardware Profiler            1

Knowledge      M08 Dataset Discovery            2
               M09 Dataset Profiler             2
               M10 Knowledge Engine             2
               M11 Rule Evaluator               2
               M12 Recommendation Engine        2
               M13 Explanation Generator        2
               M14 Pipeline Planner             2

Runtime        M15 Runtime Kernel               1
               M16 Scheduler                    1
               M17 Execution Engine             1
               M18 Memory Manager               2
               M19 Checkpoint Manager           1
               M20 Recovery Manager             2
               M21 Visualization Manager        3
               M22 State Repository             1
               M23 Event Bus                    1
               M24 Runtime Workspace Manager    2

User           M25 User Workspace               3
               M26 Explorer                     3
               M27 Learning Workspace           3
               M28 Visualization Workspace      3
               M29 Explanation Workspace        3
               M30 Report Generator             3
               M31 Session Manager              3
               M32 Preference Manager           3

Plugin SDKs    Python Plugin System             4
               Rust Plugin System               4
               Rust ML Crate                    4
```

### 7.4 TDR-to-Phase Traceability

| TDR | Decision | Phase Adopted | Primary Module(s) |
|---|---|---|---|
| TDR-1 | Programming Languages (Rust + Python + TypeScript) | Phase 0 | All (foundational) |
| TDR-2 | Desktop Runtime (Tauri v2+) | Phase 3 | M25–M32 |
| TDR-3 | Frontend Framework (SolidJS) | Phase 3 | M25–M32 |
| TDR-4 | Visualization (Observable Plot + D3.js) | Phase 3 | M28 Visualization Workspace |
| TDR-5 | Data Processing (Polars + PyArrow + DuckDB) | Phase 2 | M08, M09 |
| TDR-6 | Machine Learning (scikit-learn + Rust ML) | Phase 2 + Phase 4 | M10, M12, Rust ML Crate |
| TDR-7 | Storage (SQLite + Parquet) | Phase 1 | M22 State Repository |
| TDR-8 | Communication (Arrow IPC + ZeroMQ + Tauri bridge) | Phase 1 + Phase 2 + Phase 3 | M23, Arrow IPC, Tauri IPC |
| TDR-9 | Plugin System (Python scripts + Rust shared libs) | Phase 4 | Plugin SDKs |
| TDR-10 | Testing Strategy (pytest + cargo test + vitest + Playwright) | Phase 0–4 (continuous) | All modules |
| TDR-11 | Build System (Cargo + uv + pnpm + Turborepo) | Phase 0 | Infrastructure |
| TDR-12 | Packaging (Tauri bundler + PyInstaller + GitHub Releases) | Phase 4 | Distribution |

### 7.5 Quality Attribute Coverage per Phase

| Quality Attribute | Phase 0 | Phase 1 | Phase 2 | Phase 3 | Phase 4 |
|---|---|---|---|---|---|
| Availability | — | SQLite persistence (no external deps) | — | Offline-first UI | Standalone installer |
| Reliability | — | State machine property tests | Deterministic rule evaluation | — | Rust ML ↔ scikit-learn validation |
| Maintainability | Monorepo structure | Crate-level docs | Module API docs | Component library | Plugin SDK docs |
| Recoverability | — | Checkpoint/restore pipeline | Backup checkpoint data | Session restore UI | Full test suite validation |
| Extensibility | — | — | Knowledge Packs (future) | — | Plugin system (Python + Rust) |
| Modularity | Language-separated workspaces | Runtime crate boundaries | Python package boundaries | SolidJS component isolation | Plugin ABI boundaries |
| Portability | CI matrix (3 OS) | — | — | Tauri cross-platform | Platform installers |
| Transparency | — | State inspection API | Explanation generation | Explanation rendering UI | — |
| Educational Value | — | — | Explanations as first-class output | Learning Workspace view | — |
| Offline Capability | — | Local SQLite, in-process ZMQ | Local Polars, no cloud deps | Bundled assets, Tauri offline | Offline installer |

---

## 8. Phase Gate Exit Criteria

Each phase terminates with a formal gate review. The following criteria must be satisfied before the next phase can begin:

### Gate G0→1 (End of Phase 0)

| # | Criterion | Verification Method |
|---|---|---|
| 1 | Monorepo builds Rust, Python, and TypeScript hello-world targets | `turbo run build` succeeds from repo root |
| 2 | CI pipeline passes on all three OS targets | GitHub Actions workflow green on Windows, macOS, Linux |
| 3 | All three compiled/bundled artefacts produced without manual intervention | Cargo build, uv run, pnpm build succeed |
| 4 | Developer environment guide published | DEVELOPER.md exists and is accurate |
| 5 | Git repository initialised with baseline tag | `git tag v0.0.0` exists |

### Gate G1→2 (End of Phase 1)

| # | Criterion | Verification Method |
|---|---|---|
| 1 | State machine enforces all legal/illegal transitions | proptest ≥10,000 sequences, zero illegal transitions |
| 2 | State Repository stores and retrieves checkpoints via SQLite | Integration test with 1,000 checkpoint round-trips |
| 3 | Event Bus delivers events at-most-once | Verified by integration test with 10,000 events |
| 4 | Scheduler → EE → Checkpointer pipeline completes end-to-end | Multi-task workflow completes with verified checkpoint chain |
| 5 | Hardware monitors produce valid metrics | Unit tests: CPU, memory, storage metrics within expected ranges |
| 6 | Capability Model produces resource budgets from monitor data | Budgets match known hardware configuration |
| 7 | Interface contracts documented | State Repository read API, Event Bus subscription API published |

### Gate G2→3 (End of Phase 2)

| # | Criterion | Verification Method |
|---|---|---|
| 1 | Profile Builder computes all required fields for CSV, Parquet, Arrow | All column types, null ratios, distributions, correlations computed |
| 2 | Rule Evaluator activates correct rules for benchmark profiles | No false positives, no false negatives on 20 benchmark datasets |
| 3 | Recommendation Engine returns ranked strategies with explanations | ≥3 strategies with confidence scores and explanation text |
| 4 | Arrow IPC exchanges data in both directions | Throughput ≥10 MB/s, schema validation passes on both sides |
| 5 | End-to-end Knowledge pipeline operational | Dataset in → profile → rules → recommendations → explanations → plan |
| 6 | Memory Manager enforces resource budgets | Out-of-memory condition prevented during stress test |
| 7 | Recovery Manager restores from simulated failures | 100% checkpoint restoration success rate |
| 8 | Knowledge Engine API documented | Published function signatures, schemas, and example |

### Gate G3→4 (End of Phase 3)

| # | Criterion | Verification Method |
|---|---|---|
| 1 | All 6 primary workspace views render in Tauri window | Welcome, Profiling, Strategy Selection, Execution, Reflection, Error views exist |
| 2 | Observable Plot charts render live data from runtime events | Tauri events trigger chart updates in real time |
| 3 | Full user workflow completes without console errors | Create workspace → import → profile → select → execute → reflect |
| 4 | Tauri IPC command and event API documented | Published command signatures and event schemas |
| 5 | Playwright e2e tests pass | All 6 primary workflows pass on headless Chromium |
| 6 | vitest passes for all SolidJS store and component tests | 100% test suite pass rate |

### Gate G4→Release (End of Phase 4)

| # | Criterion | Verification Method |
|---|---|---|
| 1 | Python plugin system loads and executes a user script | Custom rule overrides built-in rule |
| 2 | Rust plugin system loads a shared library plugin | Custom checkpointer loaded via `libloading` |
| 3 | PyInstaller bundle <150 MB and starts in <5 seconds | Measured on reference hardware (4 GB RAM, HDD) |
| 4 | Platform installers produced for all three OS targets | MSI (Windows), DMG (macOS), AppImage (Linux) exist |
| 5 | GitHub release published with all platform assets | Release page has downloadable assets with release notes |
| 6 | Full test suite passes on all three platforms | Rust proptest + Python hypothesis + TypeScript vitest + Playwright e2e |
| 7 | Line coverage ≥80% on all production crates | Measured via cargo-tarpaulin, pytest-cov, vitest --coverage |
| 8 | Performance benchmarks meet targets | Profile computation <2s (1M rows), Knowledge pipeline <5s, UI response <100ms |
| 9 | Security audit completed | Plugin sandboxing, IPC hardening, dependency audit (cargo audit, pip audit) |

---

## 9. Risk Registry — Implementation Phase

| Risk ID | Risk Description | Phase | Likelihood | Impact | Mitigation | Owner |
|---|---|---|---|---|---|---|
| IMP-01 | Toolchain version drift across 3 languages breaks CI | 0 | Medium | High | Pin all toolchain versions in config files; CI validates on each PR | Build Engineer |
| IMP-02 | State machine transition table misses edge cases | 1 | Medium | High | Formal table review before coding; property-test all pairs | Runtime Lead |
| IMP-03 | ZeroMQ at-most-once semantics subverted in edge cases | 1 | Low | High | Fallback to `std::sync::mpsc` channels (in-process only) | Runtime Lead |
| IMP-04 | Arrow IPC schema evolves incompatibly between Rust and Python | 2 | Medium | High | Schema version negotiation; CI validates schema on every PR | Integration Lead |
| IMP-05 | Knowledge Engine latency too high for interactive UX | 2 | Medium | Medium | Profile caching; precomputed scores; benchmark monthly | Knowledge Lead |
| IMP-06 | Tauri v2 breaking change during development | 3 | Medium | High | Pin version; track upstream changelog; maintain upgrade guide | Desktop Lead |
| IMP-07 | SolidJS + D3.js integration produces brittle chart code | 3 | Medium | Medium | D3 for data computation only; SolidJS for DOM updates | Frontend Lead |
| IMP-08 | PyInstaller bundle incompatible with scikit-learn C extensions | 4 | Medium | High | Test PyInstaller early; fallback to Nuitka or conda-pack | DevOps Lead |
| IMP-09 | Plugin sandboxing insufficient for untrusted Python scripts | 4 | Low | High | Subprocess with restricted FS; capability opt-in | Security Lead |
| IMP-10 | Cross-platform installer fails late in Phase 4 | 4 | Medium | Medium | CI matrix from Phase 0; test on clean VMs | DevOps Lead |
| IMP-11 | Key contributor departure mid-phase | 1–4 | Medium | High | Bus factor ≥2 per crate; TDRs document design decisions | Project Lead |
| IMP-12 | Scope creep from deferred features | 1–4 | Medium | Medium | Fixed phase exit criteria; defer to post-1.0 | Product Lead |

---

## 10. Glossary

| Term | Definition |
|---|---|
| **ALR** | Autonomous Learning Runtime — the system being built |
| **Arrow IPC** | Apache Arrow Inter-Process Communication — zero-copy data exchange between Rust and Python |
| **Crate** | A Rust package (analogous to a Python package or npm module) |
| **EE** | Execution Engine (M17) — executes pipeline steps via state machine |
| **Exit gate** | Formal review at the end of each phase; must pass before next phase starts |
| **IPC** | Inter-Process Communication |
| **KE** | Knowledge Engine (M10) — orchestrates the reasoning pipeline |
| **M** | Module ID (M01–M32) from MODULE_INDEX.md |
| **OEDEO** | Observe → Evaluate → Decide → Execute → Observe (the runtime lifecycle pattern) |
| **Phase gate** | Synonym for exit gate |
| **proptest** | Property-based testing framework for Rust (analogous to Python's hypothesis) |
| **TDR** | Technology Decision Record — one of 12 decisions governing technology choices |
| **Turborepo** | Monorepo build orchestration tool |
| **uv** | Fast Python package manager and virtual environment tool |

---

## 11. Document Governance

This document is the **master sequencing reference** for ALR implementation. It is a living document that may be updated when:

1. A phase exit gate reveals that sequencing assumptions were incorrect (e.g., a module dependency was missed)
2. A technology decision changes (TDR amendment)
3. A rollback triggers a resequencing of remaining phases

**Change authority:** Any sequencing change requires approval from:
- Project lead (scope impact)
- Engineering lead (technical feasibility)
- At least one module owner from each affected layer

**Version tracking:**
- Current version: 1.0
- Last updated: 2026-07-05
- Corresponds to: Architecture Freeze v1.0, TDR ratification complete

---

*End of IMPLEMENTATION_SEQUENCE.md — Autonomous Learning Runtime (ALR)*

---

**Document metadata:**
- **Path:** `IMPLEMENTATION_SEQUENCE.md`
- **Status:** Final — Sequencing Reference
- **Total word count:** ≈ 8,200 words
- **File size:** Will vary by encoding (UTF-8)
- **Last updated:** 2026-07-05
- **Architecture freeze reference:** ARCHITECTURE_FREEZE_REPORT.md
- **Module index reference:** MODULE_INDEX.md (32 modules)
- **TDR index reference:** TDR_INDEX.md (12 TDRs)
- **Roadmap reference:** TECHNOLOGY_ROADMAP.md (5 phases)
