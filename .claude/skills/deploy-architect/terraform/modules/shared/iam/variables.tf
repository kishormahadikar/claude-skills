# IAM Module Variables

variable "project_name" {
  description = "Project name used for resource naming"
  type        = string
}

variable "environment" {
  description = "Environment name (dev, staging, production)"
  type        = string
}

variable "aws_region" {
  description = "AWS region"
  type        = string
}

variable "aws_account_id" {
  description = "AWS account ID"
  type        = string
}

variable "s3_bucket_arns" {
  description = "List of S3 bucket ARNs that ECS tasks can access"
  type        = list(string)
  default     = []
}

variable "enable_github_oidc" {
  description = "Enable GitHub Actions OIDC provider and role"
  type        = bool
  default     = true
}

variable "github_repo" {
  description = "GitHub repository in format: owner/repo"
  type        = string
  default     = ""
}

variable "enable_lambda_role" {
  description = "Enable Lambda execution role (for serverless archetype)"
  type        = bool
  default     = false
}

variable "lambda_in_vpc" {
  description = "Whether Lambda functions run in VPC"
  type        = bool
  default     = false
}

variable "enable_rds_monitoring_role" {
  description = "Enable RDS enhanced monitoring role"
  type        = bool
  default     = true
}
