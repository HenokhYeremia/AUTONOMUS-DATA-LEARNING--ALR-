# TDR: Programming Languages

| Metadata | Value |
|----------|-------|
| **TDR ID** | TDR-ALR-001 |
| **Title** | Programming Language Selection for Autonomous Learning Runtime |
| **Status** | Proposed |
| **Author** | Architecture Working Group |
| **Date** | 2026-07-05 |
| **Supersedes** | None |
| **Approved By** | Pending |

---

## Table of Contents

1. [Context](#context)
2. [Architectural Requirements](#architectural-requirements)
3. [Candidate Languages](#candidate-languages)
4. [Evaluation](#evaluation)
   - [Rust](#rust)
   - [Python](#python)
   - [TypeScript](#typescript)
   - [Go](#go)
   - [C\#](#c)
   - [C++](#c-1)
5. [Decision: Multi-Language Architecture](#decision-multi-language-architecture)
6. [Inter-Language Communication](#inter-language-communication)
7. [Consequences](#consequences)
8. [Migration Strategy](#migration-strategy)
9. [Rejected Alternatives](#rejected-alternatives)
10. [Architecture Traceability](#architecture-traceability)
11. [References](#references)

---

## Context

The Autonomous Learning Runtime (ALR) is a deterministic, offline-first learning platform designed to operate on low-resource hardware (2-4 GB RAM, no GPU, single-core or dual-core processors). It spans four architectural layers — Hardware, Knowledge, Runtime, and User — across thirty-two modules (M01–M32). The system must provide explainable decisions, deterministic execution with no garbage-collection pauses, safe systems-level hardware interaction, a mature machine-learning ecosystem, and a rich interactive desktop user interface.

Selecting the right programming language or combination of languages is a foundational architectural decision. A single language would simplify the build system, debugging, and team expertise requirements, but no single language simultaneously satisfies the competing demands of systems-level determinism, ML ecosystem maturity, and desktop GUI interactivity on resource-constrained hardware. A multi-language architecture introduces cross-language communication complexity and higher build-system coordination costs, but offers the possibility of using each language for the domain in which it excels, with the others handling complementary concerns.

This Technology Decision Record evaluates six candidate languages — Rust, Python, TypeScript, Go, C#, and C++ — against the architectural invariants of the ALR. It documents the reasoning that leads to a three-language recommendation and captures the risks, mitigations, and migration strategy associated with that decision.

The architectural context described below is frozen for the purposes of this TDR. No changes to the layer count, module allocation, hardware assumptions, or communication model are considered.

### Architectural Overview (Frozen)

The ALR decomposes into four layers, each with a clearly defined responsibility:

**Hardware Layer (Modules M01–M07).** Responsible for OS-level hardware monitoring, resource measurement, peripheral interaction, and system telemetry. These modules require safe systems programming, low-level memory control, and the ability to call operating system APIs via FFI. They operate on minimal resources and must never trigger garbage collection or runtime pauses.

**Knowledge Layer (Modules M08–M14).** Responsible for dataset discovery, profiling, rule evaluation, knowledge engineering, recommendation generation, explanation generation, and pipeline planning. These modules are compute-bound in the ML sense: they process tabular data, train or apply lightweight models, and produce structured knowledge artifacts. They benefit from the rich scientific computing and machine-learning ecosystems available in modern high-level languages.

**Runtime Layer (Modules M15–M24).** Responsible for the execution engine, scheduler, checkpoint manager, recovery manager, state repository, event bus, memory manager, runtime kernel, and capability model. This layer is the deterministic heart of the ALR. It must guarantee predictable execution latencies, zero unplanned pauses, and strict adherence to a state-machine model. No garbage collector, interpreter overhead, or runtime JIT compilation may interfere with timing guarantees.

**User Layer (Modules M25–M32).** Responsible for all user-facing workspace functionality: project management, pipeline authoring, execution monitoring, result visualization, knowledge browsing, report generation, configuration, and system administration. These modules run inside a desktop GUI framework and must support reactive data binding, interactive visualizations, and component-based UI composition.

### Communication Architecture (Frozen)

All inter-module and inter-layer communication occurs through exactly three mechanisms:

1. **State Repository:** A deterministic, versioned key-value store that acts as the single source of truth for all module state. Every module reads from and writes to the repository through well-defined schemas.
2. **Event Bus:** A publish-subscribe channel for asynchronous notifications. Events carry structured metadata but never large payloads.
3. **Observation Only:** Modules may read the state written by other modules but must never directly invoke methods or mutate another module's state. All side effects are mediated through the State Repository.

This communication model constrains the inter-language communication design: any cross-language call must be serializable through the State Repository or Event Bus abstractions.

### Hardware Constraints (Frozen)

| Resource | Limit |
|----------|-------|
| RAM | 2–4 GB total |
| GPU | None |
| Cores | 1–2 |
| Storage | SSD preferred, HDD acceptable |
| Network | Offline primary, intermittent connectivity |
| Display | 1366×768 minimum |

### Runtime Invariants (Frozen)

1. **Deterministic Execution:** Given the same inputs and the same state repository contents, the system must produce identical outputs with identical timing, modulo hardware clock drift below 1 ms.
2. **No GC Pauses:** No language runtime garbage collection, reference counting, or tracing may cause execution pauses exceeding 100 µs during Runtime Layer operation.
3. **Explainability:** All decisions made by the Knowledge Layer must be traceable to specific rules, data, or model parameters. Black-box inference is not permitted.
4. **Offline Capability:** The system must function fully without network access. No language or library dependency may require periodic phone-home or remote validation.

---

## Architectural Requirements

The following requirements drive the language selection. Each is tagged with an identifier (R1–R10) that subsequent evaluation sections reference.

- **[R1] Deterministic Runtime with No GC Pauses.** The execution engine, scheduler, checkpoint manager, and state repository must operate with zero garbage-collection-induced pauses. Stop-the-world GC, reference-counting cycles, and tracing pauses are unacceptable in the Runtime and Hardware layers. Maximum tolerated pause: 100 µs, and only in non-critical paths.

- **[R2] Access to Mature ML / Scientific Computing Ecosystem.** The Knowledge Layer requires libraries for tabular data processing (filtering, grouping, joins, aggregations), statistical analysis, dimensionality reduction, clustering, classification, regression, rule mining, and explanation generation. The ecosystem must be production-grade, well-documented, and actively maintained.

- **[R3] Low Memory Footprint (< 100 MB Baseline).** The combined base memory consumption of language runtimes, standard libraries, and core modules must not exceed 100 MB at idle, leaving the remaining memory for data processing and application state. On a 2 GB system, this headroom is critical.

- **[R4] Interactive Desktop GUI.** The User Layer must support a native or near-native desktop experience with reactive data binding, interactive charts (scatter plots, heatmaps, Sankey diagrams, decision trees), tree views, form controls, and split-pane layouts. The GUI framework must not introduce a second garbage-collected runtime that competes with the Runtime Layer for resources.

- **[R5] Safe Systems Programming for Hardware Interaction.** The Hardware Layer modules (M01–M07) interact with OS-level performance counters, memory mapping, process scheduling metadata, thermal sensors, and storage I/O statistics. Memory unsafety (buffer overflows, use-after-free, null pointer dereferences) in these modules could compromise the entire system. The language must provide strong safety guarantees without requiring a GC.

- **[R6] Full Offline Capability.** All language toolchains, package registries, and library dependencies must support fully offline operation after initial installation. No language or package may require network access for license validation, telemetry, or dynamic code loading.

- **[R7] Deterministic State Machine Representation.** The Runtime Layer's core logic is a finite state machine with well-defined transitions. The language should allow encoding state machines in a way that the compiler can verify exhaustiveness of transitions and prevent illegal states.

- **[R8] Cross-Language Interoperability.** If a multi-language architecture is adopted, the languages must support efficient, zero-copy or minimal-copy data exchange. Shared-memory IPC, columnar data formats, and structured serialization are preferred over network-based protocols.

- **[R9] Small Deployable Binary Size.** The final distributable should be small enough to download or transfer on limited-bandwidth connections. A single self-contained binary is preferred over a runtime-plus-dependencies model.

- **[R10] Maintainability and Team Productivity.** The language must be readable by domain experts who are not professional software engineers. Knowledge engineers, data scientists, and domain specialists should be able to read and contribute to Knowledge Layer code without deep systems programming expertise. Conversely, Runtime and Hardware Layer code must be maintainable by systems engineers working under strict correctness requirements.

---

## Candidate Languages

Six languages were evaluated as potential candidates for one or more ALR layers:

1. **Rust** (edition 2024) — Systems language with ownership-based memory management, zero-cost abstractions, and no runtime/GC.
2. **Python** (3.13+) — Dynamically typed, garbage-collected language with the largest ML and scientific computing ecosystem.
3. **TypeScript** (5.x) — Typed superset of JavaScript with a rich type system, targeting web and desktop GUI runtimes.
4. **Go** (1.23+) — Statically typed, garbage-collected language with built-in concurrency and small binaries.
5. **C#** (.NET 9+) — Statically typed, garbage-collected language with mature GUI tooling via Avalonia and MAUI.
6. **C++** (C++23) — Systems language with manual memory management, zero-cost abstractions, and maximal hardware control.

Each language is evaluated against the ten architectural requirements and assessed for fitness to each of the four ALR layers.

---

## Evaluation

### Rust

**Strengths:**
- Memory safety without garbage collection (R1, R5). Rust's ownership system guarantees memory safety and thread safety at compile time. There is no runtime garbage collector, no reference counter, and no tracing GC. This directly satisfies the deterministic runtime invariant.
- Zero-cost abstractions (R1). High-level constructs like iterators, closures, and generics compile to the same efficient machine code as hand-written equivalents. No hidden allocation, no vtable dispatch unless explicitly opted in.
- No runtime overhead (R1, R9). Rust binaries contain no language runtime, no interpreter, and no JIT compiler. The compiled binary is a native executable that starts instantly and runs predictably.
- Excellent for low-resource hardware (R3). The absence of a GC and the small standard library mean Rust processes can run in as little as 1–2 MB of RAM for simple applications. The ALR Runtime Layer can maintain its < 100 MB baseline with room to spare.
- Strong type system with algebraic data types and pattern matching (R7). State machines can be encoded as enums with variants representing states, and the compiler enforces exhaustive matching. Illegal state transitions are caught at compile time.
- C FFI without wrapper overhead (R5). Rust's `extern "C"` ABI compatibility allows direct calls to OS-level APIs (Windows, Linux, macOS) without intermediary layers. This is essential for Hardware Layer modules that query performance counters, sensor data, and system metrics.
- Growing ecosystem for systems programming (R6). Crates like `sysinfo`, `procfs`, `nix`, and `winapi` provide safe bindings to OS interfaces. The ecosystem is fully usable offline after a single `cargo fetch`.
- Excellent concurrency model (R1, R7). Rust's "fearless concurrency" guarantee means data races are prevented at compile time. The scheduler and event bus can be built with `std::sync` primitives or actor frameworks like `actix` without runtime safety nets.
- Deterministic resource cleanup via RAII (R1). The Drop trait ensures resources (file handles, memory mappings, network sockets) are released at well-defined points, never at the whim of a garbage collector.

**Weaknesses:**
- Immature ML ecosystem (R2). Compared to Python's scikit-learn, Rust's ML crates (Linfa, Burn, Candle) are less mature, have smaller communities, fewer tutorials, and less comprehensive documentation. Many ML algorithms available in Python have no Rust equivalent or are experimental.
- Longer compile times. Rust's compiler performs extensive static analysis, which increases compile times relative to Go or Python. This impacts development velocity but does not affect runtime.
- Steeper learning curve (R10). Rust's ownership model, lifetimes, and borrow checker require a mindset shift. Knowledge engineers with a data science background may struggle to read or write Rust code without extensive training.
- Limited GUI ecosystem (R4). Rust desktop GUI frameworks (Druid, Iced, Egui) are maturing but do not yet offer the component richness, accessibility support, and tooling maturity of Electron/Tauri or .NET-based solutions.
- Smaller talent pool. Finding engineers proficient in Rust is harder than finding Python or TypeScript engineers. This affects long-term maintainability and hiring.
- No dynamic dispatch without vtable overhead. While Rust supports trait objects, they require dynamic dispatch (vtable lookup). For most ALR use cases this is acceptable, but it is worth noting for hot paths.

**Fit Assessment:**

| Layer | Fit | Rationale |
|-------|-----|-----------|
| Hardware (M01–M07) | **Strong** | Safe FFI, no GC, OS-level access, minimal footprint |
| Knowledge (M08–M14) | **Weak** | Immature ML ecosystem, steep learning curve for data scientists |
| Runtime (M15–M24) | **Strong** | Deterministic execution, compile-time state machine verification, no GC, fearless concurrency |
| User (M25–M32) | **Weak** | GUI ecosystem not yet mature; TypeScript provides richer component model |

**Verdict: Recommend for Hardware Layer and Runtime Layer. Not recommended for Knowledge Layer or User Layer.**

---

### Python

**Strengths:**
- Mature ML and scientific computing ecosystem (R2). Python has scikit-learn for classical ML, Polars and pandas for tabular data processing, NumPy for numerical computation, SciPy for statistical analysis, SHAP and LIME for explainability, NetworkX for graph algorithms, and dozens of specialized libraries for every ML subdomain. This ecosystem is the primary reason Python dominates ML engineering.
- Rapid prototyping velocity (R10). Python's dynamic typing, interactive REPL, and notebook-friendly ecosystem enable fast experimentation. Knowledge engineers can iterate on dataset profiling rules, recommendation algorithms, and explanation generators in hours rather than days.
- Educational transparency (R10). Python code is readable by domain experts who are not professional programmers. The ALR's commitment to explainability extends to the source code itself: stakeholders can inspect Knowledge Layer logic without decoding systems-language idioms.
- Polars for zero-copy data frames. Polars, written in Rust with Python bindings, provides high-performance columnar data processing with a lazy execution engine. It integrates naturally with the Arrow IPC format proposed for cross-language communication (R8).
- Extensive documentation and community. Python's ML ecosystem is the most documented in the world. Finding examples, tutorials, and community support for any ML task is straightforward.
- Full offline capability (R6). The Python ecosystem supports fully offline package management via `pip` with local wheel caches, `conda` with channel mirroring, or `pipenv` with vendored dependencies.

**Weaknesses:**
- Garbage collection causes unpredictable pauses (R1). CPython's reference counting with cycle-detection GC can trigger stop-the-world collection at any point. While reference counting is incremental, the cycle detector performs a full mark-and-sweep that can pause execution for milliseconds or more. This violates the deterministic runtime invariant.
- Global Interpreter Lock (R1). CPython's GIL prevents true parallel execution of Python bytecode across multiple cores. Any attempt to run concurrent workloads in the Runtime Layer would be bottlenecked by the GIL, violating the deterministic scheduling requirement.
- Cannot provide low-level resource control (R5). Python cannot directly manipulate memory mappings, performance counters, or OS process metadata without C extensions. The Hardware Layer requires systems-level access that Python cannot deliver without foreign function interfaces that themselves introduce complexity.
- Large baseline memory footprint (R3). A minimal CPython process consumes 10–15 MB. A process with NumPy, Polars, and scikit-learn imported consumes 80–150 MB before any application data is loaded. On a 2 GB system, this leaves insufficient headroom for the Runtime and Hardware layers.
- No compile-time type safety. Python's dynamic typing means state machine violations, type errors, and missing attributes are discovered at runtime, not compile time. This is acceptable for Knowledge Layer experimentation but unacceptable for Runtime Layer invariants.
- Slower execution for tight loops. Python's interpreted nature makes it 10–100× slower than Rust or C++ for numerical tight loops. While libraries like NumPy and Polars offload computation to native code, the orchestration layer in Python still adds overhead.
- Dependency management complexity. Python environments can suffer from dependency conflicts ("dependency hell"), especially when combining data science libraries with different native binary requirements.

**Fit Assessment:**

| Layer | Fit | Rationale |
|-------|-----|-----------|
| Hardware (M01–M07) | **None** | Cannot meet determinism, resource control, or memory requirements |
| Knowledge (M08–M14) | **Strong** | Unmatched ML ecosystem, rapid prototyping, educational transparency |
| Runtime (M15–M24) | **None** | GC pauses violate R1, GIL violates concurrency, memory footprint violates R3 |
| User (M25–M32) | **Weak** | GUI frameworks exist (PyQt, Tkinter) but lack modern reactivity and visualization libraries |

**Verdict: Recommend for Knowledge Layer only. Not recommended for Hardware, Runtime, or User layers.**

---

### TypeScript

**Strengths:**
- Type safety with gradual adoption (R4, R10). TypeScript's type system catches common JavaScript errors at compile time while allowing gradual typing for rapid prototyping. This enables a productive balance between safety and velocity for GUI development.
- Rich ecosystem for interactive visualization (R4). D3.js, Observable Plot, Chart.js, Vega-Lite, and vis.js provide world-class interactive visualization capabilities. The User Layer's requirement for living visualizations (scatter plots, heatmaps, Sankey diagrams, decision trees) is directly met by these libraries.
- Component-based UI architecture (R4). TypeScript paired with React, Svelte, or Solid provides a mature component model for composing complex workspace phases. Each of the eight User Workspace modules can be developed as independent components with well-defined interfaces.
- Tauri framework for desktop delivery (R4). Tauri wraps a webview (WebView2 on Windows, WKWebView on macOS, WebKitGTK on Linux) around a Rust backend, enabling a native-feeling desktop application with a fraction of Electron's memory footprint. The Rust backend handles IPC with the ALR Runtime Layer.
- Small incremental bundle size via tree-shaking. Modern TypeScript tooling eliminates dead code, producing small deployable bundles. The webview approach means the UI ships as static assets with no additional runtime download.
- Excellent developer tooling. TypeScript's language server, debugging support, and integration with modern IDEs provide a smooth development experience.
- Full offline capability (R6). TypeScript projects bundle all dependencies at build time. No runtime network access is required.
- Reactive data binding. All major TypeScript UI frameworks support reactive state management, ensuring that changes in the State Repository are reflected in the UI without polling or manual DOM manipulation.

**Weaknesses:**
- Cannot do systems programming (R5). TypeScript runs in a JavaScript runtime (Node.js or a browser engine). It cannot access OS-level performance counters, memory mappings, or hardware sensors without native addons that introduce complexity and safety risks.
- Cannot do ML natively (R2). TypeScript has no equivalent of scikit-learn, NumPy, or Polars. Running ML models in the browser or Node.js requires WebAssembly ports or remote API calls, both of which add latency and complexity.
- Single-threaded execution model. JavaScript's event loop is single-threaded. While web workers provide parallelism, they come with communication overhead and no shared memory without SharedArrayBuffer, which has security restrictions.
- Higher memory usage per component. The webview itself consumes 50–100 MB, and each UI component adds overhead. On a 2 GB system, this must be managed carefully, but the total GUI footprint is still far lower than Electron.

**Fit Assessment:**

| Layer | Fit | Rationale |
|-------|-----|-----------|
| Hardware (M01–M07) | **None** | Cannot access system hardware, no OS-level FFI |
| Knowledge (M08–M14) | **None** | No ML ecosystem, no numerical computing foundation |
| Runtime (M15–M24) | **None** | Single-threaded, GC (browser), no determinism guarantees |
| User (M25–M32) | **Strong** | Best-in-class visualization, component model, Tauri desktop integration |

**Verdict: Recommend for User Layer only. Not recommended for Hardware, Knowledge, or Runtime layers.**

---

### Go

**Strengths:**
- Simple, readable syntax (R10). Go was designed for team productivity and readability. Knowledge engineers could read Go code with minimal training.
- Small compiled binary size (R9). Go produces statically linked binaries that include the runtime but no external dependencies. A typical Go binary is 5–15 MB.
- Built-in concurrency (goroutines, channels). Go's concurrency model is elegant and productive for I/O-bound workloads.
- Fast compile times. Go compiles orders of magnitude faster than Rust or C++.
- Growing but still small ML ecosystem. Libraries like Gorgonia provide basic tensor operations, and there are bindings to TensorFlow and PyTorch. However, the ecosystem is a fraction of Python's.

**Why Rejected:**
- GC pauses violate determinism requirement (R1). Go uses a concurrent mark-and-sweep garbage collector that can introduce pause times in the 100–500 µs range, and occasionally higher under memory pressure. While Go's GC is optimized for low latency, any GC pause is unacceptable for the Runtime Layer's deterministic execution guarantee. The Hardware Layer also cannot tolerate GC interference with sensor polling loops.
- Weaker ML ecosystem (R2). Despite efforts like Gorgonia and GoML, the Go ML ecosystem is not comparable to Python's. Libraries are less mature, less documented, and have smaller communities. Porting scikit-learn functionality to Go would be a multi-year effort.
- CGO complexity for FFI (R5). Go's CGO toolchain introduces significant complexity for calling C libraries. CGO requires a C compiler, adds build-time constraints, and can double compilation time. Error handling across the CGO boundary is error-prone.
- No algebraic data types or pattern matching (R7). Go's type system lacks sum types (enums with variants) and pattern matching, making state machine encoding more verbose and less safe at compile time.
- Interface-based dispatch has runtime overhead. Go interfaces use dynamic dispatch with a vtable-like mechanism. While fast, this overhead is unnecessary when Rust offers static dispatch with equivalent or better ergonomics.
- Not meaningfully better than Rust + Python combination. Go does not fill a gap that Rust and Python leave open. For systems programming, Rust is superior (memory safety, no GC, richer type system). For ML, Python is superior. Go would add a third language without providing unique value.

**Verdict: Rejected. Go's GC pauses are incompatible with R1, its ML ecosystem is too weak for R2, and it does not fill any architectural gap left by Rust and Python.**

---

### C\#

**Strengths:**
- Mature desktop GUI framework. Avalonia and .NET MAUI provide cross-platform desktop GUI with XAML-based layouts, data binding, and component composition. The GUI experience is comparable to WPF on Windows.
- Strong type system with generics, pattern matching, and records. C# has modern language features for expressing domain logic.
- Excellent IDE support (Visual Studio, Rider, VS Code). Development tooling for C# is world-class.
- Large ecosystem of NuGet packages. .NET has packages for many domains, including ML via ML.NET.

**Why Rejected:**
- Runtime not aligned with ALR architecture (R1). The .NET runtime (CoreCLR) uses a generational garbage collector with stop-the-world phases. While GC pauses can be tuned, they cannot be eliminated. This violates R1 for the Runtime Layer.
- Introduces a large .NET runtime dependency (R3). The .NET runtime adds approximately 50–80 MB of baseline memory consumption before any application code runs. On a 2 GB system, this overhead is significant.
- GC pauses are unpredictable (R1). The .NET GC performs background collection in some modes but still requires brief stop-the-world pauses for ephemeral collection and full blocking collection for older generations. These pauses are unbounded and cannot be guaranteed below 100 µs.
- ML.NET is not a substitute for scikit-learn (R2). ML.NET's model catalog is limited compared to scikit-learn. Many common ML algorithms (DBSCAN, Gaussian mixture models, random forest with custom criteria, etc.) are missing or experimental.
- Windows-centric ecosystem. While .NET is cross-platform via .NET Core, many libraries have Windows assumptions. The ALR's offline-first and cross-platform requirements (even if initially targeting Windows) favor languages with consistent cross-platform behavior.
- No advantage over the recommended Rust + Python combination. C# could serve as a User Layer language, but TypeScript with Tauri provides equivalent GUI capabilities with a smaller runtime footprint and better visualization libraries (D3, Observable Plot).

**Verdict: Rejected. The .NET runtime's GC pauses violate determinism requirements (R1), the memory footprint is too large (R3), and ML.NET is not a viable alternative to Python's ML ecosystem (R2).**

---

### C++

**Strengths:**
- Maximum hardware control (R5). C++ allows direct memory manipulation, inline assembly, and precise control over every aspect of program execution. For Hardware Layer modules, C++ offers the ultimate level of control.
- No mandatory runtime/GC (R1). C++ does not require a garbage collector. Resource management is manual or via RAII. Deterministic execution is achievable with careful coding.
- Zero-cost abstractions. Like Rust, C++ provides zero-cost abstractions where the compiler can inline and optimize away high-level constructs.
- Mature and widely deployed. C++ has decades of production use in systems programming, game engines, and embedded systems.
- Large existing codebase for OS-level interaction. Operating system SDKs are typically distributed with C headers, which are directly usable from C++.

**Why Rejected:**
- Memory safety violations are a known class of security and reliability bugs (R5). Buffer overflows, use-after-free, double-free, null pointer dereferences, and uninitialized memory are endemic in C++ codebases. Even with modern C++ features and static analyzers, achieving complete memory safety requires extraordinary discipline. The ALR's safety requirements for hardware interaction demand stronger guarantees than C++ can provide at the language level.
- No package ecosystem comparable to Python's ML ecosystem (R2). C++ has package managers (Conan, vcpkg) but no centralized ML ecosystem. Libraries like Dlib and Shark provide some ML algorithms, but they lack the breadth, documentation, and community of scikit-learn. Building a Knowledge Layer in C++ would require implementing or wrapping most ML algorithms from scratch.
- Steep learning curve and high maintenance burden (R10). C++ is one of the most complex programming languages. Template metaprogramming, SFINAE, manual memory management, and the preprocessor create a high barrier to entry. Finding and retaining C++ engineers is difficult and expensive.
- No standardized build system. C++ projects often use custom build systems (CMake, Meson, Bazel) with platform-specific configuration. Coordinating C++ builds with Rust and Python would add significant complexity to the ALR build pipeline.
- Compile times are comparable to Rust but without the safety guarantees. Rust achieves equivalent or better performance with stronger safety guarantees and a unified build system (Cargo). There is no architectural reason to choose C++ over Rust for the ALR.
- No algebraic data types or pattern matching. C++17 and C++20 have added `std::variant` and `std::visit`, which approximate sum types, but the ergonomics are inferior to Rust's `enum` with pattern matching, especially for state machine encoding (R7).

**Verdict: Rejected. C++ cannot provide the memory safety guarantees required for hardware interaction (R5), lacks the ML ecosystem required for the Knowledge Layer (R2), and introduces maintenance complexity without offsetting benefits over Rust.**

---

## Decision: Multi-Language Architecture

After evaluating six candidate languages against the ten architectural requirements, the recommended architecture uses three languages, each assigned to the layer where it provides the strongest fit:

| Layer | Modules | Language | Primary Rationale |
|-------|---------|----------|-------------------|
| Hardware | M01–M07 (System Monitor, Resource Monitor, Peripheral Monitor, Network Monitor, Storage Monitor, Security Monitor, Capability Model) | **Rust** | Safe OS-level FFI, no GC, zero-cost abstractions, minimal memory footprint, compile-time memory safety |
| Knowledge | M08–M14 (Dataset Discovery, Dataset Profiler, Rule Evaluator, Knowledge Engine, Recommendation Engine, Explanation Generator, Pipeline Planner) | **Python** | Unmatched ML ecosystem (scikit-learn, Polars, NumPy), rapid prototyping, educational transparency for explainability |
| Runtime | M15–M24 (Execution Engine, Scheduler, Checkpoint Manager, Recovery Manager, State Repository, Event Bus, Memory Manager, Runtime Kernel, Pipeline Registry, Capability Resolver) | **Rust** | Deterministic execution with no GC pauses, compile-time state machine verification, fearless concurrency, no runtime overhead |
| User | M25–M32 (Workspace Manager, Pipeline Editor, Execution Monitor, Result Viewer, Knowledge Browser, Report Generator, Settings Manager, Admin Console) | **TypeScript** | Best-in-class interactive visualization (D3, Observable Plot), reactive component model, Tauri desktop framework, type safety |

### Decision Rationale Summary

The three-language architecture is optimal because it aligns language strengths with architectural layer requirements:

**Rust** serves the two layers with the most stringent requirements: deterministic execution (Runtime) and safe systems programming (Hardware). In both layers, the absence of a garbage collector is non-negotiable. Rust's ownership system provides memory safety without GC, its algebraic data types encode state machines that the compiler verifies, and its FFI capabilities enable direct OS interaction. Rust handles 12 of the 24 modules (M01–M07, M15–M24).

**Python** serves the Knowledge Layer, where ML ecosystem maturity is the dominant requirement. Python's scikit-learn, Polars, NumPy, and scientific computing libraries provide capabilities that no other language ecosystem matches. Python's readability also supports the ALR's explainability goal: stakeholders can inspect the ML logic directly. Python handles 7 modules (M08–M14).

**TypeScript** serves the User Layer, where interactive visualization and component-based UI composition are paramount. TypeScript with Tauri provides a modern desktop GUI framework with a fraction of Electron's memory overhead. D3.js and Observable Plot enable the living visualizations that differentiate the ALR user experience. TypeScript handles 8 modules (M25–M32).

### Decision Criteria Compliance

| Requirement | Rust (Runtime/HW) | Python (Knowledge) | TypeScript (User) |
|-------------|-------------------|--------------------|--------------------|
| R1: No GC pauses | ✔ No runtime GC | ✗ CPython GC (isolated in Knowledge Layer) | ✔ Tauri webview GC is outside ALR timing path |
| R2: ML ecosystem | ✗ Immature | ✔ scikit-learn, Polars, NumPy | ✗ Not applicable |
| R3: < 100 MB baseline | ✔ ~2–5 MB minimal | ✔ ~80 MB with libs (acceptable for Knowledge Layer) | ✔ ~50 MB webview (acceptable for User Layer) |
| R4: Desktop GUI | ✗ Weak ecosystem | ✗ Weak ecosystem | ✔ Tauri, D3, reactive components |
| R5: Safe systems prog. | ✔ Ownership, no GC | ✗ No low-level access | ✗ Not applicable |
| R6: Offline | ✔ Cargo offline | ✔ pip offline | ✔ npm offline + bundling |
| R7: State machines | ✔ Enums + pattern matching | ✗ No compile-time enforcement | ✗ Not applicable |
| R8: Inter-language IPC | ✔ Arrow, ZeroMQ | ✔ Arrow, ZeroMQ | ✔ Tauri invoke API |
| R9: Small binary | ✔ Statically linked, small | ✗ Requires Python runtime | ✔ Bundled static assets |
| R10: Maintainability | ⚠ Steep learning curve | ✔ Readable by domain experts | ✔ Readable by frontend devs |

---

## Inter-Language Communication

The multi-language architecture introduces a critical design challenge: how do Rust, Python, and TypeScript communicate efficiently, deterministically, and with minimal overhead? The following communication architecture addresses this challenge.

### Communication Principles

1. **All cross-language communication passes through the State Repository or Event Bus abstractions.** No language calls directly into another language's process. This maintains the architectural invariant that modules communicate only via State Repository (reads/writes) and Event Bus (pub-sub).
2. **Data formats are versioned and schema-enforced.** Every data structure exchanged between languages has a defined schema (Arrow Schema for columnar data, Protobuf or FlatBuffers for structured events) with a version number. Schema evolution follows strict backward-compatible rules.
3. **Language boundaries are process boundaries.** Rust and Python run as separate OS processes. TypeScript runs in the Tauri webview process, which is a child of the Rust process. This isolation ensures that a crash or resource leak in one language cannot directly corrupt another language's memory.
4. **Communication is asynchronous where possible.** Synchronous cross-language calls are limited to well-defined request-response patterns. All other data flow is event-driven or poll-based through the State Repository.

### Rust ↔ Python: Apache Arrow IPC + ZeroMQ

The Rust and Python layers communicate via two channels:

**Channel 1: Apache Arrow IPC (Columnar Data)**

Apache Arrow is a cross-language columnar memory format designed for zero-copy data sharing. The Arrow IPC protocol allows data to be serialized to a shared memory buffer or socket and deserialized in another language without copying the underlying columnar data.

- **Use case:** Large tabular data transfers — dataset profiles, knowledge graph fragments, pipeline execution results, recommendation data.
- **Direction:** Bidirectional. The Knowledge Layer (Python) sends profiled datasets, rules, and recommendations to the Runtime Layer (Rust). The Runtime Layer sends execution results, state snapshots, and capability data to the Knowledge Layer.
- **Mechanism:** Arrow's IPC streaming format over a Unix domain socket (Linux/macOS) or named pipe (Windows). Both Rust and Python have first-class Arrow implementations (`arrow` crate in Rust, `pyarrow` in Python).
- **Performance:** Zero-copy deserialization. Data is read directly from the shared buffer without per-field parsing. For columnar data, this is 10–100× faster than JSON or Protocol Buffers.
- **Schema enforcement:** Arrow schemas are transmitted alongside data. The receiving side validates the schema against an expected schema before processing.

**Channel 2: ZeroMQ (Event Messages)**

ZeroMQ provides a high-performance asynchronous messaging library with bindings for both Rust (`zmq` crate) and Python (`pyzmq`). It is used for event notifications, control messages, and small structured payloads that do not benefit from Arrow's columnar format.

- **Use case:** Event Bus messages, scheduling commands, checkpoint notifications, error signals, heartbeat messages.
- **Pattern:** PUB-SUB (Event Bus) and REQ-REP (control commands).
- **Serialization:** FlatBuffers for zero-copy deserialization of small messages, or CBOR for variable-size structured data. FlatBuffers is preferred for the Event Bus because it allows reading specific fields without deserializing the entire message.
- **Latency:** < 10 µs per message on localhost, suitable for real-time scheduling and event distribution.

**Data Flow Diagram:**

```
┌──────────────┐    ZeroMQ (events/commands)    ┌──────────────┐
│              │ ◄────────────────────────────► │              │
│  Rust        │    Apache Arrow IPC (data)      │  Python      │
│  (Runtime)   │ ◄────────────────────────────► │  (Knowledge) │
│              │                                 │              │
└──────┬───────┘                                 └──────────────┘
       │
       │ Tauri invoke API (JSON-serialized state)
       │
┌──────┴───────┐
│  TypeScript  │
│  (User/GUI)  │
└──────────────┘
```

### Rust ↔ TypeScript: Tauri Command/Invoke API

The User Layer (TypeScript) runs inside a Tauri webview. The Tauri framework provides a bidirectional IPC channel between the Rust backend and the TypeScript frontend.

- **Mechanism:** Tauri's `invoke` API allows the TypeScript frontend to call Rust commands and receive responses. Rust can also emit events to the frontend using Tauri's event system.
- **Data format:** All data is serialized as JSON. For large datasets, the Rust backend writes to the State Repository and sends a lightweight notification event to the frontend, which then fetches the relevant state. This avoids serializing large payloads through the IPC channel.
- **Direction:** Bidirectional. User interactions (button clicks, form submissions, pipeline edits) invoke Rust commands. Rust state changes emit events that the TypeScript frontend listens to and reacts to via reactive data binding.
- **Performance:** JSON serialization overhead is acceptable for UI interactions (typically < 1 KB per message). Large data transfers are handled through the State Repository path.

**State Repository Integration:**

The State Repository (implemented in Rust) is the single source of truth. Both Python and TypeScript read from and write to the repository through their respective IPC channels:

- **Python → State Repository:** Python writes knowledge artifacts (profiles, rules, recommendations) via Arrow IPC to a dedicated Rust module that validates and commits the data to the repository.
- **TypeScript → State Repository:** TypeScript invokes Rust commands that read/modify repository state. TypeScript never directly mutates the repository; it always goes through Rust commands that enforce invariants.
- **State Repository → TypeScript:** When repository state changes, Rust emits Tauri events with a lightweight diff or reference. TypeScript's reactive state management (e.g., Solid signals or Svelte stores) responds to these events and updates the UI.

### Python → Rust (One-Way Data Flow for Execution)

A critical architectural invariant is that the execution path is unidirectional from Python to Rust:

1. The Knowledge Layer (Python) produces a **pipeline definition** — a directed acyclic graph of operations with parameters, data source references, and expected output schemas.
2. The pipeline definition is serialized via Arrow IPC to the Runtime Layer (Rust).
3. The Rust Execution Engine executes the pipeline deterministically, reading data from the State Repository or from cached datasets.
4. Execution results are written back to the State Repository.
5. Python reads results from the State Repository to inform subsequent knowledge generation.

This one-way flow ensures that the Runtime Layer remains in control of execution timing and resource allocation. Python never initiates execution directly; it submits pipeline definitions and awaits results through the State Repository.

### IPC Contract Management

All cross-language interfaces are defined in a shared **IPC Contract Repository**:

- Each contract specifies: data schema (Arrow schema or FlatBuffers schema), direction (request/response or publish/subscribe), expected latency, error handling protocol, and version number.
- Contracts are versioned with a semver scheme. Breaking changes require a major version bump and coordinated deployment across all layers.
- Integration tests validate that each language's implementation conforms to the contract. Tests run in CI and before each release.

---

## Consequences

### Positive Consequences

1. **Optimal ecosystem utilization.** Each language serves its architectural layer with the strongest available ecosystem. Rust provides deterministic systems programming, Python provides mature ML libraries, TypeScript provides best-in-class visualization and GUI component models.

2. **Layer isolation improves system resilience.** Because language boundaries align with architectural layer boundaries, a crash in the Knowledge Layer (Python process) does not affect the Runtime or Hardware layers. The Runtime Layer can detect the Knowledge Layer failure via heartbeat timeout and initiate recovery procedures without system-wide failure.

3. **Team specialization is possible.** Systems engineers can focus on Rust code without needing Python ML expertise. Data scientists can work in Python without learning systems programming. Frontend engineers can develop the TypeScript UI independently. Each team works in the language most natural to their domain.

4. **Educational transparency is preserved.** The Knowledge Layer, which contains the ML logic that must be explainable and auditable, is written in Python — the most readable language for domain experts. Stakeholders can inspect profiling rules, recommendation algorithms, and explanation generation logic without decoding Rust or TypeScript.

5. **Determinism guarantees are localized to the layers that need them.** The Runtime and Hardware layers (Rust) provide hard determinism guarantees. The Knowledge Layer (Python) and User Layer (TypeScript) operate in environments where non-determinism is acceptable, because they do not control execution timing or hardware interaction.

6. **Future-proofing for ecosystem changes.** If a superior ML ecosystem emerges in Rust or another language, the Knowledge Layer can be migrated incrementally using the same IPC contracts. The Rust ↔ Arrow ↔ Python boundary is a stable abstraction that can accommodate different implementations on either side.

### Negative Consequences

1. **Multi-language complexity.** The build system must coordinate three language toolchains (Cargo, pip/pyproject.toml, npm/tsconfig). CI/CD pipelines must install three runtimes, run three test suites, and package three sets of artifacts. Build times are longer than a single-language project.

2. **Cross-language debugging is harder.** When a bug spans the Rust ↔ Python boundary, developers must trace through IPC serialization, socket communication, and schema validation. Distributed tracing tools (e.g., OpenTelemetry) must be integrated from the start to correlate events across processes.

3. **Onboarding new engineers requires broader skills.** While individual team members can specialize, the overall team must collectively understand Rust, Python, and TypeScript. Code reviews across language boundaries require reviewers who understand both sides of the IPC contract.

4. **Package management overhead.** Three package managers (Cargo, pip, npm) must be maintained. Dependency updates must be coordinated when they affect IPC contracts or shared schemas. Security vulnerabilities in any one ecosystem must be tracked and patched.

5. **Serialization overhead at language boundaries.** While Arrow IPC provides zero-copy columnar data, there is still serialization overhead for control messages and non-tabular data. FlatBuffers and JSON serialization add latency that a single-language architecture would avoid. However, this overhead is negligible compared to the benefits of layer-appropriate languages.

6. **Build time for Rust compilation.** Rust compile times (especially for the `arrow` and `zmq` crates) add to development iteration cycles. This can be mitigated with incremental compilation, sccache (compiler cache), and a modular crate structure.

### Mitigation Strategies

| Negative Consequence | Mitigation |
|----------------------|------------|
| Multi-language build complexity | Use a unified build orchestration tool (e.g., `make`, `just`, or Python `nox`) that invokes each language's build system consistently. Containerize build environments for reproducibility. |
| Cross-language debugging | Integrate OpenTelemetry from day one. Use structured logging with correlation IDs that propagate across IPC boundaries. Implement a "record and replay" debug mode for the IPC layer. |
| Broad onboarding requirements | Maintain clear module boundaries with extensive interface documentation. Provide language-specific onboarding tracks. Use architecture decision records (like this one) to document cross-language design rationale. |
| Package management overhead | Use lockfiles for all three ecosystems (Cargo.lock, poetry.lock, package-lock.json). Automate dependency updates with Dependabot or Renovate. Pin Arrow and FlatBuffers schema versions. |
| Serialization overhead | Measure IPC latency in CI with performance regression tests. Use Arrow zero-copy for all columnar data. Keep control messages small (< 1 KB) to minimize serialization cost. |
| Rust compile times | Use workspace-level crate organization to maximize incremental compilation. Cache compiled artifacts in CI. Consider using a fast linker (mold or lld) on Linux. |

---

## Migration Strategy

The migration to the multi-language architecture is planned in three phases, each delivering a working system that can be tested and validated before proceeding to the next phase.

### Phase 1: Rust Runtime + Python Knowledge (Experimental) + Minimal Tauri Shell

**Goal:** Establish the core Rust runtime with the Python Knowledge Layer connected via IPC. Deliver a working end-to-end data flow: dataset → Python profiling → Rust execution → state repository.

**Tasks:**
1. Implement the Rust Runtime Layer core: State Repository, Event Bus, Execution Engine (minimal), Skeleton modules for Hardware Layer.
2. Implement a Python Knowledge Layer prototype with Dataset Discovery, Dataset Profiler, and Rule Evaluator modules.
3. Implement Arrow IPC and ZeroMQ communication between Rust and Python.
4. Create a minimal Tauri shell with a single "Status" view showing runtime health and Knowledge Layer output.
5. Write integration tests covering the full Rust ↔ Python ↔ State Repository data flow.
6. Measure baseline memory footprint, IPC latency, and deterministic execution guarantees.

**Duration:** 3–4 months with a team of 3–4 engineers.

**Validation Criteria:**
- Rust Runtime Layer maintains < 100 µs scheduling jitter under load.
- Python ↔ Rust IPC completes a round-trip (Python sends profile → Rust stores in repo → Python reads result) in < 50 ms for a 10 MB dataset.
- Total system memory footprint < 150 MB at idle.
- All 10 integration tests pass.

### Phase 2: Full Knowledge Engine Integration

**Goal:** Complete all seven Knowledge Layer modules and fully integrate them with the Runtime Layer. The system can autonomously profile datasets, discover knowledge, and generate recommendations.

**Tasks:**
1. Implement the remaining Knowledge Layer modules: Knowledge Engine, Recommendation Engine, Explanation Generator, Pipeline Planner.
2. Expand Arrow IPC schemas to cover all knowledge artifact types.
3. Implement the Pipeline Planner ↔ Execution Engine handshake: Python submits a pipeline DAG, Rust validates and executes it, Python reads results.
4. Add Event Bus support for Knowledge Layer events (new profile available, recommendation ready, error detected).
5. Implement comprehensive error handling and recovery for the IPC layer.
6. Write property-based tests for the pipeline DAG serialization/deserialization round-trip.

**Duration:** 2–3 months.

**Validation Criteria:**
- All seven Knowledge Layer modules produce correct results on benchmark datasets.
- Pipeline submission → execution → result retrieval completes with deterministic timing (±5% variance).
- IPC error handling gracefully recovers from simulated Python process crashes.
- Knowledge Layer can be stopped and restarted without affecting Runtime Layer state.

### Phase 3: TypeScript Frontend with Living Visualizations

**Goal:** Complete the User Layer with a rich, interactive GUI that visualizes all system state, knowledge artifacts, and pipeline execution in real time.

**Tasks:**
1. Implement the Tauri frontend with all eight User Workspace modules as TypeScript components.
2. Integrate D3.js and Observable Plot for living visualizations: dataset profiles (histograms, correlation matrices), knowledge graphs (force-directed layouts), pipeline execution (Gantt charts, flame graphs), recommendation confidence (radar charts, bar charts).
3. Implement reactive state management: TypeScript components subscribe to State Repository changes via Tauri events and update the UI without polling.
4. Implement the Pipeline Editor with drag-and-drop DAG construction, parameter editing, and validation.
5. Implement the Report Generator that produces printable/sharable reports from knowledge artifacts.
6. End-to-end testing with simulated long-running pipelines.

**Duration:** 3–4 months.

**Validation Criteria:**
- All 8 User Workspace modules render correctly on a 1366×768 display.
- UI responds to state changes within 100 ms (from event emission to visual update).
- Memory footprint for the Tauri webview stays below 100 MB.
- Full system (Rust + Python + TypeScript) runs on a 2 GB RAM, dual-core machine with acceptable performance (pipeline execution < 2× baseline).

---

## Rejected Alternatives

### All-Rust

**Proposal:** Implement all four layers in Rust.

**Rationale for Rejection:**

1. **Immature ML ecosystem (R2).** Rust's ML ecosystem (Linfa, Burn, Candle) is 5–7 years behind Python's. Linfa, the most comprehensive Rust ML framework, provides approximately 20 algorithms compared to scikit-learn's 100+. Key algorithms missing from Rust: Gaussian mixture models, DBSCAN, OPTICS, hierarchical clustering, Isolation Forest, Gradient Boosting (mature implementation), and many feature extraction and selection tools. Building these from scratch would be a multi-year engineering effort.

2. **No scikit-learn equivalent.** scikit-learn is not just a collection of algorithms; it is a unified API with consistent interfaces, extensive documentation, cross-validation utilities, pipeline composition, and model selection tools. No Rust library provides equivalent breadth or maturity.

3. **Slower development velocity for ML logic (R10).** Prototyping ML algorithms in Rust requires managing lifetimes, ownership, and generics while experimenting with numerical methods. The development iteration cycle (edit → compile → test) is 10–100× slower than Python's REPL-based exploration. This would delay Knowledge Layer development significantly.

4. **Steep learning curve for data scientists (R10).** Data scientists and knowledge engineers who are proficient in Python would need months of training to become productive in Rust. This creates a bottleneck for the Knowledge Layer team.

5. **GUI development is immature (R4).** Rust GUI frameworks (Egui, Iced, Druid) are not yet production-ready for complex desktop applications. They lack accessibility support, localization tooling, and mature component libraries.

**Conclusion:** All-Rust would sacrifice ML development velocity and ecosystem maturity for runtime determinism that is only needed in the Runtime and Hardware layers. The cost of developing and maintaining ML algorithms in Rust outweighs the benefit of a single-language architecture.

### All-Python

**Proposal:** Implement all four layers in Python.

**Rationale for Rejection:**

1. **GC pauses violate deterministic runtime invariant (R1).** CPython's reference counting with cycle detection GC can trigger stop-the-world collection pauses lasting 1–10 ms or more. The Runtime Layer's execution engine, scheduler, and state machine cannot tolerate these pauses. The ALR requires hard real-time guarantees for state transitions, which Python cannot provide.

2. **GIL prevents concurrent execution (R1).** CPython's Global Interpreter Lock prevents true parallel execution of Python bytecode. The Runtime Layer's scheduler, checkpoint manager, and event bus would contend for the GIL, making it impossible to achieve deterministic, concurrent execution.

3. **Cannot provide low-level hardware control (R5).** The Hardware Layer modules require direct access to OS performance counters, memory mappings, process scheduling information, and hardware sensors. Python cannot do this without C extensions, which introduce the same memory safety risks that Python was chosen to avoid.

4. **Large memory footprint (R3).** A Python process with NumPy, Polars, scikit-learn, and a web framework (e.g., Flask or FastAPI for the GUI) consumes 150–300 MB before application data. On a 2 GB system, this leaves insufficient memory for the Runtime Layer's state repository and data processing.

5. **Poor desktop GUI options (R4).** Python desktop GUI frameworks (PyQt, Tkinter, wxPython) lack the modern component model, reactivity, and visualization libraries available in TypeScript with Tauri. Building a rich interactive workspace in Python would require significant custom UI development.

**Conclusion:** All-Python would make the ALR's core architectural invariant — deterministic execution — impossible to achieve. Python's GC, GIL, and memory footprint are fundamental limitations that cannot be mitigated through engineering effort.

### All-TypeScript

**Proposal:** Implement all four layers in TypeScript (running on Node.js for backend layers and Electron or Tauri for GUI).

**Rationale for Rejection:**

1. **Cannot do systems programming (R5).** TypeScript runs in a JavaScript runtime. It cannot directly access OS-level performance counters, memory mappings, or hardware sensors. Native addons (Node.js N-API) provide limited access but introduce the same C++ memory safety risks that TypeScript was chosen to avoid.

2. **Cannot do ML natively (R2).** TypeScript has no equivalent of scikit-learn, Polars, or NumPy. Running ML in Node.js requires calling Python or R via child processes, which defeats the purpose of a single-language architecture. TensorFlow.js provides deep learning but not classical ML algorithms.

3. **Single-threaded execution model.** JavaScript's event loop is single-threaded. While worker threads provide parallelism, they come with communication overhead and no shared memory (without SharedArrayBuffer). The Runtime Layer requires true concurrent execution for the scheduler, checkpoint manager, and event bus.

4. **Garbage collection in the JavaScript runtime.** V8 (Node.js) and WebKit (Tauri) both have garbage collectors. While V8's GC is optimized for UI responsiveness, it still introduces pauses that violate the determinism requirement (R1).

5. **No native binary.** Even with Tauri, the backend processes must be written in Rust. Using TypeScript for the backend would require Node.js, which has a large runtime footprint and GC pauses.

**Conclusion:** All-TypeScript is fundamentally incompatible with the Hardware and Runtime layer requirements. It is an excellent choice for the User Layer but cannot serve other layers.

### Rust + Python + Go (Three Languages)

**Proposal:** Use Rust for Runtime + Hardware, Python for Knowledge, and Go for the User Layer GUI (using a Go GUI toolkit like Gio or Fyne).

**Rationale for Rejection:**

1. **Go adds no unique value over TypeScript (R4).** Go's GUI toolkits (Gio, Fyne) are less mature than Tauri with TypeScript. Go's visualization ecosystem lacks D3.js or Observable Plot equivalents. Go would provide worse GUI capabilities with similar or higher memory usage.

2. **Three languages increase complexity without benefit.** Adding Go introduces a third build system, third runtime, third package manager, and third serialization boundary. The complexity cost is not offset by any capability that Go provides and TypeScript does not.

3. **Go's GC is still a concern (R1).** Even though the User Layer does not require hard determinism, Go's GC would run in the same process space as the GUI, potentially causing jank in UI rendering. Tauri's webview isolates the GUI runtime from the backend.

**Conclusion:** Adding Go to the architecture increases complexity without providing any capability that TypeScript does not already offer for the User Layer. The two-language (Rust + Python) + one-GUI-framework (TypeScript/Tauri) architecture is simpler and more coherent.

---

## Architecture Traceability

This Technology Decision Record is derived from the ALR architecture framework. The traceability chain is as follows:

### Vision → Philosophy → Architecture → Runtime → Modules → This TDR

1. **Vision:** An autonomous learning platform that operates deterministically on low-resource hardware, providing explainable decisions and full offline capability.

2. **Philosophy:** Determinism first, offline by default, explainability as a requirement, not an afterthought. Systems programming safety for hardware interaction. Best ecosystem per domain.

3. **Architecture:** Four-layer architecture (Hardware, Knowledge, Runtime, User) with strict module boundaries. Communication via State Repository, Event Bus, and Observation only. Thirty-two modules distributed across layers.

4. **Runtime Invariants:** Deterministic execution with no GC pauses. All Runtime Layer state transitions must be verifiable and predictable. Maximum resource budgets per layer.

5. **Module Responsibilities:** Each module has defined inputs, outputs, state, and behavior. Modules are the atomic unit of deployment and testing.

6. **This TDR:** Selects programming languages for each layer and module based on the architectural requirements derived from the above chain.

### Direct Traceability

| Artifact | Reference | Relationship to This TDR |
|----------|-----------|-------------------------|
| Vision Document | ALR-VISION-001 | Defines offline-first, low-resource, explainable requirements that motivate Rust + Python choice |
| Architecture Document | ALR-ARCH-001 | Defines four-layer decomposition that maps directly to language assignments |
| Module Specification | ALR-MOD-001 through ALR-MOD-032 | Each module's requirements inform language fitness evaluation |
| Runtime Specification | ALR-RT-001 | Determinism requirements (R1) are directly from this spec |
| Hardware Specification | ALR-HW-001 | Low-level OS interaction requirements (R5) are directly from this spec |
| Knowledge Specification | ALR-KN-001 | ML ecosystem requirements (R2) and explainability requirements are directly from this spec |
| User Interface Specification | ALR-UI-001 | GUI and visualization requirements (R4) are directly from this spec |
| IPC Specification | ALR-IPC-001 | Defines Arrow IPC and ZeroMQ contracts referenced in this TDR |
| State Repository Specification | ALR-SR-001 | Defines the abstraction through which all cross-language communication flows |
| Resource Budget | ALR-RES-001 | Defines the 2–4 GB RAM, no GPU, single/dual-core constraints (R3) |

### How to Update This TDR

This TDR should be reviewed and potentially updated when:

1. A new programming language emerges with competitive ML ecosystem maturity (challenge to the Python recommendation).
2. Rust's ML ecosystem matures to the point where it can serve as a viable alternative to Python for the Knowledge Layer.
3. A new GUI framework provides equivalent or better capabilities than Tauri + TypeScript (challenge to the TypeScript recommendation).
4. The ALR architecture changes (layer count, module allocation, communication model) in ways that affect language fitness.
5. Performance measurements reveal that the IPC overhead (Arrow + ZeroMQ) exceeds 10% of total system latency, warranting reconsideration of process boundaries.

Any update to this TDR must be reviewed by the Architecture Working Group and approved by the same authority that approved the original.

---

## References

1. **Rust Programming Language.** The Rust Team. https://www.rust-lang.org/. Edition 2024.
2. **Python Programming Language.** Python Software Foundation. https://www.python.org/. Version 3.13+.
3. **TypeScript Programming Language.** Microsoft. https://www.typescriptlang.org/. Version 5.x.
4. **Apache Arrow.** Apache Software Foundation. https://arrow.apache.org/. Version 17+.
5. **ZeroMQ.** iMatix Corporation. https://zeromq.org/. Version 4.3+.
6. **Tauri Framework.** Tauri Studio. https://tauri.app/. Version 2.x.
7. **scikit-learn: Machine Learning in Python.** Pedregosa et al., JMLR 12, 2011. https://scikit-learn.org/.
8. **Polars: DataFrame Library.** https://pola.rs/.
9. **D3.js: Data-Driven Documents.** Mike Bostock. https://d3js.org/.
10. **Observable Plot.** Observable Inc. https://observablehq.com/plot/.
11. **FlatBuffers.** Google. https://flatbuffers.dev/.
12. **Linfa: Rust Machine Learning Framework.** Rust ML Working Group. https://github.com/rust-ml/linfa.
13. **Go Programming Language.** Google. https://go.dev/.
14. **.NET / C#.** Microsoft. https://dotnet.microsoft.com/.
15. **C++ Standard.** ISO/IEC 14882:2023.
16. **ALR Vision Document.** ALR-VISION-001.
17. **ALR Architecture Document.** ALR-ARCH-001.
18. **ALR Module Specifications.** ALR-MOD-001 through ALR-MOD-032.
19. **ALR Runtime Specification.** ALR-RT-001.
20. **ALR Hardware Specification.** ALR-HW-001.
21. **ALR Knowledge Specification.** ALR-KN-001.
22. **ALR User Interface Specification.** ALR-UI-001.
23. **ALR IPC Specification.** ALR-IPC-001.
24. **ALR State Repository Specification.** ALR-SR-001.
25. **ALR Resource Budget.** ALR-RES-001.

---

*This Technology Decision Record is a living document. Comments, corrections, and updates should be submitted to the Architecture Working Group.*

*End of TDR-ALR-001.*
