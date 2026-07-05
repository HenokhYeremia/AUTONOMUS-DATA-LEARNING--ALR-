# TERMINOLOGY
## Autonomous Learning Runtime for Data Science & Artificial Intelligence

---

### 1. Purpose

This document defines the precise meaning of terms used throughout the ALR architectural specification. Consistent terminology is essential for clear communication across all subsystems, documents, and teams. These definitions take precedence over common usage wherever ambiguity may arise.

### 2. Scope

This glossary covers architectural, runtime, knowledge, and user experience terms. Implementation-specific terms (library names, framework concepts) are excluded.

---

### 3. Core Terms

#### Autonomous Runtime
A subsystem that follows the Observe-Evaluate-Decide-Execute-Observe lifecycle independently. Autonomous runtimes within ALR manage specific concerns (memory, execution, scheduling, recovery) without external orchestration.

#### Capability Model
A structured representation of the executing hardware's computational capacity, including CPU cores, RAM, storage speed, GPU presence, and current resource utilization. The capability model is dynamic and updated in real-time.

#### Checkpoint
A persisted snapshot of execution state at a specific point in time. A checkpoint includes the execution context, intermediate results, statistics, optimizer state, and cache. Checkpoints enable pause, inspect, modify, and resume workflows.

#### Dataset Profile
A structured metadata representation of a dataset computed through profiling. Includes dimensionality, data types, missing values, distributions, correlations, and task suitability indicators. The dataset profile is the primary input to the Knowledge Engine.

#### Deterministic Intelligence
The architectural principle that all system decisions must be reproducible functions of their inputs. Deterministic intelligence is achieved through rule-based inference, explicit knowledge representation, and controlled randomness.

#### Execution Context
The complete set of state that defines a running computation. Includes active parameters, intermediate variables, random state, iteration counters, and resource allocations.

#### Execution Envelope
The feasible computational boundaries within which execution can proceed, determined by the intersection of hardware capability, dataset profile, and user goal. Every strategy is evaluated against the execution envelope.

#### Goal
A formal user specification consisting of: dataset reference, target variable (if applicable), task type (classification, regression, clustering, etc.), constraints (accuracy target, time limit, memory limit), and preferences (interpretability, speed, etc.).

#### Hardware Profile
The raw output of hardware detection at startup. Includes CPU model, core count, RAM capacity, GPU model/VRAM, storage type (SSD/HDD), and operating system. Distinguished from Capability Model, which is the interpreted and dynamic version.

#### Knowledge Base
The persistent repository of rules, heuristics, scoring functions, ranking logic, and explanation templates that collectively constitute the Knowledge Engine's intelligence. The Knowledge Base is deterministic, versioned, and bundled with the runtime.

#### Knowledge Engine
A deterministic reasoning subsystem that transforms dataset profiles and user goals into ranked recommendations. The Knowledge Engine operates through profiling, rule evaluation, scoring, ranking, and explanation generation.

#### Learning Bridge
The architectural principle that the platform must teach rather than replace learning. Every system decision must be accompanied by an explanation that advances the user's understanding.

#### Pipeline
A sequence of data transformation and modeling steps. In ALR, pipelines are generated autonomously by the Knowledge Engine based on the user's goal and dataset profile, not manually constructed by the user.

#### Progressive Visualization
A visualization paradigm where graphical representations grow, update, and refine during computation rather than appearing only after completion. The visualization itself becomes a window into the learning process.

#### Resource Budget
A quantified allocation of computational resources (memory, time, disk, compute units) assigned to a specific task or pipeline step. Resource budgets are derived from the execution envelope and enforced by the Execution Engine.

#### Resource Observer
A subsystem that continuously monitors resource usage during execution. Outputs feed back into the capability model and may trigger runtime adaptations such as batch size adjustment or early stopping.

#### State
The complete representation of system condition at any point. Includes execution context, running statistics, checkpoints, runtime metadata, cache contents, and optimizer state. State is the first-class citizen of the Execution Engine.

#### Strategy
A concrete plan for achieving a user goal, consisting of a sequence of operations (preprocessing, algorithm selection, evaluation protocol) with associated parameters. Strategies are generated, scored, and ranked by the Knowledge Engine.

#### Subsystem
An autonomous component of the ALR architecture that manages a specific concern through the Observe-Evaluate-Decide-Execute-Observe lifecycle. Examples: Runtime Scheduler, Memory Manager, Execution Engine, Recovery Manager, Visualization Manager, Knowledge Engine, Pipeline Planner.

---

### 4. Task Type Terms

#### Classification
A supervised learning task where the target variable is categorical. Synonymous with pattern recognition. ALR recognizes binary, multiclass, and multilabel variants.

#### Regression
A supervised learning task where the target variable is continuous. Includes linear, nonlinear, and multivariate variants.

#### Clustering
An unsupervised learning task where the goal is to group similar data points without labeled targets. Includes partitional, hierarchical, density-based, and distribution-based variants.

#### Association Rule
An unsupervised learning task where the goal is to discover relationships between variables in large datasets. Typically applied to transactional data.

#### Time Series
A learning task where data points are ordered in time and temporal dependencies are central to the analysis. Includes forecasting, anomaly detection, and change point detection.

#### Dimensionality Reduction
A preprocessing or standalone task where the goal is to reduce the number of features while preserving meaningful structure. Includes linear (PCA) and nonlinear (t-SNE, UMAP) methods.

---

### 5. Dataset Category Terms

#### Tabular Dataset
Structured data organized in rows and columns, where each column has a defined type (numeric, categorical, text, datetime). The most common format for classical machine learning.

#### Image Dataset
Unstructured data composed of pixel arrays. May be further categorized by task: classification (single label per image), detection (bounding boxes), segmentation (pixel-level labels), or vision-language (image-text pairs).

#### Text Dataset
Unstructured data composed of natural language sequences. Typically requires tokenization and vectorization before modeling.

#### Time Series Dataset
Data where each row has an explicit temporal ordering. Distinguished from tabular data by the presence of temporal dependencies that must be preserved.

---

### 6. Runtime Terms

#### Observe-Evaluate-Decide-Execute-Observe (OEDEO)
The universal lifecycle that governs all autonomous subsystems. Each phase has specific responsibilities, inputs, and outputs.

#### State Preservation
The architectural capability to capture, persist, and restore execution state at arbitrary points. The foundation of checkpoint, resume, and inspection features.

#### Adaptive Execution
The ability of the Execution Engine to modify computational parameters in response to observed resource conditions during execution.

#### Fault Recovery
The ability of the Recovery Manager subsystem to detect execution failures, assess damage, and restore valid state from the most recent checkpoint.

#### Graceful Degradation
The architectural pattern of falling back to less resource-intensive strategies when hardware limitations prevent the preferred strategy. Degradation path: GPU → CPU → full data → sampled data → exact → approximate.

---

### 7. Knowledge Terms

#### Rule
A conditional statement in the Knowledge Base that maps a condition (based on dataset profile or goal) to an action or weight. Rules are the atomic unit of knowledge.

#### Heuristic
A rule-of-thumb encoded in the Knowledge Base that captures empirical knowledge about data science practice. Heuristics are not guaranteed optimal but are educationally sound.

#### Score Vector
A multi-dimensional evaluation of a strategy across criteria such as appropriateness, resource cost, interpretability, and educational value. Score vectors enable multi-criteria ranking.

#### Explanation Chain
A hierarchical sequence of reasoning steps that connects a dataset characteristic → a rule → a score → a recommendation → an actionable decision. Explanation chains are the output of the Knowledge Engine's explanation generator.

#### Knowledge Pack
A distributable bundle of rules, heuristics, and explanation templates focused on a specific domain or technique. Knowledge packs can be loaded offline to extend the Knowledge Base.

---

### 8. Visualization Terms

#### Living Chart
A visualization that updates in real-time as computation progresses. Living charts are the atomic unit of progressive visualization.

#### Visualization State
The complete configuration of a living chart at a point in time, including data, layout, styling, and interaction state. Visualization state can be checkpointed and restored.

#### Chart Narrative
An auto-generated textual annotation that explains what a living chart reveals as it updates. Chart narratives connect visualization to the Learning Bridge.

---

### 9. Relationship with Other Documents

All documents in the ALR specification use the terminology defined here. When a term is used in a document-specific context, it is either defined inline or linked to this glossary. Any inconsistency between documents should be resolved by deferring to the definitions in TERMINOLOGY.md.
