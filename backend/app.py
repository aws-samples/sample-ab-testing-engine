"""
FastAPI application for AI-powered A/B testing with Amazon Bedrock.
Consolidated ECS service replacing Lambda functions.
"""

import logging
import os
import time
import uvicorn
from typing import Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Depends, Request, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
from dotenv import load_dotenv

# Import models and services
from models.api_models import (
    VariantSelectionRequest,
    VariantSelectionResponse,
    EventRequest,
    EventResponse,
    ExperimentCreateRequest,
    ExperimentResponse,
)
from models.user_context import UserContext
from models.events import InteractionEvent, EventType, EventContext
from services.bedrock_service import BedrockService, VariantDecision
from services.event_processor import EventProcessor
from services.personalization_service import PersonalizationService
from services.ai_profile_updater import AIProfileUpdater

from repositories.experiment_repository import ExperimentRepository

# Application lifecycle events using modern lifespan handlers
from contextlib import asynccontextmanager

# Import MCP server
from mcp_server import ABTestingMCPServer

# Load environment variables from .env file
load_dotenv()

# Configure logging
log_level = os.getenv("LOG_LEVEL", "INFO")
logging.basicConfig(level=getattr(logging, log_level.upper()))
logger = logging.getLogger(__name__)
logger.info(
    f"Starting application with environment: {os.getenv('ENVIRONMENT', 'production')}"
)
logger.info(f"Log level set to: {log_level}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown events."""
    # Startup
    logger.info("Starting A/B Testing Engine with MCP Server...")
    try:
        await mcp_server.start_server()
        logger.info("All services started successfully")
    except Exception as e:
        logger.warning(f"Failed to start services: {e}")
        raise

    yield

    # Shutdown
    logger.info("Shutting down A/B Testing Engine...")
    try:
        await mcp_server.stop_server()
        logger.info("All services stopped successfully")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")


# Initialize FastAPI app with lifespan handler
app = FastAPI(
    title="A/B Testing Engine",
    description="AI-powered A/B testing with Amazon Bedrock",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware - restrict origins in production
# For production, replace with specific allowed origins
allowed_origins_str = os.getenv(
    "ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:5173"
)
allowed_origins = allowed_origins_str.split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global exception handler for validation errors
@app.exception_handler(ValidationError)
async def validation_exception_handler(request: Request, exc: ValidationError):
    logger.error(f"Validation error on {request.url}: {exc.errors()}")
    body = await request.body()
    logger.error(f"Request body: {body.decode() if body else 'Empty body'}")
    return HTTPException(status_code=422, detail=exc.errors())


# Initialize services - single BedrockService instance shared across all services
bedrock_service = BedrockService(
    region_name=os.getenv("BEDROCK_REGION", os.getenv("AWS_REGION", "us-east-1"))
)
event_processor = EventProcessor()
personalization_service = PersonalizationService()
mcp_server = ABTestingMCPServer()
ai_profile_updater = AIProfileUpdater(
    mcp_server=mcp_server, bedrock_service=bedrock_service
)
experiment_repository = ExperimentRepository()

# Connect ai_profile_updater to mcp_server for batch operations
mcp_server.set_ai_profile_updater(ai_profile_updater)


# Initialize MCP server

# Lifecycle events are now handled by the lifespan context manager above


# Dependency injection
async def get_bedrock_service() -> BedrockService:
    return bedrock_service


async def get_experiment_repository() -> ExperimentRepository:
    return experiment_repository


async def get_event_processor() -> EventProcessor:
    return event_processor


async def get_personalization_service() -> PersonalizationService:
    return personalization_service


async def get_ai_profile_updater() -> AIProfileUpdater:
    return ai_profile_updater


async def get_mcp_server() -> ABTestingMCPServer:
    return mcp_server


async def get_batch_job_repository():
    from repositories.batch_job_repository import get_batch_job_repository

    return get_batch_job_repository()


# ============================================================================
# HEALTH & STATUS ENDPOINTS
# ============================================================================


@app.get("/")
async def root():
    return {"message": "A/B Testing Engine", "status": "running", "version": "1.0.0"}


@app.get("/health")
async def health_check(mcp: ABTestingMCPServer = Depends(get_mcp_server)):
    """Health check endpoint for ECS."""
    return {
        "status": "healthy",
        "service": "ab-testing-engine",
        "mcp_server": "running" if mcp.is_running() else "stopped",
        "timestamp": int(time.time()),
        "environment": os.getenv("ENVIRONMENT", "production"),
    }


@app.get("/mcp/status")
async def mcp_status(mcp: ABTestingMCPServer = Depends(get_mcp_server)):
    """MCP server status endpoint with comprehensive information."""
    try:
        # Check if MCP library is available
        from mcp_server.server import MCP_AVAILABLE

        # Get server details
        server_info = {
            "name": mcp.name,
            "version": mcp.version,
            "description": mcp.description,
            "status": "running" if mcp.is_running() else "stopped",
            "mcp_library_available": MCP_AVAILABLE,
            "mode": "full" if MCP_AVAILABLE else "mock",
        }

        # Add server instance info if available
        if hasattr(mcp, "server") and mcp.server:
            server_info["server_instance"] = "initialized"
        else:
            server_info["server_instance"] = "mock_mode"

        return {
            "mcp_server": server_info,
            "available_tools": [
                "get_user_profile",
                "get_similar_users",
                "get_experiment_context",
                "get_session_context",
                "get_user_journey",
                "get_user_assignment",
                "get_variant_performance",
                "analyze_user_behavior",
                "update_user_profile",
                "get_profile_learning_status",
            ],
            "available_resources": ["active_experiments", "user_segments"],
            "integration_status": {
                "bedrock_integration": "enabled",
                "ai_personalization": "enabled" if MCP_AVAILABLE else "limited",
                "context_enrichment": "enabled",
                "profile_learning": "enabled" if MCP_AVAILABLE else "basic",
            },
            "health": {
                "status": "healthy" if mcp.is_running() else "unhealthy",
                "last_check": int(time.time()),
            },
            "timestamp": int(time.time()),
        }

    except Exception as e:
        logger.error(f"Error getting MCP status: {e}")
        return {
            "mcp_server": {
                "name": "ab-testing-context",
                "version": "1.0.0",
                "status": "error",
                "error": str(e),
            },
            "timestamp": int(time.time()),
        }


# ============================================================================
# VARIANT SELECTION ENDPOINTS
# ============================================================================


@app.post("/api/v1/select-variant", response_model=VariantSelectionResponse)
async def select_variant(
    request: VariantSelectionRequest,
    http_request: Request,
    bedrock: BedrockService = Depends(get_bedrock_service),
    experiment_repo: ExperimentRepository = Depends(get_experiment_repository),
    personalization: PersonalizationService = Depends(get_personalization_service),
    mcp_server: ABTestingMCPServer = Depends(get_mcp_server),
):
    """Select optimal variant using AI analysis with middleware enrichment."""
    try:
        # Get experiment and variants - create fallback if not found
        experiment = experiment_repo.get_experiment(request.experiment_id)
        if not experiment:
            logger.warning(
                f"Experiment {request.experiment_id} not found, creating fallback"
            )
            # Create minimal fallback experiment for testing
            from models.experiment import (
                Experiment,
                Variant,
                ExperimentGoal,
                VariantConfig,
            )

            experiment = Experiment(
                experiment_id=request.experiment_id,
                name="Fallback Test",
                description="Auto-generated fallback experiment",
                goal=ExperimentGoal.INCREASE_CONVERSIONS,
                hypothesis="Testing fallback variants",
                target_page=None,
                target_audience=None,
                created_by=None,
                ttl=None,
                variants=[
                    Variant(
                        variant_id="A",
                        name="Control",
                        description="Control variant",
                        is_control=True,
                        config=VariantConfig(
                            cta_text="Buy Now",
                            style_theme=None,
                            messaging_tone=None,
                            headline=None,
                            description=None,
                        ),
                    ),
                    Variant(
                        variant_id="B",
                        name="Test",
                        description="Test variant",
                        is_control=False,
                        config=VariantConfig(
                            cta_text="Buy Now!",
                            style_theme=None,
                            messaging_tone=None,
                            headline=None,
                            description=None,
                        ),
                    ),
                ],
            )

        if hasattr(experiment, "status") and experiment.status != "active":
            logger.warning(
                f"Experiment {request.experiment_id} is not active, proceeding anyway for testing"
            )

        # Middleware enrichment - enhance context with request data
        from middleware.context_enrichment import ContextEnrichmentMiddleware

        enrichment_middleware = ContextEnrichmentMiddleware()

        # Enrich context with middleware
        enriched_user_context = await enrichment_middleware.enrich_request_context(
            http_request, request.user_context
        )

        logger.info(
            f"Middleware enriched context for user {enriched_user_context.user_id}"
        )

        # Check session data safely
        page_views = getattr(enriched_user_context.current_session, "page_views", 1)
        previous_variants = getattr(
            enriched_user_context.current_session, "previous_variants", []
        )

        # Check if user has existing personalization profile
        has_existing_profile = False
        try:
            from repositories.personalization_repository import (
                PersonalizationRepository,
            )

            profile_repo = PersonalizationRepository()
            existing_profile = profile_repo.get_profile(enriched_user_context.user_id)
            has_existing_profile = existing_profile is not None
            logger.info(
                f"User {enriched_user_context.user_id} has existing profile: {has_existing_profile}"
            )
        except Exception as e:
            logger.warning(
                f"Error checking profile for {enriched_user_context.user_id}: {e}"
            )

        is_new_user = (
            page_views <= 1 and not previous_variants and not has_existing_profile
        )
        logger.info(
            f"User {enriched_user_context.user_id}: page_views={page_views}, previous_variants={previous_variants}, has_existing_profile={has_existing_profile}, is_new_user={is_new_user}"
        )

        if is_new_user:
            # Use hash-based assignment for new users (no Bedrock call, no personalization)
            import hashlib

            user_hash = int(
                hashlib.sha256(enriched_user_context.user_id.encode()).hexdigest(),
                16,
            )
            selected_variant = experiment.variants[user_hash % len(experiment.variants)]

            decision = VariantDecision(
                variant_id=selected_variant.variant_id,
                confidence=0.8,
                reasoning=f"Hash-based assignment for new user {enriched_user_context.user_id} - balanced distribution without AI overhead",
                model_used="hash-assignment",
                fallback_used=False,
            )
            logger.info(
                f"New user {enriched_user_context.user_id} assigned to variant {selected_variant.variant_id} via hash (no Bedrock call)"
            )
        else:
            # Enrich context with personalization data for returning users
            personalization_context = {}
            if enriched_user_context.personalization_enabled:
                personalization_context = (
                    await personalization.enrich_context_with_personalization(
                        enriched_user_context
                    )
                )
                logger.info(
                    f"Added personalization data for returning user {enriched_user_context.user_id}"
                )

            # Use Bedrock for returning users with behavioral data
            decision = await bedrock.select_variant_with_personalization(
                user_context=enriched_user_context,
                variants=experiment.variants,
                experiment_id=request.experiment_id,
                personalization_context=personalization_context,
                mcp_server=mcp_server,
            )
            logger.info(
                f"Returning user {enriched_user_context.user_id} assigned via AI to variant {decision.variant_id}"
            )

        # Get selected variant config
        selected_variant = experiment.variants[0]  # Default to first variant
        for v in experiment.variants:
            if str(v.variant_id) == str(decision.variant_id):
                selected_variant = v
                break

        if selected_variant is None:
            import hashlib

            # Use user ID hash for consistent but balanced assignment
            user_hash = int(
                hashlib.sha256(enriched_user_context.user_id.encode()).hexdigest(),
                16,
            )
            selected_variant = experiment.variants[user_hash % len(experiment.variants)]

        # Track assignment in both personalization and assignment history
        assignment_id = None
        try:
            from repositories.assignment_repository import AssignmentRepository
            from repositories.personalization_repository import (
                PersonalizationRepository,
            )
            from models.assignment import VariantAssignment

            assignment_repo = AssignmentRepository()
            personalization_repo = PersonalizationRepository()

            # Check if user already has assignment for this experiment
            existing_assignment = assignment_repo.get_user_assignment(
                enriched_user_context.user_id, request.experiment_id
            )

            if (
                not existing_assignment
                or existing_assignment.variant_id != decision.variant_id
            ):
                # Create new assignment record (either new user or AI changed recommendation)

                assignment = VariantAssignment(
                    user_id=enriched_user_context.user_id,
                    experiment_id=request.experiment_id,
                    variant_id=decision.variant_id,
                    assignment_method="ai" if not is_new_user else "hash",
                    confidence_score=float(decision.confidence)
                    if decision.confidence is not None
                    else None,
                    session_id=getattr(
                        enriched_user_context.current_session, "session_id", None
                    ),
                    user_context=enriched_user_context.model_dump()
                    if hasattr(enriched_user_context, "model_dump")
                    else enriched_user_context.__dict__,
                )

                # Save assignment history (this will deactivate previous assignments)
                assignment_repo.create_assignment(assignment)
                assignment_id = assignment.assignment_id

                # Update or create personalization profile with current assignment
                profile = personalization_repo.get_profile(
                    enriched_user_context.user_id
                )
                if not profile:
                    # Create new profile for new user
                    from models.personalization import PersonalizationProfile

                    profile = PersonalizationProfile(
                        user_id=enriched_user_context.user_id
                    )
                    logger.info(
                        f"Creating new personalization profile for user {enriched_user_context.user_id}"
                    )

                # Update assignment tracking
                profile.current_assignments[request.experiment_id] = decision.variant_id
                profile.assignment_timestamps[request.experiment_id] = (
                    assignment.assigned_at
                )
                profile.assignment_methods[request.experiment_id] = (
                    assignment.assignment_method
                )

                # CRITICAL FIX: Store AI response insights back to personalization profile using MCP server
                if not is_new_user and decision.model_used != "fallback":
                    try:
                        # Extract behavioral insights from AI reasoning to calculate profile updates
                        reasoning_lower = decision.reasoning.lower()

                        # Calculate engagement score update based on AI confidence and reasoning
                        engagement_update = profile.engagement_score
                        if decision.confidence > 0.8 and (
                            "high engagement" in reasoning_lower
                            or "active user" in reasoning_lower
                        ):
                            engagement_update = min(1.0, profile.engagement_score + 0.1)
                        elif decision.confidence > 0.6 and (
                            "engaged" in reasoning_lower
                            or "interested" in reasoning_lower
                        ):
                            engagement_update = min(
                                1.0, profile.engagement_score + 0.05
                            )

                        # Calculate conversion likelihood update based on AI analysis
                        conversion_update = profile.conversion_likelihood
                        if (
                            "high conversion" in reasoning_lower
                            or "ready to convert" in reasoning_lower
                        ):
                            conversion_update = min(
                                1.0, profile.conversion_likelihood + 0.1
                            )
                        elif (
                            "conversion potential" in reasoning_lower
                            or "purchase intent" in reasoning_lower
                        ):
                            conversion_update = min(
                                1.0, profile.conversion_likelihood + 0.05
                            )

                        # Determine interaction style based on AI insights
                        interaction_style_update = profile.interaction_style
                        if (
                            "focused" in reasoning_lower
                            or "detailed" in reasoning_lower
                        ):
                            interaction_style_update = "focused"
                        elif (
                            "quick" in reasoning_lower
                            or "mobile" in reasoning_lower
                            or "concise" in reasoning_lower
                        ):
                            interaction_style_update = "quick"
                        elif (
                            "explorer" in reasoning_lower
                            or "browsing" in reasoning_lower
                        ):
                            interaction_style_update = "explorer"

                        # Prepare updates for MCP server
                        profile_updates = {
                            "engagement_score": engagement_update,
                            "conversion_likelihood": conversion_update,
                            "interaction_style": interaction_style_update,
                        }

                        # Store AI insights and update profile using MCP server
                        update_result = await mcp_server.update_user_profile(
                            enriched_user_context.user_id, profile_updates
                        )

                        if update_result.get("success"):
                            logger.info(
                                f"Successfully stored AI insights via MCP for user {enriched_user_context.user_id}: "
                                f"confidence={decision.confidence:.2f}, updates={len(update_result.get('updates_applied', {}))}"
                            )
                        else:
                            logger.error(
                                f"Failed to store AI insights via MCP for user {enriched_user_context.user_id}: "
                                f"{update_result.get('error', 'Unknown error')}"
                            )

                        # Store AI learning history directly in profile for detailed tracking
                        ai_insights = {
                            "timestamp": int(time.time()),
                            "experiment_id": request.experiment_id,
                            "variant_selected": decision.variant_id,
                            "ai_reasoning": decision.reasoning,
                            "ai_confidence": decision.confidence,
                            "model_used": decision.model_used,
                            "personalization_enabled": enriched_user_context.personalization_enabled,
                            "mcp_update_success": update_result.get("success", False),
                        }

                        # Add to AI learning history using getattr for dynamic attribute access
                        ai_learning_history = getattr(
                            profile, "ai_learning_history", None
                        )
                        if ai_learning_history is None:
                            ai_learning_history = []
                            setattr(profile, "ai_learning_history", ai_learning_history)

                        ai_learning_history.append(ai_insights)

                        # Keep only last 50 AI insights to prevent unbounded growth
                        if len(ai_learning_history) > 50:
                            setattr(
                                profile,
                                "ai_learning_history",
                                ai_learning_history[-50:],
                            )

                    except Exception as e:
                        logger.error(
                            f"Error storing AI insights via MCP for user {enriched_user_context.user_id}: {e}"
                        )
                        # Fallback to direct profile update if MCP fails
                        reasoning_lower = decision.reasoning.lower()
                        if decision.confidence > 0.8 and (
                            "high engagement" in reasoning_lower
                            or "active user" in reasoning_lower
                        ):
                            profile.engagement_score = min(
                                1.0, profile.engagement_score + 0.1
                            )
                        elif decision.confidence > 0.6 and (
                            "engaged" in reasoning_lower
                            or "interested" in reasoning_lower
                        ):
                            profile.engagement_score = min(
                                1.0, profile.engagement_score + 0.05
                            )

                        if (
                            "high conversion" in reasoning_lower
                            or "ready to convert" in reasoning_lower
                        ):
                            profile.conversion_likelihood = min(
                                1.0, profile.conversion_likelihood + 0.1
                            )
                        elif (
                            "conversion potential" in reasoning_lower
                            or "purchase intent" in reasoning_lower
                        ):
                            profile.conversion_likelihood = min(
                                1.0, profile.conversion_likelihood + 0.05
                            )

                        logger.info(
                            f"Used fallback profile update for user {enriched_user_context.user_id}"
                        )

                # Save profile (create or update)
                personalization_repo.update_profile(profile)

                if existing_assignment:
                    logger.info(
                        f"AI changed variant from {existing_assignment.variant_id} to {decision.variant_id} for user {enriched_user_context.user_id}"
                    )
                else:
                    logger.info(
                        f"Created new assignment {assignment_id} for user {enriched_user_context.user_id}"
                    )
            else:
                assignment_id = existing_assignment.assignment_id
                logger.info(
                    f"Using existing assignment {assignment_id} for user {enriched_user_context.user_id}"
                )

        except Exception as e:
            logger.error(f"Failed to track assignment: {e}")

        return VariantSelectionResponse(
            experiment_id=request.experiment_id,
            selected_variant=decision.variant_id,
            confidence=decision.confidence,
            reasoning=decision.reasoning,
            model_used=decision.model_used,
            fallback_used=decision.fallback_used,
            variant_config=selected_variant.config.model_dump()
            if hasattr(selected_variant.config, "model_dump")
            else selected_variant.config.__dict__,
            assignment_id=assignment_id,
        )

    except ValidationError as e:
        logger.warning(f"Validation error in variant selection: {str(e)}")
        logger.warning(
            f"Request data: {request.model_dump() if hasattr(request, 'model_dump') else 'Invalid request'}"
        )
        raise HTTPException(status_code=422, detail=f"Validation error: {str(e)}")
    except Exception as e:
        logger.error(f"Variant selection failed: {str(e)}")
        logger.error(
            f"Request data: {request.model_dump() if hasattr(request, 'model_dump') else request.__dict__}"
        )

        # Return fallback response with balanced assignment instead of 500 error
        import hashlib

        user_id_str = (
            request.user_context.get("user_id")
            if isinstance(request.user_context, dict)
            else getattr(request.user_context, "user_id", "unknown")
        )
        # Ensure user_id is a string before encoding
        if user_id_str is None:
            user_id_str = "unknown"
        user_hash = int(
            hashlib.sha256(str(user_id_str).encode()).hexdigest(),
            16,
        )
        fallback_variants = ["A", "B", "C"]
        selected_fallback = fallback_variants[user_hash % len(fallback_variants)]

        return VariantSelectionResponse(
            experiment_id=request.experiment_id,
            selected_variant=selected_fallback,
            confidence=0.5,
            reasoning=f"Fallback selection due to system error - hash-based assignment for user {user_id_str}",
            model_used="fallback",
            fallback_used=True,
            variant_config={"cta_text": "Buy Now"},
            assignment_id=None,
        )


# ============================================================================
# EVENT PROCESSING ENDPOINTS
# ============================================================================


@app.post("/api/v1/events", response_model=EventResponse)
async def process_event(
    event_request: EventRequest,
    background_tasks: BackgroundTasks,
    processor: EventProcessor = Depends(get_event_processor),
    personalization: PersonalizationService = Depends(get_personalization_service),
):
    """Process incoming events from the frontend SDK."""
    try:
        logger.info(
            f"Processing event: {event_request.event_type} for user {event_request.user_id}"
        )

        # Transform SDK context to EventContext format
        context_data = event_request.context.copy()

        # Map SDK fields to EventContext fields
        if "pageUrl" in context_data:
            context_data["page_url"] = context_data.pop("pageUrl")
        elif "location" in context_data:
            context_data["page_url"] = context_data.pop("location")
        else:
            # Default page_url if not provided
            context_data["page_url"] = "unknown"

        # Extract nested sessionData if present
        if "sessionData" in context_data:
            session_data = context_data.pop("sessionData")
            # Merge session data into additional_data
            context_data.setdefault("additional_data", {}).update(session_data)

        # Create interaction event
        interaction_event = InteractionEvent(
            user_id=event_request.user_id,
            session_id=event_request.session_id,
            experiment_id=event_request.experiment_id or "default",
            variant_id=event_request.variant_id or "unknown",
            event_type=event_request.event_type,
            timestamp=event_request.timestamp or int(time.time()),
            context=EventContext(**context_data),
            personalization_profile_id=f"profile_{event_request.user_id}",  # Provide non-null value for DynamoDB index
            personalization_reasoning=None,
            ttl=None,
        )

        # Process event in background
        background_tasks.add_task(processor.process_event, interaction_event)

        # Update personalization profile based on event
        if interaction_event.event_type == EventType.CONVERSION:
            background_tasks.add_task(
                personalization.record_variant_outcome,
                interaction_event.user_id,
                interaction_event.variant_id,
                "conversion",
                0.9,
            )
        elif interaction_event.event_type == EventType.PURCHASE_COMPLETED:
            background_tasks.add_task(
                personalization.record_variant_outcome,
                interaction_event.user_id,
                interaction_event.variant_id,
                "purchase",
                0.95,
            )
        elif interaction_event.event_type == EventType.ADD_TO_CART:
            background_tasks.add_task(
                personalization.record_variant_outcome,
                interaction_event.user_id,
                interaction_event.variant_id,
                "cart_add",
                0.8,
            )
        elif interaction_event.event_type == EventType.BUTTON_CLICKED:
            background_tasks.add_task(
                personalization.record_variant_outcome,
                interaction_event.user_id,
                interaction_event.variant_id,
                "engagement",
                0.6,
            )

        return EventResponse(
            status="processed",
            event_id=interaction_event.event_id,
            variant_id=interaction_event.variant_id,
            message="Event processed successfully",
            timestamp=interaction_event.timestamp,
        )

    except Exception as e:
        logger.warning(f"Event processing failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


# ============================================================================
# ANALYTICS & PERFORMANCE ENDPOINTS
# ============================================================================


@app.get("/api/v1/experiments/{experiment_id}/update-performance")
async def update_variant_performance(
    experiment_id: str,
    last_processed_timestamp: Optional[int] = None,
    experiment_repo: ExperimentRepository = Depends(get_experiment_repository),
    event_processor: EventProcessor = Depends(get_event_processor),
):
    """Update variant performance metrics from events table."""
    try:
        experiment = experiment_repo.get_experiment(experiment_id)
        if not experiment:
            raise HTTPException(
                status_code=404, detail=f"Experiment {experiment_id} not found"
            )

        # Get last processed timestamp from experiment metadata or use provided value
        if last_processed_timestamp is None:
            last_processed_timestamp = getattr(experiment, "last_performance_update", 0)

        # Calculate performance from events since last update
        performance_data = await event_processor.calculate_variant_performance(
            experiment_id, start_time=last_processed_timestamp
        )

        current_timestamp = int(time.time())

        # Update each variant's performance
        updated_variants = []
        for variant in experiment.variants:
            variant_stats = performance_data.get(variant.variant_id, {})

            # Increment existing metrics with new data
            variant.performance.impressions += variant_stats.get("impressions", 0)
            variant.performance.clicks += variant_stats.get("clicks", 0)
            variant.performance.conversions += variant_stats.get("conversions", 0)

            # Recalculate rates
            variant.performance.conversion_rate = variant.performance.conversions / max(
                variant.performance.impressions, 1
            )
            variant.performance.confidence = (
                min(0.95, variant.performance.impressions / 1000)
                if variant.performance.impressions > 0
                else 0.0
            )

            updated_variants.append(
                {
                    "variant_id": variant.variant_id,
                    "impressions": variant.performance.impressions,
                    "clicks": variant.performance.clicks,
                    "conversions": variant.performance.conversions,
                    "conversion_rate": variant.performance.conversion_rate,
                    "confidence": variant.performance.confidence,
                }
            )

        # Update last processed timestamp
        experiment.last_performance_update = current_timestamp

        # Save updated experiment
        experiment_repo.update_experiment(experiment)

        return {
            "experiment_id": experiment_id,
            "status": "updated",
            "variants": updated_variants,
            "last_processed_timestamp": last_processed_timestamp,
            "current_timestamp": current_timestamp,
            "events_processed_since": last_processed_timestamp,
            "timestamp": current_timestamp,
        }

    except Exception as e:
        logger.warning(f"Performance update failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/analyze-performance")
async def analyze_performance(
    experiment_id: str,
    bedrock: BedrockService = Depends(get_bedrock_service),
    experiment_repo: ExperimentRepository = Depends(get_experiment_repository),
):
    """Analyze experiment performance using AI."""
    try:
        experiment = experiment_repo.get_experiment(experiment_id)
        if not experiment:
            raise HTTPException(
                status_code=404, detail=f"Experiment {experiment_id} not found"
            )

        # Use Bedrock to analyze performance
        analysis = bedrock.analyze_performance(
            variants=experiment.variants, experiment_id=experiment_id
        )

        return {
            "experiment_id": experiment_id,
            "analysis": analysis,
            "timestamp": int(time.time()),
        }

    except Exception as e:
        logger.warning(f"Performance analysis failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/experiments/{experiment_id}/batch-analysis")
async def batch_analysis(
    experiment_id: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    experiment_repo: ExperimentRepository = Depends(get_experiment_repository),
):
    """Perform batch analysis on historical data."""
    try:
        experiment = experiment_repo.get_experiment(experiment_id)
        if not experiment:
            raise HTTPException(
                status_code=404, detail=f"Experiment {experiment_id} not found"
            )

        # Simple batch analysis
        analysis = {
            "experiment_id": experiment_id,
            "period": {"start": start_date, "end": end_date},
            "summary": {
                "total_variants": len(experiment.variants),
                "best_performer": max(
                    experiment.variants, key=lambda v: v.performance.conversion_rate
                ).variant_id,
                "total_impressions": sum(
                    v.performance.impressions for v in experiment.variants
                ),
                "overall_conversion_rate": sum(
                    v.performance.conversions for v in experiment.variants
                )
                / max(1, sum(v.performance.impressions for v in experiment.variants)),
            },
            "timestamp": int(time.time()),
        }

        return analysis

    except Exception as e:
        logger.warning(f"Batch analysis failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


# ============================================================================
# PERSONALIZATION ENDPOINTS
# ============================================================================


@app.get("/api/v1/personalization/profile/{user_id}")
async def get_personalization_profile(
    user_id: str,
    personalization: PersonalizationService = Depends(get_personalization_service),
):
    """Get personalization profile for a user."""
    try:
        from repositories.personalization_repository import PersonalizationRepository

        repo = PersonalizationRepository()
        profile = repo.get_profile(user_id)

        if not profile:
            raise HTTPException(
                status_code=404, detail="Personalization profile not found"
            )

        return {
            "success": True,
            "profile": profile.model_dump(),
            "timestamp": int(time.time()),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Failed to get personalization profile: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/v1/personalization/enrich-context")
async def enrich_user_context(
    user_context: UserContext,
    personalization: PersonalizationService = Depends(get_personalization_service),
):
    """Enrich user context with personalization data."""
    try:
        enriched_context = await personalization.enrich_context_with_personalization(
            user_context
        )

        return {
            "success": True,
            "user_id": user_context.user_id,
            "enriched_context": enriched_context,
            "timestamp": int(time.time()),
        }

    except Exception as e:
        logger.warning(f"Failed to enrich user context: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/v1/personalization/batch-update-profiles")
async def batch_update_personalization_profiles(
    request: Dict[str, Any],
    background_tasks: BackgroundTasks,
    ai_updater: AIProfileUpdater = Depends(get_ai_profile_updater),
    mcp_server: ABTestingMCPServer = Depends(get_mcp_server),
):
    """
    Batch update personalization profiles using AI analysis through integrated MCP server.

    Request body:
    {
        "user_ids": ["user1", "user2", "user3"],
        "days_back": 7,
        "processing_mode": "async"
    }

    Returns:
    {
        "job_id": "batch_abc123",
        "status": "started",
        "total_users": 3,
        "processing_mode": "async"
    }
    """
    try:
        user_ids = request.get("user_ids", [])
        days_back = request.get("days_back", 7)
        processing_mode = request.get("processing_mode", "async")
        created_by = request.get("created_by")

        if not user_ids:
            raise HTTPException(status_code=400, detail="user_ids list is required")

        if len(user_ids) > 100:
            raise HTTPException(status_code=400, detail="Maximum 100 users per batch")

        if not (1 <= days_back <= 30):
            raise HTTPException(
                status_code=400, detail="days_back must be between 1 and 30"
            )

        logger.info(
            f"Starting batch profile update for {len(user_ids)} users, {days_back} days lookback"
        )

        # Set MCP server in AI updater
        ai_updater.set_mcp_server(mcp_server)

        if processing_mode == "async":
            # Create batch job for tracking
            job = ai_updater.create_batch_job(
                user_ids=user_ids, days_back=days_back, created_by=created_by
            )

            # Process in background with job tracking
            background_tasks.add_task(
                ai_updater.batch_update_profiles_with_tracking, job.job_id
            )

            return {
                "job_id": job.job_id,
                "status": "started",
                "total_users": job.total_users,
                "processing_mode": "async",
                "days_back": days_back,
                "created_at": job.created_at.isoformat(),
                "timestamp": int(time.time()),
            }
        else:
            # Process synchronously for small batches (no job tracking needed)
            results = await ai_updater.batch_update_profiles(
                user_ids,
                days_back,
                True,  # use_mcp
            )

            return {
                "success": True,
                "message": "Batch update completed",
                "processing_mode": "sync",
                "results": results,
                "timestamp": int(time.time()),
            }

    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Batch profile update failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/personalization/batch-status/{job_id}")
async def get_batch_update_status(
    job_id: str, batch_job_repo=Depends(get_batch_job_repository)
):
    """
    Get the status of a batch profile update job.

    Returns:
    {
        "job_id": "batch_abc123",
        "status": "in_progress",
        "total_users": 10,
        "completed": 7,
        "failed": 1,
        "remaining": 2,
        "progress_percentage": 70.0,
        "created_at": "2024-01-01T12:00:00",
        "started_at": "2024-01-01T12:00:05",
        "user_results": {...}  // Optional detailed results
    }
    """
    try:
        job = batch_job_repo.get_job(job_id)

        if not job:
            raise HTTPException(status_code=404, detail=f"Batch job {job_id} not found")

        # Get query parameters for detailed results
        include_details = False  # Could be made a query parameter

        if include_details:
            return {
                "success": True,
                **job.get_detailed_results(),
                "timestamp": int(time.time()),
            }
        else:
            return {"success": True, **job.get_summary(), "timestamp": int(time.time())}

    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Failed to get batch job status for {job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/personalization/batch-status/{job_id}/details")
async def get_batch_update_detailed_status(
    job_id: str, batch_job_repo=Depends(get_batch_job_repository)
):
    """
    Get detailed status of a batch profile update job including per-user results.
    """
    try:
        job = batch_job_repo.get_job(job_id)

        if not job:
            raise HTTPException(status_code=404, detail=f"Batch job {job_id} not found")

        return {
            "success": True,
            **job.get_detailed_results(),
            "timestamp": int(time.time()),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.warning(
            f"Failed to get detailed batch job status for {job_id}: {str(e)}"
        )
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/personalization/batch-jobs")
async def list_batch_jobs(
    status: Optional[str] = None,
    limit: int = 20,
    batch_job_repo=Depends(get_batch_job_repository),
):
    """
    List recent batch jobs with optional status filtering.
    """
    try:
        from models.batch_job import BatchJobStatus, BatchJobType

        status_filter = None
        if status:
            try:
                status_filter = BatchJobStatus(status.lower())
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid status: {status}")

        jobs = batch_job_repo.list_jobs(
            status=status_filter, job_type=BatchJobType.PROFILE_UPDATE, limit=limit
        )

        return {
            "success": True,
            "jobs": [job.get_summary() for job in jobs],
            "count": len(jobs),
            "statistics": batch_job_repo.get_job_statistics(),
            "timestamp": int(time.time()),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Failed to list batch jobs: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/personalization/profile-learning-status/{user_id}")
async def get_profile_learning_status(
    user_id: str,
    personalization: PersonalizationService = Depends(get_personalization_service),
):
    """Get AI learning status and history for a user's personalization profile."""
    try:
        from repositories.personalization_repository import PersonalizationRepository

        repo = PersonalizationRepository()
        profile = repo.get_profile(user_id)

        if not profile:
            raise HTTPException(
                status_code=404, detail="Personalization profile not found"
            )

        # Extract AI learning metadata
        ai_learning_history = getattr(profile, "ai_learning_history", [])

        # Calculate learning statistics
        total_updates = len(ai_learning_history)
        recent_updates = [
            update
            for update in ai_learning_history
            if update.get("timestamp", 0)
            > (int(time.time()) - 7 * 24 * 60 * 60)  # Last 7 days
        ]

        fields_updated_count: Dict[str, int] = {}
        for update in ai_learning_history:
            for field in update.get("fields_updated", []):
                field_name = (
                    field.split(" -> ")[0] if " -> " in field else field.split(": ")[0]
                )
                fields_updated_count[field_name] = (
                    fields_updated_count.get(field_name, 0) + 1
                )

        return {
            "success": True,
            "user_id": user_id,
            "learning_status": {
                "profile_confidence": profile.confidence_score,
                "total_ai_updates": total_updates,
                "recent_updates_7d": len(recent_updates),
                "last_update": max([u.get("timestamp", 0) for u in ai_learning_history])
                if ai_learning_history
                else None,
                "fields_learned": list(fields_updated_count.keys()),
                "field_update_counts": fields_updated_count,
                "learning_velocity": recent_updates[-1].get(
                    "learning_velocity", "unknown"
                )
                if recent_updates
                else "unknown",
            },
            "recent_learning_history": recent_updates[-5:],  # Last 5 updates
            "timestamp": int(time.time()),
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Failed to get profile learning status: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


# ============================================================================
# EXPERIMENT MANAGEMENT ENDPOINTS
# ============================================================================


@app.post("/api/v1/experiments", response_model=ExperimentResponse)
async def create_experiment(
    request: ExperimentCreateRequest,
    experiment_repo: ExperimentRepository = Depends(get_experiment_repository),
):
    """Create a new A/B testing experiment."""
    try:
        from models.experiment import Experiment, Variant, ExperimentGoal
        import uuid

        # Generate experiment ID
        experiment_id = f"exp-{uuid.uuid4().hex[:8]}"

        # Parse goal enum
        try:
            goal = ExperimentGoal(request.goal.lower())
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid goal: {request.goal}")

        # Create variants
        variants = []
        for i, variant_data in enumerate(request.variants):
            variant = Variant(
                variant_id=variant_data.get("variant_id", chr(65 + i)),  # A, B, C...
                name=variant_data["name"],
                description=variant_data["description"],
                is_control=variant_data.get(
                    "is_control", i == 0
                ),  # First variant is control by default
                config=variant_data.get("config", {}),
            )
            variants.append(variant)

        # Create experiment
        experiment = Experiment(
            experiment_id=experiment_id,
            name=request.name,
            description=request.description,
            goal=goal,
            hypothesis=request.hypothesis,
            target_page=None,
            target_audience=request.target_audience,
            variants=variants,
            traffic_split=request.traffic_split or {},
            created_by=request.created_by,
            ttl=None,
        )

        # Save to database
        success = experiment_repo.create_experiment(experiment)

        if success:
            logger.info(f"Created experiment: {experiment_id}")
            return ExperimentResponse(
                success=True,
                experiment_id=experiment_id,
                message="Experiment created successfully",
                experiment=experiment.model_dump(),
            )
        else:
            raise HTTPException(status_code=500, detail="Failed to create experiment")

    except ValidationError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.warning(f"Experiment creation failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/experiments/{experiment_id}")
async def get_experiment(
    experiment_id: str,
    experiment_repo: ExperimentRepository = Depends(get_experiment_repository),
):
    """Get experiment by ID."""
    try:
        experiment = experiment_repo.get_experiment(experiment_id)
        if not experiment:
            raise HTTPException(status_code=404, detail="Experiment not found")

        return {"success": True, "experiment": experiment.model_dump()}
    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Failed to get experiment {experiment_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/experiments")
async def list_experiments(
    status: Optional[str] = None,
    limit: Optional[int] = 50,
    experiment_repo: ExperimentRepository = Depends(get_experiment_repository),
):
    """List experiments with optional filtering."""
    try:
        from models.experiment import ExperimentStatus

        status_filter = None
        if status:
            try:
                status_filter = ExperimentStatus(status.lower())
            except ValueError:
                raise HTTPException(status_code=400, detail=f"Invalid status: {status}")

        experiments = experiment_repo.list_experiments(
            status=status_filter, limit=limit
        )

        return {
            "success": True,
            "experiments": [exp.model_dump() for exp in experiments],
            "count": len(experiments),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Failed to list experiments: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.put("/api/v1/experiments/{experiment_id}/status")
async def update_experiment_status(
    experiment_id: str,
    status: str,
    experiment_repo: ExperimentRepository = Depends(get_experiment_repository),
):
    """Update experiment status (draft -> active -> paused -> completed)."""
    try:
        from models.experiment import ExperimentStatus

        # Validate status
        try:
            new_status = ExperimentStatus(status.lower())
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")

        # Get existing experiment
        experiment = experiment_repo.get_experiment(experiment_id)
        if not experiment:
            raise HTTPException(status_code=404, detail="Experiment not found")

        # Update status
        experiment.status = new_status
        success = experiment_repo.update_experiment(experiment)

        if success:
            logger.info(f"Updated experiment {experiment_id} status to {status}")
            return {
                "success": True,
                "message": f"Experiment status updated to {status}",
                "experiment": experiment.model_dump(),
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to update experiment")

    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"Failed to update experiment status: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


if __name__ == "__main__":
    # SECURITY FIX: Bind to localhost instead of all interfaces
    # For local development, use localhost (127.0.0.1) for security
    # In production, this should run via Docker/ECS with proper container networking
    uvicorn.run(
        app,
        host="127.0.0.1",  # Secure localhost binding instead of 0.0.0.0
        port=8000,
        timeout_keep_alive=300,  # 5 minutes keep-alive timeout
        timeout_graceful_shutdown=30,  # 30 seconds graceful shutdown
    )
