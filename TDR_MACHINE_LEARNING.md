# TDR: Machine Learning

## Context

The Autonomous Learning Runtime (ALR) is a dual-language system designed to make machine learning educationally accessible while maintaining production-grade execution characteristics. The Knowledge Layer, written in Python, is responsible for strategy recommendation, dataset profiling, and educational explanation. The Runtime Layer, written in Rust, is responsible for executing the selected ML pipeline steps with deterministic, low-overhead performance.

This Technology Decision Record addresses the question: **which machine learning framework(s) should ALR adopt to fulfill its architectural mission?**

The architecture is frozen with the following constraints that directly shape this decision:

- **Knowledge Layer (Python)** handles ML strategy recommendation, NOT execution. Its job is to analyse dataset profiles, apply rules from the Rule Evaluator (KE-03), and produce scored, ranked strategy recommendations via the Recommendation Engine (KE-04/05). No model training or inference happens in Python beyond what is needed for profiling and explanation.
- **Rule Evaluator (KE-03)** activates rules based on dataset profile characteristics — number of samples, feature types, missing values, cardinality, class balance, and scalability requirements. These rules reference ML algorithm properties (e.g., "SVM is sensitive to feature scaling", "Decision Trees handle categorical data natively").
- **Recommendation Engine (KE-04/05)** scores and ranks ML strategies using a weighted scoring function that considers dataset-profile-to-algorithm compatibility, user-selected goals (interpretability, speed, accuracy), and educational progression.
- **Execution Engine (RT-04, Rust)** executes the selected pipeline steps. The ML computation itself — training, inference, transformation — runs in the Rust runtime. This means the heavy numerical work is isolated from Python's Global Interpreter Lock (GIL) and garbage collection pauses.
- **Education is the primary goal.** Users are learning about ML algorithms. Every component must prioritise explainability, transparency, and pedagogical value over raw performance or black-box accuracy.
- **CPU-only requirement.** No GPU dependency is permitted. The system must run on standard consumer hardware, including laptops and low-resource environments.
- **Strategies to support**: Decision Tree, Random Forest, Logistic Regression, SVM, k-NN, Linear Regression, Gradient Boosting, PCA, k-Means.

The decision must reconcile two opposing forces: the Knowledge Layer's need for a rich, well-documented, algorithm-complete ecosystem to power recommendations and education, and the Runtime Layer's need for deterministic, low-latency, garbage-collection-free numerical computation.

## Requirements

The ML framework decision must satisfy the following requirements, derived from the ALR architecture and educational mission:

| ID | Requirement | Rationale |
|---|---|---|
| R1 | Cover all nine ML strategies | ALR aims to teach a broad ML curriculum. Gaps would mislead learners about available techniques. |
| R2 | CPU-only execution | GPU dependency would exclude the majority of educational users and break the "laptop-first" design principle. |
| R3 | Educational explainability | Framework documentation, parameter names, and default behaviours must serve as learning materials. Users should be able to map algorithm behaviour to textbook concepts. |
| R4 | Non-interference with Knowledge Layer | Python must remain free for recommendation, profiling, and explanation tasks. ML computation must not introduce latency spikes or memory pressure in the Knowledge Layer. |
| R5 | Deterministic execution in Runtime | The Rust runtime must produce reproducible results for the same inputs, enabling reliable testing and grading of user exercises. |
| R6 | Low memory footprint | The runtime must operate in constrained environments (e.g., containerised micro-VMs, embedded educational platforms). |
| R7 | No vendor lock-in | The framework choice must not prevent future migration to alternative runtimes (e.g., ONNX, Wasm, WebGPU) as the ALR platform evolves. |
| R8 | Maintainable by a small team | The educational domain does not justify a large ML framework team. Implementations must be simple enough for a handful of engineers to maintain, debug, and extend. |

These requirements are ordered by priority. R1–R3 are hard constraints. R4–R8 are strong preferences with acceptable trade-off ranges.

## Alternatives Evaluated

### scikit-learn + Rust (dual)

**Description:** A two-layer approach. The Knowledge Layer uses scikit-learn for algorithm metadata, documentation references, and lightweight dataset profiling. The Runtime Layer uses custom Rust implementations for the actual ML computation.

**Key properties:**
- scikit-learn covers all nine ALR strategies (Decision Tree, Random Forest, Logistic Regression, SVM, k-NN, Linear Regression, Gradient Boosting, PCA, k-Means) with mature, well-tested, CPU-optimised implementations.
- scikit-learn's documentation is the gold standard in educational ML. Each algorithm page includes mathematical formulation, algorithm details, and usage examples. This documentation is directly reusable as reference material in ALR's educational narratives.
- The Rule Evaluator can reference scikit-learn algorithm properties directly: feature requirements, scalars, supported target types, handling of missing values, and algorithmic complexity.
- The Dataset Profiler computes statistics (variance, sparsity, cardinality, class distribution) that map directly to scikit-learn's documented algorithm requirements.
- Custom Rust implementations in the Runtime Layer avoid Python entirely for training and inference. This eliminates GIL contention, garbage collection pauses, and Python runtime overhead during execution.
- Rust implementations are designed for educational clarity first, not maximum performance. Code is structured to mirror textbook pseudocode, with extensive comments and step-by-step computation.
- Complex algorithms (Random Forest, SVM, Gradient Boosting) initially invoke Python via Arrow IPC for correctness, with the option to implement in Rust later.

**Trade-offs:**
- Dual codebase: algorithm behaviour must be consistent between Python (for recommendation metadata) and Rust (for execution). Discrepancies could confuse learners.
- Maintenance burden: the team must maintain Rust implementations for at least five algorithms, plus an IPC bridge for complex algorithms.
- Educational duplication: algorithm explanations must reference both scikit-learn (for theory) and Rust code (for execution trace), requiring careful alignment.

### PyTorch

**Description:** An end-to-end deep learning framework with automatic differentiation and GPU acceleration.

**Evaluation against requirements:**
- R1 (coverage): PyTorch can implement all nine strategies programmatically, but it does not provide ready-made Decision Trees, k-NN, or PCA. These require manual construction using autograd and linear algebra primitives.
- R2 (CPU-only): PyTorch runs on CPU but is designed and optimised for GPU. CPU-only performance on small tabular datasets is mediocre compared to scikit-learn.
- R3 (educational explainability): PyTorch's documentation focuses on neural networks. scikit-learn-style documentation for Decision Trees or k-Means does not exist. The framework actively works against the educational goal by conflating all algorithms with gradient-based optimisation.
- R4–R8: PyTorch is a large dependency (~300 MB+), introduces Python-heavy compute paths, and would push ML execution into the Knowledge Layer (violating architectural separation).

**Verdict:** Overkill for educational tabular ML. The deep learning focus is orthogonal to ALR's curriculum. Rejected.

### TensorFlow

**Description:** A comprehensive machine learning platform with production serving, Keras API, and mobile/Web deployment.

**Evaluation against requirements:**
- R1: Like PyTorch, TensorFlow can express any algorithm but lacks out-of-the-box implementations for tree-based and classical algorithms.
- R2: CPU mode exists but is not the primary optimisation target. TensorFlow's graph execution adds startup latency unsuitable for interactive educational use.
- R3: Documentation is production-oriented, not educational. Parameter names and defaults are optimised for deployment pipelines, not learning.
- R4–R8: TensorFlow is the heaviest dependency evaluated (~500 MB+). Its Python-first API would couple ML execution to the Knowledge Layer. The `tf.function` graph compilation adds debugging complexity that harms educational transparency.

**Verdict:** Heavy framework with deployment complexity that exceeds ALR's educational mission. Rejected.

### XGBoost / LightGBM

**Description:** Specialised gradient-boosting frameworks optimised for tabular data and competitive ML.

**Evaluation against requirements:**
- R1: Both frameworks only cover gradient-boosted trees (Decision Tree, Random Forest, Gradient Boosting). They do not implement SVM, k-NN, Linear/Logistic Regression, PCA, or k-Means. ALR would still need another framework for the remaining strategies.
- R2: Excellent CPU optimisation.
- R3: Documentation is specialised and assumes prior ML knowledge. Not suitable as an educational entry point.
- R4–R8: Adding XGBoost or LightGBM alongside a general framework increases dependency count without eliminating the need for scikit-learn or an equivalent.

**Verdict:** Gradient-boosting specialists. Cannot serve as ALR's sole ML framework. Would need to be combined with another general framework, increasing complexity without architectural benefit. Rejected.

### ONNX Runtime

**Description:** A cross-platform inference engine for machine learning models in the Open Neural Network Exchange (ONNX) format.

**Evaluation against requirements:**
- R1: ONNX Runtime is for inference only. It does not train models. ALR needs training (to demonstrate algorithm behaviour, hyperparameter effects, and learning curves).
- R2: ONNX Runtime supports CPU inference efficiently.
- R3: ONNX graphs are opaque to learners. The framework provides no educational narrative around algorithm internals.
- R4–R8: ONNX Runtime is a strong candidate for a future inference pipeline (export trained models to ONNX for portable execution), but it cannot replace a training-capable framework for the Knowledge Layer.

**Verdict:** Useful for the future inference path, but not a replacement for scikit-learn or Rust implementations. Not selected as primary framework. Reserved for future integration.

### Pure Python ML

**Description:** Implement all ML algorithms from scratch in pure Python (using NumPy) within the Knowledge Layer, avoiding any external ML framework dependency.

**Evaluation against requirements:**
- R1: Possible in principle; all nine strategies can be implemented in NumPy+Python.
- R2: CPU-only by nature.
- R3: Maximum educational control — every line of algorithm code is visible and explainable.
- R4: Violates architectural separation. All ML computation would run in Python, putting training/inference load on the Knowledge Layer.
- R5: Deterministic execution is achievable but Python's memory model and floating-point behaviour introduce non-determinism across platforms.
- R6: Low memory footprint achievable but Python runtime overhead remains.
- R8: Maintenance burden is extreme. A small team cannot maintain production-quality implementations of nine algorithms, handle edge cases, numerical stability, and consistency with educational documentation. This is a full-time research engineering effort.

**Verdict:** Building Decision Trees from scratch is educationally valuable as a teaching exercise within a single lesson, but impractical as the foundation for a reliable, maintainable runtime. scikit-learn already provides correct, well-tested implementations that ALR can reference and build upon. Rejected.

## Decision

**scikit-learn (Python, Knowledge Layer) + Custom Rust ML (Runtime Layer)**

The ALR project will adopt a dual approach:

1. **Knowledge Layer — Python / scikit-learn.** All strategy recommendation, dataset profiling, algorithm metadata, and educational explanation flows through scikit-learn. The Rule Evaluator uses scikit-learn algorithm characteristics. The Recommendation Engine scores strategies based on scikit-learn's documented properties. The Dataset Profiler computes statistics that map to scikit-learn's algorithm requirements. scikit-learn's documentation is treated as the canonical educational reference for algorithm behaviour.

2. **Runtime Layer — Rust / custom implementations.** The Execution Engine executes ML pipeline steps using custom Rust implementations of core algorithms. These implementations are designed for educational readability: they mirror textbook pseudocode, compute step-by-step, and produce detailed execution traces that ALR can present to learners. The initial set of Rust implementations includes:
   - **Decision Tree** — for interpretability and fundamental tree-based learning concepts.
   - **Linear Regression** — closed-form solution and gradient descent variants, for baseline supervised learning.
   - **Logistic Regression** — binary and multinomial with softmax, for classification fundamentals.
   - **k-Nearest Neighbours** — simplicity, lazy learning, distance metrics.
   - **PCA** — eigendecomposition-based dimensionality reduction.
   - **k-Means** — iterative clustering with multiple initialisation strategies.

   Complex algorithms that are significantly harder to implement correctly in Rust will initially invoke their scikit-learn counterparts via Arrow IPC:
   - **Random Forest** — ensemble complexity, bagging, feature randomisation.
   - **SVM** — kernel trick, quadratic programming, dual formulation.
   - **Gradient Boosting** — sequential ensemble, learning rate, tree pruning.

These IPC calls are transparent to the learner — the Execution Engine abstracts whether the computation is native Rust or Python-bridged. As the Rust implementations mature, each complex algorithm can be migrated to native Rust independently.

## Key Justification

The dual approach satisfies all requirements without compromise:

**R1 (Coverage):** scikit-learn provides production-quality implementations of all nine ALR strategies. The Rule Evaluator and Recommendation Engine can reference any algorithm's documented properties. Rust implementations cover the educational core (six algorithms) with IPC fallback for the remaining three.

**R2 (CPU-only):** Both scikit-learn and the Rust runtime are CPU-native. scikit-learn uses optimised BLAS/LAPACK backends (OpenBLAS, MKL) that are CPU-only. Rust implementations use `ndarray` and direct numerical computation with no GPU dependency.

**R3 (Educational explainability):** scikit-learn's documentation is the gold standard. Each algorithm page includes mathematical formulation, algorithm outline, complexity analysis, and usage examples. ALR's educational narratives can cite, quote, and link directly to scikit-learn documentation. The Rust implementations provide the execution-level trace that shows learners exactly how predictions are computed step by step.

**R4 (Non-interference):** The Knowledge Layer (Python/scikit-learn) performs only recommendation, profiling, and explanation — lightweight computations that do not trigger GIL contention or memory pressure. All heavy ML computation (training, inference, transformation) runs in the Rust runtime, isolated from Python's runtime characteristics.

**R5 (Deterministic execution):** Rust's ownership model and lack of garbage collection enable fully deterministic execution. Given the same inputs, the Rust runtime produces bit-identical outputs. This is critical for educational assessment, grading, and reproducible experiments.

**R6 (Low memory footprint):** Custom Rust implementations have minimal memory overhead. Algorithm state is explicit and bounded. No Python object overhead, no reference counting, no garbage collector cycles. The IPC bridge to scikit-learn is used only for complex algorithms and can be replaced once Rust alternatives mature.

**R7 (No vendor lock-in):** The Rust implementations are entirely custom and self-contained. The IPC bridge uses Apache Arrow — a cross-language, standardised data format. If ALR needs to migrate to Wasm, WebGPU, or embedded targets, the Rust code compiles directly. scikit-learn can be replaced with any other Python ML library without affecting the Runtime Layer.

**R8 (Maintainable by a small team):** scikit-learn eliminates the need to write, test, and document ML algorithms in Python. The team focuses on the six Rust implementations (which are educational and deliberately simple) and maintains the IPC bridge for the three complex algorithms. This is approximately three to six months of engineering effort for a single engineer, versus multiple years for a full pure-Python ML framework.

**Alternatives comparison summary:**

| Framework | R1 (Coverage) | R2 (CPU) | R3 (Education) | R4 (Separation) | R5 (Deterministic) | R6 (Memory) | R7 (No lock-in) | R8 (Maintainable) |
|---|---|---|---|---|---|---|---|---|
| **scikit-learn + Rust** | ✓ Full | ✓ Native | ✓ Gold standard | ✓ Fully isolated | ✓ Deterministic | ✓ Low | ✓ Portable | ✓ Manageable |
| PyTorch | △ Partial | △ Suboptimal | ✗ DL-focused | ✗ Python-bound | ✗ Non-deterministic | ✗ Heavy | △ Possible | △ Complex |
| TensorFlow | △ Partial | △ Suboptimal | ✗ Production | ✗ Python-bound | ✗ Graph-dependent | ✗ Heavy | △ Possible | ✗ Complex |
| XGBoost/LightGBM | ✗ Narrow | ✓ Native | ✗ Specialist | △ Possible | ✓ Deterministic | ✓ Low | ✓ Portable | ✓ Simple but narrow |
| ONNX Runtime | ✗ Inference only | ✓ Native | ✗ Opaque | ✓ Isolated | ✓ Deterministic | ✓ Low | ✓ Portable | ✓ Simple |
| Pure Python | ✓ Full | ✓ Native | ✓ Full control | ✗ Python-bound | △ Platform-dependent | △ Moderate | ✓ Portable | ✗ Extreme effort |

## Consequences

### Positive consequences

1. **Learners see two levels of explanation.** The Knowledge Layer provides conceptual understanding via scikit-learn documentation references. The Runtime Layer provides mechanical understanding via Rust execution traces. This dual-depth learning model is a differentiator for ALR.

2. **Rapid iteration on the Knowledge Layer.** Adding new recommendation rules, profiling statistics, or educational content requires only Python changes. No compilation, no Rust changes, no cross-language debugging. The Knowledge Layer team (or community contributors) can iterate quickly.

3. **Deterministic grading and assessment.** Because the Rust runtime produces reproducible outputs, ALR can implement automated grading of user exercises. A student's model can be compared against a reference run bit-for-bit, enabling precise feedback.

4. **Future-proof inference path.** Once models are trained (in Rust or via IPC to scikit-learn), they can be exported to ONNX format. ONNX Runtime can then execute inference in environments where the full ALR stack is unavailable (e.g., browser via Wasm, edge devices, serverless functions).

5. **Performance isolation.** Heavy ML computation cannot degrade the responsiveness of the Knowledge Layer's recommendation and profiling APIs. CPU and memory boundaries are enforced by process isolation (Rust binary vs Python process).

6. **Teaching system design.** The dual approach itself is an educational artefact. Learners can study why certain algorithms (Decision Tree, k-NN) are simple enough for a from-scratch implementation while others (Random Forest, SVM) benefit from a mature library — teaching real-world software engineering alongside ML.

### Negative consequences

1. **Algorithm behaviour drift.** scikit-learn's implementations include decades of numerical optimisation and edge-case handling. Rust implementations that aim to mirror textbook pseudocode will produce slightly different results (e.g., tie-breaking in Decision Trees, initialisation in k-Means). This must be documented and, where possible, aligned through test suites that compare Rust outputs against scikit-learn baselines.

2. **IPC complexity and latency.** The Arrow IPC bridge for Random Forest, SVM, and Gradient Boosting introduces a serialisation/deserialisation step. For small educational datasets this latency is negligible (< 10 ms), but it adds a failure mode (Python process crash, version mismatch, incompatible Arrow schema). The bridge must be robust and well-monitored.

3. **Rust implementation surface area.** Six algorithms in Rust means six codebases to maintain, test for numerical stability, and document. Each algorithm requires property-based testing against known datasets (e.g., Iris, Wine, Boston Housing) to verify correctness. This is manageable but not trivial.

4. **Documentation alignment.** Educational materials must reference both scikit-learn parameter names (e.g., `max_depth`, `min_samples_split`) and Rust implementation equivalents. Parameter name mismatches will confuse learners unless carefully mapped. A parameter glossary cross-referencing scikit-learn and Rust names is required.

5. **Dual build and test pipeline.** CI must run Python tests (for the Knowledge Layer) and Rust tests (for the Runtime Layer), plus cross-layer integration tests that verify the IPC bridge and behavioural consistency. This adds CI complexity and runtime.

### Mitigations

| Negative Consequence | Mitigation |
|---|---|
| Algorithm behaviour drift | Automated comparison test suite. For every algorithm, run identical inputs through scikit-learn and the Rust implementation, compare outputs with configurable tolerance. Document known differences in the algorithm's documentation page. |
| IPC complexity and latency | Use Apache Arrow zero-copy serialisation. Run the Python bridge process as a long-lived daemon (not fork-per-call). Implement health checks and automatic restart on crash. Target < 5 ms overhead per call on a 10,000-row dataset. |
| Rust implementation surface area | Start with four algorithms (Decision Tree, Linear Regression, k-NN, k-Means). Add PCA and Logistic Regression in the second iteration. Use extensive property-based testing (proptest) with golden-master datasets. |
| Documentation alignment | Create a single `ALGORITHM_PARAMETER_MAP.md` that lists every parameter in scikit-learn and its Rust equivalent. Use the same parameter names where possible. Flag divergences with educational notes explaining why. |
| Dual build and test pipeline | Use a single `justfile` (or Makefile) with targets for `test-python`, `test-rust`, `test-integration`. CI runs all three in sequence. Integration tests are marked as a separate step to keep per-layer test feedback fast. |

## Migration Strategy

The adoption of the dual approach follows a phased migration, starting from a Python-only prototype and incrementally replacing components with Rust.

### Phase 0 — Knowledge Layer only (scikit-learn, weeks 1–3)
- Implement the Rule Evaluator, Dataset Profiler, and Recommendation Engine using scikit-learn.
- All ML computation (including training and inference for recommendation validation) runs in Python.
- Rust runtime does not yet exist. The Execution Engine is a stub that logs the selected pipeline.
- Goal: validate the recommendation logic and educational narrative before building the runtime.

### Phase 1 — Core Rust runtime (weeks 4–10)
- Implement Decision Tree, Linear Regression, and k-NN in Rust.
- These are the simplest algorithms and provide the broadest educational value.
- Replace the Execution Engine stub with the Rust binary. Pipeline steps for these three algorithms execute natively.
- All other algorithms still run in Python (via the bridge). The bridge is implemented using Arrow IPC with a long-lived Python daemon.

### Phase 2 — Expanded Rust runtime (weeks 11–16)
- Implement Logistic Regression, PCA, and k-Means in Rust.
- This brings the number of native Rust algorithms to six, covering the majority of ALR's educational scenarios.
- The Arrow IPC bridge still handles Random Forest, SVM, and Gradient Boosting.

### Phase 3 — Complex algorithm migration (weeks 17–24, optional)
- Evaluate whether to implement Random Forest, SVM, or Gradient Boosting natively in Rust.
- Decision criteria: IPC bridge reliability data, algorithm usage frequency in educational scenarios, community contributions.
- If migrated, each algorithm is implemented and tested independently. The IPC fallback is retained but marked as deprecated.

### Phase 4 — ONNX export (weeks 25–30, optional)
- Add ONNX export capability to Rust implementations (trained model → ONNX graph).
- ONNX Runtime inference in environments without the full ALR stack.
- This phase is optional and deferred until the educational curriculum demands portable inference.

## Rejected Alternatives

The following alternatives were evaluated in depth and rejected. The rejection rationale is summarised here for traceability.

### PyTorch
**Rejected because:** Deep learning focus is orthogonal to ALR's educational mission. PyTorch lacks out-of-the-box implementations for Decision Trees, k-NN, and PCA. CPU performance on small tabular data is suboptimal. The GPU-centric design language (tensors, CUDA streams, autograd) introduces cognitive load for learners whose goal is classical ML. The framework is large (~300 MB) and would push ML execution into Python, violating architectural separation.

### TensorFlow
**Rejected because:** The heaviest framework evaluated (~500 MB+). Production-oriented documentation does not serve an educational mission. Graph compilation (tf.function) adds debugging complexity and hides algorithm internals. The framework's deployment pipeline focus (TF Serving, TF Lite, TF.js) is unnecessary overhead for a CPU-only educational runtime. Like PyTorch, it would require manual implementation of classical algorithms.

### XGBoost / LightGBM
**Rejected because:** These are gradient-boosting specialists. They cannot cover ALR's full strategy set (no SVM, k-NN, PCA, k-Means, or standalone Linear/Logistic Regression). Adopting either would require pairing with a general ML framework, increasing dependency count without reducing the need for scikit-learn or Rust implementations. The specialised documentation assumes prior ML knowledge and does not serve as an educational entry point.

### ONNX Runtime (as primary framework)
**Rejected because:** ONNX Runtime supports inference only. ALR requires training to demonstrate algorithm behaviour, hyperparameter effects, and learning curves — all essential educational activities. ONNX graphs are opaque and cannot be traced step-by-step for learners. ONNX Runtime is reserved for future inference export (Phase 4) but cannot serve as the primary ML framework.

### Pure Python ML (NumPy from scratch)
**Rejected because:** While educationally ideal in principle, the maintenance burden of implementing, testing, and documenting nine ML algorithms in production quality is extreme. scikit-learn represents thousands of person-years of engineering effort. A small team cannot replicate this while also building the Knowledge Layer, Rust runtime, and educational content. Pure Python ML is valuable as a teaching exercise within ALR's curriculum but not as the runtime foundation.

### scikit-learn only (no Rust)
**Rejected because:** Running all ML computation in Python violates architectural separation (R4). The Knowledge Layer would be burdened with training and inference, introducing GIL contention, memory pressure, and non-deterministic execution (R5). The educational goal of showing algorithm execution traces would be obscured by Python's runtime overhead. The dual approach is the minimal architecture that satisfies all requirements.

## Architecture Traceability

This decision traces to the following ALR architectural components:

| Component | Identifier | Role in this Decision |
|---|---|---|
| Knowledge Layer | KL | Python process hosting the Rule Evaluator, Dataset Profiler, and Recommendation Engine. Uses scikit-learn for algorithm metadata and educational reference. |
| Rule Evaluator | KE-03 | Activates rules based on dataset profile. Rules reference scikit-learn algorithm properties (supported data types, scalability, missing value handling). |
| Recommendation Engine | KE-04/05 | Scores and ranks ML strategies. Uses scikit-learn's documented algorithm characteristics as the knowledge base for scoring. |
| Execution Engine | RT-04 | Rust binary executing pipeline steps. Runs custom Rust ML implementations for six core algorithms. Uses Arrow IPC bridge to scikit-learn for three complex algorithms. |
| Educational Narratives | EN | Educational content layer. References scikit-learn documentation for conceptual understanding and Rust execution traces for mechanical understanding. |
| Dataset Profiler | KE-02 | Computes dataset statistics that map to scikit-learn algorithm requirements. Output feeds the Rule Evaluator for compatibility scoring. |
| Arrow IPC Bridge | RT-04b | Serialization layer between Rust Execution Engine and Python scikit-learn processes. Uses Apache Arrow zero-copy format for minimal overhead. |

### Inter-component data flow

```
Dataset → Dataset Profiler (KE-02) → [dataset profile]
         → Rule Evaluator (KE-03) → [activated rules]
         → Recommendation Engine (KE-04/05) → [scored strategy list]
         → Execution Engine (RT-04) → [Rust ML implementation or IPC bridge → scikit-learn]
         → Trained model + execution trace → Educational Narratives (EN)
```

The ML framework decision ensures that this data flow respects architectural boundaries: scikit-learn is used only in components KE-02, KE-03, KE-04/05, and the IPC bridge. The Execution Engine (RT-04) and its ML computation are entirely Rust-native or Rust-orchestrated.

---

*This Technology Decision Record is a living document. It should be reviewed and updated when: (a) a new ML strategy is added to ALR's curriculum, (b) the IPC bridge for a complex algorithm is replaced by a native Rust implementation, (c) ONNX export capability is implemented, or (d) a framework dependency (scikit-learn, Arrow) releases a breaking change that affects the architecture.*
