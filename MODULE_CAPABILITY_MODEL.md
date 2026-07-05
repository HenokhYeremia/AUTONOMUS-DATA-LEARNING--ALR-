# MODULE: KE-01 Capability Model

## MODULE OVERVIEW

### Purpose
The Capability Model (KE-01) is the system's authoritative classifier of what the Autonomous Learning Runtime can safely and effectively execute on the current hardware at any given moment. It bridges raw, heterogeneous hardware measurements — CPU utilisation, available memory, GPU presence, storage throughput, thermal headroom, energy state — into a small set of discrete, actionable capability levels (FULL, STANDARD, LIMITED, MINIMAL) and a corresponding execution envelope. Every subsystem that needs to know whether a workload can be admitted, which execution classes are permitted, or what resource budget is available reads from the capability state rather than querying hardware directly. The Capability Model is thus the single source of truth for capability decisions throughout the runtime, ensuring that the Scheduler, Pipeline Planner, Execution Engine, and Memory Manager all operate against a consistent, system-scoped view of hardware capacity.

### Scope
The Capability Model covers the classification of hardware capability into four discrete ordered levels (FULL > STANDARD > LIMITED > MINIMAL), the mapping of hardware profiles to capability levels, the continuous estimation of capability from real-time metrics, the adaptive policies that govern transitions (downgrade, upgrade, hysteresis, notification, and user override), and the publication of capability state and events. The module encompasses both initial estimation (performed once at system startup in coordination with the Hardware Profiler) and continuous estimation (performed repeatedly during execution in coordination with the Resource Observer). It does not cover hardware measurement itself — that is delegated to the hardware monitoring subsystems (HW-01 through HW-04).

### Responsibilities
- Maintain the system-scoped `capability` state category as the single authoritative representation of current hardware capacity
- Determine the current capability level (FULL, STANDARD, LIMITED, or MINIMAL) from aggregated hardware measurements
- Compute the execution envelope — the set of admissible execution classes and resource budgets — for each capability level
- Enforce hysteresis policies that prevent oscillatory transitions when metrics hover near threshold boundaries
- Publish `CapabilityUpdated` events on every capability transition with the previous level, new level, trigger, and human-readable summary
- Support user-initiated capability overrides that voluntarily select a lower level than hardware would otherwise support
- Provide capability estimates to all consumers (Scheduler, Pipeline Planner, Execution Engine, Memory Manager) through the State Repository
- Coordinate with the Hardware Profiler for initial baseline estimation and recalibration triggers

### Non-Responsibilities
- Does NOT monitor hardware directly — all hardware measurements are read from the State Repository categories written by HW-01 through HW-04
- Does NOT allocate or manage memory, CPU, storage, or any computational resource
- Does NOT execute pipeline steps or make strategy decisions
- Does NOT persist capability state across runtime restarts — capability is always recomputed from fresh measurements
- Does NOT control hardware parameters such as CPU frequency, power state, or fan speed

---

## MODULE BOUNDARIES

### Inputs
- Initial hardware baseline data written to the `capability` state by the Hardware Profiler (HW-05) at system startup, including core count, total RAM, GPU presence and VRAM, storage type and capacity, and OS platform characteristics
- Continuous `cpu_metrics` observations from HW-01 CPU Monitor, including utilisation percentages, per-core frequency ratios, thread counts, and thermal throttling indicators
- Continuous `memory_metrics` observations from HW-02 Memory Monitor, including used and available RAM fractions, swap activity indicators, and allocation rate trends
- Continuous `storage_metrics` observations from HW-03 Storage Monitor, including used capacity fractions, IOPS, and latency relative to baseline
- Resource pressure notifications delivered through `ResourcePressure` events from the Resource Observer (RT-03)
- User capability override requests communicated through the Workspace Manager (UL-02)

### Outputs
- The `capability` state category written to the State Repository, containing the current capability level, the dimension scores for CPU, memory, storage, GPU, thermal, and energy, the admissible set of execution classes, and the resource budgets for each resource type
- `CapabilityUpdated` events published on the Event Bus for every transition, carrying the previous level, new level, trigger classification (measurement, policy, user override, or configuration change), and a human-readable summary
- Execution envelope available to all consumers through State Repository reads, defining which execution classes are permitted (FULL_PRECISION, STANDARD_PRECISION, MIXED_PRECISION, BATCH_TRAINING, FULL_DATASET, STREAMING, ENSEMBLE, SINGLE_MODEL, GPU_ACCELERATED, MULTI_THREADED, SINGLE_THREADED) and which are restricted at the current level

### Dependencies
- HW-05 Hardware Profiler — supplies initial hardware baseline and recalibration data; writes to `capability` state at startup
- HW-01 CPU Monitor — supplies continuous CPU utilisation, frequency, thread capacity, and thermal measurements via `cpu_metrics`
- HW-02 Memory Monitor — supplies continuous RAM and swap measurements via `memory_metrics`
- HW-03 Storage Monitor — supplies continuous storage capacity and performance measurements via `storage_metrics`
- RT-03 Resource Observer — supplies interpreted resource pressure detection and triggers recalculation cycles

### Dependents
- RT-01 Pipeline Planner — reads capability state to estimate resource feasibility during pipeline construction
- RT-02 Scheduler — reads capability state to determine admissible execution classes and resource budgets for step dispatch
- RT-04 Execution Engine — reads capability state to enforce execution contracts and trigger degradation adaptations
- RT-07 Memory Manager — reads capability state to govern allocation limits and reclamation policies
- KN-01 Rule Engine — reads capability state during feasibility checking for strategy recommendation
- UL-02 Workspace Manager — reads capability state for display in user-facing status indicators

---

## MODULE STATE

### Owned State
- `capability` — the single system-scoped state category that carries the current capability level, per-dimension scores, admissible execution classes, resource budgets, and transition metadata. This category is written exclusively by the Capability Model. The scope is system-wide; every consumer reads the same capability value at any given instant. The category is updated on change only — not on every monitoring tick — to avoid unnecessary state churn.

### Observed State
- `cpu_metrics` — written by HW-01 CPU Monitor; read to extract utilisation, frequency, and thermal indicators for the CPU dimension score
- `memory_metrics` — written by HW-02 Memory Monitor; read to extract available RAM fraction and swap activity for the memory dimension score
- `storage_metrics` — written by HW-03 Storage Monitor; read to extract capacity fraction and performance indicators for the storage dimension score
- `execution_metrics` — written by RT-04 Execution Engine; read to observe whether current workload characteristics affect capability requirements

### Transient State
- Per-dimension capability scores — dimensionless values between 0.0 and 1.0, recomputed during each evaluation cycle and discarded after the capability level is determined. These scores represent the headroom available in each resource dimension.
- Policy evaluation state — hysteresis counters, confirmation tick counts, and dead-band boundary tracking that exist only during an evaluation cycle
- Hardware profile classification — the taxonomic match (e.g., DESKTOP_HIGH, LAPTOP_LOW, SBC) used during initial estimation, retained only until continuous estimation produces the first refined level

### Persistent State
- The Capability Model does not own any persistent state. Capability is always recomputed at system startup from fresh hardware measurements. No capability data survives a runtime restart. This design ensures that capability always reflects the current hardware environment, including any changes that occurred while the runtime was stopped.

### State Guarantees
- Monotonic versioning: every write to `capability` increments the version counter; no version is ever decremented or reused
- Atomic transitions: the `capability` state is written atomically — all fields (level, scores, execution classes, budgets, trigger metadata) are updated in a single atomic operation; no observer ever sees a partially written capability state
- Single writer: the Capability Model is the sole primary writer of the `capability` category; no other subsystem may write to it, per INV-ST-002
- Change-only updates: capability is written only when the level actually changes or when a significant metric shift warrants a budget recalibration; idle ticks produce no state writes
- System-scoped consistency: because capability is a single category read by all consumers, every subsystem observes exactly the same capability level at any instant, eliminating conflicting interpretations of hardware capacity

---

## MODULE EVENTS

### Produced Events
- `CapabilityUpdated` — published on every capability transition (upgrade, downgrade, or user override). The event carries the previous capability level, the new capability level, the trigger classification (measurement_crossing, cumulative_degradation, configuration_change, or user_override), and a human-readable summary describing the cause and expected impact. The event payload is limited to 256 bytes per INV-CM-003; detailed transition data is written to the `capability` state category in the State Repository. Subscribers include the Scheduler, Pipeline Planner, Execution Engine, Memory Manager, and Workspace Manager.

### Consumed Events
- `ResourcePressure` — consumed from RT-03 Resource Observer when a hardware metric crosses a defined threshold. Receipt of this event initiates an evaluation cycle: the Capability Model reads the latest hardware metrics from the State Repository, recomputes dimension scores, and determines whether a capability transition is warranted. The event is observational (INV-RS-004); the Capability Model decides autonomously how to respond.
- `HardwareChanged` — consumed from HW-05 Hardware Profiler when a hardware configuration change is detected (e.g., GPU hotplug, RAM change, power state transition). This event triggers an immediate evaluation cycle without waiting for hysteresis confirmation, because configuration changes are considered authoritative.

### Event Guarantees
- At-most-once delivery per INV-CM-004: the Capability Model does not assume that every `ResourcePressure` or `HardwareChanged` event will be delivered. It cross-verifies by reading the latest state from the State Repository during its evaluation cycle.
- Throttled publication: `CapabilityUpdated` events are published at most once per evaluation cycle. Rapid consecutive transitions (which hysteresis prevents in normal operation) are collapsed into a single event.
- Event payload contains identifiers only: the actual capability state data is stored in the State Repository; the event carries only the version identifier and minimal context per INV-CM-003.

---

## MODULE CONTRACTS

### Runtime Contracts
- The Capability Model completes every evaluation cycle within a bounded time window that is a fraction of the Resource Observer's monitoring tick interval, ensuring that capability estimation does not become a scheduling bottleneck
- The model produces a deterministic capability level for any given set of hardware measurements — same inputs always yield same level, supporting the system-wide determinism invariant INV-DT-001
- The model never transitions capability levels without applying the hysteresis policy; a single transient metric spike is never sufficient to trigger a downgrade or upgrade
- The model respects user capability overrides: when an override is active, autonomous upgrade beyond the overridden level is suspended; the model publishes a notification explaining the override and its effect

### Quality Contracts
- Capability estimation is accurate within the measurement tolerances defined in the Resource Model: CPU utilisation within 5 percentage points, RAM within 2 percent, storage capacity exact, GPU presence definitive
- Initial estimation completes within the startup calibration window, bounded to ensure the runtime begins admitting workloads within a predictable time from launch
- Continuous estimation adds no more than 1 percent CPU overhead per evaluation cycle, staying within the observation overhead budget defined in RESOURCE_MODEL.md Section 3.3
- The model never oscillates between levels due to measurement noise — hysteresis dead bands and confirmation windows guarantee stability

### Failure Contracts
- If hardware metrics are stale (no update from a monitor within two observation cycles), the Capability Model continues using the most recent valid measurements and flags the dimension as stale; no transition is initiated based on stale data
- If all hardware metrics are simultaneously unavailable, the model retains the last known capability level and publishes a warning notification; the runtime continues at the existing level until a monitor recovers or the user intervenes
- On initial estimation failure (Hardware Profiler unable to collect baseline data), the model defaults to MINIMAL capability — the safest assumption — and publishes a notification explaining that capability estimation was incomplete
- The model never transitions to a capability level higher than what the weakest dimension score supports; the conservative weakest-link rule prevents over-admission

### Interaction Contracts
- All communication with dependents occurs through the State Repository and Event Bus per INV-CM-001 and INV-CM-002; no direct calls to or from the Capability Model are permitted
- The Capability Model reads hardware metrics from the State Repository during its evaluation cycle; it does not query hardware monitors directly
- The model writes `capability` state before publishing `CapabilityUpdated` events, ensuring that subscribers that read state in response to the event see the current capability, not a stale version
- The model observes the one-primary-writer rule (INV-ST-002) — no other subsystem writes to the `capability` category

---

## MODULE LIFECYCLE

### Initialization
- **Startup precondition:** The Hardware Profiler (HW-05) has completed its initial hardware scan and written baseline data to the `capability` state category
- **Sequence:** (1) Read initial baseline from `capability` state written by Hardware Profiler; (2) Assign a provisional hardware profile from the taxonomy (DESKTOP_HIGH, DESKTOP_STANDARD, LAPTOP_STANDARD, LAPTOP_LOW, NETBOOK, SBC, MOBILE); (3) Map the profile to an initial capability estimate; (4) Wait for calibration phase completion (short CPU, memory, storage, and GPU benchmarks); (5) If calibration deviates from profile expectations, adjust the initial estimate; (6) Write the final initial capability level to `capability` state; (7) Publish the first `CapabilityUpdated` event
- **Error handling:** If calibration fails entirely (e.g., benchmark probes return no data), default to MINIMAL capability; publish a notification that the runtime is operating at minimum capability due to incomplete calibration

### Active
- In steady-state operation, the Capability Model is driven by evaluation cycles triggered by `ResourcePressure` or `HardwareChanged` events. Between triggers, the model is quiescent — it does not poll metrics or recompute levels. On receiving a trigger event, the model reads the latest hardware metrics from the State Repository, computes per-dimension scores, applies the weakest-link aggregation to determine the candidate level, checks hysteresis conditions (confirmation window, dead band), and if a transition is warranted, writes the new capability state and publishes `CapabilityUpdated`. The model also responds to user override requests by immediately transitioning to the specified level and suspending autonomous upgrades.

### Paused
- When the Execution Engine enters PAUSED state, the Capability Model ceases evaluation cycles. No transitions are initiated during pause. The model retains the last known capability level and continues to accept and record incoming `ResourcePressure` and `HardwareChanged` events but defers evaluation until the runtime resumes. This prevents capability transitions from occurring while the system is suspended.

### Recovery
- After a checkpoint restoration, the Capability Model does NOT restore capability from the checkpoint — capability is always recomputed from current hardware measurements. The model immediately performs an abbreviated initialisation: it reads the latest hardware metrics from the State Repository (which are not checkpointed and reflect current conditions), computes the capability level, and publishes a `CapabilityUpdated` event. This ensures that recovery always operates against the actual current hardware capacity, not stale pre-failure measurements.

### Shutdown
- **Cleanup sequence:** (1) The Capability Model releases its subscription to `ResourcePressure` and `HardwareChanged` events on the Event Bus; (2) Any in-progress evaluation cycle is allowed to complete or is aborted at a safe point; (3) No final capability write is performed — the last written `capability` state persists in the State Repository for diagnostic access but is not used on next startup; (4) The model signals readiness for shutdown to the kernel
- **Postcondition:** The capability state category contains the most recent capability level but is marked as stale; all transient state (dimension scores, hysteresis counters) is lost

---

## MODULE QUALITY

### Performance Expectations
- Evaluation cycle latency: under 5 milliseconds from trigger receipt to capability decision, ensuring that capability transitions do not delay pipeline dispatch
- State write latency: under 1 millisecond for atomic `capability` state writes
- Event publication latency: under 1 millisecond for `CapabilityUpdated` events
- CPU overhead: less than 1 percent of a single core per evaluation cycle (observation overhead budget per RESOURCE_MODEL.md Section 3.3)
- Memory footprint: only the current capability state and a small set of per-dimension score accumulators are retained; no large caches or historical buffers

### Reliability
- Deterministic mapping: given identical measurement inputs, the model always produces the identical capability level — supporting the system-wide determinism invariant INV-DT-001
- Hysteresis guarantees: no transition occurs without satisfying the confirmation window and dead-band requirements; oscillatory behaviour is architecturally prevented
- Weakest-link conservatism: the capability level is determined by the minimum dimension score across all resources, ensuring that no workload is admitted that could exceed any resource constraint
- Override integrity: when a user override is active, the model reliably suspends autonomous upgrades; the override is maintained until explicitly cancelled by the user

### Recoverability
- Time to recover after startup: bounded by the calibration phase duration; the model provides a provisional capability level within milliseconds of baseline data availability
- Time to recover after runtime resume: immediate evaluation completes within a single monitoring tick; capability is available before the first post-resume step is dispatched
- State fidelity after recovery: capability is always recomputed from current measurements, guaranteeing that post-recovery capability accurately reflects current hardware conditions

### Observability
- The `capability` state category is readable by any subsystem at any time, providing full transparency into the current capability level, per-dimension scores, and admissible execution classes
- Every capability transition is observable through the `CapabilityUpdated` event, which carries the previous level, new level, trigger, and a human-readable summary
- The capability state can be inspected by the user through the Workspace Manager, providing a compact representation of the runtime's operational posture

### Explainability
- Every capability transition is accompanied by a human-readable summary that describes the cause (which metric crossed which threshold, or that the user requested an override), the effect (which execution classes are now available or restricted), and the expected impact on workload execution
- The model can produce a plain-language description of the current capability level and the resource dimensions that are constraining it
- All transitions are recorded in the decision log with full context, enabling post-hoc audit and explanation generation by the Runtime Explanation Generator (RT-09)

### Extensibility
- New capability levels can be added by defining additional thresholds within the existing four-level hierarchy; no architectural change is required because the evaluation logic is parameterized by threshold tables
- New hardware profiles can be added to the taxonomy without modifying the estimation algorithm
- New resource dimensions can be incorporated by adding a new dimension score calculation and including it in the weakest-link aggregation
- The adaptive policy rules (hysteresis windows, dead-band widths, evaluation frequencies) are configurable parameters, not hard-coded logic

---

## MODULE FAILURE MODEL

### Failure Types
- **Stale input data:** One or more hardware monitors (HW-01 through HW-04) fail to update their state categories within the expected interval, causing evaluation to proceed on stale measurements
- **Out-of-range metrics:** A hardware monitor reports a metric value outside its defined valid range (e.g., CPU utilisation exceeding 100 percent)
- **Monitor unresponsive:** A hardware monitor fails entirely and ceases writing to the State Repository for an extended period (beyond the escalation threshold of five observation cycles)
- **Complete observation failure:** All hardware monitors fail simultaneously, leaving the Capability Model with no current measurements
- **Contradictory measurements:** Different monitors report conflicting values that cannot be reconciled (e.g., temperature sensor data vs. frequency-based thermal estimate)

### Detection
- Stale input: detected by comparing the timestamp of the most recent write to each hardware metrics category against the current time and the defined staleness threshold (two observation cycles)
- Out-of-range metrics: detected during dimension score computation — values outside the valid range produce an undefined score and trigger a diagnostic log entry
- Monitor unresponsive: detected when staleness persists beyond five observation cycles; escalation threshold is reached
- Complete observation failure: detected when all input categories are simultaneously stale
- Contradictory measurements: detected by cross-dimensional consistency checks during score computation

### Mitigation
- Stale input: the model uses the most recent valid measurement and flags the dimension as stale in the capability state; no transition is initiated based on stale data
- Out-of-range metrics: the offending value is discarded and replaced with the most recent valid value; three consecutive out-of-range readings from the same monitor trigger a `FailureDetected` event publication
- Monitor unresponsive: the affected dimension is excluded from the weakest-link calculation, and the capability level is determined from remaining dimensions; the capability state flags the dimension as unobserved
- Contradictory measurements: the model uses the more conservative measurement (the one that would produce a lower capability level), ensuring safety over optimism

### Escalation
- If a hardware monitor remains unresponsive for five observation cycles, the Capability Model publishes a `FailureDetected` event with severity DEGRADABLE, identifying the unresponsive monitor and the affected dimension
- If complete observation failure occurs, the model freezes the current capability level, publishes a `FailureDetected` event with severity FATAL, and the runtime kernel initiates the resource-blind mode protocol (RESOURCE_MODEL.md Section 3.5): budgets are frozen, no new workloads are admitted, and the user is notified
- All escalations are logged in the decision log with full context: failure type, affected dimensions, detection time, and action taken

### Recovery
- Stale input recovers automatically when the affected monitor resumes writing to the State Repository; the model detects the fresh write on the next evaluation cycle and clears the stale flag
- Out-of-range recovery occurs when three consecutive valid readings are received from the previously erring monitor
- Unresponsive monitor recovery requires runtime recovery procedures: the Recovery Manager may restart the failed monitor subsystem and verify that it is writing correct values before the Capability Model clears the unobserved flag
- Complete observation failure recovers through the runtime's resource-blind mode recovery procedure (RESOURCE_MODEL.md Section 3.5): the kernel resumes normal monitoring after at least one monitor recovers and produces three consecutive valid observations

---

## MODULE EXTENSIBILITY

### Extension Points
- **Threshold parameterisation:** All capability level boundaries, hysteresis confirmation windows, dead-band widths, and evaluation frequencies are externally configurable parameters, allowing the model to be tuned for different deployment contexts without code changes
- **Hardware profile taxonomy:** New hardware profiles can be added to the classification table; the initial estimation logic maps profiles to capability levels through a configurable mapping table
- **Dimension scoring functions:** Each resource dimension (CPU, memory, storage, GPU, thermal, energy) has an independent scoring function that maps raw metrics to a 0.0–1.0 score; new dimensions can be added by defining a new scoring function and including it in the weakest-link aggregation
- **Capability override rules:** The override mechanism can be extended to support scheduled overrides (e.g., "reduce to LIMITED at 6 PM") or conditional overrides (e.g., "reduce to MINIMAL if on battery") through additional policy rules

### Customization Rules
- All extension points are parameterized through configuration data, not code changes — no source modification is required to add profiles, adjust thresholds, or define new scoring functions
- Extensions must preserve the monotonic hierarchy: every added level must be strictly greater than the next lower level and strictly less than the next higher level; the superset property must be maintained
- New dimension scores must produce values in the 0.0–1.0 range to be compatible with the weakest-link aggregation
- Extensions that affect capability transition policies must not disable or bypass the hysteresis mechanism — oscillation prevention is a non-negotiable architectural invariant

### Future Evolution
- Addition of new resource dimensions such as network bandwidth (for future online operation) or specialized accelerator compute (for NPU/TPU support)
- Expansion of the profile taxonomy to cover emerging hardware categories (e.g., AI-accelerator-equipped laptops, automotive-grade embedded systems)
- Refinement of dimension scoring functions to incorporate machine-learning-based prediction of resource availability trends rather than simple threshold crossings
- Introduction of multi-tenant capability partitioning for future scenarios where the runtime shares resources with other primary workloads

---

## MODULE TESTABILITY

### Verification Objectives
- The model correctly maps every valid combination of dimension scores to the expected capability level
- Hysteresis policies prevent transitions on transient threshold crossings and allow transitions on sustained crossings
- The weakest-link aggregation correctly identifies the constraining dimension and produces the corresponding level
- User override requests are honoured, and autonomous upgrade is correctly suspended while the override is active
- Stale input, out-of-range metrics, and unresponsive monitors are handled without producing an incorrect capability level
- The model produces deterministic outputs for identical inputs across repeated evaluations

### Acceptance Criteria
- Given a defined set of dimension scores, the capability level matches the expected level according to the threshold table
- A single transient threshold crossing (one tick above the boundary) does not trigger a transition regardless of direction (upgrade or downgrade)
- A sustained threshold crossing (confirmation window satisfied) triggers the expected transition
- When a user override to a lower level is active, the model does not upgrade beyond that level even if dimension scores would support a higher level
- When all hardware metrics are within FULL thresholds, the capability level is FULL
- When any single dimension score falls below the LIMITED threshold, the capability level is MINIMAL regardless of other dimension scores

### Observable Behaviors
- The `capability` state category can be inspected at any time to verify the current level, per-dimension scores, and transition metadata
- The `CapabilityUpdated` event payload can be verified to contain the correct previous level, new level, and trigger
- Decision log entries record every evaluation cycle, including whether a transition was initiated or suppressed by hysteresis
- The model's response to injected stale or out-of-range metric values can be observed through the staleness flags in the capability state and the publication of `FailureDetected` events

### Runtime Validation
- The model cross-checks its output by verifying that the determined capability level does not exceed any dimension's supported level (self-consistency check)
- The Resource Observer (RT-03) independently monitors resource metrics and compares its pressure detections against the capability level; a mismatch (e.g., CRITICAL pressure at FULL capability) triggers an alert
- The State Repository enforces the one-primary-writer rule for the `capability` category, catching any inadvertent writes from non-owner subsystems

---

## MODULE TRACEABILITY

### Architecture Source
- SAS v1.0, ARCHITECTURE.md Section 4.1 (Hardware Layer subsystem catalog), Section 8 (State ownership and transitions)
- CAPABILITY_MODEL.md Sections 1–9 (full capability model specification)
- REFINEMENT_04_HARDWARE_LAYER.md Section 3.2 (Capability Model specification)

### Blueprint Source
- SBRC v1.0, SYSTEM_BLUEPRINT_SUMMARY.md Section 6 (State categories — `capability` owned by Capability Model), Section 9 (Runtime lifecycle — degradation transitions), Section 11 (Architectural guarantees — resource contracts)
- STATE_FLOW.md Section 3 (State categories — `capability` scope and writer ownership), Section 5.2 (Capability Model state transitions)
- EVENT_MODEL.md Section 4.3 (`CapabilityUpdated` event specification)

### Runtime Source
- RESOURCE_MODEL.md Section 2 (Resource types and pressure levels — defines the thresholds and budgets that the Capability Model uses)
- RUNTIME_INVARIANTS.md INV-RS-001 through INV-RS-004 (Resource invariants — observation purity, degradation ordering, strategy preservation, observational events)
- STATE_MACHINE.md Section 3.4 (Resource Observer state machine — escalation and notification states that drive Capability Model evaluation cycles)

### Research Objectives
- Research Contribution 2: Hardware-Aware Execution Strategy — the Capability Model is the enabling mechanism that translates hardware measurements into execution envelopes, directly fulfilling this research contribution
- Research Contribution 6: State-Preserving Execution Model — the `capability` state category, as a system-scoped, deterministically computed state, contributes to the state-preserving execution paradigm

### Quality Attributes
- Reliability — deterministic capability mapping directly supports the determinism guarantee (QA-RL-01)
- Recoverability — recomputation of capability on every startup and after recovery eliminates stale-capability failure modes (QA-RC-01)
- Transparency — observable capability state and published transition events support the transparency guarantee (QA-TR-01)
- Portability — the capability level abstraction insulates all higher-layer subsystems from hardware heterogeneity, supporting the portability guarantee (QA-PO-01)
