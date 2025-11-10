"""
Utility functions for data serialization, deserialization, validation, and AI personalization.
Enhanced for AI-powered A/B testing engine with personalization capabilities.
"""

import json
from typing import Type, TypeVar, Dict, Any, List, Optional
from pydantic import BaseModel, ValidationError
from datetime import datetime
import logging

# Type variable for generic model operations
T = TypeVar("T", bound=BaseModel)

logger = logging.getLogger(__name__)


class SerializationError(Exception):
    """Custom exception for serialization errors."""

    pass


class DeserializationError(Exception):
    """Custom exception for deserialization errors."""

    pass


def serialize_model(model: BaseModel, exclude_none: bool = True) -> Dict[str, Any]:
    """
    Serialize a Pydantic model to a dictionary.

    Args:
        model: Pydantic model instance to serialize
        exclude_none: Whether to exclude None values from output

    Returns:
        Dictionary representation of the model

    Raises:
        SerializationError: If serialization fails
    """
    try:
        return model.model_dump(exclude_none=exclude_none, by_alias=True)
    except Exception as e:
        logger.warning(f"Failed to serialize model {type(model).__name__}: {e}")
        raise SerializationError(f"Serialization failed: {e}")


def serialize_model_to_json(
    model: BaseModel, exclude_none: bool = True, indent: Optional[int] = None
) -> str:
    """
    Serialize a Pydantic model to JSON string.

    Args:
        model: Pydantic model instance to serialize
        exclude_none: Whether to exclude None values from output
        indent: JSON indentation level (None for compact)

    Returns:
        JSON string representation of the model

    Raises:
        SerializationError: If serialization fails
    """
    try:
        # Use model_dump_json for Pydantic v2
        return model.model_dump_json(
            exclude_none=exclude_none, by_alias=True, indent=indent
        )
    except Exception as e:
        logger.warning(f"Failed to serialize model {type(model).__name__} to JSON: {e}")
        raise SerializationError(f"JSON serialization failed: {e}")


def deserialize_model(model_class: Type[T], data: Dict[str, Any]) -> T:
    """
    Deserialize a dictionary to a Pydantic model.

    Args:
        model_class: Pydantic model class to deserialize to
        data: Dictionary data to deserialize

    Returns:
        Instance of the specified model class

    Raises:
        DeserializationError: If deserialization or validation fails
    """
    try:
        return model_class(**data)
    except ValidationError as e:
        logger.warning(f"Validation failed for {model_class.__name__}: {e}")
        raise DeserializationError(f"Validation failed: {e}")
    except Exception as e:
        logger.warning(f"Failed to deserialize to {model_class.__name__}: {e}")
        raise DeserializationError(f"Deserialization failed: {e}")


def deserialize_model_from_json(model_class: Type[T], json_str: str) -> T:
    """
    Deserialize a JSON string to a Pydantic model.

    Args:
        model_class: Pydantic model class to deserialize to
        json_str: JSON string to deserialize

    Returns:
        Instance of the specified model class

    Raises:
        DeserializationError: If deserialization or validation fails
    """
    try:
        return model_class.model_validate_json(json_str)
    except ValidationError as e:
        logger.warning(f"Validation failed for {model_class.__name__}: {e}")
        raise DeserializationError(f"Validation failed: {e}")
    except json.JSONDecodeError as e:
        logger.warning(f"Invalid JSON format: {e}")
        raise DeserializationError(f"Invalid JSON: {e}")
    except Exception as e:
        logger.warning(f"Failed to deserialize JSON to {model_class.__name__}: {e}")
        raise DeserializationError(f"JSON deserialization failed: {e}")


def serialize_model_list(
    models: List[BaseModel], exclude_none: bool = True
) -> List[Dict[str, Any]]:
    """
    Serialize a list of Pydantic models to a list of dictionaries.

    Args:
        models: List of Pydantic model instances
        exclude_none: Whether to exclude None values from output

    Returns:
        List of dictionary representations

    Raises:
        SerializationError: If serialization fails
    """
    try:
        return [serialize_model(model, exclude_none) for model in models]
    except Exception as e:
        logger.warning(f"Failed to serialize model list: {e}")
        raise SerializationError(f"List serialization failed: {e}")


def deserialize_model_list(
    model_class: Type[T], data_list: List[Dict[str, Any]]
) -> List[T]:
    """
    Deserialize a list of dictionaries to a list of Pydantic models.

    Args:
        model_class: Pydantic model class to deserialize to
        data_list: List of dictionaries to deserialize

    Returns:
        List of model instances

    Raises:
        DeserializationError: If deserialization fails
    """
    try:
        return [deserialize_model(model_class, data) for data in data_list]
    except Exception as e:
        logger.warning(f"Failed to deserialize model list: {e}")
        raise DeserializationError(f"List deserialization failed: {e}")


def validate_model_data(
    model_class: Type[T], data: Dict[str, Any]
) -> Dict[str, List[str]]:
    """
    Validate data against a Pydantic model without creating an instance.

    Args:
        model_class: Pydantic model class to validate against
        data: Data to validate

    Returns:
        Dictionary of validation errors (empty if valid)
    """
    try:
        model_class(**data)
        return {}
    except ValidationError as e:
        errors = {}
        for error in e.errors():
            field = ".".join(str(loc) for loc in error["loc"])
            if field not in errors:
                errors[field] = []
            errors[field].append(error["msg"])
        return errors


def sanitize_for_dynamodb(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Sanitize data for DynamoDB storage by handling None values and empty strings.

    Args:
        data: Dictionary to sanitize

    Returns:
        Sanitized dictionary suitable for DynamoDB
    """

    def _sanitize_value(value: Any) -> Any:
        if value is None:
            return None
        elif isinstance(value, str) and value == "":
            return None  # DynamoDB doesn't store empty strings
        elif isinstance(value, dict):
            return {
                k: _sanitize_value(v)
                for k, v in value.items()
                if _sanitize_value(v) is not None
            }
        elif isinstance(value, list):
            return [
                _sanitize_value(item)
                for item in value
                if _sanitize_value(item) is not None
            ]
        else:
            return value

    return {
        k: _sanitize_value(v) for k, v in data.items() if _sanitize_value(v) is not None
    }


def convert_timestamps_to_iso(
    data: Dict[str, Any], timestamp_fields: List[str]
) -> Dict[str, Any]:
    """
    Convert Unix timestamps to ISO format strings for better readability.

    Args:
        data: Dictionary containing timestamp fields
        timestamp_fields: List of field names that contain timestamps

    Returns:
        Dictionary with converted timestamps
    """
    result = data.copy()
    for field in timestamp_fields:
        if field in result and isinstance(result[field], (int, float)):
            try:
                result[f"{field}_iso"] = datetime.fromtimestamp(
                    result[field]
                ).isoformat()
            except (ValueError, OSError):
                logger.warning(
                    f"Invalid timestamp value for field {field}: {result[field]}"
                )
    return result


def merge_user_context(
    base_context: Dict[str, Any], updates: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Merge user context updates with base context, handling nested objects properly.

    Args:
        base_context: Base user context dictionary
        updates: Context updates to merge

    Returns:
        Merged context dictionary
    """
    result = base_context.copy()

    for key, value in updates.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            # Recursively merge nested dictionaries
            result[key] = merge_user_context(result[key], value)
        else:
            result[key] = value

    return result


def extract_model_summary(
    model: BaseModel, summary_fields: List[str]
) -> Dict[str, Any]:
    """
    Extract a summary of key fields from a model for logging or caching.

    Args:
        model: Pydantic model instance
        summary_fields: List of field names to include in summary

    Returns:
        Dictionary containing only the specified fields
    """
    model_dict = serialize_model(model)
    return {
        field: model_dict.get(field) for field in summary_fields if field in model_dict
    }


def create_cross_reference_map(models: List[BaseModel]) -> Dict[str, List[str]]:
    """
    Create a map of cross-references between models based on ID fields.

    Args:
        models: List of model instances to analyze

    Returns:
        Dictionary mapping model types to their referenced IDs
    """
    cross_refs = {}

    for model in models:
        model_type = type(model).__name__
        model_dict = serialize_model(model)

        # Find ID fields that reference other models
        id_fields = [
            key for key in model_dict.keys() if key.endswith("_id") and key != "id"
        ]
        cross_refs[model_type] = id_fields

    return cross_refs


def validate_model_consistency(models: Dict[str, BaseModel]) -> List[str]:
    """
    Validate consistency between related models.

    Args:
        models: Dictionary of model name to model instance

    Returns:
        List of consistency issues found
    """
    issues = []

    # Check for common timestamp fields
    timestamp_fields = ["timestamp", "created_at", "updated_at", "last_updated"]

    for model_name, model in models.items():
        model_dict = serialize_model(model)

        # Check timestamp consistency
        for field in timestamp_fields:
            if field in model_dict:
                value = model_dict[field]
                if not isinstance(value, int) or value <= 0:
                    issues.append(
                        f"{model_name}.{field} should be a positive integer timestamp"
                    )

    return issues


def calculate_user_similarity(
    profile1: Dict[str, Any], profile2: Dict[str, Any]
) -> float:
    """
    Calculate similarity score between two user profiles for collaborative filtering.

    Args:
        profile1: First user profile dictionary
        profile2: Second user profile dictionary

    Returns:
        Similarity score between 0.0 and 1.0
    """
    # Behavioral signals to compare
    behavioral_fields = [
        "engagement_score",
        "conversion_likelihood",
        "cta_responsiveness",
        "reading_depth",
        "social_proof_sensitivity",
        "urgency_sensitivity",
    ]

    similarities = []

    for field in behavioral_fields:
        if field in profile1 and field in profile2:
            val1 = profile1[field]
            val2 = profile2[field]

            if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
                # Calculate similarity as 1 - normalized difference
                diff = abs(val1 - val2)
                similarity = 1.0 - min(diff, 1.0)
                similarities.append(similarity)

    # Categorical fields comparison
    categorical_fields = [
        "interaction_style",
        "attention_span",
        "visual_preference",
        "device_type",
    ]

    for field in categorical_fields:
        if field in profile1 and field in profile2:
            if profile1[field] == profile2[field]:
                similarities.append(1.0)
            else:
                similarities.append(0.0)

    # Content preferences overlap
    if "content_preferences" in profile1 and "content_preferences" in profile2:
        prefs1 = set(profile1["content_preferences"])
        prefs2 = set(profile2["content_preferences"])

        if prefs1 or prefs2:
            overlap = len(prefs1.intersection(prefs2))
            total = len(prefs1.union(prefs2))
            similarities.append(overlap / total if total > 0 else 0.0)

    return sum(similarities) / len(similarities) if similarities else 0.0


def extract_personalization_features(user_context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract key features from user context for AI personalization decisions.

    Args:
        user_context: User context dictionary

    Returns:
        Dictionary of extracted features for AI models
    """
    features = {}

    # Device and session features
    features["is_mobile"] = user_context.get("is_mobile", False)
    features["device_type"] = user_context.get("device_type", "desktop")

    # Session context features
    session = user_context.get("current_session", {})
    features["referrer_type"] = session.get("referrer_type", "direct")
    features["previous_variants_count"] = len(session.get("previous_variants", []))

    # Temporal features
    features["timestamp"] = user_context.get("timestamp", 0)

    return features


def generate_variant_recommendation_reasoning(
    selected_variant: str,
    user_profile: Dict[str, Any],
    similar_users: List[Dict[str, Any]],
    confidence: float,
) -> str:
    """
    Generate human-readable reasoning for variant recommendation.

    Args:
        selected_variant: The selected variant ID
        user_profile: User's behavioral profile
        similar_users: List of similar user profiles
        confidence: Confidence score of the recommendation

    Returns:
        Human-readable explanation string
    """
    reasons = []

    # Profile-based reasoning
    engagement = user_profile.get("engagement_score", 0.5)
    if engagement > 0.7:
        reasons.append("high engagement user")
    elif engagement < 0.3:
        reasons.append("low engagement user")

    conversion_likelihood = user_profile.get("conversion_likelihood", 0.5)
    if conversion_likelihood > 0.7:
        reasons.append("high conversion probability")

    # Similar users reasoning
    if similar_users:
        avg_performance = sum(
            u.get("variant_performance", {}).get(selected_variant, 0)
            for u in similar_users
        ) / len(similar_users)
        if avg_performance > 0.6:
            reasons.append(f"performed well for {len(similar_users)} similar users")

    # Device-based reasoning
    device_type = user_profile.get("device_type", "desktop")
    if device_type == "mobile":
        reasons.append("optimized for mobile experience")

    # Confidence-based reasoning
    if confidence > 0.8:
        confidence_desc = "high confidence"
    elif confidence > 0.6:
        confidence_desc = "moderate confidence"
    else:
        confidence_desc = "low confidence"

    base_reason = f"Selected variant {selected_variant} with {confidence_desc}"

    if reasons:
        return f"{base_reason} based on: {', '.join(reasons)}"
    else:
        return f"{base_reason} using default selection logic"


def validate_personalization_profile(profile_data: Dict[str, Any]) -> List[str]:
    """
    Validate personalization profile data for consistency and completeness.

    Args:
        profile_data: Personalization profile dictionary

    Returns:
        List of validation issues found
    """
    issues = []

    # Required fields
    required_fields = ["user_id", "engagement_score", "conversion_likelihood"]
    for field in required_fields:
        if field not in profile_data:
            issues.append(f"Missing required field: {field}")

    # Score validation
    score_fields = [
        "engagement_score",
        "conversion_likelihood",
        "cta_responsiveness",
        "reading_depth",
        "social_proof_sensitivity",
        "urgency_sensitivity",
        "confidence_score",
    ]

    for field in score_fields:
        if field in profile_data:
            value = profile_data[field]
            if not isinstance(value, (int, float)) or value < 0.0 or value > 1.0:
                issues.append(f"{field} must be a number between 0.0 and 1.0")

    # List size validation
    list_fields = {
        "content_preferences": 10,
        "successful_variants": 20,
        "similar_user_ids": 10,
    }

    for field, max_size in list_fields.items():
        if field in profile_data:
            value = profile_data[field]
            if isinstance(value, list) and len(value) > max_size:
                issues.append(f"{field} cannot exceed {max_size} items")

    return issues


def create_similarity_cluster_id(profile: Dict[str, Any]) -> str:
    """
    Generate a cluster ID based on user behavioral characteristics.

    Args:
        profile: User profile dictionary

    Returns:
        Cluster ID string for grouping similar users
    """
    # Create cluster based on key behavioral dimensions
    engagement_bucket = "high" if profile.get("engagement_score", 0.5) > 0.7 else "low"
    conversion_bucket = (
        "high" if profile.get("conversion_likelihood", 0.5) > 0.7 else "low"
    )
    device_type = profile.get("device_type", "desktop")
    interaction_style = profile.get("interaction_style", "standard")

    return f"{engagement_bucket}_{conversion_bucket}_{device_type}_{interaction_style}"


def optimize_variant_weights(
    variant_performance: Dict[str, Dict[str, Any]],
) -> Dict[str, float]:
    """
    Calculate optimized weights for variants based on performance data.

    Args:
        variant_performance: Dictionary mapping variant IDs to performance metrics

    Returns:
        Dictionary mapping variant IDs to optimized weights
    """
    if not variant_performance:
        return {}

    # Calculate performance scores
    scores = {}
    for variant_id, metrics in variant_performance.items():
        conversion_rate = metrics.get("conversion_rate", 0.0)
        confidence = metrics.get("confidence", 0.0)
        impressions = metrics.get("impressions", 0)

        # Weight by conversion rate, confidence, and sample size
        sample_weight = min(impressions / 1000.0, 1.0)  # Cap at 1000 impressions
        score = conversion_rate * confidence * (0.5 + 0.5 * sample_weight)
        scores[variant_id] = score

    # Normalize to weights
    total_score = sum(scores.values())
    if total_score == 0:
        # Equal weights if no performance data
        equal_weight = 1.0 / len(variant_performance)
        return {variant_id: equal_weight for variant_id in variant_performance.keys()}

    return {variant_id: score / total_score for variant_id, score in scores.items()}
