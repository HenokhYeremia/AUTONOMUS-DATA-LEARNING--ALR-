# MODULE: Storage Monitor (HW-04)

## MODULE OVERVIEW

### Purpose
Monitor local and directly attached storage resources continuously, providing capacity, performance, and type classification data to inform checkpoint sizing, dataset discovery feasibility, and I/O scheduling decisions.

### Scope
Covers observation of storage device capacity (total, used, available), IOPS and throughput measurements, latency profiling, device type classification (SSD, HDD, NVMe, network), and filesystem-level free space tracking. Does not extend to I/O execution, data movement, or storage provisioning.

### Responsibilities
- Enumerate all locally accessible storage devices and their mount points
- Report total, used, and available capacity per device or filesystem
- Measure sustained read and write IOPS and throughput under lightweight probes
- Profile I/O latency (average and percentile) for each storage device
- Classify each device by storage technology type (SSD, HDD, NVMe, RAM disk, network)
- Track filesystem-level free space and inode availability
- Detect storage device addition, removal, or capacity changes
- Expose storage pressure indicators (capacity near full, latency degradation, IOPS degradation)
- Support checkpoint sizing feasibility checks by providing available capacity and expected write performance

### Non-Responsibilities
- Does not execute or initiate any I/O operations on behalf of other modules
- Does not manage or allocate storage space
- Does not perform data placement, migration, or tiering decisions
- Does not mount, format, or provision storage devices
- Does not monitor network-attached storage beyond basic connectivity and latency

---

## MODULE BOUNDARIES

### Inputs
- Operating system device enumeration and filesystem mount table
- Block device statistics (performance counters, queue depths, I/O timings from OS)
- Storage device identity information (model, vendor, interface type, rotation rate)
- Filesystem usage statistics (free blocks, inodes) from OS system calls
- System event notifications for device arrival, removal, and media change

### Outputs
- `storage_metrics` — structured record set containing per-device capacity, performance, type, and health data
- Storage pressure indicator (normal / warning / critical) per device or aggregate
- Capacity feasibility result (boolean + reason) for checkpoint sizing queries
- Dataset discovery feasibility check result (boolean + reason) based on available space and expected scan throughput

### Dependencies
- Operating system block device statistics interface (perf counters, IO stats)
- Filesystem usage query interface (statfs, disk-free APIs)
- OS device event notification system (plug-and-play, device arrival/removal)
- Storage technology classification database or heuristic (rotation rate, interface type, model string parsing)

### Dependents
- Checkpoint Manager (consumes capacity and performance data for checkpoint sizing decisions)
- Dataset Discovery (consumes feasibility check results before initiating scans)
- I/O Scheduler (HW-06) (consumes pressure indicators for priority-based I/O ordering)
- Capability Model (consumes storage type and performance baseline for capability inventory)
- Monitoring and alerting subsystem (consumes pressure indicators and health status)

---

## MODULE STATE

### Owned State
- `storage_metrics` — ephemeral record set mapping device or mount-point identifiers to capacity, performance, type, and health data; refreshed on each observation cycle

### Observed State
- OS block device statistics counters
- Filesystem usage snapshots
- Device identity and model information
- System event queue for storage device changes

### Transient State
- In-flight performance probe result aggregation during a single measurement window (per-device IOPS, throughput, latency samples)
- Internal delta cache comparing current metrics against previous values for change detection
- Device enumeration lock while scanning for hardware or filesystem changes
- Pending feasibility check computations awaiting the next metric refresh

### Persistent State
- None. Storage metrics are ephemeral and reconstructed on every boot or device change event. No historical performance data is retained across restarts.

### State Guarantees
- `storage_metrics` is eventually consistent with physical storage state within one observation cycle
- Capacity values are accurate to within the filesystem-reported granularity
- Performance metrics (IOPS, throughput, latency) are sampled values representing the measurement window; they are not guaranteed to reflect instantaneous load
- Absent a device change event, consumers may assume the previously delivered metrics remain valid
- A device that becomes unresponsive is reported with a health status of `unavailable` within two consecutive observation cycles

---

## MODULE EVENTS

### Produced Events
- `StorageChanged` — raised when a storage device is added, removed, or experiences a capacity change; payload includes the affected device identifier and change type (added, removed, capacity_changed, type_changed)
- `StoragePressure` — raised when a device transitions between pressure levels (normal → warning → critical); payload includes device identifier, new pressure level, and the triggering metric (capacity, IOPS, or latency)

### Consumed Events
- System device arrival and removal notifications (operating system-level)
- System power state transition notifications (suspend/resume affecting storage availability)

### Event Guarantees
- `StorageChanged` is delivered at most once per distinct device state change within a single observation window
- `StoragePressure` events are not emitted repeatedly for the same pressure level on the same device; re-emission occurs only on transition
- Events are not persisted; consumers that miss an event can poll storage_metrics on next interaction
- Event delivery to consumers is asynchronous and non-blocking for the observation cycle

---

## MODULE CONTRACTS

### Runtime Contracts
- Observation cycle completes within one second under normal system load with up to 16 storage devices
- Lightweight performance probes consume no more than 5 % of a single CPU core during a measurement window
- Capacity and classification queries are served immediately from cached metrics without blocking on I/O
- Feasibility check computation completes within 50 ms

### Quality Contracts
- Device classification accuracy: 100 % of local block devices correctly identified as SSD, HDD, or NVMe based on interface type and rotation rate
- Capacity reporting accuracy: within the filesystem-reported value ± one allocation unit
- IOPS and latency measurements have a relative error of less than 15 % compared to concurrent synthetic benchmarks under stable load
- Pressure level transitions are detected within two observation cycles of the triggering condition

### Failure Contracts
- If OS block device statistics are unavailable for a device, the module reports that device with degraded performance metrics and sets a `stats_unavailable` flag
- If a device enumeration API call fails, the module retries up to three times before excluding the device from the current observation cycle
- A single unresponsive storage device does not block enumeration or reporting of other devices
- Performance probe failures degrade gracefully: the device metrics exclude the failed measurement type but continue to report all other fields

### Interaction Contracts
- All storage_metrics records are read-only from the consumer perspective
- Consumers must not cache storage_metrics beyond the producer-defined staleness interval
- Feasibility check results are valid only until the next observation cycle completes
- StoragePressure event handlers must not block the observation cycle; handlers are invoked asynchronously

---

## MODULE LIFECYCLE

### Initialization
- Enumerate all block devices and mounted filesystems visible to the operating system
- Classify each device by storage technology type using interface type, model string, and rotation rate
- Collect initial capacity, filesystem usage, and device identity data
- Register for OS device arrival, removal, and media change notifications
- Perform an initial lightweight performance probe (IOPS, throughput, latency) on each writable device
- Construct the initial storage_metrics record set; emit a `StorageChanged` event reflecting the initial device population
- Initialize pressure level baselines (all devices start at normal)

### Active
- Run periodic observation cycles at a configured interval (default: 10 seconds) for capacity and device health
- Run periodic performance probe cycles at a configured interval (default: 60 seconds) for IOPS, throughput, and latency
- Compare current readings against previous values; detect capacity changes and pressure level transitions
- Update storage_metrics and emit `StorageChanged` and `StoragePressure` events on meaningful changes
- Respond to feasibility check queries (checkpoint sizing, dataset discovery) using the latest cached metrics

### Paused
- Stop observation and performance probe cycles; retain last known storage_metrics as a frozen snapshot
- OS device events are queued but not processed until resumed
- Feasibility check queries continue to be served using frozen metrics; stale data is flagged in the response
- No pressure events are emitted during the paused period

### Recovery
- Resume observation and probe cycles
- Perform a full re-enumeration of all storage devices and filesystems; rebuild storage_metrics from scratch
- Assess current pressure levels for all devices; emit `StorageChanged` and `StoragePressure` events reflecting current state
- Return to Active state

### Shutdown
- Unregister from all OS event notifications
- Release all performance probe resources (temporary files, handles)
- Discard storage_metrics; no final events are emitted
- Permit in-flight feasibility check queries to complete before the module unloads

---

## MODULE QUALITY

### Performance Expectations
- Capacity-only observation cycle: under 200 ms for up to 16 devices
- Performance probe cycle (IOPS + throughput + latency): under 2 seconds per device, run in parallel across devices
- Feasibility check query latency: under 50 ms
- Memory footprint: under 15 MB for metrics storage, probe buffers, and internal state
- Storage pressure event emission latency: under 100 ms from detection

### Reliability
- Module operates correctly with zero local storage devices (empty metrics set)
- A failed performance probe on one device does not affect probes on other devices
- Filesystem statistics are collected independently per mount point; one mount point failure does not cascade
- Observation cycles continue despite transient OS API failures (retry on next cycle)

### Recoverability
- After a device removal or failure, the affected device is removed from storage_metrics within two cycles; the module remains operational for all remaining devices
- If the module enters an inconsistent state, a reset signal from the lifecycle manager triggers a full re-enumeration and re-initialization
- Performance probes that fail due to temporary resource exhaustion self-recover on the next scheduled probe cycle without manual intervention

### Observability
- Exposes a health endpoint per storage device (healthy / degraded / unavailable)
- Logs every device state transition with device identifier, previous state, and new state
- Logs observation cycle duration, probe success/failure count, and cumulative enumeration time per cycle
- All logs include a module identifier, timestamp, and structured fields
- Pressure level transitions are logged with the triggering metric and threshold value

### Explainability
- Each storage metric record includes a `source` field indicating the origin of the data (e.g., "block_stats", "filesystem_query", "performance_probe")
- Feasibility check results include a `reason` string explaining denial (e.g., "insufficient free space: 2 GB required, 500 MB available")
- Pressure level definitions and their threshold values are exposed for consumer inspection
- Degraded or unavailable device states include a `reason` string (e.g., "performance_probe_timeout", "device_statistics_unavailable")

### Extensibility
- Additional storage performance metrics (e.g., queue depth, IO size distribution, access latency percentiles) can be added as new fields to the metrics record without changing the collection contract
- New storage technology types (e.g., persistent memory, CXL-attached storage) can be classified by extending the type classification heuristic
- Alternative performance probe methodologies (e.g., passive observation vs. active probing) are replaceable behind the metrics collection interface
- Custom pressure threshold profiles per device or storage class can be introduced without modifying the core observation logic

---

## MODULE FAILURE MODEL

### Failure Types
- Storage device becomes unresponsive or is removed from the system
- OS block device statistics interface returns errors or incomplete data
- Filesystem usage query fails (e.g., permissions, mount point unresponsive)
- Performance probe operation hangs or exceeds its configured timeout
- Device classification data is ambiguous or missing (e.g., unknown model, virtual device)
- Storage device reaches critical capacity or performance degradation
- OS device enumeration returns inconsistent or duplicate entries

### Detection
- Block device statistics are validated on every read; successive read failures indicate device unresponsiveness
- Filesystem queries are wrapped with a timeout; a missed timeout indicates unavailability
- Performance probes are monitored by a watchdog timer; a probe exceeding its deadline is aborted and logged
- Device classification is verified against known type heuristics; unrecognized devices are flagged as `unknown` type
- Capacity and performance values are range-checked against physical bounds (e.g., negative free space, IOPS beyond device limits)
- Enumeration results are deduplicated and cross-checked against the previous enumeration for consistency

### Mitigation
- An unresponsive storage device is marked `unavailable` and excluded from feasibility checks
- Performance probes that time out are skipped for the current cycle; the device retains its last known performance metrics with a `stale` flag
- Filesystem query failures suppress only the capacity fields for the affected mount point; other devices are unaffected
- Devices with ambiguous classification are reported as `type: unknown` but all other metrics continue to be collected and reported
- A device at critical pressure level is flagged but remains in the metrics set; feasibility checks return denial until pressure subsides

### Escalation
- A device that remains `unavailable` for more than 120 consecutive seconds triggers an alert to the system health aggregator
- Repeated performance probe failures (3 consecutive cycles on the same device) escalate to the lifecycle manager for potential investigation
- Critical storage pressure on the primary data volume escalates to an immediate alert with recommended action (e.g., "free space below 5 % on drive D:")
- Enumeration inconsistency (duplicate or conflicting device entries) escalates to the system device manager for resolution

### Recovery
- An `unavailable` device is re-probed on every observation cycle; if the device or its statistics interface responds successfully, the device is restored to the metrics set with a `StorageChanged` event
- Performance probes that failed due to transient conditions (e.g., temporary I/O load) are retried on the next scheduled probe cycle
- After a module reset, full re-enumeration is performed and all metrics are rebuilt from scratch
- Filesystem queries self-recover when the mount point becomes responsive again; no explicit recovery action is needed

---

## MODULE EXTENSIBILITY

### Extension Points
- Performance probe strategies: the probing methodology (active I/O, passive observation, kernel trace) is replaceable without affecting the metric record format or consumers
- Pressure threshold profiles: per-device or per-storage-class thresholds for normal, warning, and critical pressure levels can be defined externally and loaded at initialization
- Storage type classifiers: additional heuristics or lookup tables for identifying storage technology type can be plugged in without modifying the enumeration logic
- Feasibility check policies: rules for determining checkpoint sizing and dataset discovery feasibility can be extended with custom criteria (e.g., minimum IOPS, maximum latency) beyond the default capacity check

### Customization Rules
- Custom probe strategies must adhere to the configured maximum probe duration and must not produce side effects beyond the intended measurement
- Pressure threshold profiles must define all three levels (normal, warning, critical) for each metric type (capacity, IOPS, latency) mapped; partial definitions are rejected at load time
- Type classifiers must return a result from the known type enumeration; an `unknown` result is always valid and does not cause a failure
- Feasibility check policies must return a boolean result with a reason string; they must not mutate the metrics set or trigger side effects

### Future Evolution
- Predictive capacity forecasting (trend-based exhaustion warnings) can be added as a new metric enrichment filter without changing the collection pipeline
- Cross-device aggregation (pooled storage, tiered storage views) can be introduced as a derived metrics view without modifying per-device observation
- Support for distributed or network filesystem monitoring (NFS, SMB, object store) can be added by extending the device enumeration and performance probe extension points
- Quality of Service (QoS) policy feedback (throttling recommendations based on pressure) can be produced as an additional output without changing the core observation contract

---

## MODULE TESTABILITY

### Verification Objectives
- All mounted filesystems and block devices visible to the OS appear in the storage_metrics record set
- Capacity values match OS-reported values within the expected granularity
- Device classification (SSD, HDD, NVMe) is correct for known device types
- Performance probe results (IOPS, throughput, latency) are within expected ranges for the probed device
- `StorageChanged` events are emitted for device addition, removal, and capacity changes
- `StoragePressure` events are emitted on capacity or performance threshold crossings
- Feasibility check queries return correct boolean results for given metric values
- Zero-storage configuration produces an empty metrics set without errors

### Acceptance Criteria
- Given a system with N mounted filesystems, storage_metrics contains exactly N entries after initialization
- Given a 500 GB SSD with 200 GB used, the reported capacity values are total=500 GB, used=200 GB, available=300 GB
- Given an HDD with a known rotation rate of 7200 RPM, the device is classified as HDD
- Given a device reaching 90 % capacity, a `StoragePressure` event is emitted with level=warning
- Given a feasibility check requesting 10 GB on a volume with 5 GB free, the result is false with a reason string
- Given a device removal, a `StorageChanged` event with type=removed is emitted within two observation cycles

### Observable Behaviors
- storage_metrics content as a function of physical storage configuration and system load
- `StorageChanged` event timing relative to device state transitions
- Pressure level transitions over time under simulated capacity consumption
- Performance probe results under varying system I/O load conditions
- Module behavior when a device becomes unresponsive during an observation cycle

### Runtime Validation
- Module exposes a `/health` endpoint returning per-device health status, last successful observation timestamp, and current pressure levels
- A built-in self-test during initialization performs a lightweight probe on a temporary file to verify probe infrastructure
- Observation cycle logs include a checksum of the emitted metrics set for integrity verification
- Guard assertions in debug builds verify that capacity values are non-negative and that performance metrics fall within physical bounds before publication

---

## MODULE TRACEABILITY

### Architecture Source
- Hardware monitoring and resource management layer; derived from system architecture requirements for storage-aware checkpoint and dataset operations

### Blueprint Source
- HW-04 module specification; responsibilities and boundaries defined in the hardware services blueprint for storage observability

### Runtime Source
- Operating system block device statistics interface, filesystem query APIs, OS device event notification system, storage device identity databases

### Research Objectives
- Enable informed checkpoint sizing decisions based on accurate free space and write performance data
- Support dataset discovery feasibility checks to prevent initiation of scans that cannot complete due to capacity or performance constraints
- Provide storage pressure signals to enable adaptive I/O scheduling and pre-emptive alerting

### Quality Attributes
- Accuracy: capacity, performance, and classification data are grounded in OS-reported values and verified heuristics
- Timeliness: metric staleness is bounded by the observation cycle interval; pressure transitions are propagated within two cycles
- Isolation: a single device failure does not affect monitoring of other devices; the module degrades gracefully
- Explainability: every metric, transition, and feasibility decision includes a traceable source and reason
