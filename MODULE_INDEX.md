# MODULE_INDEX.md — Autonomous Learning Runtime (ALR) Module Master Index

> **Document Type:** Specification Index  
> **Status:** Final  
> **Total Modules:** 32  

---

## 1. Purpose

This document is the master index of all 32 modules in the Autonomous Learning Runtime (ALR) Module Design Specification. It provides a single point of reference for module identification, layering, prioritisation, criticality, risk, and implementation sequencing. Use this index to navigate the module specifications, understand dependencies, and plan delivery phases.

---

## 2. Module Inventory

| ID | Module Name | Layer | File Name | SAS Subsystem | Primary Responsibility | Priority | Criticality | Risk | Complexity |
|----|-------------|-------|-----------|---------------|------------------------|----------|-------------|------|------------|
| M01 | Capability Model | Hardware | MODULE_CAPABILITY_MODEL.md | KE-01 (cross-layer) | Capability estimation, level classification, evolution | HIGH | CORE | MEDIUM | MODERATE |
| M02 | CPU Monitor | Hardware | MODULE_CPU_MONITOR.md | HW-01 | CPU utilization, frequency, thermal monitoring | HIGH | CORE | LOW | SIMPLE |
| M03 | Memory Monitor | Hardware | MODULE_MEMORY_MONITOR.md | HW-02 | RAM usage, swap, allocation rate monitoring | HIGH | CORE | LOW | SIMPLE |
| M04 | GPU Abstraction | Hardware | MODULE_GPU_ABSTRACTION.md | HW-03 | GPU availability, memory, capability abstraction | MEDIUM | SUPPORT | MEDIUM | MODERATE |
| M05 | Storage Monitor | Hardware | MODULE_STORAGE_MONITOR.md | HW-04 | Storage capacity, IOPS, latency monitoring | HIGH | CORE | LOW | SIMPLE |
| M06 | I/O Scheduler | Hardware | MODULE_IO_SCHEDULER.md | HW-06 | I/O request queuing, prioritization, ordering | MEDIUM | SUPPORT | MEDIUM | MODERATE |
| M07 | Hardware Profiler | Hardware | MODULE_HARDWARE_PROFILER.md | HW-05 | Hardware discovery, benchmarking, baseline profiling | HIGH | CORE | LOW | MODERATE |
| M08 | Dataset Discovery | Knowledge | MODULE_DATASET_DISCOVERY.md | KE-01 | Dataset metadata reading, validation, memory estimation | HIGH | CORE | LOW | SIMPLE |
| M09 | Dataset Profiler | Knowledge | MODULE_DATASET_PROFILER.md | KE-02 | Column statistics, correlation, distribution profiling | HIGH | CORE | MEDIUM | COMPLEX |
| M10 | Knowledge Engine | Knowledge | MODULE_KNOWLEDGE_ENGINE.md | KE-03/04/05 | Reasoning pipeline orchestration | HIGH | CORE | HIGH | COMPLEX |
| M11 | Rule Evaluator | Knowledge | MODULE_RULE_EVALUATOR.md | KE-03 | Rule activation, conflict resolution | HIGH | CORE | MEDIUM | MODERATE |
| M12 | Recommendation Engine | Knowledge | MODULE_RECOMMENDATION_ENGINE.md | KE-04/05 | Strategy scoring, ranking, tiering | HIGH | CORE | HIGH | COMPLEX |
| M13 | Explanation Generator | Knowledge | MODULE_EXPLANATION_GENERATOR.md | KE-06 | Pre-execution explanation generation | HIGH | CORE | MEDIUM | MODERATE |
| M14 | Pipeline Planner | Knowledge | MODULE_PIPELINE_PLANNER.md | RT-01 | Pipeline decomposition, checkpoint placement | HIGH | CORE | MEDIUM | MODERATE |
| M15 | Runtime Kernel | Runtime | MODULE_RUNTIME_KERNEL.md | RT-KERNEL | OEDEO coordination, invariant enforcement | HIGH | CORE | HIGH | COMPLEX |
| M16 | Scheduler | Runtime | MODULE_SCHEDULER.md | RT-02 | Step dispatch, task lifecycle, dependency resolution | HIGH | CORE | HIGH | COMPLEX |
| M17 | Execution Engine | Runtime | MODULE_EXECUTION_ENGINE.md | RT-04 | Step execution, EE state machine | HIGH | CORE | HIGH | COMPLEX |
| M18 | Memory Manager | Runtime | MODULE_MEMORY_MANAGER.md | RT-07 | Memory allocation, pressure adaptation | HIGH | CORE | MEDIUM | MODERATE |
| M19 | Checkpoint Manager | Runtime | MODULE_CHECKPOINT_MANAGER.md | RT-05 | Checkpoint lifecycle, consistency, restore | HIGH | CORE | MEDIUM | COMPLEX |
| M20 | Recovery Manager | Runtime | MODULE_RECOVERY_MANAGER.md | RT-06 | Failure classification, recovery strategy selection | HIGH | CORE | HIGH | COMPLEX |
| M21 | Visualization Manager | Runtime | MODULE_VISUALIZATION_MANAGER.md | RT-08 | Chart lifecycle, data transformation | MEDIUM | CORE | MEDIUM | COMPLEX |
| M22 | State Repository | Runtime | MODULE_STATE_REPOSITORY.md | RT-INFRA | State storage, versioning, read isolation | HIGH | CORE | HIGH | COMPLEX |
| M23 | Event Bus | Runtime | MODULE_EVENT_BUS.md | RT-INFRA | Event routing, delivery guarantees | HIGH | CORE | HIGH | COMPLEX |
| M24 | Runtime Workspace Manager | Runtime | MODULE_RUNTIME_WORKSPACE_MANAGER.md | RT-07 (cross) | Phase transitions, session coordination | HIGH | CORE | MEDIUM | MODERATE |
| M25 | User Workspace | User | MODULE_USER_WORKSPACE.md | UL-07 | Workspace container, metadata, archive | HIGH | CORE | MEDIUM | MODERATE |
| M26 | Explorer | User | MODULE_EXPLORER.md | UL-01/08 | Goal definition, dataset selection, onboarding | HIGH | CORE | LOW | MODERATE |
| M27 | Learning Workspace | User | MODULE_LEARNING_WORKSPACE.md | UL-05 | Educational synthesis, reflection view | MEDIUM | CORE | LOW | MODERATE |
| M28 | Visualization Workspace | User | MODULE_VISUALIZATION_WORKSPACE.md | UL-03 | Chart rendering, user interaction | MEDIUM | CORE | LOW | MODERATE |
| M29 | Explanation Workspace | User | MODULE_EXPLANATION_WORKSPACE.md | UL-02/04 | Explanation rendering, drill-down | MEDIUM | CORE | LOW | MODERATE |
| M30 | Report Generator | User | MODULE_REPORT_GENERATOR.md | UL-06 | Session report compilation and export | LOW | SUPPORT | LOW | SIMPLE |
| M31 | Session Manager | User | MODULE_SESSION_MANAGER.md | UL-07 | Session lifecycle, persistence, restore | HIGH | CORE | MEDIUM | MODERATE |
| M32 | Preference Manager | User | MODULE_PREFERENCE_MANAGER.md | UL-07 | User preferences management | LOW | SUPPORT | LOW | SIMPLE |

---

## 3. Layer Summary

### 3.1 Module Count per Layer

| Layer | Count | Percentage |
|-------|-------|------------|
| Hardware | 7 | 21.9 % |
| Knowledge | 7 | 21.9 % |
| Runtime | 10 | 31.2 % |
| User | 8 | 25.0 % |
| **Total** | **32** | **100 %** |

### 3.2 Priority Distribution

| Priority | Count | Percentage |
|----------|-------|------------|
| HIGH | 23 | 71.9 % |
| MEDIUM | 7 | 21.9 % |
| LOW | 2 | 6.2 % |

### 3.3 Criticality Distribution

| Criticality | Count | Percentage |
|-------------|-------|------------|
| CORE | 28 | 87.5 % |
| SUPPORT | 4 | 12.5 % |
| ENHANCEMENT | 0 | 0.0 % |

### 3.4 Risk Distribution

| Risk | Count | Percentage |
|------|-------|------------|
| HIGH | 10 | 31.2 % |
| MEDIUM | 13 | 40.6 % |
| LOW | 9 | 28.1 % |

### 3.5 Complexity Distribution

| Complexity | Count | Percentage |
|------------|-------|------------|
| COMPLEX | 13 | 40.6 % |
| MODERATE | 13 | 40.6 % |
| SIMPLE | 6 | 18.8 % |

---

## 4. Critical Module Analysis

The following 10 modules are deemed the most critical to the ALR system. Failure or absence of any one of these would prevent core functionality from operating.

| Rank | ID | Module | Layer | Rationale |
|------|----|--------|-------|-----------|
| 1 | M15 | Runtime Kernel | Runtime | Central OEDEO coordination loop; invariants must hold for any execution to proceed. |
| 2 | M22 | State Repository | Runtime | All module state is persisted here; without it no module can recover or share state. |
| 3 | M23 | Event Bus | Runtime | Inter-module communication backbone; removal silences the entire system. |
| 4 | M16 | Scheduler | Runtime | Dispatching and dependency resolution is required for all task execution. |
| 5 | M17 | Execution Engine | Runtime | Actual execution of pipeline steps; without it no work is done. |
| 6 | M20 | Recovery Manager | Runtime | Without recovery, any failure becomes fatal; system cannot be fault-tolerant. |
| 7 | M10 | Knowledge Engine | Knowledge | Orchestrates the entire reasoning pipeline; knowledge layer collapses without it. |
| 8 | M12 | Recommendation Engine | Knowledge | Generates the action strategies that drive learning outcomes. |
| 9 | M02 | CPU Monitor | Hardware | Foundational hardware metric; all higher-level decisions depend on accurate CPU data. |
| 10 | M07 | Hardware Profiler | Hardware | Provides baseline capability data used by every other module for adaptation. |

---

## 5. Implementation Sequencing

The 32 modules are organised into four implementation phases. Each phase builds on the previous one.

### Phase 1 — Core Infrastructure (6 modules)
*Lays the foundational runtime fabric on which everything else depends.*

| Order | ID | Module | Layer | Reason |
|-------|----|--------|-------|--------|
| 1.1 | M22 | State Repository | Runtime | Persistence and state sharing prerequisite for all modules. |
| 1.2 | M23 | Event Bus | Runtime | Communication backbone required before any inter-module interaction. |
| 1.3 | M15 | Runtime Kernel | Runtime | OEDEO loop must be running to supervise later modules. |
| 1.4 | M02 | CPU Monitor | Hardware | Essential hardware metric for capability profiling. |
| 1.5 | M03 | Memory Monitor | Hardware | Essential hardware metric for memory pressure detection. |
| 1.6 | M05 | Storage Monitor | Hardware | Essential hardware metric for I/O and checkpoint planning. |
| 1.7 | M07 | Hardware Profiler | Hardware | Baseline profiling used by capability estimation. |
| 1.8 | M01 | Capability Model | Hardware | Cross-layer capability estimation that guides runtime decisions. |

### Phase 2 — Knowledge Engine (7 modules)
*Implements the reasoning and recommendation pipeline.*

| Order | ID | Module | Layer | Reason |
|-------|----|--------|-------|--------|
| 2.1 | M08 | Dataset Discovery | Knowledge | Ingests dataset metadata; first step in knowledge pipeline. |
| 2.2 | M09 | Dataset Profiler | Knowledge | Profiles dataset statistics for downstream reasoning. |
| 2.3 | M11 | Rule Evaluator | Knowledge | Evaluates rules against profile data and context. |
| 2.4 | M10 | Knowledge Engine | Knowledge | Orchestrates all reasoning steps. |
| 2.5 | M12 | Recommendation Engine | Knowledge | Scores and ranks strategies based on rules and profiles. |
| 2.6 | M13 | Explanation Generator | Knowledge | Produces human-readable explanations for recommendations. |
| 2.7 | M14 | Pipeline Planner | Knowledge | Decomposes selected strategy into executable pipeline steps. |

### Phase 3 — Runtime Execution (7 modules)
*Adds execution, resilience, and session management.*

| Order | ID | Module | Layer | Reason |
|-------|----|--------|-------|--------|
| 3.1 | M16 | Scheduler | Runtime | Dispatches pipeline steps and manages task lifecycle. |
| 3.2 | M17 | Execution Engine | Runtime | Executes scheduled steps via EE state machine. |
| 3.3 | M18 | Memory Manager | Runtime | Manages allocation and adapts to pressure during execution. |
| 3.4 | M19 | Checkpoint Manager | Runtime | Saves and restores execution progress. |
| 3.5 | M20 | Recovery Manager | Runtime | Handles failures and selects recovery strategies. |
| 3.6 | M24 | Runtime Workspace Manager | Runtime | Coordinates phase transitions and session scoping. |

### Phase 4 — User Layer & Visualization (8 modules)
*Delivers user-facing workspaces, reporting, and visualisation.*

| Order | ID | Module | Layer | Reason |
|-------|----|--------|-------|--------|
| 4.1 | M21 | Visualization Manager | Runtime | Chart lifecycle and data transformation for all visual output. |
| 4.2 | M26 | Explorer | User | Goal definition and dataset selection (onboarding). |
| 4.3 | M25 | User Workspace | User | Workspace container and metadata management. |
| 4.4 | M31 | Session Manager | User | Session lifecycle and persistence. |
| 4.5 | M27 | Learning Workspace | User | Educational synthesis and reflection view. |
| 4.6 | M28 | Visualization Workspace | User | Chart rendering and user interaction. |
| 4.7 | M29 | Explanation Workspace | User | Explanation rendering and drill-down. |
| 4.8 | M30 | Report Generator | User | Session report compilation and export. |
| 4.9 | M32 | Preference Manager | User | User preferences management. |

---

## 6. Risk Assessment

The following 10 modules are classified as **HIGH** risk. Each poses a significant challenge in design, integration, or runtime correctness.

| ID | Module | Layer | Risk Rationale |
|----|--------|-------|----------------|
| M10 | Knowledge Engine | Knowledge | Orchestrates the entire reasoning pipeline; any flaw propagates to all downstream modules. High coupling with Rule Evaluator, Recommendation Engine, and Explanation Generator. |
| M12 | Recommendation Engine | Knowledge | Scoring and ranking logic is inherently complex; incorrect recommendations can misdirect the entire learning process. |
| M15 | Runtime Kernel | Runtime | Central OEDEO coordination loop must maintain strict invariants; a single bug can halt the entire runtime. |
| M16 | Scheduler | Runtime | Concurrent step dispatch with dependency resolution under dynamic conditions is error-prone. Deadlock or livelock scenarios are possible. |
| M17 | Execution Engine | Runtime | State machine transitions must be provably correct; illegal transitions could corrupt execution state irrecoverably. |
| M20 | Recovery Manager | Runtime | Must correctly classify failures and select recovery strategies without data loss; edge cases are hard to enumerate. |
| M22 | State Repository | Runtime | Concurrency control, read isolation, and versioning at scale are complex. Corruption here affects all modules. |
| M23 | Event Bus | Runtime | Delivery guarantees (at-least-once, exactly-once) and routing correctness under load are difficult to achieve and verify. |
| M19 | Checkpoint Manager | Runtime | Consistency of checkpoint data across module boundaries and safe restore are non-trivial; partial checkpoints introduce subtle bugs. |
| M09 | Dataset Profiler | Knowledge | Statistical profiling of arbitrary datasets must handle edge cases (empty sets, missing data, non-numeric types) without crashing or producing invalid results. |

---

## 7. Module Statistics

### 7.1 Totals

| Metric | Value |
|--------|-------|
| **Total Modules** | **32** |

### 7.2 By Layer

| Layer | Count |
|-------|-------|
| Hardware | 7 |
| Knowledge | 7 |
| Runtime | 10 |
| User | 8 |

### 7.3 By Priority

| Priority | Count |
|----------|-------|
| HIGH | 23 |
| MEDIUM | 7 |
| LOW | 2 |

### 7.4 By Criticality

| Criticality | Count |
|-------------|-------|
| CORE | 28 |
| SUPPORT | 4 |
| ENHANCEMENT | 0 |

### 7.5 By Complexity

| Complexity | Count |
|------------|-------|
| COMPLEX | 13 |
| MODERATE | 13 |
| SIMPLE | 6 |

### 7.6 By Risk

| Risk | Count |
|------|-------|
| HIGH | 10 |
| MEDIUM | 13 |
| LOW | 9 |

---

*End of MODULE_INDEX.md — 32 modules indexed.*
