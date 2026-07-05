"""Tests for explanation generator."""

from __future__ import annotations

import sys
import os

# Add src directory to Python path before importing alr
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


def test_import() -> None:
    """Verify module can be imported."""
    import alr.explanation_generator  # type: ignore[import-untyped]
    assert alr.explanation_generator is not None
