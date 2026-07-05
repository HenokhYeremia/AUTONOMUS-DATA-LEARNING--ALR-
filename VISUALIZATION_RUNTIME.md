# VISUALIZATION RUNTIME SPECIFICATION
## Living Visualization Model, Lifecycle, Synchronization, and Governance — ALR Runtime v1.0

**Document classification:** Runtime Specification
**Architecture status:** FROZEN — SAS v1.0
**Blueprint status:** APPROVED — SBRC v1.0
**Runtime document series:** VISUALIZATION_RUNTIME.md
**Primary subsystems:** RT-08 Visualization Manager, RT-10 Chart Narrative Generator
**User layer consumers:** UL-03 Visualization Renderer, UL-04 Chart Narrative Renderer
**Related state categories:** `chart_states`, `chart_narratives`, `execution_state`, `execution_metrics`
**Writing style:** Professional Runtime Specification

---

## 1. Purpose

Visualization in the Autonomous Learning Runtime is not a post-hoc reporting facility. It is a first-class runtime concern — a concurrent, continuously active subsystem that transforms execution state into living visual representations and narrative explanations in real time, without ever mutating the state it observes. This document defines the runtime model that governs how visualizations are created, updated, synchronized, and governed throughout the lifecycle of an execution session.

The Visualization Runtime exists because conventional visualization models — where charts are static images generated after computation completes — are architecturally incompatible with the ALR's progressive learning paradigm. In the ALR, the user learns alongside the computation. Every intermediate result, every state transition, every emergent pattern in the data carries educational value that would be lost if visualization were deferred until execution completion. The runtime must therefore own visualization as a continuous, lifecycle-governed activity with the same rigor applied to pipeline execution, memory management, and state persistence.

The Visualization Runtime serves five distinct purposes within the ALR architecture:

**Concurrent Visualization:** The runtime maintains a visualization timeline that runs concurrently with the execution timeline. Charts are created at the moment the data they represent becomes available, not after all computation finishes. This concurrency is not optional — it is an architectural invariant that defines the ALR learning experience.

**State-Consistent Representation:** Every visualization represents a committed, consistent snapshot of execution state at a specific logical time. The runtime guarantees that the chart a user sees corresponds exactly to the execution state that existed at the moment the chart was captured. There is no visual lag that cannot be explained, no chart state that contradicts execution state, and no rendering artifact that could mislead the user about the true state of computation.

**Non-Mutating Observation:** Visualization is a read-only consumer of runtime state. The Visualization Manager never writes to execution state, never influences scheduling decisions, never triggers checkpoint operations, and never alters the trajectory of pipeline execution. This non-mutating guarantee is absolute and is enforced at the kernel level through the State Repository access control mechanism.

**Narrative Integration:** Charts are accompanied by auto-generated narrative explanations that connect visual observation to learning. The narrative subsystem — Chart Narrative Generator (RT-10) — operates as a delegated concern within the visualization lifecycle, producing textual annotations that describe what the chart shows, what changed since the last update, and what the user should notice.

**Resource-Governed Adaptation:** Visualization consumes computational resources — memory for chart data structures, CPU for data transformation, rendering bandwidth for display updates. The Visualization Runtime operates within a defined resource budget and adapts its behavior under pressure through a formal degradation hierarchy. Visualization is never allowed to starve execution of resources.

This document defines the runtime model for visualization. It does not specify rendering technologies, chart libraries, graphical formats, or user interface frameworks. Those belong to the User Layer and are outside the scope of this specification. The Visualization Runtime produces chart state and narrative state in the State Repository; the User Layer consumes these states and transforms them into visible graphics through the Visualization Renderer (UL-03) and Chart Narrative Renderer (UL-04).

---

## 2. Runtime Timeline

The ALR operates two concurrent timelines during an execution session: the execution timeline and the visualization timeline. Understanding their relationship is essential for understanding every synchronization guarantee and consistency invariant defined in this document.

### 2.1 Execution Timeline

The execution timeline is the primary timeline of the ALR runtime. It is defined by the sequential execution of pipeline steps under the governance of the Execution Engine (RT-04) and the Scheduler (RT-02). Each point on the execution timeline corresponds to a specific pipeline step, a specific substep within a step, or a lifecycle event such as checkpoint creation or recovery.

The execution timeline is sequential at the pipeline level: steps execute one after another within a single pipeline. Parallelism may exist within a step — operations such as cross-validation folds or hyperparameter searches may execute concurrently — but the logical step sequence is ordered and deterministic. The execution timeline advances in discrete increments: step start, step completion, checkpoint boundaries, and phase transitions.

Each point on the execution timeline is identified by a logical time composed of: the pipeline step identifier, the substep index (if applicable), the execution state version, and the wall-clock timestamp captured at the moment the state transition was committed to the State Repository. This logical time is the anchor for all synchronization with the visualization timeline.

### 2.2 Visualization Timeline

The visualization timeline is a secondary timeline that runs concurrently with the execution timeline. It is defined by the sequence of visualization events: chart creation, chart data updates, chart narrative generation, and chart archival. Each point on the visualization timeline corresponds to a specific visualization action triggered by an observation of execution state.

The visualization timeline is not strictly synchronized with the execution timeline in real time. The Visualization Manager operates on its own OEDEO cycle, independent of the Execution Engine's cycle. Visualization updates occur when the Visualization Manager observes a change in execution state that warrants a chart update. The frequency of visualization updates is governed by the visualization update policy, not by the execution step rate.

### 2.3 Temporal Relationship

The visualization timeline follows the execution timeline at a bounded lag. Every chart update reflects an execution state that has already been committed to the State Repository. The lag between an execution state change and the corresponding chart update is bounded by three factors:

**Observation delay:** The time between the execution state write and the Visualization Manager's next Observe phase. This delay is at most one visualization OEDEO cycle.

**Transformation delay:** The time required to transform execution data into chart data. This includes format conversion, aggregation, and statistical computation. Transformation delay is bounded by the chart type's defined transformation budget.

**Rendering preparation delay:** The time required to prepare the visualization state for consumption by the User Layer. This includes updating chart metadata, versioning the chart state, and publishing the ChartUpdated event.

The total synchronization lag — from execution state commit to chart state update — is bounded by a configurable maximum, with a default ceiling of one second for standard chart types and two seconds for computationally intensive chart types such as t-SNE embeddings or correlation matrices. If the lag exceeds this bound, the Visualization Manager logs a synchronization anomaly and may adjust its update frequency.

### 2.4 Timeline Synchronization Guarantees

The runtime provides the following guarantees regarding the relationship between the execution timeline and the visualization timeline:

**Guarantee 1 — Causal Ordering:** Every chart update is caused by a prior execution state change. The visualization timeline never precedes the execution timeline. A user never sees a chart state that reflects execution state that has not yet occurred.

**Guarantee 2 — State Correspondence:** Every chart state carries the logical time of the execution state it represents. Given a chart state, the user or an automated tool can determine exactly which execution state version, pipeline step, and wall-clock time the chart reflects.

**Guarantee 3 — Bounded Lag:** The synchronization lag between an execution state change and the corresponding chart update never exceeds the configured maximum. If the lag approaches the maximum, the Visualization Manager prioritizes the delayed update over new chart work.

**Guarantee 4 — No Execution Blocking:** The visualization timeline never blocks the execution timeline. The Visualization Manager's OEDEO cycle runs independently. If the visualization subsystem experiences a delay or failure, the execution timeline continues unaffected. The user may see stale charts during a visualization failure, but execution never pauses for visualization.

**Guarantee 5 — Deterministic Replay:** Given the same execution trace, the visualization timeline is deterministic. If a session is re-executed from the same checkpoint with the same user preferences, the sequence of chart updates, the timing of narrative generation, and the final chart states are identical across runs.

---

## 3. Living Visualization Model

Living charts are the core output of the Visualization Runtime. Unlike static charts that represent a fixed state, living charts are dynamic entities that grow, update, and refine their content as execution progresses. This section defines the lifecycle of a living chart, the progressive population model, update granularity, finalization semantics, and archival behavior.

### 3.1 Chart Lifecycle

Every living chart in the ALR progresses through five lifecycle stages. These stages are governed by the Visualization Manager and are recorded in the `chart_states` state category. Each stage transition is atomic and versioned.

**CREATED:** The chart instance is allocated in the `chart_states` category with a unique chart identifier, a chart type designation, and an initial configuration derived from the execution context. At creation, the chart has no data — it is an empty visual container with defined axes, labels, and rendering parameters. The CREATED stage is instantaneous: a chart transitions to POPULATING immediately upon successful creation.

**POPULATING:** The chart receives its initial data from the first observation of execution state. During POPULATING, the chart transitions from an empty state to a state where the user can perceive meaningful visual content. The duration of POPULATING depends on the chart type and the volume of data available at the moment of creation. A histogram may populate as soon as a single batch of data arrives; a correlation matrix may require multiple profiling steps before a meaningful number of cells are filled.

During POPULATING, the chart data is explicitly marked as partial. The Visual State includes a completeness indicator — a percentage or fraction that communicates to the user how much of the expected data has been received. The rendering of partial data follows the uncertainty visualization principles defined in PROGRESSIVE_VISUALIZATION.md: partial results are visually distinguished from stable results through opacity, dashed lines, or other visual cues that indicate provisional status.

**UPDATING:** Once the chart has received its initial data and entered its steady-state update regime, it transitions to UPDATING. In this stage, the chart receives incremental data updates as execution progresses. Each update adds, modifies, or replaces a subset of the chart's data bindings. The chart does not reset between updates — it accumulates or transitions, maintaining continuity of the visual narrative.

The UPDATING stage is the longest-lived stage for most charts. It spans the duration of execution from the moment the chart is populated until the execution completes or the chart is explicitly finalized. Charts in UPDATING stage are responsive to user interaction: hover, click, zoom, and pan operations are processed by the Visualization Renderer without disrupting the update flow.

**FINALIZED:** When the execution completes — either through normal completion, user cancellation, or failure — all active charts transition to FINALIZED. A finalized chart has received its last data update. No further data will be appended or modified. The chart state at finalization is a complete representation of the execution outcome from the perspective of that chart type.

Finalization is not deletion. A finalized chart remains in the State Repository in its complete, frozen state. The user may inspect finalized charts in the Reflection view, replay their update history, export them as static artifacts, or compare them with alternative execution outcomes. Finalized charts are immutable: their data state does not change, their visual state is preserved at the last viewport configuration, and their narrative state contains the final narrative generated at completion.

**ARCHIVED:** Charts that are no longer needed for active display — because the user has navigated away from the Execution view, because the session has ended, or because the chart count has exceeded the visualization budget — transition to ARCHIVED. An archived chart is preserved in the State Repository with full data and metadata but is not actively rendered by the Visualization Renderer. Archival is reversible: a chart can be restored from ARCHIVED to UPDATING or FINALIZED if the user returns to the Execution view or requests the chart's display.

The lifecycle transitions are governed by the Visualization Manager through its OEDEO cycle. Each transition is recorded as a state update in `chart_states` with the new lifecycle stage, the logical time of the transition, and a reference to the triggering event or observation.

### 3.2 Progressive Population

Progressive population is the mechanism by which a chart fills with data as it becomes available from the execution engine. The model recognizes that not all data is available at chart creation time — some data is produced incrementally during execution, and the chart must reflect this incremental availability without misleading the user.

The Visualization Manager determines the population strategy for each chart type at creation time. The strategy defines how data is expected to arrive, how partial data should be interpreted, and when the chart can be considered fully populated. Three population strategies are defined:

**Batch population:** Data arrives in discrete batches corresponding to pipeline substeps. Each batch adds a complete set of data points for a specific dimension or iteration. The chart fills in batch increments, with each batch transition clearly marked. Batch population is typical for charts such as confusion matrices (one batch per validation fold) or feature importance charts (one batch per algorithm evaluation).

**Streaming population:** Data arrives as a continuous stream of individual data points or small groups. The chart updates incrementally with each arrival, interpolating between received points to maintain visual continuity. Streaming population is typical for loss curves, accuracy curves, and other time-series visualizations where each execution iteration produces a single data point.

**Deferred population:** Data arrival is deferred until a specific computation completes. The chart remains in a pending state — displaying a progress indicator or placeholder visualization — until the full dataset is available. Deferred population is typical for charts such as PCA projections where the entire transformation must be computed before any point can be plotted, or t-SNE embeddings where the full optimization process must converge before the embedding is meaningful.

The population strategy is declared in the chart's lifecycle record and is visible in the `chart_states` category. The Visualization Renderer uses the strategy to determine the appropriate visual treatment for partial data.

### 3.3 Update Granularity

Chart updates occur at the granularity determined by the Visualization Manager based on the chart type, the execution step rate, and the current visualization resource budget. Two granularity levels are defined:

**Per-step updates:** The chart updates once per pipeline step completion. This is the default granularity for most chart types. After each step completes, the Visualization Manager reads the updated execution state and determines which charts require refresh. Per-step updates provide a natural rhythm that aligns with the user's understanding of pipeline progress.

**Per-substep updates:** The chart updates multiple times within a single pipeline step. This granularity is used for computationally intensive steps — such as model training with many iterations or hyperparameter search with many trials — where intermediate results carry significant educational value. Per-substep updates are throttled by the visualization update budget: no more than ten updates per second, regardless of substep frequency.

The Visualization Manager decides update granularity dynamically based on the current execution phase. During normal execution, per-step updates are sufficient. During training phases or optimization processes where the user benefits from observing convergence, the manager may switch to per-substep updates. The switch is recorded in the chart's lifecycle record and is observable through the state inspection mechanism.

### 3.4 Finalization

Finalization occurs when the execution engine transitions to a terminal state — COMPLETED, FAILED, or CANCELLED — as recorded in `execution_state`. Upon detecting the terminal transition, the Visualization Manager performs the following operations for each active chart:

The chart's data state is frozen. No further data updates are accepted. The chart's visual state — viewport, zoom level, selection, and interaction history — is preserved at the moment of finalization. The chart's narrative state receives a final narrative entry that summarizes the chart's complete evolution.

The chart lifecycle stage is set to FINALIZED with a timestamp equal to the execution completion timestamp. The finalized chart state is written to `chart_states` with a version that supersedes all previous versions. The Chart Narrative Generator receives a ChartUpdated event and generates the final narrative.

Finalization does not delete the chart. The chart remains accessible in the Reflection view, the Visualization Gallery, and the session report. The user may replay the chart's update history from creation through finalization, observing how the visualization evolved as execution progressed.

### 3.5 Archival

Archival is the transition from active visualization to preserved state. The Visualization Manager initiates archival under three conditions:

**View transition:** The user navigates from the Execution view to the Reflection view or another workspace phase. All living charts are archived upon view exit. Archived charts are restored when the user returns to the Execution view.

**Budget pressure:** The visualization resource budget is exceeded, and the Visualization Manager selects specific charts for archival to reduce memory consumption. Charts with lower priority — determined by the chart's age, size, and relevance to the current execution phase — are archived first.

**Session end:** The session completes or is terminated. All charts are archived as part of the session preservation sequence. Archived charts are included in the session archive and can be restored in a future session.

Archived charts retain their full data state, visual state, and narrative state. The archival operation sets the lifecycle stage to ARCHIVED and may release rendering resources, but the underlying data remains in the State Repository. Restoration from ARCHIVED to UPDATING or FINALIZED is a metadata operation that does not require re-computation of chart data.

---

## 4. Refresh Lifecycle

The chart refresh cycle is the operational heart of the Visualization Runtime. It defines the sequence of phases through which a chart passes each time it is updated in response to a change in execution state. The refresh cycle is an instantiation of the OEDEO pattern applied specifically to visualization.

### 4.1 TRIGGERED

The refresh cycle begins when the Visualization Manager detects that new data is available from execution. This detection occurs during the Observe phase of the Visualization Manager's OEDEO cycle. The manager reads `execution_state` and `execution_metrics` from the State Repository, compares the current versions against the versions used in the previous refresh cycle, and determines whether a state change has occurred.

Not every state change triggers a refresh. The manager evaluates the significance of the change against the chart's update threshold — a configurable parameter that defines the minimum change magnitude required to justify a refresh. A loss curve that changes by 0.001 may not trigger a refresh; a loss curve that changes by 0.1 will. This threshold prevents excessive updates during periods of minimal change while ensuring responsiveness during periods of significant change.

The TRIGGERED phase produces a refresh request record containing: the chart identifier, the trigger type (new data, state transition, user request), the execution state version that triggered the refresh, and the timestamp. This record is logged in the decision log for auditability.

### 4.2 PREPARING

In the PREPARING phase, the raw execution data is transformed into the data format required by the chart type. This transformation includes: selection of relevant data fields from the execution state, aggregation of raw metrics into chart-ready summaries, computation of derived statistics (means, variances, trend lines, confidence intervals), and normalization of data ranges for consistent visual scaling.

The PREPARING phase is where the Visualization Manager applies its domain knowledge about chart semantics. A histogram requires binning logic. A correlation matrix requires pairwise computation. A loss curve requires time-series alignment. Each chart type has a defined transformation pipeline that is executed during this phase.

The PREPARING phase is bounded by a configurable time budget. If the transformation exceeds the budget, the manager may simplify the transformation — reducing bin count, skipping aggregation, or using cached statistics — to meet the budget. The simplification is logged in the chart's lifecycle record.

### 4.3 RENDERING

The RENDERING phase generates the visual representation data that the User Layer's Visualization Renderer (UL-03) will consume. This phase produces the concrete visual elements — coordinate mappings, color assignments, opacity values, label positions, and annotation coordinates — that define how the chart will appear.

Rendering in the Visualization Runtime is a data-preparation activity, not a pixel-rendering activity. The manager produces a structured visual description that the User Layer's renderer transforms into actual pixels. This separation ensures that the Runtime Layer operates at the semantic level while the User Layer operates at the graphical level.

The RENDERING phase updates the chart's Visual State component: viewport boundaries, data-to-pixel mappings, element positions, and styling parameters. The updated visual state is written to `chart_states` as part of the chart's state record.

### 4.4 NARRATING

The NARRATING phase is delegated to the Chart Narrative Generator (RT-10). After the visual representation is prepared, the Visualization Manager initiates narrative generation by updating `chart_states` and publishing a ChartUpdated event. The Chart Narrative Generator observes this event, reads the updated chart state, and generates a narrative entry that describes what the chart shows, what changed since the last update, and what the user should notice.

Narrative generation occurs concurrently with the visualization refresh cycle. The Visualization Manager does not wait for narrative completion before proceeding to the DISPLAYING phase. The narrative is produced asynchronously and is delivered to the User Layer through `chart_narratives` independently of the chart state update. This non-blocking design ensures that chart updates are never delayed by narrative generation.

The NARRATING phase produces a narrative entry in `chart_narratives` with a reference to the chart identifier, the logical time of the associated execution state, the narrative text, and a narrative type indicator (initial, update, final, or annotation).

### 4.5 DISPLAYING

The DISPLAYING phase signals that the chart state is ready for consumption by the User Layer. The Visualization Manager writes the complete updated chart state to `chart_states` and publishes a ChartUpdated event on the Event Bus. The event carries the chart identifier and update type; the full chart data is in the State Repository.

The Visualization Renderer (UL-03) receives the ChartUpdated event during its Observe phase, reads the updated chart state from the State Repository, and renders the chart to the user's display. The rendering is performed on the User Layer's own schedule and does not block the Visualization Manager's refresh cycle.

### 4.6 COMPLETED

The COMPLETED phase marks the end of the refresh cycle. The Visualization Manager verifies that the chart state was written successfully and that the ChartUpdated event was published. The manager then returns to the Observe phase, waiting for the next execution state change that warrants a refresh.

The COMPLETED phase includes a consistency check: the manager reads the updated `chart_states` and verifies that the data versions, visual state parameters, and lifecycle stage are consistent with the expected post-refresh state. If an inconsistency is detected, the manager logs the anomaly and may initiate a second refresh cycle.

---

## 5. Synchronization

Synchronization between execution state and visualization state is the most critical correctness property of the Visualization Runtime. A visualization that does not accurately reflect the execution state it claims to represent is worse than no visualization — it misleads the user. This section defines the synchronization model, the atomicity guarantees, the non-blocking property, and the bounded lag contract.

### 5.1 Chart Data as Execution Snapshots

Every chart update is derived from a snapshot of execution state at a specific logical time. The snapshot is captured during the Visualization Manager's Observe phase, which reads `execution_state` and `execution_metrics` from the State Repository. The State Repository guarantees snapshot isolation: all state categories read in a single Observe phase reflect a consistent point in the repository's version history.

The chart carries the logical time of the snapshot as metadata: the execution state version, the pipeline step identifier, and the wall-clock timestamp. This metadata is visible in the `chart_states` category and is accessible to the user through the state inspector or chart information panel. Any chart can be traced to the exact execution state that produced it.

### 5.2 Atomic Chart Updates

Chart updates are atomic from the perspective of any observer. When the Visualization Manager writes updated chart state to `chart_states`, the write is performed as a single atomic operation. An observer reading `chart_states` either sees the complete pre-update state or the complete post-update state — never a partial update where only some chart fields have been modified.

Atomicity applies to the entire chart state record: data state, visual state, lifecycle stage, and metadata are updated together. A user or subsystem observing a chart sees a consistent view where all components reflect the same logical time. The State Repository enforces this atomicity per category: the write to `chart_states` for a given chart either succeeds entirely or fails without effect.

### 5.3 Non-Blocking Refresh

Chart refresh is non-blocking with respect to execution. The Visualization Manager operates on its own OEDEO cycle, independent of the Execution Engine's cycle. The manager observes execution state, evaluates whether refresh is needed, decides on the refresh parameters, executes the refresh, and confirms the result — all without sending any command or signal to the Execution Engine.

The non-blocking property means that the execution timeline never waits for the visualization timeline. If the Visualization Manager is in the middle of a refresh cycle when the Execution Engine completes a step and writes new state, the Execution Engine proceeds immediately. The Visualization Manager will observe the new state in its next Observe phase and initiate the next refresh cycle.

This property is enforced by the kernel-level invariant that visualization never mutates runtime state (INV-EX-005 in RUNTIME_INVARIANTS.md). Because the Visualization Manager has no write access to execution-affecting state categories, it cannot block, delay, or influence execution through its visualization activities.

### 5.4 Narrative as Post-Update Activity

Chart narrative generation occurs after chart state update and never blocks the visualization refresh cycle. When the Visualization Manager completes a chart update, it publishes a ChartUpdated event. The Chart Narrative Generator (RT-10) observes this event and begins its own OEDEO cycle to generate the narrative.

The separation between chart update and narrative generation ensures that the user sees the updated chart immediately, even if the narrative is still being generated. The narrative arrives independently and is displayed when ready. This non-blocking relationship is consistent with the architectural principle that narratives describe visualization state without modifying it.

### 5.5 Bounded Synchronization Lag

The maximum delay between an execution state change and the corresponding chart update is bounded by a configurable parameter. The bound is calculated as the sum of the maximum observation delay (one visualization OEDEO cycle), the maximum transformation delay (chart-type specific), and the maximum state write delay (bounded by the State Repository's write latency).

The default synchronization lag bound is one second. If the Visualization Manager detects that a chart update has exceeded the bound, it logs a synchronization anomaly and may escalate the chart's refresh priority. If the bound is exceeded repeatedly, the manager may reduce the update frequency or simplify the chart's transformation pipeline to meet the bound.

---

## 6. Visualization Consistency

Consistency is the property that every visualization component — chart data, chart narrative, chart annotations — agrees with the execution state and with every other visualization component that represents the same logical time. The Visualization Runtime maintains five consistency domains.

### 6.1 Chart-State Consistency

Every chart state in `chart_states` is consistent with the execution state version it references. If a chart claims to represent execution state version 47, every data field in the chart must be derivable from execution state version 47. No chart field may contain data from a different version, and no chart field may contain data that was computed speculatively from a version that did not exist.

The Visualization Manager verifies chart-state consistency at the end of each refresh cycle by comparing the chart's data fields against the referenced execution state. If an inconsistency is detected, the manager discards the chart update and retries the refresh from the TRIGGERED phase.

### 6.2 Cross-Chart Consistency

Multiple charts that represent the same execution state are consistent with each other. Two charts created from the same execution snapshot produce compatible data: the histogram and the scatter matrix both reflect the same data distribution, the loss curve and the accuracy curve both reflect the same training iteration.

Cross-chart consistency does not mean that all charts show the same data — different chart types show different aspects of the same underlying state. Consistency means that the aspects shown by different charts agree with each other. If the histogram shows a mean of 0.5 and the scatter matrix shows a cluster centered at 0.5, the charts are consistent. If they disagree, an inconsistency exists.

The Visualization Manager performs cross-chart consistency checks periodically by comparing summary statistics across related charts. Inconsistencies are logged and may trigger a re-fresh of the affected chart set.

### 6.3 Narrative-Chart Consistency

Every chart narrative is consistent with the chart state it describes. The Chart Narrative Generator reads chart state from `chart_states` and generates narrative text that accurately describes the chart's data, visual appearance, and recent changes. A narrative that describes a correlation of 0.8 must correspond to a chart state where the correlation is 0.8.

The narrative includes a reference to the chart state version that generated it. If the chart state is updated, the narrative is marked as stale until a new narrative is generated. The Visualization Renderer displays stale narratives with a visual indicator — typically a note that the narrative is based on an earlier chart version.

### 6.4 Annotation Consistency

Chart annotations — user notes, educator comments, or system-generated markers — are consistent with the runtime explanations that were active at the time the annotation was created. An annotation created during a specific pipeline step is tagged with that step's explanation context.

The Visualization Manager preserves annotation consistency by associating each annotation with the logical time of its creation. When the chart is replayed or inspected in the Reflection view, annotations are displayed in the context of the runtime explanations that were active at their creation time.

### 6.5 Consistency Verification Cross-Check

The Visualization Manager performs a consistency verification cross-check at the end of every OEDEO cycle. The cross-check reads the chart state, the referenced execution state, and the chart narrative, and verifies that all three agree on the logical time and the data values.

If the cross-check passes, the cycle completes normally. If the cross-check fails, the manager logs the inconsistency with full context: the chart identifier, the expected values, the observed values, and the likely cause. Depending on the severity of the inconsistency, the manager may initiate a corrective refresh cycle or escalate to the Recovery Manager.

---

## 7. Visualization Ownership

The visualization responsibility spans multiple subsystems across two architectural layers. Clear ownership boundaries are essential for maintaining the separation of concerns, the non-mutation invariant, and the accountability for visualization quality.

### 7.1 Visualization Manager (RT-08)

The Visualization Manager owns the complete lifecycle of living charts within the Runtime Layer. Its ownership includes:

**Chart lifecycle governance:** The manager decides when charts are created, populated, updated, finalized, and archived. It maintains the lifecycle stage for every active chart and transitions charts through the lifecycle in response to execution state changes.

**Data transformation:** The manager transforms raw execution data into chart-ready data. It owns the transformation pipeline for each chart type, including aggregation, statistical computation, and format conversion.

**Update scheduling:** The manager decides when each chart is updated, at what granularity (per-step or per-substep), and with what priority. It manages the refresh queue and ensures that high-priority charts are updated before low-priority charts.

**Resource budget management:** The manager allocates the visualization resource budget across active charts. It decides which charts to update, which to defer, and which to archive under resource pressure.

**Consistency verification:** The manager verifies chart-state consistency, cross-chart consistency, and annotation consistency at the end of each refresh cycle.

### 7.2 Chart Narrative Generator (RT-10)

The Chart Narrative Generator owns the generation of narrative explanations for living charts. Its ownership is delegated from the Visualization Manager. Key ownership areas:

**Narrative generation:** The generator produces narrative text that describes what the chart shows, what changed since the last update, and what the user should notice. Narrative generation is triggered by ChartUpdated events and operates asynchronously from the chart refresh cycle.

**Narrative consistency:** The generator ensures that every narrative is consistent with the chart state it describes. It reads chart state from `chart_states` and verifies alignment before generating narrative text.

**Narrative versioning:** The generator maintains version identifiers for narratives, linking each narrative to the chart state version that produced it. This enables the Visualization Renderer to detect stale narratives and request regeneration.

### 7.3 Visualization Renderer (UL-03)

The Visualization Renderer is a User Layer subsystem that consumes chart state and produces visible graphics. Its ownership is confined to the User Layer:

**Visual rendering:** The renderer transforms chart state — coordinate mappings, color assignments, element positions — into pixels on the user's display. The rendering engine is a User Layer concern and is outside the scope of this runtime specification.

**User interaction processing:** The renderer captures user interactions — hover, click, zoom, pan — and publishes UserInteraction events on the Event Bus. These events are observational and do not affect runtime state.

**Display state management:** The renderer manages the display-side chart state: viewport positions, zoom levels, selection highlights, and animation progress. This display state is separate from the runtime chart state in `chart_states`.

### 7.4 Chart Narrative Renderer (UL-04)

The Chart Narrative Renderer is a User Layer subsystem that consumes narrative state and renders it as readable text. Its ownership:

**Narrative display:** The renderer formats narrative text for display, including rendering of inline statistics, references to chart elements, and temporal markers.

**Narrative freshness indication:** The renderer indicates when a narrative is stale — based on the narrative version compared to the chart state version — and may request regeneration.

### 7.5 Execution Engine (RT-04)

The Execution Engine owns the execution data that the Visualization Manager consumes. The engine writes `execution_state` and `execution_metrics` to the State Repository. The Visualization Manager reads these state categories but never writes to them. This read-only relationship is absolute and is enforced by the State Repository access control.

### 7.6 Ownership Summary

| Subsystem | Owns | Writes | Reads |
|-----------|------|--------|-------|
| Visualization Manager (RT-08) | Chart lifecycle, data transformation, update scheduling | `chart_states` | `execution_state`, `execution_metrics` |
| Chart Narrative Gen. (RT-10) | Narrative generation, narrative consistency | `chart_narratives` | `chart_states` |
| Visualization Renderer (UL-03) | Visual rendering, user interaction | UserInteraction events | `chart_states`, `chart_narratives` |
| Chart Narrative Renderer (UL-04) | Narrative display | (reads only) | `chart_narratives` |
| Execution Engine (RT-04) | Execution data | `execution_state`, `execution_metrics` | (various) |

---

## 8. Visualization Adaptation

The Visualization Runtime adapts its behavior under resource pressure to ensure that visualization never compromises execution integrity. Adaptation follows a formal degradation hierarchy with defined levels, each activated by specific resource pressure conditions. Adaptation is governed by the Visualization Manager in coordination with the Resource Observer and the Memory Manager.

### 8.1 Resource Pressure Detection

Resource pressure is detected by the Resource Observer (RT-03) and communicated through the Event Bus via ResourcePressure events. The Visualization Manager subscribes to ResourcePressure events for memory, CPU, and rendering bandwidth. When a pressure event is received, the manager evaluates the pressure level against the visualization adaptation policy.

Three resource dimensions govern visualization adaptation:

**Memory pressure:** Chart data structures consume memory. Under memory pressure, the manager reduces the memory footprint of active charts by: reducing data resolution, trimming historical data, releasing cached transformation results, and archiving low-priority charts.

**CPU pressure:** Data transformation and state update operations consume CPU cycles. Under CPU pressure, the manager reduces update frequency, simplifies transformation pipelines, and defers non-essential chart updates.

**Rendering bandwidth pressure:** The Visualization Renderer communicates rendering capacity through the Event Bus. If the renderer reports that it cannot keep pace with the update rate, the manager reduces the update frequency and prioritizes essential charts over decorative or supplementary charts.

### 8.2 Adaptation Hierarchy

The Visualization Runtime defines five adaptation levels. Each level is a more severe reduction in visualization quality or quantity. Levels are applied in order: the runtime proceeds through the hierarchy as pressure increases and regresses through the hierarchy as pressure subsides.

**Level 1 — Chart Resolution Reduction:** The manager reduces the data resolution of all active charts. Bin counts are halved, point densities are reduced, and aggregation windows are widened. Visual fidelity decreases, but all charts remain active and updating. Resolution reduction is the least disruptive adaptation.

**Level 2 — Update Frequency Reduction:** The manager reduces the maximum update frequency for all charts. Per-substep updates are downgraded to per-step updates. Charts that previously updated ten times per second now update once per second. The user observes fewer intermediate updates, but each update remains complete and consistent.

**Level 3 — Narrative Simplification:** The manager requests simplified narratives from the Chart Narrative Generator. Full narratives with detailed explanations are replaced with summary narratives that describe only the most significant changes. The reduction in narrative depth preserves chart functionality while reducing the computational cost of narrative generation.

**Level 4 — Chart Count Reduction:** The manager selects a subset of active charts for continued updates and archives the remaining charts. The selection is based on chart priority: charts directly related to the current execution phase are retained; charts providing supplementary or historical context are archived. Archived charts can be restored when pressure subsides.

**Level 5 — Visualization Suspension:** The manager suspends all visualization activity. Chart updates are stopped, narrative generation is halted, and the Visualization Manager enters a minimal observation mode where it monitors execution state but performs no visualization work. Suspension is the most severe adaptation and is only activated under critical resource pressure. When pressure subsides, the manager restores charts to their pre-suspension state and resumes normal operation.

### 8.3 Adaptation Governance

Each adaptation decision is deterministic and is recorded in the decision log. The Visualization Manager evaluates resource pressure against predefined thresholds and selects the appropriate adaptation level. The current adaptation level is written to `chart_states` as a global visualization parameter.

Adaptation is reversible. When resource pressure subsides to a lower level, the manager regresses through the adaptation hierarchy in reverse order: suspension ends, charts are restored, narrative depth increases, update frequency increases, and resolution normalizes. Regression is gradual to avoid oscillation — the manager applies hysteresis by requiring a resource improvement of at least two threshold steps before regressing.

### 8.4 Adaptation Under Critical Pressure

At critical resource pressure — defined as memory usage exceeding 95 percent of budget or CPU utilization sustained above 90 percent for more than ten seconds — the Visualization Manager immediately suspends all non-essential visualization activity. Essential charts — defined as charts directly referenced by the current runtime explanation or by an active user interaction — are maintained at minimum resolution and minimum update frequency.

If critical pressure persists, the manager transitions to full visualization suspension and awaits recovery of resource availability. During suspension, the Visualization Manager continues to observe execution state and record chart state versions, but does not perform data transformation, rendering preparation, or narrative generation. The suspension is logged with full context: the resource type, the pressure level, the charts affected, and the timestamp.

---

## 9. User Interaction at Runtime

User interaction with living charts is a purely observational activity that must not affect runtime state, execution trajectory, or system behavior. This section defines the interaction model, the guarantees provided to the user, and the boundaries that protect runtime integrity.

### 9.1 Interaction Types

The Visualization Runtime recognizes six distinct user interaction types. Each type is processed by the Visualization Renderer (UL-03) and, where appropriate, communicated to the Visualization Manager through UserInteraction events.

**Hover:** The user positions the cursor over a chart element without clicking. The renderer displays a tooltip showing the element's exact values, coordinates, or metadata. Hover interactions are processed entirely within the User Layer and do not generate events on the Event Bus.

**Click:** The user clicks on a chart element. The renderer selects the element, highlights it, and may display additional detail in a side panel or overlay. Click interactions generate UserInteraction events with the chart identifier, the selected element identifier, and the click coordinates.

**Zoom:** The user zooms into or out of a chart region. The renderer adjusts the viewport boundaries and re-scales the visual elements. Zoom interactions are processed within the User Layer but generate UserInteraction events so that the Visualization Manager can record the viewport state for consistency across sessions.

**Pan:** The user navigates through the chart's data space by dragging. The renderer shifts the viewport and repositions visual elements. Pan interactions generate UserInteraction events for viewport state recording.

**Pause:** The user freezes the chart's live updates by pressing a pause control. The renderer sends a pause request to the Visualization Manager, which halts chart updates for the specified chart. The chart enters a paused visualization state: the chart continues to observe execution state but does not apply updates until the user resumes.

**Explain:** The user requests a deeper narrative for the current chart state by pressing an explain control. The renderer sends an ExplanationRequested event to the Event Bus. The Chart Narrative Generator receives this event and generates a detailed narrative for the specified chart and state.

### 9.2 Purely Visual Nature

All user interactions with charts are purely visual. They affect only the display state — the viewport, the selection highlights, the zoom level, the tooltip visibility. They do not modify chart data, execution data, runtime state, or workspace state.

The purely visual nature of interactions is enforced by the separation between the User Layer and the Runtime Layer. The Visualization Renderer operates in the User Layer and has no write access to runtime state categories. User interactions that require runtime coordination — such as pause or explain — are communicated through events on the Event Bus, which are validated and processed by the Visualization Manager within its OEDEO cycle.

### 9.3 Interaction Events Observed by Visualization Manager

The Visualization Manager subscribes to UserInteraction events published by the Visualization Renderer. When a UserInteraction event is received, the manager evaluates whether the interaction has implications for chart lifecycle or visualization governance.

For pause interactions, the manager records the pause state in the chart's lifecycle record and suspends updates until the user resumes. For explain interactions, the manager notes that a detailed narrative has been requested and may adjust the next narrative generation cycle accordingly. For zoom and pan interactions, the manager records the viewport state for consistency across session boundaries.

The manager does not alter execution state, scheduling decisions, or resource allocation in response to user interactions. All interaction responses are confined to the visualization domain.

### 9.4 Explanation Requests from Interaction

When a user requests an explanation through the explain interaction, the Visualization Renderer publishes an ExplanationRequested event. This event is observed by the Chart Narrative Generator, not by any runtime subsystem. The generator produces a detailed narrative for the specified chart at the current state and writes the narrative to `chart_narratives`.

The explanation request generates an explanation, not a runtime command. It does not affect execution, does not trigger a checkpoint, does not modify state, and does not influence any ongoing computation. The explanation is a purely informational output that enriches the user's understanding without altering the system's behavior.

### 9.5 Interaction Non-Interference

The visualization interaction model guarantees that no user interaction with a chart can affect execution. This guarantee is enforced at three levels:

**Architectural separation:** The Visualization Renderer (User Layer) and the Execution Engine (Runtime Layer) belong to different architectural layers with no direct communication path. All interactions are mediated through events that carry no execution-affecting payload.

**Kernel-level enforcement:** The State Repository access control prevents the Visualization Renderer from writing to any runtime state category. Even if a renderer attempted to write to an execution state category, the write would be rejected.

**Subsystem-level discipline:** The Visualization Manager processes interaction events within its evaluation phase but never produces execution-affecting decisions. Its decisions are confined to chart lifecycle operations — create, update, finalize, archive — which operate only on `chart_states` and `chart_narratives`.

---

## 10. Visualization Quality Guarantees

The Visualization Runtime provides five quality guarantees that define the boundaries of correct visualization behavior. These guarantees are architectural commitments and are enforceable through observation and audit.

### 10.1 Visualization Never Blocks Execution

The Visualization Manager operates on its own OEDEO cycle, independent of the Execution Engine. No visualization activity — chart update, narrative generation, data transformation, or user interaction processing — can delay or block execution. This guarantee is absolute: even if the Visualization Manager experiences a catastrophic failure, the execution timeline continues unaffected.

The guarantee is enforced by the kernel's non-blocking communication model. The Visualization Manager communicates through the State Repository (read-only for execution state) and the Event Bus (publishing visualization events). Neither mechanism allows the Visualization Manager to block or delay execution state writes or execution-related event processing.

### 10.2 Visualization Never Mutates Runtime State

The Visualization Manager has read-only access to all runtime state categories except `chart_states` and `chart_narratives`, which it owns. It never writes to `execution_state`, `execution_metrics`, `step_status`, `pipeline`, `memory_allocation`, or any other category that affects execution behavior.

This guarantee is enforced at the kernel level by the State Repository write-access control map. The map is initialized at system startup and authorizes the Visualization Manager to write only to its owned categories. Any write attempt to a non-owned category is rejected and logged as an invariant violation.

### 10.3 Visualization Updates Are Consistent with Execution State

Every chart update reflects a committed, consistent execution state. The chart carries the logical time of the execution state it represents, and the chart data is derived deterministically from that state. A user inspecting a chart can always determine which execution state version the chart represents and verify that the chart data matches the execution data.

Consistency is verified at the end of every refresh cycle through the cross-check mechanism defined in Section 6.5. If an inconsistency is detected, it is logged and corrected before the chart state is made visible to the user.

### 10.4 Visualization Refresh Has Bounded Latency

The maximum time from execution state change to corresponding chart state update is bounded by the configurable synchronization lag parameter. The default bound is one second for standard chart types. The Visualization Manager monitors refresh latency and escalates corrective action if the bound is persistently exceeded.

Bounded latency applies to the chart state update, not to the user-visible rendering. The Visualization Renderer may introduce additional latency in transforming chart state to pixels, but that latency is a User Layer concern and is outside the scope of this runtime specification.

### 10.5 User Interaction Is Purely Observational

All user interactions with living charts are purely observational. No interaction can modify execution state, alter the execution trajectory, trigger execution-affecting events, or influence the system's autonomous decision-making. Interactions are confined to the visualization domain: viewport adjustments, selection highlights, tooltip displays, and explanation requests.

This guarantee is the user-facing expression of the architectural separation between the User Layer and the Runtime Layer. It ensures that the user can explore intermediate results freely, without concern that their exploration might inadvertently affect the computation they are observing.

---

## 11. Relationship with Runtime Documents

The Visualization Runtime specification is one document in the ALR runtime specification suite. It defines the visualization-specific aspects of runtime behavior and relies on the foundation established by the other runtime documents. This section defines the relationship between VISUALIZATION_RUNTIME.md and each of the other documents in the suite.

### 11.1 RUNTIME_KERNEL.md

RUNTIME_KERNEL.md defines the central coordination role of the Runtime Kernel. The kernel provides the infrastructure — State Repository access control, Event Bus routing, OEDEO cycle coordination — that the Visualization Manager depends on for all its operations. Specifically, the kernel's visualization synchronization responsibility (Section 3.8) ensures that the Visualization Manager reads state only when no mutations are in progress, providing the snapshot isolation that chart consistency depends on.

The kernel's guarantee that visualization never mutates runtime state (Section 4.7) is the foundational invariant upon which the entire Visualization Runtime is built. Every chart update, every narrative generation, and every user interaction processing occurs within the boundary established by this kernel guarantee.

### 11.2 OEDEO_RUNTIME.md

OEDEO_RUNTIME.md defines the universal action pattern for all runtime subsystems. The Visualization Manager's operations — chart creation, refresh, finalization, archival — are all instances of the OEDEO cycle. The specific mapping of OEDEO phases to visualization activities is documented in Section 4 of this specification (Refresh Lifecycle).

The OEDEO quality guarantees — determinism, observability, bounded execution time — apply to all visualization operations. Every chart update is deterministic given the same execution state and the same rules. Every chart lifecycle transition is observable through the decision log. Every refresh phase has a bounded execution time.

### 11.3 STATE_MACHINE.md

STATE_MACHINE.md defines the formal state machine of the Execution Engine. The Visualization Manager reads the Execution Engine's state from `execution_state` and uses the state machine state — RUNNING, PAUSED, COMPLETED, FAILED — to determine chart lifecycle transitions. Chart creation is triggered by the transition to RUNNING. Chart finalization is triggered by transitions to COMPLETED, FAILED, or CANCELLED. Chart archival may be triggered by transitions to PAUSED or by view transitions.

### 11.4 STATE_FLOW.md

STATE_FLOW.md defines the complete state architecture of the ALR, including the `chart_states` and `chart_narratives` categories that the Visualization Manager and Chart Narrative Generator own. The state ownership matrix in STATE_FLOW.md (Section 8) establishes the read-write permissions that govern all visualization state access. The state mutation rules — atomicity, monotonic versioning, write-then-read prohibition — apply to all chart state writes.

### 11.5 EVENT_MODEL.md

EVENT_MODEL.md defines the visualization events — ChartCreated, ChartUpdated, UserInteraction — that drive the visualization lifecycle. Event publication and subscription patterns defined in EVENT_MODEL.md govern how the Visualization Manager communicates with the Chart Narrative Generator and the Visualization Renderer. The event frequency budget (Section 6.4) constrains how often ChartUpdated events may be published.

### 11.6 EXPLANATION_RUNTIME.md

EXPLANATION_RUNTIME.md defines the runtime explanation generation model. Chart narratives are a specialized form of runtime explanation — they describe chart state rather than execution state. The Chart Narrative Generator (RT-10) follows the same explanation generation patterns as the Runtime Experience Generator (RT-09), but operates on chart data rather than execution data. The relationship between runtime explanations and chart narratives is coordinated by the Runtime Kernel through explanation synchronization (RUNTIME_KERNEL.md Section 3.9).

### 11.7 RESOURCE_MODEL.md

RESOURCE_MODEL.md defines resource observation, budgeting, and adaptation across the runtime. The Visualization Manager relies on the resource pressure detection mechanisms defined in RESOURCE_MODEL.md to trigger visualization adaptation. The adaptation hierarchy defined in Section 8 of this document is consistent with the resource adaptation model defined in RESOURCE_MODEL.md: resource pressure events trigger deterministic adaptation responses that preserve system integrity.

### 11.8 MEMORY_MODEL.md

MEMORY_MODEL.md defines memory budgeting, allocation, and pressure response. Chart data structures consume memory from the visualization memory domain. The Memory Manager's memory pressure detection informs the Visualization Manager's adaptation decisions. Under memory pressure, the Visualization Manager reduces chart resolution, trims historical data, and archives low-priority charts as defined in Section 8.

### 11.9 RUNTIME_INVARIANTS.md

RUNTIME_INVARIANTS.md defines the immutable rules of correct runtime behavior. Two invariants are directly relevant to the Visualization Runtime:

**INV-EX-005 (Visualization Manager Never Mutates Runtime State):** This invariant establishes the read-only relationship between visualization and execution. It is the foundational constraint that ensures visualization is an observational activity, not an intervention.

**INV-EX-007 (Chart Narratives Never Change Visualization Data):** This invariant establishes the one-way relationship between chart state and chart narrative. Narratives describe charts; they do not modify them.

Both invariants are enforced at the kernel level and are verified during normal operation and during invariant audits.

### 11.10 WORKSPACE_MODEL.md

WORKSPACE_MODEL.md defines the user workspace, views, and session model. The Execution view (Section 5.4) is the primary display context for living charts. The Reflection view (Section 5.5) displays finalized charts with replay capability. The session model (Section 6) defines how chart state is preserved across sessions and how chart archival interacts with session boundaries.

### 11.11 PROGRESSIVE_VISUALIZATION.md

PROGRESSIVE_VISUALIZATION.md defines the philosophical and conceptual foundation of progressive visualization in the ALR. It describes the living chart catalog, rendering principles, and narrative philosophy. This document — VISUALIZATION_RUNTIME.md — is the runtime specification that operationalizes those principles: it defines how the runtime creates, updates, synchronizes, and governs the living charts that PROGRESSIVE_VISUALIZATION.md envisions. The two documents together form a complete specification: the conceptual foundation and the runtime contract.

---

## Appendix A: State Categories Summary

| Category | Primary Writer | Key Fields | Persistence |
|----------|---------------|------------|-------------|
| `chart_states` | Visualization Manager | chart_id, chart_type, lifecycle_stage, data_state, visual_state, narrative_state, logical_time | Session + Checkpoint |
| `chart_narratives` | Chart Narrative Gen. | chart_id, narrative_text, narrative_type, chart_state_version, logical_time | Session + Checkpoint |

## Appendix B: Event Summary

| Event | Publisher | Subscribers | Trigger |
|-------|-----------|-------------|---------|
| ChartCreated | Visualization Manager | Chart Narrative Gen., Vis. Renderer | New chart instance allocated |
| ChartUpdated | Visualization Manager | Chart Narrative Gen., Vis. Renderer | Chart data changed |
| UserInteraction | Visualization Renderer | Visualization Manager | User hover, click, zoom, pan |

## Appendix C: Refresh Lifecycle Phase Summary

| Phase | Activity | Output | Duration Bound |
|-------|----------|--------|----------------|
| TRIGGERED | Detect state change, evaluate significance | Refresh request record | 10 ms |
| PREPARING | Transform execution data to chart data | Transformed data buffer | 100 ms |
| RENDERING | Generate visual representation data | Updated visual state | 100 ms |
| NARRATING | Generate narrative (delegated to RT-10) | Narrative entry | 200 ms (async) |
| DISPLAYING | Write chart state, publish event | Updated `chart_states`, ChartUpdated event | 20 ms |
| COMPLETED | Verify consistency, log completion | Consistency verification record | 20 ms |

## Appendix D: Adaptation Level Summary

| Level | Action | Trigger Condition |
|-------|--------|------------------|
| 1 — Resolution Reduction | Halve data resolution, widen aggregation | Memory > 70% budget or CPU > 70% |
| 2 — Frequency Reduction | Reduce to per-step updates, throttle rate | Memory > 80% or CPU > 80% |
| 3 — Narrative Simplification | Request summary narratives only | Memory > 85% or CPU > 85% |
| 4 — Chart Count Reduction | Archive non-essential charts | Memory > 90% or CPU > 90% |
| 5 — Suspension | Suspend all visualization activity | Memory > 95% or CPU > 95% sustained 10 s |

---

**Document version:** 1.0
**Document status:** APPROVED
**Architecture baseline:** SAS v1.0
**Blueprint baseline:** SBRC v1.0
**Review cycle:** Aligned with runtime document review cycle
