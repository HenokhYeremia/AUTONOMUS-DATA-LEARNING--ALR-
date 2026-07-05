"""M14: Pipeline Planner.

Designs and optimizes analysis pipelines with checkpoint placement in
planning/refinement mode only.

Contract References:
    - Pipeline planning for Knowledge Engine consumption

Invariant References:
    - INV-EX-001: Knowledge Engine Never Executes Runtime Tasks
    - INV-EX-002: Knowledge Engine Operates in Planning/Refinement Mode Only

Engineering Guidelines:
    - Architecture Rule 8: No Knowledge Engine Executes Runtime Tasks
    - Python Rules: Type annotations required, no global state
"""

from __future__ import annotations
