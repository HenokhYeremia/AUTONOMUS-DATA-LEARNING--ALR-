"""M11: Rule Evaluator.

Evaluates datasets against configurable business rules and validation criteria.

Contract References:
    - Rule evaluation for Knowledge Engine consumption

Invariant References:
    - INV-EX-001: Knowledge Engine Never Executes Runtime Tasks
    - INV-EX-002: Knowledge Engine Operates in Planning/Refinement Mode Only

Engineering Guidelines:
    - Architecture Rule 8: No Knowledge Engine Executes Runtime Tasks
    - Python Rules: Type annotations required, no global state
"""

from __future__ import annotations
