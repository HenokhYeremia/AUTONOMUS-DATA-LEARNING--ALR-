#!/usr/bin/env python3
"""Script to create all crate stubs for ALR Rust workspace."""

import os

# Define all 18 crates based on MODULE_INDEX.md (M01-M07, M15-M24) plus arrow-bridge
modules = [
    ('alr-capability-model', 'M01', 'Cross-layer capability estimation, level classification, evolution'),
    ('alr-cpu-monitor', 'M02', 'CPU utilization, frequency, thermal monitoring'),
    ('alr-memory-monitor', 'M03', 'RAM usage, swap, allocation rate monitoring'),
    ('alr-gpu-abstraction', 'M04', 'GPU availability, memory, capability abstraction'),
    ('alr-storage-monitor', 'M05', 'Storage capacity, IOPS, latency monitoring'),
    ('alr-io-scheduler', 'M06', 'I/O request queuing, prioritization, ordering'),
    ('alr-hardware-profiler', 'M07', 'Hardware discovery, benchmarking, baseline profiling'),
    ('alr-runtime-kernel', 'M15', 'OEDEO coordination, invariant enforcement'),
    ('alr-scheduler', 'M16', 'Step dispatch, task lifecycle, dependency resolution'),
    ('alr-execution-engine', 'M17', 'Step execution, EE state machine'),
    ('alr-memory-manager', 'M18', 'Memory allocation, pressure adaptation'),
    ('alr-checkpoint-manager', 'M19', 'Checkpoint lifecycle, consistency, restore'),
    ('alr-recovery-manager', 'M20', 'Failure classification, recovery strategy selection'),
    ('alr-visualization-manager', 'M21', 'Chart lifecycle, data transformation'),
    ('alr-state-repository', 'M22', 'State storage, versioning, read isolation'),
    ('alr-event-bus', 'M23', 'Event routing, delivery guarantees'),
    ('alr-runtime-workspace-manager', 'M24', 'Phase transitions, session coordination'),
    ('alr-arrow-bridge', 'ARROW', 'Arrow IPC Bridge — Cross-language data interchange schemas')
]

base_path = os.path.abspath(os.path.join('packages', 'rust-core', 'crates'))

# Create crates directory
os.makedirs(base_path, exist_ok=True)

for crate_name, id, desc in modules:
    crate_dir = os.path.join(base_path, crate_name, 'src')
    os.makedirs(crate_dir, exist_ok=True)
    
    # Create Cargo.toml
    if crate_name == 'alr-state-repository':
        cargo_content = f'''[package]
name = '{crate_name}'
version.workspace = true
edition.workspace = true
license.workspace = true
description = '{id}: {desc}'

[dependencies]
tokio.workspace = true
tracing.workspace = true
serde.workspace = true
thiserror.workspace = true
anyhow.workspace = true
arrow.workspace = true

[dev-dependencies]
proptest.workspace = true
criterion.workspace = true

[lints]
workspace = true

[[bench]]
name = 'benchmarks'
harness = false
'''
    elif crate_name == 'alr-arrow-bridge':
        cargo_content = f'''[package]
name = '{crate_name}'
version.workspace = true
edition.workspace = true
license.workspace = true
description = '{id}: {desc}'

[dependencies]
tokio.workspace = true
tracing.workspace = true
serde.workspace = true
thiserror.workspace = true
anyhow.workspace = true
arrow.workspace = true
zmq.workspace = true
rusqlite.workspace = true

[dev-dependencies]
proptest.workspace = true
criterion.workspace = true

[lints]
workspace = true

[[bench]]
name = 'benchmarks'
harness = false
'''
    else:
        cargo_content = f'''[package]
name = '{crate_name}'
version.workspace = true
edition.workspace = true
license.workspace = true
description = '{id}: {desc}'

[dependencies]
tokio.workspace = true
tracing.workspace = true
serde.workspace = true
thiserror.workspace = true
anyhow.workspace = true

[dev-dependencies]
proptest.workspace = true
criterion.workspace = true

[lints]
workspace = true

[[bench]]
name = 'benchmarks'
harness = false
'''
    
    with open(os.path.join(base_path, crate_name, 'Cargo.toml'), 'w') as f:
        f.write(cargo_content)
    
    # Create src/lib.rs with appropriate content
    if crate_name == 'alr-state-repository':
        lib_content = f'''//! {id}: {desc}
//!\n//! Central state store for all runtime state categories, providing append-only\n//! versioning, snapshot isolation for readers, and enforcement of the\n//! one-primary-writer rule.\n//!\n//! ## Contract References\n//! - SR-STO-001: State Write Atomicity\n//! - SR-STO-002: Snapshot-Isolated Reads\n//! - SR-STO-003: Version Monotonicity\n//! - SR-STO-004: Writer Ownership Enforcement\n//! - SR-STO-005: State Category Schema Validation\n//!\n//! ## Invariant References\n//! - INV-ST-001: Exactly One Active Execution State\n//! - INV-ST-002: One Primary Writer Per State Category\n//! - INV-ST-003: No Self-Read Within Same OEDEO Cycle\n//! - INV-ST-004: Monotonically Increasing State Versions\n//! - INV-ST-005: Atomic State Transitions\n//!\n//! ## Engineering Guidelines\n//! - Architecture Rule 2: No Module Writes to a State Category It Does Not Own\n//! - Rust Rules: No unsafe without approval, no unwrap in production\n\n#![deny(missing_docs)]\n#![deny(unreachable_pub)]\n#![forbid(unsafe_code)]\n\n/// The public API for interacting with the State Repository.\npub mod repository;\n/// Write Access Control Map for category ownership enforcement.\npub mod ownership;\n/// Snapshot types for point-in-time consistent reads.\npub mod snapshot;\n/// Versioned key type supporting monotonic version tracking.\npub mod version;\n/// Error types for all repository operations.\npub mod error;\n\nmod internal;\n\n// Re-exports for public API surface\npub use repository::StateRepository;\npub use snapshot::Snapshot;\npub use version::VersionedKey;
'''
    elif crate_name == 'alr-arrow-bridge':
        lib_content = f'''//! Arrow IPC Bridge — Cross-language data interchange schemas.
//!\n//! Defines the Arrow IPC message schemas used for Rust ↔ Python\n//! communication. These schemas are consumed by both the Rust runtime\n//! (via the `arrow` crate) and the Python Knowledge Engine\n//! (via `pyarrow`).\n//!\n//! ## Schemas Defined\n//! - `StateMutation`: State change payload for Rust→Python flow\n//! - `EventEnvelope`: Event notification envelope for cross-language events\n//! - `DatasetProfile`: Profiling result from Python→Rust flow\n//! - `RecommendationSet`: Recommendations from Python→Rust flow\n//! - `PipelinePlan`: Pipeline structure from Python→Rust flow\n//!\n//! ## TDR References\n//! - TDR-1 (Programming Languages): Multi-language communication\n//! - TDR-5 (Data Processing): Polas + PyArrow\n//! - TDR-8 (Communication): Arrow IPC + ZeroMQ\n//!\n//! ## Engineering Guidelines\n//! - Architecture Rule 3: No Cross-Language Direct Calls\n\n#![deny(missing_docs)]\n#![deny(unreachable_pub)]\n#![forbid(unsafe_code)]\n\n/// Arrow IPC Bridge — Cross-language data interchange schemas.\n///\n/// Defines the Arrow IPC message schemas used for Rust ↔ Python\n/// communication. These schemas are consumed by both the Rust runtime\n/// (via the `arrow` crate) and the Python Knowledge Engine\n/// (via `pyarrow`).\n///\n/// ## Schemas Defined\n- `StateMutation`: State change payload for Rust→Python flow\n- `EventEnvelope`: Event notification envelope for cross-language events\n- `DatasetProfile`: Profiling result from Python→Rust flow\n- `RecommendationSet`: Recommendations from Python→Rust flow\n- `PipelinePlan`: Pipeline structure from Python→Rust flow\n///\n/// ## TDR References\n/// - TDR-1 (Programming Languages): Multi-language communication\n/// - TDR-5 (Data Processing): Polas + PyArrow\n/// - TDR-8 (Communication): Arrow IPC + ZeroMQ\n///\n/// ## Engineering Guidelines\n/// - Architecture Rule 3: No Cross-Language Direct Calls\n'''
    else:
        lib_content = f'''//! {id}: {desc}
//!\n//! ## Contract References\n//! - C-SYS-001: Runtime System Contract\n//! - C-SYS-002: Module Integration Contract\n//! - C-SYS-003: Performance Contract\n//!\n//! ## Invariant References\n//! - INV-SYSTEM-001: System Consistency Invariant\n//! - INV-SYSTEM-002: Integration Integrity Invariant\n//! - INV-SYSTEM-003: Performance Invariant\n//! ## Engineering Guidelines\n//! - Architecture Rule 2: No Module Writes to a State Category It Does Not Own\n//! - Rust Rules: No unsafe without approval, no unwrap in production\n\n#![deny(missing_docs)]\n#![deny(unreachable_pub)]\n#![forbid(unsafe_code)]\n\n/// The public API for Runtime operations.\npub mod api;\n/// Core implementation module.\npub mod core;\n/// Error types for all runtime operations.\npub mod error;\n\nmod internal;\n\n// Re-exports for public API surface\npub use api::RuntimeAPI;\npub use core::RuntimeImpl;\n'''
    
    with open(os.path.join(base_path, crate_name, 'src', 'lib.rs'), 'w') as f:
        f.write(lib_content)

print(f"Created {len(modules)} crate stubs successfully!")
print(f"Crate path: {base_path}")
print(f"Created crates:")
for crate_name, _, _ in modules:
    print(f"  - {crate_name}")
