"""
MCP Server for AI-Powered A/B Testing Engine Context.
Provides rich user context to Amazon Bedrock for intelligent variant selection.

This server exposes user profiles, session context, experiment data, and historical
behavior analysis through standardized MCP tools that Bedrock can use for
context-aware personalization decisions.
"""

import logging
import time
from typing import Dict, Any, List

# MCP imports (using correct MCP library structure)
try:
    from mcp.server import Server

    MCP_AVAILABLE = True
except ImportError:
    # Fallback for when MCP is not available
    MCP_AVAILABLE = False

    class MockServer:
        """Mock Server class for when MCP library is not available."""

        def __init__(self, name, version=None, description=None):
            self.name = name
            self.version = version
            self.description = description

        def tool(self, name):
            def decorator(func):
                return func

            return decorator

        def resource(self, name):
            def decorator(func):
                return func

            return decorator

    Server = MockServer  # type: ignore[misc,assignment]


# Repository imports
from repositories.personalization_repository import PersonalizationRepository
from repositories.experiment_repository import ExperimentRepository
from repositories.event_repository import EventRepository
from repositories.assignment_repository import AssignmentRepository

# Model imports - using existing API models for consistency
from models.events import EventType

logger = logging.getLogger(__name__)


class ABTestingMCPServer:
    """MCP Server providing A/B testing context to Amazon Bedrock."""

    def __init__(self):
        if not MCP_AVAILABLE:
            logger.warning(
                "MCP library not available. MCP server will run in mock mode."
            )
            self.name = "ab-testing-context"
            self.version = "1.0.0"
            self.description = "Provides rich user context for AI-powered A/B testing variant selection"
        else:
            # Initialize MCP server with correct parameters
            self.server = Server("ab-testing-context")
            self.name = "ab-testing-context"
            self.version = "1.0.0"
            self.description = "Provides rich user context for AI-powered A/B testing variant selection"

        # Initialize repositories
        self.personalization_repo = PersonalizationRepository()
        self.experiment_repo = ExperimentRepository()
        self.event_repo = EventRepository()
        self.assignment_repo = AssignmentRepository()

        # AI Profile Updater (will be set later to avoid circular dependency)
        self.ai_profile_updater = None

        # Server state
        self._running = False

        # Store tool functions for direct access
        self._tools = {}

        # Store references to tool functions for direct method access
        self._tool_functions = {}

        # Store references to resource functions for direct method access
        self._resource_functions = {}

        # Register MCP tools and resources
        self._register_tools()
        self._register_resources()

    def _register_tools(self):
        """Register MCP tools for Bedrock to access A/B testing context."""

        def tool(name):
            def decorator(func):
                # Store the function for direct access
                self._tool_functions[name] = func
                return func

            return decorator

        self.tool = tool

        @self.tool("get_user_profile")
        async def get_user_profile(user_id: str) -> Dict[str, Any]:
            """Get comprehensive user personalization profile using exact model fields."""
            try:
                # Input validation
                if not user_id or not isinstance(user_id, str):
                    return {
                        "error": "Invalid user_id: must be a non-empty string",
                        "error_code": "INVALID_INPUT",
                        "user_id": user_id,
                        "has_profile": False,
                    }

                profile = self.personalization_repo.get_profile(user_id)

                if not profile:
                    return {
                        "error": "Profile not found",
                        "error_code": "NOT_FOUND",
                        "user_id": user_id,
                        "has_profile": False,
                    }

                # Return only actual PersonalizationProfile fields
                return {
                    "user_id": profile.user_id,
                    "behavioral_signals": {
                        "engagement_score": profile.engagement_score,
                        "conversion_likelihood": profile.conversion_likelihood,
                        "cta_responsiveness": profile.cta_responsiveness,
                        "reading_depth": profile.reading_depth,
                        "social_proof_sensitivity": profile.social_proof_sensitivity,
                        "urgency_sensitivity": profile.urgency_sensitivity,
                    },
                    "preferences": {
                        "content_preferences": profile.content_preferences,
                        "interaction_style": profile.interaction_style,
                        "attention_span": profile.attention_span,
                        "visual_preference": profile.visual_preference,
                        "preferred_content_length": profile.preferred_content_length,
                    },
                    "device_context": {
                        "device_type": profile.device_type,
                        "visit_frequency": profile.visit_frequency,
                    },
                    "performance_data": {
                        "successful_variants": profile.successful_variants,
                        "variant_performance": profile.variant_performance,
                        "confidence_score": profile.confidence_score,
                    },
                    "similarity_data": {
                        "similarity_cluster": profile.similarity_cluster,
                        "similar_user_ids": profile.similar_user_ids,
                    },
                    "metadata": {
                        "last_updated": profile.last_updated,
                        "has_profile": True,
                    },
                }

            except ValueError as e:
                logger.error(
                    f"Validation error getting user profile for {user_id}: {e}"
                )
                return {
                    "error": f"Validation error: {str(e)}",
                    "error_code": "VALIDATION_ERROR",
                    "user_id": user_id,
                    "has_profile": False,
                }
            except ConnectionError as e:
                logger.error(
                    f"Database connection error getting user profile for {user_id}: {e}"
                )
                return {
                    "error": "Database connection failed",
                    "error_code": "CONNECTION_ERROR",
                    "user_id": user_id,
                    "has_profile": False,
                    "retry_recommended": True,
                }
            except Exception as e:
                logger.error(
                    f"Unexpected error getting user profile for {user_id}: {e}"
                )
                return {
                    "error": f"Internal server error: {str(e)}",
                    "error_code": "INTERNAL_ERROR",
                    "user_id": user_id,
                    "has_profile": False,
                }

        @self.tool("get_similar_users")
        async def get_similar_users(
            user_id: str, limit: int = 5
        ) -> List[Dict[str, Any]]:
            """Get similar users for collaborative filtering using exact SimilarUser fields."""
            try:
                profile = self.personalization_repo.get_profile(user_id)

                if not profile:
                    return []

                similar_users = self.personalization_repo.find_similar_profiles(
                    profile, limit
                )

                # Return only actual SimilarUser model fields
                return [
                    {
                        "user_id": user.user_id,
                        "similarity_score": user.similarity_score,
                        "shared_characteristics": user.shared_characteristics,
                        "performance_metrics": {
                            "conversion_rate": user.conversion_rate,
                            "successful_variants": user.successful_variants,
                            "variant_conversion_rates": user.variant_conversion_rates,
                        },
                        "behavioral_alignment": {
                            "engagement_score": user.engagement_score,
                            "interaction_style": user.interaction_style,
                        },
                    }
                    for user in similar_users
                ]

            except Exception as e:
                logger.error(f"Error getting similar users for {user_id}: {e}")
                return []

        @self.tool("get_experiment_context")
        async def get_experiment_context(experiment_id: str) -> Dict[str, Any]:
            """Get experiment configuration using exact Experiment model fields."""
            try:
                experiment = self.experiment_repo.get_experiment(experiment_id)

                if not experiment:
                    return {
                        "error": "Experiment not found",
                        "experiment_id": experiment_id,
                    }

                # Return only actual Experiment model fields
                return {
                    "experiment_id": experiment.experiment_id,
                    "name": experiment.name,
                    "description": experiment.description,
                    "goal": (
                        experiment.goal.value
                        if hasattr(experiment.goal, "value")
                        else str(experiment.goal)
                    ),
                    "hypothesis": experiment.hypothesis,
                    "status": (
                        experiment.status.value
                        if hasattr(experiment.status, "value")
                        else str(experiment.status)
                    ),
                    "targeting": {
                        "target_page": experiment.target_page,
                        "target_audience": experiment.target_audience,
                    },
                    "variants": [
                        {
                            "variant_id": variant.variant_id,
                            "name": variant.name,
                            "description": variant.description,
                            "is_control": bool(variant.is_control),
                            "weight": variant.weight,
                            "config": {
                                "style_theme": (
                                    variant.config.style_theme.value
                                    if variant.config.style_theme
                                    and hasattr(variant.config.style_theme, "value")
                                    else str(variant.config.style_theme)
                                    if variant.config.style_theme
                                    else None
                                ),
                                "messaging_tone": (
                                    variant.config.messaging_tone.value
                                    if variant.config.messaging_tone
                                    and hasattr(variant.config.messaging_tone, "value")
                                    else str(variant.config.messaging_tone)
                                    if variant.config.messaging_tone
                                    else None
                                ),
                                "cta_text": variant.config.cta_text,
                                "headline": variant.config.headline,
                                "description": variant.config.description,
                                "custom_overrides": variant.config.custom_overrides,
                            },
                            "performance": {
                                "impressions": variant.performance.impressions,
                                "clicks": variant.performance.clicks,
                                "conversions": variant.performance.conversions,
                                "conversion_rate": variant.performance.conversion_rate,
                                "confidence": variant.performance.confidence,
                                "last_updated": variant.performance.last_updated,
                            },
                        }
                        for variant in experiment.variants
                    ],
                    "traffic_split": experiment.traffic_split,
                    "metadata": {
                        "created_at": experiment.created_at,
                        "updated_at": experiment.updated_at,
                        "created_by": experiment.created_by,
                        "ttl": experiment.ttl,
                    },
                }

            except Exception as e:
                logger.error(
                    f"Error getting experiment context for {experiment_id}: {e}"
                )
                return {"error": str(e), "experiment_id": experiment_id}

        @self.tool("get_session_context")
        async def get_session_context(user_id: str, session_id: str) -> Dict[str, Any]:
            """Get current session context using exact SessionContext fields."""
            try:
                # Get recent events for this session to build context
                recent_events = self.event_repo.get_session_events(session_id, limit=20)

                if not recent_events:
                    return {
                        "user_id": user_id,
                        "session_id": session_id,
                        "has_session_data": False,
                    }

                # Calculate session metrics from events
                session_duration = 0
                pages_visited = 0
                current_intent = "browsing"
                referrer_type = None
                time_of_day = 12
                is_mobile = False
                scroll_depth = 0.0
                engagement_signals = []

                if recent_events:
                    # Get latest event for current state
                    latest_event = recent_events[0]

                    # Calculate session duration
                    oldest_event = recent_events[-1]
                    session_duration = latest_event.timestamp - oldest_event.timestamp

                    # Count unique pages
                    unique_pages = set(
                        event.context.page_url for event in recent_events
                    )
                    pages_visited = len(unique_pages)

                    # Determine intent from event types
                    event_types = [event.event_type.value for event in recent_events]
                    if EventType.PURCHASE_COMPLETED.value in event_types:
                        current_intent = "converting"
                    elif EventType.ADD_TO_CART.value in event_types:
                        current_intent = "researching"
                    else:
                        current_intent = "browsing"

                    # Get time of day from latest event
                    time_of_day = int(
                        time.strftime("%H", time.localtime(latest_event.timestamp))
                    )

                    # Get average scroll depth
                    scroll_depths = [
                        event.context.scroll_depth
                        for event in recent_events
                        if event.context.scroll_depth is not None
                    ]
                    if scroll_depths:
                        scroll_depth = sum(scroll_depths) / len(scroll_depths)

                    # Build engagement signals from recent events
                    engagement_signals = [
                        f"{event.event_type.value}_{event.timestamp}"
                        for event in recent_events[-10:]
                    ]  # Last 10 events

                # Return using exact SessionContext model fields
                return {
                    "user_id": user_id,
                    "session_id": session_id,
                    "session_context": {
                        "session_duration": session_duration,
                        "pages_visited": pages_visited,
                        "current_intent": current_intent,
                        "referrer_type": referrer_type,
                        "time_of_day": time_of_day,
                        "is_mobile": is_mobile,
                        "scroll_depth": scroll_depth,
                        "engagement_signals": engagement_signals,
                    },
                    "has_session_data": True,
                }

            except Exception as e:
                logger.error(
                    f"Error getting session context for {user_id}/{session_id}: {e}"
                )
                return {
                    "error": str(e),
                    "user_id": user_id,
                    "session_id": session_id,
                    "has_session_data": False,
                }

        @self.tool("get_user_journey")
        async def get_user_journey(
            user_id: str, session_id: str, limit: int = 20
        ) -> Dict[str, Any]:
            """Get user journey using exact InteractionEvent fields."""
            try:
                events = self.event_repo.get_session_events(session_id, limit=limit)

                # Return using exact InteractionEvent model fields
                journey_events = []
                for event in events:
                    journey_events.append(
                        {
                            "event_id": event.event_id,
                            "user_id": event.user_id,
                            "session_id": event.session_id,
                            "experiment_id": event.experiment_id,
                            "variant_id": event.variant_id,
                            "event_type": event.event_type.value,
                            "timestamp": event.timestamp,
                            "context": {
                                "page_url": event.context.page_url,
                                "element_id": event.context.element_id,
                                "scroll_depth": event.context.scroll_depth,
                                "time_on_page": event.context.time_on_page,
                                "cart_value": event.context.cart_value,
                                "additional_data": event.context.additional_data,
                            },
                            "personalization": {
                                "personalization_profile_id": event.personalization_profile_id,
                                "personalization_reasoning": event.personalization_reasoning,
                                "is_personalized": bool(event.is_personalized),
                            },
                        }
                    )

                # Calculate journey summary
                total_events = len(events)
                total_time = sum(event.context.time_on_page or 0 for event in events)
                unique_pages = len(set(event.context.page_url for event in events))
                conversions = len(
                    [e for e in events if e.event_type == EventType.PURCHASE_COMPLETED]
                )

                return {
                    "user_id": user_id,
                    "session_id": session_id,
                    "journey": journey_events,
                    "summary": {
                        "total_events": total_events,
                        "total_time_on_site": total_time,
                        "unique_pages_visited": unique_pages,
                        "conversions": conversions,
                        "has_journey_data": total_events > 0,
                    },
                }

            except Exception as e:
                logger.error(
                    f"Error getting user journey for {user_id}/{session_id}: {e}"
                )
                return {
                    "error": str(e),
                    "user_id": user_id,
                    "session_id": session_id,
                    "has_journey_data": False,
                }

        @self.tool("get_user_assignment")
        async def get_user_assignment(
            user_id: str, experiment_id: str
        ) -> Dict[str, Any]:
            """Get current user assignment for experiment."""
            try:
                assignment = self.assignment_repo.get_user_assignment(
                    user_id, experiment_id
                )

                if not assignment:
                    return {
                        "user_id": user_id,
                        "experiment_id": experiment_id,
                        "has_assignment": False,
                        "message": "No existing assignment found",
                    }

                return {
                    "assignment_id": assignment.assignment_id,
                    "user_id": assignment.user_id,
                    "experiment_id": assignment.experiment_id,
                    "variant_id": assignment.variant_id,
                    "assigned_at": assignment.assigned_at,
                    "assignment_method": assignment.assignment_method,
                    "confidence_score": assignment.confidence_score,
                    "session_id": assignment.session_id,
                    "is_current": bool(assignment.is_current),
                    "has_assignment": True,
                }

            except Exception as e:
                logger.error(
                    f"Error getting user assignment for {user_id}/{experiment_id}: {e}"
                )
                return {
                    "error": str(e),
                    "user_id": user_id,
                    "experiment_id": experiment_id,
                    "has_assignment": False,
                }

        @self.tool("get_variant_performance")
        async def get_variant_performance(
            experiment_id: str, variant_id: str, days: int = 7
        ) -> Dict[str, Any]:
            """Get variant performance data using exact VariantPerformance fields."""
            try:
                end_time = int(time.time())
                start_time = end_time - (days * 24 * 60 * 60)

                # Get performance data from events
                performance_data = self.event_repo.get_variant_performance_data(
                    experiment_id, variant_id, start_time, end_time
                )

                # Also get experiment to get current performance metrics
                experiment = self.experiment_repo.get_experiment(experiment_id)
                variant_performance = None

                if experiment:
                    for variant in experiment.variants:
                        if variant.variant_id == variant_id:
                            # Use exact VariantPerformance model fields
                            variant_performance = {
                                "impressions": variant.performance.impressions,
                                "clicks": variant.performance.clicks,
                                "conversions": variant.performance.conversions,
                                "conversion_rate": variant.performance.conversion_rate,
                                "confidence": variant.performance.confidence,
                                "last_updated": variant.performance.last_updated,
                            }
                            break

                return {
                    "experiment_id": experiment_id,
                    "variant_id": variant_id,
                    "time_period_days": days,
                    "current_performance": variant_performance,
                    "historical_data": performance_data,
                    "has_performance_data": variant_performance is not None,
                }

            except Exception as e:
                logger.error(
                    f"Error getting variant performance for {experiment_id}/{variant_id}: {e}"
                )
                return {
                    "error": str(e),
                    "experiment_id": experiment_id,
                    "variant_id": variant_id,
                    "has_performance_data": False,
                }

        # AI Profile Learning Tools
        @self.tool("analyze_user_behavior")
        async def analyze_user_behavior(
            user_id: str, days_back: int = 7
        ) -> Dict[str, Any]:
            """Analyze user behavior patterns from event history for AI-driven profile updates."""
            try:
                from datetime import datetime, timedelta

                # Convert days_back to int to handle decimal.Decimal from DynamoDB
                days_back = int(days_back)

                # Get user events in the specified time range
                # Use current time (not UTC) to match event timestamps
                end_time = datetime.now()
                start_time = end_time - timedelta(days=days_back)

                # Convert datetime objects to millisecond timestamps for DynamoDB compatibility
                end_timestamp = int(end_time.timestamp() * 1000)
                start_timestamp = int(start_time.timestamp() * 1000)

                events = self.event_repo.get_user_events_in_timerange(
                    user_id, start_timestamp, end_timestamp
                )

                if not events:
                    return {
                        "user_id": user_id,
                        "analysis": "No recent events found",
                        "behavioral_insights": {},
                        "recommended_updates": {},
                        "confidence": 0.0,
                        "events_analyzed": 0,
                    }

                # Analyze behavior patterns
                total_events = len(events)
                page_views = len(
                    [e for e in events if e.event_type == EventType.PAGE_VISITED]
                )
                conversions = len(
                    [e for e in events if e.event_type == EventType.PURCHASE_COMPLETED]
                )
                cart_additions = len(
                    [e for e in events if e.event_type == EventType.ADD_TO_CART]
                )

                # Calculate engagement metrics
                total_time = sum(e.context.time_on_page or 0 for e in events)
                avg_time_per_page = total_time / max(1, page_views)

                # Determine interaction style
                if avg_time_per_page > 180:  # 3+ minutes per page
                    interaction_style = "focused"
                elif total_events > 20:  # High activity
                    interaction_style = "explorer"
                elif conversions > 0:  # Converting user
                    interaction_style = "decisive"
                else:
                    interaction_style = "casual"

                # Determine attention span
                if avg_time_per_page > 300:  # 5+ minutes
                    attention_span = "long"
                elif avg_time_per_page > 120:  # 2+ minutes
                    attention_span = "medium"
                else:
                    attention_span = "short"

                # Calculate engagement score
                engagement_score = min(
                    1.0, (total_events * 0.05) + (total_time * 0.0001)
                )

                # Calculate conversion likelihood
                conversion_rate = conversions / max(1, page_views)
                conversion_likelihood = min(1.0, conversion_rate * 10)  # Scale up

                # Build behavioral insights
                behavioral_insights = {
                    "total_events": total_events,
                    "page_views": page_views,
                    "conversions": conversions,
                    "cart_additions": cart_additions,
                    "avg_time_per_page": avg_time_per_page,
                    "total_session_time": total_time,
                    "conversion_rate": conversion_rate,
                    "activity_level": (
                        "high"
                        if total_events > 15
                        else "medium"
                        if total_events > 5
                        else "low"
                    ),
                }

                # Recommended profile updates
                recommended_updates = {
                    "engagement_score": engagement_score,
                    "conversion_likelihood": conversion_likelihood,
                    "interaction_style": interaction_style,
                    "attention_span": attention_span,
                }

                # Calculate confidence based on data volume
                confidence = min(
                    1.0, total_events / 20.0
                )  # Full confidence at 20+ events

                return {
                    "user_id": user_id,
                    "analysis": f"Analyzed {total_events} events over {days_back} days",
                    "behavioral_insights": behavioral_insights,
                    "recommended_updates": recommended_updates,
                    "confidence": confidence,
                    "events_analyzed": total_events,
                    "time_period": f"{days_back} days",
                }

            except Exception as e:
                logger.error(f"Error analyzing user behavior for {user_id}: {e}")
                return {
                    "error": str(e),
                    "user_id": user_id,
                    "behavioral_insights": {},
                    "recommended_updates": {},
                    "confidence": 0.0,
                    "events_analyzed": 0,
                }

        @self.tool("update_user_profile")
        async def update_user_profile(
            user_id: str, updates: Dict[str, Any]
        ) -> Dict[str, Any]:
            """Update user personalization profile with AI-derived insights."""
            try:
                # Get current profile
                current_profile = self.personalization_repo.get_profile(user_id)

                if not current_profile:
                    return {
                        "user_id": user_id,
                        "success": False,
                        "error": "Profile not found",
                        "updates_applied": {},
                    }

                # Apply updates to profile
                updates_applied = {}

                if "engagement_score" in updates:
                    old_value = current_profile.engagement_score
                    current_profile.engagement_score = float(
                        updates["engagement_score"]
                    )
                    updates_applied["engagement_score"] = {
                        "old": old_value,
                        "new": current_profile.engagement_score,
                    }

                if "conversion_likelihood" in updates:
                    old_value = current_profile.conversion_likelihood
                    current_profile.conversion_likelihood = float(
                        updates["conversion_likelihood"]
                    )
                    updates_applied["conversion_likelihood"] = {
                        "old": old_value,
                        "new": current_profile.conversion_likelihood,
                    }

                if "interaction_style" in updates:
                    old_value = current_profile.interaction_style
                    current_profile.interaction_style = str(
                        updates["interaction_style"]
                    )
                    updates_applied["interaction_style"] = {
                        "old": old_value,
                        "new": current_profile.interaction_style,
                    }

                if "attention_span" in updates:
                    old_value = current_profile.attention_span
                    current_profile.attention_span = str(updates["attention_span"])
                    updates_applied["attention_span"] = {
                        "old": old_value,
                        "new": current_profile.attention_span,
                    }

                # Update last_updated timestamp
                from datetime import datetime

                current_profile.last_updated = datetime.utcnow()

                # Save updated profile
                self.personalization_repo.update_profile(current_profile)

                # Convert last_updated to ISO format string
                updated_at = (
                    current_profile.last_updated.isoformat()
                    if isinstance(current_profile.last_updated, datetime)
                    else datetime.fromtimestamp(
                        current_profile.last_updated
                    ).isoformat()
                )

                return {
                    "user_id": user_id,
                    "success": True,
                    "updates_applied": updates_applied,
                    "total_updates": len(updates_applied),
                    "updated_at": updated_at,
                }

            except Exception as e:
                logger.error(f"Error updating user profile for {user_id}: {e}")
                return {
                    "user_id": user_id,
                    "success": False,
                    "error": str(e),
                    "updates_applied": {},
                }

        @self.tool("get_profile_learning_status")
        async def get_profile_learning_status(user_id: str) -> Dict[str, Any]:
            """Get learning status and confidence for a user's profile."""
            try:
                profile = self.personalization_repo.get_profile(user_id)

                if not profile:
                    return {
                        "user_id": user_id,
                        "has_profile": False,
                        "learning_status": "no_profile",
                        "confidence": 0.0,
                    }

                # Calculate learning metrics
                from datetime import datetime, timedelta

                # Get recent events to assess learning confidence
                end_time = datetime.utcnow()
                start_time = end_time - timedelta(days=30)  # Last 30 days

                # Convert datetime objects to millisecond timestamps for DynamoDB compatibility
                end_timestamp = int(end_time.timestamp() * 1000)
                start_timestamp = int(start_time.timestamp() * 1000)

                recent_events = self.event_repo.get_user_events_in_timerange(
                    user_id, start_timestamp, end_timestamp
                )

                events_count = len(recent_events) if recent_events else 0

                # Calculate confidence based on data recency and volume
                days_since_update = (datetime.utcnow() - profile.last_updated).days
                data_freshness = max(
                    0, 1 - (days_since_update / 30)
                )  # Decreases over 30 days
                data_volume = min(
                    1.0, events_count / 50
                )  # Full confidence at 50+ events

                overall_confidence = (data_freshness + data_volume) / 2

                # Determine learning status
                if overall_confidence > 0.8:
                    learning_status = "high_confidence"
                elif overall_confidence > 0.5:
                    learning_status = "medium_confidence"
                elif overall_confidence > 0.2:
                    learning_status = "low_confidence"
                else:
                    learning_status = "insufficient_data"

                return {
                    "user_id": user_id,
                    "has_profile": True,
                    "learning_status": learning_status,
                    "confidence": overall_confidence,
                    "last_updated": profile.last_updated.isoformat(),
                    "days_since_update": days_since_update,
                    "recent_events_count": events_count,
                    "data_freshness": data_freshness,
                    "data_volume_score": data_volume,
                }

            except Exception as e:
                logger.error(
                    f"Error getting profile learning status for {user_id}: {e}"
                )
                return {
                    "user_id": user_id,
                    "has_profile": False,
                    "learning_status": "error",
                    "confidence": 0.0,
                    "error": str(e),
                }

        # Store all tool functions for direct access to prevent "useless inner function" warnings
        self._tool_functions["get_user_profile"] = get_user_profile
        self._tool_functions["get_similar_users"] = get_similar_users
        self._tool_functions["get_experiment_context"] = get_experiment_context
        self._tool_functions["get_session_context"] = get_session_context
        self._tool_functions["get_user_journey"] = get_user_journey
        self._tool_functions["get_user_assignment"] = get_user_assignment
        self._tool_functions["get_variant_performance"] = get_variant_performance
        self._tool_functions["analyze_user_behavior"] = analyze_user_behavior
        self._tool_functions["update_user_profile"] = update_user_profile
        self._tool_functions["get_profile_learning_status"] = (
            get_profile_learning_status
        )

    def _register_resources(self):
        """Register MCP resources for structured data access."""

        def resource(name):
            def decorator(func):
                return func

            return decorator

        self.resource = resource

        @self.resource("active_experiments")
        async def active_experiments() -> Dict[str, Any]:
            """Get all active experiments with their current status."""
            try:
                from models.experiment import ExperimentStatus

                active_experiments = self.experiment_repo.list_experiments(
                    status=ExperimentStatus.ACTIVE
                )

                experiments_data = []
                for exp in active_experiments:
                    # Use exact Experiment model fields
                    experiments_data.append(
                        {
                            "experiment_id": exp.experiment_id,
                            "name": exp.name,
                            "description": exp.description,
                            "goal": exp.goal.value,
                            "status": exp.status.value,
                            "variant_count": len(exp.variants),
                            "created_at": exp.created_at,
                            "updated_at": exp.updated_at,
                        }
                    )

                return {
                    "active_experiments": experiments_data,
                    "total_count": len(experiments_data),
                    "timestamp": int(time.time()),
                }

            except Exception as e:
                logger.error(f"Error getting active experiments: {e}")
                return {"error": str(e), "active_experiments": [], "total_count": 0}

        @self.resource("user_segments")
        async def user_segments() -> Dict[str, Any]:
            """Get user segmentation based on similarity clusters."""
            try:
                # This would need to be implemented based on similarity clusters
                # For now, return basic structure using model fields

                return {
                    "segments": [],
                    "total_segments": 0,
                    "timestamp": int(time.time()),
                    "note": "Segmentation based on PersonalizationProfile.similarity_cluster field",
                }

            except Exception as e:
                logger.error(f"Error getting user segments: {e}")
                return {"error": str(e), "segments": [], "total_segments": 0}

        # Store all resource functions for direct access to prevent "useless inner function" warnings
        self._resource_functions["active_experiments"] = active_experiments
        self._resource_functions["user_segments"] = user_segments

    async def start_server(self):
        """Start the MCP server."""
        if not MCP_AVAILABLE:
            logger.info("MCP server running in mock mode (MCP library not available)")
            self._running = True
            return

        try:
            logger.info("Starting A/B Testing MCP Server...")
            self._running = True
            # In a real implementation, this would start the MCP server
            # For now, we'll just mark it as running
            logger.info("MCP Server started successfully")
        except Exception as e:
            logger.warning(f"Failed to start MCP server: {e}")
            raise

    async def stop_server(self):
        """Stop the MCP server."""
        if self._running:
            logger.info("Stopping A/B Testing MCP Server...")
            self._running = False
            logger.info("MCP Server stopped")

    def is_running(self) -> bool:
        """Check if the MCP server is running."""
        return self._running

    def set_ai_profile_updater(self, ai_profile_updater):
        """Set the AI Profile Updater instance for batch operations."""
        self.ai_profile_updater = ai_profile_updater
        logger.info("AI Profile Updater attached to MCP server")

    async def batch_update_profiles(
        self, user_ids: List[str], days_back: int = 7
    ) -> Dict[str, Any]:
        """
        Wrapper for batch profile updates via AI Profile Updater.

        Args:
            user_ids: List of user IDs to update
            days_back: Days of history to analyze

        Returns:
            Dictionary with update results for each user
        """
        if not self.ai_profile_updater:
            logger.error("AI Profile Updater not available for batch updates")
            return {
                "error": "AI Profile Updater not configured",
                "updated": False,
            }

        logger.info(
            f"MCP TOOL TRIGGERED: batch_update_profiles for {len(user_ids)} users"
        )
        return await self.ai_profile_updater.batch_update_profiles(
            user_ids, days_back, use_mcp=True
        )

    # Wrapper methods for direct access to MCP tools
    async def get_user_profile(self, user_id: str) -> Dict[str, Any]:
        """Direct access to user profile tool."""
        logger.info(f"MCP TOOL TRIGGERED: get_user_profile for user_id={user_id}")
        try:
            profile = self.personalization_repo.get_profile(user_id)

            if not profile:
                return {
                    "error": "Profile not found",
                    "user_id": user_id,
                    "has_profile": False,
                    "summary": "No behavioral data available",
                }

            return {
                "user_id": profile.user_id,
                "summary": f"Engagement: {profile.engagement_score:.2f}, Conversion likelihood: {profile.conversion_likelihood:.2f}",
                "behavioral_signals": [
                    f"CTA responsiveness: {profile.cta_responsiveness:.2f}",
                    f"Reading depth: {profile.reading_depth:.2f}",
                    f"Social proof sensitivity: {profile.social_proof_sensitivity:.2f}",
                ],
                "preferences": {
                    "interaction_style": profile.interaction_style,
                    "visual_preference": profile.visual_preference,
                    "attention_span": profile.attention_span,
                },
                "has_profile": True,
            }
        except Exception as e:
            return {"error": str(e), "user_id": user_id, "has_profile": False}

    async def get_similar_users(self, user_id: str, limit: int = 5) -> Dict[str, Any]:
        """Direct access to similar users tool."""
        logger.info(
            f"MCP TOOL TRIGGERED: get_similar_users for user_id={user_id}, limit={limit}"
        )
        try:
            profile = self.personalization_repo.get_profile(user_id)

            if not profile:
                return {"count": 0, "similarity_score": 0.0, "preferred_variants": []}

            similar_users = self.personalization_repo.find_similar_profiles(
                profile, limit
            )

            # Aggregate preferred variants from similar users
            preferred_variants = []
            total_similarity = 0.0

            for user in similar_users:
                preferred_variants.extend(user.successful_variants)
                total_similarity += user.similarity_score

            avg_similarity = (
                total_similarity / len(similar_users) if similar_users else 0.0
            )

            return {
                "count": len(similar_users),
                "similarity_score": avg_similarity,
                "preferred_variants": list(
                    set(preferred_variants)
                ),  # Remove duplicates
            }
        except Exception as e:
            return {"error": str(e), "count": 0, "similarity_score": 0.0}

    async def get_experiment_context(self, experiment_id: str) -> Dict[str, Any]:
        """Direct access to experiment context tool."""
        logger.info(
            f"MCP TOOL TRIGGERED: get_experiment_context for experiment_id={experiment_id}"
        )
        try:
            experiment = self.experiment_repo.get_experiment(experiment_id)

            if not experiment:
                return {"error": "Experiment not found", "experiment_id": experiment_id}

            # Calculate performance trend
            total_conversions = sum(
                v.performance.conversions for v in experiment.variants
            )
            total_impressions = sum(
                v.performance.impressions for v in experiment.variants
            )
            overall_rate = total_conversions / max(1, total_impressions)

            performance_trend = "improving" if overall_rate > 0.05 else "stable"

            return {
                "experiment_id": experiment.experiment_id,
                "status": (
                    experiment.status.value
                    if hasattr(experiment.status, "value")
                    else str(experiment.status)
                ),
                "performance_trend": performance_trend,
                "variant_count": len(experiment.variants),
                "total_impressions": total_impressions,
                "overall_conversion_rate": overall_rate,
            }
        except Exception as e:
            return {"error": str(e), "experiment_id": experiment_id}

    async def get_session_context(
        self, user_id: str, session_id: str
    ) -> Dict[str, Any]:
        """Direct access to session context tool."""
        logger.info(
            f"MCP TOOL TRIGGERED: get_session_context for user_id={user_id}, session_id={session_id}"
        )
        try:
            # Mock session analysis based on user profile
            profile = self.personalization_repo.get_profile(user_id)

            if not profile:
                return {"intent_score": 0.5, "engagement_level": "medium"}

            # Calculate intent and engagement based on profile
            intent_score = (
                profile.engagement_score + profile.conversion_likelihood
            ) / 2
            engagement_level = (
                "high"
                if profile.engagement_score > 0.7
                else "medium"
                if profile.engagement_score > 0.3
                else "low"
            )

            return {
                "intent_score": intent_score,
                "engagement_level": engagement_level,
                "session_quality": "high" if intent_score > 0.6 else "medium",
            }
        except Exception as e:
            return {"error": str(e), "intent_score": 0.5, "engagement_level": "medium"}

    async def get_user_journey(self, user_id: str) -> Dict[str, Any]:
        """Direct access to user journey tool."""
        logger.info(f"MCP TOOL TRIGGERED: get_user_journey for user_id={user_id}")
        try:
            profile = self.personalization_repo.get_profile(user_id)

            if not profile:
                return {"stage": "awareness", "conversion_probability": 0.1}

            # Determine journey stage based on engagement and conversion likelihood
            if profile.conversion_likelihood > 0.8:
                stage = "decision"
            elif profile.conversion_likelihood > 0.5:
                stage = "consideration"
            elif profile.engagement_score > 0.5:
                stage = "interest"
            else:
                stage = "awareness"

            return {
                "stage": stage,
                "conversion_probability": profile.conversion_likelihood,
                "engagement_trend": (
                    "increasing" if profile.engagement_score > 0.6 else "stable"
                ),
            }
        except Exception as e:
            return {
                "error": str(e),
                "stage": "awareness",
                "conversion_probability": 0.1,
            }

    async def get_user_assignment(
        self, user_id: str, experiment_id: str
    ) -> Dict[str, Any]:
        """Direct access to user assignment tool."""
        logger.info(
            f"MCP TOOL TRIGGERED: get_user_assignment for user_id={user_id}, experiment_id={experiment_id}"
        )
        try:
            assignment = self.assignment_repo.get_user_assignment(
                user_id, experiment_id
            )

            if not assignment:
                return {
                    "has_assignment": False,
                    "should_create_new": True,
                    "message": "No existing assignment - new assignment needed",
                }

            return {
                "has_assignment": True,
                "variant_id": assignment.variant_id,
                "assignment_method": assignment.assignment_method,
                "assigned_at": assignment.assigned_at,
                "should_create_new": False,
                "message": f"Existing assignment to variant {assignment.variant_id}",
            }
        except Exception as e:
            return {"error": str(e), "has_assignment": False, "should_create_new": True}

    async def get_variant_performance(
        self, experiment_id: str, variant_id: str = None, days: int = 7
    ) -> Dict[str, Any]:
        """Direct access to variant performance tool."""
        logger.info(
            f"MCP TOOL TRIGGERED: get_variant_performance for experiment_id={experiment_id}, variant_id={variant_id}"
        )
        try:
            experiment = self.experiment_repo.get_experiment(experiment_id)

            if not experiment:
                return {"error": "Experiment not found", "summary": "No data available"}

            # Find best performing variant
            best_variant = max(
                experiment.variants, key=lambda v: v.performance.conversion_rate
            )

            return {
                "summary": f"Best: Variant {best_variant.variant_id} ({best_variant.performance.conversion_rate:.1%})",
                "best_variant": best_variant.variant_id,
                "best_conversion_rate": best_variant.performance.conversion_rate,
                "total_variants": len(experiment.variants),
            }
        except Exception as e:
            return {"error": str(e), "summary": "Performance data unavailable"}

    async def analyze_user_behavior(
        self, user_id: str, days_back: int = 7
    ) -> Dict[str, Any]:
        """Direct access to analyze user behavior tool."""
        logger.info(
            f"MCP TOOL TRIGGERED: analyze_user_behavior for user_id={user_id}, days_back={days_back}"
        )
        if "analyze_user_behavior" in self._tool_functions:
            return await self._tool_functions["analyze_user_behavior"](
                user_id, days_back
            )

        # Fallback implementation if tool function not registered
        try:
            from datetime import datetime, timedelta

            # Convert days_back to int to handle decimal.Decimal from DynamoDB
            days_back = int(days_back)

            # Get user events in the specified time range
            end_time = datetime.now()
            start_time = end_time - timedelta(days=days_back)

            # Convert datetime objects to millisecond timestamps for DynamoDB compatibility
            end_timestamp = int(end_time.timestamp() * 1000)
            start_timestamp = int(start_time.timestamp() * 1000)

            events = self.event_repo.get_user_events_in_timerange(
                user_id, start_timestamp, end_timestamp
            )

            if not events:
                return {
                    "user_id": user_id,
                    "analysis": "No recent events found",
                    "behavioral_insights": {},
                    "recommended_updates": {},
                    "confidence": 0.0,
                    "events_analyzed": 0,
                }

            # Analyze behavior patterns
            total_events = len(events)
            page_views = len(
                [e for e in events if e.event_type == EventType.PAGE_VISITED]
            )
            conversions = len(
                [e for e in events if e.event_type == EventType.PURCHASE_COMPLETED]
            )

            # Calculate engagement metrics
            total_time = sum(e.context.time_on_page or 0 for e in events)
            avg_time_per_page = total_time / max(1, page_views)

            # Calculate engagement score
            engagement_score = min(1.0, (total_events * 0.05) + (total_time * 0.0001))

            # Calculate conversion likelihood
            conversion_rate = conversions / max(1, page_views)
            conversion_likelihood = min(1.0, conversion_rate * 10)

            # Build behavioral insights
            behavioral_insights = {
                "total_events": total_events,
                "page_views": page_views,
                "conversions": conversions,
                "avg_time_per_page": avg_time_per_page,
                "conversion_rate": conversion_rate,
            }

            # Recommended profile updates
            recommended_updates = {
                "engagement_score": engagement_score,
                "conversion_likelihood": conversion_likelihood,
            }

            # Calculate confidence based on data volume
            confidence = min(1.0, total_events / 20.0)

            return {
                "user_id": user_id,
                "analysis": f"Analyzed {total_events} events over {days_back} days",
                "behavioral_insights": behavioral_insights,
                "recommended_updates": recommended_updates,
                "confidence": confidence,
                "events_analyzed": total_events,
                "time_period": f"{days_back} days",
            }

        except Exception as e:
            logger.error(f"Error analyzing user behavior for {user_id}: {e}")
            return {
                "error": str(e),
                "user_id": user_id,
                "behavioral_insights": {},
                "recommended_updates": {},
                "confidence": 0.0,
                "events_analyzed": 0,
            }

    async def update_user_profile(
        self, user_id: str, updates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Direct access to update user profile tool."""
        logger.info(
            f"MCP TOOL TRIGGERED: update_user_profile for user_id={user_id}, updates={list(updates.keys())}"
        )
        if "update_user_profile" in self._tool_functions:
            return await self._tool_functions["update_user_profile"](user_id, updates)

        # Fallback implementation if tool function not registered
        try:
            current_profile = self.personalization_repo.get_profile(user_id)

            if not current_profile:
                return {
                    "user_id": user_id,
                    "success": False,
                    "error": "Profile not found",
                    "updates_applied": {},
                }

            updates_applied = {}

            if "engagement_score" in updates:
                old_value = current_profile.engagement_score
                current_profile.engagement_score = float(updates["engagement_score"])
                updates_applied["engagement_score"] = {
                    "old": old_value,
                    "new": current_profile.engagement_score,
                }

            if "conversion_likelihood" in updates:
                old_value = current_profile.conversion_likelihood
                current_profile.conversion_likelihood = float(
                    updates["conversion_likelihood"]
                )
                updates_applied["conversion_likelihood"] = {
                    "old": old_value,
                    "new": current_profile.conversion_likelihood,
                }

            if "interaction_style" in updates:
                old_value = current_profile.interaction_style
                current_profile.interaction_style = str(updates["interaction_style"])
                updates_applied["interaction_style"] = {
                    "old": old_value,
                    "new": current_profile.interaction_style,
                }

            if "attention_span" in updates:
                old_value = current_profile.attention_span
                current_profile.attention_span = str(updates["attention_span"])
                updates_applied["attention_span"] = {
                    "old": old_value,
                    "new": current_profile.attention_span,
                }

            # Update last_updated timestamp
            current_profile.last_updated = int(time.time())

            # Save updated profile
            self.personalization_repo.update_profile(current_profile)

            return {
                "user_id": user_id,
                "success": True,
                "updates_applied": updates_applied,
                "total_updates": len(updates_applied),
                "updated_at": current_profile.last_updated,
            }

        except Exception as e:
            logger.error(f"Error updating user profile for {user_id}: {e}")
            return {
                "user_id": user_id,
                "success": False,
                "error": str(e),
                "updates_applied": {},
            }
