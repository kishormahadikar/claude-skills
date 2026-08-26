# Development Environment Configuration
# Cost-optimized, single-AZ, can be shutdown after hours

project_name = "myapp"
environment  = "dev"
aws_region   = "us-east-1"

# Deployment archetype (set by classification)
archetype = "containerized-web-app"

# Development: Single-AZ for cost savings
multi_az           = false
enable_nat_gateway = true

# Small resources for development
task_cpu            = 256
task_memory         = 512
desired_count       = 1
enable_autoscaling  = false
enable_https        = false

# Database: Smallest free-tier eligible
db_instance_class        = "db.t3.micro"
db_allocated_storage     = 20
db_backup_retention_days = 3
db_name                  = "appdb"
db_username              = "admin"
# db_password: Set via environment variable

# Redis: Optional in dev
enable_redis                  = false
redis_node_type               = "cache.t3.micro"
redis_snapshot_retention_days = 1

# Short log retention
log_retention_days = 3

# Minimal monitoring
alarm_emails              = ["dev-team@example.com"]
enable_container_insights = false

# GitHub CI/CD
enable_github_oidc = true
github_repo        = "myorg/myapp"

# No deletion protection (easy to tear down)
enable_deletion_protection = false

# Estimated cost: ~$45/month
