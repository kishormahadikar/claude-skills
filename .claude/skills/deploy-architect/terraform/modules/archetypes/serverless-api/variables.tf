# Serverless API Module Variables

variable "project_name" {
  description = "Project name"
  type        = string
}

variable "environment" {
  description = "Environment name"
  type        = string
}

variable "aws_region" {
  description = "AWS region"
  type        = string
}

# Lambda Configuration
variable "lambda_execution_role_arn" {
  description = "Lambda execution role ARN"
  type        = string
}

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
}

variable "lambda_environment_variables" {
  description = "Lambda environment variables"
  type        = map(string)
  default     = {}
}

variable "log_level" {
  description = "Application log level"
  type        = string
  default     = "info"
}

variable "log_retention_days" {
  description = "CloudWatch log retention (days)"
  type        = number
  default     = 14
}

# VPC Configuration (optional)
variable "lambda_in_vpc" {
  description = "Run Lambda in VPC"
  type        = bool
  default     = false
}

variable "private_app_subnet_ids" {
  description = "Private subnet IDs for Lambda"
  type        = list(string)
  default     = []
}

variable "app_security_group_id" {
  description = "Security group ID for Lambda"
  type        = string
  default     = ""
}

# API Gateway Configuration
variable "cors_allow_origins" {
  description = "CORS allowed origins"
  type        = list(string)
  default     = ["*"]
}

# DynamoDB Configuration
variable "enable_dynamodb" {
  description = "Enable DynamoDB table"
  type        = bool
  default     = true
}

variable "dynamodb_billing_mode" {
  description = "DynamoDB billing mode (PROVISIONED or PAY_PER_REQUEST)"
  type        = string
  default     = "PAY_PER_REQUEST"
}

variable "dynamodb_hash_key" {
  description = "DynamoDB hash key"
  type        = string
  default     = "id"
}

variable "dynamodb_range_key" {
  description = "DynamoDB range key (optional)"
  type        = string
  default     = ""
}

variable "dynamodb_read_capacity" {
  description = "DynamoDB read capacity units (PROVISIONED mode only)"
  type        = number
  default     = 5
}

variable "dynamodb_write_capacity" {
  description = "DynamoDB write capacity units (PROVISIONED mode only)"
  type        = number
  default     = 5
}

# Lambda Provisioned Concurrency (optional)
variable "enable_provisioned_concurrency" {
  description = "Enable Lambda provisioned concurrency"
  type        = bool
  default     = false
}

variable "provisioned_concurrent_executions" {
  description = "Number of provisioned concurrent executions"
  type        = number
  default     = 1
}
