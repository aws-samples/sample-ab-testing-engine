# Core data models for AI-powered A/B testing engine

from .experiment import (
    ExperimentStatus,
    ExperimentGoal,
    VariantTheme,
    MessagingTone,
    VariantConfig,
    VariantPerformance,
    Variant,
    Experiment,
)

from .user_context import (
    SessionData,
    UserContext,
)

from .events import (
    EventType,
    ClickPosition,
    EventContext,
    InteractionEvent,
    EventBatch,
    ConversionEvent,
    PageViewEvent,
)

from .personalization import (
    PersonalizationProfile,
    SessionContext,
    PersonalizationEvent,
    PersonalizationDecision,
    SimilarUser,
    SimilarityRecommendation,
)

from .assignment import (
    VariantAssignment,
)

from .api_models import (
    VariantSelectionRequest,
    VariantSelectionResponse,
    EventRequest,
    EventResponse,
    ExperimentCreateRequest,
    ExperimentResponse,
    PersonalizationOutcomeRequest,
)

from .utils import (
    SerializationError,
    DeserializationError,
    serialize_model,
    serialize_model_to_json,
    deserialize_model,
    deserialize_model_from_json,
    serialize_model_list,
    deserialize_model_list,
    validate_model_data,
    sanitize_for_dynamodb,
    convert_timestamps_to_iso,
    merge_user_context,
    extract_model_summary,
    create_cross_reference_map,
    validate_model_consistency,
    calculate_user_similarity,
    extract_personalization_features,
    generate_variant_recommendation_reasoning,
    validate_personalization_profile,
    create_similarity_cluster_id,
    optimize_variant_weights,
)


__all__ = [
    # API models
    "VariantSelectionRequest",
    "VariantSelectionResponse",
    "EventRequest",
    "EventResponse",
    "ExperimentCreateRequest",
    "ExperimentResponse",
    # Experiment models
    "ExperimentStatus",
    "ExperimentGoal",
    "VariantTheme",
    "MessagingTone",
    "VariantConfig",
    "VariantPerformance",
    "Variant",
    "Experiment",
    # User context models
    "SessionData",
    "UserContext",
    # Event models
    "EventType",
    "ClickPosition",
    "EventContext",
    "InteractionEvent",
    "EventBatch",
    "ConversionEvent",
    "PageViewEvent",
    # Personalization models
    "PersonalizationProfile",
    "SessionContext",
    "PersonalizationEvent",
    "PersonalizationDecision",
    "SimilarUser",
    "SimilarityRecommendation",
    # Assignment models
    "VariantAssignment",
    # API models
    "VariantSelectionRequest",
    "VariantSelectionResponse",
    "EventRequest",
    "EventResponse",
    "ExperimentCreateRequest",
    "ExperimentResponse",
    "PersonalizationOutcomeRequest",
    # Utility functions
    "SerializationError",
    "DeserializationError",
    "serialize_model",
    "serialize_model_to_json",
    "deserialize_model",
    "deserialize_model_from_json",
    "serialize_model_list",
    "deserialize_model_list",
    "validate_model_data",
    "sanitize_for_dynamodb",
    "convert_timestamps_to_iso",
    "merge_user_context",
    "extract_model_summary",
    "create_cross_reference_map",
    "validate_model_consistency",
    "calculate_user_similarity",
    "extract_personalization_features",
    "generate_variant_recommendation_reasoning",
    "validate_personalization_profile",
    "create_similarity_cluster_id",
    "optimize_variant_weights",
]
