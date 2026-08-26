#!/bin/bash
# Verify Infrastructure Health
# Checks that all provisioned resources are healthy

set -e

PROJECT_NAME="${1}"
ENVIRONMENT="${2}"
ARCHETYPE="${3}"
AWS_REGION="${4:-us-east-1}"

if [ -z "$PROJECT_NAME" ] || [ -z "$ENVIRONMENT" ] || [ -z "$ARCHETYPE" ]; then
    echo "Usage: $0 <project-name> <environment> <archetype> [region]"
    exit 1
fi

echo "========================================="
echo "Infrastructure Health Check"
echo "========================================="
echo "Project: $PROJECT_NAME"
echo "Environment: $ENVIRONMENT"
echo "Archetype: $ARCHETYPE"
echo "Region: $AWS_REGION"
echo ""

FAILED=0

# Function to check resource
check_resource() {
    local name="$1"
    local command="$2"

    echo -n "Checking $name... "
    if eval "$command" &>/dev/null; then
        echo "✓ HEALTHY"
        return 0
    else
        echo "✗ FAILED"
        FAILED=$((FAILED + 1))
        return 1
    fi
}

# VPC health (for containerized/traditional)
if [ "$ARCHETYPE" = "containerized-web-app" ] || [ "$ARCHETYPE" = "traditional-monolith" ]; then
    VPC_ID=$(aws ec2 describe-vpcs \
        --filters "Name=tag:Project,Values=$PROJECT_NAME" "Name=tag:Environment,Values=$ENVIRONMENT" \
        --query 'Vpcs[0].VpcId' --output text --region "$AWS_REGION")

    check_resource "VPC" "[ '$VPC_ID' != 'None' ]"

    if [ "$VPC_ID" != "None" ]; then
        SUBNET_COUNT=$(aws ec2 describe-subnets \
            --filters "Name=vpc-id,Values=$VPC_ID" \
            --query 'length(Subnets)' --output text --region "$AWS_REGION")
        check_resource "Subnets (expected ≥4)" "[ $SUBNET_COUNT -ge 4 ]"
    fi
fi

# ECS health (containerized only)
if [ "$ARCHETYPE" = "containerized-web-app" ]; then
    CLUSTER_NAME="${PROJECT_NAME}-${ENVIRONMENT}-cluster"
    SERVICE_NAME="${PROJECT_NAME}-${ENVIRONMENT}-service"

    check_resource "ECS Cluster" \
        "aws ecs describe-clusters --clusters $CLUSTER_NAME --region $AWS_REGION --query 'clusters[0].status' --output text | grep -q ACTIVE"

    RUNNING_COUNT=$(aws ecs describe-services \
        --cluster "$CLUSTER_NAME" \
        --services "$SERVICE_NAME" \
        --query 'services[0].runningCount' \
        --output text --region "$AWS_REGION" 2>/dev/null || echo "0")

    DESIRED_COUNT=$(aws ecs describe-services \
        --cluster "$CLUSTER_NAME" \
        --services "$SERVICE_NAME" \
        --query 'services[0].desiredCount' \
        --output text --region "$AWS_REGION" 2>/dev/null || echo "0")

    check_resource "ECS Service (running=$RUNNING_COUNT, desired=$DESIRED_COUNT)" \
        "[ $RUNNING_COUNT -eq $DESIRED_COUNT ] && [ $RUNNING_COUNT -gt 0 ]"

    # ALB health
    ALB_ARN=$(aws elbv2 describe-load-balancers \
        --query "LoadBalancers[?contains(LoadBalancerName, '$PROJECT_NAME-$ENVIRONMENT')].LoadBalancerArn | [0]" \
        --output text --region "$AWS_REGION" 2>/dev/null || echo "None")

    check_resource "Application Load Balancer" "[ '$ALB_ARN' != 'None' ]"

    if [ "$ALB_ARN" != "None" ]; then
        TG_ARN=$(aws elbv2 describe-target-groups \
            --load-balancer-arn "$ALB_ARN" \
            --query 'TargetGroups[0].TargetGroupArn' \
            --output text --region "$AWS_REGION" 2>/dev/null || echo "None")

        if [ "$TG_ARN" != "None" ]; then
            HEALTHY_COUNT=$(aws elbv2 describe-target-health \
                --target-group-arn "$TG_ARN" \
                --query "length(TargetHealthDescriptions[?TargetHealth.State=='healthy'])" \
                --output text --region "$AWS_REGION" 2>/dev/null || echo "0")

            check_resource "ALB Healthy Targets" "[ $HEALTHY_COUNT -gt 0 ]"
        fi
    fi

    # RDS health
    DB_INSTANCE_ID="${PROJECT_NAME}-${ENVIRONMENT}-db"
    DB_STATUS=$(aws rds describe-db-instances \
        --db-instance-identifier "$DB_INSTANCE_ID" \
        --query 'DBInstances[0].DBInstanceStatus' \
        --output text --region "$AWS_REGION" 2>/dev/null || echo "not-found")

    check_resource "RDS Database (status=$DB_STATUS)" "[ '$DB_STATUS' = 'available' ]"

    # Redis health (if enabled)
    REDIS_CLUSTER_ID="${PROJECT_NAME}-${ENVIRONMENT}-redis"
    REDIS_STATUS=$(aws elasticache describe-replication-groups \
        --replication-group-id "$REDIS_CLUSTER_ID" \
        --query 'ReplicationGroups[0].Status' \
        --output text --region "$AWS_REGION" 2>/dev/null || echo "not-found")

    if [ "$REDIS_STATUS" != "not-found" ]; then
        check_resource "ElastiCache Redis (status=$REDIS_STATUS)" "[ '$REDIS_STATUS' = 'available' ]"
    fi
fi

# Lambda health (serverless only)
if [ "$ARCHETYPE" = "serverless-api" ]; then
    FUNCTION_NAME="${PROJECT_NAME}-${ENVIRONMENT}-api"

    check_resource "Lambda Function" \
        "aws lambda get-function --function-name $FUNCTION_NAME --region $AWS_REGION --query 'Configuration.State' --output text | grep -q Active"

    # API Gateway health
    API_ID=$(aws apigatewayv2 get-apis \
        --query "Items[?Name=='${PROJECT_NAME}-${ENVIRONMENT}-api'].ApiId | [0]" \
        --output text --region "$AWS_REGION" 2>/dev/null || echo "None")

    check_resource "API Gateway" "[ '$API_ID' != 'None' ]"

    # DynamoDB health (if enabled)
    TABLE_NAME="${PROJECT_NAME}-${ENVIRONMENT}-table"
    TABLE_STATUS=$(aws dynamodb describe-table \
        --table-name "$TABLE_NAME" \
        --query 'Table.TableStatus' \
        --output text --region "$AWS_REGION" 2>/dev/null || echo "not-found")

    if [ "$TABLE_STATUS" != "not-found" ]; then
        check_resource "DynamoDB Table (status=$TABLE_STATUS)" "[ '$TABLE_STATUS' = 'ACTIVE' ]"
    fi
fi

# CloudFront health (static site only)
if [ "$ARCHETYPE" = "static-site" ]; then
    BUCKET_NAME="${PROJECT_NAME}-${ENVIRONMENT}-site"

    check_resource "S3 Bucket" \
        "aws s3api head-bucket --bucket $BUCKET_NAME --region $AWS_REGION"

    DISTRIBUTION_ID=$(aws cloudfront list-distributions \
        --query "DistributionList.Items[?Origins.Items[0].DomainName==\`${BUCKET_NAME}.s3.${AWS_REGION}.amazonaws.com\`].Id | [0]" \
        --output text 2>/dev/null || echo "None")

    check_resource "CloudFront Distribution" "[ '$DISTRIBUTION_ID' != 'None' ]"

    if [ "$DISTRIBUTION_ID" != "None" ]; then
        DIST_STATUS=$(aws cloudfront get-distribution \
            --id "$DISTRIBUTION_ID" \
            --query 'Distribution.Status' \
            --output text 2>/dev/null || echo "Unknown")

        check_resource "CloudFront Status ($DIST_STATUS)" "[ '$DIST_STATUS' = 'Deployed' ]"
    fi
fi

# CloudWatch Logs health
LOG_GROUP="/aws/${PROJECT_NAME}/${ENVIRONMENT}"
check_resource "CloudWatch Log Group" \
    "aws logs describe-log-groups --log-group-name-prefix $LOG_GROUP --region $AWS_REGION --query 'length(logGroups)' --output text | grep -qv '^0$'"

# Summary
echo ""
echo "========================================="
if [ $FAILED -eq 0 ]; then
    echo "✓ All health checks passed!"
    exit 0
else
    echo "✗ $FAILED health check(s) failed"
    exit 1
fi
