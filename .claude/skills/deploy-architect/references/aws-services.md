# AWS Service Reference

Quick reference for AWS service selection by use case.

## Compute

### ECS Fargate
**Use for**: Containerized applications, microservices
**Pros**: No server management, pay-per-use, auto-scaling
**Cons**: More expensive than EC2, cold start delay
**Cost**: ~$0.04/vCPU-hour + $0.004/GB-hour

### EC2
**Use for**: Traditional applications, VMs, full control
**Pros**: Cheapest compute, reserved instance discounts
**Cons**: Server management, patching, capacity planning
**Cost**: t3.small ~$15/month, t3.medium ~$30/month

### Lambda
**Use for**: Event-driven, API backends, automation
**Pros**: Zero server management, scales to zero, pay-per-request
**Cons**: 15-minute timeout, cold starts, stateless only
**Cost**: $0.20/1M requests + $0.0000166667/GB-sec

### EKS (Out of scope for v1)
**Use for**: Kubernetes workloads, complex orchestration
**Pros**: Industry-standard, advanced scheduling
**Cons**: Complex, expensive ($73/month control plane + nodes)

## Database

### RDS PostgreSQL
**Use for**: Relational data, ACID transactions, complex queries
**Pros**: Managed service, automated backups, read replicas
**Cons**: More expensive than self-hosted
**Cost**: db.t3.micro ~$13/month, db.t3.small ~$26/month

### RDS MySQL
**Use for**: Relational data, MySQL compatibility
**Pros**: Same as PostgreSQL, wider ecosystem
**Cons**: Less modern features than PostgreSQL
**Cost**: Same as PostgreSQL

### Aurora PostgreSQL/MySQL
**Use for**: High-scale relational workloads
**Pros**: 5x faster than RDS, 15 read replicas, auto-scaling storage
**Cons**: 2x cost of RDS
**Cost**: ~$50/month minimum

### DynamoDB
**Use for**: Key-value, simple queries, serverless workloads
**Pros**: Infinite scale, pay-per-request, no capacity planning
**Cons**: No joins, limited query patterns, learning curve
**Cost**: $1.25/million writes, $0.25/million reads

### Aurora Serverless v2
**Use for**: Variable traffic SQL workloads
**Pros**: Auto-scales, pay-per-use, SQL compatibility
**Cons**: Expensive ($43/month minimum)
**Cost**: $0.12/ACU-hour, min 0.5 ACU

## Cache

### ElastiCache Redis
**Use for**: Session storage, caching, pub/sub
**Pros**: Managed Redis, high performance
**Cons**: Not HIPAA-eligible (standard), expensive
**Cost**: cache.t3.micro ~$12/month

### DynamoDB DAX
**Use for**: DynamoDB caching, HIPAA workloads
**Pros**: HIPAA-eligible, microsecond latency
**Cons**: DynamoDB-only, more expensive
**Cost**: ~$40/month minimum

## Storage

### S3
**Use for**: File uploads, static assets, backups
**Pros**: Infinite scale, cheap, durable (11 9's)
**Cons**: Not a filesystem (eventual consistency)
**Cost**: $0.023/GB/month

### EBS
**Use for**: EC2 block storage, databases
**Pros**: Low latency, snapshots
**Cons**: Single-AZ, max 64TB per volume
**Cost**: gp3 $0.08/GB/month

### EFS (Out of scope for v1)
**Use for**: Shared filesystem across instances
**Pros**: Multi-AZ, scalable
**Cons**: Expensive ($0.30/GB/month)

## Networking

### VPC
**Use for**: Network isolation (always)
**Pros**: Security, private subnets
**Cons**: Complexity (subnets, route tables, NAT)
**Cost**: Free

### NAT Gateway
**Use for**: Private subnet internet access
**Pros**: Managed, auto-scaling
**Cons**: Expensive
**Cost**: $0.045/hour = $33/month + $0.045/GB

### Application Load Balancer
**Use for**: HTTP/HTTPS traffic, microservices
**Pros**: Layer 7 routing, SSL termination, health checks
**Cons**: More expensive than NLB
**Cost**: $0.0225/hour = $16/month

### Network Load Balancer
**Use for**: TCP/UDP traffic, ultra-low latency
**Pros**: Layer 4, lower latency
**Cons**: No SSL termination
**Cost**: $0.0225/hour = $16/month

### CloudFront
**Use for**: CDN, global distribution
**Pros**: Edge caching, DDoS protection
**Cons**: Complex invalidation
**Cost**: $0.085/GB + $0.0075/10K requests

## DNS & SSL

### Route 53
**Use for**: DNS hosting
**Pros**: Reliable, geo-routing, health checks
**Cons**: Not the cheapest
**Cost**: $0.50/hosted zone + $0.40/1M queries

### ACM (AWS Certificate Manager)
**Use for**: SSL/TLS certificates
**Pros**: Free, auto-renewal, wildcard support
**Cons**: AWS-only (can't export private key)
**Cost**: Free

## Secrets

### Secrets Manager
**Use for**: Production secrets, API keys
**Pros**: Rotation, encryption, audit logging
**Cons**: Expensive for many secrets
**Cost**: $0.40/secret/month + $0.05/10K calls

### Parameter Store
**Use for**: Configuration, non-sensitive data
**Pros**: Cheaper than Secrets Manager
**Cons**: No automatic rotation
**Cost**: Free (standard), $0.05/parameter/month (advanced)

### KMS
**Use for**: Encryption keys
**Pros**: FIPS 140-2 validated, audit trail
**Cons**: Adds complexity
**Cost**: $1/key/month + $0.03/10K requests

## Observability

### CloudWatch Logs
**Use for**: Application logs
**Pros**: Native integration, simple
**Cons**: Expensive at scale
**Cost**: $0.50/GB ingested + $0.03/GB/month storage

### CloudWatch Metrics
**Use for**: System metrics, custom metrics
**Pros**: Native integration, dashboards
**Cons**: Limited retention
**Cost**: $0.30/metric/month

### CloudWatch Alarms
**Use for**: Alerting on metrics
**Pros**: SNS integration, simple
**Cons**: Basic conditions only
**Cost**: $0.10/alarm/month

### X-Ray (Out of scope for v1)
**Use for**: Distributed tracing
**Pros**: Request-level visibility
**Cons**: Requires instrumentation
**Cost**: $5/1M traces + $0.50/1M retrieved

## CI/CD

### ECR (Elastic Container Registry)
**Use for**: Docker image storage
**Pros**: Integrated with ECS, image scanning
**Cons**: More expensive than Docker Hub
**Cost**: $0.10/GB/month

### CodePipeline (Out of scope for v1, using GitHub Actions)
**Use for**: CI/CD orchestration
**Pros**: Native AWS integration
**Cons**: Limited features vs GitHub Actions
**Cost**: $1/pipeline/month

## Security

### IAM
**Use for**: Access control (always)
**Pros**: Fine-grained permissions, free
**Cons**: Complex policy language
**Cost**: Free

### CloudTrail
**Use for**: Audit logging
**Pros**: Records all API calls
**Cons**: S3 storage costs
**Cost**: First trail free, $2/100K events

### GuardDuty
**Use for**: Threat detection
**Pros**: ML-powered anomaly detection
**Cons**: Expensive
**Cost**: $5-10/month minimum

### WAF (Web Application Firewall)
**Use for**: Layer 7 protection, rate limiting
**Pros**: Protects against OWASP top 10
**Cons**: Expensive
**Cost**: $5/month + $1/rule + $0.60/1M requests

### Shield Standard
**Use for**: DDoS protection
**Pros**: Free with ALB/CloudFront
**Cons**: Limited protection (layer 3/4 only)
**Cost**: Free

### Shield Advanced
**Use for**: Enterprise DDoS protection
**Pros**: 24/7 DRT, cost protection
**Cons**: Very expensive
**Cost**: $3,000/month

## Architecture Patterns by Archetype

### Static Site
```
Internet → Route 53 → CloudFront → S3
Cost: $8-23/month
```

### Serverless API
```
Internet → Route 53 → API Gateway → Lambda → DynamoDB
Cost: $20-100/month
```

### Containerized Web App
```
Internet → Route 53 → ALB → ECS Fargate → RDS/ElastiCache
                                       ↓
                                      S3
Cost: $130-500/month
```

### Traditional Monolith
```
Internet → Route 53 → ELB → EC2 Auto Scaling Group → RDS
Cost: $100-300/month
```

## Service Selection Decision Tree

### Need to run code?
- **YES** → Go to compute decision
- **NO** → Static site (S3 + CloudFront)

### Compute decision:
- **Containers?** → ECS Fargate
- **Serverless-friendly?** → Lambda
- **Need VMs?** → EC2

### Database decision:
- **Relational (SQL)?** → RDS PostgreSQL/MySQL
- **Key-value only?** → DynamoDB
- **Variable traffic + SQL?** → Aurora Serverless v2
- **Need caching?** → ElastiCache Redis (or DynamoDB DAX for HIPAA)

### Load balancer decision:
- **HTTP/HTTPS?** → Application Load Balancer
- **TCP/UDP?** → Network Load Balancer
- **Static site?** → CloudFront only (no load balancer)

## Multi-AZ vs Single-AZ

### Single-AZ (99.9% SLA)
- One availability zone
- Database: single instance
- NAT Gateway: one
- Cost: baseline

### Multi-AZ (99.99% SLA)
- Two+ availability zones
- Database: primary + standby (auto-failover)
- NAT Gateway: one per AZ
- Cost: +50-100% (varies by service)

**Rule of thumb**: Multi-AZ adds $50-100/month for typical web app

## Reserved Instances vs On-Demand

### On-Demand
- **Use for**: Variable workloads, dev/staging, first 6 months
- **Pros**: No commitment, flexibility
- **Cons**: Most expensive
- **Cost**: 100% (baseline)

### Reserved Instances (1-year)
- **Use for**: Predictable production workloads
- **Pros**: 30-40% discount
- **Cons**: 1-year commitment
- **Cost**: 60-70% of on-demand

### Reserved Instances (3-year)
- **Use for**: Stable long-term workloads
- **Pros**: 50-60% discount
- **Cons**: 3-year commitment
- **Cost**: 40-50% of on-demand

**Recommendation**: Start with on-demand, switch to 1-year reserved after 3-6 months if traffic is stable

## Compliance Service Eligibility

### HIPAA-Eligible Services
- ✅ RDS (with encryption)
- ✅ DynamoDB
- ✅ S3 (with encryption)
- ✅ ECS Fargate
- ✅ Lambda
- ✅ CloudWatch
- ❌ ElastiCache Redis (standard, check encryption in-transit for eligibility)
- ❌ Redshift (not eligible)

### GDPR Requirements
- Data residency: Use EU regions (eu-west-1, eu-central-1)
- DPA: Automatic for EU customers
- Right to erasure: Application-level (design database for user deletion)

### SOC2 Requirements
- CloudTrail: Audit logging
- Encryption: At-rest and in-transit
- Access controls: MFA, IAM policies
- Monitoring: CloudWatch alarms

## Cost Optimization Checklist

1. **Right-size instances**: Start small (t3.micro), scale up as needed
2. **Single-AZ for non-prod**: Dev/staging don't need multi-AZ
3. **Reserved instances**: After 3-6 months, commit to 1-year reserved
4. **S3 Lifecycle**: Move old data to Glacier (90% cheaper)
5. **CloudWatch Logs retention**: 7-30 days, not indefinite
6. **NAT Gateway**: Expensive ($33/month), consider NAT instance for dev
7. **ALB**: Share one ALB across multiple services (host-based routing)
8. **Data transfer**: Keep traffic within same region/AZ
9. **Idle resources**: Shut down dev/staging at night (50% savings)
10. **Spot instances**: For non-critical batch workloads (70-90% discount)
