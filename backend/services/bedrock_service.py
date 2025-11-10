"""
Amazon Bedrock integration service for AI-powered variant selection.
"""

import json
import logging
from typing import Dict, Any, List, Optional
import os
import boto3
from pydantic import BaseModel, Field, validator

from models.user_context import UserContext
from models.experiment import Variant
from mcp_server.mcp_tool_registry import create_tool_registry
from mcp_server.bedrock_mcp_handler import BedrockMCPHandler

# Configure logging
logger = logging.getLogger(__name__)


class VariantDecision(BaseModel):
    """AI decision for variant selection."""

    model_config = {"protected_namespaces": ()}

    variant_id: str = Field(..., description="Selected variant ID")
    confidence: float = Field(
        ..., ge=0.0, le=1.0, description="Decision confidence score"
    )
    reasoning: str = Field(..., min_length=10, description="Decision reasoning")
    model_used: str = Field(..., description="Bedrock model used for decision")
    fallback_used: bool = Field(
        default=False, description="Whether fallback logic was used"
    )

    @validator("reasoning")
    def validate_reasoning(cls, v):
        if not v.strip():
            raise ValueError("Reasoning cannot be empty")
        return v.strip()


class BedrockService:
    """Service for Amazon Bedrock AI integration using Converse API."""

    def __init__(self, region_name: str = "us-east-1"):
        """Initialize Bedrock service."""
        self.region_name = region_name
        self.bedrock_client = boto3.client("bedrock-runtime", region_name=region_name)

        # Get model from environment variable
        self.model_id = os.getenv(
            "BEDROCK_MODEL_ID", "anthropic.claude-sonnet-4-20250514-v1:0"
        )
        logger.info(f"Using Bedrock model: {self.model_id}")
        logger.info("Native MCP integration ENABLED - Bedrock will call tools directly")

        # MCP handler (initialized when MCP server is provided)
        self.mcp_handler: Optional[BedrockMCPHandler] = None

        # Bedrock Guardrails Configuration (Optional - disabled by default)
        # Set BEDROCK_GUARDRAIL_ID environment variable to enable
        self.guardrail_config = self._init_guardrail_config()

    def _init_guardrail_config(self) -> Optional[Dict[str, str]]:
        """Initialize guardrail configuration from environment variables."""
        guardrail_id = os.getenv("BEDROCK_GUARDRAIL_ID", "").strip()
        guardrail_version = os.getenv("BEDROCK_GUARDRAIL_VERSION", "DRAFT").strip()

        if guardrail_id:
            config = {
                "guardrailIdentifier": guardrail_id,
                "guardrailVersion": guardrail_version,
            }
            logger.info(
                f"Bedrock guardrails enabled: {guardrail_id} (version: {guardrail_version})"
            )
            return config
        else:
            logger.info(
                "Bedrock guardrails disabled - set BEDROCK_GUARDRAIL_ID to enable"
            )
            return None

    async def select_variant_with_personalization(
        self,
        user_context: UserContext,
        variants: List[Variant],
        experiment_id: str,
        personalization_context: Dict[str, Any],
        mcp_server=None,
    ) -> VariantDecision:
        """
        Select optimal variant using native MCP integration where Bedrock calls tools directly.

        Args:
            user_context: User context for personalization
            variants: Available variants to choose from
            experiment_id: Experiment identifier
            personalization_context: Personalization context data
            mcp_server: MCP server for tool access (optional)

        Returns:
            VariantDecision with selected variant and reasoning
        """
        try:
            # Initialize MCP handler for this request (fresh conversation context)
            if mcp_server:
                tool_registry = create_tool_registry(mcp_server)
                mcp_handler = BedrockMCPHandler(
                    self.bedrock_client,
                    self.model_id,
                    tool_registry,
                    self.guardrail_config,
                )
                logger.info(
                    "MCP handler initialized for this request - fresh conversation context"
                )
            else:
                mcp_handler = None

            # Use native MCP integration if available
            if mcp_handler:
                logger.info(
                    "Using native MCP integration - Bedrock will intelligently select tools"
                )
                decision = await self._select_variant_with_native_mcp(
                    user_context,
                    variants,
                    experiment_id,
                    personalization_context,
                    mcp_handler,
                )
            else:
                logger.warning(
                    "MCP server not available - using basic variant selection"
                )
                decision = await self._select_variant_without_mcp(
                    user_context, variants, experiment_id, personalization_context
                )

            decision.model_used = self.model_id
            return decision

        except Exception as e:
            logger.error(f"Variant selection failed: {str(e)}")
            return self._fallback_selection(variants, user_context)

    async def _select_variant_with_native_mcp(
        self,
        user_context: UserContext,
        variants: List[Variant],
        experiment_id: str,
        personalization_context: Dict[str, Any],
        mcp_handler: BedrockMCPHandler,
    ) -> VariantDecision:
        """
        Select variant using native MCP integration where Bedrock calls tools directly.

        Args:
            user_context: User context for personalization
            variants: Available variants to choose from
            experiment_id: Experiment identifier
            personalization_context: Personalization context data
            mcp_handler: Fresh MCP handler instance for this request

        Returns:
            VariantDecision with selected variant and reasoning
        """
        # Build prompt for Bedrock
        prompt = self._build_native_mcp_prompt(
            user_context, variants, experiment_id, personalization_context
        )

        # System prompts for Bedrock
        system_prompts = [
            {
                "text": """You are an expert A/B testing optimization specialist with access to tools for gathering user behavior data.

CRITICAL INSTRUCTIONS:
1. ALWAYS call get_user_assignment FIRST to check for existing assignments
2. Only call other tools if you need specific information to make a better decision
3. Call tools based on what information would be valuable for this specific decision
4. If user has existing assignment, keep it unless there's strong evidence (30%+ improvement) to change
5. CRITICAL: Your final response MUST be ONLY valid JSON with no additional text, explanations, or commentary before or after the JSON object

Available tools:
- get_user_assignment: Check existing variant assignment (CALL THIS FIRST)
- get_user_profile: Get user behavioral profile and preferences
- get_similar_users: Find users with similar behavior patterns
- get_experiment_context: Get experiment configuration and performance
- get_session_context: Analyze current session behavior
- get_user_journey: Get user's interaction history
- get_variant_performance: Get variant performance metrics
- analyze_user_behavior: Deep behavioral analysis from event history
- update_user_profile: Update user profile with AI-derived insights
- get_profile_learning_status: Check profile data quality and confidence
- batch_update_profiles: Batch update multiple user profiles

Make intelligent, data-driven decisions. Use the tools you need to gather sufficient context for optimal variant selection.

RESPONSE FORMAT: Return ONLY the JSON object. Do not include any text before or after it."""
            }
        ]

        try:
            # Execute conversation with tools using the passed handler
            result = await mcp_handler.converse_with_tools(
                initial_prompt=prompt,
                system_prompts=system_prompts,
                inference_config={"maxTokens": 2000, "temperature": 0.1, "topP": 0.9},
            )

            logger.info(
                f"Native MCP conversation completed: {result['tool_calls']} tools called in {result['iterations']} iterations"
            )
            logger.info(
                f"Tools used: {[t['tool_name'] for t in result['tool_results']]}"
            )

            # Parse Bedrock's final response
            response_text = result["response"]

            print("bedrock response", response_text)

            # Clean and parse JSON response
            response_text = response_text.strip()
            if response_text.startswith("```json"):
                response_text = (
                    response_text.replace("```json", "").replace("```", "").strip()
                )
            elif response_text.startswith("```"):
                response_text = response_text.replace("```", "").strip()

            # Remove control characters
            import re

            response_text = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", response_text)

            decision_data = json.loads(response_text)

            return VariantDecision(
                variant_id=decision_data["variant_id"],
                confidence=decision_data["confidence"],
                reasoning=decision_data["reasoning"],
                model_used=self.model_id,
                fallback_used=False,
            )

        except (json.JSONDecodeError, KeyError) as e:
            logger.error(f"Failed to parse Bedrock response: {e}")
            logger.error(f"Raw response: {result.get('response', 'N/A')}")
            raise

    async def _select_variant_without_mcp(
        self,
        user_context: UserContext,
        variants: List[Variant],
        experiment_id: str,
        personalization_context: Dict[str, Any],
    ) -> VariantDecision:
        """
        Select variant without MCP tools - basic selection.

        Args:
            user_context: User context for personalization
            variants: Available variants to choose from
            experiment_id: Experiment identifier
            personalization_context: Personalization context data

        Returns:
            VariantDecision with selected variant and reasoning
        """
        # Build basic prompt without MCP tools
        context_analysis = self._analyze_user_context(user_context)
        variant_performance = self._get_variant_performance_summary(variants)
        personalization_section = self._build_personalization_context_section(
            personalization_context
        )

        prompt = f"""Select the optimal variant for this user in experiment {experiment_id}.

USER CONTEXT:
- Device: {user_context.device_type} (Mobile: {bool(user_context.is_mobile)})
- Current Page: {user_context.current_session.current_page}
- Referrer: {user_context.current_session.referrer_type or 'direct'}

CONTEXT INSIGHTS:
{context_analysis}

{personalization_section}

AVAILABLE VARIANTS:
{self._format_variants_for_prompt(variants)}

HISTORICAL PERFORMANCE:
{variant_performance}

Select the best variant based on available context.

Respond with valid JSON:
{{
    "variant_id": "A|B|C",
    "confidence": 0.75,
    "reasoning": "Explanation of variant selection"
}}"""

        request = {
            "modelId": self.model_id,
            "messages": [{"role": "user", "content": [{"text": prompt}]}],
            "inferenceConfig": {
                "maxTokens": 1000,
                "temperature": 0.1,
                "topP": 0.9,
            },
        }

        # Add guardrails if configured
        if self.guardrail_config:
            request["guardrailConfig"] = self.guardrail_config

        try:
            response = self.bedrock_client.converse(**request)
            content = response["output"]["message"]["content"][0]["text"]

            # Clean and parse JSON
            content = content.strip()
            if content.startswith("```json"):
                content = content.replace("```json", "").replace("```", "").strip()
            elif content.startswith("```"):
                content = content.replace("```", "").strip()

            import re

            content = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", content)

            decision_data = json.loads(content)

            return VariantDecision(
                variant_id=decision_data["variant_id"],
                confidence=decision_data["confidence"],
                reasoning=decision_data["reasoning"],
                model_used=self.model_id,
                fallback_used=False,
            )

        except Exception as e:
            logger.error(f"Basic variant selection failed: {e}")
            raise

    def _build_native_mcp_prompt(
        self,
        user_context: UserContext,
        variants: List[Variant],
        experiment_id: str,
        personalization_context: Dict[str, Any],
    ) -> str:
        """Build prompt for native MCP integration."""
        context_analysis = self._analyze_user_context(user_context)
        variant_performance = self._get_variant_performance_summary(variants)
        personalization_section = self._build_personalization_context_section(
            personalization_context
        )

        prompt = f"""Select the optimal variant for this user in experiment {experiment_id}.

USER CONTEXT:
- User ID: {user_context.user_id}
- Session ID: {user_context.session_id}
- Device: {user_context.device_type} (Mobile: {bool(user_context.is_mobile)})
- Current Page: {user_context.current_session.current_page}
- Referrer: {user_context.current_session.referrer_type or 'direct'}
- Previous Variants: {user_context.current_session.previous_variants or 'None'}

CONTEXT INSIGHTS:
{context_analysis}

{personalization_section}

AVAILABLE VARIANTS:
{self._format_variants_for_prompt(variants)}

HISTORICAL PERFORMANCE:
{variant_performance}

INSTRUCTIONS:
1. FIRST: Call get_user_assignment to check if user has existing assignment
2. If existing assignment exists, only change if you have strong evidence (30%+ improvement expected)
3. Call additional tools as needed to gather sufficient context for an optimal decision
4. Consider: device type, user behavior, session context, variant performance
5. Make data-driven decision based on tool results

CRITICAL: Respond with ONLY valid JSON, no additional text before or after, don;t add 'Based on all the data gathered, I'll make a decision:':
{{
    "variant_id": "A|B|C",
    "confidence": 0.85,
    "reasoning": "Detailed explanation including which tools you used and why"
}}"""

        return prompt

    def _fallback_selection(
        self, variants: List[Variant], user_context: UserContext
    ) -> VariantDecision:
        """Fallback variant selection when AI models fail - balanced assignment."""
        import hashlib

        # Use user ID hash for consistent but balanced assignment (non-cryptographic use)
        user_hash = int(
            hashlib.md5(
                user_context.user_id.encode(), usedforsecurity=False
            ).hexdigest(),
            16,
        )
        selected_variant = variants[user_hash % len(variants)]

        reasoning = f"Fallback selection: Hash-based balanced assignment for user {user_context.user_id} (AI models unavailable)"

        return VariantDecision(
            variant_id=selected_variant.variant_id,
            confidence=0.5,  # Lower confidence for fallback
            reasoning=reasoning,
            model_used="fallback",
            fallback_used=True,
        )

    def _build_personalization_context_section(
        self, personalization_context: Dict[str, Any] | None
    ) -> str:
        """Build personalization context section for prompts."""
        if not personalization_context:
            return "PERSONALIZATION CONTEXT: Not available"

        sections = ["PERSONALIZATION CONTEXT:"]

        # User profile insights
        if "personalization_profile" in personalization_context:
            profile = personalization_context["personalization_profile"]
            sections.append(
                f"- Engagement Score: {profile.get('engagement_score', 0):.2f}"
            )
            sections.append(
                f"- Conversion Likelihood: {profile.get('conversion_likelihood', 0):.2f}"
            )
            sections.append(
                f"- Interaction Style: {profile.get('interaction_style', 'standard')}"
            )
            sections.append(
                f"- Attention Span: {profile.get('attention_span', 'medium')}"
            )
            sections.append(
                f"- Visual Preference: {profile.get('visual_preference', 'balanced')}"
            )

            if profile.get("successful_variants"):
                sections.append(
                    f"- Previously Successful Variants: {', '.join(profile['successful_variants'][:3])}"
                )

            sections.append(
                f"- Profile Confidence: {profile.get('confidence_score', 0):.2f}"
            )

        # Similar users insights
        if "similar_users" in personalization_context:
            similar = personalization_context["similar_users"]
            sections.append(f"- Similar Users: {similar.get('count', 0)} users found")
            sections.append(
                f"- Similar Users Avg Conversion: {similar.get('avg_conversion_rate', 0):.2f}"
            )

            if similar.get("preferred_variants"):
                sections.append(
                    f"- Similar Users Prefer: {', '.join(similar['preferred_variants'])}"
                )

            if similar.get("shared_characteristics"):
                sections.append(
                    f"- Shared Traits: {', '.join(similar['shared_characteristics'][:3])}"
                )

        # Session context
        if "session_context" in personalization_context:
            session = personalization_context["session_context"]
            sections.append(
                f"- Session Duration: {session.get('session_duration', 0)}s"
            )
            sections.append(f"- Pages Visited: {session.get('pages_visited', 1)}")
            sections.append(
                f"- Current Intent: {session.get('current_intent', 'browsing')}"
            )

            if session.get("engagement_signals"):
                sections.append(
                    f"- Recent Engagement: {', '.join(session['engagement_signals'][-3:])}"
                )

        # Behavioral signals
        if "behavioral_signals" in personalization_context:
            signals = personalization_context["behavioral_signals"]
            if signals:
                sections.append(f"- Behavioral Signals: {', '.join(signals[:5])}")

        return "\n            ".join(sections)

    def _analyze_user_context(self, user_context: UserContext) -> str:
        """Analyze user context to provide insights for AI decision making."""
        insights = []

        # Device-based insights
        if user_context.device_type == "mobile" or bool(user_context.is_mobile):
            insights.append("Mobile user - prefer concise, touch-friendly CTAs")
        elif user_context.device_type == "desktop":
            insights.append("Desktop user - can handle more detailed messaging")

        # Page context insights
        if "product" in user_context.current_session.current_page.lower():
            insights.append("On product page - high purchase intent")
        elif "cart" in user_context.current_session.current_page.lower():
            insights.append("In checkout flow - ready to convert")

        # Referrer insights
        if user_context.current_session.referrer_type == "organic":
            insights.append("Organic traffic - researching, needs information")
        elif user_context.current_session.referrer_type == "paid":
            insights.append("Paid traffic - targeted intent, ready to convert")
        elif user_context.current_session.referrer_type == "social":
            insights.append("Social traffic - influenced by peers, needs social proof")

        # Previous variant insights
        if user_context.current_session.previous_variants:
            insights.append(
                f"Seen variants: {', '.join(user_context.current_session.previous_variants)} - avoid repetition"
            )

        return "; ".join(insights) if insights else "Standard user profile"

    def _get_variant_performance_summary(self, variants: List[Variant]) -> str:
        """Get performance summary for variants."""
        performance_lines = []

        for variant in variants:
            perf = variant.performance
            performance_lines.append(
                f"Variant {variant.variant_id}: {perf.conversion_rate:.1%} conversion "
                f"({perf.conversions}/{perf.impressions} impressions), "
                f"confidence: {perf.confidence:.2f}"
            )

        return (
            "\n".join(performance_lines)
            if performance_lines
            else "No performance data available"
        )

    def _format_variants_for_prompt(self, variants: List[Variant]) -> str:
        """Format variants for prompt inclusion."""
        variant_lines = []

        for variant in variants:
            config = variant.config
            cta_text = config.cta_text or "Default CTA"

            features = []
            if config.style_theme:
                features.append(f"theme: {config.style_theme.value}")
            if config.messaging_tone:
                features.append(f"tone: {config.messaging_tone.value}")
            if config.headline:
                features.append(f"headline: '{config.headline}'")

            feature_text = f" - {', '.join(features)}" if features else ""

            variant_lines.append(
                f"Variant {variant.variant_id}: CTA '{cta_text}'{feature_text}"
            )

        return "\n".join(variant_lines)

    def analyze_performance(
        self, variants: List[Variant], experiment_id: str
    ) -> Dict[str, Any]:
        """
        Analyze variant performance and provide optimization recommendations.

        Args:
            variants: List of variants with performance data
            experiment_id: Experiment identifier

        Returns:
            Performance analysis and recommendations
        """
        try:
            prompt = self._build_performance_analysis_prompt(variants, experiment_id)

            # Use Converse API for performance analysis
            request = {
                "modelId": self.model_id,
                "messages": [{"role": "user", "content": [{"text": prompt}]}],
                "inferenceConfig": {"maxTokens": 1500, "temperature": 0.1, "topP": 0.9},
            }

            # Add guardrails if configured
            if self.guardrail_config:
                request["guardrailConfig"] = self.guardrail_config

            response = self.bedrock_client.converse(**request)
            content = response["output"]["message"]["content"][0]["text"]
            logger.info(f"Performance analysis response: {content[:200]}...")

            # Clean JSON response
            content = content.strip()
            if content.startswith("```json"):
                content = content.replace("```json", "").replace("```", "").strip()
            elif content.startswith("```"):
                content = content.replace("```", "").strip()

            # Remove control characters that break JSON parsing
            import re

            content = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", content)

            return json.loads(content)

        except Exception as e:
            logger.error(f"Performance analysis failed: {str(e)}")
            return self._fallback_performance_analysis(variants)

    def _build_performance_analysis_prompt(
        self, variants: List[Variant], experiment_id: str
    ) -> str:
        """Build prompt for performance analysis."""

        performance_data = []
        for variant in variants:
            perf = variant.performance
            performance_data.append(
                {
                    "variant_id": variant.variant_id,
                    "name": variant.name,
                    "cta_text": variant.config.cta_text,
                    "style_theme": variant.config.style_theme.value
                    if variant.config.style_theme
                    else None,
                    "messaging_tone": variant.config.messaging_tone.value
                    if variant.config.messaging_tone
                    else None,
                    "impressions": perf.impressions,
                    "clicks": perf.clicks,
                    "conversions": perf.conversions,
                    "conversion_rate": perf.conversion_rate,
                    "confidence": perf.confidence,
                }
            )

        prompt = f"""You are an expert data analyst specializing in A/B testing performance analysis.

            EXPERIMENT: {experiment_id}

            VARIANT PERFORMANCE DATA:
            {json.dumps(performance_data, indent=2)}

            ANALYSIS TASKS:
            1. Identify the winning variant based on statistical significance
            2. Analyze conversion rate differences and their causes
            3. Provide recommendations for optimization
            4. Suggest new variant ideas based on performance patterns
            5. Calculate confidence intervals and statistical significance

            Respond with valid JSON:
            {{
                "winning_variant": "A|B|C",
                "statistical_significance": true/false,
                "confidence_level": 0.95,
                "key_insights": ["insight1", "insight2"],
                "recommendations": ["rec1", "rec2"],
                "suggested_variants": [
                    {{"description": "variant idea", "rationale": "why this would work"}}
                ],
                "next_actions": ["action1", "action2"]
            }}"""

        return prompt

    def _fallback_performance_analysis(self, variants: List[Variant]) -> Dict[str, Any]:
        """Fallback performance analysis when AI fails."""

        # Simple statistical analysis
        variants_with_data = [v for v in variants if v.performance.impressions > 0]

        if not variants_with_data:
            return {
                "winning_variant": None,
                "statistical_significance": False,
                "confidence_level": 0.0,
                "key_insights": ["Insufficient data for analysis"],
                "recommendations": ["Collect more data before analysis"],
                "suggested_variants": [],
                "next_actions": ["Continue running experiment"],
            }

        # Find best performing variant
        best_variant = max(
            variants_with_data, key=lambda v: v.performance.conversion_rate
        )

        return {
            "winning_variant": best_variant.variant_id,
            "statistical_significance": best_variant.performance.confidence >= 0.95,
            "confidence_level": best_variant.performance.confidence,
            "key_insights": [
                f"Variant {best_variant.variant_id} has highest conversion rate: {best_variant.performance.conversion_rate:.1%}",
                "Analysis performed using fallback logic due to AI unavailability",
            ],
            "recommendations": [
                "Increase traffic to winning variant",
                "Investigate why this variant performs better",
            ],
            "suggested_variants": [],
            "next_actions": [
                "Monitor performance trends",
                "Consider graduating winning variant",
            ],
        }
