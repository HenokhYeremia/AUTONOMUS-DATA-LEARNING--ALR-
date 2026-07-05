# PoA Results Template — Autonomous Learning Runtime (ALR)

> **Document Reference:** ALR-POA-TPL-001  
> **Status:** Approved  
> **Version:** 1.0  
> **Effective Date:** 2026-07-05  
> **Owner:** Architecture Review Board

---

## 1. Purpose

A Proof of Architecture (PoA) experiment is a time-boxed, focused technical spike whose sole objective is to validate or invalidate a specific architectural assumption before committing to full-scale implementation. In the context of the Autonomous Learning Runtime (ALR), PoA experiments are the gatekeeping mechanism that prevents architectural debt from accumulating during the early, high-uncertainty phases of the project. Without a rigorous, standardised template for recording results, the organization faces several acute risks that can undermine the entire architecture validation lifecycle.

### 1.1 Why Standardisation Is Necessary

**Consistent Evaluation Across Experiments.** The ALR spans ten distinct experiments (E1 through E10), each targeting a different architectural concern: inter-process communication, memory safety in concurrent collectors, real-time constraint satisfaction, data pipeline throughput, runtime hot-reloading, cross-platform behaviour, and so forth. If each experiment were documented in an ad hoc format, the Architecture Review Board would be unable to compare results across experiments, identify systemic patterns, or aggregate risk data into a coherent architectural health dashboard. A single template ensures that every experiment produces the same categories of evidence, making cross-cutting analysis not only possible but straightforward.

**Traceability to Architecture Decisions.** Every PoA experiment maps to one or more Technical Decision Records (TDRs). The template explicitly requires the experiment lead to state which architectural assumption is being tested and, at the conclusion, to record whether each TDR decision was validated, invalidated, or partially confirmed. This closed feedback loop — TDR → Experiment → Revised TDR — is the engine of evidence-based architecture evolution. Without it, TDRs become speculative documents disconnected from empirical reality.

**Risk Reassessment Discipline.** The ALR risk register identifies several high-severity risks (e.g., R1: IPC complexity, R2: memory model unsoundness, R3: real-time deadline misses). A PoA experiment should either confirm that the mitigation strategy is working or reveal that the risk score must be adjusted. The template dedicates a specific section to risk impact, forcing the experiment lead to reassess every risk that the experiment touches. This prevents risks from languishing at outdated scores and ensures that the risk register remains a living artefact.

**Reproducibility and Institutional Memory.** Engineering teams experience turnover. A PoA conducted in 2026 may need to be revisited in 2027 when a new dependency version ships or when the implementation context changes. The template captures environment details (OS, CPU, GPU, compiler versions, key library versions) with enough precision that a different engineer on a different machine can reproduce the experiment and confirm whether the results still hold. This reproducibility requirement also acts as a quality check: if an experiment cannot be reproduced, its conclusions are suspect.

**Objective Success/Failure Determination.** The template separates metrics into primary and secondary tiers and requires explicit PASS/FAIL thresholds. This removes ambiguity from the evaluation. An experiment does not "feel like a success" or "mostly work" — it either meets its primary metric targets or it does not. The conditional pass category is available for the nuanced reality of systems engineering, but even then the conditions are documented in a structured way rather than buried in prose.

### 1.2 Scope of This Template

This template is mandatory for ALR PoA experiments E1 through E10. It may also be used for any ad hoc architectural spikes that arise during the implementation phase. The template is designed for **results recording only** — it is not a replacement for the experiment plan, the implementation plan, or the TDR. Those documents are created and maintained separately. This document captures what actually happened when the plan was executed.

### 1.3 Relationship to Other ALR Documents

| Document | Relationship |
|----------|-------------|
| ALR Vision Document | Provides the strategic "why" that the experiment validates |
| ALR Philosophy Document | Supplies the design principles evaluated by the experiment |
| Architecture Specification | Defines the component boundaries exercised by the spike |
| Technical Decision Records | Each TDR referenced in the experiment's Architectural Assumption |
| Implementation Plan | The plan that will be adjusted based on PoA results |
| Risk Register | Updated with post-experiment risk scores |
| Module Specifications | May be refined based on lessons learned |

---

## 2. Template Structure

The following is the canonical template that **must** be copied and filled for every ALR PoA experiment. The template uses Markdown formatting and is designed to be stored alongside the experiment's code artifacts in the repository.

```markdown
# PoA Experiment Results: [Experiment Name]

## Metadata
- **Experiment ID**: E[N]
- **Date**: [YYYY-MM-DD]
- **Lead Engineer**: [Name]
- **Duration**: [planned vs actual days]
- **TDR Risk Score**: [score]
- **Architectural Assumption**: [statement]

## Experiment Design Summary
[Brief description of what was built/tested]

## Environment
- **OS**: [Windows 11 / macOS 14 / Ubuntu 22.04]
- **CPU**: [model, cores]
- **RAM**: [GB]
- **GPU**: [model or none]
- **Rust version**: [output of rustc --version]
- **Python version**: [output of python --version]
- **Node version**: [output of node --version]
- **Key dependency versions**: [crate/pkg versions]

## Measurements

### Primary Metrics
| Metric | Target | Measured | PASS/FAIL | Notes |
|--------|--------|----------|-----------|-------|
| [metric 1] | [target] | [value] | [P/F] | [notes] |
| [metric 2] | [target] | [value] | [P/F] | [notes] |
| ... | ... | ... | ... | ... |

### Secondary Metrics
| Metric | Target | Measured | PASS/FAIL | Notes |
|--------|--------|----------|-----------|-------|
| ... | ... | ... | ... | ... |

### Resource Consumption
| Resource | Baseline | With Experiment | Delta | Acceptable? |
|----------|----------|-----------------|-------|-------------|
| CPU % | | | | |
| Memory (MB) | | | | |
| Binary size (MB) | | | | |
| Build time (s) | | | | |

## Observations
[Qualitative observations during the experiment]

### Edge Cases Encountered
[Any unexpected behaviour at boundaries]

### Failure Modes Observed
[How the system behaved under failure conditions]

## Success Criteria Assessment

| Criterion | Threshold | Result | PASS/FAIL |
|-----------|-----------|--------|-----------|
| [criterion 1] | [threshold] | [result] | [P/F] |
| [criterion 2] | [threshold] | [result] | [P/F] |
| ... | ... | ... | ... |

**Overall Success**: PASS / FAIL / CONDITIONAL

## Architectural Decision Validation

| Decision | Validated? | Evidence |
|----------|------------|----------|
| [TDR decision 1] | YES/NO/PARTIAL | [specific evidence] |
| [TDR decision 2] | YES/NO/PARTIAL | [specific evidence] |
| ... | ... | ... |

## Risks Impacted

| Risk ID | Risk Name | Pre-PoA Score | Post-PoA Score | Change |
|---------|-----------|---------------|----------------|--------|
| R1 | IPC complexity | 9 | [new] | [reduced/increased/unchanged] |
| ... | ... | ... | ... | ... |

## Code Artifacts
- **Repository**: [link/branch]
- **Key files**: [list of spike files, < 500 lines total]
- **Build instructions**: [how to reproduce]

## Lessons Learned
[What we learned that affects implementation]

## Recommendations for Implementation
[What should change in the implementation plan based on results]

## Review Sign-off
- **Experiment Lead**: [signature]
- **Architecture Reviewer**: [signature]
- **Date**: [YYYY-MM-DD]
```

### 2.1 Field Descriptions

**Metadata.** Each experiment is assigned a unique identifier (E1 through E10) that is stable across the entire ALR project lifecycle. The TDR Risk Score is copied from the associated TDR at the time the experiment begins — this allows the experiment to measure whether the risk score should change. The Architectural Assumption is a single, testable statement (e.g., "Unix domain sockets provide lower latency than TCP localhost for inter-process model updates under 10 MB payloads").

**Measurements.** Measurements are divided into three sub-sections. Primary metrics are those that directly test the architectural assumption; every primary metric must meet its target for the experiment to pass. Secondary metrics are informative but not gatekeeping — they may reveal performance characteristics that should be monitored during implementation. Resource consumption is measured against a well-defined baseline (typically the same system running only the OS and idle services) to isolate the experiment's overhead.

**Observations.** This section captures qualitative data that structured metrics cannot convey. Edge cases and failure modes are given their own sub-sections because they are the primary source of implementation risk — an experiment that passes all metrics but reveals a catastrophic failure mode under rare conditions is not a clean pass.

**Success Criteria Assessment.** While primary metrics test the architectural assumption, success criteria test the experiment's own success conditions. These are typically derived from the experiment plan and may include criteria such as "spike compiles without warnings" or "all integration tests pass." This section prevents an experiment from being declared successful if the spike itself is incomplete or unreliable.

**Architectural Decision Validation.** This is the most critical section for the Architecture Review Board. Each TDR that the experiment touches is listed with a validated/not-validated/partially-validated judgement and specific evidence. "PARTIAL" means the decision was confirmed for a subset of conditions; those conditions must be documented in the evidence column.

**Risks Impacted.** Every PoA experiment affects at least one risk in the ALR risk register. The experiment lead must evaluate whether the risk score has changed as a result of the experiment. A score that increases indicates that the experiment revealed greater complexity or uncertainty than anticipated.

**Code Artifacts.** PoA experiments produce spike-quality code that is intentionally kept small. The total size of all spike files should be under 500 lines — if the spike grows beyond this, it is no longer a spike but an implementation effort and should be replanned.

**Recommendations for Implementation.** This section bridges the PoA results to the implementation plan. Recommendations can range from "proceed as planned" to "redesign the IPC layer before implementing" to "abandon this approach entirely."

---

## 3. Filled Example

The following is a completed example for a hypothetical PoA experiment. This example demonstrates correct usage of the template and illustrates the level of detail expected.

```markdown
# PoA Experiment Results: Inter-Process Communication Latency

## Metadata
- **Experiment ID**: E1
- **Date**: 2026-06-15
- **Lead Engineer**: Alice Chen
- **Duration**: 5 planned / 6 actual days
- **TDR Risk Score**: 9 (IPC complexity)
- **Architectural Assumption**: Unix domain sockets provide lower
  latency and higher throughput than TCP localhost for inter-process
  model updates with payloads between 1 KB and 10 MB.

## Experiment Design Summary
Two Rust binaries were built: a publisher that sends incrementally
larger payloads (1 KB, 10 KB, 100 KB, 1 MB, 10 MB) and a subscriber
that receives and acknowledges. Both TCP localhost (127.0.0.1:port)
and Unix domain sockets (/tmp/alr_ipc.sock) were tested. Each payload
size was sent 1000 times; latency was measured as round-trip time
from publisher send to publisher receipt of acknowledgment. Throughput
was measured as total bytes delivered per second over a 60-second
steady-state window at the largest payload size that fit within the
ALR's 50 ms latency budget.

## Environment
- **OS**: Ubuntu 22.04 LTS
- **CPU**: AMD Ryzen 9 7950X, 16 cores / 32 threads
- **RAM**: 64 GB DDR5-5600
- **GPU**: NVIDIA RTX 4090 (not used in this experiment)
- **Rust version**: rustc 1.79.0 (2026-05-02)
- **Python version**: Python 3.11.9
- **Node version**: v22.3.0
- **Key dependency versions**: tokio 1.39, serde 1.0, bincode 2.0

## Measurements

### Primary Metrics
| Metric | Target | Measured | PASS/FAIL | Notes |
|--------|--------|----------|-----------|-------|
| P50 latency (1 KB payload) | < 0.5 ms | UDS: 0.12 ms, TCP: 0.31 ms | PASS | UDS 2.6× faster |
| P50 latency (1 MB payload) | < 10 ms | UDS: 2.1 ms, TCP: 4.8 ms | PASS | UDS 2.3× faster |
| P99 latency (10 MB payload) | < 50 ms | UDS: 18 ms, TCP: 42 ms | PASS | Both within budget |
| Throughput (1 MB payload) | > 500 MB/s | UDS: 780 MB/s, TCP: 410 MB/s | PASS | UDS exceeds target |
| Zero-copy support | supported | UDS: yes, TCP: no | PASS | via sendmsg/recvmsg |

### Secondary Metrics
| Metric | Target | Measured | PASS/FAIL | Notes |
|--------|--------|----------|-----------|-------|
| Connection setup time | < 1 ms | UDS: 0.4 ms, TCP: 2.1 ms | PASS | UDS faster |
| Payload overhead (bytes) | < 128 | UDS: 32, TCP: 66 | PASS | UDS more efficient |
| Jitter (stddev, 1 KB) | < 0.2 ms | UDS: 0.04 ms, TCP: 0.11 ms | PASS | UDS more stable |

### Resource Consumption
| Resource | Baseline | With Experiment | Delta | Acceptable? |
|----------|----------|-----------------|-------|-------------|
| CPU % | 2% | 8% (UDS), 11% (TCP) | +6% / +9% | YES |
| Memory (MB) | 1200 | 1245 (UDS), 1260 (TCP) | +45 / +60 | YES |
| Binary size (MB) | N/A | 2.3 each | N/A | YES |
| Build time (s) | N/A | 12.4 | N/A | N/A |

## Observations
The Unix domain socket implementation was simpler than expected:
approximately 60 lines of Rust code using tokio::net::UnixStream
versus 85 lines for the TCP equivalent. The main complexity
difference was in error handling — UDS path management requires
attention to socket file cleanup on crash, while TCP handles this
transparently via the kernel.

### Edge Cases Encountered
1. **Socket path length**: Linux has a 108-byte limit on Unix socket
   path length. The ALR's default socket path under /tmp is well
   within this limit, but custom configurations that place sockets
   in deeply nested directories could hit this boundary.
2. **Payload sizes at boundary**: At exactly 10 MB (the experiment's
   upper bound), TCP latency jitter increased significantly due to
   kernel buffer fragmentation. UDS remained stable.

### Failure Modes Observed
1. **Publisher crash without cleanup**: When the publisher panics
   before removing the socket file, the subscriber on the next run
   fails with "Address already in use." A startup-time cleanup of
   stale socket files mitigated this but introduces a TOCTOU race.
2. **Large payload OOM**: The subscriber uses a fixed 64 MB receive
   buffer. A payload exceeding 64 MB causes an allocation failure.
   The ALR's maximum model-update size is 10 MB, so this is not a
   current concern but should be documented.

## Success Criteria Assessment

| Criterion | Threshold | Result | PASS/FAIL |
|-----------|-----------|--------|-----------|
| Spike compiles without warnings | 0 warnings | 0 warnings (both impls) | PASS |
| All payload sizes deliverable | 100% of 1000 trials | 100% | PASS |
| Integration test passes | test_alr_ipc | passed | PASS |
| Code review passable | reviewer finds no safety violations | accepted | PASS |

**Overall Success**: PASS

## Architectural Decision Validation

| Decision | Validated? | Evidence |
|----------|------------|----------|
| TDR-003: Use Unix domain sockets for IPC | YES | 2.3-2.6× lower latency, higher throughput, zero-copy support |
| TDR-007: One-shot channel with backpressure | PARTIAL | Backpressure works via Unix socket buffer limits, but flow control requires application-level ACK protocol |
| TDR-012: Maximum payload 10 MB | YES | Latency at 10 MB well within 50 ms budget |

## Risks Impacted

| Risk ID | Risk Name | Pre-PoA Score | Post-PoA Score | Change |
|---------|-----------|---------------|----------------|--------|
| R1 | IPC complexity | 9 | 6 | reduced |
| R3 | Real-time deadline misses | 7 | 5 | reduced |
| R7 | Socket file management | 4 | 5 | increased |

## Code Artifacts
- **Repository**: https://github.com/alr-project/alr-poas (branch: poa-e1-ipc)
- **Key files**:
  - `src/publisher.rs` (142 lines)
  - `src/subscriber.rs` (158 lines)
  - `src/bench.rs` (95 lines)
  - Total: 395 lines (< 500)
- **Build instructions**:
  ```
  git clone -b poa-e1-ipc https://github.com/alr-project/alr-poas.git
  cd alr-poas/poa-e1-ipc
  cargo build --release
  cargo run --bin bench -- --transport unix --payload-size 1048576
  ```

## Lessons Learned
1. UDS is decisively better for the ALR's IPC needs. The latency
   and throughput advantages are significant and the implementation
   complexity is lower.
2. Socket file lifecycle management needs a robust strategy (PID
   file + signal handler + startup cleanup).
3. The 10 MB payload limit is conservative; experiments at 20-30 MB
   showed UDS still within budget, suggesting headroom for future
   growth.
4. TCP localhost should be retained as a fallback transport for
   scenarios where UDS is unavailable (WSL1, some container runtimes).

## Recommendations for Implementation
1. Use Unix domain sockets as the primary IPC transport.
2. Add a UDS path configuration option with a sensible default under
   `/var/run/alr/` or `$XDG_RUNTIME_DIR/alr/`.
3. Implement a socket lifecycle manager that handles stale socket
   cleanup at startup and graceful removal on shutdown.
4. Implement TCP localhost as a compile-time fallback feature.
5. Update TDR-003 to specify UDS as the default transport.
6. Increase risk R7 (socket file management) from 4 to 5 and assign
   a mitigation task for the implementation phase.
7. Keep the experiment branch open for reference; merge the spike
   code into the implementation branch only if the architecture
   review approves.

## Review Sign-off
- **Experiment Lead**: Alice Chen (signed)
- **Architecture Reviewer**: Dr. James Okafor (signed)
- **Date**: 2026-06-22
```

---

## 4. Analysis Guidelines

The following guidelines standardise how PoA experiment results are interpreted by the Architecture Review Board and by downstream teams that depend on those results.

### 4.1 Pass / Fail / Conditional Determination

The overall success of an experiment is determined algorithmically based on the primary metrics and the success criteria:

**PASS** — All primary metrics meet or exceed their targets AND all success criteria are met. The architectural assumption is considered validated. Implementation may proceed according to the current plan, though the experiment's lessons learned and recommendations should be addressed as part of the implementation backlog.

**FAIL** — One or more primary metrics do not meet their targets. The architectural assumption is invalidated. The Architecture Review Board must convene to determine the next steps, which may include:
- Redesigning the approach (spawns a new PoA)
- Selecting an alternative technology (documented in a new TDR)
- Escalating to the overall ALR architecture for scope or timeline adjustment

**CONDITIONAL** — All primary metrics pass but under specific conditions that must be documented, OR all primary metrics pass but qualitative observations or edge cases reveal risks that need mitigation before full implementation. A conditional result must include an explicit list of conditions that must be satisfied. Example: "PASS CONDITIONAL on implementing a socket lifecycle manager before production deployment."

### 4.2 Secondary Metrics Interpretation

Secondary metrics do not gate the experiment's pass/fail status, but they carry important information for the implementation phase:

- A secondary metric that fails while all primary metrics pass suggests that the approach is sound but has non-critical weaknesses that should be addressed during implementation.
- Multiple secondary metric failures may indicate that the primary metrics are not measuring the right things, triggering a review of the experiment design.

### 4.3 Resource Consumption Guidelines

Resource consumption is evaluated against the ALR's resource budget defined in the Architecture Specification. The baseline is always measured on the same physical or virtual machine under identical load conditions. The Delta column is the key number: any increase that pushes total resource usage (baseline + delta) beyond the ALR's allocated budget is a FAIL for that resource line, regardless of primary metric results. Resource consumption failures should be escalated to the Architecture Review Board for budget renegotiation or optimisation mandates.

### 4.4 Edge Case and Failure Mode Severity

Not all edge cases are equal. The experiment lead should classify each edge case or failure mode according to the following severity scale when documenting observations:

| Severity | Definition | Action Required |
|----------|------------|-----------------|
| **CRITICAL** | Can cause data loss, crash, or security vulnerability | Must be resolved before implementation |
| **HIGH** | Can cause incorrect behaviour under specific conditions | Must have a mitigation plan before implementation |
| **MEDIUM** | Can cause degraded performance or user experience | Should be addressed during implementation |
| **LOW** | Cosmetics, edge-of-envelope conditions, theoretical | Logged as known issue; address if time permits |

### 4.5 Risk Score Reassessment Rules

When updating risk scores in the "Risks Impacted" section, the following rules apply:

1. A risk score can decrease by at most 3 points per experiment. This prevents a single experiment from claiming to fully retire a risk that may have residual uncertainty.
2. A risk score must increase if the experiment reveals a new failure mode that affects the risk's scope, even if the primary metrics pass.
3. If a new risk is identified during the experiment (not previously in the register), it should be assigned a new Risk ID (R11 onward) and added to both this section and the main risk register.

### 4.6 Common Pitfalls in Interpretation

**Confirmation Bias.** The experiment lead may unconsciously design metrics that are likely to pass. The Architecture Review Board should scrutinise whether primary metrics are genuinely diagnostic of the architectural assumption or merely convenient measurements. If doubt exists, a secondary independent run should be commissioned.

**Baseline Drift.** The environment section captures the exact state of the machine during the experiment. If the baseline machine configuration changes (kernel update, driver change, background workload), results may not be reproducible. The experiment lead should verify that the baseline measurement is stable across at least three independent runs.

**Statistical Significance.** Single-shot measurements are not acceptable. Every metric in the Primary and Secondary tables should represent either an aggregate (mean, median, percentile) over multiple trials or a steady-state measurement over a defined time window. The number of trials or the measurement window duration should be noted in the Notes column.

**Threshold Anchoring.** Setting a target that is trivially achievable invalidates the experiment. Targets should be derived from the ALR's non-functional requirements, not from an initial guess at what is achievable. If no requirement exists for a given metric, the experiment should not include that metric in the Primary section — it belongs in Secondary as an exploratory measurement.

---

## 5. Architecture Traceability

The POA_RESULTS_TEMPLATE does not exist in isolation. It is a node in a traceability chain that connects the highest-level strategic vision of the ALR down to the concrete validation evidence produced by each experiment. This section explains how the template traces across the seven layers of the ALR architecture framework.

### 5.1 Traceability Chain

```
ALR VISION
    │
    ▼
ALR PHILOSOPHY ──────────────────┐
    │                             │
    ▼                             │
ALR ARCHITECTURE SPECIFICATION    │
    │                             │
    ▼                             │
ALR RUNTIME SPECIFICATION         │
    │                             │
    ▼                             │
MODULE SPECIFICATIONS             │
    │                             │
    ▼                             │
TECHNOLOGY DECISIONS (TDRs) ──────┤
    │                             │
    ▼                             ▼
PoA EXPERIMENT RESULTS ──────> ARCHITECTURE REVIEW BOARD
    │
    ▼
IMPLEMENTATION PLAN UPDATES
```

### 5.2 Layer-by-Layer Mapping

**Vision Layer.** The ALR Vision Document defines the "why" — the strategic goals that the runtime must achieve. Every PoA experiment's Architectural Assumption must trace to at least one vision goal. For example, the Vision's goal "Enable real-time autonomous decision-making at the edge" drives the experiment that validates real-time IPC latency. The POA_RESULTS_TEMPLATE captures this linkage in the Metadata section (TDR Risk Score) and in the Architectural Decision Validation section, where each TDR references the vision-level rationale that produced it.

**Philosophy Layer.** The ALR Philosophy Document defines the design principles (e.g., "Safety first: memory safety is non-negotiable," "Minimal runtime overhead," "Fail-fast with clear diagnostics"). A PoA experiment's success criteria should reflect philosophical constraints. For instance, if the philosophy mandates that all IPC must be memory-safe, the experiment must include a criterion that verifies no unsafe code is used in the spike, or that any unsafe blocks are justified and bounded. The template's Success Criteria Assessment section makes this explicit.

**Architecture Specification Layer.** The Architecture Specification defines the component boundaries, data flows, and interaction patterns. A PoA experiment exercises specific components and their interfaces. The Experiment Design Summary describes which components are involved, and the Architectural Decision Validation section confirms or challenges the architecture's assumptions about those components. If the experiment reveals that two components need a different interface than the Architecture Specification describes, the template captures that finding in the Recommendations for Implementation section.

**Runtime Specification Layer.** The Runtime Specification defines the runtime behaviour: startup sequence, lifecycle management, error propagation, resource limits, concurrency model. The Measurements section (especially Resource Consumption) validates runtime-level requirements. The Failure Modes Observed sub-section is particularly valuable here because runtime specifications often omit error scenarios that only become apparent during hands-on experimentation.

**Module Specifications Layer.** Each ALR module (IPC module, collector module, scheduler module, etc.) has a specification that defines its API, performance characteristics, and resource usage. When a PoA experiment targets a specific module, its results become evidence for or against the module specification. The Code Artifacts section points to the spike code that exercised the module, providing concrete evidence that the specification is achievable (or needs revision).

**Technology Decision Layer.** This is the tightest coupling. Each TDR records a decision about a specific technology choice (protocol, library, algorithm, data structure). The POA_RESULTS_TEMPLATE's Architectural Decision Validation section directly mirrors TDR content. Every row in that table should reference a TDR ID, and the validation result (YES/NO/PARTIAL) either confirms the TDR's reasoning or sends it back for revision. The template ensures that technology decisions are empirically grounded rather than theoretically justified.

**Validation Layer.** The ALR follows a "validate early, validate often" approach. PoA experiments are the primary validation mechanism for architectural decisions before implementation begins. The template's Overall Success determination feeds directly into the Architecture Review Board's decision-making process. A PASS result clears the corresponding implementation phase to proceed; a FAIL result triggers a re-evaluation cycle; a CONDITIONAL result produces a set of binding conditions that the implementation team must satisfy.

### 5.3 Bidirectional Traceability

The template supports traceability in both directions:

**Forward traceability (Vision → Validation).** Given a vision goal, one can navigate down through philosophy, architecture, runtime, modules, and TDRs to find the PoA experiment(s) that validate the enabling decisions. The Metadata and Architectural Decision Validation sections make this forward path explicit.

**Backward traceability (Validation → Vision).** Given a PoA experiment result, one can navigate up to determine which vision goals are affected. The TDR Risk Score references the TDR, which references the Architecture Specification, which references the Philosophy, which references the Vision. This backward path is essential when a PoA experiment fails — the Architecture Review Board must assess which vision goals are at risk and whether the project's strategic direction needs adjustment.

### 5.4 Maintaining Traceability Over Time

As the ALR project evolves, PoA experiment results may become stale (new OS versions, new library releases, changed requirements). The POA_RESULTS_TEMPLATE supports re-validation by including the environment section in enough detail that a future engineer can reproduce the exact conditions. When a re-validation is performed, the new result document should reference the original experiment ID with a suffix (e.g., E1-R1 for the first re-validation of experiment E1). The original result is never modified — it becomes a historical record, and the new result supersedes it.

### 5.5 Template Governance

This template is governed by the Architecture Review Board. Any proposed changes to the template structure must be submitted as a pull request to the ALR documentation repository and approved by at least two Architecture Review Board members. Changes are versioned (the version number is in the document header) and a changelog is maintained at the end of this document.

---

## Appendix A: Quick Reference Checklist

Use this checklist when filling out the template to ensure completeness:

- [ ] Experiment ID follows E[N] naming convention
- [ ] Date is in YYYY-MM-DD format
- [ ] Architectural Assumption is a single, testable statement
- [ ] Environment section has all fields populated (write "N/A" if not applicable)
- [ ] Primary metrics have targets derived from ALR requirements
- [ ] Each primary metric has a PASS/FAIL determination
- [ ] Resource consumption baseline is measured (not estimated)
- [ ] Edge cases sub-section is present (write "None encountered" if applicable)
- [ ] Failure modes sub-section is present (write "None observed" if applicable)
- [ ] Success criteria are mapped to the experiment plan
- [ ] Overall Success is explicitly stated (PASS/FAIL/CONDITIONAL)
- [ ] Every relevant TDR is listed in Architectural Decision Validation
- [ ] Risk scores are updated for all impacted risks
- [ ] Code artifacts repository and branch are specified
- [ ] Total spike code is under 500 lines
- [ ] Build instructions are complete and tested
- [ ] Lessons learned section contains at least three items
- [ ] Recommendations are actionable and assigned
- [ ] Review sign-off is obtained from both Lead and Reviewer

---

## Appendix B: Change History

| Version | Date | Author | Change Description |
|---------|------|--------|-------------------|
| 1.0 | 2026-07-05 | Architecture Review Board | Initial approved version |

---

*End of POA_RESULTS_TEMPLATE.md*
