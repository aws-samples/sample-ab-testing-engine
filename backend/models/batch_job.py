"""
Batch Job Models for tracking long-running operations.
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
import uuid
from decimal import Decimal


class BatchJobStatus(str, Enum):
    """Status of a batch job."""

    PENDING = "pending"
    STARTED = "started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class BatchJobType(str, Enum):
    """Type of batch job."""

    PROFILE_UPDATE = "profile_update"
    EXPERIMENT_ANALYSIS = "experiment_analysis"
    DATA_EXPORT = "data_export"


class UserJobResult(BaseModel):
    """Result for a single user in a batch job."""

    user_id: str
    status: str  # "completed", "failed", "pending"
    updated: bool = False
    updates_applied: Dict[str, Any] = Field(default_factory=dict)
    confidence: float = 0.0
    events_analyzed: int = 0
    ai_enhanced: bool = False
    error: Optional[str] = None
    processed_at: Optional[datetime] = None


class BatchJob(BaseModel):
    """Batch job tracking model."""

    job_id: str = Field(default_factory=lambda: f"batch_{uuid.uuid4().hex[:8]}")
    job_type: BatchJobType
    status: BatchJobStatus = BatchJobStatus.PENDING

    # Job parameters
    user_ids: List[str]
    parameters: Dict[str, Any] = Field(default_factory=dict)

    # Progress tracking
    total_users: int = 0
    completed: int = 0
    failed: int = 0
    remaining: int = 0
    progress_percentage: float = 0.0

    # Results
    user_results: Dict[str, UserJobResult] = Field(default_factory=dict)

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Metadata
    created_by: Optional[str] = None
    error_message: Optional[str] = None

    def __init__(self, **data):
        super().__init__(**data)
        self.total_users = len(self.user_ids)
        self.remaining = self.total_users

        # Initialize user results
        for user_id in self.user_ids:
            self.user_results[user_id] = UserJobResult(
                user_id=user_id, status="pending"
            )

    def start_job(self):
        """Mark job as started."""
        self.status = BatchJobStatus.STARTED
        self.started_at = datetime.utcnow()

    def update_user_result(self, user_id: str, result: Dict[str, Any]):
        """Update result for a specific user."""
        if user_id not in self.user_results:
            return

        user_result = self.user_results[user_id]

        # Update user result
        user_result.updated = result.get("updated", False)
        user_result.updates_applied = result.get("updates_applied", {})
        user_result.confidence = result.get("confidence", 0.0)
        user_result.events_analyzed = result.get("events_analyzed", 0)
        user_result.ai_enhanced = result.get("ai_enhanced", False)
        user_result.error = result.get("error")
        user_result.processed_at = datetime.utcnow()

        # Update status
        if result.get("error"):
            user_result.status = "failed"
            self.failed += 1
        else:
            user_result.status = "completed"
            self.completed += 1

        # Update remaining count
        self.remaining = self.total_users - self.completed - self.failed

        # Update progress percentage (safe division to prevent division by zero)
        if self.total_users > 0:
            self.progress_percentage = (
                (self.completed + self.failed) / self.total_users
            ) * 100
        else:
            self.progress_percentage = 0.0

        # Update job status
        if self.remaining == 0:
            self.status = BatchJobStatus.COMPLETED
            self.completed_at = datetime.utcnow()
        elif self.status == BatchJobStatus.STARTED:
            self.status = BatchJobStatus.IN_PROGRESS

    def fail_job(self, error_message: str):
        """Mark job as failed."""
        self.status = BatchJobStatus.FAILED
        self.error_message = error_message
        self.completed_at = datetime.utcnow()

    def get_summary(self) -> Dict[str, Any]:
        """Get job summary."""
        return {
            "job_id": self.job_id,
            "job_type": self.job_type,
            "status": self.status,
            "total_users": self.total_users,
            "completed": self.completed,
            "failed": self.failed,
            "remaining": self.remaining,
            "progress_percentage": round(self.progress_percentage, 1),
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": (
                self.completed_at.isoformat() if self.completed_at else None
            ),
            "error_message": self.error_message,
        }

    def get_detailed_results(self) -> Dict[str, Any]:
        """Get detailed results including per-user data."""
        summary = self.get_summary()
        summary["user_results"] = {
            user_id: {
                "user_id": result.user_id,
                "status": result.status,
                "updated": result.updated,
                "updates_applied": result.updates_applied,
                "confidence": result.confidence,
                "events_analyzed": result.events_analyzed,
                "ai_enhanced": result.ai_enhanced,
                "error": result.error,
                "processed_at": (
                    result.processed_at.isoformat() if result.processed_at else None
                ),
            }
            for user_id, result in self.user_results.items()
        }
        return summary

    def to_dynamodb_item(self) -> Dict[str, Any]:
        """Convert BatchJob to DynamoDB item format."""
        # Convert datetime objects to timestamps for DynamoDB
        item = {
            "job_id": self.job_id,
            "job_type": self.job_type.value,
            "status": self.status.value,
            "user_ids": self.user_ids,
            "parameters": self.parameters,
            "total_users": self.total_users,
            "completed": self.completed,
            "failed": self.failed,
            "remaining": self.remaining,
            "progress_percentage": Decimal(str(self.progress_percentage)),
            "created_at": Decimal(str(self.created_at.timestamp())),
            "created_by": self.created_by,
            "error_message": self.error_message,
        }

        # Add optional timestamps
        if self.started_at:
            item["started_at"] = Decimal(str(self.started_at.timestamp()))
        if self.completed_at:
            item["completed_at"] = Decimal(str(self.completed_at.timestamp()))

        # Convert user results to DynamoDB format
        user_results_dict = {}
        for user_id, result in self.user_results.items():
            # Convert nested float values in updates_applied to Decimal
            updates_applied_decimal = {}
            for key, value in result.updates_applied.items():
                if isinstance(value, dict):
                    # Convert nested dict with old/new values
                    updates_applied_decimal[key] = {
                        k: Decimal(str(v)) if isinstance(v, float) else v
                        for k, v in value.items()
                    }
                elif isinstance(value, float):
                    updates_applied_decimal[key] = Decimal(str(value))
                else:
                    updates_applied_decimal[key] = value

            user_results_dict[user_id] = {
                "user_id": result.user_id,
                "status": result.status,
                "updated": result.updated,
                "updates_applied": updates_applied_decimal,
                "confidence": Decimal(str(result.confidence)),
                "events_analyzed": result.events_analyzed,
                "ai_enhanced": result.ai_enhanced,
                "error": result.error,
            }
            if result.processed_at:
                user_results_dict[user_id]["processed_at"] = Decimal(
                    str(result.processed_at.timestamp())
                )

        item["user_results"] = user_results_dict

        # Remove None values
        return {k: v for k, v in item.items() if v is not None}

    @classmethod
    def from_dynamodb_item(cls, item: Dict[str, Any]) -> "BatchJob":
        """Create BatchJob from DynamoDB item."""
        # Convert timestamps back to datetime objects
        created_at = datetime.fromtimestamp(float(item["created_at"]))
        started_at = None
        completed_at = None

        if "started_at" in item:
            started_at = datetime.fromtimestamp(float(item["started_at"]))
        if "completed_at" in item:
            completed_at = datetime.fromtimestamp(float(item["completed_at"]))

        # Convert user results back to UserJobResult objects
        user_results = {}
        for user_id, result_data in item.get("user_results", {}).items():
            processed_at = None
            if "processed_at" in result_data:
                processed_at = datetime.fromtimestamp(
                    float(result_data["processed_at"])
                )

            user_results[user_id] = UserJobResult(
                user_id=result_data["user_id"],
                status=result_data["status"],
                updated=result_data["updated"],
                updates_applied=result_data["updates_applied"],
                confidence=float(result_data["confidence"]),
                events_analyzed=result_data["events_analyzed"],
                ai_enhanced=result_data["ai_enhanced"],
                error=result_data.get("error"),
                processed_at=processed_at,
            )

        # Create BatchJob instance
        job = cls(
            job_id=item["job_id"],
            job_type=BatchJobType(item["job_type"]),
            status=BatchJobStatus(item["status"]),
            user_ids=item["user_ids"],
            parameters=item.get("parameters", {}),
            created_at=created_at,
            started_at=started_at,
            completed_at=completed_at,
            created_by=item.get("created_by"),
            error_message=item.get("error_message"),
        )

        # Set computed fields
        job.total_users = item["total_users"]
        job.completed = item["completed"]
        job.failed = item["failed"]
        job.remaining = item["remaining"]
        job.progress_percentage = float(item["progress_percentage"])
        job.user_results = user_results

        return job
