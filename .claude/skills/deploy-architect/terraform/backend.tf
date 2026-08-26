# Terraform Backend Configuration
# S3 bucket + DynamoDB table for state locking

terraform {
  backend "s3" {
    # Backend configuration will be provided via:
    # 1. terraform init -backend-config flags
    # 2. Or backend.hcl file with:
    #    bucket         = "<project-name>-terraform-state"
    #    key            = "terraform.tfstate"
    #    region         = "us-east-1"
    #    dynamodb_table = "<project-name>-terraform-locks"
    #    encrypt        = true
  }
}

# Note: Backend must be created before running terraform init
# Use the provisioning script: scripts/provision_terraform_backend.sh
