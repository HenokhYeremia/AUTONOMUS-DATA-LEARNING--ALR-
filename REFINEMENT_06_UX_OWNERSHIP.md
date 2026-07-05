# REFINEMENT 06: UX Ownership Mapping
## Resolving User Layer Subsystem Coverage Gap

---

### 1. Purpose

This document resolves the Architecture Audit finding M5 (User Layer Subsystem Coverage Gap). It maps all UX concepts described in UI_UX_GUIDE.md to architectural subsystems in the User Layer, ensuring every user-facing feature has a clear architectural home.

### 2. User Layer Subsystem Catalog (Revised)

The User Layer now consists of **8 subsystems**, expanded from the original 5.

| # | Subsystem | Responsibility | Original? |
|---|-----------|---------------|-----------|
| 1 | Workspace Manager | Session lifecycle, workspace CRUD, state persistence | ✅ Original |
| 2 | Goal Interface | Goal definition, validation, templating | ✅ Original |
| 3 | Knowledge Explanation Renderer | Render pre-execution strategy explanations | ✅ Original (was "Explanation Renderer") |
| 4 | Runtime Explanation Renderer | Render real-time execution explanations | 🔄 Split from original |
| 5 | Visualization Renderer | Render living charts, manage user interactions | ✅ Original |
| 6 | Report Generator | Session summaries, export, learning artifacts | ✅ Original |
| 7 | Onboarding Manager | New user welcome, guided tours, progressive tips | 🆕 New |
| 8 | User Preferences Manager | Preferences storage, skill level model, accessibility settings | 🆕 New |

---

### 3. UX Concept to Subsystem Mapping

| UX Concept (from UI_UX_GUIDE.md) | Owned By | Phase | Notes |
|----------------------------------|----------|-------|-------|
| Goal definition | Goal Interface | Phase 5 | Primary entry point |
| Goal templates | Goal Interface | Phase 5 | Pre-built templates for common tasks |
| Goal history | Workspace Manager | Phase 0 | Stored as part of workspace session |
| Workspace layout | Workspace Manager | Phase 5 | Layout persistence and restoration |
| Workspace states (Welcome, Profiling, etc.) | Workspace Manager | Phase 5 | State machine drives UI rendering |
| Strategy selection cards | Knowledge Explanation Renderer | Phase 5 | Renders KE output |
| Strategy comparison | Knowledge Explanation Renderer | Phase 5 | Side-by-side view of alternatives |
| Pre-execution explanations | Knowledge Explanation Renderer | Phase 5 | Hierarchical explanation display |
| Real-time execution view | Runtime Explanation Renderer | Phase 5 | State-driven updates during execution |
| Execution explanations | Runtime Explanation Renderer | Phase 5 | Why each step happened |
| Living chart rendering | Visualization Renderer | Phase 4 | All chart types |
| Chart interaction (hover, zoom, pan) | Visualization Renderer | Phase 4 | User input handling |
| Chart narratives | Visualization Renderer | Phase 4 | Renders Chart Narrative Generator output |
| Progress indicators | Visualization Renderer | Phase 4 | Pipeline flow, resource usage charts |
| Session report | Report Generator | Phase 5 | Final summary after reflection |
| Export functionality | Report Generator | Phase 5 | PDF, image, data export |
| Welcome tour | Onboarding Manager | Phase 5 | First-launch experience |
| Sample dataset guided goal | Onboarding Manager | Phase 5 | Built-in demo workflow |
| Progressive tips | Onboarding Manager | Phase 5 | Context-sensitive hints |
| Explain Mode | Onboarding Manager | Phase 5 | Every action preceded by explanation |
| User preferences | User Preferences Manager | Phase 0 | Skill level, theme, language |
| Skill level model | User Preferences Manager | Phase 5 | Beginner / Intermediate / Advanced |
| Accessibility settings | User Preferences Manager | Phase 5 | Font size, animation, contrast |
| Color theme (light/dark) | User Preferences Manager | Phase 5 | Visual preference |
| Help system | User Preferences Manager | Phase 5 | Documentation access, contextual help |
| Error message rendering | Workspace Manager | Phase 5 | Structured error display (standardized format) |
| Status bar | Workspace Manager | Phase 5 | Resource usage, current step |
| Navigation bar | Workspace Manager | Phase 5 | Workspace switching, settings |

---

### 4. New Subsystem Specifications

#### 4.1 Onboarding Manager

| Attribute | Specification |
|-----------|---------------|
| Layer | User Layer |
| Responsibility | Guide new users through their first interactions with ALR |
| Input | User session state (is_new_user flag, completed_tours) |
| Output | Tour sequences, tip triggers, Explain Mode toggles |
| Dependencies | Workspace Manager (for session state) |
| Lifecycle | Active during Welcome and early Profiling states; fades after completion |
| Determinism | Not required (personalized pacing) |
| Offline | ✅ Fully offline (everything bundled) |
| Phase | Phase 5 (User Experience) |

**Features:**
- Welcome tour: Interactive overlay explaining workspace layout
- Sample dataset: Built-in demo dataset with guided goal
- Progressive tips: Contextual hints that fade as user gains experience
- Explain Mode: Optional mode where every action is preceded by explanation screen

#### 4.2 User Preferences Manager

| Attribute | Specification |
|-----------|---------------|
| Layer | User Layer |
| Responsibility | Store, retrieve, and apply user preferences across sessions |
| Input | User preference changes (from UI controls) |
| Output | Preference profile stored in Workspace state |
| Dependencies | Workspace Manager (for persistence) |
| Lifecycle | Active throughout the session; preferences loaded at startup |
| Determinism | Not required (personalization) |
| Offline | ✅ Fully offline |
| Phase | Phase 0 (Foundation, basic) + Phase 5 (full UI) |

**Preference categories:**
- **Display:** Theme (light/dark), font size, color palette
- **Learning:** Skill level (beginner/intermediate/advanced), explanation depth preference
- **Runtime:** Default checkpoint frequency, max memory usage
- **Accessibility:** Reduce animation, high contrast, screen reader
- **Privacy:** Telemetry opt-in, data collection preferences

---

### 5. Revised User Layer Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      USER LAYER                             │
│                                                             │
│  ┌──────────────────┐  ┌──────────────────┐                 │
│  │  Workspace       │  │  Goal            │                 │
│  │  Manager         │  │  Interface       │                 │
│  │  - Session state │  │  - Goal forms    │                 │
│  │  - Workspace CRUD│  │  - Validation    │                 │
│  │  - Error display │  │  - Templates     │                 │
│  │  - Navigation    │  │  - History       │                 │
│  └────────┬─────────┘  └────────┬─────────┘                 │
│           │                     │                           │
│  ┌────────┴─────────────────────┴──────────┐                │
│  │         Explanation Renderers            │                │
│  │  ┌────────────────┐ ┌────────────────┐   │                │
│  │  │ Knowledge Exp. │ │ Runtime Exp.   │   │                │
│  │  │ Renderer       │ │ Renderer       │   │                │
│  │  └────────────────┘ └────────────────┘   │                │
│  └──────────────────────────────────────────┘                │
│                                                             │
│  ┌──────────────────┐  ┌──────────────────┐                 │
│  │  Visualization   │  │  Report          │                 │
│  │  Renderer        │  │  Generator       │                 │
│  │  - Living charts │  │  - Summaries     │                 │
│  │  - Interactions  │  │  - Export        │                 │
│  │  - Narratives    │  │  - Artifacts     │                 │
│  └──────────────────┘  └──────────────────┘                 │
│                                                             │
│  ┌──────────────────┐  ┌──────────────────┐                 │
│  │  Onboarding      │  │  User            │                 │
│  │  Manager         │  │  Preferences     │                 │
│  │  - Tours         │  │  - Settings      │                 │
│  │  - Tips          │  │  - Skill model   │                 │
│  │  - Explain Mode  │  │  - Accessibility │                 │
│  └──────────────────┘  └──────────────────┘                 │
└─────────────────────────────────────────────────────────────┘
```

---

### 6. Interaction Rules

| Interaction | Pattern |
|-------------|---------|
| User sets preference → User Preferences Manager | Direct user action |
| User Preferences Manager → Workspace Manager | Writes preference to workspace state |
| Onboarding Manager → Workspace Manager | Monitors session state for triggers |
| Knowledge Exp. Renderer → Knowledge Exp. Generator | Reads pre-computed explanations from State Repository |
| Runtime Exp. Renderer → Runtime Exp. Generator | Reads real-time explanations from State Repository |
| Visualization Renderer → Chart Narrative Generator | Reads narratives from State Repository |
| Report Generator → All Renderers | Reads session artifacts on completion |

---

### 7. Updates Required

| Document | Change |
|----------|--------|
| ARCHITECTURE.md | Replace section 4.4 with revised 8-subsystem User Layer catalog |
| UI_UX_GUIDE.md | Add reference to this mapping; note that every UX concept has an architectural home |
| ENGINE_SPEC.md | Update Engine Inputs/Outputs table to include Onboarding triggers and Preferences |
