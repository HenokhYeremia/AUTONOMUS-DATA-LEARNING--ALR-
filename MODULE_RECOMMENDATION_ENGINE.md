# MODULE: Recommendation Engine (KE-04, KE-05)

## MODULE OVERVIEW
### Purpose
Evaluate candidate strategies across multiple quality dimensions and produce a ranked, tiered recommendation set so downstream modules can select the most suitable strategy for the current learning context.

### Scope
Covers multi-dimensional scoring, normalization, tier assignment (Recommended / Alternative / Available), and decay-aware re-ranking within a single user session. Does not include strategy generation, explanation text, or runtime scheduling.

### Responsibilities
1. Receive candidate strategies from the Rule Evaluator.
2. Score each strategy across five dimensions: Performance, Interpretability, Educational Value, Resource Efficiency, and Robustness.
3. Normalize dimension scores into a composite signal per strategy.
4. Rank strategies into three tiers — Recommended, Alternative, Available — based on configurable thresholds.
5. Maintain a session-scoped ordered list of ranked strategies with score vectors.
6. Expose the ranked list on request to dependents (Explanation Generator, Pipeline Planner).
7. Apply decay or re-ranking when the Dataset Profiler signals a data-distribution shift within the session.
8. Log scoring telemetry for observability and post-session analysis.

### Non-Responsibilities
1. Generate or modify candidate strategies (delegated to Rule Evaluator).
2. Produce human-readable explanation text (delegated to Explanation Generator).
3. Execute or schedule any strategy step (delegated to Runtime Layer).
4. Persist ranked results across sessions (session-scoped owned state only).
5. Evaluate strategies outside the five defined dimensions.

---

## MODULE BOUNDARIES
### Inputs
- Candidate strategy list (from Rule Evaluator).
- Dataset profile metadata (from Dataset Profiler) — cardinality, missing-rate, feature-types, size-estimate.
- Capability bounds (from Capability Model) — max-memory, max-latency, supported-hardware.
- Dimension weight configuration (user or system prefs).
- Tier threshold configuration (cut-off scores for Recommended / Alternative / Available).

### Outputs
- `ranked_strategies` — ordered list of strategy IDs with per-dimension score vectors and assigned tier.
- Scoring telemetry events (logged, not published externally).

### Dependencies
- **Rule Evaluator** — supplies the candidate strategy list.
- **Dataset Profiler** — provides dataset characteristics needed for Resource Efficiency and Robustness scoring.
- **Capability Model** — supplies hardware/resource boundaries that constrain dimension scoring.

### Dependents
- **Explanation Generator (KE-06)** — consumes `ranked_strategies` to produce pre-execution explanations.
- **Pipeline Planner (RT-01)** — consumes the selected strategy to decompose into pipeline steps.

---

## MODULE STATE
### Owned State
- `score_vectors` — a mapping `{ strategy_id → { dimension → score } }`, held in memory for the current session.
- `ranked_strategies` — an ordered list of `{ strategy_id, tier, rank, score_vector }` for the current session.

### Observed State
- Dataset profile metadata (read-only reference from Dataset Profiler).
- Capability bounds (read-only reference from Capability Model).

### Transient State
- Intermediate normalization factors and dimension weight aggregates during scoring.
- Decay-adjustment delta computed on re-ranking trigger.

### Persistent State
- None. All owned state is session-scoped and discarded at session end.

### State Guarantees
- `score_vectors` and `ranked_strategies` are always consistent within a single scoring cycle.
- A re-ranking operation is atomic from the consumer's perspective — dependents never see a partially re-ranked list.
- State is never shared across sessions.

---

## MODULE EVENTS
### Produced Events
- None published to an event bus. Scoring telemetry is written to a log stream for observability.

### Consumed Events
- `DataDistributionChanged` (from Dataset Profiler) — triggers re-ranking in the active session.
- `SessionEnded` — triggers owned-state cleanup.

### Event Guarantees
- Re-ranking is idempotent: repeated distribution-change signals produce the same final ranking if no other inputs changed.
- Event processing is best-effort; a missed `DataDistributionChanged` does not corrupt state, it merely delays re-ranking.

---

## MODULE CONTRACTS
### Runtime Contracts
- Scoring and ranking of up to 50 candidate strategies completes within 500 ms wall-clock time.
- Memory footprint of owned state does not exceed 10 MB per session.

### Quality Contracts
- Tier placement is deterministic for identical input sets and configuration.
- No strategy receives a score outside [0.0, 1.0] on any dimension.

### Failure Contracts
- If the Rule Evaluator supplies an empty candidate list, the module returns an empty `ranked_strategies` list (no error).
- If any dependency is unreachable, the module fails open with a logged warning and returns the last stable ranking, if available, or an empty list.

### Interaction Contracts
- Dependents call a synchronous `getRankedStrategies()` accessor; the module guarantees a response within the runtime contract.
- All inputs are validated at the boundary — malformed strategy IDs or out-of-range weights are rejected with a logged validation error.

---

## MODULE LIFECYCLE
### Initialization
- Load dimension weight configuration and tier thresholds.
- Register consumer callbacks for `DataDistributionChanged` and `SessionEnded`.
- Allocate empty `score_vectors` and `ranked_strategies` maps.
- Emit `ModuleInitialized` log signal.

### Active
- Await candidate strategies from Rule Evaluator.
- On receipt: score, normalize, rank, and populate owned state.
- Serve `getRankedStrategies()` calls from dependents.
- On `DataDistributionChanged`: re-score affected dimensions and re-rank.

### Paused
- Stop accepting new scoring requests; queued requests are held.
- Dependents still read the last stable `ranked_strategies`.
- Re-ranking signals are queued but not processed.

### Recovery
- On restart after crash: owned state is lost (session-scoped, no persistence). Dependents are notified of state reset and must re-trigger scoring.
- On dependency timeout: retry once with exponential back-off (100 ms, 200 ms max); if still unavailable, apply failure contract.

### Shutdown
- Release `score_vectors` and `ranked_strategies`.
- Unregister event callbacks.
- Emit `ModuleShutdown` log signal.

---

## MODULE QUALITY
### Performance Expectations
- Scoring + ranking ≤ 500 ms for ≤ 50 strategies (P99).
- Memory ≤ 10 MB per session.

### Reliability
- Deterministic scoring for identical inputs.
- Idempotent re-ranking.
- Empty-list tolerance.

### Recoverability
- Crash recovery returns to clean session state (empty); no persistent state to restore.
- Dependency retry with back-off before failing open.

### Observability
- Log every scoring cycle: count of strategies, top-tier strategy ID, wall-clock duration.
- Log every re-ranking trigger with cause.
- Expose live `ranked_strategies` snapshot via a debug endpoint.

### Explainability
- Score vectors are exposed per strategy so the Explanation Generator can trace why a strategy received its tier.
- Dimension weight configuration is readable and logged on initialization.

### Extensibility
- New scoring dimensions can be added by registering a new scorer plugin at the configured extension point.
- Tier thresholds and dimension weights are externally configurable without code changes.

---

## MODULE FAILURE MODEL
### Failure Types
- **Dependency unavailability**: Dataset Profiler or Capability Model does not respond.
- **Malformed input**: Strategy list contains invalid IDs or out-of-range weights.
- **Scoring overflow**: Arithmetic overflow during normalization (theoretical on extreme inputs).
- **Memory exhaustion**: Owned state exceeds allowed 10 MB.

### Detection
- Dependency calls use synchronous timeouts (500 ms).
- Inputs are schema-validated at the boundary.
- Normalization clamps values; overflow is detected via pre-condition checks.
- Memory is monitored via the owning process's allocation tracker.

### Mitigation
- Dependency failure: return last stable ranking or empty list; log warning.
- Malformed input: reject the entire scoring request; log error; do not corrupt existing state.
- Overflow: clamp to [0.0, 1.0]; log warning.
- Memory pressure: log critical warning and trim the lowest-confidence strategies from `ranked_strategies` (least-recently-scored first).

### Escalation
- If dependency unavailability persists beyond two consecutive scoring requests, escalate to the orchestrating agent with a structured failure report.
- If memory cannot be trimmed to safe levels, escalate with an out-of-memory alert.

### Recovery
- After a dependency timeout resolves, the next scoring request proceeds normally.
- After a memory trim, the module continues in a degraded mode (reduced candidate count) until the next session.

---

## MODULE EXTENSIBILITY
### Extension Points
- **Scorer plugin interface**: register a new dimension scorer by implementing `IDimensionScorer { dimensionName, score(strategy, profile, capabilities) }`.
- **Weight provider**: supply custom dimension weights via configuration file or user preferences.

### Customization Rules
- Plugins must not mutate owned state directly; they return a score and the module applies it.
- Plugins must complete within 50 ms each.

### Future Evolution
- Addition of a sixth dimension (e.g., Fairness, Privacy) by adding a scorer plugin and a weight entry.
- Dynamic weight adjustment based on user feedback or historical session outcomes.
- Optional persistence of anonymized score vectors for cross-session meta-learning.

---

## MODULE TESTABILITY
### Verification Objectives
- Scoring produces correct normalized values for known strategy inputs.
- Ranking produces the expected tier assignment across threshold boundaries.
- Re-ranking triggered by `DataDistributionChanged` produces a consistent updated order.
- Empty or malformed inputs are handled gracefully without state corruption.

### Acceptance Criteria
- For a given fixed candidate set, profile, and capabilities, the output `ranked_strategies` is byte-for-byte identical on repeated calls.
- Strategies above the Recommended threshold (e.g., composite ≥ 0.80) appear in tier Recommended.
- An empty candidate list yields an empty output (not an error).
- A single malformed strategy ID in the input causes the entire request to be rejected and the previous state preserved.

### Observable Behaviors
- `getRankedStrategies()` returns the current ordered list synchronously.
- Scoring latency is logged after every cycle.
- Re-ranking produces a log entry with previous and new top-tier IDs.

### Runtime Validation
- Pre-condition: candidate strategy IDs are non-null, non-empty strings.
- Post-condition: every returned score vector contains exactly five dimension scores in [0.0, 1.0].
- Invariant: `score_vectors` and `ranked_strategies` always contain the same set of strategy IDs.

---

## MODULE TRACEABILITY
### Architecture Source
- Knowledge Engine module KE-04 (Strategy Evaluation) and KE-05 (Strategy Ranking) as defined in the architecture specification.

### Blueprint Source
- Blueprint sections "Multi-Dimension Scorer" and "Tiered Ranker" describing the scoring-and-ranking pipeline.

### Runtime Source
- Logged scoring telemetry and debug snapshots of `ranked_strategies` during active sessions.

### Research Objectives
- RQ-3: How effectively can multi-dimension scoring predict strategy success in varied learning contexts?
- RQ-4: What is the impact of tier labelling on user selection behaviour?

### Quality Attributes
- Performance (≤ 500 ms), Reliability (deterministic), Recoverability (empty-state restart), Observability (telemetry logging), Explainability (traceable score vectors), Extensibility (plugin scorers).
