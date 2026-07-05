# TDR: Storage

| Field | Value |
|---|---|
| **TDR ID** | TDR-STORAGE-001 |
| **Title** | Storage Technology Decision for Autonomous Learning Runtime |
| **Status** | Proposed |
| **Authors** | ALR Architecture Team |
| **Date** | 2026-07-05 |
| **Approvers** | ALR Architecture Board |
| **Dependencies** | TDR-STATE-REPO (M22), TDR-CHECKPOINT (M19), TDR-DATASET-PROFILER (KE-02), TDR-WORKSPACE (UL-07), TDR-STORAGE-MONITOR (HW-04) |

---

## 1. Context

The Autonomous Learning Runtime (ALR) requires a storage architecture that can manage runtime execution state, workspace metadata, checkpoints, user preferences, and dataset profiling artifacts across a fully offline, single-user desktop environment. The ALR is composed of several modules—State Repository (M22, Rust), Checkpoint Manager (M19, Rust), Dataset Profiler (KE-02, Python), Workspace Manager (UL-07), and Storage Monitor (HW-04)—each with distinct storage needs that span latency sensitivity, durability, portability, and query capability.

The system operates entirely offline. No cloud or network-attached storage can be assumed. The storage layer must be embeddable, zero-administration, cross-platform (Windows, macOS, Linux), and must not introduce external service dependencies. Datasets themselves are user-provided files (CSV, Parquet, JSON, etc.) and are not managed by the ALR—the ALR only stores metadata, indices, profiles, and checkpoints derived from or pointing to those datasets.

A critical architectural constraint is that the State Repository (M22) manages twenty-six categories of runtime state. These categories differ dramatically in their persistence requirements:

| Persistence Tier | Behaviour | Examples |
|---|---|---|
| **Ephemeral** | Never persisted; lost on process exit | Intermediate computation buffers, transient caches, live cursor positions |
| **Session** | Persisted for the duration of a user session; cleared on graceful close | Current workspace lock, active pipeline run ID, live metrics |
| **Checkpoint** | Persisted for resume/recovery; user-triggered or periodic | Pipeline execution state, model weights in progress, partial profile results |
| **Workspace** | Persisted across sessions until explicitly deleted | Workspace metadata, user preferences, goal history, decision log |
| **Persistent** | Persisted indefinitely; part of user's long-term data | Completed experiment records, audit trail, configuration profiles |

No single storage technology optimally serves all five tiers. A hybrid architecture is therefore required.

---

## 2. Requirements

### 2.1 Cross-Cutting Requirements

| ID | Requirement | Priority |
|---|---|---|
| R-001 | Fully offline operation with zero network dependencies | Mandatory |
| R-002 | Embeddable — no separate server process or daemon | Mandatory |
| R-003 | Cross-platform (Windows, macOS, Linux) without per-platform storage engines | Mandatory |
| R-004 | Transactional integrity for metadata writes (ACID) | Mandatory |
| R-005 | Concurrent read access from Rust and Python components | High |
| R-006 | Small binary footprint; must not bloat ALR distribution | High |
| R-007 | Zero administration — no config files, no schema migrations beyond app updates | High |
| R-008 | Must support storage monitoring (disk capacity, I/O performance) via HW-04 | Medium |

### 2.2 Runtime State Requirements (State Repository — M22)

| ID | Requirement | Priority |
|---|---|---|
| RS-001 | Sub-microsecond read latency for hot-path state lookups | Mandatory |
| RS-002 | In-memory representation for ephemeral and session categories | Mandatory |
| RS-003 | Capacity for 26 distinct state categories with heterogeneous schemas | Mandatory |
| RS-004 | Type-safe access from Rust; no serialization overhead on hot path | High |
| RS-005 | Snapshot capability for categories that transition to checkpoint persistence | High |

### 2.3 Workspace & Metadata Requirements (Workspace Manager — UL-07)

| ID | Requirement | Priority |
|---|---|---|
| WM-001 | Store workspace metadata, user preferences, goal history, decision log | Mandatory |
| WM-002 | ACID transactions for multi-row updates (e.g., saving a workspace snapshot) | Mandatory |
| WM-003 | Schema flexibility — some state categories have optional or evolving fields | High |
| WM-004 | Queryable — ability to search goals, filter decisions, aggregate history | Medium |
| WM-005 | Single-file portability — user should be able to copy a workspace as one file | Medium |

### 2.4 Checkpoint Requirements (Checkpoint Manager — M19)

| ID | Requirement | Priority |
|---|---|---|
| CK-001 | Persist pipeline execution state for resume/recovery | Mandatory |
| CK-002 | Memory-efficient serialization for large checkpoints (hundreds of MB) | Mandatory |
| CK-003 | Columnar format suitable for ML pipeline state (tensors, arrays, dataframes) | High |
| CK-004 | Readable by both Rust (Checkpoint Manager) and Python (Dataset Profiler) | High |
| CK-005 | Compression to minimise disk footprint of frequent checkpoints | High |
| CK-006 | Append-friendly — checkpoint cycles create many files; lightweight cleanup | Medium |

### 2.5 Dataset Profiling Requirements (Dataset Profiler — KE-02)

| ID | Requirement | Priority |
|---|---|---|
| DP-001 | Store profiling results (column statistics, histograms, quality metrics) | Mandatory |
| DP-002 | Profiling output must be readable by Rust modules for orchestration decisions | High |
| DP-003 | Schema-per-result — different dataset shapes produce different profiles | Medium |
| DP-004 | Large profile outputs (e.g., full-data histograms) must be compressed | Medium |

---

## 3. Alternatives Evaluated

### 3.1 SQLite

**Type:** Embedded relational database (C library, ~500 KB footprint).

**How it was evaluated:** A prototype workspace metadata layer was built using rusqlite in Rust and sqlite3 in Python. Transactions, concurrent reads, and schema migrations were tested against a simulated workload of 10,000 preference writes and 1,000 goal history entries.

**Strengths:**
- Fully embeddable, zero configuration, single-file database.
- ACID-compliant with WAL mode for concurrent reads.
- Mature, battle-tested (most deployed database engine in the world).
- Excellent Rust bindings (rusqlite) and Python bindings (sqlite3 in stdlib).
- Cross-platform by design.
- Single-file portability enables workspace-as-a-file workflows.
- Full SQL query capability for reporting and debugging.

**Weaknesses:**
- Not columnar; analytical queries over large checkpoints are slow.
- Single-writer WAL contention under high-frequency writes (mitigated by batching).
- No native type system for Rust enums or complex nested structures (requires serde serialisation into BLOB or JSON columns).
- File-level locking can cause issues on network filesystems (not relevant; ALR is local-only).

**Verdict:** Strong candidate for workspace metadata, user preferences, session state, and any structured data that benefits from SQL queries.

### 3.2 Parquet

**Type:** Columnar storage format (Apache Parquet specification).

**How it was evaluated:** Checkpoint snapshots were serialised as Parquet files using Arrow in Rust (arrow crate) and PyArrow in Python. Read-back performance and compression ratios were measured against CSV and JSON alternatives using a 200 MB simulated checkpoint of mixed numeric and categorical pipeline data.

**Strengths:**
- Columnar layout enables efficient read of subset of columns — ideal for partial checkpoint restore.
- Excellent compression (snappy, zstd, gzip) — observed 3–8× reduction vs uncompressed CSV.
- Native support in both Rust (arrow, parquet crates) and Python (pyarrow, pandas).
- Schema evolution support — adding columns to checkpoint schema does not break readers.
- Works with Arrow ecosystem, enabling zero-copy reads in memory.
- Industry standard for ML and data engineering pipelines.

**Weaknesses:**
- Not a database; no transactional guarantees, no indexing, no query language.
- File-based; each checkpoint is one or more files, requiring file management in the Checkpoint Manager.
- Write latency is higher than row-oriented formats for small payloads.
- No built-in concurrency control; concurrent writes to the same file are unsafe.

**Verdict:** Optimal for checkpoint and large-binary-state persistence where columnar efficiency and cross-language readability matter.

### 3.3 DuckDB

**Type:** Embedded analytical database (C++ library, ~30 MB footprint).

**Strengths:**
- Columnar execution engine with full SQL support.
- Can query Parquet files directly without loading into memory.
- Embeddable (single-file database, no server).
- Excellent for analytical workloads and large-scale aggregations.

**Weaknesses:**
- Heavier footprint than SQLite (~30 MB vs ~500 KB).
- Less mature for key-value style state storage (no UPSERT optimisation, no WAL for concurrent readers until v1.0 stabilisation).
- Transactional semantics are optimised for bulk operations, not point queries.
- Rust bindings (duckdb-rs) are less mature than rusqlite; Python bindings are good.
- Overkill for workspace metadata — the ALR does not perform analytical queries over preferences or goals at scale.

**Verdict:** Rejected for this architecture. Could be reconsidered if analytical query requirements over checkpoint data emerge. For now, Parquet files queried via Arrow suffice.

### 3.4 PostgreSQL

**Type:** Client-server relational database.

**Strengths:**
- Full ACID, advanced indexing, concurrent access, robust ecosystem.
- Excellent for multi-user, server-based applications.

**Weaknesses:**
- Requires a running server process — violates embeddable requirement.
- Deployment complexity for end users (install, configure, maintain).
- Network dependency (even loopback) — violates offline requirement.
- Tens of megabytes on disk; heavyweight for a desktop runtime.
- Schema migration overhead for a single-user app.

**Verdict:** Rejected. Fundamentally incompatible with the offline, zero-admin, embeddable requirements.

### 3.5 Redis

**Type:** In-memory key-value store with optional persistence.

**Strengths:**
- Sub-millisecond reads and writes.
- Rich data structures (hashes, sets, sorted sets, streams).
- Built-in TTL for ephemeral state.

**Weaknesses:**
- Server-based; requires a running process — violates embeddable requirement.
- Network communication (even on loopback) — violates offline-first design.
- Persistence model (RDB/AOF) is crash-safety weaker than ACID databases.
- Not cross-language friendly without a separate client library in each language.
- Adds ~5 MB binary plus runtime overhead.

**Verdict:** Rejected. Architectural mismatch for a single-user offline desktop runtime.

### 3.6 LMDB (Lightning Memory-Mapped Database)

**Type:** Embedded key-value store (memory-mapped, B+tree).

**Strengths:**
- Extremely fast reads (memory-mapped).
- ACID-compliant with MVCC.
- Tiny footprint, embeddable.
- Excellent for key-value workloads.

**Weaknesses:**
- No SQL, no query capability — workspace manager would need to implement filtering and aggregation in application code.
- Fixed-size memory map — capacity must be预先 allocated, awkward for variable workloads.
- Write transactions are serialised (single writer) — acceptable for ALR but no better than SQLite.
- Less ecosystem support; Rust bindings (heed, lmdb-rs) are adequate but not as mature as rusqlite.
- No built-in schema or type system; everything is bytes.

**Verdict:** Rejected. While performance is excellent, the lack of SQL query capability and the preallocation requirement make it less suitable than SQLite for workspace metadata. The State Repository already holds state in Rust native structs, so LMDB would add a second in-memory representation without benefit.

### 3.7 sled

**Type:** Embedded key-value store written in Rust.

**Strengths:**
- Pure Rust; no C dependencies.
- Good performance for key-value workloads.
- Embeddable with zero configuration.

**Weaknesses:**
- Less mature than SQLite; API stability has historically been in flux.
- No SQL; query capability limited to key-value operations and range scans.
- Single-file storage but no built-in support for schema evolution or migrations.
- Smaller community and fewer production deployments than SQLite.
- No built-in support for concurrent access from Python; would require a separate communication layer.

**Verdict:** Rejected. While tempting as a Rust-native solution, the maturity gap, lack of SQL, and cross-language access pattern make SQLite a stronger choice for the metadata tier.

### 3.8 In-Memory Only (Rust Native Structs + HashMap)

**Type:** Application-level data structures.

**Strengths:**
- Zero serialisation overhead on hot path.
- Full type safety via Rust's type system.
- Maximum performance — direct memory access.
- No external dependencies.

**Weaknesses:**
- No persistence — data lost on process exit (by design for ephemeral and session state).
- No cross-process or cross-language access.
- Requires explicit snapshot mechanism for checkpoint transitions.
- No query capability — traversing 26 state categories requires application-level iteration.

**Verdict:** Strong fit for runtime state where persistence is not required. This is the baseline for ephemeral and session categories.

### 3.9 Custom Binary Format (Bincode / MessagePack / CBOR)

**Type:** Serialisation formats.

**Strengths:**
- Compact binary representation.
- Fast encode/decode.
- Language-independent (with library support).

**Weaknesses:**
- No query capability; files must be fully deserialised to be inspected.
- Versioning and schema evolution require application-level management.
- No compression (unless layered on top).
- Not human-readable — debugging requires tooling.

**Verdict:** Rejected as a primary storage format. These serialisation formats are appropriate for individual record encoding within SQLite BLOBs or Parquet columns, but not as a standalone storage tier.

---

## 4. Decision

The ALR storage architecture adopts a **three-tier hybrid model**:

### Tier 1: SQLite — Workspace Metadata, User Preferences, Session State, Decision Log

SQLite serves as the persistent metadata store for the Workspace Manager (UL-07), preference storage, goal history, decision log, and session state that must survive process restart but does not require columnar efficiency.

**Technical details:**
- Storage engine: SQLite 3.46+ with WAL (Write-Ahead Log) mode enabled.
- Rust binding: `rusqlite` 0.32+ with `bundled` feature (statically links SQLite).
- Python binding: `sqlite3` module from Python standard library.
- Schema: A single `.db` file per workspace, located at `<workspace_root>/.alr/metadata.db`.
- Tables for: `preferences` (key-value), `goals` (hierarchical with timestamps), `decision_log` (immutable append), `workspace_config` (JSON blob), `pipeline_runs` (session-scoped).
- Migration: Application-level schema version table (`_schema_version`) with forward-only migrations applied at startup.

**Why not LMDB or sled:** The need for SQL query capability — searching goals by date range, filtering decisions by type, aggregating workspace statistics — makes a relational engine preferable. SQLite's maturity, zero-admin footprint, and single-file portability are decisive advantages.

### Tier 2: Parquet — Checkpoints, Pipeline State, Profile Outputs

Parquet files serve as the persistence format for the Checkpoint Manager (M19) and the output store for the Dataset Profiler (KE-02). Checkpoints store serialised pipeline execution state that must survive process termination for resume/recovery. Profile outputs store column statistics, histograms, quality metrics, and dataset fingerprints.

**Technical details:**
- Format: Apache Parquet 2.6+ with Zstd compression (compression level 3 — balance of speed and ratio).
- Rust implementation: `parquet` crate from the Apache Arrow ecosystem, with `arrow` for in-memory representation.
- Python implementation: `pyarrow.parquet` for writing and reading profile outputs.
- Storage location: `<workspace_root>/.alr/checkpoints/<run_id>/` for checkpoints; `<workspace_root>/.alr/profiles/<dataset_hash>/` for profiles.
- File naming convention: `checkpoint_<timestamp>_<sequence>.parquet` with an index file (`checkpoint_index.parquet`) for fast checkpoint discovery.
- Compression: Zstd at level 3 for general checkpoints; Snappy for latency-sensitive writes.
- Schema evolution: Parquet's schema merge capability allows adding columns to checkpoint schemas without breaking backward compatibility.

**Why not DuckDB:** DuckDB could query these Parquet files analytically, but the ALR has no requirement for ad-hoc analytical queries over checkpoint data. The Checkpoint Manager reads back checkpoints by key or timestamp — a file-level operation that Parquet handles directly. DuckDB's additional ~30 MB footprint and less mature Rust bindings do not justify the marginal benefit.

**Why not a custom binary format:** Parquet provides standardised compression, columnar layout, cross-language tooling, and ecosystem support (Arrow, Pandas, Polars) that a custom format would require years to match.

### Tier 3: Rust Native Structs + HashMap — In-Memory Runtime State

The State Repository (M22) holds all 26 runtime state categories in memory using Rust-native data structures. Ephemeral and session categories are never written to disk. Categories that support checkpointing provide a `snapshot()` method that serialises to Parquet via the Checkpoint Manager.

**Technical details:**
- Storage backend: `HashMap<StateCategory, Box<dyn Any + Send>>` with per-category typed accessors.
- Concurrency: `RwLock<HashMap<…>>` for categories that need interior mutability; `Arc<StateCategoryMap>` for shared ownership across threads.
- Snapshot interface: Each checkpointable category implements `trait Checkpointable { fn snapshot(&self) -> Result<ArrowRecordBatch>; fn restore(&mut self, batch: &ArrowRecordBatch) -> Result<()>; }`.
- Ephemeral categories: No snapshot trait; dropped on process exit.
- Session categories: Cleared on graceful shutdown; optionally snapshotted for crash recovery (if configured by user).
- Memory budget: Estimated at ~50–200 MB for a typical workspace with 26 categories populated.

**Why not a persistent cache (sled/LMDB) for runtime state:** Adding a persistent cache layer between the Rust structs and disk would double memory (one copy in application structs, one copy in the cache engine) and add serialisation overhead on every state read. The State Repository's hot path requires sub-microsecond reads — only direct memory access can guarantee this. Persistence is handled explicitly via the Checkpoint Manager.

---

## 5. Key Justification

The three-tier architecture is justified by the principle of **fitness for purpose**: each storage concern has a different set of requirements, and no single technology optimally serves all of them.

**SQLite** is chosen for metadata because the workload is transactional, query-heavy in a structured way (search goals, filter decisions, aggregate preferences), and benefits from single-file portability. SQLite's limitations — single-writer contention, lack of columnar storage, limited concurrency — do not apply to the metadata workload, which is low-frequency (tens of writes per second at peak) and does not require analytical queries.

**Parquet** is chosen for checkpoints and profiles because the workload involves large, columnar data structures (pipeline state tensors, profile histograms) that benefit from compression and column pruning. The Checkpoint Manager reads back entire checkpoints by key, not by SQL query — Parquet's row-group-level metadata provides sufficient filtering without a database engine. Cross-language readability (Rust and Python) is a first-class requirement.

**Rust native structs** are chosen for runtime state because the hot path demands sub-microsecond latency that no serialised storage engine can match. The State Repository's design explicitly separates state by persistence tier — only checkpointable categories ever touch disk, and they do so through a well-defined snapshot/restore interface.

The hybrid model also provides a clean **separation of concerns**: metadata is queryable via SQL, checkpoints are portable and compressed, runtime state is maximally performant. Each tier can be evolved, tested, and optimised independently.

---

## 6. Consequences

### 6.1 Positive Consequences

1. **No external dependencies.** All three tiers are embeddable or application-native. The ALR ships as a single binary plus Python support files — no database server, no network configuration.
2. **Single-file workspace portability.** The SQLite database file contains all metadata, preferences, and history. A user can copy `<workspace_root>/.alr/metadata.db` to transfer their workspace configuration to another machine.
3. **Cross-language data interchange.** Parquet files written by the Rust Checkpoint Manager can be read directly by the Python Dataset Profiler and vice versa. This enables a clean interface between M19 and KE-02.
4. **Incremental backup.** Because metadata and checkpoints are separate files, the Storage Monitor (HW-04) can implement tiered backup policies — frequent small backups of metadata.db, less frequent backups of checkpoint directories.
5. **Schema evolution without migration.** Parquet's schema evolution and SQLite's application-level migration both support forward compatibility. Old ALR versions can read checkpoint files written by newer versions (if schema additions are backward-compatible).
6. **Testability.** Each tier can be unit-tested in isolation. SQLite databases can be created in-memory (`:memory:`) for tests. Parquet files can be written to temporary directories. Rust structs are tested with standard `#[cfg(test)]` modules.

### 6.2 Negative Consequences / Trade-offs

1. **No single storage engine.** Developers must work with three different storage paradigms (SQL, columnar files, in-memory structs). This increases cognitive load and requires expertise in all three.
2. **No cross-tier transactions.** A transaction that spans SQLite metadata and Parquet checkpoint files is not atomic. If the ALR crashes after writing a Parquet checkpoint but before updating the SQLite checkpoint index, the index may be stale. Mitigation: write-ahead logging in the Checkpoint Manager — write the Parquet file first, then update the SQLite index; on startup, reconcile any orphan checkpoints.
3. **File management overhead.** Parquet files accumulate over time. The Checkpoint Manager must implement retention policies (e.g., keep last N checkpoints, delete checkpoints older than T days) to prevent unbounded disk usage.
4. **SQLite write contention.** Under high-frequency metadata writes (e.g., logging every decision in a tight loop), SQLite's single-writer limitation may become a bottleneck. Mitigation: batch decision log writes (buffer in memory, flush every 100ms or 100 entries) and use WAL mode for concurrent reads.
5. **No built-in encryption.** SQLite supports encryption via SEE (SQLite Encryption Extension) or third-party libraries (sqlcipher), but these are not included by default. If encryption is required, the ALR must layer it at the application level or adopt sqlcipher.
6. **Parquet write overhead for small checkpoints.** Writing a Parquet file has a fixed overhead (schema serialisation, row-group metadata) that is wasteful for very small checkpoints (< 1 MB). Mitigation: the Checkpoint Manager can coalesce small state updates into periodic batch checkpoints.

---

## 7. Migration Strategy

Since the ALR is a greenfield system, there is no legacy data to migrate. However, the following migration and upgrade strategy applies across ALR versions:

1. **SQLite schema migrations.** Each ALR version defines a `_schema_version` table in metadata.db. On startup, the Workspace Manager reads the current version, applies any pending migration scripts in order, and updates the version. Migrations are forward-only; rollback requires restoring a backup of metadata.db.
2. **Parquet checkpoint backward compatibility.** The Checkpoint Manager reads the schema from each Parquet file independently. If a checkpoint was written by an older ALR version with fewer columns, the reader uses default values for missing columns (Parquet's schema merge). If a checkpoint was written by a newer version with additional required columns, the older ALR can either ignore unknown columns or reject the checkpoint if critical fields are missing. The ALR checks the ALR version stored in the Parquet file metadata before attempting restore.
3. **Rollback plan.** Before applying an ALR update, the Workspace Manager creates a backup of `metadata.db` and the checkpoint index. If the user downgrades ALR, the newer metadata.db is incompatible with the older schema. The Workspace Manager detects this (schema version too high) and offers to restore the backup taken before the upgrade.
4. **Checkpoint retention after upgrade.** Checkpoints written by a newer ALR version may use a different pipeline schema. The Checkpoint Manager tags each checkpoint with the ALR version that wrote it. On restore, it verifies that the current ALR version can interpret the checkpoint schema. If not, it reports the incompatibility and recommends reverting to the compatible ALR version or using a workspace backup.

---

## 8. Rejected Alternatives Summary

| Alternative | Primary Reason for Rejection |
|---|---|
| DuckDB | Overweight for metadata tier; no query requirements that justify ~30 MB footprint over SQLite |
| PostgreSQL | Server-based; violates embeddable and offline requirements |
| Redis | Server-based; network-dependent; violates offline requirement |
| LMDB | No SQL capability; fixed-size memory map; no advantage over SQLite for ALR workload |
| sled | Less mature than SQLite; no SQL; cross-language access is harder |
| Custom binary (Bincode, etc.) | No query capability; schema evolution requires application-level management; no standard tooling |
| In-memory only (no persistence) | Impossible — workspace metadata and checkpoints must survive process restart |

---

## 9. Architecture Traceability

This TDR relates to the following ALR architectural components:

| Component | Module ID | Language | Storage Tier | Interface |
|---|---|---|---|---|
| State Repository | M22 | Rust | Tier 3 (in-memory structs + HashMap) | Direct memory access; snapshot trait |
| Checkpoint Manager | M19 | Rust | Tier 2 (Parquet files) | `CheckpointManager` struct with `save(CheckpointId, RecordBatch)` and `load(CheckpointId) -> RecordBatch` |
| Dataset Profiler | KE-02 | Python | Tier 2 (Parquet files) | PyArrow write/read; profile stored as Parquet dataset |
| Workspace Manager | UL-07 | Rust | Tier 1 (SQLite) | `rusqlite` connection; workspace-scoped database |
| Storage Monitor | HW-04 | Rust/Python | Tiers 1 & 2 (filesystem level) | Watches disk usage of `.alr/` directory; no direct storage engine access |
| User Preferences Subsystem | — | Rust | Tier 1 (SQLite) | Key-value table in metadata.db |
| Decision Log Subsystem | — | Rust | Tier 1 (SQLite) | Append-only table in metadata.db |

### Data Flow Summary

```
                     ┌──────────────────────────────────────────────┐
                     │          State Repository (M22)              │
                     │  HashMap<Category, Box<dyn Any + Send>>      │
                     │                                              │
                     │  Ephemeral │ Session │ Checkpointable        │
                     └────┬───────┴─────────┴──────────┬───────────┘
                          │                            │
                          │ (no persist)               │ snapshot() -> RecordBatch
                          ▼                            ▼
                   (dropped on exit)        ┌──────────────────────┐
                                            │ Checkpoint Manager   │
                                            │ (M19 — Rust)         │
                                            │                      │
                                            │ writes Parquet files │
                                            └─────────┬────────────┘
                                                      │
                                                      ▼
                                            ┌──────────────────────┐
                                            │  .alr/checkpoints/   │
                                            │  *.parquet files     │
                                            └─────────┬────────────┘
                                                      │
                                            (read by KE-02 via PyArrow)
                                                      │
                                                      ▼
                                            ┌──────────────────────┐
                                            │ Dataset Profiler     │
                                            │ (KE-02 — Python)     │
                                            │ writes profile       │
                                            │ Parquet files        │
                                            └──────────────────────┘

                     ┌──────────────────────────────────────────────┐
                     │         Workspace Manager (UL-07)            │
                     │                                              │
                     │  preferences │ goals │ decision_log          │
                     │  (key-value) │ (hierarchical) │ (append)     │
                     └──────────────────────┬───────────────────────┘
                                            │
                                            ▼
                     ┌──────────────────────────────────────────────┐
                     │         .alr/metadata.db (SQLite)            │
                     │  Single file, WAL mode, ACID transactions    │
                     └──────────────────────────────────────────────┘
```

---

## 10. References

1. SQLite Documentation — https://www.sqlite.org/docs.html
2. Apache Parquet Specification — https://parquet.apache.org/docs/
3. Apache Arrow Rust Crate — https://crates.io/crates/arrow
4. rusqlite Crate — https://crates.io/crates/rusqlite
5. TDR State Repository (M22) — `TDR-STATE-REPO-001.md`
6. TDR Checkpoint Manager (M19) — `TDR-CHECKPOINT-001.md`
7. ALR Module Specification — Module 22 (State Repository), Module 19 (Checkpoint Manager), Module KE-02 (Dataset Profiler), Module UL-07 (Workspace Manager), Module HW-04 (Storage Monitor)

---

*End of TDR-STORAGE-001*
