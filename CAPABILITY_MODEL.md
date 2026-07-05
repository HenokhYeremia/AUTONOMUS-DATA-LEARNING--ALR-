# Capability Model — Autonomous Learning Runtime (ALR)

**Document ID:** ALR-KE-01  
**Version:** 1.0  
**Status:** APPROVED  
**Architecture Reference:** System Blueprint (SBRC v1.0)  
**Governance Owner:** KE-01 Capability Model / HW-05 Hardware Profiler  
**Supersedes:** None  

---

## Table of Contents

1. [Purpose](#1-purpose)  
2. [Capability Levels](#2-capability-levels)  
   2.1 [FULL](#21-full)  
   2.2 [STANDARD](#22-standard)  
   2.3 [LIMITED](#23-limited)  
   2.4 [MINIMAL](#24-minimal)  
3. [Hardware Profiles](#3-hardware-profiles)  
4. [Execution Classes](#4-execution-classes)  
5. [Adaptive Policies](#5-adaptive-policies)  
6. [Capability Estimation](#6-capability-estimation)  
7. [Capability Evolution](#7-capability-evolution)  
8. [Capability Model Governance](#8-capability-model-governance)  
9. [Relationship with Runtime Documents](#9-relationship-with-runtime-documents)  

---

## 1. Purpose

The Autonomous Learning Runtime operates across a deliberately broad spectrum of hardware — from single-board computers with constrained memory and no graphics acceleration to high-end workstations equipped with dedicated accelerators and abundant system memory. No two deployments share identical resource budgets, thermal envelopes, or performance characteristics. The Capability Model exists to bridge this heterogeneity: it provides a structured, deterministic framework through which the runtime assesses its own hardware environment and selects a mode of operation that maximizes reliability, predictability, and resource efficiency without requiring manual configuration by the user.

At its core, the Capability Model answers a deceptively simple question: *What can this runtime safely and effectively do on this hardware, right now?* The answer is not static. Hardware conditions change during operation — thermal throttling reduces effective clock speeds, background processes consume memory, battery-powered devices transition between power states, and external accelerators may be connected or disconnected. The model therefore defines not a single classification but a dynamic state that evolves in response to real-time measurements from the hardware monitoring subsystems. Every capability transition is governed by explicit policies that prioritise stability, prevent oscillation, and ensure that the user is never left with a runtime that silently degrades without notice.

The model serves as the single source of truth for capability decisions throughout the runtime. The scheduler consults it before admitting new tasks. The memory manager references it when selecting allocation strategies. The hardware profiler updates it when sensor data indicates a material change in resource availability. All of these subsystems read from the same capability state, which is maintained by the KE-01 Capability Model component and updated by the HW-05 Hardware Profiler. Because the capability state is defined at system scope in the state machine, every subsystem observes the same capability level at any given instant, eliminating the possibility of conflicting interpretations of hardware capacity.

Beyond internal coordination, the Capability Model provides a compact, human-readable representation of the runtime's operational posture. A user inspecting the runtime can determine at a glance whether the system is operating at FULL capability with all execution classes available, or at MINIMAL capability where only the most essential functions are active. This transparency extends to the notification system: whenever the capability level changes, a CapabilityUpdated event is emitted, and the runtime may surface a descriptive message explaining the change, its cause, and any expected impact on workload execution. The Capability Override mechanism further empowers the user to voluntarily select a lower capability level when conserving resources or reducing thermal output is more important than peak throughput.

In summary, the Capability Model is not an optimisation hint or a performance dashboard — it is a foundational governance mechanism embedded in the runtime's architecture. It transforms raw, noisy, heterogeneous hardware measurements into a small set of discrete, actionable capability states. It ensures that every algorithm that enters execution does so under conditions that the hardware can sustain. And it does all of this autonomously, without requiring the user to profile their hardware, write configuration files, or understand the intricate dependencies between memory bandwidth, core count, and numerical precision. The runtime observes, classifies, and adapts. The Capability Model is the classification engine at the heart of that adaptation.

---

## 2. Capability Levels

The runtime defines four discrete capability levels. These levels are ordered monotonically: FULL represents the highest resource availability and the broadest execution envelope; MINIMAL represents the lowest resource availability and the narrowest execution envelope. Every level is a strict superset of the capabilities available at the next lower level — that is, anything that can run at MINIMAL can also run at LIMITED, STANDARD, and FULL, but the reverse is not true. This hierarchical design ensures that work scheduled at a higher capability level is never stranded when a downgrade occurs; the runtime simply suspends or reschedules work that exceeds the new level's execution class restrictions.

Each capability level is defined along four dimensions: a qualitative description of what the level represents, the hardware resource thresholds that qualify a system for that level, the quality of service that the runtime guarantees at that level, and the set of execution classes that are permitted. The following subsections specify each level in full.

### 2.1 FULL

**Description.** FULL capability is the runtime's unrestricted operating mode. All features are enabled, all optimisation paths are active, and the runtime assumes that it has uncontested access to abundant computational, memory, and storage resources. This is the level at which the runtime can execute the most demanding algorithms — full-dataset in-memory processing, ensemble methods with hundreds of base learners, GPU-accelerated tensor operations, and multi-threaded parallel pipelines — all with the expectation of predictable, high-throughput execution. FULL capability is the runtime's default expectation on a dedicated workstation or server-class machine where the runtime is the primary compute consumer.

**Hardware Requirements (Conceptual).** To qualify for FULL capability, the hardware must satisfy all of the following conditions, as determined by the HW-05 Hardware Profiler during initial estimation and continuously verified during execution:

- Available system memory sufficient to hold the largest expected working set with overhead for runtime data structures, intermediate buffers, and operating system pressure. The concrete threshold is derived from the memory characterisation performed by HW-02 Memory Monitor and HW-07 Memory Manager.
- CPU resources that include multiple physical cores with support for simultaneous multithreading and a sustained clock frequency above the threshold required for real-time scheduler responsiveness. These characteristics are measured by HW-01 CPU Monitor.
- A GPU or dedicated accelerator with sufficient device memory and compute capability to offload tensor operations without fallback to host-side emulation. This assessment is performed by HW-05 Hardware Profiler in coordination with HW-04 Resource Observer.
- Storage throughput adequate for checkpoint I/O, model serialisation, and dataset streaming without introducing latency that degrades scheduler quality-of-service guarantees. HW-03 Storage Monitor provides the measurements for this determination.
- Thermal headroom that permits sustained full-load operation without triggering throttling within the expected duration of a typical workload epoch. This constraint is evaluated continuously by HW-04 Resource Observer.
- An energy supply (battery or line power) that can sustain the peak power draw of the fully utilised hardware configuration for the duration of the workload.

**Guaranteed Quality Level.** At FULL capability, the runtime guarantees that all admitted workloads will receive the resources they requested at admission time. No workload is starved, preempted, or degraded due to resource contention unless a hardware fault or external pressure (e.g., operating system memory reclaim) intervenes. The scheduler operates with its most aggressive concurrency model, and the memory manager permits large contiguous allocations. The runtime further guarantees that capability degradation will not be initiated autonomously: degradation is disabled at this level, and any transition away from FULL must be triggered either by a hardware event that invalidates the resource thresholds or by an explicit user override.

**Available Execution Classes.** All execution classes defined in Section 4 are available at FULL capability: FULL_PRECISION, STANDARD_PRECISION, MIXED_PRECISION, BATCH_TRAINING, FULL_DATASET, STREAMING, ENSEMBLE, SINGLE_MODEL, GPU_ACCELERATED, MULTI_THREADED, and SINGLE_THREADED. No restrictions apply.

**Degradation Disabled.** The runtime will not autonomously degrade from FULL. The scheduler will not reject work, the memory manager will not fall back to conservative allocation strategies, and the hardware profiler will not request a capability change unless it detects a confirmed, sustained violation of the hardware requirements enumerated above. A single transient spike in memory pressure or a brief thermal excursion is insufficient to trigger degradation; the hysteresis policy described in Section 5 must observe a persistent condition before downgrade is initiated.

### 2.2 STANDARD

**Description.** STANDARD capability represents the runtime's normal operating mode on moderately provisioned hardware. Most features are available, and the runtime still delivers robust throughput for typical workloads, but certain optimisation paths that are disproportionately sensitive to memory bandwidth or memory capacity are disabled. The runtime assumes that the hardware can support concurrent execution of multiple moderate-complexity algorithms, but it will not attempt to load entire datasets into memory or launch GPU kernels that require large device buffers. STANDARD is the expected capability level on contemporary laptops with integrated graphics and on desktop machines with moderate memory configurations.

**Hardware Requirements (Conceptual).** To qualify for STANDARD capability, the hardware must satisfy all of the following:

- Available system memory within a range that supports comfortable multitasking but falls below the threshold required for FULL capability. The runtime adapts its allocation strategy to avoid exhausting system memory under peak load.
- CPU resources that include at least two physical cores with a base frequency sufficient for the scheduler's medium-throughput operating mode. Single-core and low-frequency multicore configurations are evaluated against this threshold by HW-01 CPU Monitor.
- A GPU or accelerator, if present, is treated as a best-effort resource. GPU-accelerated execution classes are permitted, but the runtime does not require a dedicated accelerator for STANDARD qualification and will not degrade to LIMITED solely because no GPU is detected.
- Storage throughput that meets or exceeds the minimum required for streaming I/O without blocking the scheduler's dispatch loop. HW-03 Storage Monitor provides the measurements.
- Thermal characteristics that permit sustained moderate-load operation. The runtime expects that full-load operation on all cores may eventually trigger thermal throttling, and it compensates by restricting the available execution classes to exclude the most thermally intensive workloads.
- An energy supply capable of sustaining moderate load for the expected duration of a typical workload.

**Guaranteed Quality Level.** At STANDARD capability, the runtime guarantees that every admitted workload will complete, but it does not guarantee that all workloads will execute at their preferred precision or with their preferred parallelism. The scheduler may serialise workloads that would have run concurrently at FULL. The memory manager employs conservative allocation strategies that reserve overhead for unexpected allocation requests. The runtime guarantees that no workload will fail due to resource exhaustion within the bounds of its admitted resource budget; if memory pressure rises unexpectedly, the runtime will invoke degradation to LIMITED rather than allow an allocation failure.

**Available Execution Classes.** All execution classes are available at STANDARD capability *except* memory-intensive classes that require in-memory full-dataset processing. Specifically, FULL_DATASET is excluded. The rationale is that full-dataset processing imposes a memory footprint proportional to the dataset size, and on a system that qualifies only for STANDARD, that footprint risks exhausting system memory. All other execution classes — FULL_PRECISION, STANDARD_PRECISION, MIXED_PRECISION, BATCH_TRAINING, STREAMING, ENSEMBLE, SINGLE_MODEL, GPU_ACCELERATED, MULTI_THREADED, and SINGLE_THREADED — remain available.

**Degradation Available if Needed.** The runtime may autonomously degrade from STANDARD to LIMITED if the hardware monitoring subsystems detect a sustained violation of the STANDARD hardware requirements. Degradation is not immediate: the hysteresis policy ensures that transient conditions do not trigger unnecessary downgrades. The runtime may also degrade at the explicit request of the user via the Capability Override mechanism.

### 2.3 LIMITED

**Description.** LIMITED capability is the runtime's constrained operating mode. Only core features are available, and the runtime expects that it must adapt aggressively to resource pressure. This level is typical on low-power laptops, netbooks, and single-board computers where memory is tight, the CPU offers limited parallelism, and no GPU acceleration is present. The runtime makes no assumptions about resource abundance; it allocates conservatively, schedules serially or with minimal concurrency, and uses reduced-precision numerical representations to lower memory and compute requirements. The user should expect that workloads will take longer, that larger datasets must be processed in a streaming fashion rather than loaded entirely into memory, and that ensemble methods are unavailable.

**Hardware Requirements (Conceptual).** To qualify for LIMITED capability, the hardware must satisfy all of the following:

- Available system memory sufficient to hold the runtime's core data structures plus the working set of a single lightweight algorithm. The threshold is derived from the minimum memory required for SINGLE_MODEL execution at STANDARD_PRECISION.
- CPU resources that include at least one physical core capable of sustaining a minimum base frequency. Multi-core parallelism is not required; the runtime will execute single-threaded by default.
- No GPU requirement. The runtime will treat GPU absence as the baseline and will not degrade further due to lack of acceleration.
- Storage throughput sufficient for sequential read and write operations at a rate that does not cause the scheduler to stall waiting for I/O. Random-access throughput requirements are relaxed.
- Thermal characteristics that support sustained low-load operation. The runtime monitors temperature and may insert idle cycles if thermal limits are approached.
- An energy supply that can sustain low-load operation. Battery-powered operation at low charge levels is expected and tolerated.

**Guaranteed Quality Level.** At LIMITED capability, the runtime guarantees that workloads will eventually complete, but it provides no guarantees about throughput, latency, or precision. The scheduler admits only lightweight algorithms and may queue them for sequential execution. The memory manager operates in its most conservative mode, preferring small allocations and early eviction of cached data. The runtime guarantees that it will not exhaust system memory under normal operating conditions, but it cannot guarantee that workloads will execute at their requested precision or with their preferred parallelism. The user is notified at admission time if a workload's requirements exceed the current capability level.

**Available Execution Classes.** At LIMITED capability, only lightweight algorithm classes are permitted: MIXED_PRECISION (to reduce memory and compute footprint), STREAMING (to process datasets that exceed available memory), SINGLE_MODEL (to avoid the memory and compute overhead of ensemble methods), SINGLE_THREADED (to avoid the scheduling complexity and resource contention of parallel execution), and STANDARD_PRECISION (as a fallback when mixed precision is unsuitable). The following classes are explicitly unavailable: FULL_PRECISION, BATCH_TRAINING, FULL_DATASET, ENSEMBLE, GPU_ACCELERATED, and MULTI_THREADED.

**Degradation Expected During Execution.** The runtime expects that it may need to degrade further to MINIMAL during execution if resource pressure intensifies. For example, a LIMITED system running on battery power may experience a drop in available memory as the operating system reclaims pages for background processes, or the CPU may throttle due to accumulated heat. The runtime monitors these conditions continuously and transitions to MINIMAL when thresholds are breached. Degradation at LIMITED is treated as a routine adaptation rather than an exceptional event.

### 2.4 MINIMAL

**Description.** MINIMAL capability is the runtime's survival mode. Only essential features are available, and the runtime adapts aggressively to the most constrained hardware environments. This level is typical on embedded devices, very low-end single-board computers, virtual machines with minimal resource allocations, and systems that are under extreme memory pressure from co-located processes. The runtime's primary objective at MINIMAL is to remain operational and make progress on workloads — any progress — without exhausting resources or crashing. All non-essential features are disabled, all precision is reduced, and all parallelism is eliminated. The runtime operates in a single-threaded, streaming, batch-oriented mode that minimises its instantaneous resource footprint.

**Hardware Requirements (Conceptual).** To qualify for MINIMAL capability, the hardware must satisfy all of the following:

- Available system memory sufficient to hold the runtime's absolute minimum data structures plus one in-flight data batch. The threshold is the lowest memory configuration under which the runtime can initialise and admit a single workload.
- CPU resources that include at least one physical core capable of executing instructions at the minimum frequency required for basic computation. The core may be an in-order, low-frequency design typical of embedded ARM processors.
- No GPU requirement. The runtime will not attempt to initialise or use any GPU resources.
- Storage throughput sufficient for sequential read operations at a rate that allows batch processing to make forward progress. Write throughput requirements are relaxed to the minimum required for checkpoint serialisation.
- Thermal characteristics that permit indefinite low-load operation. The runtime will actively reduce its computational intensity if temperature rises.
- An energy supply that can sustain low-load operation, including battery operation at critically low charge levels.

**Guaranteed Quality Level.** At MINIMAL capability, the runtime guarantees only that it will remain operational and that it will make progress on admitted workloads. There are no guarantees about throughput, latency, precision, or concurrency. The scheduler admits only the lightest workloads and executes them strictly sequentially. The memory manager operates in emergency mode, releasing all caches, pre-emptively evicting non-critical data, and using the smallest feasible allocation granularity. The runtime guarantees that it will not crash due to resource exhaustion under normal operating conditions, but it may suspend workload execution if resources become critically scarce.

**Available Execution Classes.** At MINIMAL capability, only the most essential execution classes are permitted: SINGLE_MODEL (single-model methods only), STREAMING (batch-oriented, out-of-core processing), and SINGLE_THREADED (sequential execution on a single core). All other classes — FULL_PRECISION, STANDARD_PRECISION, MIXED_PRECISION, BATCH_TRAINING, FULL_DATASET, ENSEMBLE, GPU_ACCELERATED, and MULTI_THREADED — are unavailable.

**Degradation Active from Start.** Unlike higher capability levels, where degradation is a response to changing conditions, MINIMAL capability begins with degradation fully active. The runtime assumes the worst-case resource scenario from the moment it starts and applies all conservative policies immediately. There is no grace period and no optimistic initial allocation. The runtime may upgrade to LIMITED if resource conditions improve, but it will never autonomously upgrade beyond LIMITED without explicit hardware reconfiguration or user intervention.

---

## 3. Hardware Profiles

Hardware profiles provide a taxonomic classification of the systems on which the runtime may be deployed. Each profile captures the typical and minimum characteristics of a class of hardware, enabling the Capability Model to perform a rapid initial capability estimation before the more precise continuous estimation mechanisms (described in Section 6) refine the classification. Profiles are not capability levels — two different profiles may map to the same capability level depending on their measured characteristics — but they provide a useful shorthand for reasoning about the runtime's behaviour on broad families of hardware.

The HW-05 Hardware Profiler assigns a hardware profile during system initialisation by querying the hardware monitoring subsystems (HW-01 through HW-04) for their initial measurements. The profile may be updated if the hardware configuration changes — for example, if an external GPU is connected or if RAM is added — but it is generally stable across a single runtime session. The following subsections define every supported hardware profile.

### DESKTOP_HIGH

**CPU Characteristics.** Multiple physical cores, eight or more, with support for simultaneous multithreading. Sustained clock frequencies in the high range. Architecture typically x86-64 with out-of-order execution and large caches (L2 and L3). Vector extension support for SIMD operations.

**RAM Characteristics.** Dedicated system memory exceeding a high threshold, typically above 16 GB. Memory bandwidth sufficient to feed all cores concurrently without stalls. The minimum viable RAM for this profile is established by the HW-02 Memory Monitor based on the runtime's memory characterisation.

**GPU Characteristics.** One or more dedicated graphics processors or compute accelerators with dedicated video memory. The GPU memory capacity is sufficient to hold large tensors and model parameters without spilling to host memory. Tensor core or equivalent specialised compute units are expected. CUDA-capable or equivalent compute API is available.

**Storage Characteristics.** Solid-state storage with high throughput. Typical capacity in the high range. Minimum viable throughput is determined by the HW-03 Storage Monitor and must be sufficient for checkpoint and dataset I/O without introducing scheduler latency.

**Energy Characteristics.** Line-powered or high-capacity battery. Thermal design power in the high range with active cooling. Thermal headroom permits sustained full-load operation for extended durations.

**Mapping to Capability Level.** DESKTOP_HIGH profiles typically map to FULL capability, unless the continuous estimation process identifies a material deficiency in one or more dimensions.

### DESKTOP_STANDARD

**CPU Characteristics.** Multiple physical cores, typically four to eight, with simultaneous multithreading optional. Sustained clock frequencies in the medium-to-high range. Architecture x86-64 with out-of-order execution. Moderate caches.

**RAM Characteristics.** System memory in the moderate range, typically 8 to 16 GB. Memory bandwidth adequate for most workloads but may become a bottleneck for memory-intensive algorithms. Minimum viable RAM is derived from the STANDARD hardware requirements.

**GPU Characteristics.** Integrated graphics processor or a low-to-moderate discrete GPU. Shared memory architecture for integrated GPUs; dedicated memory for discrete GPUs may be limited. The runtime treats the GPU as a best-effort resource at this profile level.

**Storage Characteristics.** Solid-state storage with moderate throughput, or hard-disk storage with acceptable sequential performance. Typical capacity in the moderate range.

**Energy Characteristics.** Line-powered. Moderate thermal design power with active cooling. Sustained full-load operation is possible but may trigger thermal throttling after extended periods.

**Mapping to Capability Level.** DESKTOP_STANDARD profiles map to STANDARD capability, with possible degradation to LIMITED under sustained load.

### LAPTOP_STANDARD

**CPU Characteristics.** Two to four physical cores, with simultaneous multithreading optional. Sustained clock frequencies in the medium range. Architecture x86-64 or ARM64. Caches are smaller than desktop-class processors.

**RAM Characteristics.** System memory in the moderate range, typically 4 to 8 GB. Memory bandwidth is adequate for typical workloads but insufficient for full-dataset processing. Minimum viable RAM is at the lower bound of the STANDARD requirement.

**GPU Characteristics.** Integrated graphics processor with shared system memory. No dedicated video memory. The GPU is available for compute but with significant performance limitations.

**Storage Characteristics.** Solid-state storage with moderate throughput. Typical capacity in the moderate to low range. Minimum viable throughput supports streaming I/O.

**Energy Characteristics.** Battery-powered with line-power option. Thermal design power is moderate with passive or active cooling. Thermal throttling may occur under sustained moderate-to-heavy load, especially on battery power. Energy efficiency is a significant consideration.

**Mapping to Capability Level.** LAPTOP_STANDARD profiles map to STANDARD capability, with a higher likelihood of downgrade to LIMITED under battery power or thermal stress.

### LAPTOP_LOW

**CPU Characteristics.** Two physical cores, typically without simultaneous multithreading. Sustained clock frequencies in the low-to-medium range. Architecture x86-64 or ARM64. Small caches.

**RAM Characteristics.** System memory in the low range, typically 2 to 4 GB. Memory bandwidth is constrained. The runtime must operate conservatively to avoid exhausting memory.

**GPU Characteristics.** Integrated graphics processor with shared memory. GPU compute is unreliable due to memory pressure and driver limitations.

**Storage Characteristics.** Solid-state or eMMC storage with modest throughput. Typical capacity in the low range. Random-access performance may be poor.

**Energy Characteristics.** Battery-powered. Low thermal design power with passive cooling. Thermal throttling is expected under sustained load. Energy efficiency is a primary concern.

**Mapping to Capability Level.** LAPTOP_LOW profiles map to LIMITED capability. Upgrade to STANDARD is possible only if the system is line-powered and thermal conditions permit.

### NETBOOK

**CPU Characteristics.** One or two physical cores, in-order or simple out-of-order design. Sustained clock frequencies in the low range. Architecture x86-64 (low-power) or ARM64. Minimal caches.

**RAM Characteristics.** System memory in the very low range, typically 1 to 2 GB. Memory bandwidth is severely constrained. The runtime must operate in its most memory-efficient mode.

**GPU Characteristics.** No GPU, or a very low-power integrated graphics processor with shared memory. GPU compute is not available.

**Storage Characteristics.** eMMC or low-end solid-state storage with low throughput. Typical capacity in the very low range. Storage performance is a bottleneck for any I/O-intensive operation.

**Energy Characteristics.** Battery-powered with low capacity. Very low thermal design power. Passive cooling. Thermal constraints are tight.

**Mapping to Capability Level.** NETBOOK profiles map to MINIMAL capability. The runtime begins in degradation-active mode and may upgrade to LIMITED only if resource conditions are favourable and sustained.

### SBC (Single Board Computer)

**CPU Characteristics.** One to four physical cores, ARM or RISC-V architecture, typically in-order or simple out-of-order. Clock frequencies in the low-to-medium range. Very small caches.

**RAM Characteristics.** System memory in the very low to low range, typically 512 MB to 4 GB. Memory bandwidth is severely constrained and shared with the GPU if present. Memory is often shared between CPU and GPU.

**GPU Characteristics.** Integrated graphics processor (if present) with shared memory and limited compute capability. Many SBCs have no GPU at all. GPU compute is generally unavailable.

**Storage Characteristics.** MicroSD card, eMMC, or SATA-connected solid-state storage. Throughput varies widely but is generally low. Latency is high compared to desktop storage.

**Energy Characteristics.** Line-powered via USB or low-voltage DC. Very low thermal design power. Passive cooling is common; some SBCs include small heatsinks or fans. Thermal constraints are significant.

**Mapping to Capability Level.** SBC profiles map to LIMITED or MINIMAL capability, depending on the specific memory and core configuration. A 4 GB SBC may qualify for LIMITED; a 512 MB SBC qualifies for MINIMAL.

### MOBILE

**CPU Characteristics.** Two to eight cores in a big.LITTLE or heterogeneous architecture. Performance cores and efficiency cores with different frequency ranges. Sustained clock frequencies are limited by thermal and power constraints. Architecture ARM64.

**RAM Characteristics.** System memory in the low range, typically 2 to 4 GB. Memory bandwidth is constrained and shared with the GPU and other SoC components.

**GPU Characteristics.** Integrated graphics processor with shared memory. GPU compute is available through vendor-specific APIs but with significant performance limitations and driver fragmentation.

**Storage Characteristics.** Solid-state storage (UFS or eMMC) with moderate sequential throughput but variable random-access performance. Typical capacity in the moderate range.

**Energy Characteristics.** Battery-powered with stringent power budgets. Very low thermal design power with passive cooling. Thermal throttling is aggressive. Energy efficiency is the dominant design constraint.

**Mapping to Capability Level.** MOBILE profiles map to LIMITED or MINIMAL capability. Battery state of charge and thermal headroom heavily influence the capability level.

---

## 4. Execution Classes

Execution classes are the fundamental units of computational work that the capability model enables, restricts, or prohibits at each capability level. Each class represents a distinct combination of numerical precision, concurrency model, data access pattern, and algorithmic complexity. The capability model does not define how these classes are implemented — that is the domain of the RUNTIME_KERNEL and the scheduler — but it specifies which classes are admissible under which capability conditions. This section enumerates every execution class, describes its resource signature, and documents its dependencies.

### FULL_PRECISION

Full-precision execution uses 64-bit floating-point arithmetic (float64) for all numerical operations. This class provides the highest numerical accuracy and is required for algorithms that are sensitive to rounding error, such as certain optimisation procedures, numerical solvers, and reference implementations that must match bit-exact results. FULL_PRECISION imposes the highest memory and compute cost per operation of any precision class: each value occupies 8 bytes, and arithmetic operations consume more power and produce more heat than their lower-precision equivalents. The runtime enables FULL_PRECISION only at FULL and STANDARD capability levels, where memory capacity and thermal headroom are sufficient to sustain the overhead.

### STANDARD_PRECISION

Standard-precision execution uses 32-bit floating-point arithmetic (float32) for numerical operations. This class offers a balanced trade-off between accuracy and resource efficiency: each value occupies 4 bytes, arithmetic throughput is approximately twice that of FULL_PRECISION on most hardware, and memory bandwidth consumption is halved. STANDARD_PRECISION is the runtime's default precision class and is available at every capability level except MINIMAL. The numerical accuracy of STANDARD_PRECISION is sufficient for the vast majority of machine learning and data analysis workloads.

### MIXED_PRECISION

Mixed-precision execution uses a combination of 16-bit and 32-bit floating-point arithmetic, applying lower precision where numerical sensitivity is low and higher precision where it is required. This class reduces memory footprint and bandwidth while preserving accuracy in critical computations. MIXED_PRECISION requires runtime support for precision-aware computation and is available at FULL, STANDARD, and LIMITED capability levels. At MINIMAL, the runtime does not have the overhead budget for mixed-precision management and defaults to the lowest available uniform precision.

### BATCH_TRAINING

Batch-training execution processes data in mini-batches, updating model parameters after each batch using gradient-based optimisation methods. This class is the standard training pattern for supervised and unsupervised learning algorithms. BATCH_TRAINING requires sufficient memory to hold one mini-batch plus model parameters and intermediate gradient buffers. It is available at FULL and STANDARD capability levels. At LIMITED and MINIMAL, the runtime falls back to STREAMING for training, processing one data point at a time or using very small batch sizes.

### FULL_DATASET

Full-dataset execution loads the entire dataset into memory before processing. This class provides the fastest access pattern because all data is resident in RAM and does not require I/O during computation. FULL_DATASET is only available at FULL capability, where memory capacity and bandwidth are sufficient to accommodate datasets of arbitrary size. At all other capability levels, the runtime requires workloads to use STREAMING or BATCH_TRAINING to avoid exhausting memory.

### STREAMING

Streaming execution processes data incrementally, reading it from storage or a network source as needed and never holding more than a small window of data in memory at any time. This class enables the runtime to handle datasets that are larger than available memory, at the cost of increased I/O and reduced random-access flexibility. STREAMING is available at every capability level and is the default execution class at LIMITED and MINIMAL.

### ENSEMBLE

Ensemble execution combines multiple models — for example, random forests, gradient-boosted trees, or stacked generalisers — to improve predictive accuracy. Ensemble methods are compute-intensive and memory-intensive because they maintain multiple models in memory simultaneously and evaluate all of them for each prediction or training update. ENSEMBLE is available only at FULL and STANDARD capability levels. At LIMITED and MINIMAL, the runtime restricts execution to SINGLE_MODEL.

### SINGLE_MODEL

Single-model execution uses exactly one model for prediction or training. This class is the simplest and most resource-efficient algorithmic pattern. SINGLE_MODEL is available at every capability level and is the default execution class at LIMITED and MINIMAL.

### GPU_ACCELERATED

GPU-accelerated execution offloads numerical computations to a GPU or dedicated accelerator, leveraging massively parallel processing for tensor operations, matrix multiplications, and convolutions. This class requires a compatible GPU with sufficient device memory and driver support. GPU_ACCELERATED is available at FULL and STANDARD capability levels. At LIMITED, the runtime may opportunistically use a GPU if one is present, but it does not require one and will not degrade if the GPU is unavailable.

### MULTI_THREADED

Multi-threaded execution distributes computation across multiple CPU cores, using shared-memory parallelism to reduce wall-clock time. This class requires multiple physical cores and benefits from simultaneous multithreading. MULTI_THREADED is available at FULL and STANDARD capability levels. At LIMITED, the runtime executes single-threaded by default to avoid the overhead of thread management and the risk of resource contention.

### SINGLE_THREADED

Single-threaded execution uses exactly one CPU core for all computation. This class is the simplest concurrency model and imposes the lowest overhead on the runtime scheduler and memory manager. SINGLE_THREADED is available at every capability level and is the default at LIMITED and MINIMAL.

---

## 5. Adaptive Policies

Capability adaptation is governed by a set of explicit policies that define when and how transitions occur, how the runtime avoids oscillatory behaviour, how the user is informed, and how the user may intervene. These policies are enforced by the KE-01 Capability Model component in coordination with the HW-05 Hardware Profiler. All policies are evaluated on every monitoring tick emitted by the HW-04 Resource Observer; no capability transition occurs outside of a policy evaluation cycle.

### Capability Downgrade Policy

The downgrade policy defines the conditions under which the runtime transitions from a higher capability level to a lower one. A downgrade is triggered when the continuous estimation process (Section 6) determines that the hardware can no longer sustain the current level's requirements. The policy distinguishes between three categories of trigger:

1. **Resource Exhaustion.** A hardware monitoring subsystem reports that a critical resource — memory, storage throughput, or thermal headroom — has fallen below the threshold required for the current capability level. The HW-07 Memory Manager may report that available memory has dropped; the HW-01 CPU Monitor may report sustained throttling; or the HW-04 Resource Observer may report that thermal limits have been reached. Any single confirmed exhaustion event is sufficient to initiate a downgrade evaluation.

2. **Cumulative Degradation.** Multiple non-critical measurements accumulate over time to indicate a systemic decline in hardware capacity. For example, gradual battery discharge may reduce available power, or accumulated memory fragmentation may reduce effective allocation throughput. The hardware profiler computes a trend line from historical measurements and initiates a downgrade evaluation if the trend projects a breach of the current capability level's thresholds within a configurable look-ahead window.

3. **External Configuration Change.** The operating system or the user may change the hardware configuration — for example, by switching the system to a power-saving mode, disconnecting an external GPU, or reducing the memory available to the runtime through a cgroup or container limit. The HW-04 Resource Observer detects such changes and triggers an immediate downgrade evaluation.

Before executing a downgrade, the runtime applies the hysteresis policy (described below) to confirm that the trigger condition is sustained and not transient. If hysteresis requirements are satisfied, the runtime transitions to the next lower capability level. Active workloads that exceed the new level's admissible execution classes are suspended or placed into a reschedule queue; they are not terminated.

### Capability Upgrade Policy

The upgrade policy defines the conditions under which the runtime transitions from a lower capability level to a higher one. Upgrades are opportunistic: the runtime does not actively seek to upgrade but evaluates upgrade conditions when resource measurements indicate that headroom has increased. Upgrade triggers include:

1. **Resource Relief.** A previously constrained resource becomes more abundant. For example, a thermal throttling condition may subside as the system cools, a competing process may release significant memory, or the user may connect the system to line power after it was running on battery.

2. **Configuration Improvement.** The hardware configuration improves — a GPU is connected, additional RAM is made available, or the operating system's power plan is switched to high performance.

3. **Workload Completion.** The departure of a resource-intensive workload frees sufficient capacity to support a higher capability level.

Upgrades are subject to the same hysteresis policy as downgrades. Additionally, upgrades are evaluated at a lower frequency than downgrades: the runtime prioritises stability over performance, and a premature upgrade that must be quickly reversed is more disruptive than a conservative delay. The upgrade evaluation interval is determined by the current capability level — at MINIMAL, upgrades are evaluated frequently because the runtime seeks to escape survival mode as soon as possible; at STANDARD, upgrades are evaluated less frequently because the runtime is already operating comfortably.

### Capability Hysteresis

Hysteresis prevents oscillatory transitions between capability levels when a resource measurement hovers near a threshold boundary. Without hysteresis, a transient fluctuation could trigger a downgrade followed immediately by an upgrade, potentially repeating indefinitely and causing scheduler instability.

The hysteresis policy applies a confirmation window to every transition. Before a downgrade from level L to level L-1 can occur, the trigger condition must persist for a minimum number of consecutive monitoring ticks. The duration of the confirmation window depends on the severity of the trigger:

- For resource exhaustion triggers, the confirmation window is shorter — typically a small number of ticks — because exhaustion poses an immediate risk to workload execution.
- For cumulative degradation triggers, the confirmation window is longer, reflecting the gradual nature of the underlying condition.
- For external configuration changes, the confirmation window is zero ticks; the change is considered authoritative and the transition occurs immediately.

Similarly, before an upgrade from level L to level L+1 can occur, the resource headroom must be sustained above the threshold for a minimum number of consecutive ticks. The upgrade confirmation window is always at least as long as the downgrade confirmation window for the same level boundary, ensuring that the runtime does not eagerly upgrade only to downgrade moments later.

In addition to the confirmation window, hysteresis defines a dead band around each threshold boundary. The dead band is a range of measurement values within which no transition is initiated. For example, if the threshold for a resource at FULL is a utilisation of 80 percent, the dead band might extend from 75 to 85 percent. The runtime will not downgrade from FULL until utilisation exceeds 85 percent, and it will not upgrade back to FULL until utilisation falls below 75 percent. This band prevents transitions that would be immediately reversed by minor measurement noise.

### Capability Notification

Every capability transition — whether upgrade, downgrade, or override — generates a CapabilityUpdated event. This event is emitted at system scope and is observable by all runtime components that subscribe to state changes. The event payload includes:

- The previous capability level
- The new capability level
- The trigger that caused the transition (measurement, policy, user override, or configuration change)
- A human-readable summary describing the cause and expected impact

The runtime may also surface the notification through external channels, such as log output or a status indicator, depending on the deployment context. The notification system is designed to be informative without being intrusive: a transition from FULL to STANDARD is a routine adaptation that merits a brief informational message, while a transition from STANDARD to MINIMAL is a significant event that warrants a more prominent notification.

### Capability Override

The capability override mechanism allows the user to voluntarily select a lower capability level than the hardware would otherwise support. This is useful when the user wishes to conserve power, reduce thermal output, or reserve resources for other processes. The override is requested by specifying a target capability level; the runtime will immediately transition to that level, provided the level is not higher than the current estimated level (the runtime cannot override to a level that the hardware cannot sustain).

When an override is active, the runtime's autonomous upgrade policy is suspended for the overridden level. The runtime will not autonomously upgrade beyond the user-specified level, even if resource conditions improve. However, the runtime will still autonomously downgrade if resource conditions deteriorate below the overridden level's requirements. The user may cancel the override at any time, restoring the runtime to its autonomously estimated capability level.

The override is intended for informed users who understand the trade-offs of reduced capability. The runtime logs the override request and includes it in the notification message so that any subsequent capability transitions are understood in the context of the user's explicit choice.

---

## 6. Capability Estimation

Capability estimation is the process by which the runtime determines its capability level from raw hardware measurements. Estimation occurs in two modes: initial estimation, performed once at system startup, and continuous estimation, performed repeatedly during execution. Both modes are the responsibility of the HW-05 Hardware Profiler in coordination with the KE-01 Capability Model.

### Initial Estimation

On first run, the runtime has no prior knowledge of the hardware on which it is executing. The HW-05 Hardware Profiler begins by querying each hardware monitoring subsystem for baseline measurements:

- HW-01 CPU Monitor provides core count, supported instruction sets, current and maximum clock frequencies, cache sizes, and thermal design power rating.
- HW-02 Memory Monitor provides total physical memory, current available memory, memory topology (number of channels, type), and latency measurements from a quick memory probe.
- HW-03 Storage Monitor provides total capacity, available capacity, sequential and random read/write throughput from short benchmark reads, and latency measurements.
- HW-04 Resource Observer provides current thermal readings, power state, battery level (if applicable), and a list of co-located processes with their resource consumption.

The hardware profiler aggregates these measurements and assigns a hardware profile from the taxonomy in Section 3. The profile provides an initial capability estimate — for example, a DESKTOP_HIGH profile initially maps to FULL, a LAPTOP_STANDARD profile initially maps to STANDARD, and a NETBOOK profile initially maps to MINIMAL.

However, the initial estimate is provisional. The runtime then performs a short calibration phase during which it exercises each subsystem with lightweight probes to validate the profile-based estimate. The calibration phase runs a brief CPU benchmark (matrix multiplication at reduced precision), a memory bandwidth test (sequential read and write of a moderate buffer), a storage throughput test (sequential read of a small file that the runtime creates and removes), and a GPU detection and capability query (if a GPU was detected). If the calibration measurements deviate significantly from the profile's expected ranges, the initial estimate is adjusted. The calibration phase completes within a bounded time window; the runtime does not begin admitting external workloads until calibration is finished and the capability level is finalised.

### Continuous Estimation

After initial estimation, the runtime enters continuous estimation mode. On every monitoring tick from HW-04 Resource Observer, the hardware profiler updates its measurement cache with fresh data. It does not recompute the capability level on every tick — that would be computationally wasteful — but it does evaluate each measurement against a set of alert thresholds. If a measurement crosses an alert threshold, the profiler enters an evaluation cycle.

During an evaluation cycle, the profiler collects the latest measurements from all hardware monitoring subsystems and computes a capability score for each resource dimension: CPU, memory, storage, GPU, thermal, and energy. The capability scores are dimensionless values that represent the headroom available in each dimension. A score of 1.0 indicates that the dimension meets the requirements for FULL capability; a score of 0.0 indicates that the dimension meets only the requirements for MINIMAL capability. Intermediate scores map to the capability level boundaries defined in Section 2.

The overall capability level is determined by the minimum score across all dimensions — the weakest link in the resource chain governs the system's capability. This conservative approach ensures that no workload is admitted that would exceed any resource constraint. The mapping from scores to levels is:

- FULL: all dimension scores at or above the FULL threshold.
- STANDARD: all dimension scores at or above the STANDARD threshold, with at least one score below the FULL threshold.
- LIMITED: all dimension scores at or above the LIMITED threshold, with at least one score below the STANDARD threshold.
- MINIMAL: any dimension score below the LIMITED threshold.

Continuous estimation is designed to be lightweight. The profiler does not run expensive benchmarks during continuous estimation; it relies on passive measurements from the hardware monitoring subsystems. Active benchmarks are reserved for initial estimation and for recalculation triggers (described below).

### Estimation Factors

The capability score for each resource dimension is computed from a combination of static and dynamic factors:

- **CPU Factors:** Core count, clock frequency (current sustained, not nominal), cache efficiency, vector extension support, thermal throttle status, and utilisation by co-located processes. A CPU that is thermally throttled or heavily contended receives a lower score than its nominal specifications would suggest.

- **Memory Factors:** Total physical memory, available memory, memory bandwidth (estimated from latency and channel count), swap utilisation, and memory fragmentation index. High swap utilisation or severe fragmentation reduces the memory score.

- **Storage Factors:** Sequential read and write throughput, random-access throughput (IOPS), latency, and available capacity. Storage scores degrade as the storage device approaches full capacity, because write amplification and garbage collection overhead increase.

- **GPU Factors:** Device memory capacity, compute capability version (for CUDA-capable devices), number of streaming multiprocessors, current utilisation, and thermal status. GPU scores are zero if no GPU is present.

- **Thermal Factors:** Current junction temperature, temperature trend (rate of change), distance to thermal throttle threshold, and cooling system status. Thermal scores degrade as temperature approaches the throttle threshold and recover as the system cools.

- **Energy Factors:** Power source (line or battery), battery state of charge, discharge rate, and power plan. Energy scores are lower on battery power and degrade further as battery charge decreases.

### Estimation Accuracy Guarantees

The runtime guarantees that the estimated capability level is an upper bound on the true capability level — that is, the runtime will never estimate a higher capability level than the hardware can actually sustain. This guarantee is conservative: the runtime may occasionally estimate a lower level than the hardware could support, but it will never overestimate. The cost of underestimation is reduced throughput; the cost of overestimation is workload failure or system instability. The runtime is designed to err on the side of stability.

The accuracy of estimation depends on the quality and timeliness of the measurements from the hardware monitoring subsystems. The runtime guarantees that estimation accuracy degrades gracefully as measurement frequency decreases; it does not guarantee a specific accuracy margin. Continuous estimation is calibrated to detect a sustained change of 10 percent or more in any critical measurement within two evaluation cycles.

### Estimation Recalculation Triggers

The runtime recalculates the full capability estimate (including active benchmarks, if necessary) under the following conditions:

1. **Hardware Configuration Change.** A new hardware device is detected (e.g., GPU connected, RAM added) or an existing device becomes unavailable (e.g., GPU disconnected, storage removed). The HW-04 Resource Observer signals a configuration change, and the runtime initiates a full recalculation.

2. **Critical Alert.** A hardware monitoring subsystem reports a measurement that is outside its expected operating range — for example, memory utilisation above a critical threshold or CPU temperature approaching the emergency throttle limit. The runtime recalculates to confirm whether a downgrade is necessary.

3. **Persistent Anomaly.** Continuous estimation detects a persistent pattern of measurements that diverge from the current capability level's expected range, even if no single measurement crosses an alert threshold. For example, if available memory declines steadily over a series of monitoring ticks, the runtime recalculates to determine whether a downgrade is imminent.

4. **User Request.** The user may explicitly request a capability recalculation. This is distinct from a capability override: a recalculation re-estimates the capability level from current measurements, while an override forces a specific level. A user might request recalculation after changing the system's power plan or closing resource-intensive applications.

---

## 7. Capability Evolution

Capability is not static. Even on hardware whose physical configuration does not change, the runtime's capability level evolves over time in response to dynamic conditions such as thermal accumulation, battery discharge, and memory fragmentation. This section describes the evolutionary pathways that capability follows and the state machine that governs transitions.

### Runtime Capability Changes

During a single execution session, the capability level may change multiple times as the hardware's operating state shifts. The most common runtime-driven changes are:

- **Thermal Throttling.** A workload that sustains high CPU or GPU utilisation generates heat faster than the cooling system can dissipate it. As the junction temperature approaches the thermal throttle threshold, the CPU or GPU reduces its clock frequency to protect the silicon. The hardware profiler detects the frequency reduction and the temperature trend, and it may downgrade the capability level to match the reduced throughput. When the workload subsides and the system cools, the capability level may recover.

- **Battery Drain.** On a battery-powered system, the capability level may degrade as the battery discharges. Early in the discharge cycle, the runtime may operate at STANDARD or FULL; as the battery approaches a critically low state of charge, the runtime downgrades to LIMITED or MINIMAL to conserve power and ensure that workloads can complete before the system shuts down.

- **Memory Pressure.** Co-located processes or the runtime's own workloads may consume memory over time, reducing the available headroom. The memory manager's allocation strategy may prevent outright exhaustion, but the reduction in available memory may push the capability level from FULL to STANDARD or from STANDARD to LIMITED. When memory is released — for example, because a workload completes or a co-located process exits — the capability level may recover.

- **Storage Saturation.** As the storage device fills or as write amplification increases, throughput may degrade. The runtime may downgrade if storage performance falls below the current level's requirements.

### Hardware Reconfiguration

Physical hardware changes are less frequent than runtime changes, but they can occur during a runtime session. The capability model handles the following reconfiguration scenarios:

- **GPU Connection.** An external GPU enclosure is connected to a laptop that previously relied on integrated graphics. The runtime detects the new device, performs GPU capability estimation, and upgrades the capability level if the GPU provides sufficient resources.

- **GPU Disconnection.** The external GPU is disconnected. The runtime detects the removal, removes the GPU score from the estimation, and downgrades the capability level if the GPU was a qualifying resource for the current level.

- **RAM Change.** System memory is increased or decreased. The runtime detects the change through the HW-02 Memory Monitor and recalculates the capability level.

- **Storage Change.** A storage device is added or removed. The runtime reassesses storage throughput and capacity.

### Workload-Based Evolution

The runtime's own workloads can drive capability evolution indirectly. Heavy workloads generate heat, consume memory, and utilise the storage device, all of which feed back into the capability estimation. This creates a self-regulating loop: if a workload is too resource-intensive for the current conditions, the runtime downgrades, which restricts the execution classes available to that workload, which reduces its resource consumption, which may eventually allow an upgrade. This feedback mechanism ensures that the runtime naturally finds a sustainable operating point for any combination of hardware and workload.

### Capability State Machine

The capability state machine governs transitions between the four levels defined in Section 2. The machine is a linear chain with possible transitions between adjacent levels only — a transition from FULL to LIMITED is not permitted in a single step; the runtime must pass through STANDARD. This constraint ensures that the runtime evaluates intermediate capability levels before committing to a large jump, reducing the risk of overcorrection.

The permitted transitions are:

- FULL ↔ STANDARD
- STANDARD ↔ LIMITED
- LIMITED ↔ MINIMAL

All transitions are bidirectional. The conditions for each direction are governed by the adaptive policies in Section 5, the hysteresis rules, and the continuous estimation process.

The capability state machine is also integrated with the system's overall state machine, as defined in STATE_FLOW.md. The `capability` state category is updated on every transition. Because capability is a system-scope state category, every runtime component observes the same capability level at all times. This synchronisation is critical for the scheduler, which must know the current capability level before admitting workloads, and for the memory manager, which must select allocation strategies based on the current level.

---

## 8. Capability Model Governance

The Capability Model is not a passive lookup table; it is a governed subsystem with defined ownership, decision-making authority, observation mechanisms, and conflict resolution procedures. This section specifies the governance framework.

### Ownership

The capability model is jointly owned by two components:

- **KE-01 Capability Model** is the logical owner of the capability state, the capability level definitions, the adaptive policies, and the estimation algorithms. KE-01 maintains the state machine, applies the hysteresis rules, and emits capability events. It is the authoritative source for the current capability level.

- **HW-05 Hardware Profiler** is the owner of the hardware measurement pipeline. HW-05 collects raw measurements from HW-01 through HW-04, computes capability scores, and provides those scores to KE-01. HW-05 also performs the initial estimation calibration and the recalculation triggered by configuration changes.

This shared ownership creates a separation of concerns: HW-05 is responsible for knowing about the hardware; KE-01 is responsible for knowing about capability. Neither component can unilaterally change the capability level without the other. HW-05 requests a capability evaluation; KE-01 performs the evaluation and, if a transition is warranted, executes it.

### Decision-Making

Capability decisions are made through a defined process:

1. **Measurement.** HW-01 through HW-04 collect raw measurements and forward them to HW-05.
2. **Scoring.** HW-05 computes capability scores for each resource dimension.
3. **Evaluation Request.** HW-05 submits the scores to KE-01 with a request for capability evaluation.
4. **Policy Application.** KE-01 applies the adaptive policies — hysteresis check, override status, upgrade/downgrade rules — to determine whether a transition is warranted.
5. **Transition Execution.** If a transition is warranted, KE-01 updates the capability state, emits a CapabilityUpdated event, and notifies the scheduler and other subscribers.
6. **Post-Transition Monitoring.** After a transition, KE-01 and HW-05 continue monitoring to confirm that the new capability level is sustainable. If conditions worsen or improve, the process repeats.

This process ensures that every capability decision is traceable to specific measurements, scored against defined criteria, and validated by policy before taking effect.

### Observability

The capability model is observable through several mechanisms:

- **CapabilityUpdated Event.** Emitted on every transition, carrying the previous level, new level, trigger, and summary. Any runtime component may subscribe to this event.
- **Current Capability Query.** Any runtime component may query the current capability level and the per-dimension scores that produced it. The query returns the full capability state, not just the aggregated level.
- **Capability Log.** All transitions, override requests, calibration results, and estimation recalculations are written to a structured log. The log is accessible for debugging, auditing, and post-mortem analysis.

### Conflict Resolution

Capability conflicts arise when two subsystems disagree about the runtime's capability. The most common conflict scenario is a time-of-check/time-of-use race: the scheduler admits a workload based on the current capability level, but before the workload begins execution, the capability level changes due to a hardware event. The conflict resolution procedure is:

1. The scheduler detects the capability change because it subscribes to CapabilityUpdated events.
2. The scheduler evaluates the newly admitted workload against the new capability level's admissible execution classes.
3. If the workload's class is still admissible, execution proceeds as normal.
4. If the workload's class is no longer admissible, the scheduler suspends the workload and places it in a reschedule queue. The workload is not terminated; it will be resumed when the capability level supports its execution class again, or when the user intervenes via override.

A second conflict scenario occurs when the hardware profiler and the capability model disagree on the capability level. This is prevented by the governance structure: HW-05 does not set capability levels; it only requests evaluations. KE-01 is the sole authority for the capability level. If a bug or data corruption causes an inconsistency, the runtime detects it during the next monitoring tick — the scores from HW-05 will not match the current level, triggering a new evaluation that corrects the inconsistency.

---

## 9. Relationship with Runtime Documents

The Capability Model does not exist in isolation. It is one component of a larger architecture of runtime specifications, each of which defines a distinct concern. This section documents how the Capability Model relates to the other runtime documents, ensuring that readers can trace dependencies and understand the system-wide impact of capability decisions.

### RESOURCE_MODEL.md

The Resource Model defines the abstract resource types that the runtime manages — CPU cycles, memory bytes, storage throughput, network bandwidth, and energy. The Capability Model consumes resource measurements from the hardware monitoring subsystems (which measure these abstract resources on concrete hardware) and produces a capability level that constrains resource allocation. The Resource Model answers "what resources exist"; the Capability Model answers "how much of each resource is available, and what does that mean for execution." Together, they provide the resource dimension of the runtime's self-awareness.

### RUNTIME_KERNEL.md

The Runtime Kernel is the core orchestrator that initialises subsystems, manages lifecycle transitions, and coordinates startup and shutdown. The Capability Model is one of the subsystems that the Runtime Kernel initialises (specifically, KE-01 and HW-05). During startup, the Runtime Kernel ensures that the hardware monitoring subsystems are operational before the Capability Model performs its initial estimation. During shutdown, the Runtime Kernel preserves the final capability level to a durable store if available, enabling faster initial estimation on the next run.

### OEDEO_RUNTIME.md

The OEDEO Runtime is the runtime's task execution engine. It receives workloads from external clients and manages their execution through the scheduler. Every workload admission request is evaluated against the current capability level: the OEDEO Runtime queries KE-01 for the admissible execution classes and rejects or adapts any workload that requires a class not available at the current level. The OEDEO Runtime also subscribes to CapabilityUpdated events and may preempt or reschedule running workloads when the capability level changes.

### STATE_MACHINE.md

The State Machine defines all runtime states and transitions. The `capability` state category is defined in STATE_FLOW.md as part of the state machine specification. The Capability Model updates this state category whenever a capability transition occurs. Because the state machine is system-scope, every component that observes the state machine — the scheduler, the memory manager, the hardware profiler, the OEDEO Runtime — sees the updated capability level immediately. This integration ensures that capability is a first-class citizen in the runtime's state management architecture.

### MEMORY_MODEL.md

The Memory Model defines the runtime's memory architecture, including allocation strategies, caching policies, and garbage collection. The memory manager selects its allocation strategy based on the current capability level: at FULL, it allows large contiguous allocations and aggressive caching; at MINIMAL, it uses the most conservative allocation strategy, minimising fragmentation and preemptively evicting cached data. The Memory Model also feeds memory utilisation and fragmentation measurements to the hardware profiler, which uses them in the capability estimation.

### SCHEDULER_MODEL.md

The Scheduler Model defines how workloads are admitted, queued, dispatched, and preempted. The scheduler is the primary consumer of the capability level: it uses the admissible execution classes to filter incoming workloads, and it uses the concurrency model (multi-threaded vs. single-threaded) to determine how many workloads can run simultaneously. The scheduler also participates in capability transitions by suspending workloads that exceed the new capability level's constraints. The Scheduler Model specifies the scheduling policies; the Capability Model provides the constraints under which those policies operate.

### RUNTIME_INVARIANTS.md

The Runtime Invariants document specifies properties that must always hold during runtime execution. Several invariants involve the capability model:

- **Capability Monotonicity.** The capability level at any time is a correct upper bound on the resources available. The runtime will not admit a workload whose resource requirements exceed the current capability level.
- **Capability Consistency.** All components observe the same capability level at all times. The `capability` state category is the single source of truth.
- **Capability Responsiveness.** A capability transition is initiated within a bounded number of monitoring ticks after the trigger condition is confirmed.

These invariants are verified by the runtime's self-check mechanisms and are documented in full in RUNTIME_INVARIANTS.md.

### STATE_FLOW.md

STATE_FLOW.md defines the `capability` state category and its lifecycle. According to the state flow specification, the capability state is updated on every change, is of system scope (visible to all components), and is the authoritative representation of the runtime's current capability. The Capability Model implements the state flow by emitting state updates to the central state machine whenever a transition occurs. STATE_FLOW.md also specifies the permitted transitions, the event payload, and the observation guarantees — all of which the Capability Model adheres to.

### SYSTEM_FLOW.md

SYSTEM_FLOW.md describes the runtime's lifecycle from initialisation through execution to shutdown. Capability checks are referenced at several points in the lifecycle: during initialisation (the initial estimation), before workload admission (capability level query), during execution (continuous estimation and potential transitions), and during shutdown (capability state preservation). The system flow document provides the temporal context for capability operations, showing when in the runtime's life each capability activity occurs.

---

## Document Control

| Version | Date       | Author        | Description                     |
|---------|------------|---------------|---------------------------------|
| 1.0     | 2026-07-05 | ALR Team      | Initial approved specification  |

**Reviewers:** Architecture Review Board, SBRC v1.0 Approval Committee  
**Next Review:** 2026-10-05 or upon any hardware-layer subsystem change, whichever occurs first.

---

*End of CAPABILITY_MODEL.md*
