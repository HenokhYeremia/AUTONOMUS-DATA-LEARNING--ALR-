# Implementation Principles — Autonomous Learning Runtime (ALR)

> **Version:** 1.0  
> **Status:** Immutable (amendable only by Architecture Review Board)  
> **Applies to:** Every engineer contributing implementation code to the ALR repository.

---

## 1. Purpose

Implementation principles exist to **prevent architectural drift** during the translation of the Autonomous Learning Runtime (ALR) architecture, blueprint, and module design specifications into working code.

Without these principles, well-intentioned shortcuts, local optimisations, and unrecognised boundary crossings accumulate over time, silently eroding the architecture until the system no longer matches its design. The principles act as an **immutable contract** between the architecture and every line of code written, ensuring that:

- The frozen SAS v1.0 architecture remains structurally intact.
- Runtime invariants are never accidentally violated.
- Multi-language boundaries are respected.
- Module responsibilities stay precisely scoped.
- Testing, logging, and documentation remain comprehensive.
- Every change remains traceable back to its governing architectural decision.

---

## 2. Architectural Inviolables (NEVER violate)

These rules are derived from the **frozen SAS v1.0 architecture** and **RUNTIME_INVARIANTS.md**. They are absolute. No implementation may weaken, bypass, or reinterpret them.

| # | Rule | Rationale |
|---|------|-----------|
| 1 | **No direct subsystem-to-subsystem calls.** ALL communication through State Repository, Event Bus, or Observation. | Prevents tight coupling; preserves the hub-and-spoke topology that makes subsystems independently replaceable and testable. |
| 2 | **Exactly one primary writer per state category.** No two modules write the same state. | Eliminates write conflicts and makes state ownership unambiguous. |
| 3 | **Events carry identifiers only (≤256 bytes).** Actual data lives in State Repository. | Keeps the event bus lightweight and replayable; avoids data duplication and serialisation of large payloads. |
| 4 | **No runtime action outside OEDEO.** Every action follows Observe → Evaluate → Decide → Execute → Observe Again. | The OEDEO cycle is the fundamental control loop. Bypassing it bypasses all safety, logging, and recovery guarantees. |
| 5 | **Recovery always restores a valid prior state.** No recovery creates new states. | Prevents hallucinated states during failure recovery; guarantees that recovery is a pure rollback operation. |
| 6 | **Visualization never mutates runtime state.** Charts are read-only from runtime. | UI is a pure observer; writes from the UI layer would create untraceable state changes and violate the single-writer rule. |
| 7 | **Knowledge Engine never executes runtime tasks.** KE recommends; EE executes. | Separates reasoning from action. The KE produces scored recommendations; the Execution Engine is the sole authority to invoke runtime operations. |
| 8 | **State transitions are atomic.** No partial states visible to observers. | Observers (including the Observation subsystem) must never see a half-applied transition. Atomicity is enforced at the State Repository boundary. |
| 9 | **All randomness is seeded and checkpointed.** Deterministic execution requires reproducible randomness. | Every random number generator used in execution must be seeded from checkpointed state so that replays and recovery produce identical results. |
| 10 | **Offline is the primary mode.** No feature may require internet connectivity. | The ALR must operate fully in air-gapped or disconnected environments. Network access is an optional enhancement, never a dependency. |

---

## 3. Multi-Language Boundaries

The ALR is implemented in **Rust + Python + TypeScript**. Each language owns a strict domain. Violating these boundaries is a **Critical Violation**.

### 3.1 Language Ownership

| Language | Owns | Must NOT |
|----------|------|----------|
| **Rust** | Runtime & Hardware — Execution Engine, Scheduler, Checkpoint, Recovery, State Repository, Event Bus, Hardware Monitor. | Call Python functions directly, import Python modules, or execute Python bytecode. |
| **Python** | Knowledge — Dataset Profiling, Rule Evaluation, Strategy Scoring, Ranking, Pre-Execution Explanation Generation. | Access Rust memory directly, import Rust crates, or mutate runtime state outside State Repository IPC. |
| **TypeScript** | User Interface — Workspace Views, Visualization Rendering, Explanation Rendering, User Interaction Handling. | Import Rust crates, call Python functions directly, or mutate runtime state. |

### 3.2 Communication Channels

Cross-language communication is permitted **only** through defined IPC channels:

| Channel | Protocol | Language Pair | Purpose |
|---------|----------|---------------|---------|
| Arrow IPC | Apache Arrow (columnar, zero-copy) | Rust ↔ Python | Bulk data transfer (datasets, profiles, strategies). |
| ZMQ | ØMQ publish/subscribe + request/reply | Rust ↔ Python | Event publication and RPC for knowledge queries. |
| Tauri invoke | Tauri command bridge (JSON serialised) | Rust ↔ TypeScript | UI requests to runtime and runtime events to UI. |

### 3.3 Prohibitions

- **No language leaks.** Rust must not call Python functions directly. Python must not access Rust memory directly. TypeScript must not import Rust crates.
- **No side channels.** Environment variables, shared filesystem paths, or temporal coupling (e.g., timing hacks) must not be used for cross-language communication.
- **IPC contracts are versioned and tested.** Every schema change (Arrow schema, ZMQ message format, Tauri command signature) requires a corresponding contract test update in the integration test suite.

---

## 4. Module Design Compliance

Every module in the ALR is specified by a **Module Design Specification (MDS)** document. Compliance with the MDS is mandatory.

### 4.1 Rules

1. **Every module implements its specification exactly.** No scope creep, no omitted responsibilities. If the MDS says the module does X, it must do X. If the MDS does not mention Y, the module must not do Y.
2. **Module boundaries are strict.** A module must not access another module's owned state directly. All cross-module state access goes through the State Repository.
3. **Module contracts are tested.** Every contract listed in the MDS (e.g., "when event E is received, state category S is updated") has a corresponding automated test.
4. **Module lifecycle is honoured.** Every module implements all lifecycle states defined in the architecture: **Initialization → Active → Paused → Recovery → Shutdown**. Transitions between states are explicit and logged.
5. **Non-responsibilities are enforced.** If a module's MDS explicitly states it does NOT do something (e.g., "The Scheduler does NOT select strategies"), the module must be architecturally prevented from doing it — enforced by types, ownership, or compile-time checks.

---

## 5. Testing Requirements

| Level | Requirement | Scope |
|-------|-------------|-------|
| **Unit tests** | Every module has unit tests covering all public functions and all error paths. | All languages (Rust `#[cfg(test)]`, Python `pytest`, TypeScript `vitest`). |
| **Contract tests** | Every module boundary contract has a test that verifies the contract holds. | MDS-specified contracts, IPC schemas, state category ownership. |
| **State machine tests** | All legal transitions verified; all illegal transitions rejected. | Module lifecycle states, OEDEO cycle states, recovery states. Model-based testing with state transition coverage. |
| **Integration tests** | IPC boundaries tested end-to-end across language boundaries. | Arrow IPC (Rust↔Python), ZMQ (Rust↔Python), Tauri invoke (Rust↔TypeScript). |
| **Acceptance tests** | All 8 execution scenarios automated and run as CI gates. | Full OEDEO cycles covering normal, edge-case, and failure scenarios defined in the Blueprint. |
| **Performance benchmarks** | Each OEDEO cycle must complete within its budget (defined per scenario). | Cycle time measured from Observe start to Execute completion. Benchmarks run on reference hardware. |
| **Recovery tests** | Inject every failure type defined in the architecture and verify recovery. | Power loss, process crash, corrupt checkpoint, partial write, network timeout (if applicable). |

---

## 6. Technology-Specific Rules

### 6.1 Rust

- **No `unsafe` blocks** without prior written approval from the Architecture Review Board. Every approved `unsafe` block must have an inline safety comment explaining why it is sound.
- **All errors handled.** `unwrap()` and `expect()` are forbidden in production code. Use proper error types (`thiserror`, `anyhow` for application-level errors, custom error enums for library code).
- **Use `async` only where necessary.** The OEDEO cycle is synchronous by design. Async is permitted only for I/O-bound IPC (ZMQ, Tauri) and must be isolated in dedicated async tasks.
- **Prefer iterators and combinators** over explicit loops where the logic is naturally expressed as a chain.

### 6.2 Python

- **Type hints required** on all function signatures (`def foo(x: int) -> str:`). No untyped parameters or return values.
- **No global state.** All configuration and shared data must be explicitly passed through function parameters or dependency injection.
- **Every ML model or algorithm choice must have an educational comment** explaining why that particular algorithm was selected (e.g., `# Random Forest chosen over XGBoost because dataset size is <10k rows and interpretability is required`).
- **Use `pathlib` for paths**, never `os.path`. Use `dataclasses` or `pydantic` for structured data.

### 6.3 TypeScript (SolidJS)

- **No direct DOM manipulation** outside of D3.js / Plot components. All UI updates go through SolidJS reactive primitives (`createSignal`, `createMemo`, `createEffect`).
- **State management through Solid's reactive primitives only.** No external state stores (Redux, Zustand, etc.). SolidJS signals *are* the state management layer.
- **Components are pure functions of their props and signals.** Side effects are confined to `createEffect` and explicit event handlers.
- **Accessibility attributes are required** on all interactive elements (`aria-*`, role, keyboard handlers).

### 6.4 SQLite

- **Schema migrations are versioned** (sequential integer or timestamp-based) and **backward compatible** (old clients can still read the database after a migration).
- **No raw SQL strings.** Use query builders or prepared statements. This prevents injection and makes schema changes tracable.
- **Foreign keys and constraints are enabled** (`PRAGMA foreign_keys = ON;`) at connection time.

### 6.5 Tauri

- **All IPC commands validate their input.** Every command handler deserialises and validates its parameters before any state mutation.
- **Commands return `Result` types.** No panics may cross the Rust→TypeScript bridge. Every error path returns a structured error to the frontend.
- **Frontend must handle all error variants** returned by the backend. No silent catch-alls.

---

## 7. Code Quality

1. **All code is reviewed.** No direct commits to `main`. Every change must go through a pull request with at least one approving review from a maintainer in the same language domain.
2. **Documentation is code.**
   - Every public function, type, and trait has a doc comment explaining its purpose, parameters, return value, and error cases.
   - Every module directory contains a `README.md` that references its MDS specification and describes the module's responsibilities, state categories, events, and lifecycle.
3. **Explanations are data.** Every decision point in the runtime (strategy selection, parameter tuning, state transition choice) produces an associated explanation string conforming to the Explanation Runtime schema. These explanations are stored in the `decision_explanations` state category and rendered by the UI.
4. **Logging is structured.**
   - All state transitions and decisions are logged to the `decision_log` state category with a structured schema (timestamp, module, transition type, old state ID, new state ID, explanation reference).
   - Logs are machine-parseable (JSON or equivalent structured format).
   - No unstructured `println!`, `print()`, or `console.log` in production code.

---

## 8. Architecture Traceability

Every pull request **must reference** the following in its description or commit messages:

| Required Reference | Example |
|--------------------|---------|
| The **Module Design Specification** it implements | `Implements MDS-04: Execution Engine` |
| The **TDR decision** that governs the technology choice | `Governed by TDR-007: Arrow IPC for Rust↔Python` |
| The **Runtime Invariant** it satisfies | `Satisfies Invariant #3: Events carry identifiers only` |
| The **State category** it reads / writes | `Reads: execution_queue, strategy_registry | Writes: execution_status, decision_log` |
| The **Events** it produces / consumes | `Produces: ExecutionStarted, ExecutionCompleted | Consumes: ExecuteStrategy` |

Pull requests missing one or more references will be **rejected at review** until the description is amended.

---

## 9. Consequences of Violation

| Severity | Examples | Consequence |
|----------|----------|-------------|
| **Minor** | Missing doc comment, insufficient test coverage, style deviation from language standard. | **Code review rejection.** Author must fix before re-review. |
| **Major** | Module boundary crossing (reading another module's owned state directly), IPC contract break without updating tests, omitted lifecycle state implementation. | **Architecture Review Board escalation.** ARB meets, documents the violation, and prescribes remediation. Fix is blocked until ARB clears. |
| **Critical** | Violation of an Architectural Inviolable (Section 2), multi-language boundary breach (Section 3), change to frozen SAS v1.0 architecture. | **Immediate revert** of the offending change. **Root cause analysis** conducted within 48 hours. **Process improvement** action item created and tracked to closure. |

> **Note:** Violation severity is determined by the Code Reviewer in consultation with the Architecture Review Board. When in doubt, escalate.

---

*End of Implementation Principles. This document is immutable. Amendments require a TDR approved by the Architecture Review Board.*
