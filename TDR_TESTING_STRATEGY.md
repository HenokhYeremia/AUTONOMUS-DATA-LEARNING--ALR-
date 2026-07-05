# TDR: Testing Strategy — Autonomous Learning Runtime (ALR)

| Field | Value |
|---|---|
| **TDR ID** | TDR-004-TESTING |
| **Status** | Proposed |
| **Date** | 2026-07-05 |
| **Owner** | ALR Architecture Team |
| **Approvers** | Runtime, Knowledge, User Interface Architects |
| **Supersedes** | — |

---

## 1. Context

The Autonomous Learning Runtime (ALR) is a multi-language system composed of three primary language ecosystems, each with distinct performance, safety, and expressiveness characteristics. The runtime layer is implemented in Rust for deterministic execution and hardware-near control; the knowledge layer uses Python for rapid data-science iteration and library ecosystem access; the user layer uses TypeScript for type-safe interactive front-end development. These three layers communicate over well-defined IPC boundaries: Arrow-format in-memory columnar data and ZMQ message channels for command and event passing.

The architecture imposes several non-negotiable constraints that directly shape the testing strategy. First, the runtime is **deterministic by design** — given the same input and the same persistent state, every execution path must yield identical output. This determinism is not aspirational; it is enforced by architectural invariant 11 ("Runtime determinism"), formal contract C-17 ("Deterministic replay"), and the 26-category state ownership model that prevents uncontrolled mutable aliasing. Second, the **OEDEO loop** (Observe–Evaluate–Decide–Execute–Observe) governs all runtime activity, and every phase of the loop is independently testable through well-defined phase entry and exit gates. Third, the system defines **40 immutable invariants** and **35 formal contracts** that serve as both design constraints and verifiable test oracles. Finally, the system incorporates a **formal state machine with 13 enumerated states and documented legal/illegal transition matrices**, enabling model-based testing of all reachable state configurations.

These constraints collectively mean that testing is not an afterthought bolted onto implementation — it is a first-class architectural concern. Every module's Module Design Specification (MDS) includes a "Testability Objectives" section enumerating the properties that must be verified at each level of the testing pyramid. The runtime is built to be observable and auditable: all state transitions emit structured events, all IPC messages are schema-validated at the boundary, and the checkpoint subsystem records a complete snapshot of the 26 state categories at configurable intervals.

This Technology Decision Record (TDR) establishes the testing strategy, tool selection, process architecture, and traceability mechanisms that will govern all testing activities across the ALR codebase. It is an architectural decision record — it does not prescribe implementation details, test case contents, or CI pipeline YAML. Those concerns belong in implementation plans and operational runbooks.

---

## 2. Requirements

### 2.1 Functional Requirements

| ID | Requirement | Rationale |
|---|---|---|
| **T-R1** | Every function in every language must have at least one unit test exercising its happy path. | Baseline coverage prevents trivial regressions. |
| **T-R2** | All 40 immutable invariants must be checked automatically after every state mutation in test builds. | Invariant violations are architectural errors that must be caught before deployment. |
| **T-R3** | All 35 formal contracts must be verified by contract tests that exercise each contract's preconditions, postconditions, and invariant clauses. | Contracts are the executable specification of the system; they must be validated. |
| **T-R4** | The 13-state state machine must be tested for all legal transitions and all illegal transitions must be rejected with defined error codes. | State safety is critical; illegal transitions can cause unrecoverable corruption. |
| **T-R5** | Determinism must be verified by replay tests: the same input sequence applied twice must produce identical output and state. | Determinism is the foundational property of the runtime. |
| **T-R6** | IPC boundary tests must verify Arrow schema compatibility and ZMQ message format correctness between Python and Rust. | Schema mismatch is the most common cross-language integration failure mode. |
| **T-R7** | Eight end-to-end execution scenarios (defined in EXECUTION_SCENARIOS.md) must pass in their entirety before any release. | Scenarios represent real usage patterns and are the ultimate validation. |
| **T-R8** | Recovery after process kill must restore the last consistent checkpoint with no data loss. | Crash resilience is a hard requirement for unsupervised operation. |
| **T-R9** | Full-stack scenarios (TypeScript → Python → Rust → TypeScript) must be tested as integrated workflows. | User-visible behavior is the sum of all layers working together. |
| **T-R10** | Accessibility compliance (WCAG 2.1 AA minimum) must be verified automatically. | Legal and ethical requirement for user-facing software. |

### 2.2 Non-Functional Requirements

| ID | Requirement | Target |
|---|---|---|
| **T-NF1** | Unit test suite must complete in under 2 minutes for Rust, under 1 minute for Python, under 30 seconds for TypeScript. | Fast feedback during development. |
| **T-NF2** | Full CI pipeline (all tests + benchmarks) must complete in under 30 minutes. | Practical merges-per-day velocity. |
| **T-NF3** | Property-based tests must run at least 1,000 iterations per property per commit. | Adequate random exploration while staying within CI budget. |
| **T-NF4** | Performance benchmarks must detect regressions of ≥5% with 95% statistical confidence. | Meaningful performance guarding without noise-induced failures. |
| **T-NF5** | Tests must be reproducible across Windows (dev), Linux (CI), and macOS (contributor) environments. | Platform portability is a stated project goal. |

### 2.3 Constraints

- **C1:** No test may require network access to external services unless explicitly marked as an integration test.
- **C2:** Tests must not share global mutable state unless that state is part of the system under test and properly isolated.
- **C3:** All test tooling must be open-source with permissive licenses (MIT, Apache 2.0, BSD).
- **C4:** No virtualization or container requirement for local test execution; the full suite must run natively on developer machines.
- **C5:** Test artifacts (logs, snapshots, profiles) must be storable in <500 MB for a full CI run.

---

## 3. Testing Levels

The testing strategy follows a four-tier pyramid customized for the ALR's multi-language architecture: **Rust Layer**, **Python Layer**, **TypeScript Layer**, and **Cross-Cutting** concerns that span languages and subsystems. Each tier is described with its scope, tooling, coverage targets, and integration point with the rest of the pyramid.

---

### 3.1 Rust Layer (Runtime + Hardware Interface)

Rust is the language of the deterministic runtime and the hardware adaptation layer. It is responsible for the OEDEO loop execution, state machine transitions, checkpointing, IPC communication, and hardware resource management. Because this layer is the foundation on which correctness guarantees rest, it carries the heaviest testing burden.

#### 3.1.1 Unit Tests

Every public and private function in the runtime codebase must be accompanied by at least one unit test exercising its documented behavior. The testing framework is `cargo test` with the standard Rust test harness. Unit tests are co-located with source files in `#[cfg(test)]` modules, following Rust community conventions.

**Scope:** All crates under `runtime/`, `hardware/`, `ipc/`, `state-machine/`, `checkpoint/`, and `oedeo-loop/`.

**Coverage target:** ≥85% line coverage for production code, measured with `cargo-tarpaulin` or `grcov`.

**Tooling:** `cargo test` (built-in), `cargo-tarpaulin` (coverage), `cargo-nextest` (test runner with improved scheduling and output).

**Notable:** Because the runtime enforces a strict ownership model (26 state categories, each with a single owning module), unit tests can instantiate state objects directly without requiring the full runtime bootstrap. This is an explicit architectural affordance: the state ownership model is designed to make isolated unit testing feasible.

#### 3.1.2 Contract Tests

Contract tests verify that the 35 formal contracts are upheld at runtime. Each contract is expressed as a set of preconditions, postconditions, and invariants. The contract test harness executes every operation through a proxy that evaluates contract clauses before and after each function call.

**Mechanism:** A procedural macro `#[checked_contract]` (or a wrapper trait) inserts contract-checking code in test builds. Production builds elide these checks for performance, but they are always present in debug builds and test builds.

**Scope:** Every API boundary that has an associated formal contract, including IPC send/receive, state transitions, checkpoint load/store, and OEDEO phase gates.

**Tooling:** Custom harness using `cargo test` with `cfg(test)`-gated contract evaluation. Assertion failures produce structured output indicating which contract clause was violated and the current state snapshot.

**Integration:** Contract tests are a superset of unit tests — every unit test implicitly runs contract checks if the functions under test are annotated.

#### 3.1.3 State Machine Tests

The system defines a formal state machine with 13 states: `Idle`, `Observing`, `Evaluating`, `Deciding`, `Executing`, `Checkpointing`, `Recovering`, `Degraded`, `Maintenance`, `Updating`, `Sleeping`, `Error`, and `Terminated`. The transition matrix enumerates all legal transitions (e.g., `Observing → Evaluating` is legal; `Idle → Executing` is illegal) and the error codes that must be produced for illegal transitions.

**Approach — Model-Based Testing:** The state machine is first modeled declaratively in terms of states, events, guards, and transitions. This model is then used by `stateright` to automatically generate test sequences that explore all reachable state configurations. For each generated sequence, the test harness verifies:

1. That the transition actually occurs (the state machine is in the expected post-transition state).
2. That the event payload is correctly processed.
3. That any guards (preconditions) are evaluated correctly.
4. That illegal transitions produce the correct error code (defined in `ERROR_CODES.md`).

**Manual Transition Matrix Tests:** In addition to model-based generation, a hand-authored transition matrix test enumerates every possible (current_state, event) pair and asserts the expected outcome. This serves as documentation, a safety net for corner cases the model might miss, and a regression check if the state machine is modified.

**Coverage target:** 100% of legal transitions tested, 100% of illegal transitions tested for correct error rejection.

**Tooling:** `stateright` for model-based test generation, supplemented by hand-authored matrix tests in a single `state_machine_tests.rs` file.

#### 3.1.4 Integration Tests

Integration tests exercise interactions between two or more runtime modules without involving the Python or TypeScript layers. These tests are compiled as separate binary targets in `tests/` directories at the workspace level.

**Scenario examples:**
- Scheduler → Execution Engine → Checkpoint: Submit a goal, observe OEDEO execution, verify that a checkpoint was created.
- State Machine → IPC Sender: Transition through states and verify that IPC notifications are emitted as events.
- Hardware Adapter → Memory Manager: Allocate a hardware buffer, transfer data, verify the memory manager tracks the allocation.

**Tooling:** `cargo test` with integration test targets. Each integration test uses the real runtime bootstrap with mock hardware adapters (or hardware-in-the-loop when available).

**Coverage target:** ≥70% of public module API combinations.

#### 3.1.5 Scenario Tests

Scenario tests are pre-defined end-to-end execution sequences drawn from `EXECUTION_SCENARIOS.md`. Each scenario specifies the initial state, the input sequence, the expected output, and the expected final state. Scenarios are version-controlled and reviewed by the architecture team.

**The 8 scenarios include:**
1. **Cold start and graceful shutdown:** Start the runtime, enter Idle, process no goals, shut down cleanly.
2. **Single goal with known outcome:** Submit a simple goal, observe the OEDEO loop, verify the expected strategy is executed.
3. **Multi-goal prioritization:** Submit three goals with different priority levels, verify the runtime processes them in priority order.
4. **Checkpoint and restart:** Execute partway through a goal, trigger a checkpoint, kill and restart the runtime, verify resumption.
5. **Recovery from corrupted checkpoint:** Inject a byte-level corruption into a checkpoint file, start the runtime, verify it detects corruption and falls back to the last good checkpoint.
6. **Hardware adapter failure:** Simulate a hardware adapter timeout during the Execute phase, verify the runtime transitions to Degraded and retries.
7. **IPC schema version mismatch:** Connect a Python component using an older IPC schema, verify the runtime rejects the connection with a clear schema-version error.
8. **Long-running execution with periodic checkpoints:** Run a goal that requires 1,000 OEDEO iterations, verify checkpoints are created at the configured interval and the final output is correct.

**Tooling:** Each scenario is a Rust integration test (`tests/scenarios/`) that uses the runtime test harness (`RuntimeTestHarness`) to drive the runtime in a deterministic, replayable manner.

#### 3.1.6 Recovery Tests

Recovery tests are a specialized subset of scenario tests that focus on fault injection and recovery verification. They use the `RuntimeTestHarness` with failure injection points.

**Failure modes tested:**
- Process kill at each of the 13 states (verify checkpoint restore on restart).
- Hardware adapter timeout (verify Degraded state entry and retry logic).
- Memory allocation failure (verify graceful degradation with `Try` semantics).
- IPC disconnection (verify the runtime detects the disconnection and re-establishes the link).
- Corrupted checkpoint data (verify CRC check and fallback).
- State machine guard violation (verify the illegal transition is rejected before the guard is evaluated).

**Tooling:** Custom `failure_injector` module (a test-only crate) that intercepts system calls or runtime internal calls and returns configurable error values. Recovery tests use `cargo test` with the `failure_injector` enabled via feature flag.

#### 3.1.7 Performance Benchmarks

Performance benchmarks measure the timing characteristics of the OEDEO loop, state transitions, IPC throughput, and checkpoint operations. These are not pass/fail tests in the traditional sense; they produce statistical profiles that are compared against baseline values.

**Key benchmarks:**
- OEDEO cycle latency (p50, p95, p99) — measured from phase gate entry to phase gate exit.
- State transition latency for each legal transition.
- IPC message round-trip time (Rust → Python → Rust).
- Checkpoint serialization and deserialization throughput.
- Hardware adapter read/write latency.

**Tooling:** `criterion.rs` for microbenchmarks, `pprof` (flamegraph) for CPU profiling, and custom timing harnesses for OEDEO-level measurements. Benchmarks are run on dedicated hardware (or in isolation) to minimize noise.

**Regression detection:** A GitHub Actions workflow compares benchmark results against the `main` branch baseline. A regression of ≥5% with p < 0.05 triggers a workflow alert (non-blocking, as noise can cause false positives).

---

### 3.2 Python Layer (Knowledge)

The Python layer implements the Knowledge Engine: dataset discovery, profiling, rule generation, scoring, ranking, and recommendation explanation. It is written in Python to leverage the scientific Python ecosystem (NumPy, Pandas, scikit-learn, etc.).

#### 3.2.1 Unit Tests

Every public and private function in the Python codebase is tested with `pytest`. Unit tests are co-located with source modules in parallel `tests/` directories. Mocking is used for external dependencies (filesystem, IPC, database).

**Scope:** All modules under `knowledge/`, including `discovery/`, `profiler/`, `rules/`, `scoring/`, `ranking/`, `explainer/`, and `ipc/`.

**Coverage target:** ≥80% line coverage, measured with `pytest-cov`.

**Tooling:** `pytest`, `pytest-cov`, `pytest-mock`, `pytest-xdist` (parallel execution).

#### 3.2.2 Property Tests

Property tests use the `hypothesis` library to generate a wide variety of dataset profiles and verify that the Knowledge Engine maintains its invariants — specifically, that identical profiles always produce identical recommendations (determinism property) and that scores are bounded in [0.0, 1.0] (range property).

**Example properties:**
- **Determinism:** For any dataset profile `P`, executing the pipeline twice produces identical strategy rankings.
- **Score boundedness:** For any dataset profile `P`, all strategy scores are in the interval [0.0, 1.0].
- **Rank stability:** If strategy A scores higher than strategy B for profile P, changes to unrelated columns in P do not reverse the ranking of A and B.
- **Schema tolerance:** The pipeline never crashes on any schema that satisfies the minimum column requirements (defined in the schema spec).

**Tooling:** `hypothesis` with `pytest`. Hypothesis strategies are defined in `tests/strategies/` and reused across test modules.

#### 3.2.3 Integration Tests

Integration tests exercise the full Knowledge Engine pipeline end-to-end within the Python process boundary: discovery → profile → rules → scores → rank → explain. These tests use pre-bundled dataset fixtures (small, synthetic datasets committed to the repository) so they are deterministic and network-independent.

**Coverage target:** Each of the 8 execution scenarios from EXECUTION_SCENARIOS.md that involve knowledge processing must be tested as Python integration tests.

**Tooling:** `pytest` with fixture files stored in `tests/fixtures/datasets/`. Fixture datasets are version-controlled and documented.

#### 3.2.4 Regression Tests

Regression tests ensure that the Knowledge Engine's recommendations are stable across versions. A set of canonical dataset profiles and their expected strategy rankings is maintained in a version-controlled JSON file. Each regression test runs the pipeline, compares the output to the canonical ranking, and reports any differences.

**Purpose:** Prevent silent behavior changes when refactoring or upgrading dependencies. Differences are flagged for human review — they may indicate a desired improvement or a regression.

**Tooling:** `pytest` with JSON diffing using `deepdiff`. Differences are summarized in the test output and optionally posted as a CI artifact.

#### 3.2.5 Scenario Tests

Python scenario tests replicate the full Knowledge Engine pipeline for each of the 8 execution scenarios, using the same scenario definitions as the Rust layer. These tests verify that the Knowledge Engine produces the correct strategy recommendations for each scenario's dataset.

**Tooling:** `pytest` with shared scenario definitions imported from a common `alr_scenarios` package (or a YAML/JSON file shared between Rust and Python).

---

### 3.3 TypeScript Layer (User Interface)

The TypeScript layer provides the user-facing interface: goal selection, strategy review, execution visualization, reflection viewer, and system administration. It is a single-page application built with a modern framework (React or similar).

#### 3.3.1 Unit Tests

Unit tests cover component logic, utility functions, hooks, and state management. Business logic extracted from components (e.g., score formatting, date parsing, state color mapping) is tested independently.

**Tooling:** `vitest` (Vite-native test runner, compatible with Jest API, significantly faster).

**Coverage target:** ≥75% line coverage for utility modules and hooks; ≥60% for component files.

#### 3.3.2 Component Tests

Component tests verify that UI components render correctly given known props, emit the correct event handlers, and display loading/empty/error states appropriately. These tests use `@testing-library/react` (or `@testing-library/vue` / `@testing-library/svelte`, depending on the framework) to query rendered DOM nodes by accessible roles.

**Scope:** Every public component in the design system. Components are tested in isolation with mocked child components and mocked IPC state.

**Tooling:** `@testing-library/react` (or equivalent), `vitest`, `jsdom` for DOM emulation.

#### 3.3.3 Visualization Tests

Visualization tests verify that D3/Plot charts render the correct visual elements given known data. Because visual rendering is inherently hard to assert programmatically, these tests use snapshot-based comparison: the SVG output of a visualization is compared against a stored reference SVG. Changes are flagged for human review.

**Scope:** All visualization components: OEDEO state flow diagram, strategy comparison chart, execution timeline, score distribution histogram, checkpoint timeline.

**Tooling:** Custom snapshot matchers for `vitest` that compare SVG structure (normalized to ignore non-deterministic attributes like element IDs). Reference snapshots are committed to the repository.

#### 3.3.4 E2E Tests

End-to-end tests drive the full user workflow using a headless browser connected to a running ALR instance (either a local development instance or a CI-deployed test instance). The tests simulate user actions (clicking, typing, navigating) and verify that the UI updates correctly.

**Workflows tested:**
- Goal selection → strategy review → execution launch → execution view → reflection.
- Checkpoint restore confirmation dialog.
- State machine visualization navigation (zoom, pan, filter).
- Error state display and recovery actions.

**Tooling:** `Playwright` for browser automation, running against Chromium (primary) and Firefox (secondary). Tests are in TypeScript and run via `vitest` configured with Playwright integration.

**CI execution:** E2E tests are run in a dedicated GitHub Actions runner that starts the full ALR stack (Rust runtime + Python knowledge engine + TypeScript UI server) before executing the Playwright test suite.

#### 3.3.5 Accessibility Tests

Accessibility tests scan rendered pages and components for WCAG 2.1 AA violations. Violations are reported as test failures, with exceptions only for known issues documented in an accessibility waiver file.

**Tooling:** `axe-core` via `@axe-core/playwright` (for E2E tests) and `jest-axe` (for component tests). Each page and each component variant is scanned.

**Standard:** WCAG 2.1 Level AA, with Level AAA targets documented as stretch goals.

---

### 3.4 Cross-Cutting Tests

Cross-cutting tests span language boundaries and subsystems. They are the most expensive to write and maintain, but they provide the highest confidence that the system works as a whole.

#### 3.4.1 Contract Tests (IPC Boundary)

IPC boundary tests verify that the Python↔Rust communication contracts are upheld. These tests start a Rust runtime process (or a Rust IPC test server) and a Python test client, then exchange messages covering the full IPC message catalog.

**Verification points:**
- Arrow schema compatibility: Every IPC message type has a defined Arrow schema; the test verifies that the schema sent by one side is accepted by the other.
- ZMQ message framing: Verify that messages are correctly framed (delimiter, message type, payload length, checksum).
- Error propagation: When the Rust side returns an error code, the Python side must correctly decode it.
- Version negotiation: When the IPC protocol version differs, both sides must reject the connection and report the version mismatch.

**Tooling:** Custom test harness in Python (`pytest` with `subprocess` for launching the Rust component) and in Rust (`cargo test` with a test binary that acts as the IPC server). Communication uses the same ZMQ sockets and Arrow schemas as production.

#### 3.4.2 Full-Stack Scenario Tests

Full-stack scenario tests exercise the complete system from the user's perspective: TypeScript UI sends a goal to the Python Knowledge Engine, which processes it and returns a strategy recommendation to the TypeScript UI; the user approves it; the TypeScript UI sends the execution request to the Rust runtime (via the Python IPC bridge), which executes the strategy and returns results; the TypeScript UI renders the execution view.

**Execution:** These tests reuse the same 8 scenario definitions but execute them through the full technology stack. They are run less frequently (nightly or before releases) because they require a fully assembled environment.

**Tooling:** `Playwright` (TypeScript E2E) driving the UI against a deployed stack. The stack is assembled by a shell script or Docker Compose configuration (if Docker is available; if not, a native process-launch script).

#### 3.4.3 Performance Tests (Full Stack)

Full-stack performance tests measure end-to-end timing budgets for the complete OEDEO loop as experienced by the user. They measure the time from goal submission in the UI to the display of execution results.

**Budget targets:**
- Cold start (no prior state): <5 seconds to Idle state.
- Goal processing (simple goal): <2 seconds from submission to recommendation display.
- Goal execution (simple goal): <10 seconds from approval to result display (including one OEDEO cycle).
- Checkpoint restore: <3 seconds from process restart to Idle state.

**Tooling:** Custom performance harness that records timestamps at each layer boundary (TypeScript event, Python IPC receive, Rust OEDEO gate, Rust IPC send, Python IPC send, TypeScript render). Timestamps are correlated via a unique request ID.

#### 3.4.4 Recovery Tests (Full Stack)

Full-stack recovery tests verify that the system as a whole survives failures at any layer. They extend the Rust-layer recovery tests by also involving the Python and TypeScript layers.

**Failure scenarios:**
- Kill the Rust runtime process while the Python Knowledge Engine is mid-request; restart and verify the Python layer reconnects and the incomplete request is retried or rejected with a clear error.
- Kill the Python process while the Rust runtime is in the Execute phase; restart and verify the Rust layer detects the disconnection and re-establishes the IPC link.
- Kill the TypeScript UI; restart and verify it reconnects to the Python layer and displays the current runtime state.

**Tooling:** Shell scripts that use `taskkill` (Windows) / `kill` (Linux/macOS) to terminate processes at controlled points, then verify the system recovers correctly. Verification is done through IPC probes and UI state inspection.

---

## 4. Decision

The ALR project adopts the following testing frameworks and tools per layer:

| Layer | Framework | Property Testing | Coverage | Performance |
|---|---|---|---|---|
| **Rust** | `cargo test` (built-in) | `proptest`, `stateright` | `cargo-tarpaulin` / `grcov` | `criterion` |
| **Python** | `pytest` | `hypothesis` | `pytest-cov` | `pytest-benchmark` |
| **TypeScript** | `vitest` | — (manual property checks) | `vitest` built-in | `vitest` benchmark |
| **E2E / Browser** | `Playwright` | — | — | Playwright tracing |
| **Accessibility** | `axe-core` (via `@axe-core/playwright`, `jest-axe`) | — | — | — |
| **IPC / Cross-Layer** | `pytest` + `cargo test` (coordinated) | `hypothesis` (Python), `proptest` (Rust) | — | Custom tracing |

**Rationale for key choices:**

1. **`cargo test` over a custom test framework:** Rust's built-in test harness is mature, fast, and integrates seamlessly with the module system. Adding a second framework (e.g., `rstest`) would add complexity without commensurate benefit; `rstest` is optional and left to individual crate maintainers.

2. **`proptest` over `quickcheck`:** `proptest` provides better test-case shrinking (minimizing failing inputs), supports composable strategies, and has a more intuitive API for complex state-machine inputs. `quickcheck` is simpler but less capable for structured state.

3. **`stateright` for state machine testing:** Rather than hand-rolling a state machine test generator, `stateright` provides a verified model checker for Rust state machines. It can exhaustively explore the state space for small state machines and use heuristic search for larger spaces.

4. **`pytest` over `unittest`:** `pytest` is the de facto standard for Python testing. Its fixture system, plugin ecosystem (`pytest-cov`, `pytest-mock`, `pytest-xdist`), and parameterization support make it strictly superior to `unittest` for the Knowledge Engine's testing needs.

5. **`hypothesis` over manual property testing:** Writing property tests manually is error-prone and verbose. `hypothesis` generates test cases automatically from declarative strategies, finding edge cases a human would miss.

6. **`vitest` over `jest`:** `vitest` is API-compatible with Jest but runs 2–5× faster due to Vite's module transformation pipeline. Given the TypeScript layer's emphasis on rapid iteration, test speed is a significant factor.

7. **`Playwright` over `Cypress`:** Playwright supports multi-browser execution (Chromium, Firefox, WebKit), has better cross-platform support, and provides tracing and video recording for debugging. Cypress is Chromium-only and has a more limited API for multi-page workflows.

8. **`axe-core` over `Lighthouse`:** Lighthouse is designed for site-level audits, not component-level test integration. `axe-core` has direct integrations with Jest and Playwright, enabling accessibility checks in unit tests and E2E tests alike.

---

## 5. Key Justification

The testing strategy described in this TDR is the direct consequence of the ALR's architectural properties. Here we trace the causal chain from architecture to testing decisions:

### 5.1 Determinism Enables Deterministic Testing

Because the runtime is architecturally deterministic (invariant 11, contract C-17), every test can be written as a deterministic sequence of operations with an expected outcome. There is no need for probabilistic assertions, flaky test retries, or "wait for condition" loops. This justifies the investment in model-based state machine testing and property-based testing — determinism means the model's predictions are exact, not probabilistic.

### 5.2 Invariants Are Test Oracles

The 40 immutable invariants define what must always be true. By making invariant checking automatic in test builds (and optionally in debug builds), every test implicitly verifies the invariants. This is far more efficient than writing separate tests for each invariant — the invariants are checked thousands of times per test suite run, providing massive coverage amplification.

### 5.3 Formal Contracts Enable Contract Testing

The 35 formal contracts define precise preconditions, postconditions, and invariants for critical operations. Contract testing (Section 3.1.2) maps directly to these formal specifications. The project does not need to invest in a separate formal verification tool (e.g., Dafny or Kani) for contract checking in the near term — runtime contract checking is sufficient for the current risk profile.

### 5.4 State Machine Formalism Enables Model-Based Testing

The 13-state state machine is not merely documentation; it is a formal artifact with a defined transition matrix. Model-based testing with `stateright` leverages this formalism to automatically generate test sequences. The manual transition matrix tests (Section 3.1.3) serve as a double-check on the model and as documentation for developers modifying the state machine.

### 5.5 Module Design Specification Drives Test Scope

Each module's MDS includes a "Testability Objectives" section that specifies what must be tested and at what level. These objectives flow directly into the testing pyramid: unit tests cover per-function behavior, integration tests cover cross-module interactions, contract tests cover formal guarantees, and scenario tests cover end-to-end behavior. The MDS provides a traceability chain from architectural decisions to individual test cases.

### 5.6 Observability Enables Performance and Recovery Testing

The runtime is designed to be observable: all state transitions emit events, IPC messages carry tracing context, and the checkpoint system records complete state snapshots. These observability hooks enable performance tracing (Section 3.4.3), failure injection targeting (Section 3.1.6), and post-recovery verification (Section 3.4.4). Without built-in observability, these testing activities would require invasive instrumentation.

### 5.7 Multi-Language Architecture Requires Cross-Cutting Tests

The three-language architecture (Rust + Python + TypeScript) creates natural integration risk at the IPC boundaries. Cross-cutting tests (Section 3.4) are not optional — they are a direct response to the architectural decision to use multiple languages. The Arrow schema and ZMQ message format are the contracts that govern cross-language communication, and they are tested explicitly at the boundary.

---

## 6. Consequences

### 6.1 Positive Consequences

1. **High defect-detection probability at low isolation cost:** The pyramid structure ensures that most defects are caught by fast, cheap unit tests before they reach integration or E2E stages.

2. **Architectural compliance enforced by tests:** Contract tests and invariant checks ensure that the runtime remains compliant with its architectural constraints even as the codebase evolves.

3. **Determinism verified continuously:** Replay tests and deterministic property tests ensure that determinism is not accidentally violated by a change.

4. **State machine safety:** Model-based testing combined with manual transition matrix tests provides extremely high confidence in state machine correctness.

5. **Cross-language integration caught early:** IPC boundary tests run in the same CI pipeline as language-specific tests, catching schema mismatches before they reach full-stack testing.

6. **Accessibility compliance as a first-class concern:** axe-core integration at both the component and E2E level prevents accessibility regressions from accumulating.

7. **Performance regression visibility:** Criterion benchmarks with baseline comparison provide early warning of performance regressions without blocking merges.

### 6.2 Negative Consequences

1. **Test maintenance burden:** Maintaining contract tests, invariant checks, and model-based state machine tests requires specialized knowledge. Not all contributors will be familiar with property-based testing or model checking.

2. **CI pipeline complexity:** The multi-language, multi-stage test pipeline is more complex than a single-language pipeline. Coordinating cross-cutting tests adds orchestration overhead.

3. **Flaky recovery tests:** Recovery tests that kill processes and verify restart behavior are inherently non-deterministic at the OS level. They may require retry logic or quarantine in CI.

4. **Visualization snapshot fragility:** SVG snapshot tests for D3/Plot charts may break on non-functional changes (e.g., axis label positioning changes due to a library update). This creates maintenance overhead.

5. **E2E test environment setup:** Full-stack E2E tests require a running ALR stack, which adds setup time and resource requirements in CI.

6. **Learning curve:** Developers need to be proficient with `proptest`, `stateright`, `hypothesis`, `vitest`, `Playwright`, and `axe-core`. Onboarding new contributors takes longer.

### 6.3 Mitigations

| Negative Consequence | Mitigation |
|---|---|
| Test maintenance burden | Document patterns in CONTRIBUTOR_GUIDE.md; provide test templates in each crate; pair experienced test engineers with new contributors. |
| CI pipeline complexity | Use a build orchestrator (e.g., `just`, `make`, or GitHub Actions matrix) to manage pipeline stages; invest in pipeline visualization and alerting. |
| Flaky recovery tests | Implement a quarantine mechanism: flaky tests are moved to a nightly-only suite and tracked in the issue tracker. |
| Visualization snapshot fragility | Use SVG structure comparison (normalized) instead of string-equality comparison; approve snapshot changes through a PR review process. |
| E2E test environment setup | Provide Docker Compose files (optional) and native setup scripts with thorough documentation; run E2E tests only on merge to main and before releases. |
| Learning curve | Create a Testing Guide (TESTING.md) with examples; host regular knowledge-sharing sessions; designate test champions per language. |

---

## 7. Migration Strategy

The ALR project is new; there is no legacy test infrastructure to migrate from. This section describes the phasing of test infrastructure implementation as the codebase grows.

### Phase 1: Foundation (Weeks 1–4)

- Set up `cargo test` with `proptest` for the Rust layer.
- Set up `pytest` with `hypothesis` for the Python layer.
- Set up `vitest` for the TypeScript layer.
- Implement unit tests for all existing modules.
- Create the contract test harness (Rust proc-macro for `#[checked_contract]`).
- Create the invariant-checking harness (automated check after every state mutation in test builds).
- Write unit tests for the 13-state state machine (both legal and illegal transitions).

**Exit criteria:** All modules have ≥50% line coverage; state machine tests pass for all legal transitions and all illegal transitions.

### Phase 2: Integration (Weeks 5–8)

- Write integration tests for Rust cross-module scenarios (Scheduler → EE → Checkpoint, etc.).
- Write Python integration tests for the full Knowledge Engine pipeline.
- Implement IPC boundary contract tests with a shared test harness.
- Set up `criterion` benchmarks for OEDEO cycle timing and state transition latency.
- Implement the `failure_injector` module for recovery testing.
- Set up `stateright` model-based testing for the state machine.

**Exit criteria:** Integration tests pass for all defined module pairs; IPC boundary tests pass for the full message catalog; benchmarks produce baseline measurements.

### Phase 3: Full Stack (Weeks 9–12)

- Implement E2E tests with Playwright for the TypeScript layer.
- Implement full-stack scenario tests for the 8 execution scenarios.
- Set up `pytest-benchmark` for Python Knowledge Engine profiling.
- Set up accessibility scanning with axe-core (component + E2E).
- Implement visualization snapshot tests for D3/Plot charts.
- Set up CI pipeline with parallel test execution across languages.

**Exit criteria:** Full-stack scenario tests pass for all 8 scenarios; accessibility scan shows zero AA violations; CI pipeline completes in under 30 minutes.

### Phase 4: Hardening (Weeks 13–16)

- Implement recovery tests (process kill, checkpoint corruption, hardware failure).
- Implement full-stack performance tests with end-to-end timing budgets.
- Fuzz testing of IPC message formats (randomized message bodies).
- Stress testing (repeated OEDEO cycles, high-throughput IPC).
- Performance regression detection workflow (baseline comparison with alerting).
- Documentation: TESTING.md, CONTRIBUTOR_GUIDE.md testing section, onboarding examples.

**Exit criteria:** All recovery tests pass; full-stack performance budgets are met; stress testing reveals no state corruption or memory leaks; documentation is complete.

---

## 8. Rejected Alternatives

### 8.1 Single-Language Approach

**Rejected because:** The architecture explicitly uses three languages for distinct concerns (Rust for safety and determinism, Python for data science ecosystem, TypeScript for type-safe UI development). A single-language approach would require compromising on at least one of these concerns. The testing strategy must match the architecture, not fight it.

### 8.2 End-to-End Only Testing

**Rejected because:** Relying solely on end-to-end tests would make debugging difficult (failure localization is ambiguous), increase CI time (E2E tests are slow), and provide weak coverage of edge cases (E2E tests exercise a limited number of paths). The pyramid structure provides faster feedback and better coverage.

### 8.3 Manual Testing

**Rejected because:** Manual testing does not scale, is not reproducible, and cannot verify invariants or contracts with the rigor required for a deterministic runtime. Automated testing is the only feasible approach for the ALR's complexity level.

### 8.4 `quickcheck` Instead of `proptest`

**Rejected because:** `quickcheck` has weaker test-case shrinking and a less composable strategy API. For complex state machine inputs, `proptest`'s composable strategies and superior shrinking are essential for debugging.

### 8.5 `Cypress` Instead of `Playwright`

**Rejected because:** Cypress is limited to Chromium, does not support multi-browser testing natively, and has a more constrained API for cross-origin and multi-page workflows. Playwright's multi-browser support aligns with the project's requirement to support Windows, Linux, and macOS.

### 8.6 `Dafny` or `Kani` for Formal Verification

**Deferred because:** Formal verification tools like Dafny and Kani provide stronger guarantees than runtime contract checking, but they require significant investment in proof engineering and have a steep learning curve. The contract-testing approach (Section 3.1.2) provides a practical middle ground: it verifies contracts at test time without requiring full formal proofs. As the project matures, formal verification of critical components (state machine, IPC protocol) may be added as a complement to contract testing.

### 8.7 Property-Based Testing for TypeScript

**Deferred because:** Property-based testing libraries exist for TypeScript (`fast-check`, `jsverify`), but the TypeScript layer's primary complexity is in UI rendering and state management, not algorithmic correctness. The visualization snapshot tests and component tests cover the main risk areas. Property-based testing may be added in the future for state management logic if regressions are observed.

### 8.8 Database-Backed Test Fixtures

**Rejected because:** Database-backed fixtures introduce setup complexity, environment dependencies, and non-determinism. All test fixtures are checked into the repository as files (JSON, CSV, Arrow IPC files) to ensure deterministic, portable test execution.

---

## 9. Architecture Traceability

This TDR traces directly to the following architectural artifacts:

| Artifact | Reference | Relation |
|---|---|---|
| Architecture Decision Record: Multi-Language | ADR-003-MULTILANG | Language-specific testing tiers (Sections 3.1–3.3) |
| Immutable Invariants Specification | INVARIANTS.md | Contract tests and invariant checking (Section 3.1.2) |
| Formal Contracts Specification | CONTRACTS.md | Contract test oracle definitions (Section 3.1.2) |
| State Machine Specification | STATE_MACHINE.md | Model-based testing (Section 3.1.3) |
| State Ownership Model | STATE_OWNERSHIP.md | Unit test isolation (Section 3.1.1) |
| Module Design Specifications | MDS-* | Per-module testability objectives (all sections) |
| Execution Scenarios | EXECUTION_SCENARIOS.md | Scenario test definitions (Sections 3.1.5, 3.2.5, 3.4.2) |
| IPC Protocol Specification | IPC_SPEC.md | IPC boundary contract tests (Section 3.4.1) |
| Checkpoint Specification | CHECKPOINT_SPEC.md | Recovery test definitions (Sections 3.1.6, 3.4.4) |
| Error Code Catalog | ERROR_CODES.md | State machine error assertion values (Section 3.1.3) |
| Accessibility Standard Reference | WCAG 2.1 AA | Accessibility test criteria (Section 3.3.5) |

### 9.1 Invariant Coverage Matrix

Each of the 40 immutable invariants is tested as follows:

- **10 invariants** (state structural invariants): Checked by contract tests after every state mutation.
- **8 invariants** (determinism invariants): Verified by replay tests and property-based determinism tests.
- **6 invariants** (state machine invariants): Verified by model-based testing and transition matrix tests.
- **5 invariants** (IPC protocol invariants): Verified by IPC boundary contract tests.
- **5 invariants** (hardware invariants): Verified by hardware integration tests with failure injection.
- **4 invariants** (checkpoint invariants): Verified by checkpoint/restore recovery tests.
- **2 invariants** (performance invariants): Verified by performance benchmarks (non-blocking).

### 9.2 Contract Coverage Matrix

Each of the 35 formal contracts is mapped to at least one test level:

- **15 contracts** (runtime core): Tested at unit level and contract test level.
- **8 contracts** (IPC): Tested at IPC boundary contract test level.
- **6 contracts** (state machine): Tested at state machine test level (model-based + manual).
- **4 contracts** (checkpoint): Tested at recovery test level.
- **2 contracts** (hardware): Tested at hardware integration test level.

---

## 10. References

- [ADR-003-MULTILANG] Architecture Decision Record: Multi-Language Decision
- [Rust Testing Book] The Rust Programming Language — Testing Chapter
- [pytest Documentation] https://docs.pytest.org/
- [hypothesis Documentation] https://hypothesis.readthedocs.io/
- [proptest Documentation] https://proptest-rs.github.io/proptest/
- [stateright Documentation] https://github.com/stateright/stateright
- [criterion.rs Documentation] https://bheisler.github.io/criterion.rs/
- [vitest Documentation] https://vitest.dev/
- [Playwright Documentation] https://playwright.dev/
- [axe-core Documentation] https://www.deque.com/axe/
- [WCAG 2.1] https://www.w3.org/TR/WCAG21/

---

*End of TDR-004-TESTING*
