# Root Terraform Configuration
# Orchestrates archetype-specific modules based on classification

terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.5"
    }
  }

  backend "s3" {
    # Configured via backend.tf or -backend-config flags
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = var.project_name
      Environment = var.environment
      ManagedBy   = "terraform"
      CreatedBy   = "deploy-architect-skill"
    }
  }
}

# Data sources
data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

data "aws_availability_zones" "available" {
  state = "available"
}

# Local variables
locals {
  availability_zones = slice(data.aws_availability_zones.available.names, 0, var.multi_az ? 2 : 1)
  aws_account_id     = data.aws_caller_identity.current.account_id

  # Determine if we need shared infrastructure (VPC, IAM, etc.)
  needs_vpc = contains(["containerized-web-app", "traditional-monolith"], var.archetype)
  needs_iam = contains(["containerized-web-app", "serverless-api", "traditional-monolith"], var.archetype)
}

# ========================================
# SHARED MODULES
# ========================================

# VPC Module
module "vpc" {
  count = local.needs_vpc ? 1 : 0

  source = "./modules/shared/vpc"

  project_name       = var.project_name
  environment        = var.environment
  vpc_cidr           = var.vpc_cidr
  availability_zones = local.availability_zones
  enable_nat_gateway = var.enable_nat_gateway
  app_port           = var.app_port
  enable_flow_logs   = var.enable_flow_logs
}

# IAM Module
module "iam" {
  count = local.needs_iam ? 1 : 0

  source = "./modules/shared/iam"

  project_name             = var.project_name
  environment              = var.environment
  aws_region               = var.aws_region
  aws_account_id           = local.aws_account_id
  s3_bucket_arns           = var.s3_bucket_arns
  enable_github_oidc       = var.enable_github_oidc
  github_repo              = var.github_repo
  enable_lambda_role       = var.archetype == "serverless-api"
  lambda_in_vpc            = var.archetype == "serverless-api" && var.lambda_in_vpc
  enable_rds_monitoring_role = contains(["containerized-web-app", "traditional-monolith"], var.archetype)
}

# Secrets Module
module "secrets" {
  count = var.archetype == "containerized-web-app" ? 1 : 0

  source = "./modules/shared/secrets"

  project_name  = var.project_name
  environment   = var.environment
  database_url  = var.database_url
  enable_redis  = var.enable_redis
  redis_url     = var.redis_url
  jwt_secret    = var.jwt_secret
  api_keys      = var.api_keys
}

# CloudWatch Module
module "cloudwatch" {
  count = local.needs_iam ? 1 : 0

  source = "./modules/shared/cloudwatch"

  project_name        = var.project_name
  environment         = var.environment
  aws_region          = var.aws_region
  log_retention_days  = var.log_retention_days
  alarm_emails        = var.alarm_emails
  enable_ecs_alarms   = var.archetype == "containerized-web-app"
  ecs_cluster_name    = var.archetype == "containerized-web-app" ? "${var.project_name}-${var.environment}-cluster" : ""
  ecs_service_name    = var.archetype == "containerized-web-app" ? "${var.project_name}-${var.environment}-service" : ""
  enable_alb_alarms   = var.archetype == "containerized-web-app"
  alb_name            = var.archetype == "containerized-web-app" ? module.containerized_web_app[0].alb_arn : ""
  target_group_name   = var.archetype == "containerized-web-app" ? module.containerized_web_app[0].target_group_arn : ""
  enable_rds_alarms   = var.archetype == "containerized-web-app"
  rds_instance_id     = var.archetype == "containerized-web-app" ? "${var.project_name}-${var.environment}-db" : ""
  rds_max_connections = var.db_max_connections
}

# ========================================
# ARCHETYPE MODULES
# ========================================

# Static Site
module "static_site" {
  count = var.archetype == "static-site" ? 1 : 0

  source = "./modules/archetypes/static-site"

  project_name            = var.project_name
  environment             = var.environment
  cloudfront_price_class  = var.cloudfront_price_class
  domain_name             = var.domain_name
  acm_certificate_arn     = var.acm_certificate_arn
  route53_zone_id         = var.route53_zone_id
}

# Serverless API
module "serverless_api" {
  count = var.archetype == "serverless-api" ? 1 : 0

  source = "./modules/archetypes/serverless-api"

  project_name                       = var.project_name
  environment                        = var.environment
  aws_region                         = var.aws_region
  lambda_execution_role_arn          = module.iam[0].lambda_execution_role_arn
  lambda_runtime                     = var.lambda_runtime
  lambda_handler                     = var.lambda_handler
  lambda_timeout                     = var.lambda_timeout
  lambda_memory                      = var.lambda_memory
  lambda_zip_path                    = var.lambda_zip_path
  lambda_environment_variables       = var.lambda_environment_variables
  log_level                          = var.log_level
  log_retention_days                 = var.log_retention_days
  lambda_in_vpc                      = var.lambda_in_vpc
  private_app_subnet_ids             = var.lambda_in_vpc ? module.vpc[0].private_app_subnet_ids : []
  app_security_group_id              = var.lambda_in_vpc ? module.vpc[0].app_security_group_id : ""
  cors_allow_origins                 = var.cors_allow_origins
  enable_dynamodb                    = var.enable_dynamodb
  dynamodb_billing_mode              = var.dynamodb_billing_mode
  dynamodb_hash_key                  = var.dynamodb_hash_key
  dynamodb_range_key                 = var.dynamodb_range_key
  dynamodb_read_capacity             = var.dynamodb_read_capacity
  dynamodb_write_capacity            = var.dynamodb_write_capacity
  enable_provisioned_concurrency     = var.enable_provisioned_concurrency
  provisioned_concurrent_executions  = var.provisioned_concurrent_executions
}

# Containerized Web App
module "containerized_web_app" {
  count = var.archetype == "containerized-web-app" ? 1 : 0

  source = "./modules/archetypes/containerized-web-app"

  project_name                = var.project_name
  environment                 = var.environment
  aws_region                  = var.aws_region
  vpc_id                      = module.vpc[0].vpc_id
  public_subnet_ids           = module.vpc[0].public_subnet_ids
  private_app_subnet_ids      = module.vpc[0].private_app_subnet_ids
  private_data_subnet_ids     = module.vpc[0].private_data_subnet_ids
  alb_security_group_id       = module.vpc[0].alb_security_group_id
  app_security_group_id       = module.vpc[0].app_security_group_id
  rds_security_group_id       = module.vpc[0].rds_security_group_id
  redis_security_group_id     = module.vpc[0].redis_security_group_id
  ecs_execution_role_arn      = module.iam[0].ecs_execution_role_arn
  ecs_task_role_arn           = module.iam[0].ecs_task_role_arn
  database_url_secret_arn     = module.secrets[0].database_url_secret_arn
  redis_url_secret_arn        = var.enable_redis ? module.secrets[0].redis_url_secret_arn : ""
  jwt_secret_arn              = module.secrets[0].jwt_secret_arn
  log_group_name              = module.cloudwatch[0].log_group_name
  task_cpu                    = var.task_cpu
  task_memory                 = var.task_memory
  container_port              = var.container_port
  desired_count               = var.desired_count
  log_level                   = var.log_level
  enable_container_insights   = var.enable_container_insights
  enable_autoscaling          = var.enable_autoscaling
  autoscaling_min_capacity    = var.autoscaling_min_capacity
  autoscaling_max_capacity    = var.autoscaling_max_capacity
  enable_https                = var.enable_https
  acm_certificate_arn         = var.acm_certificate_arn
  enable_deletion_protection  = var.enable_deletion_protection
  db_engine                   = var.db_engine
  db_engine_version           = var.db_engine_version
  db_instance_class           = var.db_instance_class
  db_allocated_storage        = var.db_allocated_storage
  db_name                     = var.db_name
  db_username                 = var.db_username
  db_password                 = var.db_password
  db_multi_az                 = var.multi_az
  db_backup_retention_days    = var.db_backup_retention_days
  enable_redis                = var.enable_redis
  redis_engine_version        = var.redis_engine_version
  redis_node_type             = var.redis_node_type
  redis_num_cache_nodes       = var.multi_az ? 2 : 1
  redis_snapshot_retention_days = var.redis_snapshot_retention_days
}
