"""
API request and response models for the A/B testing engine.
"""

from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field
from .events import EventType


class VariantSelectionRequest(BaseModel):
    experiment_id: str = Field(..., min_length=1, max_length=100)
    user_context: Dict[str, Any]  # Accept any dict to allow middleware enrichment
    force_selection: bool = Field(default=False)


class VariantSelectionResponse(BaseModel):
    model_config = {"protected_namespaces": ()}

    experiment_id: str
    selected_variant: str
    confidence: float
    reasoning: str
    model_used: str
    fallback_used: bool
    variant_config: dict
    assignment_id: Optional[str] = None


class EventRequest(BaseModel):
    user_id: str
    session_id: str
    event_type: EventType
    experiment_id: Optional[str] = None
    variant_id: Optional[str] = None
    timestamp: Optional[int] = None
    context: Dict[str, Any]


class EventResponse(BaseModel):
    status: str
    event_id: str
    variant_id: Optional[str] = None
    message: str
    timestamp: int


class ExperimentCreateRequest(BaseModel):
    """Request model for creating experiments."""

    name: str = Field(..., min_length=1, max_length=200, description="Experiment name")
    description: str = Field(
        ..., min_length=1, max_length=1000, description="Experiment description"
    )
    goal: str = Field(
        ..., description="Optimization goal (increase_conversions, improve_ux, etc.)"
    )
    hypothesis: str = Field(
        ..., min_length=1, max_length=1000, description="Experiment hypothesis"
    )
    target_audience: Optional[str] = Field(
        None, max_length=200, description="Target audience"
    )
    variants: List[Dict[str, Any]] = Field(
        ..., min_items=2, max_items=10, description="Experiment variants"
    )
    traffic_split: Optional[Dict[str, float]] = Field(
        None, description="Custom traffic allocation"
    )
    created_by: Optional[str] = Field(
        None, max_length=100, description="Creator user ID"
    )


class ExperimentResponse(BaseModel):
    """Response model for experiment operations."""

    success: bool
    experiment_id: str
    message: str
    experiment: Optional[Dict[str, Any]] = None


class PersonalizationOutcomeRequest(BaseModel):
    """Request model for personalization outcome tracking."""

    user_id: str = Field(..., min_length=1, max_length=100, description="User ID")
    session_id: str = Field(..., min_length=1, max_length=100, description="Session ID")
    experiment_id: Optional[str] = Field(
        None, max_length=100, description="Experiment ID"
    )
    variant_id: Optional[str] = Field(None, max_length=100, description="Variant ID")
    outcome_type: str = Field(
        ..., description="Type of outcome (conversion, engagement, etc.)"
    )
    outcome_value: Optional[float] = Field(None, description="Numeric outcome value")
    context: Dict[str, Any] = Field(
        default_factory=dict, description="Additional context"
    )
    timestamp: Optional[int] = Field(None, description="Timestamp of the outcome")
