"""Tests for recommendation engine."""

from __future__ import annotations

import sys
import os

# Add src directory to Python path before importing alr
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


def test_import() -> None:
    """Verify module can be imported."""
    import alr.recommendation_engine  # type: ignore[import-untyped]
    assert alr.recommendation_engine is not None
