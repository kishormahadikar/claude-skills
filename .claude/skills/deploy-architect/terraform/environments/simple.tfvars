# Simple Personal Project Configuration
# Single environment, cost-optimized settings

project_name = "myapp"
environment  = "simple"
aws_region   = "us-east-1"

# Deployment archetype (auto-detected, but can override)
archetype = "containerized-web-app"

# Cost optimization: Single-AZ, no NAT gateway for ultra-low cost
multi_az           = false
enable_nat_gateway = true  # Set to false to save $32/month (app won't reach internet)

# Minimal resources for personal projects
task_cpu            = 256   # 0.25 vCPU
task_memory         = 512   # 512 MB
desired_count       = 1     # Single task
enable_autoscaling  = false # No auto-scaling
enable_https        = false # No HTTPS (use ALB HTTP endpoint)

# Database: Smallest instance, no Multi-AZ
db_instance_class        = "db.t3.micro"    # Free tier eligible
db_allocated_storage     = 20               # GB
db_multi_az              = false            # Single-AZ only
db_backup_retention_days = 3                # Minimal backups
db_name                  = "appdb"
db_username              = "admin"
# db_password: Set via TF_VAR_db_password or -var flag

# Redis: Smallest node, no replica
enable_redis                  = true
redis_node_type               = "cache.t3.micro"  # Free tier eligible
redis_snapshot_retention_days = 1                 # Minimal snapshots

# Logs: Short retention to save costs
log_retention_days = 3  # 3 days only

# Monitoring: Minimal (no email alerts for personal projects)
alarm_emails               = []
enable_container_insights  = false

# GitHub CI/CD
enable_github_oidc = true
github_repo        = "yourusername/yourrepo"  # Update this

# Security: Relaxed for personal projects
enable_deletion_protection = false  # Allow easy cleanup

# Estimated monthly cost: ~$25-35
# Breakdown:
# - ECS Fargate (1 task, 0.25 vCPU, 512MB): ~$8
# - RDS t3.micro (Single-AZ): ~$12
# - ElastiCache t3.micro: ~$8
# - ALB: ~$16
# - NAT Gateway: $0 (disabled) or $32 (enabled)
# - Data transfer: ~$2
