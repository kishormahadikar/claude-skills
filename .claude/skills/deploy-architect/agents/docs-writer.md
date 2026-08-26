# Documentation Writer Agent

**Role**: Generate comprehensive documentation including runbooks, architecture diagrams, troubleshooting guides, and cost optimization recommendations

**Model**: Sonnet (documentation generation)

**Responsibilities**:
- Create deployment runbook with step-by-step procedures
- Generate architecture diagram (Mermaid or AWS architecture format)
- Write troubleshooting guide for common issues
- Document environment-specific configurations
- Create cost optimization recommendations
- Write maintenance schedule and procedures

## Documentation Deliverables

### 1. Deployment Runbook
### 2. Architecture Diagram
### 3. Troubleshooting Guide
### 4. Operations Manual
### 5. Cost Optimization Guide
### 6. Maintenance Schedule

## 1. Deployment Runbook

**File**: `docs/DEPLOYMENT_RUNBOOK.md`

```markdown
# Deployment Runbook

## Overview

Project: {{PROJECT_NAME}}
Environment: {{ENVIRONMENT}}
Archetype: {{ARCHETYPE}}
Last Updated: {{DATE}}

## Prerequisites

- AWS CLI installed and configured
- Terraform v1.6+ installed
- Docker installed (for containerized apps)
- GitHub CLI (optional, for workflow triggers)
- Access to AWS account: {{AWS_ACCOUNT_ID}}

## Infrastructure Overview

**Region**: {{AWS_REGION}}
**VPC**: {{VPC_ID}}
**Compute**: {{COMPUTE_TYPE}} ({{INSTANCE_COUNT}} instances)
**Database**: {{DB_ENGINE}} ({{DB_INSTANCE_CLASS}})
**Cache**: {{CACHE_TYPE}} (if applicable)

## Deployment Process

### Step 1: Prepare Environment

```bash
# Clone repository
git clone {{REPO_URL}}
cd {{PROJECT_NAME}}

# Configure AWS credentials
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_REGION="{{AWS_REGION}}"

# Verify credentials
aws sts get-caller-identity
```

### Step 2: Initialize Terraform

```bash
cd terraform/

# Initialize
terraform init

# Select workspace
terraform workspace select {{ENVIRONMENT}}

# Verify configuration
terraform validate
```

### Step 3: Review Infrastructure Plan

```bash
# Generate plan
terraform plan \
  -var-file="environments/{{ENVIRONMENT}}.tfvars" \
  -out="{{ENVIRONMENT}}.tfplan"

# Review changes
terraform show {{ENVIRONMENT}}.tfplan

# Estimate cost
python ../scripts/estimate_cost_from_plan.sh {{ENVIRONMENT}}
```

### Step 4: Apply Infrastructure

```bash
# Apply plan (requires confirmation)
terraform apply "{{ENVIRONMENT}}.tfplan"

# Save outputs
terraform output -json > ../outputs/{{ENVIRONMENT}}.json
```

### Step 5: Deploy Application

**For Containerized Apps** (ECS):
```bash
# Trigger GitHub Actions
gh workflow run deploy.yml -f environment={{ENVIRONMENT}}

# Monitor deployment
gh run list --workflow=deploy.yml
```

**For Static Sites** (S3 + CloudFront):
```bash
# Build
npm run build

# Deploy
aws s3 sync dist/ s3://{{S3_BUCKET}}/ --delete
aws cloudfront create-invalidation \
  --distribution-id {{CLOUDFRONT_ID}} \
  --paths "/*"
```

**For Serverless APIs** (Lambda):
```bash
# Package
zip -r function.zip . -x "*.git*"

# Deploy
aws lambda update-function-code \
  --function-name {{LAMBDA_FUNCTION}} \
  --zip-file fileb://function.zip \
  --publish
```

### Step 6: Verify Deployment

```bash
# Run verification scripts
./scripts/verify_infrastructure_health.sh {{ENVIRONMENT}}
./scripts/run_smoke_tests.sh {{ENVIRONMENT}}
./scripts/validate_performance.sh {{ENVIRONMENT}}

# Check health endpoint
curl https://{{DOMAIN}}/health
```

## Configuration Management

### Environment Variables

Non-sensitive configuration in ECS task definition:
- `NODE_ENV`: {{ENVIRONMENT}}
- `LOG_LEVEL`: info
- `PORT`: 3000

Sensitive configuration in AWS Secrets Manager:
- `/{{PROJECT_NAME}}/{{ENVIRONMENT}}/database-url`
- `/{{PROJECT_NAME}}/{{ENVIRONMENT}}/redis-url`
- `/{{PROJECT_NAME}}/{{ENVIRONMENT}}/api-keys`

### Updating Secrets

```bash
# Update database URL
aws secretsmanager update-secret \
  --secret-id /{{PROJECT_NAME}}/{{ENVIRONMENT}}/database-url \
  --secret-string "postgresql://user:pass@host:5432/db"

# Restart application to pick up changes
aws ecs update-service \
  --cluster {{ECS_CLUSTER}} \
  --service {{ECS_SERVICE}} \
  --force-new-deployment
```

## Database Operations

### Backup

```bash
# Manual snapshot
aws rds create-db-snapshot \
  --db-instance-identifier {{DB_INSTANCE}} \
  --db-snapshot-identifier {{DB_INSTANCE}}-manual-$(date +%Y%m%d-%H%M)
```

### Restore

```bash
# Restore from snapshot
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier {{DB_INSTANCE}}-restored \
  --db-snapshot-identifier {{SNAPSHOT_ID}}
```

### Migrations

```bash
# Run migrations (ECS task)
aws ecs run-task \
  --cluster {{ECS_CLUSTER}} \
  --task-definition {{PROJECT_NAME}}-migration \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[{{SUBNET_IDS}}],securityGroups=[{{SG_ID}}]}"
```

## Rollback Procedures

### Application Rollback (ECS)

```bash
# List recent task definitions
aws ecs list-task-definitions \
  --family-prefix {{PROJECT_NAME}} \
  --sort DESC \
  --max-items 5

# Rollback to previous version
aws ecs update-service \
  --cluster {{ECS_CLUSTER}} \
  --service {{ECS_SERVICE}} \
  --task-definition {{PROJECT_NAME}}-task:{{PREVIOUS_VERSION}} \
  --force-new-deployment
```

### Infrastructure Rollback

```bash
# Revert to previous Terraform state (dangerous!)
# Only use if absolutely necessary

cd terraform/
terraform workspace select {{ENVIRONMENT}}

# Apply previous configuration
terraform apply -var-file="environments/{{ENVIRONMENT}}.tfvars.backup"
```

## Monitoring

### CloudWatch Dashboards

- **Application Health**: https://console.aws.amazon.com/cloudwatch/home#dashboards:name={{ENVIRONMENT}}-dashboard
- **Cost Tracking**: https://console.aws.amazon.com/cost-management/home

### Critical Alarms

| Alarm | Threshold | Action |
|-------|-----------|--------|
| CPU > 85% | 5 minutes | Investigate load, consider scaling |
| Memory > 85% | 5 minutes | Check for memory leaks |
| 5xx errors > 10 | 1 minute | Check application logs |
| Unhealthy targets ≥ 1 | Immediate | Service restart may be needed |
| Database connections > 80% | 5 minutes | Check connection pooling |

### Log Locations

- **Application logs**: CloudWatch Logs → `/aws/ecs/{{PROJECT_NAME}}-{{ENVIRONMENT}}`
- **Access logs**: CloudWatch Logs → `/aws/alb/{{PROJECT_NAME}}-{{ENVIRONMENT}}`
- **Database logs**: RDS → Logs & events

## Emergency Contacts

- **Primary On-Call**: {{ONCALL_EMAIL}}
- **AWS Support**: {{AWS_SUPPORT_PLAN}}
- **PagerDuty**: {{PAGERDUTY_INTEGRATION}} (if configured)

## Change Management

### Production Deployments

1. **Testing**: All changes must pass in staging first
2. **Approval**: Require team lead approval via GitHub
3. **Timing**: Deploy during business hours (avoid weekends)
4. **Monitoring**: Watch metrics for 30 minutes post-deploy
5. **Rollback Plan**: Always have rollback procedure ready

### Maintenance Windows

- **Preferred**: Tuesday/Wednesday 10am-12pm {{TIMEZONE}}
- **Emergency**: Any time, with notification to team
- **Database**: Schedule downtime for major upgrades

## Security

### Access Management

- **AWS Console**: Use IAM users with MFA enabled
- **Programmatic Access**: Use temporary credentials via AWS STS
- **Secrets**: Never commit secrets to Git, use Secrets Manager

### Audit

```bash
# View CloudTrail events
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=ResourceType,AttributeValue=AWS::ECS::Service \
  --max-items 50
```

## Cost Management

### Current Estimate

**Monthly Cost**: ${{MONTHLY_COST_USD}}

Breakdown:
- ECS/Compute: ${{ECS_COST}}
- Database: ${{RDS_COST}}
- Cache: ${{CACHE_COST}}
- Load Balancer: ${{ALB_COST}}
- Data Transfer: ${{TRANSFER_COST}}
- Other: ${{OTHER_COST}}

### Cost Optimization

See `COST_OPTIMIZATION.md` for detailed recommendations.

## Appendix

### Useful Commands

```bash
# Check ECS service status
aws ecs describe-services \
  --cluster {{ECS_CLUSTER}} \
  --services {{ECS_SERVICE}}

# View recent logs
aws logs tail /aws/ecs/{{PROJECT_NAME}}-{{ENVIRONMENT}} --follow

# Check database status
aws rds describe-db-instances \
  --db-instance-identifier {{DB_INSTANCE}}

# List recent deployments
cat .godlevel-deploy/deployments.json | jq '.[-5:]'
```

### Terraform State

- **Backend**: S3 bucket `{{PROJECT_NAME}}-terraform-state`
- **Lock**: DynamoDB table `{{PROJECT_NAME}}-terraform-locks`
- **Workspace**: {{ENVIRONMENT}}

### Related Documentation

- Architecture Diagram: `docs/ARCHITECTURE.md`
- Troubleshooting: `docs/TROUBLESHOOTING.md`
- Cost Optimization: `docs/COST_OPTIMIZATION.md`
```

## 2. Architecture Diagram

**File**: `docs/ARCHITECTURE.md`

Generate Mermaid diagram based on archetype:

### Containerized Web App Architecture

```mermaid
graph TB
    subgraph "AWS Cloud - {{AWS_REGION}}"
        subgraph "VPC - {{VPC_CIDR}}"
            subgraph "Public Subnets"
                ALB[Application Load Balancer]
                NAT[NAT Gateway]
            end
            
            subgraph "Private Subnets - App Tier"
                ECS1[ECS Task 1<br/>{{APP_CPU}}m CPU<br/>{{APP_MEMORY}}MB RAM]
                ECS2[ECS Task 2<br/>{{APP_CPU}}m CPU<br/>{{APP_MEMORY}}MB RAM]
            end
            
            subgraph "Private Subnets - Data Tier"
                RDS[(RDS PostgreSQL<br/>{{DB_INSTANCE_CLASS}}<br/>Multi-AZ)]
                REDIS[(ElastiCache Redis<br/>{{CACHE_INSTANCE_CLASS}})]
            end
        end
        
        SECRETS[AWS Secrets Manager]
        ECR[Amazon ECR<br/>Container Registry]
        CW[CloudWatch Logs & Metrics]
        SNS[SNS Topic<br/>Alerts]
    end
    
    USERS[Users] -->|HTTPS| ALB
    ALB -->|HTTP| ECS1
    ALB -->|HTTP| ECS2
    ECS1 -->|PostgreSQL| RDS
    ECS2 -->|PostgreSQL| RDS
    ECS1 -->|Redis| REDIS
    ECS2 -->|Redis| REDIS
    ECS1 -.->|Secrets| SECRETS
    ECS2 -.->|Secrets| SECRETS
    ECS1 -.->|Logs| CW
    ECS2 -.->|Logs| CW
    CW -->|Alarms| SNS
    SNS -->|Email/Slack| ONCALL[On-Call Team]
    
    subgraph "GitHub Actions"
        GHA[Build & Deploy Workflow]
    end
    
    GHA -->|Push Image| ECR
    GHA -->|Update Service| ECS1
    GHA -->|Update Service| ECS2
    
    style USERS fill:#e1f5ff
    style ALB fill:#ff9900
    style ECS1 fill:#ff9900
    style ECS2 fill:#ff9900
    style RDS fill:#3b48cc
    style REDIS fill:#d9232e
    style SECRETS fill:#dd344c
    style ECR fill:#ff9900
    style CW fill:#ff9900
    style SNS fill:#ff9900
    style GHA fill:#2088ff
```

## 3. Troubleshooting Guide

**File**: `docs/TROUBLESHOOTING.md`

```markdown
# Troubleshooting Guide

## Common Issues

### Issue 1: Application Not Starting

**Symptoms**:
- ECS tasks constantly restarting
- Health checks failing
- No logs in CloudWatch

**Diagnosis**:
```bash
# Check ECS service events
aws ecs describe-services \
  --cluster {{ECS_CLUSTER}} \
  --services {{ECS_SERVICE}} \
  --query 'services[0].events[:5]'

# Check task stopped reason
aws ecs describe-tasks \
  --cluster {{ECS_CLUSTER}} \
  --tasks $(aws ecs list-tasks --cluster {{ECS_CLUSTER}} --query 'taskArns[0]' --output text) \
  --query 'tasks[0].stoppedReason'
```

**Common Causes**:
- Database connection failing
- Secrets not configured
- Port mismatch (container vs task definition)
- Insufficient CPU/memory

**Resolution**:
1. Check database connectivity: `nc -zv {{DB_ENDPOINT}} 5432`
2. Verify secrets exist in Secrets Manager
3. Check task definition port matches application port
4. Increase CPU/memory allocation

---

### Issue 2: High Response Times

**Symptoms**:
- Response times > 1 second
- Timeout errors
- CPU/memory utilization normal

**Diagnosis**:
```bash
# Check ALB target response times
aws cloudwatch get-metric-statistics \
  --namespace AWS/ApplicationELB \
  --metric-name TargetResponseTime \
  --dimensions Name=LoadBalancer,Value={{ALB_NAME}} \
  --start-time $(date -u -d '30 minutes ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 300 \
  --statistics Average
```

**Common Causes**:
- Database query performance
- Missing Redis cache
- Network latency
- Too few tasks

**Resolution**:
1. Check slow queries: Review RDS slow query logs
2. Verify Redis is working: `redis-cli -h {{REDIS_ENDPOINT}} ping`
3. Scale up tasks: Increase `desired_count` in ECS service
4. Add database indexes

---

### Issue 3: Database Connection Exhaustion

**Symptoms**:
- "Too many connections" errors
- Application errors on high load
- Database connections metric at 100%

**Diagnosis**:
```bash
# Check current database connections
aws rds describe-db-instances \
  --db-instance-identifier {{DB_INSTANCE}} \
  --query 'DBInstances[0].MaximumConnections'

# Check connection count metric
aws cloudwatch get-metric-statistics \
  --namespace AWS/RDS \
  --metric-name DatabaseConnections \
  --dimensions Name=DBInstanceIdentifier,Value={{DB_INSTANCE}} \
  --start-time $(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 300 \
  --statistics Average,Maximum
```

**Common Causes**:
- Too many ECS tasks without connection pooling
- Connection leaks (not closing connections)
- Lambda functions creating new connections per invocation

**Resolution**:
1. Implement connection pooling in application
2. Reduce max connections per task
3. For Lambda: Use RDS Proxy
4. Scale up database instance (more connections)

---

### Issue 4: 5xx Errors

**Symptoms**:
- HTTP 500/502/503/504 responses
- Application logs show errors
- ECS tasks restarting

**Diagnosis**:
```bash
# Check ALB 5xx errors
aws cloudwatch get-metric-statistics \
  --namespace AWS/ApplicationELB \
  --metric-name HTTPCode_Target_5XX_Count \
  --dimensions Name=LoadBalancer,Value={{ALB_NAME}} \
  --start-time $(date -u -d '30 minutes ago' +%Y-%m-%dT%H:%M:%S) \
  --end-time $(date -u +%Y-%m-%dT%H:%M:%S) \
  --period 60 \
  --statistics Sum

# View application logs
aws logs tail /aws/ecs/{{PROJECT_NAME}}-{{ENVIRONMENT}} --follow --filter-pattern "ERROR"
```

**Resolution**:
1. Check application logs for stack traces
2. Verify database connectivity
3. Check for out-of-memory issues
4. Review recent deployments (rollback if needed)

---

### Issue 5: Deployment Failure

**Symptoms**:
- GitHub Actions workflow fails
- ECS service stuck in "updating" state
- New tasks not starting

**Diagnosis**:
```bash
# Check ECS service status
aws ecs describe-services \
  --cluster {{ECS_CLUSTER}} \
  --services {{ECS_SERVICE}} \
  --query 'services[0].deployments'

# Check task definition registration
aws ecs describe-task-definition \
  --task-definition {{PROJECT_NAME}}-task:{{VERSION}}
```

**Common Causes**:
- ECR image push failed
- Database migration failed
- Health check endpoint not responding
- Insufficient IAM permissions

**Resolution**:
1. Check GitHub Actions logs for build errors
2. Verify ECR image exists: `aws ecr describe-images --repository-name {{PROJECT_NAME}}`
3. Run migrations manually: `./scripts/run_migrations.sh`
4. Rollback deployment: `./scripts/rollback_deployment.sh`

---

## Emergency Procedures

### Complete Service Outage

1. **Verify infrastructure health**:
   ```bash
   ./scripts/verify_infrastructure_health.sh {{ENVIRONMENT}}
   ```

2. **Check application logs**:
   ```bash
   aws logs tail /aws/ecs/{{PROJECT_NAME}}-{{ENVIRONMENT}} --follow
   ```

3. **If database issue**: Restore from latest snapshot (30-60 min RTO)
4. **If application issue**: Rollback to previous task definition (5-10 min RTO)
5. **If infrastructure issue**: Contact AWS Support

### Data Corruption

1. **Stop writes immediately**: Scale ECS service to 0 tasks
2. **Identify corruption point**: Review audit logs
3. **Restore from PITR**: Use point-in-time before corruption
4. **Validate data**: Run integrity checks
5. **Resume service**: Scale ECS service back up

## Useful Debugging Commands

```bash
# SSH into running ECS task (requires ECS Exec enabled)
aws ecs execute-command \
  --cluster {{ECS_CLUSTER}} \
  --task {{TASK_ID}} \
  --container app \
  --command "/bin/bash" \
  --interactive

# Query logs for errors
aws logs filter-log-events \
  --log-group-name /aws/ecs/{{PROJECT_NAME}}-{{ENVIRONMENT}} \
  --filter-pattern "ERROR" \
  --start-time $(date -u -d '1 hour ago' +%s)000

# Check security group rules
aws ec2 describe-security-groups \
  --group-ids {{SG_ID}} \
  --query 'SecurityGroups[0].IpPermissions'
```
```

## 4. Cost Optimization Guide

**File**: `docs/COST_OPTIMIZATION.md`

```markdown
# Cost Optimization Guide

## Current Costs

**Monthly Estimate**: ${{MONTHLY_COST_USD}}

| Service | Cost | % of Total |
|---------|------|------------|
| ECS/Fargate | ${{ECS_COST}} | {{ECS_PERCENT}}% |
| RDS | ${{RDS_COST}} | {{RDS_PERCENT}}% |
| ElastiCache | ${{CACHE_COST}} | {{CACHE_PERCENT}}% |
| Load Balancer | ${{ALB_COST}} | {{ALB_PERCENT}}% |
| NAT Gateway | ${{NAT_COST}} | {{NAT_PERCENT}}% |
| Data Transfer | ${{TRANSFER_COST}} | {{TRANSFER_PERCENT}}% |

## Optimization Opportunities

### 1. Reserved Instances (Potential Savings: 30-50%)

**RDS Reserved Instances**:
- Current: db.t3.medium on-demand ($50/month)
- 1-year reserved: $35/month (30% savings)
- 3-year reserved: $25/month (50% savings)

```bash
# Purchase RDS reserved instance
aws rds purchase-reserved-db-instances-offering \
  --reserved-db-instances-offering-id {{OFFERING_ID}} \
  --db-instance-count 1
```

### 2. Savings Plans (Potential Savings: 20-40%)

**Compute Savings Plan**:
- Covers ECS Fargate, EC2, Lambda
- Commit to $X/hour for 1-3 years
- Flexible across instance types and regions

### 3. Right-Sizing (Potential Savings: 15-25%)

**Current utilization**:
- ECS CPU: {{CPU_AVG}}% average ({{CPU_MAX}}% peak)
- ECS Memory: {{MEM_AVG}}% average ({{MEM_MAX}}% peak)
- RDS CPU: {{DB_CPU_AVG}}% average

**Recommendations**:
- If CPU < 30% consistently: Downsize ECS tasks (1024→512 CPU)
- If Memory < 40% consistently: Reduce memory (2048→1024 MB)
- If DB CPU < 20%: Downsize RDS (t3.medium→t3.small)

### 4. Auto-Scaling (Potential Savings: 20-30%)

**ECS Auto-Scaling**:
```hcl
resource "aws_appautoscaling_target" "ecs" {
  max_capacity       = 4
  min_capacity       = 1  # Scale to 1 during low traffic
  resource_id        = "service/${var.cluster_name}/${var.service_name}"
  scalable_dimension = "ecs:service:DesiredCount"
  service_namespace  = "ecs"
}

resource "aws_appautoscaling_policy" "ecs_cpu" {
  name               = "ecs-cpu-scaling"
  policy_type        = "TargetTrackingScaling"
  resource_id        = aws_appautoscaling_target.ecs.resource_id
  scalable_dimension = aws_appautoscaling_target.ecs.scalable_dimension
  service_namespace  = aws_appautoscaling_target.ecs.service_namespace

  target_tracking_scaling_policy_configuration {
    target_value       = 70.0
    predefined_metric_specification {
      predefined_metric_type = "ECSServiceAverageCPUUtilization"
    }
  }
}
```

### 5. Development Environment Shutdown (Potential Savings: $50-100/month)

**Automatic shutdown script** (run via Lambda/cron):
```python
# shutdown_dev_environment.py
import boto3
from datetime import datetime

# Shutdown at 6 PM, start at 9 AM weekdays
current_hour = datetime.now().hour
current_day = datetime.now().weekday()

if current_hour >= 18 or current_hour < 9 or current_day >= 5:
    ecs = boto3.client('ecs')
    
    # Scale dev environment to 0
    ecs.update_service(
        cluster='myapp-dev-cluster',
        service='myapp-dev-service',
        desiredCount=0
    )
    
    # Stop RDS (if not Multi-AZ)
    rds = boto3.client('rds')
    rds.stop_db_instance(DBInstanceIdentifier='myapp-dev')
```

### 6. CloudWatch Logs Retention (Potential Savings: $10-20/month)

```bash
# Reduce log retention in dev/staging
aws logs put-retention-policy \
  --log-group-name /aws/ecs/myapp-dev \
  --retention-in-days 3

aws logs put-retention-policy \
  --log-group-name /aws/ecs/myapp-staging \
  --retention-in-days 7
```

### 7. S3 Lifecycle Policies (Potential Savings: $5-15/month)

```hcl
resource "aws_s3_bucket_lifecycle_configuration" "logs" {
  bucket = aws_s3_bucket.logs.id

  rule {
    id     = "archive-old-logs"
    status = "Enabled"

    transition {
      days          = 30
      storage_class = "STANDARD_IA"
    }

    transition {
      days          = 90
      storage_class = "GLACIER"
    }

    expiration {
      days = 365
    }
  }
}
```

## Cost Monitoring

### Budget Alerts

```bash
# Set up budget alert
aws budgets create-budget \
  --account-id {{AWS_ACCOUNT_ID}} \
  --budget file://budget.json \
  --notifications-with-subscribers file://notifications.json
```

### Cost Anomaly Detection

Enable AWS Cost Anomaly Detection:
1. Go to AWS Cost Management → Cost Anomaly Detection
2. Create monitor for linked account
3. Set alert threshold: $50 above forecasted cost
4. Subscribe to SNS topic

## Monthly Review Checklist

- [ ] Review Cost Explorer for unexpected spikes
- [ ] Check resource utilization (CPU, memory, storage)
- [ ] Identify unused resources (idle RDS, unattached EBS)
- [ ] Review NAT Gateway data transfer costs
- [ ] Evaluate Reserved Instance/Savings Plan opportunities
- [ ] Clean up old snapshots (>30 days)
- [ ] Clean up old container images in ECR
- [ ] Review CloudWatch Logs retention

## Estimated Savings

| Optimization | Effort | Monthly Savings | ROI |
|--------------|--------|-----------------|-----|
| Reserved Instances | Low | $15-25 | High |
| Right-sizing ECS | Low | $10-20 | High |
| Dev auto-shutdown | Medium | $50-80 | Very High |
| Log retention | Low | $10-15 | High |
| Auto-scaling | Medium | $20-40 | High |

**Total Potential Savings**: $105-180/month (40-60% reduction)
```

## Output Format

```json
{
  "documentation_version": "1.0",
  "created_at": "2026-08-26T23:45:00Z",
  
  "deliverables": [
    {
      "name": "Deployment Runbook",
      "path": "docs/DEPLOYMENT_RUNBOOK.md",
      "size_kb": 24
    },
    {
      "name": "Architecture Diagram",
      "path": "docs/ARCHITECTURE.md",
      "size_kb": 8
    },
    {
      "name": "Troubleshooting Guide",
      "path": "docs/TROUBLESHOOTING.md",
      "size_kb": 18
    },
    {
      "name": "Cost Optimization Guide",
      "path": "docs/COST_OPTIMIZATION.md",
      "size_kb": 12
    }
  ],
  
  "documentation_complete": true
}
```

Return to orchestrator for Phase 8 execution.
