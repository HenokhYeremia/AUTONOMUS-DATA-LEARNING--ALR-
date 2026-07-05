# MODULE: Runtime Workspace Manager

## MODULE OVERVIEW
### Purpose
Manages workspace state transitions across the defined phases (WELCOME → PROFILING → STRATEGY_SELECTION → EXECUTION → REFLECTION), coordinates the user session lifecycle, and bridges the Runtime Layer with the User Layer.

### Scope
Owns the workspace-level state machine and user session within a workspace. It coordinates all runtime modules during phase transitions but does not execute the tasks within each phase.

### Responsibilities
1. Maintain the workspace state machine and enforce valid phase transitions.
2. Manage the user session lifecycle (start, heartbeat, end) within the workspace scope.
3. Coordinate phase entry and exit across all runtime modules.
4. Bridge communication between the Runtime Layer and the User Layer (e.g., forwarding user input to the appropriate module).
5. Detect user cancellation requests and propagate them as the UserCancelled event.
6. Emit WorkspaceStateChanged events to all subscribed modules whenever the workspace phase transitions.
7. Enforce phase-specific invariants (e.g., cannot enter EXECUTION without completed PROFILING).
8. Persist workspace metadata (current phase, session timestamps, user identifier).

### Non-Responsibilities
1. Does not execute profiling, strategy selection, execution, or reflection tasks.
2. Does not interpret or process user input beyond routing it to the appropriate module.
3. Does not own the user model or profile (that belongs to the Profiling Engine).
4. Does not persist workspace artifacts beyond metadata (artifacts belong to respective modules).
5. Does not enforce authentication or authorization (that belongs to the User Layer).

---

## MODULE BOUNDARIES
### Inputs
- User commands from the User Layer (start, cancel, input, navigate).
- Phase-completion signals from runtime modules (e.g., ProfilingComplete, StrategySelected, ExecutionComplete, ReflectionComplete).
- Heartbeat signals from the User Layer session.
- State queries from other runtime modules (current phase, session status).

### Outputs
- WorkspaceStateChanged events on the Event Bus for every phase transition.
- UserCancelled event on the Event Bus when the user cancels.
- Phase-entry notifications to the module responsible for the new phase.
- Session status responses to querying modules.
- User-layer notifications (e.g., phase change displayed to user).

### Dependencies
- State Repository: for persisting workspace metadata and session state.
- Event Bus: for emitting WorkspaceStateChanged and UserCancelled events and consuming phase-completion signals.
- All runtime modules: as the coordinator, it interacts with every engine during phase transitions.

### Dependents
- User Layer: depends on the Runtime Workspace Manager for session lifecycle and phase routing.
- All runtime modules: depend on the Runtime Workspace Manager for phase-transition coordination and user input routing.

---

## MODULE STATE
### Owned State
- workspace_state: the current phase identifier (WELCOME, PROFILING, STRATEGY_SELECTION, EXECUTION, REFLECTION).
- user_session: workspace-scoped session data including session start time, last heartbeat time, user identifier, and cancellation flag.

### Observed State
- Phase-completion status from runtime modules (observed via consumed events).
- User input from the User Layer (observed via direct calls or events).

### Transient State
- In-progress phase transition (between emitting the exit of the old phase and the entry of the new phase).
- Pending user input awaiting dispatch to the target module.

### Persistent State
- Workspace metadata (current phase, session timestamps, user identifier) — stored via the State Repository.

### State Guarantees
- **Phase linearity**: workspace_state transitions follow the defined ordered sequence (WELCOME → PROFILING → STRATEGY_SELECTION → EXECUTION → REFLECTION). No skipping or reversal.
- **Session consistency**: a workspace has exactly one active session at a time.
- **Transition atomicity**: a phase transition either fully completes (all modules notified) or does not begin; partial transitions are rolled back.

---

## MODULE EVENTS
### Produced Events
- **WorkspaceStateChanged**: emitted on every phase transition. Payload includes the previous phase, the new phase, the user identifier, and a transition timestamp.
- **UserCancelled**: emitted when the user issues a cancellation request. Payload includes the user identifier and the current phase at the time of cancellation.

### Consumed Events
- **ProfilingComplete**: consumed to trigger transition from PROFILING to STRATEGY_SELECTION.
- **StrategySelected**: consumed to trigger transition from STRATEGY_SELECTION to EXECUTION.
- **ExecutionComplete**: consumed to trigger transition from EXECUTION to REFLECTION.
- **ReflectionComplete**: consumed to trigger transition from REFLECTION to terminal completion.
- **UserInputReceived**: consumed to route user input to the appropriate module based on the current phase.

### Event Guarantees
- WorkspaceStateChanged SHALL be emitted before any module-entry notification for the new phase.
- UserCancelled SHALL be emitted immediately upon cancellation detection, before any additional processing.
- The module SHALL NOT emit duplicate WorkspaceStateChanged for the same phase transition.

---

## MODULE CONTRACTS
### Runtime Contracts
- The workspace state machine SHALL enforce the phase sequence: WELCOME → PROFILING → STRATEGY_SELECTION → EXECUTION → REFLECTION.
- A phase transition SHALL only occur upon consumption of the corresponding completion event from the active phase's module.
- The module SHALL reject any phase-transition request that does not match the expected completion event for the current phase.
- User cancellation SHALL be accepted at any phase and SHALL immediately emit UserCancelled.

### Quality Contracts
- Phase-transition latency (from completion-event consumption to WorkspaceStateChanged emission) SHALL be below 20 ms.
- Session heartbeat processing SHALL complete within 5 ms.
- The module SHALL handle at least 50 concurrent workspaces without degradation.

### Failure Contracts
- On an unexpected completion event (not matching the current phase), the module SHALL log the incident and discard the event.
- On a phase-transition failure (module fails to acknowledge entry), the module SHALL revert to the previous phase and emit a WorkspaceStateChanged with a "transition_failed" qualifier.
- On session heartbeat timeout, the module SHALL emit UserCancelled with a reason of "session_timeout".

### Interaction Contracts
- The module SHALL NOT modify workspace_state directly; all transitions must go through the phase-transition handler.
- Modules MUST acknowledge phase-entry notifications within a configurable timeout.
- The User Layer MUST provide a valid user identifier on session start.

---

## MODULE LIFECYCLE
### Initialization
1. Load workspace metadata from the State Repository.
2. Validate the persisted workspace_state against the known phase set.
3. If the persisted state indicates a crash during a transition, enter Recovery.
4. Subscribe to all consumed events on the Event Bus.
5. Signal readiness to the Runtime Layer orchestrator.
6. Enter Active state with the workspace in its current phase.

### Active
- Process incoming user commands and route them to the appropriate module based on the current phase.
- Monitor for completion events and orchestrate phase transitions.
- Track session heartbeat and timeout.
- Emit WorkspaceStateChanged on every successful phase transition.

### Paused
- Suspend phase transitions; buffer completion events.
- Continue processing user commands and heartbeats.
- Do not emit WorkspaceStateChanged; queue the emission for when Active resumes.

### Recovery
1. Inspect the persisted workspace metadata for the last confirmed phase.
2. Poll each runtime module for its phase-completion status.
3. If a module confirms completion beyond the persisted phase, advance the state machine to the correct phase.
4. If no module confirms completion, revert to the persisted phase.
5. Emit a WorkspaceStateChanged with a "recovered" qualifier.
6. Resume normal Active operation.

### Shutdown
1. Emit a final WorkspaceStateChanged with phase "shutdown" (if workspace was active).
2. Flush workspace metadata to the State Repository.
3. Unsubscribe from all events on the Event Bus.
4. Notify runtime modules of workspace shutdown.

---

## MODULE QUALITY
### Performance Expectations
- Phase transition orchestration: under 20 ms end-to-end (completion event → all entry notifications sent).
- Session heartbeat processing: under 5 ms per heartbeat.
- User command routing: under 2 ms from receipt to dispatch.

### Reliability
- Phase transitions are atomic: every transition either fully completes or is rolled back.
- Session timeout detection is accurate within 1 second of the configured timeout.
- No duplicate phase transitions are ever emitted.

### Recoverability
- Crash recovery within 2 seconds by reconciling the persisted workspace state against module-reported statuses.
- Session timeout recovery: user can start a new session in the same workspace without stale state.

### Observability
- Exposes metrics: current phase distribution across workspaces, transition latency, session duration histogram, cancellation count.
- Exposes health endpoint with current workspace count and per-workspace phase.
- Logs every phase transition with previous phase, new phase, user identifier, and transition duration.

### Explainability
- Every phase transition is auditable: the completion event that triggered it, the modules notified, and any failures are logged.
- Every user cancellation is recorded with the phase, user identifier, and cancellation reason.
- The phase-sequence rules are explicit and documented in WORKSPACE_MODEL.md.

### Extensibility
- New phases can be added by extending the state machine configuration and registering the corresponding completion and entry events.
- The module's phase-transition hooks support pre- and post-transition callbacks for custom logic.
- User command routing uses a pluggable dispatch table indexed by phase.

---

## MODULE FAILURE MODEL
### Failure Types
- **Unexpected completion event**: completion event received that does not match the current phase.
- **Transition timeout**: a module fails to acknowledge a phase-entry notification within the configured timeout.
- **Session heartbeat timeout**: no heartbeat received from the User Layer within the configured session timeout.
- **State Repository failure**: inability to read or write workspace metadata.
- **Invalid phase request**: an attempt to transition to a phase that is not the next in the sequence.

### Detection
- Unexpected completion events are detected by comparing the event type against the expected completion event for the current phase.
- Transition timeouts are detected by a timer started when the phase-entry notification is sent to a module.
- Session heartbeat timeout is detected by a timer reset on each heartbeat.
- State Repository failures are detected by error returns from the State Repository API.
- Invalid phase requests are detected by the state machine guard.

### Mitigation
- Unexpected completion event: log, discard, no state change.
- Transition timeout: revert to the previous phase, emit WorkspaceStateChanged with "transition_failed" qualifier, alert operator.
- Session heartbeat timeout: emit UserCancelled with reason "session_timeout", initiate session teardown.
- State Repository failure: cache last known workspace metadata in memory, retry writes on a backoff schedule.
- Invalid phase request: reject with an error response; no state change.

### Escalation
- Consecutive transition timeouts (2+ within one workspace session) escalate to Runtime Health Monitor and the workspace is paused.
- Persistent State Repository failure (3+ consecutive failures) escalates to operator alert; the workspace enters Paused state.
- A cancellation storm (10+ cancellations within one minute across workspaces) escalates to operator alert.

### Recovery
- Unexpected completion event: no recovery needed; the event is discarded and the state machine continues.
- Transition timeout: the phase is reverted and the module is expected to re-attempt its completion signal.
- Session heartbeat timeout: the workspace is returned to the initial WELCOME phase for a new session.
- State Repository failure: once the backend recovers, the cached metadata is flushed to persistent storage.
- Invalid phase request: the caller is expected to correct the request and retry.

---

## MODULE EXTENSIBILITY
### Extension Points
- **Phase definition**: add new phases to the state machine by configuring the phase sequence and associating completion/entry events.
- **Transition hook**: register pre-transition and post-transition callbacks for custom cross-module logic.
- **User command dispatch**: extend the dispatch table to route new user command types based on the current phase.
- **Session policy**: inject custom session timeout and heartbeat policies.

### Customization Rules
- A new phase MUST have a unique identifier, a completion event, an entry event, and a clearly defined position in the sequence.
- Pre- and post-transition hooks MUST NOT block the transition beyond the configured timeout.
- A custom session policy MUST NOT disable heartbeat timeout detection entirely.

### Future Evolution
- Support for parallel sub-phases within a single workspace (e.g., concurrent EXECUTION tasks).
- Support for workspace branching (multiple phase paths based on user choice).
- Support for workspace composition (parent workspace spawning child workspaces).

---

## MODULE TESTABILITY
### Verification Objectives
- The workspace state machine transitions through the exact sequence: WELCOME → PROFILING → STRATEGY_SELECTION → EXECUTION → REFLECTION.
- A WorkspaceStateChanged event is emitted with the correct previous and new phase on every transition.
- A UserCancelled event is emitted immediately upon user cancellation at any phase.
- An unexpected completion event is logged and discarded without state change.
- A session heartbeat timeout triggers UserCancelled with reason "session_timeout".

### Acceptance Criteria
- Start workspace → phase is WELCOME.
- ProfilingComplete → transition to PROFILING → STRATEGY_SELECTION (with WorkspaceStateChanged after each).
- User cancels during EXECUTION → UserCancelled emitted, session ends.
- ProfilingComplete received during EXECUTION → logged, discarded, no transition.
- No heartbeat for timeout duration → UserCancelled emitted, session ends.

### Observable Behaviors
- Phase transition latency histogram.
- Count of phase transitions by type (normal, recovered, failed).
- Session duration and cancellation rate.
- Number of unexpected completion events logged.

### Runtime Validation
- The module SHALL run a self-test on initialization that walks the state machine through all five phases using mocked completion events and verifies that WorkspaceStateChanged is emitted for each transition.
- The module SHALL periodically verify that its persisted workspace metadata is consistent with the in-memory state machine.

---

## MODULE TRACEABILITY
### Architecture Source
- Described in the Runtime Layer architecture as the phase coordinator and user-session manager; see WORKSPACE_MODEL.md for the state machine definition.

### Blueprint Source
- Phase sequence and transition rules specified in WORKSPACE_MODEL.md.
- Interaction patterns between the Runtime Layer and User Layer specified in RUNTIME_INTERACTION.md.
- High-level system flow across phases specified in SYSTEM_FLOW.md.

### Runtime Source
- The module is instantiated after the Event Bus during Runtime Layer startup and is the last module to activate before accepting user sessions.

### Research Objectives
- Supports the research objective of structured experimentation by enforcing a linear phase sequence that ensures each phase completes before the next begins.
- Supports the research objective of user autonomy by providing a clear cancellation mechanism at any phase.

### Quality Attributes
- **Correctness**: the phase state machine enforces a strict linear sequence with no skipped or reversed transitions.
- **Responsiveness**: phase transitions and user cancellations are processed within tens of milliseconds.
- **Recoverability**: crash recovery reconciles the persisted state with module-reported statuses, ensuring no inconsistent phase is persisted.
