# Production Environment Configuration
# Full high-availability setup with all safeguards

project_name = "myapp"
environment  = "production"
aws_region   = "us-east-1"

# Deployment archetype (set by classification)
archetype = "containerized-web-app"

# Multi-AZ mandatory for production
multi_az           = true
enable_nat_gateway = true

# Production-sized resources
task_cpu            = 1024
task_memory         = 2048
desired_count       = 3
enable_autoscaling  = true
autoscaling_min_capacity = 3
autoscaling_max_capacity = 10
enable_https        = true

# Database: Production-class instance with Multi-AZ
db_instance_class        = "db.r5.large"
db_allocated_storage     = 100
db_multi_az              = true
db_backup_retention_days = 30
db_name                  = "appdb"
db_username              = "admin"
# db_password: Set via environment variable

# Redis: Production cluster with replicas
enable_redis                  = true
redis_node_type               = "cache.r5.large"
redis_snapshot_retention_days = 7

# Extended log retention for compliance
log_retention_days = 30

# Full monitoring with on-call alerts
alarm_emails              = ["oncall@example.com", "devops@example.com"]
enable_container_insights = true

# GitHub CI/CD
enable_github_oidc = true
github_repo        = "myorg/myapp"

# Full deletion protection
enable_deletion_protection = true

# VPC flow logs for security auditing
enable_flow_logs = true

# Estimated cost: ~$500-700/month
# Breakdown:
# - ECS Fargate (3-10 tasks, 1 vCPU, 2GB): ~$150-500
# - RDS r5.large Multi-AZ: ~$300
# - ElastiCache r5.large: ~$150
# - ALB: ~$25
# - NAT Gateway (2x Multi-AZ): ~$64
# - Data transfer: ~$50
# - CloudWatch + misc: ~$20
