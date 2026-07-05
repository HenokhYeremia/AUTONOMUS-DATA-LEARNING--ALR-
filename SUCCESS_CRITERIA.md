# SUCCESS_CRITERIA.md — Autonomous Learning Runtime (ALR) Proof of Architecture

> **Document Status**: FROZEN — PoA validation phase  
> **Architecture Baseline**: SAS v1.0, System Blueprint, Runtime Blueprint, MDS, TDRs, EEP (all locked)  
> **Phase Scope**: Proof of Architecture — validates architecture decisions, does NOT change them  
> **Date**: 2026-07-05

---

## Table of Contents

1. [Purpose and Scope](#purpose-and-scope)
2. [Architecture Context (Frozen Baseline)](#architecture-context-frozen-baseline)
3. [E1: Rust ↔ Python IPC](#e1-rust--python-ipc-high-risk)
4. [E2: State Repository](#e2-state-repository-high-risk)
5. [E3: Scheduler](#e3-scheduler-high-risk)
6. [E4: Checkpoint System](#e4-checkpoint-system-medium-risk)
7. [E5: Living Visualization](#e5-living-visualization-medium-risk)
8. [E6: Capability Model](#e6-capability-model-medium-risk)
9. [E7: Memory Manager](#e7-memory-manager-medium-risk)
10. [E8: Cross-language Event Flow](#e8-cross-language-event-flow-high-risk)
11. [E9: Plugin System](#e9-plugin-system-medium-risk)
12. [E10: Offline First](#e10-offline-first-medium-risk)
13. [Overall PoA Success Criteria](#overall-poa-success-criteria)
14. [Verdict Recording Protocol](#verdict-recording-protocol)

---

## Purpose and Scope

This document defines **EXACTLY** what constitutes success for each of the 10 Proof of Architecture (PoA) experiments for the Autonomous Learning Runtime (ALR). Every criterion is quantifiable, measurable, and unambiguous. No subjective judgments are permitted in verdict determination. The criteria herein serve as the single source of truth for PASS/CONDITIONAL/FAIL determinations.

**Scope**: All 10 experiments (E1–E10) across the three language domains (Rust runtime, Python Knowledge, TypeScript/Tauri user interface) and the cross-cutting concerns (event bus, state repository, checkpointing, visualization, capability model, memory management, plugin system, offline first).

**Out of Scope**: Performance tuning beyond stated thresholds, architectural changes, documentation generation, production deployment configuration.

---

## Architecture Context (Frozen Baseline)

All experiments operate within these frozen constraints:

| Dimension | Specification |
|-----------|---------------|
| **Languages** | Rust (Runtime + Hardware Abstraction), Python (Knowledge Engine), TypeScript (User Interface / Tauri) |
| **Communication Model** | State Repository + Event Bus + Observation — NO direct function calls across language boundaries |
| **Runtime Governance** | OEDEO loop (Observe → Evaluate → Decide → Execute → Observe) governs all runtime actions |
| **Invariants** | 40 runtime invariants enforced |
| **Formal Contracts** | 35 formal contracts between components |
| **Hardware Target** | 2–4 GB RAM, CPU-only (no GPU dependency), offline-first |
| **Network Model** | Offline-first with eventual sync; no hard network dependency for core operations |
| **Document Status** | ALL architecture documents frozen; PoA validates, does NOT change |

---

## E1: Rust ↔ Python IPC (HIGH risk)

**Validation Goal**: Demonstrate that inter-process communication between the Rust runtime and Python Knowledge Engine meets latency, throughput, zero-copy, and crash recovery requirements for production operation.

### Primary Success Criteria (MUST ALL PASS for overall PASS)

| # | Criterion | Threshold | Measurement Method | Risk if Failed |
|---|-----------|-----------|-------------------|----------------|
| 1 | IPC latency (p99 round-trip, 10-byte message) | ≤ 1 ms localhost | Timestamp before send in Rust, after receive in Python, round-trip back; collect 10,000 samples, compute p99 | Direct function call replacement fails latency SLA; OEDEO loop overhead unacceptable |
| 2 | Throughput with Arrow data frames (1M rows, 10 columns float64) | ≥ 100 MB/s | Measure bytes transferred (payload only) divided by wall-clock time for 10 consecutive transfers; average reported | Large dataset transfer becomes bottleneck; knowledge operations on bulk data stall pipeline |
| 3 | Memory overhead (buffer pool) | ≤ 10 MB per direction | Measure `RSS` delta of Rust and Python processes before and after IPC subsystem init; report peak buffer pool allocation per direction | Memory budget (2–4 GB total) consumed by IPC infrastructure, starving knowledge and visualization components |
| 4 | Zero-copy: Arrow IPC payload read by Python without copy | ≥ 90% of transfers verify memory address sharing | Rust allocates Arrow buffer, shares memory address via IPC; Python reads same address, verifies no `memcpy` occurred via buffer ID or shared memory handle | CPU overhead from repeated copying reduces effective throughput below threshold; latency spikes under load |
| 5 | Crash recovery: Python process crash → Rust detects within 500ms → Rust restarts consumer → pipeline resumes without data loss | Detection ≤ 500 ms, restart ≤ 2 s, data loss = 0% | Kill Python PID; measure time from kill to Rust detection (via heartbeat); measure time from detection to consumer restart; verify sequence numbers continuous with no gaps | Single process failure takes down entire pipeline; ALR cannot meet availability requirements |

### Secondary Criteria (informative, non-blocking)

| # | Criterion | Threshold | Measurement Method |
|---|-----------|-----------|-------------------|
| 1 | Build time for Rust IPC crate | ≤ 60 s | `cargo build --release` measured with `Measure-Command` on cold build |
| 2 | Python IPC module import time | ≤ 2 s | `python -c "import time; t0=time.time(); import alr_ipc; print(time.time()-t0)"` |
| 3 | Wire format overhead | ≤ 5% of payload size | Compare serialized message size vs. in-memory payload size over 1000 varied messages |

### Edge Case Criteria

| # | Scenario | Expected Behavior | Validation Method |
|---|----------|-------------------|-------------------|
| 1 | Sending empty data frame | Receiver gets valid empty frame with shape (0, 10) and no error | Send empty Arrow table; verify received table has 0 rows, schema intact |
| 2 | Sending maximal row count (2^31 − 1 rows) | Graceful handling OR documented size limit with clear error | Attempt transfer; if fails, error message must contain max supported size and reference documentation |
| 3 | Simultaneous send and receive on same socket | No deadlock; both operations complete within 2× normal latency | Two threads: one continuously sends, one receives; verify no hang after 30 s |

### Failure Mode Criteria

| # | Failure Injected | Expected System Response | Validation Method |
|---|------------------|-------------------------|-------------------|
| 1 | Kill Python process mid-transfer (SIGKILL) | Rust detects connection loss within 500 ms, enters recovery state, restarts consumer | Monitor Rust logs for "connection lost" event, verify detection timestamp |
| 2 | Kill Rust process mid-transfer | Python detects connection loss, enters wait-reconnect loop with exponential backoff (max interval 5 s) | Python logs show "connection lost" + reconnect attempts; no unhandled exception |
| 3 | Network partition (simulated localhost loopback down) | Timeout ≤ 5 s, clean error propagated to caller, no undefined behavior | Block IPC port via firewall rule; verify error returned within 5 s, no crash |

### Verdict Logic

- **PASS**: All 5 primary criteria pass + no unmitigated critical failures  
- **CONDITIONAL**: All 5 primary pass but with documented caveats (conditions documented, mitigation plan exists)  
- **FAIL**: Any primary criterion fails

---

## E2: State Repository (HIGH risk)

**Validation Goal**: Confirm that the central State Repository provides single-digit-microsecond read/write latency, strict version monotonicity, snapshot isolation, and safe concurrent access.

### Primary Success Criteria (MUST ALL PASS for overall PASS)

| # | Criterion | Threshold | Measurement Method | Risk if Failed |
|---|-----------|-----------|-------------------|----------------|
| 1 | Read latency (single category, 64-byte key) | p50 ≤ 1 µs, p99 ≤ 5 µs | `std::time::Instant` before/after 100,000 random reads; compute percentiles | OEDEO observe phase becomes bottleneck; 40 invariants each reading state creates unacceptable cumulative latency |
| 2 | Write latency (atomic update, single field) | p50 ≤ 10 µs, p99 ≤ 50 µs | `std::time::Instant` before/after 100,000 atomic writes; compute percentiles | State mutation too slow for real-time OEDEO decisions; pipeline cannot maintain 30 fps equivalent decision rate |
| 3 | Concurrent reads: 100 readers → no starvation, all complete within 2× single-reader latency | 100 readers, max completion time ≤ 2× p99 of single-reader | Spawn 100 tokio tasks reading same category simultaneously; measure completion time of slowest reader | Reader contention blocks OEDEO loop; multiple subsystems observing state cannot operate concurrently |
| 4 | Version monotonicity: each write produces version V+n, no gaps, no duplicates | 100,000 sequential writes produce 100,000 unique, monotonically increasing versions | Record version after each write; verify sequence is strictly increasing with no gaps | Snapshot isolation relies on version ordering; non-monotonic versions corrupt checkpoint consistency |
| 5 | Snapshot isolation: reader at version V sees consistent view even while writer mutates V+1 | Reader at V sees state frozen as of V, not partial mutations of V+1 | Thread A writes keys 1–1000; Thread B reads snapshot at version after key 500; verify B sees only keys 1–500, not 501–1000 | Checkpoint and OEDEO evaluate phase cannot operate consistently; phantom reads corrupt knowledge state |
| 6 | Memory per category (empty state) overhead | ≤ 256 bytes | Create category with zero entries; measure `allocated` - `deallocated` for the category handle | Too many categories (thousands) exhaust memory budget; each invariant may need its own category |

### Secondary Criteria (informative, non-blocking)

| # | Criterion | Threshold | Measurement Method |
|---|-----------|-----------|-------------------|
| 1 | 1M sequential writes → no memory leak | Heap stable ±1% over duration | Measure process heap before and after 1M writes; delta must be attributable to stored data, not leaked metadata |
| 2 | Snapshot creation | ≤ 100 µs per 1000 entries | Create snapshot of category with 1000 entries 100 times; report average duration |

### Edge Case Criteria

| # | Scenario | Expected Behavior | Validation Method |
|---|----------|-------------------|-------------------|
| 1 | Read non-existent key | Returns `None`, no panic, no error logged | Read key "nonexistent" from valid category; verify `Option::None` returned |
| 2 | Write to non-existent category (schema violation) | Rejected, error returned with category name | Attempt write to category "unknown"; verify `Err` result with descriptive message |
| 3 | Concurrent writes to same key | Last-write-wins, version incremented exactly once per write | 10 threads write same key simultaneously; verify final value = last writer's value, version = total writes |

### Failure Mode Criteria

| # | Failure Injected | Expected System Response | Validation Method |
|---|------------------|-------------------------|-------------------|
| 1 | OOM during write (simulate by exhausting memory budget) | Partial write detected, state rollback to last consistent version, error returned | Inject memory allocator that fails after N bytes; verify previous value still readable, error returned |
| 2 | Corrupt snapshot on load | Detection on load, fall back to last valid snapshot, corruption logged | Manually corrupt byte in snapshot file; verify system detects checksum mismatch, loads prior valid version |

### Verdict Logic

- **PASS**: All 6 primary criteria pass + no unmitigated critical failures  
- **CONDITIONAL**: All 6 primary pass but with documented caveats  
- **FAIL**: Any primary criterion fails

---

## E3: Scheduler (HIGH risk)

**Validation Goal**: Prove that the OEDEO-compliant scheduler enforces priority ordering, supports pause/resume/cancel lifecycle, guarantees fairness, and produces deterministic dispatch order.

### Primary Success Criteria (MUST ALL PASS for overall PASS)

| # | Criterion | Threshold | Measurement Method | Risk if Failed |
|---|-----------|-----------|-------------------|----------------|
| 1 | Priority scheduling: higher-priority step always dispatched before lower priority | 100 steps, 5 priority levels, mixed queue; no inversion detected | Enqueue 100 steps with randomized priorities; record dispatch order; verify dispatch order is non-decreasing by priority | Critical OEDEO steps starved by low-priority background tasks; system cannot meet real-time obligations |
| 2 | Pause: active step completes/pauses within 100 ms of pause signal | ≤ 100 ms from signal to step state change to `Paused` | Send pause signal to running step; measure time until step state reflects `Paused` in State Repository | Cannot halt execution for higher-priority interrupt; OEDEO loop cannot preempt |
| 3 | Resume: paused step resumes from exact saved state within 50 ms | ≤ 50 ms from resume signal to first instruction after saved state | Pause step at known state (processed N items); resume; verify step continues from item N+1, not from beginning | Restarting from beginning wastes computation; incremental learning becomes prohibitively expensive |
| 4 | Cancel: cancelled step releases all resources within 200 ms | ≤ 200 ms from cancel to resource deallocation (memory, file handles) | Cancel step holding 100 MB of scratch memory; measure RSS decrease to baseline | Resource leak after cancellation degrades system over time; memory manager cannot reclaim |
| 5 | Fairness: no step starved > 2× average wait time across 1000 dispatches | Max wait time ≤ 2× mean wait time for any step | 10 steps, 100 dispatches each; record dispatch-to-start interval for each step; verify fairness bound | Persistent starvation makes system unpredictable; certain knowledge tasks may never execute |
| 6 | Determinism: same input sequence + same seed → identical dispatch order across 10 runs | Dispatch order identical across all 10 runs | Run scheduler 10 times with identical seed and step sequence; record and compare dispatch order arrays | Non-deterministic scheduling makes debugging impossible; checkpoint replay produces different results |

### Secondary Criteria (informative, non-blocking)

| # | Criterion | Threshold | Measurement Method |
|---|-----------|-----------|-------------------|
| 1 | Schedule 1000 steps → total scheduling overhead | < 50 ms total CPU time for scheduling decisions | Measure CPU time consumed by scheduler logic (not step execution) for 1000 step dispatches |
| 2 | Priority inversion detection | No lower-priority step runs while higher-priority waits (detect via trace) | Instrument scheduler trace points; verify at every dispatch decision that no higher-priority step is runnable |

### Edge Case Criteria

| # | Scenario | Expected Behavior | Validation Method |
|---|----------|-------------------|-------------------|
| 1 | Cancel already-completed step | No-op, no error, no state change | Cancel step after completion; verify no panic, state unchanged |
| 2 | Pause already-paused step | Idempotent, no error, state remains `Paused` | Pause paused step; verify state stays `Paused`, no error returned |
| 3 | 1000 steps at same priority | Strict FIFO within priority level; dispatch order matches enqueue order | Enqueue 1000 same-priority steps; verify dispatch order = enqueue order |

### Failure Mode Criteria

| # | Failure Injected | Expected System Response | Validation Method |
|---|------------------|-------------------------|-------------------|
| 1 | Crash during state save on pause | Scheduler detects incomplete state save, marks step as `Failed`, error logged with save progress | Interrupt pause mid-save; verify step marked `Failed`, no dangling state |
| 2 | Dependency cycle detection | Cycle reported via event bus, scheduler deadlock prevented, cycle details logged | Register steps A→B→C→A dependency chain; verify scheduler rejects chain, error describes cycle |

### Verdict Logic

- **PASS**: All 6 primary criteria pass + no unmitigated critical failures  
- **CONDITIONAL**: All 6 primary pass but with documented caveats  
- **FAIL**: Any primary criterion fails

---

## E4: Checkpoint System (MEDIUM risk)

**Validation Goal**: Validate that the checkpoint subsystem can persist and restore 1 GB state within 5 seconds, supports incremental checkpoints, maintains atomicity under failure, and guarantees integrity via checksums.

### Primary Success Criteria (MUST ALL PASS for overall PASS)

| # | Criterion | Threshold | Measurement Method | Risk if Failed |
|---|-----------|-----------|-------------------|----------------|
| 1 | Full checkpoint write (1M key-value pairs, ~1 GB total) | ≤ 5 s wall-clock time | Create state with 1M entries, avg 1 KB value; trigger full checkpoint; measure wall time | Cannot persist large learned models within acceptable window; system loses progress on crash |
| 2 | Incremental checkpoint (10% diff from full) | ≤ 500 ms | Modify 100K of 1M entries; trigger incremental checkpoint; measure wall time | Incremental too expensive to run frequently; system either wastes I/O or loses fine-grained progress |
| 3 | Full restore from checkpoint | ≥ 95% of original state reconstructed | Restore from checkpoint; compare all key-value pairs; verify ≥ 95% match (5% tolerance for non-essential metadata) | Restored state diverges from pre-crash state; learning progress partially lost |
| 4 | Atomicity: crash during checkpoint write | Either complete checkpoint or no checkpoint (no partial) | Trigger checkpoint; kill process at random point during write; on restart, checkpoint is either fully present or absent; no partial files | Partial checkpoint restored as if complete → silent data corruption, undetectable during operation |
| 5 | Integrity: checksum verification on restore | Any single-bit corruption detected | Manually flip one bit in checkpoint file; verify restore fails with checksum mismatch error | Undetected storage corruption propagates through restore; system operates on corrupted state |

### Secondary Criteria (informative, non-blocking)

| # | Criterion | Threshold | Measurement Method |
|---|-----------|-----------|-------------------|
| 1 | Incremental checkpoint size | ≤ 15% of full checkpoint size for 10% change | Compare incremental file size to full checkpoint file size for 10% diff |
| 2 | Checkpoint directory cleanup | Max 5 full + 20 incremental kept; oldest evicted on threshold | Create 10 full + 30 incremental; verify directory contains ≤ 5 full + ≤ 20 incremental |
| 3 | Compaction: N incremental → 1 full | Configurable threshold (default N=20); compaction triggers automatically | Set N=5; create 5 incrementals; verify 6th triggers compaction, result is 1 full checkpoint |

### Edge Case Criteria

| # | Scenario | Expected Behavior | Validation Method |
|---|----------|-------------------|-------------------|
| 1 | Checkpoint with zero state (empty repository) | Valid empty checkpoint created, no error | Trigger checkpoint on empty state; verify file exists with valid header and zero entries |
| 2 | Checkpoint during active execution | Consistent frozen state captured; no in-flight mutations included | Mutate state while checkpoint in progress; verify checkpoint reflects consistent version, not partial mutations |
| 3 | Restore from checkpoint with incompatible schema | Version check triggers rejection with descriptive error | Create checkpoint with schema v1; upgrade to schema v2; attempt restore; verify rejection with schema version mismatch message |

### Failure Mode Criteria

| # | Failure Injected | Expected System Response | Validation Method |
|---|------------------|-------------------------|-------------------|
| 1 | Disk full during checkpoint write (simulate via quota / small temp FS) | Partial write discarded, error returned, no data corruption, previous checkpoint preserved | Fill disk to capacity; trigger checkpoint; verify error returned, previous checkpoint intact |
| 2 | Corrupt checkpoint file (bit flip in storage) | Checksum mismatch detected automatically; fallback to previous valid checkpoint; corruption logged | Corrupt one byte of latest checkpoint; attempt restore; verify previous checkpoint loaded, corruption event logged |

### Verdict Logic

- **PASS**: All 5 primary criteria pass + no unmitigated critical failures  
- **CONDITIONAL**: All 5 primary pass but with documented caveats  
- **FAIL**: Any primary criterion fails

---

## E5: Living Visualization (MEDIUM risk)

**Validation Goal**: Confirm that the Tauri-based living visualization delivers 30+ fps rendering, does not block the UI thread, handles 10K-point datasets, maintains animation stability, and bounds memory growth.

### Primary Success Criteria (MUST ALL PASS for overall PASS)

| # | Criterion | Threshold | Measurement Method | Risk if Failed |
|---|-----------|-----------|-------------------|----------------|
| 1 | Frame rate during steady-state chart updates (100 ms update interval) | ≥ 30 fps over 60 s | Use `requestAnimationFrame` timestamp logging; record frame count over 60 s of continuous 100 ms updates | Visualization appears sluggish; user cannot monitor learning progress in real time |
| 2 | UI thread not blocked: browser main thread idle | ≥ 80% of frame budget (16 ms frame = ≤ 3.2 ms JS work per frame) | Use Performance API (`performance.now()` before/after JS work); sample 1000 frames | UI becomes unresponsive; user interactions (scroll, zoom) delayed or dropped |
| 3 | 10,000 data point scatter plot render | Initial render ≤ 200 ms; delta updates ≤ 50 ms | `performance.mark()` around render calls; average over 10 renders | Large datasets unusable; user cannot visualize full knowledge graph |
| 4 | Animation stability: no visual jitter | ≤ 2 px displacement over 60 frames at 30 fps | Record canvas pixel positions of target element over 60 frames; compute max displacement from mean trajectory | Jittering visualization erodes user trust; perceived instability of learning process |
| 5 | Memory: heap delta over 5 min | ≤ 10 MB growth | `performance.measureUserAgentSpecificMemory()` (or `performance.memory`) before and after 5 min of continuous updates; report delta | Unbounded memory growth causes tab crash within hours; long-running visualization impossible |

### Secondary Criteria (informative, non-blocking)

| # | Criterion | Threshold | Measurement Method |
|---|-----------|-----------|-------------------|
| 1 | First meaningful paint | ≤ 500 ms | `performance.timing.domContentLoadedEventEnd` - `navigationStart` (or PerformanceObserver for FP/FMP) |
| 2 | Time to interactive | ≤ 2 s | Lighthouse TTI metric or equivalent instrumentation |
| 3 | Chart type switch (bar → scatter → line) | ≤ 100 ms transition | Measure time from user click to fully rendered new chart type, averaged over 10 switches |

### Edge Case Criteria

| # | Scenario | Expected Behavior | Validation Method |
|---|----------|-------------------|-------------------|
| 1 | Update with zero data points | Chart clears gracefully, no error, empty axes rendered | Push empty dataset; verify canvas/div cleared, no console errors |
| 2 | Update with NaN/Infinity values | NaN/Infinity filtered or explicitly handled; no visual crash, no console errors | Push dataset containing NaN and Infinity; verify chart renders valid subset, NaN count logged |
| 3 | 100 ms update while tab backgrounded | Chrome throttles to 1 fps; no crash or error on re-focus | Switch tab for 30 s; verify on return that visualization resumes correctly, no error state |

### Failure Mode Criteria

| # | Failure Injected | Expected System Response | Validation Method |
|---|------------------|-------------------------|-------------------|
| 1 | OOM from memory leak (simulated by leaking 100 MB) | Browser tab crash detected; workspace saved on unload via `beforeunload` event | Inject memory leak; verify `beforeunload` fires and saves workspace state |
| 2 | Canvas resize during animation | Smooth resize, no flash, no visual artifacts | Rapidly resize browser window during active animation; verify canvas redraws without flicker |

### Verdict Logic

- **PASS**: All 5 primary criteria pass + no unmitigated critical failures  
- **CONDITIONAL**: All 5 primary pass but with documented caveats  
- **FAIL**: Any primary criterion fails

---

## E6: Capability Model (MEDIUM risk)

**Validation Goal**: Demonstrate that the capability model accurately detects CPU, RAM, and GPU specifications (including absence of GPU), produces consistent classifications, and responds to hardware changes within 1 second.

### Primary Success Criteria (MUST ALL PASS for overall PASS)

| # | Criterion | Threshold | Measurement Method | Risk if Failed |
|---|-----------|-----------|-------------------|----------------|
| 1 | CPU detection accuracy | Model name, core count, frequency, cache sizes ≥ 99% match with OS-reported values | Compare Rust/Python sysinfo output against `wmic cpu get name,numberofcores,maxclockspeed,l2cachesize,l3cachesize` (Windows); compute match rate across 10 runs | Incorrect CPU detection leads to wrong capability level; scheduler makes bad capacity decisions |
| 2 | RAM detection accuracy | Total and available RAM within 5% of OS-reported values | Compare against `wmic OS get TotalVisibleMemorySize,FreePhysicalMemory`; report max % deviation | Under-estimate wastes capacity; over-estimate causes OOM risk |
| 3 | GPU detection — "no GPU" environment | Correctly identifies "no dedicated GPU available", no error condition | Run on target hardware (CPU-only); verify detection returns `None` or `GpuAbsent` status, no panic, no false positive | System may try to offload work to non-existent GPU, causing errors or hangs |
| 4 | Classification consistency | Same hardware → same capability level across 10 consecutive runs | Run capability detection 10 times without rebooting; verify level string identical across all runs | Flickering capability level causes constant reconfiguration; scheduler cannot rely on stable capacity |
| 5 | Level transition on hardware change | RAM reduced from 4 GB to 2 GB → level drops within 1 s | Simulate hardware change by reducing available RAM (via memory pressure tool or config override); measure time from change to new level published to State Repository | System does not adapt to resource changes; operates at wrong capacity after configuration change |

### Secondary Criteria (informative, non-blocking)

| # | Criterion | Threshold | Measurement Method |
|---|-----------|-----------|-------------------|
| 1 | Detection time | ≤ 100 ms total for CPU + RAM + GPU detection | `std::time::Instant` before and after `CapabilityDetector::detect()`; average over 10 runs |
| 2 | No external command execution | Zero external process spawns during detection | Use Process Monitor (Procmon) or equivalent to verify no `cmd.exe`, `powershell.exe`, `wmic.exe` etc. spawned during detection |

### Edge Case Criteria

| # | Scenario | Expected Behavior | Validation Method |
|---|----------|-------------------|-------------------|
| 1 | Unknown CPU model | Classified as minimum baseline; warning logged with unrecognized model string | Run on CPU with model not in known database; verify level = minimum, warning contains model string |
| 2 | RAM pressure during detection | Detection completes but with degraded accuracy warning; measurement uncertainty noted in output | Run detection while memory pressure tool consumes 90% RAM; verify detection returns results with `accuracy_degraded: true` flag |
| 3 | GPU partially available (iGPU only) | Classified as "no dedicated GPU"; integrated GPU listed in metadata, capability level unaffected | Run on system with Intel HD Graphics / AMD integrated only; verify level = CPU-only, iGPU noted in metadata |

### Failure Mode Criteria

| # | Failure Injected | Expected System Response | Validation Method |
|---|------------------|-------------------------|-------------------|
| 1 | Unreadable CPU info (permission error simulated) | Graceful fallback with configurable defaults (e.g., 2 cores, 2 GHz); fallback event logged | Set restrictive ACL on `/proc/cpuinfo` or equivalent; verify fallback values used, warning logged |
| 2 | OS version mismatch / unsupported platform | Detection reads partial data; capability level conservatively lowered by one level; unsupported platform warning | Run on an unsupported OS version; verify conservative level assigned, warning logged |

### Verdict Logic

- **PASS**: All 5 primary criteria pass + no unmitigated critical failures  
- **CONDITIONAL**: All 5 primary pass but with documented caveats  
- **FAIL**: Any primary criterion fails

---

## E7: Memory Manager (MEDIUM risk)

**Validation Goal**: Verify that the memory manager accurately detects pressure (within 10% of OS measurement), triggers adaptive degradation at 85% usage, recovers when pressure drops below 60%, implements correct LRU eviction, and protects high-priority items.

### Primary Success Criteria (MUST ALL PASS for overall PASS)

| # | Criterion | Threshold | Measurement Method | Risk if Failed |
|---|-----------|-----------|-------------------|----------------|
| 1 | Memory pressure detection accuracy | Within 10% of actual memory pressure (OS-reported) across 10 pressure levels | Compare memory manager pressure estimate vs. OS `GlobalMemoryStatusEx` (Windows) at 10 different allocation levels; report max absolute deviation | False low pressure → OOM; false high pressure → unnecessary degradation, wasted capacity |
| 2 | Degradation trigger at 85% usage | At 85% memory usage → adaptive degradation activates, reduces cache budget for non-critical subsystems | Allocate memory until manager reports 85% usage; verify degradation flag set, non-critical cache budget reduced by ≥ 20% | System runs out of memory without activating back-pressure; OOM crash |
| 3 | Degradation recovery when pressure < 60% | Pressure drops below 60% → recovery completes within 1 s, full capability restored | Release memory to bring pressure to 50%; measure time from release to degradation flag cleared and cache budget restored | System stays degraded after pressure subsides; permanently reduced performance |
| 4 | LRU eviction policy | Oldest accessed items evicted first (verified with access pattern trace) | Insert 100 items; access items 1–50, then items 51–100; trigger eviction of 10 items; verify items 1–10 evicted (oldest accessed) | Wrong eviction order degrades cache hit ratio for active working set; critical items evicted prematurely |
| 5 | Cache hit ratio under high pressure (> 70%) | Critical items (marked "high priority") evicted at ≤ 10% rate | Create 100 items, 20 marked high priority; apply memory pressure > 70%; trigger 50 evictions; verify ≤ 5 high-priority items evicted | Learning fails because critical knowledge evicted under pressure; system loses essential state first |

### Secondary Criteria (informative, non-blocking)

| # | Criterion | Threshold | Measurement Method |
|---|-----------|-----------|-------------------|
| 1 | Overhead of memory tracking | ≤ 1% of total CPU | Measure total CPU time with and without memory manager active; compute overhead percentage |
| 2 | No false positives: pressure < 50% | Zero degradation actions triggered when pressure < 50% | Keep pressure at 40% for 60 s; verify degradation never activates, no eviction events logged |

### Edge Case Criteria

| # | Scenario | Expected Behavior | Validation Method |
|---|----------|-------------------|-------------------|
| 1 | Sudden 0→100% pressure spike | Degradation activates within 200 ms of crossing 85% threshold | Allocate memory instantly to saturate; measure time from allocation to degradation flag set |
| 2 | Rapid pressure oscillation (50%↔90% every 100 ms) | No oscillation thrashing; stable degradation level with hysteresis (activation at 85%, deactivation at 60%) | Cycle pressure for 10 s; verify degradation flag does not toggle more than once per 2 s period |
| 3 | All items marked "high priority" | Eviction degrades to random selection, warning logged | Mark all 100 items as high priority; trigger eviction; verify 10 items evicted, warning about "all high priority" logged |

### Failure Mode Criteria

| # | Failure Injected | Expected System Response | Validation Method |
|---|------------------|-------------------------|-------------------|
| 1 | OOM prevention test: allocate until pressure = 100% | System NEVER enters OOM state (kill by OS); allocation fails gracefully with error, oldest items evicted first | Loop allocating memory until allocation fails; verify process still alive, no OOM kill, manager returns "allocation denied" |
| 2 | Degradation on already-degraded system | No-op, no further reduction, current degradation level maintained | Set system to degraded state; call `degrade()` again; verify no change in cache budgets or eviction rate |

### Verdict Logic

- **PASS**: All 5 primary criteria pass + no unmitigated critical failures  
- **CONDITIONAL**: All 5 primary pass but with documented caveats  
- **FAIL**: Any primary criterion fails

---

## E8: Cross-language Event Flow (HIGH risk)

**Validation Goal**: Validate that the full end-to-end event path (Rust → Python → Rust → TypeScript) completes within 50 ms p95, preserves ordering, isolates failures, and recovers automatically from process crashes.

### Primary Success Criteria (MUST ALL PASS for overall PASS)

| # | Criterion | Threshold | Measurement Method | Risk if Failed |
|---|-----------|-----------|-------------------|----------------|
| 1 | End-to-end latency: Rust event → Python → Rust State Repository → TypeScript | ≤ 50 ms p95 over 1000 events | Instrument each hop with monotonic timestamp; compute total from event bus publish in Rust to `addEventListener` fire in TypeScript | OEDEO loop too slow for real-time feedback; user sees stale state |
| 2 | Per-hop latency | Rust→Python ≤ 1 ms, Python→Rust ≤ 1 ms, Rust→TypeScript ≤ 20 ms (Tauri bridge) | Timestamps at each boundary; p95 over 1000 events per hop | Asymmetric bottlenecks hard to diagnose; one slow hop dominates budget |
| 3 | Ordering: 1000 events at 10 ms intervals | Received in identical order at TypeScript sink (no reordering) | Send 1000 events with sequence numbers; compare send order vs. receive order at TypeScript sink | Reordering breaks causal dependencies in OEDEO; learning conclusions drawn from out-of-order observations |
| 4 | Failure isolation: Python crash during event flow | Rust runtime and TypeScript UI continue operating; events in flight may be lost but no cascade failure | Kill Python process while events in flight; verify Rust and TypeScript remain responsive, no crash, no hang | Single-service failure cascades to entire system; ALR cannot meet availability requirements |
| 5 | Reconnection: crashed Python restarts within 2 s | Event flow resumes within 2 s; no manual intervention required | Kill Python process; restart Python; measure time from restart to first successful event delivery to TypeScript | System requires operator intervention for common failures; not autonomous |

### Secondary Criteria (informative, non-blocking)

| # | Criterion | Threshold | Measurement Method |
|---|-----------|-----------|-------------------|
| 1 | Throughput: sustained 1000 events/s | Event loss ≤ 1% over 60 s at 1000 events/s | Send 60,000 events over 60 s; count received at TypeScript sink; compute loss rate |
| 2 | Schema evolution (add field to event) | Receiver gracefully handles with default value for unknown field | Producer adds field `new_field: i32`; consumer without schema update processes event using default(0) for `new_field` |

### Edge Case Criteria

| # | Scenario | Expected Behavior | Validation Method |
|---|----------|-------------------|-------------------|
| 1 | 0-length event payload | Valid event delivered; no deserialization error | Send event with empty payload; verify received event with empty body, no error logged |
| 2 | Max-size event (1 MB payload) | Delivered within 2× normal p95 latency | Send 1 MB payload event 100 times; verify p95 ≤ 100 ms (2 × 50 ms) |
| 3 | Event flood (10,000 events in 1 s) | Backpressure applied; no OOM; no crash | Send 10K events in 1 s burst; verify system remains responsive, memory stable, events eventually processed |

### Failure Mode Criteria

| # | Failure Injected | Expected System Response | Validation Method |
|---|------------------|-------------------------|-------------------|
| 1 | Rust→Python ZMQ socket buffer full | Backpressure applied to producing subsystem; producer blocks or drops according to policy | Send events faster than consumer can process; verify producer blocked or backpressure signal sent; no OOM |
| 2 | Tauri event queue full | Oldest event dropped (newest preserved); drop event logged | Flood Tauri with events beyond queue capacity; verify drop log entry, most recent event still delivered |
| 3 | State Repository write contention during event processing | Contending event queued, retried with exponential backoff (max 5 s); no event lost | Generate simultaneous event writes to same category; verify all events eventually written, retries logged |

### Verdict Logic

- **PASS**: All 5 primary criteria pass + no unmitigated critical failures  
- **CONDITIONAL**: All 5 primary pass but with documented caveats  
- **FAIL**: Any primary criterion fails

---

## E9: Plugin System (MEDIUM risk)

**Validation Goal**: Demonstrate that the Python-based plugin system loads scripts from the `plugins/` directory within 500 ms, enforces sandboxing (blocking dangerous imports), maintains clean lifecycle transitions, isolates plugin crashes, and enforces resource limits.

### Primary Success Criteria (MUST ALL PASS for overall PASS)

| # | Criterion | Threshold | Measurement Method | Risk if Failed |
|---|-----------|-----------|-------------------|----------------|
| 1 | Plugin loading from `plugins/` directory | Registered as rule provider within 500 ms | Drop valid plugin `.py` file into `plugins/`; measure time from file drop to plugin registered in State Repository | Plugin overhead unacceptable; users wait too long for custom rules to activate |
| 2 | Sandboxing: restricted imports blocked | Plugin cannot import `os`, `subprocess`, `sys` | Plugin attempts `import os, subprocess, sys`; verify `ImportError` raised at load time, plugin fails to load safely | Malicious or buggy plugin escapes sandbox; entire runtime compromised |
| 3 | Lifecycle: load → initialize → execute → unload → load again | All transitions clean; no memory leak (heap stable ±1%) | Execute full lifecycle 10 times; measure heap before and after; verify no accumulated objects, no resource handle leak |
| 4 | Isolation: plugin crash (syntax error in plugin code) | Host unloads plugin, continues execution, no crash | Plugin has `def run(): syntax error`; verify host catches error, unloads plugin, error logged, host process continues | One bad plugin crashes entire runtime; no fault isolation |
| 5 | Resource limits: CPU-bound plugin loop killed after 100 ms | Plugin killed by watchdog after 100 ms; host unaffected | Plugin runs `while True: pass`; verify watchdog triggers kill after 100 ms (±10 ms tolerance), host continues normal operation | Plugin consumes all CPU; OEDEO loop starved, system hangs |

### Secondary Criteria (informative, non-blocking)

| # | Criterion | Threshold | Measurement Method |
|---|-----------|-----------|-------------------|
| 1 | Hot reload: modify plugin file | Reload without restarting host within 1 s of file change detection | Modify plugin file while system running; measure time from save to new version registered |
| 2 | Multiple plugins: 10 loaded simultaneously | Total load time ≤ 2 s (cumulative for all 10) | Drop 10 plugin files simultaneously; measure time until all 10 registered |

### Edge Case Criteria

| # | Scenario | Expected Behavior | Validation Method |
|---|----------|-------------------|-------------------|
| 1 | Empty plugin file | Loaded as no-op plugin; no error; warning logged about empty file | Create empty `.py` file; verify plugin loads, no-op registered, warning logged |
| 2 | Plugin with circular dependency on another plugin | Circular dependency detected; load rejected with error describing cycle | Plugin A imports Plugin B, Plugin B imports Plugin A; verify detection and rejection |
| 3 | Plugin that registers duplicate rule name | Last registered wins; warning logged about duplicate | Plugin registers rule "my_rule"; second plugin also registers "my_rule"; verify second overwrites first with warning |

### Failure Mode Criteria

| # | Failure Injected | Expected System Response | Validation Method |
|---|------------------|-------------------------|-------------------|
| 1 | Malformed plugin (syntax error at file level) | Load failure; error logged with line number and description; host continues | Write plugin with `def invalid syntax`; verify load fails, error message includes line number |
| 2 | Plugin consuming 100% CPU | Watchdog triggers after 100 ms; plugin killed; host unaffected | Plugin runs infinite loop; verify watchdog kill, host remains responsive |
| 3 | Plugin modifying global state of another plugin | Prevented by per-plugin namespace isolation; no cross-plugin state corruption | Plugin A sets `global_var = 1`; Plugin B reads `global_var`; verify Plugin B does NOT see Plugin A's variable (or sees its own default) |

### Verdict Logic

- **PASS**: All 5 primary criteria pass + no unmitigated critical failures  
- **CONDITIONAL**: All 5 primary pass but with documented caveats  
- **FAIL**: Any primary criterion fails

---

## E10: Offline First (MEDIUM risk)

**Validation Goal**: Confirm that the ALR starts up, discovers datasets, runs the Knowledge Engine, executes pipelines, and saves workspace entirely without network connectivity — producing zero unhandled network errors.

### Primary Success Criteria (MUST ALL PASS for overall PASS)

| # | Criterion | Threshold | Measurement Method | Risk if Failed |
|---|-----------|-----------|-------------------|----------------|
| 1 | Startup with NO network connection | Application reaches "ready" state within 10 s | Disconnect all network interfaces; launch application; measure time from process start to "ready" event published to State Repository | ALR cannot function in air-gapped or remote environments; core design requirement unmet |
| 2 | Dataset discovery with no network | Local filesystem scan finds datasets; zero network calls attempted | Monitor DNS resolution and HTTP connections via Procmon/packet capture during dataset discovery; verify zero network events | Application calls home or tries cloud sync; fails in offline environments |
| 3 | Knowledge Engine from local cache | Recommendation rules run from local cache; no external API calls | Execute Knowledge Engine query; verify all data sources are local files; zero DNS/HTTP/API traces | Knowledge Engine hard-depends on remote services; core learning loop breaks offline |
| 4 | Pipeline execution on purely local data | Pipeline starts and completes successfully; no remote dependencies | Define pipeline with local dataset; execute without network; verify completion with correct output | Pipeline requires cloud resources; cannot operate in field/edge deployments |
| 5 | Workspace save without network | Workspace state persisted to local disk; zero network sync attempted | Save workspace; verify all files written to local paths; no network write operations detected | Auto-save triggers network sync; fails when disconnected; user loses work |
| 6 | Zero unhandled network-related errors | No timeout, DNS failure, or connection refused errors propagated to user | Monitor application logs during full offline workflow; grep for network-related exception types; verify count = 0 | Network errors surface to user as crashes or error dialogs; degraded UX |

### Secondary Criteria (informative, non-blocking)

| # | Criterion | Threshold | Measurement Method |
|---|-----------|-----------|-------------------|
| 1 | Offline startup time | Within 110% of online startup time (measured on same hardware) | Run startup 5 times online, 5 times offline; compare average times |
| 2 | No phantom network calls blocked by firewall | Zero blocked outbound connections during startup | Enable firewall logging; verify no blocked connection attempts during offline startup and operation |

### Edge Case Criteria

| # | Scenario | Expected Behavior | Validation Method |
|---|----------|-------------------|-------------------|
| 1 | Offline with partial cache | Knowledge Engine operates on available cache; gracefully skips uncached rules; "cache miss" annotation on affected output | Delete half of local rule cache; start offline; verify engine completes, output for uncached rules annotated with `offline_mode: true` |
| 2 | Offline → online transition mid-session | No crash when network becomes available; sync capability becomes available without restart | Start offline; restore network mid-session; verify no crash; sync controls become enabled; state merges correctly |
| 3 | Online → offline transition mid-session | No crash when network drops; all operations continue with local data; no error dialogs | Start online; disconnect network mid-session; verify operation continues, no crash, no error dialog |

### Failure Mode Criteria

| # | Failure Injected | Expected System Response | Validation Method |
|---|------------------|-------------------------|-------------------|
| 1 | Cache corruption detected on offline startup | Cache rebuilt from available local data; corruption event logged; system still reaches "ready" state | Corrupt one cache file; start offline; verify detection, rebuild, and readiness within 15 s |
| 2 | Rule requires network data while offline | Rule skipped; "offline mode — skipped" annotation attached to output; no crash | Install rule that fetches from `https://example.com/data`; execute offline; verify rule skipped, output annotated |

### Verdict Logic

- **PASS**: All 6 primary criteria pass + no unmitigated critical failures  
- **CONDITIONAL**: All 6 primary pass but with documented caveats  
- **FAIL**: Any primary criterion fails

---

## Overall PoA Success Criteria

For the ENTIRE PoA phase to be declared successful, ALL of the following conditions must be met:

### Condition 1: Minimum Pass Rate

| Requirement | Threshold |
|-------------|-----------|
| Experiments achieving PASS verdict | **≥ 8 of 10** |
| HIGH risk experiments (E1, E2, E3, E8) | **All 4 must achieve PASS** (CONDITIONAL not accepted for HIGH risk) |
| MEDIUM risk experiments (E4, E5, E6, E7, E9, E10) | ≥ 4 of 6 must achieve PASS; remaining may be CONDITIONAL |

### Condition 2: No Unmitigated Critical Architectural Risk

Any experiment that ends in FAIL must produce:
1. A documented architecture change proposal addressing the root cause
2. An engineering estimate (person-weeks) for the change
3. Impact analysis on all frozen documents (SAS v1.0, Blueprints, MDS, TDRs, EEP)
4. Risk assessment of the proposed change (what could go wrong)

### Condition 3: Backward Compatibility

All architecture changes resulting from PoA MUST be:
- Backward-compatible with frozen SAS v1.0 and all TDR decisions; OR
- Accompanied by a formal TDR re-open request with full justification, impact analysis, and re-validation plan

### Condition 4: Scoped Implementation Plan Updates

Any required implementation plan updates must include:
- Specific document references affected
- Scope of change (what is added, modified, removed)
- Effort estimate (person-days)
- Re-validation scope (which experiments must re-run)

### Overall Verdict Matrix

| Pass Rate | HIGH Risk | Unmitigated Risk | Overall Verdict |
|-----------|-----------|------------------|-----------------|
| ≥ 8 of 10 PASS | All 4 PASS | None | **PASS** |
| ≥ 8 of 10 PASS (some CONDITIONAL) | All 4 PASS | None, all caveats documented with mitigation | **CONDITIONAL PASS** |
| ≥ 8 of 10 PASS | 1 HIGH is CONDITIONAL | None | **CONDITIONAL PASS** (HIGH risk caveats documented) |
| ≤ 7 of 10 PASS | — | — | **FAIL** |
| — | Any HIGH is FAIL | — | **FAIL** |
| — | — | Any unmitigated critical risk | **FAIL** |

---

## Verdict Recording Protocol

Each experiment verdict must be recorded in a structured format:

```json
{
  "experiment": "E1",
  "name": "Rust ↔ Python IPC",
  "risk": "HIGH",
  "verdict": "PASS | CONDITIONAL | FAIL",
  "date": "2026-07-05",
  "primary_results": [
    {"criterion": 1, "threshold": "≤ 1 ms", "actual": "0.87 ms", "pass": true},
    {"criterion": 2, "threshold": "≥ 100 MB/s", "actual": "142 MB/s", "pass": true}
  ],
  "edge_case_results": [
    {"scenario": "empty data frame", "result": "passed", "notes": ""}
  ],
  "failure_mode_results": [
    {"scenario": "kill Python mid-transfer", "result": "passed", "detection_ms": 320}
  ],
  "caveats": [],
  "mitigation_plan": null,
  "overall_pass": true
}
```

Verdict records for all 10 experiments must be collected and summarized before the overall PoA verdict can be determined.

---

*End of SUCCESS_CRITERIA.md — All criteria defined and frozen for PoA validation phase.*
