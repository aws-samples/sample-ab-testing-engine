"""
Repository for managing batch jobs using DynamoDB.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from decimal import Decimal

from repositories.base_repository import BaseRepository
from models.batch_job import BatchJob, BatchJobStatus, BatchJobType

logger = logging.getLogger(__name__)


class BatchJobRepository(BaseRepository):
    """Repository for batch job management using DynamoDB."""

    def __init__(self, table_name: str = None, region_name: str = None):
        """Initialize DynamoDB connection."""
        import os

        if table_name is None:
            environment = os.getenv("ENVIRONMENT", "dev")
            table_name = os.getenv(
                "BATCH_JOBS_TABLE", f"{environment}-ab-testing-batch-jobs"
            )
        if region_name is None:
            region_name = os.getenv("AWS_REGION", "us-east-1")
        super().__init__(table_name, region_name)

        self._cleanup_interval_hours = 24  # Clean up completed jobs after 24 hours

    def _serialize_item(self, item: BatchJob) -> Dict[str, Any]:
        """Override to use BatchJob's custom DynamoDB serialization."""
        if isinstance(item, BatchJob):
            return item.to_dynamodb_item()
        else:
            # Fallback to parent method for other types
            return super()._serialize_item(item)

    def _deserialize_item(self, item: Dict[str, Any], model_class) -> BatchJob:
        """Override to use BatchJob's custom DynamoDB deserialization."""
        if model_class == BatchJob:
            return BatchJob.from_dynamodb_item(item)
        else:
            # Fallback to parent method for other types
            return super()._deserialize_item(item, model_class)

    def create_job(self, job: BatchJob) -> BatchJob:
        """Create a new batch job."""
        try:
            self.put_item(job)
            logger.info(f"Created batch job {job.job_id} with {job.total_users} users")
            return job
        except Exception as e:
            logger.warning(f"Failed to create batch job {job.job_id}: {e}")
            raise

    def get_job(self, job_id: str) -> Optional[BatchJob]:
        """Get a batch job by ID."""
        try:
            key = {"job_id": job_id}
            return self.get_item(key, BatchJob)
        except Exception as e:
            logger.error(f"Failed to get batch job {job_id}: {e}")
            return None

    def update_job(self, job: BatchJob) -> BatchJob:
        """Update an existing batch job."""
        try:
            self.put_item(job)
            logger.debug(f"Updated batch job {job.job_id}")
            return job
        except Exception as e:
            logger.warning(f"Failed to update batch job {job.job_id}: {e}")
            raise

    def list_jobs(
        self,
        status: Optional[BatchJobStatus] = None,
        job_type: Optional[BatchJobType] = None,
        limit: int = 50,
    ) -> List[BatchJob]:
        """List batch jobs with optional filtering."""
        try:
            if status:
                # Use GSI to query by status
                key_condition = "#status = :status"
                expression_values = {":status": status.value}
                expression_names = {"#status": "status"}

                jobs = self.query(
                    key_condition_expression=key_condition,
                    expression_attribute_values=expression_values,
                    expression_attribute_names=expression_names,
                    index_name="status-created-index",
                    limit=limit,
                    scan_index_forward=False,
                    model_class=BatchJob,
                )
            elif job_type:
                # Use GSI to query by job type
                key_condition = "job_type = :job_type"
                expression_values = {":job_type": job_type.value}

                jobs = self.query(
                    key_condition_expression=key_condition,
                    expression_attribute_values=expression_values,
                    index_name="type-created-index",
                    limit=limit,
                    scan_index_forward=False,
                    model_class=BatchJob,
                )
            else:
                # Scan all items
                jobs = self.scan(limit=limit, model_class=BatchJob)

            # Apply additional filtering if needed
            if status and job_type:
                jobs = [job for job in jobs if job.job_type == job_type]

            return jobs[:limit]
        except Exception as e:
            logger.error(f"Failed to list batch jobs: {e}")
            return []

    def delete_job(self, job_id: str) -> bool:
        """Delete a batch job."""
        try:
            key = {"job_id": job_id}
            result = self.delete_item(key)
            if result:
                logger.info(f"Deleted batch job {job_id}")
            return result
        except Exception as e:
            logger.error(f"Failed to delete batch job {job_id}: {e}")
            return False

    def cleanup_old_jobs(self) -> int:
        """Clean up old completed jobs."""
        try:
            cutoff_timestamp = Decimal(
                str(
                    (
                        datetime.utcnow()
                        - timedelta(hours=self._cleanup_interval_hours)
                    ).timestamp()
                )
            )

            # Query completed jobs older than cutoff
            completed_jobs = self._get_old_jobs_by_status(
                BatchJobStatus.COMPLETED, cutoff_timestamp
            )
            failed_jobs = self._get_old_jobs_by_status(
                BatchJobStatus.FAILED, cutoff_timestamp
            )

            jobs_to_delete = completed_jobs + failed_jobs
            deleted_count = 0

            # Delete jobs in batches
            for job in jobs_to_delete:
                if self.delete_job(job["job_id"]):
                    deleted_count += 1

            if deleted_count > 0:
                logger.info(f"Cleaned up {deleted_count} old batch jobs")

            return deleted_count
        except Exception as e:
            logger.error(f"Failed to cleanup old jobs: {e}")
            return 0

    def _get_old_jobs_by_status(
        self, status: BatchJobStatus, cutoff_timestamp: Decimal
    ) -> List[Dict]:
        """Get old jobs by status using GSI."""
        try:
            # Use scan with filter since we need range query on sort key
            filter_expression = "#status = :status AND created_at < :cutoff"
            expression_values = {":status": status.value, ":cutoff": cutoff_timestamp}
            expression_names = {"#status": "status"}

            return self.scan(
                filter_expression=filter_expression,
                expression_attribute_values=expression_values,
                expression_attribute_names=expression_names,
            )
        except Exception as e:
            logger.error(f"Failed to query old jobs by status {status}: {e}")
            return []

    def get_active_jobs_count(self) -> int:
        """Get count of active (non-completed) jobs."""
        try:
            active_statuses = [
                BatchJobStatus.PENDING,
                BatchJobStatus.STARTED,
                BatchJobStatus.IN_PROGRESS,
            ]

            total_count = 0
            for status in active_statuses:
                jobs = self.query(
                    key_condition_expression="#status = :status",
                    expression_attribute_names={"#status": "status"},
                    expression_attribute_values={":status": status.value},
                    index_name="status-created-index",
                )
                total_count += len(jobs)

            return total_count
        except Exception as e:
            logger.error(f"Failed to get active jobs count: {e}")
            return 0

    def get_job_statistics(self) -> Dict[str, int]:
        """Get statistics about batch jobs."""
        try:
            stats = {
                "total_jobs": 0,
                "pending": 0,
                "started": 0,
                "in_progress": 0,
                "completed": 0,
                "failed": 0,
                "cancelled": 0,
            }

            # Get counts for each status using GSI
            for status in BatchJobStatus:
                try:
                    jobs = self.query(
                        key_condition_expression="#status = :status",
                        expression_attribute_names={"#status": "status"},
                        expression_attribute_values={":status": status.value},
                        index_name="status-created-index",
                    )
                    count = len(jobs)
                    stats[status.value.lower()] = count
                    stats["total_jobs"] += count
                except Exception as e:
                    logger.warning(f"Failed to get count for status {status}: {e}")
                    continue

            return stats
        except Exception as e:
            logger.error(f"Failed to get job statistics: {e}")
            return {
                "total_jobs": 0,
                "pending": 0,
                "started": 0,
                "in_progress": 0,
                "completed": 0,
                "failed": 0,
                "cancelled": 0,
            }


# Global instance - replace with proper dependency injection in production
_batch_job_repository = None


def get_batch_job_repository() -> BatchJobRepository:
    """Get the global batch job repository instance."""
    global _batch_job_repository
    if _batch_job_repository is None:
        _batch_job_repository = BatchJobRepository()
    return _batch_job_repository
