"""
Event processing service for ECS deployment.
Handles event storage, metrics aggregation, and S3 logging.
"""

import json
import logging
import os
import boto3
from datetime import datetime
from typing import Dict, List, Any

from models.events import InteractionEvent
from repositories.event_repository import EventRepository

logger = logging.getLogger(__name__)


class EventProcessor:
    """Processes events for storage and analytics."""

    def __init__(self):
        region = os.getenv("AWS_REGION", "us-east-1")
        self.s3_client = boto3.client("s3", region_name=region)
        self.cloudwatch = boto3.client("cloudwatch", region_name=region)

        # Initialize event repository
        self.event_repository = EventRepository()

        # Environment variables
        self.environment = os.getenv("ENVIRONMENT", "production")
        self.event_logs_bucket = os.getenv(
            "EVENT_LOGS_BUCKET", f"{self.environment}-ab-testing-event-logs"
        )

    async def process_event(self, event: InteractionEvent):
        """Process a single event."""
        try:
            # Store in DynamoDB using repository
            await self._store_event_repository(event)

            # Log to S3
            await self._log_event_s3(event)

            # Update metrics
            await self._update_metrics(event)

            logger.info(f"Event {event.event_id} processed successfully")

        except Exception as e:
            logger.error(f"Failed to process event {event.event_id}: {e}")

    async def process_event_batch(self, events: List[InteractionEvent]):
        """Process multiple events in a batch for better performance."""
        try:
            # Store batch in DynamoDB using repository
            await self._store_event_batch_repository(events)

            # Log each event to S3
            for event in events:
                await self._log_event_s3(event)

            # Update metrics for each event
            for event in events:
                await self._update_metrics(event)

            logger.info(f"Batch of {len(events)} events processed successfully")

        except Exception as e:
            logger.error(f"Failed to process event batch: {e}")

    async def _store_event_repository(self, event: InteractionEvent):
        """Store event in DynamoDB using repository."""
        try:
            success = self.event_repository.create_event(event)
            if not success:
                raise Exception("Failed to store event in repository")
        except Exception as e:
            logger.warning(f"Failed to store event in repository: {e}")
            raise

    async def _store_event_batch_repository(self, events: List[InteractionEvent]):
        """Store event batch in DynamoDB using repository."""
        try:
            success = self.event_repository.create_event_batch(events)
            if not success:
                raise Exception("Failed to store event batch in repository")
        except Exception as e:
            logger.warning(f"Failed to store event batch in repository: {e}")
            raise

    async def _log_event_s3(self, event: InteractionEvent):
        """Log event to S3."""
        try:
            # Create log entry
            log_entry = {
                "event": event.dict(),
                "logged_at": datetime.utcnow().isoformat(),
            }

            # Create S3 key with partitioning
            now = datetime.utcnow()
            s3_key = f"events/year={now.year}/month={now.month:02d}/day={now.day:02d}/{event.event_id}.json"

            self.s3_client.put_object(
                Bucket=self.event_logs_bucket,
                Key=s3_key,
                Body=json.dumps(log_entry),
                ContentType="application/json",
            )

        except Exception as e:
            logger.error(f"Failed to log event to S3: {e}")

    async def _update_metrics(self, event: InteractionEvent):
        """Update CloudWatch metrics."""
        try:
            # Handle both enum and string event types
            event_type_value = (
                event.event_type.value
                if hasattr(event.event_type, "value")
                else str(event.event_type)
            )

            metrics_data = [
                {
                    "MetricName": "EventsProcessed",
                    "Value": 1,
                    "Unit": "Count",
                    "Dimensions": [
                        {"Name": "Environment", "Value": self.environment},
                        {"Name": "EventType", "Value": event_type_value},
                    ],
                }
            ]

            self.cloudwatch.put_metric_data(
                Namespace="ABTesting/Events", MetricData=metrics_data
            )

        except Exception as e:
            logger.error(f"Failed to update metrics: {e}")

    async def get_user_events(
        self,
        user_id: str,
        start_time: int = None,
        end_time: int = None,
        limit: int = None,
    ) -> List[InteractionEvent]:
        """Get events for a specific user."""
        try:
            return self.event_repository.get_user_events(
                user_id=user_id, start_time=start_time, end_time=end_time, limit=limit
            )
        except Exception as e:
            logger.warning(f"Failed to get user events for {user_id}: {e}")
            raise

    async def get_experiment_events(
        self,
        experiment_id: str,
        variant_id: str = None,
        start_time: int = None,
        end_time: int = None,
        limit: int = None,
    ) -> List[InteractionEvent]:
        """Get events for a specific experiment."""
        try:
            return self.event_repository.get_experiment_events(
                experiment_id=experiment_id,
                variant_id=variant_id,
                start_time=start_time,
                end_time=end_time,
                limit=limit,
            )
        except Exception as e:
            logger.warning(f"Failed to get experiment events for {experiment_id}: {e}")
            raise

    async def get_session_events(
        self,
        session_id: str,
        start_time: int = None,
        end_time: int = None,
        limit: int = None,
    ) -> List[InteractionEvent]:
        """Get events for a specific session."""
        try:
            return self.event_repository.get_session_events(
                session_id=session_id,
                start_time=start_time,
                end_time=end_time,
                limit=limit,
            )
        except Exception as e:
            logger.warning(f"Failed to get session events for {session_id}: {e}")
            raise

    async def get_conversion_events(
        self,
        experiment_id: str,
        variant_id: str = None,
        start_time: int = None,
        end_time: int = None,
    ) -> List[InteractionEvent]:
        """Get conversion events for performance analysis."""
        try:
            return self.event_repository.get_conversion_events(
                experiment_id=experiment_id,
                variant_id=variant_id,
                start_time=start_time,
                end_time=end_time,
            )
        except Exception as e:
            logger.warning(f"Failed to get conversion events for {experiment_id}: {e}")
            raise

    async def get_event_counts_by_type(
        self,
        experiment_id: str,
        variant_id: str = None,
        start_time: int = None,
        end_time: int = None,
    ) -> Dict[str, int]:
        """Get event counts grouped by event type for analytics."""
        try:
            return self.event_repository.get_event_counts_by_type(
                experiment_id=experiment_id,
                variant_id=variant_id,
                start_time=start_time,
                end_time=end_time,
            )
        except Exception as e:
            logger.warning(f"Failed to get event counts for {experiment_id}: {e}")
            raise

    async def get_variant_performance_data(
        self,
        experiment_id: str,
        variant_id: str,
        start_time: int = None,
        end_time: int = None,
    ) -> Dict[str, Any]:
        """Get performance data for a specific variant."""
        try:
            return self.event_repository.get_variant_performance_data(
                experiment_id=experiment_id,
                variant_id=variant_id,
                start_time=start_time,
                end_time=end_time,
            )
        except Exception as e:
            logger.warning(
                f"Failed to get variant performance data for {experiment_id}/{variant_id}: {e}"
            )
            raise

    async def calculate_variant_performance(
        self, experiment_id: str, start_time: int = None
    ) -> Dict[str, Dict[str, Any]]:
        """Calculate performance metrics for all variants in an experiment from events."""
        try:
            # Get events for this experiment since start_time
            events = await self.get_experiment_events(
                experiment_id, start_time=start_time
            )

            # Group events by variant
            variant_events = {}
            for event in events:
                variant_id = event.variant_id
                if variant_id not in variant_events:
                    variant_events[variant_id] = []
                variant_events[variant_id].append(event)

            # Calculate metrics for each variant
            performance_data = {}

            for variant_id, events_list in variant_events.items():
                # Count different event types with proper hierarchy
                # CRITICAL FIX: Impressions ≥ Clicks ≥ Conversions must be maintained
                impression_events = set()
                click_events = set()
                conversion_events = set()

                for event in events_list:
                    event_type = (
                        event.event_type.value
                        if hasattr(event.event_type, "value")
                        else str(event.event_type)
                    )

                    # Track unique sessions/users for impressions (variant was shown)
                    if event_type in ["page_visited", "variant_shown"]:
                        impression_events.add(f"{event.user_id}_{event.session_id}")

                    # Track clicks (user engaged with the variant)
                    elif event_type in ["button_clicked", "link_clicked"]:
                        click_events.add(f"{event.user_id}_{event.session_id}")
                        # Click events also count as impressions (user saw the variant to click it)
                        impression_events.add(f"{event.user_id}_{event.session_id}")

                    # Track conversions (user completed the goal action)
                    elif event_type in [
                        "conversion",
                        "purchase_completed",
                        "signup_completed",
                    ]:
                        conversion_events.add(f"{event.user_id}_{event.session_id}")
                        # Conversion events also count as clicks AND impressions
                        click_events.add(f"{event.user_id}_{event.session_id}")
                        impression_events.add(f"{event.user_id}_{event.session_id}")

                # Count unique events to maintain logical hierarchy
                impressions = len(impression_events)
                clicks = len(click_events)
                conversions = len(conversion_events)

                # Final validation: ensure logical hierarchy is maintained
                if clicks > impressions:
                    logger.warning(
                        f"Variant {variant_id}: Clicks ({clicks}) > Impressions ({impressions}). "
                        f"Setting impressions = clicks to maintain logical consistency."
                    )
                    impressions = clicks

                if conversions > clicks:
                    logger.warning(
                        f"Variant {variant_id}: Conversions ({conversions}) > Clicks ({clicks}). "
                        f"Setting clicks = conversions to maintain logical consistency."
                    )
                    clicks = conversions
                    impressions = max(impressions, clicks)

                # Calculate rates
                conversion_rate = conversions / max(impressions, 1)
                click_rate = clicks / max(impressions, 1)

                # Simple confidence calculation (would use proper statistical test in production)
                confidence = min(0.95, impressions / 1000) if impressions > 0 else 0.0

                performance_data[variant_id] = {
                    "impressions": impressions,
                    "clicks": clicks,
                    "conversions": conversions,
                    "conversion_rate": conversion_rate,
                    "click_rate": click_rate,
                    "confidence": confidence,
                }

            logger.info(
                f"Calculated performance for experiment {experiment_id}: {len(performance_data)} variants"
            )
            return performance_data

        except Exception as e:
            logger.error(
                f"Failed to calculate variant performance for {experiment_id}: {e}"
            )
            return {}

    async def cleanup_expired_events(self) -> int:
        """Clean up expired events based on TTL."""
        try:
            return self.event_repository.cleanup_expired_events()
        except Exception as e:
            logger.warning(f"Failed to cleanup expired events: {e}")
            raise
