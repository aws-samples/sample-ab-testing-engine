"""
Repository for managing AI personalization profiles and behavioral data.
"""

from typing import List, Optional
from repositories.base_repository import BaseRepository
from models.personalization import (
    PersonalizationProfile,
    SimilarUser,
)
import time
import logging

logger = logging.getLogger(__name__)


class PersonalizationRepository(BaseRepository):
    """Repository for PersonalizationProfile table operations."""

    def __init__(self, table_name: str = None, region_name: str = None):
        import os

        if table_name is None:
            environment = os.getenv("ENVIRONMENT", "dev")
            table_name = os.getenv(
                "PERSONALIZATION_TABLE", f"ab-testing-personalization-{environment}"
            )
        if region_name is None:
            region_name = os.getenv("AWS_REGION", "us-east-1")
        super().__init__(table_name, region_name)

    def create_profile(self, profile: PersonalizationProfile) -> bool:
        """Create a new personalization profile."""
        try:
            return self.put_item(profile)
        except Exception as e:
            logger.warning(f"Failed to create personalization profile: {e}")
            raise

    def get_profile(self, user_id: str) -> Optional[PersonalizationProfile]:
        """Get personalization profile by user ID."""
        try:
            key = {"user_id": user_id}
            return self.get_item(key, PersonalizationProfile)
        except Exception as e:
            logger.warning(
                f"Failed to get personalization profile for user {user_id}: {e}"
            )
            raise

    def update_profile(self, profile: PersonalizationProfile) -> bool:
        """Update an existing personalization profile."""
        try:
            # Update the last_updated timestamp
            profile.last_updated = int(time.time())
            return self.put_item(profile)
        except Exception as e:
            logger.warning(
                f"Failed to update personalization profile for user {profile.user_id}: {e}"
            )
            raise

    def update_engagement_score(self, user_id: str, engagement_score: float) -> bool:
        """Update user engagement score."""
        try:
            key = {"user_id": user_id}
            update_expression = "SET engagement_score = :score, last_updated = :updated"
            expression_values = {
                ":score": engagement_score,
                ":updated": int(time.time()),
            }

            return self.update_item(key, update_expression, expression_values)
        except Exception as e:
            logger.warning(f"Failed to update engagement score for user {user_id}: {e}")
            raise

    def update_variant_performance(
        self, user_id: str, variant_id: str, performance_score: float
    ) -> bool:
        """Update variant performance for a user."""
        try:
            # First get the profile to update variant_performance dict
            profile = self.get_profile(user_id)
            if not profile:
                # Create new profile if doesn't exist
                profile = PersonalizationProfile(user_id=user_id)

            # Update variant performance
            profile.variant_performance[variant_id] = performance_score
            profile.last_updated = int(time.time())

            # Add to successful variants if performance is good
            if (
                performance_score > 0.7
                and variant_id not in profile.successful_variants
            ):
                profile.successful_variants.append(variant_id)

            return self.update_profile(profile)
        except Exception as e:
            logger.warning(
                f"Failed to update variant performance for user {user_id}, variant {variant_id}: {e}"
            )
            raise

    def add_successful_variant(self, user_id: str, variant_id: str) -> bool:
        """Add a variant to user's successful variants list."""
        try:
            profile = self.get_profile(user_id)
            if not profile:
                profile = PersonalizationProfile(user_id=user_id)

            if variant_id not in profile.successful_variants:
                profile.successful_variants.append(variant_id)
                profile.last_updated = int(time.time())
                return self.update_profile(profile)

            return True
        except Exception as e:
            logger.warning(f"Failed to add successful variant for user {user_id}: {e}")
            raise

    def update_similarity_cluster(self, user_id: str, cluster_id: str) -> bool:
        """Update user's similarity cluster."""
        try:
            key = {"user_id": user_id}
            update_expression = (
                "SET similarity_cluster = :cluster, last_updated = :updated"
            )
            expression_values = {":cluster": cluster_id, ":updated": int(time.time())}

            return self.update_item(key, update_expression, expression_values)
        except Exception as e:
            logger.warning(f"Failed to update similarity cluster for user {user_id}: {e}")
            raise

    def get_similar_users(
        self, cluster_id: str, limit: Optional[int] = 20
    ) -> List[PersonalizationProfile]:
        """Get users in the same similarity cluster."""
        try:
            key_condition = "similarity_cluster = :cluster"
            expression_values = {":cluster": cluster_id}

            return self.query(
                key_condition_expression=key_condition,
                expression_attribute_values=expression_values,
                index_name="similarity-cluster-index",
                limit=limit,
                scan_index_forward=False,  # Most recent first
                model_class=PersonalizationProfile,
            )
        except Exception as e:
            logger.warning(f"Failed to get similar users for cluster {cluster_id}: {e}")
            raise

    def find_similar_profiles(
        self, target_profile: PersonalizationProfile, limit: Optional[int] = 10
    ) -> List[SimilarUser]:
        """Find users with similar behavioral patterns."""
        try:
            # Simple similarity matching based on engagement score and interaction style
            # In production, this would use more sophisticated ML algorithms

            similar_users = []

            # If user has a similarity cluster, get users from that cluster
            if target_profile.similarity_cluster:
                cluster_users = self.get_similar_users(
                    target_profile.similarity_cluster, limit * 2
                )

                for user in cluster_users:
                    if user.user_id == target_profile.user_id:
                        continue

                    # Calculate simple similarity score
                    similarity_score = self._calculate_similarity_score(
                        target_profile, user
                    )

                    if similarity_score > 0.5:  # Threshold for similarity
                        similar_user = SimilarUser(
                            user_id=user.user_id,
                            similarity_score=similarity_score,
                            shared_characteristics=self._get_shared_characteristics(
                                target_profile, user
                            ),
                            conversion_rate=sum(user.variant_performance.values())
                            / max(1, len(user.variant_performance)),
                            successful_variants=user.successful_variants,
                            variant_conversion_rates=user.variant_performance,
                            engagement_score=user.engagement_score,
                            interaction_style=user.interaction_style,
                        )
                        similar_users.append(similar_user)

            # Sort by similarity score and return top matches
            similar_users.sort(key=lambda x: x.similarity_score, reverse=True)
            return similar_users[:limit]

        except Exception as e:
            logger.warning(
                f"Failed to find similar profiles for user {target_profile.user_id}: {e}"
            )
            raise

    def _calculate_similarity_score(
        self, profile1: PersonalizationProfile, profile2: PersonalizationProfile
    ) -> float:
        """Calculate similarity score between two profiles."""
        try:
            score = 0.0
            factors = 0

            # Engagement score similarity (weight: 0.3)
            if abs(profile1.engagement_score - profile2.engagement_score) < 0.2:
                score += 0.3
            factors += 1

            # Interaction style similarity (weight: 0.2)
            if profile1.interaction_style == profile2.interaction_style:
                score += 0.2
            factors += 1

            # Content preferences overlap (weight: 0.2)
            common_preferences = set(profile1.content_preferences) & set(
                profile2.content_preferences
            )
            if common_preferences:
                overlap_ratio = len(common_preferences) / max(
                    1,
                    len(
                        set(profile1.content_preferences)
                        | set(profile2.content_preferences)
                    ),
                )
                score += 0.2 * overlap_ratio
            factors += 1

            # Conversion likelihood similarity (weight: 0.15)
            if (
                abs(profile1.conversion_likelihood - profile2.conversion_likelihood)
                < 0.2
            ):
                score += 0.15
            factors += 1

            # Visual preference similarity (weight: 0.15)
            if profile1.visual_preference == profile2.visual_preference:
                score += 0.15
            factors += 1

            return min(1.0, score)

        except Exception as e:
            logger.error(f"Failed to calculate similarity score: {e}")
            return 0.0

    def _get_shared_characteristics(
        self, profile1: PersonalizationProfile, profile2: PersonalizationProfile
    ) -> List[str]:
        """Get shared characteristics between two profiles."""
        characteristics = []

        if profile1.interaction_style == profile2.interaction_style:
            characteristics.append(f"interaction_style:{profile1.interaction_style}")

        if profile1.visual_preference == profile2.visual_preference:
            characteristics.append(f"visual_preference:{profile1.visual_preference}")

        if abs(profile1.engagement_score - profile2.engagement_score) < 0.1:
            characteristics.append("similar_engagement")

        common_preferences = set(profile1.content_preferences) & set(
            profile2.content_preferences
        )
        if common_preferences:
            characteristics.append(
                f"shared_interests:{','.join(list(common_preferences)[:3])}"
            )

        return characteristics[:5]  # Limit to top 5 characteristics

    def delete_profile(self, user_id: str) -> bool:
        """Delete a personalization profile."""
        try:
            key = {"user_id": user_id}
            return self.delete_item(key)
        except Exception as e:
            logger.warning(
                f"Failed to delete personalization profile for user {user_id}: {e}"
            )
            raise

    def cleanup_stale_profiles(self, days_old: int = 90) -> int:
        """Clean up profiles that haven't been updated in specified days."""
        try:
            cutoff_time = int(time.time()) - (days_old * 24 * 60 * 60)

            # Scan for stale profiles
            filter_expression = "last_updated < :cutoff_time"
            expression_values = {":cutoff_time": cutoff_time}

            stale_items = self.scan(
                filter_expression=filter_expression,
                expression_attribute_values=expression_values,
            )

            # Delete stale profiles in batches
            delete_keys = [{"user_id": item["user_id"]} for item in stale_items]

            if delete_keys:
                # Process in batches of 25 (DynamoDB limit)
                batch_size = 25
                deleted_count = 0

                for i in range(0, len(delete_keys), batch_size):
                    batch_keys = delete_keys[i : i + batch_size]
                    self.batch_write([], batch_keys)
                    deleted_count += len(batch_keys)

                logger.info(
                    f"Cleaned up {deleted_count} stale personalization profiles"
                )
                return deleted_count

            return 0
        except Exception as e:
            logger.warning(f"Failed to cleanup stale profiles: {e}")
            raise
