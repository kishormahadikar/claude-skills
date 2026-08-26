# Secrets Module Outputs

output "database_url_secret_arn" {
  description = "ARN of the database URL secret"
  value       = aws_secretsmanager_secret.database_url.arn
}

output "database_url_secret_name" {
  description = "Name of the database URL secret"
  value       = aws_secretsmanager_secret.database_url.name
}

output "redis_url_secret_arn" {
  description = "ARN of the Redis URL secret"
  value       = var.enable_redis ? aws_secretsmanager_secret.redis_url[0].arn : null
}

output "redis_url_secret_name" {
  description = "Name of the Redis URL secret"
  value       = var.enable_redis ? aws_secretsmanager_secret.redis_url[0].name : null
}

output "jwt_secret_arn" {
  description = "ARN of the JWT secret"
  value       = aws_secretsmanager_secret.jwt_secret.arn
}

output "jwt_secret_name" {
  description = "Name of the JWT secret"
  value       = aws_secretsmanager_secret.jwt_secret.name
}

output "api_key_secret_arns" {
  description = "Map of API key names to secret ARNs"
  value       = { for k, v in aws_secretsmanager_secret.api_keys : k => v.arn }
}

output "api_key_secret_names" {
  description = "Map of API key names to secret names"
  value       = { for k, v in aws_secretsmanager_secret.api_keys : k => v.name }
}
