# KNOWLEDGE ENGINE
## Deterministic Reasoning for Autonomous Learning Runtime

---

### 1. Purpose

This document specifies the Knowledge Engine — the subsystem responsible for generating deterministic, explainable recommendations for data preprocessing, algorithm selection, and optimization strategies. The Knowledge Engine is the brain of ALR: it embodies the Deterministic Intelligence pillar and powers the Learning Bridge.

### 2. Scope

This document covers the Knowledge Engine's conceptual architecture: its reasoning pipeline, knowledge representation, scoring and ranking model, explanation generation, and interaction with other subsystems. This is NOT a specification for an LLM, chatbot, or probabilistic reasoning system.

---

### 3. Core Identity: What the Knowledge Engine IS and IS NOT

The Knowledge Engine is:

- A deterministic rule-based reasoning system
- A knowledge-driven recommendation engine
- An explainable decision-maker
- A teaching instrument

The Knowledge Engine is NOT:

- An LLM or generative AI system
- A probabilistic or Bayesian reasoner
- A black-box optimizer
- A replacement for human judgment

---

### 4. Reasoning Pipeline

The Knowledge Engine operates through a five-stage pipeline:

```
DATASET
    ↓
1. PROFILING
    ↓ Dataset Profile
2. RULE EVALUATION
    ↓ Activated Rules
3. SCORING
    ↓ Score Vectors
4. RANKING
    ↓ Ranked Strategies
5. EXPLANATION GENERATION
    ↓
RECOMMENDATIONS
```

#### 4.1 Stage 1: Profiling

**Input:** Raw dataset (file or data stream)

**Output:** Structured dataset profile

**Responsibilities:**
- Determine dataset dimensionality (rows × columns)
- Identify column types (numeric, categorical, text, datetime, ordinal)
- Compute descriptive statistics (mean, variance, skewness, kurtosis, quantiles)
- Detect missing values (count, percentage, pattern)
- Detect outliers (distribution-based methods)
- Identify class imbalance (for classification tasks)
- Measure correlation structure (pairwise, multicollinearity)
- Estimate memory footprint
- Detect data quality issues (duplicates, inconsistencies, invalid values)
- Infer potential task types based on target variable characteristics

**Quality Requirements:**
- Profiling must complete within a bounded time proportional to dataset size
- Profiling must not modify the original dataset
- Profiling must produce deterministic output
- Profiling must estimate confidence in its inferences (e.g., "this appears to be a classification task with 87% confidence")

#### 4.2 Stage 2: Rule Evaluation

**Input:** Dataset profile, user goal

**Output:** Set of activated rules with weights

**Responsibilities:**
- Match dataset profile characteristics against rule conditions
- Match user goal against rule conditions
- Compute activation weights for matching rules
- Handle conflicting rules through priority resolution
- Aggregate rule activations by category (preprocessing, algorithm, evaluation)

**Knowledge Representation:**

Rules are structured as:

```
IF [condition(s) on profile or goal]
THEN [recommendation]
WITH [weight]
BECAUSE [rationale template]
```

**Rule Categories:**

| Category | Examples |
|----------|----------|
| Data Quality | IF missing > 5% THEN recommend imputation; IF outliers detected THEN recommend robust scaling |
| Feature Engineering | IF high cardinality categorical THEN recommend encoding strategy; IF skewed numeric THEN recommend transformation |
| Algorithm Selection | IF binary classification AND small dataset THEN recommend Logistic Regression; IF multiclass AND large dataset THEN recommend Random Forest |
| Preprocessing | IF features on different scales THEN recommend normalization; IF high dimensionality THEN recommend feature selection |
| Evaluation | IF imbalanced classes THEN recommend F1-score over accuracy; IF small dataset THEN recommend cross-validation |
| Optimization | IF memory constrained THEN recommend batch gradient descent; IF convergence slow THEN recommend learning rate scheduling |

**Rule Properties:**

- **Deterministic:** Same inputs always activate same rules
- **Composable:** Rules can be combined for complex recommendations
- **Traceable:** Each rule carries its rationale
- **Versioned:** Rules are part of the Knowledge Base and versioned with releases
- **Extensible:** New rules can be added through Knowledge Packs

#### 4.3 Stage 3: Scoring

**Input:** Activated rules with weights

**Output:** Score vectors for candidate strategies

**Responsibilities:**
- Compose activated rules into candidate strategies
- Compute multi-dimensional score vectors for each strategy
- Normalize scores across dimensions
- Apply user preference weights (if specified)

**Score Dimensions:**

Each strategy is scored across these dimensions:

| Dimension | Description | Scale |
|-----------|-------------|-------|
| Appropriateness | How well the strategy fits the dataset and goal | 0.0 – 1.0 |
| Interpretability | How understandable the strategy is for learners | 0.0 – 1.0 |
| Resource Efficiency | How well the strategy fits the hardware envelope | 0.0 – 1.0 |
| Educational Value | How much the user can learn from this strategy | 0.0 – 1.0 |
| Performance | Expected predictive or analytical performance | 0.0 – 1.0 |
| Robustness | How well the strategy handles data imperfections | 0.0 – 1.0 |

**Scoring Formula (Conceptual):**

```
Score(s) = Σ(w_i × f_i(profile, goal, rules))
```

Where:
- s = candidate strategy
- w_i = weight of scoring dimension i
- f_i = scoring function for dimension i
- profile = dataset profile
- goal = user goal
- rules = activated rules for this strategy

**Scoring Properties:**
- All scoring functions are deterministic
- Scores are comparable across strategies
- Score dimensions are orthogonal (minimize overlap)
- Dimension weights are adjustable through user preferences

#### 4.4 Stage 4: Ranking

**Input:** Score vectors for all candidate strategies

**Output:** Ordered list of strategies

**Responsibilities:**
- Apply multi-criteria ranking algorithm
- Handle trade-offs between competing dimensions
- Group strategies by tier (recommended, alternative, available)
- Present ranked list with score summaries

**Ranking Algorithm (Conceptual):**

```
Rank(s) = aggregate(Score(s), preference_weights, dominance_rules)
```

Where aggregate may use:
- Weighted sum (for independent dimensions)
- Lexicographic ordering (if user specified a primary criterion)
- Pareto dominance (to identify non-dominated strategies)
- Threshold filtering (to eliminate strategies below minimum scores)

**Ranking Tiers:**

| Tier | Criteria | Presentation |
|------|----------|--------------|
| Recommended | Top-ranked by composite score | Default selection |
| Alternative | Scores within 80% of recommended | Available on request |
| Available | All feasible strategies | Expandable list |
| Excluded | Violates constraints | Listed with reasons |

#### 4.5 Stage 5: Explanation Generation

**Input:** Activated rules, score vectors, ranking order

**Output:** Hierarchical explanation chains

**Responsibilities:**
- Generate explanation chains linking dataset characteristics → rules → scores → decisions
- Structure explanations hierarchically (summary → detail → technical)
- Adapt explanation depth to user level (beginner, intermediate, advanced)
- Generate both textual and structured (table, tree) explanation formats
- Template-based explanation text (not LLM-generated in core)

**Explanation Hierarchy:**

```
Level 1: One-sentence summary
    "I recommend Random Forest because your dataset has 15 features and 5000 rows, which is well-suited for ensemble methods."

Level 2: Detailed reasoning
    "Random Forest was recommended because:
    - Your dataset is classification (binary, balanced)
    - Your dataset has mixed feature types (numeric + categorical)
    - Random Forest handles mixed types natively
    - It is robust to outliers and missing values
    - It provides feature importance for interpretability"

Level 3: Technical derivation
    "Rule RF-01 activated: IF task=classification AND features>10 AND rows<10000 THEN weight(Random Forest) += 0.85
    Rule RF-02 activated: IF mixed_types=true THEN weight(Random Forest) += 0.90
    ...
    Composite score: 0.82 (Appropriateness), 0.75 (Interpretability), ..."
```

**Explanation Templates:**

Each rule in the Knowledge Base includes:

- **Rationale template:** "{{Rule name}} recommends {{Strategy}} because {{Condition}}"
- **Learning note:** "{{Concept}} is important because {{Educational value}}"
- **Trade-off note:** "{{Strategy}} uses more {{Resource}} but provides better {{Benefit}}"

---

### 5. Knowledge Base Structure

The Knowledge Base is organized as:

```
Knowledge Base
├── Rules (versioned, immutable set)
│   ├── data_quality_rules
│   ├── preprocessing_rules
│   ├── algorithm_rules
│   ├── evaluation_rules
│   └── optimization_rules
├── Scoring Functions
│   ├── appropriateness_scorers
│   ├── interpretability_scorers
│   ├── resource_efficiency_scorers
│   ├── educational_value_scorers
│   └── performance_scorers
├── Ranking Configuration
│   ├── default_weights
│   └── tier_thresholds
├── Explanation Templates
│   ├── summary_templates
│   ├── detail_templates
│   └── technical_templates
└── Knowledge Packs (extensions)
    ├── domain_packs (e.g., bioinformatics, finance)
    └── technique_packs (e.g., deep learning, NLP)
```

#### 5.1 Rule Syntax (Conceptual)

```
Rule:
  id: unique_identifier
  version: semver
  category: preprocessing|algorithm|evaluation|optimization
  conditions:
    - field: profile|goal|context
      operator: equals|greater_than|less_than|contains|in_range
      value: any
  recommendations:
    - action: strategy_step
      parameters:
        key: value
  weight: float (0.0 to 1.0)
  rationale: template_string
  educational_note: template_string
  depends_on: [rule_ids]
  conflicts_with: [rule_ids]
```

---

### 6. Knowledge Engine Lifecycle (OEDEO)

| Phase | Application |
|-------|-------------|
| Observe | Read dataset profile, user goal, user preferences, execution feedback |
| Evaluate | Apply rules; compute scores; generate ranking |
| Decide | Select top-N strategies; build explanation chains |
| Execute | Output recommendations and explanations to Workspace |
| Observe (again) | Receive user decision (accept, reject, modify); update interaction model |

---

### 7. LLM Integration (Optional)

The Knowledge Engine can optionally interface with LLMs, but with strict constraints:

**Allowed:**
- LLM rewrites explanation text for improved fluency
- LLM translates explanations to different languages
- LLM expands on learning notes with examples

**Forbidden:**
- LLM generates recommendations
- LLM scores or ranks strategies
- LLM creates or modifies rules
- LLM interprets dataset profiles
- LLM makes any decision that affects execution

**Integration Architecture:**

When an LLM is available:
```
Knowledge Engine → Explanation Chain (template-based)
→ LLM Plugin (optional) → Refined Explanation
→ User
```

When no LLM is available:
```
Knowledge Engine → Explanation Chain (template-based)
→ User
```

The user is always informed whether explanations are LLM-enhanced or pure Knowledge Engine output.

---

### 8. Feedback Loop

The Knowledge Engine can learn from user behavior without violating determinism:

| Feedback Type | Response |
|--------------|----------|
| User accepts recommendation | Increase confidence weight for that rule path |
| User rejects recommendation | Store rejection context; offer alternatives |
| User modifies strategy | Record modification as user preference signal |
| User requests explanation | Provide deeper explanation level |
| User consistently overrides | Adapt user model for future recommendations |

Feedback is stored per-user and does not affect the global Knowledge Base. This preserves determinism for new users while personalizing for returning users.

---

### 9. Quality Attributes

| Attribute | Requirement |
|-----------|-------------|
| Determinism | Same profile + goal → same recommendations every time |
| Explainability | Every recommendation must have a traceable explanation chain |
| Performance | Profiling + reasoning must complete within 2 seconds for datasets under 1M rows |
| Extensibility | New rules can be added without modifying existing rules |
| Composability | Rules from different categories combine coherently |
| Graceful Degradation | If profiling is slow, engine can recommend based on partial profile |

---

### 10. Design Decisions

**Decision 1: Rule-Based over Probabilistic**
Rules provide complete traceability and deterministic behavior. Probabilistic systems introduce uncertainty that undermines the teaching mission.

**Decision 2: Multi-Dimensional Scoring over Single Metric**
Data science strategy selection inherently involves trade-offs. Single-metric ranking would hide important tensions (e.g., accuracy vs. interpretability).

**Decision 3: Template-Based Explanations with Optional LLM Polish**
Template explanations are guaranteed correct and traceable. LLM polish is a nice-to-have enhancement, never a correctness requirement.

**Decision 4: Localized Feedback, Global Knowledge Base**
User-specific feedback personalizes without compromising the global Knowledge Base's determinism and consistency.

**Decision 5: Knowledge Packs for Extensibility**
Domain-specific knowledge is packaged separately so the core Knowledge Base remains focused on general data science principles.

---

### 11. Relationship with Other Documents

| Document | Relationship |
|----------|-------------|
| CORE_PHILOSOPHY.md | Knowledge Engine embodies Deterministic Intelligence and Learning Bridge pillars |
| ARCHITECTURE.md | Knowledge Engine is a subsystem in the Knowledge Layer |
| AUTONOMOUS_RUNTIME.md | Knowledge Engine follows the OEDEO lifecycle |
| EXECUTION_ENGINE.md | Knowledge Engine produces strategies consumed by Execution Engine |
| ENGINE_SPEC.md | Knowledge Engine powers the Planning Mode |

### 12. Future Considerations

- Automated rule discovery from empirical execution data (without violating determinism)
- Collaborative knowledge sharing across ALR instances (anonymized, aggregated)
- User-contributed Knowledge Packs with validation pipeline
- Integration with external knowledge sources (textbooks, papers) through structured extraction
