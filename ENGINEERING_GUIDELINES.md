# Engineering Guidelines — Autonomous Learning Runtime (ALR)

> **Status:** Frozen | **Owner:** Architecture Team | **Version:** 1.0.0
> **Applies to:** All modules, all languages, all contributors.

---

## Table of Contents

1. [Purpose and Scope](#1-purpose-and-scope)
2. [Architecture Compliance Rules (NEVER Violate)](#2-architecture-compliance-rules-never-violate)
3. [Language-Specific Rules](#3-language-specific-rules)
   - 3.1 Rust Rules
   - 3.2 Python Rules
   - 3.3 TypeScript / SolidJS Rules
4. [Module Boundary Rules](#4-module-boundary-rules)
5. [Testing Rules](#5-testing-rules)
6. [Documentation Rules](#6-documentation-rules)
7. [Code Review Rules](#7-code-review-rules)
8. [CI and Build Rules](#8-ci-and-build-rules)
9. [Enforcement](#9-enforcement)
10. [Consequences of Violation](#10-consequences-of-violation)
11. [Architecture Traceability](#11-architecture-traceability)
12. [Appendix A — Quick Reference Card](#12-appendix-a--quick-reference-card)

---

## 1. Purpose and Scope

This document defines the **mandatory engineering rules** every developer must follow when implementing the Autonomous Learning Runtime (ALR). These are not suggestions — they are enforced through code review, automated CI checks, and sprint quality gates. Any deviation from these rules must be accompanied by a written exception approved by the architecture team and recorded in the corresponding Technical Decision Record (TDR).

### 1.1 Scope

These guidelines apply to **all code, documentation, tests, build scripts, and CI configuration** within the ALR repository. They cover contributions in Rust (Runtime + Hardware), Python (Knowledge), and TypeScript (User / Visualization). Every pull request, every commit, every module addition or modification falls under these rules.

### 1.2 Relationship to Other Documents

| Document | Relationship |
|---|---|
| `ARCHITECTURE.md` | Defines the system architecture these guidelines enforce. |
| `IMPLEMENTATION_PRINCIPLES.md` | High-level principles from which these rules derive. |
| `RUNTIME_INVARIANTS.md` | The 40 runtime invariants that code must never violate. |
| `RUNTIME_CONTRACTS.md` | The 35 module contracts these guidelines protect. |
| `MODULE_DEPENDENCY_MAP.md` | The approved dependency graph for modules. |
| `QUALITY_GATE.md` | The quality gate criteria at each phase. |
| `TDR_INDEX.md` | All Technical Decision Records governing design decisions. |

### 1.3 Key Context

- **Multi-language:** Rust (Runtime + Hardware layer), Python (Knowledge Engine and ML pipeline), TypeScript (User-facing visualization layer with SolidJS).
- **Scale:** 32 modules, 40 runtime invariants, 35 module contracts, 111+ architecture documents.
- **State of the project:** All architecture documents are **FROZEN**. No architecture changes without a new TDR and full re-freeze cycle.
- **Architecture traceability:** Rules in this document trace back through Vision → Philosophy → Architecture → Runtime → Modules → Technology → Implementation. Every rule exists to uphold a specific invariant, contract, or architectural constraint documented in the frozen architecture set.

---

## 2. Architecture Compliance Rules (NEVER Violate)

The following ten rules are **absolute**. Violating any of them constitutes a **critical violation** (see §10) and triggers immediate revert, root cause analysis, and process improvement. No exception may be granted without a full architecture team vote and a new TDR.

### Rule 1 — No Direct Subsystem-to-Subsystem Calls

All inter-subsystem communication must pass through exactly one of:
- **State Repository** — for persistent state reads and writes.
- **Event Bus** — for asynchronous event notifications.
- **Observation** — for the OEDEO feedback loop.

A "subsystem" is any of: Runtime Layer, Knowledge Layer, Visualization Layer, Hardware Abstraction Layer. Two modules within the same subsystem may communicate directly **only if** the `MODULE_DEPENDENCY_MAP.md` explicitly permits it and neither module crosses a subsystem boundary.

**Rationale:** Direct calls create tight coupling, prevent independent evolution of subsystems, and make it impossible to enforce the OEDEO cycle at the system level. The State Repository and Event Bus provide the indirection needed to maintain the architectural properties (scalability, auditability, recoverability) defined in `QUALITY_ATTRIBUTES.md`.

**Enforcement:** Code review must verify every function call between modules. CI runs a static analysis check that flags cross-subsystem direct invocations.

### Rule 2 — No Module Writes to a State Category It Does Not Own

Every state category in the State Repository has exactly one **primary writer** module. A module may write only to the categories it owns as defined in `RUNTIME_CONTRACTS.md` and `STATE_FLOW.md`.

- The State Repository **rejects** writes from unauthorized modules at runtime.
- Read access is unrestricted unless a contract explicitly marks a category as restricted-read.
- Ownership is documented in `RUNTIME_CONTRACTS.md` under the "Owned State Categories" section of each contract.

**Rationale:** Multiple writers to the same state category produce race conditions, inconsistent state, and violate the accountability model. The `STATE_FLOW.md` document maps every state transition to a single owning module.

**Enforcement:** Unit tests for every module must verify that the module's write operations target only its owned categories. Integration tests verify the State Repository rejects unauthorized writes.

### Rule 3 — No Cross-Language Direct Calls

- Rust code **never** calls Python functions directly.
- Python code **never** accesses Rust memory directly.
- TypeScript code **never** imports Rust or Python symbols directly.

All cross-language communication goes through:
1. **Arrow IPC** — for data exchange between Rust and Python.
2. **Event Bus** (inter-process or WebSocket bridge) — for event-driven communication between any pair of languages.
3. **State Repository** — for shared state, accessible via language-specific clients that talk to the same backend.

**Rationale:** Direct cross-language calls create tight coupling between runtimes, prevent independent deployment and scaling, and introduce undefined behavior around memory management and garbage collection. The Arrow IPC layer provides zero-copy data interchange where needed while maintaining language boundaries.

**Enforcement:** CI runs language-specific linters that detect FFI imports and package references across language boundaries. Code review enforces this rule strictly.

### Rule 4 — No Skipping the Event Bus

All event communication — state change notifications, lifecycle events, error propagation, user-triggered actions — must go through the Event Bus (`MODULE_EVENT_BUS.md`).

- No module may listen on another module's internal channels.
- No module may bypass the Event Bus by polling the State Repository for change notifications (use Event Bus subscriptions instead).
- The Event Bus schema defines every event type, its payload schema, and its expected consumers.

**Rationale:** The Event Bus provides the single audit trail for all runtime events, enables event sourcing for recovery, and decouples event producers from consumers. Bypassing it undermines observability, debugging, and the recovery model defined in `RECOVERY_MODEL.md`.

**Enforcement:** Integration tests verify that every expected event type flows through the Event Bus. Monitoring dashboards track Event Bus throughput and alert on anomalies that suggest bypassing.

### Rule 5 — No OEDEO Bypass

Every runtime action must follow the Observe → Evaluate → Decide → Execute → Observe Again cycle as defined in `OEDEO_RUNTIME.md`.

| Phase | Description | Owner |
|---|---|---|
| Observe | Collect data from State Repository, hardware sensors, and user input. | Execution Engine / Hardware Profiler |
| Evaluate | Compare observations against rules, thresholds, and goals. | Rule Evaluator / Knowledge Engine |
| Decide | Select an action or set of actions. | Execution Engine / Recommendation Engine |
| Execute | Perform the action through the Execution Engine state machine. | Execution Engine |
| Observe Again | Confirm the action had the expected effect; feed back into the next cycle. | All observers |

**Rationale:** The OEDEO cycle is the fundamental control loop of the ALR. Skipping any phase breaks the self-adaptive properties of the system and violates the architectural model in `AUTONOMOUS_RUNTIME.md`.

**Enforcement:** The Execution Engine validates every action against the OEDEO state machine. CI tests verify that test scenarios exercise all five phases.

### Rule 6 — No Runtime Action Outside the Execution Engine State Machine

All runtime actions — starting a pipeline, pausing execution, allocating resources, checkpointing — must be executed through the Execution Engine's state machine (`EXECUTION_ENGINE.md`, `STATE_MACHINE.md`).

- A module that needs to perform a runtime action must request it via the Event Bus; the Execution Engine processes the request through legal state transitions.
- No module may directly trigger a state transition in another module.
- All state transitions must be among the transitions documented in `STATE_MACHINE.md`.

**Rationale:** The state machine guarantees that the system is always in a known, consistent state. Bypassing it allows transitions that violate runtime invariants, create deadlocks, or leave the system in an unrecoverable state.

**Enforcement:** The Execution Engine rejects illegal transitions at runtime. Integration tests verify that every documented transition is tested and that no undocumented transition is possible.

### Rule 7 — No Visualization Mutates Runtime State

Charts, dashboards, and all user-facing visualizations are **read-only** with respect to runtime state.

- A user action on a visualization (e.g., filtering a chart, changing a time range) may trigger a **read query** to the State Repository, but must never write to runtime state categories.
- If a user action must change runtime behavior (e.g., pause execution, adjust a threshold), the visualization must send an event through the Event Bus rather than writing to the State Repository directly.

**Rationale:** Allowing visualizations to mutate runtime state creates an ungoverned side channel into the runtime, bypasses the OEDEO cycle, and violates the accountability model. The Visualization Layer is a consumer of runtime state, not a producer (except for UI-specific state like panel layout).

**Enforcement:** The State Repository enforces read-only access for visualization-tier credentials. Code review verifies that visualization components do not import write-capable State Repository clients.

### Rule 8 — No Knowledge Engine Executes Runtime Tasks

The Knowledge Engine (KE) **recommends**; the Execution Engine (EE) **executes**.

- The KE produces recommendations, scores, and predictions — it never directly starts, stops, or modifies runtime execution.
- The EE receives KE output through the State Repository, evaluates it through OEDEO, and decides whether to act on it.
- The KE must not have access to Execution Engine control interfaces.

**Rationale:** The separation of concerns between knowledge/reasoning and execution/control is fundamental to the ALR architecture. Allowing the KE to execute tasks would conflate recommendation with authority, bypass safety checks in the EE, and violate the accountability chain.

**Enforcement:** The KE container/process has no network or IPC access to EE endpoints. CI validates that the KE crate/package does not depend on any EE-internal crate.

### Rule 9 — No Offline Feature Requires Internet

If a feature cannot work without an internet connection, it cannot exist in the ALR.

- All core functionality must be fully functional in air-gapped environments.
- Internet-dependent features (e.g., downloading public datasets, fetching pre-trained models) must be explicitly gated behind a user opt-in and must never block offline operation.
- Documentation must clearly mark which features require internet and which are offline-capable.

**Rationale:** The ALR is designed for environments where connectivity is intermittent, restricted, or absent. Research labs, air-gapped facilities, and field deployments cannot depend on internet access.

**Enforcement:** CI tests run in an offline-emulated environment. Any test that fails in offline mode must be marked as `requires_network` and justified in the PR description.

### Rule 10 — No Checkpoint Without Consistency Verification

Every checkpoint must pass a **consistency verification** immediately after creation before it is marked as valid.

- Verification includes: checksum validation, cross-reference checks against State Repository state, and a minimal recovery dry-run.
- A checkpoint that fails verification must be discarded and logged with full diagnostic information.
- The Recovery Manager (`MODULE_RECOVERY_MANAGER.md`) must never restore from an unverified checkpoint.

**Rationale:** Corrupted or inconsistent checkpoints are worse than no checkpoint — they introduce silent data corruption, non-reproducible behavior, and false confidence in recovery capability. The `CHECKPOINT_MODEL.md` defines the verification protocol.

**Enforcement:** The Checkpoint Manager rejects any checkpoint that has not passed verification. Integration tests verify that recovery from verified checkpoints succeeds and recovery from unverified checkpoints fails gracefully.

---

## 3. Language-Specific Rules

### 3.1 Rust Rules (Runtime + Hardware Layer)

The Rust codebase powers the core runtime, hardware abstraction, and state management. Correctness, safety, and performance are paramount.

#### Safety and Correctness

| Rule | Detail | Enforcement |
|---|---|---|
| **No `unsafe` without approval** | Every `unsafe` block requires written approval from the architecture team in the PR description. The approval must cite the specific invariant that necessitates `unsafe` and the proof of safety. | CI blocks PRs containing `unsafe` without an approved label. |
| **No `unwrap()` or `expect()` in production** | Use `Result` with `anyhow::Context` or `thiserror` derived errors. `unwrap()` and `expect()` are permitted only in test code and example binaries. | Clippy lint `unwrap_used` and `expect_used` deny in production crates. |
| **No `panic!()` in production paths** | Panics are permitted only in test code and in `cfg(test)` blocks. Production error paths must return `Err`. | Clippy lint `panic` deny. Code review. |
| **All errors implement `std::error::Error`** | Custom error types must derive `thiserror::Error` or implement `std::error::Error` manually. Errors must be `Send + Sync`. | CI check via `cargo check`. |

#### Documentation and Logging

| Rule | Detail | Enforcement |
|---|---|---|
| **Public functions require doc comments** | Every `pub fn`, `pub struct`, `pub enum`, `pub trait`, and `pub mod` must have a `///` doc comment describing its purpose, arguments, return value, and panic conditions. | `#[warn(missing_docs)]` or `#[deny(missing_docs)]` on all crates. |
| **Structured logging with `tracing`** | Use the `tracing` crate with structured fields. Never use `println!`, `eprintln!`, or `dbg!` in production code. | Clippy lint `print_stdout` and `print_stderr` deny. |
| **Span-based instrumentation** | Performance-critical paths must use `tracing::info_span!` and `tracing::instrument` for observability. | Code review. |

#### Performance

| Rule | Detail | Enforcement |
|---|---|---|
| **Benchmark critical paths with `criterion`** | Every module must have a `benches/` directory with criterion benchmarks covering its primary operations. | CI compares benchmark results against a baseline; regressions >5% block the PR. |
| **No allocations in hot paths** | Hot loops and frequently called functions must pre-allocate buffers and use reuse strategies. | Code review and `cargo bench` profiling. |
| **Prefer `std` over `alloc` over external crates** | Use standard library types where possible. External dependencies must be justified in `TDR_BUILD_SYSTEM.md` or the relevant TDR. | CI dependency audit. |

#### Additional Rust Rules

- **Naming:** Follow the Rust API Guidelines (Naming chapter). Types are `UpperCamelCase`, functions and variables are `snake_case`, constants are `SCREAMING_SNAKE_CASE`.
- **Module structure:** One module per file. `mod.rs` files must re-export only the public API surface. Internal functions must be `pub(crate)` or private.
- **Feature gates:** All optional functionality must use Cargo feature flags. Features must be additive (never disable existing functionality).
- **Concurrency:** Use `tokio` for async runtime. Prefer `tokio::sync` channels over `std::sync::mpsc`. Avoid `async` in performance-critical synchronous paths.

### 3.2 Python Rules (Knowledge Engine / ML Layer)

The Python codebase handles machine learning, knowledge representation, dataset profiling, and recommendation generation.

#### Type Safety and Correctness

| Rule | Detail | Enforcement |
|---|---|---|
| **Type annotations required** | Every function signature must have type annotations for all parameters and return types. Use `from __future__ import annotations` for forward references. | mypy strict mode enabled. CI fails on any type error. |
| **No global state** | No module-level mutable state. Configuration, caches, and shared state must go through the State Repository client (via Arrow IPC). | Code review + CI static analysis. |
| **No mutable default arguments** | Default arguments must be `None` with a body that creates the mutable object. Anti-pattern: `def foo(x=[]):`. Correct: `def foo(x=None): if x is None: x = []`. | flake8-mutable or ruff check. |

#### Documentation

| Rule | Detail | Enforcement |
|---|---|---|
| **ML algorithm docstrings** | Every function that implements or wraps a machine learning algorithm must have a docstring explaining the algorithm, why it was chosen, its assumptions, and its limitations for the ALR context. | Code review. CI checks via pydocstyle or ruff with docstring rules. |
| **Module-level docstrings** | Every Python module file must have a module-level docstring. | pydocstyle enforcement. |

#### I/O and Logging

| Rule | Detail | Enforcement |
|---|---|---|
| **Use `pathlib` for file paths** | Use `pathlib.Path` for all filesystem operations. Never use `os.path.join`, string concatenation, or raw strings for paths. | flake8-use-pathlib or ruff rule. |
| **Handle I/O exceptions specifically** | Every I/O operation must be wrapped in `try`/`except` with specific exception types (`FileNotFoundError`, `PermissionError`, `OSError`). No bare `except:` clauses. | Code review + ruff exception rules. |
| **Structured logging** | Use `structlog` or the standard `logging` module. Never use `print()`. Log at appropriate levels: `debug` for diagnostics, `info` for normal operations, `warning` for recoverable issues, `error` for failures. | CI blocks `print()` in non-script files. |

#### Additional Python Rules

- **Virtual environment:** All development must use a pinned `requirements.txt` and `pyproject.toml` with exact versions. CI installs from lock file.
- **Data interchange:** All data exchanged between Python and Rust must use Arrow IPC via `pyarrow`. No custom serialization formats.
- **Testing:** Use `pytest` with `pytest-benchmark` for performance tests. Test files must mirror the module structure under `tests/`.
- **Memory:** Large datasets must be processed in streaming fashion where possible. Materializing full datasets in memory requires architecture team approval.
- **NumPy/Pandas:** Use numpy/pandas for numerical operations. Prefer polars for large datasets when performance is critical (with justification in TDR).

### 3.3 TypeScript / SolidJS Rules (Visualization / User Layer)

The TypeScript codebase provides the user interface, dashboards, and interactive visualizations using SolidJS and D3.

#### Framework and State Management

| Rule | Detail | Enforcement |
|---|---|---|
| **No direct DOM manipulation** | Outside of D3/Observable Plot visualization components, no code may manipulate the DOM directly. All UI updates must go through SolidJS reactivity. | ESLint rule `no-direct-dom-manipulation`. Code review. |
| **SolidJS signals/stores only** | State management must use SolidJS `createSignal`, `createStore`, or `createResource`. No Redux, Zustand, or external state management libraries. | ESLint rule preventing non-Solid state imports. |
| **Strict TypeScript mode** | `tsconfig.json` must set `strict: true`. This enables `strictNullChecks`, `noImplicitAny`, `strictFunctionTypes`, etc. | CI `tsc --noEmit` must pass. |

#### Type Safety

| Rule | Detail | Enforcement |
|---|---|---|
| **No `any` types without approval** | Every use of `any` must be approved by the architecture team in the PR description. Use `unknown` when the type is genuinely not known, and narrow with type guards. | ESLint rule `no-explicit-any` set to error. |
| **Prefer `interface` over `type`** | Use `interface` for object shapes that may be extended. Use `type` for unions, intersections, and primitive aliases. | ESLint `@typescript-eslint/consistent-type-definitions`. |

#### Accessibility and Styling

| Rule | Detail | Enforcement |
|---|---|---|
| **Accessibility attributes required** | Every interactive element must have appropriate `aria-*` attributes. Non-interactive decorative elements must have `aria-hidden="true"`. | ESLint plugin `jsx-a11y` rules set to error. CI a11y audit. |
| **CSS-in-JS with scoped styles** | Use SolidJS scoped styles or CSS modules. No global CSS mutations. Global theme variables are defined in a single `theme.css` file. | Code review. CSS linter prevents global selector overrides. |

#### Additional TypeScript Rules

- **D3 usage:** D3 must be used only for rendering (scales, axes, shapes). Data processing and state logic must remain in SolidJS reactive primitives.
- **Bundle size:** Import individual D3 modules (e.g., `d3-scale`, `d3-shape`) rather than the full `d3` package. ESLint restricts full `d3` import.
- **Error boundaries:** Every top-level component must have a SolidJS `ErrorBoundary` to prevent UI crashes from propagating.
- **Web Workers:** CPU-intensive computation (e.g., filtering large datasets) must be offloaded to Web Workers.
- **Testing:** Use `vitest` for unit tests and `playwright` for E2E tests. Accessibility tests with `axe-playwright` are required on every view.

---

## 4. Module Boundary Rules

These rules govern how modules interact with each other and with the system infrastructure.

### 4.1 Implementation Must Match Specification

A module's implementation must conform exactly to its Module Design Specification (MDS), found in the corresponding `MODULE_<NAME>.md` document.

- Every function, type, and component documented in the MDS must be present in the implementation.
- No undocumented public API may be added without a corresponding MDS update, which requires a TDR.
- Performance characteristics (latency, throughput, memory usage) must meet the targets in the MDS.

**Enforcement:** Traceability checks in CI verify that every public symbol in code has a corresponding entry in the MDS. Code review validates behavioral compliance.

### 4.2 No Direct Access to Another Module's Owned State

A module must never read or write another module's owned state categories directly through the State Repository.

- If a module needs data owned by another module, it must read from the shared/observable state categories that the owning module publishes.
- The owning module determines which state categories are readable by other modules, as defined in its contract (`RUNTIME_CONTRACTS.md`).
- Cross-module data sharing must go through the State Repository — never through direct function calls, shared memory, or file-based handoff.

**Enforcement:** The State Repository validates all read and write operations against the access control matrix defined in `STATE_FLOW.md`. Tests verify unauthorized access is rejected.

### 4.3 No Implementing Non-Responsibilities

Every MDS includes a "Non-Responsibilities" section. A module must not implement functionality listed as a non-responsibility of another module, nor may it implement functionality that is listed as its own non-responsibility.

- If a developer believes a module should take on a new responsibility, they must open a TDR, update the relevant MDS, and obtain approval.
- Workarounds that re-implement another module's responsibility in a different way are prohibited.

**Enforcement:** Code review verifies that every new feature aligns with the MDS responsibilities of the modules involved. Architecture traceability checks confirm no responsibility overlap.

### 4.4 Read from State Repository, Never from Another Module

When a module needs data from another module, it reads from the State Repository. Direct calls to another module's functions for data retrieval are prohibited.

- This applies even if both modules are in the same language and the same process.
- The only exception is intra-module communication within a single module's internal sub-components.

**Enforcement:** Static code analysis identifies cross-module function calls that bypass the State Repository. Integration tests verify all inter-module data flows through approved channels.

### 4.5 Dependencies Must Follow the Dependency Map

Module dependencies must follow the direction specified in `MODULE_DEPENDENCY_MAP.md`.

- Circular dependencies between modules are prohibited.
- A module must not depend on a module that, according to the dependency map, should depend on it.
- Dependency inversion (depending on abstractions rather than concrete modules) is encouraged but must still respect the approved dependency direction.

**Enforcement:** CI validates the dependency graph against `MODULE_DEPENDENCY_MAP.md` using a static analysis tool. Cycles in the graph cause CI failure.

---

## 5. Testing Rules

Testing is not optional. The ALR is a safety-critical autonomous system; untested code is assumed broken.

### 5.1 Coverage Requirements

| Test Type | Requirement | Threshold |
|---|---|---|
| **Unit tests** | Every new function must have unit tests covering normal paths, edge cases, and error paths. | Line coverage ≥ 85% per module. Branch coverage ≥ 75% per module. |
| **Regression tests** | Every bug fix must include a test that reproduces the bug before the fix and passes after. The test must be committed in the same PR as the fix. | 100% of resolved bugs have regression tests. |
| **Contract tests** | Every runtime contract (35 total) must have a contract test that verifies the contract's preconditions, postconditions, and invariants. | 100% contract coverage. CI runs contract tests on every commit. |
| **State machine tests** | Every legal state transition must have a test that verifies the transition is accepted and produces the correct resulting state. Every illegal transition must have a test that verifies it is rejected. | 100% transition coverage. Test matrix covers all pairs of states. |
| **Integration tests** | Every cross-language boundary must have an integration test that validates data exchange, type mapping, and error propagation across the boundary. | All documented boundaries covered. Cross-language CI pipeline. |

### 5.2 Performance Testing

| Rule | Detail | Enforcement |
|---|---|---|
| **Benchmark critical paths** | Performance-sensitive code must have benchmarks. Rust uses `criterion`; Python uses `pytest-benchmark`; TypeScript uses `vitest bench`. | CI compares against baselines. >5% regression blocks merge. |
| **Memory profiling** | Memory-intensive operations must include memory usage benchmarks and leak detection. | CI runs `valgrind` (Rust) or `tracemalloc` (Python) on benchmarks. |

### 5.3 Testing Infrastructure Rules

- **Determinism:** Tests must be deterministic. Flaky tests are treated as bugs and block the CI pipeline.
- **Isolation:** Unit tests must not depend on external services, network access, or shared filesystem state. Mock or stub external dependencies.
- **Fast feedback:** Unit tests must complete in < 1 second per test. The full unit test suite must complete in < 5 minutes.
- **Test organization:** Test files must mirror the source structure. Tests for `src/pipeline/planner.rs` go in `tests/pipeline/planner_test.rs` or a `tests/` directory maintaining the same hierarchy.
- **Test naming:** Tests must follow the pattern `fn test_<function>_<scenario>()` for unit tests and `fn test_contract_<contract_name>()` for contract tests.

### 5.4 Coverage Enforcement

Test coverage must not decrease on any pull request. CI compares coverage against the base branch:

- If line coverage decreases by any amount, the PR is blocked.
- If branch coverage decreases by any amount, the PR is blocked.
- Coverage is measured per module; a decrease in one module cannot be offset by an increase in another.

---

## 6. Documentation Rules

Documentation is part of the codebase and is subject to the same review process as code.

### 6.1 Module Documentation

- Every module directory must contain a `README.md` that references its MDS specification (`MODULE_<NAME>.md`) and provides a brief overview, setup instructions, and links to related modules.
- The README must be kept in sync with the MDS. Any discrepancy between the README and the MDS is a documentation bug.

### 6.2 API Documentation

- Every public API must have doc comments. "Public API" means:
  - Rust: `pub` items in library crates.
  - Python: functions, classes, and methods not prefixed with `_`.
  - TypeScript: exported functions, components, and interfaces.
- Doc comments must describe: what the API does, its parameters (including types and constraints), its return value, any errors it can produce, and usage examples for non-trivial APIs.

### 6.3 Decision Documentation

- Every runtime decision point must have an associated explanation string. This string is consumed by the Explanation Runtime (`MODULE_EXPLANATION_GENERATOR.md`) to produce human-readable explanations of system behavior.
- Explanation strings must be declared as constants or generated by a deterministic function. They must not contain dynamic values that would leak internal state incorrectly.

### 6.4 Pull Request Documentation

Every pull request must reference, in its description or body:

1. **The MDS module(s)** affected by the change.
2. **The TDR decision(s)** that authorize the approach (if applicable).
3. **The Runtime Invariant(s)** that the change must not violate.
4. **The state categories** in the State Repository that are read or written.
5. **The impact on contracts** — which contracts are affected and whether they are changed, extended, or untouched.

A PR that does not include these references will be rejected at review.

### 6.5 Architecture Change Documentation

Architecture changes (changes to `ARCHITECTURE.md`, any `MODULE_*.md`, `RUNTIME_INVARIANTS.md`, `RUNTIME_CONTRACTS.md`, or `STATE_FLOW.md`) require:

1. A new TDR or a TDR amendment.
2. An updated architecture document submitted in the same PR as the code changes.
3. A re-freeze review by the architecture team.

Code changes that implement an architecture change must not be merged before the architecture document is updated and approved.

---

## 7. Code Review Rules

### 7.1 Mandatory Review

- All code must be reviewed. No direct commits to `main` or any release branch are permitted.
- Every PR must have at least one approval before merging.
- The PR author must not approve their own PR.

### 7.2 Cross-Layer Review

Every PR requires approval from at least one engineer on a **different team** (cross-layer review):

- Rust (Runtime) PRs must have a reviewer from Python (Knowledge) or TypeScript (Visualization).
- Python PRs must have a reviewer from Rust or TypeScript.
- TypeScript PRs must have a reviewer from Rust or Python.

This ensures that every change is comprehensible across language boundaries and that interface contracts are respected.

### 7.3 Architecture-Critical Code

PRs affecting the following areas require **runtime team lead approval** in addition to cross-layer review:

- State Repository (`MODULE_STATE_REPOSITORY.md`)
- Event Bus (`MODULE_EVENT_BUS.md`)
- Execution Engine (`MODULE_EXECUTION_ENGINE.md` and `EXECUTION_ENGINE.md`)
- State Machine (`STATE_MACHINE.md`)
- Runtime Invariants (`RUNTIME_INVARIANTS.md`)
- Runtime Contracts (`RUNTIME_CONTRACTS.md`)

### 7.4 PR Size Limit

PRs should be smaller than 400 lines when possible. Exceptions:

- Auto-generated code (protobuf, bindings, etc.) is excluded from the line count.
- Refactoring PRs that are purely mechanical (renaming, moving files) may exceed the limit with justification.
- Architecture document updates may exceed the limit.

Large PRs must be split into logical, reviewable chunks. A PR exceeding 1000 lines without a detailed justification in the description will be rejected.

### 7.5 Review Turnaround

- Target review turnaround: **< 24 hours** from request.
- Reviewers should respond within 24 hours during business days. If unable to review, they must unassign and suggest an alternative reviewer.
- Stale PRs (> 48 hours without activity) are escalated to the team lead.

### 7.6 Review Standards

Reviewers must verify:

1. **Architecture compliance** — does the code violate any of the 10 Architecture Compliance Rules?
2. **Module boundaries** — does the code access state or call functions it should not?
3. **Contracts** — are contract preconditions and postconditions maintained?
4. **Language-specific rules** — does the code follow the rules for its language?
5. **Test coverage** — are new tests present? Does coverage decrease?
6. **Documentation** — are doc comments, READMEs, and PR references complete?
7. **Security** — are there any injection risks, credential leaks, or unsafe data handling?

---

## 8. CI and Build Rules

### 8.1 CI Pipeline Stages

Every commit to any branch (except `[skip ci]` annotated commits) triggers the CI pipeline:

| Stage | Tools | Blocking |
|---|---|---|
| Lint | Clippy (Rust), Ruff (Python), ESLint (TS) | Yes |
| Format | rustfmt, black, prettier | Yes |
| Type check | cargo check (Rust), mypy (Python), tsc (TS) | Yes |
| Unit tests | cargo test, pytest, vitest | Yes |
| Contract tests | Custom framework (language-specific) | Yes |
| State machine tests | Custom framework | Yes |
| Integration tests | Cross-language test harness | Yes |
| Coverage | tarpaulin (Rust), coverage.py (Python), c8 (TS) | Yes |
| Benchmarks | criterion, pytest-benchmark, vitest bench | Warning (regressions block) |
| Dependency audit | cargo-audit, pip-audit, npm audit | Yes |
| Architecture checks | Custom static analysis | Yes |

### 8.2 Build Rules

- **Reproducible builds:** All builds must be reproducible from source. No build artifacts committed to the repository.
- **Deterministic compilation:** The same commit must produce the same binary. Use pinned toolchain versions in `rust-toolchain.toml`, `.python-version`, and `.nvmrc`.
- **Incremental builds:** The build system must support incremental compilation. CI caches build artifacts between runs.

### 8.3 Pre-Commit Hooks

The repository provides pre-commit hooks (via `pre-commit` framework) that run:

- Linting and formatting checks on staged files.
- Type checking (fast, scope-limited).
- A check for debug artifacts (`dbg!`, `print`, `console.log`, `debugger`).

These hooks are mandatory for all contributors. They are installed via `pre-commit install` after cloning.

---

## 9. Enforcement

These guidelines are enforced through three complementary mechanisms:

### 9.1 CI Enforcement (Automated)

The CI pipeline enforces everything that can be automated:

- Compilation, linting, formatting, type checking — **fail on error**.
- Test execution and coverage thresholds — **fail below threshold**.
- Benchmark regressions — **fail on >5% regression**.
- Dependency audits — **fail on any vulnerability**.
- Architecture checks — **fail on cross-module boundary violations, unauthorized state access, illegal dependency directions**.
- Language-specific rules — **fail on `unsafe` without approval, `unwrap` in production, untyped signatures, etc.**

### 9.2 Code Review Enforcement (Manual)

Code review enforces everything that requires human judgment:

- Architecture compliance (Rules 1–10).
- Module boundary compliance.
- Contract correctness and completeness.
- Documentation quality and completeness.
- Algorithmic and design appropriateness.
- Cross-layer communication patterns.

### 9.3 Sprint Quality Gates (Process)

Sprint quality gates enforce broader concerns:

- **Testing completeness** — are all modules at or above coverage thresholds? Are contract tests passing?
- **Performance budgets** — are benchmarks within 5% of baseline? Are memory profiles within limits?
- **Technical debt** — is the number of outstanding lint warnings, test skips, and `TODO` comments within acceptable limits?

### 9.4 Phase Gates (Milestone)

At each project phase (Alpha, Beta, Release Candidate, Production), a phase gate review enforces:

- **Integration completeness** — all cross-language boundaries integrated and tested.
- **Runtime invariants** — all 40 invariants verified through automated testing.
- **Scenario completion** — all execution scenarios from `EXECUTION_SCENARIOS.md` pass.
- **Quality attribute achievement** — latency, throughput, reliability, and security targets met.

---

## 10. Consequences of Violation

Violations are classified into three severity levels.

### 10.1 Minor Violation

**Examples:** Missing doc comment, formatting inconsistency, non-structural lint warning, slightly insufficient test coverage.

**Consequence:** PR is blocked until the violation is fixed. The fix can be a follow-up commit on the same PR.

**Notification:** PR comment from CI or reviewer.

### 10.2 Major Violation

**Examples:** Module boundary crossing (accessing another module's owned state), contract break (violating a precondition or postcondition), missing required test type, untested cross-language boundary, PR missing required documentation references.

**Consequence:** PR is rejected. The change cannot be merged until the violation is resolved and the PR passes re-review. An architecture review escalation is triggered to assess whether the violation indicates a systemic issue.

**Notification:** Reviewer blocks the PR with a detailed explanation. The architecture team is notified via the #architecture Slack channel (or equivalent).

**Tracking:** The violation is logged in a centralized register. Repeated major violations from the same contributor result in mandatory architecture training.

### 10.3 Critical Violation

**Examples:** Violating any of the 10 Architecture Compliance Rules (§2), breaking a runtime invariant, making an unauthorized architecture change, introducing a safety vulnerability, checkpoint inconsistency that reaches production.

**Consequence:**

1. **Immediate revert** — the commit(s) causing the violation are reverted from all branches. No discussion.
2. **Root cause analysis** — the contributor and their team lead must produce a root cause analysis within 24 hours, identifying why the violation occurred and how the process failed to catch it.
3. **Process improvement** — the architecture team reviews the RCA and implements process changes to prevent recurrence. This may include additional CI checks, review checklist updates, or documentation changes.
4. **Escalation** — the violation is reported to the project steering committee.

**Notification:** Emergency notification to the architecture team, project lead, and all team leads. A public post-mortem is scheduled within 48 hours.

**Tracking:** Critical violations are tracked as project-level incidents. The resolution is documented in a Critical Violation Report, stored in the `docs/incidents/` directory.

---

## 11. Architecture Traceability

These engineering guidelines exist within a traceability chain that connects every engineering decision back to the project's foundational documents. This section explains how the chain works and how developers can trace any rule back to its origin.

### 11.1 The Traceability Chain

```
PROJECT_VISION.md
    ↓
CORE_PHILOSOPHY.md
    ↓
ARCHITECTURE.md
    ↓
RUNTIME_INVARIANTS.md ←── RUNTIME_CONTRACTS.md
    ↓                              ↓
MODULE_<NAME>.md (32 MDS files)    ↓
    ↓                              ↓
IMPLEMENTATION_PRINCIPLES.md       ↓
    ↓                              ↓
ENGINEERING_GUIDELINES.md  ←───────┘
    ↓
Code Implementation
```

### 11.2 Tracing a Rule

Every rule in this document can be traced to a higher-level principle or constraint. For example:

**Rule 6 — No Runtime Action Outside the Execution Engine State Machine**

1. **Vision** (`PROJECT_VISION.md`): The ALR must be a safe, predictable autonomous system.
2. **Philosophy** (`CORE_PHILOSOPHY.md`): Safety Through Predictability — the system must always be in a known state.
3. **Architecture** (`ARCHITECTURE.md`): The Execution Engine is the sole controller of runtime state.
4. **Invariant** (`RUNTIME_INVARIANTS.md`, Invariant #7): "The system must be in a known state at all times."
5. **Contract** (`RUNTIME_CONTRACTS.md`, Module `execution_engine`): "EE guarantees that all state transitions follow the documented state machine."
6. **MDS** (`MODULE_EXECUTION_ENGINE.md`): "The Execution Engine validates every action against the state machine and rejects illegal transitions."
7. **Implementation Principle** (`IMPLEMENTATION_PRINCIPLES.md`, Principle #4): "Correctness over performance."

### 11.3 Making the Traceability Concrete

When writing code, a developer should be able to answer:

- **Why must I do it this way?** — Because the architecture mandates it to maintain invariants.
- **What happens if I don't?** — Refer to §10 (Consequences of Violation).
- **Where is the authority for this rule?** — The architecture document chain above.

Pull request descriptions must include the traceability references (§6.4). Reviewers must verify that the code is consistent with the referenced documents.

### 11.4 Traceability Matrix

A complete traceability matrix is maintained in `TRACEABILITY_MATRIX.md`, mapping:

- Each of the 40 runtime invariants → the modules that enforce them.
- Each of the 35 runtime contracts → the modules that participate in them.
- Each architecture compliance rule → the invariants and contracts it protects.
- Each language-specific rule → the architectural concern it addresses (safety, performance, maintainability).
- Each test type → the risk it mitigates.

---

## 12. Appendix A — Quick Reference Card

### The Ten Absolute Rules

| # | Rule | Violation Level |
|---|---|---|
| 1 | No direct subsystem-to-subsystem calls | Critical |
| 2 | No module writes to state it does not own | Critical |
| 3 | No cross-language direct calls | Critical |
| 4 | No skipping the Event Bus | Critical |
| 5 | No OEDEO bypass | Critical |
| 6 | No runtime action outside EE state machine | Critical |
| 7 | No visualization mutates runtime state | Critical |
| 8 | No KE executes runtime tasks | Critical |
| 9 | No offline feature requires internet | Critical |
| 10 | No checkpoint without consistency verification | Critical |

### Language Rule Summary

| Concern | Rust | Python | TypeScript |
|---|---|---|---|
| Safety | No `unsafe` without approval | Type annotations required | Strict mode, no `any` |
| Errors | No `unwrap`/`expect`/`panic!` | Specific exception handling | Error boundaries |
| Logging | `tracing` crate | `structlog` or `logging` | Console only in dev |
| I/O | `std::fs` with `anyhow` | `pathlib`, typed exceptions | Fetch via typed API |
| State | No global mutable state | No global state | Signals/stores only |
| Documentation | `///` on all `pub` items | Docstrings on ML code | JSDoc on exports |
| Performance | Criterion benchmarks | pytest-benchmark | vitest bench |

### Testing Minimums

- **Per function:** Unit tests (normal, edge, error paths).
- **Per bug fix:** Regression test reproducing the bug.
- **Per contract:** Contract test (pre/post/invariant verification).
- **Per state transition:** State machine test (legal + illegal).
- **Per language boundary:** Integration test (data exchange + error handling).

### PR Checklist for Developers

- [ ] Does this change violate any of the 10 absolute rules? (Must be NO.)
- [ ] Does this change touch state categories I do not own? (Must be NO.)
- [ ] Are cross-language communications going through approved channels (Arrow IPC, Event Bus, State Repository)?
- [ ] Are new functions covered by unit tests?
- [ ] Are existing coverage thresholds maintained?
- [ ] Are doc comments present on all new public APIs?
- [ ] Are explanation strings defined for new decision points?
- [ ] Does the PR description reference: MDS module(s), TDR(s), Invariant(s), state categories?
- [ ] Is the PR under 400 lines? If not, is there a justification?
- [ ] Does this change require architecture document updates? If yes, are they included?

### Review Checklist for Reviewers

- [ ] Architecture compliance — verify none of the 10 absolute rules are violated.
- [ ] Module boundaries — verify no unauthorized state access or cross-module calls.
- [ ] Contracts — verify pre/post conditions and invariants are maintained.
- [ ] Language rules — verify compliance with Rust/Python/TypeScript rules.
- [ ] Tests — verify new tests exist, coverage has not decreased, types are correct.
- [ ] Documentation — verify doc comments, README alignment, PR references.
- [ ] Security — verify no injection, credential, or data-handling issues.
- [ ] Performance — verify benchmarks if applicable, check for hot-path regressions.

---

> **End of ENGINEERING_GUIDELINES.md**
>
> These guidelines are reviewed at every phase gate and updated when new TDRs introduce architectural changes. The current version is frozen for the duration of the implementation phase. Questions or exceptions should be directed to the architecture team via a TDR proposal.

---

*Last updated: 2026-07-05 | Version 1.0.0 | Frozen by Architecture Team*
