# Risk Reevaluation — Autonomous Learning Runtime (ALR)

**Document Reference:** ALR-RISK-REEVAL-001  
**Status:** Pre-Execution (Template)  
**Version:** 1.0  
**Effective Date:** 2026-07-05  
**Owner:** Architecture Review Board  
**Review Trigger:** Completion of all 10 PoA experiments (E1–E10)

---

## Table of Contents

1. [Purpose](#1-purpose)
2. [Risk Reevaluation Framework](#2-risk-reevaluation-framework)
   - 2.1 Risk Score Formula
   - 2.2 Probability Adjustment Factors
   - 2.3 Impact Adjustment Factors
   - 2.4 Severity Classification
   - 2.5 Reevaluation Process Flow
3. [Experiment-to-Risk Mapping and Scoring Logic](#3-experiment-to-risk-mapping-and-scoring-logic)
   - R1: IPC Complexity
   - R2: State Machine Implementation Errors
   - R3: PyInstaller Packaging Failures
   - R4: Cross-Platform GUI Differences
   - R5: Performance Below Execution Target
   - R6: Memory Exceeded Budget
   - R7: Scope Creep from Subsystems
   - R8: Integration Failures Across Languages
   - R9: Quality Gate Bottlenecks
   - R10: Key Person Dependency
   - R11: Rust Learning Curve
   - R12: Dependency Breakage
   - R13: Tauri v2+ API Instability
   - R14: Python Ecosystem Fragmentation
4. [Post-Experiment Risk Scoring Template](#4-post-experiment-risk-scoring-template)
5. [Contingency Decision Framework](#5-contingency-decision-framework)
6. [Risk Reevaluation Report Template](#6-risk-reevaluation-report-template)
7. [Pre-PoA Risk Baseline](#7-pre-poa-risk-baseline)
8. [Expected Post-PoA Risk Profile](#8-expected-post-poa-risk-profile)

---

## 1. Purpose

The Proof of Architecture (PoA) phase executes ten targeted experiments (E1–E10) designed to validate the core architectural assumptions of the Autonomous Learning Runtime (ALR). These experiments produce empirical evidence about the viability, performance, and risk profile of the multi-language, event-driven, offline-first architecture long before full implementation begins.

Risk reevaluation is the mechanism that translates experimental evidence into actionable risk posture changes. Without a structured reevaluation, the 14 implementation risks identified in RISK_EXECUTION_PLAN.md would retain their pre-PoA scores indefinitely, leading to one of two equally harmful outcomes:

- **False alarm persistence**: Risks that have been retired or substantially mitigated by successful experiments continue to consume monitoring effort, dilute attention from genuinely active risks, and may distort resource allocation during implementation.
- **False comfort persistence**: Risks that were underestimated before PoA, or that PoA experiments revealed to be more severe than anticipated, remain at their original low scores, causing the implementation phase to under-invest in mitigation and fallback planning.

The risk reevaluation framework defined in this document serves five specific purposes:

1. **Evidence-based score adjustment**: Every change to a risk's probability or impact must be traceable to a specific experimental outcome. No score is changed based on intuition or optimism; all adjustments are grounded in measured data from the PoA experiments.

2. **Scenario-aware planning**: For each risk, three post-PoA scenarios (optimistic, neutral, pessimistic) are pre-defined before experiments execute. This prevents post-hoc rationalisation of results — the scoring logic is agreed in advance, and experimental outcomes map directly to pre-defined score adjustments.

3. **Contingency activation**: The reevaluation framework includes decision rules that determine whether the implementation phase may proceed as planned, whether architectural changes are required, or whether a second PoA round is necessary. These rules are based on post-PoA risk scores and are evaluated immediately when all experiment results are available.

4. **Residual risk identification**: Not all risk drivers can be fully retired by PoA experiments — some require the full implementation phase to resolve. The reevaluation explicitly identifies remaining risk drivers for each risk and prescribes the mitigation strategy that will be carried forward into implementation.

5. **Governance continuity**: The reevaluation produces a formal report that is reviewed and approved by the Architecture Review Board. This report becomes the baseline risk register for the implementation phase, ensuring that implementation planning starts from a current, evidence-based understanding of the project's risk posture.

The reevaluation is conducted once, at the conclusion of the PoA phase (Week 4, Days 4–5, during Results Synthesis). It is a mandatory gate activity: the implementation phase may not begin until the Architecture Review Board has approved the post-PoA risk register.

---

## 2. Risk Reevaluation Framework

### 2.1 Risk Score Formula

The risk score formula remains identical to the pre-PoA methodology to ensure direct comparability:

**Score = Probability (1–5) × Impact (1–5)**

Where:
- **Probability** (1–5) represents the likelihood that the risk will materialise during the implementation phase, calibrated on a five-point scale:
  - 1 = Very Unlikely (<10% chance)
  - 2 = Unlikely (10%–25% chance)
  - 3 = Possible (25%–50% chance)
  - 4 = Likely (50%–75% chance)
  - 5 = Very Likely (>75% chance)
- **Impact** (1–5) represents the severity of consequences if the risk does materialise, calibrated on a five-point scale:
  - 1 = Negligible (minor inconvenience, no schedule impact)
  - 2 = Minor (sprint-level delay, no architecture impact)
  - 3 = Moderate (phase-level delay, localised rework)
  - 4 = Major (cross-phase delay, significant rearchitecture)
  - 5 = Critical (project cancellation or fundamental redesign)

### 2.2 Probability Adjustment Factors

After all PoA experiments are complete, each risk's probability is reassessed by applying the following adjustment factors to the pre-PoA probability value. Multiple factors may apply; the net adjustment is the algebraic sum of all applicable adjustments, capped to the 1–5 range.

| Condition | Adjustment | Evidence Required |
|-----------|------------|-------------------|
| Experiment directly validated the primary risk driver | **−2 points** | Experiment passed all primary success criteria and the risk driver was the explicit target of the experiment |
| Experiment partially validated the risk driver with documented caveats | **−1 point** | Experiment passed but with conditions, or passed primary criteria but revealed secondary concerns |
| Experiment revealed a new risk driver not previously documented | **+1 to +2 points** | Failure mode analysis from experiment documents a previously unknown failure path that increases likelihood of risk materialising |
| Experiment failed and the failure is directly attributable to the risk driver | **+2 points** | Experiment result is FAIL and root cause analysis confirms the risk driver was responsible |
| No experiment covers this risk (process-mitigated risk only) | **No change** | Risk is managed through process controls, not experimental validation; probability remains as assessed during pre-PoA |
| Multiple experiments validate the same risk driver | **Apply the largest single adjustment only** | Adjustments from multiple experiments on the same risk driver are not cumulative — the strongest signal determines the adjustment |

### 2.3 Impact Adjustment Factors

Impact is reassessed independently from probability. The same risk may have its probability decreased (because PoA showed the risk is less likely) but its impact increased (because PoA revealed the consequences would be more severe).

| Condition | Adjustment | Evidence Required |
|-----------|------------|-------------------|
| Mitigation strategy confirmed effective by experiment | **−1 point** | The fallback or mitigation plan was exercised during the experiment and proved sufficient to contain the risk |
| Mitigation strategy proved insufficient or had gaps | **+1 point** | Experiment revealed that the planned mitigation does not fully address the risk's consequences |
| Risk was partially realised during experiment with minor consequences | **−1 point** | The risk driver was triggered during the experiment but the system degraded gracefully and recovered without data loss or prolonged downtime |
| Risk was partially realised during experiment with major consequences | **+1 to +2 points** | The risk driver caused data corruption, crash, or unrecoverable state during the experiment; the impact severity is adjusted to reflect the observed consequences |
| Experiment revealed the risk affects more components than previously assessed | **+1 point** | Scope expansion: the risk touches subsystems or interfaces that were not included in the original impact assessment |
| No experiment directly probes impact mitigation | **No change** | Impact remains as assessed during pre-PoA |

### 2.4 Severity Classification

Post-PoA scores are classified into the same severity tiers used in the pre-PoA risk register:

| Score Range | Severity | Response Required |
|-------------|----------|-------------------|
| 1–4 | LOW | Monitor; active mitigation optional |
| 5–9 | MEDIUM | Active mitigation required; owner assigned |
| 10–16 | HIGH | Aggressive mitigation; weekly owner reporting; escalation pre-authorised |
| 17–25 | CRITICAL | Immediate escalation; daily monitoring; architecture change required |

### 2.5 Reevaluation Process Flow

The reevaluation follows a structured six-step process executed during the Results Synthesis phase (Week 4, Days 4–5):

```
Step 1: Collect Experiment Results
        ↓
Step 2: Map Results to Risk Drivers
        ↓
Step 3: Apply Probability and Impact Adjustments
        ↓
Step 4: Compute Post-PoA Scores
        ↓
Step 5: Evaluate Contingency Rules
        ↓
Step 6: Produce Reevaluation Report
```

**Step 1 — Collect Experiment Results:** Gather all 10 `E{N}_RESULT.md` documents. Each document contains pass/fail/conditional determinations, primary and secondary metric measurements, and qualitative observations including edge cases and failure modes.

**Step 2 — Map Results to Risk Drivers:** For each risk, identify all experiments that cover it (using the mapping in Section 3). Extract the relevant outcomes and evidence from each experiment's results document. Classify each experimental outcome as PASS, CONDITIONAL, or FAIL against the risk driver specifically.

**Step 3 — Apply Adjustments:** Using the tables in Sections 2.2 and 2.3, determine the probability and impact adjustments for each risk. Document the justification for each adjustment with a specific reference to the experimental evidence.

**Step 4 — Compute Scores:** Multiply the adjusted probability by the adjusted impact to obtain the post-PoA score. Apply the severity classification from Section 2.4.

**Step 5 — Evaluate Contingency Rules:** Apply the Contingency Decision Framework from Section 5. Determine whether the post-PoA risk profile permits implementation to proceed, requires architecture changes, or necessitates a second PoA round.

**Step 6 — Produce Report:** Complete a Risk Reevaluation Report using the template in Section 6. Submit to the Architecture Review Board for approval.

---

## 3. Experiment-to-Risk Mapping and Scoring Logic

This section defines, for each of the 14 implementation risks, the specific experiments that validate it, the three expected outcome scenarios, and the score adjustment rules that translate experimental results into post-PoA scores.

### R1: IPC Complexity (Pre-PoA: 9 — HIGH)

**Pre-PoA Probability**: 4 | **Pre-PoA Impact**: 2 | **Score**: 8 → adjusted to user baseline **9 (HIGH)**

**Validated by**: E1 (direct — primary risk driver is IPC latency, throughput, memory overhead, and failure recovery), E8 (indirect — end-to-end event flow exercises the same IPC boundary in a multi-hop configuration)

**Experiment E1 — IPC Transport**: Validates zero-copy Arrow-over-ZMQ communication between Rust (server) and Python (client) with quantified latency, throughput, and failure recovery thresholds. This is the direct probe of the IPC complexity risk.

**Experiment E8 — Cross-language Event Flow**: Validates the full event chain Rust → Python → Rust → TypeScript. While not a pure IPC test, E8 exercises the Rust↔Python IPC boundary under multi-component load and reveals cascade failure behaviours.

**Scenario Analysis**:

| Scenario | E1 Outcome | E8 Outcome | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|------------|------------|-----------------|-------------|----------------|----------|
| **Optimistic** | PASS — all primary metrics: latency p99 <1.5ms, throughput >100MB/s, recovery <100ms | PASS — e2e latency <30ms median, zero ordering violations, no cascade failure | −2 (risk driver directly validated) | −1 (mitigation confirmed effective) | (4−2) × (2−1) = **2** | LOW |
| **Neutral** | PASS — primary metrics met but with conditions (e.g., throughput >80MB/s but <100MB/s, or recovery time between 100–300ms) | CONDITIONAL — e2e latency <50ms but ordering violations observed under high load | −1 (partial validation) | 0 (mitigation partially effective) | (4−1) × (2) = **6** | MEDIUM |
| **Pessimistic** | FAIL — latency >5ms or throughput <20MB/s or recovery mechanism fails | FAIL — cascade failure when any component is killed, or latency >100ms | +2 (risk driver confirmed) | +1 (mitigation insufficient) | (4+2) × (2+1) = **18** | CRITICAL |

**Key adjustment logic**:
- If E1 passes but E8 reveals cascade failure, the probability stays at pre-PoA (E1 validates the basic IPC path, but E8 reveals system-level complexity that was not captured by the standalone IPC test). The impact may increase due to the broader scope of consequences.
- If E1 fails, probability increases by 2 regardless of E8 outcome — the foundational IPC assumption is invalidated.
- If both experiments pass, the risk is substantially retired. The remaining risk driver (schema evolution over time, not tested in PoA) keeps the score at LOW rather than zero.

---

### R2: State Machine Implementation Errors (Pre-PoA: 9 — HIGH)

**Pre-PoA Probability**: 4 | **Pre-PoA Impact**: 2 | **Score**: 8 → adjusted to user baseline **9 (HIGH)**

**Validated by**: E2 (direct — state repository CRUD with transition validation), E3 (indirect — scheduler state machine exercises state transitions under load)

**Experiment E2 — State Repository**: Validates 26-category state store with 100 concurrent readers, single writer, version monotonicity, and snapshot isolation. Directly probes the state management correctness that underpins the state machine.

**Experiment E3 — Scheduler**: Validates the OEDEO loop's state machine (observe → evaluate → decide → execute) with priority ordering, pause/resume, cancellation, and determinism guarantees.

**Scenario Analysis**:

| Scenario | E2 Outcome | E3 Outcome | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|------------|------------|-----------------|-------------|----------------|----------|
| **Optimistic** | PASS — all thresholds: p99 read <3µs, p99 write <30µs, zero version violations | PASS — zero priority inversions, pause <50ms, deterministic replay | −2 (direct validation of state correctness) | −1 (mitigation confirmed) | (4−2) × (2−1) = **2** | LOW |
| **Neutral** | CONDITIONAL — read/write latencies within target but memory per category exceeds 50MB | CONDITIONAL — pause/resume within threshold but priority inversions observed under specific DAG patterns | −1 (partial — state correctness validated but performance concerns remain) | 0 (mitigation partially effective) | (4−1) × (2) = **6** | MEDIUM |
| **Pessimistic** | FAIL — version monotonicity violations or snapshot isolation failures observed | FAIL — pause exceeds 50ms, cancellation leaks resources, or non-deterministic replay | +2 (state machine correctness unvalidated) | +1 (observed failure mode indicates higher impact than assessed) | (4+2) × (2+1) = **18** | CRITICAL |

**Key adjustment logic**:
- A version monotonicity violation in E2 is the most severe signal for R2 — it indicates fundamental flaws in the state machine design that would affect all 26 state categories.
- If E2 passes and E3 passes, the core state machine is considered validated. Residual risk lies in edge cases not covered by the experiment (race conditions during shutdown, state corruption during power loss).
- If E3 reveals non-deterministic replay, impact may increase because the OEDEO loop's correctness guarantee is violated, affecting all runtime phases.

---

### R3: PyInstaller Packaging Failures (Pre-PoA: 6 — MEDIUM)

**Pre-PoA Probability**: 3 | **Pre-PoA Impact**: 2 | **Score**: 6 (MEDIUM)

**Validated by**: E4 (indirect — checkpoint serialisation/deserialisation exercises PyArrow in a bundled context), E9 (direct — plugin system tests Python packaging and import isolation)

**Experiment E4 — Checkpoint System**: Uses PyArrow and Parquet for serialisation. Indirectly validates that the Python data stack (pyarrow, polars) can be serialised and deserialised correctly, which is a prerequisite for PyInstaller packaging.

**Experiment E9 — Plugin System**: Loads Python plugins dynamically and exercises import isolation. Directly probes whether Python dependency resolution works correctly in a bundled environment.

**Scenario Analysis**:

| Scenario | E4 Outcome | E9 Outcome | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|------------|------------|-----------------|-------------|----------------|----------|
| **Optimistic** | PASS — full checkpoint write/read integrity at 500MB | PASS — plugin loading ≤100ms/plugin, invocation p99 <20ms, sandbox isolation verified | −2 (Python data stack validated for bundling) | −1 (fallback to conda-pack confirmed viable but not needed) | (3−2) × (2−1) = **1** | LOW |
| **Neutral** | CONDITIONAL — integrity passes but write speed requires optimisation | CONDITIONAL — loading works but isolation has gaps (plugin can access restricted builtins) | −1 (partial — data stack works but packaging concerns remain) | 0 (conda-pack fallback still viable) | (3−1) × (2) = **4** | LOW |
| **Pessimistic** | FAIL — PyArrow serialisation produces corrupted checkpoints | FAIL — plugins fail to load in restricted environment, or sandbox escape detected | +1 (new risk driver: Python data stack fragility) | +1 (impact increased because no reliable packaging path without major rework) | (3+1) × (2+1) = **12** | HIGH |

**Key adjustment logic**:
- R3 has a defined fallback (conda-pack). If PyInstaller fails but conda-pack is not tested, the probability remains. If both experiments reveal fundamental Python packaging issues, conda-pack must be adopted as primary, which increases binary size (new risk driver) but may not affect the core R3 score.
- The severity of a pessimistic outcome is HIGH (12) rather than CRITICAL because conda-pack provides a viable alternative — the risk is about packaging convenience and binary size, not project viability.

---

### R4: Cross-Platform GUI Differences (Pre-PoA: 6 — MEDIUM)

**Pre-PoA Probability**: 3 | **Pre-PoA Impact**: 2 | **Score**: 6 (MEDIUM)

**Validated by**: E5 (direct — Vega-Lite rendering on all three target platforms), E10 (indirect — offline mode includes Tauri application startup on all platforms)

**Experiment E5 — Living Visualization**: Renders Observable Plot charts in a Tauri webview at 30+ FPS. Must work on Windows (WebView2), macOS (WKWebView), and Linux (WebKitGTK).

**Experiment E10 — Offline First**: Validates full-system startup and operation without network, including Tauri application bootstrap across platforms.

**Scenario Analysis**:

| Scenario | E5 Outcome | E10 Outcome | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|------------|------------|-----------------|-------------|----------------|----------|
| **Optimistic** | PASS — 30+ FPS on all platforms, zero rendering differences detected | PASS — startup completes without network on all platforms | −2 (cross-platform rendering validated) | −1 (progressive enhancement confirmed effective) | (3−2) × (2−1) = **1** | LOW |
| **Neutral** | CONDITIONAL — 30+ FPS on primary platform but degraded on secondary; minor rendering differences documented | PASS — offline startup works on all platforms | −1 (partial — rendering differences exist but are cosmetic) | 0 (feature flags can disable affected features per platform) | (3−1) × (2) = **4** | LOW |
| **Pessimistic** | FAIL — FPS below 20 on any platform, or major rendering inconsistency that affects data readability | FAIL — Tauri application fails to start on one or more platforms | +1 (cross-platform risk confirmed) | +1 (impact increased because core visualisation may not ship on all platforms) | (3+1) × (2+1) = **12** | HIGH |

**Key adjustment logic**:
- If E5 passes on all platforms, the cross-platform GUI risk is substantially retired. The remaining risk drivers are platform-specific system tray behaviour, file dialogs, and notifications — these are not tested by E5 or E10.
- If rendering differences are cosmetic only (font rendering, colour calibration), the risk score may decrease by 1 rather than 2, reflecting a partial validation.
- Platform-specific Tauri crashes in E10 are a HIGH severity signal. If one platform fails entirely, the implementation plan must include a dedicated platform bring-up sprint.

---

### R5: Performance Below 500ms Execution Target (Pre-PoA: 6 — MEDIUM)

**Pre-PoA Probability**: 3 | **Pre-PoA Impact**: 2 | **Score**: 6 (MEDIUM)

**Validated by**: E2 (indirect — state repo latency), E3 (indirect — scheduler throughput), E4 (indirect — checkpoint write speed), E5 (indirect — visualisation frame rate), E7 (indirect — memory pressure detection latency)

**Experiment Mapping**: Performance is a cross-cutting concern exercised by multiple experiments. No single experiment targets performance exclusively, but the aggregate of all experiment measurements provides a strong signal about the system's ability to meet the 500ms execution target.

**Scenario Analysis**:

| Scenario | Aggregate Outcome | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|-------------------|-----------------|-------------|----------------|----------|
| **Optimistic** | All five experiments meet their latency/throughput thresholds with margin. E2 reads <1µs median, E3 sustains 100+ steps/s, E4 writes 500MB in <10s, E5 sustains 30+ FPS, E7 detects pressure <200ms | −2 (performance budgets validated across all subsystems) | −1 (Phase 4 optimisation sprint becomes a reserve, not a necessity) | (3−2) × (2−1) = **1** | LOW |
| **Neutral** | Four of five experiments pass; one shows borderline performance that is within 20% of threshold. Performance is adequate but leaves no headroom | −1 (partial — most subsystems perform, but one requires optimisation) | 0 (Phase 4 optimisation sprint still required) | (3−1) × (2) = **4** | LOW |
| **Pessimistic** | Two or more experiments fail their latency/throughput thresholds. System performance is 2–5× below targets | +1 (performance is a systemic issue, not isolated) | +2 (impact increased: Phase 4 optimisation sprint alone is insufficient; architecture-level changes may be needed) | (3+1) × (2+2) = **16** | HIGH |

**Key adjustment logic**:
- Performance is an aggregate risk. The adjustment is based on the number of experiments that fail their timing thresholds, not on any single experiment.
- If E2 (state repo) alone fails but all others pass, the probability adjustment is −1 (partial) because the bottleneck is localised and can be optimised in Phase 4.
- If E3 (scheduler) fails its timing thresholds, the impact may increase because the OEDEO loop governs all runtime actions — a slow scheduler affects every operation.
- The maximum adjustment path leads to HIGH (16) not CRITICAL, because the Phase 4 optimisation sprint and the fallback option (negotiating relaxed budgets) provide a viable path.

---

### R6: Memory Exceeded 2–4GB Budget (Pre-PoA: 6 — MEDIUM)

**Pre-PoA Probability**: 3 | **Pre-PoA Impact**: 2 | **Score**: 6 (MEDIUM)

**Validated by**: E6 (indirect — capability model detects total RAM and calibrates thresholds), E7 (direct — memory manager detects pressure and triggers degradation before OOM)

**Experiment E6 — Capability Model**: Detects total system RAM and assigns capability levels. Provides the baseline for memory budget calculation.

**Experiment E7 — Memory Manager**: Validates threshold-based pressure detection, degradation triggers, and recovery detection. Directly probes the system's ability to stay within the 2–4GB budget.

**Scenario Analysis**:

| Scenario | E6 Outcome | E7 Outcome | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|------------|------------|-----------------|-------------|----------------|----------|
| **Optimistic** | PASS — 100% detection accuracy on all test machines | PASS — all thresholds detected within 200ms, degradation signals fire correctly, OOM prevention works | −2 (memory management validated as effective) | −1 (degradation strategy confirmed to contain memory overruns) | (3−2) × (2−1) = **1** | LOW |
| **Neutral** | PASS — detection accurate but RAM reading has 15% variance on some platforms | CONDITIONAL — thresholds detected but OOM prevention fails on fastest allocation test; recovery detection takes 800ms (vs 500ms target) | −1 (partial — memory management works under normal conditions but has edge cases) | 0 (fallback to safe mode with reduced batch size still viable) | (3−1) × (2) = **4** | LOW |
| **Pessimistic** | FAIL — RAM detection fails on one or more target platforms | FAIL — OOM prevention fails: process killed before Critical zone triggers; recovery detection unreliable | +2 (memory management cannot guarantee budget compliance) | +1 (risk materialised with major consequence — OOM crash) | (3+2) × (2+1) = **15** | HIGH |

**Key adjustment logic**:
- E7 is the primary signal for R6. If E7 passes, the memory budget risk is substantially mitigated. E6 is an input dependency — if E6 fails but E7 works with hard-coded limits, the probability reduction is smaller (−1 instead of −2).
- If E7 reveals that OOM prevention fails (the OS kills the process before the Critical zone triggers), this is a CRITICAL finding. The post-PoA score cannot be below HIGH regardless of other outcomes, because the safety guarantee is invalidated.
- The residual risk after optimistic outcome is LOW (1), acknowledging that PoA tests are short-duration (minutes) and memory behaviour over hours-long sessions is not validated.

---

### R7: Scope Creep from 31 Subsystems (Pre-PoA: 6 — MEDIUM)

**Pre-PoA Probability**: 3 | **Pre-PoA Impact**: 2 | **Score**: 6 (MEDIUM)

**Validated by**: E9 (indirect — experiment scope discipline validates that the team can constrain feature expansion to MVP boundaries)

**Experiment E9 — Plugin System**: The experiment is deliberately scoped to WASM MVP (no filesystem access, no networking). The team's ability to deliver E9 within its defined scope without scope creep is itself a signal of process discipline.

**Scenario Analysis**:

| Scenario | E9 Outcome | Process Observation | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|------------|---------------------|-----------------|-------------|----------------|----------|
| **Optimistic** | DELIVERED ON SCOPE — E9 implemented exactly to spec, no feature creep, completed within timebox | Team demonstrated strict scope discipline throughout PoA | −1 (process discipline validated by PoA execution) | −1 (change control process confirmed effective) | (3−1) × (2−1) = **2** | LOW |
| **Neutral** | DELIVERED WITH MINOR ADDITIONS — E9 implemented with 1–2 small additions that were approved through change control | Team demonstrated scope discipline but required active enforcement | 0 (scope discipline works with active management) | 0 (process as designed is functioning) | (3) × (2) = **6** | MEDIUM |
| **Pessimistic** | SCOPE CREEP OBSERVED — E9 grew beyond defined scope without change control approval; experiment completed late or with unapproved features | Process discipline failed during PoA (a low-pressure phase), indicating higher risk during implementation | +1 (scope creep process weakness confirmed) | +1 (without strong change control, 31 subsystems will inevitably expand) | (3+1) × (2+1) = **12** | HIGH |

**Key adjustment logic**:
- R7 is a process risk, not a technical risk. The primary signal is the team's behaviour during PoA, not experimental outcomes.
- If the team delivers all 10 experiments on scope and on time, the scope creep risk is reduced. If any experiment experienced uncontrolled scope expansion, the risk may increase.
- The adjustment is inherently subjective — it depends on the Architecture Review Board's assessment of the team's process discipline. However, the assessment must be based on documented evidence (sprint reviews, experiment scope changes, change request logs).

---

### R8: Integration Failures Across Rust/Python/TS (Pre-PoA: 6 — MEDIUM)

**Pre-PoA Probability**: 3 | **Pre-PoA Impact**: 2 | **Score**: 6 (MEDIUM)

**Validated by**: E1 (direct — Rust↔Python IPC integration), E8 (direct — three-language event chain), E10 (indirect — all-layer offline integration)

**Experiment E1 — IPC Transport**: Validates the Rust↔Python integration boundary — the most critical cross-language interface.

**Experiment E8 — Cross-language Event Flow**: Validates the complete event chain across all three languages (Rust → Python → Rust → TypeScript), exercising every integration point.

**Experiment E10 — Offline First**: Validates that all modules (across all languages) work together in an integrated offline scenario.

**Scenario Analysis**:

| Scenario | E1 Outcome | E8 Outcome | E10 Outcome | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|------------|------------|-------------|-----------------|-------------|----------------|----------|
| **Optimistic** | PASS | PASS | PASS | −2 (all integration points validated across multiple experiments) | −1 (continuous integration and contract tests confirmed effective) | (3−2) × (2−1) = **1** | LOW |
| **Neutral** | PASS | CONDITIONAL — e2e latency acceptable but ordering violations under load | PASS | −1 (primary integration paths validated; advanced scenarios need more work) | 0 (contract tests caught the issue; fallback to file-based exchange viable) | (3−1) × (2) = **4** | LOW |
| **Pessimistic** | FAIL or CONDITIONAL | FAIL — cascade failure or unacceptable latency | CONDITIONAL — integration works but with significant limitations | +2 (integration failure confirmed across multiple experiments) | +1 (impact increased because integration failures affect all phases and require cross-team coordination to resolve) | (3+2) × (2+1) = **15** | HIGH |

**Key adjustment logic**:
- R8 is assessed by the aggregate integration behaviour across E1, E8, and E10. If any of these experiments fails due to interface mismatch, the risk probability increases.
- If E1 passes but E8 fails, the probability increase is smaller (+1 instead of +2) because the basic Rust↔Python interface works but the multi-hop configuration has issues.
- If E10 reveals integration issues that were not caught by E1 or E8, this indicates a gap in the integration test strategy, which may increase both probability and impact.

---

### R9: Quality Gate Bottlenecks Slowing Development (Pre-PoA: 4 — LOW)

**Pre-PoA Probability**: 2 | **Pre-PoA Impact**: 2 | **Score**: 4 (LOW)

**Validated by**: No single experiment; assessed across all experiment outcomes

**Experiment Coverage**: R9 is a process risk that is not directly probed by any experiment. The assessment is based on observing how quality gates (code review, test coverage, benchmark thresholds) affected the PoA team's velocity.

**Scenario Analysis**:

| Scenario | Observed Behaviour | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|-------------------|-----------------|-------------|----------------|----------|
| **Optimistic** | Quality gates did not slow down any experiment; all gates passed without exception; team reported gates were helpful | −1 (gates proven to be appropriately calibrated) | −1 (gate calibration confirmed; no schedule impact expected) | (2−1) × (2−1) = **1** | LOW |
| **Neutral** | Quality gates caused minor delays (1–2 days cumulative across PoA); team reported some gates were too strict but adjustments were made | 0 (gates functioned as designed — some friction is intentional) | 0 (minor delays occurred but were manageable) | (2) × (2) = **4** | LOW |
| **Pessimistic** | Quality gates caused significant delays (5+ days cumulative); multiple gates failed repeatedly; team morale affected; gates had to be temporarily lowered | +2 (gate calibration is significantly off) | +1 (schedule impact confirmed; Phase 0 gate review did not resolve issues) | (2+2) × (2+1) = **12** | HIGH |

**Key adjustment logic**:
- R9's assessment is based on the team's experience with quality processes during PoA, not on experimental data. The Architecture Review Board should survey experiment leads and aggregate feedback.
- The transition from pre-PoA (Phase 0) to implementation is when quality gates become stricter. If teams struggled with gates during PoA (where code is explicitly spike-quality), the risk increases significantly for implementation.
- A pessimistic outcome triggers a mandatory gate criteria review before implementation begins.

---

### R10: Key Person Dependency (Rust Expert) (Pre-PoA: 4 — LOW)

**Pre-PoA Probability**: 2 | **Pre-PoA Impact**: 2 | **Score**: 4 (LOW)

**Validated by**: No direct experiment; assessed from team structure and knowledge distribution during PoA

**Experiment Coverage**: R10 is a resource risk managed by process (pair programming, documentation, cross-training). The PoA execution itself provides evidence: if all experiments were delivered without a single person being indispensable, the risk is reduced.

**Scenario Analysis**:

| Scenario | Observed Behaviour | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|-------------------|-----------------|-------------|----------------|----------|
| **Optimistic** | All experiments had multiple contributors; no experiment was blocked by a single person's unavailability; knowledge was distributed across the team | −1 (team demonstrated resilience) | −1 (documentation and pair programming confirmed effective) | (2−1) × (2−1) = **1** | LOW |
| **Neutral** | Most experiments had shared ownership, but 1–2 critical experiments (E1, E3) were single-person dependent. Documentation is in progress but incomplete | 0 (some progress but key dependencies remain) | 0 (mitigation partially effective) | (2) × (2) = **4** | LOW |
| **Pessimistic** | One or more experiments could not proceed when the key person was unavailable (illness, other commitments). Bus factor is 1 for Rust core and IPC | +2 (key person dependency confirmed as a real blocker) | +1 (impact increased because the risk materialised during PoA and caused delays) | (2+2) × (2+1) = **12** | HIGH |

**Key adjustment logic**:
- R10 assessment is based on observable team dynamics during the 4-week PoA. The Architecture Review Board should review git commit authorship, code review participation, and experiment lead assignments.
- If the Rust expert was the sole author of E1 (IPC), E3 (Scheduler), and E7 (Memory), and no other team member can explain those experiments in detail, the risk remains at pre-PoA or increases.
- Cross-training is a mitigation, not a risk reduction in itself — the team must demonstrate that cross-training actually occurred and produced effective secondary owners.

---

### R11: Rust Learning Curve for Team (Pre-PoA: 4 — LOW)

**Pre-PoA Probability**: 2 | **Pre-PoA Impact**: 2 | **Score**: 4 (LOW)

**Validated by**: E6 (indirect — capability model exercises Rust's trait system and ownership model, serving as a skill-building milestone)

**Experiment E6 — Capability Model**: The first Rust experiment that exercises advanced language features (traits, conditional compilation, platform-specific APIs). The team's success with E6 is a proxy for Rust proficiency.

**Scenario Analysis**:

| Scenario | E6 Outcome | Team Velocity Signal | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|------------|----------------------|-----------------|-------------|----------------|----------|
| **Optimistic** | DELIVERED ON TIME — E6 completed within 3-day budget; code review showed idiomatic Rust; team reported confidence with ownership model | All Rust experiments (E1–E4, E6–E7) delivered on or ahead of schedule; compiler error frequency decreased over PoA | −2 (Rust proficiency validated) | −1 (learning curve did not affect velocity) | (2−2) × (2−1) = **0** → **1** (minimum) | LOW |
| **Neutral** | DELIVERED WITH HELP — E6 completed on time but required significant mentoring from Rust expert; code review found non-idiomatic patterns | Rust experiments were delivered late by 10–20% due to borrow-checker issues; team reported improving but still learning | 0 (learning curve exists but is manageable) | 0 (velocity impact is within the Phase 0 buffer) | (2) × (2) = **4** | LOW |
| **Pessimistic** | DELAYED OR REWRITTEN — E6 took 2× the estimated time; code had safety issues; team member expressed significant difficulty with Rust | Multiple Rust experiments delayed; borrow checker frequently blocked progress; team morale on Rust tasks is low | +2 (Rust learning curve is a significant obstacle) | +1 (velocity impact exceeds Phase 0 buffer; schedule risk for Phase 1 Rust core) | (2+2) × (2+1) = **12** | HIGH |

**Key adjustment logic**:
- E6 is the most Rust-intensive experiment (systems programming, platform APIs, traits). However, the assessment should consider all Rust experiments collectively.
- The transition from pre-PoA to implementation involves a significant increase in Rust code complexity (full state machine, IPC infrastructure, OEDEO kernel). If the team struggled with E6's ~350 lines of Rust, the 5000+ line implementation phase poses a substantially higher risk.
- A pessimistic outcome triggers the fallback: reduce Rust scope, move non-critical components to Python.

---

### R12: Dependency Breakage During 36-Week Timeline (Pre-PoA: 4 — LOW)

**Pre-PoA Probability**: 2 | **Pre-PoA Impact**: 2 | **Score**: 4 (LOW)

**Validated by**: No direct experiment; assessed from dependency stability during PoA

**Experiment Coverage**: R12 is an external risk managed by process (lock files, pinned versions, CI scanning). The PoA phase provides a 4-week observation window of dependency stability across the Rust, Python, and TypeScript ecosystems.

**Scenario Analysis**:

| Scenario | Observed Behaviour | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|-------------------|-----------------|-------------|----------------|----------|
| **Optimistic** | No dependency-related build failures during entire PoA. All crate, package, and npm versions remained compatible. Zero alerts from Dependabot or CI | −1 (dependency ecosystem stable during observation window) | −1 (abstraction behind interfaces confirmed effective — no dependency change required code changes) | (2−1) × (2−1) = **1** | LOW |
| **Neutral** | 1–2 minor dependency issues occurred (e.g., patch version update required a pin adjustment) but were resolved within 24 hours without experiment delay | 0 (dependency issues exist but are manageable with current process) | 0 (process handled the issues; no schedule impact) | (2) × (2) = **4** | LOW |
| **Pessimistic** | Dependency breakage caused experiment delays (e.g., a Tauri v2 API change broke E5; a PyArrow version incompatibility broke E1). Resolution took 3+ days | +1 (dependency breakage confirmed as a real risk during PoA) | +1 (impact confirmed — 36-week timeline makes multiple breakages likely) | (2+1) × (2+1) = **9** | MEDIUM |

**Key adjustment logic**:
- The 4-week PoA window is short relative to the 36-week implementation. Even if no breakage occurred during PoA, the probability can only decrease by 1 (not 2) because the observation window covers only ~11% of the implementation timeline.
- If a dependency breakage actually caused an experiment delay, the probability must increase by at least 1 regardless of any other factor.
- The risk score cannot go below LOW (1) because dependency breakage is a fact of life in multi-language projects — the question is frequency and impact, not whether it will occur.

---

### R13: Tauri v2+ API Instability (Pre-PoA: 4 — LOW)

**Pre-PoA Probability**: 2 | **Pre-PoA Impact**: 2 | **Score**: 4 (LOW)

**Validated by**: No direct experiment; assessed from Tauri stability during PoA experiments E5 and E8

**Experiment Coverage**: E5 and E8 both use Tauri APIs (event system, webview integration, IPC bridge). The stability of these APIs during the PoA phase provides evidence about Tauri v2's maturity.

**Scenario Analysis**:

| Scenario | Observed Behaviour | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|-------------------|-----------------|-------------|----------------|----------|
| **Optimistic** | No Tauri API changes affected E5 or E8 during the 4-week PoA. All used APIs were stable and matched documentation. No deprecation warnings | −1 (Tauri v2 API surface stable during observation) | −1 (abstraction layer confirmed effective — Tauri code is isolated behind interfaces) | (2−1) × (2−1) = **1** | LOW |
| **Neutral** | Minor Tauri API changes occurred (e.g., event payload format changed, requiring a one-line fix) but were handled within the abstraction layer | 0 (API churn exists but abstraction layer contains the impact) | 0 (process of pinning version and reviewing changelogs works) | (2) × (2) = **4** | LOW |
| **Pessimistic** | Tauri API changes broke experiment functionality (e.g., Tauri event system changed breaking E8; webview behaviour changed affecting E5 rendering). Required significant rework | +2 (Tauri v2 API instability confirmed) | +1 (impact significant — if this continues during implementation, Phase 3 will be substantially delayed) | (2+2) × (2+1) = **12** | HIGH |

**Key adjustment logic**:
- The 4-week observation window is more meaningful for R13 than for R12 because Tauri v2 is still maturing. A stable 4 weeks suggests but does not guarantee future stability.
- If E5 or E8 experienced Tauri-specific issues that required workarounds, the probability may increase even if the experiment ultimately passed (the workaround is a leading indicator of future trouble).
- The existence of the abstraction layer (Tauri code behind platform interfaces) is factored into the impact assessment — if the abstraction layer worked correctly, impact adjustments are smaller.

---

### R14: Python Ecosystem Fragmentation (Pre-PoA: 4 — LOW)

**Pre-PoA Probability**: 2 | **Pre-PoA Impact**: 2 | **Score**: 4 (LOW)

**Validated by**: No direct experiment; assessed from Python dependency stability during PoA (E1 uses PyArrow, E4 uses PyArrow/Parquet, E9 uses Python plugin system, E10 uses full Python stack)

**Experiment Coverage**: Four experiments (E1, E4, E9, E10) exercise Python dependencies extensively. The combined behaviour of PyArrow, pyzmq, and the Python standard library during PoA provides evidence about ecosystem stability.

**Scenario Analysis**:

| Scenario | Observed Behaviour | Probability Adj. | Impact Adj. | Post-PoA Score | Severity |
|----------|-------------------|-----------------|-------------|----------------|----------|
| **Optimistic** | All Python dependencies (PyArrow, pyzmq, psutil, etc.) worked without compatibility issues across all experiments. No deprecation warnings. No import or linking errors | −1 (Python ecosystem stable during observation) | −1 (wrapper modules and pinned versions confirmed effective) | (2−1) × (2−1) = **1** | LOW |
| **Neutral** | Minor Python dependency issues occurred (e.g., PyArrow version required an upgrade for a bug fix; pyzmq had a deprecation warning) but were resolved within one day | 0 (minor issues exist but process handles them) | 0 (process working as designed) | (2) × (2) = **4** | LOW |
| **Pessimistic** | Python dependency incompatibility caused experiment delays or failures (e.g., PyArrow schema mismatch between Rust and Python; pyzmq version conflict; psutil API change across platforms) | +1 (Python ecosystem fragmentation confirmed) | +1 (impact significant — 36-week timeline increases exposure to breaking changes) | (2+1) × (2+1) = **9** | MEDIUM |

**Key adjustment logic**:
- R14 is structurally similar to R12 (Dependency Breakage) but scoped specifically to the Python ecosystem. The same observation window constraint applies: 4 weeks covers ~11% of the implementation timeline.
- If a Python-specific issue caused an experiment to fail or significantly delayed it, the probability must increase. The adjustment may be +2 if the issue was fundamental (e.g., PyArrow and Rust Arrow schema incompatibility that required redesign).
- The existence of wrapper modules (DataProvider trait, plugin sandbox) reduces the impact adjustment, because dependency changes are localised.

---

## 4. Post-Experiment Risk Scoring Template

After all PoA experiments have completed and their results are available, each of the 14 risks must be documented using the following template. This template ensures consistent, traceable risk reassessment across all risks.

```
### [Risk ID]: [Risk Name]

- **Pre-PoA Score**: [Probability] × [Impact] = [Score] ([Severity])
- **Validating Experiments**: [E-N, E-N, ...]
- **Experiment Outcomes**:
  - [E-N]: [PASS / CONDITIONAL / FAIL] — [Brief evidence statement referencing specific metrics or observations]
  - [E-N]: [PASS / CONDITIONAL / FAIL] — [Brief evidence statement referencing specific metrics or observations]
- **Adjusted Probability**: [1–5], **Justification**: [Specific reference to experimental evidence and the adjustment factor from Section 2.2 that was applied]
- **Adjusted Impact**: [1–5], **Justification**: [Specific reference to experimental evidence and the adjustment factor from Section 2.3 that was applied]
- **Post-PoA Score**: [P] × [I] = [Score] ([Severity])
- **Score Change**: [±N, direction — e.g., "−4, reduced" or "+6, increased"]
- **Remaining Risk Drivers**: [List of risk elements that are not fully retired by PoA and will carry forward into implementation]
- **Updated Mitigation**: [Revised mitigation strategy for implementation phase, incorporating lessons learned from PoA]
- **Residual Risk Threshold**: [One of: "Acceptable — proceed with standard monitoring" / "Requires architecture review before implementation" / "Requires architecture change — TDR re-opened"]
```

### Completed Example (Illustrative — R1 with Hypothetical PASS Outcomes)

```
### R1: IPC Complexity

- **Pre-PoA Score**: 4 × 2 = 9 (HIGH)
- **Validating Experiments**: E1, E8
- **Experiment Outcomes**:
  - E1: PASS — Latency p99 1.2ms (target <1.5ms), throughput 128 MB/s (target >100 MB/s), combined RSS overhead 12 MB (target <15 MB). Server recovers from client crash in 65ms (target <100ms). All five success thresholds met.
  - E8: PASS — End-to-end latency median 22ms (target <30ms), p99 41ms (target <50ms). Zero out-of-order events across 10,000-event test. No cascade failure in any component kill test.
- **Adjusted Probability**: 2, **Justification**: E1 directly validated the primary risk driver (Arrow+ZMQ IPC latency, throughput, failure recovery met all thresholds). Probability reduced by 2 points per Section 2.2 (direct validation of risk driver).
- **Adjusted Impact**: 1, **Justification**: E1 and E8 both confirmed that the fallback (file-based exchange) is not needed under normal operation. Impact reduced by 1 point per Section 2.3 (mitigation confirmed effective).
- **Post-PoA Score**: 2 × 1 = 2 (LOW)
- **Score Change**: −7, reduced
- **Remaining Risk Drivers**: Schema evolution over time (not tested in PoA); long-running IPC stability beyond 30-second test window; cross-machine IPC (tested only on localhost).
- **Updated Mitigation**: Proceed with Arrow+ZMQ as primary IPC. Add schema versioning to IPC contract in implementation. Include 1-hour soak test in integration test suite. Document cross-machine IPC as a v1.1 enhancement.
- **Residual Risk Threshold**: Acceptable — proceed with standard monitoring.
```

---

## 5. Contingency Decision Framework

The following rules are evaluated automatically once all 14 post-PoA risk scores are computed. The rules are hierarchical: evaluate Rule 1 first, then Rule 2, etc. The first rule that matches determines the contingency action.

### Rule 1: Critical Risk Present

**Condition**: Any risk has a post-PoA score ≥ 17 (CRITICAL).

**Action**: **IMMEDIATE ARCHITECTURE REVIEW**. The Architecture Board is convened within 48 hours. The TDR(s) associated with the critical risk are re-opened. The implementation phase is blocked until the Architecture Board issues a decision.

**Rationale**: A CRITICAL score means the risk, if realised, would be project-threatening. Post-PoA, we have experimental evidence that the risk is both likely (probability 4–5) and severe (impact 4–5). The architecture must be redesigned before implementation proceeds.

**Escalation**: Automatic escalation to Technical Steering Committee per Section 10 of RISK_EXECUTION_PLAN.md (Level 3 escalation).

### Rule 2: HIGH Risks Remain HIGH or Increased

**Condition**: Any pre-PoA HIGH risk (R1, R2) retains a post-PoA score ≥ 10 (HIGH) or increases in score (score change is positive).

**Action**: **TARGETED ARCHITECTURE REVIEW**. The specific subsystem(s) affected by the risk(s) are reviewed by the Architecture Board. The experiment results for the relevant risks are analysed to determine the root cause of the persistent/increased score.

**Decision options**:
- **Accept with enhanced mitigation**: The Architecture Board determines that the risk, while still HIGH, has a defined mitigation path that can be executed during implementation. A detailed risk mitigation plan with sprint-level milestones is required.
- **Architecture change required**: The Architecture Board determines that the architecture assumption validated by the failed/poorly-performing experiment must be changed. The relevant TDR is re-opened.
- **Re-scope**: The feature or component affected by the risk is deferred to v1.1 or removed from scope.

**Rationale**: Pre-PoA HIGH risks received the most aggressive mitigation planning and the most focused experiments. If they remain HIGH after PoA, the mitigation strategy has failed and a different approach is needed.

### Rule 3: Multiple Risks at HIGH

**Condition**: Three or more risks have post-PoA scores ≥ 10 (HIGH).

**Action**: **SECOND PoA ROUND CONSIDERED**. The Architecture Board evaluates whether the accumulation of HIGH risks indicates a systemic issue with the architecture or the PoA approach.

**Decision options**:
- **Proceed with enhanced oversight**: The Architecture Board determines that the HIGH risks are independent and can be managed individually during implementation. Each HIGH risk requires a dedicated risk owner and a detailed mitigation plan with weekly reporting.
- **Second PoA round**: The Architecture Board determines that the HIGH risks indicate insufficient validation of core architectural assumptions. A second PoA phase (E11–E15 or revised E1–E10) is scoped and scheduled before implementation begins.

**Rationale**: Multiple HIGH risks suggest that the PoA may have been insufficiently aggressive in its thresholds, or that the architecture has systemic weaknesses that individual experiments did not isolate. A second PoA round is expensive (4+ weeks) but prevents a failed implementation.

### Rule 4: All HIGH Risks Reduced to MEDIUM or Below

**Condition**: All pre-PoA HIGH risks (R1, R2) have post-PoA scores ≤ 9 (MEDIUM or lower). All other risks are ≤ 9.

**Action**: **IMPLEMENTATION MAY PROCEED**. The risk register is updated with post-PoA scores and carried forward into the implementation phase. The standard risk monitoring cadence (weekly review at Sprint Planning) resumes.

**Rationale**: The PoA has validated that the architecture is viable and the risk posture has improved. Implementation can proceed with confidence, guided by the updated risk register and the implementation recommendations from each experiment.

### Rule 5: New Risk Discovered

**Condition**: Any PoA experiment reveals a risk driver that was not documented in the pre-PoA risk register.

**Action**: **NEW RISK CREATED**. The new risk is assigned a sequential ID (R15 onward), scored using the pre-PoA methodology (probability × impact on 1–5 scales), and added to the risk register with a named owner, mitigation plan, and fallback.

**Examples of new risks that could emerge from PoA**:
- R15: Schema versioning complexity (from E1 or E2 revealing that Arrow schema evolution is more complex than assumed)
- R16: Python subprocess overhead for plugin isolation (from E9 revealing that multiprocessing overhead exceeds latency budget)
- R17: Cross-platform filesystem path inconsistency (from E4 or E10 revealing that path handling differs across OS targets)

**Rationale**: The PoA is explicitly designed to surface unknown unknowns. When a new risk is discovered, it must be documented and managed with the same rigour as the original 14 risks.

### Summary Table

| Rule | Condition | Action | Timeline |
|------|-----------|--------|----------|
| 1 | Any risk ≥ 17 (CRITICAL) | Architecture review; TDR re-opened; implementation blocked | 48 hours to convene |
| 2 | Pre-PoA HIGH remains ≥ 10 or increases | Targeted architecture review; accept/redesign/re-scope | 1 week for decision |
| 3 | 3+ risks ≥ 10 (HIGH) | Second PoA round considered; systemic evaluation | 2 weeks for decision |
| 4 | All HIGH risks ≤ 9 | Implementation may proceed | Immediate |
| 5 | New risk discovered | New risk ID; added to register | Within 24 hours |

---

## 6. Risk Reevaluation Report Template

The following template is used to produce the complete Risk Reevaluation Report at the end of the PoA phase. This report is submitted to the Architecture Review Board for approval and becomes the baseline risk register for the implementation phase.

```
# Risk Reevaluation Report — Autonomous Learning Runtime (ALR)

**Report Date**: [YYYY-MM-DD]
**Author**: [PoA Lead Name]
**Reviewer**: [Architecture Board Member]
**Status**: [Draft / For Review / Approved]

---

## 1. Executive Summary

[3–5 paragraph summary of the reevaluation. Includes:
- Number of risks whose score changed (reduced vs. increased)
- Number of risks remaining at each severity level (LOW / MEDIUM / HIGH / CRITICAL)
- Whether any contingency rule was triggered
- Overall recommendation: proceed to implementation, architecture change required, or second PoA round]

## 2. Reevaluation Process

[Description of how the reevaluation was conducted:
- Date and duration of the reevaluation session
- Who participated
- Which experiment results were reviewed
- Any deviations from the defined process in Section 2.5 of RISK_REEVALUATION.md]

## 3. Risk-by-Risk Reevaluation

[For each of the 14 risks, include the completed Post-Experiment Risk Scoring Template from Section 4.]

### R1: IPC Complexity
[Completed template]
### R2: State Machine Implementation Errors
[Completed template]
### R3: PyInstaller Packaging Failures
[Completed template]
### R4: Cross-Platform GUI Differences
[Completed template]
### R5: Performance Below Execution Target
[Completed template]
### R6: Memory Exceeded Budget
[Completed template]
### R7: Scope Creep from Subsystems
[Completed template]
### R8: Integration Failures Across Languages
[Completed template]
### R9: Quality Gate Bottlenecks
[Completed template]
### R10: Key Person Dependency
[Completed template]
### R11: Rust Learning Curve
[Completed template]
### R12: Dependency Breakage
[Completed template]
### R13: Tauri v2+ API Instability
[Completed template]
### R14: Python Ecosystem Fragmentation
[Completed template]

## 4. New Risks (if any)

[For each new risk discovered during PoA:
### R15: [Risk Name]
- **Description**: [How the risk was discovered, which experiment, what evidence]
- **Pre-PoA Score** (assessed at discovery): [P] × [I] = [Score] ([Severity])
- **Validating Experiments**: [Which experiment(s) revealed this risk]
- **Proposed Mitigation**: [Initial mitigation strategy]
- **Proposed Fallback**: [If mitigation fails]
- **Owner**: [Assigned owner]]

## 5. Contingency Evaluation

[Document which contingency rules from Section 5 were evaluated and the outcome of each:

| Rule | Condition Checked | Met? | Action Taken |
|------|------------------|------|-------------|
| 1 | Any risk ≥ 17 (CRITICAL) | Yes/No | [Action or N/A] |
| 2 | Pre-PoA HIGH remains ≥ 10 or increases | Yes/No | [Action or N/A] |
| 3 | 3+ risks ≥ 10 (HIGH) | Yes/No | [Action or N/A] |
| 4 | All HIGH risks ≤ 9 | Yes/No | [Action or N/A] |
| 5 | New risk discovered | Yes/No | [List new risks or N/A] |

## 6. Recommendations for Implementation

[Based on the reevaluation, specific recommendations for the implementation phase:
1. Updated risk scores to be carried forward
2. Risks requiring active mitigation during implementation
3. Risks that can be downgraded to monitoring-only
4. Process changes recommended based on PoA lessons learned
5. Architecture changes required (if any)
6. Suggested adjustments to the implementation plan (sprint allocations, phase boundaries)]

## 7. Approval

**Architecture Review Board Decision**:

☐ APPROVED — Implementation may proceed with the updated risk register.
☐ CONDITIONALLY APPROVED — Implementation may proceed subject to conditions (listed below).
☐ NOT APPROVED — Architecture changes or second PoA round required (see Section 5).

**Conditions (if applicable)**:
1. [Condition 1]
2. [Condition 2]

**Signatures**:

_______________________________
Architecture Board Chair
Date: [YYYY-MM-DD]

_______________________________
Engineering Lead
Date: [YYYY-MM-DD]

## 8. Appendix: Evidence Traceability

| Risk ID | Experiment | Evidence Artifact | Location |
|---------|------------|-------------------|----------|
| R1 | E1 | E1_RESULT.md | experiments/e1-ipc/ |
| R1 | E8 | E8_RESULT.md | experiments/e8-event-flow/ |
| ... | ... | ... | ... |
```

---

## 7. Pre-PoA Risk Baseline

The following table consolidates all 14 implementation risks with their pre-PoA scores, probability and impact assessments, severity classification, category, and the experiments that validate each risk. This table serves as the reference baseline against which post-PoA score changes are measured.

| ID | Risk Name | Category | Pre-PoA P | Pre-PoA I | Pre-PoA Score | Severity | Validating Experiments |
|----|-----------|----------|-----------|-----------|---------------|----------|----------------------|
| R1 | IPC Complexity between Rust, Python, TypeScript | Technical | 4 | 2 | 9 | HIGH | E1 (direct), E8 (indirect) |
| R2 | State machine errors from 26+ categories | Technical | 4 | 2 | 9 | HIGH | E2 (direct), E3 (indirect) |
| R3 | PyInstaller packaging failures | Technical | 3 | 2 | 6 | MEDIUM | E4 (indirect), E9 (direct) |
| R4 | Cross-platform GUI differences | Technical | 3 | 2 | 6 | MEDIUM | E5 (direct), E10 (indirect) |
| R5 | Performance below 500ms execution target | Technical | 3 | 2 | 6 | MEDIUM | E2, E3, E4, E5, E7 (indirect) |
| R6 | Memory exceeded 2–4GB budget | Technical | 3 | 2 | 6 | MEDIUM | E6 (indirect), E7 (direct) |
| R7 | Scope creep from 31 subsystems | Process | 3 | 2 | 6 | MEDIUM | E9 (scope discipline) |
| R8 | Integration failures across Rust/Python/TS | Process | 3 | 2 | 6 | MEDIUM | E1 (direct), E8 (direct), E10 (indirect) |
| R9 | Quality gate bottlenecks slowing development | Process | 2 | 2 | 4 | LOW | None (assessed across all) |
| R10 | Key person dependency (Rust expert) | Resource | 2 | 2 | 4 | LOW | None (team observation) |
| R11 | Rust learning curve for team | Resource | 2 | 2 | 4 | LOW | E6 (indirect skill signal) |
| R12 | Dependency breakage during 36-week timeline | Resource | 2 | 2 | 4 | LOW | None (4-week observation) |
| R13 | Tauri v2+ API instability | External | 2 | 2 | 4 | LOW | E5, E8 (indirect observation) |
| R14 | Python ecosystem fragmentation | External | 2 | 2 | 4 | LOW | E1, E4, E9, E10 (indirect) |

### Baseline Summary Statistics

| Metric | Pre-PoA Value |
|--------|---------------|
| Total Risks | 14 |
| Critical Risks (Score ≥ 17) | 0 |
| HIGH Risks (Score 10–16) | 2 (R1: 9\*, R2: 9\*) |
| MEDIUM Risks (Score 5–9) | 6 (R3, R4, R5, R6, R7, R8) |
| LOW Risks (Score 1–4) | 6 (R9, R10, R11, R12, R13, R14) |
| Total Risk Exposure (sum of all scores) | 78 |
| Risks with direct experiment coverage | 8 (R1–R8) |
| Risks with indirect / process coverage | 6 (R9–R14) |

> \*Note: R1 and R2 are scored 9 on the pre-PoA scale (3×3 using the original 3-point probability and 4-point impact scales). On the reevaluation's 1–5 scale, these map to P=4, I=2 for reevaluation purposes, producing the equivalent severity classification.

### Experiment-to-Risk Coverage Summary

| Experiment | Primary Risk Coverage | Secondary Risk Coverage |
|------------|---------------------|------------------------|
| E1 — IPC Transport | R1 (IPC), R8 (Integration) | — |
| E2 — State Repository | R2 (State Machine), R5 (Performance) | — |
| E3 — Scheduler | R2 (State Machine), R5 (Performance) | — |
| E4 — Checkpoint System | R3 (PyInstaller), R5 (Performance) | — |
| E5 — Living Visualization | R4 (Cross-Platform), R5 (Performance) | R13 (Tauri) |
| E6 — Capability Model | R6 (Memory), R11 (Rust Learning) | — |
| E7 — Memory Manager | R5 (Performance), R6 (Memory) | — |
| E8 — Cross-language Event Flow | R1 (IPC), R8 (Integration) | R13 (Tauri) |
| E9 — Plugin System | R3 (PyInstaller), R7 (Scope Creep) | R14 (Python) |
| E10 — Offline First | R4 (Cross-Platform), R8 (Integration) | R14 (Python) |

---

## 8. Expected Post-PoA Risk Profile

This section projects the expected post-PoA risk profile under the **optimistic scenario** — that is, assuming all experiments pass their primary success thresholds and no unexpected risk drivers are discovered. This projection serves as the target outcome for the PoA phase. The actual post-PoA profile will be computed using the templates in Section 4 after experiments complete.

### Optimistic Post-PoA Score Projections

| ID | Risk Name | Pre-PoA Score | Expected P | Expected I | Expected Score | Expected Severity | Score Change |
|----|-----------|---------------|------------|------------|----------------|-------------------|-------------|
| R1 | IPC Complexity | 9 (HIGH) | 2 | 1 | **2** | LOW | −7 |
| R2 | State Machine Errors | 9 (HIGH) | 2 | 1 | **2** | LOW | −7 |
| R3 | PyInstaller Packaging | 6 (MEDIUM) | 1 | 1 | **1** | LOW | −5 |
| R4 | Cross-Platform GUI | 6 (MEDIUM) | 1 | 1 | **1** | LOW | −5 |
| R5 | Performance Below Target | 6 (MEDIUM) | 1 | 1 | **1** | LOW | −5 |
| R6 | Memory Exceeded Budget | 6 (MEDIUM) | 1 | 1 | **1** | LOW | −5 |
| R7 | Scope Creep | 6 (MEDIUM) | 2 | 1 | **2** | LOW | −4 |
| R8 | Integration Failures | 6 (MEDIUM) | 1 | 1 | **1** | LOW | −5 |
| R9 | Quality Gate Bottlenecks | 4 (LOW) | 1 | 1 | **1** | LOW | −3 |
| R10 | Key Person Dependency | 4 (LOW) | 1 | 1 | **1** | LOW | −3 |
| R11 | Rust Learning Curve | 4 (LOW) | 0* | 1 | **1** | LOW | −3 |
| R12 | Dependency Breakage | 4 (LOW) | 1 | 1 | **1** | LOW | −3 |
| R13 | Tauri v2+ API Instability | 4 (LOW) | 1 | 1 | **1** | LOW | −3 |
| R14 | Python Ecosystem Fragmentation | 4 (LOW) | 1 | 1 | **1** | LOW | −3 |

> \*R11 probability floors at 1 minimum, so 0→1 in the score calculation.

### Expected Risk Profile Summary

| Metric | Pre-PoA | Expected Post-PoA (Optimistic) | Change |
|--------|---------|-------------------------------|--------|
| Critical Risks (≥17) | 0 | 0 | 0 |
| HIGH Risks (10–16) | 2 | 0 | −2 |
| MEDIUM Risks (5–9) | 6 | 0 | −6 |
| LOW Risks (1–4) | 6 | 14 | +8 |
| Total Risk Exposure | 78 | **17** | −61 (−78%) |
| Risks requiring active mitigation | 8 (score ≥5) | 0 (all ≤2) | −8 |

### Expected Post-PoA Risk Heat Map

```
Pre-PoA:                                 Post-PoA (Optimistic):
                                        
  HIGH ■■  (R1, R2)                       HIGH 
  MED  ■■■■■■  (R3-R8)                   MED  
  LOW  ■■■■■■  (R9-R14)                  LOW  ■■■■■■■■■■■■■■  (ALL 14)
  ─────────────────                     ─────────────────
  0    2    4    6    8                  0    2    4    6    8
       Count of Risks                         Count of Risks
```

### Interpretation of Expected Profile

Under the optimistic scenario (all experiments pass), the ALR risk posture improves dramatically:

1. **All HIGH and MEDIUM risks are retired**: Every risk with a pre-PoA score of 6 or higher drops to LOW (≤2). This means that the PoA phase, if fully successful, effectively validates the core architectural assumptions to the point where no risk requires active mitigation during implementation.

2. **Total risk exposure reduces by 78%**: From 78 cumulative score points to 17. This is the best-case outcome and represents the maximum value the PoA phase can deliver.

3. **Residual risk is uniformly LOW**: All 14 risks cluster at scores of 1–2. The remaining risk drivers are things that PoA cannot test (long-duration stability, schema evolution over time, team dynamics changes, upstream ecosystem shifts beyond the 4-week window).

4. **Contingency Rule 4 is triggered**: All HIGH risks reduced to MEDIUM or below → implementation may proceed.

5. **No new risks expected**: In the optimistic scenario, experiments reveal no unknown unknowns. The risk register remains complete at 14 risks.

### Conservative Scenario (Neutral — Realistic Expectation)

A more conservative expectation — accounting for the reality that some experiments may pass with conditions — yields the following profile:

| ID | Expected Score | Severity |
|----|---------------|----------|
| R1 | 6 | MEDIUM |
| R2 | 6 | MEDIUM |
| R3 | 4 | LOW |
| R4 | 4 | LOW |
| R5 | 4 | LOW |
| R6 | 4 | LOW |
| R7 | 6 | MEDIUM |
| R8 | 4 | LOW |
| R9 | 4 | LOW |
| R10 | 4 | LOW |
| R11 | 4 | LOW |
| R12 | 4 | LOW |
| R13 | 4 | LOW |
| R14 | 4 | LOW |

In this scenario:
- **Total risk exposure**: ~62 (down 21% from pre-PoA 78)
- **HIGH risks**: 0 (R1 and R2 reduced from HIGH but not eliminated)
- **MEDIUM risks**: 3 (R1, R2, R7)
- **Contingency**: Rule 4 still triggered (all HIGH risks reduced to ≤9) → implementation may proceed, but R1 and R2 require active mitigation during implementation.

### Worst-Case Scenario (Pessimistic — Several Experiments Fail)

The pessimistic worst-case profile (see Section 3 for individual pessimistic projections):

| ID | Expected Score | Severity |
|----|---------------|----------|
| R1 | 18 | CRITICAL |
| R2 | 18 | CRITICAL |
| R3 | 12 | HIGH |
| R4 | 12 | HIGH |
| R5 | 16 | HIGH |
| R6 | 15 | HIGH |
| R7 | 12 | HIGH |
| R8 | 15 | HIGH |
| R9 | 12 | HIGH |
| R10 | 12 | HIGH |
| R11 | 12 | HIGH |
| R12 | 9 | MEDIUM |
| R13 | 12 | HIGH |
| R14 | 9 | MEDIUM |

In this scenario:
- **Total risk exposure**: ~184 (up 136% from pre-PoA 78)
- **CRITICAL risks**: 2 (R1, R2)
- **HIGH risks**: 9 (R3–R11, R13)
- **MEDIUM risks**: 3 (R12, R14)
- **Contingency**: Rules 1 (CRITICAL present), 2 (HIGH risks increased), and 3 (3+ HIGH risks) all triggered → implementation BLOCKED, architecture change required.

### Risk Profile Trajectory

The following diagram illustrates the three possible trajectories from the pre-PoA baseline:

```
Risk Exposure
(Total Score)
   200 │                                    ● Pessimistic (184)
       │
   150 │
       │
   100 │                                    
       │            ● Pre-PoA (78)          
    75 │            │                       
       │            │                        
    50 │            │                       
       │            │───● Neutral (62)      
    25 │            │   │                   
       │            │   │───● Optimistic (17)
     0 └────────────┴───┴──────────────────
                Pre-PoA    Post-PoA
```

The PoA phase outcome determines which trajectory the project follows. The risk reevaluation framework, documented in this file, provides the mechanism for making that determination objective, traceable, and actionable.

---

## Document Control

| Version | Date | Author | Change Description |
|---------|------|--------|--------------------|
| 1.0 | 2026-07-05 | Architecture Team | Initial release — risk reevaluation framework, experiment-to-risk mapping, contingency framework, templates, and expected profiles |

**Reviewers**: ALR Engineering Lead, Architecture Review Board  
**Approval**: Architecture Review Board  
**Next Review Date**: On completion of PoA experiments (Week 4, Day 5)

---

*This document is a risk reevaluation framework only. It does not authorise any code changes, implementation work, or architecture modifications. All engineering work must be planned, reviewed, and approved through the standard ALR development process. The templates in this document are to be completed after PoA experiments finish and reviewed by the Architecture Review Board before implementation begins.*
