# SYSTEM CONTEXT
## Autonomous Learning Runtime — System Blueprint v1.0

---

### 1. Purpose

This document defines the system context of the Autonomous Learning Runtime (ALR). It identifies the system's purpose, external actors, interacting systems, and the boundaries that separate ALR from its environment. The context establishes what is inside the system, what is outside, and how the two interact.

### 2. System Purpose (Reference: PROJECT_VISION.md)

ALR is an autonomous learning runtime for Data Science and Artificial Intelligence education. Its purpose is to enable students, researchers, and users with limited hardware to perform efficient data analysis and machine learning while learning every step of the process.

**The system is NOT:**
- An IDE, notebook, chatbot, dashboard, or AutoML platform
- A production deployment or inference serving system
- A collaborative or multi-user platform

### 3. External Actors

| Actor | Description | Relationship with ALR | Interface |
|-------|-------------|----------------------|-----------|
| **Student** | Primary user. Wants to learn data science concepts through guided, hands-on analysis. | Defines goals, reviews recommendations, inspects execution, explores results | Workspace UI (goal forms, visualizations, explanations) |
| **Educator** | Secondary user. Uses ALR as a teaching medium in classrooms. | Assigns goals, reviews student progress (future), designs curriculum (future) | Workspace UI + future Educator extensions |
| **Self-learner** | Independent user. Uses ALR for self-paced learning. | Same as Student but with no external guidance | Workspace UI |
| **Low-resource user** | User with limited hardware. Primary beneficiary of Hardware First pillar. | Same as Student; execution adapts to hardware | Workspace UI |

### 4. External Systems

| System | Interaction Type | Data Direction | Dependency |
|--------|-----------------|----------------|------------|
| **File System** | Dataset input, checkpoint output | Bidirectional | Required (local datasets) |
| **LLM Service (optional)** | Explanation text refinement | Outbound (explanations) → Inbound (polished text) | Optional (plugin) |
| **Knowledge Pack Repository (optional)** | Rule and template updates | Inbound only | Optional (air-gapped load) |
| **Operating System** | Hardware detection, process management, I/O | Bidirectional | Required |

**Key rule:** No external system is required for core functionality. The system is fully operational with only the File System and Operating System.

### 5. System Boundaries

#### 5.1 Runtime Boundary

```
┌─────────────────────────────────────────────────────────────┐
│                     ALR SYSTEM BOUNDARY                      │
│                                                             │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ HARDWARE │  │ KNOWLEDGE│  │ RUNTIME  │  │   USER   │   │
│  │  LAYER   │←→│  LAYER   │←→│  LAYER   │←→│  LAYER   │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
│                                                             │
│  State Repository (internal)    Event Bus (internal)        │
│  Decision Logs (internal)       Checkpoint Store (local)    │
│                                                             │
└─────────────────────────────────────────────────────────────┘
         │              │              │              │
         ▼              ▼              ▼              ▼
    [File System]  [LLM Plugin]  [OS/Hardware]  [User Input]
       (local)      (optional)     (required)    (keyboard/
                                                    mouse)
```

#### 5.2 Boundary Definitions

| Boundary | What is INSIDE | What is OUTSIDE | Enforcement |
|----------|---------------|-----------------|-------------|
| **Hardware Boundary** | Hardware abstraction, capability interpretation, resource monitoring | Raw hardware, BIOS, device drivers, GPU firmware | Hardware monitors write to State Repository; all hardware access mediated through Capability Model |
| **Knowledge Boundary** | Rules, heuristics, scoring, ranking, explanation templates, dataset profiling | Data science textbooks, research papers, expert knowledge (external) | Knowledge Base is self-contained and versioned; no external knowledge queries at runtime |
| **Runtime Boundary** | Execution engine, scheduler, pipeline planner, checkpoint system, memory manager, recovery manager | Operating system processes, other applications, network services | Runtime operates within resource budgets; no external dependencies |
| **User Boundary** | Workspace, goal interface, visualizations, explanations, reports | User's knowledge, learning goals, prior experience | User provides goals and preferences; system provides recommendations and explanations |
| **Data Boundary** | Dataset copies (system works on copies, never originals), checkpoints, cache | Original dataset files, external databases, cloud storage | Dataset Discovery reads only; Checkpoint System writes to workspace directory |

#### 5.3 Trust Boundaries

| Boundary | Trust Level | Implication |
|----------|-------------|-------------|
| User → System | Low (first use) | System must earn trust through transparent explanations |
| System → User Data | Low | System never modifies original data; works on copies |
| System → LLM Plugin | Medium | LLM may only polish text; never makes decisions |
| System → Knowledge Packs | Medium | Packs must be validated before loading |
| System → File System | High | File system access is assumed reliable (operating system guarantees) |

### 6. System Qualities at the Boundary

| Quality | How the Boundary Maintains It |
|---------|-------------------------------|
| **Offline Capability** | No external system dependency; LLM and Knowledge Pack updates are optional |
| **Hardware Adaptability** | Hardware boundary abstracts all platform-specific details |
| **Determinism** | Knowledge boundary is self-contained; no external input affects decisions |
| **Privacy** | Data boundary ensures original files are never modified; no telemetry by default |
| **Learnability** | User boundary is goal-driven, not code-driven; explanations at every step |

### 7. Boundary Violations (What Cannot Happen)

The architecture prohibits:

- ❌ User Layer calling Hardware Layer directly (must go through Runtime)
- ❌ Knowledge Layer reading raw execution state (must go through User-mediated feedback)
- ❌ Runtime Layer making strategy decisions (must receive from Knowledge Engine)
- ❌ LLM influencing Knowledge Engine decisions (language only)
- ❌ System writing to original dataset files (works on copies)

### 8. Relationship with SAS Documents

| Document | Relationship |
|----------|-------------|
| ARCHITECTURE.md | Context defines boundaries for each architectural layer |
| ENGINE_SPEC.md | Engine variations determine which boundaries are active |
| NON_GOALS.md | Boundaries enforce non-goals (no cloud dependency, no chatbot) |
| CORE_PHILOSOPHY.md | Each boundary operationalizes a philosophical pillar |
