"""IPC schema definitions for ALR Knowledge Engine.

Arrow IPC bridge compatible schema definitions using Python dataclasses
for StateMutation, EventEnvelope, and other exchange types.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class StateMutation:
    """Represents a mutation to the system state."""
    mutation_id: str
    timestamp: int
    changes: dict[str, Any]
    source: str


@dataclass
class EventEnvelope:
    """Envelope for events in the system."""
    event_id: str
    timestamp: int
    event_type: str
    data: dict[str, Any]
    source: str
    priority: int = 1


@dataclass
class DatasetProfile:
    """Profile of a dataset for Knowledge Engine consumption."""
    dataset_id: str
    name: str
    row_count: int
    column_count: int
    schema: dict[str, str]
    statistics: dict[str, Any]
    metadata: dict[str, Any]
    created_at: int
    updated_at: int


@dataclass
class RecommendationSet:
    """Collection of recommendations for datasets."""
    recommendation_set_id: str
    dataset_id: str
    recommendations: list[dict[str, Any]]
    confidence_score: float
    generated_at: int
    valid_until: int
    metadata: dict[str, Any]


@dataclass
class PipelinePlan:
    """Plan for executing analysis pipelines."""
    plan_id: str
    name: str
    steps: list[dict[str, Any]]
    dataset_ids: list[str]
    created_at: int
    valid_until: int
    checkpoint_placements: dict[str, Any]
    metadata: dict[str, Any]
