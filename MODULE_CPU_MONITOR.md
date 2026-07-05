# MODULE: HW-01 CPU Monitor

## MODULE OVERVIEW

### Purpose
The CPU Monitor (HW-01) is the authoritative source of real-time CPU resource observations in the Autonomous Learning Runtime. It provides continuous, non-allocating measurements of CPU utilisation (system-wide and per-core), operating frequency relative to base, thread and logical processor capacity, and thermal state. These measurements form the foundation for CPU capability estimation, resource pressure detection, scheduler dispatch decisions, and degradation triggering. Every subsystem that needs to understand how much computational headroom is available — the Capability Model, Resource Observer, Execution Engine, and Scheduler — depends on the data that the CPU Monitor writes to the State Repository. The monitor operates under strict architectural constraints: it never allocates the resources it measures, it never prescribes actions based on its measurements, and it respects the bounded observation frequency and overhead budgets defined in the Resource Model.

### Scope
The CPU Monitor covers the continuous sampling of system-wide CPU utilisation, per-core utilisation when the operating system provides per-core data, current operating frequency of each core relative to its base and maximum rated frequency, the count and availability of logical processors (thread capacity), thermal throttling status and thermal state indicators (nominal, elevated, throttling, critical), and the detection of CPU saturation events. The module encompasses the writing of normalised metrics to the `cpu_metrics` state category, the maintenance of a rolling window of historical samples for trend analysis, and the self-monitoring of its own observation overhead to remain within budget.

### Responsibilities
- Sample system-wide CPU utilisation at the configured observation frequency (1 Hz nominal)
- Sample per-core utilisation where the operating system provides per-core measurement capability
- Measure current operating frequency per core and compute the ratio to base and maximum rated frequencies
- Monitor thermal throttling status through operating system thermal indicators or frequency-based inference
- Track logical processor count and availability (online/offline status, affinity restrictions)
- Detect CPU saturation conditions — sustained utilisation above defined thresholds that indicate the CPU is the constraining resource
- Write structured `cpu_metrics` observations to the State Repository with versioned, timestamped entries
- Maintain a rolling window of recent samples for trend and rate-of-change computation
- Operate exclusively with pre-allocated, fixed-size observation buffers to satisfy the non-allocating observation invariant (INV-RS-001)
- Self-monitor observation overhead to remain within the defined budget of 1 percent of a single core per observation cycle

### Non-Responsibilities
- Does NOT allocate, reserve, or schedule CPU resources — observation is read-only
- Does NOT make degradation, throttling, or adaptation decisions — those belong to the Capability Model, Execution Engine, and Resource Observer
- Does NOT control CPU frequency, power state, or thermal management — those are operating system responsibilities
- Does NOT manage thread pools, process affinity, or scheduler configuration
- Does NOT predict future CPU utilisation or provide performance forecasts — it reports current and historical measurements only

---

## MODULE BOUNDARIES

### Inputs
- Operating system CPU statistics interfaces providing system-wide and per-core utilisation data as fraction-of-total or percentage values over a sampling interval
- Operating system frequency scaling interfaces providing current per-core frequency, base frequency, and maximum turbo frequency
- Operating system thermal monitoring interfaces providing CPU temperature, throttling status, and thermal design power headroom indicators
- Operating system processor topology information providing logical processor count, core count, and thread count
- Pre-allocated, fixed-size buffer memory for storing sample data — allocated once at module initialisation, never reallocated during operation

### Outputs
- `cpu_metrics` state category written to the State Repository, containing: system-wide utilisation percentage, per-core utilisation array (where available), current frequency ratio per core (dimensionless), thermal state indicator (nominal, elevated, throttling, critical), logical processor count and online count, saturation flag (boolean indicating sustained utilisation above threshold), observation timestamp, and version number
- The `cpu_metrics` rolling window — a fixed-size circular buffer of recent samples maintained in pre-allocated memory, used for trend computation and rate-of-change detection by downstream consumers (this is stored locally, not in the State Repository)

### Dependencies
- HW-05 Hardware Profiler — provides baseline CPU parameters at startup: core count, thread count, base frequency, maximum turbo frequency, cache sizes, thermal design power rating. These baselines are read once and used to normalise all subsequent measurements.
- Operating system kernel interfaces — for CPU utilisation, frequency, and thermal data. The monitor abstracts these behind a thin platform-adaptation layer but does not delegate measurement logic to external libraries or services.

### Dependents
- KE-01 Capability Model — reads `cpu_metrics` to compute the CPU dimension score for capability estimation
- RT-03 Resource Observer — reads `cpu_metrics` to detect CPU pressure levels (Normal, Warning, Critical) and publishes `ResourcePressure` events when thresholds are crossed
- RT-02 Scheduler — reads `cpu_metrics` to determine whether sufficient CPU headroom exists to dispatch a new step
- RT-04 Execution Engine — reads `cpu_metrics` when evaluating whether CPU degradation (precision reduction, thread count reduction) is necessary
- UL-02 Workspace Manager — reads `cpu_metrics` for user-facing CPU status indicators and resource visualisation

---

## MODULE STATE

### Owned State
- `cpu_metrics` — the state category that carries all CPU observation data. Written exclusively by the CPU Monitor. The state includes the full set of measured metrics (utilisation, frequency, thermal state, thread capacity, saturation flag) plus metadata (observation timestamp, version number). The state is ephemeral: each new write supersedes the previous version, and old versions are evicted from the rolling window on a time-based or count-based schedule. The rolling window is the last 60 samples at 1-second intervals, providing a 60-second history for trend analysis.

### Observed State
- The CPU Monitor does not read any state categories from other modules. All of its inputs come directly from operating system interfaces, not from the State Repository. This independence ensures that CPU observation is not affected by State Repository latency or availability.

### Transient State
- Per-cycle sample buffer — a single pre-allocated data structure into which the current observation is written before being committed to the State Repository. This buffer is reused every cycle and never persists beyond a single observation.
- Rolling window — a fixed-size circular buffer of historical `cpu_metrics` samples maintained in pre-allocated memory. The window holds the most recent samples (default: 60 samples at 1-second intervals). It is used to compute rolling averages, rates of change, and trend indicators. The window is transient: it exists only while the monitor is active and is lost on shutdown.
- Aggregation accumulators — intermediate values used during sample processing (e.g., accumulating per-core utilisation into system-wide averages, computing frequency ratios from raw frequency reads). These are stack-allocated per cycle and discarded after the state write completes.

### Persistent State
- The CPU Monitor does not own any persistent state. All CPU metrics are ephemeral. No observation data survives a monitor restart or a system reboot. This design ensures that stale or obsolete CPU data is never used after a restart and that the monitor always begins with a clean observation window.

### State Guarantees
- Ephemeral TTL: each `cpu_metrics` sample has a defined time-to-live within the rolling window (default 60 seconds). Samples beyond the TTL are evicted and are no longer available for trend computation. The current-state write (the most recent observation) has no TTL but is superseded by the next write.
- Version monotonicity: each write to `cpu_metrics` increments a per-session version counter; versions are sequential and never repeat.
- Atomic write: the entire set of metrics for a single observation cycle is written atomically; no consumer ever sees a partial or interleaved observation.
- Non-allocating: the monitor guarantees that no memory allocation occurs during observation. All buffers are pre-allocated at initialisation.
- Bounded write frequency: the monitor writes at a maximum of 1 Hz, respecting the observation frequency budget defined in RESOURCE_MODEL.md Section 3.1.

---

## MODULE EVENTS

### Produced Events
- The CPU Monitor does not directly publish events. It writes its observations to the `cpu_metrics` state category, which is then read by the Resource Observer (RT-03). The Resource Observer is responsible for evaluating the data against pressure thresholds and publishing `ResourcePressure` events when thresholds are crossed. This separation of concerns — the monitor writes data, the observer evaluates and notifies — follows the architectural principle that monitors are pure sensors and event publication belongs to evaluation subsystems.

### Consumed Events
- The CPU Monitor does not subscribe to any events. It operates on a fixed observation cycle (1 Hz) and is not triggered by events from other subsystems. It does not respond to `ResourcePressure` events, `CapabilityUpdated` events, or any lifecycle events. Its operation is entirely self-paced and independent of runtime state.

### Event Guarantees
- Not applicable — the CPU Monitor neither produces nor consumes events. All interaction with other modules occurs through the State Repository (the monitor writes `cpu_metrics`) and through direct operating system interface reads (the monitor's inputs).

---

## MODULE CONTRACTS

### Runtime Contracts
- The CPU Monitor completes every observation cycle within a bounded time window that is a fraction of the 1-second observation interval; the cycle must complete with sufficient margin to avoid backpressure
- The monitor never blocks or delays the observation cycle due to State Repository write contention; if the State Repository is temporarily unavailable, the sample is retained in the local rolling window and written on the next successful cycle
- The monitor operates at exactly 1 Hz nominal frequency under normal conditions, with the understanding that the actual frequency may vary by up to 10 percent due to operating system scheduler jitter
- The monitor does not read its own writes — it never reads `cpu_metrics` from the State Repository, consistent with INV-ST-003

### Quality Contracts
- CPU utilisation accuracy: within 5 percentage points of the true utilisation over the observation window, per the accuracy guarantee in RESOURCE_MODEL.md Section 3.4
- Frequency measurement accuracy: within 2 percent of the true operating frequency as reported by the operating system frequency scaling driver
- Thermal state correctness: the thermal state indicator correctly reflects the most recent thermal event reported by the operating system; false positives (reporting throttling when not throttling) are architecturally prevented by requiring two consecutive throttling indicators before transitioning to the throttling state
- Observation overhead: the monitor consumes no more than 1 percent of a single core per observation cycle, per the observation overhead budget in RESOURCE_MODEL.md Section 3.3
- Rolling window consistency: all samples in the rolling window are strictly ordered by observation timestamp; no sample is ever inserted out of order or duplicated

### Failure Contracts
- If the operating system fails to provide utilisation data for a cycle (e.g., kernel interface timeout), the monitor writes a sample with utilisation set to the most recent valid value and flags the sample as inferred; three consecutive failed reads trigger a `FailureDetected` event (published by the monitor's self-diagnostic logic)
- If frequency data is unavailable, the monitor uses the baseline frequency from the Hardware Profiler and writes the sample with a frequency-ratio-indicator flag set to default
- If thermal data is unavailable, the monitor assumes nominal thermal state and flags the thermal indicator as unknown
- If the pre-allocated rolling window buffer becomes corrupted (detected via checksum on each cycle), the monitor reinitialises the window from a clean pre-allocated spare buffer, loses the window history, and continues operation with a fresh window

### Interaction Contracts
- The CPU Monitor writes to `cpu_metrics` and only to `cpu_metrics` — it never writes to any other state category
- The monitor reads the CPU baseline parameters from the Hardware Profiler's initial write to the `capability` state category exactly once at startup; it does not re-read these parameters during operation
- The monitor does not communicate with any other module through direct calls, shared memory outside the State Repository, or any mechanism other than State Repository writes and operating system interface reads

---

## MODULE LIFECYCLE

### Initialization
- **Startup precondition:** The Hardware Profiler (HW-05) has completed its initial hardware scan and written baseline CPU parameters (core count, thread count, base frequency, maximum frequency, TDP) to the `capability` state category
- **Sequence:** (1) Allocate fixed-size rolling window buffer and per-cycle sample buffer using pre-allocated memory; (2) Read CPU baseline parameters from `capability` state; (3) Open operating system interfaces for utilisation, frequency, and thermal data; (4) Validate that all interfaces are responsive by performing one trial read; (5) Write an initial `cpu_metrics` sample with utilisation set to idle baseline (near zero) and all other fields populated from the first valid OS read; (6) Begin the periodic observation cycle
- **Error handling:** If the OS interfaces are unavailable at startup (e.g., insufficient permissions, unsupported platform), the monitor writes a single sample with all metrics set to sentinel values (utilisation = 0, frequency ratio = 1.0, thermal state = nominal, thread count = 1) and flags all fields as estimated; the monitor enters a fallback mode where it samples at reduced frequency (0.2 Hz) and retries the OS interfaces on each cycle

### Active
- In steady-state operation, the CPU Monitor executes a fixed observation cycle at 1 Hz. Each cycle: (1) Reads utilisation data from OS interfaces (system-wide and per-core); (2) Reads current frequency per core from OS frequency scaling interfaces; (3) Reads thermal throttling status from OS thermal interfaces; (4) Computes normalised metrics (utilisation fractions, frequency ratios, thermal state classification, saturation flag); (5) Writes the complete sample to the rolling window buffer; (6) Writes the current-state metrics to the `cpu_metrics` state category in the State Repository; (7) Checks its own observation overhead budget and logs a self-diagnostic warning if the budget was exceeded. The cycle then sleeps for the remainder of the 1-second interval.

### Paused
- When the runtime enters a paused state (user pause or system pause), the CPU Monitor continues its observation cycle at a reduced frequency (0.2 Hz instead of 1 Hz). Continuing to monitor during pause is necessary because CPU conditions can change while the runtime is suspended (background processes may start or stop, thermal conditions may change). The reduced frequency conserves observation overhead while maintaining awareness. When the runtime resumes, the monitor returns to 1 Hz observation.

### Recovery
- After a checkpoint restoration or runtime recovery, the CPU Monitor does NOT restore any state from the checkpoint. It reinitialises from scratch: the rolling window is cleared, a fresh baseline read of CPU parameters is performed from the `capability` state, and the observation cycle resumes at full frequency. The first post-recovery sample includes a restart flag to indicate that the rolling window was reset. This ensures that recovery always operates on current CPU data, not stale pre-failure measurements.

### Shutdown
- **Cleanup sequence:** (1) The CPU Monitor writes a final `cpu_metrics` sample with a shutdown indicator flag; (2) All operating system interfaces are closed gracefully; (3) Pre-allocated buffers are not deallocated (they are managed by the runtime kernel and released at the process level); (4) The monitor signals readiness for shutdown to the kernel
- **Postcondition:** The last written `cpu_metrics` sample remains in the State Repository with a shutdown marker; the rolling window buffer in local memory is lost; no CPU observation state is preserved across restarts

---

## MODULE QUALITY

### Performance Expectations
- Observation cycle latency: under 10 milliseconds from cycle start to State Repository write completion, leaving at least 990 milliseconds of the 1-second interval for sleep and slack
- State write latency: under 2 milliseconds for writing the `cpu_metrics` sample to the State Repository
- Rolling window update latency: under 1 millisecond for circular buffer insertion
- CPU utilisation for observation: within the 1 percent of a single core budget defined in RESOURCE_MODEL.md Section 3.3
- Memory footprint: fixed-size, pre-allocated buffers only — the rolling window of 60 samples, each of approximately 256 bytes, plus the per-cycle sample buffer of the same size, for a total fixed footprint of approximately 16 KB

### Reliability
- Observation determinism: given identical OS inputs, the monitor always produces identical normalised metrics, supporting the system-wide determinism invariant INV-DT-001
- Self-paced operation: the monitor is not event-driven and therefore not subject to event loss or delivery failures; it operates on a fixed timer independent of Event Bus or State Repository availability
- Graceful degradation on OS interface failure: the monitor transitions to fallback mode (reduced frequency, estimated values) rather than failing entirely, ensuring that consumers always have at least estimated CPU data

### Recoverability
- Time to recover after monitor restart: under 100 milliseconds — the monitor reinitialises, reads baseline parameters, opens OS interfaces, and writes the first sample within this window
- Time to recover after runtime recovery: under 100 milliseconds — the rolling window is cleared and the first post-recovery sample is written before the first post-recovery pipeline step can be dispatched
- State fidelity: all post-recovery data is current, not restored — ensuring that capability and scheduling decisions are based on actual CPU conditions

### Observability
- The `cpu_metrics` state category is readable by any subsystem at any time, providing full transparency into current CPU utilisation, frequency, thermal state, and thread capacity
- The rolling window of historical samples is not exposed through the State Repository (it is maintained locally), but trend-derived metrics (rolling average, rate of change) can be included in the current-state write for consumer convenience
- Every observation cycle produces a versioned, timestamped sample that can be audited through the State Repository's version history

### Explainability
- The CPU Monitor's output is inherently explainable: each metric (utilisation percentage, frequency ratio, thermal state) has a clear physical meaning that can be presented to a user without specialised knowledge
- The monitor can report, on request, the current CPU state in plain language: "CPU is operating at 45 percent utilisation across 8 logical processors at 3.2 GHz with nominal thermal state"
- The observation overhead budget and frequency are also explainable: "CPU Monitor samples once per second, consuming less than 1 percent of one core"

### Extensibility
- New CPU metrics can be added to the `cpu_metrics` sample structure without changing the observation cycle architecture — new OS interface reads are added in sequence within the existing cycle
- The observation frequency is configurable (parameter, not code), allowing different deployments to trade off timeliness against overhead
- The thermal state classification logic (which raw thermal indicators map to which categorical state) is parameterised, enabling platform-specific thermal profiles
- Additional per-core metrics (e.g., cache miss rates, branch mispredictions) can be added as extension fields without affecting existing consumers

---

## MODULE FAILURE MODEL

### Failure Types
- **OS interface timeout:** A call to an operating system interface (utilisation, frequency, or thermal) does not return within the observation cycle's deadline
- **OS interface unavailability:** An operating system interface is permanently unavailable (e.g., platform does not support per-core frequency reporting, thermal monitoring requires elevated privileges)
- **Metric value out of range:** A returned metric value is outside its defined valid range (e.g., utilisation exceeding 100 percent, negative thread count)
- **Rolling window buffer corruption:** The pre-allocated circular buffer is detected to be in an inconsistent state (checksum mismatch)
- **Observation overhead budget exceeded:** The monitor's own CPU consumption during an observation cycle exceeds the defined budget of 1 percent of a single core

### Detection
- OS interface timeout: detected by a cycle-level timer that monitors the wall-clock duration of each observation cycle; if the cycle exceeds a threshold (default: 50 milliseconds for an OS read), the interface is considered timed out for that cycle
- OS interface unavailability: detected at initialisation or on consecutive timeouts — if an interface times out for three consecutive cycles, it is classified as unavailable
- Out-of-range metrics: detected during normalisation — each raw value is validated against its defined range before being written to the sample buffer
- Rolling window corruption: detected via a lightweight checksum on the circular buffer, computed at the start of each observation cycle
- Overhead budget exceeded: detected by measuring the CPU time consumed during the observation cycle and comparing it against the budget

### Mitigation
- OS interface timeout: the monitor uses the most recent valid value for the affected metric and flags the sample as inferred for that metric; no consumer action is taken based on a single timeout
- OS interface unavailability: the monitor transitions to fallback mode for the affected metric class (e.g., if per-core frequency is unavailable, the monitor reports frequency as the baseline ratio and flags all frequency fields as estimated)
- Out-of-range metrics: the out-of-range value is discarded and replaced with the most recent valid value; three consecutive out-of-range readings from the same interface trigger escalation
- Rolling window corruption: the window is reinitialised from a clean pre-allocated spare buffer; the current observation is written as the first entry; a diagnostic log entry is created
- Overhead budget exceeded: the monitor logs a self-diagnostic warning and, if the budget is exceeded for three consecutive cycles, reduces its observation frequency to 0.5 Hz

### Escalation
- If an OS interface is unavailable for more than 10 consecutive observation cycles, the monitor publishes a `FailureDetected` event (through the runtime's self-diagnostic mechanism) with severity DEGRADABLE, identifying the unavailable interface and the affected metric class
- If the rolling window buffer is corrupted more than three times within a one-hour window, the monitor publishes a `FailureDetected` event with severity DEGRADABLE, indicating persistent memory integrity issues
- If the observation overhead budget is exceeded for 10 consecutive cycles despite frequency reduction, the monitor publishes a `FailureDetected` event with severity DEGRADABLE, as the overhead budget violation indicates a systemic issue
- All escalations are written to the decision log with full context

### Recovery
- OS interface timeout recovery: automatic — the next cycle retries the interface; if successful, the inferred flag is cleared
- OS interface unavailability recovery: the monitor periodically retries the failed interface at a reduced rate (every 30 seconds); if the interface becomes available again, the monitor resumes full operation and clears the unavailability flag
- Out-of-range metric recovery: automatic — three consecutive valid readings clear the anomaly state
- Rolling window buffer recovery: the spare buffer is used; if corruption is persistent, the monitor transitions to a mode without rolling window history (current-state writes only)
- Overhead budget recovery: if the budget is within limits for 10 consecutive cycles at the reduced frequency, the monitor returns to the full 1 Hz observation frequency

---

## MODULE EXTENSIBILITY

### Extension Points
- **Metric addition:** New CPU metrics (e.g., instruction-level counters, cache hit rates, memory controller utilisation) can be added by extending the `cpu_metrics` sample structure and adding the corresponding OS interface read within the existing observation cycle
- **Observation frequency configuration:** The observation frequency is a configurable parameter, allowing deployment-specific tuning between timeliness and overhead
- **Per-core metric granularity:** The set of per-core metrics (currently utilisation and frequency) can be extended without architectural change
- **Thermal state classification table:** The mapping from raw thermal indicators to categorical thermal states is parameterised, allowing platform-specific calibration
- **Saturation detection thresholds:** The utilisation threshold at which the saturation flag is set is configurable, allowing different definitions of "saturated" for different deployment contexts

### Customization Rules
- All extensions that add new metrics must maintain backward compatibility — existing consumers that read the standard set of fields must continue to function unchanged
- New OS interface reads must be added within the existing per-cycle timing budget; if a new interface increases cycle latency beyond the 10-millisecond target, the observation frequency must be reduced proportionally
- Extensions must preserve the non-allocating invariant: any new metric collection must use pre-allocated or stack-allocated buffers
- Platform-specific extensions must be gated by platform detection; the monitor must degrade gracefully on platforms that do not support the extension

### Future Evolution
- Addition of per-process CPU consumption tracking to distinguish runtime CPU usage from system CPU usage
- Integration with hardware performance counters (PMCs) for low-level profiling of instruction throughput and cache efficiency
- Support for heterogeneous CPU architectures (big.LITTLE, hybrid x86) with separate metric tracking for performance and efficiency cores
- Predictive utilisation modelling based on rolling window trends, enabling proactive rather than reactive capability adjustments
- NUMA-node-aware utilisation tracking for multi-socket systems

---

## MODULE TESTABILITY

### Verification Objectives
- The monitor correctly reads and normalises CPU utilisation, frequency, thermal state, and thread capacity from OS interfaces
- The monitor writes structured, versioned, timestamped samples to the `cpu_metrics` state category at the correct frequency
- The rolling window correctly maintains the most recent N samples with proper eviction of old samples
- The non-allocating invariant is maintained across all observation cycles — no heap allocation occurs during operation
- The observation overhead budget is respected — CPU consumption of the monitor itself stays within 1 percent of a single core
- Fallback mode is correctly entered when OS interfaces are unavailable, and the inferred/estimated flags are correctly set
- The monitor correctly recovers from transient OS interface failures

### Acceptance Criteria
- The `cpu_metrics` state category contains a valid write within 2 seconds of monitor initialisation
- Each sample contains utilisation within 0–100, frequency ratio within 0.0–2.0, thermal state as one of the four categorical values, and thread count as a positive integer
- Samples are written at intervals of 1 second ±10 percent under normal conditions
- When OS interfaces return valid data, the normalised metrics match the expected values derived from the raw data
- When an OS interface times out, the sample uses the most recent valid value with the inferred flag set
- The monitor's own CPU consumption, measured over a 60-second window, does not exceed 1 percent of a single core
- The rolling window, when inspected, contains exactly 60 samples, each with a monotonically increasing version number

### Observable Behaviors
- The `cpu_metrics` state category can be polled to observe the current utilisation, frequency ratio, thermal state, thread count, and saturation flag
- The version number in each `cpu_metrics` sample confirms monotonic increase and detection of missed writes (version gaps indicate write failures)
- The timestamp field in each sample enables measurement of actual observation frequency
- The inferred/estimated flags in each sample reveal whether the monitor is operating in fallback mode for any metric class
- The restart flag in post-recovery samples confirms that the rolling window was reset

### Runtime Validation
- The Resource Observer (RT-03) independently reads `cpu_metrics` and verifies that the utilisation value is within the valid range; out-of-range values trigger an alert
- The kernel Resource Observation Aggregation service (per RUNTIME_KERNEL.md Section 5.4) monitors the CPU Monitor's own CPU consumption and reports violations of the overhead budget
- The State Repository's version tracking detects any missed writes — if the version number increments by more than 1, a write cycle was skipped, and the kernel logs a diagnostic
- The monitor performs a self-consistency check on each cycle: it verifies that the sum of per-core utilisation does not exceed (core count × 100 percent), catching platform reporting errors

---

## MODULE TRACEABILITY

### Architecture Source
- SAS v1.0, ARCHITECTURE.md Section 4.1 (Hardware Layer subsystem catalog — CPU Monitor HW-01)
- REFINEMENT_04_HARDWARE_LAYER.md Section 3.4 (CPU Monitor specification — responsibilities, output schema, consumers)

### Blueprint Source
- SBRC v1.0, SYSTEM_BLUEPRINT_SUMMARY.md Section 6 (State categories — `cpu_metrics` owned by CPU Monitor, ephemeral, rolling window)
- STATE_FLOW.md Section 3 (State categories — `cpu_metrics` writer, layer, persistence, scope), Section 5.1 (Hardware Metrics State — example of `memory_metrics` state transition, parallel for `cpu_metrics`)
- RESOURCE_MODEL.md Section 2.1 (CPU resource type — metrics, pressure levels, adaptation triggers, recovery conditions)

### Runtime Source
- RESOURCE_MODEL.md Section 3.1 (Observation frequency — CPU at 1 Hz), Section 3.3 (Observation overhead budget — CPU maximum 1 percent of a single core), Section 3.4 (Accuracy guarantees — CPU utilisation within 5 percentage points)
- RUNTIME_INVARIANTS.md INV-RS-001 (Resource Observation Never Allocates Resources — the monitor's non-allocating constraint)
- OEDEO_RUNTIME.md — the CPU Monitor operates in a continuous Observe phase, independent of the OEDEO cycles of runtime-layer subsystems

### Research Objectives
- Research Contribution 2: Hardware-Aware Execution Strategy — the CPU Monitor provides the fundamental CPU observation data that enables the Capability Model to produce hardware-aware execution envelopes

### Quality Attributes
- Reliability — deterministic, self-paced observation supports the determinism guarantee (QA-RL-01); the monitor's OS interface independence from runtime state makes it resilient to runtime failures
- Recoverability — rapid reinitialisation after restart supports the recoverability guarantee (QA-RC-01); non-persistent state eliminates stale-data recovery failures
- Transparency — observable `cpu_metrics` state supports the transparency guarantee (QA-TR-01)
- Portability — operating system interface abstraction supports the portability guarantee (QA-PO-01); platform-specific code is isolated behind the adaptation layer
