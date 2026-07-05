# TDR: Data Processing

- **TDR ID:** TDR-005
- **Status:** Accepted
- **Date:** 2026-07-05
- **Author:** ALR Architecture Team
- **Supersedes:** None
- **Related ADRs:** ADR-012 (Rust Runtime Core), ADR-018 (Python Knowledge Layer), ADR-021 (Arrow IPC Protocol), ADR-034 (Memory Constraint Model)
- **Scope:** Data processing, dataframe manipulation, dataset profiling, and inter-layer data transport within the Autonomous Learning Runtime (ALR) Knowledge Layer and its Rust Runtime boundary.

---

## Context

The Autonomous Learning Runtime (ALR) is a self-directed learning system composed of multiple architectural layers. The **Knowledge Layer** — implemented in Python — is responsible for understanding, describing, profiling, and reasoning about datasets that the system encounters during autonomous operation. It hosts two critical modules: the **Dataset Discovery** module (KE-01) and the **Dataset Profiler** module (KE-02). These modules must interact with datasets across a wide spectrum of sizes and formats, produce statistical profiles, compute correlations, detect missing values, estimate memory footprints, and deliver structural metadata upstream to the Pipeline Planner, which uses dataset characteristics to select optimal processing strategies.

Additionally, the Knowledge Layer communicates with the **Rust Runtime Layer** via an Arrow IPC bridge, enabling zero-copy, columnar data exchange between the Python and Rust processes. This bridge is a foundational architectural commitment — Arrow IPC was selected as the canonical transport mechanism in a prior architectural decision (ADR-021) based on its zero-copy semantics, multi-language support, and schema-preserving wire format. The data processing library selected for the Knowledge Layer must therefore integrate seamlessly with Arrow, ideally using Arrow as its native in-memory representation.

The ALR operates under strict hardware constraints. Target deployments include edge-class machines with 2–4 GB of RAM, where datasets may range from small (150 rows, ~4 KB) to large (2 million rows, ~800 MB). The system must function **fully offline** — no cloud dependencies, no external API calls, no package downloads during operation. Memory efficiency is not an optional property; it is a first-order constraint that directly determines whether the system can function on target hardware.

This Technology Decision Record evaluates and selects the data processing and dataframe library for the Knowledge Layer. The decision must balance memory efficiency, performance across dataset sizes, Arrow compatibility, ecosystem maturity, offline capability, and architectural cohesion with the existing Rust-based runtime.

---

## Requirements

The following requirements govern the selection of the data processing library. Each requirement is annotated with its priority (M = mandatory, S = strong, D = desirable) and its origin (architectural constraint, module requirement, quality attribute, or cross-cutting concern).

| ID | Requirement | Priority | Origin |
|----|-------------|----------|--------|
| DP-R01 | Must read and write common dataset formats: CSV, JSON, Parquet, Excel, and in-memory Arrow/Feather | M | KE-01, KE-02 |
| DP-R02 | Must compute statistical profiles: column count, row count, data types, missing values, unique values, min/max/mean/median/std, quantiles, skewness, kurtosis | M | KE-02 |
| DP-R03 | Must compute correlation matrices (Pearson, Spearman, Kendall) on datasets up to 2M rows within 2–4 GB RAM | M | KE-02 |
| DP-R04 | Must compute value distributions (histograms, frequency tables) for categorical and numeric columns | M | KE-02 |
| DP-R05 | Must estimate in-memory footprint of datasets without fully loading them | M | KE-02, Resource Model |
| DP-R06 | Must support lazy / deferred execution to defer materialisation until necessary | M | Memory Constraint Model |
| DP-R07 | Must support stream processing to handle datasets larger than available RAM | M | Memory Constraint Model |
| DP-R08 | Must integrate natively with Arrow IPC for zero-copy data exchange between Python Knowledge Layer and Rust Runtime Layer | M | ADR-021 |
| DP-R09 | Must operate fully offline with no runtime package downloads, telemetry, or cloud dependencies | M | Core Philosophy, Offline Constraint |
| DP-R10 | Must be installable via standard Python packaging (pip) and support pinning to a specific version for reproducible builds | M | Build & Release |
| DP-R11 | Must support both eager and lazy execution modes to accommodate small dataset overhead and large dataset efficiency | S | Performance Quality Attribute |
| DP-R12 | Must provide a DataFrame API that is expressive, documented, and suitable for programmatic data profiling (not SQL-centric) | S | KE-02, Pipeline Planner |
| DP-R13 | Must handle mixed-type columns, nullable columns, and structured (nested) types | S | Dataset Diversity |
| DP-R14 | Should support GPU acceleration for future hardware tiers, but must not require GPU presence | D | Hardware Abstraction Layer |
| DP-R15 | Should integrate with visualisation libraries (Matplotlib, Plotly) for optional profile visualisation | D | KE-02, Visualization Runtime |
| DP-R16 | Must not introduce an AGPL or other copyleft license that would restrict distribution of the ALR | M | Licensing Policy |

Requirements DP-R01 through DP-R08 are derived directly from the Knowledge Engine module specifications (KE-01, KE-02) and the architectural memory constraint model. DP-R09 and DP-R10 are cross-cutting infrastructure requirements. DP-R16 is a legal requirement.

---

## Alternatives Evaluated

Five candidates were evaluated against the requirements above. Each evaluation includes a summary, an analysis of strengths and weaknesses relative to ALR needs, and a score against the mandatory and strong requirements.

---

### Polars + PyArrow

**Summary:** Polars is a DataFrame library built in Rust with Python bindings. It uses Apache Arrow as its native in-memory columnar format, provides a lazy execution engine with query optimisation, supports streaming for out-of-core processing, and exposes both eager and lazy APIs. PyArrow is the official Python binding for Apache Arrow, providing zero-copy array/table primitives, IPC read/write, Parquet/Feather I/O, and compute kernels.

**Strengths:**
- **Native Arrow representation.** Polars uses Arrow arrays internally. Interfacing with the Rust Runtime Arrow IPC bridge requires zero data conversion — Arrow tables produced by the Rust layer can be consumed directly by Polars DataFrames, and vice versa. This eliminates serialisation overhead at the Python–Rust boundary.
- **Memory efficiency.** Polars employs columnar layout, reference-counted arrays, and lazy evaluation to minimise memory pressure. Independent benchmarks and internal testing show Polars consuming 2–10× less memory than Pandas for equivalent operations. Copy-on-write semantics prevent unnecessary duplication.
- **Stream processing.** The `streaming` feature in Polars allows processing datasets larger than physical RAM by spilling intermediate results to disk and processing in chunks. This directly satisfies DP-R07.
- **Lazy API.** Polars `LazyFrame` defers computation until `.collect()` is called, enabling the query planner to optimise predicate pushdown, projection pushdown, and join ordering. This satisfies DP-R06 and is critical for the Dataset Profiler's ability to compute statistics on multi-million-row datasets without loading the entire dataset into memory.
- **Expressive profiling API.** Polars provides built-in methods for `.describe()`, `.null_count()`, `.unique()`, `.corr()` (Pearson, Spearman), `.approx_unique()`, `.quantile()`, `.std()`, `.var()`, `.skew()`, `.kurtosis()`, and histogram computation via `.value_counts()` and `.cut()`. These map almost one-to-one to the Dataset Profiler (KE-02) requirements.
- **Format support.** Polars reads CSV, JSON (including newline-delimited), Parquet, IPC/Feather, and — via PyArrow integration — Excel and other formats. PyArrow extends this with formats like ORC and Avro if needed.
- **Thread safety and parallelism.** Polars uses the Rust `rayon` crate for parallel column operations, utilising all available cores without the GIL limitations that constrain Pandas. This is significant for correlation matrix computation on large datasets.
- **Rust stack alignment.** Both Polars and the ALR Runtime Layer are implemented in Rust. This creates a shared technical foundation, simplifies debugging at the interop boundary, and means that performance fixes in Arrow or Polars benefit both layers.
- **Pure offline operation.** Polars and PyArrow are self-contained libraries with no telemetry, no cloud dependencies, and no runtime downloads. They install cleanly via pip from a local wheel cache or air-gapped repository.
- **License.** Polars is MIT-licensed. PyArrow is Apache 2.0-licensed. Both are permissive and compatible with ALR distribution.

**Weaknesses:**
- **Small dataset overhead.** For datasets under a few thousand rows, lazy planning and columnar overhead may add marginal latency compared to an eager NumPy-based approach. This is negligible in practice (sub-millisecond) and can be mitigated by using the eager API for known-small datasets.
- **Ecosystem maturity relative to Pandas.** Polars is younger than Pandas (first stable release in 2022 vs. 2008). Some niche operations (e.g., time-series resampling with complex calendar logic, certain groupby-aggregation patterns) are less mature. For the profiling domain (statistics, correlations, distributions), Polars covers the full surface area.
- **GPU support.** Polars does not currently support GPU acceleration. If a future hardware tier includes NVIDIA GPUs, GPU-accelerated profiling would need cuDF or a separate code path. This is acceptable because DP-R14 is a desirable, not mandatory, requirement.

**Requirement Coverage:**
- Mandatory (DP-R01 to DP-R10): 10/10
- Strong (DP-R11 to DP-R13): 3/3
- Desirable (DP-R14, DP-R15): 1/2 (no GPU)

---

### Pandas

**Summary:** Pandas is the de facto standard DataFrame library in the Python data ecosystem. It is widely documented, extensively used in ML pipelines, and supported by a vast ecosystem of third-party integration packages.

**Strengths:**
- **Ecosystem dominance.** Pandas integrates with virtually every Python data tool: scikit-learn, Matplotlib, Seaborn, Plotly, SciPy, NumPy, and Jupyter. Documentation, tutorials, and community support are abundant.
- **Profiling libraries exist.** Third-party libraries such as `pandas-profiling` (now `ydata-profiling`) provide automated profiling — though they introduce additional dependencies and are not under ALR control.
- **Mature and stable.** Pandas has been in development for 18+ years. Edge cases, type-handling, and internationalisation are well-tested.
- **GPU bridge available.** Via cuDF, Pandas code can run on GPU with minimal changes (import `cudf` as `pd`), satisfying DP-R14.

**Weaknesses:**
- **Memory bloat.** Pandas loads the entire dataset into memory. For a 800 MB Parquet file, Pandas typically uses 2–4× the on-disk size in RAM due to Python object overhead for strings, nullable integers, and categoricals. On a 2–4 GB RAM machine, this is prohibitive for datasets above ~500 MB.
- **No lazy execution.** Pandas evaluates every operation eagerly. There is no query planner, no predicate pushdown, no projection pushdown. Pipeline Planner cannot defer expensive operations. This fails DP-R06.
- **No streaming.** Pandas cannot process datasets larger than RAM. Chunked I/O (`pd.read_csv(chunksize=...)` shifts complexity to the developer, breaks the DataFrame abstraction, and makes statistical aggregation over chunks error-prone. This fails DP-R07.
- **Arrow integration is bolted on.** Pandas 2.0 introduced optional Arrow-backed dtypes via `pd.ArrowDtype`, but the Arrow integration is not native — it is layered on top of Pandas' existing block manager. Zero-copy exchange with the Rust Runtime Arrow IPC bridge is possible but cumbersome and often involves unnecessary copies. This partially fails DP-R08.
- **Single-threaded for most operations.** Pandas relies on NumPy for vectorisation but does not utilise multiple cores for DataFrame operations. Correlation matrices on 2M-row datasets are single-threaded and slow.
- **High memory overhead for string data.** Python object arrays (Pandas `object` dtype) consume 50+ bytes per string, whereas Arrow utf8 arrays consume ~1 byte per character plus constant overhead. For datasets with many string columns, this difference alone can exceed the ALR RAM budget.
- **GIL contention.** Pandas operations release the GIL only in specific NumPy paths, limiting parallelism in mixed Python/C workloads.

**Requirement Coverage:**
- Mandatory (DP-R01 to DP-R10): 6/10 (fails DP-R06, DP-R07, DP-R08, DP-R09 in practice due to memory profiles)
- Strong (DP-R11 to DP-R13): 1/3 (no lazy mode, partial Arrow)
- Desirable (DP-R14, DP-R15): 2/2

**Verdict:** Pandas is rejected primarily on memory efficiency and lack of lazy/streaming execution. While its ecosystem is unmatched, the ALR's memory constraints are architectural and non-negotiable. The system must handle 800 MB datasets within 2–4 GB RAM; Pandas cannot guarantee this.

---

### DuckDB

**Summary:** DuckDB is an in-process OLAP database engine designed for analytical query workloads. It supports SQL-based analysis, can query Pandas and Polars DataFrames directly without copying data, and includes a Parquet/CSV reader with automatic parallelisation and predicate pushdown. It is implemented in C++ and available as a Python wheel.

**Strengths:**
- **Excellent for SQL-style profiling.** DuckDB can run `DESCRIBE`, `SUMMARIZE`, `SELECT CORR(...)`, `APPROX_COUNT_DISTINCT`, histogram queries, and window functions against datasets of any size — often faster than both Pandas and Polars for SQL-writable operations.
- **Out-of-core processing.** DuckDB's query engine is designed to process datasets larger than RAM via spill-to-disk and parallel hash aggregation.
- **Direct Arrow and Parquet support.** DuckDB reads Arrow tables directly without conversion, and can export results as Arrow tables. It also reads Parquet natively with statistical predicate pushdown.
- **Zero-copy query over DataFrames.** DuckDB can register a Polars or Pandas DataFrame as a virtual table and query it without copying the underlying data — useful for ad-hoc analysis.

**Weaknesses:**
- **SQL-centric API.** DuckDB does not expose a native DataFrame API. All analysis is expressed as SQL strings. This is misaligned with the Knowledge Layer's architecture, where profiling operations are constructed programmatically by the Dataset Profiler module. Constructing SQL strings dynamically is error-prone, difficult to type-check, and harder to compose programmatically. This is a significant architectural impedance mismatch.
- **Not a DataFrame library.** DuckDB is a database engine, not a DataFrame manipulation library. Operations like column transformations, row filtering, joins, and exploratory manipulation are less ergonomic than a DataFrame API. The Dataset Profiler needs fine-grained column-level control; SQL is too coarse for many profile computations.
- **Limited extension surface.** Extending DuckDB with custom profile metrics (e.g., custom skewness estimators, normality tests, custom memory estimators) requires writing C++ extensions. This is impractical for the ALR team's velocity.
- **No lazy DataFrame API.** DuckDB has a logical planner and optimiser internally, but the user-facing API is always eager (query → result). There is no equivalent of Polars `LazyFrame` where computation is built incrementally and executed at a later trigger.
- **Polars integration gap.** While DuckDB can query a Polars DataFrame, operations that start in DuckDB and return to Polars incur conversion overhead. The round-trip performance and ergonomics are worse than using Polars end-to-end.

**Requirement Coverage:**
- Mandatory: 8/10 (fails DP-R12 — no DataFrame API; DP-R06 — no lazy API)
- Strong: 1/3 (only DP-R13 passes)
- Desirable: 0/2

**Verdict:** DuckDB is not selected as the primary data processing library due to its SQL-centric API and lack of a DataFrame abstraction. However, it is a strong candidate for a **supplemental role** — specifically for running SQL-style summarisation queries (`SUMMARIZE`, `APPROX_COUNT_DISTINCT`, large GROUP BY aggregations) on very large datasets where SQL is natural and DuckDB's optimiser provides speed advantages over Polars' lazy engine. This is captured in the decision below.

---

### DataFusion

**Summary:** Apache DataFusion is a Rust-native, extensible query engine with a DataFrame API, SQL support, and a custom optimiser. It uses Arrow as its native columnar format. It is the engine underlying tools like Apache Ballista, InfluxDB IOx, and parts of Vega.

**Strengths:**
- **Rust-native, same stack as Runtime Layer.** DataFusion is implemented in Rust and would align with the ALR Runtime Layer, potentially allowing the Runtime Layer to perform data processing without passing data to Python.
- **Extensible optimiser and custom operators.** DataFusion allows registering custom functions, aggregators, and data sources — ideal for custom profiling metrics.
- **Arrow native.** Like Polars, DataFusion uses Arrow internally, making zero-copy IPC straightforward.
- **Streaming and parallel.** DataFusion's query engine is parallel and supports out-of-core execution.

**Weaknesses:**
- **Python bindings are immature.** The `datafusion-python` package exists but lags behind the Rust API in stability, documentation, and feature parity. It is a community-maintained bridge and has seen breaking changes between minor versions. For a production system with offline reproducibility requirements, this is a risk.
- **Small community in Python.** DataFusion is predominantly used in Rust projects. Python documentation is sparse, and examples of complex profiling pipelines are rare.
- **Limited profiling API.** While DataFusion has SQL and a DataFrame API, it lacks Polars' rich set of built-in statistical methods (skew, kurtosis, quantile variants, correlation types). These would need to be implemented as user-defined aggregate functions (UDAFs) in Rust, then exposed to Python — a significant development and maintenance burden.
- **Two-dataframe-paradigm.** If DataFusion is used in the Knowledge Layer, the team would need to support two dataframe libraries (DataFusion + something else) because DataFusion's Python bindings are insufficient for all profiling tasks. This increases cognitive load and testing surface.

**Requirement Coverage:**
- Mandatory: 7/10 (fails DP-R10 — Python packaging immaturity; DP-R12 — insufficient API richness)
- Strong: 1/3
- Desirable: 0/2

**Verdict:** DataFusion is not selected for the Knowledge Layer. Its Rust-native nature makes it an excellent candidate for **future evaluation within the Runtime Layer** for pipeline step execution (i.e., executing profile computations in Rust without crossing the Python boundary). This is noted in the Runtime Layer roadmap but is out of scope for this TDR.

---

### cuDF

**Summary:** cuDF is a GPU-accelerated DataFrame library by NVIDIA, part of the RAPIDS suite. It provides a Pandas-like API backed by GPU execution using CUDA. It processes DataFrames on NVIDIA GPUs with significant speedups for large datasets.

**Strengths:**
- **Extreme speed on GPU.** For datasets that fit in GPU memory, cuDF outperforms CPU-based libraries by 10–50× on operations like groupby, joins, and statistics.
- **Pandas API compatibility.** cuDF is designed to be a drop-in replacement for Pandas, so existing Pandas profiling code can run on GPU with minimal changes.

**Weaknesses:**
- **Requires NVIDIA GPU (CUDA-capable).** This violates the ALR hardware independence requirement. The ALR must run on machines without GPUs, including low-power edge devices, virtual machines, and cloud instances without GPU passthrough. A development path that depends on GPU availability creates a bifurcated codebase.
- **GPU memory limit.** Datasets are limited by GPU VRAM (typically 8–24 GB), and out-of-core processing is not supported. An 800 MB dataset may consume 2+ GB on GPU, competing with the model and other runtime components for VRAM.
- **Large installation footprint.** cuDF requires CUDA toolkit, NVIDIA drivers, and ~3 GB of library files. This is impractical for an offline, portable runtime.
- **Windows and ARM limitations.** cuDF supports Linux primarily; Windows and ARM (including Apple Silicon) support is limited or absent. The ALR must target Windows (developer workstations) and ARM (future edge devices).

**Requirement Coverage:**
- Mandatory: 4/10 (fails DP-R09 — offline CUDA dependency; DP-R10 — not universally installable via pip)
- Strong: 0/3
- Desirable: 2/2 (GPU acceleration, visualisation integration)

**Verdict:** Rejected. cuDF's GPU requirement conflicts with ALR's hardware-independent architecture. GPU acceleration may be added as a future optimisation tier via a separate code path if hardware profilers detect CUDA capability, but cuDF is not the base data processing library.

---

## Decision

**Polars + PyArrow as the primary data processing and dataframe library for the Knowledge Layer.**

**DuckDB is adopted as a supplemental tool for SQL-style summarisation queries on very large datasets, used only within the Dataset Profiler (KE-02) for specific operations (SUMMARIZE, APPROX_COUNT_DISTINCT, large GROUP BY) where DuckDB's optimiser provides measurable benefit over Polars. DuckDB is not used as a general-purpose DataFrame API.**

**DataFusion is recorded for future evaluation within the Rust Runtime Layer for pipeline step execution.**

The decision is structured as a layered data processing stack:

```
+------------------------------------------------------------+
|                   Dataset Profiler (KE-02)                  |
|   Polars API (primary)  |  DuckDB SQL (supplemental)       |
+----------------------------+-------------------------------+
|                    Polars LazyFrame/DataFrame               |
|                 (evaluation, statistics, transforms)        |
+------------------------------------------------------------+
|            PyArrow Table / RecordBatch (IPC bridge)         |
+------------------------------------------------------------+
|            Rust Runtime Layer (Arrow IPC transport)         |
+------------------------------------------------------------+
```

At the base, PyArrow Tables move between Python and Rust via the Arrow IPC bridge. Polars operates natively on Arrow data, so zero-copy exchange is the default path. For large datasets requiring SQL-style summarisation, a Polars DataFrame can be registered as a DuckDB virtual table, queried, and the results returned as a Polars DataFrame — all without serialisation overhead, because DuckDB reads Arrow-backed memory directly.

---

## Key Justification

The decision for Polars rests on five pillars, each directly traceable to ALR architectural constraints:

**1. Memory efficiency under constraint (traceable to DP-R06, DP-R07, Memory Constraint Model).** The ALR must operate on machines with 2–4 GB RAM while processing datasets up to 800 MB. Polars' columnar Arrow format, lazy evaluation, and streaming execution allow the Dataset Profiler to compute statistics on multi-million-row datasets without loading the entire dataset into memory at once. For example, computing column means, null counts, and unique counts on a 2M-row dataset can be done with a single streaming pass that never holds more than a few MB in memory simultaneously. Pandas, by contrast, would materialise the entire dataset plus temporary intermediates. On a 3 GB machine processing an 800 MB dataset, Pandas would consume ~2.5–3 GB for intermediate DataFrames, leaving no headroom for the Runtime Layer, event bus, or other modules. Polars would consume ~800 MB for the base data and ~200–400 MB for intermediates — well within the 2 GB budget.

**2. Arrow-native architecture (traceable to DP-R08, ADR-021).** The Arrow IPC bridge is a frozen architectural decision. Polars uses Arrow as its internal representation. This means data arriving from the Rust Runtime can be wrapped in a Polars DataFrame with zero memory copy and zero serialisation. Conversely, profiling results computed in Polars can be sent back to Rust as an Arrow table without conversion. This avoids a class of bugs associated with format conversion (type coercion, string encoding mismatches, null representation differences) and eliminates the performance overhead of data marshalling. If Pandas had been selected, each IPC exchange would require an Arrow → Pandas (or Pandas → Arrow) conversion, which is both CPU-intensive and memory-doubling.

**3. Profiling API coverage (traceable to KE-02, DP-R02 through DP-R05).** The Dataset Profiler module specification lists approximately 20 distinct statistical metrics per column, plus correlation matrices, distribution histograms, and memory estimation. Polars provides 18 of these operations as built-in DataFrame methods, reducing development effort from "implement ourselves" to "call the library method." The remaining operations (custom memory estimation, skewness variants) are straightforward to implement using Polars' expression API. The mapping between KE-02 requirements and Polars API is nearly one-to-one, which reduces implementation risk and testing surface.

**4. Rust stack alignment (traceable to ADR-012, ADR-021).** The ALR Runtime Layer is implemented in Rust. Polars is also implemented in Rust (via `polars-core` and the `polars-arrow` crate). This creates a shared runtime between the Knowledge Layer's data processing and the Rust Runtime's Arrow transport. Bug fixes, performance improvements, and security patches in upstream Arrow or Polars benefit both layers. The ALR team can also potentially contribute fixes upstream without context-switching between languages. This technical alignment reduces long-term maintenance cost.

**5. Offline and reproducible deployment (traceable to DP-R09, DP-R10).** Polars ships as a single pip-installable wheel with statically linked Rust dependencies (no system library requirements). Version pinning via `polars==1.20.0` (or similar) guarantees identical behaviour across environments. There are no cloud dependencies, telemetry calls, or runtime downloads. This satisfies the ALR's core philosophy of fully offline operation and aligns with air-gapped deployment scenarios common in enterprise and regulated environments.

---

## Consequences

**Positive consequences:**

1. **Reduced profiling latency.** The Dataset Profiler (KE-02) will compute statistical profiles faster than with Pandas, particularly on large datasets, reducing overall pipeline planning time. Profiling a 2M-row, 50-column dataset with Polars is expected to be 3–8× faster than with Pandas due to parallelism and Arrow's cache-friendly columnar layout.

2. **Simplified IPC code.** The Arrow IPC bridge code will be simpler and more robust because no format conversion is required. The contract between Rust and Python is an Arrow Table; Polars consumes Arrow Tables natively. This eliminates an entire class of integration tests.

3. **Lower memory ceiling.** System reliability improves under memory pressure. The ALR can handle larger datasets on the same hardware, or equivalently can run additional modules concurrently on constrained hardware. The memory headroom also benefits the Memory Manager module, which has more buffer before triggering spill-to-disk or degradation strategies.

4. **Future-proofing for streaming.** As dataset sizes grow beyond 800 MB, Polars' streaming engine can scale without architectural changes. The Pipeline Planner's strategy selection (e.g., "stream profile" vs "full in-memory profile") maps directly to Polars' eager/lazy/streaming triad.

5. **DuckDB supplement fills a gap.** For SQL-heavy profiling operations (approximate distinct counts, top-N frequency tables, stratification summaries), DuckDB's optimiser may produce faster results than Polars' lazy engine. The tight integration (DuckDB queries Polars DataFrames via Arrow) means this capability can be added incrementally without disrupting the primary code path.

**Negative consequences:**

1. **Team learning curve.** The ALR team may have deep Pandas knowledge but less Polars experience. An estimated 2–4 week ramp-up period is expected for team members to become productive with Polars' expression API and lazy evaluation patterns. This risk can be mitigated through structured knowledge transfer (pair programming, Polars cookbook sessions) and by retaining the option to use Polars' eager API during early development.

2. **Ecosystem gap for niche operations.** Some Pandas-specific recipes for statistical profiling (e.g., advanced normality tests like Shapiro-Wilk, custom rolling window statistics with irregular time indexes) do not have direct Polars equivalents. These will require custom implementation using Polars' `map` / `apply` or expression extensions. This is a minor development cost — the number of such operations in the Dataset Profiler spec is estimated at 3–5 out of approximately 25.

3. **DuckDB dependency management.** Adding DuckDB as a supplemental tool introduces an additional Python dependency that must be version-pinned, tested, and monitored for breaking changes. The ALR team must ensure that the DuckDB version is compatible with the pinned Polars and PyArrow versions. This is manageable but adds maintenance surface.

4. **Potential for dual-API confusion.** Developers may be tempted to use DuckDB for operations that Polars handles efficiently, creating an inconsistent codebase where some profiling metrics are computed via Polars expressions and others via SQL strings. This risk is addressed by clear coding guidelines in the Knowledge Layer style guide: "Use Polars expressions by default; use DuckDB only when profiling measurements confirm a >2× speedup."

5. **Polars version velocity.** Polars releases new versions frequently (approximately every 2–4 weeks). Breaking API changes have occurred between minor versions. The ALR must pin a specific Polars version and test upgrades systematically. A dependency upgrade policy (hold for 2 minor versions, test against a profiling benchmark suite, then upgrade) mitigates this risk.

---

## Migration Strategy

The ALR is a greenfield project — there is no existing data processing code to migrate. However, the following strategy ensures that the decision is operationalised correctly as the Knowledge Layer is built:

1. **Phase 0 — Foundation (Week 1–2).** Establish the pinned dependency set: Polars 1.20.x, PyArrow 19.x, DuckDB 1.2.x. Verify that all three libraries install from local wheel cache (air-gapped test). Build a smoke-test suite that validates Arrow IPC round-trips (Rust → PyArrow → Polars → PyArrow → Rust) with both small (150-row, 4 KB) and large (2M-row, 800 MB synthetic) datasets.

2. **Phase 1 — Dataset Discovery (KE-01).** Implement Dataset Discovery using Polars' lazy schema reader (`pl.scan_csv`, `pl.scan_parquet`). This reads only the schema (column names, types, row count for Parquet) without loading data. Verify that metadata extraction runs within 50 ms for 150-row datasets and within 2 seconds for 2M-row datasets.

3. **Phase 2 — Dataset Profiler (KE-02).** Implement the core profiling pipeline using Polars expressions and lazy evaluation. Implement the 18 metrics that map directly to Polars built-ins. Implement the remaining metrics (custom memory estimator, normality test wrappers) as Polars expressions. Use DuckDB supplement only for `APPROX_COUNT_DISTINCT` on datasets exceeding 500K rows and column cardinality >1000, where DuckDB's HyperLogLog implementation provides a >3× speedup over Polars' exact count.

4. **Phase 3 — Pipeline Planner integration.** Expose profiling results as a `DatasetCharacteristics` protocol class (Polars dataclass or Arrow Table). Wire this into the Pipeline Planner's strategy selection. Validate that lazy profiling results (computed via `.collect()` without materialising intermediates) provide correct statistics for strategy decisions.

5. **Phase 4 — Hardening and benchmarks.** Run the profiling benchmark suite (synthetic datasets at 150 rows / 4 KB, 10K rows / 50 MB, 500K rows / 200 MB, 2M rows / 800 MB) across target hardware profiles (2 GB, 4 GB RAM). Measure memory peak, wall-clock time, and correctness. Compare against predicted values from architectural modelling. Adjust streaming parameters and DuckDB invocation thresholds based on measured data.

6. **Phase 5 — DuckDB integration audit.** Review all uses of DuckDB in the codebase. Verify that each satisfies the ">2× speedup" guideline. Remove DuckDB calls that are not measurably faster than Polars equivalents. Document all approved DuckDB use cases in the Knowledge Layer cookbook.

---

## Rejected Alternatives

| Alternative | Primary Rejection Reason | Secondary Reasons |
|-------------|--------------------------|-------------------|
| **Pandas** | Memory bloat and no lazy/streaming execution violate mandatory requirements DP-R06, DP-R07, and the Memory Constraint Model | Arrow integration is bolted-on and not zero-copy; single-threaded performance for correlation matrices would not meet profiling latency targets; high string overhead for categorical columns |
| **DuckDB (as primary)** | SQL-centric API violates DP-R12 (DataFrame API requirement) and DP-R06 (lazy API requirement); not a DataFrame manipulation library | Extending with custom profiling metrics requires C++; programmatic profile construction via SQL is error-prone and hard to type-check |
| **DataFusion** | Python bindings are immature (violates DP-R10 — reproducible builds and DP-R12 — API richness) | Community-maintained Python bridge with breaking changes; would require custom implementation of profiling metrics as UDAFs in Rust; two-dataframe-paradigm risk |
| **cuDF** | Requires NVIDIA GPU (violates hardware independence requirement) | Large installation footprint (CUDA toolkit + drivers); no GPU in target hardware; limited Windows and ARM support; GPU memory limits for large datasets |
| **Modin / Dask / Ray** | These are parallel/distributed extensions of Pandas, inheriting Pandas' memory model and lacking lazy execution | Distributed execution adds complexity (scheduler, serialisation) for a single-machine runtime; Dask's lazy API is scheduler-based, not a query planner; introduce inter-process communication overhead |
| **Vaex** | Library is in maintenance mode; development has stalled since 2023 | No first-class Arrow integration; lazy evaluation via memory mapping but not a query planner; smaller community and fewer format readers |
| **NumPy + manual implementation** | Extremely high development cost — would need to implement columnar storage, statistics engine, correlation algorithms, format parsers, and streaming from scratch | No integration with Arrow IPC without building Arrow bindings manually; no parallelism without additional threading infrastructure; maintenance burden of a custom dataframe library is unjustifiable |

---

## Architecture Traceability

This decision affects the following architectural elements. Traceability links are provided to support impact analysis and cross-referencing during design and code review.

| Element | Type | Impact | Link |
|---------|------|--------|------|
| Dataset Discovery (KE-01) | Module | Uses Polars lazy schema reader for metadata extraction | `MODULE_DATASET_DISCOVERY.md` |
| Dataset Profiler (KE-02) | Module | Implements all profiling logic via Polars expressions; DuckDB supplement for SQL-heavy aggregations | `MODULE_DATASET_PROFILER.md` |
| Pipeline Planner (PP-01) | Module | Consumes profiling results (`DatasetCharacteristics`) for strategy selection | `MODULE_PIPELINE_PLANNER.md` |
| Arrow IPC Bridge | Infrastructure | PyArrow is the transport; Polars consumes Arrow Tables natively — no conversion layer needed | `ARCHITECTURE.md`, `ADR-021` |
| Rust Runtime Layer | Layer | Arrow Tables produced by Polars are sent to Rust via IPC; Rust layer may use DataFusion for pipeline steps (future) | `EXECUTION_ENGINE.md` |
| Memory Manager | Module | Memory-efficient profiling reduces pressure on memory management; peak memory predictions factor into allocation strategy | `MODULE_MEMORY_MANAGER.md` |
| Hardware Profiler | Module | Hardware-independent requirement (no GPU) is preserved; CPU core count is leveraged by Polars' parallelism | `MODULE_HARDWARE_PROFILER.md` |
| Dependency / Build System | Infrastructure | Pinned Polars + PyArrow + DuckDB versions in requirements; offline wheel cache for air-gapped builds | `ROADMAP.md` |
| Quality Attributes | Cross-cutting | Memory efficiency (DP-R06/07), performance (DP-R11), offline capability (DP-R09), maintainability | `QUALITY_ATTRIBUTES.md` |

**Referenced documents:**
- `ARCHITECTURE.md` — System architecture overview
- `ARCHITECTURE_FREEZE_REPORT.md` — Frozen architectural decisions
- `KNOWLEDGE_ENGINE.md` — Knowledge Engine specification
- `MODULE_DATASET_DISCOVERY.md` — KE-01 module specification
- `MODULE_DATASET_PROFILER.md` — KE-02 module specification
- `RESOURCE_MODEL.md` — Resource constraint model (memory, CPU, storage)
- `EXECUTION_ENGINE.md` — Rust Runtime execution engine
- `SYSTEM_CONTEXT.md` — System context and external interfaces
- `TDR_PROGRAMMING_LANGUAGES.md` — Programming language decision record (Python + Rust context)
- `TDR_DESKTOP_RUNTIME.md` — Desktop runtime environment

---

## TDR Metadata

| Field | Value |
|-------|-------|
| TDR ID | TDR-005 |
| Title | Data Processing Library Selection for Knowledge Layer |
| Status | Accepted |
| Author | ALR Architecture Team |
| Approver | Architecture Review Board |
| Date | 2026-07-05 |
| Version | 1.0 |
| Last Reviewed | 2026-07-05 |
| Next Review | 2026-10-05 (quarterly architecture sync) |
| Supersedes | None |
| License | CC-BY-4.0 (documentation), MIT/Apache 2.0 (implementation dependencies) |
