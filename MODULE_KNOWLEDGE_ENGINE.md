# MODULE: Knowledge Engine — KE-03 / KE-04 / KE-05 (Composite)

## MODULE OVERVIEW

### Purpose
Orchestrate the reasoning pipeline that transforms a dataset profile into ranked strategy recommendations by coordinating the Rule Evaluator, scoring engine, and recommendation ranker. The Knowledge Engine is the central decision-making component of the knowledge subsystem.

### Scope
The module receives a dataset profile, activates applicable rules (via the Rule Evaluator), scores candidate strategies based on activated rules, ranks the strategies by score, and produces a final ranked recommendation set. It coordinates three sub-capabilities but does not execute data pipelines or transformations.

### Responsibilities
- Receive and validate a dataset profile from the Dataset Profiler.
- Invoke the Rule Evaluator (KE-03) to produce an activated rule set matched against the profile.
- Score each candidate strategy by applying the activated rules and their weights.
- Rank strategies by composite score, breaking ties by priority or confidence.
- Apply a minimum-score threshold to filter low-confidence recommendations.
- Produce a structured recommendation output with ranked strategies and supporting rationale.
- Maintain reasoning trace for explainability (which rules fired, which scores contributed).
- Handle partial or degraded inputs gracefully (missing columns, incomplete profile).

### Non-Responsibilities
- Does not execute or deploy recommended strategies.
- Does not modify the dataset profile or metadata.
- Does not persist recommendations beyond the active session.
- Does not define or maintain the rule set (owned by the Knowledge Base bundled with Rule Evaluator).
- Does not interact with external execution environments.

---

## MODULE BOUNDARIES

### Inputs
- Dataset profile from Dataset Profiler (KE-02): column statistics, histograms, correlations, sample, flags.
- Configuration: scoring weights per rule category, minimum score threshold, ranking tiebreaker policy.
- Rule set (bundled with Rule Evaluator) accessed via the Rule Evaluator interface.

### Outputs
- Ranked strategy recommendations: ordered list of strategies each with composite score, per-rule score breakdown, and rationale.
- Reasoning trace: map of activated rules to the profile conditions that satisfied them, per-strategy score contributions.
- Diagnostics: warnings for degraded input, missing columns, or low-confidence recommendations.

### Dependencies
- Dataset Profiler (KE-02): provides the dataset profile consumed for reasoning.
- Rule Evaluator (KE-03): evaluates rules against the profile and returns the activated rule set.
- Recommendation Engine (KE-05): provides the candidate strategy registry and scoring interface.

### Dependents
- Orchestrator or user-facing component: consumes the ranked recommendations for decision or display.
- Downstream execution pipeline (external): receives selected strategy for implementation.

---

## MODULE STATE

### Owned State
- `activated_rules` — session-scoped set of rules that matched the current profile (dataset_id → rule list).
- `score_vectors` — session-scoped matrix of per-strategy, per-rule scores.
- `ranked_strategies` — session-scoped ordered list of strategies with composite scores and rationale.

### Observed State
- Dataset profile record from KE-02.
- Candidate strategy registry from KE-05.
- Rule set from KE-03 (through the evaluator interface).

### Transient State
- In-flight scoring computation: intermediate score accumulators, rule-to-strategy mappings.
- Reasoning trace buffer being built as rules are evaluated and applied.

### Persistent State
- None. All reasoning state is session-scoped and discarded on shutdown.

### State Guarantees
- `activated_rules` is a deterministic function of the profile and the rule set.
- `ranked_strategies` is stable: identical profiles and configuration produce identical rankings.
- State transitions are atomic from profile receipt to recommendation emission.
- Intermediate state is not visible to external consumers until the full pipeline completes.

---

## MODULE EVENTS

### Produced Events
- `StrategyRecommendationsReady` — payload: dataset_id, ranked strategy list, reasoning trace, session_id, timestamp.

### Consumed Events
- `ProfileCompleted` (from KE-02) — triggers the full reasoning pipeline for the profiled dataset.
- `RecommendationRequested` — user- or system-initiated request for recommendations on a dataset.
- `SessionStarted` — resets all owned state and clears any partial reasoning traces.

### Event Guarantees
- `StrategyRecommendationsReady` is emitted exactly once per profile consumption or recommendation request.
- If any sub-component (Rule Evaluator, Recommendation Engine) fails, an error event is emitted instead.
- Events are emitted only after all owned state (score_vectors, ranked_strategies) is fully written.

---

## MODULE CONTRACTS

### Runtime Contracts
- The full pipeline (profile in → recommendations out) completes in under 10 seconds for any valid profile.
- Rule evaluation is invoked before any scoring or ranking step.
- Each candidate strategy registered in the Recommendation Engine receives a score; unscored strategies receive a default score of zero.
- Ties in composite score are resolved by a configured tiebreaker strategy (priority, confidence, or alphabetical).

### Quality Contracts
- At least 95 % of recommendations must include a non-empty rationale trace explaining the top three contributing rules.
- False-positive rate (recommended strategy that is inappropriate for the dataset) must not exceed a measured threshold during validation; no hard contract at runtime.
- Score vectors must be reproducible: re-running the pipeline with the same inputs produces identical scores.

### Failure Contracts
- If the profile is missing required fields (e.g., no column statistics), the module returns an error and does not produce recommendations.
- If the Rule Evaluator returns an empty activated rule set, the module produces a degraded recommendation with a warning.
- If a candidate strategy fails to score, it is assigned zero and logged; the pipeline continues for remaining strategies.

### Interaction Contracts
- The Rule Evaluator is invoked synchronously; the Knowledge Engine waits for the activated rule set.
- The Recommendation Engine is invoked synchronously for scoring each strategy.
- The dataset profile is consumed in read-only mode; it is not modified by the pipeline.
- The ranked strategy list is ordered from highest score to lowest.

---

## MODULE LIFECYCLE

### Initialization
1. Load configuration: scoring weights, threshold, tiebreaker policy.
2. Clear all owned state from any prior session.
3. Subscribe to `ProfileCompleted`, `RecommendationRequested`, and `SessionStarted` events.
4. Verify sub-component availability (Rule Evaluator, Recommendation Engine).

### Active
- On `ProfileCompleted` or `RecommendationRequested`:
  1. Retrieve dataset profile.
  2. Invoke Rule Evaluator → receive `activated_rules`.
  3. For each candidate strategy, apply activated rules → compute per-rule and composite scores → populate `score_vectors`.
  4. Filter by minimum score threshold.
  5. Rank by composite score → populate `ranked_strategies`.
  6. Build reasoning trace.
  7. Emit `StrategyRecommendationsReady`.

### Paused
- In-flight reasoning pipeline is suspended; partial state is discarded.
- No recommendation is emitted until resumed.
- Owned state from completed cycles remains intact.

### Recovery
- On crash during pipeline execution, the partial reasoning state is lost.
- No persistent state exists to recover; a new `RecommendationRequested` event restarts the pipeline.
- Sub-components are re-verified during recovery initialisation.

### Shutdown
- Clear all owned state (activated_rules, score_vectors, ranked_strategies).
- Unsubscribe from all events.
- Notify sub-components of shutdown for their own cleanup.

---

## MODULE QUALITY

### Performance Expectations
- Rule evaluation for a profile with 100 rules completes in under 1 second.
- Scoring of up to 50 strategies against 100 rules completes in under 3 seconds.
- Total pipeline latency: under 10 seconds from profile receipt to recommendation emission.
- Memory overhead: under 50 MB peak during pipeline execution.

### Reliability
- Deterministic: identical inputs always produce identical `ranked_strategies`.
- Graceful degradation: empty rule set, missing columns, or strategy scoring failures do not crash the pipeline.
- Repeatable: re-running after a crash produces the same result as the first run.

### Recoverability
- No persistent state; full recovery achieved by re-requesting recommendations.
- Sub-component failures are detected at initialisation; the pipeline refuses to start if a sub-component is unavailable.

### Observability
- Log every pipeline execution: start, rule-evaluation count, scoring completion, ranking output.
- Log warnings for degraded inputs, empty rule sets, zero-score strategies.
- Expose `activated_rules`, `score_vectors`, and `ranked_strategies` for live inspection.
- Publish pipeline timing breakdown as session metrics.

### Explainability
- Each recommendation includes a rationale trace listing which rules contributed and with what weight.
- A skipped strategy includes the reason (below threshold, zero score, scoring failure).
- Score breakdown per rule per strategy is accessible through the reasoning trace.

### Extensibility
- New scoring functions can be plugged in without modifying the pipeline orchestrator.
- Additional ranking algorithms (e.g., weighted sum, dominance-based) can be injected.
- Custom recommendation filters (e.g., exclude strategies requiring unavailable resources) can be added.

---

## MODULE FAILURE MODEL

### Failure Types
| Type | Example |
|---|---|
| Profile validation failure | Profile lacks required fields (e.g., all column statistics are empty). |
| Rule Evaluator failure | Evaluator returns an error or times out. |
| Empty activated rule set | No rules matched the profile; no basis for scoring. |
| Strategy scoring failure | A strategy's scoring function throws an exception. |
| Pipeline timeout | Total pipeline execution exceeds configured threshold. |

### Detection
- Profile validation checks fail on missing or malformed fields.
- Rule Evaluator call returns error code or exceeds timeout.
- Activated rule set is empty after evaluation.
- Strategy scoring function signals failure.
- Wall-clock timer exceeds pipeline timeout.

### Mitigation
- Profile validation failure: emit error event; do not proceed.
- Rule Evaluator failure: retry once; if still failed, emit error event.
- Empty activated rule set: produce degraded recommendations with a warning; all strategies score zero.
- Strategy scoring failure: assign zero score to that strategy, log warning, continue.
- Pipeline timeout: abort pipeline, emit error event with partial results logged.

### Escalation
- Repeated Rule Evaluator failures trigger a sub-component health alert.
- Repeated empty rule sets may indicate a stale rule set; a knowledge-base review is recommended.
- Frequent pipeline timeouts trigger configuration review recommendation.

### Recovery
- Pipeline failures are not retried automatically; the caller must emit a new `RecommendationRequested`.
- Sub-component failures require operator intervention to restore the failing component.
- No persistent state to recover; fresh execution on next request.

---

## MODULE EXTENSIBILITY

### Extension Points
- **Scoring Function**: implement custom per-rule scoring logic (e.g., weighted linear, product, threshold-gated).
- **Ranking Algorithm**: inject alternative ranking strategies (e.g., Pareto front, lexicographic ordering).
- **Recommendation Filter**: apply post-scoring filters (e.g., feasibility check, resource constraint).
- **Rule Category Hook**: group rules by category and apply category-level multipliers before scoring.

### Customization Rules
- Scoring functions receive a rule, strategy, and profile; return a numeric score.
- Ranking algorithms receive the full score vector and return an ordered list.
- Filters receive the ranked list and return a filtered ranked list.
- All extensions are non-blocking; a slow extension may be skipped (logged) after a timeout.

### Future Evolution
- Multi-profile fusion: combine recommendations across multiple datasets for a joined recommendation.
- Interactive what-if scoring: allow users to adjust rule weights and see updated rankings.
- Online learning: adjust rule weights based on feedback from past recommendation outcomes.

---

## MODULE TESTABILITY

### Verification Objectives
- Given a known profile and rule set, the module produces the expected ranked strategy list.
- Empty rule set yields all strategies scored zero with a warning.
- Pipeline timing stays within the 10-second contract for realistic inputs.
- Reasoning trace correctly attributes scores to the rules that produced them.
- Tiebreaker policy is correctly applied when two strategies have identical composite scores.

### Acceptance Criteria
- Ranked strategies match expected order on 50 curated test cases.
- All strategies below the minimum score threshold are excluded.
- Each recommendation includes a rationale trace listing at least the top three contributing rules.
- Pipeline completes successfully when any single sub-component returns degraded results (empty rules, zero scores).

### Observable Behaviors
- `activated_rules` is populated before `score_vectors` is written.
- `ranked_strategies` is sorted in descending order of composite score.
- Warnings are logged for any rule that did not match.
- Pipeline execution emits progress markers (profile validated, rules evaluated, strategies scored, strategies ranked).

### Runtime Validation
- Assert `ranked_strategies` is non-empty (may contain zero-score strategies).
- Assert each entry in `ranked_strategies` contains a strategy ID, composite score, and rationale trace.
- Assert composite score equals sum of per-rule scores (within floating-point tolerance).
- Assert no duplicate strategy IDs in the ranked list.

---

## MODULE TRACEABILITY

### Architecture Source
- KE-03 (Rule Evaluator orchestration), KE-04 (Strategy Scoring), KE-05 (Recommendation Ranking) as defined in the Knowledge Engine architecture decomposition.

### Blueprint Source
- Knowledge Engine design document, requirements section 4.1–4.7.

### Runtime Source
- Dataset ID, session ID, recommendation request ID, and pipeline version embedded in every event.

### Research Objectives
- Automate dataset-to-strategy mapping using domain knowledge encoded as rules.
- Provide transparent, explainable recommendations that can be audited.

### Quality Attributes
- Performance: sub-10-second end-to-end pipeline latency.
- Reliability: deterministic rankings, graceful degradation.
- Explainability: full reasoning trace and score breakdown.
