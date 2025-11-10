#!/bin/bash

# Deploy script for A/B Testing Backend ECS Service
# This script builds and pushes the Docker image with unique tags, updates parameter store,
# registers a new task definition, and updates ECS service
set -e

# Configuration
REGION=${AWS_REGION:-us-east-1}
ENVIRONMENT=${ENVIRONMENT:-dev}
DATA_STACK_NAME=${DATA_STACK_NAME:-ab-testing-data}
APP_STACK_NAME=${APP_STACK_NAME:-ab-testing-application}

# Generate unique image tag: {environment}-{timestamp}-{git-short-hash}
TIMESTAMP=$(date +%Y%m%d-%H%M%S)
GIT_HASH=$(git rev-parse --short HEAD 2>/dev/null || echo "nogit")
IMAGE_TAG="${ENVIRONMENT}-${TIMESTAMP}-${GIT_HASH}"

echo "🚀 Deploying A/B Testing Backend to ECS..."
echo "Region: $REGION"
echo "Environment: $ENVIRONMENT"
echo "Data Stack: $DATA_STACK_NAME"
echo "App Stack: $APP_STACK_NAME"
echo "Image Tag: $IMAGE_TAG"

# Get ECR repository URI from data stack outputs
echo "🔍 Getting ECR repository from data stack..."
ECR_REPO=$(aws cloudformation describe-stacks \
    --stack-name "$DATA_STACK_NAME" \
    --region "$REGION" \
    --query 'Stacks[0].Outputs[?OutputKey==`ECRRepositoryUri`].OutputValue' \
    --output text 2>/dev/null || echo "")

if [ -z "$ECR_REPO" ]; then
    echo "❌ ECR repository not found in data stack outputs."
    echo "Please ensure the data stack '$DATA_STACK_NAME' is deployed first."
    exit 1
fi

echo "📦 ECR Repository: $ECR_REPO"

# Check if image tag already exists (should not with immutable tags)
echo "🔍 Checking if image tag already exists..."
IMAGE_EXISTS=$(aws ecr describe-images \
    --repository-name $(echo $ECR_REPO | awk -F'/' '{print $NF}') \
    --image-ids imageTag=$IMAGE_TAG \
    --region "$REGION" \
    --query 'imageDetails[0].imageTags[0]' \
    --output text 2>/dev/null || echo "")

if [ "$IMAGE_EXISTS" == "$IMAGE_TAG" ]; then
    echo "❌ Image tag $IMAGE_TAG already exists in ECR!"
    echo "This should not happen with immutable tags. Please investigate."
    exit 1
fi

# Login to ECR
echo "🔐 Logging into ECR..."
aws ecr get-login-password --region "$REGION" | finch login --username AWS --password-stdin "$ECR_REPO"

# Build Docker image (single platform - amd64 for Fargate)
echo "🔨 Building image for linux/amd64 using Finch..."
finch build --platform linux/amd64 -t "$ECR_REPO:$IMAGE_TAG" .

# Push image to ECR
echo "📤 Pushing image to ECR..."
finch push "$ECR_REPO:$IMAGE_TAG"

# Get current image tag from parameter store (for rollback)
echo "📥 Getting current image tag from parameter store..."
CURRENT_TAG=$(aws ssm get-parameter \
    --name "/ab-testing/$ENVIRONMENT/current-image-tag" \
    --region "$REGION" \
    --query 'Parameter.Value' \
    --output text 2>/dev/null || echo "latest")

echo "Current tag in parameter store: $CURRENT_TAG"

# Update parameter store: move current to previous, set new as current
echo "📝 Updating parameter store..."

# Update previous tag parameter
aws ssm put-parameter \
    --name "/ab-testing/$ENVIRONMENT/previous-image-tag" \
    --value "$CURRENT_TAG" \
    --type String \
    --overwrite \
    --region "$REGION"

echo "✅ Updated previous-image-tag to: $CURRENT_TAG"

# Update current tag parameter
aws ssm put-parameter \
    --name "/ab-testing/$ENVIRONMENT/current-image-tag" \
    --value "$IMAGE_TAG" \
    --type String \
    --overwrite \
    --region "$REGION"

echo "✅ Updated current-image-tag to: $IMAGE_TAG"

# Get ECS cluster and service names from app stack outputs
echo "🔍 Getting ECS cluster and service from app stack..."
ECS_CLUSTER=$(aws cloudformation describe-stacks \
    --stack-name "$APP_STACK_NAME" \
    --region "$REGION" \
    --query 'Stacks[0].Outputs[?OutputKey==`ECSCluster`].OutputValue' \
    --output text 2>/dev/null || echo "")

ECS_SERVICE=$(aws cloudformation describe-stacks \
    --stack-name "$APP_STACK_NAME" \
    --region "$REGION" \
    --query 'Stacks[0].Outputs[?OutputKey==`ECSService`].OutputValue' \
    --output text 2>/dev/null || echo "")

if [ -z "$ECS_CLUSTER" ] || [ -z "$ECS_SERVICE" ]; then
    echo "❌ ECS cluster or service not found in app stack outputs."
    echo "Please ensure the app stack '$APP_STACK_NAME' is deployed."
    exit 1
fi

echo "🎯 ECS Cluster: $ECS_CLUSTER"
echo "🎯 ECS Service: $ECS_SERVICE"

# Get current task definition
echo "🔍 Getting current task definition..."
TASK_DEF_ARN=$(aws ecs describe-services \
    --cluster "$ECS_CLUSTER" \
    --services "$ECS_SERVICE" \
    --region "$REGION" \
    --query 'services[0].taskDefinition' \
    --output text)

echo "Current task definition: $TASK_DEF_ARN"

# Get task definition JSON and update image
echo "📝 Creating new task definition with updated image..."
TASK_DEF_JSON=$(aws ecs describe-task-definition \
    --task-definition "$TASK_DEF_ARN" \
    --region "$REGION" \
    --query 'taskDefinition')

# Update image in task definition - find container by name to avoid index errors
CONTAINER_NAME="$APP_STACK_NAME-$ENVIRONMENT"
NEW_TASK_DEF=$(echo "$TASK_DEF_JSON" | jq --arg IMAGE "$ECR_REPO:$IMAGE_TAG" --arg CONTAINER "$CONTAINER_NAME" '
    .containerDefinitions = [.containerDefinitions[] | if .name == $CONTAINER then .image = $IMAGE else . end] |
    del(.taskDefinitionArn, .revision, .status, .requiresAttributes, .compatibilities, .registeredAt, .registeredBy)
')

# Register new task definition
echo "📝 Registering new task definition..."
NEW_TASK_DEF_ARN=$(aws ecs register-task-definition \
    --cli-input-json "$NEW_TASK_DEF" \
    --region "$REGION" \
    --query 'taskDefinition.taskDefinitionArn' \
    --output text)

echo "✅ New task definition registered: $NEW_TASK_DEF_ARN"

# Update ECS service with new task definition
echo "🔄 Updating ECS service with new task definition..."
aws ecs update-service \
    --cluster "$ECS_CLUSTER" \
    --service "$ECS_SERVICE" \
    --task-definition "$NEW_TASK_DEF_ARN" \
    --force-new-deployment \
    --region "$REGION" \
    --query 'service.{ServiceName:serviceName,TaskDefinition:taskDefinition,DesiredCount:desiredCount,RunningCount:runningCount}' \
    --output table

echo ""
echo "✅ Deployment initiated successfully!"
echo ""
echo "📊 Deployment Summary:"
echo "  Image Tag: $IMAGE_TAG"
echo "  Previous Tag (rollback): $CURRENT_TAG"
echo "  ECR Repository: $ECR_REPO"
echo "  Task Definition: $NEW_TASK_DEF_ARN"
echo "  Parameter Store: /ab-testing/$ENVIRONMENT/current-image-tag"
echo ""
echo "📊 Monitor deployment status:"
echo "  aws ecs describe-services \\"
echo "    --cluster $ECS_CLUSTER \\"
echo "    --services $ECS_SERVICE \\"
echo "    --region $REGION"
echo ""
echo "📋 View ECS task logs:"
echo "  aws logs tail /ecs/$APP_STACK_NAME-$ENVIRONMENT --follow --region $REGION"
echo ""
echo "🌐 Access application via CloudFront:"
CLOUDFRONT_URL=$(aws cloudformation describe-stacks \
    --stack-name "$APP_STACK_NAME" \
    --region "$REGION" \
    --query 'Stacks[0].Outputs[?OutputKey==`CloudFrontURL`].OutputValue' \
    --output text 2>/dev/null || echo "")
if [ -n "$CLOUDFRONT_URL" ]; then
    echo "  Frontend: $CLOUDFRONT_URL"
    echo "  API: $CLOUDFRONT_URL/api"
    echo "  Health: $CLOUDFRONT_URL/api/health"
fi
echo ""
echo "🔄 To rollback to previous version, run:"
echo "  ./rollback.sh"
