# Secrets Manager Module
# Creates secrets for database, cache, and API keys

resource "aws_secretsmanager_secret" "database_url" {
  name        = "/${var.project_name}/${var.environment}/database-url"
  description = "Database connection URL for ${var.environment}"

  recovery_window_in_days = var.environment == "production" ? 30 : 0

  tags = {
    Name        = "${var.project_name}-${var.environment}-database-url"
    Environment = var.environment
    Project     = var.project_name
    ManagedBy   = "terraform"
  }
}

resource "aws_secretsmanager_secret_version" "database_url" {
  secret_id     = aws_secretsmanager_secret.database_url.id
  secret_string = var.database_url
}

resource "aws_secretsmanager_secret" "redis_url" {
  count = var.enable_redis ? 1 : 0

  name        = "/${var.project_name}/${var.environment}/redis-url"
  description = "Redis connection URL for ${var.environment}"

  recovery_window_in_days = var.environment == "production" ? 30 : 0

  tags = {
    Name        = "${var.project_name}-${var.environment}-redis-url"
    Environment = var.environment
    Project     = var.project_name
    ManagedBy   = "terraform"
  }
}

resource "aws_secretsmanager_secret_version" "redis_url" {
  count = var.enable_redis ? 1 : 0

  secret_id     = aws_secretsmanager_secret.redis_url[0].id
  secret_string = var.redis_url
}

resource "aws_secretsmanager_secret" "jwt_secret" {
  name        = "/${var.project_name}/${var.environment}/jwt-secret"
  description = "JWT signing secret for ${var.environment}"

  recovery_window_in_days = var.environment == "production" ? 30 : 0

  tags = {
    Name        = "${var.project_name}-${var.environment}-jwt-secret"
    Environment = var.environment
    Project     = var.project_name
    ManagedBy   = "terraform"
  }
}

resource "aws_secretsmanager_secret_version" "jwt_secret" {
  secret_id     = aws_secretsmanager_secret.jwt_secret.id
  secret_string = var.jwt_secret != "" ? var.jwt_secret : random_password.jwt_secret.result
}

# Generate random JWT secret if not provided
resource "random_password" "jwt_secret" {
  length  = 64
  special = true
}

# Additional API keys (optional)
resource "aws_secretsmanager_secret" "api_keys" {
  for_each = var.api_keys

  name        = "/${var.project_name}/${var.environment}/${each.key}"
  description = "API key for ${each.key} in ${var.environment}"

  recovery_window_in_days = var.environment == "production" ? 30 : 0

  tags = {
    Name        = "${var.project_name}-${var.environment}-${each.key}"
    Environment = var.environment
    Project     = var.project_name
    ManagedBy   = "terraform"
  }
}

resource "aws_secretsmanager_secret_version" "api_keys" {
  for_each = var.api_keys

  secret_id     = aws_secretsmanager_secret.api_keys[each.key].id
  secret_string = each.value
}

# Secret rotation configuration (optional, for RDS)
resource "aws_secretsmanager_secret_rotation" "database" {
  count = var.enable_secret_rotation ? 1 : 0

  secret_id           = aws_secretsmanager_secret.database_url.id
  rotation_lambda_arn = var.rotation_lambda_arn

  rotation_rules {
    automatically_after_days = 90
  }
}
