# MODULE: Preference Manager

## MODULE OVERVIEW
### Purpose
Manage all user preferences across the learning workspace — including display preferences, learning preferences (skill level), accessibility preferences, and privacy preferences — providing a centralized, persistent preference store that other modules read to adapt their behavior without the Preference Manager enforcing any preference directly.

### Purpose
Manage all user preferences across the learning workspace — including display preferences, learning preferences (skill level), accessibility preferences, and privacy preferences — providing a centralized, persistent preference store that other modules read to adapt their behavior. The Preference Manager owns preference storage, validation, and notification but does not enforce or apply preferences — consuming modules read and act on preferences autonomously.

### Scope
The Preference Manager spans the definition, storage, retrieval, validation, and notification of all user-configurable preferences that influence workspace behavior, appearance, and interaction. It operates across sessions (preferences are persisted and survive workspace restarts) and supports preference scoping (workspace-level and cross-workspace defaults). It does not interpret, enforce, or implement any preference — it is purely a registry and notification service.

### Responsibilities
1. Store and retrieve user display preferences (theme, font size, layout density, color scheme, panel arrangement).
2. Store and retrieve user learning preferences (skill level — beginner, intermediate, advanced; explanation depth default; learning pace).
3. Store and retrieve user accessibility preferences (screen reader support, high contrast mode, reduced motion, focus indicators, text-to-speech).
4. Store and retrieve user privacy preferences (telemetry opt-in/out, data retention, anonymous usage statistics).
5. Validate preference values against defined schemas and constraints on write operations.
6. Publish PreferencesUpdated events to notify consuming modules when preferences change.
7. Support preference scoping — workspace-specific preferences with cross-workspace default fallback.
8. Support preference import/export for backup and transfer between workspace instances.

### Non-Responsibilities
1. Does not enforce or apply any preference — consuming modules read preferences and adjust their behavior independently.
2. Does not interpret preferences — preferences are stored as typed values with no semantic processing.
3. Does not migrate or transform preference values across versions (schema versioning is tracked but migration is delegated).
4. Does not manage user profiles or authentication — preferences are associated with a workspace identity, not a user account.
5. Does not provide preference recommendations or defaults based on usage patterns (preference learning is out of scope).

---

## MODULE BOUNDARIES
### Inputs
- User preference modification requests (category, key, value, scope — workspace-level or default).
- Preference read requests from consuming modules (category, key, optional scope, default fallback).
- Preference import data (preference key-value pairs with schema version).
- User skill level selection (learning preference update).
- Accessibility mode toggle requests.
- Privacy consent updates.

### Outputs
- Preference values returned to consuming modules on read requests.
- Preference validation results (valid/invalid with reason) on write attempts.
- PreferencesUpdated events published to the event bus on preference changes.
- Preference export data (serialized preference collection with schema version).

### Dependencies
- User Workspace (UL) — provides workspace identity for preference scoping and workspace-level preference storage.
- Persistent Storage (Infrastructure) — provides durable storage for cross-session preference persistence.
- Event Bus (Infrastructure) — carries PreferencesUpdated events to all registered consumers.

### Dependents
- Explanation Workspace (UL) — reads display and learning preferences (default depth, font scale, contrast mode).
- Report Generator (UL) — reads display and learning preferences (default export format, detail level).
- Session Manager (UL) — reads session preferences (auto-save interval, timeout duration, default workspace).
- Visualization System (UL) — reads display and accessibility preferences (theme, color scheme, high contrast).
- All User Layer modules — read applicable preferences to adapt their behavior.
- Runtime Layer modules — may read privacy and learning preferences for execution adaptation.

---

## MODULE STATE
### Owned State
- `user_preferences (workspace, cross-session)`: hierarchical preference store organized by category (display, learning, accessibility, privacy, session), with support for workspace-scoped values and cross-workspace defaults. Persisted across sessions.
- `preference_schema`: definition of all valid preference keys, value types, allowed values, constraints, and defaults. Loaded at initialization and used for validation.
- `preference_version`: schema version identifier for migration tracking.
- `workspace_preference_overrides`: set of preferences that have workspace-specific values overriding the cross-workspace default.

### Observed State
- Workspace identity from User Workspace for preference scoping.
- Workspace lifecycle state from Session Manager (active, paused, shutdown) for preference access gating.

### Transient State
- In-flight preference edit buffer — uncommitted preference changes before the user confirms.
- Preference import validation results — temporary during import workflow.
- Recent preference change history — last N changes for undo support (configurable, default 10).

### Persistent State
- `user_preferences` store: all preference values are persisted and survive workspace restarts.
- `preference_version` metadata: tracked for schema migration detection.
- Workspace-specific preference overrides are persisted alongside workspace metadata.

### State Guarantees
- All preference reads return the most recently committed value for the requested key and scope.
- Preference writes are atomic — a single preference update either completes entirely or is rolled back.
- Preference values are validated against the schema before any write; invalid values are rejected with a descriptive error.
- Workspace-scoped preferences always take precedence over cross-workspace defaults for the same key.
- When a workspace-scoped preference is deleted, the value falls back to the cross-workspace default.
- Preferences persisted across sessions are version-tracked; schema migration is triggered on version mismatch.

---

## MODULE EVENTS
### Produced Events
- `PreferencesUpdated` — Published whenever one or more preference values are committed. Payload includes: list of changed preference keys with new values and scope, preference version after update, timestamp. Published after the preference store has been updated and persisted.

### Consumed Events
- `WorkspaceCreated` — Consumed from Session Manager; initializes workspace-specific preference overrides for the new workspace.
- `WorkspaceLoaded` — Consumed from Session Manager; loads workspace-specific preference overrides into the active preference scope.
- `WorkspaceSwitched` — Consumed from Session Manager; switches active preference scope to the target workspace's overrides.

### Event Guarantees
- `PreferencesUpdated` is published within 100ms of preference write commitment.
- Multiple preference changes in rapid succession are batched into a single event with a debounce window of 300ms.
- Events include all changed keys; consumers are responsible for filtering keys they care about.
- `PreferencesUpdated` is published after the preference store is persisted; consumers can safely read the updated values on event receipt.
- Events are delivered to all registered consumers; delivery failures do not roll back the preference change.

---

## MODULE CONTRACTS
### Runtime Contracts
- Preference read SHALL complete within 10ms for any single key lookup.
- Preference write SHALL complete within 50ms including validation, storage, and event publication.
- Preference validation SHALL reject invalid values with a descriptive error message identifying the constraint violated.
- Preference import SHALL validate all keys before committing any; import is atomic — all or nothing.
- Preference export SHALL complete within 100ms for up to 200 preference keys.

### Quality Contracts
- Preference read latency: under 10ms for single key, under 20ms for bulk read (up to 10 keys).
- Preference write latency: under 50ms including validation, persistence, and event publication.
- Preference event publication latency: under 100ms from write commitment.
- Preference store reliability: 100% of committed writes are durable across restarts.
- Preference schema validation: 100% of invalid writes are rejected before any state change.
- Preference store size: supports up to 500 preference keys across all categories without performance degradation.

### Failure Contracts
- If preference persistence fails after validation, the preference change SHALL be rolled back in memory and the write SHALL fail with a persistence error.
- If preference read fails due to storage unavailability, the module SHALL return the default value for the requested key and log a warning.
- If preference schema version mismatch is detected, preference migration SHALL be attempted; if migration fails, preferences SHALL be reset to defaults with migration failure logged.
- If an imported preference set contains unknown keys, those keys SHALL be ignored; valid keys SHALL be imported.
- If event publication fails, the preference change SHALL remain committed in storage; publication SHALL be retried on the next preference change.

### Interaction Contracts
- Preference read requests SHALL include a category and key; optional scope parameter; optional default fallback.
- Preference write requests SHALL include category, key, value, and optional scope.
- Preference modification SHALL be explicit user actions — no module SHALL modify preferences without user consent.
- Consumers SHALL re-read preferences after receiving PreferencesUpdated rather than caching preference values indefinitely.
- Preference keys SHALL follow a dot-separated hierarchical naming convention (e.g., "display.theme", "learning.skillLevel").

---

## MODULE LIFECYCLE
### Initialization
1. Load preference schema from definition (valid keys, types, allowed values, constraints, defaults).
2. Load persisted `user_preferences` from storage; detect schema version mismatch.
3. If version mismatch, attempt preference migration; on failure, reset to defaults and log migration failure.
4. Register event consumers for WorkspaceCreated, WorkspaceLoaded, WorkspaceSwitched.
5. Initialize workspace-specific preference overrides for the active workspace if applicable.
6. Signal readiness to all dependent modules.
7. Publish initial PreferencesUpdated event with loaded preferences (for consumer initialization).

### Active
- Preference Manager responds to read and write requests from all modules.
- Preference writes are validated, persisted, and followed by PreferencesUpdated event publication.
- Preference reads resolve scoped values (workspace-specific override if present, else cross-workspace default).
- Workspace switch triggers activation of the target workspace's preference overrides.
- Preference import and export operations are available.
- Preference change history is maintained for undo support.

### Paused
- Preference read requests continue to be served (preferences are always readable).
- Preference write requests are queued and processed when the module returns to active.
- Preference events are not published while paused; accumulated changes are published as a single batched event on resume.
- Paused state is entered when the workspace is minimized or during preference store maintenance.

### Recovery
- On storage failure during write, the change is rolled back in memory; the operation fails gracefully.
- On schema corruption, the preference schema is reloaded from definition; preferences are re-validated against the schema.
- On event bus interruption, events are queued and published when the bus is available again.
- Recovery SHALL complete within 200ms and preserve all committed preference values.
- If preference store is unrecoverable, preferences are reset to schema defaults with a recovery warning.

### Shutdown
1. Flush any pending preference writes (with a 2-second timeout).
2. Persist preference store state (cross-workspace defaults and all workspace-specific overrides).
3. Deregister event consumers.
4. Signal shutdown completion to Session Manager.
5. If final persistence fails, log warning — committed preferences have already been persisted during writes; uncommitted writes are lost.

---

## MODULE QUALITY
### Performance Expectations
- Single key read: under 10ms.
- Single key write: under 50ms (validate, persist, publish event).
- Bulk read (10 keys): under 20ms.
- Preference import (100 keys): under 500ms.
- Preference export: under 100ms.
- Event publication: under 100ms from write commitment.
- Workspace preference scope switch: under 50ms.

### Reliability
- All committed preference writes are durable across restarts.
- Preference schema validation catches 100% of invalid values before they enter the store.
- Preference reads consistently return the correct value for the requested key and scope.
- Preference overrides are correctly scoped to their workspace and do not leak across workspaces.
- Preference import is atomic: either all valid keys are imported or none are.

### Recoverability
- Write failure: rolled back in memory; operation fails with error.
- Storage failure on read: default value returned with warning logged.
- Schema corruption: schema reloaded from definition; preferences re-validated.
- Event publication failure: change remains committed; retry on next change.
- Preference store unrecoverable: reset to defaults with recovery warning.
- Schema version mismatch: automatic migration attempted; fallback to defaults on failure.

### Observability
- Preference read and write operations are logged (key, scope, success/failure).
- Preference validation failures are logged with the rejected value and constraint violated.
- PreferencesUpdated events are logged with changed key count and affected categories.
- Preference import and export operations are logged with key count and result.
- Schema version and migration status are logged on initialization.
- Preference store size (number of keys, storage footprint) is observable.

### Explainability
- All preferences are discoverable — consuming modules can enumerate available preference keys and their current values.
- Preference descriptions and allowed values are accessible through the preference schema.
- When a preference value is overridden at the workspace level, the override source is visible.
- Preference validation errors include the specific constraint that was violated (e.g., "value must be one of: beginner, intermediate, advanced").
- Preference migration history is logged and available for audit.

### Extensibility
- New preference categories and keys can be added by extending the preference schema definition — no code changes required in the Preference Manager core.
- Custom preference value types can be supported by registering a type validator.
- Preference change side-effects can be registered (e.g., preference change triggers a module-specific action).
- Preference migration scripts can be registered for schema version upgrades.
- External preference sources (e.g., environment variables, configuration files) can be integrated as read-only fallback layers.

---

## MODULE FAILURE MODEL
### Failure Types
| Failure | Category | Impact |
|---|---|---|
| Preference write persistence failure | Storage | Write rolled back; user notified |
| Preference read storage failure | Storage | Default value returned; warning logged |
| Schema version mismatch | Data integrity | Migration attempted; reset to defaults on failure |
| Preference schema corruption | Data integrity | Schema reloaded; preferences re-validated |
| Event publication failure | Communication | Change committed; retry on next change |
| Preference store unrecoverable | Storage | Reset to defaults; recovery warning |
| Invalid preference value on write | Validation | Write rejected with descriptive error |
| Import contains invalid keys | Validation | Invalid keys ignored; valid keys imported |

### Detection
- Persistence failure detected via storage abstraction error codes and exceptions.
- Read failure detected via storage abstraction return status.
- Schema version mismatch detected on initialization by comparing stored version vs. current version.
- Schema corruption detected via integrity checksum on schema load.
- Event publication failure detected via event bus error callback.
- Store unrecoverable detected when all read/write attempts fail.
- Invalid values detected by schema validation before write.
- Import validation performed by checking each key against the schema before write.

### Mitigation
- Write failure: rollback in-memory state; return write failure to caller.
- Read failure: return default value; log warning; continue operation.
- Schema version mismatch: execute migration scripts in order; if any fails, reset to defaults.
- Schema corruption: reload from canonical definition; re-validate all stored preferences.
- Event publication failure: queue event for next publication opportunity; change already committed.
- Store unrecoverable: reset to schema defaults; emit recovery notification.
- Invalid value: reject write; return validation error.
- Import invalid keys: ignore unknown keys; import all valid keys.

### Escalation
- Persistent write failures (3 consecutive): escalate to storage health monitoring.
- Schema migration failure: escalate to system log with all attempted migration steps.
- Event bus persistent failure: escalate to infrastructure monitoring.
- Store unrecoverable: escalate to Session Manager for workspace recovery.
- Recurring validation
    from unexpected sources: escalate to the calling module for investigation.

### Recovery
- Write failure: retry on next write attempt; state remains at last committed value.
- Read failure: retry on next read; default value served in the interim.
- Schema migration failure: reset to defaults; migration failure logged.
- Schema corruption: reload and re-validate; continue with clean schema.
- Event publication: retry on next preference change.
- Store unrecoverable: create new preference store with defaults; old store archived for investigation.
- Import failure: retry import after user corrects invalid keys.

---

## MODULE EXTENSIBILITY
### Extension Points
- **Preference Schema Definition**: New preference categories and keys are added by extending the schema definition document — no core code changes.
- **Custom Type Validator Registry**: Support for new preference value types by registering a validator function (conceptual) with type identifier, parse function, and validation rules.
- **Preference Migration Script Registry**: Version-to-version migration scripts can be registered to handle schema evolution without data loss.
- **External Preference Source Adapter**: External sources (environment variables, config files, remote preference services) can be integrated as read-only fallback layers with configurable priority.
- **Preference Change Hook Registry**: Modules can register hooks that execute on specific preference changes (e.g., theme change triggers workspace re-render).

### Customization Rules
- Schema extensions must include key name, value type, allowed values or validation rule, and default value.
- Custom validators must not have side effects beyond validation.
- Migration scripts must be idempotent and include a rollback procedure.
- External preference sources are read-only and cannot be written to by the Preference Manager.
- Change hooks must complete within 100ms; longer hooks are executed asynchronously.

### Future Evolution
- Preference profiles — named sets of preferences that can be saved and applied as a group (e.g., "dark mode analyst", "accessibility-optimized").
- Adaptive preferences that evolve based on user behavior patterns (with explicit user opt-in).
- Collaborative preference sharing — users can share preference profiles with peers.
- Context-sensitive preferences that automatically adjust based on workspace content or task type.
- A/B testing framework for preference defaults — controlled experiments for default preference optimization.

---

## MODULE TESTABILITY
### Verification Objectives
1. Verify that preference reads return the correct value for the requested key and scope.
2. Verify that preference writes validate values against the schema before committing.
3. Verify that workspace-scoped preferences override cross-workspace defaults.
4. Verify that PreferencesUpdated events are published on every preference write.
5. Verify that preference persistence survives workspace restart.
6. Verify that schema version migration correctly transforms preference values or resets to defaults on failure.
7. Verify that invalid values are rejected with descriptive validation errors.
8. Verify that preference import is atomic and ignores unknown keys.
9. Verify that preference export contains all keys with correct values and schema version.
10. Verify that workspace switch correctly activates the target workspace's preference overrides.

### Acceptance Criteria
- AC-PM-01: A preference write followed by a read SHALL return the written value within 10ms.
- AC-PM-02: An invalid preference value SHALL be rejected with a descriptive error; the existing value SHALL be preserved.
- AC-PM-03: A workspace-scoped preference SHALL override the cross-workspace default for the same key.
- AC-PM-04: A PreferencesUpdated event SHALL be published within 100ms of each committed preference write.
- AC-PM-05: A committed preference value SHALL persist and be readable after workspace restart.
- AC-PM-06: Schema migration on version mismatch SHALL either complete successfully or reset to defaults with a log entry.
- AC-PM-07: An import containing 10 valid and 2 unknown keys SHALL import all 10 valid keys and ignore the unknown keys.
- AC-PM-08: An export SHALL include all preference keys with their current values and the schema version.
- AC-PM-09: Preference read from a non-existent key SHALL return the default value without error.
- AC-PM-10: Preference write to a non-existent key SHALL be rejected as invalid.

### Observable Behaviors
- Preference changes take effect in consuming modules after PreferencesUpdated is processed.
- Validation errors are displayed when attempting to set an invalid preference value.
- Workspace-specific preferences persist per workspace and do not appear in other workspaces.
- Import operation applies all valid preferences and reports ignored keys.
- Export operation saves a complete preference snapshot.
- Schema migration occurs silently on initialization when version mismatch is detected.
- Preference store is durable across application restarts.

### Runtime Validation
- All preference writes are validated against schema; violations are logged and rejected.
- Preference store integrity is verified on each read and write via checksum.
- Event publication is verified after each write; failures are logged and queued.
- Preference values are range-checked and type-checked on every read.
- Schema version is verified on every initialization; migration status is logged.
- Workspace scope resolution is verified on every preference read with scope parameter.

---

## MODULE TRACEABILITY
### Architecture Source
- UL-08 (Preference System) — core module domain for user preference management, storage, and notification.

### Blueprint Source
- WORKSPACE_MODEL.md §4 — defines the preference data model, category hierarchy, key naming conventions, and scoping rules (workspace-scoped vs cross-workspace defaults).
- STATE_FLOW.md — specifies how preference state flows through the workspace lifecycle, including initialization, workspace switch, and shutdown sequences.

### Runtime Source
- User Workspace (UL) — provides workspace identity for preference scoping and workspace-level preference overrides storage.
- Persistent Storage (Infrastructure) — provides durable storage for cross-session preference persistence.
- Event Bus (Infrastructure) — carries PreferencesUpdated events to all registered consumers.
- Session Manager (UL) — provides workspace lifecycle events (created, loaded, switched) for preference scope management.

### Research Objectives
- RO-PM-01: Measure preference change frequency and categories to identify most frequently customized preferences.
- RO-PM-02: Evaluate the impact of preference discoverability on user satisfaction and workspace personalization.
- RO-PM-03: Assess the correlation between accessibility preference adoption and user engagement duration.
- RO-PM-04: Study preference migration success rates across schema versions to inform evolution strategy.

### Quality Attributes
- Correctness: preference values are stored, retrieved, and scoped exactly as specified by the user.
- Performance: read and write operations complete within stated latency bounds.
- Reliability: committed preferences are durable and survive restarts.
- Extensibility: new preferences are added via schema extension without core changes.
- Observability: all preference operations are logged and measurable.
- Robustness: validation prevents invalid state; recovery paths handle all failure modes.
- Transparency: preference descriptions, allowed values, and override sources are discoverable.
