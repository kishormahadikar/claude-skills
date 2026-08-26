# CloudWatch Module Variables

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

variable "log_retention_days" {
  description = "CloudWatch Logs retention in days"
  type        = number
  default     = 30
}

variable "alarm_emails" {
  description = "List of email addresses to receive alarm notifications"
  type        = list(string)
  default     = []
}

variable "enable_ecs_alarms" {
  description = "Enable ECS-related CloudWatch alarms"
  type        = bool
  default     = true
}

variable "ecs_cluster_name" {
  description = "ECS cluster name for alarms"
  type        = string
  default     = ""
}

variable "ecs_service_name" {
  description = "ECS service name for alarms"
  type        = string
  default     = ""
}

variable "enable_alb_alarms" {
  description = "Enable ALB-related CloudWatch alarms"
  type        = bool
  default     = true
}

variable "alb_name" {
  description = "ALB name for alarms (format: app/name/id)"
  type        = string
  default     = ""
}

variable "target_group_name" {
  description = "Target group name for alarms (format: targetgroup/name/id)"
  type        = string
  default     = ""
}

variable "enable_rds_alarms" {
  description = "Enable RDS-related CloudWatch alarms"
  type        = bool
  default     = true
}

variable "rds_instance_id" {
  description = "RDS instance identifier for alarms"
  type        = string
  default     = ""
}

variable "rds_max_connections" {
  description = "Maximum database connections (for alarm threshold)"
  type        = number
  default     = 100
}
