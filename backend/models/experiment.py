"""
Experiment and variant definition models for AI-powered A/B testing engine.
Defines test configurations and variant specifications that guide AI-driven
personalization decisions and performance measurement.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from enum import Enum
import time


class ExperimentStatus(str, Enum):
    """A/B testing experiment lifecycle status for operational control.

    Controls experiment execution and AI variant selection behavior.
    Only ACTIVE experiments participate in AI-driven personalization.
    """

    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


class ExperimentGoal(str, Enum):
    """A/B testing optimization objectives that guide AI variant selection.

    Defines success metrics that influence how AI models evaluate
    and select variants for different visitors.
    """

    INCREASE_CONVERSIONS = "increase_conversions"
    INCREASE_ENGAGEMENT = "increase_engagement"
    REDUCE_BOUNCE_RATE = "reduce_bounce_rate"
    INCREASE_AOV = "increase_aov"
    IMPROVE_UX = "improve_ux"


class VariantTheme(str, Enum):
    """Visual and behavioral themes that AI models can interpret for personalization.

    High-level design concepts that Amazon Bedrock models can understand
    and match to visitor preferences for intelligent variant selection.
    """

    MINIMAL = "minimal"
    BOLD = "bold"
    URGENT = "urgent"
    CALM = "calm"
    PREMIUM = "premium"
    FRIENDLY = "friendly"


class MessagingTone(str, Enum):
    """Communication styles for AI-driven message personalization.

    Tone options that AI can match to visitor behavioral profiles
    for personalized messaging variant selection.
    """

    NEUTRAL = "neutral"
    URGENT = "urgent"
    FRIENDLY = "friendly"
    PROFESSIONAL = "professional"
    CASUAL = "casual"
    PERSUASIVE = "persuasive"


class VariantConfig(BaseModel):
    """AI-interpretable variant configuration for intelligent personalization.

    Defines variant characteristics in terms that AI models can understand
    and match to visitor preferences for optimal variant selection.
    """

    # AI-interpretable design themes for personalization matching
    style_theme: Optional[VariantTheme] = Field(
        None, description="Visual theme for AI-driven style preference matching"
    )
    messaging_tone: Optional[MessagingTone] = Field(
        None, description="Communication tone for behavioral personality matching"
    )

    # Content overrides for A/B testing different messaging approaches
    cta_text: Optional[str] = Field(
        None,
        max_length=100,
        description="Call-to-action text for conversion optimization testing",
    )
    headline: Optional[str] = Field(
        None,
        max_length=200,
        description="Headline text for attention and engagement testing",
    )
    description: Optional[str] = Field(
        None,
        max_length=500,
        description="Description text for information density testing",
    )

    # Extensible configuration for advanced A/B testing scenarios
    custom_overrides: Dict[str, Any] = Field(
        default_factory=dict,
        description="Flexible configuration for complex variant definitions",
    )

    @validator("cta_text", "headline", "description")
    def validate_optional_text_fields(cls, v):
        if v is not None and not v.strip():
            return None
        return v.strip() if v else None


class VariantPerformance(BaseModel):
    """Real-time variant performance metrics for AI optimization decisions.

    Tracks variant effectiveness to inform AI model training and
    dynamic traffic allocation adjustments.
    """

    impressions: int = Field(
        default=0, ge=0, description="Variant display count for reach measurement"
    )
    clicks: int = Field(
        default=0, ge=0, description="Interaction count for engagement measurement"
    )
    conversions: int = Field(
        default=0, ge=0, description="Success count for effectiveness measurement"
    )
    conversion_rate: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Success rate for AI optimization decisions",
    )
    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Statistical confidence for reliable AI recommendations",
    )
    last_updated: int = Field(
        default_factory=lambda: int(time.time()),
        description="Metrics freshness for real-time AI decisions",
    )

    @validator("clicks")
    def validate_clicks_not_exceed_impressions(cls, v, values):
        if "impressions" in values and v > values["impressions"]:
            raise ValueError("Clicks cannot exceed impressions")
        return v

    @validator("conversions")
    def validate_conversions_not_exceed_clicks(cls, v, values):
        if "clicks" in values and v > values["clicks"]:
            raise ValueError("Conversions cannot exceed clicks")
        return v

    @validator("conversion_rate", always=True)
    def calculate_conversion_rate(cls, v, values):
        if "impressions" in values and values["impressions"] > 0:
            conversions = values.get("conversions", 0)
            return conversions / values["impressions"]
        return 0.0


class Variant(BaseModel):
    """A/B testing variant definition with AI-interpretable characteristics.

    Defines test variations with metadata that AI models can use for
    intelligent visitor-variant matching and performance optimization.
    """

    variant_id: str = Field(
        ...,
        min_length=1,
        max_length=10,
        description="Unique variant identifier for tracking and selection",
    )
    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Human-readable variant name for management",
    )
    description: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Variant hypothesis and testing objective",
    )
    config: VariantConfig = Field(
        default_factory=lambda: VariantConfig(),
        description="AI-interpretable variant characteristics",
    )
    performance: VariantPerformance = Field(
        default_factory=VariantPerformance,
        description="Real-time performance metrics for optimization",
    )
    weight: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="AI-adjustable selection probability for dynamic optimization",
    )
    is_control: bool = Field(
        default=False,
        description="Control variant flag for baseline performance comparison",
    )

    @validator("variant_id")
    def validate_variant_id(cls, v):
        if not v.strip():
            raise ValueError("Variant ID cannot be empty")
        return v.strip().upper()

    @validator("name", "description")
    def validate_text_fields(cls, v):
        if not v.strip():
            raise ValueError("Text fields cannot be empty or whitespace only")
        return v.strip()


class Experiment(BaseModel):
    """A/B testing experiment definition for AI-powered variant selection.

    Defines test parameters and objectives that guide AI decision-making
    for personalized variant selection and performance optimization.
    """

    experiment_id: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Unique experiment identifier for tracking and management",
    )
    name: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Human-readable experiment name for organization",
    )
    description: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Experiment purpose and testing rationale",
    )

    # AI optimization objectives
    goal: ExperimentGoal = Field(
        ..., description="Primary success metric that guides AI variant selection"
    )
    hypothesis: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Expected outcome hypothesis for result validation",
    )

    # Targeting parameters for AI personalization
    target_page: Optional[str] = Field(
        None,
        max_length=500,
        description="Page URL pattern for context-aware variant selection",
    )
    target_audience: Optional[str] = Field(
        None,
        max_length=200,
        description="Audience criteria for personalization targeting",
    )

    # Experiment execution configuration
    status: ExperimentStatus = Field(
        default=ExperimentStatus.DRAFT,
        description="Operational status controlling AI participation",
    )
    variants: List[Variant] = Field(
        ...,
        min_items=2,
        max_items=10,
        description="Test variations for AI-driven selection",
    )
    traffic_split: Dict[str, float] = Field(
        default_factory=dict,
        description="Base traffic allocation before AI optimization",
    )

    # Experiment lifecycle metadata
    created_at: int = Field(
        default_factory=lambda: int(time.time()),
        description="Creation timestamp for experiment tracking",
    )
    updated_at: int = Field(
        default_factory=lambda: int(time.time()),
        description="Last modification time for change tracking",
    )
    last_performance_update: int = Field(
        default=0,
        description="Timestamp of last performance metrics calculation for incremental updates",
    )
    created_by: Optional[str] = Field(
        None, max_length=100, description="Creator identifier for access control"
    )
    ttl: Optional[int] = Field(
        None, description="Automatic cleanup TTL for serverless resource management"
    )

    @validator("experiment_id")
    def validate_experiment_id(cls, v):
        if not v.strip():
            raise ValueError("Experiment ID cannot be empty")
        # Ensure IDs are URL-safe
        if not v.replace("-", "").replace("_", "").isalnum():
            raise ValueError(
                "Experiment ID must contain only alphanumeric characters, hyphens, and underscores"
            )
        return v.strip()

    @validator("name", "description", "hypothesis")
    def validate_text_fields(cls, v):
        if not v.strip():
            raise ValueError("Text fields cannot be empty")
        return v.strip()

    @validator("target_page", "target_audience", "created_by")
    def validate_optional_text_fields(cls, v):
        if v is not None and not v.strip():
            return None
        return v.strip() if v else None

    @validator("variants")
    def validate_unique_variant_ids(cls, v):
        variant_ids = [variant.variant_id for variant in v]
        if len(variant_ids) != len(set(variant_ids)):
            raise ValueError("Variant IDs must be unique within an experiment")

        # Ensure at least one control variant
        control_variants = [variant for variant in v if variant.is_control is True]
        if len(control_variants) == 0:
            # Auto-set first variant as control
            v[0].is_control = True
        elif len(control_variants) > 1:
            raise ValueError("Only one variant can be marked as control")

        return v

    @validator("traffic_split", always=True)
    def validate_traffic_split(cls, v, values):
        if "variants" in values and values["variants"]:
            variant_ids = [variant.variant_id for variant in values["variants"]]

            # Auto-generate equal split if not provided
            if not v:
                split_percentage = 1.0 / len(variant_ids)
                v = {variant_id: split_percentage for variant_id in variant_ids}
            else:
                # Validate provided split
                total = sum(v.values())
                if abs(total - 1.0) > 0.01:  # Allow small floating point errors
                    raise ValueError("Traffic split must sum to 1.0")

                # Ensure all variants have split defined
                for variant_id in variant_ids:
                    if variant_id not in v:
                        raise ValueError(
                            f"Traffic split missing for variant {variant_id}"
                        )

        return v

    @validator("updated_at", always=True)
    def set_updated_at(cls, v):
        return int(time.time())

    class Config:
        use_enum_values = True
