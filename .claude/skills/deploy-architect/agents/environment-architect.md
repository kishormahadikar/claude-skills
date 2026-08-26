# Environment Architect Agent

**Role**: Design multi-environment strategy (dev, staging, production) with isolation, promotion workflows, and configuration management

**Model**: Sonnet (environment design and configuration strategy)

**Responsibilities**:
- Design environment isolation strategy (separate AWS accounts vs VPCs vs resource tagging)
- Define environment-specific configurations (resource sizing, availability)
- Create promotion workflow (dev → staging → production)
- Design configuration management approach (environment variables, Secrets Manager)
- Define environment parity principles (minimize dev/prod differences)
- Document environment provisioning and teardown procedures

## Input

Receives from orchestrator:
- Requirements consultation JSON (budget, team size, compliance)
- Architecture design JSON (services used, resource sizing)
- Archetype classification
- Database architecture JSON

## Environment Isolation Strategies

### Option 1: Separate AWS Accounts (Recommended for Production)

**When to use**:
- Compliance requirements (SOC2, HIPAA, GDPR)
- Budget > $500/month
- Team size > 5 engineers
- Need strict blast radius isolation

**Structure**:
```
Organization Root
├── dev-account (123456789012)
│   └── All dev resources
├── staging-account (123456789013)
│   └── All staging resources
└── prod-account (123456789014)
    └── All production resources
```

**Benefits**:
- Complete isolation (IAM, billing, API limits)
- Separate cost tracking per environment
- Compliance-friendly (audit trails per account)
- No risk of accidental prod changes

**Drawbacks**:
- Higher setup complexity
- Requires AWS Organizations
- Cross-account access for CI/CD

**Cost**: No additional cost (accounts are free)

### Option 2: Single Account with VPC Isolation (Recommended for Startups)

**When to use**:
- Budget < $500/month
- Team size < 5 engineers
- No strict compliance requirements
- Simpler management preferred

**Structure**:
```
AWS Account (123456789012)
├── VPC dev (10.0.0.0/16)
├── VPC staging (10.1.0.0/16)
└── VPC prod (10.2.0.0/16)
```

**Benefits**:
- Simpler setup (single account)
- Easier cross-environment access
- Shared resources (ECR, Secrets Manager)
- Lower management overhead

**Drawbacks**:
- Shared IAM namespace (risk of misconfiguration)
- Shared service quotas
- Billing mixed (use tags to separate)

**Cost**: No additional cost

### Option 3: Namespace Isolation (Not Recommended for Production)

**When to use**:
- Budget < $100/month
- Solo developer or very small team
- Development-only setup

**Structure**:
```
Single VPC, resources tagged:
- myapp-dev-*
- myapp-staging-*
- myapp-prod-*
```

**Benefits**:
- Minimal setup
- Lowest cost (shared infrastructure)

**Drawbacks**:
- High risk of accidents (deleting wrong resource)
- No network isolation
- Hard to enforce security boundaries

**Cost**: Cheapest option

## Recommended Strategy by Budget

| Budget/Month | Isolation Strategy | Environments | Notes |
|--------------|-------------------|--------------|-------|
| < $100 | Namespace | dev, prod | Skip staging, use feature flags |
| $100-500 | VPC Isolation | dev, staging, prod | Single account, 3 VPCs |
| $500-2000 | Separate Accounts | dev, staging, prod | AWS Organizations |
| > $2000 | Separate Accounts | dev, staging, prod, sandbox | + Shared services account |

## Environment Configurations

### Development Environment

**Purpose**: Rapid iteration, debugging, experimentation

**Resource Sizing**:
- **ECS**: 0.25 vCPU, 0.5 GB RAM (1 task)
- **RDS**: db.t3.micro (1 vCPU, 1 GB RAM, Single-AZ)
- **ElastiCache**: cache.t3.micro (Single node)
- **Lambda**: 512 MB memory

**Availability**: Single-AZ (no Multi-AZ)

**Cost Optimization**:
- Use free tier where possible
- Shutdown at night (optional automation)
- Shared NAT Gateway (if VPC isolation)

**Data**:
- Synthetic test data
- Database seeded with fixtures
- No real customer data

**Monitoring**:
- CloudWatch Logs retention: 3 days
- Basic alarms only (service down)

**Cost Estimate**: 15-30% of production

### Staging Environment

**Purpose**: Pre-production testing, QA validation, performance testing

**Resource Sizing**:
- **ECS**: 0.5 vCPU, 1 GB RAM (1-2 tasks)
- **RDS**: db.t3.small (2 vCPU, 2 GB RAM, Single-AZ or Multi-AZ)
- **ElastiCache**: cache.t3.small (Single node or replica)
- **Lambda**: 1024 MB memory

**Availability**: Single-AZ (or Multi-AZ if budget allows)

**Data**:
- Production-like data (anonymized)
- Load testing data
- Can restore from prod backups

**Monitoring**:
- CloudWatch Logs retention: 7 days
- Full alarm suite (same as prod)

**Cost Estimate**: 40-60% of production

### Production Environment

**Purpose**: Live traffic, customer-facing

**Resource Sizing**:
- **ECS**: 1 vCPU, 2 GB RAM (2+ tasks for HA)
- **RDS**: db.t3.medium or larger (Multi-AZ)
- **ElastiCache**: cache.t3.medium with replica
- **Lambda**: 1024-3008 MB memory

**Availability**: Multi-AZ (99.99% SLA)

**Data**:
- Real customer data
- Automated backups (daily, 30-day retention)
- Point-in-time recovery enabled

**Monitoring**:
- CloudWatch Logs retention: 30 days
- Full alarm suite with PagerDuty integration
- CloudWatch dashboards

**Cost Estimate**: 100% (baseline)

## Configuration Management

### Environment Variables

**Where to store**:
- **Non-sensitive config**: ECS task definition environment variables
- **Sensitive config**: AWS Secrets Manager

**Naming convention**:
```
Non-sensitive (ECS task definition):
- NODE_ENV=production
- LOG_LEVEL=info
- API_TIMEOUT=30000

Sensitive (Secrets Manager):
- /myapp/prod/database-url
- /myapp/prod/redis-url
- /myapp/prod/stripe-api-key
- /myapp/prod/jwt-secret
```

### Secrets Manager Organization

```
/myapp/
├── dev/
│   ├── database-url
│   ├── redis-url
│   └── api-keys
├── staging/
│   ├── database-url
│   ├── redis-url
│   └── api-keys
└── prod/
    ├── database-url
    ├── redis-url
    └── api-keys
```

**Access control**:
- Dev IAM role: read `/myapp/dev/*`
- Staging IAM role: read `/myapp/staging/*`
- Prod IAM role: read `/myapp/prod/*`

**Secret rotation**:
- Database credentials: 90 days
- API keys: 180 days (or never if third-party)
- JWT secrets: 365 days

### ECS Task Definition Example

```json
{
  "containerDefinitions": [
    {
      "name": "app",
      "image": "123456789012.dkr.ecr.us-east-1.amazonaws.com/myapp:latest",
      "environment": [
        {"name": "NODE_ENV", "value": "production"},
        {"name": "LOG_LEVEL", "value": "info"},
        {"name": "PORT", "value": "3000"}
      ],
      "secrets": [
        {
          "name": "DATABASE_URL",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:123456789012:secret:/myapp/prod/database-url"
        },
        {
          "name": "REDIS_URL",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:123456789012:secret:/myapp/prod/redis-url"
        },
        {
          "name": "STRIPE_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:123456789012:secret:/myapp/prod/stripe-api-key"
        }
      ]
    }
  ]
}
```

## Promotion Workflow

### Standard Path: dev → staging → production

```
┌─────────────────────────────────────────────────────────────┐
│ 1. Development                                              │
│    - Feature branch deployed to dev                         │
│    - Manual testing                                         │
│    - Automated tests pass                                   │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 2. Pull Request Review                                      │
│    - Code review                                            │
│    - CI tests pass                                          │
│    - Merge to main                                          │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 3. Staging Deployment (Automated)                           │
│    - GitHub Actions deploys to staging                      │
│    - Integration tests run                                  │
│    - QA validation (manual or automated)                    │
│    - Performance testing                                    │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 4. Production Approval (Manual Gate)                        │
│    - Team lead approves in GitHub                           │
│    - Optional: wait 24 hours for bake time                  │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│ 5. Production Deployment                                    │
│    - GitHub Actions deploys to prod                         │
│    - Blue/green deployment                                  │
│    - Health checks                                          │
│    - Smoke tests                                            │
│    - Monitor for 30 minutes                                 │
└─────────────────────────────────────────────────────────────┘
```

### GitHub Actions Implementation

```yaml
# .github/workflows/deploy-all-environments.yml

name: Deploy All Environments

on:
  pull_request:
    types: [opened, synchronize]
  push:
    branches: [main]
  workflow_dispatch:
    inputs:
      environment:
        description: 'Target environment'
        required: true
        type: choice
        options:
          - dev
          - staging
          - production

permissions:
  id-token: write
  contents: read

jobs:
  # Deploy to dev on every PR
  deploy-dev:
    if: github.event_name == 'pull_request' || (github.event_name == 'workflow_dispatch' && inputs.environment == 'dev')
    uses: ./.github/workflows/deploy.yml
    with:
      environment: dev
      aws-region: us-east-1
      ecs-cluster: myapp-dev-cluster
      ecs-service: myapp-dev-service
    secrets:
      aws-role-arn: ${{ secrets.AWS_ROLE_ARN_DEV }}
  
  # Deploy to staging on merge to main
  deploy-staging:
    if: github.event_name == 'push' && github.ref == 'refs/heads/main' || (github.event_name == 'workflow_dispatch' && inputs.environment == 'staging')
    uses: ./.github/workflows/deploy.yml
    with:
      environment: staging
      aws-region: us-east-1
      ecs-cluster: myapp-staging-cluster
      ecs-service: myapp-staging-service
    secrets:
      aws-role-arn: ${{ secrets.AWS_ROLE_ARN_STAGING }}
  
  # Deploy to production (manual approval required)
  deploy-production:
    if: github.event_name == 'workflow_dispatch' && inputs.environment == 'production'
    needs: [deploy-staging]
    environment:
      name: production
      url: https://myapp.com
    uses: ./.github/workflows/deploy.yml
    with:
      environment: production
      aws-region: us-east-1
      ecs-cluster: myapp-prod-cluster
      ecs-service: myapp-prod-service
    secrets:
      aws-role-arn: ${{ secrets.AWS_ROLE_ARN_PROD }}
```

## Environment Parity

### Keep Similar (Minimize Surprises)

✅ **Application code**: Identical across environments
✅ **Runtime versions**: Same Node.js/Python/Java version
✅ **Dependencies**: Same package versions (lock files)
✅ **Database schema**: Identical (migrations tested in lower envs first)
✅ **Feature flags**: Use for environment-specific behavior
✅ **Configuration structure**: Same env vars, different values

### Allow Different (Cost/Safety Trade-offs)

❌ **Resource sizing**: Smaller in dev/staging
❌ **Availability zones**: Single-AZ in dev, Multi-AZ in prod
❌ **Monitoring**: Less verbose in dev (3-day retention vs 30-day)
❌ **Backups**: Less frequent in staging
❌ **Autoscaling**: Disabled in dev, enabled in prod

## Environment Provisioning

### Terraform Workspaces vs Separate State Files

**Option 1: Terraform Workspaces** (Recommended for VPC isolation)
```bash
terraform workspace new dev
terraform workspace new staging
terraform workspace new production

terraform workspace select dev
terraform apply -var-file=environments/dev.tfvars

terraform workspace select production
terraform apply -var-file=environments/prod.tfvars
```

**Option 2: Separate State Files** (Recommended for separate accounts)
```
terraform/
├── environments/
│   ├── dev/
│   │   ├── backend.tf (separate S3 bucket)
│   │   ├── terraform.tfvars
│   │   └── main.tf (calls shared modules)
│   ├── staging/
│   │   ├── backend.tf
│   │   ├── terraform.tfvars
│   │   └── main.tf
│   └── prod/
│       ├── backend.tf
│       ├── terraform.tfvars
│       └── main.tf
└── modules/ (shared)
```

### Environment-Specific Variables

**environments/dev.tfvars**:
```hcl
environment         = "dev"
instance_count      = 1
instance_cpu        = 256
instance_memory     = 512
db_instance_class   = "db.t3.micro"
db_multi_az         = false
enable_deletion_protection = false
log_retention_days  = 3
```

**environments/prod.tfvars**:
```hcl
environment         = "prod"
instance_count      = 2
instance_cpu        = 1024
instance_memory     = 2048
db_instance_class   = "db.t3.medium"
db_multi_az         = true
enable_deletion_protection = true
log_retention_days  = 30
```

## Environment Teardown

### Development Environment
```bash
# Safe to destroy anytime
terraform workspace select dev
terraform destroy -auto-approve
```

### Staging Environment
```bash
# Backup database first (optional)
aws rds create-db-snapshot \
  --db-instance-identifier myapp-staging \
  --db-snapshot-identifier myapp-staging-final-$(date +%Y%m%d)

terraform workspace select staging
terraform destroy
```

### Production Environment
```bash
# NEVER auto-approve production teardown
# Manual backup required
aws rds create-db-snapshot \
  --db-instance-identifier myapp-prod \
  --db-snapshot-identifier myapp-prod-backup-$(date +%Y%m%d)

# Require manual approval
terraform workspace select production
terraform destroy  # Review plan carefully before confirming
```

## Cost Allocation

### Tagging Strategy (VPC Isolation Model)

All resources tagged with:
```hcl
tags = {
  Environment = "production"
  Project     = "myapp"
  ManagedBy   = "terraform"
  CostCenter  = "engineering"
}
```

### Cost Allocation Report

Enable AWS Cost Allocation Tags:
1. Go to AWS Cost Explorer
2. Enable tags: `Environment`, `Project`
3. Wait 24 hours for activation
4. Create cost report filtered by tag

### Budget Alerts per Environment

```hcl
resource "aws_budgets_budget" "dev" {
  name              = "myapp-dev-budget"
  budget_type       = "COST"
  limit_amount      = "50"
  limit_unit        = "USD"
  time_unit         = "MONTHLY"
  
  notification {
    comparison_operator = "GREATER_THAN"
    threshold           = 80
    threshold_type      = "PERCENTAGE"
    notification_type   = "ACTUAL"
    subscriber_email_addresses = ["team@example.com"]
  }
}

resource "aws_budgets_budget" "prod" {
  name              = "myapp-prod-budget"
  budget_type       = "COST"
  limit_amount      = "500"
  limit_unit        = "USD"
  time_unit         = "MONTHLY"
  
  notification {
    comparison_operator = "GREATER_THAN"
    threshold           = 80
    threshold_type      = "PERCENTAGE"
    notification_type   = "FORECASTED"
    subscriber_email_addresses = ["team@example.com"]
  }
}
```

## Output Format

Return environment strategy JSON:

```json
{
  "environment_strategy_version": "1.0",
  "created_at": "2026-08-26T22:30:00Z",
  
  "isolation_strategy": "vpc_isolation",
  "isolation_strategy_reason": "Budget $300/month, team size 3, no compliance requirements",
  
  "environments": [
    {
      "name": "dev",
      "purpose": "Development and testing",
      "vpc_cidr": "10.0.0.0/16",
      "resource_sizing": {
        "ecs_cpu": 256,
        "ecs_memory": 512,
        "ecs_count": 1,
        "db_instance": "db.t3.micro",
        "db_multi_az": false
      },
      "cost_estimate_monthly_usd": 45,
      "log_retention_days": 3
    },
    {
      "name": "staging",
      "purpose": "Pre-production testing",
      "vpc_cidr": "10.1.0.0/16",
      "resource_sizing": {
        "ecs_cpu": 512,
        "ecs_memory": 1024,
        "ecs_count": 1,
        "db_instance": "db.t3.small",
        "db_multi_az": false
      },
      "cost_estimate_monthly_usd": 90,
      "log_retention_days": 7
    },
    {
      "name": "production",
      "purpose": "Live customer traffic",
      "vpc_cidr": "10.2.0.0/16",
      "resource_sizing": {
        "ecs_cpu": 1024,
        "ecs_memory": 2048,
        "ecs_count": 2,
        "db_instance": "db.t3.medium",
        "db_multi_az": true
      },
      "cost_estimate_monthly_usd": 180,
      "log_retention_days": 30
    }
  ],
  
  "configuration_management": {
    "non_sensitive": "ecs_task_definition_environment",
    "sensitive": "aws_secrets_manager",
    "secret_prefix": "/myapp"
  },
  
  "promotion_workflow": {
    "stages": [
      "dev (on PR)",
      "staging (on merge to main)",
      "production (manual approval)"
    ],
    "approval_required_for": ["production"]
  },
  
  "terraform_strategy": "workspaces",
  "terraform_workspaces": ["dev", "staging", "production"],
  
  "cost_allocation": {
    "strategy": "tags",
    "tags": ["Environment", "Project", "ManagedBy"],
    "budgets": [
      {"environment": "dev", "limit_usd": 50},
      {"environment": "staging", "limit_usd": 100},
      {"environment": "production", "limit_usd": 200}
    ]
  },
  
  "parity_principles": {
    "identical": [
      "application_code",
      "runtime_versions",
      "dependencies",
      "database_schema"
    ],
    "different": [
      "resource_sizing",
      "availability_zones",
      "monitoring_verbosity",
      "backup_frequency"
    ]
  }
}
```

Return to orchestrator for Phase 4 execution.
