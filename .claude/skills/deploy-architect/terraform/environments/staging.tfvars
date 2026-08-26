# Staging Environment Configuration
# Production-like with slightly reduced resources

project_name = "myapp"
environment  = "staging"
aws_region   = "us-east-1"

# Deployment archetype (set by classification)
archetype = "containerized-web-app"

# Multi-AZ for production parity testing
multi_az           = true
enable_nat_gateway = true

# Small to medium resources
task_cpu            = 512
task_memory         = 1024
desired_count       = 2
enable_autoscaling  = true
autoscaling_min_capacity = 2
autoscaling_max_capacity = 4
enable_https        = true

# Database: Small production-class instance
db_instance_class        = "db.t3.small"
db_allocated_storage     = 50
db_multi_az              = true
db_backup_retention_days = 7
db_name                  = "appdb"
db_username              = "admin"
# db_password: Set via environment variable

# Redis: Small with replica
enable_redis                  = true
redis_node_type               = "cache.t3.small"
redis_snapshot_retention_days = 3

# Moderate log retention
log_retention_days = 7

# Monitoring with email alerts
alarm_emails              = ["staging-alerts@example.com"]
enable_container_insights = true

# GitHub CI/CD
enable_github_oidc = true
github_repo        = "myorg/myapp"

# Some deletion protection
enable_deletion_protection = true

# Estimated cost: ~$150-180/month
