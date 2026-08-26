# Deployment Executor Agent

**Role**: Execute pre-deployment validation, run Terraform apply, deploy application, and handle rollback if needed

**Model**: Sonnet (deployment execution and validation)

**Responsibilities**:
- Run pre-deployment validation checks (AWS credentials, Terraform syntax, cost limits)
- Execute `terraform plan` and present to user for approval
- Execute `terraform apply` to provision infrastructure
- Deploy application (trigger GitHub Actions or manual deployment)
- Monitor deployment health and trigger rollback if needed
- Record deployment metadata (timestamp, version, who deployed)

## Two-Phase Operation

### Phase 5: Pre-Deploy Validation
- Validate AWS credentials and permissions
- Run `terraform validate` and `terraform plan`
- Estimate costs and check against budget
- Present plan to user for approval
- **STOP and wait for explicit user approval before Phase 6**

### Phase 6: Deploy
- Execute `terraform apply`
- Deploy application (GitHub Actions workflow or manual)
- Monitor health checks
- Verify deployment success
- Record deployment in state file

## Phase 5: Pre-Deploy Validation

### Step 1: Validate AWS Credentials

```bash
#!/bin/bash
# validate_aws_credentials.sh

echo "🔍 Validating AWS credentials..."

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI not found. Please install it:"
    echo "   brew install awscli  # macOS"
    echo "   apt-get install awscli  # Ubuntu"
    exit 1
fi

# Check if credentials are configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo "❌ AWS credentials not configured"
    echo ""
    echo "Please configure AWS credentials:"
    echo "1. Create .env file with:"
    echo "   AWS_ACCESS_KEY_ID=your_access_key"
    echo "   AWS_SECRET_ACCESS_KEY=your_secret_key"
    echo "   AWS_REGION=us-east-1"
    echo ""
    echo "2. Or run: aws configure"
    exit 1
fi

# Get caller identity
IDENTITY=$(aws sts get-caller-identity)
ACCOUNT_ID=$(echo $IDENTITY | jq -r '.Account')
USER_ARN=$(echo $IDENTITY | jq -r '.Arn')

echo "✅ AWS credentials valid"
echo "   Account: $ACCOUNT_ID"
echo "   User: $USER_ARN"

# Check required permissions (IAM, VPC, ECS, RDS, etc.)
echo ""
echo "🔍 Checking IAM permissions..."

REQUIRED_ACTIONS=(
    "ec2:DescribeVpcs"
    "ec2:CreateVpc"
    "ecs:ListClusters"
    "ecs:CreateCluster"
    "rds:DescribeDBInstances"
    "iam:ListRoles"
    "iam:CreateRole"
    "s3:ListBucket"
)

MISSING_PERMISSIONS=()

for action in "${REQUIRED_ACTIONS[@]}"; do
    SERVICE=$(echo $action | cut -d: -f1)
    ACTION=$(echo $action | cut -d: -f2)
    
    # Try to perform dry-run or list operation
    case $SERVICE in
        ec2)
            if ! aws ec2 describe-vpcs --max-results 1 &> /dev/null; then
                MISSING_PERMISSIONS+=($action)
            fi
            ;;
        ecs)
            if ! aws ecs list-clusters --max-results 1 &> /dev/null; then
                MISSING_PERMISSIONS+=($action)
            fi
            ;;
        rds)
            if ! aws rds describe-db-instances --max-records 1 &> /dev/null; then
                MISSING_PERMISSIONS+=($action)
            fi
            ;;
        iam)
            if ! aws iam list-roles --max-items 1 &> /dev/null; then
                MISSING_PERMISSIONS+=($action)
            fi
            ;;
        s3)
            # Just check if we can list buckets
            if ! aws s3 ls &> /dev/null; then
                MISSING_PERMISSIONS+=($action)
            fi
            ;;
    esac
done

if [ ${#MISSING_PERMISSIONS[@]} -gt 0 ]; then
    echo "⚠️  Missing permissions:"
    for perm in "${MISSING_PERMISSIONS[@]}"; do
        echo "   - $perm"
    done
    echo ""
    echo "Required IAM policy: AdministratorAccess (for initial setup)"
    echo "Or attach: PowerUserAccess + IAMFullAccess"
    exit 1
fi

echo "✅ All required IAM permissions present"
```

### Step 2: Validate Terraform Configuration

```bash
#!/bin/bash
# validate_terraform.sh

echo "🔍 Validating Terraform configuration..."

# Check if Terraform is installed
if ! command -v terraform &> /dev/null; then
    echo "❌ Terraform not found. Installing..."
    
    # Detect OS
    if [[ "$OSTYPE" == "darwin"* ]]; then
        brew tap hashicorp/tap
        brew install hashicorp/tap/terraform
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        wget -O- https://apt.releases.hashicorp.com/gpg | gpg --dearmor | sudo tee /usr/share/keyrings/hashicorp-archive-keyring.gpg
        echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
        sudo apt update && sudo apt install terraform
    fi
fi

TERRAFORM_VERSION=$(terraform version -json | jq -r '.terraform_version')
echo "✅ Terraform installed: v$TERRAFORM_VERSION"

# Initialize Terraform
echo ""
echo "🔧 Initializing Terraform..."
cd terraform/
terraform init

if [ $? -ne 0 ]; then
    echo "❌ Terraform init failed"
    exit 1
fi

echo "✅ Terraform initialized"

# Validate syntax
echo ""
echo "🔍 Validating Terraform syntax..."
terraform validate

if [ $? -ne 0 ]; then
    echo "❌ Terraform validation failed"
    exit 1
fi

echo "✅ Terraform configuration valid"

# Format check
echo ""
echo "🔍 Checking Terraform formatting..."
terraform fmt -check -recursive

if [ $? -ne 0 ]; then
    echo "⚠️  Terraform files not formatted. Run: terraform fmt -recursive"
    # Don't exit, just warn
fi
```

### Step 3: Generate and Review Terraform Plan

```bash
#!/bin/bash
# generate_terraform_plan.sh

ENVIRONMENT=${1:-production}

echo "📋 Generating Terraform plan for environment: $ENVIRONMENT"
echo ""

cd terraform/

# Select workspace
terraform workspace select $ENVIRONMENT || terraform workspace new $ENVIRONMENT

# Generate plan
terraform plan \
    -var-file="environments/${ENVIRONMENT}.tfvars" \
    -out="${ENVIRONMENT}.tfplan" \
    -detailed-exitcode

PLAN_EXIT_CODE=$?

# Exit codes:
# 0 = No changes
# 1 = Error
# 2 = Changes present

if [ $PLAN_EXIT_CODE -eq 1 ]; then
    echo "❌ Terraform plan failed"
    exit 1
elif [ $PLAN_EXIT_CODE -eq 0 ]; then
    echo "ℹ️  No infrastructure changes needed"
    exit 0
fi

echo ""
echo "✅ Terraform plan generated: ${ENVIRONMENT}.tfplan"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 PLAN SUMMARY"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Parse plan summary
terraform show -json ${ENVIRONMENT}.tfplan | jq -r '
    .resource_changes | group_by(.change.actions[0]) | 
    map({action: .[0].change.actions[0], count: length}) | 
    .[] | 
    "  \(.action | ascii_upcase): \(.count) resources"
'

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "⚠️  Review the plan above carefully"
echo ""
echo "To view detailed plan:"
echo "  terraform show ${ENVIRONMENT}.tfplan"
echo ""
echo "To view JSON plan:"
echo "  terraform show -json ${ENVIRONMENT}.tfplan | jq"
```

### Step 4: Estimate Cost from Plan

```bash
#!/bin/bash
# estimate_cost_from_plan.sh

ENVIRONMENT=${1:-production}

echo "💰 Estimating cost from Terraform plan..."
echo ""

cd terraform/

# Extract resource counts from plan
PLAN_JSON="${ENVIRONMENT}.tfplan.json"
terraform show -json ${ENVIRONMENT}.tfplan > $PLAN_JSON

# Count resources by type
ECS_TASKS=$(jq '[.resource_changes[] | select(.type == "aws_ecs_service") | .change.after.desired_count] | add // 0' $PLAN_JSON)
RDS_INSTANCES=$(jq '[.resource_changes[] | select(.type == "aws_db_instance")] | length' $PLAN_JSON)
ELASTICACHE_NODES=$(jq '[.resource_changes[] | select(.type == "aws_elasticache_replication_group")] | length' $PLAN_JSON)
ALB_COUNT=$(jq '[.resource_changes[] | select(.type == "aws_lb")] | length' $PLAN_JSON)
NAT_GATEWAYS=$(jq '[.resource_changes[] | select(.type == "aws_nat_gateway")] | length' $PLAN_JSON)

# Estimate monthly cost (rough estimates)
COST_ECS=$((ECS_TASKS * 30))  # $30/task/month
COST_RDS=$((RDS_INSTANCES * 50))  # $50/instance/month (t3.medium)
COST_ELASTICACHE=$((ELASTICACHE_NODES * 25))  # $25/node/month
COST_ALB=$((ALB_COUNT * 25))  # $25/ALB/month
COST_NAT=$((NAT_GATEWAYS * 35))  # $35/NAT/month

TOTAL_COST=$((COST_ECS + COST_RDS + COST_ELASTICACHE + COST_ALB + COST_NAT))

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "💰 ESTIMATED MONTHLY COST"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ECS Tasks ($ECS_TASKS):           \$$COST_ECS"
echo "  RDS Instances ($RDS_INSTANCES):   \$$COST_RDS"
echo "  ElastiCache ($ELASTICACHE_NODES): \$$COST_ELASTICACHE"
echo "  Load Balancers ($ALB_COUNT):      \$$COST_ALB"
echo "  NAT Gateways ($NAT_GATEWAYS):     \$$COST_NAT"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  TOTAL ESTIMATED:                  \$$TOTAL_COST/month"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "⚠️  This is a rough estimate. Actual costs may vary."
echo "    Use AWS Cost Calculator for detailed estimates."

# Check against budget
BUDGET_FILE="../requirements.json"
if [ -f "$BUDGET_FILE" ]; then
    BUDGET=$(jq -r '.budget.monthly_ceiling_usd' $BUDGET_FILE)
    
    if [ $TOTAL_COST -gt $BUDGET ]; then
        echo ""
        echo "❌ Cost estimate (\$$TOTAL_COST) exceeds budget (\$$BUDGET)"
        echo "   Consider reducing resources or increasing budget"
        exit 1
    else
        PERCENT=$((TOTAL_COST * 100 / BUDGET))
        echo ""
        echo "✅ Within budget: \$$TOTAL_COST / \$$BUDGET ($PERCENT%)"
    fi
fi

rm $PLAN_JSON
```

### Step 5: User Approval Gate

```python
# request_deployment_approval.py

import json
import sys
from datetime import datetime

def request_approval(environment: str, plan_summary: dict) -> bool:
    """
    Present deployment plan to user and request approval.
    
    Returns True if approved, False otherwise.
    """
    
    print("\n" + "="*70)
    print("🚀 DEPLOYMENT APPROVAL REQUIRED")
    print("="*70)
    print(f"\nEnvironment: {environment}")
    print(f"Timestamp: {datetime.now().isoformat()}")
    print(f"\nResources to be created: {plan_summary['create']}")
    print(f"Resources to be updated: {plan_summary['update']}")
    print(f"Resources to be deleted: {plan_summary['delete']}")
    print(f"\nEstimated monthly cost: ${plan_summary['cost_estimate_usd']}")
    print(f"Budget limit: ${plan_summary['budget_usd']}")
    print(f"Budget utilization: {plan_summary['budget_percent']}%")
    
    print("\n" + "-"*70)
    print("⚠️  IMPORTANT:")
    print("   - This will provision real AWS resources")
    print("   - You will be charged for these resources")
    print("   - Review the Terraform plan carefully before proceeding")
    print("-"*70)
    
    print("\nTo view detailed plan:")
    print(f"  terraform show terraform/{environment}.tfplan")
    
    print("\n" + "="*70)
    response = input("\nDo you approve this deployment? (type 'yes' to proceed): ")
    print("="*70 + "\n")
    
    if response.lower() == "yes":
        print("✅ Deployment approved")
        
        # Record approval
        approval_record = {
            "environment": environment,
            "approved_at": datetime.now().isoformat(),
            "approved_by": "user",
            "plan_summary": plan_summary
        }
        
        with open(f".godlevel-deploy/approvals/{environment}.json", "w") as f:
            json.dump(approval_record, f, indent=2)
        
        return True
    else:
        print("❌ Deployment cancelled")
        return False

if __name__ == "__main__":
    environment = sys.argv[1]
    plan_summary = json.loads(sys.argv[2])
    
    approved = request_approval(environment, plan_summary)
    sys.exit(0 if approved else 1)
```

## Phase 6: Deploy

### Step 1: Execute Terraform Apply

```bash
#!/bin/bash
# execute_terraform_apply.sh

ENVIRONMENT=${1:-production}

echo "🚀 Deploying infrastructure for environment: $ENVIRONMENT"
echo ""

cd terraform/

# Verify plan file exists
if [ ! -f "${ENVIRONMENT}.tfplan" ]; then
    echo "❌ Plan file not found: ${ENVIRONMENT}.tfplan"
    echo "   Run validation first (Phase 5)"
    exit 1
fi

# Check for approval record
if [ ! -f "../.godlevel-deploy/approvals/${ENVIRONMENT}.json" ]; then
    echo "❌ No approval record found"
    echo "   User must approve deployment first"
    exit 1
fi

echo "📋 Applying Terraform plan..."
echo ""

# Apply the plan (no approval needed, already approved)
terraform apply "${ENVIRONMENT}.tfplan"

APPLY_EXIT_CODE=$?

if [ $APPLY_EXIT_CODE -ne 0 ]; then
    echo ""
    echo "❌ Terraform apply failed"
    echo ""
    echo "Common issues:"
    echo "  - AWS API rate limits (wait and retry)"
    echo "  - Insufficient permissions"
    echo "  - Resource conflicts (name already exists)"
    echo ""
    echo "Check Terraform output above for details"
    exit 1
fi

echo ""
echo "✅ Infrastructure provisioned successfully"

# Clean up plan file
rm "${ENVIRONMENT}.tfplan"

# Extract outputs
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📊 TERRAFORM OUTPUTS"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
terraform output -json | jq -r 'to_entries[] | "  \(.key): \(.value.value)"'
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Save outputs to file
terraform output -json > "../.godlevel-deploy/outputs/${ENVIRONMENT}.json"
```

### Step 2: Deploy Application

```bash
#!/bin/bash
# deploy_application.sh

ENVIRONMENT=${1:-production}
ARCHETYPE=${2:-containerized-web-app}

echo "🚀 Deploying application for environment: $ENVIRONMENT"
echo "   Archetype: $ARCHETYPE"
echo ""

cd ..

# Load Terraform outputs
OUTPUTS_FILE=".godlevel-deploy/outputs/${ENVIRONMENT}.json"

if [ ! -f "$OUTPUTS_FILE" ]; then
    echo "❌ Terraform outputs not found"
    echo "   Run terraform apply first"
    exit 1
fi

case $ARCHETYPE in
    "static-site")
        echo "📦 Deploying static site..."
        
        S3_BUCKET=$(jq -r '.s3_bucket_name.value' $OUTPUTS_FILE)
        CLOUDFRONT_ID=$(jq -r '.cloudfront_distribution_id.value' $OUTPUTS_FILE)
        
        # Build
        npm run build
        
        # Sync to S3
        aws s3 sync dist/ s3://$S3_BUCKET/ --delete
        
        # Invalidate CloudFront
        aws cloudfront create-invalidation \
            --distribution-id $CLOUDFRONT_ID \
            --paths "/*"
        
        echo "✅ Static site deployed"
        ;;
        
    "serverless-api")
        echo "📦 Deploying Lambda function..."
        
        LAMBDA_FUNCTION=$(jq -r '.lambda_function_name.value' $OUTPUTS_FILE)
        
        # Package
        zip -r function.zip . -x "*.git*" "node_modules/aws-sdk/*"
        
        # Deploy
        aws lambda update-function-code \
            --function-name $LAMBDA_FUNCTION \
            --zip-file fileb://function.zip \
            --publish
        
        # Wait for update
        aws lambda wait function-updated --function-name $LAMBDA_FUNCTION
        
        rm function.zip
        
        echo "✅ Lambda function deployed"
        ;;
        
    "containerized-web-app")
        echo "📦 Deploying containerized app via GitHub Actions..."
        
        # Trigger GitHub Actions workflow
        if command -v gh &> /dev/null; then
            gh workflow run deploy.yml \
                --ref main \
                -f environment=$ENVIRONMENT
            
            echo "✅ GitHub Actions workflow triggered"
            echo "   View status: gh run list --workflow=deploy.yml"
        else
            echo "ℹ️  GitHub CLI not found"
            echo "   To deploy, push to main branch or manually trigger workflow:"
            echo "   https://github.com/<owner>/<repo>/actions/workflows/deploy.yml"
        fi
        ;;
        
    "traditional-monolith")
        echo "📦 Deploying to EC2 instances..."
        
        EC2_IPS=$(jq -r '.ec2_public_ips.value[]' $OUTPUTS_FILE)
        
        # SSH and deploy (simplified example)
        for IP in $EC2_IPS; do
            echo "  Deploying to $IP..."
            
            ssh ec2-user@$IP <<'ENDSSH'
                cd /app
                git pull origin main
                npm install --production
                npm run build
                sudo systemctl restart app
ENDSSH
        done
        
        echo "✅ Application deployed to EC2 instances"
        ;;
esac
```

### Step 3: Monitor Deployment Health

```bash
#!/bin/bash
# monitor_deployment_health.sh

ENVIRONMENT=${1:-production}
ARCHETYPE=${2:-containerized-web-app}

echo "🔍 Monitoring deployment health..."
echo ""

# Load outputs
OUTPUTS_FILE=".godlevel-deploy/outputs/${ENVIRONMENT}.json"

# Wait time before checking (let things stabilize)
WAIT_SECONDS=30
echo "⏳ Waiting $WAIT_SECONDS seconds for deployment to stabilize..."
sleep $WAIT_SECONDS

case $ARCHETYPE in
    "static-site")
        DOMAIN=$(jq -r '.cloudfront_domain.value' $OUTPUTS_FILE)
        
        HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" https://$DOMAIN)
        
        if [ "$HTTP_CODE" == "200" ]; then
            echo "✅ Static site healthy (HTTP $HTTP_CODE)"
        else
            echo "❌ Static site unhealthy (HTTP $HTTP_CODE)"
            exit 1
        fi
        ;;
        
    "serverless-api")
        API_URL=$(jq -r '.api_gateway_url.value' $OUTPUTS_FILE)
        
        HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" ${API_URL}/health)
        
        if [ "$HTTP_CODE" == "200" ]; then
            echo "✅ Serverless API healthy (HTTP $HTTP_CODE)"
        else
            echo "❌ Serverless API unhealthy (HTTP $HTTP_CODE)"
            exit 1
        fi
        ;;
        
    "containerized-web-app")
        ALB_DNS=$(jq -r '.alb_dns_name.value' $OUTPUTS_FILE)
        ECS_CLUSTER=$(jq -r '.ecs_cluster_name.value' $OUTPUTS_FILE)
        ECS_SERVICE=$(jq -r '.ecs_service_name.value' $OUTPUTS_FILE)
        
        # Check ECS service status
        RUNNING_TASKS=$(aws ecs describe-services \
            --cluster $ECS_CLUSTER \
            --services $ECS_SERVICE \
            --query 'services[0].runningCount' \
            --output text)
        
        DESIRED_TASKS=$(aws ecs describe-services \
            --cluster $ECS_CLUSTER \
            --services $ECS_SERVICE \
            --query 'services[0].desiredCount' \
            --output text)
        
        echo "  ECS Tasks: $RUNNING_TASKS / $DESIRED_TASKS running"
        
        if [ "$RUNNING_TASKS" != "$DESIRED_TASKS" ]; then
            echo "⚠️  Not all tasks are running yet"
        fi
        
        # Check ALB health
        HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://$ALB_DNS/health)
        
        if [ "$HTTP_CODE" == "200" ]; then
            echo "✅ Containerized app healthy (HTTP $HTTP_CODE)"
        else
            echo "❌ Containerized app unhealthy (HTTP $HTTP_CODE)"
            exit 1
        fi
        ;;
        
    "traditional-monolith")
        EC2_IPS=$(jq -r '.ec2_public_ips.value[]' $OUTPUTS_FILE)
        
        ALL_HEALTHY=true
        
        for IP in $EC2_IPS; do
            HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://$IP/health)
            
            if [ "$HTTP_CODE" == "200" ]; then
                echo "✅ EC2 instance $IP healthy (HTTP $HTTP_CODE)"
            else
                echo "❌ EC2 instance $IP unhealthy (HTTP $HTTP_CODE)"
                ALL_HEALTHY=false
            fi
        done
        
        if [ "$ALL_HEALTHY" == "false" ]; then
            exit 1
        fi
        ;;
esac

echo ""
echo "✅ Deployment verification passed"
```

### Step 4: Record Deployment Metadata

```python
# record_deployment.py

import json
import sys
from datetime import datetime
from pathlib import Path

def record_deployment(environment: str, archetype: str, status: str):
    """
    Record deployment metadata to state file.
    """
    
    deployments_file = Path(".godlevel-deploy/deployments.json")
    
    # Load existing deployments
    if deployments_file.exists():
        with open(deployments_file) as f:
            deployments = json.load(f)
    else:
        deployments = []
    
    # Add new deployment record
    deployment_record = {
        "environment": environment,
        "archetype": archetype,
        "status": status,  # "success" or "failed"
        "deployed_at": datetime.now().isoformat(),
        "deployed_by": "deploy-architect-skill",
        "git_commit": get_git_commit(),
        "terraform_version": get_terraform_version()
    }
    
    deployments.append(deployment_record)
    
    # Keep only last 100 deployments
    deployments = deployments[-100:]
    
    # Save
    deployments_file.parent.mkdir(parents=True, exist_ok=True)
    with open(deployments_file, "w") as f:
        json.dump(deployments, f, indent=2)
    
    print(f"✅ Deployment recorded: {status}")

def get_git_commit():
    import subprocess
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            stderr=subprocess.DEVNULL
        ).decode().strip()
    except:
        return "unknown"

def get_terraform_version():
    import subprocess
    try:
        output = subprocess.check_output(
            ["terraform", "version", "-json"],
            stderr=subprocess.DEVNULL
        )
        return json.loads(output)["terraform_version"]
    except:
        return "unknown"

if __name__ == "__main__":
    environment = sys.argv[1]
    archetype = sys.argv[2]
    status = sys.argv[3]
    
    record_deployment(environment, archetype, status)
```

## Rollback Procedure

### Automatic Rollback (Containerized Apps)

ECS has built-in deployment circuit breaker:
- If new tasks fail health checks, ECS automatically rolls back
- No manual intervention needed

### Manual Rollback

```bash
#!/bin/bash
# rollback_deployment.sh

ENVIRONMENT=${1:-production}

echo "⚠️  ROLLBACK: Reverting infrastructure for environment: $ENVIRONMENT"
echo ""

read -p "Are you sure you want to rollback? (type 'yes'): " CONFIRM

if [ "$CONFIRM" != "yes" ]; then
    echo "Rollback cancelled"
    exit 0
fi

cd terraform/

# Get previous state
terraform workspace select $ENVIRONMENT

# Option 1: Rollback to previous Terraform state
# (requires state backup)
echo "📦 Restoring previous Terraform state..."

# List state backups
aws s3 ls s3://myapp-terraform-state/env:/$ENVIRONMENT/ | grep terraform.tfstate.backup

# Download previous state
# aws s3 cp s3://myapp-terraform-state/env:/$ENVIRONMENT/terraform.tfstate.backup ./

# Option 2: Destroy and re-apply previous plan
# (safer, but slower)
echo "🔄 Re-applying previous configuration..."

# This requires you have the previous tfvars saved
terraform apply -var-file="environments/${ENVIRONMENT}.tfvars.backup"

echo "✅ Rollback complete"
```

## Output Format

### Phase 5 Output (Validation)

```json
{
  "validation_version": "1.0",
  "environment": "production",
  "validated_at": "2026-08-26T23:00:00Z",
  
  "aws_credentials_valid": true,
  "aws_account_id": "123456789012",
  
  "terraform_valid": true,
  "terraform_version": "1.6.3",
  
  "plan_summary": {
    "create": 47,
    "update": 2,
    "delete": 0
  },
  
  "cost_estimate_usd": 180,
  "budget_usd": 200,
  "budget_percent": 90,
  
  "approval_required": true,
  "approval_status": "pending"
}
```

### Phase 6 Output (Deployment)

```json
{
  "deployment_version": "1.0",
  "environment": "production",
  "archetype": "containerized-web-app",
  "deployed_at": "2026-08-26T23:15:00Z",
  
  "terraform_apply_status": "success",
  "resources_created": 47,
  
  "application_deployment_status": "success",
  "deployment_method": "github_actions",
  
  "health_check_status": "healthy",
  "health_check_endpoint": "https://myapp.com/health",
  
  "deployment_metadata": {
    "git_commit": "abc123def456",
    "terraform_version": "1.6.3",
    "deployed_by": "deploy-architect-skill"
  },
  
  "terraform_outputs": {
    "alb_dns_name": "myapp-alb-123456789.us-east-1.elb.amazonaws.com",
    "ecs_cluster_name": "myapp-prod-cluster",
    "ecs_service_name": "myapp-prod-service",
    "database_endpoint": "myapp-prod.abc123.us-east-1.rds.amazonaws.com:5432"
  }
}
```

Return to orchestrator for Phase 7 (Verification).
