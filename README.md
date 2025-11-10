# AI-Powered A/B Testing Engine

An intelligent, production-ready A/B testing system that leverages Amazon Bedrock for AI-driven variant selection, comprehensive behavioral tracking, and real-time personalization. Built with modern technologies and designed for enterprise-scale deployment.

## Overview

This system revolutionizes traditional A/B testing by incorporating artificial intelligence to make intelligent variant selection decisions based on user behavior, context, and historical performance data. Unlike static random assignment, our AI engine learns from user interactions to optimize conversion rates and user experience in real-time.

## AWS Infrastructure Diagram

![AWS A/B Testing Engine Architecture](infrastructure/ab_test_architecture.png)

### Architecture Overview

The system follows AWS Well-Architected principles with the following key components:

**Global Services:**

- **Amazon CloudFront** - Global CDN with custom origins pointing to VPC
- **Amazon S3** - Static frontend hosting and event log storage

**VPC Infrastructure (us-east-1):**

- **Public Subnets** - Internet Gateway and Amazon CloudFront VPC Origin (2 AZs)
- **Private Subnets** - Internal ALB, AWS Fargate services (2 AZs)
- **Interface Endpoints** - Private connectivity to Amazon Bedrock, Amazon ECR, Amazon CloudWatch
- **Gateway Endpoints** - Private connectivity to Amazon DynamoDB, Amazon S3

**Compute Layer:**

- **Elastic Load Balancing** - Internal load balancing across containers
- **AWS Fargate** - Serverless container orchestration
- **FastAPI Application** - AI-powered A/B testing engine
- **MCP Server** - Enhanced context analysis for AI decisions

**Data & AI Services:**

- **Amazon DynamoDB** - Experiments, events, assignments, profiles, batch (5 tables)
- **Amazon Bedrock** - AI-powered variant selection via Claude
- **Amazon S3** - Event logs and analytics storage
- **Amazon ECR** - Container image registry

**Security & Monitoring:**

- **Amazon CloudWatch** - Centralized logging and monitoring
- **AWS IAM** - Role-based access control
- **AWS KMS** - Encryption key management
- **Amazon VPC Endpoints** - Private AWS service connectivity

### Data Flow

Data Flow

1. User Request Initiation

- Users access the A/B Testing Engine application through web browsers and mobile clients
- AWS WAF protects against common web exploits, SQL injection, and DDoS attacks before requests reach Amazon CloudFront

2. Global Content Distribution

- Amazon CloudFront serves as the global content delivery network (CDN)
- Amazon CloudFront handles two distinct traffic patterns:
  - Static Assets: HTML, CSS, JavaScript, and images are cached and served directly from the edge locations
  - API Requests: Dynamic API calls are routed to the VPC Origin for backend processing

3. Amazon S3 Origin (Static Content)

- Amazon S3 Bucket (Frontend) stores the static web application assets
- Amazon CloudFront retrieves and caches static content from this bucket

4. VPC Origin (API Traffic)

- Amazon CloudFront VPC Origin configuration establishes a private connection to the Amazon VPC
- API requests are forwarded from Amazon CloudFront edge locations to the VPC Origin endpoint
- Traffic remains on the AWS private network without traversing the public internet

5. Internal Load Balancing

- Application Load Balancer (Internal) receives API traffic from the VPC Origin
- ALB performs health checks on AWS Fargate tasks to ensure traffic routes only to healthy containers
- Distributes incoming requests across multiple Amazon ECS tasks for high availability

6. FastAPI Processing

- FastAPI service receives HTTP requests from the ALB
- Implements the core A/B testing API endpoints

7. AI-Powered Variant Selection

- FastAPI → Amazon Bedrock (via Interface Endpoint):
  - FastAPI sends experiment context and user attributes to Amazon Bedrock
  - Requests include MCP tool definitions for data access
  - Amazon Bedrock uses Claude for intelligent variant selection
- Amazon Bedrock Guardrails:
  - Validates input prompts for safety and compliance
  - Filters responses to prevent sensitive data exposure
  - Ensures AI outputs adhere to content policies
- FastAPI Internal Tool Execution:
  - Amazon Bedrock requests tool execution via API responses
  - FastAPI's BedrockMCPHandler executes tools by calling internal MCP Server methods

8. MCP Tool Execution

- Amazon Bedrock AI decides which tools to call and returns tool_use instructions
- FastAPI's Tool Registry maps tool names to MCP Server methods via direct Python calls
- MCP Server executes registered tools within the same process
- Tool results are returned directly to Amazon Bedrock for final decision-making

9. Data Persistence Layer

- Gateway Endpoint (Amazon DynamoDB) provides private connectivity to Amazon DynamoDB
- MCP Server performs CRUD operations on Amazon DynamoDB tables

Additional Integration Flow:

Container Orchestration

- AWS Fargate tasks run the application containers in private subnets
- Each task pulls container images from Amazon ECR via Interface Endpoint during launch
- FastAPI application contains integrated MCP Server components within the same container

Monitoring & Observability

- Amazon CloudWatch collects logs, metrics, and traces from all components
- Event Logging
  - Gateway Endpoint (Amazon S3) enables private access to Amazon S3
  - FastAPI and MCP write structured event logs to Amazon S3 Bucket (Event Logs)

Security Architecture

- AWS IAM: Manages identity and access control across all services

  - Amazon ECS Task Role for service permissions
  - Amazon CloudFront Origin Access Identity for Amazon S3
  - Least-privilege policies for each component

- AWS KMS: Encrypts data at rest across all storage services
  - Amazon DynamoDB table encryption with AWS KMS keys
  - Amazon S3 bucket encryption for event logs
  - Amazon CloudWatch log encryption
  - Automatic key rotation policies

## Getting Started

### Quick Setup Links

- **[Frontend Setup Guide](frontend/README.md)** - React application with SDK integration
- **[Backend Setup Guide](backend/README.md)** - FastAPI service with AI-powered variant selection
- **[Infrastructure Deployment](infrastructure/README.md)** - AWS CloudFormation templates and deployment guide
- **[SDK Documentation](sdk/README.md)** - TypeScript SDK for easy integration

### First Experiment Setup

Before using the system, you need to create your first experiment. The system provides multiple ways to create experiments:

#### Option 1: Interactive CLI (Recommended for First Time)

```bash
cd backend/experiment_tools
python create_experiment.py interactive
```

Follow the prompts to create your experiment with:

- Experiment name and description
- Testing goal (conversions, engagement, etc.)
- Hypothesis with expected impact
- Variant configurations

#### Option 2: Quick Test

```bash
python create_experiment.py quick --name "My First Test" --description "Testing CTA buttons"
```

#### Option 3: Using Templates

```bash
# Use pre-built templates
python create_experiment.py json --file experiment_templates/simple_ab_test.json
```

**Available Templates:**

- `simple_ab_test.json` - Basic 2-variant test
- `cta_optimization.json` - 3-variant CTA testing
- `seasonal_campaign.json` - 4-variant seasonal campaign

#### Experiment Configuration Details

Experiments are stored in Amazon DynamoDB and include:

- **Experiment metadata**: name, description, goal, hypothesis
- **Variant configurations**: control and test variants with AI themes/tones
- **Performance metrics**: conversion rates, engagement scores, statistical significance
- **Status management**: draft, active, paused, completed

For detailed experiment creation guide, see [Experiment Guide](backend/experiment_tools/EXPERIMENT_GUIDE.md).

## How the System Works

### 1. Intelligent Variant Selection

**For New Users:**

- Uses hash-based assignment for balanced distribution
- No AI overhead, ~5ms response time
- Ensures statistical validity across variants

**For Returning Users:**

- AI-powered selection using Amazon Bedrock
- Analyzes behavioral patterns, device context, session data
- Leverages personalization profiles and similar user patterns
- ~200-500ms response time with rich context analysis

**Fallback Strategy:**

- Balanced assignment when AI models are unavailable
- Ensures system reliability and consistent user experience

### 2. Comprehensive Event Tracking

**Real-time Event Processing:**

- Page visits, button clicks, product views, conversions
- Automatic scroll depth tracking (25%, 50%, 75% milestones)
- Cart interactions and e-commerce specific events
- Background processing with retry logic

**Behavioral Learning:**

- Engagement scoring based on user interactions
- Conversion likelihood prediction
- User intent detection (browsing, researching, converting)
- Visual preference and attention span analysis

### 3. AI-Powered Personalization

**Model Context Protocol (MCP) Integration:**

- Rich context provision to AI models
- User profile analysis and similar user matching
- Session context and behavioral signals
- Real-time performance data integration

**Personalization Features:**

- Device-specific optimizations
- Behavioral pattern recognition
- Collaborative filtering based on similar users
- Dynamic content adaptation

### 4. Production-Ready Infrastructure

**Containerized Deployment:**

- Multi-architecture Docker support (AMD64/ARM64)
- Amazon ECS service with auto-scaling
- Application Load Balancer for high availability
- Health checks and monitoring

**Data Storage:**

- Amazon DynamoDB for experiments, events, and user profiles
- Amazon S3 for event logs and analytics
- Point-in-time recovery and backup strategies

## System Capabilities

### Core Features

- **AI-Driven Variant Selection**: Intelligent assignment based on user behavior
- **Real-time Personalization**: Dynamic content optimization
- **Comprehensive Analytics**: Performance tracking and insights
- **Event-Driven Architecture**: Scalable background processing
- **Offline Support**: Event queuing with retry logic
- **Multi-Device Optimization**: Responsive across all platforms

### Advanced Capabilities

- **Behavioral Profiling**: Deep user understanding and segmentation
- **Collaborative Filtering**: Similar user pattern analysis
- **Performance Optimization**: Automatic variant performance tracking
- **Context Enrichment**: Automatic request enhancement with device/session data
- **Statistical Significance**: Confidence intervals and significance testing
- **A/B Test Management**: Complete experiment lifecycle management

### Integration Features

- **TypeScript SDK**: Type-safe integration with comprehensive API
- **React Context Pattern**: Proper state management for React applications
- **Event Batching**: Efficient network usage with intelligent queuing
- **Error Handling**: Graceful degradation and fallback strategies
- **Debug Mode**: Comprehensive logging and monitoring capabilities

## Using This Repository for A/B Testing Integration

### For Product Teams

1. **Quick Integration**: Use the TypeScript SDK for immediate A/B testing capabilities
2. **Demo Application**: Reference the React frontend for implementation patterns
3. **API Integration**: Direct API access for custom implementations
4. **Analytics Dashboard**: Built-in performance monitoring and insights

### For Engineering Teams

1. **Infrastructure Templates**: CloudFormation templates for AWS deployment
2. **Container Deployment**: Docker-based deployment with ECS
3. **Monitoring Setup**: CloudWatch integration for observability
4. **Development Environment**: Complete local development setup

### For Data Science Teams

1. **AI Model Integration**: Amazon Bedrock integration patterns
2. **Behavioral Analytics**: User profiling and segmentation capabilities
3. **Performance Analysis**: Statistical significance and confidence intervals
4. **Custom Context**: MCP server for rich AI context provision

### Integration Approaches

**1. SDK Integration (Recommended)**

- Install the TypeScript SDK in your application
- Initialize with your backend endpoint
- Use React Context pattern for state management
- Track events and get variant assignments

**2. Direct API Integration**

- Use REST API endpoints directly
- Implement your own event tracking
- Custom variant selection logic
- Full control over integration

**3. Infrastructure Deployment**

- Deploy the complete system to your AWS account
- Customize for your specific requirements
- Scale according to your traffic patterns
- Integrate with existing monitoring systems

## Repository Structure

- **`/frontend`** - React TypeScript demo application with SDK integration examples
- **`/backend`** - FastAPI ECS service with AI-powered variant selection
- **`/sdk`** - Lightweight TypeScript SDK for easy integration
- **`/infrastructure`** - CloudFormation templates for AWS deployment

Each component has detailed README files with setup instructions, API documentation, and integration examples.

## Key Benefits

### For Businesses

- **Increased Conversion Rates**: AI-driven optimization improves performance
- **Reduced Development Time**: Ready-to-use SDK and infrastructure
- **Cost-Effective Scaling**: ECS-based architecture with predictable pricing
- **Real-time Insights**: Immediate feedback on experiment performance

### For Developers

- **Type Safety**: Full TypeScript support with comprehensive type definitions
- **Modern Architecture**: Container-based deployment with auto-scaling
- **Easy Integration**: Simple SDK with React Context patterns
- **Comprehensive Testing**: Unit tests, integration tests, and demo applications

### For Data Scientists

- **Rich Context**: MCP server provides comprehensive user context to AI models
- **Behavioral Analytics**: Deep user profiling and segmentation capabilities
- **Statistical Rigor**: Proper significance testing and confidence intervals
- **Extensible AI**: Easy integration with additional AI models and services

## Security Considerations

### Infrastructure Security - Already Implemented

**Network Security:**

- **Private ALB with Amazon CloudFront VPC Origins**: Internal ALB completely isolated from public internet
- **Amazon VPC Endpoints**: Private connectivity to AWS services (Amazon DynamoDB, Amazon S3, Amazon Bedrock, Amazon ECR, Amazon CloudWatch)
- **Security Groups**: Least-privilege network access with specific port/protocol restrictions

**Access Control & IAM:**

- **Amazon ECS Task Role**: Granular Amazon DynamoDB permissions, Amazon S3 event logs access, Amazon Bedrock InvokeModel
- **Amazon ECS Execution Role**: Limited Amazon ECR and Amazon CloudWatch permissions for container operations
- **Parameter Store Integration**: Secure image tag management with proper IAM controls
- **No Wildcard Permissions**: Explicit resource ARNs for all IAM policies

**Data Protection:**

- **Encryption at Rest**: Customer-managed AWS KMS keys for all Amazon DynamoDB tables and Amazon ECR repository
- **Encryption in Transit**: TLS 1.2+ for all communications, HTTPS enforcement via Amazon CloudFront
- **Amazon S3 Security**: Private buckets with OAC, server-side encryption, versioning enabled

**Application Security:**

- **AWS WAF Integration**: Protection against common attacks (OWASP Top 10)
  - Core Rule Set (CRS) for common web exploits
  - SQL Injection Rule Set for database attack prevention
  - Known Bad Inputs Rule Set for malicious patterns
  - Rate limiting: 2000 requests per 5 minutes per IP
- **Amazon CloudFront Security**: HTTP/2 and HTTP/3 support, security headers policy
- **Container Security**: Amazon ECR vulnerability scanning, immutable image tags
- **Health Monitoring**: Amazon ECS health checks, Amazon CloudWatch monitoring and alerting

### Production Security Recommendations

**Critical Enhancements:**

1. **SSL/TLS Certificate Management**

   ```bash
   # Add ACM certificate to ALB for end-to-end encryption
   # Update security groups to require HTTPS (port 443)
   # Configure certificate auto-renewal
   ```

2. **Enhanced WAF Configuration**

   ```bash
   # Add custom WAF rules for your application patterns
   # Configure geo-blocking for high-risk regions
   # Implement bot detection and mitigation
   # Add custom rate limiting per API endpoint
   ```

3. **Network Security Hardening**
   ```bash
   # Enable VPC Flow Logs for security monitoring
   # Configure Network ACLs for additional subnet-level protection
   # Implement AWS Shield Advanced for DDoS protection
   # Add CloudTrail for API activity logging
   ```

**Application Security:**

4. **API Security**

   ```bash
   # Implement JWT token validation
   # Add request/response validation schemas
   # Configure CORS policies appropriately
   ```

5. **Authentication & Authorization**

   ```bash
   # Implement proper authentication mechanisms for production access
   # Configure role-based access control (RBAC) for different user types
   # Use OAuth 2.0 / OpenID Connect for secure login flows
   # Implement API key management for programmatic access
   # Add multi-factor authentication (MFA) for administrative users
   # Configure session management with secure token handling
   ```

6. **Bedrock Guardrails (Optional)**

   Amazon Bedrock Guardrails provide additional content safety and responsible AI controls for your A/B testing system.

   **Ready-to-Use Example:**

   - **Template**: `infrastructure/bedrock-guardrail.yaml` - Complete CloudFormation template
   - **Pre-configured**: Content filtering, PII protection, JSON validation, prompt injection protection
   - **Schema Validation**: Pre-built schemas for variant selection and performance analysis
   - **Deployment Ready**: Can be deployed directly to your AWS account

   **Implementation Details:**

   - **Location**: `backend/services/bedrock_service.py` and `backend/mcp_server/bedrock_mcp_handler.py`
   - **Status**: Implemented but disabled by default - user configurable
   - **Configuration**: Environment variable controlled

   **Quick Setup:**

   ```bash
   # Deploy the provided guardrail template
   aws cloudformation deploy \
     --template-file infrastructure/bedrock-guardrail.yaml \
     --stack-name ab-testing-guardrail \
     --capabilities CAPABILITY_IAM

   # Get the guardrail ID
   GUARDRAIL_ID=$(aws cloudformation describe-stacks \
     --stack-name ab-testing-guardrail \
     --query 'Stacks[0].Outputs[?OutputKey==`GuardrailId`].OutputValue' \
     --output text)

   # Set environment variables
   BEDROCK_GUARDRAIL_ID=$GUARDRAIL_ID
   BEDROCK_GUARDRAIL_VERSION=DRAFT
   ```

   **Pre-Configured Features in Template:**

   - **Content Filtering**: Blocks hate, harassment, violence, self-harm, sexual content
   - **PII Protection**: Masks user IDs, emails, phone numbers, addresses
   - **JSON Enforcement**: Blocks natural language responses, requires structured JSON
   - **Statistical Claims Validation**: Flags unverified statistical claims for review
   - **Response Schemas**: Enforces proper format for variant selection and performance analysis

   **Benefits for A/B Testing:**

   - Enhanced content safety in AI-generated variant analysis
   - PII protection in user behavior analysis
   - Professional language in performance reports
   - Compliance with content governance policies
   - Responsible AI decision-making in variant selection

   **Note**: Guardrails add 20-50ms latency to AI calls but provide important safety controls for production deployments.

This repository provides a complete, production-ready A/B testing solution that can be adapted to your specific needs, whether you're looking for a simple SDK integration or a full-scale AI-powered testing platform.

## Security

See [CONTRIBUTING](CONTRIBUTING.md#security-issue-notifications) for more information.

## License

This library is licensed under the MIT-0 License. See the LICENSE file.
