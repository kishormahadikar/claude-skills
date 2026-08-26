# Containerized Web App Module Outputs

# ECR
output "ecr_repository_url" {
  description = "ECR repository URL"
  value       = aws_ecr_repository.app.repository_url
}

output "ecr_repository_name" {
  description = "ECR repository name"
  value       = aws_ecr_repository.app.name
}

# ECS
output "ecs_cluster_name" {
  description = "ECS cluster name"
  value       = aws_ecs_cluster.main.name
}

output "ecs_cluster_id" {
  description = "ECS cluster ID"
  value       = aws_ecs_cluster.main.id
}

output "ecs_service_name" {
  description = "ECS service name"
  value       = aws_ecs_service.app.name
}

output "ecs_task_definition_arn" {
  description = "ECS task definition ARN"
  value       = aws_ecs_task_definition.app.arn
}

# ALB
output "alb_dns_name" {
  description = "ALB DNS name"
  value       = aws_lb.main.dns_name
}

output "alb_zone_id" {
  description = "ALB zone ID"
  value       = aws_lb.main.zone_id
}

output "alb_arn" {
  description = "ALB ARN"
  value       = aws_lb.main.arn
}

output "target_group_arn" {
  description = "Target group ARN"
  value       = aws_lb_target_group.app.arn
}

# RDS
output "database_endpoint" {
  description = "RDS endpoint"
  value       = aws_db_instance.main.endpoint
}

output "database_address" {
  description = "RDS address (hostname)"
  value       = aws_db_instance.main.address
}

output "database_port" {
  description = "RDS port"
  value       = aws_db_instance.main.port
}

output "database_instance_id" {
  description = "RDS instance identifier"
  value       = aws_db_instance.main.id
}

# Redis
output "redis_endpoint" {
  description = "Redis primary endpoint"
  value       = var.enable_redis ? aws_elasticache_replication_group.main[0].primary_endpoint_address : null
}

output "redis_port" {
  description = "Redis port"
  value       = var.enable_redis ? 6379 : null
}

output "redis_cluster_id" {
  description = "Redis replication group ID"
  value       = var.enable_redis ? aws_elasticache_replication_group.main[0].id : null
}

# Application URL
output "application_url" {
  description = "Application URL (HTTP)"
  value       = "http://${aws_lb.main.dns_name}"
}
