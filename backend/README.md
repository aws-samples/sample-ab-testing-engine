# A/B Testing Engine - Backend

FastAPI ECS service for AI-powered A/B testing with Amazon Bedrock, comprehensive event processing, and intelligent variant selection.

## Architecture Overview

- **FastAPI Application**: Modern async web framework with automatic API documentation
- **Amazon Bedrock Integration**: AI-powered variant selection using Claude models
- **MCP Server**: Model Context Protocol server providing rich context to AI models
- **Context Enrichment Middleware**: Automatic request enrichment with device and session data
- **Repository Pattern**: Clean data access layer for Amazon DynamoDB operations
- **Background Processing**: Async event processing with personalization learning
- **Multi-Architecture Support**: Docker images for both AMD64 and ARM64

## Quick Start

### Local Development

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Edit .env with your AWS credentials and configuration

# Start server
python app.py
```

Server runs at: http://localhost:8000

- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### Docker Development

```bash
# Start with Docker Compose
docker-compose up --build

# Or build and run manually
docker build -t ab-testing-engine .
docker run -p 8000:8000 --env-file .env ab-testing-engine
```

## Environment Configuration

Required variables in `.env`:

```bash
# Amazon DynamoDB Tables
EXPERIMENTS_TABLE=ab-testing-experiments-dev-53f11490
PERSONALIZATION_TABLE=ab-testing-personalization-dev-53f11490
EVENTS_TABLE=ab-testing-events-dev-53f11490
ASSIGNMENTS_TABLE=ab-testing-assignments-dev-4d54e210

# Amazon S3 Configuration
EVENT_LOGS_BUCKET=ab-testing-event-logs-dev-53f11490

# Amazon Bedrock Configuration
BEDROCK_REGION=us-east-1
BEDROCK_MODEL_ID=us.anthropic.claude-3-7-sonnet-20250219-v1:0

# Amazon Bedrock Guardrails (Optional)
BEDROCK_GUARDRAIL_ID=your-guardrail-id-here
BEDROCK_GUARDRAIL_VERSION=DRAFT

# AWS Configuration
AWS_REGION=us-east-1

# Application Configuration
ENVIRONMENT=development
LOG_LEVEL=INFO
```

## Core Components

### 1. Data Models (`models/`)

#### `user_context.py`

- **UserContext**: Real-time visitor context with device info, session data, and personalization flags
- **DeviceInfo**: Device type detection (mobile/tablet/desktop) with screen dimensions
- **SessionInfo**: Session tracking with referrer classification and engagement metrics

#### `personalization.py`

- **PersonalizationProfile**: User behavioral profile with engagement scores and preferences
- **VariantOutcome**: Variant performance tracking with conversion and engagement data
- **UserSimilarity**: Collaborative filtering data for similar user matching

#### `experiment.py`

- **Experiment**: Complete A/B test configuration with AI-interpretable metadata
- **Variant**: Individual test variant with performance metrics and targeting rules
- **ExperimentStatus**: Status management (draft/active/paused/completed)

#### `events.py`

- **Event**: User interaction tracking with context enrichment
- **EventType**: Standardized event types (page_view, button_click, conversion, etc.)
- **EventContext**: Rich context data for AI learning

#### `assignment.py`

- **Assignment**: User-to-variant assignment tracking with timestamp and context
- **AssignmentMethod**: Assignment method tracking (hash/ai/fallback)

#### `api_models.py`

- **VariantSelectionRequest/Response**: AI-powered variant selection API models
- **EventRequest/Response**: Event processing API models
- **ExperimentRequest/Response**: Experiment management API models

### 2. Services (`services/`)

#### `bedrock_service.py`

- **BedrockService**: Amazon Bedrock integration using Converse API
- **Model**: `us.anthropic.claude-3-7-sonnet-20250219-v1:0` (configurable)
- **Features**:
  - Intelligent variant selection based on user context
  - MCP tool integration for rich context
  - Fallback to hash-based assignment on failure
  - Response caching and error handling

#### `event_processor.py`

- **EventProcessor**: Background event processing with async queues
- **Features**:
  - Event storage to DynamoDB via repositories
  - S3 logging for event backup and analytics
  - CloudWatch metrics tracking
  - Batch processing for performance optimization

#### `personalization_service.py`

- **PersonalizationService**: User behavior learning and profile management
- **Features**:
  - Basic profile creation with device-based defaults
  - Context enrichment for AI decision making
  - Simple variant outcome recording
  - Profile management and updates

### 3. Repositories (`repositories/`)

#### `experiment_repository.py`

- **ExperimentRepository**: Amazon DynamoDB operations for experiments
- **Methods**:
  - `create_experiment()`: Create new A/B test with validation
  - `get_experiment()`: Retrieve experiment by ID with caching
  - `list_experiments()`: Paginated listing with filtering
  - `update_status()`: Status management with audit trail
  - `update_performance()`: Real-time metrics updates

#### `personalization_repository.py`

- **PersonalizationRepository**: User profile and similarity operations
- **Methods**:
  - `get_profile()`: Retrieve user personalization profile
  - `update_profile()`: Update behavioral data and scores
  - `find_similar_profiles()`: Simple collaborative filtering queries
  - `update_variant_performance()`: Track variant outcomes for learning

#### `event_repository.py`

- **EventRepository**: Event storage and analytics operations
- **Methods**:
  - `store_event()`: Store events with Amazon S3 backup
  - `get_user_events()`: User journey reconstruction
  - `get_experiment_events()`: Experiment-specific analytics
  - `batch_process()`: Bulk event processing

#### `assignment_repository.py`

- **AssignmentRepository**: Variant assignment tracking
- **Methods**:
  - `get_assignment()`: Retrieve user's current assignment
  - `create_assignment()`: Record new variant assignment
  - `get_experiment_assignments()`: Assignment distribution analytics

#### `base_repository.py`

- **BaseRepository**: Common Amazon DynamoDB operations and utilities
- **Features**:
  - Connection pooling and retry logic
  - Error handling and logging
  - Query optimization and caching

### 4. Infrastructure Components

- **`mcp_server/`** - Model Context Protocol server for AI context enrichment
- **`middleware/`** - Request enrichment and context building
- **`experiment_tools/`** - Experiment creation and validation utilities

## API Endpoints

### Health & Status

**`GET /`**

- Service information, version, and system status
- Response: Service metadata and health indicators

**`GET /health`**

- Amazon ECS health check with comprehensive system status
- Includes Amazon DynamoDB connectivity, MCP server status, Amazon Bedrock availability
- Response: `{"status": "healthy", "checks": {...}}`

**`GET /mcp/status`**

- MCP server detailed status and available tools/resources
- Server capabilities and tool inventory
- Response: MCP server configuration and status

### AI-Powered Variant Selection

**`POST /api/v1/select-variant`**

- Intelligent variant selection using Amazon Bedrock
- **Request Body**:
  ```json
  {
    "experiment_id": "exp-0b52459a",
    "user_context": {
      "user_id": "user-123",
      "session_id": "session-456",
      "device_info": { "type": "desktop", "screen_width": 1920 },
      "personalization_enabled": true
    }
  }
  ```
- **Response**:
  ```json
  {
    "variant_id": "A",
    "assignment_method": "ai",
    "confidence": 0.85,
    "reasoning": "Selected based on user engagement patterns"
  }
  ```
- **Logic**:
  - New users: Hash-based assignment (~5ms)
  - Returning users: AI-powered selection (~200-500ms)
  - Fallback: Balanced assignment on AI failure

### Event Processing

**`POST /api/v1/events`**

- Process user interaction events with background processing
- **Request Body**:
  ```json
  {
    "user_id": "user-123",
    "session_id": "session-456",
    "event_type": "button_clicked",
    "experiment_id": "exp-0b52459a",
    "variant_id": "A",
    "context": {
      "pageUrl": "/product",
      "elementId": "cta-button",
      "timestamp": "2024-01-15T10:30:00Z"
    }
  }
  ```
- **Features**:
  - Automatic personalization profile updates
  - Variant outcome learning and feedback loops
  - Session context enrichment
  - Amazon S3 backup for analytics

### Experiment Management

**`POST /api/v1/experiments`**

- Create new A/B testing experiments
- **Request Body**:
  ```json
  {
    "name": "Homepage CTA Test",
    "description": "Testing different CTA button styles",
    "goal": "increase_conversions",
    "hypothesis": "Emoji CTAs will increase engagement",
    "variants": [
      {
        "name": "Control",
        "description": "Original design",
        "is_control": true
      },
      {
        "name": "Emoji CTA",
        "description": "CTA with emoji",
        "is_control": false
      }
    ]
  }
  ```

**`GET /api/v1/experiments`**

- List experiments with filtering and pagination
- **Query Parameters**: `status`, `limit`, `offset`, `search`
- **Response**: Paginated experiment list with metadata

**`GET /api/v1/experiments/{experiment_id}`**

- Get specific experiment details with real-time metrics
- **Response**: Complete experiment configuration and performance data

**`PUT /api/v1/experiments/{experiment_id}/status`**

- Update experiment status (draft/active/paused/completed)
- **Request Body**: `{"status": "active"}`

### Analytics & Performance

**`GET /api/v1/experiments/{experiment_id}/update-performance`**

- Refresh variant metrics and statistical calculations
- Triggers real-time performance recalculation
- **Response**: Updated variant metrics with confidence intervals

**`GET /api/v1/analyze-performance`**

- AI-powered performance analysis across experiments
- **Query Parameters**: `experiment_ids`, `date_range`
- **Response**: AI insights and recommendations

**`GET /api/v1/experiments/{experiment_id}/batch-analysis`**

- Historical analysis with statistical significance testing
- **Response**: Comprehensive performance report with recommendations

### Personalization

**`GET /api/v1/personalization/profile/{user_id}`**

- Get user personalization profile with behavioral data
- **Response**: Complete user profile with engagement scores and preferences

**`POST /api/v1/personalization/enrich-context`**

- Enrich request context with behavioral data
- **Request Body**: User context object
- **Response**: Enriched context with personalization signals

**Batch Operations** (for AI profile updates):

- `POST /api/v1/personalization/batch-update-profiles`
- `GET /api/v1/personalization/batch-status/{job_id}`
- `GET /api/v1/personalization/profile-learning-status/{user_id}`

## AI-Powered Features

### Intelligent Variant Selection

The system uses a hybrid approach for optimal performance:

1. **New Users**: Hash-based assignment for balanced distribution without AI overhead
2. **Returning Users**: AI-powered selection using Amazon Bedrock with:
   - Behavioral context from personalization profiles
   - Session data and engagement signals
   - Similar user patterns (collaborative filtering)
   - Real-time performance data
   - MCP-enriched context

### MCP Server Integration

The integrated MCP server (`mcp_server/`) provides rich context to Bedrock models:

#### Server Configuration

- **Port**: 3001 (configurable via MCP_SERVER_PORT)
- **Protocol**: stdio transport with JSON-RPC
- **Startup**: Automatic with FastAPI application
- **Health Check**: Integrated with `/health` endpoint

#### Available Tools

**`get_user_profile`**

- Retrieves comprehensive personalization profile
- Includes engagement scores, preferences, and behavioral patterns
- Used for AI-driven variant selection

**`get_similar_users`**

- Collaborative filtering data for user similarity matching
- Returns top 10 similar users with similarity scores
- Enables personalization based on similar user behavior

**`get_experiment_context`**

- Complete experiment configuration and current performance
- Variant metrics, conversion rates, and statistical significance
- AI uses this for intelligent assignment decisions

**`get_session_context`**

- Real-time session state and engagement signals
- Page views, time on site, interaction depth
- Provides immediate context for variant selection

**`get_user_journey`**

- Historical interaction data and user journey mapping
- Event sequence analysis and pattern recognition
- Helps AI understand user intent and behavior

**`get_variant_performance`**

- Real-time variant effectiveness metrics
- Conversion rates, engagement scores, confidence intervals
- Enables AI to favor high-performing variants

**`get_user_assignment`**

- Current assignment status and assignment history
- Assignment method tracking (hash/ai/fallback)
- Prevents duplicate assignments and ensures consistency

#### Available Resources

**`active_experiments`**

- All active experiments with real-time status
- Experiment metadata, variants, and performance data
- Updated every 5 minutes for AI context

**`user_segments`**

- User segmentation based on similarity clusters
- Behavioral segments and engagement tiers
- Enables segment-based personalization

#### MCP Server Status Endpoint

`GET /mcp/status` provides detailed server information:

```json
{
  "status": "running",
  "server_info": {
    "name": "ab-testing-context-server",
    "version": "1.0.0"
  },
  "capabilities": {
    "tools": 12,
    "resources": 2
  },
  "tools": [
    "get_user_profile",
    "get_similar_users",
    "get_experiment_context",
    "get_session_context",
    "get_user_journey",
    "get_variant_performance",
    "get_user_assignment",
    "analyze_user_behavior",
    "update_user_profile",
    "get_profile_learning_status"
  ],
  "resources": ["active_experiments", "user_segments"]
}
```

### Context Enrichment Middleware

Automatically enriches requests with:

- Device type detection (mobile/tablet/desktop)
- Referrer classification (organic/paid/social/direct)
- Session data building
- User agent parsing
- Screen size and viewport information

## Testing

### API Testing

```bash
# Test health endpoint
curl http://localhost:8000/health

# Test variant selection with new user
curl -X POST http://localhost:8000/api/v1/select-variant \
  -H "Content-Type: application/json" \
  -d '{
    "experiment_id": "exp-0b52459a",
    "user_context": {
      "user_id": "test-user-new",
      "session_id": "test-session",
      "device_info": {"type": "desktop"},
      "personalization_enabled": true
    }
  }'

# Test event processing
curl -X POST http://localhost:8000/api/v1/events \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test-user",
    "session_id": "test-session",
    "event_type": "button_clicked",
    "experiment_id": "exp-0b52459a",
    "variant_id": "A",
    "context": {
      "pageUrl": "/product",
      "elementId": "cta-button"
    }
  }'

# Create experiment
curl -X POST http://localhost:8000/api/v1/experiments \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Homepage CTA Test",
    "description": "Testing different CTA button styles",
    "goal": "increase_conversions",
    "hypothesis": "Emoji CTAs will increase engagement",
    "variants": [
      {"name": "Control", "description": "Original design", "is_control": true},
      {"name": "Emoji CTA", "description": "CTA with emoji", "is_control": false}
    ]
  }'
```

## Production Deployment

### ECS Deployment

```bash
# Deploy to ECS with multi-architecture support
./deploy.sh

# With custom parameters
ENVIRONMENT=production IMAGE_TAG=v1.0.0 ./deploy.sh
```

### Infrastructure Requirements

1. **Amazon DynamoDB Tables**: Created via AWS CloudFormation templates in `/infrastructure`
2. **Amazon ECR Repository**: For Docker image storage
3. **Amazon ECS Cluster**: With service and task definitions
4. **Application Load Balancer**: For high availability
5. **AWS IAM Roles**: For Amazon DynamoDB, Amazon S3, and Amazon Bedrock access

### Environment-Specific Configuration

```bash
# Production environment variables
ENVIRONMENT=production
BEDROCK_MODEL_ID=anthropic.claude-sonnet-4-20250514-v1:0
LOG_LEVEL=INFO

# Staging environment
ENVIRONMENT=staging
BEDROCK_MODEL_ID=anthropic.claude-sonnet-4-20250514-v1:0
LOG_LEVEL=DEBUG
```

## Troubleshooting

### Common Issues

1. **Amazon DynamoDB ResourceNotFoundException**

   - Deploy infrastructure tables first
   - Check table names in environment variables
   - Verify AWS credentials and permissions

2. **Amazon Bedrock Access Denied**

   - Enable Amazon Bedrock access in AWS console
   - Check AWS IAM permissions for Amazon Bedrock
   - Verify model availability in region

3. **MCP Server Not Starting**

   - Check MCP library installation: `pip install mcp==1.15.0`
   - Verify port 3001 is available
   - Check MCP server logs in application output
   - Ensure stdio transport is properly configured

4. **AI Variant Selection Failures**

   - Check Amazon Bedrock model availability in region
   - Verify model ID: `us.anthropic.claude-3-7-sonnet-20250219-v1:0`
   - Monitor MCP tool execution in logs
   - System automatically falls back to hash-based assignment

5. **Event Processing Issues**
   - Check Amazon S3 bucket permissions for event logs
   - Verify Amazon DynamoDB write permissions
   - Monitor background task queue in logs
   - Events are queued and retried automatically

## Performance Characteristics

### Response Times

- **New User Assignment**: ~5ms (hash-based)
- **AI-Powered Assignment**: ~200-500ms (with MCP context)
- **Event Processing**: ~10-50ms (async background)
- **Health Check**: ~5-10ms

### Scalability

- **Concurrent Users**: 10,000+ (ECS auto-scaling)
- **Events per Second**: 1,000+ (background processing)
- **AI Requests per Minute**: 100+ (Bedrock limits)
- **Storage**: Unlimited (DynamoDB + S3)

### Resource Usage

- **Memory**: 512MB-2GB (depending on load)
- **CPU**: 0.5-2 vCPU (auto-scaling)
- **Network**: Minimal (efficient API design)
- **Storage**: Pay-per-use (DynamoDB + S3) installation
  - Review server logs for initialization errors
  - Verify repository connections

### Debug Mode

```bash
# Enable debug logging
LOG_LEVEL=DEBUG python app.py

# Check MCP server status
curl http://localhost:8000/mcp/status

# Monitor health endpoint
curl http://localhost:8000/health
```

## Dependencies

### Core Dependencies

- **FastAPI 0.104.1** - Web framework
- **Uvicorn 0.24.0** - ASGI server
- **Pydantic 2.5.0** - Data validation
- **Boto3 1.34.0** - AWS SDK

### AI/ML Dependencies

- **Amazon Bedrock** - AI model access via Boto3
- **MCP Library** - Model Context Protocol (optional)

### Development Dependencies

- **Pytest 7.4.3** - Testing framework
- **Moto 4.2.14** - AWS service mocking
- **Pytest-asyncio 0.21.1** - Async test support
