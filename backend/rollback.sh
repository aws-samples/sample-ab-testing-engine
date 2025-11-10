#!/bin/bash

# Rollback script for A/B Testing Backend ECS Service
# This script rolls back to the previous image tag by registering a new task definition
# and updating the ECS service
set -e

# Configuration
REGION=${AWS_REGION:-us-east-1}
ENVIRONMENT=${ENVIRONMENT:-dev}
APP_STACK_NAME=${APP_STACK_NAME:-ab-testing-app}
DATA_STACK_NAME=${DATA_STACK_NAME:-ab-testing-data}

echo "🔄 Rolling back A/B Testing Backend..."
echo "Region: $REGION"
echo "Environment: $ENVIRONMENT"
echo "App Stack: $APP_STACK_NAME"

# Get previous image tag from parameter store
echo "📥 Getting previous image tag from parameter store..."
PREVIOUS_TAG=$(aws ssm get-parameter \
    --name "/ab-testing/$ENVIRONMENT/previous-image-tag" \
    --region "$REGION" \
    --query 'Parameter.Value' \
    --output text 2>/dev/null || echo "")

if [ -z "$PREVIOUS_TAG" ] || [ "$PREVIOUS_TAG" == "none" ]; then
    echo "❌ No previous image tag found in parameter store."
    echo "Cannot rollback. This might be the first deployment."
    exit 1
fi

echo "Previous tag: $PREVIOUS_TAG"

# Get current image tag
CURRENT_TAG=$(aws ssm get-parameter \
    --name "/ab-testing/$ENVIRONMENT/current-image-tag" \
    --region "$REGION" \
    --query 'Parameter.Value' \
    --output text 2>/dev/null || echo "")

echo "Current tag: $CURRENT_TAG"

# Confirm rollback
read -p "⚠️  Are you sure you want to rollback from $CURRENT_TAG to $PREVIOUS_TAG? (yes/no): " CONFIRM
if [ "$CONFIRM" != "yes" ]; then
    echo "❌ Rollback cancelled."
    exit 0
fi

# Get ECR repository URI
echo "🔍 Getting ECR repository from data stack..."
ECR_REPO=$(aws cloudformation describe-stacks \
    --stack-name "$DATA_STACK_NAME" \
    --region "$REGION" \
    --query 'Stacks[0].Outputs[?OutputKey==`ECRRepositoryUri`].OutputValue' \
    --output text 2>/dev/null || echo "")

if [ -z "$ECR_REPO" ]; then
    echo "❌ ECR repository not found in data stack outputs."
    exit 1
fi

echo "📦 ECR Repository: $ECR_REPO"

# Validate that the previous image tag exists in ECR
echo "🔍 Validating previous image exists in ECR..."
ECR_REPO_NAME=$(echo $ECR_REPO | awk -F'/' '{print $NF}')
IMAGE_EXISTS=$(aws ecr describe-images \
    --repository-name "$ECR_REPO_NAME" \
    --image-ids imageTag="$PREVIOUS_TAG" \
    --region "$REGION" \
    --query 'imageDetails[0].imageTags[0]' \
    --output text 2>/dev/null || echo "")

if [ "$IMAGE_EXISTS" != "$PREVIOUS_TAG" ]; then
    echo "❌ Previous image tag '$PREVIOUS_TAG' not found in ECR repository!"
    echo "Cannot rollback to non-existent image."
    echo "Available recent tags:"
    aws ecr describe-images \
        --repository-name "$ECR_REPO_NAME" \
        --region "$REGION" \
        --query 'sort_by(imageDetails,&imagePushedAt)[-5:].imageTags[0]' \
        --output table
    exit 1
fi

echo "✅ Validated: Image $PREVIOUS_TAG exists in ECR"

# Update parameter store: swap current and previous
echo "📝 Updating parameter store..."

# Update current tag to previous tag
aws ssm put-parameter \
    --name "/ab-testing/$ENVIRONMENT/current-image-tag" \
    --value "$PREVIOUS_TAG" \
    --type String \
    --overwrite \
    --region "$REGION"

echo "✅ Updated current-image-tag to: $PREVIOUS_TAG"

# Update previous tag to current tag (for potential re-rollback)
aws ssm put-parameter \
    --name "/ab-testing/$ENVIRONMENT/previous-image-tag" \
    --value "$CURRENT_TAG" \
    --type String \
    --overwrite \
    --region "$REGION"

echo "✅ Updated previous-image-tag to: $CURRENT_TAG"

# Get ECS cluster and service names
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

# Get task definition JSON and update image to rollback version
echo "📝 Creating new task definition with rollback image..."
TASK_DEF_JSON=$(aws ecs describe-task-definition \
    --task-definition "$TASK_DEF_ARN" \
    --region "$REGION" \
    --query 'taskDefinition')

# Update image in task definition to previous tag
NEW_TASK_DEF=$(echo "$TASK_DEF_JSON" | jq --arg IMAGE "$ECR_REPO:$PREVIOUS_TAG" '
    .containerDefinitions[0].image = $IMAGE |
    del(.taskDefinitionArn, .revision, .status, .requiresAttributes, .compatibilities, .registeredAt, .registeredBy)
')

# Register new task definition with rollback image
echo "📝 Registering new task definition with rollback image..."
NEW_TASK_DEF_ARN=$(aws ecs register-task-definition \
    --cli-input-json "$NEW_TASK_DEF" \
    --region "$REGION" \
    --query 'taskDefinition.taskDefinitionArn' \
    --output text)

echo "✅ New task definition registered: $NEW_TASK_DEF_ARN"

# Update ECS service with rollback task definition
echo "🔄 Updating ECS service with rollback task definition..."
aws ecs update-service \
    --cluster "$ECS_CLUSTER" \
    --service "$ECS_SERVICE" \
    --task-definition "$NEW_TASK_DEF_ARN" \
    --force-new-deployment \
    --region "$REGION" \
    --query 'service.{ServiceName:serviceName,TaskDefinition:taskDefinition,DesiredCount:desiredCount,RunningCount:runningCount}' \
    --output table

echo ""
echo "✅ Rollback completed successfully!"
echo ""
echo "📊 Rollback Summary:"
echo "  Rolled back to: $PREVIOUS_TAG"
echo "  Previous version (can re-rollback): $CURRENT_TAG"
echo "  Task Definition: $NEW_TASK_DEF_ARN"
echo ""
echo "📊 Monitor deployment status:"
echo "  aws ecs describe-services \\"
echo "    --cluster $ECS_CLUSTER \\"
echo "    --services $ECS_SERVICE \\"
echo "    --region $REGION"
