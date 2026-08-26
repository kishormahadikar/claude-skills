#!/bin/bash
# Provision Terraform Backend (S3 + DynamoDB)
# Run this ONCE before terraform init

set -e

PROJECT_NAME="${1:-myapp}"
AWS_REGION="${2:-us-east-1}"

BUCKET_NAME="${PROJECT_NAME}-terraform-state"
DYNAMODB_TABLE="${PROJECT_NAME}-terraform-locks"

echo "========================================="
echo "Provisioning Terraform Backend"
echo "========================================="
echo "Project: $PROJECT_NAME"
echo "Region: $AWS_REGION"
echo "S3 Bucket: $BUCKET_NAME"
echo "DynamoDB Table: $DYNAMODB_TABLE"
echo ""

# Check if AWS CLI is configured
if ! aws sts get-caller-identity &>/dev/null; then
    echo "ERROR: AWS CLI not configured. Run 'aws configure' first."
    exit 1
fi

ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "AWS Account: $ACCOUNT_ID"
echo ""

# Create S3 bucket
echo "Creating S3 bucket..."
if aws s3api head-bucket --bucket "$BUCKET_NAME" 2>/dev/null; then
    echo "✓ Bucket already exists: $BUCKET_NAME"
else
    if [ "$AWS_REGION" = "us-east-1" ]; then
        aws s3api create-bucket \
            --bucket "$BUCKET_NAME" \
            --region "$AWS_REGION"
    else
        aws s3api create-bucket \
            --bucket "$BUCKET_NAME" \
            --region "$AWS_REGION" \
            --create-bucket-configuration LocationConstraint="$AWS_REGION"
    fi
    echo "✓ Created bucket: $BUCKET_NAME"
fi

# Enable versioning
echo "Enabling versioning..."
aws s3api put-bucket-versioning \
    --bucket "$BUCKET_NAME" \
    --versioning-configuration Status=Enabled
echo "✓ Versioning enabled"

# Enable encryption
echo "Enabling encryption..."
aws s3api put-bucket-encryption \
    --bucket "$BUCKET_NAME" \
    --server-side-encryption-configuration '{
        "Rules": [{
            "ApplyServerSideEncryptionByDefault": {
                "SSEAlgorithm": "AES256"
            }
        }]
    }'
echo "✓ Encryption enabled"

# Block public access
echo "Blocking public access..."
aws s3api put-public-access-block \
    --bucket "$BUCKET_NAME" \
    --public-access-block-configuration \
        BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
echo "✓ Public access blocked"

# Create DynamoDB table
echo ""
echo "Creating DynamoDB table..."
if aws dynamodb describe-table --table-name "$DYNAMODB_TABLE" --region "$AWS_REGION" &>/dev/null; then
    echo "✓ Table already exists: $DYNAMODB_TABLE"
else
    aws dynamodb create-table \
        --table-name "$DYNAMODB_TABLE" \
        --attribute-definitions AttributeName=LockID,AttributeType=S \
        --key-schema AttributeName=LockID,KeyType=HASH \
        --billing-mode PAY_PER_REQUEST \
        --region "$AWS_REGION" \
        --tags Key=Project,Value="$PROJECT_NAME" Key=ManagedBy,Value=deploy-architect

    echo "Waiting for table to become active..."
    aws dynamodb wait table-exists --table-name "$DYNAMODB_TABLE" --region "$AWS_REGION"
    echo "✓ Created table: $DYNAMODB_TABLE"
fi

# Generate backend.hcl
BACKEND_HCL="backend.hcl"
echo ""
echo "Generating $BACKEND_HCL..."
cat > "$BACKEND_HCL" <<EOF
bucket         = "$BUCKET_NAME"
key            = "terraform.tfstate"
region         = "$AWS_REGION"
dynamodb_table = "$DYNAMODB_TABLE"
encrypt        = true
EOF
echo "✓ Created $BACKEND_HCL"

echo ""
echo "========================================="
echo "Backend provisioned successfully!"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. Initialize Terraform:"
echo "   cd terraform"
echo "   terraform init -backend-config=../backend.hcl"
echo ""
echo "2. Select workspace (for multi-environment):"
echo "   terraform workspace new dev"
echo "   terraform workspace select dev"
echo ""
echo "3. Plan deployment:"
echo "   terraform plan -var-file=environments/dev.tfvars"
echo ""
echo "4. Apply (with approval):"
echo "   terraform apply -var-file=environments/dev.tfvars"
echo ""
