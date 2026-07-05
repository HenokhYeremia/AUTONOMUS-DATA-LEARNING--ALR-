# EXPLANATION RUNTIME
## Runtime Explanation Model — Generation, Delivery, Synchronization, and Governance

**Document classification:** Runtime Specification
**Architecture status:** FROZEN — SAS v1.0
**Blueprint status:** APPROVED — SBRC v1.0
**Runtime document series:** EXPLANATION_RUNTIME.md
**Primary audience:** Runtime subsystem implementers, system architects, verifiers, educational content designers
**Writing style:** Professional Runtime Specification

---
## 1. Purpose

Explanations in the Autonomous Learning Runtime are not ancillary outputs. They are first-class runtime artifacts governed by the same determinism, observability, and integrity principles that govern state transitions, pipeline execution, and resource adaptation. Explanation generation is a runtime concern because every explanation is bound to a specific runtime event, state, or decision, and every explanation must be synchronized with the runtime state it describes. An explanation that references stale state, contradicts runtime behavior, or is generated outside the OEDEO cycle is worse than no explanation — it is misinformation.

The runtime governs the four explanation components defined in REFINEMENT_02_EXPLANATION_SYSTEM.md under a unified lifecycle model that spans the Knowledge Layer, the Runtime Layer, and the User Layer. These four components — Knowledge Explanations (pre-execution), Runtime Explanations (during execution), Chart Narratives (visualization annotations), and Educational Explanations (post-execution synthesis) — each have distinct triggers, timing constraints, lifecycle stages, and persistence requirements. Yet they share a common architecture: every explanation is generated from observed state, follows a defined lifecycle, is rendered for the user, and is archived for later review.

This document defines how explanations are triggered, generated, delivered, synchronized, and governed at runtime. It specifies the explanation lifecycle across all four components, the synchronization protocol that keeps explanations consistent with runtime state, the degradation model that preserves explanation availability under resource pressure, and the relationship between the explanation runtime and every other runtime document. It does not specify content formats, rendering implementations, or user interface layout — those belong to the User Layer and are specified in UI_UX_GUIDE.md.

The explanation runtime is governed by two immutable invariants drawn from RUNTIME_INVARIANTS.md:

- **INV-EX-006:** Runtime explanations never change execution behavior. The process of generating an explanation must not alter execution state, affect the currently running pipeline step, or influence future execution decisions. Explanation generation is an observational side effect with zero execution impact.

- **INV-EX-007:** Chart narratives never change visualization data. The process of generating a narrative must not alter chart state, modify visualization data, or affect the rendering pipeline. Chart narratives are textual annotations that describe visualizations; they are not inputs to the visualization computation.

These invariants establish the fundamental contract of the explanation runtime: explanations observe, they do not mutate. They describe, they do not command. They are generated from runtime state, not injected into it.

This document is part of the runtime specification series. It is consistent with and references RUNTIME_KERNEL.md, OEDEO_RUNTIME.md, STATE_MACHINE.md, VISUALIZATION_RUNTIME.md, PIPELINE_RUNTIME.md, RUNTIME_INVARIANTS.md, STATE_FLOW.md, EVENT_MODEL.md, RESOURCE_MODEL.md, and WORKSPACE_MODEL.md. The explanation runtime does not introduce new invariants — it operates within the boundaries established by the existing frozen architecture. Every explanation lifecycle stage, every synchronization rule, and every adaptation behavior is traceable to a requirement in the SAS v1.0 architecture or the SBRC v1.0 blueprint.

## 2. Explanation Component Architecture

The four explanation components are distributed across three architectural layers. Each component has a designated owner subsystem, a defined set of inputs, a specific trigger condition, and a persistence scope. The following subsections define each component's runtime role.

### 2.1 Component Ownership Summary

| Component | Owner | Layer | Primary Input | Persistence Scope |
|-----------|-------|-------|---------------|-------------------|
| Knowledge Explanations | KE-06 Knowledge Exp. Gen. | Knowledge | ranked_strategies, activated_rules, score_vectors | Session (pre_execution_explanations) |
| Runtime Explanations | RT-09 Runtime Exp. Gen. | Runtime | execution_state, execution_metrics, adaptation events | Session + Checkpoint (runtime_explanations) |
| Chart Narratives | RT-10 Chart Narrative Gen. | Runtime | chart_states, execution_context | Session + Checkpoint (chart_narratives) |
| Educational Explanations | UL-05 Educational Exp. Integrator | User | All explanation categories + user_session | Workspace (Explanation Archive) |

### 2.2 Layer Separation

The four components span three layers, and the runtime enforces strict boundaries between them. Knowledge Explanations are generated before the runtime layer becomes active; they describe planned behavior, not observed behavior. Runtime Explanations and Chart Narratives are generated while the runtime layer is active; they describe observed behavior as it unfolds. Educational Explanations are generated after the runtime layer has completed; they synthesize the full session into a cohesive learning narrative.

The runtime layer does not generate Knowledge Explanations — that responsibility belongs to the Knowledge Engine during the planning phase. The runtime layer does not generate Educational Explanations — that responsibility belongs to the User Layer during the reflection phase. The runtime layer owns Runtime Explanations and Chart Narratives, which are the two explanation components that must operate under real-time constraints, must synchronize with live runtime state, and must degrade gracefully under resource pressure.

### 2.3 Cross-Component Data Flow

Explanations flow through the system along three distinct paths:

**Pre-execution path:** Knowledge Engine completes strategy ranking → KE-06 reads ranked_strategies, activated_rules, score_vectors → KE-06 generates pre_execution_explanations → KE-07 Knowledge Exp. Renderer renders for user review → Explanations stored in session scope → Later consumed by UL-05 during reflection.

**Runtime path:** Execution Engine writes execution_state, execution_metrics → RT-09 observes state changes → RT-09 generates runtime_explanations → Runtime Exp. Renderer renders in execution view → Explanations stored in session + checkpoint scope → Later consumed by UL-05 during reflection.

**Visualization path:** Visualization Manager writes chart_states → RT-10 observes chart state changes → RT-10 generates chart_narratives → UL-04 Chart Narrative Renderer renders alongside charts → Narratives stored in session + checkpoint scope → Later consumed by UL-05 during reflection.

These three paths converge in the User Layer, where UL-05 reads all explanation categories from the State Repository and compiles them into the Educational Explanation — the integrated session narrative that is presented during the reflection phase.

### 2.4 State Categories and Ownership

The State Repository, defined in STATE_FLOW.md, contains three state categories dedicated to explanations and two additional categories that serve as rendering references:

- **pre_execution_explanations** (Section 3, STATE_FLOW.md): Written by KE-06 Knowledge Exp. Gen. Read by KE-07 Knowledge Exp. Renderer and UL-05 Educational Exp. Integrator. Session scope. One primary writer: KE-06.

- **runtime_explanations** (Section 3, STATE_FLOW.md): Written by RT-09 Runtime Exp. Gen. Read by Runtime Exp. Renderer and UL-05. Session + Checkpoint scope. One primary writer: RT-09.

- **chart_narratives** (Section 3, STATE_FLOW.md): Written by RT-10 Chart Narrative Gen. Read by UL-04 Chart Narrative Renderer and UL-05. Session + Checkpoint scope. One primary writer: RT-10.

- **chart_states** (Section 3, STATE_FLOW.md): Written by Visualization Manager (RT-08). Read by RT-10 (as primary input) and UL-04. RT-10 is a read-only consumer of chart_states — it never writes to this category.

- **execution_state** (Section 3, STATE_FLOW.md): Written by Execution Engine (RT-04). Read by RT-09 (as primary input). RT-09 is a read-only consumer of execution_state.

The write-access control map in the State Repository enforces these ownership boundaries. KE-07 may only read pre_execution_explanations. RT-09 may only write runtime_explanations and read execution_state, execution_metrics, capability, and pre_execution_explanations. RT-10 may only write chart_narratives and read chart_states. Any write attempt outside these boundaries is rejected by the kernel (INV-ST-002 enforcement).

## 3. Knowledge Explanations (Pre-Execution)

### 3.1 Owner and Trigger

Knowledge Explanations are owned by KE-06 Knowledge Exp. Gen., a subsystem within the Knowledge Engine (KE-01). The trigger for Knowledge Explanation generation is the completion of the Knowledge Engine's ranking cycle. When the Ranker (KN-07) writes ranked_strategies to the State Repository, the Knowledge Exp. Gen. receives the StrategyRecommendationsReady event from the Event Bus and begins its OEDEO cycle.

The trigger condition is architectural: Knowledge Explanations are generated only after the Knowledge Engine has completed its full Observe → Evaluate → Decide → Execute → Observe Again cycle for strategy ranking. This ensures that the explanation input state — the activated rules, score vectors, and ranking order — is final and immutable at the time of generation. If the Knowledge Engine re-enters its reasoning cycle (due to a goal change, preference update, or dataset change), the existing pre_execution_explanations are marked as stale and regenerated only after the new ranking completes.

### 3.2 Content

Knowledge Explanations address the question: "Why was each strategy recommended, and what are the trade-offs?" The content is hierarchical, supporting three levels of detail that correspond to the user's skill level and current information need:

**Summary level:** A concise statement of the recommended strategy, the dataset context, and the key reason for the recommendation. The summary level is designed for quick scanning and comparison across strategies. It answers: "Which strategy is best for my data and goal, and why should I choose it?"

**Detailed level:** A structured breakdown showing how each activated rule contributed to the score vector, which user preferences were weighted most heavily, how the strategy rankings were determined, and a comparison of the top strategies across the evaluation dimensions. The detailed level answers: "How did the Knowledge Engine arrive at this recommendation, and how do the alternatives compare?"

**Technical level:** A complete audit trail showing every rule that was evaluated, every score that was assigned, every weight that was applied, and every intermediate value in the ranking computation. The technical level is designed for advanced users, educators, and automated verification tools. It answers: "What is the complete chain of reasoning from dataset profile to ranked strategies?"

The content is fully deterministic. Every fact in the Knowledge Explanation is derived from the state of ranked_strategies, activated_rules, score_vectors, and dataset_profile at the time of generation. KE-06 does not introduce new information, synthesize beyond what the Knowledge Engine has produced, or apply heuristics that are not themselves derived from the Knowledge Base. Optional LLM enhancement may polish the language and improve readability, but the factual content is rule-derived and immutable. The LLM enhancement, if enabled, operates as a post-processing step that reads the deterministic explanation output and produces a linguistically refined version. The original deterministic version is always preserved in the state category alongside any LLM-enhanced version.

### 3.3 Lifecycle

Knowledge Explanations follow a four-stage lifecycle:

**GENERATED:** KE-06 observes the ranked_strategies, activated_rules, score_vectors, and dataset_profile from the State Repository during its Observe phase. During Evaluate, it determines which strategies require explanations and what depth of explanation is appropriate. During Decide, it selects the explanation templates and content parameters. During Execute, it writes the explanation content to pre_execution_explanations and updates the state version. A StrategyRecommendationsReady event is published, which serves as the notification for downstream consumers including KE-07.

**RENDERED:** KE-07 Knowledge Exp. Renderer observes the state change in pre_execution_explanations during its next OEDEO cycle. KE-07 reads the explanation content and renders it within the Strategy Selection workspace view (WORKSPACE_MODEL.md Section 5.3). The user may expand explanations to the detailed or technical level, collapse them back to summary level, and compare explanations across strategies side by side.

**ARCHIVED:** When the user selects a strategy and the runtime transitions to the Execution workspace phase, the pre_execution_explanations for non-selected strategies are retained but marked as "not applicable to current execution." The explanations for the selected strategy remain active and may be referenced by Runtime Explanations during execution. All pre_execution_explanations are retained in session scope for later consumption by UL-05 during the reflection phase.

**REUSED (conditional):** If the user returns to strategy selection without changing the goal or dataset — for example, after cancelling execution early — the existing pre_execution_explanations are reused without regeneration. If the goal, dataset, or user preferences have changed, the Knowledge Engine re-enters its reasoning cycle, and KE-06 regenerates explanations after the new ranking completes. The version of pre_execution_explanations is incremented on regeneration.

### 3.4 Runtime Interaction

Knowledge Explanations are generated before execution begins and do not change during execution. This is a critical architectural property: the runtime layer never modifies pre_execution_explanations. If the user requests a re-evaluation during execution (e.g., "why did you recommend this strategy again?"), the runtime reads the existing pre_execution_explanations from the State Repository — it does not regenerate them. Regeneration requires re-entering the planning phase, which is a user-initiated workspace transition, not a runtime action.

The runtime layer interacts with Knowledge Explanations only as a reader. RT-09 Runtime Exp. Gen. may reference pre_execution_explanations when generating Runtime Explanations that compare actual execution behavior with pre-execution expectations. For example, if a step takes longer than expected, RT-09 may read the pre-execution estimate from pre_execution_explanations and generate an explanation that addresses the deviation. This cross-reference is read-only: RT-09 reads pre_execution_explanations but never writes to them, respecting the one-primary-writer invariant (INV-ST-002).

### 3.5 Persistence

Knowledge Explanations are persisted in the pre_execution_explanations state category, which has Session scope (STATE_FLOW.md Section 3). They exist for the duration of the session and are included in the session archive. They are not checkpointed because they do not change during execution and therefore do not need to be restored on recovery. If a session is recovered from a checkpoint, the pre_execution_explanations remain as they were at the beginning of the session — recovery does not alter them. The Knowledge Engine session scope provides the necessary retention: as long as the Knowledge Engine session is active, the pre_execution_explanations are accessible.

## 4. Runtime Explanations (During Execution)

### 4.1 Owner and Trigger

Runtime Explanations are owned by RT-09 Runtime Exp. Gen., a runtime-layer subsystem operating within the Runtime Kernel's coordination regime (RUNTIME_KERNEL.md). The trigger for Runtime Explanation generation is any architecturally significant runtime event or state change that warrants user-facing explanation. The following event categories trigger Runtime Explanation generation:

**Step execution events:** A pipeline step begins execution (StepDispatched observed), completes (StepCompleted), or fails (FailureDetected with step context). The explanation addresses what the step is designed to accomplish, why it is being executed at this point in the pipeline, and what the result or intermediate output signifies.

**State transition events:** The execution state machine (STATE_MACHINE.md Section 2) transitions to a new state such as RUNNING, PAUSED, CHECKPOINTING, RECOVERING, COMPLETED, or FAILED. The explanation addresses why the transition occurred — which triggering event and evaluation result caused it — and what the transition means for the user's current observation and next expected action.

**Adaptation events:** The Execution Engine modifies execution parameters — precision, batch size, thread count, cache budget — in response to resource pressure (RESOURCE_MODEL.md Section 6). The explanation addresses what parameter changed, from what value to what value, why the change was necessary, and what the user should expect in terms of execution quality or duration.

**Degradation events:** The runtime escalates through resource adaptation levels (Level 1 through Level 3). The explanation addresses the current degradation level, the resource type and pressure level that caused the escalation, and the qualitative impact on result quality. Degradation explanations are essential for managing user expectations.

**Checkpoint events:** A checkpoint is created (CheckpointCreated), loaded (CheckpointLoaded), or consolidated. The explanation addresses the checkpoint location relative to the pipeline step sequence, the trigger that caused the checkpoint, and the checkpoint's role in the recovery architecture.

**Recovery events:** A failure is detected, recovery is initiated (RecoveryStarted), recovery completes (RecoveryCompleted), or recovery fails (RecoveryFailed). The explanation addresses the detected failure, the recovery strategy selected, the checkpoint used for restoration, and the state to which the runtime has returned.

RT-09 triggers its OEDEO cycle upon observing any of these events or state changes. The trigger may arrive via the Event Bus (event-driven) or through the Observe phase of RT-09's own cycle (observation-driven). Event-driven triggers provide lower latency — RT-09 can begin explanation generation as soon as the state change is published. Observation-driven triggers serve as a safety net, ensuring that no state change goes unexplained even if an event is missed (at-most-once delivery, INV-CM-004).

### 4.2 Content

Runtime Explanations address three questions for every trigger: "What is happening?", "Why is it happening?", and "What does it mean for the user?" The content varies by explanation type, but every Runtime Explanation shares a common structure: a header identifying the event or state change, a body providing context and rationale, and a footer indicating what the user can expect or do next.

**Step explanations:** Describe the current step by its position in the pipeline sequence, the operation being performed, the algorithm or transformation being applied, and the significance of any intermediate results that have been produced. Step explanations include progress information: whether the step is on track relative to its expected duration estimate, and whether any adaptation has been applied to the step's execution parameters.

**State transition explanations:** Describe the execution state that has been entered, the prior state, the triggering event or condition that caused the transition, and the runtime's expected next actions. State transition explanations are concise — the state machine is well-defined (STATE_MACHINE.md Section 2), and the user's primary need is orientation, not instruction.

**Adaptation explanations:** Describe the resource type that triggered the adaptation, the pressure level detected, the parameter that was changed, the magnitude of the change, and the expected effect on execution quality and resource consumption. Adaptation explanations include a comparison to the pre-adaptation expectation: "Before adaptation, the step was expected to use 2 GB of memory. After reducing batch size from 64 to 32, memory consumption is now expected to be 1.2 GB."

**Degradation explanations:** Describe the degradation level entered, the resource pressure that caused it, and the qualitative impact on result quality. Degradation explanations follow a defined communication protocol: they acknowledge the degradation, explain its cause, describe its effect, and provide the user with options (pause, cancel, or continue).

**Checkpoint explanations:** Describe the checkpoint identifier assigned by the Checkpoint System, the step at which the checkpoint was taken, the trigger that initiated the checkpoint, and the checkpoint's retention status. Checkpoint explanations serve an orienting function — they help the user understand the recovery safety net.

**Recovery explanations:** Describe the failure that was detected, the recovery strategy selected, the checkpoint being restored, and the post-recovery state. Recovery explanations are the most critical Runtime Explanation type because they directly affect user trust. They must be accurate, complete, timely, and written in clear language that does not obscure the severity of the event.

### 4.3 Lifecycle

Runtime Explanations follow a six-stage lifecycle, governed by RT-09's OEDEO cycle:

**TRIGGERED:** An event or state change that warrants explanation is detected by RT-09. The detection method may be event-driven (receipt of a StepCompleted, ExecutionStarted, ExecutionPaused, ExecutionResumed, CheckpointCreated, CheckpointLoaded, RecoveryStarted, RecoveryCompleted, or FailureDetected event) or observation-driven (state change detected during the Observe phase). The trigger is recorded in RT-09's decision log with the trigger type, the observed state version, and a timestamp.

**GATHERING:** RT-09 reads the relevant state categories from the State Repository. For step explanations, this includes execution_state, execution_metrics, and step_status. For adaptation explanations, this additionally includes capability and memory_allocation. For recovery explanations, this additionally includes recovery_status and checkpoint_list. The gathering phase is subject to the snapshot isolation guarantee (INV-OB-001): RT-09 receives a consistent cross-category state vector.

**GENERATING:** RT-09 evaluates the gathered state against its explanation rules and selects the appropriate template. The template structure is deterministic — given identical gathered state, RT-09 selects the same template and fills it with the same content. Variable content is drawn directly from the state categories. Optional LLM enhancement may polish the generated text, but the LLM operates on a separate, non-blocking cycle and does not affect the availability of the template-based explanation.

**RENDERING:** The Runtime Exp. Renderer observes the new runtime_explanations state and renders the explanation within the Execution workspace view (WORKSPACE_MODEL.md Section 5.4). Rendering is concurrent with execution and must not block the Execution View's update cycle. If the rendering subsystem is under resource pressure, it may defer explanation display until the next rendering cycle.

**ARCHIVING:** RT-09 writes the explanation to the runtime_explanations state category, which has Session + Checkpoint scope (STATE_FLOW.md Section 3). The explanation is persisted for the duration of the session and is included in all subsequent checkpoints. This ensures that recovery does not lose the explanation history: when a checkpoint is restored, the runtime_explanations up to the checkpoint moment are available.

**FAILED (fallback):** If any phase of the lifecycle fails — state unavailable, template selection error, generation timeout, state write failure — RT-09 writes a fallback explanation that records the event or transition that occurred but provides only the minimal context: the event type, the timestamp, and a statement that a detailed explanation could not be generated. The fallback is always available because it requires no state beyond the trigger event itself. The failure is logged in the decision log for post-mortem analysis.

### 4.4 Types of Runtime Explanations

RT-09 distinguishes six explanation types, each with its own template, trigger conditions, and content structure:

**Step Explanation (TYPE_STEP):** Triggered by StepDispatched, StepCompleted, or a step-level FailureDetected. Content covers the step operation, position in pipeline, expected versus actual duration, and intermediate results significance.

**State Transition Explanation (TYPE_STATE_TRANSITION):** Triggered by any change to execution_state. Content covers the new state, prior state, triggering condition, and expected next actions.

**Adaptation Explanation (TYPE_ADAPTATION):** Triggered by an AdaptationEvent or by RT-09 observing a change in execution parameters during its Observe phase. Content covers the adapted parameter, old and new values, resource pressure context, and expected impact.

**Degradation Explanation (TYPE_DEGRADATION):** Triggered by a change in degradation level as recorded in execution_state. Content covers the degradation level, resource pressure cause, and qualitative impact.

**Checkpoint Explanation (TYPE_CHECKPOINT):** Triggered by CheckpointCreated or CheckpointLoaded. Content covers the checkpoint ID, step position, trigger, and retention.

**Recovery Explanation (TYPE_RECOVERY):** Triggered by RecoveryStarted, RecoveryCompleted, or RecoveryFailed. Content covers the failure context, recovery strategy, checkpoint used, and post-recovery state.

Each type has an associated priority level that determines its placement in the rendering queue. Recovery and Degradation explanations have the highest priority. Adaptation and State Transition explanations have medium priority. Step and Checkpoint explanations have standard priority.

## 5. Visualization Narratives

### 5.1 Owner and Trigger

Chart Narratives are owned by RT-10 Chart Narrative Gen., a runtime-layer subsystem operating under the Visualization Manager's coordination. The trigger for Chart Narrative generation is a change to chart_states in the State Repository. RT-10 observes chart_states and generates a narrative for each chart that has been created or updated. The following events and state changes trigger Chart Narrative generation:

**ChartCreated event:** A new chart instance has been created by the Visualization Manager. RT-10 generates an initial narrative that describes the chart type, the data dimension being visualized, and the chart's role in the execution view.

**ChartUpdated event:** An existing chart's data bindings or render parameters have changed. RT-10 generates an incremental narrative that describes what has changed, notable patterns in the new data, and how the user should interpret the update.

**Execution context change:** The execution state or step context has changed in a way that affects chart interpretation. For example, when a new pipeline step begins, the charts may shift from showing raw data to showing model predictions. RT-10 generates a narrative that recontextualizes the charts for the new execution phase.

### 5.2 Content

Chart Narratives address the question: "What does this chart show, what patterns are notable, and how should I interpret it?" The content is designed to be concise, contextual, and conversational. Each narrative includes three elements:

**Chart identification:** The chart type (histogram, scatter plot, line chart, confusion matrix, etc.), the data variable or dimension being displayed, and the chart's relationship to the current pipeline step. This element answers: "What am I looking at?"

**Notable patterns:** Automated detection of salient features in the visualized data — distribution shapes, trends, outliers, clusters, correlations, or significant changes from the previous chart state. This element answers: "What should I notice about this data?"

**Interpretation guidance:** A brief explanation of how the chart relates to the user's goal and the current execution context. For example, if the chartshows training loss decreasing over iterations, the narrative might state that the model is learning effectively. This element answers: "What does this mean for my analysis?"

Chart Narratives are non-blocking. RT-10 generates narratives after the chart update is committed to chart_states (INV-EX-007: chart narratives never change visualization data). The narrative generation runs concurrently with the rendering pipeline and must not delay chart display. If narrative generation takes longer than the rendering budget, the chart is displayed without the narrative, and the narrative is delivered when ready.

### 5.3 Lifecycle

Chart Narratives follow a five-stage lifecycle, analogous to Runtime Explanations but with stricter latency requirements:

**TRIGGERED:** RT-10 detects a chart state change through observation of chart_states or receipt of a ChartCreated or ChartUpdated event. The trigger is time-stamped and correlated with the chart state version.

**GATHERING:** RT-10 reads the relevant chart state from chart_states. For a new chart, this includes the full chart configuration, data bindings, and rendering parameters. For an updated chart, this includes the delta between the previous and current chart states. RT-10 also reads the execution context (execution_state, step_status) to provide contextual interpretation.

**GENERATING:** RT-10 selects a narrative template based on the chart type, the update type (creation or update), and the execution context. The template is filled with data-derived content: the chart title, the variable being displayed, detected patterns, and interpretation guidance. Pattern detection is deterministic — it is based on configurable thresholds for outlier detection, trend significance, and distribution shape classification.

**RENDERING:** UL-04 Chart Narrative Renderer observes the new chart_narratives state and renders the narrative alongside the corresponding chart. The rendering association is by chart ID — each narrative is linked to its chart through a shared chart identifier. The narrative is displayed in a non-intrusive position (below or beside the chart) and may be dismissed by the user.

**ARCHIVING:** RT-10 writes the narrative to the chart_narratives state category, which has Session + Checkpoint scope. Narratives are persisted for the session duration and included in checkpoints so that the explanation archive is complete after recovery.

### 5.4 Timing Constraint

Chart Narratives must never block chart display. This is a hard timing constraint derived from INV-EX-007 and the progressive visualization principle (PROGRESSIVE_VISUALIZATION.md). The chart rendering pipeline operates independently from the narrative generation pipeline:

1. Visualization Manager writes updated chart_states.
2. Visualization Renderer begins rendering the chart immediately (sub-millisecond trigger).
3. RT-10 begins narrative generation concurrently (triggered by the same state change).
4. Chart is displayed as soon as rendering completes (no wait for narrative).
5. Narrative is displayed when generation completes (may lag chart display by one rendering cycle).

If narrative generation exceeds a configurable latency budget (default: one rendering cycle, approximately 100 ms), the narrative is deferred to the next rendering cycle. The chart is never held for the narrative.

## 6. Educational Explanations (Post-Execution)

### 6.1 Owner and Trigger

Educational Explanations are owned by UL-05 Educational Exp. Integrator, a User Layer subsystem that operates during the Reflection workspace phase. The trigger for Educational Explanation compilation is the completion of the execution pipeline. UL-05 receives the PipelineCompleted event and begins the process of integrating all explanation components into a unified learning narrative.

Educational Explanations may also be compiled on demand — if the user requests a session summary during execution (e.g., after pausing), UL-05 compiles a partial narrative from the available explanations. The partial narrative is marked as "incomplete" and is finalized after pipeline completion.

### 6.2 Content

Educational Explanations address the question: "What did we do, why did we do it, what happened, and what does it mean for my learning?" The content integrates all four explanation components into a single, coherent narrative that takes the user from goal definition through strategy selection, execution, and results:

**Session overview:** A summary of the user's goal, the dataset characteristics, and the selected strategy. This section draws from the Knowledge Explanations (pre-execution) and the goal definition from user_session.

**Execution narrative:** A step-by-step account of the execution, with each step's explanation, the runtime state transitions that occurred, the adaptations and degradations that were triggered, and the checkpoints that were created. This section draws from the Runtime Explanations and the step log from execution_metrics.

**Visualization summary:** A gallery of the final state of each living chart, accompanied by the associated Chart Narratives. The user can expand each chart to see its full narrative and replay the chart's evolution through execution. This section draws from chart_states and chart_narratives.

**Comparison and analysis:** A comparison of actual execution behavior with pre-execution expectations, highlighting deviations, adaptations, and their impact on result quality. This section draws from both pre_execution_explanations and runtime_explanations, demonstrating the cross-reference capability of the explanation architecture.

**Learning outcomes:** A reflective summary that draws on all four explanation components to help the user understand what they have learned, what decisions were made, and what alternatives existed. The learning outcomes section is the Educational Explanation's defining contribution — it is the only section that synthesizes across components rather than merely aggregating them.

### 6.3 Lifecycle

Educational Explanations follow a five-stage lifecycle:

**INITIATED:** UL-05 receives the PipelineCompleted event and begins the compilation process. The initiation is logged in the user_action_history state category. If the user requested an on-demand summary during execution, the compilation is initiated at the time of the request and marked as partial.

**COMPILING:** UL-05 reads all explanation categories from the State Repository: pre_execution_explanations, runtime_explanations, chart_narratives, and chart_states. It also reads user_session for the goal definition and workspace_phase for the current workspace context. The compilation phase establishes the timeline of events and maps each explanation to its position in the timeline.

**INTEGRATING:** UL-05 applies its integration rules to produce the unified narrative. Integration rules govern how explanations from different components are sequenced, how cross-references are established, how conflicts or contradictions are resolved, and how the learning outcomes are derived. Integration is deterministic: given identical input explanations and identical user context, UL-05 produces identical Educational Explanations.

**FINALIZED:** The integrated narrative is compiled into a structured session artifact that is stored in the workspace's Explanation Archive (WORKSPACE_MODEL.md Section 4). The artifact includes the full Educational Explanation, cross-references to source explanations, and metadata (compilation timestamp, explanation version, user session identifier).

**PRESENTED:** The Educational Explanation is presented to the user during the Reflection workspace phase (WORKSPACE_MODEL.md Section 5.5). The user may browse the narrative, expand sections, inspect source explanations, and export the session report. The presentation is managed by UL-05 in coordination with the Report Generator (UL-06).

### 6.4 Persistence

Educational Explanations are persisted in the workspace's Explanation Archive (WORKSPACE_MODEL.md Section 4). The archive has Workspace scope — it persists across sessions, survives application restarts, and is included in workspace backups. The Explanation Archive contains the compiled Educational Explanation, the source explanations from all components, and the cross-reference mapping that enables the user to trace any statement in the Educational Explanation back to its source explanation and, ultimately, to the runtime state that produced it.

## 7. Explanation Lifecycle (Cross-Component)

While each explanation component has a component-specific lifecycle, all four components share a common lifecycle abstraction that ensures consistent behavior across the explanation runtime. The common lifecycle consists of six stages plus a failure stage. Not every component passes through every stage, but every component's lifecycle is a subset of this common model.

### 7.1 Common Lifecycle Stages

**TRIGGERED:** An event, state change, or condition that warrants explanation is detected by the owning subsystem. The trigger is recorded in the decision log with the trigger source, the observed state version, and a timestamp. Triggering is the entry point into the explanation lifecycle — no explanation is generated without a trigger.

**GATHERING:** The owning subsystem reads the relevant state categories from the State Repository. The gathering phase is subject to the snapshot isolation guarantee (INV-OB-001): the subsystem receives a consistent cross-category state vector that represents a single logical instant. The set of categories gathered is determined by the explanation type and is declared in the subsystem's specification.

**GENERATING:** The owning subsystem evaluates the gathered state against its explanation rules and templates, selects the appropriate template, and fills it with content from the observed state. Generation is deterministic and template-based. Optional LLM enhancement may polish the generated text, but the LLM operates on a separate cycle and does not affect availability of the template-based explanation. The generation phase produces an explanation record that includes the template identifier, the content fields, the state versions used, and a generation timestamp.

**REVIEWING:** The generated explanation is checked for consistency and appropriateness. Reviewing verifies that the explanation does not contradict other explanations in the same category, that the state versions referenced are consistent with the current runtime state, and that the content is appropriate for the user's current skill level and workspace phase. The reviewing phase is lightweight — it is a structural consistency check, not a semantic review. If the review identifies a consistency issue, the explanation is flagged and may be regenerated with additional context.

**RENDERING:** The explanation is delivered to the User Layer for display. Rendering is performed by the component-specific renderer: KE-07 for Knowledge Explanations, the Runtime Exp. Renderer for Runtime Explanations, UL-04 for Chart Narratives, and UL-05 for Educational Explanations. Rendering is concurrent with runtime activity and must not block execution, state transitions, or visualization updates.

**ARCHIVING:** The explanation is written to the appropriate state category in the State Repository. The persistence scope (Session, Session + Checkpoint, or Workspace) determines how long the explanation is retained and whether it is included in checkpoints. Archived explanations are available for later review, Educational Explanation compilation, and session report generation.

**FAILED:** If any stage of the lifecycle fails — trigger not recognized, state unavailable, template error, generation timeout, review failure, renderer unavailable, state write failure — the owning subsystem produces a fallback explanation. The fallback records the triggering event and the failure context but provides only minimal content. The failure is logged in the decision log with the failing stage, the error type, and the state at the time of failure. The fallback ensures that every runtime event has an associated explanation record, even if that record is minimal (per the quality guarantees in Section 9).

### 7.2 Lifecycle Mapping by Component

| Stage | Knowledge | Runtime | Narrative | Educational |
|-------|-----------|---------|-----------|-------------|
| TRIGGERED | Ranking complete | Event/state change | Chart state change | Pipeline completed |
| GATHERING | Strategies, rules, scores | Execution state, metrics, capability | Chart states, execution context | All explanation categories, session |
| GENERATING | Template-based ± LLM | Template-based ± LLM | Template-based, pattern detection | Integration rules, synthesis |
| REVIEWING | Structural consistency | Structural consistency | Content-version match | Cross-reference coherence |
| RENDERING | KE-07 | Runtime Exp. Renderer | UL-04 | UL-05 (presentation) |
| ARCHIVING | Session scope | Session + Checkpoint | Session + Checkpoint | Workspace scope |
| FAILED | Fallback explanation | Fallback explanation | Minimal narrative | Partial compilation |

### 7.3 Lifecycle State Categories in STATE_FLOW

The common lifecycle maps to the explanation state categories defined in STATE_FLOW.md Section 3:

- pre_execution_explanations: Session scope, one primary writer (KE-06). Contains Knowledge Explanations through their full lifecycle.

- runtime_explanations: Session + Checkpoint scope, one primary writer (RT-09). Contains Runtime Explanations through their full lifecycle. Checkpoint scope ensures explanation history survives recovery.

- chart_narratives: Session + Checkpoint scope, one primary writer (RT-10). Contains Chart Narratives through their full lifecycle.

The Educational Explanation is stored in the workspace Explanation Archive (WORKSPACE_MODEL.md Section 4), which has Workspace scope. It is not stored in a State Repository state category because it is a user-layer artifact that persists across sessions.

## 8. Explanation Synchronization

Explanations describe runtime state. For explanations to be trustworthy, they must describe the state that existed at the time of the triggering event, not a later or earlier state. Explanation synchronization is the set of rules and protocols that ensure every explanation is consistent with the runtime state it describes.

### 8.1 Synchronization Rules

The explanation runtime operates under the following synchronization rules:

**Rule 1: Trigger-to-State Binding.** Every explanation trigger is bound to a specific state version. When RT-09 receives a StepCompleted event, the trigger includes the version of execution_state that reflects the step completion. RT-09 must read that specific version during its GATHERING phase, not the current version (which may have advanced due to subsequent state changes). This binding is maintained through the state version numbers that are included in event payloads.

**Rule 2: Generation-Before-Visualization (Pre-Execution).** Knowledge Explanations are generated before the corresponding strategy recommendations are rendered for user review. This ensures that the user sees explanations alongside the recommendations, not after. The ordering is: Knowledge Engine completes ranking → KE-06 generates explanations → KE-07 renders both strategies and explanations → User reviews and selects.

**Rule 3: Generation-After-Visualization (Runtime).** Runtime Explanations and Chart Narratives are generated after the corresponding state change is committed to the State Repository. This ensures that explanations describe committed state, not transitional state. The ordering is: Execution Engine commits state → RT-09 or RT-10 observes committed state → Explanation is generated → Explanation is rendered. The state write must complete before explanation generation begins.

**Rule 4: Non-Blocking Guarantee.** Explanation generation never blocks execution, state transitions, or visualization updates. RT-09 and RT-10 operate on their own OEDEO cycles, which are independent of the Execution Engine's cycle. The kernel enforces this through the timing guarantees in the OEDEO specification: explanation generation is subject to phase timeouts, and a timeout in the explanation lifecycle never affects the triggering subsystem's execution.

**Rule 5: State Consistency at Trigger Time.** An explanation is consistent with the runtime state at the time of its trigger. If multiple state changes occur between the trigger and the generation (e.g., two steps complete in rapid succession), RT-09 generates separate explanations for each trigger, each bound to the state version at its respective trigger time. RT-09 does not batch explanations across triggers unless the triggers are architecturally related (e.g., a step failure followed by recovery initiation may be explained as a sequence).

**Rule 6: Cross-Source Coherence.** Explanations from different sources (KE-06, RT-09, RT-10) must not contradict each other when describing the same runtime event. Coherence is ensured through the common state repository: all explanation components read from the same state categories, using the same versioning discipline. If a Knowledge Explanation states that a strategy is expected to complete in approximately 60 seconds, and a Runtime Explanation states that the same step took 120 seconds, both explanations are factually correct — they describe the expectation and the observation, respectively. They do not contradict; they provide complementary perspectives on the same event.

### 8.2 Synchronization Protocol

The synchronization protocol defines how each explanation component ensures its output is consistent with runtime state:

**KE-06 (Knowledge Explanations):** Reads ranked_strategies, activated_rules, score_vectors at the version written by the Knowledge Engine's ranking cycle. Does not re-read during generation. Writes pre_execution_explanations with the state versions used as input. The state versions are recorded in the explanation metadata for auditability.

**RT-09 (Runtime Explanations):** Reads execution_state, execution_metrics, and any other required categories at the versions indicated by the triggering event or observed state change. Records the state versions and trigger timestamp in the explanation metadata. Writes runtime_explanations with a version that is consistent with the read state versions.

**RT-10 (Chart Narratives):** Reads chart_states at the version written by the Visualization Manager's latest update. Records the chart state version and execution context version in the narrative metadata. Writes chart_narratives with a version consistent with the read chart version.

**UL-05 (Educational Explanations):** Reads all explanation categories at the session's final state (after pipeline completion). Records the session identifier and the latest version of each explanation category. Writes the Educational Explanation to the workspace archive with a compilation timestamp and version references.

### 8.3 Temporal Ordering

Explanations are ordered by their trigger timestamp, not by their generation timestamp. This ordering is maintained in the decision log and in the explanation state categories. The ordering is important for the Educational Explanation compilation, which must reconstruct the session timeline from the explanation archive. Timeline reconstruction uses the trigger timestamps in explanation metadata to sequence events accurately, regardless of generation order.

## 9. Explanation Quality Guarantees

The explanation runtime provides the following quality guarantees. These guarantees are architectural commitments — they are not aspirational targets. Every guarantee is observable and auditable.

### 9.1 Completeness Guarantees

**Every runtime decision has an associated explanation.** Every decision recorded in the decision log (OEDEO_RUNTIME.md Section 5.2) that has user-facing significance is accompanied by an explanation in the appropriate state category. Decisions that are purely internal (e.g., a scheduling choice between two equally ready steps) may not generate separate explanations but are summarized in the step-level explanation.

**Every state transition has an associated explanation.** Every transition of the execution state machine (STATE_MACHINE.md Section 2) generates a State Transition Explanation from RT-09. The explanation is generated when the transition is observed, not when the transition is completed, ensuring timely delivery.

**Every adaptation has an associated explanation.** Every resource adaptation (RESOURCE_MODEL.md Section 6) generates an Adaptation Explanation or Degradation Explanation from RT-09. The explanation describes the adaptation, its cause, and its expected impact.

**Every failure has an associated explanation.** Every failure detected by any subsystem generates a Recovery Explanation from RT-09 upon recovery initiation. If the failure does not trigger recovery (e.g., a non-critical failure that is handled locally), the detecting subsystem publishes a FailureDetected event that RT-09 observes and explains.

### 9.2 Timing Guarantees

**Explanation generation does not block execution.** The non-blocking guarantee (Synchronization Rule 4) is absolute. No explanation generation activity may delay pipeline execution, state transitions, visualization updates, or any other runtime activity. The kernel monitors explanation generation time and enforces phase timeouts. If a timeout is exceeded, the explanation falls back to the minimal fallback, and the runtime continues without waiting.

**Explanation is accurate with respect to runtime state at time of trigger.** Every explanation references the state version that was observed at the time of its trigger. If the runtime state has advanced between the trigger and the generation, the explanation still describes the trigger-time state. This means an explanation may describe a state version that is no longer current, but it is never incorrect about the state it references.

**Chart narratives are generated after chart display.** Chart narratives may lag chart display by up to one rendering cycle (approximately 100 ms). The chart is never delayed for the narrative. If the narrative is not ready within the latency budget, it is deferred.

### 9.3 Availability Guarantees

**LLM enhancement is optional and does not affect availability.** Template-based explanations are always available. The LLM enhancement path is a separate, non-blocking post-processing step. If the LLM is unavailable, slow, or produces invalid output, the template-based explanation is delivered without enhancement. The LLM enhancement does not affect the generation latency, the explanation content, or the explanation lifecycle.

**Fallback explanations always available.** Every explanation component can produce a fallback explanation that records the triggering event with minimal content. The fallback requires no state beyond the trigger itself and is generated within the phase time bound. This ensures that even under extreme conditions — state corruption, resource exhaustion, subsystem failure — a record of the triggering event exists.

**Explanation persistence is guaranteed by state category scope.** The persistence scope (Session, Session + Checkpoint, Workspace) determines the retention guarantee for each explanation category. Session-scoped explanations survive for the session duration. Checkpoint-scoped explanations survive recovery. Workspace-scoped explanations survive application restarts. No explanation is lost within its defined scope.

### 9.4 Consistency Guarantees

**Explanations from different sources do not contradict.** Cross-source coherence (Synchronization Rule 6) is enforced through the shared state repository and the versioning discipline. If two explanations reference the same state version, they reference the same facts. If they reference different state versions, they describe different points in time and are recorded as separate events.

**Explanation content is deterministic.** Given identical input state and identical rules, every explanation component produces identical explanation content. Non-determinism in explanation content is a correctness defect and is treated as an invariant violation.

## 10. Explanation Adaptation

Under resource pressure, the explanation runtime adapts to preserve its availability guarantees while reducing resource consumption. Explanation adaptation is part of the broader resource adaptation model (RESOURCE_MODEL.md Section 6) and follows the same degradation levels.

### 10.1 Adaptation Levels

**Level 0: Full Explanations (Normal resource conditions).** All explanation components generate full content. LLM enhancement is enabled if configured. All explanation types are generated. No explanation delay beyond the standard generation latency.

**Level 1: Summary Explanations (MONITOR resource pressure).** Explanation components reduce content depth. Knowledge Explanations generate only the summary and detailed levels (technical level is omitted). Runtime Explanations generate concise versions that state what happened and why, but omit the detailed context and expected impact. Chart Narratives generate only the chart identification and notable patterns (interpretation guidance is omitted). LLM enhancement is disabled to reduce computational load.

**Level 2: Single-Sentence Explanations (WARNING resource pressure).** Explanation components generate the minimum viable content. Knowledge Explanations generate a single sentence per strategy stating the recommendation and the primary reason. Runtime Explanations generate a single sentence per trigger stating what happened. Chart Narratives generate a single sentence per chart stating what the chart shows. Template-based generation only — LLM enhancement is disabled. Explanation generation may be delayed by up to one OEDEO cycle (deferral under pressure).

**Level 3: Minimal Fallback Only (CRITICAL resource pressure).** Explanation components generate only the fallback explanation for each trigger. The fallback records the event type and timestamp but provides no substantive content. Explanation generation is deferred to the maximum extent allowed by the lifecycle. Chart Narratives are not generated — only the chart identification is recorded. Educational Explanation compilation is deferred entirely to the reflection phase, when resource pressure has subsided.

### 10.2 Adaptation Triggers and Recovery

Explanation adaptation is triggered by resource pressure events (RESOURCE_MODEL.md Section 5.3) that affect the subsystems involved in explanation generation. The primary resource constraints for explanation generation are CPU (for template processing and LLM enhancement) and RAM (for the explanation state categories).

**CPU pressure:** When CPU utilization crosses the MONITOR threshold, RT-09 and RT-10 reduce to Level 1. When CPU utilization crosses the WARNING threshold, they reduce to Level 2. When CPU utilization crosses the CRITICAL threshold, they reduce to Level 3.

**RAM pressure:** When RAM available memory falls below the WARNING threshold, explanation state categories are reduced to their minimum retention size. Older explanations may be consolidated or summarized. When RAM pressure reaches CRITICAL, only the most recent explanations are retained in memory; older explanations are swapped to checkpoint storage.

**Recovery:** When resource pressure subsides to the next lower level, explanation components escalate by one level per observation cycle. Recovery is gradual to prevent oscillatory behavior. Full explanations are restored only after resource pressure has been at NORMAL for five consecutive observation cycles.

### 10.3 Educational Integration Under Pressure

Educational Explanation compilation is the most resource-intensive explanation activity. Under resource pressure, UL-05 defers full compilation to the reflection phase, when execution is complete and resource pressure has typically subsided. During execution under pressure, UL-05 maintains only a lightweight session index that records which events occurred and which explanation categories contain data. Full integration is performed during reflection.

If resource pressure persists into the reflection phase (unlikely, since execution has completed), UL-05 compiles a summary-level Educational Explanation using only the summary and single-sentence explanations from the other components. The full Educational Explanation is marked as "deferred" and may be recompiled when resource conditions improve.

## 11. Relationship with Runtime Documents

The explanation runtime does not exist in isolation. It is one component of the ALR runtime specification suite and is consistent with every document in that suite. The following relationships define how EXPLANATION_RUNTIME.md interacts with each runtime document.

### 11.1 RUNTIME_KERNEL.md

RUNTIME_KERNEL.md defines the Runtime Kernel's role as the central coordinator of all runtime behavior. The kernel's Explanation Synchronization responsibility (Section 3.9) ensures that explanations are synchronized with the runtime state they describe. The kernel guarantees that RT-09 and RT-10 operate on committed state, that explanation generation never mutates execution state, and that explanations are timestamped to the state version they describe.

The kernel also enforces the non-blocking guarantee: if an explanation generation cycle exceeds its time bound, the kernel triggers the fallback path so that runtime execution is never delayed. The kernel's determinism enforcement (Section 3.10) applies to explanation generation: every explanation must be a deterministic function of observed state and explanation rules.

### 11.2 OEDEO_RUNTIME.md

OEDEO_RUNTIME.md defines the OEDEO cycle that governs all runtime behavior. RT-09 and RT-10 are runtime subsystems and therefore follow the OEDEO cycle for every explanation they generate. The Observe phase corresponds to TRIGGERED and GATHERING in the explanation lifecycle. The Evaluate phase corresponds to GENERATING and REVIEWING. The Decide phase selects the explanation template and content parameters. The Execute phase writes the explanation to the State Repository (ARCHIVING). The Observe Again phase confirms the explanation was written correctly.

The phase time bounds in OEDEO_RUNTIME.md Section 5.4 apply to explanation generation: RT-09's generation must complete within 100 ms (standard runtime subsystem bound). If the bound is exceeded, the OEDEO cycle fails and the fallback explanation path is activated.

### 11.3 STATE_MACHINE.md

STATE_MACHINE.md defines the thirteen states of the Execution Engine state machine. Every state transition generates a State Transition Explanation from RT-09. The explanation is generated when the transition is observed, which corresponds to the entry event of the new state (e.g., ExecutionStarted for RUNNING, ExecutionPaused for PAUSED). State-specific explanations are tailored to the state's semantics: the COMPLETED explanation summarizes the execution, the FAILED explanation describes the failure context, the RECOVERING explanation describes the recovery strategy.

### 11.4 STATE_FLOW.md

STATE_FLOW.md defines the three explanation state categories (pre_execution_explanations, runtime_explanations, chart_narratives) and their ownership, persistence, and interaction patterns. The explanation runtime operates within the boundaries defined by STATE_FLOW.md: each category has one primary writer, state is append-only, versions are monotonic, and state transitions are atomic from the observer's perspective. The explanation runtime does not introduce new state categories or modify the existing ownership matrix.

### 11.5 VISUALIZATION_RUNTIME.md

The Visualization Runtime specification (referenced as the conceptual home of RT-08 and RT-10) defines how living charts are created, updated, and rendered. Chart Narratives (generated by RT-10) are the explanation component that accompanies visualization. The Visualization Runtime and Chart Narrative Runtime operate in a producer-consumer relationship: RT-08 produces chart_states, RT-10 consumes chart_states and produces chart_narratives. The non-blocking guarantee (INV-EX-007) ensures that narrative generation never delays chart rendering.

### 11.6 PIPELINE_RUNTIME.md

The Pipeline Runtime specification (referenced as the conceptual home of RT-01, RT-02, RT-04) defines how pipelines are planned, scheduled, and executed. Runtime Explanations (generated by RT-09) describe pipeline execution events: step dispatching, step completion, adaptations, and checkpoints. RT-09 reads pipeline state from the State Repository (pipeline, step_status) and generates explanations that help the user understand the pipeline's progress and behavior.

### 11.7 RUNTIME_INVARIANTS.md

RUNTIME_INVARIANTS.md provides the two invariants that directly govern explanation behavior: INV-EX-006 (runtime explanations never change execution behavior) and INV-EX-007 (chart narratives never change visualization data). These invariants are enforced by the kernel's write-access control map: RT-09 has write permission only to runtime_explanations, RT-10 has write permission only to chart_narratives. Any write attempt outside these boundaries is rejected.

### 11.8 EVENT_MODEL.md

EVENT_MODEL.md defines the events that trigger explanation generation. RT-09 subscribes to StepCompleted, ExecutionStarted, ExecutionPaused, ExecutionResumed, CheckpointCreated, CheckpointLoaded, RecoveryStarted, RecoveryCompleted, and FailureDetected. RT-10 subscribes to ChartCreated and ChartUpdated. UL-05 subscribes to PipelineCompleted. Each event carries the identifiers needed for RT-09 and RT-10 to read the relevant state from the State Repository during their GATHERING phase.

### 11.9 RESOURCE_MODEL.md

RESOURCE_MODEL.md defines the resource pressure levels and adaptation triggers that govern explanation adaptation (Section 10 of this document). When CPU or RAM pressure crosses defined thresholds, RT-09 and RT-10 reduce their explanation depth according to the adaptation levels. LLM enhancement, being the most resource-intensive explanation activity, is disabled at the earliest pressure level. Educational Explanation compilation, being the most resource-intensive explanation activity overall, is deferred to the reflection phase under pressure.

### 11.10 WORKSPACE_MODEL.md

WORKSPACE_MODEL.md defines the workspace views in which explanations are presented. Knowledge Explanations are rendered in the Strategy Selection view (Section 5.3). Runtime Explanations and Chart Narratives are rendered in the Execution view (Section 5.4). Educational Explanations are presented in the Reflection view (Section 5.5). The Explanation Archive (Section 4) is the workspace structure that stores Educational Explanations and provides access to source explanations from all components.

## 12. Conclusion

The explanation runtime defines how the Autonomous Learning Runtime generates, delivers, synchronizes, and governs the four explanation components — Knowledge Explanations, Runtime Explanations, Chart Narratives, and Educational Explanations — as first-class runtime artifacts. Every explanation is bound to a specific runtime event or state change, generated from observed state through a deterministic template-based process, synchronized with the state version at the time of its trigger, and persisted in the appropriate state category for the duration of its defined scope.

The explanation runtime operates within the boundaries established by the frozen SAS v1.0 architecture and the approved SBRC v1.0 blueprint. It does not introduce new invariants, new state categories, new communication mechanisms, or new lifecycle phases. It leverages the existing OEDEO cycle, the existing State Repository and Event Bus, the existing state ownership model, and the existing resource adaptation model. The explanation runtime is an architectural expression of how the four explanation components defined in REFINEMENT_02_EXPLANATION_SYSTEM.md behave at runtime — it is not an addition to the architecture but a specification of its explanation dimension.

Two immutable invariants govern all explanation behavior: runtime explanations never change execution behavior (INV-EX-006), and chart narratives never change visualization data (INV-EX-007). These invariants establish the fundamental contract of the explanation runtime: explanations observe, they do not mutate; they describe, they do not command.

The explanation runtime guarantees that every runtime decision, every state transition, every adaptation, and every failure has an associated explanation. It guarantees that explanation generation never blocks execution, that explanations are accurate with respect to runtime state at the time of their trigger, and that fallback explanations are always available. Under resource pressure, the explanation runtime adapts through defined levels — from full explanations through summary and single-sentence explanations to minimal fallback — preserving its availability guarantees while reducing resource consumption.

The explanation runtime is fully specified in this document and its companion runtime documents. Every explanation lifecycle stage, every synchronization rule, every adaptation behavior, and every quality guarantee is traceable to a requirement in the SAS v1.0 architecture or the SBRC v1.0 blueprint. There are no undocumented assumptions, no implicit behaviors, and no unspecified failure modes. The explanation runtime is deterministic, observable, auditable, and verifiable — as every runtime component in the Autonomous Learning Runtime must be.

