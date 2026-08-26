# Secrets Module Variables

variable "project_name" {
  description = "Project name used for resource naming"
  type        = string
}

variable "environment" {
  description = "Environment name (dev, staging, production)"
  type        = string
}

variable "database_url" {
  description = "Database connection URL (will be stored in Secrets Manager)"
  type        = string
  sensitive   = true
}

variable "enable_redis" {
  description = "Enable Redis URL secret"
  type        = bool
  default     = false
}

variable "redis_url" {
  description = "Redis connection URL (will be stored in Secrets Manager)"
  type        = string
  default     = ""
  sensitive   = true
}

variable "jwt_secret" {
  description = "JWT signing secret (leave empty to auto-generate)"
  type        = string
  default     = ""
  sensitive   = true
}

variable "api_keys" {
  description = "Map of API key names to values (e.g., {stripe-api-key = 'sk_...'} )"
  type        = map(string)
  default     = {}
  sensitive   = true
}

variable "enable_secret_rotation" {
  description = "Enable automatic secret rotation for database credentials"
  type        = bool
  default     = false
}

variable "rotation_lambda_arn" {
  description = "ARN of Lambda function for secret rotation"
  type        = string
  default     = ""
}
