# MODULE: HW-02 Memory Monitor

## MODULE OVERVIEW

### Purpose
The Memory Monitor (HW-02) is the authoritative source of real-time system memory observations in the Autonomous Learning Runtime. It provides continuous, non-allocating measurements of RAM utilisation (used, available, and total), swap usage and swap activity, and memory allocation rate. These measurements form the essential input for memory pressure detection, capability estimation, and Memory Manager governance. Every subsystem that needs to understand how much memory headroom is available — the Memory Manager, Capability Model, Resource Observer, and Scheduler — depends on the data that the Memory Monitor writes to the State Repository. The monitor operates under strict architectural constraints that distinguish it sharply from the Memory Manager (RT-07): the Memory Monitor only observes and reports; it never allocates, frees, or manages memory. It respects the defined observation frequency (2 Hz), operates within a bounded overhead budget, and uses pre-allocated, fixed-size buffers to satisfy the invariant that resource observation never allocates the resources it monitors.

### Scope
The Memory Monitor covers the continuous sampling of system-wide RAM utilisation — the amount of physical memory used by all processes, the amount available for allocation without triggering swapping, and the total physical memory installed. It tracks swap usage — the amount of virtual memory paged to disk and the rate of swap-in and swap-out activity as a direct indicator of memory pressure. It measures the memory allocation rate — the rate at which memory is being requested and granted across the system — which serves as an early indicator of approaching exhaustion. The module detects memory pressure levels (Normal, Warning, Critical) based on configurable thresholds and reports them as part of the `memory_metrics` state. The module encompasses writing normalised metrics to the State Repository at 2 Hz, maintaining a rolling window of historical samples (default: 60 samples at 500-millisecond intervals for a 30-second window), and self-monitoring its observation overhead to remain within budget.

### Responsibilities
- Sample system-wide RAM utilisation (used, available, total) at the configured observation frequency (2 Hz nominal)
- Compute normalised memory utilisation as a dimensionless fraction of total capacity (used/total, available/total) for portability across hardware configurations
- Monitor swap usage — the amount of virtual memory paged to disk — as an absolute quantity and as a fraction of total swap capacity
- Detect swap activity — the rate of swap-in and swap-out operations — as a direct indicator of memory pressure
- Measure the memory allocation rate — the rate at which memory is allocated and freed across observation cycles — as an early-warning indicator
- Classify memory pressure level (Normal, Warning, Critical) based on configurable thresholds applied to available memory, swap activity, and allocation rate
- Write structured `memory_metrics` observations to the State Repository with versioned, timestamped entries at 2 Hz
- Maintain a rolling window of recent samples for trend and rate-of-change computation
- Operate exclusively with pre-allocated, fixed-size observation buffers to satisfy the non-allocating observation invariant (INV-RS-001)
- Self-monitor observation overhead to remain within the defined budget

### Non-Responsibilities
- Does NOT allocate, free, reserve, or manage memory — observation is read-only by architectural design
- Does NOT make memory allocation, reclamation, or eviction decisions — those belong to the Memory Manager (RT-07)
- Does NOT enforce memory budgets or trigger out-of-memory protections — those are the responsibility of the Memory Manager and the kernel
- Does NOT track per-process memory consumption — only system-wide aggregate metrics are reported
- Does NOT manage cache eviction, buffer pool sizing, or any other memory policy — those are runtime-layer Memory Manager responsibilities

---

## MODULE BOUNDARIES

### Inputs
- Operating system memory statistics interfaces providing total physical RAM, used RAM, available RAM, cached and buffered memory sizes
- Operating system swap interfaces providing total swap space, used swap space, swap-in and swap-out rates
- Operating system memory pressure indicators where available (e.g., Linux memory pressure stall information, Windows memory resource notification status)
- Pre-allocated, fixed-size buffer memory for the rolling window and per-cycle sample — allocated once at module initialisation, never reallocated during operation
- Baseline total RAM value from the Hardware Profiler, used for normalising all memory metrics to dimensionless fractions of total capacity

### Outputs
- `memory_metrics` state category written to the State Repository, containing: total RAM (in abstract bytes or as a constant reference); used RAM fraction (dimensionless, 0.0–1.0); available RAM fraction (dimensionless, 0.0–1.0); swap usage fraction (dimensionless, 0.0–1.0, or sentinel if no swap); swap activity indicator (boolean or categorical: none, moderate, high); allocation rate (dimensionless, relative to the baseline allocation rate at startup); memory pressure level (categorical: Normal, Warning, Critical); observation timestamp; version number
- The `memory_metrics` rolling window — a fixed-size circular buffer of recent samples maintained in pre-allocated memory, providing a 30-second history (60 samples at 500 ms intervals) for trend computation

### Dependencies
- HW-05 Hardware Profiler — provides baseline total RAM value at startup, used to normalise all memory metrics as fractions of total capacity. This baseline is read once and is stable across the session (RAM is not hot-pluggable in the target deployment scenarios).
- Operating system kernel memory statistics interfaces — for RAM utilisation, swap usage, and allocation rate data. The monitor abstracts these behind a thin platform-adaptation layer.

### Dependents
- RT-07 Memory Manager — reads `memory_metrics` to govern memory allocation limits, trigger reclamation, adjust cache budgets, and enforce per-pipeline memory budgets
- KE-01 Capability Model — reads `memory_metrics` to compute the memory dimension score for capability estimation; memory is often the constraining resource that determines the capability level
- RT-03 Resource Observer — reads `memory_metrics` to detect memory pressure levels and publishes `ResourcePressure` events when thresholds are crossed
- RT-02 Scheduler — reads `memory_metrics` when evaluating whether sufficient memory exists to admit a new pipeline step
- RT-04 Execution Engine — reads `memory_metrics` during degradation evaluation, particularly when considering batch size reduction or dataset sampling
- UL-02 Workspace Manager — reads `memory_metrics` for user-facing memory status indicators and resource visualisation

---

## MODULE STATE

### Owned State
- `memory_metrics` — the state category that carries all memory observation data. Written exclusively by the Memory Monitor. The state includes the full set of measured and derived metrics (RAM fractions, swap fraction, swap activity, allocation rate, memory pressure level) plus metadata (observation timestamp, version number). The state is ephemeral: each new write supersedes the previous version, and old versions are evicted from the rolling window on a time-based schedule (30-second window at 2 Hz sampling). The state is normalised to dimensionless fractions (used/total, available/total) to ensure portability across machines with different memory sizes.

### Observed State
- The Memory Monitor reads the baseline total RAM value from the `capability` state category exactly once at startup. After initialisation, it does not read any other state categories. All other inputs come directly from operating system interfaces. This independence ensures that memory observation is not affected by State Repository latency or availability during steady-state operation.

### Transient State
- Per-cycle sample buffer — a single pre-allocated data structure used to assemble the current observation before committing it to the State Repository. This buffer is reused every cycle and never persists beyond a single observation.
- Rolling window — a fixed-size circular buffer of historical `memory_metrics` samples (default: 60 samples at 500-millisecond intervals, providing a 30-second history). Used for trend computation (rate of change of available memory, allocation rate acceleration) and for computing rolling averages for pressure level classification. The window is transient: it exists only while the monitor is active and is lost on shutdown.
- Aggregation accumulators — intermediate values used during sample processing: running averages, rate-of-change calculations, and pressure level classification state. These are stack-allocated or pre-allocated per cycle and discarded after the state write completes.
- Allocation rate baseline — the allocation rate measured during the first 10 observation cycles, used as a reference for detecting acceleration.

### Persistent State
- The Memory Monitor does not own any persistent state. All memory metrics are ephemeral. No observation data survives a monitor restart or a system reboot. This guarantees that stale or obsolete memory data is never used after a restart.

### State Guarantees
- Ephemeral TTL: each `memory_metrics` sample has a time-to-live within the rolling window of 30 seconds. Samples beyond the TTL are evicted. The most recent write (current state) has no TTL but is superseded by the next write.
- Version monotonicity: each write to `memory_metrics` increments a per-session version counter; versions are sequential and never repeat.
- Atomic write: the entire set of metrics for a single observation cycle is written atomically — no consumer ever observes partial or interleaved data.
- Non-allocating: the monitor guarantees that no heap memory allocation occurs during observation. All buffers are pre-allocated at initialisation.
- Bounded write frequency: the monitor writes at a maximum of 2 Hz, respecting the observation frequency budget defined in RESOURCE_MODEL.md Section 3.1.

---

## MODULE EVENTS

### Produced Events
- The Memory Monitor does not directly publish events. It writes its observations to the `memory_metrics` state category. The Resource Observer (RT-03) reads these observations, evaluates them against the memory pressure thresholds defined in RESOURCE_MODEL.md Section 2.2, and publishes `ResourcePressure` events when thresholds are crossed. The Memory Manager (RT-07) also reads `memory_metrics` directly and makes autonomous allocation and reclamation decisions. This separation — the monitor writes, the consumers evaluate and act — is fundamental to the ALR's subsystem autonomy model.

### Consumed Events
- The Memory Monitor does not subscribe to any events. It operates on a fixed observation cycle (2 Hz) that is independent of runtime state. It does not respond to `ResourcePressure` events, `CapabilityUpdated` events, or lifecycle events. Its operation is entirely self-paced, ensuring that memory observation continues even when other subsystems are paused or recovering.

### Event Guarantees
- Not applicable — the Memory Monitor neither produces nor consumes events. All communication with other modules occurs through the State Repository (the monitor writes `memory_metrics`) and through direct operating system interface reads.

---

## MODULE CONTRACTS

### Runtime Contracts
- The Memory Monitor completes every observation cycle within a bounded time window that is a fraction of the 500-millisecond observation interval; the cycle must complete with sufficient margin to avoid backpressure or cycle stacking
- The monitor never blocks or delays its observation cycle due to State Repository write contention; if the State Repository is temporarily unavailable, the sample is retained in the local rolling window and written on the next successful cycle
- The monitor operates at exactly 2 Hz nominal frequency, with the understanding that actual frequency may vary by up to 10 percent due to operating system scheduler jitter
- The monitor does not read its own writes — it never reads `memory_metrics` from the State Repository, consistent with INV-ST-003
- The monitor operates independently of the Memory Manager (RT-07): the Memory Monitor observes and reports; the Memory Manager governs and allocates. The Memory Monitor never performs allocation, and the Memory Manager never performs direct OS-level memory measurement.

### Quality Contracts
- Memory utilisation accuracy: reported available and used memory are accurate to within 2 percent of the true values at the observation instant, per the accuracy guarantee in RESOURCE_MODEL.md Section 3.4
- Swap usage accuracy: reported swap usage is exact at the observation instant — operating system swap accounting is deterministic
- Allocation rate measurement: the allocation rate is computed as the change in system-wide allocated memory between consecutive observation cycles; accuracy is within 5 percent of the true allocation rate over the window
- Memory pressure level correctness: the pressure level classification (Normal, Warning, Critical) correctly reflects the threshold table in RESOURCE_MODEL.md Section 2.2; hysteresis is applied to prevent oscillation — a pressure level transition requires two consecutive cycles at the new level
- Observation overhead: the monitor consumes no more than the defined observation overhead budget (included in the RAM observation overhead of 0.1 percent of total RAM per cycle, per RESOURCE_MODEL.md Section 3.3)
- Rolling window consistency: all samples are strictly ordered by observation timestamp; no sample is inserted out of order or duplicated

### Failure Contracts
- If the operating system fails to provide memory data for a cycle (OS interface timeout), the monitor uses the most recent valid values and flags the sample as inferred for all metrics; three consecutive failed reads trigger escalation
- If swap data is unavailable (system has no swap or the OS does not expose swap statistics), the monitor writes swap metrics as sentinel values (swap_fraction = -1, swap_activity = none) and flags swap metrics as unavailable
- If the allocation rate cannot be computed because the previous sample is missing (e.g., after a missed cycle), the allocation rate is set to zero for the current cycle and computed normally on the next cycle
- If the pre-allocated rolling window buffer is corrupted (detected via checksum), the monitor reinitialises the window from a clean pre-allocated spare buffer, loses the window history, and continues with a fresh window

### Interaction Contracts
- The Memory Monitor writes to `memory_metrics` and only to `memory_metrics` — it never writes to any other state category
- The monitor reads the total RAM baseline from the `capability` state category exactly once at startup; it does not re-read this value during operation
- The monitor does not communicate with the Memory Manager (RT-07) directly — all communication is indirect through the State Repository: the Memory Monitor writes `memory_metrics`, the Memory Manager reads `memory_metrics`
- The monitor does not communicate with any other module through direct calls, shared memory outside the State Repository, or any mechanism other than State Repository writes and operating system interface reads

---

## MODULE LIFECYCLE

### Initialization
- **Startup precondition:** The Hardware Profiler (HW-05) has completed its initial hardware scan and written baseline memory parameters (total physical RAM) to the `capability` state category
- **Sequence:** (1) Allocate fixed-size rolling window buffer and per-cycle sample buffer using pre-allocated memory; (2) Read total RAM baseline from `capability` state; (3) Open operating system interfaces for memory statistics, swap statistics, and allocation rate measurement; (4) Validate that all interfaces are responsive by performing one trial read; (5) Perform initial 10-cycle allocation rate baseline measurement (compute average allocation rate over the first 10 cycles to establish the reference for allocation rate acceleration detection); (6) Write the first `memory_metrics` sample with all fields populated; (7) Begin the periodic observation cycle at 2 Hz
- **Error handling:** If OS interfaces are unavailable at startup, the monitor writes a single sample with all metrics set to sentinel values (used RAM = 0.5 estimated, available RAM = 0.5 estimated, swap fraction = -1 unavailable, pressure level = Normal with estimated flag); the monitor enters fallback mode, sampling at reduced frequency (0.5 Hz) and retrying OS interfaces on each cycle

### Active
- In steady-state operation, the Memory Monitor executes a fixed observation cycle at 2 Hz. Each cycle: (1) Read RAM utilisation data from OS interfaces (used, available, total); (2) Read swap usage and swap activity from OS interfaces; (3) Compute allocation rate as the change in total allocated memory since the previous cycle; (4) Compute normalised metrics (used fraction, available fraction, swap fraction); (5) Classify memory pressure level by comparing available RAM fraction, swap activity, and allocation rate against the configured thresholds; (6) Write the complete sample to the rolling window buffer; (7) Write the current-state metrics to the `memory_metrics` state category in the State Repository; (8) Check self-monitored observation overhead and log a diagnostic warning if the budget was exceeded. The cycle then sleeps for the remainder of the 500-millisecond interval.

### Paused
- When the runtime enters a paused state, the Memory Monitor continues its observation cycle at the full 2 Hz frequency. Unlike the CPU Monitor, memory observation is maintained at full frequency during pause because memory pressure can change rapidly even when the runtime is not executing (background processes may allocate or release memory, the operating system may perform page reclamation). Maintaining full observation frequency ensures that when the runtime resumes, the Memory Manager and Capability Model have current, high-resolution memory data.

### Recovery
- After a checkpoint restoration or runtime recovery, the Memory Monitor does NOT restore any state from the checkpoint. It reinitialises from scratch: the rolling window is cleared, a fresh read of the total RAM baseline is performed from the `capability` state, the allocation rate baseline is re-established over 10 post-recovery cycles, and the observation cycle resumes at full frequency. The first post-recovery sample includes a restart flag to indicate that the rolling window was reset and the allocation rate baseline is being re-established.

### Shutdown
- **Cleanup sequence:** (1) Write a final `memory_metrics` sample with a shutdown indicator flag; (2) Close all operating system memory statistics interfaces gracefully; (3) Pre-allocated buffers are not deallocated (managed by the runtime kernel, released at the process level); (4) Signal readiness for shutdown to the kernel
- **Postcondition:** The last written `memory_metrics` sample remains in the State Repository with a shutdown marker; the rolling window buffer and allocation rate baseline in local memory are lost; no memory observation state is preserved across restarts

---

## MODULE QUALITY

### Performance Expectations
- Observation cycle latency: under 10 milliseconds from cycle start to State Repository write completion, leaving at least 490 milliseconds of the 500-millisecond interval for sleep and slack
- State write latency: under 2 milliseconds for writing the `memory_metrics` sample to the State Repository
- Rolling window update latency: under 1 millisecond for circular buffer insertion
- Observation overhead: the monitor's own memory consumption is fixed (pre-allocated buffers only — approximately 16 KB for the rolling window of 60 samples at approximately 256 bytes each, plus the per-cycle buffer); CPU consumption for observation is well within the observation overhead budget defined in RESOURCE_MODEL.md Section 3.3
- Memory footprint: fixed-size, pre-allocated buffers only — the rolling window (60 samples at approximately 256 bytes each = approximately 15 KB), the per-cycle sample buffer (256 bytes), and aggregation accumulators (negligible), for a total fixed footprint of approximately 16 KB

### Reliability
- Observation determinism: given identical OS inputs, the monitor always produces identical normalised metrics, supporting the system-wide determinism invariant INV-DT-001
- Self-paced operation: the monitor is not event-driven and therefore not subject to event loss or delivery failures; it operates on a fixed timer independent of Event Bus or State Repository availability
- Graceful degradation on OS interface failure: the monitor transitions to fallback mode (reduced frequency, estimated values) rather than failing entirely, ensuring that consumers always have at least estimated memory data
- Independence from Memory Manager: the monitor's operation is unaffected by Memory Manager decisions or failures; observation continues even if the Memory Manager is paused or recovering

### Recoverability
- Time to recover after monitor restart: under 100 milliseconds — the monitor reinitialises, reads the total RAM baseline, opens OS interfaces, and writes the first sample within this window
- Time to recover after runtime recovery: under 100 milliseconds — the rolling window is cleared and the first post-recovery sample is written before the first post-recovery pipeline step can be dispatched
- State fidelity: all post-recovery data is current, not restored — ensuring that memory pressure detection and capability estimation are based on actual memory conditions, not stale pre-failure measurements
- Allocation rate baseline recovery: the baseline is re-established within 10 cycles (5 seconds) after recovery; during this period, the allocation rate field is flagged as establishing

### Observability
- The `memory_metrics` state category is readable by any subsystem at any time, providing full transparency into current memory utilisation, swap state, allocation rate, and pressure level
- The rolling window of historical samples is maintained locally for trend computation; derived trend indicators (rate of change of available memory, allocation rate acceleration) are included in the current-state write for consumer convenience
- Every observation cycle produces a versioned, timestamped sample that can be audited through the State Repository's version history
- The memory pressure level provides a compact, consumer-friendly summary of the memory state without requiring each consumer to interpret raw fractions

### Explainability
- Each metric in `memory_metrics` has a clear physical meaning: available RAM fraction directly communicates how much memory headroom exists; swap activity directly indicates whether the system is paging; allocation rate reveals whether memory demand is accelerating
- The pressure level classification is explainable in plain language: "Normal — 65 percent of RAM available, no swap activity"; "Warning — 20 percent of RAM available, swap activity detected"; "Critical — 10 percent of RAM available, sustained swap activity"
- The monitor can report, on request, a summary of recent memory trends: "Available RAM has decreased from 45 percent to 28 percent over the last 30 seconds at an average rate of 0.5 percent per second"

### Extensibility
- New memory metrics (e.g., NUMA node memory distribution, memory bandwidth utilisation, page fault rate) can be added without changing the observation cycle architecture — new OS interface reads are added in sequence within the existing cycle
- Memory pressure thresholds are configurable parameters, allowing deployment-specific tuning of when Warning and Critical levels are triggered
- The pressure level classification algorithm is parameterised — additional pressure indicators (e.g., OOM killer score trends, cgroup memory limits) can be incorporated without modifying the core classification logic
- Additional derived metrics (e.g., memory utilisation rolling average, rate-of-change of pressure level) can be added as extension fields without affecting existing consumers

---

## MODULE FAILURE MODEL

### Failure Types
- **OS interface timeout:** A call to an operating system memory statistics interface does not return within the observation cycle's deadline (10 milliseconds)
- **OS interface unavailability:** An OS interface is permanently unavailable (e.g., platform does not expose swap statistics, memory statistics require elevated privileges)
- **Metric value out of range:** A returned value is outside its defined valid range (e.g., used RAM exceeding total RAM, negative available RAM)
- **Rolling window buffer corruption:** The pre-allocated circular buffer is in an inconsistent state (checksum mismatch detected at cycle start)
- **Observation overhead budget exceeded:** The monitor's own CPU or memory consumption during an observation cycle exceeds the defined budget
- **Allocation rate computation failure:** The current sample's allocated memory counter is lower than the previous sample's counter, producing a negative allocation rate (may indicate OS counter wraparound or reset)

### Detection
- OS interface timeout: detected by a cycle-level timer that monitors the wall-clock duration of each observation cycle; if the cycle exceeds a threshold (default: 10 milliseconds for the OS read phase), the interface is considered timed out for that cycle
- OS interface unavailability: detected at initialisation or on consecutive timeouts — if an interface times out for three consecutive cycles, it is classified as unavailable
- Out-of-range metrics: detected during normalisation — each raw value is validated against its defined range before being written to the sample buffer
- Rolling window corruption: detected via lightweight checksum on the circular buffer, computed at the start of each observation cycle
- Overhead budget exceeded: detected by measuring the CPU time and memory consumed during the observation cycle and comparing against the budget
- Allocation rate computation failure: detected when the difference in allocated memory between consecutive cycles is negative; the allocation rate is set to zero and the anomaly is logged

### Mitigation
- OS interface timeout: the monitor uses the most recent valid value for the affected metric and flags the sample as inferred; no consumer action is triggered based on a single timeout
- OS interface unavailability: the monitor transitions to fallback mode for the affected metric class (e.g., if swap statistics are unavailable, swap fraction is set to the unavailable sentinel and swap activity is set to none); the pressure level classification is adjusted to exclude swap-based triggers
- Out-of-range metrics: the out-of-range value is discarded and replaced with the most recent valid value; three consecutive out-of-range readings from the same OS interface trigger escalation
- Rolling window corruption: the window is reinitialised from a clean pre-allocated spare buffer; the current observation is written as the first entry; a diagnostic log entry is created
- Overhead budget exceeded: the monitor logs a self-diagnostic warning; if the budget is exceeded for three consecutive cycles, the observation frequency is reduced to 1 Hz
- Allocation rate computation failure: the allocation rate is set to zero for the current cycle; normal computation resumes on the next cycle; three consecutive failures trigger escalation

### Escalation
- If an OS interface is unavailable for more than 10 consecutive observation cycles (5 seconds at 2 Hz), the monitor publishes a `FailureDetected` event (through the runtime's self-diagnostic mechanism) with severity DEGRADABLE, identifying the unavailable interface and the affected metric class
- If the rolling window buffer is corrupted more than three times within a one-hour window, the monitor publishes a `FailureDetected` event with severity DEGRADABLE, indicating persistent memory integrity issues
- If the observation overhead budget is exceeded for 10 consecutive cycles despite frequency reduction, the monitor publishes a `FailureDetected` event with severity DEGRADABLE
- If allocation rate computation fails for 10 consecutive cycles, the monitor publishes a `FailureDetected` event with severity DEGRADABLE, and the allocation rate field is set to a sentinel value and flagged as unavailable until a valid computation succeeds
- All escalations are written to the decision log with full context

### Recovery
- OS interface timeout recovery: automatic — the next cycle retries the interface; if successful, the inferred flag is cleared
- OS interface unavailability recovery: the monitor periodically retries the failed interface at a reduced rate (every 10 seconds at 2 Hz operation); if the interface becomes available, full operation resumes and the unavailability flag is cleared
- Out-of-range metric recovery: automatic — three consecutive valid readings clear the anomaly state
- Rolling window buffer recovery: the spare buffer is used; if corruption recurs, the monitor operates without rolling window history (current-state writes only)
- Overhead budget recovery: if the budget is within limits for 10 consecutive cycles at the reduced frequency, the monitor returns to the full 2 Hz observation frequency
- Allocation rate computation recovery: automatic — a single successful computation clears the failure state and resumes normal allocation rate reporting

---

## MODULE EXTENSIBILITY

### Extension Points
- **Metric addition:** New memory metrics (e.g., page fault rate, NUMA node local vs. remote memory access ratio, transparent hugepages utilisation) can be added by extending the `memory_metrics` sample structure and adding the corresponding OS interface read within the existing observation cycle
- **Pressure level thresholds:** Memory pressure thresholds (available RAM fraction, swap activity duration, allocation rate acceleration) are configurable parameters, enabling deployment-specific sensitivity tuning
- **Pressure level classification logic:** The algorithm that maps raw measurements to pressure levels can be extended with additional indicators (e.g., OOM killer proximity, cgroup memory pressure) by adding new entries to the classification rule table
- **Derived metrics:** Additional derived metrics (rolling average of available memory over a configurable window, rate-of-change acceleration threshold crossings) can be added as extension fields without affecting existing consumers
- **Observation frequency configuration:** The observation frequency is a configurable parameter, allowing trade-offs between timeliness and overhead

### Customization Rules
- All extensions that add new metrics must maintain backward compatibility — existing consumers that read the standard set of fields must continue to function unchanged
- New OS interface reads must be added within the existing per-cycle timing budget (10 milliseconds); if a new interface increases cycle latency beyond the target, the observation frequency must be reduced proportionally
- Extensions must preserve the non-allocating invariant: any new metric collection must use pre-allocated or stack-allocated buffers
- Extensions to the pressure level classification logic must preserve the three-level (Normal, Warning, Critical) output — consumers depend on this categorical classification
- Platform-specific extensions must be gated by platform detection; the monitor must degrade gracefully on platforms that do not support the extension

### Future Evolution
- Addition of per-process memory tracking to distinguish runtime memory consumption from system memory consumption, enabling the Memory Manager to make more informed reclamation decisions
- Integration with memory bandwidth monitoring (via hardware performance counters) to detect memory bandwidth saturation as a pressure indicator
- Support for cgroup or container-aware memory observation when the runtime is deployed in a containerised environment
- Predictive memory trend modelling based on rolling window analysis, enabling proactive pressure warnings before thresholds are crossed
- NUMA-node-aware memory observation for multi-socket systems, enabling the Scheduler to make NUMA-aware dispatch decisions

---

## MODULE TESTABILITY

### Verification Objectives
- The monitor correctly reads and normalises RAM utilisation, swap usage, allocation rate, and pressure level from OS interfaces
- The monitor writes structured, versioned, timestamped samples to the `memory_metrics` state category at the correct frequency (2 Hz nominal)
- The rolling window correctly maintains the most recent 60 samples with proper eviction of samples older than 30 seconds
- The non-allocating invariant is maintained across all observation cycles — no heap allocation occurs during operation
- The observation overhead budget is respected — the monitor's own resource consumption stays within defined limits
- Memory pressure level classification correctly reflects the configured thresholds and applies hysteresis (two consecutive cycles at the new level before transition)
- Fallback mode is correctly entered when OS interfaces are unavailable, with appropriate flags set
- The monitor correctly recovers from transient OS interface failures

### Acceptance Criteria
- The `memory_metrics` state category contains a valid write within 1 second of monitor initialisation
- Each sample contains used_ram and available_ram fractions within 0.0–1.0, swap_fraction within 0.0–1.0 or sentinel -1, swap_activity as a valid categorical value, allocation_rate as a non-negative dimensionless value, and memory_pressure_level as one of the three categorical values
- Samples are written at intervals of 500 milliseconds ±10 percent under normal conditions
- When available RAM fraction falls below 30 percent for two consecutive cycles, the pressure level transitions to Warning
- When available RAM fraction falls below 15 percent, the pressure level transitions to Critical
- When OS interfaces return valid data, the normalised metrics match the expected values derived from the raw data
- When SWAP statistics are unavailable, the swap_fraction field contains the unavailable sentinel and swap_activity is set to none
- The rolling window, when inspected, contains exactly 60 samples with monotonically increasing version numbers

### Observable Behaviors
- The `memory_metrics` state category can be polled to observe the current used RAM fraction, available RAM fraction, swap fraction, swap activity, allocation rate, and memory pressure level
- The version number in each `memory_metrics` sample confirms monotonic increase and detects missed writes (version gaps)
- The timestamp field enables measurement of actual observation frequency
- The inferred and estimated flags reveal whether the monitor is operating in fallback mode for any metric class
- The restart flag in post-recovery samples confirms that the rolling window was reset
- The pressure level transitions are observable through the pressure level field, and the hysteresis delay can be confirmed by observing the version counter at transition points

### Runtime Validation
- The Resource Observer (RT-03) independently reads `memory_metrics` and verifies that the pressure level classification is consistent with the raw metric values; an inconsistency (e.g., 10 percent available RAM classified as Normal) triggers an alert
- The Memory Manager (RT-07) reads `memory_metrics` and cross-validates its own allocation tracking against the system-wide available RAM reported by the monitor; a significant discrepancy between the Memory Manager's view of available memory and the monitor's reported available memory may indicate a memory leak or accounting error
- The kernel Resource Observation Aggregation service monitors the Memory Monitor's own resource consumption and reports violations of the overhead budget
- The State Repository's version tracking detects any missed writes — if the version number increments by more than 1, a write cycle was skipped
- The monitor performs a self-consistency check on each cycle: it verifies that (used_fraction + available_fraction) is approximately 1.0 (within a tolerance that accounts for cached/buffered memory), catching platform reporting errors

---

## MODULE TRACEABILITY

### Architecture Source
- SAS v1.0, ARCHITECTURE.md Section 4.1 (Hardware Layer subsystem catalog — Memory Monitor HW-02)
- REFINEMENT_04_HARDWARE_LAYER.md Section 3.3 (Memory Monitor specification — separation from Memory Manager, output schema, independence principle)
- REFINEMENT_04_HARDWARE_LAYER.md Section 3.2 (Capability Model — consumers of memory metrics for estimation)

### Blueprint Source
- SBRC v1.0, SYSTEM_BLUEPRINT_SUMMARY.md Section 6 (State categories — `memory_metrics` owned by Memory Monitor, ephemeral, rolling window)
- STATE_FLOW.md Section 3 (State categories — `memory_metrics` writer, layer, persistence, scope), Section 5.1 (Hardware Metrics State — memory metrics state transition example)
- RESOURCE_MODEL.md Section 2.2 (RAM resource type — metrics, pressure levels, adaptation triggers, recovery conditions)

### Runtime Source
- RESOURCE_MODEL.md Section 3.1 (Observation frequency — RAM at 2 Hz), Section 3.3 (Observation overhead budget — RAM maximum 0.1 percent of total RAM per cycle, pre-allocated buffers), Section 3.4 (Accuracy guarantees — RAM utilisation within 2 percent)
- RUNTIME_INVARIANTS.md INV-RS-001 (Resource Observation Never Allocates Resources — the monitor's non-allocating constraint enforced by pre-allocated buffer design)
- OEDEO_RUNTIME.md — the Memory Monitor operates in a continuous Observe phase, independent of runtime-layer OEDEO cycles
- RESOURCE_MODEL.md Section 9.5 (Relationship with MEMORY_MODEL.md — the Memory Manager operates within the Resource Model's RAM framework)

### Research Objectives
- Research Contribution 2: Hardware-Aware Execution Strategy — the Memory Monitor provides the fundamental memory observation data that enables the Capability Model to determine the execution envelope and the Memory Manager to govern allocations within hardware constraints

### Quality Attributes
- Reliability — deterministic, self-paced observation supports the determinism guarantee (QA-RL-01); independence from the Memory Manager makes the monitor resilient to runtime-layer failures
- Recoverability — rapid reinitialisation after restart (under 100 milliseconds) supports the recoverability guarantee (QA-RC-01); non-persistent state eliminates stale-data recovery failures
- Transparency — observable `memory_metrics` state with explicit pressure level classification supports the transparency guarantee (QA-TR-01)
- Portability — operating system interface abstraction and dimensionless fraction normalisation support the portability guarantee (QA-PO-01)
