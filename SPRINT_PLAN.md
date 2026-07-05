# Sprint Plan — Autonomous Learning Runtime (ALR)

> **Document Type:** Engineering Execution Plan  
> **Total Duration:** 36 weeks (18 sprints × 2 weeks)  
> **Phases:** 5  
> **Architecture Baseline:** FROZEN  
> **Last Updated:** 2026-07-05

---

## Table of Contents

1. [Phase Overview](#phase-overview)
2. [Sprint 1 — Foundation](#sprint-1--foundation)
3. [Sprint 2 — State Repository + Event Bus](#sprint-2--state-repository--event-bus)
4. [Sprint 3 — Runtime Kernel + EE State Machine](#sprint-3--runtime-kernel--ee-state-machine)
5. [Sprint 4 — Scheduler + Checkpoint + Recovery](#sprint-4--scheduler--checkpoint--recovery)
6. [Sprint 5 — Dataset Discovery + Profiler](#sprint-5--dataset-discovery--profiler)
7. [Sprint 6 — Rule Evaluator + Recommendation](#sprint-6--rule-evaluator--recommendation)
8. [Sprint 7 — Explanation Generator + Pipeline Planner](#sprint-7--explanation-generator--pipeline-planner)
9. [Sprint 8 — Arrow IPC Integration (Rust↔Python)](#sprint-8--arrow-ipc-integration-rustpython)
10. [Sprint 9 — Tauri Shell + SolidJS Scaffold](#sprint-9--tauri-shell--solidjs-scaffold)
11. [Sprint 10 — Workspace + Explorer Views](#sprint-10--workspace--explorer-views)
12. [Sprint 11 — Visualization Integration](#sprint-11--visualization-integration)
13. [Sprint 12 — Learning + Explanation Views](#sprint-12--learning--explanation-views)
14. [Sprint 13 — Full-Stack Integration Test](#sprint-13--full-stack-integration-test)
15. [Sprint 14 — Performance Optimization](#sprint-14--performance-optimization)
16. [Sprint 15 — Recovery + Resilience Testing](#sprint-15--recovery--resilience-testing)
17. [Sprint 16 — Plugin System v1](#sprint-16--plugin-system-v1)
18. [Sprint 17 — Packaging + Distribution](#sprint-17--packaging--distribution)
19. [Sprint 18 — Final Testing + Documentation](#sprint-18--final-testing--documentation)
20. [Sprint Summary Table](#sprint-summary-table)
21. [Risk Burndown](#risk-burndown)
22. [Glossary](#glossary)

---

## Phase Overview

| Phase | Sprints | Duration | Teams | Focus |
|-------|---------|----------|-------|-------|
| **Foundation** | 1 | 2 weeks | Infrastructure, All | Monorepo, toolchain, CI/CD, shared conventions |
| **Core Runtime** | 2–4 | 6 weeks | Runtime (Rust) | State machine, scheduler, checkpoint, IPC foundations |
| **Knowledge Engine** | 5–8 | 8 weeks | Knowledge (Python) | Profiling, rules, explanations, Rust↔Python bridge |
| **Desktop Shell** | 9–12 | 8 weeks | Desktop (TypeScript) | Tauri app, workspace, visualizations, learning views |
| **Integration & Polish** | 13–18 | 12 weeks | All teams | End-to-end testing, perf, resilience, plugins, packaging, release |

---

## Sprint 1 — Foundation

- **Sprint Goal:** Establish the monorepo build system, CI/CD pipeline, coding standards, and shared toolchain so all teams can begin parallel development.
- **Phase:** Foundation
- **Teams involved:** Infrastructure, Runtime (Rust), Knowledge (Python), Desktop (TypeScript), QA
- **Modules targeted:** INFRA-001 (Monorepo Scaffold), INFRA-002 (CI/CD Pipeline), INFRA-003 (Conventions & Tooling), INFRA-004 (Artifact Registry)
- **Objectives:**
  - Scaffold the monorepo with Cargo workspace (Rust), Poetry (Python), and npm workspaces (TypeScript) under a single root.
  - Configure commit hooks (pre-commit, lint-staged), editor config, and automated formatting for all three languages.
  - Set up CI pipeline (GitHub Actions) that runs lint, build, and unit tests on every PR for all workspaces.
  - Establish shared artifact registry (GitHub Packages / local registry) for crate, wheel, and npm package publication.
  - Draft and ratify the team working agreements: branch strategy (trunk-based), PR size limits, code review checklist.
- **Deliverables:**
  - Monorepo root with valid `Cargo.toml`, `pyproject.toml`, `package.json`, and workspace configurations.
  - CI pipeline YAML files producing green builds for all three language workspaces.
  - README with build badges and developer setup instructions.
  - Pre-commit configuration file with lint, format, and secret scan hooks.
  - Shared `.editorconfig`, `rustfmt.toml`, `ruff.toml`, `eslint.config.js`, and `tsconfig.json` base.
- **Dependencies:** Architecture documents frozen (prerequisite); Git repository initialized; Team leads assigned.
- **Entry Criteria:**
  - Architecture decision records (ADRs) for all major subsystems approved and merged.
  - Git repository created with `main` branch protected.
  - All engineers have local development environment prerequisites installed (Rust 1.80+, Python 3.12+, Node 20+).
- **Exit Criteria:**
  - CI pipeline green for a test PR touching all three language workspaces.
  - All three workspaces produce build artifacts (binary, wheel, bundle) locally and in CI.
  - QA team can clone, build, and run hello-world tests for each workspace.
  - **Quality Gate:** No compiler warnings in Rust workspace; Python typing passes `mypy --strict` on stubs; TypeScript `tsc --noEmit` passes.
- **Risks:**
  1. **Toolchain compatibility:** Rust nightly features, Python 3.12 package compatibility, or Node version mismatches may block builds. *Mitigation:* Pin all tool versions in `rust-toolchain.toml`, `.python-version`, and `.nvmrc`; test matrix in CI.
  2. **Workspace interdependency discovery:** A crate, module, or package that needs to reference another may reveal missing stubs or interfaces. *Mitigation:* Generate stub crates/modules from the frozen ADRs before sprint start.
  3. **Developer onboarding friction:** Engineers unfamiliar with the monorepo tooling (e.g., Cargo workspaces with Python) lose time. *Mitigation:* Pairing sessions on day 1; written onboarding guide.
- **Success Metrics:**
  - CI pipeline completes all three workspaces in under 10 minutes.
  - PR merge time for a trivial change is under 30 minutes from push to green CI.
  - Zero open infrastructure blockers after sprint end.
- **Review Gate:** Demo of CI pipeline with a multi-workspace change; artifact published to registry; team working agreement signed off.

---

## Sprint 2 — State Repository + Event Bus

- **Sprint Goal:** Implement the in-memory State Repository and the Event Bus IPC layer, verified by contract tests, enabling stateful communication between runtime components.
- **Phase:** Core Runtime
- **Teams involved:** Runtime (Rust), QA
- **Modules targeted:** CORE-001 (State Repository), CORE-002 (Event Bus), CORE-003 (IPC Contracts)
- **Objectives:**
  - Design and implement the State Repository as a generic key-value store with typed accessors, snapshot support, and thread-safe read/write semantics.
  - Implement the Event Bus with topic-based publish/subscribe, asynchronous delivery, and at-least-once guarantee for in-process messages.
  - Define IPC contract schemas (protobuf or flatbuffers) for all core messages: state mutations, events, and commands.
  - Write contract tests that verify State Repository CRUD, snapshot isolation, Event Bus ordering, and subscriber delivery guarantees.
  - Integrate both modules into the runtime library crate with documented public APIs.
- **Deliverables:**
  - `alr-state-repository` crate implementing `StateRepo`, `Snapshot`, `VersionedKey`, and `Transaction`.
  - `alr-event-bus` crate implementing `EventBus`, `Subscriber`, `Topic`, and `EventEnvelope`.
  - IPC contract schema files (`.fbs` or `.proto`) with generated Rust bindings.
  - Contract test suite with minimum 40 test cases covering concurrency, ordering, and isolation.
  - API reference docs generated via `rustdoc` for both crates.
- **Dependencies:** Sprint 1 (monorepo scaffold, CI pipeline, toolchain).
- **Entry Criteria:**
  - Cargo workspace builds and tests pass for a trivial crate.
  - Rust toolchain pinned and reproducible via `rust-toolchain.toml`.
  - IPC schema language tooling installed (flatc or protoc) and integrated into build.
- **Exit Criteria:**
  - All contract tests pass under `cargo test` with `--release` and with thread sanitizer enabled.
  - State Repository can handle 1000 concurrent read/write operations without data loss.
  - Event Bus delivers 10,000 events across 10 topics with zero missed deliveries.
  - **Quality Gate:** Test coverage ≥85% for both crates; no `unsafe` blocks without `// SAFETY` comment.
- **Risks:**
  1. **IPC schema evolution:** Early schema decisions may not cover future message types, leading to rework. *Mitigation:* Use flatbuffers with field reserve numbering; deprecation markers in schema.
  2. **Concurrency bugs:** Race conditions in State Repository or Event Bus are hard to reproduce. *Mitigation:* Aggressive loom model-checking tests; ThreadSanitizer in CI.
  3. **Performance ceiling:** Naive lock-based State Repository may not meet throughput targets. *Mitigation:* Implement lock-free read path early; benchmark with criterion.
- **Success Metrics:**
  - Contract tests pass with ThreadSanitizer enabled.
  - State Repository throughput ≥500k reads/sec, ≥100k writes/sec (single thread).
  - Event Bus latency p99 <1 ms for in-process delivery.
- **Review Gate:** Live demo showing concurrent writers to State Repository and event subscribers receiving correctly ordered messages; contract test coverage report.

---

## Sprint 3 — Runtime Kernel + EE State Machine

- **Sprint Goal:** Implement the Runtime Kernel that hosts the Execution Engine (EE) state machine with all legal state transitions, validated by exhaustive transition testing.
- **Phase:** Core Runtime
- **Teams involved:** Runtime (Rust), QA
- **Modules targeted:** CORE-004 (Runtime Kernel), CORE-005 (EE State Machine), CORE-006 (State Transition Validator)
- **Objectives:**
  - Define and implement the EE state machine with states: `Idle`, `Pending`, `Planning`, `Executing`, `Evaluating`, `Checkpointing`, `Recovering`, `Terminated`, `Failed`.
  - Implement the Runtime Kernel as the orchestrator that hosts the state machine, processes commands from the Event Bus, and dispatches actions to sub-systems.
  - Build a State Transition Validator that enforces legal transitions and rejects illegal ones with descriptive errors.
  - Write exhaustive state transition tests (100% of legal transitions, 100% of illegal transitions assert-reject).
  - Integrate State Repository and Event Bus from Sprint 2 as the persistence and messaging backends for the kernel.
- **Deliverables:**
  - `alr-runtime-kernel` crate with `RuntimeKernel`, `EngineState`, and `Transition` types.
  - `alr-state-machine` crate with `StateMachine<S>`, `TransitionTable`, and `StateError` types.
  - Exhaustive transition matrix documented in code as a const `TRANSITION_TABLE: &[(State, Event, State)]`.
  - Property-based tests (proptest) that generate random legal event sequences and verify invariant preservation.
  - Integration test that boots the kernel, transitions through a full lifecycle, and terminates cleanly.
- **Dependencies:** Sprint 2 (State Repository, Event Bus, IPC contracts).
- **Entry Criteria:**
  - State Repository and Event Bus crates published and importable in workspace.
  - IPC contract schemas for kernel commands and events are reviewed and merged.
  - State transition diagram signed off by architecture team.
- **Exit Criteria:**
  - Every legal state transition is exercised in CI; every illegal transition returns `Err(TransitionError)` with a message matching the violated rule.
  - Kernel can boot, process a `StartExecution` command, transition through `Planning→Executing→Evaluating→Checkpointing`, and arrive at `Idle` cleanly.
  - Property-based tests run for 10,000 random sequences with zero invariant violations.
  - **Quality Gate:** State machine code contains zero `panic!` paths; all errors are typed; transition table is data-driven, not control-flow.
- **Risks:**
  1. **State machine incompleteness:** A required state or transition may be missing, causing rework. *Mitigation:* Formal state machine review before implementation; allow additive transitions via table entries.
  2. **Kernel deadlock:** Event Bus commands and state transitions may circularly depend on each other. *Mitigation:* Enforce command/event ordering rules in the validator; add deadlock detection in debug builds.
  3. **Integration surprises:** The State Repository interface from Sprint 2 may need kernel-specific extensions (e.g., transactional state snapshots). *Mitigation:* Reserve extension points via trait methods with default implementations.
- **Success Metrics:**
  - 100% legal transitions tested; 100% illegal transitions tested.
  - Kernel cold boot time <50 ms.
  - State transition latency (command received → new state applied) <5 ms.
- **Review Gate:** Formal state transition walkthrough; property-based test results; kernel integration test demonstration.

---

## Sprint 4 — Scheduler + Checkpoint + Recovery

- **Sprint Goal:** Implement the step scheduler, checkpoint/restore mechanism, and crash recovery procedure so the runtime can persist progress and resume after interruption.
- **Phase:** Core Runtime
- **Teams involved:** Runtime (Rust), QA
- **Modules targeted:** CORE-007 (Scheduler), CORE-008 (Checkpoint Manager), CORE-009 (Recovery Coordinator)
- **Objectives:**
  - Implement the Scheduler that dispatches individual execution steps to worker threads according to a priority policy, respecting resource budgets.
  - Build the Checkpoint Manager that serialises the full runtime state (State Repository + State Machine + pending events) to disk with atomic finalisation.
  - Implement the Recovery Coordinator that detects unclean shutdown on restart, locates the latest valid checkpoint, and replays pending events to restore consistent state.
  - Write failure injection tests: kill the process mid-checkpoint, mid-write, and mid-recovery; verify that the system always recovers to a legal state.
  - Benchmark checkpoint serialisation size and latency for realistic state sizes (10 MB, 100 MB, 1 GB).
- **Deliverables:**
  - `alr-scheduler` crate with `Scheduler`, `StepHandle`, `Priority`, `Budget`, and `WorkerPool`.
  - `alr-checkpoint` crate with `CheckpointManager`, `CheckpointWriter`, `CheckpointReader`, and `CheckpointMetadata`.
  - `alr-recovery` crate with `RecoveryCoordinator`, `ReplayEngine`, and `ConsistencyVerifier`.
  - Failure injection test suite that covers: kill during checkpoint write, kill during state transition, corrupt checkpoint file, missing checkpoint directory.
  - Benchmark report for checkpoint performance at three data sizes.
- **Dependencies:** Sprint 3 (Runtime Kernel, EE State Machine).
- **Entry Criteria:**
  - Kernel with full state machine integrated and passing transition tests.
  - State Repository snapshot API available and stable.
  - File system path conventions for checkpoint storage defined.
- **Exit Criteria:**
  - Scheduler dispatches 10,000 steps across 4 worker threads with no lost steps and correct priority ordering.
  - Checkpoint creation for 100 MB state completes in <2 seconds; restore in <1 second.
  - Recovery from all injected failures (kill-9, corrupted file, partial write) produces a runtime in a legal state with no data loss.
  - **Quality Gate:** Every checkpoint file is validated with a checksum before being marked committed; recovery uses two-phase protocol (prepare/commit).
- **Risks:**
  1. **Checkpoint consistency:** A checkpoint written while state is mutating may capture an inconsistent view. *Mitigation:* Use copy-on-write snapshot from State Repository; freeze state machine transitions during checkpoint.
  2. **Scheduler starvation:** Low-priority steps may never execute if higher-priority steps keep arriving. *Mitigation:* Implement aging mechanism that raises priority of waiting steps over time.
  3. **Recovery edge cases:** A crash during recovery itself creates a recursive failure scenario. *Mitigation:* Recovery Coordinator writes its own progress marker so restarted recovery can resume from the last known-good step.
- **Success Metrics:**
  - Scheduler throughput ≥10,000 steps/sec with 4 workers.
  - Checkpoint/Restore cycle for 100 MB ≤5 seconds total.
  - Recovery from any single failure scenario completes in ≤30 seconds.
- **Review Gate:** Failure injection demo (live kill + recovery); scheduler priority inversion test; checkpoint benchmark report.

---

## Sprint 5 — Dataset Discovery + Profiler

- **Sprint Goal:** Implement the dataset discovery service and statistical profiler so the Knowledge Engine can ingest, analyse, and profile tabular datasets.
- **Phase:** Knowledge Engine
- **Teams involved:** Knowledge (Python), QA
- **Modules targeted:** KNOW-001 (Dataset Discovery), KNOW-002 (Statistical Profiler), KNOW-003 (Schema Inferrer)
- **Objectives:**
  - Build the Dataset Discovery module that scans configured directories, detects supported file formats (CSV, Parquet, Arrow IPC), and maintains a dataset registry.
  - Implement the Statistical Profiler that computes column-level statistics (count, null ratio, min, max, mean, stddev, quantiles, cardinality, distribution shape) using Polars.
  - Build the Schema Inferrer that detects column types, nullable constraints, and structural relationships (key candidates, foreign key hints).
  - Write the profile as a structured `DatasetProfile` proto/Arrow schema that the rest of the Knowledge Engine can consume.
  - Profile a standardised sample dataset (Titanic CSV) and validate output against known expected values.
- **Deliverables:**
  - `alr-dataset-discovery` Python package with `Scanner`, `DatasetHandle`, `FormatDetector`.
  - `alr-profiler` Python package with `Profiler`, `ColumnProfile`, `NumericProfile`, `CategoricalProfile`, `DistributionSketch`.
  - `alr-schema-inferrer` Python package with `SchemaInferrer`, `InferredSchema`, `TypeMap`.
  - `DatasetProfile` message definition (protobuf or Arrow schema) shared with the Runtime crate.
  - Integration test that profiles the Titanic dataset and asserts 15+ profile field values.
  - Profile report serialised to JSON and Arrow IPC formats for downstream consumption.
- **Dependencies:** Sprint 1 (Python toolchain, monorepo structure). (Independent of Core Runtime sprints—parallel track.)
- **Entry Criteria:**
  - Python workspace in monorepo is green: `poetry install`, `pytest`, `mypy` all pass.
  - Polars library accessible in the Python environment.
  - Shared message schema directory created and accessible from both Rust and Python workspaces.
- **Exit Criteria:**
  - Dataset Discovery finds all CSV and Parquet files in a target directory; reports unsupported formats gracefully.
  - Profiler computes correct statistics for Titanic dataset within 5% tolerance of known values.
  - Schema Inferrer detects correct column types for 10 benchmark datasets.
  - **Quality Gate:** `mypy --strict` passes on all knowledge packages; `pytest --cov` ≥90%; no Polars `FutureWarnings` in output.
- **Risks:**
  1. **Polars API stability:** Polars is under active development; API breaking changes could block development. *Mitigation:* Pin Polars version in `pyproject.toml`; wrap all Polars calls behind an adapter trait/abstract class.
  2. **Large dataset memory:** Profiling a 10 GB dataset could exhaust memory. *Mitigation:* Implement streaming/lazy profiling for datasets larger than a configurable threshold; use Polars lazy API.
  3. **Type inference ambiguity:** Columns with mixed types (e.g., "1, 2, unknown") require fuzzy inference logic. *Mitigation:* Implement confidence scoring for type inference; expose ambiguous types for manual override.
- **Success Metrics:**
  - Profile computation for 1 GB CSV completes in <60 seconds.
  - Type inference accuracy ≥95% for 10 benchmark datasets.
  - Memory peak during profiling ≤2× the dataset size (for streaming mode).
- **Review Gate:** Live demo profiling a 500 MB CSV; schema inference result walkthrough; Titanic profile report validated against ground truth.

---

## Sprint 6 — Rule Evaluator + Recommendation

- **Sprint Goal:** Implement the rule evaluation engine and recommendation system that ranks learning strategies based on dataset profile characteristics.
- **Phase:** Knowledge Engine
- **Teams involved:** Knowledge (Python), Runtime (Rust) — coordination only
- **Modules targeted:** KNOW-004 (Rule Engine), KNOW-005 (Rule Catalog), KNOW-006 (Recommendation Engine), KNOW-007 (Strategy Registry)
- **Objectives:**
  - Build the Rule Engine that loads, parses, and evaluates declarative rules (if-then-else with fuzzy matching) against a `DatasetProfile`.
  - Implement the Rule Catalog with seed rules covering: data sparsity, class imbalance, feature cardinality, missing-value handling, scale sensitivity.
  - Build the Recommendation Engine that aggregates rule firings, computes strategy-fit scores, and returns a ranked list of learning strategies.
  - Implement the Strategy Registry that maps strategy IDs to parameterised execution templates.
  - Validate the recommendation output against expert-curated expectations for 10 dataset profiles.
- **Deliverables:**
  - `alr-rule-engine` Python package with `RuleEngine`, `Rule`, `Condition`, `Action`, `FuzzyMatcher`.
  - `alr-rule-catalog` Python package with seed rule definitions (≥20 rules) in a declarative YAML/TOML format.
  - `alr-recommendation` Python package with `RecommendationEngine`, `StrategyFit`, `RankedRecommendation`.
  - `alr-strategy-registry` Python package with `StrategyRegistry`, `StrategyTemplate`, and 5 seed strategy templates.
  - Validation test that asserts top-3 recommended strategies for Titanic, Iris, Housing, and 7 other datasets.
  - Rule documentation: markdown explaining each rule's purpose, trigger conditions, and recommended strategy.
- **Dependencies:** Sprint 5 (DatasetProfile output, schema definitions).
- **Entry Criteria:**
  - `DatasetProfile` message definition is frozen and available in both Python and Rust workspaces.
  - Profiler from Sprint 5 can produce a profile that the Rule Engine can read.
  - 10 benchmark dataset profiles are pre-computed and stored in a test fixture directory.
- **Exit Criteria:**
  - Rule Engine evaluates 20+ rules against a profile in <100 ms.
  - Recommendation Engine returns top-5 ranked strategies for every benchmark profile; each strategy has a documented fit score.
  - Strategies are executable templates (parameterised but not yet wired to the scheduler).
  - **Quality Gate:** Every rule has at least one positive and one negative test case; recommendation ranking is deterministic (same input → same output).
- **Risks:**
  1. **Rule coverage gaps:** The seed rules may not cover important dataset characteristics, leading to "no recommendation" outcomes. *Mitigation:* Design `DefaultStrategy` fallback; add an extensibility hook for user-defined rules.
  2. **Fuzzy matching complexity:** Fuzzy thresholds that are too aggressive produce false positives; too conservative produce false negatives. *Mitigation:* Tune thresholds against labelled validation set; expose threshold parameters in rule definitions.
  3. **Rule explosion:** As the rule catalog grows, evaluation may become a bottleneck. *Mitigation:* Implement rule indexing by profile features (pre-filter rules that cannot fire based on dataset characteristics).
- **Success Metrics:**
  - Rule evaluation for 20 rules against 1 profile ≤10 ms.
  - Recommendation accuracy ≥80% against expert rankings (measured by top-3 overlap).
  - Strategy registry contains ≥5 seed strategies with parameter variation.
- **Review Gate:** Live evaluation of Titanic profile showing rules that fired, strategies ranked, and fit scores; comparison with expert rankings.

---

## Sprint 7 — Explanation Generator + Pipeline Planner

- **Sprint Goal:** Implement the explanation generator that produces human-readable justifications for recommendations, and the pipeline planner that decomposes a strategy into an executable step sequence.
- **Phase:** Knowledge Engine
- **Teams involved:** Knowledge (Python), Desktop (TypeScript) — consultation
- **Modules targeted:** KNOW-008 (Explanation Generator), KNOW-009 (Pipeline Planner), KNOW-010 (Step Library)
- **Objectives:**
  - Build the Explanation Generator that takes a recommendation (strategy + rules that fired) and produces a structured explanation with natural-language justification strings.
  - Implement the Pipeline Planner that decomposes a strategy template into an ordered DAG of executable steps, accounting for step dependencies and data flow.
  - Build the Step Library containing primitive step definitions (e.g., `ImputeMissing`, `Normalize`, `EncodeCategory`, `SplitTrainTest`, `TrainModel`, `Evaluate`) with their input/output schemas.
  - Write the pipeline as a serialisable `ExecutionPlan` proto/Arrow message that the Rust runtime can consume.
  - Validate: given Titanic profile and a recommended strategy, produce a complete `ExecutionPlan` with ≥5 steps, valid dependency edges, and a coherent explanation.
- **Deliverables:**
  - `alr-explanation` Python package with `ExplanationGenerator`, `Explanation`, `Justification`, `ConfidenceLabel`.
  - `alr-pipeline-planner` Python package with `PipelinePlanner`, `PlanDag`, `StepNode`, `DataEdge`, `PlanValidator`.
  - `alr-step-library` Python package with ≥8 primitive step definitions, each with type schema and docstring.
  - `ExecutionPlan` message definition (protobuf or Arrow) shared with Runtime workspace.
  - Integration test: profile → recommend → explain → plan, producing a valid execution plan for Titanic.
  - Example explanations rendered as Markdown and JSON for frontend consumption.
- **Dependencies:** Sprint 6 (Rule evaluation pipeline, StrategyRegistry, RecommendationEngine).
- **Entry Criteria:**
  - RecommendationEngine returns a `RankedRecommendation` with the strategy ID and fit score.
  - Strategy templates are registered and parameterised.
  - Step primitives are at least stubbed out with inputs/outputs.
- **Exit Criteria:**
  - Explanation Generator produces a multi-paragraph justification for any recommendation that references specific rules and data characteristics.
  - Pipeline Planner produces a valid DAG (no cycles, all dependencies satisfied) for each benchmark strategy.
  - Plan Validator rejects invalid plans (missing input, circular dependency, incompatible types).
  - **Quality Gate:** Explanation text passes a readability score ≥60 (Flesch); all `ExecutionPlan` fields are populated with non-null values.
- **Risks:**
  1. **Explanation quality:** Auto-generated explanations may be vague or formulaic, reducing user trust. *Mitigation:* Use sentence templates with variable slots filled from rule/profile data; implement a "confidence qualifier" (high/medium/low) so users can calibrate trust.
  2. **Plan DAG complexity:** Strategies with many steps produce DAGs that are hard to visualise and debug. *Mitigation:* Implement plan visualisation as a DOT graph output; validate DAG has ≤50 nodes per plan; implement plan partitioning for large strategies.
  3. **Step library incompleteness:** Steps needed by the strategy templates may not exist in the library. *Mitigation:* Create placeholder steps that log "not implemented" and return identity; implement the top 8 most common steps; prioritise the remaining in the backlog.
- **Success Metrics:**
  - Explanation generation time <50 ms per recommendation.
  - Pipeline Planner produces a valid DAG within 200 ms.
  - All 5 seed strategy templates produce complete, valid execution plans.
- **Review Gate:** Explanation output review (readable? accurate?); pipeline DAG visualisation for a 10-step strategy; plan validator demonstration (valid plan accepted, invalid plan rejected).

---

## Sprint 8 — Arrow IPC Integration (Rust↔Python)

- **Sprint Goal:** Implement the Arrow IPC bridge so the Rust runtime can send dataset profiles and execution commands to Python, and Python can return recommendations and execution plans to Rust, all via zero-copy Arrow messages.
- **Phase:** Knowledge Engine
- **Teams involved:** Runtime (Rust), Knowledge (Python), QA (cross-language integration tests)
- **Modules targeted:** CORE-010 (Arrow Bridge — Rust side), KNOW-011 (Arrow Bridge — Python side), INFRA-005 (Cross-Language Test Harness)
- **Objectives:**
  - Implement the Rust side of the Arrow bridge: a `PyBridge` component that spawns a Python subprocess or connects via Unix domain socket / named pipe, sends Arrow IPC streams, and receives Arrow IPC responses.
  - Implement the Python side: an `ArrowIpcServer` that listens for incoming Arrow batches, dispatches to the appropriate Knowledge Engine module, and serialises results back as Arrow IPC.
  - Define the full set of IPC message types: `ProfileRequest`, `ProfileResponse`, `RecommendRequest`, `RecommendResponse`, `ExplainRequest`, `ExplainResponse`, `PlanRequest`, `PlanResponse`.
  - Write cross-language integration tests that (a) send a profile from Rust to Python and verify the returned recommendation, and (b) send a recommendation from Python (simulated) to Rust and verify the plan is accepted.
  - Benchmark round-trip latency for small (1 KB), medium (1 MB), and large (100 MB) Arrow payloads.
- **Deliverables:**
  - `alr-py-bridge` Rust crate with `PyBridge`, `IpcChannel`, `MessageCodec`, and error handling.
  - `alr-arrow-ipc-server` Python package with `ArrowIpcServer`, `MessageHandler`, `BatchCodec`.
  - Shared Arrow schema definitions for all IPC message types (`.arrow` or `.proto` + `.fbs`).
  - Cross-language integration test suite (run from Rust via `cargo test` that spawns Python process).
  - Latency benchmark report for three payload sizes.
- **Dependencies:** Sprint 4 and Sprint 7 (Rust runtime kernel capable of sending commands; Python pipeline planner capable of producing plans).
- **Entry Criteria:**
  - Rust workspace and Python workspace both green on CI.
  - Arrow IPC library (`arrow`, `arrow-flight`, or raw IPC stream) available in both workspaces.
  - Message type definitions reviewed and signed off by both teams.
- **Exit Criteria:**
  - Rust sends a `ProfileRequest` (wrapping a `DatasetProfile`), Python returns a `RecommendResponse` (wrapping a `RankedRecommendation`), Rust deserialises and validates it in a single integration test.
  - Round-trip latency for 1 MB payload <50 ms (excluding compute).
  - Error handling: malformed Arrow batches, connection drops, and Python panics all produce typed Rust errors (not panics).
  - **Quality Gate:** Both sides enforce schema validation on every message; mismatched schemas produce a clear `SchemaMismatch` error; connection lifecycle is logged with structured events.
- **Risks:**
  1. **Schema compatibility:** Python's Arrow schema for a `DatasetProfile` may drift from Rust's expected schema. *Mitigation:* Check schema fingerprint on every connection; reject and log mismatches; add CI schema-compatibility test.
  2. **Subprocess lifecycle:** Python process may crash, hang, or consume unbounded memory. *Mitigation:* Implement health-check pings; enforce memory limits via resource groups (Linux) or job objects (Windows); restart Python process on crash.
  3. **Cross-platform IPC:** Unix domain sockets (Linux/macOS) vs. named pipes (Windows) require different code paths. *Mitigation:* Abstract IPC transport behind a `IpcTransport` trait; test both platforms in CI via matrix build.
- **Success Metrics:**
  - Cross-language round-trip (send profile → receive plan) ≤100 ms.
  - Python subprocess recovery from crash: detected within 5 seconds, auto-restarted, pending request retried.
  - CI runs cross-language tests on both Ubuntu and Windows.
- **Review Gate:** Live demo: Rust process sends profile → Python returns recommendation → plan is displayed in Rust; crash + recovery demo; latency benchmark results.

---

## Sprint 9 — Tauri Shell + SolidJS Scaffold

- **Sprint Goal:** Scaffold the desktop application using Tauri v2 and SolidJS with a working IPC bridge, window management, and build pipeline producing a native binary.
- **Phase:** Desktop Shell
- **Teams involved:** Desktop (TypeScript), Infrastructure
- **Modules targeted:** DESK-001 (Tauri Shell), DESK-002 (SolidJS Renderer), DESK-003 (Tauri IPC Bridge), INFRA-006 (Desktop Build Pipeline)
- **Objectives:**
  - Scaffold a Tauri v2 application with SolidJS+TypeScript as the frontend renderer, including routing, state management (Solid signals/store), and styling (Tailwind CSS).
  - Implement the Tauri IPC bridge: frontend `invoke` commands that map to Rust backend commands, with typed request/response serialisation (serde).
  - Set up the desktop build pipeline in CI: build Tauri app for Windows (MSI), macOS (DMG), and Linux (AppImage) on PR and release.
  - Implement basic window chrome: title bar, menu bar (File, Edit, View, Help), and a status bar placeholder.
  - Write a smoke test that launches the desktop app, renders "Hello ALR" text, and closes cleanly.
- **Deliverables:**
  - `alr-desktop` directory with Tauri v2 project structure: `src-tauri/` (Rust), `src/` (SolidJS + TypeScript), `tailwind.config.js`, `vite.config.ts`.
  - IPC command stubs: `get_version`, `get_status`, `get_progress` returning typed responses.
  - Desktop CI pipeline producing `.msi`, `.dmg`, and `.AppImage` artifacts.
  - Smoke test (via `@tauri-apps/test`) that verifies window creation, IPC response, and clean exit.
  - Developer setup documentation: prerequisites, `npm run tauri dev`, and debugging instructions.
- **Dependencies:** Sprint 1 (monorepo, npm workspace). (Independent of Core Runtime and Knowledge sprints—parallel track.)
- **Entry Criteria:**
  - Node 20+, Rust 1.80+, and system dependencies for Tauri (WebView2 on Windows, `webkit2gtk-4.1` on Linux) installed.
  - npm workspace configured and `pnpm` or `npm workspaces` working.
  - Architecture docs frozen—UI component tree and view hierarchy defined.
- **Exit Criteria:**
  - `npm run tauri dev` launches a native window showing "Hello ALR" rendered by SolidJS.
  - `invoke('get_version')` returns the crate version string from Rust.
  - CI produces a runnable `.msi` installer (Windows) and `.AppImage` (Linux) as artifacts.
  - **Quality Gate:** No `tsc` errors; no `cargo` warnings; Tailwind CSS compiles with zero unused-class warnings; Tauri audit (via `cargo audit`) shows zero vulnerabilities.
- **Risks:**
  1. **Tauri + SolidJS integration:** Tauri v2 with SolidJS is a less-common combination; examples are sparse. *Mitigation:* Consult Tauri v2 SolidJS templates; pin `@tauri-apps/api` to a known-good version; fallback to React if insurmountable (but proceed with SolidJS as primary).
  2. **WebView2 dependencies:** Windows requires WebView2 runtime; Linux requires `webkit2gtk-4.1` which may not be available on older distros. *Mitigation:* Document minimum OS requirements; bundle WebView2 installer for Windows; test on Ubuntu 22.04+ and Fedora 38+ for Linux.
  3. **Build pipeline complexity:** Cross-platform Tauri builds in CI are slow and resource-intensive. *Mitigation:* Use matrix builds with caching; separate platform builds into parallel jobs; use `tauri-action` for GitHub Actions.
- **Success Metrics:**
  - Desktop app launches on all three platforms in under 3 seconds.
  - IPC round-trip (JS invoke → Rust handler → JS response) <5 ms local.
  - CI desktop build completes in under 20 minutes per platform.
- **Review Gate:** Live demo on Windows: Tauri window showing "Hello ALR", IPC call returning version, menu bar functional, closing cleanly; CI artifacts shown.

---

## Sprint 10 — Workspace + Explorer Views

- **Sprint Goal:** Implement the main workspace layout with the Welcome view and Explorer sidebar, including goal definition workflow and project tree navigation.
- **Phase:** Desktop Shell
- **Teams involved:** Desktop (TypeScript), QA
- **Modules targeted:** DESK-004 (Workspace Layout), DESK-005 (Welcome View), DESK-006 (Explorer Sidebar), DESK-007 (Goal Definition Form)
- **Objectives:**
  - Implement the workspace layout shell: collapsible left sidebar, main content area, bottom status bar, and right panel placeholder—all responsive and theme-aware (light/dark).
  - Build the Welcome view with: recent projects list, quick-start buttons (New Goal, Open Dataset, View Documentation), and onboarding progress indicator.
  - Implement the Explorer sidebar with a tree view of workspace contents: datasets, profiles, goals, pipelines, results—render-able from a virtualised tree component.
  - Build the Goal Definition Form: structured form with fields for goal type (classification/regression/clustering), target column, evaluation metric, and optional constraints. Validate and store to the project configuration file.
  - Wire the Goal Definition Form through Tauri IPC to save a `GoalConfig` message in the State Repository (via bridge to Rust runtime).
- **Deliverables:**
  - Workspace layout component: `WorkspaceLayout.tsx` with `Sidebar`, `ContentArea`, `StatusBar`, `RightPanel`.
  - Welcome view component: `WelcomeView.tsx` with recent projects, quick-start cards, and onboarding progress.
  - Explorer tree component: `ExplorerTree.tsx` with `TreeNode`, recursive rendering, collapse/expand, context menu.
  - Goal definition form component: `GoalForm.tsx` with validation, type-ahead for target column, and submit handler.
  - IPC command: `save_goal` that accepts a `GoalConfig` JSON and persists via the Rust runtime.
  - Integration test: fill goal form → submit → verify IPC call succeeds → verify State Repository contains the goal.
- **Dependencies:** Sprint 9 (Tauri shell, SolidJS renderer, IPC bridge).
- **Entry Criteria:**
  - Tauri shell runs and renders a SolidJS component.
  - IPC bridge wired and testable.
  - UI mockups for workspace, welcome, explorer, and goal form approved.
  - Rust runtime provides a `save_goal` IPC handler stub.
- **Exit Criteria:**
  - Workspace layout renders on all three platforms with no layout breakage at 1280×800 and 1920×1080.
  - Explorer tree renders a project tree with expand/collapse and context menu.
  - Goal form accepts valid input, displays inline validation errors, and submits via IPC.
  - **Quality Gate:** All components have Playwright accessibility tests (no missing labels, proper ARIA roles); Lighthouse accessibility score ≥90; form validation covers all edge cases (empty fields, invalid types, duplicate names).
- **Risks:**
  1. **State management complexity:** The workspace state (active view, explorer selection, open goals) can become inconsistent across components. *Mitigation:* Use SolidJS stores for global state; implement a single `WorkspaceStore` with actions and selectors; avoid prop drilling.
  2. **Tree performance with large projects:** A project with thousands of files will cause the explorer to lag. *Mitigation:* Use virtualised tree rendering (`@tanstack/solid-virtual`); lazy-load children on expand; cap depth at 10 levels.
  3. **IPC argument serialisation:** Complex `GoalConfig` objects may hit Tauri IPC serialisation limits or type mismatches. *Mitigation:* Use `serde_json::Value` as fallback; validate JSON size (<1 MB); add IPC logging for debugging.
- **Success Metrics:**
  - Workspace layout renders in <500 ms on cold start.
  - Explorer tree renders 10,000 nodes in <2 seconds (virtualised).
  - Goal form submits via IPC in <100 ms round-trip.
- **Review Gate:** Demo: workspace layout with sidebar, welcome view with recent projects, goal form with validation, explorer tree with sample project; IPC call verified in Rust logs.

---

## Sprint 11 — Visualization Integration

- **Sprint Goal:** Integrate D3.js-based living charts that render real-time Execution Engine data (loss curves, feature distributions, confusion matrices) within the SolidJS workspace.
- **Phase:** Desktop Shell
- **Teams involved:** Desktop (TypeScript), Runtime (Rust) — data feed coordination
- **Modules targeted:** DESK-008 (Chart Container), DESK-009 (D3 Chart Library), DESK-010 (Data Feed Hook)
- **Objectives:**
  - Build a reusable `ChartContainer` component that handles resize, theme switching, tooltip, legend, and axis formatting.
  - Implement the D3 chart library with: `LineChart` (loss/metric curves), `BarChart` (feature importance), `Histogram` (distribution), `ScatterPlot` (embeddings), and `ConfusionMatrix` (classification results).
  - Implement the `useDataFeed` SolidJS hook that subscribes to an Event Bus topic (via Tauri IPC event listener) and streams chart data batches to a reactive signal.
  - Build a sample dashboard that renders 4 charts side-by-side from a simulated data feed, demonstrating real-time updates.
  - Write visual regression tests (Playwright screenshot comparison) for each chart type with known data.
- **Deliverables:**
  - `ChartContainer.tsx` component with responsive sizing, theme support, and full-screen toggle.
  - D3 chart components: `LineChart.tsx`, `BarChart.tsx`, `Histogram.tsx`, `ScatterPlot.tsx`, `ConfusionMatrix.tsx`.
  - `useDataFeed.ts` hook with `subscribe`, `unsubscribe`, `bufferSize`, and `throttle` options.
  - Sample dashboard component: `DashboardDemo.tsx` with 4 live-updating charts.
  - Visual regression test suite with baseline screenshots for each chart type.
  - Chart documentation: markdown with usage examples, prop types, and theming guide.
- **Dependencies:** Sprint 10 (workspace layout to host the dashboard), Sprint 3/4 (EE data model defines what metrics are available).
- **Entry Criteria:**
  - Workspace layout with a content area ready to host the dashboard.
  - Data model for execution metrics (loss, accuracy, feature importance, etc.) defined and available as Arrow/IPC schemas.
  - Tauri IPC event listener mechanism verified (frontend can subscribe to backend events).
- **Exit Criteria:**
  - All 5 chart types render correctly in both light and dark themes.
  - `useDataFeed` hook correctly subscribes to Tauri events, buffers data, and updates charts at 30 fps without dropping frames.
  - Visual regression tests pass with <1% pixel difference from baseline.
  - **Quality Gate:** All charts have ARIA labels and accessible data tables; chart SVG size <500 KB for 10,000 data points; tooltip appears within 100 ms of hover.
- **Risks:**
  1. **D3 + SolidJS interop:** D3 manipulates the DOM directly, which conflicts with SolidJS's reactive DOM ownership. *Mitigation:* Use D3 for the SVG math (scales, axes, shapes) but let SolidJS own the DOM; isolate D3 inside a `createEffect` with DOM refs.
  2. **Chart performance with streaming data:** Rapid updates (every 100 ms) may cause layout thrashing and jank. *Mitigation:* Batch updates with `requestAnimationFrame`; use D3's transition coalescing; throttle data feed to 10 updates/sec max.
  3. **Cross-platform rendering differences:** SVG text layout, font rendering, and anti-aliasing differ across platforms, causing visual regression flakes. *Mitigation:* Use system fonts consistently; set explicit font-family in Tailwind; use `platform`-specific baseline screenshots.
- **Success Metrics:**
  - Chart renders in <200 ms for 10,000 data points.
  - 30 fps update rate with streaming data (10 updates/sec sustained).
  - Visual regression pass rate ≥95% across platforms.
- **Review Gate:** Live demo: dashboard with 4 charts streaming simulated training data; theme toggle; resize; tooltip interaction; visual regression report.

---

## Sprint 12 — Learning + Explanation Views

- **Sprint Goal:** Implement the Learning view showing execution progress, step-by-step status, and the Explanation view displaying natural-language justifications for each recommendation made.
- **Phase:** Desktop Shell
- **Teams involved:** Desktop (TypeScript), Knowledge (Python) — explanation data consultation
- **Modules targeted:** DESK-011 (Learning View), DESK-012 (Explanation View), DESK-013 (Step Timeline)
- **Objectives:**
  - Build the Learning View: a full-page view showing the current execution pipeline as a vertical step timeline, with each step's status (pending, running, completed, failed), elapsed time, and output summary.
  - Implement the Explanation View: a panel that displays the structured explanation (rules that fired, strategy selected, confidence level) with expandable sections for technical detail.
  - Build the Step Timeline component with animated transitions between step states, progress bars for running steps, and error details for failed steps.
  - Wire the Learning View to the Tauri IPC event stream so it updates in real time as the Execution Engine progresses through pipeline steps.
  - Write integration tests: mock a pipeline execution event sequence → verify Learning View renders steps in order → verify Explanation View shows correct explanation.
- **Deliverables:**
  - `LearningView.tsx` component with pipeline header, step timeline, and real-time progress.
  - `ExplanationView.tsx` component with sections: Overview, Rules Triggered, Strategy Selected, Confidence, Details.
  - `StepTimeline.tsx` component with animated step nodes, status icons, progress bars, and expandable details.
  - `usePipelineFeed.ts` SolidJS hook that subscribes to pipeline execution events and drives the timeline state.
  - Integration test: simulate 10-step pipeline → verify all steps appear → verify final explanation matches mock data.
  - Accessibility audit report for both views.
- **Dependencies:** Sprint 10 (workspace layout, navigation), Sprint 11 (reusable chart components for step output), Sprint 7 (explanation data model).
- **Entry Criteria:**
  - Workspace layout supports view routing (Welcome, Learning, Explanation).
  - Pipeline execution event types defined in Arrow/IPC schema.
  - Explanation data model frozen (from Sprint 7).
  - Tauri IPC event listener mechanism verified (from Sprint 11).
- **Exit Criteria:**
  - Learning View renders a 20-step pipeline timeline without performance degradation.
  - Explanation View renders the full explanation for any recommendation with collapsible sections.
  - Real-time updates: when a step completes, the timeline advances within 200 ms.
  - **Quality Gate:** Keyboard navigation: all interactive elements reachable via Tab; screen reader announces step status changes; colour is not the only indicator of status (icons + text).
- **Risks:**
  1. **UI complexity:** The Learning View combines timeline, progress bars, live updates, expandable details, and embedded charts, creating a complex component that is hard to test and maintain. *Mitigation:* Break into 5 sub-components; each sub-component has a Playwright test; use SolidJS stores for state to avoid prop threading.
  2. **Real-time update storm:** If the pipeline has many steps that complete rapidly, the frontend may receive a burst of events that cause rendering jank. *Mitigation:* Batch events on the Rust side (send at most 1 batch per 50 ms); use SolidJS `batch` to coalesce signal updates.
  3. **Explanation rendering edge cases:** Very long explanation text, missing fields, or unexpected data structures from the Knowledge Engine may break rendering. *Mitigation:* Defensive rendering with null/undefined checks; validation on the IPC boundary; fallback "Explanation not available" state.
- **Success Metrics:**
  - Learning View timeline renders 50 steps in <1 second.
  - Live update latency (event emitted → UI updated) <200 ms p95.
  - Explanation View renders in <100 ms.
- **Review Gate:** Live demo: pipeline execution with 10 steps, real-time timeline updates, step detail expansion, explanation view with expandable sections; keyboard navigation demo; accessibility report.

---

## Sprint 13 — Full-Stack Integration Test

- **Sprint Goal:** Run an end-to-end integration test that spans all three tiers: Desktop → Rust Runtime → Python Knowledge Engine → back, validating the complete "goal → recommend → execute → visualize" flow.
- **Phase:** Integration & Polish
- **Teams involved:** All teams (Runtime, Knowledge, Desktop, QA, Infrastructure)
- **Modules targeted:** All CORE, KNOW, and DESK modules; INTEG-001 (Integration Test Suite), INTEG-002 (Test Fixtures), INTEG-003 (End-to-End Harness)
- **Objectives:**
  - Define and deploy the end-to-end integration test harness that launches all three tiers (Tauri desktop app, Rust runtime, Python bridge) in a CI environment.
  - Define the canonical "titanic-e2e" test case: user selects Titanic CSV → sets goal (classification, "Survived" target) → Knowledge Engine recommends a strategy → Pipeline Planner generates a plan → Rust scheduler dispatches steps → results are visualised in the desktop app.
  - Write the full E2E test as a Playwright/WebDriver test that drives the desktop UI, asserts UI state changes, and validates IPC command execution at each stage.
  - Write a headless E2E test that bypasses the UI and exercises the same flow via direct IPC commands (for CI without a display server).
  - Write service-level integration tests for each tier-to-tier boundary: Desktop→Rust, Rust→Python, Python→Rust.
- **Deliverables:**
  - E2E test harness configuration: Docker Compose or CI workflow that starts all services, waits for health checks, runs tests, collects logs and artifacts.
  - `titanic-e2e` Playwright test: records a video of the full flow, takes screenshots at each stage, asserts DOM content and IPC responses.
  - Headless E2E test: `cargo test e2e` that runs the entire flow without a window server.
  - Service-level integration tests: 5+ tests per boundary.
  - E2E test report with timing breakdown per stage.
- **Dependencies:** Sprints 1–12 complete (all modules implemented and unit-tested).
- **Entry Criteria:**
  - All unit tests and contract tests for CORE, KNOW, and DESK modules pass.
  - CI pipeline for all three workspaces is green.
  - Python Arrow IPC server can be launched as a subprocess from Rust (Sprint 8).
  - Tauri app can be launched in headless/Xvfb mode.
- **Exit Criteria:**
  - Titanic E2E test completes from launch to visualisation in under 5 minutes.
  - All 3 tier-to-tier boundary tests pass consistently across 3 consecutive CI runs.
  - Headless E2E test passes on CI without a display server (Linux).
  - **Quality Gate:** No flaky tests (each test must pass 5/5 runs); test failure produces a diagnostic artifact bundle (logs, screenshots, IPC dumps); E2E test timeout is configurable but defaults to 10 minutes.
- **Risks:**
  1. **Cross-language debugging:** When the E2E test fails, identifying which tier caused the failure is difficult. *Mitigation:* Structured logging with `trace_id` propagated across all tiers; each tier writes a single JSON log file; E2E test artifact bundle collects all logs.
  2. **CI environment limitations:** The CI runner may not have a GPU, enough RAM, or WebView2 for the desktop E2E test. *Mitigation:* Run desktop E2E only on self-hosted runner with display; run headless E2E on all runners; provide fallback "integration test lite" that tests IPC boundaries only.
  3. **Timeouts and flakiness:** Multi-process tests are inherently flaky due to timing. *Mitigation:* Implement retry logic (3 retries with exponential backoff) for the E2E test; use deterministic delays and health check polling instead of `sleep`.
- **Success Metrics:**
  - End-to-end flow completes in <5 minutes.
  - All boundary tests pass with 100% consistency over 10 CI runs.
  - E2E test failure diagnostic time (from failure report to root cause identified) ≤30 minutes.
- **Review Gate:** Live E2E test run on CI; Playwright video recording of the full flow; boundary test results; diagnostic artifact bundle demonstration.

---

## Sprint 14 — Performance Optimization

- **Sprint Goal:** Identify and resolve performance bottlenecks so that an OEDEO cycle (Observe-Explore-Decide-Execute-Observe) meets the timing budget of <30 seconds for a 1 GB dataset.
- **Phase:** Integration & Polish
- **Teams involved:** All teams
- **Modules targeted:** All modules — performance pass; PERF-001 (Benchmarking Framework), PERF-002 (Profiling Reports)
- **Objectives:**
  - Establish the performance baseline: run the E2E flow (Sprint 13) on a 1 GB dataset, measure wall-clock time and resource usage (CPU, memory, I/O) per stage.
  - Profile each tier for hotspots: Rust runtime (CPU flamegraph), Python Knowledge Engine (cProfile / py-spy), Desktop UI (Chrome DevTools performance trace).
  - Optimise top-3 bottlenecks per tier based on profiling data (target: 2× improvement for each).
  - Implement a benchmarking framework that tracks per-stage latency and resource usage on every CI run, alerting on regressions >10%.
  - Document the performance baseline, optimisation decisions, and tuning parameters in a performance report.
- **Deliverables:**
  - Performance baseline report: wall-clock time per stage for the E2E flow on 1 GB dataset.
  - Flamegraphs and profiling traces for each tier (uploaded as CI artifacts).
  - Optimisation changes (list of PRs with performance improvements).
  - Benchmarking CI job that runs nightly and publishes results to a dashboard.
  - Tuning guide: configuration parameters that affect performance (buffer sizes, thread counts, batch sizes, etc.), with recommended defaults.
- **Dependencies:** Sprint 13 (E2E test harness to measure performance baseline).
- **Entry Criteria:**
  - E2E test passes consistently and can be used as a benchmark workload.
  - Profiling tools installed and integrated with the build (flamegraph-rs, py-spy, Chrome devtools protocol).
  - Performance budget defined: OEDEO cycle <30 seconds for 1 GB CSV.
- **Exit Criteria:**
  - E2E flow on 1 GB dataset completes in <30 seconds (target) or identified as infeasible with documented remaining gap.
  - No performance regression >10% compared to baseline on any module (benchmarked CI job passes).
  - Top-3 bottlenecks per tier are documented with the optimisation applied and measured improvement.
  - **Quality Gate:** All optimisations must pass existing unit/contract/E2E tests; no optimisation reduces code readability or maintainability (review criteria).
- **Risks:**
  1. **Performance tuning rabbit hole:** Diminishing returns after optimising the first few bottlenecks; team may over-invest in marginal gains. *Mitigation:* Hard stop after 2 weeks; document remaining opportunities as "future work"; focus only on gaps >1 second per stage.
  2. **Bottleneck shifting:** Fixing one bottleneck reveals another, making it hard to declare "done." *Mitigation:* Use the 30-second total budget as the goal, not per-stage perfection; cut scope after the budget is met.
  3. **Python GIL limitations:** The Knowledge Engine may be CPU-bound in Python, limiting throughput. *Mitigation:* Profile first to confirm; if GIL is the bottleneck, consider using `multiprocessing` for parallel stages or moving critical paths to Rust via PyO3.
- **Success Metrics:**
  - E2E flow on 1 GB dataset ≤30 seconds (total wall-clock).
  - Profile stage ≤5 seconds, Recommend stage ≤3 seconds, Execute stage ≤15 seconds, Visualise stage ≤2 seconds.
  - CI benchmark regression detection flags changes >10% with <1% false positive rate.
- **Review Gate:** Performance baseline vs. optimised comparison chart; flamegraph walkthrough; CI benchmark dashboard demo; tuning guide review.

---

## Sprint 15 — Recovery + Resilience Testing

- **Sprint Goal:** Systematically test and harden the system's resilience to failures at every tier, ensuring recovery mechanisms are verified and documented.
- **Phase:** Integration & Polish
- **Teams involved:** All teams, QA (chaos engineering focus)
- **Modules targeted:** All modules — resilience pass; RES-001 (Chaos Test Suite), RES-002 (Failure Modes Document)
- **Objectives:**
  - Develop the chaos test suite that injects failures at each tier: process kill, network partition, disk full, corrupt data, memory pressure, and hung operations.
  - For each injected failure, verify that the system (a) detects the failure within a bounded time, (b) contains the failure to the affected component, (c) recovers automatically or reports a clear user-facing error, and (d) does not lose committed state.
  - Test the crash recovery path end-to-end: kill the Rust runtime mid-execution, restart, verify it resumes from the latest checkpoint and replays pending steps (from Sprint 4).
  - Test Python bridge resilience: kill the Python subprocess, verify the Rust bridge detects the loss, restarts the subprocess, and retries the pending request (from Sprint 8).
  - Update the failure modes document with all tested scenarios, recovery paths, and residual risks.
- **Deliverables:**
  - Chaos test suite: 10+ failure injection tests, each with automated verification of detection, containment, and recovery.
  - Chaos test report: for each scenario, pass/fail, recovery time, and any data loss observed.
  - Updated failure modes document (`FAILURE_MODES.md`) with a table of each failure scenario, detection mechanism, recovery action, RTO, and RPO.
  - Resilience dashboard: CI job that runs chaos tests weekly and reports results.
  - Hardening PRs (list of changes made to improve resilience based on test findings).
- **Dependencies:** Sprint 4 (checkpoint/recovery), Sprint 8 (Python bridge resilience), Sprint 13 (E2E test harness).
- **Entry Criteria:**
  - E2E test passes consistently.
  - Checkpoint/recovery and Python bridge resilience are implemented and unit-tested.
  - Chaos engineering tools available: `kill`/`taskkill`, `fallocate` (disk fill), `cgroups`/`job objects` (memory limit), `tc`/`NullFX` (network).
- **Exit Criteria:**
  - All injected single-failure scenarios result in either (a) automatic recovery within 30 seconds, or (b) a clear error message with a documented manual recovery step.
  - Zero data loss for committed checkpoints in all tested scenarios (RPO = 0 for committed data).
  - Recovery Time Objective (RTO) for automatic recovery ≤30 seconds for all single-failure scenarios.
  - **Quality Gate:** No panic/unwrapped error in the recovery path; all recovery actions are logged with a unique `recovery_id`; the system never produces an inconsistent state that requires manual database repair.
- **Risks:**
  1. **Chaos test flakiness:** Timing-dependent failure injection (e.g., kill during a specific state transition) may be non-deterministic in CI. *Mitigation:* Use structured injection points (instrumented code locations) rather than wall-clock timing; retry each scenario up to 3 times.
  2. **Residual failures:** Some failure scenarios may have no feasible automatic recovery (e.g., corrupt checkpoint directory). *Mitigation:* Document these as "manual recovery required"; provide a recovery script for each documented manual scenario.
  3. **Test environment divergence:** The chaos test environment may not reflect production failure modes. *Mitigation:* Use the same OS, filesystem, and resource limits as the target production environment; document environment assumptions.
- **Success Metrics:**
  - ≥90% of injected single-failure scenarios recover automatically.
  - RTO ≤30 seconds for all automatic recovery scenarios.
  - RPO = 0 for committed checkpoint data across all scenarios.
- **Review Gate:** Live chaos demo: kill Python process → auto-restart + retry; kill Rust runtime → checkpoint recovery; fill disk → graceful degradation; updated failure modes document walkthrough.

---

## Sprint 16 — Plugin System v1

- **Sprint Goal:** Implement a plugin system that allows users to extend the Knowledge Engine with custom Python scripts (new rules, new strategy steps, custom profilers) without modifying core code.
- **Phase:** Integration & Polish
- **Teams involved:** Knowledge (Python), Runtime (Rust) — security & sandboxing, Desktop (TypeScript) — plugin management UI
- **Modules targeted:** KNOW-012 (Plugin Loader), KNOW-013 (Plugin SDK), KNOW-014 (Plugin Registry), DESK-014 (Plugin Manager View), SEC-001 (Plugin Sandbox)
- **Objectives:**
  - Design and implement the Plugin SDK: a lightweight Python package (`alr-plugin-sdk`) with base classes/ABCs for `ProfilerPlugin`, `RulePlugin`, `StepPlugin`, and `StrategyPlugin`.
  - Build the Plugin Loader that discovers plugins from a configurable directory, validates their manifest (`plugin.yaml`), checks required SDK version, and loads them into the Knowledge Engine namespace.
  - Implement the Plugin Registry that tracks loaded plugins, their capabilities, version, and author metadata.
  - Implement basic plugin sandboxing: plugins run in a restricted Python environment with limited filesystem access, no network access by default, and a configurable memory limit.
  - Build a Plugin Manager view in the desktop app: list installed plugins, enable/disable, view metadata, and see plugin logs.
  - Write reference plugins: custom rule plugin, custom step plugin, custom profiler plugin—as documentation and test fixtures.
- **Deliverables:**
  - `alr-plugin-sdk` Python package published to the workspace registry.
  - `alr-plugin-loader` Python package with `PluginLoader`, `ManifestValidator`, `PluginInstance`.
  - `alr-plugin-registry` Python package with `PluginRegistry`, `CapabilityIndex`, `PluginMetadata`.
  - Plugin sandbox implementation (restricted `exec` with resource limits).
  - `PluginManagerView.tsx` desktop component with plugin list, toggle, metadata, and log viewer.
  - 3 reference plugins with full source, manifest, and test suite.
  - Plugin developer documentation: tutorial, API reference, and best practices.
- **Dependencies:** Sprint 6 (Rule Engine), Sprint 7 (Step Library), Sprint 12 (Desktop views for plugin management).
- **Entry Criteria:**
  - Knowledge Engine packages are stable with documented public APIs.
  - Desktop workspace layout supports a new "Plugins" navigation item.
  - Python sandboxing primitives (`resource`, `os.setrlimit`, or `subprocess` with reduced privileges) are available and tested.
- **Exit Criteria:**
  - Plugin Loader discovers, validates, and loads a plugin from the filesystem.
  - A custom rule plugin is evaluated by the Rule Engine and produces correct results.
  - Plugin sandbox prevents a malicious plugin from accessing the filesystem or network (tested).
  - Plugin Manager UI lists plugins, toggles them, and shows logs.
  - **Quality Gate:** Plugin SDK has 100% API documentation coverage; all plugins must declare a version and SDK version in their manifest; the loader rejects plugins with missing or incompatible SDK version.
- **Risks:**
  1. **Plugin security:** A malicious plugin could escape the sandbox and access sensitive data or the network. *Mitigation:* Default-deny sandbox with explicit opt-in for each permission; run plugins in a subprocess with reduced privileges; audit plugin code before loading (hash-based allowlist for enterprise).
  2. **SDK compatibility:** Plugin authors may depend on internal APIs that change between releases. *Mitigation:* The Plugin SDK is a separate package with semantic versioning; the Plugin Loader checks SDK version compatibility at load time; deprecation warnings for removed APIs.
  3. **UI complexity of plugin management:** Users need to install, update, configure, and troubleshoot plugins. *Mitigation:* Keep v1 simple: manual filesystem install only (drag-drop plugin directory), basic enable/disable toggle, and log viewer. Plugin marketplace and auto-update deferred to v2.
- **Success Metrics:**
  - Plugin Loader loads a plugin in <500 ms.
  - Custom rule plugin evaluated in <50 ms (within Rule Engine pipeline).
  - Plugin sandbox blocks all 5 tested escape attempts (filesystem read, network connect, fork bomb, memory exhaustion, import blacklist bypass).
- **Review Gate:** Live demo: install a plugin by dropping it into the plugins directory → see it appear in Plugin Manager → enable it → verify it affects recommendations → view plugin logs; sandbox escape attempt demo (blocked).

---

## Sprint 17 — Packaging + Distribution

- **Sprint Goal:** Produce installable packages (MSI, DMG, AppImage) for all three target platforms, with signed binaries, auto-update support, and a verified installation workflow.
- **Phase:** Integration & Polish
- **Teams involved:** Infrastructure, Desktop (TypeScript), all teams (dependency verification)
- **Modules targeted:** INFRA-007 (Installer Build), INFRA-008 (Code Signing), INFRA-009 (Auto-Update), INFRA-010 (Release Pipeline)
- **Objectives:**
  - Configure Tauri bundler to produce MSI (Windows), DMG (macOS), and AppImage (Linux) installers with correct metadata, icons, and file associations.
  - Integrate code signing: Authenticode (Windows), notarization (macOS), and GPG (Linux AppImage).
  - Implement auto-update: Tauri's built-in updater with a JSON update manifest hosted on GitHub Releases or a static server.
  - Test the full install/upgrade/uninstall workflow on clean OS installations for all three platforms.
  - Verify that the installed application can run the end-to-end flow (Sprint 13) successfully.
  - Produce a release checklist document for future releases.
- **Deliverables:**
  - MSI installer (Windows) — signed, tested on Windows 10 and Windows 11.
  - DMG bundle (macOS) — signed, notarized, tested on macOS 14+ (Sonoma).
  - AppImage (Linux) — GPG-signed, tested on Ubuntu 22.04 and Fedora 38.
  - Update manifest JSON file hosted on the release artifact store.
  - Release checklist (`RELEASE_CHECKLIST.md`) with 20+ verification steps.
  - Installation test suite: Playwright tests that verify the installed app launches, runs E2E, and uninstalls cleanly.
- **Dependencies:** Sprint 9 (Tauri build pipeline), Sprint 16 (all features complete and stable).
- **Entry Criteria:**
  - E2E test passes consistently on developer machines on all three OSes.
  - Code signing certificates obtained: Windows EV code signing cert, Apple Developer ID cert, GPG key.
  - Tauri v2 bundler configuration verified to produce installers locally.
- **Exit Criteria:**
  - Installer for each platform is produced by CI, signed, and downloadable from the release page.
  - Fresh installation → launch → E2E flow → uninstall leaves no residual files or registry entries (verified by test).
  - Auto-update: change version → publish new release → installed app detects update → downloads → installs → relaunches (tested on all three platforms).
  - **Quality Gate:** All installers pass VirusTotal scan (zero detections); macOS notarization returns "success"; Windows SmartScreen does not block the installer (configured with proper reputation); AppImage passes `appimagetool` lint.
- **Risks:**
  1. **Code signing logistics:** Obtaining and securing signing certificates, especially EV certs, involves lead time and cost. *Mitigation:* Start certificate procurement in Sprint 15; use a hardware token or cloud HSM for key storage; CI signs via the cloud signing service.
  2. **macOS notarization failures:** Apple's notarization process can reject builds for subtle reasons (entitlements, hardened runtime, missing libraries). *Mitigation:* Run `stapler validate` in CI; maintain a notarization troubleshooting guide; allocate 2 buffer days for notarization fixes.
  3. **Cross-platform installer differences:** Each platform has unique installer quirks (MSI component GUIDs, DMG background, AppImage desktop integration). *Mitigation:* Use Tauri bundler defaults where possible; dedicate one engineer per platform for installer polish; test on clean VMs.
- **Success Metrics:**
  - Installer size ≤200 MB (compressed) for all platforms.
  - Installation time ≤60 seconds on modern hardware.
  - Auto-update completes in ≤2 minutes (download + install + relaunch) for a 50 MB update.
- **Review Gate:** Live demo: clean Windows VM → download MSI → install → launch → run E2E → auto-update → uninstall → verify no residuals; signing certificate verification; release checklist walkthrough.

---

## Sprint 18 — Final Testing + Documentation

- **Sprint Goal:** Conduct final release verification, produce release documentation, a known-issues list, and a release candidate build that is ready for sign-off.
- **Phase:** Integration & Polish
- **Teams involved:** All teams
- **Modules targeted:** All modules; REL-001 (Release Candidate), REL-002 (Release Notes), REL-003 (Known Issues), REL-004 (User Documentation)
- **Objectives:**
  - Perform a full regression test suite run (all unit, contract, integration, E2E, chaos, and performance tests) against the release candidate build.
  - Write comprehensive release notes covering new features, breaking changes, migration guide, and performance improvements.
  - Compile a known-issues list with severity, workaround, and planned fix version for every open defect.
  - Complete user-facing documentation: installation guide, quick-start tutorial, user manual, and configuration reference.
  - Conduct a release readiness review with all team leads: go/no-go decision.
  - Tag the release candidate in the repository, publish build artifacts, and draft the GitHub Release.
- **Deliverables:**
  - Release candidate (tagged `v1.0.0-rc.1`) with signed installers for all platforms.
  - Full regression test report: test suite name, total tests, passed, failed, skipped, duration.
  - Release notes (`RELEASE_NOTES_v1.0.0.md`) formatted with sections: Highlights, New Features, Breaking Changes, Bug Fixes, Performance, Known Issues.
  - Known-issues document (`KNOWN_ISSUES_v1.0.0.md`) with severity matrix.
  - User documentation: `INSTALL.md`, `QUICKSTART.md`, `USER_GUIDE.md`, `CONFIG_REFERENCE.md`.
  - Release readiness review meeting minutes and sign-off checklist.
- **Dependencies:** Sprints 1–17 complete (all features implemented, tested, packaged).
- **Entry Criteria:**
  - Sprint 17 installers are produced and pass installation tests.
  - All P0 and P1 defects are closed (fixed or deferred with documented rationale).
  - E2E test passes on all three platforms.
- **Exit Criteria:**
  - Full regression suite passes with ≥99% pass rate (no P0/P1 failures).
  - Release candidate signed installers available for download.
  - Release notes and known-issues list reviewed and approved by all team leads.
  - Go/no-go decision: all leads sign off, or a documented list of exceptions with go-around plan.
  - **Quality Gate:** No open security vulnerabilities (verified by `cargo audit`, `npm audit`, `pip audit`); all documentation has been proofread; no placeholder text remains.
- **Risks:**
  1. **Last-minute defects:** A critical defect discovered during final testing could delay the release. *Mitigation:* Hard deadline with a 1-week buffer; classify defects as P0 (must-fix), P1 (should-fix), P2 (nice-to-fix); defer P1/P2 to first patch release.
  2. **Documentation gaps:** Incomplete or inaccurate documentation undermines the release. *Mitigation:* Documentation reviewed by a technical writer (if available) or a team member from a different team; user documentation tested by a person not involved in development.
  3. **Release process errors:** Mistakes in tagging, signing, or publishing artifacts can delay or corrupt the release. *Mitigation:* Release checklist with 20+ steps; dry-run the release process in Sprint 17; two-person rule for tagging and publishing.
- **Success Metrics:**
  - Regression suite pass rate ≥99%.
  - Release candidate published on schedule.
  - Zero P0 defects at release time.
  - Release notes published with the release.
- **Review Gate:** Release readiness review meeting: regression report walkthrough, known-issues review, release notes review, go/no-go vote; final sign-off document.

---

## Sprint Summary Table

| Sprint | Phase | Focus | Key Deliverable | Risk |
|--------|-------|-------|-----------------|------|
| 1 | Foundation | Build system, toolchain, CI/CD | Monorepo scaffold, CI passing | Toolchain compatibility |
| 2 | Core Runtime | State Repository + Event Bus | SR + EB operational, passing contract tests | IPC design |
| 3 | Core Runtime | Runtime Kernel + EE state machine | EE state machine with legal transitions | State machine completeness |
| 4 | Core Runtime | Scheduler + Checkpoint + Recovery | Scheduler dispatches steps, checkpoint create/restore | Checkpoint consistency |
| 5 | Knowledge | Dataset Discovery + Profiler | Profile computed for sample CSV | Polars integration |
| 6 | Knowledge | Rule Evaluator + Recommendation | Strategies ranked for sample dataset | Rule coverage |
| 7 | Knowledge | Explanation Generator + Pipeline Planner | Explanations generated, pipeline decomposed | Explanation quality |
| 8 | Knowledge | Arrow IPC integration (Rust↔Python) | Rust sends data to Python, Python returns recommendations | Schema compatibility |
| 9 | Desktop | Tauri shell + SolidJS scaffold | Desktop window with SolidJS rendering, Tauri IPC bridge | Tauri+Solid setup |
| 10 | Desktop | Workspace + Explorer views | Welcome view, goal definition working | State management |
| 11 | Desktop | Visualization integration | Living charts rendering from EE data | D3+Solid interop |
| 12 | Desktop | Learning + Explanation views | Reflection view complete, explanations displayed | UI complexity |
| 13 | Integration | Full-stack integration test | End-to-end: goal → recommend → execute → visualize | Cross-language bugs |
| 14 | Integration | Performance optimization | OEDEO cycles meet timing budgets | Performance tuning |
| 15 | Integration | Recovery + resilience testing | All failure scenarios tested, recovery verified | Edge cases |
| 16 | Polish | Plugin system v1 | Python script plugins working | Plugin security |
| 17 | Polish | Packaging + distribution | MSI/DMG/AppImage installers tested | PyInstaller compatibility |
| 18 | Release | Final testing + documentation | Release candidate, known issues list | Last-minute defects |

---

## Risk Burndown

| Sprint | Top Risk | Likelihood | Impact | Mitigation |
|--------|----------|-----------|--------|------------|
| 1 | Toolchain compatibility | Medium | High | Pin versions, test matrix |
| 2 | IPC schema design | Medium | High | Flatbuffers with field reserves |
| 3 | State machine completeness | Low | High | Formal review before impl |
| 4 | Checkpoint consistency | Medium | Critical | Copy-on-write + two-phase commit |
| 5 | Polars API stability | Medium | Medium | Pin version, adapter pattern |
| 6 | Rule coverage gaps | Medium | Medium | Default strategy fallback |
| 7 | Explanation quality | Medium | Medium | Sentence templates + confidence label |
| 8 | Schema compatibility | Medium | High | Schema fingerprint on connect |
| 9 | Tauri + SolidJS integration | High | Medium | Pin known-good versions |
| 10 | State management complexity | Medium | Medium | Global SolidJS store |
| 11 | D3 + SolidJS interop | Medium | Medium | D3 isolated in createEffect |
| 12 | UI complexity | High | Medium | Sub-component decomposition |
| 13 | Cross-language debugging | High | High | Trace ID propagation |
| 14 | Performance rabbit hole | Medium | Medium | Hard stop at 2 weeks |
| 15 | Chaos test flakiness | Medium | Medium | Structured injection points |
| 16 | Plugin security | High | Critical | Default-deny sandbox |
| 17 | Code signing logistics | Medium | Medium | Start procurement early |
| 18 | Last-minute defects | Medium | High | Buffer week, P0/P1/P2 triage |

---

## Glossary

| Term | Definition |
|------|-----------|
| **ALR** | Autonomous Learning Runtime — the system being built |
| **ADR** | Architecture Decision Record |
| **Arrow IPC** | Apache Arrow Inter-Process Communication — zero-copy data transfer format |
| **CORE** | Core Runtime module prefix (Rust workspace) |
| **DESK** | Desktop module prefix (TypeScript workspace) |
| **EE** | Execution Engine — the state machine that drives learning workloads |
| **E2E** | End-to-End (testing) |
| **IPC** | Inter-Process Communication |
| **KNOW** | Knowledge Engine module prefix (Python workspace) |
| **OEDEO** | Observe-Explore-Decide-Execute-Observe — the learning cycle |
| **RPO** | Recovery Point Objective — maximum acceptable data loss |
| **RTO** | Recovery Time Objective — maximum acceptable downtime |
| **SR** | State Repository — persistent key-value store for runtime state |
| **EB** | Event Bus — topic-based publish/subscribe messaging layer |
| **Tauri** | Desktop application framework (Rust backend + webview frontend) |

---

*End of Sprint Plan. This document is an execution guide and should be updated after each sprint review with actual results, velocity, and adjusted scope for remaining sprints.*
