# RESOURCE MODEL
## Resource Observation, Budgeting, Adaptation, and Governance — Autonomous Learning Runtime v1.0

**Document classification:** Runtime Specification
**Architecture status:** FROZEN — SAS v1.0
**Blueprint status:** APPROVED — SBRC v1.0
**Runtime document series:** RESOURCE_MODEL.md
**Writing style:** Professional Runtime Specification

---

## 1. Purpose

A formal resource model is necessary for the Autonomous Learning Runtime (ALR) because resource management in an autonomous, state-driven system cannot be left to ad-hoc allocation or best-effort scheduling. The ALR executes learning pipelines that consume CPU, memory, storage, and bandwidth over extended periods. These pipelines operate across diverse hardware configurations — from battery-powered mobile devices to workstation-class machines with dedicated GPUs. Without a rigorous resource model, the runtime would lack the deterministic foundation needed to guarantee predictable execution, graceful degradation, and observable behavior under all resource conditions.

The resource model serves six critical purposes in the ALR architecture:

**Deterministic Resource Governance:** Every resource allocation, every adaptation decision, and every degradation step must be a deterministic function of observed resource state and predefined thresholds. The resource model defines the conceptual framework within which deterministic governance occurs. Given identical hardware capability and identical pipeline demands, the runtime must produce identical resource decisions across every execution. This determinism is the foundation upon which reproducibility is built.

**Graceful Degradation:** The ALR is designed to operate on hardware whose resource availability may change during execution — thermal throttling reduces CPU capacity, background processes consume memory, storage fills during long-running operations. The resource model defines the pressure levels, adaptation levels, and transition conditions that convert these unpredictable external events into predictable internal responses. Degradation is not failure; it is a controlled, observable, and reversible adjustment of resource consumption to match available capacity.

**Observable Resource State:** Every resource decision — every budget allocation, every pressure level change, every adaptation trigger — is recorded in the State Repository as part of the resource state categories. The resource model defines what is observed, how it is observed, and what guarantees the observation carries. Users, educators, and automated audit tools can inspect the complete resource state history of any execution session.

**Contention Resolution:** When multiple runtime subsystems contend for the same finite resource — a GPU, a memory region, a storage channel — the resource model defines the priority framework, the fair-sharing guarantees, and the starvation prevention mechanisms that govern contention resolution. Contention is anticipated, not exceptional.

**Safety Guarantees:** Resource exhaustion must never cause data loss. Budget violations must trigger predictable responses, never undefined behavior. Adaptation must never change the selected learning strategy — only how it is executed. The resource model formalizes these safety guarantees as architectural commitments.

**Cross-Document Integration:** The resource model is the conceptual bridge between the hardware layer monitors (HW-01 through HW-07), the runtime layer observers and managers (RT-03, RT-07), and the capability model that interprets raw metrics into actionable budgets. It connects the observation mechanisms defined in OEDEO_RUNTIME.md, the state categories defined in STATE_FLOW.md, the invariants defined in RUNTIME_INVARIANTS.md, and the subsystem interactions defined in SUBSYSTEM_INTERACTION.md.

The resource model does not specify implementation details, data structures, APIs, or code. It defines the conceptual architecture of resource governance — the types of resources, how they are observed, how budgets are determined, how pressure is detected, how adaptation proceeds, and how the entire system maintains integrity under all resource conditions.

---

## 2. Resource Types

The ALR recognizes seven distinct resource types. Each type has a unique identifier, a defined monitoring subsystem, a set of conceptual metrics, abstract measurement units, a budget determination model, pressure levels, adaptation triggers, and recovery conditions. These seven types cover all computational resources that a learning pipeline may consume during execution.

---

### 2.1 CPU — Central Processing Unit

**Resource ID:** `RES_CPU`

**Description:** The CPU resource represents the computational processing capacity available to the runtime. It encompasses utilization, operating frequency, thread-level parallelism, and thermal state. CPU is the most fundamental resource in the ALR — every pipeline step, every OEDEO cycle, and every subsystem operation consumes CPU cycles. The CPU resource is not monolithic; it varies by core count, per-core frequency, cache topology, and thermal constraints that may reduce available capacity during execution.

**Monitored by:** HW-01 CPU Monitor. The CPU Monitor is a hardware-layer subsystem that continuously samples CPU utilization, per-core frequency, thread scheduling metrics, and thermal throttling indicators. It writes its observations to the `cpu_metrics` state category in the State Repository. The Resource Observer (RT-03) reads `cpu_metrics` and feeds interpreted data to the Capability Model.

**Metrics:** The CPU resource is characterized by four conceptual metric families. Utilization metrics describe the fraction of CPU capacity consumed by the runtime and by other system processes. Frequency metrics describe the current operating frequency of each core relative to its maximum rated frequency. Thread capacity metrics describe the number of available logical processors and the degree of contention for scheduling slots. Thermal state metrics describe whether the CPU is operating within its thermal envelope or has entered throttling.

**Units:** Utilization is measured in abstract percentage points per core and system-wide. Frequency is measured as a dimensionless ratio of current frequency to base frequency. Thread capacity is measured in integer counts of available logical processors. Thermal state is a categorical indicator: nominal, elevated, throttling, or critical.

**Budget:** The CPU budget is determined as the product of available thread capacity, effective frequency ratio, and a utilization headroom factor that reserves capacity for the operating system and runtime overhead. The static budget is computed at startup from the Hardware Profiler's (HW-05) initial scan. The dynamic budget is recalculated by the Capability Model whenever `cpu_metrics` indicates a significant change in utilization, frequency, or thermal state. The execution budget per pipeline step is a fraction of the dynamic budget proportional to the step's estimated computational intensity.

**Pressure levels:**

| Level | Condition | Behavioral meaning |
|-------|-----------|--------------------|
| Normal | Utilization below 60 %, no throttling, sufficient headroom | Full CPU budget available; no adaptation needed |
| Warning | Utilization 60-80 %, or frequency reduction by 10-20 %, or elevated thermal state | CPU budget should be reduced; adaptation is advisory |
| Critical | Utilization above 80 %, or frequency reduction beyond 20 %, or thermal throttling active | CPU budget must be reduced immediately; adaptation is mandatory |

**Adaptation triggers:** A transition to Warning pressure is triggered when the rolling average of CPU utilization exceeds 60 % for three consecutive observation cycles, or when the CPU Monitor reports a frequency reduction of at least 10 % from base, or when the thermal state enters the elevated band for more than one observation cycle. A transition to Critical pressure is triggered when utilization exceeds 80 % for two consecutive cycles, or frequency drops below 80 % of base, or thermal throttling is detected.

**Recovery conditions:** Normal pressure is restored when the rolling average of utilization falls below 50 % for three consecutive cycles, frequency returns to within 5 % of base, and thermal state returns to nominal. Recovery is gradual — the budget is not restored instantaneously but is increased incrementally over several observation cycles to avoid oscillatory behavior.

---

### 2.2 RAM — Random Access Memory

**Resource ID:** `RES_RAM`

**Description:** The RAM resource represents volatile memory available for pipeline data, intermediate results, runtime state, and subsystem working sets. RAM is the constraining resource for dataset size, model complexity, and parallelism. RAM exhaustion causes out-of-memory failures that are among the most disruptive runtime anomalies. The RAM resource encompasses physical memory, virtual memory (swap), and allocation rate dynamics.

**Monitored by:** HW-02 Memory Monitor. The Memory Monitor is a hardware-layer subsystem that samples system-wide memory utilization, per-process memory consumption, swap usage, and page fault rates. It writes its observations to the `memory_metrics` state category. The Memory Manager (RT-07) reads `memory_metrics` to govern allocation and reclamation, while the Resource Observer (RT-03) reads it for pressure detection.

**Metrics:** Used memory describes the amount of RAM consumed by all processes. Available memory describes the amount of RAM that can be allocated without causing swapping. Swap usage describes the amount of virtual memory paged to disk, which serves as a direct indicator of memory pressure. Allocation rate describes the rate at which memory is being requested and granted, which serves as an early indicator of approaching exhaustion.

**Units:** Memory quantities are measured in abstract units proportional to bytes. Utilization is measured as a dimensionless ratio of used to total capacity. Allocation rate is measured in abstract units per observation cycle. All metrics are recorded as fractions of total physical capacity to ensure portability across hardware configurations.

**Budget:** The RAM budget is the most dynamic of all resource budgets. The static budget is computed from total physical RAM minus a reserved fraction for the operating system and runtime overhead. The dynamic budget subtracts memory consumed by other processes, leaving the available memory for ALR use. The Memory Manager (RT-07) further partitions the dynamic budget into per-pipeline allocations, each with a defined ceiling. The allocation budget per step is determined by the Pipeline Planner (RT-01) based on the step's estimated memory footprint, which is derived from the dataset profile and the algorithmic requirements of the selected strategy.

**Pressure levels:**

| Level | Condition | Behavioral meaning |
|-------|-----------|--------------------|
| Normal | Available memory above 30 % of total; no swap activity; allocation rate stable | Full RAM budget available |
| Warning | Available memory between 15 % and 30 %, or swap usage detected, or allocation rate increasing rapidly | RAM budget should be reduced; reclamation advised |
| Critical | Available memory below 15 %, or sustained swap activity, or allocation rate approaching maximum | RAM budget must be reduced; immediate reclamation required |

**Adaptation triggers:** Warning pressure is triggered when available memory falls below 30 % for two consecutive observation cycles, or when any swap-out activity is detected, or when the allocation rate increases by more than 50 % in a single cycle. Critical pressure is triggered when available memory falls below 15 %, or when swap activity is sustained for more than one cycle, or when the Memory Manager detects that current allocation requests cannot be satisfied from the remaining budget.

**Recovery conditions:** Normal pressure is restored when available memory rises above 35 % after reclamation, swap activity ceases for at least three consecutive cycles, and the allocation rate stabilizes below the warning threshold. The Memory Manager continues to monitor for at least five cycles after recovery to confirm that the condition is stable before restoring the full budget.

---

### 2.3 GPU — Graphics Processing Unit

**Resource ID:** `RES_GPU`

**Description:** The GPU resource represents the computational capacity of any dedicated graphics processing unit present in the system. GPU availability is binary — the resource either exists or it does not — but when present, it encompasses memory capacity, compute capability, and thermal state. The GPU is an optional resource; the ALR must operate correctly (though potentially with reduced performance) when no GPU is available.

**Monitored by:** HW-05 GPU Abstraction (part of the Hardware Profiler). The GPU Abstruction subsystem queries GPU driver APIs at startup to detect presence, model, VRAM capacity, and compute capability. During execution, the Resource Observer (RT-03) monitors GPU utilization, VRAM usage, and thermal status through the operating system's GPU monitoring interfaces. GPU state is written to the `capability` state category (presence and baseline parameters) and to `memory_metrics` (VRAM utilization).

**Metrics:** GPU availability is a boolean indicator of presence. VRAM usage describes the amount of GPU memory consumed. Compute capacity describes the GPU's floating-point capability relative to a reference baseline. Thermal state describes whether the GPU is operating within its thermal envelope. Utilization describes the fraction of GPU compute units actively engaged.

**Units:** VRAM is measured in abstract units proportional to bytes. Compute capacity is measured as a dimensionless ratio relative to the reference baseline. Thermal state is categorical: nominal, elevated, throttling, critical. Utilization is a dimensionless percentage.

**Budget:** The GPU budget is determined differently depending on GPU presence. When no GPU is present, the budget is zero and the resource is unavailable. When a GPU is present, the static budget is the full VRAM capacity and compute capability reported at startup. The dynamic budget subtracts VRAM consumed by other processes and adjusts compute capacity for thermal throttling. The allocation budget per pipeline step is computed by the Pipeline Planner based on whether the step can utilize GPU acceleration and how much VRAM the step requires.

**Pressure levels:**

| Level | Condition | Behavioral meaning |
|-------|-----------|--------------------|
| Normal | GPU present and available; VRAM usage below 70 %; no throttling | Full GPU budget available |
| Warning | VRAM usage 70-90 %, or thermal state elevated, or utilization sustained above 90 % | GPU budget should be reduced; consider offloading |
| Critical | VRAM usage above 90 %, or thermal throttling active, or GPU driver reports error | GPU budget must be reduced; offload to CPU if possible |

**Adaptation triggers:** Warning pressure is triggered when VRAM usage exceeds 70 % for two consecutive cycles, or when the GPU thermal state enters elevated mode. Critical pressure is triggered when VRAM usage exceeds 90 %, or when thermal throttling is detected, or when the GPU driver reports a non-recoverable state.

**Recovery conditions:** Normal pressure is restored when VRAM usage falls below 60 % after reclamation or offloading, thermal state returns to nominal, and no driver errors persist. GPU recovery may require a full reinitialization of the GPU compute context if the driver reported an error.

---

### 2.4 Storage

**Resource ID:** `RES_STORAGE`

**Description:** The storage resource represents persistent storage capacity and performance available to the runtime. Storage is consumed by dataset files, checkpoints, execution artifacts, logs, and workspace state. Unlike RAM, storage is abundant but slow — the critical constraints are capacity exhaustion (disk full) and performance degradation (high latency, low IOPS). Storage type (SSD vs. HDD) fundamentally affects the expected performance envelope.

**Monitored by:** HW-03 Storage Monitor. The Storage Monitor is a hardware-layer subsystem that samples disk usage, I/O throughput, latency, and storage type. It writes its observations to the `storage_metrics` state category. The I/O Scheduler (HW-06) coordinates storage access to prevent contention among subsystems.

**Metrics:** Used and available capacity describe the consumed and remaining storage space. IOPS (input/output operations per second) describe the rate of storage operations. Latency describes the time required for each I/O operation. Storage type is a categorical descriptor (SSD, HDD, network, or hybrid) that establishes the performance baseline.

**Units:** Capacity is measured in abstract units proportional to bytes. IOPS are measured as operations per observation cycle. Latency is measured in abstract time units relative to the storage type baseline. Storage type is a categorical classification.

**Budget:** The storage budget has two components: capacity budget and performance budget. The capacity budget reserves a fraction of available disk space for runtime use, never consuming the last reserve. The performance budget is the expected throughput based on storage type and current I/O load. The I/O Scheduler (HW-06) manages the performance budget by queuing and prioritizing I/O requests from all subsystems.

**Pressure levels:**

| Level | Capacity condition | Performance condition |
|-------|--------------------|-----------------------|
| Normal | Used below 80 %; at least 10 GB or 20 % available | Latency within 2x of baseline; no I/O queue buildup |
| Warning | Used 80-90 %, or less than 5 GB available | Latency 2-5x baseline; I/O queue growing |
| Critical | Used above 90 %, or less than 1 GB available | Latency above 5x baseline; I/O queue saturated |

**Adaptation triggers:** Storage warnings are triggered by capacity or performance conditions, whichever is more severe. Capacity warning triggers at 80 % usage or 5 GB remaining. Performance warning triggers when latency exceeds 2x baseline for three consecutive observation cycles. Critical conditions trigger at 90 % usage, 1 GB remaining, or latency exceeding 5x baseline.

**Recovery conditions:** Normal pressure is restored when used capacity falls below 75 % after data cleanup or archival, and when I/O latency returns to within 1.5x baseline for five consecutive cycles. Storage recovery is typically slower than other resource recoveries because capacity reclamation requires data movement or deletion.

---

### 2.5 Cache

**Resource ID:** `RES_CACHE`

**Description:** The cache resource represents the runtime's internal data cache, which stores frequently accessed intermediate results, precomputed statistics, and reusable computation outputs. Cache is a derived resource — it consumes RAM and storage but is managed separately because its eviction policy and hit rate directly affect pipeline performance. Unlike RAM, cache is not strictly necessary for correctness; a cache miss merely causes recomputation.

**Monitored by:** The Memory Manager (RT-07) monitors cache state as part of its memory governance responsibility. Cache metrics are derived from the Memory Manager's allocation tracking and are written to the `memory_allocation` state category.

**Metrics:** Hit rate describes the fraction of cache accesses that return a cached result. Cache size describes the amount of memory currently consumed by cache entries. Eviction rate describes how frequently cache entries are removed to free space for new entries.

**Units:** Cache size is measured in abstract units proportional to bytes. Hit rate and eviction rate are dimensionless ratios expressed as percentages per observation cycle.

**Budget:** The cache budget is a fraction of the RAM allocation budget. The Memory Manager reserves a configurable percentage of available RAM for cache (default: 10 % of the dynamic RAM budget). Cache entries are evicted on a least-recently-used basis when the cache budget is exceeded. The cache budget is the first to be reduced under memory pressure because cache loss causes recomputation, not data loss.

**Pressure levels:**

| Level | Condition | Behavioral meaning |
|-------|-----------|--------------------|
| Normal | Hit rate above 80 %; eviction rate below 5 % | Cache operating efficiently; full budget available |
| Warning | Hit rate 60-80 %, or eviction rate 5-15 % | Cache pressure; consider reducing cache-friendly operations |
| Critical | Hit rate below 60 %, or eviction rate above 15 % | Cache thrashing; reduce or disable caching for affected operations |

**Adaptation triggers:** Warning pressure is triggered when hit rate falls below 80 % for three consecutive cycles, or eviction rate exceeds 5 %. Critical pressure is triggered when hit rate falls below 60 % for three consecutive cycles, or eviction rate exceeds 15 %, indicating that the cache is thrashing — spending more resources on eviction and reloading than it saves through hits.

**Recovery conditions:** Normal pressure is restored when hit rate rises above 85 % and eviction rate falls below 3 % for five consecutive cycles. Recovery requires either a reduction in cache pressure (fewer unique data accesses) or an expansion of the cache budget (more RAM available).

---

### 2.6 Bandwidth

**Resource ID:** `RES_BANDWIDTH`

**Description:** The bandwidth resource represents the data throughput capacity of the storage and memory subsystems. Bandwidth is distinct from storage capacity and RAM capacity — it measures the rate at which data can be moved between storage, memory, and processing units. Bandwidth is the constraining resource for data-intensive pipeline steps such as dataset loading, preprocessing, and feature extraction.

**Monitored by:** HW-03 Storage Monitor (for storage I/O bandwidth) and HW-02 Memory Monitor (for memory bandwidth). The Resource Observer (RT-03) aggregates bandwidth metrics from both monitors. The I/O Scheduler (HW-06) governs bandwidth allocation across competing subsystems.

**Metrics:** Read throughput describes the rate at which data can be read from storage or memory. Write throughput describes the rate at which data can be written. Metadata operations describe the rate of file system operations that do not transfer bulk data but consume I/O capacity (directory lookups, attribute queries, permission checks).

**Units:** Throughput is measured in abstract data units per abstract time unit. Metadata operations are measured in operations per observation cycle. All metrics are normalized against the storage type baseline to provide a dimensionless utilization ratio.

**Budget:** The bandwidth budget is determined by the I/O Scheduler (HW-06) based on the storage type, current I/O load, and the number of competing consumers. The static budget is the maximum sustainable throughput of the underlying storage or memory subsystem. The dynamic budget is the available bandwidth after reserving capacity for operating system I/O and runtime overhead. Per-pipeline bandwidth budgets are computed by the Pipeline Planner based on the data volume estimates from the dataset profile.

**Pressure levels:**

| Level | Read condition | Write condition | Metadata condition |
|-------|---------------|----------------|--------------------|
| Normal | Utilization below 60 %; no queuing | Utilization below 60 %; no queuing | Latency within baseline |
| Warning | Utilization 60-85 %, or queue forming | Utilization 60-85 %, or queue forming | Latency 2-4x baseline |
| Critical | Utilization above 85 %, or queue saturated | Utilization above 85 %, or queue saturated | Latency above 4x baseline |

**Adaptation triggers:** Bandwidth warning is triggered when either read or write throughput utilization exceeds 60 % for three consecutive cycles, or when I/O queues begin to form (pending operations accumulating faster than they complete). Critical pressure is triggered when utilization exceeds 85 % or queues are saturated.

**Recovery conditions:** Normal pressure is restored when throughput utilization falls below 50 % and I/O queues drain to zero for three consecutive cycles. Bandwidth recovery is typically fast once competing I/O consumers complete their operations.

---

### 2.7 Energy

**Resource ID:** `RES_ENERGY`

**Description:** The energy resource represents the power state and thermal envelope of the system, and on mobile devices, the battery status. Energy is a cross-cutting resource — it affects CPU frequency, GPU availability, storage performance, and overall system stability. On battery-powered devices, energy is the ultimate constraining resource; when the battery is depleted, all computation ceases. On mains-powered devices, energy manifests primarily as thermal constraints.

**Monitored by:** The Resource Observer (RT-03) monitors energy state through operating system power management interfaces. On mobile devices, the battery status (charge level, charging state, discharge rate) is monitored. On all devices, the thermal envelope (system temperature, cooling status) is monitored. Energy state is written to the `capability` state category as part of the dynamic capability profile.

**Metrics:** Power state describes the system's ACPI or equivalent power scheme (performance, balanced, power saver). Battery level describes the remaining charge as a percentage of full capacity. Charging status indicates whether the device is connected to mains power. Discharge rate describes the rate of battery depletion. Thermal envelope describes the system's thermal capacity headroom.

**Units:** Battery level is measured as a percentage of full capacity. Discharge rate is measured in abstract power units per time unit. Thermal envelope is a dimensionless ratio of current temperature to critical temperature. Power state is categorical: performance, balanced, power-saver, or critical.

**Budget:** The energy budget is derived from the power state and battery status. On mains power, the energy budget is effectively unlimited but constrained by the thermal envelope. On battery power, the energy budget is the product of remaining battery capacity and the desired minimum session duration. The runtime may reduce its energy consumption to extend battery life when requested by the user or when the system's power state transitions to power-saver.

**Pressure levels:**

| Level | Mains condition | Battery condition |
|-------|-----------------|-------------------|
| Normal | Thermal envelope below 70 % | Battery above 50 % or charging; power state performance |
| Warning | Thermal envelope 70-90 % | Battery 20-50 %; power state balanced or power-saver |
| Critical | Thermal envelope above 90 % or cooling failure | Battery below 20 % and not charging; power state critical |

**Adaptation triggers:** Energy warning is triggered on battery when the charge level falls below 50 % and the device is not charging, or when the power state transitions to balanced or power-saver. On mains, warning is triggered when the thermal envelope exceeds 70 %. Critical pressure is triggered on battery when charge falls below 20 % and the device is not charging. On mains, critical pressure corresponds to thermal envelope exceeding 90 % or cooling system failure.

**Recovery conditions:** Normal energy pressure is restored when the device is connected to mains power (battery condition resolved) or when the thermal envelope falls below 60 % for five consecutive cycles (thermal condition resolved). On battery, normal pressure is also restored when the battery is charged above 60 %.

---

## 3. Resource Observation

Resource observation is the mechanism by which the runtime acquires awareness of its resource state. Observation must be accurate, bounded, non-allocating, and non-interfering. The guarantees of this section are derived from INV-RS-001 (Resource Observation Never Allocates Resources), INV-OB-001 (Observation Reads Are Snapshot-Isolated), and INV-OB-002 (Observation Never Triggers Side Effects).

### 3.1 Observation Frequency per Resource Type

Each resource type has a defined observation frequency based on the volatility of the monitored metrics and the criticality of timely detection. Frequencies are expressed in cycles per second and are bounded by INV-OB-004 (Observation Frequency Is Bounded).

| Resource | Observation frequency | Rationale |
|----------|----------------------|-----------|
| CPU | 1 Hz (once per second) | CPU utilization changes on millisecond timescales, but pipeline adaptation operates on second-level granularity |
| RAM | 2 Hz (every 500 ms) | Memory pressure can escalate rapidly; higher frequency enables earlier detection |
| GPU | 1 Hz (once per second) | GPU state changes are tied to pipeline step boundaries, which operate at second-level granularity |
| Storage | 0.2 Hz (every 5 seconds) | Storage capacity changes slowly; IOPS and latency are smoothed over longer windows |
| Cache | 0.5 Hz (every 2 seconds) | Cache metrics are derived from allocation events and do not require high-frequency sampling |
| Bandwidth | 0.5 Hz (every 2 seconds) | Bandwidth utilization is measured as a rolling average and does not require high-frequency sampling |
| Energy | 0.2 Hz (every 5 seconds) | Battery level and thermal envelope change on minute-level timescales |

### 3.2 Observation Method

Three observation methods are used across the resource model, depending on the nature of the monitored metrics:

**Polling** is used for resource types whose state must be sampled at a fixed interval regardless of activity. CPU, RAM, and GPU utilization are polled because their state changes continuously and there is no natural event boundary. Polling is implemented by the hardware monitors (HW-01, HW-02, HW-03), which cycle at their configured frequencies and write observations to the State Repository.

**Event-driven** observation is used for resource types whose state changes are discrete and event-bounded. Cache eviction events, I/O completion events, and power state transitions are naturally event-driven — they occur at unpredictable times and are best captured when they happen. Event-driven observation is implemented through the Event Bus — the subsystem that detects the state change publishes an event, and the Resource Observer (RT-03) receives it.

**Hybrid** observation combines polling and event-driven methods. Storage observation is hybrid: capacity is polled (it changes slowly and predictably), while I/O latency and IOPS use event-driven notification when thresholds are crossed. Bandwidth observation is similarly hybrid: baseline throughput is polled, but saturation events trigger immediate notification.

### 3.3 Observation Overhead Budget

Observation must not consume significant resources (INV-OB-003). The observation overhead budget is defined as a fraction of total system resources that may be consumed by the act of observation itself. This budget is subtracted from the available resource budget before pipeline allocation.

| Resource | Maximum observation overhead |
|----------|---------------------------|
| CPU | 1 % of a single core per observation cycle |
| RAM | 0.1 % of total RAM per observation cycle (pre-allocated buffers) |
| GPU | 0.5 % of GPU compute capacity per observation cycle |
| Storage | 0.5 % of available IOPS per observation cycle |
| Cache | Derived from RAM overhead; negligible additional cost |
| Bandwidth | Included in storage overhead; no separate allocation |
| Energy | Negligible (registry read) |

The observation overhead budget is enforced by the kernel through the Resource Observation Aggregation service (defined in RUNTIME_KERNEL.md Section 5.4). If a monitor exceeds its observation overhead budget for three consecutive cycles, the kernel reduces the monitor's observation frequency.

### 3.4 Observation Accuracy Guarantees

The runtime provides the following accuracy guarantees for resource observations:

**CPU utilization:** The reported utilization is accurate to within five percentage points of the true utilization over the observation window. This tolerance accounts for the granularity of operating system sampling interfaces and the inherent delay between a utilization change and its appearance in system statistics.

**RAM utilization:** The reported available memory is accurate to within two percent of the true available memory at the observation instant. Memory accounting is precise because operating systems provide exact allocation counters.

**GPU state:** GPU presence detection is definitive (the GPU is either present or not). VRAM utilization is accurate to within five percent. GPU utilization is accurate to within ten percentage points, reflecting the challenge of measuring GPU compute unit occupancy.

**Storage capacity:** Reported used and available capacity are exact at the observation instant — file system capacity reporting is deterministic.

**Storage performance:** IOPS and latency are reported as rolling averages over the observation window and are accurate to within ten percent of the true average.

**Cache metrics:** Hit rate and eviction rate are exact — the Memory Manager tracks every cache access and eviction.

**Energy metrics:** Battery level is accurate to within one percentage point. Thermal state is categorical and reflects the most recent system thermal event.

### 3.5 Observation Failure Behavior

Observation may fail for several reasons. The runtime defines the following failure behaviors for each failure mode:

**Monitor unresponsive:** If a hardware monitor fails to write to its state category within two observation cycles, the Resource Observer (RT-03) detects the absence of new data and publishes a `FailureDetected` event. The kernel marks the affected resource as "stale" and continues using the most recent observation. If the monitor remains unresponsive for five cycles, the kernel escalates to recovery.

**Metric values out of range:** If a metric reports a value outside its defined valid range (e.g., CPU utilization above 100 %), the Resource Observer discards the value, logs the anomaly, and uses the most recent valid value. Three consecutive out-of-range readings from the same monitor trigger a `FailureDetected` event.

**Monitor resource exhaustion:** If a monitor exhausts its observation overhead budget (Section 3.3), the kernel reduces its frequency. If the budget is exceeded repeatedly, the monitor is suspended and the resource is marked as "unobserved." The runtime continues with static budget estimates until the monitor can be restored.

**Complete observation failure:** If all monitors fail simultaneously, the runtime enters a resource-blind mode. In this mode, all resource budgets are frozen at their last known values, no adaptation is triggered, and the kernel publishes a critical `ResourcePressure` event. The runtime completes the current pipeline step and then pauses, awaiting user intervention.

---

## 4. Resource Budgets

Resource budgets are quantified allocations of computational resources assigned to specific runtime activities. Budgets are derived from the Capability Model, which interprets raw hardware metrics into actionable allocation limits. The budget system has four layers: static, dynamic, reserved, and allocation.

### 4.1 Static Budget

The static budget is the hardware capability baseline — the maximum resources available when the system is idle and all hardware is operating at nominal specifications. The static budget is computed once at startup by the Hardware Profiler (HW-05) and stored in the `capability` state category. It is updated only when a hardware change is detected (e.g., GPU hotplug, memory module replacement).

The static budget for each resource type is:

| Resource | Static budget derivation |
|----------|-------------------------|
| CPU | Core count multiplied by base frequency; thermal design power (TDP) headroom |
| RAM | Total physical RAM minus a fixed hardware reserve |
| GPU | VRAM capacity and compute capability as reported by the driver; zero if absent |
| Storage | Total partition capacity minus file system overhead |
| Cache | Derived as a percentage of static RAM budget |
| Bandwidth | Maximum sustainable throughput of storage subsystem at nominal operation |
| Energy | Battery capacity (mobile) or thermal design power (mains) at nominal operation |

### 4.2 Dynamic Budget

The dynamic budget is the static budget minus resources consumed by non-ALR processes and minus the observation overhead. The dynamic budget represents what is actually available to the runtime at the current moment. It is recalculated by the Capability Model whenever new resource observations are written to the State Repository.

The dynamic budget is the primary input to pipeline planning and scheduling. The Pipeline Planner (RT-01) uses the dynamic budget to determine whether a strategy is executable. The Scheduler (RT-02) uses the dynamic budget to dispatch steps within safe allocation limits. The Execution Engine (RT-04) uses the dynamic budget to enforce per-step resource contracts.

### 4.3 Reserved Budget

The reserved budget is the portion of the static budget that is never allocated to pipelines or subsystems. It exists to ensure that the operating system, the ALR runtime kernel, and critical subsystems always have sufficient resources to operate, even under extreme pressure.

| Resource | Reserved fraction | Purpose |
|----------|------------------|---------|
| CPU | 10 % of a single core | Kernel OEDEO cycle, Event Bus, State Repository |
| RAM | 15 % of total RAM | Operating system, kernel, event buffers, State Repository |
| GPU | 5 % of VRAM (if present) | Driver overhead, display management |
| Storage | 10 % of partition or 5 GB (whichever is larger) | System logs, temporary files, safe shutdown |
| Bandwidth | 10 % of baseline throughput | I/O Scheduler overhead, metadata operations |

The reserved budget is non-negotiable. No pipeline step, no subsystem operation, and no adaptation action may consume reserved resources. The kernel enforces this through the Resource Governance service (defined in RUNTIME_KERNEL.md Section 3.4).

### 4.4 Allocation Budget

The allocation budget is the per-pipeline, per-step resource grant. It is determined by the Pipeline Planner (RT-01) at pipeline construction time and may be adjusted by the Scheduler (RT-02) at dispatch time based on the most recent dynamic budget.

The allocation budget for each step consists of:

- **CPU allocation:** A fraction of the dynamic CPU budget proportional to the step's estimated computational intensity, measured in abstract compute units.
- **RAM allocation:** A maximum memory ceiling derived from the step's estimated memory footprint, with a safety margin of 20 % above the estimate.
- **Storage allocation:** Temporary storage for intermediate results, bounded by the step's estimated output size.
- **GPU allocation:** VRAM and compute capacity if the step uses GPU acceleration; zero otherwise.
- **Bandwidth allocation:** I/O throughput reserved for the step's data access patterns.
- **Cache allocation:** A share of the cache budget proportional to the step's data reuse potential.

The allocation budget is a contract between the Scheduler and the Execution Engine. The Execution Engine guarantees not to exceed the allocation. If a step approaches its allocation limit, the Execution Engine publishes a `ResourcePressure` event so that the Scheduler and Memory Manager can respond before exhaustion occurs.

### 4.5 Budget Recalculation Triggers

Resource budgets are recalculated whenever one of the following events occurs:

**Observation update:** Any write to `cpu_metrics`, `memory_metrics`, or `storage_metrics` by a hardware monitor triggers a budget recalculation if the new values differ from the previous values by more than a configurable threshold (default: 5 % change in utilization).

**ResourcePressure event:** The publication of a `ResourcePressure` event by the Resource Observer (RT-03) triggers an immediate budget recalculation for the affected resource type. This ensures that pressure responses are based on the most current budget, not stale estimates.

**CapabilityUpdated event:** When the Capability Model recalculates the execution envelope (due to hardware change, thermal state transition, or power state change), it publishes a `CapabilityUpdated` event. All subsystems that hold resource budgets must recalculate upon receiving this event.

**Pipeline state transition:** When a pipeline step completes, is cancelled, or fails, the resources allocated to that step are released and the budgets for remaining steps are recalculated. This recalculation may enable larger allocations for subsequent steps.

**User intervention:** When a user explicitly sets a resource limit (e.g., "use at most 4 GB of RAM" or "run in power-saver mode"), the budgets are recalculated to respect the user-defined constraint. User-defined limits override dynamic budget calculations.

---

## 5. Resource Pressure Model

Resource pressure is the runtime's internal measure of how constrained each resource is relative to demand. Pressure is detected by comparing current metrics against defined thresholds, classified into five levels, and communicated through the `ResourcePressure` event. Pressure drives adaptation.

### 5.1 Pressure Levels

The ALR defines five pressure levels for each resource type. These levels are ordered by increasing severity:

| Level | Identifier | Meaning |
|-------|-----------|---------|
| Level 0 | NORMAL | Resource is operating within nominal parameters. Full budget is available. No adaptation is needed. |
| Level 1 | MONITOR | Resource metrics have deviated from nominal but remain within safe bounds. The runtime observes the trend but takes no corrective action. Monitoring frequency may increase. |
| Level 2 | WARNING | Resource is under sufficient pressure that adaptation should begin. Budget reductions are advisory. The runtime prefers adaptation but can continue without it. |
| Level 3 | CRITICAL | Resource is under severe pressure. Budget reductions are mandatory. Adaptation must occur immediately to prevent exhaustion. |
| Level 4 | EXHAUSTED | Resource is fully consumed or unavailable. The runtime cannot continue normal operation. Emergency adaptation or pipeline suspension is required. |

Pressure levels are monotonic within a single escalation event — a resource may skip from NORMAL to CRITICAL if conditions change abruptly — but de-escalation must pass through each intermediate level to allow subsystems to stabilize.

### 5.2 Thresholds per Resource Type

Each resource type defines threshold values for each pressure level. Thresholds are expressed in resource-specific units and are stored in the Capability Model as part of the execution envelope.

| Resource | NORMAL max | MONITOR max | WARNING max | CRITICAL max | EXHAUSTED |
|----------|-----------|-------------|-------------|--------------|-----------|
| CPU utilization | 50 % | 60 % | 80 % | 95 % | 100 % |
| RAM usage | 60 % | 70 % | 85 % | 95 % | 100 % |
| GPU VRAM usage | 60 % | 70 % | 90 % | 95 % | 100 % |
| Storage capacity used | 70 % | 80 % | 90 % | 95 % | 100 % |
| Cache hit rate | 90 % | 80 % | 60 % | 40 % | Below 40 % |
| Bandwidth utilization | 50 % | 60 % | 85 % | 95 % | 100 % |
| Battery level | Above 60 % | Above 50 % | Above 20 % | Above 5 % | Below 5 % |

These thresholds are conceptual baselines. The Capability Model may adjust thresholds dynamically based on the thermal envelope, power state, and other cross-resource dependencies.

### 5.3 Pressure Event Generation

When the Resource Observer (RT-03) detects that a resource metric has crossed a pressure threshold, it generates a `ResourcePressure` event. The event is published on the Event Bus and carries the following conceptual payload:

- **Resource type:** The identifier of the resource experiencing pressure (e.g., `RES_CPU`, `RES_RAM`).
- **Pressure level:** The current pressure level (MONITOR, WARNING, CRITICAL, or EXHAUSTED).
- **Current value:** The metric value that triggered the event.
- **Threshold:** The threshold that was crossed.

The `ResourcePressure` event is observational, not prescriptive (INV-RS-004). It informs subscribers that a threshold has been crossed but does not command specific actions. Each subscriber evaluates the event through its own OEDEO cycle and determines its response autonomously.

Pressure events are throttled to prevent event storms. A single resource type may generate at most one `ResourcePressure` event per two-second window. If multiple thresholds are crossed within that window, only the highest-severity crossing generates an event.

### 5.4 Pressure Escalation and De-Escalation

Pressure escalation follows these rules:

- **Direct escalation:** A resource may escalate directly from NORMAL to any higher level if the metric value crosses the corresponding threshold abruptly.
- **Sequential escalation:** Under gradual pressure increase, escalation proceeds through each level: NORMAL → MONITOR → WARNING → CRITICAL → EXHAUSTED.
- **No skip on de-escalation:** De-escalation must pass through each intermediate level in reverse order. A resource at EXHAUSTED must pass through CRITICAL, WARNING, and MONITOR before returning to NORMAL. This prevents rapid oscillation between pressure levels.
- **Hold time:** A resource must remain at a pressure level for at least two observation cycles before de-escalating to the next lower level. This ensures that transient improvements do not trigger premature recovery.
- **Cross-resource escalation:** Pressure in one resource type may trigger escalation in another. For example, critical CPU thermal pressure may trigger energy pressure escalation even if the battery level is nominal. The Capability Model manages these cross-resource dependencies.

---

## 6. Resource Adaptation

Resource adaptation is the runtime's response to resource pressure. Adaptation is a deterministic, observable, and reversible sequence of adjustments to how pipeline steps consume resources. Adaptation never changes the selected strategy (INV-RS-003) — it changes how that strategy is executed.

### 6.1 Adaptation Levels

Each resource type defines four adaptation levels (0 through 3). These levels correspond to increasing severity of resource pressure and decreasing resource consumption. Adaptation levels are independent per resource type — a system may be at Level 1 for CPU and Level 0 for RAM simultaneously.

#### Level 0: No Adaptation

**Condition:** All resources at NORMAL pressure.

**Behavior:** The runtime operates at full capacity. No resource-conserving measures are active. Pipelines execute at their planned precision, batch size, feature set, and parallelism. The full resource budget is available. No adaptation communication is necessary because no adaptation is occurring.

#### Level 1: Precision and Batch Size Reduction

**Condition:** One or more resources at MONITOR pressure.

**Behaviors available:**

- **Numerical precision reduction:** Floating-point operations may be reduced from the standard precision to a reduced precision where algorithmically appropriate. This reduces CPU and GPU computational load and memory bandwidth consumption.
- **Batch size reduction:** The number of samples processed simultaneously may be reduced. This reduces RAM consumption and per-iteration computation time at the cost of more iterations and potentially noisier gradient estimates.
- **Thread count reduction:** The degree of parallelism may be reduced. This reduces CPU contention at the cost of increased wall-clock time.
- **Cache budget reduction:** The fraction of RAM reserved for cache may be reduced. This frees RAM for essential pipeline operations at the cost of more frequent cache misses.

Level 1 adaptations are typically transparent to the user. They affect performance but not correctness. The runtime may inform the user through an explanation notification (via the Runtime Explanation Generator, RT-09) but does not require user acknowledgment.

#### Level 2: Feature and Algorithm Simplification

**Condition:** One or more resources at WARNING pressure.

**Behaviors available:**

- **Feature subset reduction:** The number of features used by the learning algorithm may be reduced. Feature selection is performed deterministically based on the dataset profile — the least informative features are dropped first. This reduces RAM consumption and computation time.
- **Algorithm simplification:** The learning algorithm may be replaced with a simpler variant within the same algorithm family. For example, a decision tree may be used instead of an ensemble, or a linear model may be used instead of a kernelized model. Algorithm simplification is constrained to preserve the fundamental task type and target variable.
- **Sampling rate reduction:** The fraction of the dataset used for training may be reduced. Sampling is deterministic and stratified to preserve class distributions.
- **I/O throttling:** The I/O Scheduler may reduce the bandwidth allocated to non-critical I/O operations. Checkpoint writes may be deferred, and cache prefetching may be reduced.

Level 2 adaptations may affect the quality of results. The runtime communicates each adaptation to the user through the Runtime Explanation Generator, explaining what was changed, why, and what the expected impact on result quality is. The user may accept the adaptation, adjust the goal, or pause execution.

#### Level 3: Pipeline Suspension and Service Shutdown

**Condition:** One or more resources at CRITICAL or EXHAUSTED pressure.

**Behaviors available:**

- **Pipeline suspension:** The currently executing pipeline step is suspended at the next safe stopping point. A checkpoint is created to capture the suspended state. The pipeline remains suspended until resources recover or the user intervenes.
- **Non-essential service shutdown:** The Visualization Manager (RT-08), Chart Narrative Generator (RT-10), and Runtime Explanation Generator (RT-09) may be suspended. Living charts freeze at their current state. Narrative generation ceases. Only the kernel, Memory Manager, Checkpoint System, and Execution Engine remain active.
- **Emergency cache flush:** All cache entries are evicted to free RAM. All non-essential buffers are released.
- **Checkpoint consolidation:** Multiple checkpoints may be consolidated into a single checkpoint to reduce storage consumption.
- **Graceful degradation notification:** The user is informed that the runtime has entered emergency resource conservation mode. The user is offered options: wait for recovery, cancel the current pipeline, or adjust the goal to a less resource-intensive strategy.

Level 3 adaptations represent significant disruption to the user experience. They are invoked only when continuation without adaptation would cause resource exhaustion and potential data loss.

### 6.2 Adaptation Coordination

Adaptation is not initiated by a single subsystem. It is a coordinated response that follows the OEDEO pattern across multiple subsystems:

1. **Resource Observer (RT-03) detects pressure** and publishes a `ResourcePressure` event (Observe and Evaluate phases).

2. **Capability Model receives the event** and recalculates the execution envelope and resource budgets (Decide phase). The updated budgets are written to the `capability` state category. A `CapabilityUpdated` event is published.

3. **Scheduler (RT-02) observes the updated budgets** and determines whether pending pipeline steps can be dispatched within the new constraints. If not, the Scheduler may defer dispatch and publish a scheduling status update (Decide and Execute phases).

4. **Execution Engine (RT-04) observes the updated budgets** and determines whether the currently executing step can continue within the new constraints. If the step's allocation must be reduced, the Execution Engine applies the appropriate adaptation level (Decide and Execute phases). If adaptation is not possible, the Execution Engine suspends the step and publishes an `ExecutionPaused` event.

5. **Memory Manager (RT-07) observes the updated budgets** and initiates reclamation or cache reduction as needed (Decide and Execute phases).

6. **Runtime Explanation Generator (RT-09) observes the state changes** and generates explanations for each adaptation action (Observe and Execute phases).

The kernel coordinates this sequence through the Degradation Escalation service (defined in RUNTIME_KERNEL.md Section 5.5). The kernel ensures that all subsystems observe the same pressure state before any subsystem adapts, preventing inconsistent adaptation decisions.

### 6.3 Adaptation Communication

The runtime communicates adaptation to the user through three channels:

**Runtime explanations:** The Runtime Explanation Generator (RT-09) produces natural-language explanations for every adaptation action. Each explanation describes what resource triggered the adaptation, what action was taken, and what the expected impact is. Explanations are written to the `runtime_explanations` state category and rendered by the Runtime Explanation Renderer.

**Chart annotations:** The Chart Narrative Generator (RT-10) annotates living charts with adaptation events. When a batch size is reduced, the chart shows a marker at that point with a narrative: "Batch size reduced from 64 to 32 due to memory pressure." This creates a visual timeline of resource adaptation.

**Status indicators:** The user interface displays current resource pressure levels and adaptation levels through status indicators. A user can see at a glance whether the system is operating normally (Level 0), conserving resources (Level 1 or 2), or in emergency mode (Level 3).

### 6.4 Adaptation Restoration

Adaptation is reversed when the resource pressure that triggered it subsides. Restoration follows a controlled sequence:

1. **Pressure de-escalation:** The Resource Observer detects that resource metrics have returned to lower pressure levels for the required hold time.

2. **Budget recalculation:** The Capability Model recalculates budgets with the improved resource availability. Updated budgets are written to the State Repository.

3. **Step-by-step restoration:** Adaptations are reversed in reverse order of application. Level 3 adaptations (pipeline suspension) are restored before Level 2 (feature reduction), which are restored before Level 1 (precision reduction). This ensures that each restoration level has sufficient resources before the next begins.

4. **Stabilization window:** After full restoration, the runtime operates at the restored level for a stabilization window (default: five observation cycles) before considering further adaptation changes. This prevents rapid oscillation between adaptation levels.

5. **User notification:** The Runtime Explanation Generator produces an explanation describing the restoration: what resources recovered, what adaptations were reversed, and what the current operating state is.

---

## 7. Resource Contention

Resource contention occurs when multiple runtime subsystems require the same finite resource simultaneously. The ALR manages contention through priority-based allocation, fair-sharing guarantees, starvation prevention, and deadlock detection.

### 7.1 Priority-Based Allocation

When resource demand exceeds supply, the runtime allocates resources according to a fixed priority hierarchy. Higher-priority activities receive resources before lower-priority activities. This hierarchy is frozen in SAS v1.0 and may not be modified without architectural revision.

| Priority | Activity Type | Examples |
|----------|---------------|----------|
| 1 (highest) | Execution step completion | Currently executing pipeline step, checkpoint creation, recovery operations |
| 2 | Visualization update | Living chart rendering, chart narrative generation |
| 3 | Explanation generation | Runtime explanations, adaptation explanations |
| 4 | Background maintenance | Cache eviction, log rotation, checkpoint consolidation |
| 5 (lowest) | Non-essential housekeeping | Historical data archival, old checkpoint deletion, analytics |

Priority-based allocation is enforced by the kernel's Resource Governance service (RUNTIME_KERNEL.md Section 3.4). The kernel maintains a global view of resource allocation requests and grants priority access to higher-priority activities. A lower-priority activity that holds a resource needed by a higher-priority activity may be preempted.

### 7.2 Fair-Sharing Guarantees

Fair sharing ensures that no single subsystem can monopolize a resource even when operating at the same priority level. The runtime guarantees:

- **Equal allocation within priority:** Subsystems at the same priority level receive equal resource shares when resources are contended. Equal means proportional to the subsystem's base allocation, not necessarily identical quantities.
- **Minimum allocation floor:** Every active subsystem is guaranteed a minimum allocation sufficient to complete its current OEDEO cycle. The floor is defined as 10 % of the subsystem's base allocation for CPU and RAM.
- **No resource hoarding:** A subsystem that holds allocated but unused resources must release them within one OEDEO cycle. The Memory Manager detects hoarding by comparing allocation with actual consumption.

### 7.3 Starvation Prevention

Starvation occurs when a lower-priority subsystem is persistently denied resources because higher-priority subsystems consume all available capacity. The runtime prevents starvation through:

- **Aging:** The effective priority of a waiting allocation request increases proportionally to the time it has been waiting. After five consecutive allocation cycles without service, the request's effective priority rises to match the next higher priority level.
- **Bounded wait:** Every resource allocation request has a maximum wait time. If the request is not satisfied within this bound, the kernel publishes a `FailureDetected` event and the requesting subsystem enters a recovery-eligible state.
- **Proportional allocation:** When two subsystems at the same priority contend for resources, the allocation is proportional to their remaining work. A subsystem with more remaining work receives a proportionally larger share.

### 7.4 Deadlock Detection and Resolution

Deadlock occurs when two or more subsystems each hold a resource needed by the other, creating a circular wait condition. The runtime detects and resolves deadlocks through:

- **Resource allocation graph:** The kernel maintains a conceptual resource allocation graph that tracks which subsystems hold which resources and which resources each subsystem is waiting for. This graph is updated on every allocation and deallocation.
- **Cycle detection:** At each OEDEO cycle, the kernel checks the resource allocation graph for cycles. A cycle indicates a potential deadlock.
- **Preemption:** When a deadlock is detected, the kernel selects a victim subsystem for preemption based on priority (lower priority is preempted first), work completed (subsystem with less completed work is preempted first), and resource held (subsystem holding the most contended resource is preempted first). The preempted subsystem releases its resources and is rolled back to its last checkpoint.
- **Deadlock recovery:** After preemption, the released resources are allocated to the remaining subsystems in the deadlock cycle. The preempted subsystem is recovered from its checkpoint and restarted. Deadlock events are logged in the decision log.

---

## 8. Resource Quality Guarantees

The resource model provides five quality guarantees that hold across all operational conditions, including degradation and recovery.

### 8.1 Observation Never Allocates Resources

Resource observation — the act of measuring CPU utilization, memory usage, storage consumption, or any other metric — must never allocate the resources being measured. This guarantee is derived from INV-RS-001 and is enforced at the architectural level: hardware monitors use pre-allocated, fixed-size buffers for their observations. The act of reading a metric does not consume the metric's resource. Observation is a pure read operation with zero allocation footprint.

This guarantee ensures that observation does not perturb the observed system. A memory monitor that allocates memory to measure memory availability would distort the measurement and potentially trigger the very pressure condition it was designed to detect. The pre-allocated buffer architecture eliminates this risk entirely.

### 8.2 Resource Pressure Events Are Always Observational

Resource pressure events — `ResourcePressure`, `CapabilityUpdated` — are always observational. They inform subscribers about resource conditions but never command specific actions. This guarantee is derived from INV-RS-004 and ensures that subsystem autonomy is preserved.

When the Resource Observer detects that CPU utilization has crossed the WARNING threshold, it publishes a `ResourcePressure` event with the resource type, current value, and threshold. The Execution Engine receives this event, evaluates it through its own OEDEO cycle, and decides autonomously whether to reduce precision, reduce thread count, or take no action at all. The event does not dictate which action to take. This separation between observation and action is fundamental to the ALR's subsystem autonomy model.

### 8.3 Adaptation Never Changes the Selected Strategy

Resource adaptation adjusts execution parameters within the bounds of the current strategy. It may reduce precision, reduce batch size, sample data, or simplify the algorithm within the same algorithm family. It must not change the strategy: the task type, the target variable, or the fundamental approach. This guarantee is derived from INV-RS-003 and INV-EX-004.

The strategy is the user's informed choice, recommended by the Knowledge Engine and explicitly approved by the user. Changing the strategy during adaptation would bypass the user's informed consent and violate the Learning Bridge principle. The runtime guarantees that adaptation operates strictly within the strategy boundaries defined at pipeline construction time. If resource conditions are so severe that the current strategy cannot be executed even at maximum adaptation, the runtime suspends the pipeline rather than changing the strategy.

### 8.4 Budget Violations Trigger Predictable Responses

When a subsystem exceeds its resource budget, the runtime responds with a predictable, deterministic sequence:

1. **Detection:** The violating subsystem detects that its allocation has been exceeded during its OEDEO cycle. Alternatively, the Memory Manager detects the violation through state observation.

2. **Notification:** The violating subsystem publishes a `ResourcePressure` event (or the Memory Manager publishes it on the subsystem's behalf). The event includes the resource type, the exceeded budget, and the current consumption.

3. **Containment:** The Memory Manager or kernel reduces the violating subsystem's budget for the next allocation cycle. If the violation persists, the subsystem may be preempted to prevent resource exhaustion from affecting other subsystems.

4. **Recovery:** The violating subsystem is expected to adjust its behavior to operate within the reduced budget. If the subsystem cannot operate within the new budget, it transitions to a failed state and the Recovery Manager initiates recovery.

5. **Logging:** Every budget violation is recorded in the decision log with full context: subsystem identifier, resource type, budget value, consumption value, action taken.

Budget violations are not exceptional events in a degradation context. They are expected when resources are under pressure and adaptation is active. The predictable response ensures that violations are handled consistently regardless of which subsystem commits them.

### 8.5 Resource Exhaustion Does Not Cause Data Loss

Resource exhaustion — the complete consumption of a resource — must never cause data loss. This guarantee is the most critical safety property of the resource model. It is enforced through multiple mechanisms:

- **Reserved budget:** The reserved budget (Section 4.3) ensures that the kernel and critical subsystems always have sufficient resources to create a final checkpoint and perform an orderly shutdown.
- **Checkpoint before exhaustion:** When a resource enters CRITICAL pressure, the kernel triggers an immediate checkpoint (if the pipeline has reached a consistent state). This ensures that the most recent work is preserved before emergency adaptation occurs.
- **Graceful suspension, not crash:** When a resource reaches EXHAUSTED pressure, the runtime suspends pipeline execution rather than crashing. Suspension preserves the current state in memory and on disk. The checkpoint created before suspension enables resumption when resources recover.
- **No overwrite on failure:** A failed write operation (caused by storage exhaustion) never overwrites existing data. The I/O Scheduler ensures that write operations are verified before existing data is replaced. If a write fails, the existing checkpoint or result file remains intact.
- **User data protection:** User data categories (`current_goal`, `user_preferences`, `workspace_state`, `user_action_history`) are protected from resource-exhaustion-induced corruption by being stored separately from volatile pipeline state. The Workspace Manager ensures that user data is flushed to persistent storage at every user action boundary.

These five guarantees collectively ensure that the ALR's resource model is safe, deterministic, and observable under all resource conditions. They are not aspirational — they are architectural commitments enforced by the kernel, the State Repository, the Checkpoint System, and the invariants defined in RUNTIME_INVARIANTS.md.

---

## 9. Relationship with Runtime Documents

The Resource Model is one document in a family of runtime specifications. Each document addresses a specific aspect of runtime behavior, and all documents are consistent with each other and with the SAS v1.0 architecture. The following relationships define how RESOURCE_MODEL.md interacts with other blueprint documents.

### 9.1 RUNTIME_KERNEL.md

RUNTIME_KERNEL.md defines the central coordination services of the runtime layer. The resource model relies on the kernel's Resource Governance service (Section 3.4) for contention resolution and budget enforcement, the Resource Observation Aggregation service (Section 5.4) for collecting and distributing resource observations, and the Degradation Escalation service (Section 5.5) for coordinating adaptation responses. The kernel's global phase management ensures that resource governance adapts to the current lifecycle state — for example, reducing observation frequency during the Suspended phase.

### 9.2 OEDEO_RUNTIME.md

OEDEO_RUNTIME.md specifies the universal action pattern for all runtime operations. Resource observation occurs during the Observe phase of every OEDEO cycle. Resource evaluation (pressure detection, budget comparison) occurs during the Evaluate phase. Resource adaptation decisions occur during the Decide phase. Resource adaptation execution occurs during the Execute phase. Confirmation of adaptation effects occurs during the Observe Again phase. The resource model is thus enacted entirely within the OEDEO framework — there are no resource operations outside OEDEO.

### 9.3 STATE_MACHINE.md

STATE_MACHINE.md defines the execution engine state machine and the resource observer state machine. The resource observer's state machine includes dedicated states for monitoring, alerting, and escalating (defined in STATE_MACHINE.md Section 3.4). The execution engine's state machine includes transitions triggered by resource pressure — for example, the transition from RUNNING to PAUSED may be initiated by resource exhaustion. The resource model provides the pressure detection and adaptation logic that drives these state transitions.

### 9.4 CAPABILITY_MODEL.md

The Capability Model is the component that interprets raw hardware metrics into resource budgets, execution envelopes, and degradation thresholds. RESOURCE_MODEL.md defines the conceptual framework for what these budgets, envelopes, and thresholds represent and how they are used. CAPABILITY_MODEL.md defines how they are computed. The two documents are complementary: the resource model specifies the "what" and "why," while the capability model specifies the "how."

### 9.5 MEMORY_MODEL.md

MEMORY_MODEL.md defines the Memory Manager's (RT-07) allocation and reclamation strategies. RESOURCE_MODEL.md defines the RAM and cache resource types, their pressure levels, and the adaptation behaviors available to the Memory Manager. The memory model operates within the resource model's framework: it respects RAM budgets, responds to RAM pressure events, and implements RAM adaptation levels.

### 9.6 RUNTIME_INVARIANTS.md

RUNTIME_INVARIANTS.md defines the immutable rules that all runtime behavior must obey. The following invariants are directly relevant to the resource model:

- **INV-RS-001** (Resource Observation Never Allocates Resources): Enforces the observation purity guarantee (Section 8.1).
- **INV-RS-002** (Degradation Never Exceeds Pre-Defined Levels): Ensures adaptation follows the defined level sequence (Section 6.1).
- **INV-RS-003** (Degradation Never Changes the Selected Strategy): Protects strategy integrity during adaptation (Section 8.3).
- **INV-RS-004** (Resource Pressure Events Are Observational, Not Prescriptive): Preserves subsystem autonomy (Section 8.2).
- **INV-OB-003** (Observation Does Not Consume Significant Resources): Enforces the observation overhead budget (Section 3.3).
- **INV-OB-004** (Observation Frequency Is Bounded): Ensures observation frequencies are bounded (Section 3.1).

### 9.7 STATE_FLOW.md

STATE_FLOW.md defines the state categories that carry resource information. The resource model directly uses the `cpu_metrics` category (written by HW-01), `memory_metrics` category (written by HW-02), `storage_metrics` category (written by HW-03), `capability` category (written by HW-05 and RT-03), and `memory_allocation` category (written by RT-07). The state ownership matrix in STATE_FLOW.md Section 8 specifies which subsystems write and read each category, ensuring that resource observation follows the single-writer rule (INV-ST-002).

### 9.8 SUBSYSTEM_INTERACTION.md

SUBSYSTEM_INTERACTION.md defines how the 31 subsystems of the ALR architecture interact. The resource model governs the interactions of the hardware-layer monitors (HW-01 through HW-07) with the runtime-layer subsystems (RT-01 through RT-10). Specifically:

- HW-01 CPU Monitor writes `cpu_metrics` → RT-03 Resource Observer reads `cpu_metrics` → Capability Model updates budgets.
- HW-02 Memory Monitor writes `memory_metrics` → RT-07 Memory Manager reads `memory_metrics` for allocation governance.
- HW-03 Storage Monitor writes `storage_metrics` → HW-06 I/O Scheduler coordinates bandwidth.
- RT-03 Resource Observer publishes `ResourcePressure` → All subscribers observe and respond autonomously.

The subsystem interaction model ensures that every resource observation, budget calculation, and adaptation action follows the indirect communication rules defined in REFINEMENT_05_RUNTIME_COMMUNICATION.md.

---

## Document Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| v1.0 | 2026-07-05 | ALR Architecture Team | Initial approved release — frozen per SBRC v1.0 |

---

*End of RESOURCE_MODEL.md — Resource Model Specification v1.0*
