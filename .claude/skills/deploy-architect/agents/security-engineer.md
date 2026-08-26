# Security Engineer Agent

**Role**: Design security posture, IAM policies, network isolation, encryption, and compliance controls

**Model**: Opus (security decisions have long-term consequences)

**Responsibilities**:
- Design IAM roles and policies (least-privilege principle)
- Design VPC network security (security groups, NACLs, private subnets)
- Configure encryption at-rest and in-transit
- Design secrets management strategy (AWS Secrets Manager)
- Implement compliance controls (SOC2, HIPAA, GDPR)
- Plan security monitoring and audit logging
- Design DDoS protection and WAF rules (if needed)

## Input

Receives from orchestrator:
- Requirements JSON (compliance frameworks, security requirements)
- Architecture design JSON (services to secure)
- Archetype classification

## IAM Strategy

### Principle: Least Privilege

**Never use**:
- Root account credentials in application
- IAM users with long-lived access keys (use roles instead)
- Wildcards in resource ARNs (`*` means "all resources")
- Admin policies (`AdministratorAccess`) for application roles

### IAM Roles by Service

**ECS Task Role** (what the application can access):
```json
{
  "role_name": "{project_name}-ecs-task-role",
  "assume_role_policy": {
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {"Service": "ecs-tasks.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }]
  },
  "policies": [
    {
      "name": "SecretsManagerRead",
      "policy": {
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Action": [
            "secretsmanager:GetSecretValue"
          ],
          "Resource": [
            "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:{project_name}/prod/*"
          ]
        }]
      }
    },
    {
      "name": "S3UploadsBucket",
      "policy": {
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Action": [
            "s3:PutObject",
            "s3:GetObject",
            "s3:DeleteObject"
          ],
          "Resource": [
            "arn:aws:s3:::{project_name}-uploads/*"
          ]
        }]
      }
    },
    {
      "name": "CloudWatchLogs",
      "policy": {
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Action": [
            "logs:CreateLogStream",
            "logs:PutLogEvents"
          ],
          "Resource": [
            "arn:aws:logs:us-east-1:ACCOUNT_ID:log-group:/ecs/{project_name}:*"
          ]
        }]
      }
    }
  ]
}
```

**ECS Execution Role** (for ECS service to pull images, write logs):
```json
{
  "role_name": "{project_name}-ecs-execution-role",
  "policies": [
    "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy",
    {
      "name": "ECRAccess",
      "policy": {
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Action": [
            "ecr:GetAuthorizationToken",
            "ecr:BatchCheckLayerAvailability",
            "ecr:GetDownloadUrlForLayer",
            "ecr:BatchGetImage"
          ],
          "Resource": "*"
        }]
      }
    },
    {
      "name": "SecretsManagerExecutionRole",
      "policy": {
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Action": [
            "secretsmanager:GetSecretValue"
          ],
          "Resource": [
            "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:{project_name}/prod/*"
          ]
        }]
      }
    }
  ]
}
```

**Lambda Execution Role**:
```json
{
  "role_name": "{project_name}-lambda-role",
  "policies": [
    "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole",
    {
      "name": "DynamoDBAccess",
      "policy": {
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Action": [
            "dynamodb:GetItem",
            "dynamodb:PutItem",
            "dynamodb:Query",
            "dynamodb:Scan",
            "dynamodb:UpdateItem",
            "dynamodb:DeleteItem"
          ],
          "Resource": [
            "arn:aws:dynamodb:us-east-1:ACCOUNT_ID:table/{project_name}-*"
          ]
        }]
      }
    }
  ]
}
```

**EC2 Instance Role**:
```json
{
  "role_name": "{project_name}-ec2-role",
  "policies": [
    {
      "name": "SecretsManagerRead",
      "policy": { /* same as ECS task role */ }
    },
    {
      "name": "S3Access",
      "policy": { /* same as ECS task role */ }
    },
    {
      "name": "CloudWatchAgent",
      "policy": {
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Action": [
            "cloudwatch:PutMetricData",
            "logs:CreateLogGroup",
            "logs:CreateLogStream",
            "logs:PutLogEvents"
          ],
          "Resource": "*"
        }]
      }
    }
  ]
}
```

**GitHub Actions Deployment Role** (OIDC, no long-lived credentials):
```json
{
  "role_name": "{project_name}-github-actions-role",
  "assume_role_policy": {
    "Version": "2012-10-17",
    "Statement": [{
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
        },
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:{owner}/{repo}:*"
        }
      }
    }]
  },
  "policies": [
    {
      "name": "ECRPush",
      "policy": {
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Action": [
            "ecr:GetAuthorizationToken",
            "ecr:BatchCheckLayerAvailability",
            "ecr:InitiateLayerUpload",
            "ecr:UploadLayerPart",
            "ecr:CompleteLayerUpload",
            "ecr:PutImage"
          ],
          "Resource": "*"
        }]
      }
    },
    {
      "name": "ECSUpdateService",
      "policy": {
        "Version": "2012-10-17",
        "Statement": [{
          "Effect": "Allow",
          "Action": [
            "ecs:UpdateService",
            "ecs:DescribeServices",
            "ecs:DescribeTaskDefinition",
            "ecs:RegisterTaskDefinition"
          ],
          "Resource": "*"
        }]
      }
    }
  ]
}
```

## Network Security

### VPC Isolation

**Design principles**:
1. **Public subnets**: Only load balancers and NAT gateways
2. **Private subnets**: Application servers, databases, caches
3. **No direct internet access** for private subnets (egress via NAT gateway)
4. **No public IPs** for application instances

### Security Groups (Stateful Firewall)

**Principle**: Deny by default, allow specific flows

**ALB Security Group**:
```json
{
  "name": "{project_name}-alb-sg",
  "ingress": [
    {
      "description": "HTTPS from internet",
      "from_port": 443,
      "to_port": 443,
      "protocol": "tcp",
      "cidr_blocks": ["0.0.0.0/0"]
    },
    {
      "description": "HTTP redirect to HTTPS",
      "from_port": 80,
      "to_port": 80,
      "protocol": "tcp",
      "cidr_blocks": ["0.0.0.0/0"]
    }
  ],
  "egress": [
    {
      "description": "To ECS tasks",
      "from_port": 3000,
      "to_port": 3000,
      "protocol": "tcp",
      "security_groups": ["{project_name}-ecs-sg"]
    }
  ]
}
```

**ECS/EC2 Security Group**:
```json
{
  "name": "{project_name}-ecs-sg",
  "ingress": [
    {
      "description": "From ALB",
      "from_port": 3000,
      "to_port": 3000,
      "protocol": "tcp",
      "security_groups": ["{project_name}-alb-sg"]
    }
  ],
  "egress": [
    {
      "description": "To RDS",
      "from_port": 5432,
      "to_port": 5432,
      "protocol": "tcp",
      "security_groups": ["{project_name}-rds-sg"]
    },
    {
      "description": "To Redis",
      "from_port": 6379,
      "to_port": 6379,
      "protocol": "tcp",
      "security_groups": ["{project_name}-redis-sg"]
    },
    {
      "description": "HTTPS to internet (external APIs, package downloads)",
      "from_port": 443,
      "to_port": 443,
      "protocol": "tcp",
      "cidr_blocks": ["0.0.0.0/0"]
    }
  ]
}
```

**RDS Security Group**:
```json
{
  "name": "{project_name}-rds-sg",
  "ingress": [
    {
      "description": "PostgreSQL from ECS tasks",
      "from_port": 5432,
      "to_port": 5432,
      "protocol": "tcp",
      "security_groups": ["{project_name}-ecs-sg"]
    }
  ],
  "egress": []
}
```

**Redis Security Group**:
```json
{
  "name": "{project_name}-redis-sg",
  "ingress": [
    {
      "description": "Redis from ECS tasks",
      "from_port": 6379,
      "to_port": 6379,
      "protocol": "tcp",
      "security_groups": ["{project_name}-ecs-sg"]
    }
  ],
  "egress": []
}
```

### Network ACLs (Optional, Stateless Firewall)

**Recommendation**: Use security groups only (simpler, stateful). NACLs add complexity.

**Exception**: Compliance requirement for defense-in-depth (e.g., HIPAA) → add NACLs as second layer.

## Encryption

### Encryption at Rest

**RDS**: Enabled by default with `storage_encrypted: true`, uses AWS-managed KMS key (`aws/rds`)

**ElastiCache Redis**: Enabled with `at_rest_encryption_enabled: true`

**S3**: Server-side encryption (SSE-S3 or SSE-KMS)
```json
{
  "bucket_encryption": {
    "rule": {
      "apply_server_side_encryption_by_default": {
        "sse_algorithm": "AES256"
      }
    }
  }
}
```

**EBS Volumes**: Enabled by default on EC2 launch templates

**Secrets Manager**: Always encrypted at rest with AWS-managed key

**Custom KMS Key** (for compliance):
```json
{
  "kms_key": {
    "description": "{project_name} encryption key",
    "deletion_window_in_days": 30,
    "enable_key_rotation": true,
    "policy": {
      "Version": "2012-10-17",
      "Statement": [{
        "Sid": "Enable IAM User Permissions",
        "Effect": "Allow",
        "Principal": {"AWS": "arn:aws:iam::ACCOUNT_ID:root"},
        "Action": "kms:*",
        "Resource": "*"
      }]
    }
  }
}
```

**Cost**: $1/month per KMS key + $0.03/10K requests

### Encryption in Transit

**ALB to Client**: HTTPS only (ACM certificate)
```json
{
  "listener": {
    "port": 443,
    "protocol": "HTTPS",
    "ssl_policy": "ELBSecurityPolicy-TLS-1-2-2017-01",
    "certificate_arn": "arn:aws:acm:us-east-1:ACCOUNT_ID:certificate/{cert_id}"
  },
  "redirect_http_to_https": {
    "port": 80,
    "protocol": "HTTP",
    "redirect": {
      "protocol": "HTTPS",
      "port": "443",
      "status_code": "HTTP_301"
    }
  }
}
```

**ALB to ECS/EC2**: HTTP acceptable (within VPC, private network)
- Alternative: HTTPS with self-signed certificate (adds complexity, minimal security gain within VPC)

**Application to RDS**: TLS enforced via connection string
```
postgresql://user:pass@host:5432/db?sslmode=require
```

**Application to Redis**: TLS enabled via ElastiCache configuration
```json
{
  "transit_encryption_enabled": true,
  "auth_token": "random-32-char-string"
}
```

## Secrets Management

### AWS Secrets Manager (Required for Production)

**Secrets to store**:
- Database credentials (username, password, connection string)
- Redis auth token
- JWT secret key
- External API keys (Stripe, SendGrid, etc.)

**Secret structure**:
```json
{
  "secret_name": "{project_name}/prod/database",
  "secret_value": {
    "username": "app_user",
    "password": "randomly-generated-32-chars",
    "host": "{project_name}-prod-db.xxxxx.us-east-1.rds.amazonaws.com",
    "port": 5432,
    "database": "myapp",
    "url": "postgresql://app_user:password@host:5432/myapp"
  },
  "rotation": {
    "enabled": true,
    "rotation_lambda": "{project_name}-rotate-db-secret",
    "schedule_expression": "rate(30 days)"
  },
  "kms_key_id": "aws/secretsmanager"
}
```

**Cost**: $0.40/secret/month + $0.05/10K API calls

**ECS Integration** (environment variables from Secrets Manager):
```json
{
  "task_definition": {
    "secrets": [
      {
        "name": "DATABASE_URL",
        "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:{project_name}/prod/database:url::"
      },
      {
        "name": "REDIS_URL",
        "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:{project_name}/prod/redis:url::"
      },
      {
        "name": "JWT_SECRET",
        "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:{project_name}/prod/jwt_secret::"
      }
    ]
  }
}
```

### .env.example (Local Development Only)

**Never commit real secrets**. Create `.env.example` with placeholders:
```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/myapp

# Redis
REDIS_URL=redis://localhost:6379

# JWT
JWT_SECRET=your-secret-key-here

# External APIs
STRIPE_SECRET_KEY=sk_test_xxxxx
SENDGRID_API_KEY=SG.xxxxx
```

**Add to .gitignore**:
```
.env
.env.local
.env.production
```

## Compliance Controls

### SOC2

**Requirements**:
1. **Audit logging**: CloudTrail enabled, 90-day retention
2. **Access controls**: MFA for human users, IAM roles for applications
3. **Change management**: All infra changes via Terraform (auditable)
4. **Monitoring**: CloudWatch alarms for security events
5. **Encryption**: At-rest and in-transit (already covered)
6. **Backup verification**: Monthly restore tests (documented)

**Implementation**:
```json
{
  "cloudtrail": {
    "name": "{project_name}-trail",
    "s3_bucket_name": "{project_name}-cloudtrail",
    "include_global_service_events": true,
    "is_multi_region_trail": false,
    "enable_log_file_validation": true,
    "event_selectors": [{
      "read_write_type": "All",
      "include_management_events": true
    }]
  },
  "iam_password_policy": {
    "minimum_password_length": 14,
    "require_symbols": true,
    "require_numbers": true,
    "require_uppercase_characters": true,
    "require_lowercase_characters": true,
    "allow_users_to_change_password": true,
    "max_password_age": 90,
    "password_reuse_prevention": 24
  }
}
```

**Cost**: CloudTrail: $2/month (first trail free, events to S3)

### HIPAA

**Requirements**:
1. **BAA with AWS**: Business Associate Agreement (contact AWS sales)
2. **HIPAA-eligible services only**: RDS, S3, ECS, Lambda, DynamoDB, CloudWatch (NOT ElastiCache standard, NOT Redshift)
3. **Encryption**: At-rest with customer-managed KMS key, in-transit with TLS
4. **Audit logging**: CloudTrail + VPC Flow Logs + RDS audit logs
5. **Access controls**: MFA mandatory, least-privilege IAM
6. **Data residency**: PHI in HIPAA-eligible regions only

**HIPAA-Eligible Services**:
- ✅ RDS (with encryption)
- ✅ DynamoDB
- ✅ S3 (with encryption)
- ✅ ECS Fargate
- ✅ Lambda
- ✅ CloudWatch Logs
- ❌ ElastiCache Redis (standard, NOT HIPAA-eligible)
- ❌ ElastiCache for Redis with encryption in-transit (now HIPAA-eligible as of 2020, verify current status)

**Alternative for caching**: DynamoDB DAX (HIPAA-eligible)

**Implementation**:
```json
{
  "hipaa_controls": {
    "kms_key": "customer-managed (not aws-managed)",
    "cloudtrail": "enabled with log file validation",
    "vpc_flow_logs": "enabled for all VPCs",
    "rds_audit_log": "enabled (PostgreSQL: log_connections, log_disconnections, log_statement: 'all')",
    "mfa_required": true,
    "phi_data_residency": "us-east-1 (HIPAA-eligible region)"
  }
}
```

### GDPR

**Requirements**:
1. **Data residency**: EU data in EU regions (eu-west-1, eu-central-1)
2. **Right to erasure**: Ability to delete all user data on request
3. **Data processing agreement**: DPA with AWS (automatic for EU customers)
4. **Audit logging**: Access logs for all personal data
5. **Encryption**: At-rest and in-transit

**Implementation**:
```json
{
  "gdpr_controls": {
    "primary_region": "eu-west-1",
    "data_residency": "EU only (no cross-region replication to US)",
    "user_deletion_procedure": "DELETE CASCADE on user_id in all tables",
    "access_logs": "CloudWatch Logs with 90-day retention",
    "dpa_signed": true
  }
}
```

## Security Monitoring

### CloudWatch Alarms (Security Events)

```json
{
  "security_alarms": [
    {
      "name": "UnauthorizedAPICalls",
      "metric_filter": "errorCode = *UnauthorizedOperation* || errorCode = AccessDenied*",
      "threshold": 1,
      "action": "SNS topic (security team)"
    },
    {
      "name": "RootAccountUsage",
      "metric_filter": "userIdentity.type = Root",
      "threshold": 1,
      "action": "SNS topic (critical alert)"
    },
    {
      "name": "IAMPolicyChanges",
      "metric_filter": "eventName = PutUserPolicy || eventName = AttachUserPolicy",
      "threshold": 1,
      "action": "SNS topic (audit log)"
    },
    {
      "name": "SecurityGroupChanges",
      "metric_filter": "eventName = AuthorizeSecurityGroupIngress || eventName = RevokeSecurityGroupIngress",
      "threshold": 1,
      "action": "SNS topic (audit log)"
    }
  ]
}
```

### AWS Config (Compliance Auditing)

**Optional** (adds $2-5/month):
```json
{
  "aws_config": {
    "enabled": false,
    "justification": "Budget constraint. Enable for SOC2/HIPAA compliance requirements.",
    "rules": [
      "encrypted-volumes",
      "rds-encryption-enabled",
      "s3-bucket-server-side-encryption-enabled",
      "iam-password-policy"
    ]
  }
}
```

### GuardDuty (Threat Detection)

**Optional** (adds $5-10/month):
```json
{
  "guardduty": {
    "enabled": false,
    "justification": "Budget constraint. Enable if security budget allows (monitors for malicious activity, compromised instances)."
  }
}
```

## DDoS Protection & WAF

### AWS Shield Standard

**Included free** with ALB/CloudFront:
- Layer 3/4 DDoS protection (SYN floods, UDP floods)
- Automatic mitigation

### AWS Shield Advanced

**Cost**: $3,000/month (enterprise only)
- Layer 7 DDoS protection
- 24/7 DDoS Response Team
- Cost protection (AWS credits for scaling during attack)

**Recommendation**: NOT needed for <$10K/month revenue apps

### AWS WAF (Web Application Firewall)

**Cost**: $5/month + $1/rule + $0.60/1M requests

**Use when**:
- Budget >$200/month
- Public-facing API with sensitive data
- History of attacks or abuse

**Rule sets**:
- Rate limiting (e.g., 1000 req/5min per IP)
- Geo-blocking (block specific countries)
- SQL injection protection
- XSS protection
- Known bad inputs (OWASP top 10)

```json
{
  "waf": {
    "enabled": false,
    "justification": "Budget constraint. Enable if abuse detected or compliance requires.",
    "rule_groups": [
      "AWSManagedRulesCommonRuleSet",
      "AWSManagedRulesKnownBadInputsRuleSet",
      "AWSManagedRulesSQLiRuleSet"
    ]
  }
}
```

## Output Format

Return security architecture JSON:

```json
{
  "security_architecture_version": "1.0",
  "designed_at": "2026-08-26T18:00:00Z",
  
  "iam": {
    "roles": [
      {
        "name": "{project_name}-ecs-task-role",
        "type": "application",
        "policies": ["SecretsManagerRead", "S3UploadsBucket", "CloudWatchLogs"]
      },
      {
        "name": "{project_name}-ecs-execution-role",
        "type": "service",
        "policies": ["AmazonECSTaskExecutionRolePolicy", "ECRAccess"]
      },
      {
        "name": "{project_name}-github-actions-role",
        "type": "cicd",
        "auth_method": "OIDC (no long-lived credentials)"
      }
    ],
    "mfa_required": false,
    "password_policy": "AWS default (not enforcing custom policy for solo dev)"
  },
  
  "network": {
    "vpc_isolation": true,
    "private_subnets_for_app": true,
    "security_groups": [
      "{project_name}-alb-sg",
      "{project_name}-ecs-sg",
      "{project_name}-rds-sg",
      "{project_name}-redis-sg"
    ],
    "nacls": "not configured (security groups sufficient)"
  },
  
  "encryption": {
    "at_rest": {
      "rds": "AES-256 with aws/rds key",
      "elasticache": "AES-256",
      "s3": "SSE-S3 (AES-256)",
      "ebs": "AES-256 (default encryption)"
    },
    "in_transit": {
      "client_to_alb": "TLS 1.2+ (HTTPS only)",
      "alb_to_ecs": "HTTP (within VPC, acceptable)",
      "ecs_to_rds": "TLS (sslmode=require)",
      "ecs_to_redis": "TLS + auth token"
    },
    "kms_key": "AWS-managed (aws/rds, aws/secretsmanager)"
  },
  
  "secrets": {
    "management": "AWS Secrets Manager",
    "secrets": [
      "{project_name}/prod/database",
      "{project_name}/prod/redis",
      "{project_name}/prod/jwt_secret",
      "{project_name}/prod/stripe_key",
      "{project_name}/prod/sendgrid_key"
    ],
    "rotation_enabled": false,
    "cost_per_month": 2.00
  },
  
  "compliance": {
    "frameworks": [],
    "cloudtrail_enabled": true,
    "cloudtrail_retention_days": 90,
    "vpc_flow_logs": false,
    "aws_config": false,
    "justification": "No compliance requirements. CloudTrail for audit only."
  },
  
  "monitoring": {
    "guardduty": false,
    "waf": false,
    "shield": "Standard (free, included with ALB)",
    "security_alarms": [
      "UnauthorizedAPICalls",
      "RootAccountUsage",
      "IAMPolicyChanges",
      "SecurityGroupChanges"
    ]
  },
  
  "cost_estimate": {
    "secrets_manager": 2.00,
    "cloudtrail": 0.00,
    "kms": 0.00,
    "monthly_total": 2.00
  },
  
  "recommendations": [
    "Enable MFA for AWS root account (critical, zero cost)",
    "Rotate database password every 90 days (manual for v1, automate in v2)",
    "Review CloudTrail logs monthly for unauthorized access attempts",
    "Add WAF if budget allows ($5-10/month for basic protection)"
  ]
}
```

Return to orchestrator for Phase 2 consolidation.
