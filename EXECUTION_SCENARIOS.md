# EXECUTION SCENARIOS
## End-to-End Behavioral Scenarios — Autonomous Learning Runtime Blueprint v1.0

---

### 1. Purpose

This document describes complete end-to-end execution scenarios that demonstrate how the ALR system behaves in practice. Each scenario traces a user's journey from goal to outcome, showing how all 31 subsystems collaborate.

### 2. Scope

These scenarios are conceptual — they describe system behavior without implementation details. Each scenario references the relevant architectural documents for deeper specification.

---

### 3. Scenario 1: Small CSV — Classification

**Context:** A student with a 4GB RAM laptop wants to classify iris flowers using the classic Iris dataset (~150 rows, 4 features).

**User:** Student (beginner)
**Hardware:** 4GB RAM, no GPU, SSD storage
**Dataset:** iris.csv (local file)
**Goal:** "Classify species based on sepal and petal measurements"

#### 3.1 Flow

| Step | What Happens | Subsystems Involved |
|------|--------------|---------------------|
| 1 | User opens ALR → Welcome view → selects "Classify data" template | Workspace Manager, Goal Interface |
| 2 | User specifies path to iris.csv, selects target column "species" | Goal Interface |
| 3 | Goal Interface validates and writes goal to State Repository; event `GoalDefined` published | Goal Interface |
| 4 | Dataset Discovery reads iris.csv metadata: 150 rows, 5 columns, 4.5KB | Dataset Discovery |
| 5 | Capability Model confirms: dataset easily fits in memory (4.5KB vs 4GB RAM) | Capability Model |
| 6 | Profiler analyzes dataset: 4 numeric features, 1 categorical target (3 classes), no missing values, features on different scales | Profiler |
| 7 | Profile written; event `ProfileCompleted` published | Profiler |
| 8 | Rule Engine evaluates: classification task, small dataset, balanced classes, numeric features, no missing data | Rule Engine |
| 9 | Activated rules include: "small dataset → Logistic Regression or Decision Tree," "balanced classes → Accuracy metric," "different scales → normalization recommended" | Rule Engine |
| 10 | Scorer computes scores: Decision Tree scores high on Interpretability (0.9) and Educational Value (0.85); Random Forest scores high on Performance (0.85) but lower on Interpretability (0.6) | Scorer |
| 11 | Ranker produces tiers: Recommended → Decision Tree, Alternative → Logistic Regression, Available → Random Forest, k-NN, SVM | Ranker |
| 12 | Knowledge Exp. Gen. generates explanations: "I recommend Decision Tree because your dataset is small and balanced. Decision Trees are easy to understand and will help you learn how features influence classification." | Knowledge Exp. Gen. |
| 13 | Event `StrategyRecommendationsReady` published | Knowledge Engine |
| 14 | User views recommendations, reads explanation, selects Decision Tree | Knowledge Exp. Renderer, User |
| 15 | Pipeline Planner decomposes: Step 1: StandardScaler (normalize features), Step 2: train_test_split (80/20), Step 3: train DecisionTreeClassifier, Step 4: evaluate (accuracy + confusion matrix) | Pipeline Planner |
| 16 | Scheduler dispatches Step 1: StandardScaler | Scheduler |
| 17 | Execution Engine runs StandardScaler: computes mean/std, transforms features | Execution Engine |
| 18 | Visualization Manager creates: histogram (feature distributions before/after scaling), correlation matrix | Visualization Manager |
| 19 | Runtime Exp. Gen. explains: "Features have been normalized. Notice how the scales are now comparable — this prevents features with larger values from dominating the model." | Runtime Exp. Gen. |
| 20 | Checkpoint created at step boundary | Checkpoint System |
| 21 | Step 2: train_test_split executed | Execution Engine |
| 22 | Step 3: Decision Tree training — tree visualized progressively as it's built | Execution Engine, Visualization Manager |
| 23 | Step 4: Evaluation — confusion matrix fills progressively, accuracy displayed | Execution Engine, Visualization Manager |
| 24 | Pipeline complete; event `PipelineCompleted` published | Execution Engine |
| 25 | Educational Exp. Integrator compiles session narrative | Educational Exp. Integrator |
| 26 | Report Generator creates session report | Report Generator |
| 27 | User views Reflection view: confusion matrix, feature importance chart, full explanation chain | All User Layer subsystems |
| 28 | User exports report, closes ALR | Report Generator, Workspace Manager |

**Duration:** ~2 minutes (mostly user reading time; actual computation < 2 seconds)
**Checkpoints created:** 4 (one per step boundary)
**Learning artifacts:** Session report, feature importance chart, decision tree visualization

---

### 4. Scenario 2: Huge Dataset — Adaptive Degradation

**Context:** A self-learner wants to analyze a dataset with 2 million rows and 50 features on a laptop with 4GB RAM.

**User:** Self-learner (intermediate)
**Hardware:** 4GB RAM, integrated GPU, HDD storage
**Dataset:** 2M rows × 50 columns, CSV (800MB)
**Goal:** "Predict customer churn" (binary classification)

#### 4.1 Flow

| Step | What Happens | Key Difference from Scenario 1 |
|------|--------------|-------------------------------|
| 1-3 | Goal definition (same flow) | — |
| 4 | Dataset Discovery reports: 2M rows, 800MB — exceeds memory budget | Dataset Discovery flags large dataset |
| 5 | Capability Model warns: dataset too large for full in-memory processing (800MB > 4GB budget with overhead) | Capability Model triggers warning |
| 6 | Profiler offers sampling: "This dataset is large. I'll analyze a representative sample first." | Sampling is proposed |
| 7 | User accepts sampling → Profiler analyzes 10% stratified sample (200K rows) | Sampling active |
| 8-12 | Knowledge Engine reasoning (same flow) but with sample-based profile | Recommendations account for large data |
| 13 | Strategy includes: "Mini-batch gradient descent recommended for large dataset" | Algorithm selection favors scalable methods |
| 14-15 | Strategy selection, pipeline planning (same flow) | — |
| 16 | Execution begins — first step: data loading | Execution Engine |
| 17 | **Memory pressure detected:** Loading 800MB → RAM usage crosses 70% threshold | Memory Monitor → Resource Observer |
| 18 | Event `ResourcePressure {memory, medium}` published | Resource Observer |
| 19 | Execution Engine initiates **Degradation Level 1**: Reduce precision (float64 → float32) | Execution Engine |
| 20 | Runtime Exp. Gen. explains: "Loading the full dataset requires significant memory. I'm reducing precision from 64-bit to 32-bit floats. This halves memory usage with minimal impact on accuracy." | Runtime Exp. Gen. |
| 21 | **Memory pressure continues:** RAM at 85% | Memory Monitor |
| 22 | Degradation Level 2: Reduce batch size (1024 → 256) | Execution Engine |
| 23 | Explanation: "Memory is still constrained. I'm reducing the batch size, which will increase training time but keep memory usage within safe limits." | Runtime Exp. Gen. |
| 24 | Training continues with adapted parameters — living charts show loss curve with annotations at degradation points | Visualization Manager |
| 25 | Training completes successfully within memory budget | Execution Engine |
| 26-28 | Reflection, report, export (same flow) | — |

**Key learning outcome:** The user sees firsthand how memory constraints affect algorithm choices, and the runtime explains each degradation step.

---

### 5. Scenario 3: Interrupted Execution and Resume

**Context:** A student is running a Random Forest training on a moderate dataset. They need to close their laptop and continue later.

| Step | What Happens |
|------|--------------|
| 1-15 | Normal flow up to execution |
| 16 | Execution Engine begins Random Forest training (100 trees) |
| 17 | After 37 trees, user clicks "Pause" |
| 18 | Execution Engine completes current tree, enters PAUSED state |
| 19 | Checkpoint System creates checkpoint: includes partial forest (37 trees), RNG state, feature importance accumulated so far |
| 20 | User closes ALR |
| 21 | **Next day:** User opens ALR → Workspace Manager detects existing workspace with checkpoint |
| 22 | Welcome view shows "Resume: Iris Classification (Random Forest) — 37% complete" |
| 23 | User clicks "Resume" → Checkpoint System loads state |
| 24 | Execution Engine restores: 37 trees, RNG state, feature importance |
| 25 | Visualization Manager restores: partial feature importance chart, loss curve up to 37 trees |
| 26 | Execution resumes from tree 38 of 100 |
| 27 | Training completes — reflection view shows full results |

**Key property:** Resume is exact — the user can continue from the exact point of interruption, including random state, so results are reproducible.

---

### 6. Scenario 4: Low Memory — Graceful Handling

**Context:** A user with a 4GB RAM laptop tries to run a pipeline on a dataset that pushes memory limits.

| Step | What Happens |
|------|--------------|
| 1-5 | Normal goal definition and profiling |
| 6 | Capability Model estimates: strategy requires ~3.2GB, available after OS overhead is ~2.5GB |
| 7 | Knowledge Engine flags: "Strategy may exceed available memory" with explanation |
| 8 | User is offered: "Continue with risk of degradation, or switch to lightweight strategy" |
| 9 | User selects lightweight strategy: Logistic Regression instead of Random Forest, with batch processing |
| 10 | Execution proceeds with smaller memory footprint |
| 11 | If memory pressure still occurs, degradation path activates (Scenario 2, steps 17-24) |
| 12 | User completes analysis with adapted strategy |

**Educational value:** The user learns about memory requirements of different algorithms and the trade-offs involved.

---

### 7. Scenario 5: Full Offline Operation

**Context:** A student in a remote area with no internet uses ALR.

| Aspect | Behavior |
|--------|----------|
| **Startup** | Normal — no network check required |
| **Knowledge Engine** | Normal — Knowledge Base is bundled |
| **Dataset Discovery** | Normal — local files only |
| **Explanations** | Normal — template-based; LLM plugin absent; no degradation |
| **Knowledge Packs** | Only pre-loaded packs available; no download |
| **Visualizations** | Normal |
| **Export** | Normal — local file export |
| **Telemetry** | Not collected (opt-in only; offline = no collection) |
| **User experience** | Identical to online — user cannot tell the difference |

**Key property:** Offline experience is not a degraded mode; it is the primary experience.

---

### 8. Scenario 6: Optional LLM Enhancement

**Context:** A user has configured an LLM plugin (local Ollama instance) and wants enhanced explanations.

| Step | What Happens |
|------|--------------|
| 1-11 | Normal flow through Knowledge Engine reasoning |
| 12 | Knowledge Exp. Gen. generates template explanation: "I recommend Decision Tree because your dataset has 150 rows and 4 features, which is suitable for tree-based methods." |
| 13 | LLM Plugin receives template + context: "Rewrite the following explanation to be more conversational and add a real-world example..." |
| 14 | LLM returns: "For your Iris dataset, a Decision Tree is a great choice! With only 150 flowers and 4 measurements, a tree can clearly show you how petal length and width separate the species. Think of it like a game of 20 questions — each split asks 'is petal length > 2.45?' until it reaches a decision." |
| 15 | Polished explanation is presented to user with indicator: "✨ LLM-enhanced explanation" |
| 16 | If LLM is unavailable: template explanation is used directly (no delay, no error) |

**Key rule:** The LLM NEVER changes the recommendation — only the wording.

---

### 9. Scenario 7: Recovery from Failure

**Context:** During training, a numerical instability causes a NaN value.

| Step | What Happens |
|------|--------------|
| 1-20 | Normal execution flow |
| 21 | During gradient computation: NaN detected |
| 22 | Execution Engine detects numerical error → freezes state |
| 23 | Event `FailureDetected {type: numerical_error, severity: recoverable}` published |
| 24 | Recovery Manager assesses: recoverable — restore last checkpoint, add gradient clipping |
| 25 | Recovery Manager: restores checkpoint from step boundary, adjusts optimizer to include gradient clipping (safe range) |
| 26 | Execution Engine retries the step with gradient clipping |
| 27 | Step succeeds: `RecoveryCompleted` published |
| 28 | Runtime Exp. Gen. explains: "A numerical instability was detected and automatically resolved by adding gradient clipping. This prevents extreme values from destabilizing the learning process." |
| 29 | Execution continues normally |

---

### 10. Scenario 8: Mid-Execution Strategy Change

**Context:** A user watches their model training and decides they want to try a different approach.

| Step | What Happens |
|------|--------------|
| 1-16 | Normal execution (Logistic Regression training) |
| 17 | User sees loss curve plateauing → clicks "Change Strategy" |
| 18 | Execution Engine pauses at next checkpoint |
| 19 | Knowledge Engine re-evaluates: observes current results (loss plateau, accuracy 72%) |
| 20 | KE recommends: "Based on current results, you might try Random Forest for better accuracy, or add polynomial features to capture non-linearity" |
| 21 | User selects Random Forest |
| 22 | Pipeline Planner creates new pipeline starting from current preprocessed data (reuses completed steps) |
| 23 | Execution Engine resumes with Random Forest training |
| 24 | Reflection view shows comparison: Logistic Regression (72%) vs Random Forest (89%) |

**Educational value:** User learns that different algorithms perform differently on the same data, and sees a direct comparison.

---

### 11. Scenario Patterns Summary

| Pattern | Scenario | Key Architectural Feature |
|---------|----------|--------------------------|
| **Happy path** | 1 | All subsystems collaborate in sequence |
| **Adaptation** | 2 | Degradation path, Resource Observer, Runtime Exp. Gen. |
| **Resume** | 3 | Checkpoint System, state restoration |
| **Constraint** | 4 | Capability Model pre-execution warnings |
| **Offline** | 5 | Knowledge Base bundled, no external dependencies |
| **Enhancement** | 6 | Optional LLM plugin, template fallback |
| **Recovery** | 7 | Recovery Manager, checkpoint restore |
| **Exploration** | 8 | Mid-execution strategy change, Knowledge Engine re-evaluation |

### 12. Relationship with SAS Documents

| Document | Relationship |
|----------|-------------|
| SYSTEM_FLOW.md | These scenarios trace the flow paths defined in SYSTEM_FLOW.md |
| SUBSYSTEM_INTERACTION.md | Each step references specific subsystem interactions |
| STATE_FLOW.md | State transitions are visible in each scenario |
| EVENT_MODEL.md | Events drive phase transitions in each scenario |
| QUALITY_SCENARIOS.md | These scenarios test quality attributes operationally |
