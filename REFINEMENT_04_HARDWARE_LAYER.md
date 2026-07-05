# REFINEMENT 04: Hardware Layer Subsystem Clarification
## Resolving Orphan Subsystems and Underspecified Components

---

### 1. Purpose

This document resolves the Architecture Audit findings M1 (I/O Scheduler orphan), M2 (GPU Abstraction underspecified), and M4 (Memory Monitor ↔ Memory Manager interface). It provides complete specifications for all Hardware Layer subsystems.

### 2. Hardware Layer Subsystem Catalog (Revised)

| Subsystem | Layer | Responsibility | Communication |
|-----------|-------|---------------|---------------|
| Hardware Profiler | Hardware | Detect physical hardware at startup (CPU, RAM, GPU, storage, OS) | Writes to Capability Model (one-time at boot + on resume) |
| Capability Model | Hardware | Maintain interpreted, dynamic view of computational capacity | Read by all layers; written by Profiler and Resource Observer |
| CPU Monitor | Hardware | Track CPU utilization, core frequency, thermal state | Writes utilization to State Repository |
| Memory Monitor | Hardware | Track RAM usage, swap usage, memory pressure | Writes utilization to State Repository |
| GPU Abstraction | Hardware | Detect GPU, query VRAM, enumerate compute capabilities, provide fallback status | Writes GPU capability to Capability Model; read by Execution Engine |
| Storage Monitor | Hardware | Monitor disk I/O, free space, storage type (SSD/HDD) | Writes storage metrics to State Repository |
| I/O Scheduler | Hardware | Coordinate disk I/O to prevent contention; schedule read/write operations within budget | Reads I/O requests from submission queue; writes completion events |

---

### 3. Component Specifications

#### 3.1 Hardware Profiler

| Attribute | Specification |
|-----------|---------------|
| Phase | Phase 0 (Foundation) |
| Trigger | System startup, wake from sleep |
| Output | Raw hardware descriptor → Capability Model |
| Data collected | CPU model, core count, thread count, base/turbo frequency, cache sizes; RAM total, type, speed; GPU model, VRAM, CUDA/compute capability; Storage type (SSD/HDD/NVMe), capacity, speed; OS name, version, architecture |
| Determinism | ✅ Yes (hardware is fixed) |
| Offline | ✅ Fully offline |
| Error handling | Partial detection (some data unavailable) → Capability Model uses best-effort |

#### 3.2 Capability Model

| Attribute | Specification |
|-----------|---------------|
| Owner | Hardware Layer (cross-layer service) |
| Purpose | Transform raw hardware data into interpreted computational capacity |
| Dynamics | Updated by Resource Observer in real-time; re-initialized by Hardware Profiler |
| Outputs | Execution Envelope (max dataset size, feasible algorithms), Resource Budgets (memory_limit, time_budget, compute_units), Degradation Triggers (thresholds for CPU, RAM, GPU) |
| Consumers | Knowledge Engine (feasibility checking), Pipeline Planner (resource estimation), Scheduler (budget enforcement), Execution Engine (adaptation), Memory Manager (allocation limits) |
| Not a cache | Capability Model interprets, not just stores. A machine with 8GB RAM and integrated graphics gets a different interpretation than 8GB RAM + dedicated GPU. |

#### 3.3 Memory Monitor (separate from Memory Manager)

| Attribute | Specification |
|-----------|---------------|
| Layer | Hardware Layer (monitoring) |
| Responsibility | Track memory utilization in real-time |
| Output | Memory metrics written to State Repository every N ms: {ram_used, ram_total, swap_used, swap_total, memory_pressure: none|low|medium|critical, largest_contiguous_block} |
| Consumer | Memory Manager (Runtime Layer) observes via State Repository |
| Independence | Memory Monitor never allocates or frees memory; it only reports |

**Why separate from Memory Manager:**
- Memory Monitor is hardware-specific (OS calls, platform differences)
- Memory Manager is runtime-policy-specific (allocation strategies, budgets)
- Separation allows testing memory policies without real hardware
- Follows the Observer pattern: Monitor writes, Manager reads

#### 3.4 CPU Monitor

| Attribute | Specification |
|-----------|---------------|
| Responsibility | Track CPU utilization, per-core if possible |
| Output | CPU metrics to State Repository: {utilization_percent, per_core: [{core_id, utilization}], frequency_current, thermal_throttling: boolean, process_count} |
| Consumers | Resource Observer, Capability Model (for degradation triggers) |

#### 3.5 GPU Abstraction

| Attribute | Specification |
|-----------|---------------|
| Responsibility | Unified interface for GPU detection, capability query, and fallback |
| Output | GPU descriptor → Capability Model: {present: boolean, name, vram_mb, compute_capability, cuda_cores, library_available: boolean} |
| Fallback behavior | If no GPU: Capability Model marks GPU as unavailable; Execution Engine skips GPU-dependent strategies; user is informed GPU is absent |
| Library abstraction | Does NOT implement GPU computing; only detects whether GPU-accelerated libraries can be used |

#### 3.6 Storage Monitor

| Attribute | Specification |
|-----------|---------------|
| Responsibility | Monitor disk space, I/O throughput, storage health |
| Output | Storage metrics to State Repository: {free_space_mb, total_space_mb, iops_current, iops_max, storage_type: ssd|hdd|nvme, read_speed_mbps, write_speed_mbps} |
| Consumers | Memory Manager (checkpoint storage budget), Workspace Manager (dataset size warnings) |

#### 3.7 I/O Scheduler

| Attribute | Specification |
|-----------|---------------|
| Responsibility | Coordinate disk I/O to prevent resource contention |
| Mechanism | Components submit I/O requests to a queue with priority; I/O Scheduler dispatches within I/O budget |
| Interaction with Scheduler (Runtime) | Runtime Scheduler is for compute step ordering; I/O Scheduler is for disk access coordination. They are independent. Runtime Scheduler may consider I/O budget when scheduling I/O-heavy steps. |
| When NOT needed | If the hardware abstraction layer (OS, filesystem) provides sufficient I/O scheduling, this subsystem may be a thin pass-through |

---

### 4. Communication Architecture

```
┌────────────────────────────────────────────────────────────┐
│                    STATE REPOSITORY                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ CPU      │  │ Memory   │  │ Storage  │  │ GPU      │   │
│  │ Metrics  │  │ Metrics  │  │ Metrics  │  │ Status   │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
└────────────────────────────────────────────────────────────┘
         ▲              ▲              ▲              ▲
         │              │              │              │
  ┌──────┴──────┐ ┌────┴────┐  ┌──────┴──────┐ ┌────┴────┐
  │ CPU Monitor │ │Memory   │  │Storage      │ │GPU      │
  │             │ │Monitor  │  │Monitor      │ │Abstrac. │
  └─────────────┘ └─────────┘  └─────────────┘ └─────────┘

         ┌──────────────────────────────────────────┐
         │            CAPABILITY MODEL              │
         │  (interprets raw metrics → budgets)     │
         └──────────────────────────────────────────┘
                      ▲              │
                      │              ▼
              ┌───────┴───────┐ ┌────┴────┐
              │Resource       │ │All      │
              │Observer       │ │Consumers│
              │(updates model)│ │         │
              └───────────────┘ └─────────┘
```

**Key rule:** All hardware monitors write to State Repository. The Capability Model reads from State Repository and publishes interpreted budgets. Consumers read from Capability Model, never directly from monitors.

---

### 5. Interaction with Other Layers

| Consumer Layer | Reads From | Writes To |
|---------------|------------|-----------|
| Knowledge Layer | Capability Model (feasibility) | Nothing |
| Runtime Layer | Capability Model (budgets), State Repository (metrics) | I/O request queue (for I/O Scheduler) |
| User Layer | Capability Model (for display), State Repository (for resource visualization) | Nothing |

---

### 6. Updates Required

| Document | Change |
|----------|--------|
| ARCHITECTURE.md | Replace section 4.1 with the revised subsystem catalog; add Communication Architecture diagram; define Monitor → Repository → Capability Model flow |
| ENGINE_SPEC.md | Reference Capability Model in resource budget calculation |
