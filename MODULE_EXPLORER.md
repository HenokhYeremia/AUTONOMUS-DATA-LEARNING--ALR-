# MODULE: Explorer

## MODULE OVERVIEW
### Purpose
The Explorer is the goal definition interface (UL-01 + UL-08 components). It provides goal templates (classify, predict, cluster, explore), dataset selection, and target variable specification for the user to define what the system should accomplish.

### Scope
Goal authoring only. The module handles the user-facing definition workflow and publishes the resulting goal specification. It does not execute profiling, runtime actions, or data transformation.

### Responsibilities
1. Present goal templates for the supported task types (classify, predict, cluster, explore).
2. Facilitate dataset selection from available discovered datasets.
3. Allow specification of the target variable for supervised goals.
4. Validate goal completeness before acceptance (template filled, dataset selected, target specified where required).
5. Publish a GoalDefined event containing the complete goal specification.
6. Surface available datasets and their metadata to guide user selection.
7. Persist goal context within the active workspace for history and continuity.

### Non-Responsibilities
1. Execute any profiling, sampling, or data quality analysis on selected datasets.
2. Perform runtime actions (training, prediction, clustering, exploration).
3. Generate explanations, narratives, or visualizations.
4. Validate the feasibility or quality of the defined goal.

---

## MODULE BOUNDARIES
### Inputs
- Goal template selection (user action)
- Dataset selection (user action)
- Target variable specification (user action)
- Workspace metadata (from User Workspace)

### Outputs
- GoalDefined event (to User Workspace and Runtime Workspace Manager)
- Current goal specification (observable by dependent modules)

### Dependencies
- User Workspace – workspace metadata and goal history context
- Dataset Discovery – available datasets and their metadata

### Dependents
- User Workspace – consumes GoalDefined event for goal history
- Runtime Workspace Manager – consumes GoalDefined event for execution orchestration

---

## MODULE STATE
### Owned State
- `current_goal` – workspace-scoped, one per goal definition cycle (goal type, dataset reference, target variable, parameters, status)

### Observed State
- Available datasets and their metadata (from Dataset Discovery, read-only)
- Workspace identity and history (from User Workspace, read-only)

### Transient State
- In-progress goal definition form data (before the goal is finalized)
- Validation error messages

### Persistent State
- Goal definitions are persisted indirectly via the User Workspace goal history
- No standalone persistence

### State Guarantees
- `current_goal` is replaced atomically when a new goal is defined; there is no partial state exposure.
- The module never mutates observed state from Dataset Discovery or User Workspace.

---

## MODULE EVENTS
### Produced Events
- `GoalDefined` – published when the user completes the goal definition workflow and the specification passes validation

### Consumed Events
- WorkspaceLoaded – from User Workspace, provides workspace context for goal history continuity
- DatasetListUpdated – from Dataset Discovery, refreshes available dataset choices

### Event Guarantees
- GoalDefined is published exactly once per completed goal definition.
- GoalDefined contains the complete, validated goal specification.
- The module does not publish GoalDefined for incomplete or invalid definitions.

---

## MODULE CONTRACTS
### Runtime Contracts
- GoalDefined SHALL be published within 200 ms of user confirmation.
- The goal definition form SHALL render within 100 ms of navigation to the Explorer view.
- Dataset selection SHALL reflect the latest DatasetListUpdated event within 50 ms.

### Quality Contracts
- GoalDefined SHALL include all fields required for execution (goal type, dataset reference, target variable if applicable, parameters).
- The module SHALL reject goal definitions with missing required fields before publication.

### Failure Contracts
- On validation failure, the module SHALL display a clear, actionable error message and SHALL NOT publish GoalDefined.
- On Dataset Discovery unavailability, the module SHALL display a degraded state with cached dataset list if available.

### Interaction Contracts
- The module SHALL NOT modify the dataset metadata received from Dataset Discovery.
- The module SHALL read workspace metadata only; it SHALL NOT write to workspace state directly (GoalDefined is published to workspace event handlers).

---

## MODULE LIFECYCLE
### Initialization
- On module load, the Explorer retrieves the current workspace metadata and requests the available dataset list from Dataset Discovery.
- Goal templates are registered and the goal definition form is initialized in idle state.

### Active
- The module presents the goal definition interface and responds to user interactions.
- Dataset selection, template filling, and target variable specification are available.
- On user confirmation, validation runs; if successful, GoalDefined is published and `current_goal` is set.

### Paused
- The goal definition form is hidden but in-progress form state is preserved.
- No new GoalDefined events can be published while paused.

### Recovery
- If the module detects inconsistent state (e.g., missing dataset list), it re-requests dataset metadata and resets the goal definition form.
- In-progress form data is discarded on recovery to avoid half-filled invalid states.

### Shutdown
- Any in-progress goal definition is cancelled.
- The module unregisters event listeners and releases transient resources.

---

## MODULE QUALITY
### Performance Expectations
- Goal definition form ready for interaction within 100 ms of activation.
- Goal validation completes within 50 ms.
- Dataset list refresh within 50 ms of DatasetListUpdated.

### Reliability
- The module has no persistent state of its own; reliability is determined by the User Workspace for goal history.
- The module degrades gracefully when Dataset Discovery is unavailable.

### Recoverability
- On crash, the module re-initializes from scratch; any in-progress goal definition is lost (acceptable because it is user input not yet committed).
- The User Workspace retains full goal history of previously defined goals.

### Observability
- The module exposes `current_goal` status (idle, in-progress, defined).
- Validation errors are observable in the form state.
- Dataset selection status is observable.

### Explainability
- The complete goal specification is available in the GoalDefined event payload and in the User Workspace goal history.
- Validation failures include the specific field and reason.

### Extensibility
- New goal templates can be registered by adding a template definition; no core logic change required.
- Additional goal parameters can be added to templates without affecting existing templates.
- Custom dataset filtering or sorting can be injected at the dataset selection layer.

---

## MODULE FAILURE MODEL
### Failure Types
- Dataset Discovery unavailable (network error, service down)
- Invalid goal specification (missing fields, incompatible types)
- Workspace metadata unavailable
- User input validation timeout

### Detection
- Dataset Discovery availability is checked on initialization and on each DatasetListUpdated event.
- Validation runs synchronously on user confirmation; results are immediately available.
- Workspace metadata presence is checked at module start.

### Mitigation
- Dataset Discovery failure: use cached dataset list and show a warning indicator.
- Invalid specification: prevent publication, highlight the offending field, and show the validation message.
- Workspace metadata unavailable: block goal definition until metadata is received.

### Escalation
- Persistent Dataset Discovery unavailability after retry is escalated to the Session Manager.
- Repeated validation failures are logged but not escalated (they are user errors).

### Recovery
- When Dataset Discovery recovers, the module refreshes the dataset list automatically.
- After workspace metadata is received, the module resumes normal operation.

---

## MODULE EXTENSIBILITY
### Extension Points
- Goal template registry: new task types can be added as new templates.
- Dataset selection filter chain: custom pre-filters or sort strategies.
- Validation rules: per-template validation can be extended.
- Goal parameter schema: templates can define arbitrary parameter fields.

### Customization Rules
- New templates MUST implement the required interface (goal type identifier, validation function, parameter schema).
- Custom filters MUST NOT modify the underlying dataset metadata.
- Validation extensions MUST NOT prevent base validation from running.

### Future Evolution
- Multi-goal workflows (sequencing multiple goals in a single session).
- Goal templates with conditional fields based on dataset characteristics.
- Collaborative goal definition with shared workspace context.

---

## MODULE TESTABILITY
### Verification Objectives
- Each goal template produces a correctly structured goal specification on confirmation.
- Validation catches all missing required fields for each template type.
- GoalDefined event contains the exact specification confirmed by the user.
- Dataset list reflects the latest available data from Dataset Discovery.
- Module degrades gracefully when Dataset Discovery is unavailable.

### Acceptance Criteria
- Given a valid template + dataset + target variable, GoalDefined is published with the correct payload.
- Given an incomplete specification, GoalDefined is NOT published and an error is displayed.
- Given a Dataset Discovery failure, the module shows cached datasets with a warning.

### Observable Behaviors
- `current_goal` transitions from idle to defined after successful publication.
- Validation errors are visible in the form UI.
- Dataset list is observable and selectable.
- Goal templates are enumerable and selectable.

### Runtime Validation
- Goal specification schema is validated before publication.
- Dataset reference is checked for existence against the known dataset list.
- Target variable is checked for compatibility with the selected dataset (type-level).

---

## MODULE TRACEABILITY
### Architecture Source
- UL-01 (goal definition interface) and UL-08 (goal templates and target specification) components in architecture model.

### Blueprint Source
- SYSTEM_FLOW.md – goal definition workflow and event flow.
- WORKSPACE_MODEL.md – workspace integration and goal history.

### Runtime Source
- Dataset Discovery interface.
- User Workspace interface.

### Research Objectives
- Goal-driven task definition and specification research.
- User workflow for dataset selection and target specification.

### Quality Attributes
- Validation accuracy (no invalid goals published).
- Responsiveness of form interaction.
- Graceful degradation under dependency failure.
