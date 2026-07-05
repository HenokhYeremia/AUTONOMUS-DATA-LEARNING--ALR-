# MODULE: GPU Abstraction (HW-03)

## MODULE OVERVIEW

### Purpose
Abstract and standardize GPU hardware discovery and status reporting across heterogeneous GPU vendors and architectures, providing a unified capability representation to the rest of the system.

### Scope
Covers detection of GPU presence, enumeration of device properties (memory capacity, compute capability, driver version), thermal and power state observation, and propagation of hardware change notifications. Does not extend to GPU kernel execution, memory allocation, or compute scheduling.

### Responsibilities
- Detect available GPU devices on the host system
- Enumerate GPU memory capacity (total, used, available) per device
- Report compute capability version and architecture family (e.g., Ampere, Hopper, RDNA)
- Observe thermal state (junction temperature, throttling status)
- Observe power state (current draw, power limit, PCIe link state)
- Expose a standardized capability record for each GPU device
- Emit a hardware-changed event when GPU status transitions
- Provide GPU health and presence information to consumers without exposing vendor-specific APIs

### Non-Responsibilities
- Does not execute or dispatch GPU compute kernels
- Does not perform GPU memory allocation or management
- Does not schedule workloads across GPU devices
- Does not install or update GPU drivers
- Does not persist GPU metrics across system reboots

---

## MODULE BOUNDARIES

### Inputs
- System device enumeration events (plug-and-play notifications)
- Periodic thermal and power sensor readings (via OS-provided interfaces)
- Driver version strings and capability reports from GPU driver user-mode libraries
- PCIe topology information from the operating system

### Outputs
- `gpu_metrics` — structured record set containing per-device GPU state (memory, compute capability, temperature, power, driver version, architecture family)
- `HardwareChanged` event — emitted when any GPU device is added, removed, or experiences a state transition (e.g., thermal throttling, driver failure)
- Health status indicator (healthy / degraded / unavailable) for each enumerated device

### Dependencies
- Operating system device enumeration services (e.g., PCI device tree, devfs)
- GPU driver user-mode runtime libraries (version-specific, vendor-supplied)
- System power management interface (ACPI, power model)

### Dependents
- Capability Model (consumes gpu_metrics to populate hardware capability inventory)
- Scheduler (consumes gpu_metrics to make placement and partitioning decisions)
- Hardware Profiler (HW-05) (uses GPU abstraction during baseline profiling)
- Monitoring and alerting subsystem (consumes health status and events)

---

## MODULE STATE

### Owned State
- `gpu_metrics` — ephemeral record set mapping device identifiers to GPU capability and health data; rebuilt on each detection cycle or event notification

### Observed State
- GPU driver presence and version
- OS device enumeration table
- Thermal and power sensor readings exposed by the OS or driver
- PCIe link status and negotiated speed

### Transient State
- In-flight sensor sample aggregation during a single observation window
- Internal cache of previous metrics for change detection (deltas)
- Device enumeration lock while scanning for hardware changes

### Persistent State
- None. All GPU metrics are ephemeral and reconstructed on every boot or device change event.

### State Guarantees
- `gpu_metrics` is eventually consistent with physical device state within one observation cycle (bounded by sensor polling interval)
- Absent a `HardwareChanged` event, consumers may assume the previously delivered metrics remain valid
- If a GPU device becomes unresponsive, its health status is set to `unavailable` within two consecutive failed observation cycles
- Stale or unavailable devices are explicitly marked; no silent eviction from the metric set

---

## MODULE EVENTS

### Produced Events
- `HardwareChanged` — raised when GPU device presence or capability state changes; payload includes the affected device identifier(s) and the nature of the change (added, removed, degraded, recovered)

### Consumed Events
- System device arrival/removal notifications (operating system-level)
- Power state transition notifications (e.g., suspend/resume, PCIe link state change)

### Event Guarantees
- `HardwareChanged` is delivered at most once per distinct state transition (idempotent within a window)
- Events are serialized per device; concurrent transitions on independent devices produce separate events
- Events are not persisted; consumers that miss an event can poll gpu_metrics on next interaction

---

## MODULE CONTRACTS

### Runtime Contracts
- Observation cycle completes within 500 ms under normal system load
- Sensor polling does not block the calling consumer for longer than the configured timeout
- GPU capability records are immutable once published within a single observation epoch

### Quality Contracts
- GPU detection accuracy: 100% of devices visible to the OS are reported
- Memory capacity reporting is accurate to within the driver-reported value ±1 MB
- Thermal state reporting granularity: at least junction temperature in degrees Celsius
- False positive rate for health status transitions: less than 0.1% under stable conditions

### Failure Contracts
- If a GPU driver interface is unavailable, the module degrades gracefully by marking affected devices as `unavailable` and continuing to report only static properties
- If the OS device enumeration fails, the module retries up to three times with exponential backoff before emitting a `HardwareChanged` event with an empty device set
- A single unresponsive GPU does not block enumeration or reporting of other GPUs

### Interaction Contracts
- All capability records are read-only from the consumer perspective
- Consumers must not cache gpu_metrics beyond the producer-defined staleness interval
- HardwareChanged event handlers must not block the observation cycle; handlers are invoked asynchronously

---

## MODULE LIFECYCLE

### Initialization
- Enumerate all GPU devices visible to the operating system
- Probe each device for driver availability, memory capacity, compute capability, and initial thermal state
- Construct the initial gpu_metrics record set
- Register for OS device arrival, removal, and power event notifications
- Publish the initial metrics set and emit a `HardwareChanged` event reflecting the initial device population

### Active
- Run periodic lightweight observation cycles at a configured interval (default: 5 seconds)
- Poll thermal and power sensors on each cycle
- Compare current readings against previous values; detect state transitions
- Update gpu_metrics and emit `HardwareChanged` events on meaningful state changes
- Respond to consumer queries for current GPU metrics

### Paused
- Stop sensor polling and event emission; retain last known gpu_metrics as a frozen snapshot
- OS event notifications are queued but not processed until resumed
- Consumers continue to read the frozen metrics; no staleness warning is issued

### Recovery
- Resume sensor polling and OS event processing
- Perform a full re-enumeration of GPU devices; rebuild gpu_metrics from scratch
- Emit a `HardwareChanged` event reflecting the current device population and state, regardless of whether changes occurred during the paused period
- Return to Active state

### Shutdown
- Unregister from all OS event notifications
- Release all driver library handles and sensor interfaces
- Discard gpu_metrics; no final event is emitted
- Permit pending consumer queries to complete before the module unloads

---

## MODULE QUALITY

### Performance Expectations
- Steady-state observation cycle: under 200 ms wall-clock time
- Initial enumeration of up to 8 GPU devices: under 2 seconds
- Event emission latency: under 50 ms from detection to publication
- Memory footprint: under 10 MB for metrics storage and internal buffers

### Reliability
- Graceful degradation when individual GPU drivers are unavailable; unaffected devices continue to be reported
- Observation cycle continues despite transient sensor read failures (retry on next cycle)
- Module startup is deterministic regardless of GPU presence (zero-GPU configuration is valid)

### Recoverability
- After a driver crash or device removal, the affected GPU is marked unavailable within two cycles; the module remains operational for all other devices
- If the module itself enters an inconsistent state, a reset signal from the lifecycle manager triggers a fresh enumeration and re-initialization

### Observability
- Exposes a health endpoint per GPU device (healthy / degraded / unavailable)
- Logs every GPU state transition with device identifier, previous state, and new state
- Logs observation cycle duration, sensor query success/failure count, and cumulative enumeration time
- All logs are structured and include a module identifier and timestamp

### Explainability
- Capability records include a `source` field identifying the interface used (e.g., driver version, OS enumeration, sensor path)
- Any degraded or unavailable state includes a `reason` string (e.g., "driver not loaded", "sensor timeout", "thermal threshold exceeded")
- Consumers can trace the origin of every metric value to a specific observation event or enumeration path

### Extensibility
- Additional GPU properties (e.g., memory bandwidth, NVLink topology, MIG configuration) can be added as new fields to the capability record without changing the observation contract
- New GPU vendors or architectures can be supported by adding a vendor-specific probe handler behind the standardized interface
- Sensor polling strategies are replaceable (e.g., fixed interval, adaptive, event-driven) without affecting metric consumers

---

## MODULE FAILURE MODEL

### Failure Types
- GPU device becomes unresponsive or is removed from the system
- GPU driver user-mode library fails to initialize or returns errors
- Sensor read returns invalid or out-of-range values (e.g., negative temperature)
- OS device enumeration API fails or returns incomplete results
- Observation cycle exceeds its configured deadline
- GPU device is present but in an error state (e.g., PCIe link failure, ECC error count critical)

### Detection
- Observation cycle compares current sensor read success against expected; successive failures indicate degradation
- Driver initialization is validated before any metric collection begins
- Sensor values are range-checked against physical bounds (e.g., temperature between 0 and 120 °C)
- Enumeration API return codes are checked on every invocation; failure is logged and retried
- Deadline monitoring: a watchdog timer per observation cycle detects hangs or excessive latency

### Mitigation
- Unresponsive GPU is marked `unavailable`; its metrics record is retained with stale data flagged
- Sensor read failures suppress only the affected metric field; other fields are updated normally
- Enumeration failures trigger up to three retries; persistent failure transitions all GPUs to `unknown` health
- Driver library errors are caught and logged; the module continues without the affected GPU
- An observation cycle that misses its deadline is aborted; the next cycle resumes normally without cascading effects

### Escalation
- A GPU that remains `unavailable` for more than 60 consecutive seconds triggers an alert to the system health aggregator
- Repeated observation cycle deadline misses (3 consecutive) escalate to the lifecycle manager for potential module reset
- PCIe link errors or critical ECC counts are escalated to the hardware alert bus immediately, bypassing the normal observation cycle

### Recovery
- An `unavailable` GPU is re-probed on every observation cycle; if the driver or device responds successfully, the GPU transitions back to `healthy` and a `HardwareChanged` event is emitted
- After a module reset, full re-enumeration is performed and all metrics are rebuilt
- Transient sensor read errors self-recover on the next successful cycle; no explicit recovery action is needed
- Driver library re-initialization is attempted on each cycle for a degraded device until successful or until the device is removed

---

## MODULE EXTENSIBILITY

### Extension Points
- Device probe handlers: vendor-specific or architecture-specific logic for extracting capability and sensor data can be plugged in without modifying the core observation loop
- Metric enrichment filters: post-processing steps that augment raw metrics with derived values (e.g., normalized compute units, estimated TFLOPS) can be inserted into the observation pipeline
- Event notification channels: additional delivery mechanisms (e.g., logging, metrics bus, in-memory queue) can be registered without altering event production logic
- Sensor polling strategies: the polling schedule and trigger conditions can be replaced (e.g., fixed interval → adaptive based on thermal gradient)

### Customization Rules
- Custom probe handlers must implement the standard capability record interface and must not block the observation cycle beyond a configurable per-device timeout
- Enrichment filters must be stateless or maintain their state within the filter instance; they must not mutate the base metrics record in place
- Event channels must handle delivery failures gracefully and must not propagate exceptions to the event producer
- Custom polling strategies must respect the configured maximum observation cycle duration and must not prevent healthy GPUs from being reported

### Future Evolution
- Support for GPU partitioning modes (MIG, SR-IOV) can be added as additional fields in the capability record without changing the enumeration or observation contracts
- Multi-GPU topology awareness (NVLink, Infinity Fabric) can be introduced as an optional enrichment filter
- Predictive health scoring based on thermal and power trends can be added as a new metric field behind the existing observation pipeline
- Support for remote or disaggregated GPUs (e.g., GPU-over-fabric) can be introduced by adding a remote probe handler while keeping the capability record interface unchanged

---

## MODULE TESTABILITY

### Verification Objectives
- All enumerated OS-visible GPUs appear in the gpu_metrics record set
- Memory capacity, compute capability, and architecture family match driver-reported values
- Thermal and power sensor values fall within physically plausible ranges
- `HardwareChanged` events are emitted for device addition, removal, and state transitions
- An unresponsive GPU is correctly marked `unavailable` after two failed observation cycles
- Zero-GPU configuration produces an empty metrics set without errors
- Module initialization and shutdown complete without resource leaks
- Observation cycle completes within the performance contract under varying GPU counts

### Acceptance Criteria
- Given a system with N GPU devices, gpu_metrics contains exactly N entries after initialization
- Given a GPU device removal, a `HardwareChanged` event is emitted with the removed device identifier within two observation cycles
- Given a GPU with a known compute capability version, the reported capability field matches the known value exactly
- Given an unloaded GPU driver, the affected device is reported as `unavailable` without blocking other GPU reporting
- Given the module is paused and resumed, the post-resume gpu_metrics reflects current hardware state regardless of changes during pause

### Observable Behaviors
- gpu_metrics content as a function of physical GPU configuration
- `HardwareChanged` event timing relative to device state transitions
- Module behavior when polled during an ongoing observation cycle
- Health status transitions over time under simulated sensor failure conditions
- Resource usage (CPU, memory) during enumeration and steady-state observation

### Runtime Validation
- Module exposes a `/health` endpoint returning per-GPU health status and last successful observation timestamp
- A built-in validation step during initialization verifies that all required sensor interfaces are available
- Observation cycle logs include a checksum of the emitted metrics set for integrity verification
- Guard assertions in debug builds verify that metric fields remain within physical bounds before publication

---

## MODULE TRACEABILITY

### Architecture Source
- Hardware abstraction layer component; derived from system architecture requirements for vendor-agnostic GPU capability reporting and health monitoring

### Blueprint Source
- HW-03 module specification; responsibilities and boundaries defined in the hardware services blueprint

### Runtime Source
- GPU driver user-mode libraries, OS device enumeration API, system thermal and power management interfaces

### Research Objectives
- Enable cross-vendor GPU capability comparison without per-vendor integration in scheduling and placement logic
- Provide reliable hardware health signals to support autonomous workload resilience and hardware-aware scheduling

### Quality Attributes
- Abstraction: consumers interact with a unified capability record regardless of GPU vendor or architecture
- Resiliency: single-GPU failures do not cascade; the module continues to report all other devices
- Timeliness: metric staleness is bounded by the observation cycle interval; state transitions are propagated within two cycles
- Observability: every metric value and state transition is logged with sufficient context for post-mortem analysis
