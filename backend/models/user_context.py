"""
User context models for AI-powered A/B testing engine.
Captures real-time visitor context to inform AI variant selection decisions.
"""

from typing import List, Optional
from pydantic import BaseModel, Field, validator
import time


def _get_current_timestamp() -> int:
    """Get current Unix timestamp."""
    return int(time.time())


# Focus on essential real-time context for immediate A/B testing decisions


class SessionData(BaseModel):
    """Real-time session context for A/B testing variant selection.

    Provides immediate context about the visitor's current session to help AI
    make informed decisions about which content variant to display.
    """

    current_page: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Current page URL for context-aware variant selection",
    )
    referrer_type: Optional[str] = Field(
        None,
        max_length=50,
        description="Traffic source (organic, social, direct, paid) affects variant strategy",
    )
    previous_variants: List[str] = Field(
        default_factory=list,
        description="Variants shown this session to prevent repetition",
    )

    @validator("current_page")
    def validate_current_page(cls, v):
        if not v.strip():
            raise ValueError("Current page cannot be empty")
        return v.strip()

    @validator("referrer_type")
    def validate_referrer_type(cls, v):
        if v is not None and not v.strip():
            return None
        return v.strip() if v else None

    @validator("previous_variants")
    def validate_previous_variants_limit(cls, v):
        # Keep only last 10 variants for this session
        if len(v) > 10:
            return v[-10:]
        return v


class UserContext(BaseModel):
    """Complete visitor context for AI-powered A/B testing decisions.

    Aggregates real-time visitor information needed by the AI engine to select
    the most appropriate content variant. Combines session data with device
    context and links to behavioral personalization profiles.
    """

    user_id: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Unique visitor identifier for tracking across sessions",
    )
    session_id: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Current session ID for variant consistency",
    )

    # Device context for responsive variant selection
    device_type: str = Field(
        default="desktop",
        description="Device category affects layout and interaction variants",
    )
    is_mobile: bool = Field(
        default=False, description="Mobile flag for quick responsive variant decisions"
    )
    current_session: SessionData = Field(
        ..., description="Real-time session context for variant selection"
    )
    timestamp: int = Field(
        default_factory=_get_current_timestamp,
        description="Request timestamp for temporal analysis",
    )

    # AI personalization integration
    personalization_profile_id: Optional[str] = Field(
        None,
        max_length=100,
        description="Links to behavioral profile for AI-driven variant selection",
    )
    personalization_enabled: bool = Field(
        default=True,
        description="Controls whether AI personalization is active for this visitor",
    )

    @validator("user_id", "session_id")
    def validate_ids(cls, v):
        if not v.strip():
            raise ValueError("User ID and Session ID cannot be empty")
        # Ensure IDs are safe for storage and URLs
        if not v.replace("-", "").replace("_", "").isalnum():
            raise ValueError(
                "IDs must contain only alphanumeric characters, hyphens, and underscores"
            )
        return v.strip()

    @validator("personalization_profile_id")
    def validate_optional_ids(cls, v):
        if v is not None:
            if not v.strip():
                return None
            # Ensure IDs are safe for storage and URLs
            if not v.replace("-", "").replace("_", "").isalnum():
                raise ValueError(
                    "IDs must contain only alphanumeric characters, hyphens, and underscores"
                )
            return v.strip()
        return v

    @validator("device_type")
    def validate_device_type(cls, v):
        valid_types = ["desktop", "mobile", "tablet"]
        if v.lower() not in valid_types:
            return "desktop"  # Default fallback
        return v.lower()
