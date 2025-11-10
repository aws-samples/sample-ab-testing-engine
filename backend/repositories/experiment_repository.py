"""
Repository for managing A/B testing experiments.
"""

from typing import List, Optional
from repositories.base_repository import BaseRepository
from models.experiment import Experiment, ExperimentStatus
import time
import logging

logger = logging.getLogger(__name__)


class ExperimentRepository(BaseRepository):
    """Repository for Experiment table operations."""

    def __init__(self, table_name: str = None, region_name: str = None):
        import os

        if table_name is None:
            environment = os.getenv("ENVIRONMENT", "dev")
            table_name = os.getenv(
                "EXPERIMENTS_TABLE", f"{environment}-ab-testing-experiments"
            )
        if region_name is None:
            region_name = os.getenv("AWS_REGION", "us-east-1")
        super().__init__(table_name, region_name)

    def create_experiment(self, experiment: Experiment) -> bool:
        """Create a new experiment."""
        try:
            return self.put_item(experiment)
        except Exception as e:
            logger.warning(f"Failed to create experiment: {e}")
            raise

    def get_experiment(self, experiment_id: str) -> Optional[Experiment]:
        """Get experiment by ID."""
        try:
            key = {"experiment_id": experiment_id}
            return self.get_item(key, Experiment)
        except Exception as e:
            logger.warning(f"Failed to get experiment {experiment_id}: {e}")
            raise

    def update_experiment(self, experiment: Experiment) -> bool:
        """Update an existing experiment."""
        try:
            # Update the updated_at timestamp
            experiment.updated_at = int(time.time())
            return self.put_item(experiment)
        except Exception as e:
            logger.warning(f"Failed to update experiment {experiment.experiment_id}: {e}")
            raise

    def update_experiment_status(
        self, experiment_id: str, status: ExperimentStatus
    ) -> bool:
        """Update experiment status."""
        try:
            key = {"experiment_id": experiment_id}
            update_expression = "SET #status = :status, updated_at = :updated_at"
            expression_values = {
                ":status": status.value,
                ":updated_at": int(time.time()),
            }
            expression_names = {"#status": "status"}  # 'status' is a reserved word

            return self.update_item(
                key, update_expression, expression_values, expression_names
            )
        except Exception as e:
            logger.warning(f"Failed to update experiment status for {experiment_id}: {e}")
            raise

    def delete_experiment(self, experiment_id: str) -> bool:
        """Delete an experiment."""
        try:
            key = {"experiment_id": experiment_id}
            return self.delete_item(key)
        except Exception as e:
            logger.warning(f"Failed to delete experiment {experiment_id}: {e}")
            raise

    def list_experiments(
        self,
        status: Optional[ExperimentStatus] = None,
        created_by: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Experiment]:
        """List experiments with optional filtering."""
        try:
            if status:
                # Use GSI for efficient status-based queries
                key_condition = "#status = :status"
                expression_values = {":status": status.value}
                expression_names = {"#status": "status"}

                return self.query(
                    key_condition_expression=key_condition,
                    expression_attribute_values=expression_values,
                    expression_attribute_names=expression_names,
                    index_name="status-created-index",
                    limit=limit,
                    scan_index_forward=False,  # Most recent first
                    model_class=Experiment,
                )
            elif created_by:
                # Use GSI for creator-based queries
                key_condition = "created_by = :created_by"
                expression_values = {":created_by": created_by}

                return self.query(
                    key_condition_expression=key_condition,
                    expression_attribute_values=expression_values,
                    index_name="creator-created-index",
                    limit=limit,
                    scan_index_forward=False,  # Most recent first
                    model_class=Experiment,
                )
            else:
                # Fallback to scan for all experiments
                return self.scan(limit=limit, model_class=Experiment)
        except Exception as e:
            logger.warning(f"Failed to list experiments: {e}")
            raise

    def get_active_experiments(
        self, created_by: Optional[str] = None
    ) -> List[Experiment]:
        """Get all active experiments, optionally filtered by creator."""
        try:
            return self.list_experiments(status=ExperimentStatus.ACTIVE)
        except Exception as e:
            logger.warning(f"Failed to get active experiments: {e}")
            raise

    def update_variant_performance(
        self,
        experiment_id: str,
        variant_id: str,
        impressions: Optional[int] = None,
        clicks: Optional[int] = None,
        conversions: Optional[int] = None,
    ) -> bool:
        """Update performance metrics for a specific variant."""
        try:
            # First get the experiment to update the variant
            experiment = self.get_experiment(experiment_id)
            if not experiment:
                raise ValueError(f"Experiment {experiment_id} not found")

            # Find and update the variant
            variant_found = False
            for variant in experiment.variants:
                if variant.variant_id.value == variant_id:
                    if impressions is not None:
                        variant.performance.impressions = impressions
                    if clicks is not None:
                        variant.performance.clicks = clicks
                    if conversions is not None:
                        variant.performance.conversions = conversions

                    # Recalculate conversion rate
                    if variant.performance.impressions > 0:
                        variant.performance.conversion_rate = (
                            variant.performance.conversions
                            / variant.performance.impressions
                        )

                    variant.performance.last_updated = int(time.time())
                    variant_found = True
                    break

            if not variant_found:
                raise ValueError(
                    f"Variant {variant_id} not found in experiment {experiment_id}"
                )

            # Update the experiment
            return self.update_experiment(experiment)
        except Exception as e:
            logger.warning(
                f"Failed to update variant performance for experiment {experiment_id}, variant {variant_id}: {e}"
            )
            raise

    def update_variant_weight(
        self, experiment_id: str, variant_id: str, weight: float
    ) -> bool:
        """Update AI-adjustable weight for a variant."""
        try:
            # First get the experiment
            experiment = self.get_experiment(experiment_id)
            if not experiment:
                raise ValueError(f"Experiment {experiment_id} not found")

            # Find and update the variant weight
            variant_found = False
            for variant in experiment.variants:
                if variant.variant_id.value == variant_id:
                    variant.weight = weight
                    variant_found = True
                    break

            if not variant_found:
                raise ValueError(
                    f"Variant {variant_id} not found in experiment {experiment_id}"
                )

            # Update the experiment
            return self.update_experiment(experiment)
        except Exception as e:
            logger.warning(
                f"Failed to update variant weight for experiment {experiment_id}, variant {variant_id}: {e}"
            )
            raise

    # Assignment methods removed - personalization system makes dynamic decisions
    # No static user-to-variant assignments needed with AI personalization

    def cleanup_expired_experiments(self) -> int:
        """Clean up expired experiments (those past TTL)."""
        try:
            current_time = int(time.time())

            # Scan for expired items
            filter_expression = "attribute_exists(#ttl) AND #ttl < :current_time"
            expression_values = {":current_time": current_time}
            expression_names = {"#ttl": "ttl"}

            expired_items = self.scan(
                filter_expression=filter_expression,
                expression_attribute_values=expression_values,
                expression_attribute_names=expression_names,
            )

            # Delete expired items
            delete_keys = [
                {"experiment_id": item["experiment_id"]} for item in expired_items
            ]

            if delete_keys:
                # Process in batches of 25 (DynamoDB limit)
                batch_size = 25
                deleted_count = 0

                for i in range(0, len(delete_keys), batch_size):
                    batch_keys = delete_keys[i : i + batch_size]
                    self.batch_write([], batch_keys)
                    deleted_count += len(batch_keys)

                logger.info(f"Cleaned up {deleted_count} expired experiments")
                return deleted_count

            return 0
        except Exception as e:
            logger.warning(f"Failed to cleanup expired experiments: {e}")
            raise
