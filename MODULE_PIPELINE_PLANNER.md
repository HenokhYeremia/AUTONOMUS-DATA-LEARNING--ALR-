# MODULE: Pipeline Planner (RT-01)

## MODULE OVERVIEW
### Purpose
Decompose a selected learning strategy into an ordered sequence of executable pipeline steps — each with explicit input/output contracts and a checkpoint placement plan — bridging the Knowledge Layer's strategic decisions and the Runtime Layer's execution infrastructure.

### Scope
Covers pipeline step decomposition, contract assignment (expected input schema, output schema per step), checkpoint placement, and dependency ordering. Does not include step execution, scheduling, or resource allocation (delegated to Scheduler and Execution Engine).

### Responsibilities
1. Accept a selected strategy identifier from the consumer (typically after user selection).
2. Retrieve the strategy blueprint from the Knowledge Layer's strategy definitions.
3. Decompose the strategy into a linearly ordered sequence of pipeline steps.
4. Assign each step an input contract (expected schema/format) and an output contract (produced schema/format).
5. Design a checkpoint placement plan (which steps produce checkpointable intermediate artefacts).
6. Produce a validated `Pipeline` record containing all steps, contracts, and checkpoint metadata.
7. Expose the pipeline record synchronously to the Scheduler and Execution Engine.
8. Validate that the pipeline is well-formed (no missing contracts, no circular dependencies, valid ordering).

### Non-Responsibilities
1. Execute any pipeline step (delegated to Execution Engine).
2. Schedule step execution or allocate compute resources (delegated to Scheduler).
3. Generate or rank strategies (delegated to Recommendation Engine).
4. Persist pipeline definitions across sessions (owned state is session + checkpoint scoped).
5. Monitor or observe runtime step execution (delegated to Runtime Observability).

---

## MODULE BOUNDARIES
### Inputs
- Selected strategy identifier (strategy ID chosen by the user or system after recommendation).
- Strategy blueprint definitions (from Knowledge Layer strategy catalogue).
- Capability constraints (optional, from Capability Model) — used to decide checkpoint placement granularity.

### Outputs
- `Pipeline` record — containing: ordered step list, per-step input/output contracts, checkpoint placement plan, pipeline version identifier.
- `PipelineGenerated` event (published to event bus).

### Dependencies
- **Recommendation Engine (KE-04, KE-05)** — supplies the final selected strategy identifier and its score context.
- **Strategy Catalogue** (internal to Knowledge Layer) — stores the blueprint definitions for each strategy.

### Dependents
- **Scheduler (RT-02)** — consumes the `Pipeline` record and `PipelineGenerated` event to begin step scheduling.
- **Execution Engine (RT-03)** — receives scheduled steps for actual execution.

---

## MODULE STATE
### Owned State
- `pipeline` — a `Pipeline` record for the current session, containing: `pipeline_id`, `strategy_id`, `steps[]`, `contracts{}`, `checkpoint_plan`, `version`, `generated_at`.
- `checkpoint_plan` — embedded within the pipeline; lists step indices where intermediate state should be persisted for recovery.

### Observed State
- Strategy blueprint definitions (read-only reference from Strategy Catalogue).
- Capability constraints (read-only reference from Capability Model, optional).

### Transient State
- Intermediate decomposition graph during step-ordering resolution.
- Validation result artifacts during well-formedness checking.

### Persistent State
- None. The `pipeline` record is session-scoped and discarded at session end. Checkpoint data itself is persisted by the Execution Engine, not by this module.

### State Guarantees
- The `pipeline` record is immutable once generated and validated for a given session.
- A new strategy selection overwrites the previous `pipeline` atomically.
- The pipeline is guaranteed to be well-formed (validated before exposure).

---

## MODULE EVENTS
### Produced Events
- `PipelineGenerated` — payload: `{ pipeline_id, strategy_id, step_count, version }`. Published after successful generation and validation.
- `PipelineGenerationFailed` — payload: `{ strategy_id, reason }`. Published on validation failure or blueprint retrieval error.

### Consumed Events
- `StrategySelected` (from the user interface or orchestrator) — triggers pipeline generation.
- `SessionEnded` — triggers owned-state cleanup.

### Event Guarantees
- `PipelineGenerated` is published at most once per strategy selection (idempotent producer).
- `PipelineGenerationFailed` is published only when generation cannot complete; the module remains in a clean state (no partial pipeline).
- Events are published synchronously before the pipeline is exposed to dependents.

---

## MODULE CONTRACTS
### Runtime Contracts
- Pipeline decomposition and validation for a strategy with up to 20 steps completes within 300 ms.
- Memory footprint of owned state does not exceed 2 MB per session.

### Quality Contracts
- Every generated pipeline is a Directed Acyclic Graph (DAG) with exactly one valid topological ordering (linear sequence guaranteed by strategy blueprint).
- Every step has exactly one input contract and one output contract defined.
- Checkpoint placement covers at minimum the first step and every step that produces an artefact exceeding 10 MB estimated size.

### Failure Contracts
- If the strategy identifier does not match any known blueprint, a `PipelineGenerationFailed` event is published and the module returns a clear error message — no pipeline is produced.
- If validation fails (missing contract, circular dependency), the module publishes a failure event and logs the specific violation; the previous pipeline (if any) is preserved.

### Interaction Contracts
- The consumer calls a synchronous `generatePipeline(strategyId)` method; the module guarantees a response within the runtime contract.
- The Scheduler calls `getPipeline()` to read the current pipeline record; this call is guaranteed to return the latest successfully generated pipeline or null if none exists.

---

## MODULE LIFECYCLE
### Initialization
- Load strategy blueprint catalogue references.
- Register consumer callback for `StrategySelected`.
- Emit `ModuleInitialized` log signal.

### Active
- On `StrategySelected`: retrieve blueprint, decompose into steps, assign contracts, place checkpoints, validate well-formedness, publish `PipelineGenerated`, store pipeline in owned state.
- Serve synchronous `generatePipeline()` and `getPipeline()` calls.

### Paused
- Incoming `StrategySelected` events are queued but not processed.
- `getPipeline()` still returns the last valid pipeline record.
- No new `PipelineGenerated` events are published.

### Recovery
- On restart after crash: owned state is lost (session-scoped, no persistence). The orchestrator must re-issue the `StrategySelected` event.
- On blueprint retrieval failure (catalogue unavailable): retry once with exponential back-off (100 ms, 200 ms max); if still unavailable, publish `PipelineGenerationFailed`.

### Shutdown
- Release `pipeline` record.
- Unregister event callbacks.
- Emit `ModuleShutdown` log signal.

---

## MODULE QUALITY
### Performance Expectations
- Decomposition + validation ≤ 300 ms for ≤ 20 steps (P99).
- Memory ≤ 2 MB per session.

### Reliability
- Deterministic decomposition: same strategy ID always produces the same pipeline (same step order, same contracts, same checkpoint plan).
- Well-formedness validation catches missing contracts, duplicate step IDs, and ordering violations before exposure.

### Recoverability
- Crash recovery requires re-selection of the strategy (no persisted pipeline to restore).
- Blueprint retrieval retry with back-off before failure event.

### Observability
- Log every pipeline generation: pipeline_id, strategy_id, step count, wall-clock duration.
- Log every validation failure with specific violation details.
- Expose current pipeline record via a debug endpoint.
- Emit structured events (`PipelineGenerated`, `PipelineGenerationFailed`) to the event bus.

### Explainability
- The pipeline record includes a `version` field and `generated_at` timestamp for audit traceability.
- Each step's input/output contract is explicitly documented, enabling downstream modules to understand data flow.

### Extensibility
- New strategy blueprints can be added to the catalogue without code changes in this module.
- Contract validation rules can be extended by adding new validators to the validation pipeline.

---

## MODULE FAILURE MODEL
### Failure Types
- **Blueprint not found**: strategy identifier does not match any entry in the catalogue.
- **Contract validation failure**: a step is missing an input or output contract, or a contract references an undefined schema.
- **Blueprint structural error**: the blueprint definition contains a circular dependency or invalid step ordering.
- **Catalogue unavailability**: the strategy catalogue is unreachable or returns an error.

### Detection
- Blueprint lookup returns a not-found response.
- Validation iterates all steps and checks contracts against a known schema registry; missing or mismatched entries are flagged.
- Blueprint DAG is checked for cycles using a topological sort algorithm.
- Catalogue calls use a synchronous timeout (500 ms).

### Mitigation
- Blueprint not found: publish `PipelineGenerationFailed` with a clear error message; preserve the previous pipeline.
- Validation failure: publish `PipelineGenerationFailed` with specific violation details; preserve the previous pipeline.
- Catalogue unavailability: retry once with back-off; if still unavailable, publish failure event.

### Escalation
- If three consecutive `StrategySelected` events result in `PipelineGenerationFailed` for the same strategy ID, escalate to the orchestrating agent with the accumulated failure details.
- If the catalogue is unavailable for more than 10 seconds, escalate with an infrastructure alert.

### Recovery
- After a blueprint-not-found error is resolved (blueprint added to catalogue), the next `StrategySelected` event for that ID proceeds normally.
- After a validation error is corrected in the blueprint definition, no module restart is needed; the next generation attempt uses the updated blueprint.

---

## MODULE EXTENSIBILITY
### Extension Points
- **Step decomposer plugin**: register a custom decomposer for a strategy family by implementing `IStepDecomposer { decompose(blueprint, capabilities) → Step[] }`.
- **Contract validator plugin**: register additional validation rules by implementing `IContractValidator { validate(step, schemaRegistry) → ValidationResult }`.

### Customization Rules
- Decomposers must return steps that collectively cover all work described in the blueprint; they must not omit or duplicate functional units.
- Validators must not modify steps or contracts; they return a pass/fail result.

### Future Evolution
- Support for conditional branching in pipelines (beyond purely linear sequences) via blueprint annotations and decomposer updates.
- Dynamic checkpoint placement based on runtime resource availability (fed from Capability Model).
- Pipeline caching across sessions for identical strategy selections in identical contexts.

---

## MODULE TESTABILITY
### Verification Objectives
- Decomposition of a known strategy blueprint produces the expected step sequence, contracts, and checkpoint plan.
- Validation correctly rejects blueprints with missing contracts, circular dependencies, and duplicate step IDs.
- Unknown strategy identifiers produce a `PipelineGenerationFailed` event and no pipeline record.
- The pipeline record matches the published `PipelineGenerated` event payload.

### Acceptance Criteria
- For a given strategy blueprint, the generated pipeline contains the exact step count, step names, and ordering defined in the blueprint.
- A blueprint with a missing output contract on step 3 causes validation to fail with an error citing step 3.
- Calling `generatePipeline("nonexistent_id")` yields a `PipelineGenerationFailed` event and `getPipeline()` returns the previous pipeline (or null).
- The `PipelineGenerated` event's `step_count` field matches the actual step count in the pipeline record.

### Observable Behaviors
- `getPipeline()` returns the current pipeline record synchronously (or null).
- `generatePipeline(strategyId)` returns the pipeline record on success, or throws a descriptive error on failure.
- Validation results are logged with step-level detail.

### Runtime Validation
- Pre-condition: `strategyId` is a non-null, non-empty string that matches a known blueprint key.
- Post-condition: the returned pipeline record has a non-empty `steps` array, every step has both `input_contract` and `output_contract`, and the `checkpoint_plan` lists at least one step index.
- Invariant: the pipeline record version matches the blueprint version at generation time.

---

## MODULE TRACEABILITY
### Architecture Source
- Runtime module RT-01 (Pipeline Planner) as defined in the architecture specification, serving as the bridge between the Knowledge Layer (KE modules) and the Runtime Layer (RT-02, RT-03).

### Blueprint Source
- Blueprint section "Pipeline Decomposition Service" and "Contract Assignment" describing step decomposition and contract assignment rules.

### Runtime Source
- Logged pipeline generation cycles, published `PipelineGenerated` events, and debug snapshots of the pipeline record during active sessions.

### Research Objectives
- RQ-7: How does pipeline granularity (number of steps) affect execution reliability and recovery speed?
- RQ-8: What checkpoint placement strategies minimize re-execution cost on failure?

### Quality Attributes
- Performance (≤ 300 ms), Reliability (deterministic decomposition), Recoverability (retry on catalogue failure), Observability (structured events and logging), Explainability (explicit contracts and versioning), Extensibility (pluggable decomposers and validators).
