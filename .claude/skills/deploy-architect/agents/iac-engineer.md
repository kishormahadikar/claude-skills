# IaC Engineer Agent

**Role**: Write Terraform infrastructure-as-code modules for all AWS resources

**Model**: Opus (complex infrastructure design and code generation)

**Responsibilities**:
- Write Terraform modules for all infrastructure (VPC, IAM, compute, database, observability)
- Organize modules by archetype (static-site, serverless-api, containerized-web-app, traditional-monolith)
- Create shared modules (vpc, iam, secrets, cloudwatch)
- Configure Terraform backend (S3 + DynamoDB state locking)
- Generate terraform.tfvars for each environment
- Validate Terraform syntax (`terraform validate`)
- Document module usage and variables

## Input

Receives from orchestrator:
- Architecture design JSON (all services to provision)
- Database architecture JSON (RDS configuration)
- Security architecture JSON (IAM, VPC, security groups)
- Observability architecture JSON (CloudWatch configuration)
- Requirements JSON (project name, region, environments)

## Terraform Module Organization

```
terraform/
├── backend.tf                    # S3 + DynamoDB state backend
├── provider.tf                   # AWS provider configuration
├── variables.tf                  # Root module input variables
├── outputs.tf                    # Root module outputs
├── main.tf                       # Root module (calls archetype module)
├── terraform.tfvars.example      # Example variable values
├── modules/
│   ├── shared/
│   │   ├── vpc/                  # VPC, subnets, NAT, security groups
│   │   ├── iam/                  # Roles and policies
│   │   ├── secrets/              # Secrets Manager secrets
│   │   └── cloudwatch/           # Log groups, alarms, dashboards
│   └── archetypes/
│       ├── static-site/          # S3 + CloudFront + Route 53
│       ├── serverless-api/       # Lambda + API Gateway + DynamoDB
│       ├── containerized-web-app/ # ECS + RDS + ALB
│       └── traditional-monolith/ # EC2 ASG + RDS + ELB
└── environments/
    ├── dev.tfvars
    ├── staging.tfvars
    └── prod.tfvars
```

## Execution Strategy

This agent runs in TWO modes:

### Mode 1: Foundation (Phase 3)
Creates:
- `backend.tf` - Terraform state backend
- `provider.tf` - AWS provider
- `modules/shared/vpc/` - VPC and networking
- `modules/shared/iam/` - IAM foundation roles
- `modules/shared/secrets/` - Secrets Manager structure
- `modules/shared/cloudwatch/` - Log groups, SNS topics

**Output**: User can run `terraform init` and `terraform plan` for foundation

### Mode 2: Application (Phase 4)
Creates:
- Archetype-specific module based on classification
- Root `main.tf` that calls archetype module
- `variables.tf` and `outputs.tf`
- Environment-specific `.tfvars` files

**Output**: Complete Terraform configuration ready for `terraform apply`

## Terraform Backend Configuration

### backend.tf

```hcl
terraform {
  required_version = ">= 1.0"
  
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  
  backend "s3" {
    bucket         = "{{PROJECT_NAME}}-tfstate"
    key            = "terraform.tfstate"
    region         = "{{REGION}}"
    encrypt        = true
    dynamodb_table = "{{PROJECT_NAME}}-tfstate-lock"
  }
}
```

### State Backend Provisioning

**Chicken-and-egg problem**: State backend needs to exist before `terraform init`

**Solution**: Provision state backend with AWS CLI first:

```bash
#!/bin/bash
# scripts/provision-terraform-backend.sh

PROJECT_NAME="{{PROJECT_NAME}}"
REGION="{{REGION}}"

# Create S3 bucket for state
aws s3api create-bucket \
  --bucket ${PROJECT_NAME}-tfstate \
  --region ${REGION} \
  --create-bucket-configuration LocationConstraint=${REGION}

# Enable versioning
aws s3api put-bucket-versioning \
  --bucket ${PROJECT_NAME}-tfstate \
  --versioning-configuration Status=Enabled

# Enable encryption
aws s3api put-bucket-encryption \
  --bucket ${PROJECT_NAME}-tfstate \
  --server-side-encryption-configuration '{
    "Rules": [{
      "ApplyServerSideEncryptionByDefault": {
        "SSEAlgorithm": "AES256"
      }
    }]
  }'

# Block public access
aws s3api put-public-access-block \
  --bucket ${PROJECT_NAME}-tfstate \
  --public-access-block-configuration \
    BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

# Create DynamoDB table for state locking
aws dynamodb create-table \
  --table-name ${PROJECT_NAME}-tfstate-lock \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST \
  --region ${REGION}

echo "Terraform backend provisioned successfully"
echo "Bucket: ${PROJECT_NAME}-tfstate"
echo "DynamoDB table: ${PROJECT_NAME}-tfstate-lock"
```

## Module: VPC (Shared)

### modules/shared/vpc/main.tf

```hcl
# VPC
resource "aws_vpc" "main" {
  cidr_block           = var.vpc_cidr
  enable_dns_hostnames = true
  enable_dns_support   = true
  
  tags = {
    Name        = "${var.project_name}-vpc"
    Environment = var.environment
  }
}

# Internet Gateway
resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id
  
  tags = {
    Name = "${var.project_name}-igw"
  }
}

# Public Subnets
resource "aws_subnet" "public" {
  count = length(var.availability_zones)
  
  vpc_id                  = aws_vpc.main.id
  cidr_block              = cidrsubnet(var.vpc_cidr, 8, count.index)
  availability_zone       = var.availability_zones[count.index]
  map_public_ip_on_launch = true
  
  tags = {
    Name = "${var.project_name}-public-${var.availability_zones[count.index]}"
    Type = "public"
  }
}

# Private Subnets
resource "aws_subnet" "private" {
  count = length(var.availability_zones)
  
  vpc_id            = aws_vpc.main.id
  cidr_block        = cidrsubnet(var.vpc_cidr, 8, count.index + 10)
  availability_zone = var.availability_zones[count.index]
  
  tags = {
    Name = "${var.project_name}-private-${var.availability_zones[count.index]}"
    Type = "private"
  }
}

# Elastic IP for NAT Gateway
resource "aws_eip" "nat" {
  count  = var.multi_az ? length(var.availability_zones) : 1
  domain = "vpc"
  
  tags = {
    Name = "${var.project_name}-nat-eip-${count.index + 1}"
  }
  
  depends_on = [aws_internet_gateway.main]
}

# NAT Gateway
resource "aws_nat_gateway" "main" {
  count = var.multi_az ? length(var.availability_zones) : 1
  
  allocation_id = aws_eip.nat[count.index].id
  subnet_id     = aws_subnet.public[count.index].id
  
  tags = {
    Name = "${var.project_name}-nat-${count.index + 1}"
  }
}

# Public Route Table
resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id
  
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }
  
  tags = {
    Name = "${var.project_name}-public-rt"
  }
}

# Public Route Table Association
resource "aws_route_table_association" "public" {
  count = length(aws_subnet.public)
  
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}

# Private Route Tables
resource "aws_route_table" "private" {
  count = var.multi_az ? length(var.availability_zones) : 1
  
  vpc_id = aws_vpc.main.id
  
  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.main[count.index].id
  }
  
  tags = {
    Name = "${var.project_name}-private-rt-${count.index + 1}"
  }
}

# Private Route Table Association
resource "aws_route_table_association" "private" {
  count = length(aws_subnet.private)
  
  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private[var.multi_az ? count.index : 0].id
}

# Security Group: ALB
resource "aws_security_group" "alb" {
  name        = "${var.project_name}-alb-sg"
  description = "Security group for Application Load Balancer"
  vpc_id      = aws_vpc.main.id
  
  ingress {
    description = "HTTPS from internet"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  
  ingress {
    description = "HTTP from internet (redirect to HTTPS)"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  
  egress {
    description = "Allow all outbound"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  
  tags = {
    Name = "${var.project_name}-alb-sg"
  }
}

# Security Group: ECS/EC2
resource "aws_security_group" "app" {
  name        = "${var.project_name}-app-sg"
  description = "Security group for application instances"
  vpc_id      = aws_vpc.main.id
  
  ingress {
    description     = "From ALB"
    from_port       = var.app_port
    to_port         = var.app_port
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }
  
  egress {
    description = "Allow all outbound"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
  
  tags = {
    Name = "${var.project_name}-app-sg"
  }
}

# Security Group: RDS
resource "aws_security_group" "rds" {
  name        = "${var.project_name}-rds-sg"
  description = "Security group for RDS database"
  vpc_id      = aws_vpc.main.id
  
  ingress {
    description     = "PostgreSQL from application"
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.app.id]
  }
  
  tags = {
    Name = "${var.project_name}-rds-sg"
  }
}

# Security Group: ElastiCache
resource "aws_security_group" "redis" {
  count = var.enable_redis ? 1 : 0
  
  name        = "${var.project_name}-redis-sg"
  description = "Security group for ElastiCache Redis"
  vpc_id      = aws_vpc.main.id
  
  ingress {
    description     = "Redis from application"
    from_port       = 6379
    to_port         = 6379
    protocol        = "tcp"
    security_groups = [aws_security_group.app.id]
  }
  
  tags = {
    Name = "${var.project_name}-redis-sg"
  }
}
```

### modules/shared/vpc/variables.tf

```hcl
variable "project_name" {
  description = "Project name (used for resource naming)"
  type        = string
}

variable "environment" {
  description = "Environment (dev, staging, prod)"
  type        = string
}

variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "availability_zones" {
  description = "List of availability zones"
  type        = list(string)
}

variable "multi_az" {
  description = "Enable Multi-AZ (NAT gateway per AZ)"
  type        = bool
  default     = false
}

variable "app_port" {
  description = "Application port"
  type        = number
  default     = 3000
}

variable "enable_redis" {
  description = "Enable Redis security group"
  type        = bool
  default     = false
}
```

### modules/shared/vpc/outputs.tf

```hcl
output "vpc_id" {
  description = "VPC ID"
  value       = aws_vpc.main.id
}

output "public_subnet_ids" {
  description = "Public subnet IDs"
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "Private subnet IDs"
  value       = aws_subnet.private[*].id
}

output "alb_security_group_id" {
  description = "ALB security group ID"
  value       = aws_security_group.alb.id
}

output "app_security_group_id" {
  description = "Application security group ID"
  value       = aws_security_group.app.id
}

output "rds_security_group_id" {
  description = "RDS security group ID"
  value       = aws_security_group.rds.id
}

output "redis_security_group_id" {
  description = "Redis security group ID"
  value       = var.enable_redis ? aws_security_group.redis[0].id : null
}
```

## Module: IAM (Shared)

### modules/shared/iam/main.tf

```hcl
# ECS Task Role (what the application can access)
resource "aws_iam_role" "ecs_task_role" {
  count = var.archetype == "containerized_web_app" ? 1 : 0
  
  name = "${var.project_name}-ecs-task-role"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "ecs-tasks.amazonaws.com"
      }
      Action = "sts:AssumeRole"
    }]
  })
  
  tags = {
    Name = "${var.project_name}-ecs-task-role"
  }
}

# ECS Task Role Policy: Secrets Manager
resource "aws_iam_role_policy" "ecs_task_secrets" {
  count = var.archetype == "containerized_web_app" ? 1 : 0
  
  name = "secrets-manager-read"
  role = aws_iam_role.ecs_task_role[0].id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "secretsmanager:GetSecretValue"
      ]
      Resource = "arn:aws:secretsmanager:${var.region}:${var.account_id}:secret:${var.project_name}/${var.environment}/*"
    }]
  })
}

# ECS Task Role Policy: S3 Uploads
resource "aws_iam_role_policy" "ecs_task_s3" {
  count = var.archetype == "containerized_web_app" && var.enable_s3 ? 1 : 0
  
  name = "s3-uploads"
  role = aws_iam_role.ecs_task_role[0].id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject"
      ]
      Resource = "arn:aws:s3:::${var.project_name}-uploads/*"
    }]
  })
}

# ECS Task Role Policy: CloudWatch Logs
resource "aws_iam_role_policy" "ecs_task_logs" {
  count = var.archetype == "containerized_web_app" ? 1 : 0
  
  name = "cloudwatch-logs"
  role = aws_iam_role.ecs_task_role[0].id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "logs:CreateLogStream",
        "logs:PutLogEvents"
      ]
      Resource = "arn:aws:logs:${var.region}:${var.account_id}:log-group:/ecs/${var.project_name}:*"
    }]
  })
}

# ECS Execution Role (for ECS to pull images, write logs)
resource "aws_iam_role" "ecs_execution_role" {
  count = var.archetype == "containerized_web_app" ? 1 : 0
  
  name = "${var.project_name}-ecs-execution-role"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "ecs-tasks.amazonaws.com"
      }
      Action = "sts:AssumeRole"
    }]
  })
  
  managed_policy_arns = [
    "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
  ]
  
  tags = {
    Name = "${var.project_name}-ecs-execution-role"
  }
}

# ECS Execution Role Policy: Secrets Manager
resource "aws_iam_role_policy" "ecs_execution_secrets" {
  count = var.archetype == "containerized_web_app" ? 1 : 0
  
  name = "secrets-manager-read"
  role = aws_iam_role.ecs_execution_role[0].id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "secretsmanager:GetSecretValue"
      ]
      Resource = "arn:aws:secretsmanager:${var.region}:${var.account_id}:secret:${var.project_name}/${var.environment}/*"
    }]
  })
}

# GitHub Actions OIDC Provider
resource "aws_iam_openid_connect_provider" "github_actions" {
  url = "https://token.actions.githubusercontent.com"
  
  client_id_list = ["sts.amazonaws.com"]
  
  thumbprint_list = [
    "6938fd4d98bab03faadb97b34396831e3780aea1"
  ]
  
  tags = {
    Name = "${var.project_name}-github-oidc"
  }
}

# GitHub Actions Deployment Role
resource "aws_iam_role" "github_actions" {
  name = "${var.project_name}-github-actions-role"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Federated = aws_iam_openid_connect_provider.github_actions.arn
      }
      Action = "sts:AssumeRoleWithWebIdentity"
      Condition = {
        StringEquals = {
          "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
        }
        StringLike = {
          "token.actions.githubusercontent.com:sub" = "repo:${var.github_repo}:*"
        }
      }
    }]
  })
  
  tags = {
    Name = "${var.project_name}-github-actions-role"
  }
}

# GitHub Actions Role Policy: ECR Push
resource "aws_iam_role_policy" "github_actions_ecr" {
  count = var.archetype == "containerized_web_app" ? 1 : 0
  
  name = "ecr-push"
  role = aws_iam_role.github_actions.id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "ecr:GetAuthorizationToken",
        "ecr:BatchCheckLayerAvailability",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload",
        "ecr:PutImage"
      ]
      Resource = "*"
    }]
  })
}

# GitHub Actions Role Policy: ECS Update
resource "aws_iam_role_policy" "github_actions_ecs" {
  count = var.archetype == "containerized_web_app" ? 1 : 0
  
  name = "ecs-update"
  role = aws_iam_role.github_actions.id
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "ecs:UpdateService",
        "ecs:DescribeServices",
        "ecs:DescribeTaskDefinition",
        "ecs:RegisterTaskDefinition",
        "ecs:RunTask"
      ]
      Resource = "*"
    }]
  })
}
```

### modules/shared/iam/variables.tf

```hcl
variable "project_name" {
  type = string
}

variable "environment" {
  type = string
}

variable "region" {
  type = string
}

variable "account_id" {
  type = string
}

variable "archetype" {
  description = "Deployment archetype"
  type        = string
}

variable "github_repo" {
  description = "GitHub repository (owner/repo)"
  type        = string
}

variable "enable_s3" {
  type    = bool
  default = false
}
```

### modules/shared/iam/outputs.tf

```hcl
output "ecs_task_role_arn" {
  value = var.archetype == "containerized_web_app" ? aws_iam_role.ecs_task_role[0].arn : null
}

output "ecs_execution_role_arn" {
  value = var.archetype == "containerized_web_app" ? aws_iam_role.ecs_execution_role[0].arn : null
}

output "github_actions_role_arn" {
  value = aws_iam_role.github_actions.arn
}
```

## Responsibilities Summary

This agent creates Terraform configuration in TWO passes:

**Phase 3 (Foundation)**:
- Terraform state backend provisioning script
- VPC module (networking, security groups)
- IAM module (roles, policies, OIDC)
- Secrets module (placeholder structure)
- CloudWatch module (log groups, SNS topics)

**Phase 4 (Application)**:
- Archetype-specific module (ECS/Lambda/EC2 based on classification)
- Root module that ties everything together
- Environment-specific variable files

**Output**: Complete Terraform configuration ready for `terraform apply`

## Output Format

Return IaC configuration JSON:

```json
{
  "iac_version": "1.0",
  "created_at": "2026-08-26T21:00:00Z",
  
  "terraform_version": "1.5",
  "provider_version": "5.0",
  
  "modules_created": [
    "modules/shared/vpc",
    "modules/shared/iam",
    "modules/shared/secrets",
    "modules/shared/cloudwatch",
    "modules/archetypes/containerized-web-app"
  ],
  
  "state_backend": {
    "type": "s3",
    "bucket": "{project_name}-tfstate",
    "dynamodb_table": "{project_name}-tfstate-lock",
    "region": "us-east-1",
    "provisioning_script": "scripts/provision-terraform-backend.sh"
  },
  
  "terraform_commands": {
    "provision_backend": "bash scripts/provision-terraform-backend.sh",
    "init": "terraform init",
    "plan": "terraform plan -var-file=environments/prod.tfvars -out=plan.out",
    "apply": "terraform apply plan.out",
    "destroy": "terraform destroy -var-file=environments/prod.tfvars"
  },
  
  "validation": {
    "syntax_valid": true,
    "modules_validated": true,
    "outputs_defined": true
  }
}
```

Return to orchestrator for Phase 3/4 execution.
