"""
AI Profile Updater Service with Integrated MCP Server.
Updates personalization profiles using AI analysis of user behavior patterns.
Uses the existing MCP server for context building and storing insights back to the database.
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

from services.bedrock_service import BedrockService
from repositories.personalization_repository import PersonalizationRepository
from repositories.event_repository import EventRepository
from repositories.batch_job_repository import BatchJobRepository
from models.batch_job import BatchJob, BatchJobType

logger = logging.getLogger(__name__)


class AIProfileUpdater:
    """Service for updating personalization profiles using AI analysis via integrated MCP server."""

    def __init__(self, mcp_server=None, batch_job_repo=None, bedrock_service=None):
        self.bedrock_service = bedrock_service or BedrockService()
        self.personalization_repo = PersonalizationRepository()
        self.event_repo = EventRepository()
        self.mcp_server = mcp_server
        self.batch_job_repo = batch_job_repo or BatchJobRepository()

    def set_mcp_server(self, mcp_server):
        """Set the MCP server instance for context building and storage."""
        self.mcp_server = mcp_server

    async def batch_update_profiles(
        self, user_ids: List[str], days_back: int = 7, use_mcp: bool = True
    ) -> Dict[str, Any]:
        """
        Batch update personalization profiles using AI analysis through MCP.

        Args:
            user_ids: List of user IDs to update
            days_back: Days of event history to analyze
            use_mcp: Whether to use MCP for context building and storage

        Returns:
            Dictionary with update results for each user
        """
        results = {}

        for user_id in user_ids:
            try:
                logger.info(f"Starting AI profile update for user {user_id}")

                if use_mcp and self.mcp_server:
                    # Use MCP server for comprehensive analysis
                    result = await self._update_profile_via_mcp(user_id, days_back)
                else:
                    # Fallback to direct analysis
                    result = await self._update_profile_direct(user_id, days_back)

                results[user_id] = result

            except Exception as e:
                logger.error(f"Error updating profile for user {user_id}: {e}")
                results[user_id] = {
                    "updated": False,
                    "error": str(e),
                    "confidence": 0.0,
                }

        return results

    def create_batch_job(
        self, user_ids: List[str], days_back: int = 7, created_by: Optional[str] = None
    ) -> BatchJob:
        """Create a new batch job for profile updates."""
        job = BatchJob(
            job_type=BatchJobType.PROFILE_UPDATE,
            user_ids=user_ids,
            parameters={"days_back": days_back, "use_mcp": True},
            created_by=created_by,
        )

        return self.batch_job_repo.create_job(job)

    async def batch_update_profiles_with_tracking(self, job_id: str) -> BatchJob:
        """
        Execute batch profile updates with job tracking.

        Args:
            job_id: ID of the batch job to execute

        Returns:
            Updated batch job with results
        """
        # Get the job
        job = self.batch_job_repo.get_job(job_id)
        if not job:
            raise ValueError(f"Batch job {job_id} not found")

        # Start the job
        job.start_job()
        self.batch_job_repo.update_job(job)

        logger.info(f"Starting batch job {job_id} with {job.total_users} users")

        try:
            # Process each user
            for user_id in job.user_ids:
                try:
                    logger.info(f"Processing user {user_id} for job {job_id}")

                    # Get job parameters
                    days_back = job.parameters.get("days_back", 7)
                    use_mcp = job.parameters.get("use_mcp", True)

                    # Update profile
                    if use_mcp and self.mcp_server:
                        result = await self._update_profile_via_mcp(user_id, days_back)
                    else:
                        result = await self._update_profile_direct(user_id, days_back)

                    # Update job with user result
                    job.update_user_result(user_id, result)

                    # Save progress
                    self.batch_job_repo.update_job(job)

                    logger.info(
                        f"Completed user {user_id} for job {job_id}: "
                        f"updated={result.get('updated', False)}, "
                        f"confidence={result.get('confidence', 0.0):.2f}"
                    )

                except Exception as e:
                    logger.error(
                        f"Error processing user {user_id} in job {job_id}: {e}"
                    )

                    # Update job with error
                    job.update_user_result(
                        user_id, {"updated": False, "error": str(e), "confidence": 0.0}
                    )

                    # Save progress
                    self.batch_job_repo.update_job(job)

            logger.info(
                f"Completed batch job {job_id}: "
                f"completed={job.completed}, failed={job.failed}, "
                f"success_rate={job.completed/(job.completed + job.failed)*100:.1f}%"
            )

        except Exception as e:
            logger.error(f"Fatal error in batch job {job_id}: {e}")
            job.fail_job(str(e))
            self.batch_job_repo.update_job(job)

        return job

    async def _update_profile_via_mcp(
        self, user_id: str, days_back: int
    ) -> Dict[str, Any]:
        """Update profile using MCP server for context and storage."""
        try:
            # Step 1: Use MCP to analyze user behavior
            behavior_analysis = await self.mcp_server.analyze_user_behavior(
                user_id, days_back
            )

            if behavior_analysis.get("error"):
                return {
                    "updated": False,
                    "error": behavior_analysis["error"],
                    "confidence": 0.0,
                }

            # Step 2: Get AI insights if we have sufficient data
            if behavior_analysis.get("events_analyzed", 0) < 3:
                return {
                    "updated": False,
                    "reason": "Insufficient event data for AI analysis",
                    "events_analyzed": behavior_analysis.get("events_analyzed", 0),
                    "confidence": 0.0,
                }

            # Step 3: Use Bedrock AI to enhance the behavioral insights
            ai_insights = await self._get_enhanced_ai_insights(
                user_id, behavior_analysis
            )

            # Step 4: Merge MCP analysis with AI insights
            recommended_updates = behavior_analysis.get("recommended_updates", {})

            # Enhance with AI insights if available
            if ai_insights and not ai_insights.get("error"):
                for field, value in ai_insights.get("enhanced_updates", {}).items():
                    if field in recommended_updates:
                        # Use AI-enhanced value if confidence is high
                        if ai_insights.get("confidence", 0) > 0.7:
                            recommended_updates[field] = value

            # Step 5: Apply updates through MCP
            if recommended_updates:
                update_result = await self.mcp_server.update_user_profile(
                    user_id, recommended_updates
                )

                if update_result.get("success"):
                    return {
                        "updated": True,
                        "updates_applied": update_result.get("updates_applied", {}),
                        "confidence": behavior_analysis.get("confidence", 0.5),
                        "events_analyzed": behavior_analysis.get("events_analyzed", 0),
                        "ai_enhanced": bool(
                            ai_insights and not ai_insights.get("error")
                        ),
                    }
                else:
                    return {
                        "updated": False,
                        "error": update_result.get("error", "Failed to apply updates"),
                        "confidence": 0.0,
                    }
            else:
                return {
                    "updated": False,
                    "reason": "No updates recommended by analysis",
                    "confidence": behavior_analysis.get("confidence", 0.0),
                }

        except Exception as e:
            logger.error(f"Error in MCP profile update for user {user_id}: {e}")
            return {"updated": False, "error": str(e), "confidence": 0.0}

    async def _update_profile_direct(
        self, user_id: str, days_back: int
    ) -> Dict[str, Any]:
        """Fallback direct profile update without MCP."""
        try:
            # Get user events directly
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(days=days_back)

            events = await self.event_repo.get_user_events_in_timerange(
                user_id, start_time, end_time
            )

            if not events or len(events) < 3:
                return {
                    "updated": False,
                    "reason": "Insufficient event data",
                    "events_analyzed": len(events) if events else 0,
                    "confidence": 0.0,
                }

            # Basic behavioral analysis
            analysis = self._analyze_events_directly(events)

            # Update profile directly
            profile = self.personalization_repo.get_profile(user_id)
            if not profile:
                return {
                    "updated": False,
                    "error": "Profile not found",
                    "confidence": 0.0,
                }

            updates_applied = {}

            # Apply basic updates
            if analysis.get("engagement_score") != profile.engagement_score:
                old_value = profile.engagement_score
                profile.engagement_score = analysis["engagement_score"]
                updates_applied["engagement_score"] = {
                    "old": old_value,
                    "new": profile.engagement_score,
                }

            if analysis.get("interaction_style") != profile.interaction_style:
                old_value = profile.interaction_style
                profile.interaction_style = analysis["interaction_style"]
                updates_applied["interaction_style"] = {
                    "old": old_value,
                    "new": profile.interaction_style,
                }

            # Save profile
            profile.last_updated = datetime.utcnow()
            self.personalization_repo.update_profile(profile)

            return {
                "updated": len(updates_applied) > 0,
                "updates_applied": updates_applied,
                "confidence": analysis.get("confidence", 0.5),
                "events_analyzed": len(events),
                "ai_enhanced": False,
            }

        except Exception as e:
            logger.error(f"Error in direct profile update for user {user_id}: {e}")
            return {"updated": False, "error": str(e), "confidence": 0.0}

    def _analyze_events_directly(self, events) -> Dict[str, Any]:
        """Basic event analysis without AI."""
        from models.events import EventType

        total_events = len(events)
        page_views = len([e for e in events if e.event_type == EventType.PAGE_VISITED])
        conversions = len(
            [e for e in events if e.event_type == EventType.PURCHASE_COMPLETED]
        )

        # Calculate basic metrics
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

        # Calculate engagement score
        engagement_score = min(1.0, (total_events * 0.05) + (total_time * 0.0001))

        # Calculate confidence based on data volume
        confidence = min(1.0, total_events / 20.0)

        return {
            "engagement_score": engagement_score,
            "interaction_style": interaction_style,
            "confidence": confidence,
            "total_events": total_events,
            "avg_time_per_page": avg_time_per_page,
        }

    async def _get_enhanced_ai_insights(
        self, user_id: str, behavior_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get enhanced AI insights using Bedrock."""
        try:
            # Build AI prompt for enhanced analysis
            prompt = self._build_ai_enhancement_prompt(user_id, behavior_analysis)

            # Use Bedrock for AI analysis
            request = {
                "modelId": self.bedrock_service.model_id,
                "messages": [{"role": "user", "content": [{"text": prompt}]}],
                "inferenceConfig": {"maxTokens": 1000, "temperature": 0.1, "topP": 0.9},
            }

            # Add guardrails if configured
            if self.bedrock_service.guardrail_config:
                request["guardrailConfig"] = self.bedrock_service.guardrail_config

            response = self.bedrock_service.bedrock_client.converse(**request)
            content = response["output"]["message"]["content"][0]["text"]

            # Parse AI response
            content = content.strip()
            if content.startswith("```json"):
                content = content.replace("```json", "").replace("```", "").strip()
            elif content.startswith("```"):
                content = content.replace("```", "").strip()

            ai_insights = json.loads(content)
            ai_insights["timestamp"] = datetime.utcnow().isoformat()

            return ai_insights

        except Exception as e:
            logger.error(f"Error getting AI insights for user {user_id}: {e}")
            return {"error": str(e)}

    def _build_ai_enhancement_prompt(
        self, user_id: str, behavior_analysis: Dict[str, Any]
    ) -> str:
        """Build AI prompt for enhanced behavioral analysis."""

        behavioral_insights = behavior_analysis.get("behavioral_insights", {})
        recommended_updates = behavior_analysis.get("recommended_updates", {})

        prompt = f"""You are an expert in e-commerce user behavior analysis. Review the behavioral analysis and provide enhanced insights.

USER: {user_id}
ANALYSIS PERIOD: {behavior_analysis.get('time_period', '7 days')}

BEHAVIORAL INSIGHTS:
- Total Events: {behavioral_insights.get('total_events', 0)}
- Page Views: {behavioral_insights.get('page_views', 0)}
- Conversions: {behavioral_insights.get('conversions', 0)}
- Cart Additions: {behavioral_insights.get('cart_additions', 0)}
- Average Time per Page: {behavioral_insights.get('avg_time_per_page', 0):.1f}s
- Activity Level: {behavioral_insights.get('activity_level', 'unknown')}

CURRENT RECOMMENDATIONS:
- Engagement Score: {recommended_updates.get('engagement_score', 'no change')}
- Conversion Likelihood: {recommended_updates.get('conversion_likelihood', 'no change')}
- Interaction Style: {recommended_updates.get('interaction_style', 'no change')}
- Attention Span: {recommended_updates.get('attention_span', 'no change')}

TASK: Enhance these recommendations with deeper behavioral insights. Consider:
1. Are the engagement and conversion scores appropriate given the behavior patterns?
2. Does the interaction style accurately reflect the user's browsing patterns?
3. Are there any behavioral nuances that suggest different personalization approaches?
4. What confidence level do you have in these recommendations?

Respond with valid JSON:
{{
    "enhanced_updates": {{
        "engagement_score": 0.75,
        "conversion_likelihood": 0.65,
        "interaction_style": "focused",
        "attention_span": "long"
    }},
    "confidence": 0.85,
    "reasoning": "Detailed explanation of enhancements",
    "behavioral_patterns": ["pattern1", "pattern2"],
    "personalization_recommendations": ["rec1", "rec2"]
}}"""

        return prompt

    async def get_profile_learning_status(self, user_id: str) -> Dict[str, Any]:
        """Get learning status for a user's profile."""
        try:
            if self.mcp_server:
                # Use MCP server for comprehensive status
                return await self.mcp_server.get_profile_learning_status(user_id)
            else:
                # Fallback to basic status
                profile = await self.personalization_repo.get_profile(user_id)

                if not profile:
                    return {
                        "user_id": user_id,
                        "has_profile": False,
                        "learning_status": "no_profile",
                        "confidence": 0.0,
                    }

                # Calculate basic learning metrics
                days_since_update = (datetime.utcnow() - profile.last_updated).days

                if days_since_update < 7:
                    learning_status = "recent_update"
                elif days_since_update < 30:
                    learning_status = "moderate_staleness"
                else:
                    learning_status = "stale_data"

                return {
                    "user_id": user_id,
                    "has_profile": True,
                    "learning_status": learning_status,
                    "confidence": profile.confidence_score,
                    "last_updated": profile.last_updated.isoformat(),
                    "days_since_update": days_since_update,
                }

        except Exception as e:
            logger.error(
                f"Error getting profile learning status for user {user_id}: {e}"
            )
            return {
                "user_id": user_id,
                "has_profile": False,
                "learning_status": "error",
                "confidence": 0.0,
                "error": str(e),
            }
