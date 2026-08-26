# Root Terraform Outputs

# ========================================
# GENERAL
# ========================================

output "aws_region" {
  description = "AWS region"
  value       = var.aws_region
}

output "aws_account_id" {
  description = "AWS account ID"
  value       = data.aws_caller_identity.current.account_id
}

output "project_name" {
  description = "Project name"
  value       = var.project_name
}

output "environment" {
  description = "Environment"
  value       = var.environment
}

output "archetype" {
  description = "Deployment archetype"
  value       = var.archetype
}

# ========================================
# VPC OUTPUTS (if applicable)
# ========================================

output "vpc_id" {
  description = "VPC ID"
  value       = local.needs_vpc ? module.vpc[0].vpc_id : null
}

output "public_subnet_ids" {
  description = "Public subnet IDs"
  value       = local.needs_vpc ? module.vpc[0].public_subnet_ids : null
}

output "private_app_subnet_ids" {
  description = "Private app subnet IDs"
  value       = local.needs_vpc ? module.vpc[0].private_app_subnet_ids : null
}

output "private_data_subnet_ids" {
  description = "Private data subnet IDs"
  value       = local.needs_vpc ? module.vpc[0].private_data_subnet_ids : null
}

# ========================================
# IAM OUTPUTS (if applicable)
# ========================================

output "ecs_task_role_arn" {
  description = "ECS task role ARN"
  value       = local.needs_iam && var.archetype == "containerized-web-app" ? module.iam[0].ecs_task_role_arn : null
}

output "ecs_execution_role_arn" {
  description = "ECS execution role ARN"
  value       = local.needs_iam && var.archetype == "containerized-web-app" ? module.iam[0].ecs_execution_role_arn : null
}

output "github_actions_role_arn" {
  description = "GitHub Actions OIDC role ARN"
  value       = local.needs_iam && var.enable_github_oidc ? module.iam[0].github_actions_role_arn : null
}

# ========================================
# CLOUDWATCH OUTPUTS (if applicable)
# ========================================

output "log_group_name" {
  description = "CloudWatch log group name"
  value       = local.needs_iam ? module.cloudwatch[0].log_group_name : null
}

output "critical_alarms_topic_arn" {
  description = "SNS topic ARN for critical alarms"
  value       = local.needs_iam ? module.cloudwatch[0].critical_alarms_topic_arn : null
}

output "dashboard_url" {
  description = "CloudWatch dashboard URL"
  value       = local.needs_iam ? module.cloudwatch[0].dashboard_url : null
}

# ========================================
# STATIC SITE OUTPUTS
# ========================================

output "s3_bucket_name" {
  description = "S3 bucket name (static site)"
  value       = var.archetype == "static-site" ? module.static_site[0].s3_bucket_name : null
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID (static site)"
  value       = var.archetype == "static-site" ? module.static_site[0].cloudfront_distribution_id : null
}

output "cloudfront_domain_name" {
  description = "CloudFront domain name (static site)"
  value       = var.archetype == "static-site" ? module.static_site[0].cloudfront_domain_name : null
}

output "site_url" {
  description = "Website URL (static site)"
  value       = var.archetype == "static-site" ? module.static_site[0].site_url : null
}

# ========================================
# SERVERLESS API OUTPUTS
# ========================================

output "lambda_function_name" {
  description = "Lambda function name (serverless)"
  value       = var.archetype == "serverless-api" ? module.serverless_api[0].lambda_function_name : null
}

output "api_gateway_endpoint" {
  description = "API Gateway endpoint URL (serverless)"
  value       = var.archetype == "serverless-api" ? module.serverless_api[0].api_gateway_endpoint : null
}

output "dynamodb_table_name" {
  description = "DynamoDB table name (serverless)"
  value       = var.archetype == "serverless-api" && var.enable_dynamodb ? module.serverless_api[0].dynamodb_table_name : null
}

# ========================================
# CONTAINERIZED WEB APP OUTPUTS
# ========================================

output "ecr_repository_url" {
  description = "ECR repository URL (containerized)"
  value       = var.archetype == "containerized-web-app" ? module.containerized_web_app[0].ecr_repository_url : null
}

output "ecr_repository_name" {
  description = "ECR repository name (containerized)"
  value       = var.archetype == "containerized-web-app" ? module.containerized_web_app[0].ecr_repository_name : null
}

output "ecs_cluster_name" {
  description = "ECS cluster name (containerized)"
  value       = var.archetype == "containerized-web-app" ? module.containerized_web_app[0].ecs_cluster_name : null
}

output "ecs_service_name" {
  description = "ECS service name (containerized)"
  value       = var.archetype == "containerized-web-app" ? module.containerized_web_app[0].ecs_service_name : null
}

output "alb_dns_name" {
  description = "ALB DNS name (containerized)"
  value       = var.archetype == "containerized-web-app" ? module.containerized_web_app[0].alb_dns_name : null
}

output "application_url" {
  description = "Application URL (containerized)"
  value       = var.archetype == "containerized-web-app" ? module.containerized_web_app[0].application_url : null
}

output "database_endpoint" {
  description = "Database endpoint (containerized)"
  value       = var.archetype == "containerized-web-app" ? module.containerized_web_app[0].database_endpoint : null
}

output "database_instance_id" {
  description = "Database instance ID (containerized)"
  value       = var.archetype == "containerized-web-app" ? module.containerized_web_app[0].database_instance_id : null
}

output "redis_endpoint" {
  description = "Redis endpoint (containerized)"
  value       = var.archetype == "containerized-web-app" && var.enable_redis ? module.containerized_web_app[0].redis_endpoint : null
}

output "redis_cluster_id" {
  description = "Redis cluster ID (containerized)"
  value       = var.archetype == "containerized-web-app" && var.enable_redis ? module.containerized_web_app[0].redis_cluster_id : null
}
