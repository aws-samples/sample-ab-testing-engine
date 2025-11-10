# A/B Testing Engine - Infrastructure Deployment Guide

Complete infrastructure for the ECS-based AI-powered A/B testing engine with CloudFront VPC Origins.

## Architecture Overview

### Secure Architecture with CloudFront VPC Origins

```
Internet Users
     ↓
     ↓ HTTPS
     ↓
┌────────────────────────────────────────────────────────┐
│   CloudFront Distribution (Public Entry Point)         │
│   - Single entry point for all traffic                 │
│   - DDoS protection (AWS Shield)                       │
│   - Global edge caching                                │
│   - WAF integration ready                              │
└────────────────────────────────────────────────────────┘
     ↓                              ↓
     ↓ /* (default)                 ↓ /api/* (VPC Origins)
     ↓                              ↓
┌─────────────────┐    ┌────────────────────────────────┐
│  S3 Bucket      │    │  Private ALB (Internal)        │
│  (Private)      │    │  - Private Subnets ONLY        │
│  - Frontend     │    │  - VPC CIDR access only        │
│  - OAC secured  │    │  - NOT internet-accessible     │
└─────────────────┘    │  - CloudFront VPC Origins      │
                       └────────────────────────────────┘
                                    ↓
                       ┌────────────────────────────────┐
                       │  ECS Fargate Tasks             │
                       │  (Private Subnets)             │
                       │  - FastAPI Backend             │
                       │  - Port 8000                   │
                       └────────────────────────────────┘
                                    ↓
                  ┌─────────────────┴──────────────────┐
                  ↓                                    ↓
        ┌──────────────────┐              ┌──────────────────┐
        │  DynamoDB Tables │              │  Amazon Bedrock  │
        │  - Experiments   │              │  - Claude Sonnet │
        │  - Events        │              │  - AI Analysis   │
        │  - Assignments   │              └──────────────────┘
        │  - Profiles      │
        │  - Batch Jobs    │
        └──────────────────┘
```

### Key Security Features

1. **Private ALB with CloudFront VPC Origins**

   - ALB is internal (scheme: internal) and completely isolated from public internet
   - Only accessible via CloudFront VPC Origins - no direct internet access
   - Deployed in private subnets with no public IP addresses
   - Security group allows traffic only from VPC CIDR (10.0.0.0/16)

2. **Zero Trust Architecture**

   - CloudFront is the ONLY entry point to the application
   - No 0.0.0.0/0 CIDR blocks except where absolutely required (Internet Gateway route)
   - All traffic stays on AWS Backbone Network for optimal performance

3. **Defense in Depth**

   - CloudFront: DDoS protection, WAF integration, HTTPS enforcement
   - VPC Origins: Signed requests with SigV4 authentication
   - Security Groups: Least-privilege network access
   - IAM Roles: Explicit resource permissions (no wildcards)
   - Encryption: At rest (KMS) and in transit (TLS)

4. **Reduced Attack Surface**
   - Backend application hidden from public internet
   - No direct access to ALB or ECS tasks
   - Private subnets for all compute resources
   - VPC endpoints for AWS service access

## Infrastructure Components

### 1. Compute Layer

#### AWS Fargate Service

- **Purpose**: Containerized FastAPI backend service
- **Requirements**:
  - Amazon ECS Cluster with AWS Fargate capacity provider
  - Task Definition with 512 CPU, 1024 MB memory
  - Application Load Balancer with health checks
  - Target Group with `/health` endpoint

#### Container Registry

- **Amazon ECR Repository**: Store Docker images for Amazon ECS deployment
- **Image Scanning**: Vulnerability scanning enabled
- **Lifecycle Policy**: Keep last 5 images (configurable)
- **Encryption**: AWS KMS encryption with customer-managed key
- **Immutable Tags**: Prevents overwriting existing image tags
- **Repository Policy**: Restricted access to account principals

### 2. Data Storage Layer

#### Amazon DynamoDB Tables

- **Experiments Table**:

  - Primary Key: `experiment_id`
  - GSI: `status-created-index` (status, created_at)
  - GSI: `goal-created-index` (goal, created_at)
  - GSI: `creator-created-index` (created_by, created_at)
  - Attributes: name, status, variants, goal, created_at, created_by
  - TTL: Optional for temporary experiments
  - Encryption: KMS with customer-managed key

- **Personalization Profiles Table**:

  - Primary Key: `user_id`
  - GSI: `similarity-cluster-index` (similarity_cluster, last_updated)
  - GSI: `engagement-updated-index` (engagement_score, last_updated)
  - GSI: `conversion-updated-index` (conversion_likelihood, last_updated)
  - Attributes: engagement_score, conversion_likelihood, successful_variants, similarity_cluster
  - TTL: Configurable for user privacy
  - Encryption: KMS with customer-managed key

- **Assignment History Table**:

  - Primary Key: `assignment_id`
  - GSI: `user-experiment-index` (user_id, experiment_id)
  - GSI: `experiment-assigned-index` (experiment_id, assigned_at)
  - GSI: `experiment-variant-index` (experiment_id, variant_id)
  - Attributes: user_id, experiment_id, variant_id, assigned_at
  - TTL: Configurable for user privacy
  - Encryption: KMS with customer-managed key

- **Events Table**:

  - Primary Key: `event_id`
  - GSI: `user-timestamp-index` (user_id, timestamp)
  - GSI: `session-timestamp-index` (session_id, timestamp)
  - GSI: `experiment-timestamp-index` (experiment_id, timestamp)
  - GSI: `experiment-variant-index` (experiment_id, variant_id)
  - GSI: `personalization-timestamp-index` (personalization_profile_id, timestamp)
  - Attributes: user_id, session_id, event_type, context, timestamp, experiment_id, variant_id
  - TTL: Configurable for analytics retention
  - Encryption: KMS with customer-managed key

- **Batch Jobs Table**:
  - Primary Key: `job_id`
  - GSI: `status-created-index` (status, created_at)
  - GSI: `type-created-index` (job_type, created_at)
  - GSI: `creator-created-index` (created_by, created_at)
  - Attributes: job_type, status, created_at, created_by
  - TTL: Configurable for job retention
  - Encryption: KMS with customer-managed key

#### Amazon S3 Buckets

- **Event Logs Bucket**:
  - Purpose: Long-term event storage and analytics
  - Partitioning: `events/year=YYYY/month=MM/day=DD/`
  - Lifecycle: Transition to IA after 30 days, Glacier after 90 days
  - Encryption: SSE-S3 enabled
- **Frontend Assets Bucket**:
  - Purpose: React application hosting
  - Access: Private with Amazon CloudFront OAC only
  - Versioning: Enabled for rollback capability

### 3. Networking Layer

#### Amazon VPC Configuration

- **Public Subnets**: NAT Gateway placement only (no public IP assignment)
- **Private Subnets**: ALB, Amazon ECS tasks, and internal resources
- **Internet Gateway**: Public internet access for NAT Gateway
- **Amazon VPC Endpoints**: Private connectivity to AWS services
  - Amazon DynamoDB (Gateway endpoint)
  - Amazon S3 (Gateway endpoint)
  - Amazon Bedrock Runtime (Interface endpoint)
  - Amazon ECR API & DKR (Interface endpoints)
  - Amazon CloudWatch Logs (Interface endpoint)
- **Security Groups**:
  - ALB: Port 80 from Amazon VPC CIDR and Amazon CloudFront managed prefix list
  - Amazon ECS: Port 8000 from ALB only, HTTPS outbound, DNS within Amazon VPC
  - Amazon VPC Endpoints: HTTPS from Amazon ECS tasks

#### Application Load Balancer (Internal/Private)

- **Scheme**: Internal (private) - not directly accessible from internet
- **Purpose**: Route backend API traffic from CloudFront to ECS service
- **Subnets**: Deployed in private subnets
- **Listeners**: HTTP (80) only (HTTPS terminated at CloudFront)
- **Health Checks**: `/health` endpoint with 30s interval
- **Sticky Sessions**: Disabled for stateless design
- **Access**: Only accessible via CloudFront or from within VPC

### 4. Content Delivery & Security

#### Amazon CloudFront Distribution

- **Purpose**: Single public entry point for both frontend and backend
- **Origins**:
  - **Origin 1 (Amazon S3)**: Frontend static assets with Origin Access Control (OAC)
  - **Origin 2 (Internal ALB)**: Backend API (private ALB in Amazon VPC)
- **Path-Based Routing**:
  - `/api/*` → Routes to internal ALB for backend API requests
  - `/*` (default) → Routes to Amazon S3 for frontend static assets
- **Caching**:
  - Frontend assets: CachingOptimized policy with CORS-S3Origin
  - Backend API: CachingDisabled policy with AllViewer origin request policy
- **Compression**: Gzip enabled for text files
- **Security**:
  - HTTPS only (redirect HTTP to HTTPS)
  - HTTP/2 and HTTP/3 support
  - Security headers: CORS with preflight and security headers policy
  - TLS 1.2 minimum
  - AWS WAF protection (see below)
- **Benefits**:
  - Single domain for frontend and backend
  - DDoS protection via AWS Shield
  - Global edge caching
  - Private ALB not exposed to internet

#### AWS WAF (Web Application Firewall)

- **Scope**: Amazon CloudFront (global)
- **Managed Rule Sets**:
  - AWS Core Rule Set (CRS) - Common web attacks
  - Known Bad Inputs Rule Set - Malicious request patterns
  - SQL Injection Rule Set - SQL injection protection
- **Rate Limiting**: 2000 requests per 5 minutes per IP address
- **Monitoring**: Amazon CloudWatch metrics and sampled requests enabled
- **Integration**: Attached to Amazon CloudFront distribution for comprehensive protection

### 5. AI/ML Services

#### Amazon Bedrock

- **Model Required**:
  - `anthropic.claude-sonnet-4-20250514-v1:0` (Claude Sonnet 4)
  - Cross-region support: us-east-1, us-east-2, us-west-1, us-west-2
- **Inference Profile**: `arn:aws:bedrock:us-east-1:975050325018:inference-profile/us.anthropic.claude-sonnet-4-20250514-v1:0`
- **Permissions**: InvokeModel and InvokeModelWithResponseStream for the model
- **Region**: us-east-1 (primary Bedrock region)

#### Amazon Bedrock Guardrails (Optional)

- **Purpose**: Enterprise-grade content safety and response validation
- **Template**: `bedrock-guardrail.yaml` (separate deployment)
- **Features**:
  - **Content Filtering**: Blocks harmful content (hate, harassment, violence, self-harm)
  - **PII Protection**: Masks sensitive information (emails, phone numbers, addresses)
  - **Response Validation**: Enforces JSON-only structured outputs with schema validation
  - **Prompt Injection Protection**: Prevents malicious prompt manipulation
  - **Audit Logging**: All guardrail interactions logged to Amazon CloudWatch
- **Integration**: Optional parameter `BedrockGuardrailId` in main infrastructure
- **Schemas**: Pre-configured for variant selection and performance analysis responses

### 6. Security & Access Control

#### AWS IAM Roles

- **Amazon ECS Task Role**:
  - Amazon DynamoDB: Read/Write to all tables
  - Amazon S3: Write to event logs bucket
  - Amazon Bedrock: InvokeModel permissions
  - Amazon CloudWatch: PutMetricData, CreateLogStream
- **Amazon ECS Execution Role**:
  - Amazon ECR: Pull container images
  - Amazon CloudWatch: Create log groups and streams
- **Amazon CloudFront OAC Role**:
  - Amazon S3: GetObject on frontend bucket

#### Security Features

- **Encryption at Rest**: All Amazon DynamoDB tables and Amazon S3 buckets
- **Encryption in Transit**: HTTPS/TLS for all communications
- **Private Networking**: Amazon ECS tasks in private subnets
- **Least Privilege**: Minimal AWS IAM permissions

## Environment-Specific Configuration

### Development

- **Amazon ECS**: 1 task, smaller instance sizes
- **Amazon DynamoDB**: On-demand billing
- **Amazon CloudFront**: Disabled or simplified
- **Monitoring**: Basic Amazon CloudWatch only

### Production

- **Amazon ECS**: 2-10 tasks with auto-scaling
- **Amazon DynamoDB**: Provisioned capacity with auto-scaling
- **Amazon CloudFront**: Full CDN with custom domain
- **Monitoring**: Full observability stack

## Prerequisites

### 1. AWS CLI Configuration

```bash
# Configure AWS CLI with your credentials
aws configure
# or
export AWS_ACCESS_KEY_ID=your-access-key
export AWS_SECRET_ACCESS_KEY=your-secret-key
export AWS_DEFAULT_REGION=us-east-1
```

### 2. Required AWS Services Access

- **Amazon Bedrock**: Model access enabled in target region (us-east-1)
- **Amazon ECR**: Container registry access
- **Amazon VPC**: VPC creation permissions
- **Amazon ECS**: AWS Fargate service permissions
- **Amazon CloudFront**: Distribution creation
- **Amazon S3**: Bucket creation and management
- **Amazon DynamoDB**: Table creation and management
- **AWS IAM**: Role and policy creation

### 3. Local Development Tools

- **Finch**: For building container images (Docker alternative)
- **Node.js 18+**: For frontend development
- **Python 3.9+**: For backend development
- **AWS CLI v2**: For deployment commands
- **Git**: For version control and image tagging

## Deployment Guide

## Step-by-Step Deployment

### Step 1: Deploy Data Layer (Amazon DynamoDB + Amazon S3 + Amazon ECR)

```bash
# Deploy Amazon DynamoDB tables, Amazon S3 buckets, Amazon ECR repository, and shared logging bucket
aws cloudformation deploy \
  --template-file dynamodb-tables.yaml \
  --stack-name ab-testing-data \
  --parameter-overrides Environment=dev \
  --capabilities CAPABILITY_IAM \
  --region us-east-1
```

**Important**: The stack name `ab-testing-data` is the default value for the `DataStackName` parameter in app-infrastructure.yaml. If you use a different name, you'll need to pass it as a parameter in Step 3.

### Step 2: (Optional) Deploy Amazon Bedrock Guardrails

```bash
# Deploy Amazon Bedrock Guardrails for enterprise content safety (optional)
aws cloudformation deploy \
  --template-file bedrock-guardrail.yaml \
  --stack-name ab-testing-guardrail \
  --parameter-overrides Environment=dev \
  --capabilities CAPABILITY_IAM \
  --region us-east-1
```

### Step 3: Build and Push Container Image to Amazon ECR

**Deploy Script (backend/deploy.sh)**

Automated deployment process with the following features:

1. **Image Tagging**: Generates unique tag: `{environment}-{timestamp}-{git-hash}`
2. **Container Build**: Uses Finch to build image for linux/amd64 platform (Fargate compatibility)
3. **ECR Push**: Authenticates and pushes image to ECR with vulnerability scanning
4. **Parameter Store**: Updates deployment state (current → previous, new → current)
5. **ECS Update**:
   - Retrieves current task definition
   - Creates new task definition with updated image
   - Registers new task definition with ECS
   - Updates service with zero-downtime deployment
6. **Monitoring**: Provides commands for deployment monitoring and log viewing

**Key Features**:

- Immutable image tags prevent accidental overwrites
- Parameter Store tracks current and previous versions for rollback
- Validates ECR repository and image existence
- Container-aware (uses container name for targeted updates)

**Rollback Script (backend/rollback.sh)**

Comprehensive rollback mechanism:

1. **Validation**: Retrieves and validates previous image tag from Parameter Store
2. **ECR Verification**: Confirms previous image exists in ECR repository
3. **User Confirmation**: Interactive confirmation with version details
4. **State Management**: Swaps current and previous tags for potential re-rollback
5. **Service Update**: Registers new task definition and updates ECS service
6. **Monitoring**: Provides status checking commands

**Usage**:

```bash
# Deploy new version
cd backend
./deploy.sh

# Rollback to previous version
./rollback.sh
```

### Step 4: Deploy Complete Application Infrastructure

**Deploy without Bedrock Guardrails:**

```bash
# Deploy unified infrastructure (VPC, ALB, ECS, S3, CloudFront)
# This single template deploys both backend and frontend infrastructure
aws cloudformation deploy \
  --template-file app-infrastructure.yaml \
  --stack-name ab-testing-app \
  --parameter-overrides \
      Environment=dev \
      DataStackName=ab-testing-data \
      CidrBlock=10.0.0.0/16 \
  --capabilities CAPABILITY_IAM \
  --region us-east-1
```

**Deploy with Bedrock Guardrails:**

```bash
# Get guardrail ID from the guardrail stack (if deployed in Step 2)
GUARDRAIL_ID=$(aws cloudformation describe-stacks \
  --stack-name ab-testing-guardrail \
  --query 'Stacks[0].Outputs[?OutputKey==`GuardrailId`].OutputValue' \
  --output text \
  --region us-east-1)

# Deploy with guardrails enabled
aws cloudformation deploy \
  --template-file app-infrastructure.yaml \
  --stack-name ab-testing-app \
  --parameter-overrides \
      Environment=dev \
      DataStackName=ab-testing-data \
      BedrockGuardrailId=$GUARDRAIL_ID \
      CidrBlock=10.0.0.0/16 \
  --capabilities CAPABILITY_IAM \
  --region us-east-1
```

**Parameters Explained**:

- `Environment`: Environment name (dev/staging/prod)
- `DataStackName`: Name of the data stack deployed in Step 1 (default: ab-testing-data)
- `BedrockGuardrailId`: Bedrock Guardrail ID for content safety (optional - leave empty to disable)
- `CidrBlock`: VPC CIDR block (default: 10.0.0.0/16)

### Step 5: Deploy Frontend Application to S3

```bash
# Get CloudFront domain and S3 bucket from stack outputs
CLOUDFRONT_DOMAIN=$(aws cloudformation describe-stacks \
  --stack-name ab-testing-app \
  --query 'Stacks[0].Outputs[?OutputKey==`CloudFrontDomainName`].OutputValue' \
  --output text \
  --region us-east-1)

FRONTEND_BUCKET=$(aws cloudformation describe-stacks \
  --stack-name ab-testing-app \
  --query 'Stacks[0].Outputs[?OutputKey==`FrontendS3Bucket`].OutputValue' \
  --output text \
  --region us-east-1)

echo "CloudFront Domain: https://$CLOUDFRONT_DOMAIN"
echo "Frontend Bucket: $FRONTEND_BUCKET"

# Build frontend with CloudFront endpoint
cd frontend

# Create .env file with CloudFront API endpoint
cat > .env << EOF
REACT_APP_API_ENDPOINT=https://$CLOUDFRONT_DOMAIN/api
REACT_APP_EXPERIMENT_ID=your-experiment-id-here
EOF

# Build frontend
npm install
npm run build

# Deploy to S3
aws s3 sync dist/ s3://$FRONTEND_BUCKET/ --delete --region us-east-1

# Invalidate CloudFront cache
DISTRIBUTION_ID=$(aws cloudformation describe-stacks \
  --stack-name ab-testing-app \
  --query 'Stacks[0].Outputs[?OutputKey==`CloudFrontDistributionId`].OutputValue' \
  --output text \
  --region us-east-1)

aws cloudfront create-invalidation \
  --distribution-id $DISTRIBUTION_ID \
  --paths "/*" \
  --region us-east-1

cd ..
```

## Stack Outputs Reference

### Data Stack Outputs (ab-testing-data)

| Output Key                     | Description                                | Usage                          |
| ------------------------------ | ------------------------------------------ | ------------------------------ |
| `ECRRepositoryUri`             | Amazon ECR repository URI                  | Used for pushing Docker images |
| `ExperimentsTable`             | Amazon DynamoDB experiments table name     | Auto-imported by app stack     |
| `PersonalizationProfilesTable` | Amazon DynamoDB personalization table name | Auto-imported by app stack     |
| `EventsTable`                  | Amazon DynamoDB events table name          | Auto-imported by app stack     |
| `AssignmentHistoryTable`       | Amazon DynamoDB assignments table name     | Auto-imported by app stack     |
| `BatchJobsTable`               | Amazon DynamoDB batch jobs table name      | Auto-imported by app stack     |
| `EventLogsBucket`              | Amazon S3 event logs bucket name           | Auto-imported by app stack     |
| `LoggingBucket`                | Amazon S3 access logs bucket name          | Auto-imported by app stack     |

### App Stack Outputs (ab-testing-app)

| Output Key                 | Description                       | Usage                              |
| -------------------------- | --------------------------------- | ---------------------------------- |
| `CloudFrontDomainName`     | **PRIMARY PUBLIC ENDPOINT**       | Use this to access the application |
| `CloudFrontURL`            | Complete HTTPS URL                | Direct link to application         |
| `CloudFrontDistributionId` | Amazon CloudFront distribution ID | For cache invalidation             |
| `FrontendS3Bucket`         | Frontend Amazon S3 bucket name    | For deploying frontend assets      |
| `PrivateALBDNSName`        | Private ALB DNS (internal only)   | Not directly accessible            |
| `VPC`                      | Amazon VPC ID                     | For reference                      |
| `ECSCluster`               | Amazon ECS cluster name           | For monitoring                     |
| `ECSService`               | Amazon ECS service name           | For monitoring                     |

### Accessing Your Application

```bash
# Get the primary public endpoint (CloudFront)
CLOUDFRONT_URL=$(aws cloudformation describe-stacks \
  --stack-name ab-testing-app \
  --query 'Stacks[0].Outputs[?OutputKey==`CloudFrontURL`].OutputValue' \
  --output text \
  --region us-east-1)

echo "Application URL: $CLOUDFRONT_URL"
echo "Frontend: $CLOUDFRONT_URL"
echo "Backend API: $CLOUDFRONT_URL/api"
echo "Health Check: $CLOUDFRONT_URL/api/health"
```

**Note**: The private ALB DNS is NOT directly accessible from the internet. All traffic must go through CloudFront.

## Cleanup

### Delete Stacks in Reverse Order

```bash
# Step 1: Empty S3 buckets first (required before stack deletion)
FRONTEND_BUCKET=$(aws cloudformation describe-stacks \
  --stack-name ab-testing-app \
  --query 'Stacks[0].Outputs[?OutputKey==`FrontendS3Bucket`].OutputValue' \
  --output text \
  --region us-east-1)

EVENT_LOGS_BUCKET=$(aws cloudformation describe-stacks \
  --stack-name ab-testing-data \
  --query 'Stacks[0].Outputs[?OutputKey==`EventLogsBucket`].OutputValue' \
  --output text \
  --region us-east-1)

LOGGING_BUCKET=$(aws cloudformation describe-stacks \
  --stack-name ab-testing-data \
  --query 'Stacks[0].Outputs[?OutputKey==`LoggingBucket`].OutputValue' \
  --output text \
  --region us-east-1)

# Empty all buckets
aws s3 rm s3://$FRONTEND_BUCKET --recursive
aws s3 rm s3://$EVENT_LOGS_BUCKET --recursive
aws s3 rm s3://$LOGGING_BUCKET --recursive

# Step 2: Delete app infrastructure stack
aws cloudformation delete-stack \
  --stack-name ab-testing-app \
  --region us-east-1

# Wait for deletion to complete
aws cloudformation wait stack-delete-complete \
  --stack-name ab-testing-app \
  --region us-east-1

# Step 3: Delete Bedrock guardrail stack (if deployed)
aws cloudformation delete-stack \
  --stack-name ab-testing-guardrail \
  --region us-east-1

# Wait for deletion to complete
aws cloudformation wait stack-delete-complete \
  --stack-name ab-testing-guardrail \
  --region us-east-1

# Step 4: Delete data stack
aws cloudformation delete-stack \
  --stack-name ab-testing-data \
  --region us-east-1

# Wait for deletion to complete
aws cloudformation wait stack-delete-complete \
  --stack-name ab-testing-data \
  --region us-east-1
```

### Quick Cleanup Script

```bash
#!/bin/bash
# cleanup.sh - Complete infrastructure cleanup

REGION="us-east-1"
APP_STACK="ab-testing-app"
DATA_STACK="ab-testing-data"
GUARDRAIL_STACK="ab-testing-guardrail"

echo "Starting cleanup process..."

# Get bucket names
FRONTEND_BUCKET=$(aws cloudformation describe-stacks --stack-name $APP_STACK --query 'Stacks[0].Outputs[?OutputKey==`FrontendS3Bucket`].OutputValue' --output text --region $REGION)
EVENT_LOGS_BUCKET=$(aws cloudformation describe-stacks --stack-name $DATA_STACK --query 'Stacks[0].Outputs[?OutputKey==`EventLogsBucket`].OutputValue' --output text --region $REGION)
LOGGING_BUCKET=$(aws cloudformation describe-stacks --stack-name $DATA_STACK --query 'Stacks[0].Outputs[?OutputKey==`LoggingBucket`].OutputValue' --output text --region $REGION)

# Empty buckets
echo "Emptying S3 buckets..."
aws s3 rm s3://$FRONTEND_BUCKET --recursive
aws s3 rm s3://$EVENT_LOGS_BUCKET --recursive
aws s3 rm s3://$LOGGING_BUCKET --recursive

# Delete stacks
echo "Deleting app stack..."
aws cloudformation delete-stack --stack-name $APP_STACK --region $REGION
aws cloudformation wait stack-delete-complete --stack-name $APP_STACK --region $REGION

echo "Deleting Bedrock guardrail stack (if exists)..."
aws cloudformation delete-stack --stack-name $GUARDRAIL_STACK --region $REGION 2>/dev/null
aws cloudformation wait stack-delete-complete --stack-name $GUARDRAIL_STACK --region $REGION 2>/dev/null

echo "Deleting data stack..."
aws cloudformation delete-stack --stack-name $DATA_STACK --region $REGION
aws cloudformation wait stack-delete-complete --stack-name $DATA_STACK --region $REGION

echo "Cleanup complete!"
```

## Troubleshooting

### Common Issues

1. **Stack Creation Failed**:

   - Check CloudFormation events in AWS Console
   - Verify IAM permissions
   - Ensure unique S3 bucket names

2. **ECS Service Not Starting**:

   - Check ECS service events
   - Verify ECR image URI is correct
   - Check security group configurations

3. **Frontend Not Loading**:

   - Verify S3 bucket policy
   - Check CloudFront distribution status
   - Ensure files are uploaded to S3

4. **Backend API Errors**:
   - Check ECS task logs in CloudWatch
   - Verify environment variables
   - Test ALB health checks

## Additional Resources

### AWS Documentation

- [CloudFront VPC Origins](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-vpc-origins.html)
- [ECS Fargate](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html)
- [Application Load Balancer](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/)
- [VPC Endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints.html)

### Security Best Practices

- [AWS Well-Architected Framework - Security Pillar](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html)
- [IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [VPC Security Best Practices](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-best-practices.html)
