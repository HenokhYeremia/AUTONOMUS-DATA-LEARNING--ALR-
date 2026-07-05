# MODULE: Report Generator

## MODULE OVERVIEW
### Purpose
Compile comprehensive session reports that capture the complete analytical workflow — from goal definition through dataset profiling, strategy selection, pipeline execution, results, and user decisions — into a structured, exportable document that serves as the persistent record of a learning session.

### Scope
The Report Generator spans the collection, organization, and export of all session artifacts and metadata. It gathers inputs from every User Layer module and the Learning Workspace, assembles them into a coherent report structure, and supports export in conceptual formats. It does not generate analytical content, visualizations, or explanations; it compiles only what other modules have produced.

### Responsibilities
1. Collect goal definition, dataset profile, selected strategy, pipeline steps, and execution timeline from respective modules and workspace state.
2. Gather all explanations, visualizations (via finalized chart states), results, and user decisions produced during the session.
3. Assemble collected artifacts into a structured session report preserving chronological and logical ordering.
4. Support export of the compiled report in multiple conceptual output formats (e.g., document, summary, data-only).
5. Maintain the owned `session_report` workspace object as a structured, versioned representation of report state.
6. Ensure report content is internally consistent — decisions reference the strategies they selected, results reference the pipeline steps that produced them.
7. Provide report preview capability showing the assembled report structure before export.
8. Support report annotation — user comments or notes added during report review.

### Non-Responsibilities
1. Does not generate any visualization; uses finalized chart states from the visualization system unchanged.
2. Does not generate explanations or narrative text; uses explanation content from the Explanation Workspace.
3. Does not evaluate or judge the quality of session results; reports are factual compilations.
4. Does not manage report file storage or versioning outside the workspace session.
5. Does not enforce any particular report structure or template; uses the configured or default report schema.

---

## MODULE BOUNDARIES
### Inputs
- Goal definition from User Workspace (session objective, success criteria, domain context).
- Dataset profile from Data Layer (schema summary, statistics, quality metrics).
- Selected strategy and strategy comparison data from Strategy System.
- Pipeline steps and execution timeline from Runtime Execution Manager.
- Explanations from Explanation Workspace (hierarchical explanation content at all depth levels).
- Finalized chart states from Visualization System (chart definitions, data bindings, rendered output references).
- Results and performance metrics from Evaluation System.
- User decisions from Decision Log (strategy selections, parameter choices, drill-down actions).
- User annotations from Report Generator UI (comments, review notes).

### Outputs
- Compiled `session_report` workspace object containing all report sections.
- Export stream in requested format (conceptual: document, summary, data-only).
- Report preview data structure for in-workspace review.
- Report metadata (creation timestamp, version, module versions referenced).

### Dependencies
- User Workspace (UL) — provides goal definition, workspace metadata, and annotation storage.
- Explanation Workspace (UL) — provides explanation content at all depth levels.
- Visualization System (UL) — provides finalized chart states for inclusion in reports.
- Strategy System (UL) — provides selected strategy and comparison data.
- Runtime Execution Manager (Runtime Layer) — provides pipeline steps and execution timeline.
- Evaluation System (UL/Runtime) — provides results and performance metrics.
- Decision Log (UL) — provides chronological log of user decisions.
- Learning Workspace (Workspace Layer) — provides session metadata and workspace state snapshots.
- Preference Manager (UL) — provides user preferences for report format and detail level.

### Dependents
- Session Manager (UL) — includes report state in session save/restore operations.
- User Workspace (UL) — hosts the report preview and export interface.
- External export adapters (conceptual) — consume the export stream for file generation.

---

## MODULE STATE
### Owned State
- `session_report (workspace)`: structured object containing all report sections — goal, dataset, strategy, pipeline, timeline, explanations, visualizations, results, decisions, annotations. This is the authoritative report state within the workspace session.
- `report_version`: incremental version number tracking edits and recompilations of the report.

### Observed State
- All workspace state that feeds into report sections (goal definition, dataset profile, strategy, pipeline, etc.).
- Finalized chart states from the Visualization System (observed as read-only snapshots).
- User Workspace annotations and review notes.

### Transient State
- In-progress edit buffer for user annotations before they are committed to the report.
- Export format options selected by the user during export workflow.
- Preview scroll position and expanded/collapsed sections in the report preview.

### Persistent State
- The `session_report` object is persisted as part of the workspace session by the Session Manager. The Report Generator does not independently persist report state.

### State Guarantees
- The `session_report` is always consistent with the current workspace state at the time of last compilation.
- All report sections reference the same session version — a report cannot mix artifacts from different session states.
- User annotations are immutable once committed to the report; edits create new annotation versions.
- Report compilation is atomic: either all sections are collected successfully or the report state remains at the previous version.
- Finalized chart states included in the report are snapshots and do not update if the source chart is later modified.

---

## MODULE EVENTS
### Produced Events
- `ReportCompiled` — Published when a session report has been successfully compiled. Payload includes: report version, section count, timestamp, export availability flag.
- `ReportExported` — Published when a report has been successfully exported. Payload includes: export format, target identifier, report version, timestamp.
- `ReportExportFailed` — Published when a report export operation fails. Payload includes: export format, error category, report version, timestamp.

### Consumed Events
- `GoalUpdated` — Consumed from User Workspace; triggers report section update for goal definition.
- `StrategySelected` — Consumed from Strategy System; triggers report section update for selected strategy.
- `PipelineStepCompleted` — Consumed from Runtime Execution Manager; triggers timeline and pipeline section update.
- `EvaluationComplete` — Consumed from Evaluation System; triggers results section update.
- `ExplanationContentReady` — Consumed from Explanation Workspace; triggers explanation section update.
- `ChartFinalized` — Consumed from Visualization System; triggers visualization section update.
- `DecisionLogged` — Consumed from Decision Log; triggers decisions section update.

### Event Guarantees
- Report compilation events are not produced automatically on every consumed event; compilation is user-initiated or session-triggered (e.g., session end).
- All consumed events carry section-specific data; the Report Generator does not request data from modules in response to events.
- Duplicate events for the same section update are idempotent — the report section is overwritten with the latest data.
- Events consumed after the report is finalized do not modify the existing report; a new compilation is required.

---

## MODULE CONTRACTS
### Runtime Contracts
- Report Generator SHALL compile a complete session report within 5 seconds of the compile request for sessions with up to 100 pipeline steps.
- Report Generator SHALL support at least 3 conceptual export formats.
- Report Generator SHALL collect data from all dependent modules without blocking the user interface.
- Report Generator SHALL produce a valid report structure even if one or more sections have no data (empty sections are included with a placeholder).

### Quality Contracts
- Report compilation SHALL complete within 5 seconds for sessions with up to 100 pipeline steps; add no more than 1 second per additional 50 steps.
- Report SHALL include all sections listed in the owned state; no section SHALL be silently omitted.
- Report content SHALL be internally consistent: decisions reference existing strategies, results reference existing pipeline steps, explanations reference existing charts.
- Export SHALL complete within 3 seconds for standard document format.

### Failure Contracts
- If a dependent module is unavailable during compilation, the Report Generator SHALL include the last known data for that section and mark the section as stale with a timestamp indicator.
- If report compilation fails mid-process, the report state SHALL remain at the previous version; no partial compilation SHALL be persisted.
- If export fails, the ReportExportFailed event SHALL be published with error details; the report state SHALL be preserved for retry.
- If report content inconsistency is detected (e.g., decision references non-existent strategy), the Report Generator SHALL flag the inconsistency in the report metadata and include both entries.

### Interaction Contracts
- Report compilation SHALL be user-initiated with an explicit "compile report" action; no automatic compilation during active session without user consent.
- Report preview SHALL be read-only; users SHALL add annotations through a separate annotation interface.
- Export format selection SHALL be presented before export; default format SHALL be configurable via Preference Manager.
- Report annotations SHALL not modify the original report content; annotations are stored as a separate section.

---

## MODULE LIFECYCLE
### Initialization
1. Register event consumers for all dependent module events.
2. Read report format preferences from Preference Manager (default export format, detail level, section ordering).
3. Initialize `session_report` as an empty structure with all section placeholders.
4. Initialize `report_version` to 0.
5. Signal readiness to User Workspace for report preview and export UI integration.

### Active
- Report Generator listens to consumed events and maintains section data content as the session progresses.
- Report compilation is triggered by user request; sections are populated from the latest available data.
- Report preview is available at any time showing the current report state.
- User annotations are accepted and stored in the report structure.
- Export is available after at least one successful compilation.

### Paused
- Event consumption continues but compilation requests are queued until the module returns to active.
- Report preview remains available in its current state (read-only).
- User annotation input is disabled while paused.
- Paused state is entered when the workspace is minimized or the report generator UI is hidden.

### Recovery
- On event consumer failure, all consumers are deregistered and re-registered; section data is re-fetched from the latest workspace state.
- If `session_report` is corrupted, the report state is reset to the last known good version (version N-1) and a warning is logged.
- Recovery SHALL complete within 1 second and preserve all user annotations.

### Shutdown
1. Complete any in-progress compilation (with timeout of 3 seconds; abort if exceeded).
2. Publish no final events (ReportCompiled is only published on user-initiated compilation).
3. Persist the current `session_report` (workspace object persists via Session Manager).
4. Deregister all event consumers.
5. Signal shutdown completion to Session Manager.

---

## MODULE QUALITY
### Performance Expectations
- Compilation time: under 5 seconds for sessions with up to 100 pipeline steps.
- Export time: under 3 seconds for standard format.
- Preview load time: under 1 second for complete report.
- Report update on consumed event: under 200ms per event.
- Memory footprint: under 100 MB for the full report structure including embedded chart state references.

### Reliability
- Report compilation is atomic; partial compilation is never persisted.
- All report sections are populated from authoritative module sources at compile time.
- Report content is deterministic; repeated compilation from the same state produces identical reports.
- Export preserves all report content without data loss across all supported formats.

### Recoverability
- Compilation failure: report state rolls back to previous version.
- Module unavailability during compilation: section marked as stale, compilation continues.
- Event consumer failure: consumers re-register and re-fetch section data.
- Report corruption: rollback to last known good version.

### Observability
- Compilation time and section collection times are logged per compile request.
- Section staleness (data from before last workspace change) is tracked and reported.
- Event consumption latency is logged for each dependent module.
- Export success/failure is logged with format, size, and duration.
- Report version history is maintained as an observable log.

### Explainability
- Report structure is visible in preview with section-level navigation.
- Section staleness indicators show when data was last updated.
- Report compilation metadata includes which modules contributed data and at what timestamps.
- Export format options are described with scope and content summaries.

### Extensibility
- New report sections can be added by registering a new section provider with a unique identifier and data source.
- New export formats can be added by implementing an export adapter conforming to the export interface.
- Custom report templates can be injected to control section ordering, formatting, and included content.
- Annotation types can be extended with custom metadata schemas.

---

## MODULE FAILURE MODEL
### Failure Types
| Failure | Category | Impact |
|---|---|---|
| Dependent module unavailable during compilation | Dependency | Section marked stale, compilation proceeds |
| Report compilation timeout | Performance | Compilation aborted, state preserved |
| Report content inconsistency | Data integrity | Inconsistency flagged, compilation completes |
| Export failure | System | ReportExportFailed event published |
| Event consumer failure | System | Section data not updated until recovery |
| Report state corruption | Data integrity | Rollback to previous version |

### Detection
- Module unavailability is detected via event bus health checks and timeout on data collection.
- Compilation timeout is monitored with a configurable timer (default 10 seconds).
- Content inconsistency is detected by cross-referencing identifiers across sections after compilation.
- Export failure is detected by the export adapter return code or exception.
- Event consumer failure is detected via exception monitoring.
- Report state corruption is detected via checksum verification on state read.

### Mitigation
- Module unavailable: use last known data for the section; mark section as stale.
- Compilation timeout: abort compilation; report remains at previous version; notify user.
- Content inconsistency: flag in report metadata; do not block compilation or export.
- Export failure: preserve report state; publish failure event with error details; enable retry.
- Event consumer failure: deregister and re-register consumer; re-fetch section data.
- State corruption: roll back to version N-1; log corruption details.

### Escalation
- If a dependent module is unavailable for more than 30 seconds, escalate to Session Manager.
- If compilation fails 3 consecutive times, escalate to User Workspace as a system issue.
- If export failures persist across format retries, escalate to the export adapter owner.
- If report corruption repeats, escalate to Session Manager for workspace state diagnosis.

### Recovery
- Module unavailable: retry data collection on a 5-second interval until available.
- Compilation timeout: increase timeout for next attempt (double); reset after success.
- Export failure: retry export up to 2 additional times with the same format.
- Event consumer failure: deregister, re-register, re-fetch section data.
- State corruption: restore from version N-1; notify user of report version rollback.

---

## MODULE EXTENSIBILITY
### Extension Points
- **Section Provider Registry**: New report sections can be added by registering a section provider with a unique identifier, data source reference, and section rendering template.
- **Export Adapter Interface**: New export formats are added by implementing the export adapter contract (conceptual: serialize report structure to target format).
- **Report Template Provider**: Custom report templates control ordering, inclusion, and formatting of sections without modifying core compilation logic.
- **Annotation Schema Extension**: Custom annotation types with additional metadata fields can be registered and stored alongside standard annotations.

### Customization Rules
- All extensions must register with a unique identifier and version.
- Section providers cannot modify data from other sections.
- Export adapters must not alter the report structure during export.
- Template providers must include all mandatory sections (goal, dataset, strategy, pipeline, results, decisions) — optional sections may be omitted.

### Future Evolution
- Support for differential reports showing changes between consecutive session states.
- Automated scheduled report compilation at configurable intervals.
- Collaborative report review with threaded comments and approval workflows.
- Integration with external document management systems for report archival and retrieval.
- Report comparison across multiple sessions showing evolution of strategies and results.

---

## MODULE TESTABILITY
### Verification Objectives
1. Verify that report compilation collects data from all dependent modules in the correct order.
2. Verify that `session_report` contains all required sections with correct content after compilation.
3. Verify that internal consistency checks flag cross-section reference mismatches.
4. Verify that compilation failure preserves the previous report version.
5. Verify that export produces output in the requested format without data loss.
6. Verify that stale sections are correctly identified and marked.
7. Verify that user annotations are stored separately from report content and survive recompilation.
8. Verify that event consumption updates corresponding report sections correctly.

### Acceptance Criteria
- AC-RG-01: A complete session report SHALL be compiled within 5 seconds for sessions with up to 100 pipeline steps.
- AC-RG-02: The compiled report SHALL contain all of: goal, dataset, strategy, pipeline, timeline, explanations, visualizations, results, decisions, annotations.
- AC-RG-03: Report content SHALL be internally consistent — all identifiers cross-reference correctly.
- AC-RG-04: If a module is unavailable, the corresponding section SHALL be marked stale with a timestamp.
- AC-RG-05: Export SHALL produce output in the selected format without data loss.
- AC-RG-06: User annotations SHALL persist across recompilations.
- AC-RG-07: Compilation failure SHALL leave the report state at the previous version.
- AC-RG-08: The report preview SHALL display the complete report structure within 1 second.

### Observable Behaviors
- Report compile button triggers section data collection from all modules.
- Report preview shows section navigation with content from each section.
- Stale sections display a visual indicator (e.g., "last updated: <timestamp>").
- Export dialog presents format selection; export progress is shown.
- Annotation panel opens separately from report preview; annotations appear in a dedicated section.
- Report version number increments after each successful compilation.

### Runtime Validation
- Section data completeness is validated after compilation; missing sections are flagged.
- Identifier cross-references are validated across sections; mismatches are logged and flagged.
- Export output is validated against the report structure; any missing content is logged.
- Event payloads are validated against expected schemas; malformed events are logged and ignored.
- Compilation duration is monitored; threshold violations are logged.

---

## MODULE TRACEABILITY
### Architecture Source
- UL-06 (Report System) — core module domain for session report compilation and export.

### Blueprint Source
- WORKSPACE_MODEL.md §5.5 — defines the `session_report` workspace object structure, section schema, and report versioning model.
- WORKSPACE_MODEL.md §8 — specifies export format contracts, adapter interface, and integration with external output channels.

### Runtime Source
- User Workspace (UL) — provides goal definition, workspace metadata.
- Explanation Workspace (UL) — provides explanation content for report inclusion.
- Visualization System (UL) — provides finalized chart state snapshots.
- Strategy System (UL) — provides selected strategy and comparison data.
- Runtime Execution Manager (Runtime Layer) — provides pipeline steps and execution timeline.
- Evaluation System (UL/Runtime) — provides results and performance metrics.
- Decision Log (UL) — provides chronological log of user decisions.
- Learning Workspace (Workspace Layer) — provides session metadata for report header and context.

### Research Objectives
- RO-RPT-01: Evaluate report completeness as a function of session complexity (pipeline steps, strategies explored).
- RO-RPT-02: Assess user satisfaction with report structure and export format options.
- RO-RPT-03: Measure the correlation between report quality (section completeness) and user ability to reproduce session results.

### Quality Attributes
- Completeness: all session artifacts are represented in the compiled report.
- Consistency: cross-section references are validated and coherent.
- Performance: compilation and export complete within stated time bounds.
- Extensibility: new sections and export formats can be added without core changes.
- Reliability: compilation failures never corrupt existing report state.
- Observability: compilation metrics, version history, and staleness tracking are observable.
