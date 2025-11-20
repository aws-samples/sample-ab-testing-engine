"""Variant assignment tracking models for A/B testing analysis."""

import time
import uuid
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, validator


class VariantAssignment(BaseModel):
    """Assignment history record for complete A/B testing audit trail."""

    assignment_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = Field(...)
    experiment_id: str = Field(...)
    variant_id: str = Field(...)

    assigned_at: int = Field(default_factory=lambda: int(time.time()))
    assignment_method: str = Field(default="hash")  # hash, ai, manual
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)

    session_id: Optional[str] = Field(None)
    user_context: Dict[str, Any] = Field(default_factory=dict)
    is_current: bool = Field(default=True)

    @validator("assignment_method")
    def validate_assignment_method(cls, v):
        allowed = ["hash", "ai", "manual", "random"]
        return v if v in allowed else "hash"

    @validator("variant_id", "experiment_id", "user_id")
    def validate_required_ids(cls, v):
        if not v or not v.strip():
            raise ValueError("Required ID cannot be empty")
        return v.strip()
