---
name: deploy-architect
description: Architect-level deployment orchestrator — analyzes project, consults on requirements, designs infrastructure, provisions resources, deploys to AWS, and sets up CI/CD
when_to_use: When the user wants to deploy an application to production, set up infrastructure, create deployment pipelines, or migrate from manual deployment to automated deployment
---

# Deploy Architect

End-to-end deployment orchestrator that analyzes your project, collaborates with you on requirements (budget, scale, compliance), designs AWS infrastructure with system design best practices, provisions resources via IaC, executes deployment, and sets up GitHub Actions CI/CD with automated rollback.

## Capabilities

- **Multi-archetype support**: Static sites, serverless APIs, containerized apps, traditional VM-based apps
- **AWS-native**: Leverages managed services (RDS, ECS, Lambda, S3, CloudFront, Secrets Manager)
- **IaC-first**: All infrastructure in Terraform with remote state management
- **Security by design**: IAM least-privilege, VPC isolation, encryption at-rest and in-transit
- **Observability built-in**: CloudWatch logs, metrics, dashboards, and alerting
- **Cost-aware**: Estimates costs before provisioning, optimizes for budget constraints
- **Production-ready**: Blue/green deployments, automated rollback, disaster recovery planning

## Invocation

```bash
/deploy-architect                     # Full interactive flow
/deploy-architect --platform=aws      # Pre-select cloud (AWS only in v1)
/deploy-architect --budget=500        # Set monthly budget cap ($)
/deploy-architect --tier=quick        # Skip extended consultation
```

## Parameters

- `--platform=aws` (default: aws) - Cloud platform (only AWS supported in v1)
- `--budget=<dollars>` - Monthly budget ceiling in USD (e.g., 500)
- `--tier=standard|quick` - Consultation depth (quick skips extended requirements)

## Architecture

This skill orchestrates 15 specialized agents across 8 phases:

### Phase 0: Discovery & Classification
**Agents**: `project-analyzer`, `archetype-classifier`
- Detects tech stack (Node/Python/Java/Go, frameworks, dependencies)
- Maps external services and stateful components
- Classifies into deployment archetype (static/serverless/containerized/vm)
- Assesses current deployment state (greenfield vs brownfield)

### Phase 1: Requirements Consultation (Interactive)
**Agent**: `requirements-consultant`
- Budget ceiling ($/month hard cap)
- Traffic patterns (steady/spiky/seasonal, requests/sec, data volume)
- Geographic requirements (single region vs multi-region, latency, compliance)
- Uptime SLA / RTO/RPO (99.9% vs 99.99%, downtime tolerance)
- Compliance needs (SOC2, HIPAA, GDPR with specific controls)
- Team size & DevOps maturity
- Existing infrastructure (migration scenarios)

### Phase 2: Architecture Design (Parallel)
**Agents**: `cloud-architect`, `database-architect`, `security-engineer`, `observability-engineer`, `disaster-recovery-planner`

Produces:
- Service mapping (compute, database, storage, CDN, DNS)
- Database strategy (RDS config, backups, migrations, connection pooling)
- Security posture (IAM, VPC, encryption, compliance controls)
- Observability stack (logging, metrics, alerting, dashboards)
- Scaling strategy (auto-scaling, per-dimension)
- Disaster recovery plan (RTO/RPO, backup verification, multi-region if needed)
- **Cost estimate** with itemized breakdown

**User approval gate**: Present full architecture + cost estimate, require explicit `y`

### Phase 3: Foundation Provisioning
**Agent**: `iac-engineer`
- Terraform state backend (S3 + DynamoDB lock, encrypted)
- VPC & networking (subnets, security groups, NAT gateway)
- IAM foundation (roles, policies, least-privilege)
- AWS Secrets Manager (for production secrets)
- Observability infrastructure (CloudWatch Log Groups, SNS topics)
- Creates `.env.example` for local development
- Generates CLI install script (aws-cli, terraform)

### Phase 4: Application Infrastructure (Parallel)
**Agents**: `iac-engineer`, `cicd-engineer`, `environment-architect`

**IaC Engineer**:
- Compute (EC2/ECS/Lambda based on archetype)
- Database (RDS with automated backups, read replicas if needed)
- Storage (S3 buckets, EBS volumes)
- Load balancer, target groups, health checks
- DNS (Route 53 hosted zone)
- SSL (ACM certificate with DNS validation)
- CDN (CloudFront if applicable)

**CI/CD Engineer**:
- GitHub Actions workflows (build/test/deploy with rollback)
- Blue/green deployment strategy
- Automated rollback triggers (health check failures)
- Review app workflow (PR-based ephemeral environments)

**Environment Architect**:
- Multi-environment setup (dev, staging, prod)
- Secrets per environment (Secrets Manager structure)
- Environment promotion workflow

### Phase 5: Pre-Deploy Validation
**Agents**: `deployment-executor`, `security-engineer`, `cost-optimizer`
- Validates secrets are populated in Secrets Manager
- Installs cloud CLI tools (aws-cli, terraform)
- Runs `terraform plan` (dry-run)
- Security baseline scan (IAM policy lint, security group audit)
- Cost validation (terraform plan vs Phase 2 estimate)
- Creates deployment checkpoint (git commit SHA, terraform state backup)

**User approval gate**: Show terraform plan output + final cost check, require explicit `y`

### Phase 6: Deploy
**Agent**: `deployment-executor`
- IaC apply (`terraform apply` with progress reporting)
- Database schema migration (Flyway/Alembic/Prisma if applicable)
- Application code deployment (ECS task update, Lambda deployment, EC2 push)
- Health check wait (timeout after N minutes)
- Traffic routing (blue/green cutover)
- Auto-rollback on failure (if health checks fail)

### Phase 7: Verification (Parallel)
**Agents**: `verification-engineer`, `observability-engineer`, `security-engineer`
- Health check endpoints (application /health, database connectivity)
- Smoke tests (critical user paths)
- Performance baselines (latency p50/p95/p99, throughput)
- Security scan (open ports, SSL config, HTTP headers)
- Log/metrics validation (are logs/metrics flowing to CloudWatch?)
- Alert validation (trigger test alert)

### Phase 8: Handoff (Parallel)
**Agents**: `docs-writer`, `team-provisioner`, `cost-optimizer`

Produces:
- Architecture diagram (Mermaid)
- Deployment runbook (step-by-step manual deployment)
- Rollback procedures (automated + manual)
- Monitoring/alerting dashboard links
- Ongoing maintenance guide (log rotation, patching, right-sizing)
- Cost optimization recommendations (reserved instances, idle resource detection)
- Team access provisioning (IAM users, on-call rotations if multi-person team)
- Incident response runbooks (database down, high latency, DDoS, security incident)

## Supported Archetypes (v1)

### 1. Static Site
**Tech**: React, Vue, Angular SPA
**AWS Services**: S3, CloudFront, Route 53, ACM
**CI/CD**: Build → S3 sync → CloudFront invalidation

### 2. Serverless API
**Tech**: Node/Python Lambda + API Gateway
**AWS Services**: Lambda, API Gateway, DynamoDB or RDS Proxy, CloudWatch
**CI/CD**: Zip → Lambda update

### 3. Containerized Web App
**Tech**: Docker → ECS Fargate
**AWS Services**: ECR, ECS, RDS, ALB, CloudWatch
**CI/CD**: Build → ECR push → ECS rolling update

### 4. Traditional Monolith
**Tech**: Rails/Django/Express on EC2
**AWS Services**: EC2 Auto Scaling Group, RDS, ELB, CloudWatch
**CI/CD**: Deploy via SSH + systemd restart

## Key Design Principles

1. **IaC-first**: No manual console clicks, everything in Terraform
2. **Security by design**: IAM least-privilege, VPC isolation, Secrets Manager for production
3. **Observability from day 1**: CloudWatch logs/metrics/alerts provisioned before first deploy
4. **Cost-aware**: Estimates before provisioning, optimizes for budget constraint
5. **Automated rollback**: Health check failures trigger auto-rollback without human intervention
6. **User approval gates**: Architecture/cost at Phase 2, terraform plan at Phase 5
7. **Production secrets != .env**: `.env.example` for local dev, Secrets Manager for prod
8. **Disaster recovery planning**: RTO/RPO, backup verification, incident response runbooks

## Safety Constraints

- **Never** deploy to production with `.env` files (must use AWS Secrets Manager)
- **Never** provision infrastructure without user approval at Phase 2 and Phase 5
- **Never** skip security baseline (IAM least-privilege, encryption, VPC isolation)
- **Always** create Terraform state backend before provisioning any infrastructure
- **Always** run `terraform plan` before `terraform apply`
- **Always** create deployment checkpoint before Phase 6
- **Always** include automated rollback in CI/CD workflows

## State Management

All deployment state lives in:
- **`.deploy-architect/`** - Local working directory (gitignored)
  - `requirements.json` - Phase 1 requirements
  - `architecture.json` - Phase 2 architecture design
  - `cost-estimate.json` - Phase 2 cost breakdown
  - `terraform-plan.txt` - Phase 5 terraform plan output
  - `checkpoint.json` - Deployment checkpoint (git SHA, terraform state backup location)
  
- **AWS S3** - Terraform state backend (provisioned in Phase 3)
  - `<project>-tfstate` bucket with versioning and encryption
  - DynamoDB table for state locking

## Out of Scope (v1)

- Multi-cloud (Azure, GCP) - AWS only
- Advanced archetypes (microservices, JAMstack, ML inference endpoints)
- Canary deployments (only blue/green for v1)
- Brownfield migrations (Heroku → AWS, on-prem → cloud)
- Third-party observability (Datadog, New Relic, Prometheus)
- GitLab CI, CircleCI (only GitHub Actions)

## Example Session

```
User: /deploy-architect --budget=300

Phase 0: Discovery & Classification
├─ Detected: Node.js Express API + React frontend + PostgreSQL
├─ Classification: Containerized Web App (ECS)
└─ Current state: No deployment (greenfield)

Phase 1: Requirements Consultation
├─ Budget: $300/month (hard cap)
├─ Traffic: ~1000 req/min peak, steady pattern
├─ Region: us-east-1 (no compliance requirements)
├─ SLA: 99.9% uptime acceptable
├─ Team: Solo developer
└─ Downtime tolerance: 2 minutes acceptable

Phase 2: Architecture Design
[parallel: cloud-architect + database-architect + security-engineer + observability-engineer + disaster-recovery-planner]

Proposed Architecture:
├─ Compute: ECS Fargate (2 tasks, t3.small equivalent)
├─ Database: RDS PostgreSQL (db.t3.micro, automated backups)
├─ Load Balancer: Application Load Balancer
├─ DNS: Route 53 hosted zone
├─ SSL: ACM certificate (auto-renewal)
├─ Secrets: AWS Secrets Manager
├─ Observability: CloudWatch Logs + Metrics + Alarms → SNS
└─ Disaster Recovery: Daily automated backups, 7-day retention, RTO 30min/RPO 1hr

Estimated Monthly Cost: $287
├─ ECS Fargate: $60 (2 tasks × 0.25 vCPU × 0.5 GB)
├─ RDS PostgreSQL: $15 (db.t3.micro)
├─ Application Load Balancer: $18
├─ Data Transfer: $10 (estimated)
├─ S3/CloudWatch/Other: $4
└─ Buffer (10%): $28

Approve this architecture? (y/n):
```

## Agent Descriptions

See individual agent files in `agents/` directory for detailed prompts and responsibilities.

## Execution

When invoked, this skill:
1. Reads the orchestration logic from this file
2. Dispatches agents according to the phase flow
3. Uses parallel agent dispatch where independence exists (Phases 2, 4, 7, 8)
4. Blocks at user approval gates (Phase 2, Phase 5)
5. Creates rollback checkpoints before expensive operations
6. Writes all state to `.deploy-architect/` (gitignored)
7. Produces final handoff documentation in Phase 8

The orchestrator delegates ALL domain-specific work to specialized agents. It never duplicates analysis, architecture design, or IaC writing itself.
