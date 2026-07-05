# MODULE: Hardware Profiler (HW-05)

## MODULE OVERVIEW

### Purpose
Perform comprehensive hardware discovery and baseline benchmarking during system initialization to produce a persistent capability profile that informs resource-aware decision-making across all system modules.

### Scope
Covers CPU core enumeration and microbenchmark, memory bandwidth measurement, storage device speed testing, GPU detection and basic capability enumeration, and assembly of a unified hardware profile. Does not extend to continuous monitoring, real-time performance adaptation, or hardware configuration.

### Responsibilities
- Enumerate all CPU cores, sockets, cache hierarchy, and architectural features (SIMD width, instruction set extensions)
- Execute CPU microbenchmark to measure single-core and all-core integer and floating-point throughput
- Measure memory bandwidth (read, write, copy) using a standardized benchmark pattern
- Enumerate memory topology (NUMA domains, memory channels, total capacity)
- Perform storage speed test on writable volumes (sequential and random read/write IOPS and throughput)
- Detect GPU devices via GPU Abstraction (HW-03) and record compute capability, memory capacity, and driver version
- Assemble all discovery and benchmark results into a unified, versioned hardware profile record
- Persist the hardware profile to stable storage for reuse across system restarts
- Support re-profiling on request when hardware configuration changes are detected

### Non-Responsibilities
- Does not perform continuous or periodic performance monitoring (handled by HW-03, HW-04, and other runtime monitors)
- Does not adapt scheduling or resource allocation decisions at runtime
- Does not install, configure, or modify hardware devices or drivers
- Does not perform hardware diagnostics or fault detection
- Does not manage power states or performance scaling at runtime

---

## MODULE BOUNDARIES

### Inputs
- CPU identification and feature information from OS or CPUID interface (vendor, family, model, cores, threads, cache sizes, instruction set extensions)
- Memory topology and capacity data from OS memory management interface (NUMA node count, memory range information, total physical memory)
- GPU capability records from GPU Abstraction (HW-03) module
- Storage device list from operating system block device enumeration
- System firmware or ACPI tables for platform topology information

### Outputs
- `hardware_profile` — structured, versioned record containing the complete results of all discovery and benchmarking activities: CPU topology and microbenchmark scores, memory bandwidth measurements, storage speed test results, and GPU capability summary

### Dependencies
- GPU Abstraction (HW-03) — provides GPU device enumeration and initial capability data during the profiling phase
- Operating system CPU, memory, and device information interfaces
- Storage Monitor (HW-04) — provides device list and classification for storage target selection (selective dependency, used only to identify writable volumes for speed testing)
- Timer or clock service for benchmark duration measurement
- Temporary file system area for storage speed test I/O

### Dependents
- Capability Model — consumes the hardware profile as the baseline capability inventory for resource-aware decision-making
- Scheduler — uses CPU core count, memory bandwidth, and GPU capability data for placement and partitioning decisions
- Checkpoint Manager — uses storage speed test results for checkpoint duration estimation
- Dataset Discovery — uses storage speed and memory bandwidth data for scan throughput estimation
- System initialization and orchestration logic — depends on profile completion before dependent modules proceed to active state

---

## MODULE STATE

### Owned State
- `hardware_profile` — persistent, versioned, system-scope record containing all baseline discovery and benchmark results. Written once during initialization (or re-profiling) and read on subsequent startups
- Profiling lock — transient mutex ensuring that only one profiling session executes at any time
- Profile version identifier — monotonically increasing integer incremented on each successful re-profile

### Observed State
- CPU identification registers and feature flags
- OS-reported memory topology and capacity
- GPU device existence and capability (via HW-03 at profiling time)
- Storage device list and type classification (via HW-04 at profiling time)

### Transient State
- In-flight benchmark execution state: temporary memory buffers for memory bandwidth testing, temporary files for storage speed testing, CPU affinity masks during microbenchmark
- Intermediate benchmark result aggregation buffers
- Profiling phase tracking (enumeration → CPU benchmark → memory benchmark → storage benchmark → GPU detection → profile assembly)

### Persistent State
- `hardware_profile` — a single, versioned record stored in a dedicated system-scope location on stable storage. Retained across system restarts and module reinitializations. Overwritten entirely on each successful re-profiling

### State Guarantees
- The hardware profile, once written, is immutable until the next successful re-profiling
- A partially written profile (due to failure during writing) is detected on next initialization; the module falls back to re-profiling
- The hardware profile is atomically replaced on successful re-profiling; concurrent readers always see either the old complete profile or the new complete profile, never a partial state
- Profile version is strictly increasing; consumers can compare versions to detect staleness
- Owned state is never modified outside of a profiling session

---

## MODULE EVENTS

### Produced Events
- `ProfileCompleted` — raised when a hardware profiling session finishes successfully; payload includes the new profile version identifier, a summary of key metrics (CPU cores, total memory, GPU count, storage device count), and the timestamp of completion
- `ProfileFailed` — raised when a profiling session fails and cannot produce a complete profile; payload includes the profiling phase at which the failure occurred and a structured error reason

### Consumed Events
- `HardwareChanged` (from GPU Abstraction HW-03) — triggers consideration of re-profiling if the GPU configuration has changed since the last profile was created
- System boot or module initialization signal — triggers the initial profiling session if no valid profile exists or if the system configuration has changed
- Explicit re-profile request from operator or orchestration logic

### Event Guarantees
- `ProfileCompleted` is emitted at most once per profiling session regardless of the number of consumers
- `ProfileFailed` is emitted at most once per failed profiling session
- Events are not persisted; consumers that depend on profile availability should poll the hardware profile directly rather than relying on event delivery
- If a re-profile is triggered while another profiling session is in progress, the event is queued and the re-profile runs after the current session completes

---

## MODULE CONTRACTS

### Runtime Contracts
- Full profiling session (all phases) completes within 120 seconds on a representative system (8-core CPU, 32 GB RAM, single SSD, one GPU)
- CPU microbenchmark completes within 30 seconds regardless of core count
- Memory bandwidth test completes within 20 seconds regardless of memory size
- Storage speed test per device completes within 30 seconds (configurable per-device timeout)
- GPU detection via HW-03 completes within 5 seconds
- Profile assembly and persistence completes within 1 second

### Quality Contracts
- CPU benchmark scores are repeatable within ±5 % across three consecutive runs on an idle system
- Memory bandwidth measurements are accurate to within ±10 % of hardware theoretical peak for the measured access pattern
- Storage speed test results are within ±15 % of results produced by dedicated benchmarking tools for the same device under similar load
- GPU capability data matches the data reported by GPU Abstraction (HW-03) at the time of profiling with zero discrepancies
- Profile version increments by exactly one on each successful re-profile; gaps indicate a missed or failed profiling session

### Failure Contracts
- If a single benchmark phase fails (e.g., memory bandwidth test encounters an error), the profiling session fails entirely; partial profiles are not produced
- If GPU Abstraction (HW-03) is unavailable during profiling, the profile is produced without GPU data; the GPU section is marked as `unavailable` with a reason string
- If no writable storage volume is available for speed testing, the storage benchmark phase is skipped and the profile notes `storage_benchmark: skipped, no writable volume`
- If the profiling session exceeds the maximum allowed duration, the session is aborted and a `ProfileFailed` event is emitted

### Interaction Contracts
- The hardware profile is read-only from the consumer perspective once published
- Consumers must check the profile version against their expected version; a mismatch indicates that the hardware configuration has changed and consumer caches should be invalidated
- GPU Abstraction (HW-03) is used only during the profiling phase; the module does not maintain a runtime dependency on HW-03 after profile completion
- Re-profiling must be explicitly requested; the module does not automatically re-profile on every hardware change event

---

## MODULE LIFECYCLE

### Initialization
- Check for an existing valid hardware profile on stable storage
- If a valid profile exists and the system hardware configuration has not changed (checked via a lightweight enumeration), load the profile into memory and emit a `ProfileCompleted` event with the existing version
- If no valid profile exists or hardware configuration has changed, initiate a full profiling session:
  - Phase 1: Enumerate CPU topology, cache hierarchy, and instruction set features
  - Phase 2: Execute CPU microbenchmark (single-core and all-core)
  - Phase 3: Measure memory bandwidth (read, write, copy patterns)
  - Phase 4: Enumerate memory topology (NUMA nodes, total capacity)
  - Phase 5: Detect GPU devices via HW-03 and record their capability
  - Phase 6: Identify writable storage volumes and execute storage speed tests
  - Phase 7: Assemble all results into the hardware profile record; write to stable storage; increment version
- Emit `ProfileCompleted` event with the new profile version

### Active
- Serve read requests for the hardware profile from in-memory cache or stable storage
- Monitor for re-profile trigger conditions (explicit request, hardware change notification from operator)
- Do not perform any benchmarking or discovery outside of a profiling session
- Profile data is immutable until the next profiling session

### Paused
- Continue to serve hardware profile read requests from the in-memory cache
- Ignore re-profile trigger requests; queue them for processing when the module resumes
- Do not initiate any new profiling sessions
- In-flight profiling sessions are allowed to complete before entering the paused state

### Recovery
- Check the integrity of the stored hardware profile
- If the stored profile is corrupted or missing, initiate a full profiling session
- If the stored profile is valid, load it and resume serving requests
- Process any queued re-profile requests that arrived during the paused period
- Emit `ProfileCompleted` or `ProfileFailed` as appropriate

### Shutdown
- If a profiling session is in progress, allow it to complete within a configurable deadline; if it exceeds the deadline, abort the session and discard partial results
- Release all benchmark resources (memory buffers, temporary files, CPU affinity locks)
- Close the hardware profile storage file
- Discard the in-memory profile cache
- No final events are emitted during shutdown

---

## MODULE QUALITY

### Performance Expectations
- Profile load from stable storage (existing valid profile): under 500 ms
- Full profiling session: under 120 seconds on a representative system
- CPU microbenchmark duration: under 30 seconds irrespective of core count
- Memory bandwidth measurement duration: under 20 seconds
- Storage speed test per device: under 30 seconds
- Profile assembly and persistence: under 1 second
- Memory footprint during idle (no profiling in progress): under 5 MB
- Memory footprint during profiling: under 200 MB (temporary benchmark buffers)

### Reliability
- Profiling is repeatable: multiple profiling sessions on identical hardware produce consistent results within the quality contracts
- Profile persistence is atomic: a crash during profile writing leaves the old valid profile intact
- The module operates correctly on systems without GPUs or with only read-only storage (these sections are omitted or marked appropriately in the profile)
- A single benchmark phase failure causes the entire profiling session to fail; a re-profile can be attempted after addressing the root cause

### Recoverability
- After a profiling session failure, the previous valid profile remains available and is not overwritten
- After a crash during profiling, the module detects the absence of a valid profile on next initialization and triggers a full re-profile
- If storage for profile persistence is unavailable during initialization, the profile is held in memory and a warning is logged; the module continues to function but profile data is lost on shutdown

### Observability
- Logs profiling progress at phase granularity (phase name, start time, expected duration, completion status)
- Logs each benchmark sub-result (e.g., single-core score, memory read bandwidth, storage sequential read IOPS) with measurement metadata
- Logs profile version changes with a diff summary of changed fields
- Exposes profiling status (idle, profiling_in_progress, profiling_failed, profile_loaded) for external monitoring
- All logs are structured with module identifier, timestamp, and profiling session identifier

### Explainability
- Each benchmark result includes a description of the benchmark methodology, measurement parameters (buffer size, access pattern, thread count, iteration count), and known caveats (e.g., "measured under best-effort isolation, ±5 % variance expected")
- Profile version history is tracked; each version includes the timestamp and the trigger reason (initial profile, explicit re-profile, hardware change detected)
- Omitted or unavailable sections include a `reason` field explaining why the data is absent (e.g., "no GPU detected", "no writable storage volume")
- Consumers can cross-reference any profile metric to the exact benchmark configuration that produced it

### Extensibility
- Additional benchmark types (e.g., cryptographic acceleration throughput, network latency, persistent memory bandwidth) can be added as new profiling phases without modifying existing phases
- Additional CPU, memory, or storage metrics can be included in the profile by extending the data schema and implementing the corresponding discovery or benchmark logic
- Alternative benchmark implementations (e.g., different CPU microbenchmark algorithms, different memory access patterns) are replaceable behind the phase interface
- Support for new hardware types (e.g., accelerators, FPGAs, DPUs) can be added as new profiling phases that follow the same error and reporting contracts

---

## MODULE FAILURE MODEL

### Failure Types
- CPU microbenchmark produces results outside expected variance (hardware throttling, thermal interference)
- Memory bandwidth test encounters an allocation failure (insufficient contiguous memory)
- Storage speed test fails due to insufficient free space, permissions, or device unavailability
- GPU Abstraction (HW-03) is unavailable or returns incomplete data
- Profile persistence write fails due to disk full, permissions, or filesystem error
- Profiling session exceeds the maximum allowed duration
- Hardware configuration changes during a profiling session (e.g., device hotplug)

### Detection
- Benchmark results are validated against expected ranges for the detected hardware; out-of-range results are flagged and trigger a retry (up to one retry per benchmark)
- Memory allocation failures are caught during buffer allocation; the benchmark is retried with a smaller buffer size before declaring failure
- Storage speed test failures are detected via I/O error returns and timeout monitoring; permissions and space are checked before the test begins to pre-empt known failure conditions
- GPU Abstraction availability is checked before the profiling session begins; absence is handled gracefully by marking the GPU section as unavailable
- Profile write success is verified by reading back the written profile and validating its checksum
- Profiling session duration is monitored by a watchdog timer; exceeding the deadline triggers an abort
- Hardware configuration changes during profiling are detected by comparing the initial enumeration against the current state at the end of each phase; a mismatch triggers a session abort

### Mitigation
- Out-of-range CPU benchmark results trigger a single retry with a cool-down period to allow thermal state to stabilize; if the retry also fails, the profiling session fails
- Memory allocation failures are mitigated by reducing the buffer size and retrying; persistent allocation failure marks the memory bandwidth section as unavailable
- Storage speed test failures are mitigated by selecting an alternative writable volume (if available) before declaring the test a failure
- GPU Abstraction unavailability results in a profile without GPU data; the rest of the profiling session continues normally
- Profile write failures are retried once; if the retry fails, the profiling session fails and the previous profile (if any) is preserved
- Profiling deadline abort discards partial results; the previous profile remains intact
- Hardware configuration change during profiling aborts the session; the previous profile remains intact and a re-profile is recommended

### Escalation
- Consecutive profiling session failures (3 in a row) escalate to the system health aggregator as a hardware profiling failure alert
- Storage speed test failures on all available volumes escalate to an alert indicating that storage benchmarking is unavailable
- Profile persistence failures escalate to a storage health alert
- Hardware configuration changes detected during profiling escalate to an informational notification (the session abort is the protective action, not the escalation)

### Recovery
- After a profiling session failure, the module remains in idle state and serves the previous valid profile (if any); a re-profile can be triggered manually or by lifecycle manager intervention
- After a watchdog abort, the module resets to idle state; the previous profile is preserved
- After a crash during profiling, the module performs integrity check on next initialization and triggers a full re-profile if no valid profile is found
- Storage speed test failures caused by transient device unavailability self-recover on a subsequent re-profile attempt

---

## MODULE EXTENSIBILITY

### Extension Points
- Benchmark phase implementations: each hardware benchmark (CPU, memory, storage, GPU) is a pluggable phase with a standardized interface (execute, validate, report). Additional phases can be added without modifying the profiling orchestration logic
- Hardware discovery sources: the mechanism for enumerating hardware topology (OS API, CPUID, ACPI, device tree) is replaceable per platform without affecting benchmark phases
- Profile schema evolution: the hardware profile data schema supports versioning and optional fields; new metric categories can be added without breaking existing consumers
- Benchmark parameter profiles: the configuration of each benchmark (buffer sizes, access patterns, iteration counts, thread counts) is externally configurable, allowing tuning for different hardware generations or profiling accuracy requirements

### Customization Rules
- Custom benchmark phases must implement the standard phase interface (initialize, execute with progress reporting, validate results, cleanup) and must respect the overall profiling session deadline
- Custom discovery sources must produce data that conforms to the profile schema for the hardware category they enumerate
- Schema extensions must use optional fields with a default value of `null` or `unavailable`; mandatory fields must not be removed or renamed in a way that breaks existing consumers
- Benchmark parameter profiles are scoped per hardware category and are validated against known bounds (e.g., buffer size must not exceed available memory, iteration count must be positive)

### Future Evolution
- Distributed profiling (coordinated benchmarks across multiple nodes) can be added as a new orchestrator layer that invokes the local profiling module on each node and aggregates results
- Continuous background profiling (low-impact periodic re-benchmarking to detect hardware degradation) can be added as a separate module that reuses the benchmark phase implementations
- Predictive hardware capability inference (estimating performance for hardware not present in the system, e.g., cloud instance types) can be introduced as a profile enrichment step without changing the profiling phases
- Hardware topology graphs (NUMA distance, PCIe hierarchy, cache sharing domains) can be added to the profile as an additional discovery phase without affecting existing benchmark data

---

## MODULE TESTABILITY

### Verification Objectives
- Full profiling session produces a complete, valid hardware profile for all present hardware categories
- Profile persistence is atomic: a crash during write does not corrupt the existing valid profile
- Profile loading from stable storage correctly reconstructs the in-memory representation
- Re-profiling increments the profile version and overwrites the stored profile
- Each benchmark phase produces results within the expected variance bounds on known hardware
- Profiling session failure (any phase) leaves the previous profile intact
- Module produces a valid profile on systems missing GPUs or writable storage (omitted sections marked appropriately)
- Profiling watchdog correctly aborts a session that exceeds the maximum duration

### Acceptance Criteria
- Given a system with an 8-core CPU and 32 GB RAM, the hardware profile contains CPU core count = 8, total memory = 32 GB, and numeric benchmark scores for CPU and memory
- Given a system with a GPU, the hardware profile contains GPU entries matching the output of GPU Abstraction (HW-03) at profiling time
- Given a system without a GPU, the profile contains a GPU section with status `unavailable` and a reason string
- Given a valid existing profile, module initialization loads it in under 500 ms without re-benchmarking
- Given a profiling session fails during the memory benchmark, the previous profile remains unchanged and is still served
- Given a profile write failure during persistence, the profiling session fails and a `ProfileFailed` event is emitted
- Given a profiling session that exceeds 120 seconds, the watchdog aborts the session and preserves the previous profile

### Observable Behaviors
- Profile version progression on successive re-profiles
- Profiling phase completion times and durations under different hardware configurations
- Profile content as a function of physical hardware (CPU count, memory size, GPU presence, storage configuration)
- Module behavior when GPU Abstraction is unavailable during profiling
- Profile load time versus full profiling time on first initialization
- Profiling session abort behavior under watchdog timeout conditions

### Runtime Validation
- Module exposes a `/profile` endpoint returning the current hardware profile version, timestamp, and summary metrics
- A built-in validation step after profile loading verifies that the profile schema version is compatible with the current module version
- Guard assertions in debug builds verify that benchmark results are non-negative, that CPU core counts match enumeration, and that memory bandwidth values are within physical bounds
- Profile checksums are verified on every load and after every write to detect corruption

---

## MODULE TRACEABILITY

### Architecture Source
- Hardware discovery and baseline benchmarking layer; derived from system architecture requirements for a standardized, persistent hardware capability model that underpins all resource-aware decision-making

### Blueprint Source
- HW-05 module specification; responsibilities and boundaries defined in the hardware services blueprint for profiling and baseline data collection

### Runtime Source
- Operating system CPU, memory, and device information interfaces; GPU Abstraction (HW-03); Storage Monitor (HW-04) for volume selection; stable storage for profile persistence; timer service for benchmark duration measurement; temporary file system for storage speed tests

### Research Objectives
- Provide a single authoritative, versioned baseline of hardware capability to eliminate redundant discovery across modules
- Enable resource-aware decision-making (scheduling, placement, checkpoint sizing, throughput estimation) grounded in measured rather than assumed hardware performance
- Support system portability across heterogeneous hardware by capturing all relevant capability data in a standardized format

### Quality Attributes
- Accuracy: benchmark results are grounded in measurement with defined repeatability bounds and methodology documentation
- Completeness: the profile covers all hardware categories that affect system behavior (CPU, memory, storage, GPU) with enumerated and benchmarked data
- Persistence: the profile survives restarts and is atomically updated; consumers can rely on its availability without repeating expensive discovery
- Versioning: profile versions enable consumers to detect configuration changes and invalidate stale caches
- Safety: profiling never overwrites a valid profile with a partial or corrupted one; failure leaves the system in a known state
