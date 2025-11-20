"""
Event tracking models for AI-powered A/B testing engine performance measurement.
Captures visitor interactions and outcomes to train AI models and optimize
variant selection decisions. Essential for measuring A/B test effectiveness.
"""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from enum import Enum
import time
import uuid


class EventType(str, Enum):
    """Visitor interaction event types for A/B testing performance measurement.

    Defines trackable actions that indicate variant effectiveness and visitor
    engagement. Used to measure conversion rates and optimize AI decisions.
    """

    BUTTON_CLICKED = "button_clicked"
    PAGE_VISITED = "page_visited"
    PRODUCT_VIEWED = "product_viewed"
    ADD_TO_CART = "add_to_cart"
    PURCHASE_COMPLETED = "purchase_completed"
    PAGE_EXIT = "page_exit"
    CONVERSION = "conversion"


class ClickPosition(BaseModel):
    """Click coordinates for heatmap analysis and UI optimization.

    Captures precise click locations to analyze variant effectiveness
    and inform future UI design decisions.
    """

    x: int = Field(..., ge=0, description="X coordinate of click")
    y: int = Field(..., ge=0, description="Y coordinate of click")


class EventContext(BaseModel):
    """Contextual data for interaction events to enable detailed A/B test analysis.

    Captures environmental factors and visitor state at the time of interaction
    to help AI understand what influences variant performance.
    """

    page_url: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Page URL for context-aware variant performance analysis",
    )
    element_id: Optional[str] = Field(
        None,
        max_length=100,
        description="DOM element ID to track specific variant component interactions",
    )
    click_position: Optional[ClickPosition] = Field(
        None, description="Click coordinates for heatmap analysis and UI optimization"
    )
    scroll_depth: Optional[float] = Field(
        None,
        ge=0.0,
        le=1.0,
        description="Scroll engagement level indicates content variant effectiveness",
    )
    time_on_page: Optional[int] = Field(
        None,
        ge=0,
        description="Page engagement time affects variant performance scoring",
    )
    cart_value: Optional[float] = Field(
        None,
        ge=0.0,
        description="Transaction value for conversion-based variant optimization",
    )
    additional_data: Dict[str, Any] = Field(
        default_factory=dict,
        description="Flexible event data for advanced A/B testing analytics",
    )

    @validator("page_url")
    def validate_page_url(cls, v):
        if not v.strip():
            raise ValueError("Page URL cannot be empty")
        return v.strip()

    @validator("element_id")
    def validate_element_id(cls, v):
        if v is not None and not v.strip():
            return None
        return v.strip() if v else None

    @validator("additional_data")
    def validate_additional_data_size(cls, v):
        # Limit additional data to prevent excessive payload sizes
        if len(str(v)) > 10000:  # 10KB limit
            raise ValueError("Additional data payload too large")
        return v


class InteractionEvent(BaseModel):
    """Core visitor interaction event for A/B testing performance measurement.

    Records each visitor action with variant context to measure effectiveness
    and train AI models. Links personalization decisions to actual outcomes
    for continuous optimization of variant selection algorithms.
    """

    event_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique event ID for tracking and deduplication",
    )
    user_id: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Visitor ID for cross-session behavior analysis",
    )
    session_id: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Session ID for interaction sequence analysis",
    )
    experiment_id: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Experiment ID for A/B test performance measurement",
    )
    variant_id: str = Field(
        ...,
        min_length=1,
        max_length=10,
        description="Variant ID to measure specific variant effectiveness",
    )
    event_type: EventType = Field(
        ..., description="Interaction type for conversion funnel analysis"
    )
    timestamp: int = Field(
        default_factory=lambda: int(time.time()),
        description="Event time for temporal performance analysis",
    )
    context: EventContext = Field(
        ...,
        description="Environmental context for detailed variant performance insights",
    )

    # AI personalization integration for feedback loop
    personalization_profile_id: Optional[str] = Field(
        None,
        max_length=100,
        description="Links event outcome to behavioral profile for AI learning",
    )
    personalization_reasoning: Optional[str] = Field(
        None,
        max_length=1000,
        description="AI decision reasoning for variant selection transparency",
    )
    is_personalized: bool = Field(
        default=False,
        description="Flags AI-driven variant selection for performance comparison",
    )
    ttl: Optional[int] = Field(
        None, description="Data retention TTL for serverless cleanup automation"
    )

    @validator("user_id", "session_id", "experiment_id")
    def validate_ids(cls, v):
        if not v.strip():
            raise ValueError("IDs cannot be empty")
        # Ensure IDs are safe for storage
        if not v.replace("-", "").replace("_", "").isalnum():
            raise ValueError(
                "IDs must contain only alphanumeric characters, hyphens, and underscores"
            )
        return v.strip()

    @validator("variant_id")
    def validate_variant_id(cls, v):
        if not v.strip():
            raise ValueError("Variant ID cannot be empty")
        return v.strip()

    @validator("personalization_profile_id")
    def validate_personalization_profile_id(cls, v):
        if v is not None:
            if not v.strip():
                return None
            if not v.replace("-", "").replace("_", "").isalnum():
                raise ValueError(
                    "Personalization profile ID must contain only alphanumeric characters, hyphens, and underscores"
                )
            return v.strip()
        return v

    @validator("personalization_reasoning")
    def validate_personalization_reasoning(cls, v):
        if v is not None and not v.strip():
            return None
        return v.strip() if v else None

    @validator("ttl", always=True)
    def set_default_ttl(cls, v):
        if v is None:
            # Default TTL: 90 days from now
            return int(time.time()) + (90 * 24 * 60 * 60)
        return v

    class Config:
        use_enum_values = True


class EventBatch(BaseModel):
    """Batched events for efficient serverless processing and cost optimization.

    Groups multiple interaction events for batch processing in serverless
    functions, reducing invocation costs and improving throughput.
    """

    batch_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Batch ID for tracking processing status",
    )
    events: list[InteractionEvent] = Field(
        ...,
        min_items=1,
        max_items=100,
        description="Event collection for efficient serverless processing",
    )
    created_at: int = Field(
        default_factory=lambda: int(time.time()),
        description="Batch timestamp for processing order and debugging",
    )

    @validator("events")
    def validate_events_not_empty(cls, v):
        if not v:
            raise ValueError("Event batch cannot be empty")
        return v


class ConversionEvent(InteractionEvent):
    """High-value conversion event for A/B testing success measurement.

    Specialized event that captures conversion details for calculating
    variant performance and ROI. Critical for measuring A/B test success.
    """

    conversion_value: float = Field(
        ..., ge=0.0, description="Monetary value for ROI-based variant optimization"
    )
    conversion_type: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Conversion category for segmented A/B test analysis",
    )

    def __init__(self, **data):
        # Ensure event_type is set to purchase_completed for conversions
        data["event_type"] = EventType.PURCHASE_COMPLETED
        super().__init__(**data)

    @validator("conversion_type")
    def validate_conversion_type(cls, v):
        if not v.strip():
            raise ValueError("Conversion type cannot be empty")
        return v.strip()


class PageViewEvent(InteractionEvent):
    """Page view event for content variant performance tracking.

    Tracks page visits to measure variant reach and engagement.
    Essential for calculating impression-based A/B testing metrics.
    """

    page_title: Optional[str] = Field(
        None,
        max_length=200,
        description="Page title for content-based variant analysis",
    )
    page_category: Optional[str] = Field(
        None,
        max_length=100,
        description="Page category for segmented A/B testing insights",
    )

    def __init__(self, **data):
        # Ensure event_type is set to page_visited for page views
        data["event_type"] = EventType.PAGE_VISITED
        super().__init__(**data)

    @validator("page_title", "page_category")
    def validate_optional_text_fields(cls, v):
        if v is not None and not v.strip():
            return None
        return v.strip() if v else None
