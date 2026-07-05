# REFINEMENT 03: Knowledge Feedback Architecture
## Resolving Runtime-to-Knowledge Engine Feedback Routing

---

### 1. Purpose

This document resolves the architectural ambiguity identified in the Architecture Audit (Critical Issue C3) regarding how runtime execution feedback reaches the Knowledge Engine without violating the stated layer independence principle (ARCHITECTURE.md section 4.2: "The Knowledge Layer operates independently of the Runtime Layer").

### 2. Resolution

We adopt the **Indirect Feedback via User Layer** model. Runtime feedback NEVER flows directly from the Runtime Layer to the Knowledge Layer. Instead, all feedback is mediated through the User Layer, which preserves layer independence while still enabling the Knowledge Engine to learn from execution outcomes.

---

### 3. Feedback Routing Architecture

```
RUNTIME LAYER                    USER LAYER                    KNOWLEDGE LAYER
┌────────────────┐             ┌────────────────┐             ┌────────────────┐
│ Execution      │             │ Workspace      │             │ Knowledge      │
│ Engine         │             │ Manager        │             │ Engine         │
│                │             │                │             │                │
│  Produces      │  State      │  Stores        │  Observe    │  Reads         │
│  Results +     │──────────→  │  in User       │──────────→  │  User Decision │
│  Metrics +     │  Repository │  Session       │  (OEDEO)    │  History +     │
│  Visualizations│             │  History       │             │  Outcome Data  │
│                │             │                │             │                │
│  (no direct    │             │  User Accepts/ │             │  Adjusts       │
│   call to KE)  │             │  Rejects/      │             │  User Model    │
│                │             │  Modifies      │             │  (not KB)      │
└────────────────┘             └────────────────┘             └────────────────┘
```

**Key rule:** The Knowledge Engine observes user decisions and outcomes, not runtime events. The user is the mediator.

---

### 4. Feedback Types and Routing

| Feedback | Source | Route | KE Action |
|----------|--------|-------|-----------|
| User accepts strategy | User Layer (accept action) | Workspace Manager → State Repository → KE Observe | Increase confidence weight for rule path |
| User rejects strategy | User Layer (reject action) | Workspace Manager → State Repository → KE Observe | Store rejection context; offer alternatives |
| User modifies strategy | User Layer (modify action) | Workspace Manager → State Repository → KE Observe | Record as user preference signal |
| Execution completes successfully | Runtime → User Layer (rendered) | User observes results → User may accept/compare → KE learns from user action | Not from runtime state directly |
| Execution fails | Runtime → Recovery Manager → User Layer (notification) | User sees error → User may retry/modify goal → KE observes user decision | Not from runtime error directly |
| Performance metrics | Runtime → Visualization → User Layer | User sees metrics → User may compare → KE observes comparison request | Not from runtime metrics directly |
| User requests explanation | User Layer (request action) | Workspace Manager → KE Observe | Provide deeper explanation level |
| User consistently overrides | User Layer (pattern detected) | Workspace Manager → KE Observe | Adapt user model for future |

---

### 5. Two Modes of Knowledge Engine Operation

#### 5.1 Planning Mode (Independent)

The Knowledge Engine operates without any runtime feedback, as specified in the original architecture.

**Inputs:** Dataset profile + User goal + Knowledge Base
**Outputs:** Ranked strategies + Pre-execution explanations
**Dependencies:** None on Runtime Layer
**When:** Before execution begins

#### 5.2 Refinement Mode (User-Mediated)

The Knowledge Engine observes user decisions about execution outcomes.

**Inputs:** User action history + Previous strategies + Outcome summaries (user-generated)
**Outputs:** Refined user model + Updated preference weights (user-local, not global)
**Dependencies:** User Layer only (not Runtime Layer directly)
**When:** During and after execution, when user interacts with results

---

### 6. What the Knowledge Engine Never Receives

To preserve determinism and layer independence, the Knowledge Engine never receives:

- ✗ Raw execution state or intermediate computation values
- ✗ Runtime metrics or performance numbers (unless user explicitly requests comparison)
- ✗ Memory pressure or hardware utilization data
- ✗ Step completion or failure events
- ✗ Checkpoint contents

The Knowledge Engine operates on **user-facing outcomes and user decisions**, not on runtime internals.

---

### 7. User Model vs. Knowledge Base

| Aspect | User Model (Local) | Knowledge Base (Global) |
|--------|-------------------|------------------------|
| Scope | Per-user, per-instance | System-wide, versioned |
| Persistence | Workspace storage | Bundled with runtime |
| Determinism | Not required (personalization) | Required (same inputs → same output) |
| Updated by | Knowledge Engine (Refinement Mode) | Version releases, Knowledge Packs |
| Contains | Preference weights, rejection history, skill level | Rules, scoring functions, templates |
| Resets | On workspace reset or user request | Never (versioned updates only) |

---

### 8. Design Decision: Why User-Mediated Feedback?

| Alternative | Rejected Because |
|-------------|-----------------|
| Direct Runtime → Knowledge feedback | Violates layer independence; creates tight coupling; runtime changes could unpredictably alter KE behavior |
| Event Bus with KE subscriber | Same violation; KE would receive runtime events it shouldn't process; breaks determinism |
| State Repository with KE reader | KE would need to understand runtime state format, creating implicit dependency |
| No feedback at all | KE would never learn from user behavior; personalization impossible |

**User-mediated feedback is chosen because:**
1. Preserves layer independence (KE interacts only with User Layer)
2. Maintains determinism (user decisions are explicit, not inferred from runtime state)
3. Keeps KE focused on educational reasoning, not runtime analysis
4. Gives user control over what feedback is shared with the system

---

### 9. Updates Required

| Document | Change |
|----------|--------|
| ARCHITECTURE.md | Update section 4.2: Clarify that "operates independently of the Runtime Layer" means no direct feedback; indirect feedback via User Layer is the only path; add the two KE modes |
| KNOWLEDGE_ENGINE.md | Update section 6 (OEDEO): Observe phase includes "user decisions and action history from Workspace Manager" not "execution feedback"; add section 8.1 "User-Mediated Feedback Architecture" |
| AUTONOMOUS_RUNTIME.md | Update section 4.5 (Knowledge Engine lifecycle): Observe input is "user actions from Workspace Manager" not "execution feedback" |
