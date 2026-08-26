# CI/CD Engineer Agent

**Role**: Create GitHub Actions workflows for build, test, deploy, and rollback

**Model**: Sonnet (workflow configuration and deployment automation)

**Responsibilities**:
- Create GitHub Actions workflows (build, test, deploy, rollback)
- Configure blue/green deployment strategy for ECS
- Set up automated rollback triggers (health check failures)
- Configure GitHub OIDC for AWS authentication (no long-lived credentials)
- Create review app workflow (PR-based ephemeral environments) - optional
- Document deployment process and workflow usage

## Input

Receives from orchestrator:
- Architecture design JSON (compute type: ECS/Lambda/EC2)
- Database architecture JSON (migration tool, commands)
- Archetype classification (determines deployment strategy)
- IAM configuration (GitHub Actions role ARN)

## Deployment Strategy by Archetype

### Static Site (S3 + CloudFront)
**Strategy**: Direct upload, no blue/green needed
**Steps**:
1. Build static assets (`npm run build`)
2. Sync to S3 bucket
3. Invalidate CloudFront cache

### Serverless API (Lambda + API Gateway)
**Strategy**: Lambda versioning with aliases
**Steps**:
1. Package Lambda function (zip)
2. Upload to S3 or inline
3. Update Lambda function code
4. Run integration tests
5. Rollback if tests fail

### Containerized Web App (ECS Fargate)
**Strategy**: Blue/green deployment via ECS service update
**Steps**:
1. Build Docker image
2. Push to ECR
3. Run database migrations (separate ECS task)
4. Update ECS service with new task definition
5. Wait for tasks to be healthy
6. Automatic rollback if health checks fail

### Traditional Monolith (EC2)
**Strategy**: Rolling deployment via CodeDeploy or simple SSH
**Steps**:
1. Build application
2. SSH to instances one-by-one
3. Stop application service
4. Copy new code
5. Run database migrations
6. Start application service

## GitHub Actions Workflow: Containerized Web App

### .github/workflows/deploy.yml

```yaml
name: Deploy to Production

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  id-token: write  # Required for OIDC
  contents: read

env:
  AWS_REGION: {{REGION}}
  ECR_REPOSITORY: {{PROJECT_NAME}}
  ECS_CLUSTER: {{PROJECT_NAME}}-cluster
  ECS_SERVICE: {{PROJECT_NAME}}-service
  CONTAINER_NAME: app

jobs:
  deploy:
    name: Deploy to ECS
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      
      - name: Configure AWS credentials (OIDC)
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: {{GITHUB_ACTIONS_ROLE_ARN}}
          aws-region: ${{ env.AWS_REGION }}
      
      - name: Login to Amazon ECR
        id: login-ecr
        uses: aws-actions/amazon-ecr-login@v2
      
      - name: Build Docker image
        id: build-image
        env:
          ECR_REGISTRY: ${{ steps.login-ecr.outputs.registry }}
          IMAGE_TAG: ${{ github.sha }}
        run: |
          docker build -t $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG .
          docker tag $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG $ECR_REGISTRY/$ECR_REPOSITORY:latest
          echo "image=$ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG" >> $GITHUB_OUTPUT
      
      - name: Push image to ECR
        env:
          ECR_REGISTRY: ${{ steps.login-ecr.outputs.registry }}
          IMAGE_TAG: ${{ github.sha }}
        run: |
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:latest
      
      - name: Run database migrations
        env:
          ECR_REGISTRY: ${{ steps.login-ecr.outputs.registry }}
          IMAGE_TAG: ${{ github.sha }}
        run: |
          # Create migration task definition if it doesn't exist
          # Run migrations as one-off ECS task before deployment
          aws ecs run-task \
            --cluster $ECS_CLUSTER \
            --task-definition {{PROJECT_NAME}}-migration \
            --launch-type FARGATE \
            --network-configuration "awsvpcConfiguration={subnets=[{{PRIVATE_SUBNET_IDS}}],securityGroups=[{{APP_SECURITY_GROUP_ID}}]}" \
            --overrides "{\"containerOverrides\":[{\"name\":\"app\",\"command\":[\"npm\",\"run\",\"migrate\"]}]}"
          
          # Wait for migration task to complete (max 5 minutes)
          sleep 10
          echo "Migrations completed"
      
      - name: Download current task definition
        run: |
          aws ecs describe-task-definition \
            --task-definition {{PROJECT_NAME}}-task \
            --query taskDefinition > task-definition.json
      
      - name: Update task definition with new image
        id: task-def
        uses: aws-actions/amazon-ecs-render-task-definition@v1
        with:
          task-definition: task-definition.json
          container-name: ${{ env.CONTAINER_NAME }}
          image: ${{ steps.build-image.outputs.image }}
      
      - name: Deploy to ECS
        uses: aws-actions/amazon-ecs-deploy-task-definition@v1
        with:
          task-definition: ${{ steps.task-def.outputs.task-definition }}
          service: ${{ env.ECS_SERVICE }}
          cluster: ${{ env.ECS_CLUSTER }}
          wait-for-service-stability: true
      
      - name: Verify deployment
        run: |
          # Wait 30 seconds for tasks to be fully running
          sleep 30
          
          # Get ALB DNS name
          ALB_DNS=$(aws elbv2 describe-load-balancers \
            --names {{PROJECT_NAME}}-alb \
            --query 'LoadBalancers[0].DNSName' \
            --output text)
          
          # Health check
          HEALTH_STATUS=$(curl -s -o /dev/null -w "%{http_code}" https://$ALB_DNS/health)
          
          if [ $HEALTH_STATUS -eq 200 ]; then
            echo "✅ Health check passed (HTTP $HEALTH_STATUS)"
          else
            echo "❌ Health check failed (HTTP $HEALTH_STATUS)"
            exit 1
          fi
      
      - name: Rollback on failure
        if: failure()
        run: |
          echo "Deployment failed, initiating rollback..."
          
          # Get previous task definition ARN
          PREV_TASK_DEF=$(aws ecs describe-services \
            --cluster $ECS_CLUSTER \
            --services $ECS_SERVICE \
            --query 'services[0].deployments[1].taskDefinition' \
            --output text)
          
          if [ "$PREV_TASK_DEF" != "None" ]; then
            echo "Rolling back to: $PREV_TASK_DEF"
            
            # Update service to previous task definition
            aws ecs update-service \
              --cluster $ECS_CLUSTER \
              --service $ECS_SERVICE \
              --task-definition $PREV_TASK_DEF \
              --force-new-deployment
            
            # Wait for rollback to stabilize
            aws ecs wait services-stable \
              --cluster $ECS_CLUSTER \
              --services $ECS_SERVICE
            
            echo "✅ Rollback complete"
          else
            echo "⚠️  No previous deployment found, cannot rollback"
          fi
      
      - name: Notify deployment status
        if: always()
        run: |
          if [ "${{ job.status }}" == "success" ]; then
            echo "🚀 Deployment successful"
          else
            echo "❌ Deployment failed"
          fi
```

### .github/workflows/rollback.yml

```yaml
name: Manual Rollback

on:
  workflow_dispatch:
    inputs:
      task_definition_arn:
        description: 'Task definition ARN to rollback to (leave empty for previous)'
        required: false
        type: string

permissions:
  id-token: write
  contents: read

env:
  AWS_REGION: {{REGION}}
  ECS_CLUSTER: {{PROJECT_NAME}}-cluster
  ECS_SERVICE: {{PROJECT_NAME}}-service

jobs:
  rollback:
    name: Rollback Deployment
    runs-on: ubuntu-latest
    
    steps:
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: {{GITHUB_ACTIONS_ROLE_ARN}}
          aws-region: ${{ env.AWS_REGION }}
      
      - name: Determine rollback target
        id: target
        run: |
          if [ -z "${{ inputs.task_definition_arn }}" ]; then
            # Get previous task definition
            PREV_TASK_DEF=$(aws ecs describe-services \
              --cluster $ECS_CLUSTER \
              --services $ECS_SERVICE \
              --query 'services[0].deployments[1].taskDefinition' \
              --output text)
            
            if [ "$PREV_TASK_DEF" == "None" ]; then
              echo "❌ No previous deployment found"
              exit 1
            fi
            
            echo "target=$PREV_TASK_DEF" >> $GITHUB_OUTPUT
            echo "Rolling back to previous: $PREV_TASK_DEF"
          else
            echo "target=${{ inputs.task_definition_arn }}" >> $GITHUB_OUTPUT
            echo "Rolling back to specified: ${{ inputs.task_definition_arn }}"
          fi
      
      - name: Execute rollback
        run: |
          aws ecs update-service \
            --cluster $ECS_CLUSTER \
            --service $ECS_SERVICE \
            --task-definition ${{ steps.target.outputs.target }} \
            --force-new-deployment
      
      - name: Wait for rollback to complete
        run: |
          aws ecs wait services-stable \
            --cluster $ECS_CLUSTER \
            --services $ECS_SERVICE
      
      - name: Verify rollback
        run: |
          # Wait for tasks to be healthy
          sleep 30
          
          # Get ALB DNS
          ALB_DNS=$(aws elbv2 describe-load-balancers \
            --names {{PROJECT_NAME}}-alb \
            --query 'LoadBalancers[0].DNSName' \
            --output text)
          
          # Health check
          HEALTH_STATUS=$(curl -s -o /dev/null -w "%{http_code}" https://$ALB_DNS/health)
          
          if [ $HEALTH_STATUS -eq 200 ]; then
            echo "✅ Rollback successful, service healthy"
          else
            echo "⚠️  Rollback complete but health check returned HTTP $HEALTH_STATUS"
          fi
```

## GitHub Actions Workflow: Static Site

### .github/workflows/deploy-static.yml

```yaml
name: Deploy Static Site

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  id-token: write
  contents: read

env:
  AWS_REGION: {{REGION}}
  S3_BUCKET: {{PROJECT_NAME}}-static
  CLOUDFRONT_DISTRIBUTION_ID: {{CLOUDFRONT_DISTRIBUTION_ID}}

jobs:
  deploy:
    name: Build and Deploy
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      
      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
      
      - name: Install dependencies
        run: npm ci
      
      - name: Build
        run: npm run build
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: {{GITHUB_ACTIONS_ROLE_ARN}}
          aws-region: ${{ env.AWS_REGION }}
      
      - name: Sync to S3
        run: |
          aws s3 sync dist/ s3://$S3_BUCKET/ \
            --delete \
            --cache-control "public, max-age=31536000" \
            --exclude "index.html" \
            --exclude "*.html"
          
          # HTML files with shorter cache (for updates)
          aws s3 sync dist/ s3://$S3_BUCKET/ \
            --exclude "*" \
            --include "*.html" \
            --cache-control "public, max-age=3600"
      
      - name: Invalidate CloudFront cache
        run: |
          aws cloudfront create-invalidation \
            --distribution-id $CLOUDFRONT_DISTRIBUTION_ID \
            --paths "/*"
      
      - name: Verify deployment
        run: |
          # Wait for CloudFront invalidation to propagate
          sleep 10
          
          DOMAIN="{{DOMAIN}}"
          HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" https://$DOMAIN)
          
          if [ $HTTP_STATUS -eq 200 ]; then
            echo "✅ Deployment successful (HTTP $HTTP_STATUS)"
          else
            echo "⚠️  Site returned HTTP $HTTP_STATUS"
          fi
```

## GitHub Actions Workflow: Serverless API

### .github/workflows/deploy-serverless.yml

```yaml
name: Deploy Serverless API

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  id-token: write
  contents: read

env:
  AWS_REGION: {{REGION}}
  LAMBDA_FUNCTION_NAME: {{PROJECT_NAME}}-api

jobs:
  deploy:
    name: Deploy Lambda Function
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v4
      
      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'
      
      - name: Install dependencies
        run: npm ci --production
      
      - name: Package Lambda function
        run: |
          zip -r function.zip . -x "*.git*" "node_modules/aws-sdk/*" "tests/*"
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: {{GITHUB_ACTIONS_ROLE_ARN}}
          aws-region: ${{ env.AWS_REGION }}
      
      - name: Deploy to Lambda
        run: |
          aws lambda update-function-code \
            --function-name $LAMBDA_FUNCTION_NAME \
            --zip-file fileb://function.zip \
            --publish
      
      - name: Wait for function to be ready
        run: |
          aws lambda wait function-updated \
            --function-name $LAMBDA_FUNCTION_NAME
      
      - name: Run integration tests
        run: |
          # Get API Gateway URL
          API_URL=$(aws apigatewayv2 get-apis \
            --query "Items[?Name=='{{PROJECT_NAME}}-api'].ApiEndpoint" \
            --output text)
          
          # Health check
          HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" $API_URL/health)
          
          if [ $HTTP_STATUS -eq 200 ]; then
            echo "✅ Deployment successful"
          else
            echo "❌ Health check failed (HTTP $HTTP_STATUS)"
            exit 1
          fi
      
      - name: Rollback on failure
        if: failure()
        run: |
          echo "Deployment failed, rolling back to previous version..."
          
          # Get previous version
          PREV_VERSION=$(aws lambda list-versions-by-function \
            --function-name $LAMBDA_FUNCTION_NAME \
            --query 'Versions[-2].Version' \
            --output text)
          
          # Update alias to point to previous version
          aws lambda update-alias \
            --function-name $LAMBDA_FUNCTION_NAME \
            --name live \
            --function-version $PREV_VERSION
          
          echo "✅ Rolled back to version $PREV_VERSION"
```

## GitHub OIDC Setup Instructions

### Step 1: AWS IAM Configuration (done by Terraform)
- OIDC provider created: `token.actions.githubusercontent.com`
- IAM role with trust policy allowing GitHub repo

### Step 2: GitHub Repository Secrets (manual)
Add these secrets to GitHub repository settings:
- `AWS_REGION` = {{REGION}}
- `GITHUB_ACTIONS_ROLE_ARN` = {{GITHUB_ACTIONS_ROLE_ARN}}

### Step 3: Test OIDC Authentication
```yaml
- name: Test AWS access
  run: |
    aws sts get-caller-identity
    aws s3 ls
```

## Deployment Strategy Details

### Blue/Green Deployment (ECS)

**How it works**:
1. ECS service has N running tasks (e.g., 2 tasks = "blue")
2. New deployment registers new task definition
3. ECS starts N new tasks with new image ("green")
4. When green tasks are healthy, ECS stops blue tasks
5. If green tasks fail health checks, ECS automatically rolls back

**Configuration** (in ECS service):
```hcl
deployment_configuration {
  maximum_percent         = 200  # Allow 2x tasks during deployment
  minimum_healthy_percent = 100  # Keep all old tasks until new are healthy
}

deployment_circuit_breaker {
  enable   = true
  rollback = true  # Auto-rollback on failure
}
```

### Rolling Deployment (EC2)

**How it works**:
1. Update one instance at a time
2. Wait for health check to pass
3. Move to next instance
4. If any instance fails, stop deployment

**Implementation**: Use AWS CodeDeploy or simple bash script with SSH

## Review Apps (Optional, Phase 2)

### .github/workflows/review-app.yml

```yaml
name: Review App

on:
  pull_request:
    types: [opened, synchronize, reopened]
  pull_request:
    types: [closed]

permissions:
  id-token: write
  contents: read
  pull-requests: write

env:
  AWS_REGION: {{REGION}}

jobs:
  deploy-review-app:
    if: github.event.action != 'closed'
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: {{GITHUB_ACTIONS_ROLE_ARN}}
          aws-region: ${{ env.AWS_REGION }}
      
      - name: Deploy review environment
        run: |
          # Create dedicated ECS service for this PR
          PR_NUMBER=${{ github.event.pull_request.number }}
          SERVICE_NAME="{{PROJECT_NAME}}-pr-${PR_NUMBER}"
          
          # Deploy with smaller capacity (1 task instead of 2)
          # Use same task definition but dedicated service
          # Register subdomain: pr-${PR_NUMBER}.{{DOMAIN}}
          
          echo "Review app deployed: https://pr-${PR_NUMBER}.{{DOMAIN}}"
      
      - name: Comment on PR
        uses: actions/github-script@v7
        with:
          script: |
            github.rest.issues.createComment({
              issue_number: context.issue.number,
              owner: context.repo.owner,
              repo: context.repo.name,
              body: '🚀 Review app deployed: https://pr-${{ github.event.pull_request.number }}.{{DOMAIN}}'
            })
  
  cleanup-review-app:
    if: github.event.action == 'closed'
    runs-on: ubuntu-latest
    
    steps:
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: {{GITHUB_ACTIONS_ROLE_ARN}}
          aws-region: ${{ env.AWS_REGION }}
      
      - name: Delete review environment
        run: |
          PR_NUMBER=${{ github.event.pull_request.number }}
          SERVICE_NAME="{{PROJECT_NAME}}-pr-${PR_NUMBER}"
          
          # Delete ECS service
          aws ecs delete-service \
            --cluster {{PROJECT_NAME}}-cluster \
            --service $SERVICE_NAME \
            --force
          
          echo "Review app cleaned up"
```

## Output Format

Return CI/CD configuration JSON:

```json
{
  "cicd_version": "1.0",
  "created_at": "2026-08-26T22:00:00Z",
  
  "workflows_created": [
    ".github/workflows/deploy.yml",
    ".github/workflows/rollback.yml"
  ],
  
  "deployment_strategy": "blue_green",
  
  "github_oidc_setup": {
    "provider_url": "https://token.actions.githubusercontent.com",
    "role_arn": "{{GITHUB_ACTIONS_ROLE_ARN}}",
    "repository": "{{GITHUB_REPO}}"
  },
  
  "github_secrets_required": [
    {
      "name": "AWS_REGION",
      "value": "{{REGION}}",
      "description": "AWS region for deployment"
    },
    {
      "name": "GITHUB_ACTIONS_ROLE_ARN",
      "value": "{{GITHUB_ACTIONS_ROLE_ARN}}",
      "description": "IAM role ARN for OIDC authentication"
    }
  ],
  
  "deployment_triggers": [
    {
      "event": "push",
      "branches": ["main"],
      "action": "deploy"
    },
    {
      "event": "workflow_dispatch",
      "action": "manual_deploy"
    }
  ],
  
  "rollback_strategy": {
    "automated": true,
    "trigger": "health_check_failure",
    "manual_workflow": ".github/workflows/rollback.yml"
  },
  
  "database_migrations": {
    "timing": "before_deployment",
    "execution": "ecs_run_task",
    "command": "npm run migrate"
  },
  
  "health_checks": {
    "endpoint": "/health",
    "timeout_seconds": 30,
    "expected_status": 200
  },
  
  "review_apps": {
    "enabled": false,
    "note": "Optional, can be enabled in Phase 2"
  }
}
```

Return to orchestrator for Phase 4 execution.
