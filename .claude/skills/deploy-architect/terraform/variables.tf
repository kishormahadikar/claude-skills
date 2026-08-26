# Root Terraform Variables

# ========================================
# PROJECT CONFIGURATION
# ========================================

variable "project_name" {
  description = "Project name (used for resource naming)"
  type        = string
}

variable "environment" {
  description = "Environment name (dev, staging, production, or 'simple' for single-env personal projects)"
  type        = string
}

variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

# ========================================
# ARCHETYPE CONFIGURATION
# ========================================

variable "archetype" {
  description = "Deployment archetype"
  type        = string
  validation {
    condition     = contains(["static-site", "serverless-api", "containerized-web-app", "traditional-monolith"], var.archetype)
    error_message = "Archetype must be one of: static-site, serverless-api, containerized-web-app, traditional-monolith"
  }
}

variable "multi_az" {
  description = "Enable Multi-AZ deployment (production recommended)"
  type        = bool
  default     = false
}

# ========================================
# NETWORKING
# ========================================

variable "vpc_cidr" {
  description = "VPC CIDR block"
  type        = string
  default     = "10.0.0.0/16"
}

variable "enable_nat_gateway" {
  description = "Enable NAT gateway (required for private subnets to access internet)"
  type        = bool
  default     = true
}

variable "app_port" {
  description = "Application port"
  type        = number
  default     = 3000
}

variable "enable_flow_logs" {
  description = "Enable VPC flow logs"
  type        = bool
  default     = false
}

# ========================================
# IAM & GITHUB
# ========================================

variable "s3_bucket_arns" {
  description = "S3 bucket ARNs that application can access"
  type        = list(string)
  default     = []
}

variable "enable_github_oidc" {
  description = "Enable GitHub Actions OIDC"
  type        = bool
  default     = true
}

variable "github_repo" {
  description = "GitHub repository (format: owner/repo)"
  type        = string
  default     = ""
}

# ========================================
# SECRETS
# ========================================

variable "database_url" {
  description = "Database connection URL"
  type        = string
  default     = ""
  sensitive   = true
}

variable "redis_url" {
  description = "Redis connection URL"
  type        = string
  default     = ""
  sensitive   = true
}

variable "jwt_secret" {
  description = "JWT signing secret (auto-generated if empty)"
  type        = string
  default     = ""
  sensitive   = true
}

variable "api_keys" {
  description = "API keys map (e.g., {stripe-api-key = 'sk_...'})"
  type        = map(string)
  default     = {}
  sensitive   = true
}

# ========================================
# CLOUDWATCH
# ========================================

variable "log_retention_days" {
  description = "CloudWatch log retention days"
  type        = number
  default     = 14
}

variable "alarm_emails" {
  description = "Email addresses for alarm notifications"
  type        = list(string)
  default     = []
}

# ========================================
# STATIC SITE CONFIGURATION
# ========================================

variable "cloudfront_price_class" {
  description = "CloudFront price class"
  type        = string
  default     = "PriceClass_100"
}

variable "domain_name" {
  description = "Custom domain name (leave empty for default)"
  type        = string
  default     = ""
}

variable "acm_certificate_arn" {
  description = "ACM certificate ARN (for HTTPS)"
  type        = string
  default     = ""
}

variable "route53_zone_id" {
  description = "Route 53 hosted zone ID"
  type        = string
  default     = ""
}

# ========================================
# SERVERLESS API CONFIGURATION
# ========================================

variable "lambda_runtime" {
  description = "Lambda runtime"
  type        = string
  default     = "nodejs20.x"
}

variable "lambda_handler" {
  description = "Lambda handler"
  type        = string
  default     = "index.handler"
}

variable "lambda_timeout" {
  description = "Lambda timeout (seconds)"
  type        = number
  default     = 30
}

variable "lambda_memory" {
  description = "Lambda memory (MB)"
  type        = number
  default     = 512
}

variable "lambda_zip_path" {
  description = "Path to Lambda deployment package"
  type        = string
  default     = "function.zip"
}

variable "lambda_environment_variables" {
  description = "Lambda environment variables"
  type        = map(string)
  default     = {}
}

variable "lambda_in_vpc" {
  description = "Run Lambda in VPC"
  type        = bool
  default     = false
}

variable "cors_allow_origins" {
  description = "CORS allowed origins"
  type        = list(string)
  default     = ["*"]
}

variable "enable_dynamodb" {
  description = "Enable DynamoDB table"
  type        = bool
  default     = true
}

variable "dynamodb_billing_mode" {
  description = "DynamoDB billing mode"
  type        = string
  default     = "PAY_PER_REQUEST"
}

variable "dynamodb_hash_key" {
  description = "DynamoDB hash key"
  type        = string
  default     = "id"
}

variable "dynamodb_range_key" {
  description = "DynamoDB range key"
  type        = string
  default     = ""
}

variable "dynamodb_read_capacity" {
  description = "DynamoDB read capacity (PROVISIONED mode)"
  type        = number
  default     = 5
}

variable "dynamodb_write_capacity" {
  description = "DynamoDB write capacity (PROVISIONED mode)"
  type        = number
  default     = 5
}

variable "enable_provisioned_concurrency" {
  description = "Enable Lambda provisioned concurrency"
  type        = bool
  default     = false
}

variable "provisioned_concurrent_executions" {
  description = "Lambda provisioned concurrent executions"
  type        = number
  default     = 1
}

# ========================================
# CONTAINERIZED WEB APP CONFIGURATION
# ========================================

variable "task_cpu" {
  description = "ECS task CPU units"
  type        = number
  default     = 256
}

variable "task_memory" {
  description = "ECS task memory (MB)"
  type        = number
  default     = 512
}

variable "container_port" {
  description = "Container port"
  type        = number
  default     = 3000
}

variable "desired_count" {
  description = "Desired number of ECS tasks"
  type        = number
  default     = 1
}

variable "log_level" {
  description = "Application log level"
  type        = string
  default     = "info"
}

variable "enable_container_insights" {
  description = "Enable ECS Container Insights"
  type        = bool
  default     = false
}

variable "enable_autoscaling" {
  description = "Enable ECS auto scaling"
  type        = bool
  default     = false
}

variable "autoscaling_min_capacity" {
  description = "Minimum number of tasks"
  type        = number
  default     = 1
}

variable "autoscaling_max_capacity" {
  description = "Maximum number of tasks"
  type        = number
  default     = 4
}

variable "enable_https" {
  description = "Enable HTTPS listener"
  type        = bool
  default     = false
}

variable "enable_deletion_protection" {
  description = "Enable deletion protection"
  type        = bool
  default     = false
}

# ========================================
# DATABASE CONFIGURATION
# ========================================

variable "db_engine" {
  description = "Database engine"
  type        = string
  default     = "postgres"
}

variable "db_engine_version" {
  description = "Database engine version"
  type        = string
  default     = "15.4"
}

variable "db_instance_class" {
  description = "Database instance class"
  type        = string
  default     = "db.t3.micro"
}

variable "db_allocated_storage" {
  description = "Database allocated storage (GB)"
  type        = number
  default     = 20
}

variable "db_name" {
  description = "Database name"
  type        = string
  default     = "appdb"
}

variable "db_username" {
  description = "Database master username"
  type        = string
  default     = "dbadmin"
  sensitive   = true
}

variable "db_password" {
  description = "Database master password"
  type        = string
  sensitive   = true
}

variable "db_backup_retention_days" {
  description = "Backup retention period (days)"
  type        = number
  default     = 7
}

variable "db_max_connections" {
  description = "Maximum database connections"
  type        = number
  default     = 100
}

# ========================================
# REDIS CONFIGURATION
# ========================================

variable "enable_redis" {
  description = "Enable ElastiCache Redis"
  type        = bool
  default     = true
}

variable "redis_engine_version" {
  description = "Redis engine version"
  type        = string
  default     = "7.0"
}

variable "redis_node_type" {
  description = "Redis node type"
  type        = string
  default     = "cache.t3.micro"
}

variable "redis_snapshot_retention_days" {
  description = "Redis snapshot retention (days)"
  type        = number
  default     = 5
}
