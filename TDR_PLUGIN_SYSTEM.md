# TDR: Plugin System

| Field | Value |
|-------|-------|
| **TDR ID** | TDR-007-ALR-PLUGIN |
| **Status** | Proposed |
| **Date** | 2026-07-05 |
| **Author** | ALR Architecture Team |
| **Supersedes** | None |
| **Version** | 1.0 |

---

## 1. Context

The Autonomous Learning Runtime (ALR) is designed as a modular, extensible system for offline
knowledge discovery, machine learning pipeline execution, and interactive data analysis. The
architecture decomposes ALR into three primary layers — Knowledge Layer, Runtime Layer, and
User Layer — each containing a set of well-defined modules. Across all 32 module specifications,
extension points have been identified where future behaviour must be added without modifying
core source code. This Technology Decision Record captures the architectural decision for how
those extension points will be served by a plugin and extension system.

The driving forces behind this decision are threefold. First, ALR must operate fully offline in
air-gapped or low-connectivity environments; no plugin registry, package index, or remote
download facility can be assumed. Second, the user base spans a wide skill gradient: from
intermediate Python users who need to add a custom rule or scoring function, to advanced
systems engineers who need to introduce new execution primitives at the runtime level. Third,
the security model demands that plugins cannot bypass runtime invariants, corrupt internal
state, or escalate privilege beyond their declared extension point.

The extension points identified across the architecture fall into two broad categories. On the
Knowledge Layer side, extensions include new machine learning strategies, new rules for the
Rule Evaluator module, new scoring dimensions for the Recommendation Engine, custom dataset
profile computations for the Dataset Profiler, and user-defined constraints for strategy
selection. On the Runtime Layer side, extensions include new computation step types for the
Execution Engine, new visualisation types for the Visualisation Manager, new checkpoint
backends for the Checkpoint Manager, and new recovery strategies for the Fault Tolerance
subsystem. The User Layer also requires extension points for new workspace views and new
report formats, but these are expected to be served by the same mechanism as Runtime Layer
visualisation extensions.

This TDR evaluates the available approaches for opening these extension points, selects a
primary strategy, documents rejected alternatives, and traces the decision back to the
specific module specifications that define each extension contract.

---

## 2. Requirements

The following requirements govern the plugin system design. They are derived from the ALR
architecture constraints, the module specifications, and the operational environment.

| ID | Requirement | Priority | Source |
|----|-------------|----------|--------|
| R1 | Plugin loading must work fully offline with no network dependency. | Mandatory | ALR System Constraint |
| R2 | An intermediate Python user must be able to add a simple plugin (e.g., one custom rule) by dropping a single file into a designated directory. | Mandatory | Usability Goal |
| R3 | Runtime-layer plugins must be sandboxed from internal ALR state and must not be able to violate module invariants. | Mandatory | Security Constraint |
| R4 | Knowledge Layer plugins must support new ML strategies, rules, scoring dimensions, and dataset profile computations. | Mandatory | MODULE_RULE_EVALUATOR, MODULE_RECOMMENDATION_ENGINE, MODULE_DATASET_PROFILER |
| R5 | Runtime Layer plugins must support new execution step types, visualisation types, checkpoint backends, and recovery strategies. | Mandatory | MODULE_EXECUTION_ENGINE, MODULE_VISUALISATION_MANAGER, MODULE_CHECKPOINT_MANAGER |
| R6 | The plugin system must not introduce a new language runtime that is not already present in the ALR technology stack. | High | Build Complexity |
| R7 | Plugin discovery must be automatic — no manual registration step should be required. | High | Usability Goal |
| R8 | Plugins must be loadable and unloadable without recompiling the ALR core. | Mandatory | Runtime Extensibility |
| R9 | The plugin interface must be version-stable within a given ALR minor release. | High | Maintenance |
| R10 | Error in a plugin must not crash the ALR host process. | Mandatory | Robustness |
| R11 | The solution must not preclude a future WASM-based universal plugin system. | Medium | Migration Strategy |

---

## 3. Alternatives Evaluated

Five alternative approaches were evaluated against the requirements above. Each is described
with its mechanism, its fit to the requirements, and its specific drawbacks.

### 3.1 Python Script Plugins (Knowledge Layer) + Rust Trait Shared Libraries (Runtime Layer)

**Mechanism.** This two-tier approach matches the natural language boundary in ALR. The
Knowledge Layer is implemented primarily in Python; extension points there accept Python
callables or classes defined in standalone `.py` files dropped into a well-known directory
(e.g., `$ALR_HOME/plugins/knowledge/`). These scripts are loaded by the Knowledge Engine
at startup using a controlled `importlib` mechanism with restricted builtins and a limited
namespace. The Runtime Layer, implemented in Rust, exposes `trait` definitions — `StepType`,
`VisualizationBackend`, `CheckpointBackend`, `RecoveryStrategy` — that plugin authors
implement. Each implementation is compiled to a shared library (`.dll` on Windows, `.so` on
Linux, `.dylib` on macOS) and loaded dynamically via the `libloading` crate. Discovery
follows a convention: any `.py` file in the knowledge plugin directory is imported; any
shared library exporting a known symbol (`alr_plugin_init`) in the runtime plugin directory
is loaded.

**Requirements fit.** R1 is satisfied — everything is local. R2 is satisfied for Python
scripts; writing a `.py` file is the simplest possible action for an intermediate Python
user. R3 is satisfied for Rust plugins because the FFI boundary exposes only the trait
interface and the host does not hand out internal references; Python plugins are sandboxed
by restricted builtins. R4 and R5 are directly supported by the trait definitions. R6 is
satisfied — both Python and Rust are already in the stack. R7 is satisfied via directory
scanning. R8 is satisfied — both `importlib` and `libloading` support runtime loading.
R10 is partially satisfied: panics in Rust plugins are caught with `catch_unwind`; Python
exceptions are caught by the host caller.

**Drawbacks.** This approach introduces two distinct plugin authoring models, which increases
documentation surface and may confuse users who need to decide which model to use. It also
creates a hard boundary: a Python plugin cannot extend a Runtime Layer extension point and
vice versa. This is acceptable for v1 because the extension points cleanly separate by layer.
The sandbox for Python scripts relies on restricted builtins, which is a best-effort
mechanism and not a true security sandbox.

### 3.2 WASM (WebAssembly) Plugins

**Mechanism.** Plugin authors write their extension in any language that compiles to WASM
(Rust, C/C++, Go, AssemblyScript). The host embeds a WASM runtime (e.g., Wasmtime or
Wasmer) and loads each plugin as a WASM module. The host and plugin communicate through a
defined ABI that passes data as linear-memory buffers or through the WASM interface types
specification. The WASM runtime provides sandboxing by default — no file system access,
no network access, no arbitrary memory access outside the module's linear memory.

**Requirements fit.** R3 is the strongest argument for WASM — sandboxing is baked into the
runtime. R1 is satisfied because WASM modules are local files. R8 is satisfied. R11 is
obviously satisfied — this IS the future direction.

**Drawbacks.** R2 fails: an intermediate Python user cannot write a WASM plugin without
installing a WASM target toolchain and learning a new compilation workflow. R6 fails: WASM
introduces a new runtime (the WASM engine) that is not currently in the ALR stack. This adds
approximately 10–20 MB of binary size for the runtime, introduces new CVE surface, and
requires ongoing maintenance. The compilation step violates R2's "drop a file" simplicity.
Additionally, WASM's current limitations — no direct file system or networking (acceptable
for offline use), limited or no support for SIMD in some runtimes, and the overhead of
serialising complex data structures across the WASM boundary — make it a heavier solution
than warranted for v1. WASM also struggles with plugins that need to call back into the host
for complex operations (e.g., reading a dataset through the ALR data API), requiring
host-function imports that erode the sandboxing benefit. WASM is the long-term direction but
not ready for v1 without significantly more investment.

### 3.3 Dynamic Language FFI (Lua / JavaScript)

**Mechanism.** A scripting language runtime (LuaJIT for Lua, or QuickJS/Duktape for
JavaScript) is embedded in the ALR host. Plugin authors write scripts in that language.
The host exposes a limited API to the embedded runtime. Lua was evaluated most seriously
because of its tiny footprint (~200 KB for LuaJIT), fast execution, and successful history
in game and embedded plugin systems (World of Warcraft, Redis, Nginx).

**Requirements fit.** R1 and R8 are satisfied — everything is local and runtime-loadable.
R3 is satisfied because the embedded runtime can be restricted to a safe subset.

**Drawbacks.** R2 and R6 both fail for a critical reason: ALR does not currently embed Lua
or JavaScript anywhere in its stack. Adding a new runtime — even a tiny one like LuaJIT —
introduces a new language that the target user must learn. An intermediate Python user who
wants to add a custom rule must now learn Lua syntax, Lua tables, and the Lua C API for
advanced cases. This is a significant barrier compared to writing a `def my_rule(...)` in
Python. For JavaScript, the runtime is larger and the language is not a natural fit for the
scientific-computing audience of ALR. The benefit — a sandboxed, lightweight runtime — does
not outweigh the introduction of a second scripting language when Python is already present
in the stack. Lua would be a strong candidate for a future embedded-scripting use case (e.g.,
real-time pipeline scripting) but not for the Knowledge Layer extension model.

### 3.4 IPC-Based Plugins (Subprocess / ZMQ)

**Mechanism.** Each plugin runs as a separate operating-system process. The host launches the
plugin process at startup and communicates with it over a local IPC channel — typically ZMQ
pair sockets or Unix domain sockets (Windows named pipes on that platform). The plugin
process can be written in any language. The host sends requests (e.g., "evaluate rule on
this data") and receives responses. The process boundary provides strong isolation: a plugin
crash does not affect the host, and the plugin cannot access host memory.

**Requirements fit.** R1, R3, R8, R10 are all well-served by the process boundary. R4 and R5
can be supported by defining a wire protocol.

**Drawbacks.** R2 fails dramatically: an intermediate Python user must now write a
standalone program that speaks a wire protocol, handles process lifecycle, and manages
serialisation of potentially large datasets — all to add a simple rule. The overhead of
serialising data across the process boundary is significant for Knowledge Layer plugins
that may need to evaluate rules against large datasets: every call requires marshalling
data (potentially gigabytes of profiling results) through ZMQ frames or pipe buffers.
Process startup latency (even for a lightweight Python process) is measurable and makes
interactive use cases feel sluggish. Resource management becomes complex: how many plugin
processes are kept alive? How are they recycled? What happens when a plugin leaks memory?
These are solvable problems, but the operational complexity far exceeds what a simple
script-plugin mechanism requires. IPC is appropriate for coarse-grained, long-running
plugin workloads (e.g., a custom ML training job) but not for the fine-grained extension
points that dominate the Knowledge Layer (e.g., a scoring function called thousands of
times per recommendation).

### 3.5 Static / Compile-Time Plugins

**Mechanism.** Plugins are not loaded at runtime. Instead, the set of active plugins is
selected at build time, and their implementations are compiled directly into the ALR binary.
This is the traditional approach used by Linux kernel modules, many embedded systems, and
early plugin architectures. Plugin authors contribute code that is merged into the main
source tree or added as a crate dependency / Python package dependency.

**Requirements fit.** R4 and R5 are trivially satisfied because the plugin code is linked
directly. R3 is satisfied by code review — no dynamic loading means no risk of loading a
malicious plugin. R1 is inherently satisfied.

**Drawbacks.** R2 and R8 fail completely. An intermediate user cannot add a custom rule
without forking the repository, modifying build scripts, rebuilding the entire ALR binary,
and maintaining a fork indefinitely. This eliminates the entire use case of user-authored
plugins. R6 is acceptable but R8 is a hard blocker: ALR explicitly requires runtime
extensibility to support field customization without vendor involvement. Static plugins are
appropriate for the core set of built-in extensions (e.g., the standard ML strategies and
built-in visualisations) but not for the user-facing plugin system. In fact, the built-in
extensions should be implemented through the same trait-based mechanism internally to ensure
that the plugin API is exercised and tested, even though they would be distributed with the
core binary.

---

## 4. Decision

**Python script plugins (Knowledge Layer) + Rust trait-based shared-library extensions
(Runtime Layer).**

The decision is layered:

- **Knowledge Layer:** All extension points that operate on structured data — rules,
  scoring functions, strategy constraints, dataset profile computations — are exposed as
  Python callables or classes. The plugin author writes a `.py` file that defines a
  well-known symbol (e.g., `register_rules(registry)` or a class inheriting from a base
  class like `ScoringFunction`). The Knowledge Engine discovers these files in
  `$ALR_HOME/plugins/knowledge/` at startup and imports them.

- **Runtime Layer:** All extension points that affect execution flow, visualisation
  rendering, or persistent state are exposed as Rust traits. The plugin author implements
  one or more traits in a `cdylib` crate and compiles it to a shared library. The library
  is placed in `$ALR_HOME/plugins/runtime/`. The ALR host loads it via `libloading` at
  startup, verifies the interface version, and registers the implementations.

- **User Layer:** User-facing extensions (workspace views, report formats) are handled by
  the Runtime Layer mechanism because they ultimately resolve to Rust trait implementations
  that the Visualisation Manager and Report Engine consume.

The built-in extensions shipped with ALR will use the same interfaces. This ensures that
the plugin API is always exercised, tested, and stable. For Python plugins, built-in rules
are simply Python modules shipped under a reserved namespace. For Rust plugins, built-in
step types and visualisation backends are linked statically but registered through the same
trait registration API.

---

## 5. Key Justification

The justification rests on four pillars.

**5.1 Language alignment.** Python is the dominant language for knowledge workers, data
scientists, and ML engineers — the primary audience for Knowledge Layer extensions. Rust is
the implementation language for the Runtime Layer. Requiring Python users to write Rust (or
Lua, or WASM) for a simple rule is a barrier to adoption. Requiring Rust developers to wire
Python into the Execution Engine for a new step type is similarly awkward. By matching the
plugin model to the layer language, each authoring community uses the tools it already knows.

**5.2 Zero compilation for the common case.** The most frequent extension scenario is
expected to be Knowledge Layer: a user adds a custom rule or scoring dimension. This is
served by dropping a `.py` file. No toolchain, no compilation, no build script, no
configuration file — just a file in a directory. This satisfies the usability requirement
(R2) and the offline requirement (R1) simultaneously.

**5.3 Strong typing at the Runtime boundary.** Runtime Layer extensions touch the
execution engine, checkpoint manager, and visualisation pipeline — subsystems where a bug
can corrupt state, lose data, or crash the process. Requiring these plugins to be written
in Rust and loaded over a well-defined FFI boundary shifts safety left: the trait interface
is enforced at compile time, memory safety is guaranteed by the Rust compiler, and the FFI
boundary is narrow and auditable. The host uses `catch_unwind` around each plugin call to
convert panics into errors, ensuring that a plugin crash does not cascade into the host
process.

**5.4 Operational simplicity.** Directory scanning for both plugin types means zero
configuration. The plugin system has no daemon, no registry database, no package manager,
no network service. It is a filesystem convention. This is the simplest possible model that
still satisfies the runtime loading requirement, and it aligns with ALR's fully offline
constraint.

---

## 6. Consequences

### Positive

1. **Low barrier to entry for Knowledge Layer plugins.** Any user who can write a Python
   function can write a plugin. This directly enables the "intermediate Python user" persona.

2. **Clear separation of concerns.** The two-tier model maps cleanly to the ALR layer
   architecture. Knowledge plugins operate on data and produce scores/recommendations;
   Runtime plugins operate on execution and state. Layer boundaries are not crossed.

3. **No new runtime dependency.** Python scripts use the existing CPython interpreter
   embedded in the Knowledge Engine. Rust shared libraries use libloading, which is a
   zero-dependency Rust crate already in the ALR dependency tree.

4. **Stable interface enforcement.** Both tiers use interface versioning. Python plugins
   receive a `registry` object whose API version is checked. Rust plugins export a
   `ALR_PLUGIN_API_VERSION` constant that the host verifies before calling any function.
   This prevents version skew.

5. **Auditability.** Shared libraries are signed with a checksum (SHA-256) recorded at build
   time. The host can optionally verify checksums before loading. Python scripts are plain
   text and readable by the operator — no binary blob to audit.

6. **Incremental complexity.** A user starts with Python scripts, graduates to writing
   compound rules, and eventually — if performance or capability demands it — crosses into
   Rust trait implementations. The system grows with the user's expertise.

### Negative

1. **Two authoring models to document and support.** The team must maintain documentation,
   examples, and testing infrastructure for both Python plugins and Rust shared libraries.
   This is a documentation and QA cost that a single-model approach (e.g., WASM only) would
   avoid.

2. **Python sandbox is best-effort.** The restricted builtins approach (removing `open`,
   `exec`, `eval`, `__import__` with restricted access) is not a true security sandbox. A
   determined attacker can bypass it. This is acceptable for v1 because ALR is an offline
   tool running user-authored code — the trust model is that the user is not attacking
   themselves. If ALR is later deployed in a multi-tenant setting, a stronger sandbox
   (e.g., WASM or process isolation) will be required for Python plugins.

3. **Cross-layer extension requires two plugins.** If a user needs to add a new ML strategy
   that includes both a Knowledge Layer rule and a Runtime Layer execution step, they must
   write two plugins. This is a natural consequence of the layer separation and is expected
   to be rare.

4. **Shared library portability.** Rust `cdylib` crates compiled for one platform will not
   run on another. The ALR distribution must either ship precompiled plugins for each
   supported platform or require the user to compile from source. This is a known limitation
   of native-code plugins. The Knowledge Layer Python scripts do not have this problem.

5. **Hot-reload is not supported in v1.** Python imports are cached by the interpreter;
   unloading a shared library is unsafe in Rust. Plugin changes require a restart of the
   relevant ALR component. This is acceptable for v1 but should be revisited for v2.

---

## 7. Migration Strategy

### Short Term (v1.0)

- Implement the Python script plugin loader in the Knowledge Engine. Define the registry
  API and base classes for rules, scoring functions, constraints, and profile computations.
- Implement the Rust trait definitions and `libloading` loader in the Runtime Layer. Define
  the `alr_plugin_init` symbol signature and the trait vtable layout.
- Port all built-in Knowledge Layer extensions to the plugin API to validate the interface.
- Port all built-in Runtime Layer extensions to the trait system.
- Document both plugin authoring guides with complete worked examples.

### Medium Term (v2.0)

- Add a hot-reload mechanism for Python plugins by using the `importlib.reload` path (with
  warnings about state loss).
- Add plugin dependency declarations (e.g., "this plugin requires API version 2.1").
- Add a plugin verification tool (`alr plugin verify`) that checks interface compliance
  without running the full system.
- Add optional SHA-256 verification for shared libraries.

### Long Term (v3.0+)

- Evaluate WASM as a universal plugin format. If the WASM runtime ecosystem matures and
  the compilation workflow improves (e.g., WASI preview 2 stabilises, component model
  tooling becomes ergonomic), introduce a WASM plugin tier.
- WASM plugins should be transliterable from both Python (via Pyodide or a Python-to-WASM
  compiler) and Rust (native WASM target). This would allow a single plugin to serve both
  the Knowledge Layer and Runtime Layer extension points.
- The Python script and Rust shared-library tiers remain supported but are superseded by
  WASM for new plugins.
- No plugin will be forced to migrate; the three tiers coexist with a priority order:
  WASM > Rust shared lib > Python script.

---

## 8. Rejected Alternatives

| Alternative | Reason for Rejection |
|-------------|---------------------|
| **WASM only** | Requires a toolchain, compilation step, and new runtime; fails the "drop a .py file" usability requirement. Adopted as the long-term direction. |
| **Lua / JavaScript FFI** | Introduces a language not in the ALR stack; forces users to learn a new language for simple extensions. Lua is a candidate for future pipeline scripting but not for the Knowledge Layer plugin model. |
| **IPC / Subprocess** | Over-engineered for simple rule plugins; serialisation overhead is prohibitive for fine-grained extension points; process lifecycle management adds operational complexity. Appropriate for coarse-grained extensions (e.g., custom ML training container) but not general plugin use. |
| **Static / Compile-Time** | Fails the runtime extensibility requirement; makes user-authored plugins impossible without forking the build. Retained for the built-in extension set. |
| **Python-only** | Would require calling Python from Rust at the Runtime Layer for every execution step and visualisation call, introducing unacceptable latency and a GIL dependency at the hot path. |
| **Rust-only** | Would require all Knowledge Layer users to write Rust, eliminating the "intermediate Python user" persona entirely. |

---

## 9. Architecture Traceability

This decision traces to the following module specifications and architecture documents:

| Module / Document | Extension Point | Plugin Tier |
|-------------------|----------------|-------------|
| MODULE_RULE_EVALUATOR.md | Custom rule definitions | Python script |
| MODULE_RECOMMENDATION_ENGINE.md | Scoring dimensions, strategy constraints | Python script |
| MODULE_DATASET_PROFILER.md | Custom profile metrics | Python script |
| MODULE_KNOWLEDGE_ENGINE.md | ML strategy implementations | Python script |
| MODULE_EXECUTION_ENGINE.md | Computation step types | Rust shared lib |
| MODULE_VISUALIZATION_MANAGER.md | Visualisation backends and renderers | Rust shared lib |
| MODULE_CHECKPOINT_MANAGER.md | Checkpoint storage backends | Rust shared lib |
| MODULE_FAULT_TOLERANCE.md | Recovery strategies | Rust shared lib |
| MODULE_REPORT_ENGINE.md | Report format generators | Rust shared lib |
| MODULE_WORKSPACE_MANAGER.md | Workspace view providers | Rust shared lib |

The plugin system itself is documented in an internal architecture document, ARCHITECTURE_PLUGIN_SYSTEM.md, which defines the loader interfaces, the registry API, the trait definitions, the versioning scheme, and the directory layout conventions.

---

## 10. References

- ALR System Architecture Document (ARCHITECTURE_OVERVIEW.md)
- Knowledge Engine Module Specification (MODULE_KNOWLEDGE_ENGINE.md)
- Execution Engine Module Specification (MODULE_EXECUTION_ENGINE.md)
- Repository Analysis: plugin-related issues labelled "area:extensibility"
- TDR template (TDR_TEMPLATE.md)

---

*This Technology Decision Record is a living document. Update it when the plugin system design diverges from the decisions recorded here, or when a migration to WASM is initiated.*
