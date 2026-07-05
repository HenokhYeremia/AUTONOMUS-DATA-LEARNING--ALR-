# MODULE: Visualization Manager

## MODULE OVERVIEW
### Purpose
Create and manage living visualizations that transform pipeline execution data into chart states, enabling users to observe pipeline progress, results, and anomalies in real time without handling raw execution data.
### Scope
Owns the lifecycle of all runtime chart instances from creation through population, updating, finalization, and archival. Transforms execution data (step outputs, metrics, checkpoints) into structured chart state payloads. Does not render visualizations in any graphical or web framework — rendering is delegated to the User Layer.
### Responsibilities
1. Instantiate chart instances in response to pipeline lifecycle events and user configuration.
2. Manage chart lifecycle through CREATED → POPULATING → UPDATING → FINALIZED → ARCHIVED.
3. Transform raw execution data (metrics, step outputs, checkpoint snapshots) into chart state suitable for rendering.
4. Maintain chart_states as a versioned, checkpointable collection that survives session pauses and process restarts.
5. Propagate data updates into active (POPULATING / UPDATING) charts incrementally.
6. Finalize charts when their source data is complete or the pipeline terminates.
7. Archive finalized charts according to configurable retention policies.
8. Emit chart lifecycle events (ChartCreated, ChartUpdated, ChartFinalized, ChartArchived) for observability and downstream coordination.
### Non-Responsibilities
1. Render or display visualizations in any user interface, browser, or graphical context.
2. Execute pipeline computation or transform pipeline input data.
3. Store or manage raw execution data beyond what is needed for chart state transformation.
4. Make decisions about pipeline pause, resume, or recovery.
5. Generate natural-language chart narratives (delegated to Chart Narrative Gen).

---

## MODULE BOUNDARIES
### Inputs
- Pipeline execution events (step_started, step_completed, metrics_emitted)
- CheckpointLoaded event from Checkpoint Manager (for chart state restoration)
- User chart configuration (chart_type, metrics_of_interest, layout_hints, refresh_policy)
- Session metadata (session_id, pipeline_id, execution_offset)
- Chart Narrative Gen enriched annotations (optional, consumed as annotations on chart state)
### Outputs
- ChartCreated event { chart_id, chart_type, session_id, config_snapshot, timestamp }
- ChartUpdated event { chart_id, update_type, data_delta, version, timestamp }
- ChartFinalized event { chart_id, final_state_digest, metrics_summary, timestamp }
- ChartArchived event { chart_id, retention_reason, archive_path, timestamp }
- Chart state records written to session and checkpoint storage
### Dependencies
- Execution Engine — provides step lifecycle events and output data
- Checkpoint Manager — provides CheckpointLoaded for chart state restoration
- Chart Narrative Gen — provides enriched annotations (optional, enhancement only)
- Time Service — supplies timestamps for chart state versioning
### Dependents
- User Layer / Renderer — reads chart_states to display visualizations
- Observability pipeline — consumes all chart lifecycle events
- Export / Reporting module — reads FINALIZED chart states for report generation

---

## MODULE STATE
### Owned State
- chart_states (session + checkpoint) — a collection of chart instances; each instance contains chart_id, chart_type, lifecycle_state, version, data_payload (transformed), config_snapshot, created_at, updated_at, finalized_at, archive_ref
### Observed State
- Execution Engine step state and output events
- Checkpoint Manager checkpoint lifecycle (for chart state snapshots)
- Session metadata changes (pipeline_id, execution_offset)
### Transient State
- In-progress data delta buffer (incoming execution data not yet applied to chart state)
- Aggregation window state for streaming metrics (e.g., rolling average buffer)
- Debounce timer for high-frequency update coalescing
### Persistent State
- chart_states collection is persisted at each checkpoint boundary (checkpoint-consistent) and survives process restart
- FINALIZED chart metadata is retained per retention policy
- ARTIFACT: archived chart payloads are stored in the configured archive backend
### State Guarantees
- chart_states is versioned: every successful data update increments the version counter.
- Each chart_id is unique within a session; chart_ids are never reused.
- A chart in FINALIZED or ARCHIVED state SHALL NOT accept data updates.
- chart_states consistency is aligned with pipeline checkpoint consistency — a checkpointed chart_states is a point-in-time snapshot of all active charts.

---

## MODULE EVENTS
### Produced Events
- ChartCreated { chart_id, chart_type, session_id, config_snapshot, timestamp }
- ChartUpdated { chart_id, chart_type, version, data_delta, update_type (incremental|full), timestamp }
- ChartFinalized { chart_id, chart_type, final_state_digest, metric_count, timestamp }
- ChartArchived { chart_id, retention_reason, archive_path, timestamp }
- ChartLifecycleError { chart_id, phase, error_code, message }
### Consumed Events
- StepStarted { step_id, node_id, timestamp } (triggers chart creation for step-level charts)
- StepCompleted { step_id, node_id, output, metrics, timestamp } (triggers chart data update)
- MetricsEmitted { step_id, metric_name, value, tags, timestamp } (triggers metric chart update)
- CheckpointLoaded { checkpoint_id, timestamp, restored_node_ids } (triggers chart state restoration)
- Paused / Resumed (from Execution Engine) (triggers chart lifecycle state hints)
### Event Guarantees
- ChartCreated is emitted before any data is written to the chart.
- ChartUpdated is emitted at-most-once per unique (chart_id, version) tuple — duplicate updates are idempotent.
- ChartFinalized is the last mutation event for a chart; after it, only ChartArchived may follow.
- All events include a monotonic sequence number within the session for ordering.

---

## MODULE CONTRACTS
### Runtime Contracts
- C1: The module SHALL create a chart instance within 100 ms of receiving a chart configuration or a triggering StepStarted event.
- C2: The module SHALL apply incoming data updates within 500 ms for incremental updates and within 2 s for full data refreshes.
- C3: The module SHALL NOT accept updates for a chart in FINALIZED or ARCHIVED state; such updates SHALL be silently dropped.
- C4: The module SHALL finalize all active charts when the pipeline enters a terminal state (completed, aborted, or failed).
### Quality Contracts
- Q1: Chart data update latency (event received → chart state updated) SHALL be p99 < 1 s for incremental updates.
- Q2: Chart state read (for renderer polling) SHALL return within 50 ms for any single chart.
- Q3: chart_states checkpoint write SHALL complete within 5 s for up to 100 active charts.
### Failure Contracts
- F1: If execution data is malformed, the module SHALL discard the update and emit ChartLifecycleError with error_code DATA_MALFORMED; the chart SHALL remain in its previous valid state.
- F2: If the module's internal buffer exceeds memory limits, the module SHALL apply back-pressure by pausing data consumption; updates are replayed once pressure is relieved.
### Interaction Contracts
- I1: The module SHALL delegate chart rendering to the User Layer; it SHALL NOT attempt to draw, rasterize, or compile chart payloads into graphical output.
- I2: The module SHALL provide chart state in a renderer-agnostic format (structured JSON with type hints).

---

## MODULE LIFECYCLE
### Initialization
1. Load chart_states collection from the most recent session checkpoint (if resuming).
2. Validate active chart configurations against the available chart type registry.
3. Re-establish event handlers with Execution Engine and Checkpoint Manager.
4. Initialize transient buffers (data delta buffer, aggregation windows).
5. Emit ModuleReady with active chart count summary.
### Active
- Listen for pipeline execution events and create/update charts accordingly.
- Manage chart lifecycle transitions (CREATED → POPULATING → UPDATING → FINALIZED).
- Write chart_states checkpoints in coordination with Checkpoint Manager.
- Serve chart state queries to the User Layer / Renderer.
- Enforce memory limits on data delta buffer and aggregation windows.
### Paused
- Pause data consumption from Execution Engine; buffer incoming events (up to 10 000 entries).
- Continue serving chart state reads for already-updated charts.
- Do not finalize or archive charts until resumed.
### Recovery
- On CheckpointLoaded, restore chart_states to the checkpoint-consistent version.
- Replay any buffered execution events that occurred between the checkpoint and the failure (if available).
- Transition any chart that was in POPULATING at checkpoint time back to CREATED (data is re-derived).
### Shutdown
1. Finalize all active charts (transition to FINALIZED).
2. Flush any buffered data updates.
3. Write chart_states checkpoint for the final time.
4. Unregister event handlers.
5. Emit ModuleShutdown event with final chart count and summary.

---

## MODULE QUALITY
### Performance Expectations
- Chart creation: < 100 ms per chart.
- Data update application: p99 < 1 s incremental, < 2 s full.
- chart_states checkpoint: < 5 s for 100 active charts.
- Memory overhead: data delta buffer capped at 256 MB; aggregation windows capped at 64 MB.
### Reliability
- chart_states checkpoint write is atomic at the collection level.
- Idempotent updates: applying the same event twice produces the same chart version.
- Chart type registry is validated at startup; unknown chart types cause initialization failure.
### Recoverability
- On process restart, chart_states is restored from the most recent checkpoint.
- Any chart in POPULATING at crash time is set back to CREATED (data loss bounded by checkpoint interval).
- Rendering state in the User Layer is independently managed; chart state recovery does not affect rendering.
### Observability
- Metrics: chart_count_total by lifecycle_state, chart_update_latency_ms, chart_checkpoint_duration_ms.
- Structured logs at each lifecycle transition with chart_id, chart_type, and version.
- chart_states collection is exposed via a read-only diagnostic endpoint.
### Explainability
- Each chart includes a version history that records every update event (event_type, source_step, timestamp).
- ChartFinalized includes a final_state_digest (hash of the data payload at finalization).
- Chart archiving preserves the full chart state + version history for later inspection.
### Extensibility
- New chart types can be registered into the chart type registry and paired with a data transformer.
- Data transformers (execution data → chart state) are pluggable per chart type and metric.
- Retention policies for archival are configurable per chart type.

---

## MODULE FAILURE MODEL
### Failure Types
| Type | Description | Detection |
|------|-------------|-----------|
| DATA_MALFORMED | Incoming execution data does not match expected schema | Schema validation on event receipt |
| TRANSFORM_FAILURE | Chart data transformer throws or returns invalid output | Catch block around transformer invocation |
| BUFFER_OVERFLOW | Data delta buffer exceeds configured memory limit | Periodic buffer size check |
| CHECKPOINT_WRITE_FAILURE | Unable to persist chart_states to storage | Storage layer error return |
| CHART_TYPE_UNKNOWN | Requested chart type is not in registry | Registry lookup returns nil |
### Detection
- Synchronous error returns from transformer and storage calls.
- Schema validation on every incoming execution data event.
- Periodic memory monitoring on data delta and aggregation buffers.
- Registry validation at initialization.
### Mitigation
- DATA_MALFORMED: discard the event, emit ChartLifecycleError, retain previous valid state.
- TRANSFORM_FAILURE: same as DATA_MALFORMED; the chart remains in its last valid state.
- BUFFER_OVERFLOW: apply back-pressure — pause event consumption until buffer is drained below 80 % capacity.
- CHECKPOINT_WRITE_FAILURE: retry once after 1 s; if still failing, log warning and continue (chart state is rebuilt from events on next checkpoint).
- CHART_TYPE_UNKNOWN: chart creation fails gracefully with ChartLifecycleError; no chart instance is created.
### Escalation
- If CHECKPOINT_WRITE_FAILURE persists for three consecutive checkpoints, emit CriticalPersistenceError and notify Execution Engine for potential pause.
- If BUFFER_OVERFLOW occurs and back-pressure does not resolve within 30 s, drop the oldest buffered events (oldest-first eviction).
### Recovery
- On CheckpointLoaded, restore chart_states to checkpoint version; any in-flight chart in POPULATING is reset to CREATED.
- On process restart, chart_states is rebuilt from the most recent checkpoint; uncheckpointed data updates are lost (bounded by checkpoint interval).

---

## MODULE EXTENSIBILITY
### Extension Points
- ChartTypeRegistry: register new chart types with a name, data transformer, and default configuration.
- DataTransformer: pluggable function (raw execution data → chart state payload).
- RetentionPolicy: pluggable function (chart metadata → archive or delete decision).
- AggregationStrategy: pluggable window function for streaming metrics (e.g., rolling average, cumulative sum).
### Customization Rules
- A new chart type MUST register a transformer that returns a state payload conforming to the chart state schema.
- A retention policy MUST return one of (keep, archive, delete) with a reason string.
- Custom aggregation strategies MUST be deterministic for the same input sequence.
### Future Evolution
- User-defined chart types defined via a DSL (domain-specific language).
- Cross-session chart comparison and overlay.
- Realtime chart state streaming via WebSocket to the User Layer.
- Automated chart type suggestion based on data shape and metric patterns.

---

## MODULE TESTABILITY
### Verification Objectives
- Correct lifecycle transitions for all paths (normal data flow, finalization, archival, failure).
- Data transformation produces valid chart state for every registered chart type.
- Idempotent updates: same event applied twice produces identical chart state and version.
- Checkpoint consistency: chart_states snapshot matches the event stream up to the checkpoint boundary.
- Back-pressure logic activates and resolves correctly under buffer stress.
### Acceptance Criteria
- AC1: Given a StepCompleted event with valid output, the chart transitions to POPULATING and emits ChartUpdated with version 1.
- AC2: Given a DATA_MALFORMED event, the chart remains in its previous state and ChartLifecycleError is emitted.
- AC3: Given a ChartFinalized request, the chart emits ChartFinalized and rejects subsequent updates.
- AC4: Given a CheckpointLoaded event, all active charts revert to their checkpoint-consistent state (version rollback).
### Observable Behaviors
- Chart version increments monotonically with each successful update.
- ChartCreated is always the first event for a chart; ChartFinalized is always the last mutation event.
- Duplicate events produce no version change (idempotent).
- Buffer overflow causes event consumption to pause and resume visibly via metrics.
### Runtime Validation
- Module exposes a /healthz endpoint with active chart count, buffer utilization %, and last checkpoint version.
- A diagnostic endpoint /charts returns the full chart_states collection (read-only).
- Chart type registry is exposed via /chart-types for discovery.

---

## MODULE TRACEABILITY
### Architecture Source
- Derived from the Real-Time Visualization & Observability architecture decision record (ARC-VIZ-001).
- Chart lifecycle states align with the system-wide state machine conventions defined in ARCHITECTURE.md §7.2.
### Blueprint Source
- VISUALIZATION_RUNTIME.md defines the chart state schema, lifecycle state machine, and data transformer interface.
- Blueprint ID: VZ-BP-001 (Chart Lifecycle), VZ-BP-002 (Data Transformation), VZ-BP-003 (Chart Type Registry).
### Runtime Source
- Source trace: `modules/visualization_manager/` — lifecycle controller, data transformers, state manager.
- Test trace: `tests/modules/visualization_manager/` — lifecycle, transformation, persistence, back-pressure.
### Research Objectives
- RO-VIZ-001: "Users shall observe pipeline progress within 2 s of step completion."
- RO-VIZ-003: "Chart state shall survive pipeline pause and resume without data loss beyond the checkpoint interval."
### Quality Attributes
- Responsiveness: data updates propagate to chart state with sub-second latency (p99 < 1 s).
- Consistency: chart_states is always checkpoint-consistent with pipeline execution state.
- Extensibility: new chart types and data transformers can be added without modifying core lifecycle code.
