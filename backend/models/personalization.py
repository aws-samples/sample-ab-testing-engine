"""
AI personalization models for serverless A/B testing engine.
Captures visitor behavioral patterns and preferences to enable intelligent
variant selection using Amazon Bedrock and collaborative filtering.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
import time
import uuid


def _get_current_timestamp() -> int:
    """Get current Unix timestamp."""
    return int(time.time())


def _generate_uuid() -> str:
    """Generate a new UUID string."""
    return str(uuid.uuid4())


class PersonalizationProfile(BaseModel):
    """Visitor behavioral profile for AI-driven A/B testing variant selection.

    Stores learned behavioral patterns and preferences that enable the AI engine
    to predict which content variants will be most effective for each visitor.
    Used by Amazon Bedrock models to make intelligent personalization decisions.
    """

    user_id: str = Field(
        ..., min_length=1, max_length=100, description="User identifier"
    )

    # Behavioral signals that drive AI variant selection
    engagement_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Visitor engagement level affects content complexity variants",
    )
    content_preferences: List[str] = Field(
        default_factory=list,
        description="Preferred topics influence content variant selection",
    )
    interaction_style: str = Field(
        default="standard",
        description="UI interaction preference drives layout variant selection",
    )

    # Conversion optimization signals for A/B testing
    conversion_likelihood: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Conversion probability influences CTA variant selection",
    )
    attention_span: str = Field(
        default="medium",
        description="Attention span determines content length variants",
    )
    visual_preference: str = Field(
        default="balanced",
        description="Visual style preference drives design variant selection",
    )
    cta_responsiveness: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="CTA response rate influences button variant selection",
    )

    # Psychological triggers for personalized messaging variants
    reading_depth: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Reading behavior influences content depth variants",
    )
    social_proof_sensitivity: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Social proof response drives testimonial variant selection",
    )
    urgency_sensitivity: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Urgency response influences time-sensitive variant selection",
    )

    # Device and usage context for responsive variants
    device_type: str = Field(
        default="desktop",
        description="Primary device influences responsive variant selection",
    )
    visit_frequency: str = Field(
        default="new",
        description="Visit pattern affects onboarding vs returning user variants",
    )
    preferred_content_length: str = Field(
        default="medium",
        description="Content length preference drives article variant selection",
    )

    # Collaborative filtering for similarity-based recommendations
    similarity_cluster: str = Field(
        default="default_cluster",
        description="Behavioral cluster ID for group-based variant recommendations",
    )
    similar_user_ids: List[str] = Field(
        default_factory=list,
        description="Similar visitor IDs for collaborative filtering",
    )

    # Current variant assignments for active experiments
    current_assignments: Dict[str, str] = Field(
        default_factory=dict,
        description="experiment_id -> variant_id mapping for active assignments",
    )
    assignment_timestamps: Dict[str, int] = Field(
        default_factory=dict,
        description="experiment_id -> assignment_timestamp mapping",
    )
    assignment_methods: Dict[str, str] = Field(
        default_factory=dict,
        description="experiment_id -> assignment_method (hash/ai) mapping",
    )

    # Performance tracking and optimization
    successful_variants: List[str] = Field(
        default_factory=list,
        description="High-performing variants for this visitor profile",
    )
    variant_performance: Dict[str, float] = Field(
        default_factory=dict, description="Conversion rates by variant for optimization"
    )
    last_updated: int = Field(
        default_factory=_get_current_timestamp,
        description="Profile freshness for AI model decisions",
    )
    confidence_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="AI confidence in profile accuracy for variant selection",
    )

    # AI learning history for tracking profile updates
    ai_learning_history: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="History of AI-driven profile updates for tracking learning progress",
    )

    @validator("user_id")
    def validate_user_id(cls, v):
        if not v.strip():
            raise ValueError("User ID cannot be empty")
        return v.strip()

    @validator("content_preferences")
    def validate_content_preferences(cls, v):
        # Limit to 10 categories for simplicity
        if len(v) > 10:
            return v[:10]
        return v

    @validator("successful_variants")
    def validate_successful_variants(cls, v):
        # Keep only last 20 successful variants
        if len(v) > 20:
            return v[-20:]
        return v

    @validator("variant_performance")
    def validate_variant_performance(cls, v):
        # Limit to 50 variants and ensure scores are valid
        if len(v) > 50:
            # Keep top 50 performing variants
            sorted_variants = sorted(v.items(), key=lambda x: x[1], reverse=True)[:50]
            return dict(sorted_variants)

        # Validate scores are between 0 and 1
        for variant, score in v.items():
            if not isinstance(score, (int, float)) or score < 0.0 or score > 1.0:
                v[variant] = max(0.0, min(1.0, float(score)))
        return v

    @validator(
        "interaction_style",
        "attention_span",
        "visual_preference",
        "preferred_content_length",
    )
    def validate_enum_fields(cls, v):
        return v.strip().lower() if v else "standard"

    @validator("similar_user_ids")
    def validate_similar_user_ids(cls, v):
        # Keep only top 10 similar users for simplicity
        if len(v) > 10:
            return v[:10]
        return v

    @validator("ai_learning_history")
    def validate_ai_learning_history(cls, v):
        # Keep only last 50 AI learning updates to prevent unbounded growth
        if len(v) > 50:
            return v[-50:]
        return v


class SessionContext(BaseModel):
    """Real-time session context for immediate A/B testing decisions.

    Captures current visitor session state to inform AI variant selection.
    Used alongside behavioral profiles to make context-aware personalization decisions.
    """

    session_duration: int = Field(
        default=0,
        ge=0,
        description="Session length influences content complexity variant selection",
    )
    pages_visited: int = Field(
        default=0,
        ge=0,
        description="Page depth indicates engagement level for variant selection",
    )
    current_intent: str = Field(
        default="browsing",
        description="Visitor intent (browsing/researching/converting) drives variant strategy",
    )
    referrer_type: Optional[str] = Field(
        None, description="Traffic source affects landing page variant selection"
    )

    # Temporal and device context for variant optimization
    time_of_day: int = Field(
        default=12,
        ge=0,
        le=23,
        description="Time context influences urgency variant selection",
    )
    is_mobile: bool = Field(
        default=False, description="Mobile context drives responsive variant selection"
    )
    scroll_depth: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Scroll behavior indicates content engagement for variant tuning",
    )
    engagement_signals: List[str] = Field(
        default_factory=list,
        description="Real-time engagement events for immediate variant adjustment",
    )

    @validator("current_intent")
    def validate_current_intent(cls, v):
        return v.strip() if v else "browsing"

    @validator("engagement_signals")
    def validate_engagement_signals(cls, v):
        # Keep only last 10 signals
        if len(v) > 10:
            return v[-10:]
        return v


class PersonalizationEvent(BaseModel):
    """A/B testing event tracking for performance measurement.

    Records each variant display and outcome to train AI models and optimize
    future variant selection decisions. Essential for measuring A/B test effectiveness.
    """

    event_id: str = Field(
        default_factory=_generate_uuid,
        description="Unique event ID for tracking A/B test results",
    )
    timestamp: int = Field(
        default_factory=_get_current_timestamp,
        description="Event time for temporal analysis and reporting",
    )
    variant_shown: str = Field(
        ..., description="Variant ID displayed to visitor for performance tracking"
    )
    outcome: Optional[str] = Field(
        None, description="Visitor action result (conversion, bounce, engagement)"
    )
    confidence: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="AI confidence in variant selection for model improvement",
    )

    @validator("variant_shown")
    def validate_variant_shown(cls, v):
        return v.strip() if v else "default"


class PersonalizationDecision(BaseModel):
    """AI-powered variant selection decision with reasoning.

    Captures the AI engine's decision process for selecting content variants,
    including confidence scores and reasoning factors for transparency and debugging.
    """

    user_id: str = Field(
        ..., description="Visitor ID for tracking decision effectiveness"
    )
    selected_variant: str = Field(..., description="AI-selected variant ID for display")
    confidence_score: float = Field(
        ..., ge=0.0, le=1.0, description="AI confidence in variant selection accuracy"
    )
    reasoning_factors: List[str] = Field(
        default_factory=list,
        description="Key behavioral factors that influenced AI decision",
    )
    alternative_variants: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Other variants considered with their AI scores",
    )
    decision_timestamp: int = Field(
        default_factory=_get_current_timestamp,
        description="Decision time for performance analysis",
    )

    @validator("reasoning_factors")
    def validate_reasoning_factors(cls, v):
        # Keep top 5 most important factors
        if len(v) > 5:
            return v[:5]
        return v

    @validator("alternative_variants")
    def validate_alternative_variants(cls, v):
        # Keep top 3 alternatives
        if len(v) > 3:
            return v[:3]
        return v


class SimilarUser(BaseModel):
    """Similar visitor profile for collaborative filtering recommendations.

    Represents a visitor with similar behavioral patterns, used to recommend
    variants that performed well for similar visitors. Core component of
    collaborative filtering algorithm.
    """

    user_id: str = Field(
        ..., description="Similar visitor ID for collaborative filtering"
    )
    similarity_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Behavioral similarity score for recommendation weighting",
    )
    shared_characteristics: List[str] = Field(
        default_factory=list,
        description="Common behavioral traits for similarity explanation",
    )

    # Performance metrics for variant recommendations
    conversion_rate: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Overall conversion rate for recommendation confidence",
    )
    successful_variants: List[str] = Field(
        default_factory=list,
        description="High-performing variants for this similar visitor",
    )
    variant_conversion_rates: Dict[str, float] = Field(
        default_factory=dict,
        description="Variant-specific conversion rates for recommendations",
    )

    # Behavioral alignment for similarity validation
    engagement_score: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Engagement level for behavioral similarity matching",
    )
    interaction_style: str = Field(
        default="standard",
        description="Interaction preference for UI variant alignment",
    )

    @validator("shared_characteristics", "successful_variants")
    def validate_lists(cls, v):
        if len(v) > 10:
            return v[:10]
        return v

    @validator("variant_conversion_rates")
    def validate_variant_conversion_rates(cls, v):
        # Ensure all rates are valid percentages
        for variant, rate in v.items():
            if not isinstance(rate, (int, float)) or rate < 0.0 or rate > 1.0:
                v[variant] = max(0.0, min(1.0, float(rate)))
        return v


class SimilarityRecommendation(BaseModel):
    """Collaborative filtering recommendation for variant selection.

    AI-generated recommendation based on analysis of similar visitors' behavior
    and variant performance. Provides explainable recommendations with supporting data.
    """

    target_user_id: str = Field(
        ...,
        description="Visitor ID receiving the collaborative filtering recommendation",
    )
    recommended_variant: str = Field(
        ..., description="AI-recommended variant based on similar visitor analysis"
    )
    confidence_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Recommendation confidence based on similar visitor data quality",
    )

    # Collaborative filtering evidence
    similar_users_count: int = Field(
        default=0, description="Number of similar visitors analyzed for recommendation"
    )
    avg_conversion_rate: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Average conversion rate of recommended variant among similar visitors",
    )
    top_similar_users: List[SimilarUser] = Field(
        default_factory=list,
        description="Most similar visitors who influenced this recommendation",
    )

    # Explainable AI reasoning
    similarity_factors: List[str] = Field(
        default_factory=list,
        description="Key behavioral factors that determined visitor similarity",
    )
    recommendation_reasoning: str = Field(
        default="",
        description="Human-readable explanation of why this variant was recommended",
    )

    @validator("top_similar_users")
    def validate_top_similar_users(cls, v):
        # Keep only top 5 most similar users
        if len(v) > 5:
            return sorted(v, key=lambda x: x.similarity_score, reverse=True)[:5]
        return v

    @validator("similarity_factors")
    def validate_similarity_factors(cls, v):
        if len(v) > 5:
            return v[:5]
        return v
