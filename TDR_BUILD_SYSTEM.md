# TDR: Build System

| Field | Value |
|---|---|
| **TDR ID** | TDR-BUILD-001 |
| **Title** | Build System for Autonomous Learning Runtime (ALR) |
| **Status** | Proposed |
| **Date** | 2026-07-05 |
| **Owner** | Architecture Team |
| **Approver** | ALR Architecture Board |

---

## Context

The Autonomous Learning Runtime (ALR) is a multi-language, multi-layered platform for constructing, training, validating, deploying, and monitoring autonomous learning agents. The architecture is divided into four layers spanning 32 modules, each implemented in the language best suited to its domain:

| Layer | Primary Language | Module Count | Responsibility |
|---|---|---|---|
| Hardware Abstraction | Rust | 8 | GPU orchestrator, memory pool, PCIe transport, FPGA bridge, NUMA scheduler, power capping, sensor HAL, device discovery |
| Runtime Core | Rust | 10 | Execution engine, agent lifecycle, inter-process communication (Arrow IPC), state manager, scheduler, checkpoint engine, telemetry bus, security sandbox, policy enforcer, hot-reload controller |
| Knowledge Layer | Python | 8 | Knowledge graph, embedding pipeline, vector store adapter, online learning loop, concept drift detector, model registry, experiment tracker, metadata catalog |
| User Interface | TypeScript (Tauri) | 6 | Agent dashboard, pipeline designer, monitoring console, configuration editor, audit log viewer, API playground |

The build system must coordinate compilation, dependency resolution, testing, packaging, and artifact publishing across all four layers while supporting three distinct language ecosystems. This document records the architectural decision for the build toolchain and orchestration strategy.

### Problem Statement

ALR development teams work concurrently across Rust, Python, and TypeScript codebases. Without a unified build strategy, each team naturally adopts its own tooling, leading to inconsistent build pipelines, duplicated CI configuration, incompatible artifact formats, and prolonged integration cycles. The organization seeks a single build coordination layer that respects each language's native tooling while providing a unified interface for developers and CI/CD pipelines.

### Decision Drivers

1. **Multi-language coordination** — The build system must orchestrate builds across Rust, Python, and TypeScript, respecting inter-module dependencies (e.g., Rust must emit Arrow schemas before Python knowledge modules can compile their IPC stubs).

2. **Cross-platform parity** — ALR targets Windows, macOS, and Linux. Every build command must produce identical artifacts on all three platforms, and CI must run the same pipeline on each.

3. **Developer experience** — A local `build` command should resolve and compile all changed modules within seconds. Warm cache hits should be near-instant. New contributors must be able to build the full stack with a single bootstrap command.

4. **CI/CD speed** — A full clean build on CI must complete within 15 minutes. Incremental builds (the common case) must complete within 5 minutes. Caching must persist across CI runs.

5. **Dependency isolation** — Python and TypeScript dependency graphs must be hermetic and reproducible. Phantom dependencies (accidental use of undeclared transitive packages) must be prevented at the package-manager level.

6. **Tauri integration** — The Tauri desktop shell combines a Rust backend with a TypeScript frontend. The build system must handle the Tauri build lifecycle (Rust compilation + Vite bundling + native resource embedding) as a single coordinated step.

7. **Rust–Python IPC compatibility** — Arrow IPC schemas are defined in Rust and consumed in Python. The build graph must encode this dependency so that Python stub generation runs after the Rust schema crate is compiled.

---

## Requirements

### Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| F-01 | Build any single module in isolation with a single command | Must |
| F-02 | Build the entire system end-to-end with a single command | Must |
| F-03 | Execute tests at the module, layer, and integration level | Must |
| F-04 | Generate and publish distributable artifacts (binaries, wheels, packages) | Must |
| F-05 | Run linting, formatting, and type-checking as part of the build pipeline | Should |
| F-06 | Generate documentation (API docs, architecture docs) from source | Should |
| F-07 | Support incremental builds with dependency-graph-aware caching | Must |
| F-08 | Produce the same artifacts on Windows, macOS, and Linux | Must |

### Non-Functional Requirements

| ID | Requirement | Target |
|---|---|---|
| N-01 | Clean build time (CI) | ≤ 15 minutes |
| N-02 | Incremental build time (CI) | ≤ 5 minutes |
| N-03 | Warm local build (single module) | ≤ 3 seconds |
| N-04 | Developer bootstrap time (first clone to buildable) | ≤ 30 minutes |
| N-05 | Configuration file lines of YAML/TOML (total) | ≤ 500 lines |
| N-06 | Learning curve for new team member | ≤ 1 day to productive |

### Constraints

- Rust toolchain must be installed via `rustup` (standard Rust ecosystem practice).
- Python must use a modern, fast package manager; `pip` alone is insufficiently performant for the 200+ transitive dependencies in the Knowledge Layer.
- TypeScript must use a strict, disk-efficient package manager that prevents phantom dependencies.
- The Tauri build process must remain compatible with `tauri build` and `tauri dev` commands.
- No Docker dependency for local development (CI may optionally use containers for isolation).

---

## Alternatives Evaluated

### 1. Nx

Nx is a popular monorepo build system with excellent TypeScript support, plugin ecosystem, and distributed task execution (Nx Cloud). It offers dependency graph visualization and caching similar to Turborepo.

**Advantages:**
- Mature plugin system with first-class support for TypeScript, Angular, React, Node.js.
- Nx Cloud provides remote caching and distributed task execution out of the box.
- Built-in code generation and scaffolding.
- Strong community and documentation.

**Disadvantages:**
- Primarily JavaScript/TypeScript-centric; Rust and Python support requires community plugins or custom executors that are less mature.
- Configuration surface is large (`workspace.json`, `nx.json`, project-level `project.json` files) — estimated 800+ lines of configuration for ALR's 32 modules.
- Plugin ecosystem does not include first-class Cargo or uv integration; would require maintaining custom executors for `cargo build` and `uv sync`.
- Opinionated project graph conventions that do not map naturally to multi-language repositories where each language has its own canonical project structure.
- Overkill for a team of the current size; the distributed execution features add operational complexity.

**Verdict:** Rejected. Nx is a strong tool for JavaScript-centric monorepos but introduces unnecessary configuration overhead and foreign abstractions for a Rust–Python–TypeScript stack.

### 2. Bazel

Bazel is Google's build system, designed for repositories with hundreds of thousands of files and multiple languages. It uses its own `BUILD` files to define build rules with strict hermeticity and remote caching.

**Advantages:**
- True multi-language support with official rules for C++, Java, Python, Go, and community rules for Rust (`rules_rust`) and TypeScript (`rules_js`).
- Strict hermetic builds eliminate "works on my machine" problems.
- Distributed caching and remote execution scale to very large teams.
- Correct incremental rebuilds based on content hashing (not timestamps).

**Disadvantages:**
- Extremely steep learning curve — team members would need to learn Bazel's Starlark language and its rule system before being productive.
- Build files must be written for every module, duplicating information already present in `Cargo.toml`, `pyproject.toml`, and `package.json`.
- `rules_rust` is community-maintained and often lags behind Rust toolchain releases; may not support all Cargo features (e.g., procedural macros, build scripts, cargo workspaces).
- Bazel's Python rules (`rules_python`) do not integrate well with `pip` or `uv`, requiring manual dependency declarations that bypass Python's ecosystem tools.
- Developer experience is poor for a project of ALR's size (32 modules); the overhead of maintaining Bazel configuration outweighs the benefits for teams under 50 engineers.
- CI setup is complex, requiring Bazel remote cache or remote execution infrastructure.

**Verdict:** Rejected. Bazel is appropriate for very large repositories (Google, Uber, Twitter) but introduces unacceptable complexity for ALR's current scale. The maintenance cost of Starlark build files and multi-language rules would slow development velocity.

### 3. CMake

CMake is the de facto build system for C and C++ projects, with growing support for other languages.

**Advantages:**
- Industry standard for C/C++; well-understood by systems programmers.
- `FetchContent` and `CPack` provide dependency management and packaging.
- Cross-platform support is mature.
- Some community support for Rust via `Corrosion` and Python via `pybind11`.

**Disadvantages:**
- Designed for C/C++ compilation models; Rust integration via Corrosion is a workaround, not a first-class feature.
- No native understanding of Python packaging (wheels, `pyproject.toml`, virtual environments) or TypeScript (npm packages, bundlers).
- Build scripts (CMakeLists.txt) would need to shell out to `cargo`, `uv`, and `pnpm`, losing fine-grained dependency tracking.
- Does not provide caching as a built-in feature; relies on external tools (ccache, sccache).
- Awkward Tauri integration — Tauri's native build process uses Cargo under the hood, and wrapping it in CMake would introduce an unnecessary abstraction layer.

**Verdict:** Rejected. CMake solves problems ALR does not have (complex C++ compilation configuration) and fails to solve problems ALR does have (multi-language dependency graph coordination).

### 4. Just Makefiles

Using a combination of `just` (a command runner) and hand-written Makefiles to orchestrate builds.

**Advantages:**
- Minimal tooling dependency — every system has `make` or can install `just`.
- Full control over build commands with no abstraction overhead.
- Simple to understand and debug — each recipe is an explicit shell command.

**Disadvantages:**
- No dependency graph awareness — `make` has file-level dependencies but cannot model `cargo build` → `uv pip install` → `pnpm build` as a directed acyclic graph with caching.
- No built-in caching beyond file timestamps; would need to implement custom caching logic or integrate a separate cache tool.
- Would require significant scripting to achieve parallel builds with correct ordering.
- No remote caching for CI; every CI run would start from scratch or depend on fragile custom caching scripts.
- Cross-platform portability requires careful shell command quoting and OS detection.
- No integration with language-specific toolchains (cargo workspace, uv lockfile, pnpm workspaces) — each recipe would re-implement or shell out to these tools without any intelligence.

**Verdict:** Rejected. Makefiles are adequate for simple build pipelines but cannot handle the complexity of a coordinated 32-module, three-language build with caching, dependency ordering, and cross-platform guarantees.

### 5. Docker-based Builds

Using Docker containers to build every component in an isolated, reproducible environment.

**Advantages:**
- Absolute reproducibility — every build happens in the same container image regardless of the developer's host OS.
- Dependency isolation is guaranteed by container boundaries.
- CI/CD pipelines naturally use containers, so local and CI builds are identical.
- Multi-stage builds can produce minimal final images.

**Disadvantages:**
- Heavy — developers must run Docker Desktop or equivalent, adding 2–4 GB of memory overhead even for simple build commands.
- Build performance inside containers on macOS and Windows is degraded due to filesystem translation layers (osxfs, gRPC FUSE).
- Tauri desktop applications require native GUI libraries and hardware access (GPU for inference); running the development server inside a container adds significant complexity for window management and device passthrough.
- Does not replace language-specific package managers; containers still run `cargo`, `pip`, and `npm` inside, so the build-dependency problem is shifted but not solved.
- Artifact handling between containers and the host requires volume mounting, which complicates caching and incremental builds.
- Adds an additional tool (Docker) to the developer toolchain with its own learning curve and failure modes.

**Verdict:** Rejected. Docker is recommended for CI/CD isolation and release packaging but not as the primary build orchestration tool for local development. The overhead for desktop application development outweighs the reproducibility benefits.

---

## Decision

**Adopt Cargo (Rust) + uv (Python) + pnpm (TypeScript) + Turborepo (coordination) as the ALR build system.**

### Tool Selection

| Language | Tool | Version | Purpose |
|---|---|---|---|
| Rust | Cargo | Stable (1.80+) | Compilation, dependency resolution, testing, benchmarking, documentation generation |
| Python | uv | 0.4+ | Package management, virtual environment creation, dependency resolution, lockfile management |
| TypeScript/Node.js | pnpm | 9+ | Package management, workspace management, dependency isolation |
| All (orchestration) | Turborepo | 2+ | Build orchestration, task dependency graph, caching (local + remote), parallel execution |

### Tool Details

**Cargo** — The Rust programming language's native build system and package manager. ALR uses `cargo workspace` to organize 18 Rust crates across the Hardware Abstraction Layer and Runtime Core. Each crate has its own `Cargo.toml`; the workspace root `Cargo.toml` defines shared dependencies, profiles, and workspace members. All standard Cargo commands apply without modification: `cargo build`, `cargo test`, `cargo bench`, `cargo doc`, `cargo clippy`, `cargo fmt`. The Rust-analyzer LSP uses the same `Cargo.toml` metadata for IDE support, ensuring consistency between editor and CLI builds.

**uv** — A modern Python package manager written in Rust by Astral (the company behind Ruff, the Rust-based Python linter). uv replaces pip, pip-tools, pipenv, Poetry, and PDM with a single tool offering dramatic performance improvements (10–100x faster than pip). Key features used by ALR:
- `uv sync` — Install dependencies from a `pyproject.toml` and `uv.lock` file, creating or updating a virtual environment.
- `uv lock` — Generate or update the lockfile with deterministic dependency resolution.
- `uv run` — Run a command within the project's virtual environment without manual activation.
- `uv pip` — Compatible interface for `pip` commands, allowing gradual migration.
- `uv add` / `uv remove` — Manage dependencies in `pyproject.toml` with automatic lockfile updates.

uv's Rust-native implementation aligns with ALR's technology stack and ensures fast dependency resolution even for the Knowledge Layer's 200+ transitive dependencies.

**pnpm** — A fast, disk-efficient package manager for TypeScript and JavaScript. Unlike npm or Yarn, pnpm uses content-addressable storage and hard links to avoid duplicating package files across projects in a monorepo. More importantly, pnpm enforces strict dependency isolation — a package can only import dependencies declared in its own `package.json`, preventing phantom dependencies that plague npm and Yarn monorepos. ALR uses pnpm workspaces to manage the six TypeScript packages in the User Interface Layer.

**Turborepo** — A high-performance build system for monorepos that orchestrates tasks across multiple package managers. Turborepo understands the dependency graph between tasks (e.g., `build` depends on `test`) and uses caching to avoid re-running unchanged tasks. Key features:
- **Task graph**: Define task dependencies in `turbo.json`. Turborepo determines the execution order and maximizes parallelism.
- **Caching**: Every task output is cached by content hash. Local cache hits restore artifacts instantly; remote cache (Turbo Server or compatible) shares cache across CI runs and team members.
- **Parallel execution**: Unrelated tasks run in parallel, respecting machine core count.
- **`turbo run`**: The single command to build, test, lint, or format the entire repository or a subset of packages.

---

## Multi-Language Build Architecture

The following diagram illustrates how the four tools work together in the ALR build system:

```
┌─────────────────────────────────────────────────────────────────────┐
│                     Turborepo (turbo.json)                           │
│  Orchestrates task graph • Manages cache • Parallel execution        │
│  Invokes: cargo, uv, pnpm as task commands                           │
└──┬──────────────────┬──────────────────┬───────────────────────────┘
   │                  │                  │
   ▼                  ▼                  ▼
┌────────────┐  ┌────────────┐  ┌──────────────────┐
│   Cargo    │  │    uv      │  │      pnpm         │
│ (Rust)     │  │ (Python)   │  │ (TypeScript)      │
│            │  │            │  │                    │
│ 18 crates  │  │  8 packages│  │ 6 packages         │
│ workspace  │  │ workspace  │  │ workspace          │
│            │  │            │  │                    │
│ cargo test │  │ uv sync    │  │ pnpm install       │
│ cargo build│  │ uv run     │  │ pnpm build         │
│ cargo doc  │  │ uv lock    │  │ pnpm test          │
│ cargo bench│  │ uv build   │  │ pnpm lint          │
│ cargo clippy│ │ uv publish │  │ pnpm format        │
└────────────┘  └────────────┘  └──────────────────┘
       │               │                  │
       │               │                  │
       ▼               ▼                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        Shared Artifacts                              │
│                                                                      │
│  • Arrow IPC schemas (Rust → Python)                                 │
│  • Tauri binaries (Rust + TypeScript)                                │
│  • Python wheels (for Knowledge Layer distribution)                  │
│  • TypeScript packages (for UI distribution)                         │
│  • Documentation (cargo doc + TypeScript API docs)                   │
└─────────────────────────────────────────────────────────────────────┘
```

### Task Dependency Graph

The Turborepo `turbo.json` defines the following task graph:

```
bootstrap
  └─ rust:build
  │    └─ rust:test
  │    └─ rust:lint (clippy + fmt)
  │    └─ rust:docs
  │    └─ schema:generate (Arrow IPC schemas) ────┐
  │                                                │
  python:bootstrap                                  │
  └─ python:sync (uv sync)                         │
  └─ python:generate-stubs (from Arrow schemas) ◄──┘
  └─ python:test                                    │
  └─ python:lint (ruff)                             │
  │                                                  │
  typescript:bootstrap ──────────────────────────────┤
  └─ pnpm:install                                    │
  └─ pnpm:build                                      │
  └─ pnpm:test                                       │
  └─ pnpm:lint (eslint + prettier)                   │
  │                                                  │
  tauri:dev (combines rust:build + pnpm:build) ──────┘
  tauri:build (release build)
```

Turborepo resolves this task graph every time `turbo run` is invoked, skipping tasks whose inputs (source files, dependencies, environment variables) have not changed since the last successful run.

### Cache Strategy

| Cache Level | Tool | Scope | Lifetime |
|---|---|---|---|
| Task output | Turborepo | Per-task (e.g., `rust:build` output artifacts) | Persistent (local + remote up to 30 days) |
| Cargo target | sccache (optional) | Rust compilation units | Shared across branches |
| uv packages | uv cache | Python package downloads and wheels | Persistent (automatic) |
| pnpm store | pnpm store | TypeScript package files | Persistent (automatic) |

---

## Key Justification

### 1. Language-Native Respect

Each tool is the canonical or best-in-class choice for its respective language ecosystem:

- **Cargo** is not just Rust's build system — it is Rust's package manager, test runner, documentation generator, and linter orchestrator. Wrapping it in an abstraction layer would lose functionality.
- **uv** is measurably faster than pip and Poetry, aligns with the Rust-native technology stack, and provides a drop-in replacement for pip commands.
- **pnpm** is the only major Node.js package manager that enforces strict dependency isolation by default, preventing a common class of monorepo bugs.

### 2. Turborepo as a Thin Coordination Layer

Turborepo does not replace any of the language-specific tools. It simply invokes them in the correct order with appropriate caching. This means developers can drop down to any individual tool (`cargo build -p my-crate`, `uv run pytest`, `pnpm build --filter @alr/dashboard`) without going through Turborepo. The coordination layer adds value for full-stack builds and CI without taking away developer autonomy.

### 3. Caching Performance

Turborepo's content-addressable caching, combined with each tool's internal cache (sccache for Rust, uv cache for Python, pnpm store for TypeScript), ensures that the common case — changing a single module — is near-instant. On CI, Turborepo's remote cache means that only the changed packages and their dependents are rebuilt, even across different CI runs and developers.

### 4. Tauri Compatibility

Tauri's build process (`tauri build`) is a Rust Cargo command that internally invokes the TypeScript bundler (Vite) via the Tauri CLI. Turborepo respects this by defining a `tauri:build` task that depends on `rust:build` and `typescript:build` but does not attempt to intercept or modify Tauri's internal build flow. This ensures compatibility with future Tauri versions.

### 5. Minimal Configuration

The total configuration surface is approximately 120 lines across `turbo.json` (root), `Cargo.toml` workspace definitions (18 crates), `pyproject.toml` files (8 packages), and `package.json` / `pnpm-workspace.yaml` (6 packages). This is significantly less than the estimated 800+ lines required for Nx or the Starlark BUILD files required for Bazel.

---

## Consequences

### Positive Consequences

1. **Fast local development** — Developers working on a single module (e.g., the Arrow IPC schema crate) can build, test, and lint that module with `turbo run rust:build --filter=alr-arrow-schema`, completing in under 3 seconds with a warm cache.

2. **Consistent CI pipeline** — The same `turbo run ci` command runs on Windows, macOS, and Linux, ensuring identical build sequences across platforms.

3. **Gradual adoption** — Teams can adopt Turborepo incrementally. A Python-only developer can continue using `uv sync && uv run pytest` without learning Turborepo; the orchestration layer becomes relevant only when cross-language builds are needed.

4. **Remote cache** — CI builds are accelerated by Turborepo's remote cache. A PR that changes only a TypeScript component rebuilds only the six TypeScript packages, reusing cached Rust and Python artifacts from the base branch.

5. **Dependency isolation** — pnpm's strict mode catches undeclared dependency usage at install time rather than at runtime, eliminating a class of subtle bugs that previously required manual code review to detect.

6. **Arrow schema synchronization** — The Turborepo task graph encodes the dependency from Python stub generation to Rust schema compilation, guaranteeing that Python packages always consume the latest schema format.

### Negative Consequences

1. **Toolchain breadth** — Developers must install and maintain four tools (cargo, uv, pnpm, Turborepo CLI) plus their respective toolchains (rustc, Python interpreter, Node.js). This increases the initial bootstrap surface compared to a single-tool monorepo.

2. **Turborepo remote cache infrastructure** — Remote caching requires a Turborepo-compatible remote cache server (Turbo Server, Vercel Remote Caching, or a custom S3-compatible cache). This adds operational overhead for the CI/CD infrastructure team.

3. **uv ecosystem maturity** — While uv is production-ready, its ecosystem is younger than pip or Poetry. Some Python tools (e.g., certain pytest plugins, coverage tools) may have compatibility edge cases that require workarounds.

4. **Turborepo is JavaScript-centric** — Turborepo is written in Go and is language-agnostic, but its configuration conventions (task definition in `turbo.json`) assume familiarity with JavaScript/TypeScript monorepo patterns. Rust and Python developers may initially find the configuration model unfamiliar.

5. **Cache invalidation complexity** — Turborepo's caching is based on file content hashes, environment variables, and task dependencies. If a task has a non-hermetic input (e.g., a generated file that changes nondeterministically), cache hits may produce stale outputs. Developers must understand Turborepo's cache key computation to debug such issues.

### Mitigations

| Negative Consequence | Mitigation |
|---|---|
| Toolchain breadth | Provide a `make setup` bootstrap command that installs all tools via `rustup`, `uv`, `corepack`, and a one-line Turborepo CLI install. Document in CONTRIBUTING.md. |
| Remote cache infrastructure | Start with local-only caching; introduce remote cache when CI build times exceed 15 minutes post-baseline. Use an S3-compatible bucket (Cloudflare R2 or MinIO) to minimize cost. |
| uv ecosystem maturity | Pin uv to a specific minor version; maintain a `requirements.txt` fallback for critical Python dependencies as a safety net. |
| Turborepo learning curve | Create a `turbo.json` quick-reference guide and cross-language build examples in the repository wiki. |
| Cache invalidation | Write a CACHE_ADVICE.md document explaining cache key computation and debugging. Use `turbo run --dry` to inspect cache keys before execution. |

---

## Migration Strategy

### Phase 1 — Baseline (Week 1)

- Adopt `uv` as the Python package manager for the Knowledge Layer; replace `pip` / `requirements.txt` with `pyproject.toml` + `uv.lock`.
- Adopt `pnpm` as the TypeScript package manager for the User Interface Layer; replace `package-lock.json` with `pnpm-lock.yaml`.
- Retain existing per-language build scripts (Makefiles, shell scripts) unchanged.

**Success criteria:** All Python and TypeScript developers can run existing build commands using the new package managers without workflow disruption.

### Phase 2 — Turborepo Introduction (Week 2)

- Install Turborepo CLI (`npm install -g turbo` or use `npx turbo`).
- Create root `turbo.json` with pipeline definitions for existing per-language build tasks.
- Define `turbo run build`, `turbo run test`, `turbo run lint` that execute the same commands as existing scripts.
- Add `turbo.json` caching configuration for `target/`, `.venv/`, `node_modules/`, `dist/`.

**Success criteria:** CI pipeline can be triggered with `turbo run ci` and produces identical results to the previous pipeline.

### Phase 3 — Cross-Language Dependencies (Week 3)

- Define the Arrow schema generation task in the task graph: `schema:generate` → `python:generate-stubs`.
- Define the Tauri build task: `tauri:build` depends on `rust:build` and `typescript:build`.
- Add integration test tasks that depend on multiple language build tasks.

**Success criteria:** Modifying a Rust schema crate automatically triggers Python stub regeneration and retests the IPC integration.

### Phase 4 — Optimization (Week 4)

- Configure Turborepo remote cache (S3-compatible backend).
- Set up sccache for Rust compilation caching.
- Profile CI build times against the 15-minute target; optimize hot paths.

**Success criteria:** CI clean build ≤ 15 minutes; incremental build ≤ 5 minutes.

### Rollback Strategy

Each phase produces a checkpoint commit. If Turborepo causes unacceptable build failures:
1. Revert to the Phase 1 checkpoint — individual tools (cargo, uv, pnpm) remain operational.
2. Remove `turbo.json` and revert CI pipeline to per-language scripts.
3. No developer productivity is lost; only the orchestration layer is removed.

---

## Rejected Alternatives

| Alternative | Primary Reason for Rejection | Secondary Reasons |
|---|---|---|
| **Nx** | JavaScript-centric, excessive configuration for multi-language repo | Heavy plugin dependency, opinionated project graph |
| **Bazel** | Complexity inappropriate for team size; Starlark maintenance cost | Lagging rules_rust, poor Python ecosystem integration |
| **CMake** | C++-focused; no native understanding of Python/TypeScript packaging | Awkward Tauri integration, no built-in caching |
| **Just Makefiles** | No dependency graph awareness or built-in caching | Requires custom caching scripts, fragile cross-platform support |
| **Docker-based** | Overhead for desktop app development; filesystem performance issues | GUI/hardware passthrough complexity, adds toolchain dependency |

### Why Not Use a Single All-in-One Tool?

A common question is whether a single tool (e.g., Bazel or Nx) could replace all four selected tools. The answer is architectural: each language ecosystem has deeply integrated tooling (Cargo's workspace features, uv's lockfile resolution, pnpm's strict isolation) that would be lost or degraded behind a foreign abstraction layer. A coordination layer (Turborepo) that invokes each language's native tooling provides the best of both worlds — unified orchestration without sacrificing ecosystem depth.

---

## Architecture Traceability

### Related Decisions

| Decision | Relationship |
|---|---|
| TDR-ARCH-001: Four-Layer Architecture | Defines the 32 modules across 4 layers that the build system must coordinate |
| TDR-ARCH-002: Arrow IPC for Rust–Python Communication | Establishes the schema compilation dependency between Rust and Python builds |
| TDR-ARCH-003: Tauri for Desktop UI | Determines the Rust + TypeScript combined build requirement |
| TDR-ARCH-004: Module Organization | Defines workspace structures that inform Cargo workspace, uv workspace, and pnpm workspace configuration |

### Compliance with Requirements

| Requirement | How the Decision Satisfies It |
|---|---|
| F-01 (Single module build) | `turbo run build --filter=<module>` |
| F-02 (Full system build) | `turbo run build` |
| F-03 (Test execution) | `turbo run test` with per-language test frameworks |
| F-04 (Artifact generation) | Cargo/wheels/pnpm-pack; Turborepo caches artifacts |
| F-05 (Linting) | `turbo run lint` invokes clippy, ruff, eslint |
| F-06 (Documentation) | `turbo run docs` invokes cargo doc, TypeScript docs |
| F-07 (Incremental caching) | Turborepo content-addressable per-task caching |
| F-08 (Cross-platform) | Same toolchain on Windows, macOS, Linux |

### Open Questions

1. **Remote cache storage**: Should the remote cache use Vercel's hosted service, a self-hosted Turbo Server, or an S3-compatible bucket? Decision deferred to TDR-OPS-001 (CI/CD Infrastructure).

2. **Turborepo version pinning**: Should the Turborepo CLI be pinned in `package.json` as a devDependency or installed globally? Decision deferred to the Developer Experience team.

3. **sccache vs. cargo's built-in incremental compilation**: sccache provides shared caching across branches but adds configuration complexity. Decision deferred to Phase 4 optimization.

---

## Appendix

### A. Tool Installation

```powershell
# Rust
winget install Rustlang.Rustup
rustup default stable

# Python + uv
winget install Python.Python.3.12
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# Node.js + pnpm
winget install OpenJS.NodeJS.LTS
corepack enable
corepack prepare pnpm@latest --activate

# Turborepo
npm install -g turbo
```

### B. Repository Structure (Build System Perspective)

```
/
├── turbo.json                  # Turborepo pipeline configuration
├── Cargo.toml                  # Rust workspace root
├── rust-toolchain.toml         # Rust toolchain pinning
├── pyproject.toml              # Python workspace root (uv)
├── uv.lock                     # Python dependency lockfile
├── pnpm-workspace.yaml         # pnpm workspace definition
├── pnpm-lock.yaml              # TypeScript dependency lockfile
├── hardware/                   # Hardware Abstraction Layer (Rust, 8 crates)
│   └── * /Cargo.toml
├── runtime/                    # Runtime Core (Rust, 10 crates)
│   └── * /Cargo.toml
├── knowledge/                  # Knowledge Layer (Python, 8 packages)
│   └── * /pyproject.toml
└── interface/                  # User Interface (TypeScript, 6 packages)
    └── * /package.json
```

### C. Glossary

| Term | Definition |
|---|---|
| ALR | Autonomous Learning Runtime — the system being built |
| Arrow IPC | Apache Arrow Inter-Process Communication protocol for zero-copy data sharing between Rust and Python |
| Content-addressable cache | A cache where the key is a hash of the task's input contents |
| Phantom dependency | A dependency used in code but not declared in the project's package manifest |
| sccache | `sccache` — a shared compilation cache for Rust/C/C++ written in Rust |
| Starlark | Python-based configuration language used by Bazel |
| Task graph | A directed acyclic graph describing build task dependencies |

---

*End of TDR-BUILD-001*
