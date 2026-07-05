# TDR_INDEX — Master Index of Technology Decision Records

## 1. Purpose

This index exists to provide a single, authoritative entry point for all 12 Technology Decision Records (TDRs) governing the **Autonomous Learning Runtime (ALR)**. It serves as the map that connects architectural philosophy to concrete technology choices, documents interdependencies between decisions, and guides implementation sequencing. Every technology decision made for ALR is recorded, justified, and traceable through this index.

---

## 2. Decision Summary Table

| # | TDR | Decision | Layer | Risk | Priority | Dependencies |
|---|-----|----------|-------|------|----------|--------------|
| 1 | Programming Languages | Rust + Python + TypeScript (multi-language) | All | HIGH | CRITICAL | None (foundational) |
| 2 | Desktop Runtime | Tauri v2+ | User | MEDIUM | HIGH | Depends on #1 (Rust+TS) |
| 3 | Frontend Framework | SolidJS | User | MEDIUM | HIGH | Depends on #1 (TS), #2 (Tauri) |
| 4 | Visualization | Observable Plot + D3.js | User + Runtime | MEDIUM | HIGH | Depends on #3 (SolidJS) |
| 5 | Data Processing | Polars + PyArrow + DuckDB | Knowledge | LOW | HIGH | Depends on #1 (Python+Rust) |
| 6 | Machine Learning | scikit-learn (Python) + Rust ML (Runtime) | Knowledge + Runtime | HIGH | CRITICAL | Depends on #1, #5 |
| 7 | Storage | SQLite + Parquet + Rust native | Runtime | MEDIUM | HIGH | Depends on #1 (Rust) |
| 8 | Communication | Rust channels + Arrow IPC + ZeroMQ + Tauri bridge | All | HIGH | CRITICAL | Depends on #1, #2, #7 |
| 9 | Plugin System | Python scripts (Knowledge) + Rust shared libs (Runtime) | Knowledge + Runtime | MEDIUM | MEDIUM | Depends on #1, #6 |
| 10 | Testing Strategy | pytest + cargo test/proptest + vitest + Playwright | All | LOW | HIGH | Depends on #1 |
| 11 | Build System | Cargo + uv + pnpm + Turborepo | All | LOW | HIGH | Depends on all others (coordination) |
| 12 | Packaging | Tauri bundler + PyInstaller + GitHub Releases | All | MEDIUM | HIGH | Depends on #1, #2, #11 |

---

## 3. Architectural Requirement Coverage

Each TDR is mapped to the seven philosophy pillars of the ALR architecture:

### Accessibility
- **TDR-1** (Rust small binary) — Minimal runtime footprint lowers the barrier for any user to run ALR.
- **TDR-2** (Tauri lightweight) — Desktop shell consumes minimal system resources.
- **TDR-7** (SQLite embedded) — Zero-configuration storage; no external database server required.
- **TDR-12** (PyInstaller bundle) — Single-file distribution eliminates dependency installation complexity.

### Educational Transparency
- **TDR-4** (Observable Plot clear charts) — Declarative charting makes data transformations visible and understandable.
- **TDR-6** (scikit-learn educational) — Industry-standard ML library with readable, well-documented APIs.
- **TDR-10** (testing verifies explanations) — Automated tests ensure that educational outputs remain accurate and reproducible.

### Hardware Independence
- **TDR-1** (Rust no GC, Python CPU-only) — No GPU requirement; runs on commodity hardware.
- **TDR-2** (Tauri low memory) — WebView-based shell consumes significantly less RAM than Electron.
- **TDR-5** (Polars memory efficient) — Columnar processing with zero-copy and streaming for datasets of any size.
- **TDR-7** (SQLite tiny) — Embedded database engine requires no installation and runs on any OS.

### Research First
- **TDR-5** (Polars modern) — Arrow-native, SIMD-optimized data processing suitable for reproducible research.
- **TDR-6** (scikit-learn standard) — De facto standard for academic ML benchmarking and experimentation.
- **TDR-8** (Arrow IPC modern) — Zero-copy inter-process communication using the Arrow columnar format.

### Runtime Autonomy
- **TDR-1** (Rust deterministic) — No garbage collection pauses; predictable runtime behavior.
- **TDR-7** (SQLite offline) — Fully local storage with no network dependency for data persistence.
- **TDR-8** (ZMQ local-only) — In-process and local-only message passing; no external network required.
- **TDR-9** (Python plugins) — Extensible via user-authored Python scripts without modifying core runtime.

### User Sovereignty
- **TDR-2** (Tauri offline) — Desktop application functions entirely offline; no telemetry or cloud dependency.
- **TDR-3** (SolidJS fast UI) — Fine-grained reactivity ensures instant UI response regardless of data volume.
- **TDR-7** (SQLite local data) — All user data remains on the local machine; no vendor lock-in.
- **TDR-12** (GitHub Releases, no store) — Distributed directly via GitHub; no app store gatekeeping.

### Offline Primary
- **TDR-2** (Tauri no CDN) — All UI assets bundled; zero runtime CDN dependencies.
- **TDR-7** (SQLite local) — Storage operates fully offline with no sync or cloud backend.
- **TDR-8** (ZMQ local IPC) — Inter-process communication uses local sockets only.
- **TDR-12** (offline installer) — Installer packages contain all dependencies; no online activation.

---

## 4. Decision Interdependencies

The TDRs form a dependency graph where foundational decisions constrain later choices:

- **#1 (Programming Languages)** — Foundational. Every other TDR depends on the Rust + Python + TypeScript language selection. This is the single most consequential decision.
- **#8 (Communication)** — Integration backbone. Depends on #1 (languages define channel implementations), #2 (Tauri bridge for frontend communication), and #7 (storage must expose IPC interfaces).
- **#11 (Build System)** — Coordination layer. Depends on all other TDRs because it must orchestrate every toolchain (Cargo for Rust, uv for Python, pnpm for TypeScript, Turborepo for monorepo).
- **#6 (Machine Learning)** — Depends on #1 (Python for scikit-learn, Rust for runtime inference) and #5 (Data Processing provides the DataFrames and query engine that feed ML pipelines).
- **#2 (Desktop Runtime)** — Depends on #1 (Tauri requires Rust backend + TypeScript frontend).
- **#3 (Frontend Framework)** — Depends on #1 (TypeScript) and #2 (SolidJS runs inside Tauri's WebView).
- **#4 (Visualization)** — Depends on #3 (Observable Plot and D3 render inside SolidJS components).
- **#5 (Data Processing)** — Depends on #1 (Polars Rust binding, PyArrow Python library, DuckDB C++ via Rust).
- **#7 (Storage)** — Depends on #1 (all storage engines are accessed through Rust native code).
- **#9 (Plugin System)** — Depends on #1 (Python + Rust) and #6 (ML models as plugin endpoints).
- **#10 (Testing Strategy)** — Depends on #1 (pytest for Python, cargo test for Rust, vitest for TypeScript).
- **#12 (Packaging)** — Depends on #1, #2 (Tauri bundler), and #11 (build system must produce artifacts).

---

## 5. Implementation Order

The recommended sequence phases the work to minimize blocking dependencies and deliver a runnable system as early as possible:

### Phase 0: Foundation
| Step | TDR | Milestone |
|------|-----|-----------|
| 0.1 | #1 Programming Languages | Scaffold Rust workspace, Python uv project, TypeScript/pnpm package |
| 0.2 | #11 Build System | Configure Cargo workspace, uv venv, pnpm workspace, Turborepo pipelines |

### Phase 1: Core Runtime
| Step | TDR | Milestone |
|------|-----|-----------|
| 1.1 | #7 Storage | SQLite schema + Parquet writer + Rust native storage engine |
| 1.2 | #8 Communication | Rust channels + Arrow IPC + ZeroMQ sockets + Tauri command bridge |
| 1.3 | #10 Testing Strategy | Unit test harnesses for all three languages, integration test scaffold |

### Phase 2: Knowledge Engine
| Step | TDR | Milestone |
|------|-----|-----------|
| 2.1 | #5 Data Processing | Polars pipeline + PyArrow integration + DuckDB query engine |
| 2.2 | #6 Machine Learning | scikit-learn training pipeline + Rust runtime inference |

### Phase 3: Desktop Shell
| Step | TDR | Milestone |
|------|-----|-----------|
| 3.1 | #2 Desktop Runtime | Tauri v2 project with Rust commands and WebView |
| 3.2 | #3 Frontend Framework | SolidJS app shell with routing, state management, UI components |
| 3.3 | #4 Visualization | Observable Plot charts + D3 custom visualizations in SolidJS |

### Phase 4: Integration
| Step | TDR | Milestone |
|------|-----|-----------|
| 4.1 | #9 Plugin System | Python script loader + Rust shared library ABI |
| 4.2 | #12 Packaging | Tauri bundler config + PyInstaller spec + GitHub Releases workflow |

---

## 6. Risk Summary

### HIGH Risk (requires active mitigation)

| TDR | Decision | Primary Risk | Mitigation Strategy |
|-----|----------|--------------|---------------------|
| #1 | Multi-language (Rust + Python + TS) | Cross-language complexity, build toolchain friction | Strict FFI boundaries via Arrow IPC; language-specific build systems coordinated by Turborepo |
| #6 | Dual ML (Python training + Rust inference) | Duplicated model logic, training-serving skew | Shared model serialization format (ONNX); Python for training only, Rust for inference only |
| #8 | Multi-language IPC | Brittle message passing, serialization overhead | Enforce Arrow IPC as canonical format; ZeroMQ only for external/async boundaries |

### MEDIUM Risk (requires monitoring)

| TDR | Decision | Primary Risk | Monitoring Approach |
|-----|----------|--------------|---------------------|
| #2 | Tauri v2+ | Tauri v2 API maturity, breaking changes | Pin Tauri version; track changelog; maintain fallback to basic WebView |
| #3 | SolidJS | Small ecosystem, fewer UI component libraries | Encapsulate UI in framework-agnostic Web Components where practical |
| #4 | D3.js | High complexity for custom visualizations | Default to Observable Plot; restrict D3 to documented exceptions |
| #7 | Three-tier storage (SQLite + Parquet + Rust) | Storage inconsistency across tiers | Single Rust storage abstraction layer; tier selected by data characteristics |
| #9 | Plugin system | Python script sandboxing, security | Restrict plugin API surface; run Python plugins in subprocess with limited permissions |
| #12 | PyInstaller packaging | Python environment bundling failures | CI matrix across Windows/macOS/Linux; end-to-end smoke test on each artifact |

### LOW Risk (standard practice)

| TDR | Decision | Rationale |
|-----|----------|-----------|
| #5 | Polars + PyArrow + DuckDB | Mature, well-documented libraries with active communities |
| #10 | pytest + cargo test + vitest + Playwright | Industry-standard testing tools; no novel risk |
| #11 | Cargo + uv + pnpm + Turborepo | Established build tools; Turborepo is the only relative newcomer but has proven stability |

---

## 7. Architecture Traceability

The ALR architecture flows from vision through to concrete technology in a traceable chain:

```
Vision
  └─> Philosophy (7 pillars)
        └─> Architecture (Layers: User, Runtime, Knowledge, All)
              └─> Runtime (Tauri, Core Engine, Storage, IPC)
                    └─> Modules (Plugins, Training, Inference, UI)
                          └─> Technology (TDRs 1–12)
```

Each TDR answers the question: *"Given our philosophy and architecture, what specific technology do we choose?"*

| Traceability Level | Artifact | TDR Coverage |
|--------------------|----------|--------------|
| **Vision** | ALR Product Vision Document | All TDRs |
| **Philosophy** | 7 pillars (Accessibility, Educational Transparency, Hardware Independence, Research First, Runtime Autonomy, User Sovereignty, Offline Primary) | TDRs mapped in §3 |
| **Architecture** | 4 layers (User, Knowledge, Runtime, All) | TDR Layer column in §2 |
| **Runtime** | Tauri shell, Rust engine, Storage, IPC | TDRs #2, #7, #8 |
| **Modules** | Plugin system, ML pipeline, data queries, visualization | TDRs #4, #5, #6, #9 |
| **Technology** | Specific libraries, frameworks, tools | TDRs #1–#12 |

---

*This index is authoritative. Every TDR must be created or updated before any implementation of its corresponding technology begins.*
