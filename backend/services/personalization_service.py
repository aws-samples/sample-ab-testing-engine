"""
Personalization service that bridges user context with AI-powered personalization.
Manages personalization profiles and provides context enrichment for variant selection.
"""

import logging
from typing import Optional, Dict, Any, List
from models.user_context import UserContext
from models.events import EventType
from models.personalization import (
    PersonalizationProfile,
    SessionContext,
    PersonalizationEvent,
    SimilarUser,
)
from repositories.personalization_repository import PersonalizationRepository
from repositories.event_repository import EventRepository
import time

logger = logging.getLogger(__name__)


class PersonalizationService:
    """Service for managing user personalization profiles and context enrichment."""

    def __init__(self):
        self.personalization_repo = PersonalizationRepository()
        self.event_repo = EventRepository()

    async def get_or_create_profile(
        self, user_context: UserContext
    ) -> PersonalizationProfile:
        """Get existing personalization profile or create a new one."""
        try:
            # Try to get existing profile
            profile = self.personalization_repo.get_profile(user_context.user_id)

            if profile:
                # Update profile with current session data
                await self._update_profile_from_context(profile, user_context)
                return profile

            # Create new profile
            profile = await self._create_profile_from_context(user_context)
            self.personalization_repo.create_profile(profile)

            logger.info(
                f"Created new personalization profile for user {user_context.user_id}"
            )
            return profile

        except Exception as e:
            logger.error(
                f"Failed to get/create personalization profile for user {user_context.user_id}: {e}"
            )
            # Return default profile on error
            return PersonalizationProfile(user_id=user_context.user_id)

    async def _create_profile_from_context(
        self, user_context: UserContext
    ) -> PersonalizationProfile:
        """Create a new personalization profile from user context."""

        # Extract behavioral signals from context
        engagement_score = self._calculate_initial_engagement(user_context)
        conversion_likelihood = self._calculate_initial_conversion_likelihood(
            user_context
        )

        # Determine interaction style from device and behavior
        interaction_style = self._determine_interaction_style(user_context)

        # Set attention span based on device and referrer
        attention_span = self._determine_attention_span(user_context)

        # Set visual preference based on device
        visual_preference = self._determine_visual_preference(user_context)

        profile = PersonalizationProfile(
            user_id=user_context.user_id,
            engagement_score=engagement_score,
            conversion_likelihood=conversion_likelihood,
            interaction_style=interaction_style,
            attention_span=attention_span,
            visual_preference=visual_preference,
            device_type=user_context.device_type,
            visit_frequency="new",
            similarity_cluster=f"cluster_{user_context.device_type}_{interaction_style}",  # Generate cluster ID
            confidence_score=0.3,  # Low confidence for new profile
            last_updated=int(time.time()),
        )

        return profile

    async def _update_profile_from_context(
        self, profile: PersonalizationProfile, user_context: UserContext
    ):
        """Update existing profile with current context."""

        # Update device type if changed
        if profile.device_type != user_context.device_type:
            profile.device_type = user_context.device_type

        # Update visit frequency
        profile.visit_frequency = "returning"

        # Increase confidence score gradually
        profile.confidence_score = min(1.0, profile.confidence_score + 0.1)

        # Update timestamp
        profile.last_updated = int(time.time())

        # Save updated profile
        self.personalization_repo.update_profile(profile)

    def _calculate_initial_engagement(self, user_context: UserContext) -> float:
        """Calculate basic initial engagement score from context.

        Note: Advanced engagement calculation is now handled by AI Profile Updater
        using event history analysis. This provides a simple fallback for new users.
        """
        return 0.5  # Default engagement score for new users

    def _calculate_initial_conversion_likelihood(
        self, user_context: UserContext
    ) -> float:
        """Calculate basic initial conversion likelihood from context.

        Note: Advanced conversion likelihood calculation is now handled by AI Profile Updater
        using behavioral analysis. This provides a simple fallback for new users.
        """
        return 0.3  # Default conversion likelihood for new users

    def _determine_interaction_style(self, user_context: UserContext) -> str:
        """Determine basic interaction style from context.

        Note: Advanced interaction style determination is now handled by AI Profile Updater
        using behavioral pattern analysis. This provides a simple fallback for new users.
        """
        return "explorer" if bool(user_context.is_mobile) else "casual"

    def _determine_attention_span(self, user_context: UserContext) -> str:
        """Determine basic attention span from context.

        Note: Advanced attention span analysis is now handled by AI Profile Updater
        using scroll behavior and session duration analysis. This provides a simple fallback.
        """
        return "short" if bool(user_context.is_mobile) else "medium"

    def _determine_visual_preference(self, user_context: UserContext) -> str:
        """Determine basic visual preference from context.

        Note: This is a simple device-based fallback. Advanced visual preference learning
        is handled by AI Profile Updater through user interaction analysis.
        """
        return "minimal" if bool(user_context.is_mobile) else "balanced"

    async def enrich_context_with_personalization(
        self, user_context: UserContext
    ) -> Dict[str, Any]:
        """Enrich user context with personalization data for AI decision making."""
        try:
            # Get personalization profile
            profile = await self.get_or_create_profile(user_context)

            # Get similar users for collaborative filtering
            similar_users = await self._get_similar_users(profile)

            # Create session context from current data
            session_context = await self._create_session_context(user_context, profile)

            # Build enriched context
            enriched_context = {
                "personalization_profile": {
                    "engagement_score": profile.engagement_score,
                    "conversion_likelihood": profile.conversion_likelihood,
                    "interaction_style": profile.interaction_style,
                    "attention_span": profile.attention_span,
                    "visual_preference": profile.visual_preference,
                    "successful_variants": profile.successful_variants,
                    "confidence_score": profile.confidence_score,
                },
                "similar_users": {
                    "count": len(similar_users),
                    "avg_conversion_rate": sum(u.conversion_rate for u in similar_users)
                    / max(1, len(similar_users)),
                    "preferred_variants": self._get_preferred_variants_from_similar_users(
                        similar_users
                    ),
                    "shared_characteristics": self._get_common_characteristics(
                        similar_users
                    ),
                },
                "session_context": session_context.dict() if session_context else {},
                "behavioral_signals": self._extract_behavioral_signals(
                    profile, user_context
                ),
            }

            return enriched_context

        except Exception as e:
            logger.error(f"Failed to enrich context with personalization: {e}")
            return {}

    async def _get_similar_users(
        self, profile: PersonalizationProfile
    ) -> List[SimilarUser]:
        """Get similar users for collaborative filtering."""
        try:
            return self.personalization_repo.find_similar_profiles(profile, limit=10)
        except Exception as e:
            logger.error(f"Failed to get similar users: {e}")
            return []

    async def _create_session_context(
        self, user_context: UserContext, profile: PersonalizationProfile
    ) -> Optional[SessionContext]:
        """Create session context from user context and profile."""
        try:
            # Get recent events for this session to calculate metrics
            recent_events = self.event_repo.get_session_events(
                user_context.session_id, limit=50
            )

            session_duration = int(time.time()) - user_context.timestamp
            pages_visited = len(
                set(
                    event.context.page_url
                    for event in recent_events
                    if hasattr(event.context, "page_url")
                )
            )

            # Determine current intent
            current_intent = self._determine_current_intent(user_context, recent_events)

            # Calculate engagement signals
            engagement_signals = self._extract_engagement_signals(recent_events)

            return SessionContext(
                session_duration=max(0, session_duration),
                pages_visited=max(1, pages_visited),
                current_intent=current_intent,
                time_of_day=int(time.strftime("%H")),
                is_mobile=bool(user_context.is_mobile),
                scroll_depth=0.0,  # Would be tracked by frontend
                engagement_signals=engagement_signals,
            )

        except Exception as e:
            logger.error(f"Failed to create session context: {e}")
            return None

    def _determine_current_intent(
        self, user_context: UserContext, recent_events
    ) -> str:
        """Determine current user intent from context and events."""
        page_url = user_context.current_session.current_page.lower()

        # Check for conversion intent
        if "cart" in page_url or "checkout" in page_url:
            return "converting"

        # Check for research intent
        product_views = sum(
            1 for event in recent_events if event.event_type == EventType.PRODUCT_VIEWED
        )
        if product_views > 2 or "product" in page_url:
            return "researching"

        return "browsing"

    def _extract_engagement_signals(self, recent_events) -> List[str]:
        """Extract engagement signals from recent events."""
        signals = []

        for event in recent_events:
            if event.event_type == EventType.BUTTON_CLICKED:
                signals.append("button_click")
            elif event.event_type == EventType.PRODUCT_VIEWED:
                signals.append("product_view")
            elif event.event_type == EventType.CONVERSION:
                signals.append("conversion")

        return signals[-10:]  # Keep last 10 signals

    def _get_preferred_variants_from_similar_users(
        self, similar_users: List[SimilarUser]
    ) -> List[str]:
        """Get preferred variants from similar users."""
        variant_scores = {}

        for user in similar_users:
            for variant in user.successful_variants:
                variant_scores[variant] = (
                    variant_scores.get(variant, 0) + user.similarity_score
                )

        # Return top 3 variants
        sorted_variants = sorted(
            variant_scores.items(), key=lambda x: x[1], reverse=True
        )
        return [variant for variant, _ in sorted_variants[:3]]

    def _get_common_characteristics(
        self, similar_users: List[SimilarUser]
    ) -> List[str]:
        """Get common characteristics from similar users."""
        all_characteristics = []
        for user in similar_users:
            all_characteristics.extend(user.shared_characteristics)

        # Count occurrences and return most common
        char_counts = {}
        for char in all_characteristics:
            char_counts[char] = char_counts.get(char, 0) + 1

        sorted_chars = sorted(char_counts.items(), key=lambda x: x[1], reverse=True)
        return [char for char, _ in sorted_chars[:5]]

    def _extract_behavioral_signals(
        self, profile: PersonalizationProfile, user_context: UserContext
    ) -> List[str]:
        """Extract behavioral signals for AI decision making."""
        signals = []

        if profile.engagement_score > 0.7:
            signals.append("high_engagement")
        elif profile.engagement_score < 0.3:
            signals.append("low_engagement")

        if profile.conversion_likelihood > 0.7:
            signals.append("high_conversion_intent")
        elif profile.conversion_likelihood < 0.3:
            signals.append("low_conversion_intent")

        signals.append(f"interaction_style_{profile.interaction_style}")
        signals.append(f"attention_span_{profile.attention_span}")
        signals.append(f"visual_preference_{profile.visual_preference}")

        if bool(user_context.is_mobile):
            signals.append("mobile_user")

        return signals

    async def record_variant_outcome(
        self, user_id: str, variant_id: str, outcome: str, confidence: float = 0.5
    ):
        """Record the outcome of a variant selection for learning."""
        try:
            # Create personalization event
            event = PersonalizationEvent(
                variant_shown=variant_id, outcome=outcome, confidence=confidence
            )

            # Update variant performance in profile
            performance_score = {
                "conversion": 0.9,
                "purchase": 0.95,
                "cart_add": 0.8,
                "engagement": 0.6,
            }.get(outcome, 0.5)

            self.personalization_repo.update_variant_performance(
                user_id, variant_id, performance_score
            )
            logger.info(
                f"Updated variant performance: user={user_id}, variant={variant_id}, score={performance_score}"
            )

            # Add to successful variants if it performed well (this is also done in update_variant_performance)
            if performance_score > 0.7:
                self.personalization_repo.add_successful_variant(user_id, variant_id)
                logger.info(
                    f"Added {variant_id} to successful variants for user {user_id}"
                )

            logger.info(
                f"Recorded variant outcome: user={user_id}, variant={variant_id}, outcome={outcome}, performance_score={performance_score}"
            )

        except Exception as e:
            logger.error(f"Failed to record variant outcome: {e}")
