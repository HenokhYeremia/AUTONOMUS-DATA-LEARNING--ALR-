# MODULE: Explanation Generator (KE-06)

## MODULE OVERVIEW
### Purpose
Produce human-readable pre-execution explanations for each recommended strategy — covering why it was recommended, its trade-offs, and its suitability for the user's skill level — so users can make informed selection decisions.

### Scope
Covers template-based and LLM-enriched explanation generation for the ranked strategy set within a session. Does not cover runtime (post-execution) explanations, which are delegated to the Runtime Explanation Generator.

### Responsibilities
1. Consume the ranked strategy list from the Recommendation Engine.
2. For each strategy, generate a pre-execution explanation covering: recommendation rationale, dimension trade-offs, and user-skill suitability.
3. Apply a template-based fallback that produces coherent explanations without any LLM dependency.
4. Optionally enrich explanations via an LLM call (non-blocking; if the call fails or times out, the template fallback is used).
5. Store generated explanations in session-scoped owned state for retrieval by the renderer.
6. Tailor language and detail level to the user's skill tier (beginner, intermediate, advanced).
7. Expose explanations on request to the presentation layer without publishing events.

### Non-Responsibilities
1. Generate or rank strategies (delegated to Recommendation Engine).
2. Produce runtime or post-execution explanations (delegated to Runtime Explanation Generator).
3. Execute or schedule any strategy step.
4. Persist explanations across sessions (session-scoped owned state only).
5. Render or display explanations (explanations are stored as structured text for a separate renderer).

---

## MODULE BOUNDARIES
### Inputs
- `ranked_strategies` (from Recommendation Engine) — ordered list of strategy IDs with score vectors and tiers.
- User skill tier (beginner / intermediate / advanced) — from user profile or session context.
- LLM enrichment flag and endpoint configuration (optional, from system config).
- Template strings and localization data (from static assets).

### Outputs
- `pre_execution_explanations` — mapping `{ strategy_id → { summary, tradeoffs, suitability, enrichment_source } }` stored for renderer consumption.

### Dependencies
- **Recommendation Engine (KE-04, KE-05)** — supplies the ranked strategy list with score vectors.

### Dependents
- Presentation / Renderer layer — reads `pre_execution_explanations` for display to the user.
- (None publish events from this module.)

---

## MODULE STATE
### Owned State
- `pre_execution_explanations` — a mapping `{ strategy_id → explanation_record }` for the current session, where each record contains plain-text summary, trade-off bullet list, suitability statement, and enrichment source tag (`template` or `llm`).

### Observed State
- User skill tier (read-only reference from session context).
- LLM enrichment configuration (read-only reference from system config).

### Transient State
- In-flight LLM enrichment request handles (non-blocking, tracked until completion or timeout).
- Intermediate template interpolation tokens during explanation assembly.

### Persistent State
- None. All owned state is session-scoped and discarded at session end.

### State Guarantees
- Every strategy in `ranked_strategies` has exactly one corresponding explanation record.
- Explanation records are immutable once written; a new ranking cycle replaces the entire mapping atomically.
- Template-based explanations are guaranteed to be present even when LLM enrichment has not completed.

---

## MODULE EVENTS
### Produced Events
- None. Explanations are stored as session state and read synchronously by the renderer; no events are published.

### Consumed Events
- `RankingUpdated` (from Recommendation Engine, if available via callback) — triggers regeneration of explanations for the new ranking.
- `SessionEnded` — triggers owned-state cleanup.

### Event Guarantees
- Explanation regeneration is atomic: the renderer never sees a partial set of explanations.
- If a `RankingUpdated` event is missed, the renderer serves the previous explanations until the next explicit refresh.

---

## MODULE CONTRACTS
### Runtime Contracts
- Template-based explanation generation for up to 50 strategies completes within 200 ms.
- LLM enrichment (if enabled) is non-blocking; the template explanation is available immediately, and the enriched version replaces it when ready (≤ 5 s).
- Memory footprint of owned state does not exceed 5 MB per session.

### Quality Contracts
- All explanations are grammatically valid and match the user's skill tier vocabulary.
- Trade-off descriptions correctly reflect the score vector from the Recommendation Engine (no contradiction).
- Every explanation includes exactly one recommendation rationale, one trade-off section, and one suitability statement.

### Failure Contracts
- If the Recommendation Engine returns an empty list, no explanations are generated (empty mapping returned).
- If LLM enrichment fails (timeout, network error, empty response), the template fallback is retained; the enrichment source tag is set to `template` and a warning is logged.

### Interaction Contracts
- The renderer calls a synchronous `getExplanations()` accessor; the module guarantees a response within the runtime contract.
- Input validation: strategy IDs must match those in the current `ranked_strategies`; mismatches are logged and ignored.

---

## MODULE LIFECYCLE
### Initialization
- Load template strings and skill-tier vocabulary maps.
- Register consumer callback for `RankingUpdated` (if available).
- Allocate empty `pre_execution_explanations` map.
- Emit `ModuleInitialized` log signal.

### Active
- On ranking available: for each strategy, select the appropriate template based on tier, interpolate score-vector data and skill level, and store the explanation.
- If LLM enrichment is enabled, dispatch a non-blocking enrichment request per strategy; on completion, atomically replace the explanation record.
- Serve `getExplanations()` calls synchronously.

### Paused
- In-flight LLM enrichment requests are allowed to complete; no new enrichment requests are dispatched.
- Template-based generation continues to serve synchronous reads.
- New ranking signals are queued but not processed.

### Recovery
- On restart after crash: owned state is lost (session-scoped, no persistence). The renderer is notified and must re-trigger explanation generation.
- On LLM enrichment failure: the template fallback is already in place; no recovery action needed.

### Shutdown
- Cancel any in-flight LLM enrichment requests (best-effort).
- Release `pre_execution_explanations`.
- Unregister event callbacks.
- Emit `ModuleShutdown` log signal.

---

## MODULE QUALITY
### Performance Expectations
- Template generation ≤ 200 ms for ≤ 50 strategies (P99).
- LLM enrichment ≤ 5 s per strategy (P95); non-blocking so it does not block the renderer.
- Memory ≤ 5 MB per session.

### Reliability
- Template fallback guarantees that explanations are always available regardless of LLM availability.
- Atomic replacement of explanation mapping prevents partial reads.

### Recoverability
- Crash recovery returns to clean session state (empty mapping); no persistent state to restore.
- LLM enrichment failures are silent (fallback retained).

### Observability
- Log every explanation generation cycle: count of strategies, enrichment mode (template-only / LLM), duration.
- Log each LLM enrichment completion or failure with strategy ID and latency.
- Expose current `pre_execution_explanations` map via a debug endpoint.

### Explainability
- Every explanation record includes an `enrichment_source` tag so users and auditors can trace whether content was template-generated or LLM-enriched.
- Score-vector values are directly interpolated into trade-off descriptions, providing a clear chain from scoring to explanation.

### Extensibility
- New templates or skill tiers can be added by adding entries to the template asset directory.
- Alternative LLM providers or enrichment strategies can be plugged in via the enrichment adapter interface.

---

## MODULE FAILURE MODEL
### Failure Types
- **LLM enrichment timeout or error**: the non-blocking call fails to return valid text.
- **Missing template**: a referenced template key does not exist in the asset directory.
- **Malformed input**: strategy IDs in `ranked_strategies` do not match expected format.
- **Memory exhaustion**: owned state exceeds allowed 5 MB.

### Detection
- LLM calls use a configurable timeout (default 5 s); timeout or non-200 response is treated as failure.
- Template keys are validated at initialization; missing keys are logged at startup.
- Inputs are schema-validated at the boundary.
- Memory is monitored via the owning process's allocation tracker.

### Mitigation
- LLM failure: retain the template fallback; log a warning; set `enrichment_source` to `template`.
- Missing template: use a hard-coded generic template string; log an error; do not crash.
- Malformed input: reject the entire generation request; log error; preserve previous explanations.
- Memory pressure: log critical warning; disable LLM enrichment for the remainder of the session.

### Escalation
- If template validation at initialization finds more than two missing keys, escalate to the orchestrating agent with a list of missing keys.
- If memory cannot be brought under control after disabling LLM enrichment, escalate with an out-of-memory alert.

### Recovery
- After an LLM enrichment failure, the next strategy in the list is processed normally; no retry is attempted for the failed strategy (explanation is already served via fallback).
- After a missing-template error is corrected (asset updated), the module picks up the new template on the next initialization.

---

## MODULE EXTENSIBILITY
### Extension Points
- **Template provider**: add or modify explanation templates per skill tier by placing files in the designated template directory.
- **Enrichment adapter**: implement `IEnrichmentProvider { enrich(explanationRecord, strategyContext) }` to replace or wrap the default LLM enrichment logic.

### Customization Rules
- Templates use a simple interpolation syntax (`{{dimension_name}}`, `{{skill_tier}}`) and must not contain executable code.
- Enrichment adapters must be non-blocking (return a future or promise) and must not mutate owned state directly.

### Future Evolution
- Support for multi-language explanation generation via locale-specific template sets.
- A/B comparison explanations that contrast the top two strategies side by side.
- User feedback integration that adjusts explanation tone or depth based on past user behaviour.

---

## MODULE TESTABILITY
### Verification Objectives
- Template-based explanation contains all required sections (rationale, trade-offs, suitability) for every skill tier.
- LLM enrichment path produces a valid explanation or correctly falls back to the template.
- Explanation mapping is always a bijection to the ranked strategy list.
- Skill-tier tailoring adjusts vocabulary and sentence complexity as expected.

### Acceptance Criteria
- For each skill tier (beginner, intermediate, advanced), the generated explanation uses the correct template and vocabulary level.
- When LLM enrichment is enabled and returns valid text, the explanation record shows `enrichment_source: llm`.
- When LLM enrichment fails, the explanation record shows `enrichment_source: template` and the text is the template fallback.
- An empty ranked list produces an empty explanation mapping.

### Observable Behaviors
- `getExplanations()` returns the full mapping synchronously.
- Each explanation record contains exactly the fields `summary`, `tradeoffs`, `suitability`, `enrichment_source`.
- Latency of template generation is logged per cycle.

### Runtime Validation
- Pre-condition: every strategy ID in `ranked_strategies` is a non-null, non-empty string.
- Post-condition: `pre_execution_explanations` contains exactly one entry per strategy ID in `ranked_strategies`.
- Invariant: every explanation record has `enrichment_source` equal to either `template` or `llm`.

---

## MODULE TRACEABILITY
### Architecture Source
- Knowledge Engine module KE-06 (Explanation Generator) as defined in the architecture specification.

### Blueprint Source
- Blueprint section "Pre-Execution Explanation Service" describing template-based and LLM-enriched explanation generation.

### Runtime Source
- Logged generation cycles and debug snapshots of `pre_execution_explanations` during active sessions.

### Research Objectives
- RQ-5: How does explanation quality affect user trust and strategy selection accuracy?
- RQ-6: What is the cost-benefit trade-off of LLM enrichment versus template-only explanations?

### Quality Attributes
- Performance (≤ 200 ms template generation), Reliability (template fallback always available), Recoverability (silent LLM failure), Observability (enrichment source tagging), Explainability (traceable to score vectors), Extensibility (pluggable templates and enrichment adapters).
