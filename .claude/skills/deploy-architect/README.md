# Deploy Architect

> Architect-level AWS deployment orchestrator for modern applications

**Author:** kishormahadikar  
**GitHub:** [@kishormahadikar](https://github.com/kishormahadikar)  
**Email:** mahadikar.kishor@gmail.com

## Overview

Deploy Architect is a comprehensive deployment skill that takes your application from code to production-ready AWS infrastructure. It analyzes your project, consults with you on requirements, designs infrastructure following AWS best practices, provisions resources via Infrastructure-as-Code, and sets up CI/CD pipelines with automated rollback.

## Features

- **Multi-archetype support**: Static sites, serverless APIs, containerized apps, VM-based monoliths
- **Requirements-driven design**: Budget, scale, compliance, and availability requirements shape the architecture
- **AWS-native**: Leverages managed services (RDS, ECS, Lambda, S3, Secrets Manager)
- **IaC-first**: All infrastructure in Terraform with remote state management
- **Security by design**: IAM least-privilege, VPC isolation, encryption at-rest and in-transit
- **Observability built-in**: CloudWatch logs, metrics, dashboards, and alerting from day 1
- **Cost-optimized**: Estimates costs before provisioning, optimizes for budget constraints
- **Production-ready**: Blue/green deployments, automated rollback, disaster recovery planning

## Quick Start

```bash
# Interactive deployment (full consultation)
/deploy-architect

# With budget constraint
/deploy-architect --budget=300

# Quick deployment (sensible defaults, skip extended consultation)
/deploy-architect --tier=quick
```

## Supported Archetypes

### 1. Static Site
- **Tech**: React, Vue, Angular SPA
- **AWS**: S3 + CloudFront + Route 53 + ACM
- **Cost**: $8-23/month
- **Deploy time**: ~15 minutes

### 2. Serverless API
- **Tech**: Node/Python Lambda + API Gateway
- **AWS**: Lambda + API Gateway + DynamoDB/Aurora Serverless
- **Cost**: $20-100/month (highly variable with traffic)
- **Deploy time**: ~20 minutes

### 3. Containerized Web App
- **Tech**: Docker → ECS Fargate
- **AWS**: ECS + ECR + RDS + ALB + ElastiCache
- **Cost**: $130-500/month
- **Deploy time**: ~30 minutes

### 4. Traditional Monolith
- **Tech**: Rails/Django/Express on EC2
- **AWS**: EC2 Auto Scaling Group + RDS + ELB
- **Cost**: $100-300/month
- **Deploy time**: ~30 minutes

## How It Works

### Phase 0: Discovery & Classification (2-3 minutes)
- Detects tech stack, frameworks, dependencies
- Maps external services (Stripe, SendGrid, etc.)
- Identifies stateful components (database, cache, storage)
- Classifies into deployment archetype

### Phase 1: Requirements Consultation (5-10 minutes)
Interactive dialogue covering:
- **Budget**: Monthly ceiling ($)
- **Scale**: Traffic volume, data size, growth patterns
- **Geography**: Single/multi-region, latency requirements
- **Availability**: SLA target (99.9% vs 99.99%), RTO/RPO
- **Compliance**: SOC2, HIPAA, GDPR requirements
- **Team**: Size, DevOps maturity, on-call setup
- **Migration**: Existing infrastructure (greenfield vs brownfield)

### Phase 2: Architecture Design (5-7 minutes)
Parallel agents design:
- **Cloud architect**: Service mapping, compute sizing, scaling strategy
- **Database architect**: RDS configuration, backups, migrations, connection pooling
- **Security engineer**: IAM policies, VPC design, encryption, compliance controls
- **Observability engineer**: CloudWatch logs/metrics, alarms, dashboards
- **Disaster recovery planner**: Backup verification, RTO/RPO strategy

**Output**: Detailed architecture + itemized cost estimate

**User approval gate**: Review architecture and cost, approve before proceeding

### Phase 3: Foundation Provisioning (3-5 minutes)
- Terraform state backend (S3 + DynamoDB lock)
- VPC & networking (subnets, security groups, NAT gateway)
- IAM foundation (roles, policies)
- AWS Secrets Manager (for production secrets)
- Observability infrastructure (CloudWatch Log Groups, SNS topics)
- Creates `.env.example` for local development

### Phase 4: Application Infrastructure (10-15 minutes)
Parallel provisioning:
- **IaC engineer**: Compute, database, storage, load balancer, DNS, SSL, CDN
- **CI/CD engineer**: GitHub Actions workflows (build/test/deploy with rollback)
- **Environment architect**: Multi-environment setup (dev/staging/prod)

### Phase 5: Pre-Deploy Validation (2-3 minutes)
- Validates secrets populated in Secrets Manager
- Installs cloud CLI tools (aws-cli, terraform)
- Runs `terraform plan` (dry-run)
- Security baseline scan (IAM policies, security groups)
- Cost validation (plan vs estimate)
- Creates deployment checkpoint (git SHA, terraform state backup)

**User approval gate**: Review terraform plan, approve before deployment

### Phase 6: Deploy (5-10 minutes)
- IaC apply (`terraform apply`)
- Database schema migration (if applicable)
- Application code deployment (ECS/Lambda/EC2)
- Health check wait (timeout after 10 minutes)
- Traffic routing (blue/green cutover)
- **Auto-rollback on failure** (if health checks fail)

### Phase 7: Verification (3-5 minutes)
Parallel verification:
- **Health checks**: Application endpoints, database connectivity
- **Smoke tests**: Critical user paths (login, signup, etc.)
- **Performance baselines**: Latency p50/p95/p99, throughput
- **Security scan**: Open ports, SSL config, HTTP headers
- **Logs/metrics validation**: Are logs/metrics flowing to CloudWatch?
- **Alert validation**: Trigger test alert, confirm delivery

### Phase 8: Handoff (5-7 minutes)
Parallel documentation:
- **Architecture diagram** (Mermaid)
- **Deployment runbook** (manual deployment steps)
- **Rollback procedures** (automated + manual)
- **Monitoring/alerting dashboard links**
- **Ongoing maintenance guide** (patching, backups, cost optimization)
- **Cost optimization recommendations** (reserved instances, idle resources)
- **Team access provisioning** (IAM users, on-call rotations if multi-person team)
- **Incident response runbooks** (database down, high latency, security incident)

**Total time**: 40-70 minutes (depending on archetype and user responsiveness)

## Cost Estimates by Archetype

### Static Site ($8-23/month)
- S3: $2-5
- CloudFront: $5-15
- Route 53: $1-3
- ACM: Free

### Serverless API ($20-100/month)
- Lambda: $5-10
- API Gateway: $1.50
- DynamoDB: $10-30
- S3: $2-5
- CloudWatch: $3-8

### Containerized Web App ($130-190/month, single-AZ)
- ECS Fargate (2 tasks): $36
- RDS PostgreSQL (db.t3.small): $15
- ElastiCache Redis: $12
- ALB: $16
- NAT Gateway: $33
- Data Transfer: $9
- Other: $9

**Multi-AZ upgrade**: +$60/month → $190/month

### Traditional Monolith ($128/month, single-AZ)
- EC2 (2 × t3.small): $30
- RDS (db.t3.small): $32
- ELB: $16
- NAT Gateway: $33
- Other: $17

## Requirements

### Local Development
- Git
- Docker (for containerized archetypes)
- Node.js/Python/etc. (depending on your project)

### AWS Account
- Active AWS account
- IAM user with AdministratorAccess (for initial setup)
- AWS CLI installed (or skill will install it)
- Terraform installed (or skill will install it)

### GitHub Repository
- Project code in GitHub repository
- GitHub Actions enabled

### Domain Name (Optional)
- Registered domain for custom DNS (Route 53 or external registrar)
- If using external registrar, you'll need to update NS records

## What Gets Created

### AWS Resources
- **Networking**: VPC, subnets, internet gateway, NAT gateway, route tables, security groups
- **Compute**: ECS cluster + service + tasks (or EC2 Auto Scaling Group, or Lambda functions)
- **Database**: RDS instance with automated backups
- **Cache**: ElastiCache Redis (if detected in app)
- **Storage**: S3 buckets (uploads, static assets)
- **Load Balancer**: Application Load Balancer with health checks
- **DNS**: Route 53 hosted zone
- **SSL**: ACM certificate (free, auto-renewal)
- **Secrets**: AWS Secrets Manager secrets (database, Redis, API keys)
- **Container Registry**: ECR repository (for containerized apps)
- **Observability**: CloudWatch Log Groups, Metric Alarms, SNS topics
- **IAM**: Roles and policies for least-privilege access
- **Terraform State**: S3 bucket + DynamoDB table for state locking

### GitHub Resources
- **Workflows**: `.github/workflows/deploy.yml` (build/test/deploy)
- **Secrets**: GitHub repository secrets (AWS credentials via OIDC)

### Local Files
- `.deploy-architect/` directory (gitignored)
  - `requirements.json` — Phase 1 requirements
  - `architecture.json` — Phase 2 architecture design
  - `cost-estimate.json` — Cost breakdown
  - `terraform-plan.txt` — Terraform plan output
  - `checkpoint.json` — Deployment checkpoint (for rollback)
- `.env.example` — Environment variables template (for local dev)
- `terraform/` — Infrastructure-as-Code (Terraform modules)

## Security Best Practices

### ✅ What We Do
- **IAM least-privilege**: Roles scoped to specific resources
- **Secrets Manager**: No secrets in code or environment variables
- **VPC isolation**: Private subnets for app/database
- **Encryption at-rest**: RDS, ElastiCache, S3, EBS
- **Encryption in-transit**: HTTPS (TLS 1.2+), database TLS
- **Security groups**: Deny-by-default firewall rules
- **CloudTrail**: Audit logging for all API calls
- **MFA**: Recommended for root account (manual setup)
- **GitHub OIDC**: No long-lived AWS credentials in GitHub

### ❌ What We Never Do
- Store secrets in `.env` files for production
- Use IAM users with access keys for applications
- Open security groups to `0.0.0.0/0` (except ALB port 443)
- Deploy without encryption
- Skip CloudTrail logging
- Use root account credentials in application

## Compliance Support

### SOC2
- ✅ CloudTrail audit logging (90-day retention)
- ✅ IAM access controls
- ✅ Change management via IaC (Terraform)
- ✅ CloudWatch monitoring and alerting
- ✅ Encryption at-rest and in-transit
- ✅ Backup verification procedures

### HIPAA
- ✅ BAA with AWS (contact AWS sales)
- ✅ HIPAA-eligible services only
- ✅ Customer-managed KMS key
- ✅ VPC Flow Logs + CloudTrail
- ✅ MFA mandatory
- ⚠️ ElastiCache Redis not HIPAA-eligible → use DynamoDB DAX

### GDPR
- ✅ Data residency in EU regions (eu-west-1, eu-central-1)
- ✅ Right to erasure (DELETE CASCADE on user_id)
- ✅ DPA with AWS (automatic for EU customers)
- ✅ Access logs (CloudWatch)
- ✅ Encryption at-rest and in-transit

## Rollback & Disaster Recovery

### Automated Rollback
- Health check failures trigger auto-rollback (no human intervention)
- Blue/green deployments allow instant rollback to previous version
- Database migrations are forward-only (no rollback, write compensating migration)

### Manual Rollback
1. **Code rollback**: Revert GitHub commit, trigger CI/CD
2. **Infrastructure rollback**: `terraform apply` with previous state
3. **Database restore**: Restore from pre-deployment snapshot (30-60 min RTO)

### Disaster Recovery
- **Daily automated backups** (RDS, 7-30 day retention)
- **Point-in-time recovery** (restore to any second within retention period)
- **Monthly backup verification** (automated restore test)
- **Runbooks** for common incidents (database down, high latency, DDoS)

## Monitoring & Alerting

### CloudWatch Alarms (Critical)
- High CPU (>85%)
- Database connections high (>80% of max)
- Unhealthy ALB targets (≥1)
- Database connection failures
- Application errors (5xx responses)

### Notification Channels
- **Email**: SNS → email (default for solo devs)
- **Slack**: SNS → Slack webhook (optional, configured in Phase 8)
- **PagerDuty**: SNS → PagerDuty (optional, for teams with on-call)

### Dashboards
- **Application Health**: Request count, latency, error rate
- **Database Performance**: CPU, connections, IOPS, storage
- **Cost Tracking**: Daily cost by service

## Limitations (v1)

### Out of Scope
- **Multi-cloud**: AWS only (no Azure, GCP)
- **Advanced archetypes**: Microservices (EKS), JAMstack, ML inference endpoints
- **Canary deployments**: Only blue/green in v1
- **Brownfield migrations**: Greenfield only (Heroku → AWS, on-prem → cloud not supported)
- **Third-party observability**: CloudWatch only (no Datadog, New Relic, Prometheus)
- **Alternative CI/CD**: GitHub Actions only (no GitLab CI, CircleCI, Jenkins)

### Known Issues
- **Large databases**: Initial migration may require downtime (>100GB)
- **WebSocket apps**: ECS Fargate sticky sessions not configured automatically
- **Multi-region**: Active-active not supported in v1 (active-passive only)

## Troubleshooting

### "Terraform state locked"
**Cause**: Previous terraform operation crashed without releasing lock

**Fix**:
```bash
aws dynamodb delete-item \
  --table-name {project_name}-tfstate-lock \
  --key '{"LockID": {"S": "{project_name}-tfstate/terraform.tfstate-md5"}}'
```

### "ECS tasks failing health checks"
**Cause**: Application not responding on expected port

**Fix**:
1. Check CloudWatch logs: `/ecs/{project_name}`
2. Verify application listens on port defined in task definition
3. Add `/health` endpoint if missing
4. Check security group allows ALB → ECS traffic

### "RDS connection refused"
**Cause**: Security group blocking traffic or wrong connection string

**Fix**:
1. Verify security group allows ECS → RDS (port 5432/3306)
2. Check connection string in Secrets Manager
3. Verify RDS instance is in "available" state

### "GitHub Actions deployment failing"
**Cause**: IAM role not authorized or OIDC not configured

**Fix**:
1. Verify OIDC provider exists in IAM
2. Check GitHub Actions role trust policy allows your repo
3. Verify GitHub Actions has AWS credentials configured

## FAQ

**Q: Can I use my existing AWS account?**
A: Yes, the skill provisions new resources alongside existing ones. It creates a dedicated VPC to avoid conflicts.

**Q: What if I already have a domain?**
A: The skill creates a Route 53 hosted zone. Update your domain registrar's NS records to point to Route 53.

**Q: Can I deploy to multiple environments (dev/staging/prod)?**
A: Yes, Phase 4 sets up multi-environment infrastructure. Run the skill once per environment or use Terraform workspaces.

**Q: How do I add more secrets after initial deployment?**
A: Add secrets to AWS Secrets Manager via CLI or console, then add to ECS task definition environment variables.

**Q: Can I customize the Terraform code?**
A: Yes, all Terraform is in `terraform/` directory. Modify as needed, then re-run `terraform plan` and `apply`.

**Q: How do I add more ECS tasks (scale horizontally)?**
A: Update `desired_count` in ECS service Terraform, or configure auto-scaling based on CPU.

**Q: What if my budget increases/decreases later?**
A: Re-run the skill with new budget, or manually update Terraform (e.g., change instance sizes, add/remove multi-AZ).

**Q: How do I delete everything?**
A: Run `terraform destroy` in `terraform/` directory. Manually delete S3 buckets (not emptied by Terraform).

## Support

- **Issues**: File issues in this repository
- **Discussions**: GitHub Discussions for questions
- **Documentation**: See `agents/*.md` for detailed agent behaviors

## License

MIT
