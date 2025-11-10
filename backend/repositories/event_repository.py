"""
Repository for managing user interaction events.
"""

from typing import List, Optional, Dict, Any
from repositories.base_repository import BaseRepository
from models.events import InteractionEvent, EventType
import time
import logging

logger = logging.getLogger(__name__)

# Query condition constants
TIME_RANGE_BETWEEN = " AND #ts BETWEEN :start_time AND :end_time"
TIME_RANGE_GTE = " AND #ts >= :start_time"
TIME_RANGE_LTE = " AND #ts <= :end_time"


class EventRepository(BaseRepository):
    """Repository for Event table operations."""

    def __init__(self, table_name: str = None, region_name: str = None):
        import os

        if table_name is None:
            environment = os.getenv("ENVIRONMENT", "dev")
            table_name = os.getenv("EVENTS_TABLE", f"{environment}-ab-testing-events")
        if region_name is None:
            region_name = os.getenv("AWS_REGION", "us-east-1")
        super().__init__(table_name, region_name)

    def create_event(self, event: InteractionEvent) -> bool:
        """Create a new interaction event."""
        try:
            return self.put_item(event)
        except Exception as e:
            logger.warning(f"Failed to create event: {e}")
            raise

    def create_event_batch(self, events: List[InteractionEvent]) -> bool:
        """Create multiple events in a batch."""
        try:
            if not events:
                return True

            # Process in batches of 25 (DynamoDB limit)
            batch_size = 25
            for i in range(0, len(events), batch_size):
                batch_events = events[i : i + batch_size]
                self.batch_write(batch_events)

            logger.info(f"Successfully created batch of {len(events)} events")
            return True
        except Exception as e:
            logger.warning(f"Failed to create event batch: {e}")
            raise

    def get_event(self, event_id: str) -> Optional[InteractionEvent]:
        """Get event by ID."""
        try:
            key = {"event_id": event_id}
            return self.get_item(key, InteractionEvent)
        except Exception as e:
            logger.warning(f"Failed to get event {event_id}: {e}")
            raise

    def get_user_events(
        self,
        user_id: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        event_type: Optional[EventType] = None,
        limit: Optional[int] = None,
    ) -> List[InteractionEvent]:
        """Get events for a user using GSI."""
        try:
            key_condition = "user_id = :user_id"
            expression_values = {":user_id": user_id}
            filter_conditions = []
            expression_names = {}

            # Add time range filtering
            if start_time and end_time:
                key_condition += TIME_RANGE_BETWEEN
                expression_values.update(
                    {":start_time": start_time, ":end_time": end_time}
                )
                expression_names["#ts"] = "timestamp"
            elif start_time:
                key_condition += TIME_RANGE_GTE
                expression_values[":start_time"] = start_time
                expression_names["#ts"] = "timestamp"
            elif end_time:
                key_condition += TIME_RANGE_LTE
                expression_values[":end_time"] = end_time
                expression_names["#ts"] = "timestamp"

            # Add event type filtering as filter expression (not part of key condition)
            if event_type:
                filter_conditions.append("event_type = :event_type")
                expression_values[":event_type"] = event_type.value

            filter_expression = (
                " AND ".join(filter_conditions) if filter_conditions else None
            )

            return self.query(
                key_condition_expression=key_condition,
                expression_attribute_values=expression_values,
                expression_attribute_names=expression_names
                if expression_names
                else None,
                filter_expression=filter_expression,
                index_name="user-timestamp-index",
                limit=limit,
                scan_index_forward=False,  # Most recent first
                model_class=InteractionEvent,
            )
        except Exception as e:
            logger.warning(f"Failed to get events for user {user_id}: {e}")
            raise

    def get_experiment_events(
        self,
        experiment_id: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        variant_id: Optional[str] = None,
        event_type: Optional[EventType] = None,
        personalization_profile_id: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[InteractionEvent]:
        """Get events for an experiment using GSI."""
        try:
            key_condition = "experiment_id = :experiment_id"
            expression_values = {":experiment_id": experiment_id}
            filter_conditions = []
            expression_names = {}

            # Add time range filtering
            if start_time and end_time:
                key_condition += TIME_RANGE_BETWEEN
                expression_values.update(
                    {":start_time": start_time, ":end_time": end_time}
                )
                expression_names["#ts"] = "timestamp"
            elif start_time:
                key_condition += TIME_RANGE_GTE
                expression_values[":start_time"] = start_time
                expression_names["#ts"] = "timestamp"
            elif end_time:
                key_condition += TIME_RANGE_LTE
                expression_values[":end_time"] = end_time
                expression_names["#ts"] = "timestamp"

            # Add variant, event type, and personalization filtering as filter expressions
            if variant_id:
                filter_conditions.append("variant_id = :variant_id")
                expression_values[":variant_id"] = variant_id

            if event_type:
                filter_conditions.append("event_type = :event_type")
                expression_values[":event_type"] = event_type.value

            if personalization_profile_id:
                filter_conditions.append("personalization_profile_id = :profile_id")
                expression_values[":profile_id"] = personalization_profile_id

            filter_expression = (
                " AND ".join(filter_conditions) if filter_conditions else None
            )

            return self.query(
                key_condition_expression=key_condition,
                expression_attribute_values=expression_values,
                expression_attribute_names=expression_names
                if expression_names
                else None,
                filter_expression=filter_expression,
                index_name="experiment-timestamp-index",
                limit=limit,
                scan_index_forward=False,  # Most recent first
                model_class=InteractionEvent,
            )
        except Exception as e:
            logger.warning(f"Failed to get events for experiment {experiment_id}: {e}")
            raise

    def get_session_events(
        self,
        session_id: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> List[InteractionEvent]:
        """Get events for a session using GSI."""
        try:
            key_condition = "session_id = :session_id"
            expression_values = {":session_id": session_id}
            expression_names = {}

            # Add time range filtering
            if start_time and end_time:
                key_condition += TIME_RANGE_BETWEEN
                expression_values.update(
                    {":start_time": start_time, ":end_time": end_time}
                )
                expression_names["#ts"] = "timestamp"
            elif start_time:
                key_condition += TIME_RANGE_GTE
                expression_values[":start_time"] = start_time
                expression_names["#ts"] = "timestamp"
            elif end_time:
                key_condition += TIME_RANGE_LTE
                expression_values[":end_time"] = end_time
                expression_names["#ts"] = "timestamp"

            return self.query(
                key_condition_expression=key_condition,
                expression_attribute_values=expression_values,
                expression_attribute_names=expression_names
                if expression_names
                else None,
                index_name="session-timestamp-index",
                limit=limit,
                scan_index_forward=False,  # Most recent first
                model_class=InteractionEvent,
            )
        except Exception as e:
            logger.warning(f"Failed to get events for session {session_id}: {e}")
            raise

    def delete_event(self, event_id: str) -> bool:
        """Delete an event."""
        try:
            key = {"event_id": event_id}
            return self.delete_item(key)
        except Exception as e:
            logger.warning(f"Failed to delete event {event_id}: {e}")
            raise

    def get_conversion_events(
        self,
        experiment_id: str,
        variant_id: Optional[str] = None,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
    ) -> List[InteractionEvent]:
        """Get conversion events for performance analysis."""
        try:
            return self.get_experiment_events(
                experiment_id=experiment_id,
                start_time=start_time,
                end_time=end_time,
                variant_id=variant_id,
                event_type=EventType.PURCHASE_COMPLETED,
            )
        except Exception as e:
            logger.warning(
                f"Failed to get conversion events for experiment {experiment_id}: {e}"
            )
            raise

    def get_event_counts_by_type(
        self,
        experiment_id: str,
        variant_id: Optional[str] = None,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
    ) -> Dict[str, int]:
        """Get event counts grouped by event type for analytics."""
        try:
            events = self.get_experiment_events(
                experiment_id=experiment_id,
                variant_id=variant_id,
                start_time=start_time,
                end_time=end_time,
            )

            # Count events by type
            event_counts = {}
            for event in events:
                # Handle both enum and string values
                event_type = (
                    event.event_type.value
                    if hasattr(event.event_type, "value")
                    else event.event_type
                )
                event_counts[event_type] = event_counts.get(event_type, 0) + 1

            return event_counts
        except Exception as e:
            logger.warning(
                f"Failed to get event counts for experiment {experiment_id}: {e}"
            )
            raise

    def cleanup_expired_events(self) -> int:
        """Clean up expired events (those past TTL)."""
        try:
            current_time = int(time.time())

            # Scan for expired items
            filter_expression = "#ttl < :current_time"
            expression_values = {":current_time": current_time}
            expression_names = {"#ttl": "ttl"}

            expired_items = self.scan(
                filter_expression=filter_expression,
                expression_attribute_values=expression_values,
                expression_attribute_names=expression_names,
            )

            # Delete expired items in batches
            delete_keys = [{"event_id": item["event_id"]} for item in expired_items]

            if delete_keys:
                # Process in batches of 25 (DynamoDB limit)
                batch_size = 25
                deleted_count = 0

                for i in range(0, len(delete_keys), batch_size):
                    batch_keys = delete_keys[i : i + batch_size]
                    self.batch_write([], batch_keys)
                    deleted_count += len(batch_keys)

                logger.info(f"Cleaned up {deleted_count} expired events")
                return deleted_count

            return 0
        except Exception as e:
            logger.warning(f"Failed to cleanup expired events: {e}")
            raise

    def get_personalization_events(
        self,
        personalization_profile_id: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        limit: Optional[int] = None,
    ) -> List[InteractionEvent]:
        """Get events for a personalization profile using GSI."""
        try:
            key_condition = "personalization_profile_id = :profile_id"
            expression_values = {":profile_id": personalization_profile_id}
            expression_names = {}

            # Add time range filtering
            if start_time and end_time:
                key_condition += TIME_RANGE_BETWEEN
                expression_values.update(
                    {":start_time": start_time, ":end_time": end_time}
                )
                expression_names["#ts"] = "timestamp"
            elif start_time:
                key_condition += TIME_RANGE_GTE
                expression_values[":start_time"] = start_time
                expression_names["#ts"] = "timestamp"
            elif end_time:
                key_condition += TIME_RANGE_LTE
                expression_values[":end_time"] = end_time
                expression_names["#ts"] = "timestamp"

            return self.query(
                key_condition_expression=key_condition,
                expression_attribute_values=expression_values,
                expression_attribute_names=expression_names
                if expression_names
                else None,
                index_name="personalization-timestamp-index",
                limit=limit,
                scan_index_forward=False,  # Most recent first
                model_class=InteractionEvent,
            )
        except Exception as e:
            logger.warning(
                f"Failed to get events for personalization profile {personalization_profile_id}: {e}"
            )
            raise

    def get_variant_performance_data(
        self,
        experiment_id: str,
        variant_id: str,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Get performance data for a specific variant."""
        try:
            # Get all events for this variant
            events = self.get_experiment_events(
                experiment_id=experiment_id,
                variant_id=variant_id,
                start_time=start_time,
                end_time=end_time,
            )

            # Calculate performance metrics
            total_events = len(events)
            conversions = len(
                [e for e in events if e.event_type == EventType.PURCHASE_COMPLETED]
            )
            clicks = len(
                [e for e in events if e.event_type == EventType.BUTTON_CLICKED]
            )
            page_views = len(
                [e for e in events if e.event_type == EventType.PAGE_VISITED]
            )

            conversion_rate = conversions / max(1, total_events)
            click_rate = clicks / max(1, page_views) if page_views > 0 else 0

            return {
                "variant_id": variant_id,
                "total_events": total_events,
                "impressions": page_views,
                "clicks": clicks,
                "conversions": conversions,
                "conversion_rate": conversion_rate,
                "click_rate": click_rate,
                "personalized_events": len([e for e in events if bool(e.is_personalized)]),
            }
        except Exception as e:
            logger.warning(
                f"Failed to get variant performance data for {experiment_id}/{variant_id}: {e}"
            )
            raise

    def get_user_events_in_timerange(
        self, user_id: str, start_time: int, end_time: int, limit: Optional[int] = None
    ) -> List[InteractionEvent]:
        """Get user events within a specific time range for AI analysis."""
        try:
            return self.get_user_events(
                user_id=user_id, start_time=start_time, end_time=end_time, limit=limit
            )
        except Exception as e:
            logger.warning(f"Failed to get user events in timerange for {user_id}: {e}")
            raise
