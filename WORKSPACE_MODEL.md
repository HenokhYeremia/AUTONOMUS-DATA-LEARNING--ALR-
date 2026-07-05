# WORKSPACE MODEL
## User Workspace, Views, and Session — Autonomous Learning Runtime Blueprint v1.0

---

### 1. Purpose

This document describes the user workspace model — how users interact with ALR through the workspace, what views are available, how sessions are managed, and how the user's learning journey is structured across interactions.

### 2. Scope

This document covers the conceptual workspace model only. It describes what the user sees and does, not how the UI is implemented.

---

### 3. Workspace Concept

The workspace is the central organizational unit of the ALR user experience. It represents a user's current learning session: the goal they are working on, the state of execution, the visualizations, and the accumulated knowledge.

**Key attributes:**
- One workspace per session (single-user focus)
- Workspace persists across application restarts (user can resume)
- Workspace contains all state needed to reconstruct the learning context

---

### 4. Workspace Structure

```
Workspace
├── Metadata
│   ├── workspace_id (unique identifier)
│   ├── created_at (timestamp)
│   ├── last_accessed_at (timestamp)
│   └── version (workspace state version)
├── User Profile
│   ├── skill_level (beginner | intermediate | advanced)
│   ├── preferences (display, learning, accessibility, privacy)
│   └── onboarding_status (tours_completed, tips_seen)
├── Session State
│   ├── current_goal (active goal definition)
│   ├── workspace_phase (welcome | profiling | strategy_selection | execution | reflection)
│   └── execution_status (idle | running | paused | completed | failed)
├── Goal History
│   ├── goals: [{goal_id, definition, timestamp, status}]
│   └── current_goal_id (reference to active goal)
├── Checkpoint Index
│   ├── checkpoints: [{checkpoint_id, step_id, timestamp, size_bytes}]
│   └── last_restored_checkpoint (reference)
├── Explanation Archive
│   ├── pre_execution: [{strategy_id, explanation, timestamp}]
│   ├── runtime: [{step_id, explanation, timestamp}]
│   └── narratives: [{chart_id, narrative, timestamp}]
└── Session Report (generated on completion)
    ├── timeline (goal → completion)
    ├── decisions (every decision with rationale)
    └── outcomes (results, metrics, visualizations)
```

---

### 5. Workspace Views

The workspace presents six distinct views, one per workspace phase.

#### 5.1 Welcome View (Phase: WELCOME)

| Element | Description |
|---------|-------------|
| **Goal Templates** | Pre-built templates for common tasks: "Classify data," "Predict values," "Find groups," "Explore data" |
| **Recent Workspaces** | List of previously saved workspaces for quick resume |
| **Sample Datasets** | Built-in datasets for first-time users |
| **Quick Start** | One-click path to sample dataset + guided goal |
| **Onboarding Prompt** | Welcome tour invitation (first-time users only) |

**User actions:** Select template, browse datasets, open recent workspace, start tour

#### 5.2 Profiling View (Phase: PROFILING)

| Element | Description |
|---------|-------------|
| **Progress Indicator** | Profiling progress: "Analyzing column 8 of 15..." |
| **Live Profile Summary** | Growing table: column names, types, missing %, unique values |
| **Data Sample** | First N rows of dataset (as profiling progresses) |
| **Memory Estimate** | "This dataset will require approximately 45MB of memory" |
| **Cancel Button** | Stop profiling and return to Welcome |

**User actions:** Watch progress, inspect intermediate profile, cancel

#### 5.3 Strategy Selection View (Phase: STRATEGY_SELECTION)

| Element | Description |
|---------|-------------|
| **Strategy Cards** | Ranked strategies in tiered layout (Recommended, Alternative, Available) |
| **Strategy Comparison** | Side-by-side comparison of selected strategies |
| **Explanation Panel** | Hierarchical explanations: summary → details → technical |
| **Parameter Adjustments** | Safe-range sliders for key parameters (if user wants to customize) |
| **Goal Summary** | Current goal displayed for confirmation |
| **Select Button** | Confirm strategy selection and begin execution |

**User actions:** Review strategies, compare, read explanations, adjust parameters, select

#### 5.4 Execution View (Phase: EXECUTION)

| Element | Description |
|---------|-------------|
| **Pipeline Flow** | Step-by-step pipeline visualization: which step is active, completed, pending |
| **Living Charts** | Progressive visualization area (primary visual element) |
| **Chart Narratives** | Auto-generated annotations accompanying each chart update |
| **Runtime Explanations** | Real-time explanations: "Step 2 of 5: Scaling features using StandardScaler" |
| **State Inspector** | Expandable view of current execution state (for advanced users) |
| **Controls** | Pause/Resume, Cancel, checkpoint indicator |
| **Resource Monitor** | Non-intrusive CPU/RAM usage indicator |
| **Timeline** | Elapsed time, estimated remaining time |

**User actions:** Watch execution, interact with charts (hover, zoom, pan, pause), read explanations, inspect state, pause/resume/cancel

#### 5.5 Reflection View (Phase: REFLECTION)

| Element | Description |
|---------|-------------|
| **Results Summary** | Key metrics: accuracy, F1, confusion matrix, feature importance |
| **Complete Explanation** | Full session narrative integrating pre-execution + runtime explanations |
| **Alternative Comparison** | "What if we had chosen the alternative strategy?" |
| **Visualization Gallery** | All living charts captured at final state, with replay option |
| **Checkpoint Timeline** | Visual timeline of execution with checkpoint markers |
| **Report Export** | Export session as PDF, HTML, or data artifact |
| **New Goal Button** | Start a new goal or modify the current one |

**User actions:** Review results, explore alternatives, replay visualizations, export, start new goal

#### 5.6 Error/Recovery View (any phase)

| Element | Description |
|---------|-------------|
| **Error Message** | Structured: "What happened," "Why it happened," "What you can do" |
| **Recovery Options** | Roll back to checkpoint, simplify strategy, or abandon |
| **Partial Results** | Any results available before the failure |
| **Error Log** | Technical details for advanced users |

**User actions:** Choose recovery path, inspect error details, contact support (future)

---

### 6. Session Model

#### 6.1 Session Lifecycle

```
SESSION START
    │
    ├── New Workspace → Welcome View
    │       │
    │       └── Goal Defined → Profiling → Strategy Selection → Execution → Reflection → SESSION END
    │
    └── Existing Workspace → Restore from checkpoint
            │
            └── Resume Execution or Restart Goal
```

#### 6.2 Session Boundaries

| Boundary | Behavior |
|----------|----------|
| **Session start** | Workspace Manager loads last saved workspace or creates new one |
| **Application close** | Workspace state saved; checkpoints preserved |
| **Application crash** | Last checkpoint (if any) is available; workspace state may have last saved version |
| **Workspace switch** | User can switch between workspaces (future; not in v1) |
| **Session timeout** | After N minutes of inactivity, session may be auto-saved (configurable) |

#### 6.3 Multi-Session Continuity

| Artifact | Persists Across Sessions | Notes |
|----------|--------------------------|-------|
| User preferences | ✅ Yes | Loaded at every session start |
| Goal history | ✅ Yes | User can review past goals |
| Checkpoints | ✅ Yes | User can resume interrupted sessions |
| Knowledge Base | ✅ Yes | Bundled with runtime; updates via Knowledge Packs |
| Execution results | ✅ Yes (exported) | Reports saved to workspace directory |
| Visualizations | ✅ Yes (last state) | Chart states checkpointed |

---

### 7. User Interaction Lifecycle

```
1. DISCOVERY
   User browses templates, selects goal type
   │
2. SPECIFICATION
   User specifies dataset, target variable, constraints
   │
3. REVIEW
   User reviews AI-generated recommendations and explanations
   │
4. DECISION
   User selects strategy, optionally adjusts parameters
   │
5. OBSERVATION
   User watches execution unfold through living charts + explanations
   │
6. EXPLORATION
   User interacts with intermediate results: inspects, questions, compares
   │
7. REFLECTION
   User reviews complete session, learns from explanations, exports
   │
8. ITERATION
   User starts new goal or modifies existing → returns to step 1 or 2
```

---

### 8. Learning Artifacts

At the end of a session, the user has:

| Artifact | Content | Educational Value |
|----------|---------|-------------------|
| **Session Report** | Complete timeline with decisions, explanations, results | Understand the full pipeline |
| **Explanation Archive** | Every decision with rationale | Review and study later |
| **Visualization Gallery** | Final state of all living charts | Visual reference |
| **Comparison Summary** | How alternative strategies would have performed | Understand trade-offs |
| **Checkpoint Timeline** | Key decision points during execution | Understand the process |
| **Data Profile** | Dataset characteristics discovered | Understand data |

---

### 9. Workspace States vs. Engine Modes

| Workspace Phase | Engine Mode | Knowledge Engine | Execution Engine |
|----------------|-------------|------------------|------------------|
| Welcome | — | Idle | Idle |
| Profiling | Planning | Active (profiling) | Idle |
| Strategy Selection | Planning | Active (reasoning) | Idle |
| Execution | Execution | Idle (Refinement mode on user feedback) | Active |
| Reflection | Reflection | Idle | Completed |

### 10. Relationship with SAS Documents

| Document | Relationship |
|----------|-------------|
| UI_UX_GUIDE.md | Defines the UX principles that the workspace model implements |
| REFINEMENT_06_UX_OWNERSHIP.md | Every workspace element is owned by a User Layer subsystem |
| SYSTEM_FLOW.md | Workspace phases correspond to system flow phases |
| STATE_FLOW.md | Workspace state transitions are managed by Workspace Manager |
