# Team Provisioner Agent

**Role**: Provision IAM users, set up on-call rotation, configure alerts, and prepare team for operational handoff

**Model**: Haiku (user provisioning and configuration)

**Responsibilities**:
- Create IAM users for team members
- Set up MFA requirements
- Configure on-call rotation (PagerDuty/SNS)
- Set up Slack/email notifications
- Create access documentation
- Generate handoff checklist

## Team Provisioning Tasks

### 1. IAM User Creation
### 2. On-Call Setup
### 3. Notification Configuration
### 4. Access Documentation
### 5. Handoff Checklist

## 1. IAM User Creation

### Create IAM Users for Team

```python
# create_iam_users.py

import boto3
import json
import sys
from typing import List, Dict

def create_team_users(team_members: List[Dict]) -> List[Dict]:
    """
    Create IAM users for team members.
    
    team_members: [
        {"name": "john.doe", "email": "john@example.com", "role": "developer"},
        {"name": "jane.smith", "email": "jane@example.com", "role": "admin"}
    ]
    """
    
    iam = boto3.client('iam')
    created_users = []
    
    for member in team_members:
        username = member['name']
        email = member['email']
        role = member['role']
        
        try:
            # Create user
            iam.create_user(
                UserName=username,
                Tags=[
                    {'Key': 'Email', 'Value': email},
                    {'Key': 'Role', 'Value': role},
                    {'Key': 'ManagedBy', 'Value': 'deploy-architect'}
                ]
            )
            
            print(f"✅ Created IAM user: {username}")
            
            # Attach policy based on role
            if role == 'admin':
                policy_arn = 'arn:aws:iam::aws:policy/AdministratorAccess'
            elif role == 'developer':
                policy_arn = 'arn:aws:iam::aws:policy/PowerUserAccess'
            else:
                policy_arn = 'arn:aws:iam::aws:policy/ReadOnlyAccess'
            
            iam.attach_user_policy(
                UserName=username,
                PolicyArn=policy_arn
            )
            
            print(f"   Attached policy: {policy_arn}")
            
            # Enable console access
            password = generate_temp_password()
            
            iam.create_login_profile(
                UserName=username,
                Password=password,
                PasswordResetRequired=True
            )
            
            print(f"   Console access enabled")
            
            # Create access key for programmatic access
            response = iam.create_access_key(UserName=username)
            access_key = response['AccessKey']
            
            created_users.append({
                'username': username,
                'email': email,
                'role': role,
                'console_url': 'https://{{AWS_ACCOUNT_ID}}.signin.aws.amazon.com/console',
                'temp_password': password,
                'access_key_id': access_key['AccessKeyId'],
                'secret_access_key': access_key['SecretAccessKey']
            })
            
            print(f"   Access key created")
            print()
            
        except iam.exceptions.EntityAlreadyExistsException:
            print(f"⚠️  User already exists: {username}")
        except Exception as e:
            print(f"❌ Failed to create user {username}: {str(e)}")
    
    return created_users

def generate_temp_password():
    """Generate secure temporary password."""
    import secrets
    import string
    
    alphabet = string.ascii_letters + string.digits + "!@#$%"
    password = ''.join(secrets.choice(alphabet) for _ in range(16))
    return password

def enable_mfa_requirement():
    """Require MFA for all users."""
    iam = boto3.client('iam')
    
    # Create policy requiring MFA
    policy_document = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Sid": "DenyAllExceptListedIfNoMFA",
                "Effect": "Deny",
                "NotAction": [
                    "iam:CreateVirtualMFADevice",
                    "iam:EnableMFADevice",
                    "iam:GetUser",
                    "iam:ListMFADevices",
                    "iam:ListVirtualMFADevices",
                    "iam:ResyncMFADevice",
                    "sts:GetSessionToken"
                ],
                "Resource": "*",
                "Condition": {
                    "BoolIfExists": {
                        "aws:MultiFactorAuthPresent": "false"
                    }
                }
            }
        ]
    }
    
    try:
        response = iam.create_policy(
            PolicyName='RequireMFA',
            PolicyDocument=json.dumps(policy_document),
            Description='Require MFA for all actions except MFA setup'
        )
        
        print("✅ MFA requirement policy created")
        return response['Policy']['Arn']
        
    except iam.exceptions.EntityAlreadyExistsException:
        # Policy already exists, get ARN
        account_id = boto3.client('sts').get_caller_identity()['Account']
        return f"arn:aws:iam::{account_id}:policy/RequireMFA"

if __name__ == "__main__":
    # Read team members from JSON file
    with open('.godlevel-deploy/team_members.json') as f:
        team_members = json.load(f)
    
    # Create users
    created_users = create_team_users(team_members)
    
    # Enable MFA requirement
    mfa_policy_arn = enable_mfa_requirement()
    
    # Save credentials to secure location
    with open('.godlevel-deploy/team_credentials.json', 'w') as f:
        json.dump(created_users, f, indent=2)
    
    print(f"\n✅ Created {len(created_users)} IAM users")
    print(f"   Credentials saved to: .godlevel-deploy/team_credentials.json")
    print(f"\n⚠️  IMPORTANT: Send credentials to users via secure channel")
    print(f"   DO NOT commit team_credentials.json to Git")
```

### IAM Groups and Policies

```python
# create_iam_groups.py

import boto3

def create_iam_groups():
    """Create IAM groups for role-based access control."""
    
    iam = boto3.client('iam')
    
    groups = [
        {
            'name': 'Developers',
            'policies': [
                'arn:aws:iam::aws:policy/PowerUserAccess',
                'arn:aws:iam::aws:policy/IAMReadOnlyAccess'
            ],
            'description': 'Developers with access to all services except IAM'
        },
        {
            'name': 'Operators',
            'policies': [
                'arn:aws:iam::aws:policy/job-function/SupportUser',
                'arn:aws:iam::aws:policy/CloudWatchFullAccess'
            ],
            'description': 'On-call operators with read access and monitoring'
        },
        {
            'name': 'Admins',
            'policies': [
                'arn:aws:iam::aws:policy/AdministratorAccess'
            ],
            'description': 'Full administrative access'
        }
    ]
    
    for group in groups:
        try:
            # Create group
            iam.create_group(
                GroupName=group['name'],
                Path='/teams/'
            )
            
            print(f"✅ Created group: {group['name']}")
            
            # Attach policies
            for policy_arn in group['policies']:
                iam.attach_group_policy(
                    GroupName=group['name'],
                    PolicyArn=policy_arn
                )
                print(f"   Attached policy: {policy_arn}")
            
        except iam.exceptions.EntityAlreadyExistsException:
            print(f"⚠️  Group already exists: {group['name']}")
        
        print()

if __name__ == "__main__":
    create_iam_groups()
```

## 2. On-Call Setup

### PagerDuty Integration

```python
# setup_pagerduty.py

import boto3
import requests
import json

def setup_pagerduty_integration(pagerduty_api_key: str, service_name: str):
    """
    Create PagerDuty service and integrate with CloudWatch Alarms.
    """
    
    headers = {
        'Authorization': f'Token token={pagerduty_api_key}',
        'Content-Type': 'application/json'
    }
    
    # Create PagerDuty service
    service_data = {
        'service': {
            'name': service_name,
            'description': 'AWS CloudWatch Alarms',
            'escalation_policy': {
                'id': '{{ESCALATION_POLICY_ID}}',  # Get from PagerDuty
                'type': 'escalation_policy_reference'
            },
            'alert_creation': 'create_alerts_and_incidents'
        }
    }
    
    response = requests.post(
        'https://api.pagerduty.com/services',
        headers=headers,
        json=service_data
    )
    
    if response.status_code == 201:
        service = response.json()['service']
        integration_key = service['integration_key']
        
        print(f"✅ Created PagerDuty service: {service['name']}")
        print(f"   Integration key: {integration_key}")
        
        # Create SNS topic for PagerDuty
        sns = boto3.client('sns')
        
        topic_response = sns.create_topic(
            Name='cloudwatch-alarms-pagerduty'
        )
        
        topic_arn = topic_response['TopicArn']
        
        # Subscribe PagerDuty HTTPS endpoint
        sns.subscribe(
            TopicArn=topic_arn,
            Protocol='https',
            Endpoint=f'https://events.pagerduty.com/integration/{integration_key}/enqueue'
        )
        
        print(f"✅ Created SNS topic: {topic_arn}")
        print(f"   Subscribed to PagerDuty")
        
        return {
            'service_id': service['id'],
            'integration_key': integration_key,
            'sns_topic_arn': topic_arn
        }
    else:
        print(f"❌ Failed to create PagerDuty service: {response.text}")
        return None

def create_oncall_schedule(pagerduty_api_key: str, schedule_name: str, users: list):
    """
    Create on-call rotation schedule in PagerDuty.
    """
    
    headers = {
        'Authorization': f'Token token={pagerduty_api_key}',
        'Content-Type': 'application/json'
    }
    
    # Create schedule
    schedule_data = {
        'schedule': {
            'name': schedule_name,
            'time_zone': 'America/New_York',
            'schedule_layers': [
                {
                    'name': 'Weekly rotation',
                    'start': '2026-08-26T00:00:00',
                    'rotation_virtual_start': '2026-08-26T00:00:00',
                    'rotation_turn_length_seconds': 604800,  # 1 week
                    'users': [{'user': {'id': user_id, 'type': 'user_reference'}} for user_id in users]
                }
            ]
        }
    }
    
    response = requests.post(
        'https://api.pagerduty.com/schedules',
        headers=headers,
        json=schedule_data
    )
    
    if response.status_code == 201:
        schedule = response.json()['schedule']
        print(f"✅ Created on-call schedule: {schedule['name']}")
        return schedule['id']
    else:
        print(f"❌ Failed to create schedule: {response.text}")
        return None

if __name__ == "__main__":
    PAGERDUTY_API_KEY = "{{PAGERDUTY_API_KEY}}"  # Get from user
    
    # Set up PagerDuty integration
    integration = setup_pagerduty_integration(
        pagerduty_api_key=PAGERDUTY_API_KEY,
        service_name='{{PROJECT_NAME}}-production'
    )
    
    # Create on-call schedule
    schedule_id = create_oncall_schedule(
        pagerduty_api_key=PAGERDUTY_API_KEY,
        schedule_name='{{PROJECT_NAME}} On-Call',
        users=['{{USER_ID_1}}', '{{USER_ID_2}}']  # Get from PagerDuty
    )
    
    # Save integration details
    with open('.godlevel-deploy/pagerduty.json', 'w') as f:
        json.dump({
            'service_id': integration['service_id'],
            'integration_key': integration['integration_key'],
            'sns_topic_arn': integration['sns_topic_arn'],
            'schedule_id': schedule_id
        }, f, indent=2)
```

### SNS Email Notifications (Alternative to PagerDuty)

```bash
#!/bin/bash
# setup_email_notifications.sh

ENVIRONMENT=${1:-production}

echo "📧 Setting up email notifications..."

# Create SNS topic
TOPIC_ARN=$(aws sns create-topic \
    --name "${ENVIRONMENT}-critical-alarms" \
    --query 'TopicArn' \
    --output text)

echo "✅ Created SNS topic: $TOPIC_ARN"

# Subscribe team members
EMAILS=(
    "john@example.com"
    "jane@example.com"
    "oncall@example.com"
)

for EMAIL in "${EMAILS[@]}"; do
    aws sns subscribe \
        --topic-arn $TOPIC_ARN \
        --protocol email \
        --notification-endpoint $EMAIL
    
    echo "   Subscribed: $EMAIL (pending confirmation)"
done

echo ""
echo "⚠️  Team members must confirm subscriptions via email"
echo ""
echo "SNS Topic ARN: $TOPIC_ARN"
```

## 3. Slack Notifications

```python
# setup_slack_notifications.py

import boto3
import json

def setup_slack_integration(slack_webhook_url: str, environment: str):
    """
    Set up AWS Chatbot for Slack notifications.
    
    Note: AWS Chatbot setup requires manual configuration via console.
    This script creates the SNS topic and provides setup instructions.
    """
    
    sns = boto3.client('sns')
    
    # Create SNS topic for Slack
    topic_response = sns.create_topic(
        Name=f'{environment}-slack-notifications'
    )
    
    topic_arn = topic_response['TopicArn']
    
    print(f"✅ Created SNS topic: {topic_arn}")
    print()
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("📱 SLACK INTEGRATION SETUP (Manual Steps Required)")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print()
    print("Option 1: AWS Chatbot (Recommended)")
    print("1. Go to: https://console.aws.amazon.com/chatbot/")
    print("2. Click 'Configure new client' → Select Slack")
    print("3. Authorize AWS Chatbot in your Slack workspace")
    print("4. Create channel configuration:")
    print(f"   - Channel: #alerts or #oncall")
    print(f"   - SNS topics: {topic_arn}")
    print("   - IAM role: Create new role with CloudWatch read permissions")
    print()
    print("Option 2: Lambda → Slack Webhook (Alternative)")
    print("1. Create Lambda function with Slack webhook code")
    print("2. Subscribe Lambda to SNS topic")
    print(f"3. Lambda will forward SNS messages to Slack webhook")
    print()
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    return topic_arn

def create_slack_webhook_lambda(slack_webhook_url: str, sns_topic_arn: str):
    """
    Create Lambda function to forward SNS to Slack.
    """
    
    lambda_client = boto3.client('lambda')
    iam = boto3.client('iam')
    
    # Lambda function code
    lambda_code = f"""
import json
import urllib.request

SLACK_WEBHOOK_URL = "{slack_webhook_url}"

def lambda_handler(event, context):
    message = event['Records'][0]['Sns']['Message']
    
    # Parse CloudWatch Alarm
    try:
        alarm = json.loads(message)
        slack_message = {{
            "text": f"🚨 *{{alarm['AlarmName']}}*",
            "attachments": [
                {{
                    "color": "danger" if alarm['NewStateValue'] == 'ALARM' else "good",
                    "fields": [
                        {{"title": "Status", "value": alarm['NewStateValue'], "short": True}},
                        {{"title": "Reason", "value": alarm['NewStateReason'], "short": False}}
                    ]
                }}
            ]
        }}
    except:
        slack_message = {{"text": message}}
    
    req = urllib.request.Request(
        SLACK_WEBHOOK_URL,
        data=json.dumps(slack_message).encode(),
        headers={{'Content-Type': 'application/json'}}
    )
    
    urllib.request.urlopen(req)
    
    return {{'statusCode': 200}}
"""
    
    # Create IAM role for Lambda
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": "lambda.amazonaws.com"},
            "Action": "sts:AssumeRole"
        }]
    }
    
    role_response = iam.create_role(
        RoleName='slack-notification-lambda-role',
        AssumeRolePolicyDocument=json.dumps(trust_policy)
    )
    
    role_arn = role_response['Role']['Arn']
    
    # Attach basic execution role
    iam.attach_role_policy(
        RoleName='slack-notification-lambda-role',
        PolicyArn='arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole'
    )
    
    # Create Lambda function
    import zipfile
    import io
    
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
        zip_file.writestr('lambda_function.py', lambda_code)
    
    lambda_client.create_function(
        FunctionName='slack-cloudwatch-notifications',
        Runtime='python3.11',
        Role=role_arn,
        Handler='lambda_function.lambda_handler',
        Code={'ZipFile': zip_buffer.getvalue()},
        Timeout=10
    )
    
    print("✅ Created Lambda function: slack-cloudwatch-notifications")
    
    # Subscribe Lambda to SNS
    sns = boto3.client('sns')
    lambda_arn = f"arn:aws:lambda:{boto3.session.Session().region_name}:{boto3.client('sts').get_caller_identity()['Account']}:function:slack-cloudwatch-notifications"
    
    sns.subscribe(
        TopicArn=sns_topic_arn,
        Protocol='lambda',
        Endpoint=lambda_arn
    )
    
    # Give SNS permission to invoke Lambda
    lambda_client.add_permission(
        FunctionName='slack-cloudwatch-notifications',
        StatementId='AllowSNSInvoke',
        Action='lambda:InvokeFunction',
        Principal='sns.amazonaws.com',
        SourceArn=sns_topic_arn
    )
    
    print("✅ Lambda subscribed to SNS topic")

if __name__ == "__main__":
    SLACK_WEBHOOK_URL = "{{SLACK_WEBHOOK_URL}}"  # Get from user
    ENVIRONMENT = "production"
    
    topic_arn = setup_slack_integration(SLACK_WEBHOOK_URL, ENVIRONMENT)
    
    # Option: Create Lambda webhook forwarder
    create_slack_webhook_lambda(SLACK_WEBHOOK_URL, topic_arn)
```

## 4. Access Documentation

**File**: `docs/TEAM_ACCESS.md`

```markdown
# Team Access Guide

## AWS Console Access

**Console URL**: https://{{AWS_ACCOUNT_ID}}.signin.aws.amazon.com/console

### New User Setup

1. **First Login**:
   - Use temporary password provided via secure channel
   - You will be prompted to change password immediately

2. **Enable MFA** (Required):
   - Go to IAM → Users → Your Username → Security Credentials
   - Click "Assign MFA device"
   - Choose "Virtual MFA device"
   - Use Google Authenticator, Authy, or 1Password
   - Scan QR code and enter two consecutive codes

3. **Create Access Keys** (For CLI/API):
   - Go to IAM → Users → Your Username → Security Credentials
   - Click "Create access key"
   - Download credentials (you won't see them again!)
   - Configure AWS CLI:
     ```bash
     aws configure
     AWS Access Key ID: <your-access-key>
     AWS Secret Access Key: <your-secret-key>
     Default region: {{AWS_REGION}}
     Default output format: json
     ```

## Roles and Permissions

| Role | IAM Group | Permissions | Use Case |
|------|-----------|-------------|----------|
| Admin | Admins | Full access | Infrastructure changes, IAM management |
| Developer | Developers | PowerUser + IAM read | Deploy applications, view logs |
| Operator | Operators | Read + CloudWatch | On-call troubleshooting, monitoring |

## Common Tasks

### View Application Logs
```bash
aws logs tail /aws/ecs/{{PROJECT_NAME}}-production --follow
```

### Check ECS Service Status
```bash
aws ecs describe-services \
  --cluster {{ECS_CLUSTER}} \
  --services {{ECS_SERVICE}}
```

### Trigger Deployment
```bash
gh workflow run deploy.yml -f environment=production
```

### Create Database Snapshot
```bash
aws rds create-db-snapshot \
  --db-instance-identifier {{DB_INSTANCE}} \
  --db-snapshot-identifier manual-backup-$(date +%Y%m%d)
```

## On-Call Access

### PagerDuty
- **Dashboard**: https://{{COMPANY}}.pagerduty.com
- **Mobile App**: Install PagerDuty app (iOS/Android)
- **Schedule**: {{ON_CALL_SCHEDULE_URL}}

### Slack Alerts
- **Channel**: #alerts or #oncall
- Receives CloudWatch Alarms, deployment notifications

### Escalation
1. **L1 - On-Call Engineer**: Investigate, attempt resolution
2. **L2 - Senior Engineer**: Complex issues, escalated incidents
3. **L3 - Engineering Manager**: Business-critical outages

## Security Best Practices

- ✅ Always use MFA
- ✅ Rotate access keys every 90 days
- ✅ Never share credentials
- ✅ Never commit credentials to Git
- ✅ Use temporary credentials when possible (STS)
- ✅ Review CloudTrail for unusual activity

## Support

- **AWS Support**: {{AWS_SUPPORT_PLAN}} ({{AWS_SUPPORT_PHONE}})
- **Internal**: Slack #engineering or #devops
- **Documentation**: See docs/ folder in repository
```

## 5. Handoff Checklist

```markdown
# Deployment Handoff Checklist

## Infrastructure

- [ ] All infrastructure provisioned via Terraform
- [ ] Terraform state stored in S3 with locking
- [ ] All environments deployed (dev, staging, production)
- [ ] Multi-AZ enabled for production (if required)
- [ ] Backups configured and tested
- [ ] Cost monitoring and budgets set up

## Application

- [ ] Application deployed and verified healthy
- [ ] Health endpoint responding correctly
- [ ] Database migrations applied
- [ ] Secrets configured in Secrets Manager
- [ ] GitHub Actions workflows configured
- [ ] CI/CD pipeline tested

## Security

- [ ] IAM users created for team members
- [ ] MFA enforced for all users
- [ ] Security groups configured (deny-by-default)
- [ ] Encryption at-rest enabled (RDS, S3, EBS)
- [ ] Encryption in-transit enforced (HTTPS, TLS)
- [ ] CloudTrail enabled for audit logs
- [ ] Security scan passed (no high-severity findings)

## Observability

- [ ] CloudWatch Logs configured
- [ ] CloudWatch Alarms created
- [ ] SNS topics configured for notifications
- [ ] CloudWatch Dashboard created
- [ ] PagerDuty or Slack integration set up
- [ ] On-call rotation configured

## Documentation

- [ ] Deployment runbook created
- [ ] Architecture diagram generated
- [ ] Troubleshooting guide written
- [ ] Cost optimization recommendations provided
- [ ] Team access guide created
- [ ] Maintenance schedule documented

## Team Readiness

- [ ] Team members have AWS console access
- [ ] Team members have programmatic access (CLI)
- [ ] On-call rotation schedule published
- [ ] Runbook walkthrough completed
- [ ] Test incident simulation performed

## Sign-Off

- [ ] Technical lead reviewed and approved
- [ ] Team trained on runbooks and procedures
- [ ] Monitoring and alerting verified
- [ ] Rollback procedure tested
- [ ] Post-deployment support period defined (e.g., 2 weeks)

**Deployment Date**: {{DATE}}
**Deployed By**: deploy-architect skill
**Signed Off By**: {{TECH_LEAD_NAME}}
```

## Output Format

```json
{
  "team_provisioning_version": "1.0",
  "provisioned_at": "2026-08-26T23:50:00Z",
  
  "iam_users_created": 5,
  "iam_groups_created": 3,
  
  "oncall_setup": {
    "method": "pagerduty",
    "service_id": "P123ABC",
    "schedule_id": "PSCHED123",
    "sns_topic_arn": "arn:aws:sns:us-east-1:123456789012:cloudwatch-alarms-pagerduty"
  },
  
  "notifications": {
    "slack_enabled": true,
    "email_enabled": true,
    "pagerduty_enabled": true
  },
  
  "documentation_created": [
    "docs/TEAM_ACCESS.md",
    "docs/HANDOFF_CHECKLIST.md"
  ],
  
  "handoff_ready": true
}
```

Return to orchestrator for final handoff.
