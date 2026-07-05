# MODULE: Rule Evaluator — KE-03

## MODULE OVERVIEW

### Purpose
Evaluate a static set of domain rules against a dataset profile, matching rule conditions to profile statistics, resolving conflicts by priority, and producing an activated rule set that drives downstream strategy scoring.

### Scope
The module holds a bundled Knowledge Base of rules, receives a dataset profile, and returns only those rules whose conditions are satisfied. It handles rule priority, mutual exclusion, and dependency resolution. It does not score strategies or rank recommendations.

### Responsibilities
- Maintain a bundled Knowledge Base of rules (loaded at initialisation, immutable during session).
- Receive a dataset profile and evaluate each rule's preconditions against profile statistics.
- Resolve conflicts when multiple matching rules contradict or overlap (priority-based resolution).
- Support rule dependencies: if rule B depends on rule A being activated, ensure ordering.
- Produce a deduplicated, prioritised, activated rule set.
- Log every rule evaluated: matched, not matched, or conflicted-out.
- Provide a clear reason for each rule that was not activated (condition not met, overridden by higher-priority rule).
- Support rule metadata tagging (category, weight, description) for downstream consumption.

### Non-Responsibilities
- Does not score or rank strategies.
- Does not compute or modify the dataset profile.
- Does not persist the activated rule set beyond the session.
- Does not define or author new rules at runtime.
- Does not execute any action based on activated rules.

---

## MODULE BOUNDARIES

### Inputs
- Dataset profile from Dataset Profiler (KE-02): column statistics, missingness, correlations, flags.
- Configuration: rule evaluation mode (strict vs. permissive), conflict resolution strategy.
- Knowledge Base (bundled rule definitions loaded at initialisation).

### Outputs
- Activated rule set: ordered list of rules that matched the profile, with priority and category metadata.
- Rule evaluation log: per-rule outcome (matched, not matched, conflicted-out, dependency-missing), with human-readable reason.
- Diagnostics: warnings for rules that reference profile fields that are absent or null.

### Dependencies
- Dataset Profiler (KE-02): provides the dataset profile evaluated against rules.
- Knowledge Base (internal, bundled): contains rule definitions, priorities, dependencies, and conflict groups.

### Dependents
- Knowledge Engine (KE-03/KE-04/KE-05 composite): consumes the activated rule set for strategy scoring and ranking.

---

## MODULE STATE

### Owned State
- `activated_rules` — session-scoped ordered list of rules that matched the current profile (dataset_id → ordered rule list).

### Observed State
- Dataset profile record from KE-02.
- Knowledge Base rule definitions (immutable reference held at initialisation).

### Transient State
- Rule evaluation working set: condition-parsing buffers, intermediate match results, dependency resolution graph.
- Conflict-resolution temporary structures (priority-ordered candidates per conflict group).

### Persistent State
- None. The Knowledge Base is loaded from bundled artifacts at initialisation but is treated as immutable configuration, not session-persistent state.

### State Guarantees
- `activated_rules` is a deterministic function of the profile and the Knowledge Base.
- Rules appear in `activated_rules` in descending priority order (highest priority first).
- No duplicate rules appear in the activated set.
- If a profile field referenced by a rule condition is missing, the rule is evaluated as not matched (with a logged warning).

---

## MODULE EVENTS

### Produced Events
- `RulesActivated` — payload: dataset_id, activated rule set (ordered), evaluation log, session_id, timestamp.
- `RuleEvaluationFailed` — payload: dataset_id, rule_id, failure reason, session_id, timestamp (emitted if a rule definition is malformed or unparseable).

### Consumed Events
- `ProfileCompleted` (from KE-02) — triggers rule evaluation against the profile.
- `EvaluateRulesRequested` — user- or system-initiated request for rule evaluation on a specific profile.
- `SessionStarted` — resets owned state and re-verifies Knowledge Base integrity.

### Event Guarantees
- `RulesActivated` is emitted exactly once per profile evaluation or evaluation request.
- If rule evaluation encounters a fatal error (corrupt Knowledge Base), an error event is emitted instead.
- Events are emitted only after `activated_rules` is fully written and ordered.

---

## MODULE CONTRACTS

### Runtime Contracts
- Rule evaluation for a Knowledge Base of 200 rules against a full profile completes in under 2 seconds.
- Conflict resolution uses a configured strategy (default: highest priority wins; mutual-exclusion groups are defined in the Knowledge Base).
- Dependency resolution is topological: if rule B depends on rule A, A must be in the activated set for B to be considered.
- Each rule is evaluated at most once per profile.

### Quality Contracts
- 100 % of rules referencing valid profile fields are evaluated correctly (match/no-match).
- Conflict resolution produces a deterministic, consistent activated set for a given profile.
- Missing profile fields cause affected rules to be skipped (not matched) with a logged warning; no crash or hang.
- The activated rule set must be reproducible: identical inputs always produce the same output.

### Failure Contracts
- If the Knowledge Base is unreadable or malformed at initialisation, the module refuses to start and returns a system-level error.
- If a single rule definition fails to parse, that rule is skipped, a warning is logged, and evaluation continues with the remaining rules.
- If the profile is null or empty, evaluation returns an empty activated set with a warning.

### Interaction Contracts
- The Knowledge Base is loaded once at initialisation and is immutable for the session.
- Rule conditions are evaluated against the profile in read-only mode.
- The Knowledge Engine (caller) receives the activated rule set synchronously.
- Rules are ordered by priority in the output; ties in priority are ordered by rule ID (stable sort).

---

## MODULE LIFECYCLE

### Initialization
1. Load Knowledge Base from bundled artifact(s); validate schema and integrity.
2. Index rules by ID, priority, category, and conflict group.
3. Resolve dependency graph and detect circular dependencies (fail on cycle).
4. Clear owned state from any prior session.
5. Subscribe to `ProfileCompleted`, `EvaluateRulesRequested`, and `SessionStarted` events.

### Active
- On `ProfileCompleted` or `EvaluateRulesRequested`:
  1. Retrieve dataset profile.
  2. Iterate through rules in priority order.
  3. For each rule, check preconditions (dependencies met, not in excluded conflict group).
  4. If preconditions satisfied, evaluate conditions against profile.
  5. If conditions match, add rule to `activated_rules`; record as matched.
  6. If conditions fail, record as not-matched with reason.
  7. If rule is conflicted-out, record as conflicted-out with reason.
  8. After all rules evaluated, sort `activated_rules` by priority.
  9. Emit `RulesActivated`.

### Paused
- In-flight evaluation is suspended; partial activated rules are discarded.
- No `RulesActivated` event is emitted until resumed.
- Knowledge Base remains loaded and available.

### Recovery
- On crash during evaluation, partial results are lost.
- No persistent state exists to recover; a fresh `EvaluateRulesRequested` restarts evaluation.
- Knowledge Base integrity is re-verified on recovery initialisation.

### Shutdown
- Clear `activated_rules`.
- Unsubscribe from all events.
- Release Knowledge Base reference (read-only, no cleanup needed).

---

## MODULE QUALITY

### Performance Expectations
- Rule evaluation for 200 rules against a 50-column profile completes in under 2 seconds.
- Per-rule evaluation averages under 10 milliseconds.
- Memory overhead: under 20 MB peak during evaluation.
- Knowledge Base load time: under 1 second for up to 500 rules.

### Reliability
- Deterministic: same profile and Knowledge Base always produce the same activated set.
- Graceful handling of malformed, missing, or null profile fields.
- Circular dependency detection at initialisation prevents runtime failures.

### Recoverability
- No persistent state; crash recovery requires re-evaluation on next request.
- Knowledge Base is loaded from bundled artifacts; no external state to corrupt.

### Observability
- Log every rule evaluation outcome (matched, not-matched, conflicted-out) with rule ID and reason.
- Log per-evaluation summary: total rules evaluated, total activated, total conflicted-out.
- Expose `activated_rules` for live inspection.
- Publish evaluation timing as session metrics.

### Explainability
- Each activated rule is accompanied by its category, priority, and a description from the Knowledge Base.
- Non-activated rules include a human-readable reason (e.g., "Condition column_missing_rate < 0.1 failed: missing_rate = 0.35").
- Conflict resolution decisions are logged with the conflicting rule IDs and the winning priority.

### Extensibility
- New rules can be added to the Knowledge Base without modifying the evaluator logic.
- Custom condition types (beyond simple comparisons) can be added via a condition evaluator plugin.
- Conflict resolution strategies can be swapped (e.g., most-specific-wins, least-recently-used) through configuration.

---

## MODULE FAILURE MODEL

### Failure Types
| Type | Example |
|---|---|
| Knowledge Base corrupt | XML/JSON parse error, missing required fields. |
| Circular dependency | Rule A depends on B, B depends on A. |
| Malformed rule condition | Condition references an unsupported operator or missing field path. |
| Runtime exception | Arithmetic error during condition evaluation. |
| Profile missing required field | Rule references column not present in profile. |

### Detection
- Knowledge Base parse failure caught at initialisation; error reported before session starts.
- Dependency graph cycle detection during initialisation; cycle identified and reported.
- Condition parser returns error for unrecognised operator or syntax.
- Exception handler catches runtime errors during condition evaluation.
- Profile field lookup returns null or undefined.

### Mitigation
- Knowledge Base corrupt: do not start; emit system-level error; require operator intervention.
- Circular dependency: do not start; list all cycles found; require Knowledge Base fix.
- Malformed rule condition: skip offending rule, log warning, continue evaluation.
- Runtime exception: skip offending rule, log warning with exception detail, continue.
- Missing profile field: evaluate rule as not-matched, log warning, continue.

### Escalation
- Knowledge Base corruption or circular dependency blocks initialisation; the module remains in failed state until the Knowledge Base is repaired.
- High rate of malformed rules (>10 %) triggers a Knowledge Base quality review recommendation.
- Frequent runtime exceptions trigger a rule-logic audit recommendation.

### Recovery
- Initialisation failures (corrupt Knowledge Base, cycles) require operator remediation and restart.
- Runtime rule failures do not escalate beyond skipping the offending rule; no recovery action needed.
- After a crash during evaluation, the caller re-requests evaluation.

---

## MODULE EXTENSIBILITY

### Extension Points
- **Condition Evaluator Plugin**: implement custom condition operators (e.g., regex match, statistical test, threshold function).
- **Conflict Resolution Strategy**: inject alternative resolution logic (e.g., most-specific-wins, least-recently-used, sum-of-priorities).
- **Rule Enricher**: hook to attach additional metadata to activated rules (e.g., expected impact, cost estimate) from an external source.

### Customization Rules
- Condition evaluators receive a profile field value and a condition parameter; return boolean.
- Conflict resolution strategies receive the set of conflicting rules and the profile; return the winning rule.
- Rule enrichers run after the activated set is built and may add fields but not remove rules.
- All extensions are stateless (or manage their own state if needed).

### Future Evolution
- Hot-reload of Knowledge Base without session restart (versioned rule sets).
- Rule simulation mode: evaluate what-if scenarios with modified profile fields.
- Rule statistics: track activation frequency, precision, and recall over time for Knowledge Base tuning.

---

## MODULE TESTABILITY

### Verification Objectives
- Given a known profile and Knowledge Base, the activated set matches the expected rules in expected order.
- Conflicting rules are resolved according to the configured strategy (highest priority wins).
- Rules with unmet dependencies are correctly excluded from the activated set.
- Rules referencing missing profile fields are logged as not-matched with warning.
- A malformed rule definition causes that rule to be skipped; other rules are unaffected.
- Circular dependencies in the Knowledge Base are detected at initialisation.

### Acceptance Criteria
- The activated rule set matches the expected output on 100 curated test cases.
- Conflict resolution selects the correct rule in all defined conflict groups.
- Dependency chains of up to 5 levels are resolved correctly.
- All rule-evaluation outcomes are logged with a non-empty reason string.
- Initialisation fails (with a clear error) if the Knowledge Base contains a circular dependency.

### Observable Behaviors
- `activated_rules` is ordered by descending priority.
- Each entry in the evaluation log contains rule ID, outcome, and reason.
- No duplicate rule IDs appear in `activated_rules`.
- Profile is not modified by the evaluation process.

### Runtime Validation
- Assert `activated_rules` contains no duplicate rule IDs.
- Assert priority ordering is correct (no lower-priority rule precedes a higher-priority rule).
- Assert every rule in `activated_rules` has all its declared dependencies also in `activated_rules`.
- Assert no rule excluded by conflict resolution appears in `activated_rules`.

---

## MODULE TRACEABILITY

### Architecture Source
- KE-03 as defined in the Knowledge Engine architecture decomposition.

### Blueprint Source
- Rule Evaluator design document, requirements section 3.7–3.12.

### Runtime Source
- Dataset ID, session ID, Knowledge Base version, and evaluation mode embedded in every event.

### Research Objectives
- Decouple rule logic from strategy scoring for maintainability and auditability.
- Provide transparent, deterministic rule activation that domain experts can validate.

### Quality Attributes
- Performance: sub-2-second evaluation for up to 200 rules.
- Reliability: deterministic activation, graceful skipping of malformed rules.
- Explainability: per-rule outcome with human-readable reason.
