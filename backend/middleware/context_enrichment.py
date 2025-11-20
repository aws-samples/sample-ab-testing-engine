"""
Context enrichment middleware for A/B testing requests.
Enriches incoming requests with device info, session data, and behavioral context.
"""

import logging
import time
from typing import Dict, Any, Optional
from fastapi import Request
from models.user_context import UserContext, SessionData

logger = logging.getLogger(__name__)


class ContextEnrichmentMiddleware:
    """Middleware to enrich user context from request data."""

    def __init__(self):
        self.device_patterns = {
            "mobile": [
                "mobile",
                "android",
                "iphone",
                "ipod",
                "blackberry",
                "windows phone",
            ],
            "tablet": ["tablet", "ipad", "kindle", "silk", "playbook"],
            "desktop": ["windows", "macintosh", "linux", "x11"],
        }

    async def enrich_request_context(
        self, request: Request, base_context: Dict[str, Any]
    ) -> UserContext:
        """
        Enrich request with comprehensive user context.

        Args:
            request: FastAPI request object
            base_context: Base context from request body

        Returns:
            Enriched UserContext object
        """
        try:
            # Extract device info from headers
            device_info = self._extract_device_info(request)

            # Extract session data
            session_data = self._build_session_data(request, base_context)

            # Build enriched user context
            enriched_context = UserContext(
                user_id=base_context.get("user_id", f"user_{int(time.time())}"),
                session_id=base_context.get("session_id", f"sess_{int(time.time())}"),
                device_type=device_info["type"],
                is_mobile=device_info["is_mobile"],
                current_session=session_data,
                timestamp=int(time.time()),
                personalization_profile_id=base_context.get(
                    "personalization_profile_id"
                ),
                personalization_enabled=base_context.get(
                    "personalization_enabled", True
                ),
            )

            logger.info(f"Enriched context for user {enriched_context.user_id}")
            return enriched_context

        except Exception as e:
            logger.error(f"Context enrichment failed: {str(e)}")
            # Return minimal context on failure
            return self._fallback_context(base_context)

    def _extract_device_info(self, request: Request) -> Dict[str, Any]:
        """Extract device information from request headers."""
        user_agent = request.headers.get("user-agent", "").lower()

        device_type = "desktop"  # default
        is_mobile = False

        # Check for mobile patterns
        if any(pattern in user_agent for pattern in self.device_patterns["mobile"]):
            device_type = "mobile"
            is_mobile = True
        elif any(pattern in user_agent for pattern in self.device_patterns["tablet"]):
            device_type = "tablet"
            is_mobile = False

        return {
            "type": device_type,
            "is_mobile": is_mobile,
            "user_agent": user_agent,
            "screen_size": request.headers.get("x-screen-size", "unknown"),
            "viewport_size": request.headers.get("x-viewport-size", "unknown"),
        }

    def _build_session_data(
        self, request: Request, base_context: Dict[str, Any]
    ) -> SessionData:
        """Build session data from request and context."""

        # Extract URL context
        current_page = (
            base_context.get("current_page")
            or base_context.get("page_url")
            or str(request.url)
        )

        # Determine referrer type
        referrer = request.headers.get("referer", "")
        referrer_type = self._classify_referrer(referrer)

        # Get previous variants from context
        previous_variants = base_context.get("previous_variants", [])

        return SessionData(
            current_page=current_page,
            referrer_type=referrer_type,
            previous_variants=previous_variants,
        )

    def _classify_referrer(self, referrer: str) -> Optional[str]:
        """Classify referrer type for targeting insights."""
        if not referrer:
            return "direct"

        referrer_lower = referrer.lower()

        if any(
            search in referrer_lower
            for search in ["google", "bing", "yahoo", "duckduckgo"]
        ):
            return "organic"
        elif any(
            social in referrer_lower
            for social in ["facebook", "twitter", "instagram", "linkedin"]
        ):
            return "social"
        elif "utm_source" in referrer_lower or "gclid" in referrer_lower:
            return "paid"
        else:
            return "referral"

    def _fallback_context(self, base_context: Dict[str, Any]) -> UserContext:
        """Create minimal fallback context when enrichment fails."""
        return UserContext(
            user_id=base_context.get("user_id", f"user_{int(time.time())}"),
            session_id=base_context.get("session_id", f"sess_{int(time.time())}"),
            device_type="desktop",
            is_mobile=False,
            current_session=SessionData(
                current_page=base_context.get("current_page", "unknown"),
                referrer_type="direct",
                previous_variants=[],
            ),
            timestamp=int(time.time()),
            personalization_enabled=True,
        )
