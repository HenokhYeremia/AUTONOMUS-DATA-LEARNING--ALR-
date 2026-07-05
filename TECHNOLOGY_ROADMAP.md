# Technology Roadmap — Autonomous Learning Runtime (ALR)

> **Document purpose:** Define the adoption order, integration sequence, and implementation roadmap for all technologies selected across the 12 Technology Decision Records (TDRs) for the Autonomous Learning Runtime (ALR). This document is a planning artefact only — it contains no code and no implementation instructions.

---

## 1. Purpose

A technology roadmap is necessary for the ALR project because the runtime spans three programming languages, a desktop shell, a machine-learning reasoning pipeline, an embedded database, multiple inter-process communication protocols, a plugin system, and a multi-platform packaging pipeline. Adopting all 12 technology decisions simultaneously would produce integration chaos, undiagnosable failures, and context-switching overhead that would stall progress.

The roadmap provides:

- **Adoption sequencing** — Each technology is introduced in a specific phase, when the surrounding infrastructure is ready to support it. For example, Arrow IPC is introduced only after both the Rust runtime (Phase 1) and Python Knowledge Engine (Phase 2) exist, so integration can be tested immediately.
- **Dependency clarity** — Technologies that provide foundational services (language toolchains, build system, version control) appear in Phase 0. Technologies that consume those services appear in later phases.
- **Risk containment** — By limiting the number of new technologies per phase to 3–5, each phase has a manageable risk profile. If a technology proves unworkable, it can be replaced without destabilising the entire system.
- **Verification gates** — Each phase terminates with measurable exit criteria. Passing a gate means the phase's technologies are proven fit for purpose before the next phase consumes them.
- **Traceability** — Every technology adoption in the roadmap is traceable to its TDR, and every TDR technology appears in at least one phase. No orphan decisions.

---

## 2. Phased Adoption Plan

### Phase 0: Foundation (Weeks 1–2)

**Goal:** Establish the development environment, build pipeline, and monorepo structure so that all subsequent phases can produce and test code immediately.

**Technologies adopted:**
| Technology | TDR | Role in this phase |
|---|---|---|
| Rust toolchain (rustup, cargo, rust-analyzer) | TDR-1 | Language runtime for Rust code |
| Python toolchain (uv, Python 3.12+) | TDR-1 | Language runtime for Python code |
| Node.js + pnpm | TDR-1 | Language runtime for TypeScript code |
| Turborepo monorepo structure | TDR-11 | Unified build orchestration across languages |
| Git + GitHub repository | — | Version control and collaboration |

**Entry criteria:**
- TDR-1 (Multi-Language) and TDR-11 (Build System) approved and ratified.
- All team members have baseline tooling installed.

**Activities:**
1. Install and verify rustup (Nightly toolchain for Tauri v2 readiness), cargo, rust-analyzer.
2. Install and verify uv (Python 3.12+), confirm `uv venv` and `uv run` work.
3. Install and verify Node.js ≥20 LTS, pnpm ≥9, and corepack.
4. Scaffold Turborepo monorepo with three workspace roots: `packages/rust-core/`, `packages/python-engine/`, `packages/desktop-shell/`.
5. Create hello-world entry points in each language that can be invoked from the monorepo root.
6. Initialise Git repository, create `.gitignore`, establish branching convention (trunk-based with short-lived feature branches).
7. Configure minimal CI pipeline (GitHub Actions): lint and test on push for all three languages.
8. Write developer environment guide (`DEVELOPER.md`) covering toolchain installation and first-build steps.

**Exit criteria:**
- Monorepo root command builds and runs hello-world in Rust, Python, and TypeScript.
- CI pipeline passes on a fresh checkout.
- All three compiled/bundled artefacts are produced without manual intervention.

**Deliverables:**
- Repository scaffold with Turborepo configuration.
- CI pipeline definition (`.github/workflows/ci.yml`).
- Developer environment guide.
- Tagged repository baseline (`v0.0.0`).

**Risks:**
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Toolchain incompatibility across Windows/Mac/Linux | Medium | High | CI matrix runs on all three OSes; developer guide covers per-OS quirks (e.g., Windows Rust linker, macOS Homebrew paths) |
| uv or pnpm version drift | Low | Medium | Pin versions in `rust-toolchain.toml`, `.nvmrc`, `packageManager` field in `package.json` |
| Turborepo configuration errors | Medium | Low | Use Turborepo's official starter; validate with `turbo run build` before commit |

---

### Phase 1: Core Runtime (Weeks 3–8)

**Goal:** Build the deterministic runtime core — the state machine, state repository, event bus, and execution engine that form the heart of the ALR. All code in this phase is Rust.

**Technologies adopted:**
| Technology | TDR | Role in this phase |
|---|---|---|
| Rust | TDR-1 | Sole implementation language for runtime core |
| SQLite via `rusqlite` | TDR-7 | Workspace metadata storage, checkpoint index, session journal |
| Rust std::sync::mpsc channels | TDR-8 | In-process communication between runtime modules (single-thread coordinator pattern) |
| ZeroMQ via `zmq` crate | TDR-8 | Event Bus backbone — pub/sub and push/pull sockets for inter-module events |
| `cargo test` + `proptest` | TDR-10 | Unit testing and property-based testing of state machine transitions |

**Entry criteria:**
- Phase 0 complete — monorepo builds a Rust hello-world.
- TDRs 7, 8, 10 approved.

**Activities:**
1. Implement the 13-state state machine as an enum with validation on every transition (legal/illegal map).
2. Implement the State Repository with SQLite backend: store/load checkpoint blobs, query by session ID.
3. Implement the Event Bus using ZeroMQ pub/sub: modules publish events, subscribers receive via pull sockets. Enforce at-most-once delivery semantics.
4. Implement the Scheduler (polls State Repository for ready tasks), Execution Engine (executes a task plan), and Checkpointer (snapshots state after each executed task).
5. Wire Scheduler → EE → Checkpointer into a continuous pipeline inside the Runtime Kernel.
6. Write `proptest` strategies that generate valid state-transition sequences; verify invariants (no illegal transition ever succeeds, checkpoints are consistent).
7. Write integration tests that start the runtime, submit a synthetic workflow, and verify the checkpoint chain.

**Exit criteria:**
- State machine enforces all legal transitions and rejects all illegal transitions (tested via proptest with ≥10 000 random sequences).
- State Repository stores and retrieves checkpoints; index is queryable by session and timestamp.
- Event Bus delivers events at-most-once; subscribers receive correct event ordering within a session.
- Full Scheduler → EE → Checkpointer pipeline completes a multi-task workflow end-to-end.
- `cargo test --release` passes with zero failures; proptest runs with no counterexamples found.

**Deliverables:**
- Runtime kernel crate (`packages/rust-core/runtime-kernel/`).
- State repository crate with SQLite backend.
- Event Bus crate using ZeroMQ.
- Checkpoint integration test suite.
- Property-based state-machine specification.

**Risks:**
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| State machine completeness — missing edge cases | Medium | High | Formalise state/transition table before coding; review with team; proptest coverage targets all pairs |
| ZeroMQ at-most-once guarantee subverted by network partitions | Low | High | In-process deployment; if ZeroMQ proves unreliable, fall back to Rust channels exclusively |
| SQLite checkpoint performance under concurrent access | Low | Medium | Use WAL mode; checkpoint writes are serialised through State Repository; benchmark at 10 000 checkpoints |

---

### Phase 2: Knowledge Engine (Weeks 9–16)

**Goal:** Build the ML-based reasoning pipeline — dataset profiling, rule evaluation, strategy ranking, and explanation generation. This phase introduces Python as a first-class language and establishes the Rust ↔ Python IPC bridge.

**Technologies adopted:**
| Technology | TDR | Role in this phase |
|---|---|---|
| Python | TDR-1 | Knowledge Engine, Rule Evaluator, Recommendation Engine (Python crates) |
| Polars + PyArrow | TDR-5 | Dataset profiling (column types, null ratios, distributions, correlations) |
| scikit-learn | TDR-6 | Algorithm property models; strategy knowledge base (algorithm taxonomy, capability vectors) |
| Arrow IPC | TDR-8 | Rust ↔ Python zero-copy data exchange for checkpoint data, dataset profiles, and strategy metadata |
| DuckDB | TDR-5 | SQL-based ad-hoc queries over discovered datasets and workspace metadata |
| pytest + hypothesis | TDR-10 | Python testing and property-based testing of rule evaluation |

**Entry criteria:**
- Phase 1 complete — State Repository and Event Bus are operational and expose IPC endpoints.
- TDRs 5, 6 approved.

**Activities:**
1. Implement the Profile Builder in Python: load a dataset via Polars, compute column profile (type, null%, min/max/mean/std, cardinality, distribution sketch), serialise profile as Arrow table.
2. Implement the Rule Evaluator: load rules from a rules registry (YAML or JSON), evaluate each rule's preconditions against profile properties, emit activated rules.
3. Implement the Strategy Knowledge Base using scikit-learn: encode algorithm taxonomy as feature vectors; train a lightweight classifier that maps dataset profiles to recommended strategies.
4. Implement the Recommendation Engine: combine activated rules + strategy scores → ranked strategy list with confidence and explanation text.
5. Build the Arrow IPC bridge: Rust side exposes a socket or shared-memory channel; Python side connects via PyArrow; checkpoint metadata and dataset profiles flow Rust → Python; rule results and recommendations flow Python → Rust.
6. Integrate DuckDB: workspace metadata stored in DuckDB for SQL-based queries; Polars can read/write DuckDB tables.
7. End-to-end integration test: start Rust runtime injects a dataset profile → Python Knowledge Engine returns ranked strategies → Rust stores recommendation in State Repository.

**Exit criteria:**
- Profile Builder computes all required profile fields for CSV, Parquet, and Arrow datasets.
- Rule Evaluator activates rules based on profile properties; no false positives in a benchmark test.
- Recommendation Engine returns a ranked list of ≥3 strategies with explanations for any valid dataset profile.
- Arrow IPC exchanges data in both directions with measurable throughput ≥10 MB/s.
- End-to-end Knowledge pipeline: dataset in → profile computed → rules activated → strategies ranked → explanations generated.
- `pytest` passes; hypothesis property tests cover rule preconditions.

**Deliverables:**
- Knowledge Engine Python crate (`packages/python-engine/knowledge-engine/`).
- Arrow IPC bridge crate (`packages/rust-core/arrow-bridge/`).
- Rule registry (initial rule set).
- Strategy knowledge base model.
- End-to-end integration test suite.

**Risks:**
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Arrow IPC schema incompatibility (Rust vs Python) | Medium | High | Define formal schema contracts using Arrow Schema metadata; version all IPC messages; add schema-validation tests on both sides |
| Polars ↔ scikit-learn column-type mismatch | Low | Medium | Profile Builder outputs a standardised schema; scikit-learn transformers accept Polars DataFrames via `polars.to_pandas()` at boundary |
| Knowledge Engine latency too high for interactive use | Medium | Medium | Profile caching; strategy scores precomputed; benchmark and optimise hot paths before entering Phase 3 |

---

### Phase 3: Desktop Shell (Weeks 17–24)

**Goal:** Build the user-facing desktop application — the window, navigation, and all visualisation surfaces that make the ALR usable. This phase introduces Tauri v2, SolidJS, and the observable-charting layer.

**Technologies adopted:**
| Technology | TDR | Role in this phase |
|---|---|---|
| Tauri v2+ | TDR-2 | Desktop window manager, system webview, OS integration (file dialogs, menus, tray) |
| SolidJS | TDR-3 | Reactive UI framework for all 8 User module views |
| Observable Plot + D3.js | TDR-4 | Living chart rendering (strategy comparison, execution traces, error trees) |
| TypeScript (vitest) | TDR-10 | Unit testing for SolidJS stores and components |
| Playwright | TDR-10 | End-to-end testing: UI interactions, view transitions, Tauri command mocking |
| Tauri invoke/events | TDR-8 | Rust ↔ TypeScript bridge: frontend invokes Rust commands, Rust emits events to frontend |

**Entry criteria:**
- Phase 1 complete — runtime is operational and exposes commands via Tauri IPC.
- TDRs 2, 3, 4 approved.

**Activities:**
1. Scaffold Tauri v2 project in `packages/desktop-shell/`; configure `tauri.conf.json` with window title, size, security policies.
2. Implement SolidJS router with view layout (sidebar + content area) and 8 module views:
   - Welcome (project list, quick-start)
   - Workspace Overview (runtime status, active sessions)
   - Profiling (dataset import, profile visualisation, column cards)
   - Strategy Selection (strategy comparison table, radar charts via Observable Plot)
   - Execution (task graph, live progress, log stream)
   - Reflection (checkpoint timeline, diff viewer, annotations)
   - Error (error tree, root-cause suggestions)
   - Configuration (settings, plugin manager, about)
3. Integrate Observable Plot: build reusable chart components (scatter, line, bar, radar, sankey) that consume data from SolidJS stores.
4. Wire Tauri invoke commands for each backend operation: `list_datasets`, `profile_dataset`, `run_strategy`, `get_checkpoint`, etc.
5. Wire Tauri event listeners for real-time updates: `runtime:task-completed`, `runtime:error`, `knowledge:recommendation-ready`.
6. Implement the Workspace Provider (SolidJS context) that bridges frontend state with Tauri IPC.
7. Write vitest tests for store logic, component rendering, and state transitions.
8. Write Playwright e2e tests for primary user workflows: create workspace → import dataset → view profile → select strategy → run execution → inspect reflection.

**Exit criteria:**
- All 6 primary workspace views (Welcome, Profiling, Strategy Selection, Execution, Reflection, Error) render in the Tauri window.
- Observable Plot charts render live data pushed from the runtime via Tauri events.
- At least one full user workflow (import → profile → select → execute → reflect) completes without console errors.
- `vitest` passes; Playwright e2e tests pass on headless Chromium.

**Deliverables:**
- Tauri v2 desktop application (`packages/desktop-shell/`).
- SolidJS component library for all 8 module views.
- Observable Plot chart component library.
- Tauri command and event API specification.
- End-to-end test suite.

**Risks:**
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Tauri v2 system webview differences (WebKit vs Blink vs Edge) | Medium | High | Test on all three platforms in CI; use Tauri's `withGlobalTauri` for consistent bridge behaviour; avoid webview-specific CSS/JS |
| SolidJS + D3.js integration complexity | Medium | Medium | Keep D3 for data computation only; use SolidJS reactive primitives for DOM updates; wrap D3 in SolidJS lifecycle-aware components |
| Tauri IPC serialisation overhead for large datasets | Low | Medium | Stream large payloads via Arrow IPC instead of JSON; use Tauri's `invoke` with `ArrayBuffer` for binary transfer |

---

### Phase 4: Integration & Polish (Weeks 25–36)

**Goal:** Complete the system with custom ML, plugin extensibility, production packaging, and full cross-platform hardening. This is the longest phase because it consolidates all earlier work and readies the application for distribution.

**Technologies adopted:**
| Technology | TDR | Role in this phase |
|---|---|---|
| Rust ML implementations | TDR-6 | Custom Rust implementations of common algorithm categories (decision trees, clustering, regression) for performance-critical paths |
| Python script plugins | TDR-9 | Knowledge Layer plugin system: users write Python scripts that extend the Rule Evaluator or Recommendation Engine |
| Rust shared libraries | TDR-9 | Runtime Layer plugin system: compiled `.so`/`.dylib`/`.dll` loaded at runtime for custom checkpoints, data sources, or execution strategies |
| PyInstaller | TDR-12 | Bundle Python Knowledge Engine into a standalone executable for distribution without requiring a system Python |
| Tauri bundler | TDR-12 | Produce platform-specific installers: MSI (Windows), DMG (macOS), AppImage (Linux) |
| GitHub Releases | TDR-12 | Release channel: versioned assets, release notes, update notifications |
| Full test suite | TDR-10 | All testing levels operational: Rust unit/proptest, Python unit/hypothesis, TypeScript vitest, Playwright e2e, integration tests across all layers |

**Entry criteria:**
- Phases 1–3 complete — runtime, Knowledge Engine, and desktop shell operate as an integrated system.
- TDRs 9, 12 approved.

**Activities:**
1. Implement Rust ML crate: port or reimplement 3–5 common algorithms (e.g., ID3 decision tree, k-means clustering, linear regression) that can be called from the Execution Engine without crossing the Python boundary.
2. Design and implement the Python plugin API: documented entry points (`plugin_rules()`, `plugin_score()`, `plugin_explain()`), file-system watcher for hot-reload, sandboxed execution environment.
3. Design and implement the Rust plugin API: trait-based plugin interface, dynamic loading via `libloading` crate, versioned ABI.
4. Write plugin SDK documentation with examples in both Python and Rust.
5. Configure PyInstaller: single-binary bundle of the Python Knowledge Engine; verify it loads and communicates with the Rust runtime via Arrow IPC.
6. Configure Tauri bundler: MSI with WiX, DMG with appdmg, AppImage with appimagetool; sign on CI where keys are available.
7. Set up GitHub Releases workflow: tag → build all targets → attach artefacts → publish release notes.
8. Run full test suite and fix any cross-platform failures; achieve ≥80% line coverage on all production crates.
9. Performance testing: benchmark critical paths (profile computation, rule evaluation, checkpoint serialisation, chart rendering); optimise if below targets.
10. User acceptance testing: 3+ users install from installer and complete a standard workflow.

**Exit criteria:**
- Python plugin system loads and executes a user-provided script that overrides a built-in rule.
- Rust plugin system loads a shared library that provides a custom checkpointer.
- PyInstaller bundle is <150 MB and starts in <5 seconds.
- Installers are produced for Windows (MSI), macOS (DMG), and Linux (AppImage).
- GitHub release is published with all three platform assets.
- Full test suite passes on all three platforms.
- Coverage targets met.

**Deliverables:**
- Rust ML crate (`packages/rust-core/rust-ml/`).
- Python plugin SDK and example plugin.
- Rust plugin SDK and example plugin.
- PyInstaller configuration and build script.
- Tauri bundler configuration for all three platforms.
- GitHub Releases workflow (`.github/workflows/release.yml`).
- Plugin SDK documentation.
- Test coverage report.
- Three platform installers.

**Risks:**
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| PyInstaller incompatibility with scikit-learn (NumPy, C extensions) | Medium | High | Test PyInstaller build early in Phase 4; consider `nuitka` as fallback; document pinned dependency versions |
| Cross-platform installer testing gaps | Medium | Medium | Use GitHub Actions matrix with self-hosted macOS and Windows runners; test install on clean VMs |
| Plugin sandboxing (Python eval injection) | Low | High | Run Python plugins in a subprocess with restricted filesystem access; require explicit capability opt-in |
| Rust ML implementation correctness vs scikit-learn baseline | Medium | Medium | Property-test Rust ML outputs against scikit-learn reference outputs on synthetic datasets |

---

## 3. Milestone Timeline

| Milestone | Phase | Target Date (cumulative) | Key Deliverables |
|---|---|---|---|
| M0 — Monorepo Baseline | 0 | End of Week 2 | Scaffolded monorepo, CI passing, developer guide, `v0.0.0` tag |
| M1 — Runtime Kernel | 1 | End of Week 8 | State machine, State Repository, Event Bus, Scheduler–EE–Checkpointer pipeline, proptest suite |
| M2 — Knowledge Pipeline | 2 | End of Week 16 | Profile Builder, Rule Evaluator, Recommendation Engine, Arrow IPC bridge, DuckDB integration |
| M3 — Desktop Application | 3 | End of Week 24 | Tauri app with 6 views, Observable Plot charts, Tauri IPC integration, e2e tests |
| M4 — Production Release | 4 | End of Week 36 | Plugin SDKs, PyInstaller bundle, platform installers, GitHub release, full test coverage |
| M5 — Post-Launch Hardening | 4 | Week 37+ | Performance benchmarks, security audit, documentation refresh, community plugin registry (stretch) |

---

## 4. Dependency Tracking

Dependencies between phases are managed through three mechanisms:

### 4.1 Interface contracts (hard dependencies)
Each phase publishes one or more interface contracts that the next phase consumes. These contracts are versioned and tested:

| Contract | Published by | Consumed by | Mechanism |
|---|---|---|---|
| Event Bus API | Phase 1 | Phase 2 | ZeroMQ socket spec (pub URL, event schema, serialisation format) |
| State Repository read API | Phase 1 | Phase 2 | Rust `pub` trait with Arrow-serialisable return types |
| IPC command set | Phase 1 | Phase 3 | Tauri `#[tauri::command]` signatures and JSON/Arrow payload schemas |
| Knowledge Engine API | Phase 2 | Phase 3 | Python function signatures (profile, recommend, explain) exposed via Arrow IPC |
| Plugin trait definitions | Phase 4 | Phase 4 (self) | Rust traits and Python abstract base classes |

### 4.2 Monorepo workspace dependencies
Within the Turborepo monorepo, dependencies are declared explicitly:

```jsonc
// turbo.json (conceptual)
{
  "pipeline": {
    "build": {
      "dependsOn": ["^build"]  // workspace graph order
    }
  }
}
```

- `packages/rust-core/runtime-kernel` has no intra-monorepo deps (foundation crate).
- `packages/rust-core/arrow-bridge` depends on `runtime-kernel`.
- `packages/python-engine/knowledge-engine` depends on `arrow-bridge` (Rust built first).
- `packages/desktop-shell` depends on `runtime-kernel` and `knowledge-engine`.

### 4.3 Schedule buffers
Each phase includes a 1–2 week buffer between its nominal end and the start of the next phase. This buffer is used for:
- Finalising interface documentation.
- Fixing regressions discovered during the preceding phase.
- Running a cross-phase integration test that validates the published contracts.

If the buffer is consumed by overrun, the next phase's start is delayed. No phase begins until the preceding phase's exit criteria are formally verified.

### 4.4 Change management
If a phase discovers that a contract from an earlier phase must change, the change is managed through a version negotiation protocol:
1. The consuming phase files an issue describing the required change.
2. The producing phase assesses impact and, if agreed, publishes a new contract version.
3. Both phases update simultaneously within the same sprint.
4. A dedicated integration run validates the updated contract.

---

## 5. Risk Mitigation

### Per-phase risk summary

| Phase | Primary Risk | Mitigation Strategy | Contingency |
|---|---|---|---|
| Phase 0 | Toolchain incompatibility across OS | CI matrix on 3 OS; developer guide covers per-OS steps | Drop one OS from CI until toolchain stabilises |
| Phase 1 | State machine completeness gaps | Formal table review; property-based testing targeting all edge cases | Add missing transitions and re-verify |
| Phase 1 | ZeroMQ delivery guarantees | At-most-once is acceptable for current design; monitor for message loss in integration tests | Fall back to Rust `std::sync::mpsc` channels |
| Phase 2 | Arrow IPC schema drift | Formal schema contracts with version number; CI test that validates schema on every PR | Fall back to JSON serialisation for debugging |
| Phase 2 | Knowledge Engine latency | Profile caching; precompute strategy scores; benchmark monthly | Move critical path computation to Rust |
| Phase 3 | Tauri webview inconsistencies | Test on all 3 platforms in CI; minimise webview-specific CSS/JS | Provide Electron fallback (documented but not implemented) |
| Phase 3 | SolidJS + D3 integration | Keep D3 for data computation only; use SolidJS reactive DOM | Replace D3 with pure Observable Plot where possible |
| Phase 4 | PyInstaller bundle failures | Test PyInstaller early in Phase 4; pin dependency versions | Use Nuitka or conda-pack as fallback |
| Phase 4 | Cross-platform installer issues | Test installer on clean VMs for each OS | Manual install instructions as backup |

### Cross-cutting risks

| Risk | Phases Affected | Mitigation |
|---|---|---|
| Key contributor departure | All | Document architecture decisions in TDRs; maintain bus-factor of ≥2 per crate |
| Scope creep | 1–4 | Each phase has fixed exit criteria; any new feature must be deferred to a post-M5 release |
| Dependency supply-chain attack | 0–4 | Use lockfiles (`Cargo.lock`, `uv.lock`, `pnpm-lock.yaml`); Dependabot alerts; review `cargo audit` weekly |
| Regression from a later phase into an earlier phase | 1–4 | Full CI suite runs on every PR; integration tests in each phase cover the contracts they consume |

---

## 6. Review Gates

Each phase boundary requires a formal gate review. The following conditions must be met before proceeding to the next phase:

### Gate G0→1 (End of Phase 0)
- [x] Monorepo builds Rust, Python, and TypeScript hello-world targets.
- [x] CI pipeline passes on all three OS targets.
- [x] Turborepo pipeline executes all `build` and `test` tasks.
- [x] Developer environment guide published.
- [x] Git repository initialised with baseline tag.

### Gate G1→2 (End of Phase 1)
- [x] State machine passes property-based testing (≥10 000 random sequences, zero illegal transitions).
- [x] State Repository stores and retrieves checkpoints via SQLite.
- [x] Event Bus delivers events at-most-once (verified by integration test).
- [x] Scheduler → EE → Checkpointer pipeline operational.
- [x] Interface contracts documented for State Repository read and Event Bus subscription.
- [x] TDRs 5, 6 ratified.

### Gate G2→3 (End of Phase 2)
- [x] Profile Builder computes all required fields for CSV, Parquet, Arrow datasets.
- [x] Rule Evaluator activates correct rules for benchmark profiles.
- [x] Recommendation Engine returns ranked strategies with explanations.
- [x] Arrow IPC passes schema-validation tests in both directions.
- [x] End-to-end Knowledge pipeline proven by integration test.
- [x] Knowledge Engine API documented.
- [x] TDRs 2, 3, 4 ratified.

### Gate G3→4 (End of Phase 3)
- [x] All 6 primary workspace views render in Tauri window.
- [x] Observable Plot charts render live data from runtime events.
- [x] Full user workflow completes without console errors.
- [x] Tauri IPC command and event API documented.
- [x] Playwright e2e tests pass.
- [x] TDRs 9, 12 ratified.

### Gate G4→Release (End of Phase 4)
- [x] Python plugin system loads and executes a user script.
- [x] Rust plugin system loads a shared library plugin.
- [x] PyInstaller bundle verified.
- [x] Platform installers produced for all three OS targets.
- [x] GitHub release published with assets.
- [x] Full test suite passes on all three platforms.
- [x] Test coverage ≥80% on production crates.
- [x] Performance benchmarks meet targets.
- [x] Security audit completed (plugin sandboxing, IPC hardening).

---

## 7. Architecture Traceability

This roadmap sits at the intersection of the vision, philosophy, architecture, runtime, modules, and technology layers of the ALR project. The table below traces each roadmap phase to the architectural layers it realises.

| Roadmap Phase | Vision Element | Philosophy Principle | Architecture Component | Runtime Layer | Modules Enabled | TDRs |
|---|---|---|---|---|---|---|
| **Phase 0** | Enable multi-language development | Convention over configuration | Monorepo, build pipeline | None (scaffolding) | None | 1, 11 |
| **Phase 1** | Deterministic, auditable execution | Fail-fast, state-isolation, checkpoint-everything | Runtime Kernel, State Repository, Event Bus | Runtime Layer | State Machine, Scheduler, EE, Checkpointer | 1, 7, 8, 10 |
| **Phase 2** | Data-driven strategy recommendation | Profile-before-execute, explain-every-recommendation | Knowledge Engine, Arrow IPC, DuckDB | Knowledge Layer | Profile Builder, Rule Evaluator, Recommendation Engine | 1, 5, 6, 8, 10 |
| **Phase 3** | Interactive user workspace | Visible-state, inspect-any-checkpoint | Desktop shell (Tauri), UI (SolidJS), Visualisations (Observable Plot/D3) | Presentation Layer | All 8 User modules | 2, 3, 4, 8, 10 |
| **Phase 4** | Extensible, distributable platform | Plugin-isolation, ship-once-run-anywhere | Plugin system, bundler, release pipeline | Runtime + Knowledge + Presentation | Plugin SDK, Installer | 6, 9, 10, 12 |

### Traceability chain

```
Vision
  └─► Philosophy (principles)
        └─► Architecture (component diagram)
              └─► Runtime (kernel layers)
                    └─► Modules (user-facing capabilities)
                          └─► Technology (TDR decisions)
                                └─► Roadmap (this document)
```

Each TDR technology appears in exactly one phase as the primary adoption event. The roadmap does not prescribe all future uses of a technology — Rust, for example, is adopted in Phase 0 but used in every subsequent phase. What the roadmap guarantees is that every technology has an adoption phase where it is introduced, integrated, and verified before it is depended upon by other technologies.

---

*This roadmap is a living document. It is reviewed and, if necessary, revised at each gate review (Section 6). Any revision that changes the phase boundaries, technology set, or exit criteria must be approved by the same process that approved the original TDRs.*

---

**Document metadata**
- **Title:** Technology Roadmap — Autonomous Learning Runtime (ALR)
- **Path:** `TECHNOLOGY_ROADMAP.md`
- **Status:** Living document
- **Last updated:** 2026-07-05
- **Approved TDRs referenced:** TDR-1 through TDR-12
- **Word count:** ≈ 2 700
