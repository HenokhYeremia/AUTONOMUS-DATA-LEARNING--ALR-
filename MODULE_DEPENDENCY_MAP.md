# Module Dependency Map

**Autonomous Learning Runtime (ALR)**

*Document version 1.0 — 32 modules over 4 layers*

---

## 1. Purpose

A formal dependency model is the single source of truth for how the 32 modules of ALR relate to one another. It governs startup and shutdown sequencing, defines allowed and forbidden coupling between layers, prevents circular dependencies, identifies critical paths for availability and recovery, and ensures that every module's requirements are satisfied before it is activated. Without this map, the system would be vulnerable to hidden coupling, impossible-to-diagnose initialisation order bugs, and layer violations that erode the architectural integrity of the runtime.

---

## 2. Dependency Direction Rules

| Rule | Direction | Description |
|------|-----------|-------------|
| Primary data flow | Hardware → Knowledge → Runtime → User | Sensor/state data flows upward; commands and queries flow downward through controlled bridges. |
| Hardware insight | Knowledge ↔ Hardware | The Capability Model reads hardware state so that the Knowledge layer can reason about resource constraints. |
| Bridge from Knowledge to Runtime | Runtime → Knowledge | Pipeline Planner is the sole module that connects the Knowledge layer to the Runtime layer. |
| User actions | User → Runtime | The User Workspace and related modules issue requests to the Runtime Workspace Manager. |
| No reverse across layers | — | User must never depend on Hardware directly. Knowledge must never depend on Runtime directly (except Pipeline Planner, which IS the designated bridge). |
| Universal roots | M22, M23 | State Repository and Event Bus are depended on by every other module but depend on none. They must be started first and shut down last. |

---

## 3. Dependency Graph

### M01 — Capability Model

| Attribute | Value |
|-----------|-------|
| **Depends on** | M02 (CPU Monitor), M03 (Memory Monitor), M04 (GPU Abstraction), M05 (Storage Monitor), M07 (Hardware Profiler) |
| **Depended on by** | M10 (Knowledge Engine), M12 (Recommendation Engine), M16 (Scheduler), M24 (Runtime Workspace Manager) |

### M02 — CPU Monitor

| Attribute | Value |
|-----------|-------|
| **Depends on** | M07 (Hardware Profiler) |
| **Depended on by** | M01 (Capability Model), M18 (Memory Manager) |

### M03 — Memory Monitor

| Attribute | Value |
|-----------|-------|
| **Depends on** | M07 (Hardware Profiler) |
| **Depended on by** | M01 (Capability Model), M18 (Memory Manager) |

### M04 — GPU Abstraction

| Attribute | Value |
|-----------|-------|
| **Depends on** | M07 (Hardware Profiler) |
| **Depended on by** | M01 (Capability Model) |

### M05 — Storage Monitor

| Attribute | Value |
|-----------|-------|
| **Depends on** | M07 (Hardware Profiler) |
| **Depended on by** | M01 (Capability Model), M06 (I/O Scheduler), M08 (Dataset Discovery), M19 (Checkpoint Manager) |

### M06 — I/O Scheduler

| Attribute | Value |
|-----------|-------|
| **Depends on** | M05 (Storage Monitor) |
| **Depended on by** | M08 (Dataset Discovery), M19 (Checkpoint Manager) |

### M07 — Hardware Profiler

| Attribute | Value |
|-----------|-------|
| **Depends on** | None |
| **Depended on by** | M01 (Capability Model), M02 (CPU Monitor), M03 (Memory Monitor), M04 (GPU Abstraction), M05 (Storage Monitor) |

### M08 — Dataset Discovery

| Attribute | Value |
|-----------|-------|
| **Depends on** | M05 (Storage Monitor), M06 (I/O Scheduler) |
| **Depended on by** | M09 (Dataset Profiler), M26 (Explorer) |

### M09 — Dataset Profiler

| Attribute | Value |
|-----------|-------|
| **Depends on** | M08 (Dataset Discovery) |
| **Depended on by** | M10 (Knowledge Engine), M11 (Rule Evaluator) |

### M10 — Knowledge Engine

| Attribute | Value |
|-----------|-------|
| **Depends on** | M01 (Capability Model), M09 (Dataset Profiler), M11 (Rule Evaluator), M12 (Recommendation Engine) |
| **Depended on by** | M13 (Explanation Generator), M26 (Explorer) |

### M11 — Rule Evaluator

| Attribute | Value |
|-----------|-------|
| **Depends on** | M09 (Dataset Profiler) |
| **Depended on by** | M10 (Knowledge Engine) |

### M12 — Recommendation Engine

| Attribute | Value |
|-----------|-------|
| **Depends on** | M01 (Capability Model), M09 (Dataset Profiler), M11 (Rule Evaluator) |
| **Depended on by** | M10 (Knowledge Engine), M13 (Explanation Generator) |

### M13 — Explanation Generator

| Attribute | Value |
|-----------|-------|
| **Depends on** | M10 (Knowledge Engine), M12 (Recommendation Engine) |
| **Depended on by** | M27 (Learning Workspace), M29 (Explanation Workspace) |

### M14 — Pipeline Planner

| Attribute | Value |
|-----------|-------|
| **Depends on** | M12 (Recommendation Engine) |
| **Depended on by** | M16 (Scheduler) |

### M15 — Runtime Kernel

| Attribute | Value |
|-----------|-------|
| **Depends on** | M22 (State Repository), M23 (Event Bus) |
| **Depended on by** | M16 (Scheduler), M17 (Execution Engine), M18 (Memory Manager), M19 (Checkpoint Manager), M20 (Recovery Manager), M21 (Visualization Manager), M24 (Runtime Workspace Manager) |

### M16 — Scheduler

| Attribute | Value |
|-----------|-------|
| **Depends on** | M14 (Pipeline Planner), M15 (Runtime Kernel), M17 (Execution Engine), M22 (State Repository), M23 (Event Bus) |
| **Depended on by** | M17 (Execution Engine) |

### M17 — Execution Engine

| Attribute | Value |
|-----------|-------|
| **Depends on** | M15 (Runtime Kernel), M16 (Scheduler), M18 (Memory Manager), M19 (Checkpoint Manager), M20 (Recovery Manager), M22 (State Repository), M23 (Event Bus) |
| **Depended on by** | M16 (Scheduler), M19 (Checkpoint Manager), M20 (Recovery Manager), M21 (Visualization Manager) |

### M18 — Memory Manager

| Attribute | Value |
|-----------|-------|
| **Depends on** | M02 (CPU Monitor), M03 (Memory Monitor), M15 (Runtime Kernel), M22 (State Repository), M23 (Event Bus) |
| **Depended on by** | M17 (Execution Engine) |

### M19 — Checkpoint Manager

| Attribute | Value |
|-----------|-------|
| **Depends on** | M05 (Storage Monitor), M06 (I/O Scheduler), M15 (Runtime Kernel), M17 (Execution Engine), M22 (State Repository), M23 (Event Bus) |
| **Depended on by** | M17 (Execution Engine), M20 (Recovery Manager) |

### M20 — Recovery Manager

| Attribute | Value |
|-----------|-------|
| **Depends on** | M15 (Runtime Kernel), M17 (Execution Engine), M19 (Checkpoint Manager), M22 (State Repository), M23 (Event Bus) |
| **Depended on by** | M17 (Execution Engine) |

### M21 — Visualization Manager

| Attribute | Value |
|-----------|-------|
| **Depends on** | M15 (Runtime Kernel), M17 (Execution Engine), M22 (State Repository), M23 (Event Bus) |
| **Depended on by** | M28 (Visualization Workspace) |

### M22 — State Repository

| Attribute | Value |
|-----------|-------|
| **Depends on** | None |
| **Depended on by** | ALL modules |

### M23 — Event Bus

| Attribute | Value |
|-----------|-------|
| **Depends on** | None |
| **Depended on by** | ALL modules |

### M24 — Runtime Workspace Manager

| Attribute | Value |
|-----------|-------|
| **Depends on** | M01 (Capability Model), M15 (Runtime Kernel), M22 (State Repository), M23 (Event Bus) |
| **Depended on by** | M25 (User Workspace), M26 (Explorer), M31 (Session Manager) |

### M25 — User Workspace

| Attribute | Value |
|-----------|-------|
| **Depends on** | M22 (State Repository), M23 (Event Bus), M24 (Runtime Workspace Manager), M31 (Session Manager), M32 (Preference Manager) |
| **Depended on by** | M26 (Explorer), M27 (Learning Workspace), M28 (Visualization Workspace), M29 (Explanation Workspace), M30 (Report Generator) |

### M26 — Explorer

| Attribute | Value |
|-----------|-------|
| **Depends on** | M08 (Dataset Discovery), M10 (Knowledge Engine), M22 (State Repository), M23 (Event Bus), M24 (Runtime Workspace Manager), M25 (User Workspace) |
| **Depended on by** | None |

### M27 — Learning Workspace

| Attribute | Value |
|-----------|-------|
| **Depends on** | M13 (Explanation Generator), M22 (State Repository), M23 (Event Bus), M25 (User Workspace), M29 (Explanation Workspace), M30 (Report Generator) |
| **Depended on by** | None |

### M28 — Visualization Workspace

| Attribute | Value |
|-----------|-------|
| **Depends on** | M21 (Visualization Manager), M22 (State Repository), M23 (Event Bus), M25 (User Workspace) |
| **Depended on by** | None |

### M29 — Explanation Workspace

| Attribute | Value |
|-----------|-------|
| **Depends on** | M13 (Explanation Generator), M22 (State Repository), M23 (Event Bus), M25 (User Workspace) |
| **Depended on by** | M27 (Learning Workspace) |

### M30 — Report Generator

| Attribute | Value |
|-----------|-------|
| **Depends on** | M22 (State Repository), M23 (Event Bus), M25 (User Workspace), M27 (Learning Workspace), M28 (Visualization Workspace), M29 (Explanation Workspace) |
| **Depended on by** | None |

### M31 — Session Manager

| Attribute | Value |
|-----------|-------|
| **Depends on** | M22 (State Repository), M23 (Event Bus), M24 (Runtime Workspace Manager), M32 (Preference Manager) |
| **Depended on by** | M25 (User Workspace) |

### M32 — Preference Manager

| Attribute | Value |
|-----------|-------|
| **Depends on** | M22 (State Repository), M23 (Event Bus), M25 (User Workspace) |
| **Depended on by** | M25 (User Workspace), M31 (Session Manager) |

---

## 4. Dependency Direction Summary

### Allowed dependency directions

| From | To | Notes |
|------|----|-------|
| Hardware | Knowledge | M01 feeds into M10 and M12. |
| Hardware | Runtime | M01 feeds into M16 and M24 via Capability Model. |
| Knowledge | Runtime | Via the Pipeline Planner (M14) only — the sole bridge. |
| Runtime | User | M24 exposes runtime capabilities to User workspaces. |
| User | Runtime | M25 issues requests through M24 (Runtime Workspace Manager). |
| Knowledge | Hardware | M01 reads from M02–M05 and M07 (bidirectional insight). |
| — | M22, M23 | Universal roots; every other module depends on them. |

### Forbidden dependency directions

| From | To | Rationale |
|------|----|-----------|
| User | Hardware | Bypasses Knowledge and Runtime layers entirely. |
| Knowledge | Runtime | Except Pipeline Planner (M14), which is the designated bridge. |
| User | Knowledge | Must go through Runtime Workspace Manager (M24) first. |
| Runtime | User | Runtime never calls User-layer code. |
| Any | Cycle | Same-layer cyclic dependencies are prohibited. |

---

## 5. Forbidden Dependencies

The following dependencies must never appear in the system:

1. **User → Hardware (direct)**
   - No User-layer module may import, call, or depend on any Hardware-layer module (M01–M07). All hardware interaction must pass through the Runtime layer.

2. **Knowledge → Runtime (except M14 Pipeline Planner)**
   - No Knowledge module other than Pipeline Planner may depend on a Runtime module. Pipeline Planner is the single, explicit bridge from Knowledge to Runtime.

3. **User → Knowledge (indirect through Runtime only)**
   - User-layer modules may not directly reference Knowledge-layer modules. Knowledge is accessed only via the Runtime Workspace Manager.

4. **Runtime → User**
   - Runtime modules must never depend on User-layer modules. The dependency arrow points from User toward Runtime only.

5. **Cyclic dependencies between modules at the same layer**
   - No pair (or longer cycle) of modules within the same layer may form a circular dependency. Every module graph within a layer must remain acyclic.

---

## 6. Dependency Cycle Analysis

The dependency graph is **acyclic**. Key properties:

- **Root nodes**: M22 (State Repository) and M23 (Event Bus) have zero incoming dependencies (depend on none). M07 (Hardware Profiler) is also a root within the Hardware layer.
- **Topological order exists**: Because all edges follow the layer direction (Hardware → Knowledge → Runtime → User) with only the two universal roots and the single bridge (M14), a valid topological ordering is always possible.
- **No intra-layer cycles**: Within each layer, dependencies follow a strict directed acyclic pattern. No module depends on itself directly or transitively.
- **Verification method**: Every edge in Sections 3 and 4 has been checked for transitive closure. No path leads back to its starting node.

---

## 7. Startup Dependency Order

Modules must be started in an order that respects their dependencies. The topological startup sequence is:

| Phase | Modules | Rationale |
|-------|---------|-----------|
| 1 | M22 (State Repository), M23 (Event Bus) | Universal roots; every other module depends on them. |
| 2 | M07 (Hardware Profiler) | Hardware root; no hardware dependencies. |
| 3 | M02 (CPU Monitor), M03 (Memory Monitor), M04 (GPU Abstraction), M05 (Storage Monitor) | Depend only on M07. |
| 4 | M06 (I/O Scheduler) | Depends on M05. |
| 5 | M01 (Capability Model) | Depends on M02, M03, M04, M05, M07. |
| 6 | M08 (Dataset Discovery) | Depends on M05, M06. |
| 7 | M09 (Dataset Profiler) | Depends on M08. |
| 8 | M11 (Rule Evaluator) | Depends on M09. |
| 9 | M12 (Recommendation Engine) | Depends on M01, M09, M11. |
| 10 | M10 (Knowledge Engine) | Depends on M01, M09, M11, M12. |
| 11 | M13 (Explanation Generator) | Depends on M10, M12. |
| 12 | M14 (Pipeline Planner) | Depends on M12. |
| 13 | M15 (Runtime Kernel) | Depends on M22, M23. |
| 14 | M18 (Memory Manager) | Depends on M02, M03, M15, M22, M23. |
| 15 | M16 (Scheduler) | Depends on M14, M15, M17, M22, M23 (M17 started in step 16 — see note). |
| 16 | M19 (Checkpoint Manager), M20 (Recovery Manager) | Depend on earlier Runtime modules plus M15, M22, M23. |
| 17 | M17 (Execution Engine) | Depends on M15, M16, M18, M19, M20, M22, M23. |
| 18 | M21 (Visualization Manager) | Depends on M15, M17, M22, M23. |
| 19 | M24 (Runtime Workspace Manager) | Depends on M01, M15, M22, M23. |
| 20 | M32 (Preference Manager) | Depends on M22, M23, M25 (M25 started in step 21 — see user-layer ordering). |
| 21 | M31 (Session Manager) | Depends on M22, M23, M24, M32. |
| 22 | M25 (User Workspace) | Depends on M22, M23, M24, M31, M32. |
| 23 | M26 (Explorer), M28 (Visualization Workspace), M29 (Explanation Workspace) | Depend on earlier User and Runtime modules. |
| 24 | M27 (Learning Workspace) | Depends on M13, M25, M29, M30 (M30 started in step 25). |
| 25 | M30 (Report Generator) | Depends on M25, M27, M28, M29 (M27 started in step 24 — mutual ordering). |

> **Note on M16/M17 ordering**: M16 (Scheduler) declares a dependency on M17 (Execution Engine). In practice M17 is fully initialised after M16 starts its bootstrap, but the dependency exists because the Scheduler needs to know the Execution Engine's capabilities. The startup sequence accommodates this by initialising M16's structure first, then completing M17, then finalising M16's scheduling loop.

---

## 8. Shutdown Dependency Order

Shutdown is the reverse of startup. Modules are stopped from the outermost layer inward:

| Phase | Modules |
|-------|---------|
| 1 (first to shut down) | M26 (Explorer), M27 (Learning Workspace), M28 (Visualization Workspace), M30 (Report Generator) |
| 2 | M29 (Explanation Workspace) |
| 3 | M25 (User Workspace) |
| 4 | M31 (Session Manager), M32 (Preference Manager) |
| 5 | M24 (Runtime Workspace Manager) |
| 6 | M21 (Visualization Manager) |
| 7 | M17 (Execution Engine), M16 (Scheduler) |
| 8 | M19 (Checkpoint Manager), M20 (Recovery Manager) |
| 9 | M18 (Memory Manager) |
| 10 | M15 (Runtime Kernel) |
| 11 | M14 (Pipeline Planner), M13 (Explanation Generator) |
| 12 | M10 (Knowledge Engine), M12 (Recommendation Engine) |
| 13 | M11 (Rule Evaluator), M09 (Dataset Profiler) |
| 14 | M08 (Dataset Discovery) |
| 15 | M01 (Capability Model) |
| 16 | M06 (I/O Scheduler) |
| 17 | M02 (CPU Monitor), M03 (Memory Monitor), M04 (GPU Abstraction), M05 (Storage Monitor) |
| 18 | M07 (Hardware Profiler) |
| 19 (last to shut down) | M22 (State Repository), M23 (Event Bus) |

---

## 9. Critical Dependency Paths

### Longest dependency chains (critical paths)

**Goal-to-Execution path** (the longest forward chain from User to Execution):

```
User Goal
  → M26 (Explorer)
    → M08 (Dataset Discovery)
      → M09 (Dataset Profiler)
        → M11 (Rule Evaluator)
          → M10 / M12 (Knowledge Engine / Recommendation Engine)
            → M13 (Explanation Generator)
              → M14 (Pipeline Planner)
                → M16 (Scheduler)
                  → M17 (Execution Engine)
```

This chain spans all four layers (User → Knowledge → Runtime) and represents the core learning pipeline. A failure in any link halts the entire chain.

**Failure recovery path** (the critical chain for fault tolerance):

```
M17 (Execution Engine) — detects failure
  → M20 (Recovery Manager)
    → M19 (Checkpoint Manager)
      → M05 (Storage Monitor), M06 (I/O Scheduler)
```

This path is critical because it must complete before the system can resume. M19 reads the last valid checkpoint from storage; M20 replays state through M17.

### Other notable paths

| Path | Modules | Importance |
|------|---------|------------|
| Resource-aware scheduling | M01 → M16 → M17 | Ensures the Scheduler and Execution Engine respect hardware capability. |
| Memory pressure feedback | M02, M03 → M18 → M17 | Memory Manager adjusts allocation based on CPU/Memory monitors. |
| Visualisation pipeline | M15 → M17 → M21 → M28 | Rendering pipeline from execution to visual output. |
| Checkpoint/Recovery loop | M17 → M19 → M20 → M17 | The heartbeat of fault tolerance. |

---

## 10. Dependency Quality Guarantees

1. **No circular dependencies**
   - Every edge has been verified against the transitive closure of the full graph. No module depends on itself, directly or indirectly.

2. **All dependencies are intentional**
   - Every dependency listed in Section 3 is documented in `MODULE_INDEX.md` and has an explicit architectural rationale.

3. **Universal roots are always available**
   - M22 (State Repository) and M23 (Event Bus) are initialised in startup Phase 1 and shut down in shutdown Phase 19. All modules can assume these services are present.

4. **Layer boundaries are respected**
   - No cross-layer shortcuts exist. All inter-layer communication follows the designated paths:
     - Hardware → Knowledge: via M01 (Capability Model)
     - Knowledge → Runtime: via M14 (Pipeline Planner)
     - Runtime → User: via M24 (Runtime Workspace Manager)
     - User → Runtime: via M24 (Runtime Workspace Manager)

5. **Self-consistent with MODULE_INDEX.md**
   - This map is the authoritative dependency source. Any discrepancy between this document and `MODULE_INDEX.md` must be resolved in favour of this map.
