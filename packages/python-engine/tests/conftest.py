"""Common test configuration for ALR Knowledge Engine tests."""

from __future__ import annotations

import os
import sys

# Add src directory to Python path for all tests
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
