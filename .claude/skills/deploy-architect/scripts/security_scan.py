#!/usr/bin/env python3
"""
Security Scan Script
Validates security configurations against AWS best practices
"""

import sys
import json
import boto3
from typing import Dict, List, Any

def check_vpc_security(ec2_client, project_name: str, environment: str) -> List[Dict[str, Any]]:
    """Check VPC security configurations"""
    findings = []

    try:
        # Find VPC
        vpcs = ec2_client.describe_vpcs(
            Filters=[
                {'Name': 'tag:Project', 'Values': [project_name]},
                {'Name': 'tag:Environment', 'Values': [environment]}
            ]
        )

        if not vpcs['Vpcs']:
            return findings

        vpc_id = vpcs['Vpcs'][0]['VpcId']

        # Check security groups
        security_groups = ec2_client.describe_security_groups(
            Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}]
        )

        for sg in security_groups['SecurityGroups']:
            # Check for overly permissive rules
            for rule in sg.get('IpPermissions', []):
                for ip_range in rule.get('IpRanges', []):
                    if ip_range.get('CidrIp') == '0.0.0.0/0':
                        # Allowed only for ALB on ports 80/443
                        if not ('alb' in sg['GroupName'].lower() and rule.get('FromPort') in [80, 443]):
                            findings.append({
                                'severity': 'HIGH',
                                'resource': f"SecurityGroup/{sg['GroupId']}",
                                'issue': f"Overly permissive ingress rule allowing 0.0.0.0/0 on port {rule.get('FromPort', 'all')}",
                                'recommendation': "Restrict to specific IP ranges or security groups"
                            })

        # Check for flow logs
        flow_logs = ec2_client.describe_flow_logs(
            Filters=[{'Name': 'resource-id', 'Values': [vpc_id]}]
        )

        if not flow_logs['FlowLogs']:
            findings.append({
                'severity': 'MEDIUM',
                'resource': f"VPC/{vpc_id}",
                'issue': "VPC Flow Logs not enabled",
                'recommendation': "Enable VPC Flow Logs for security monitoring"
            })

    except Exception as e:
        findings.append({
            'severity': 'ERROR',
            'resource': 'VPC',
            'issue': f"Failed to check VPC security: {str(e)}",
            'recommendation': "Investigate error"
        })

    return findings

def check_rds_security(rds_client, project_name: str, environment: str) -> List[Dict[str, Any]]:
    """Check RDS security configurations"""
    findings = []

    try:
        db_instance_id = f"{project_name}-{environment}-db"

        response = rds_client.describe_db_instances(
            DBInstanceIdentifier=db_instance_id
        )

        if not response['DBInstances']:
            return findings

        db = response['DBInstances'][0]

        # Check public accessibility
        if db.get('PubliclyAccessible', False):
            findings.append({
                'severity': 'CRITICAL',
                'resource': f"RDS/{db_instance_id}",
                'issue': "Database is publicly accessible",
                'recommendation': "Set PubliclyAccessible to false"
            })

        # Check encryption at rest
        if not db.get('StorageEncrypted', False):
            findings.append({
                'severity': 'HIGH',
                'resource': f"RDS/{db_instance_id}",
                'issue': "Storage encryption not enabled",
                'recommendation': "Enable encryption at rest"
            })

        # Check automated backups
        if db.get('BackupRetentionPeriod', 0) == 0:
            findings.append({
                'severity': 'HIGH',
                'resource': f"RDS/{db_instance_id}",
                'issue': "Automated backups disabled",
                'recommendation': "Enable automated backups with retention ≥7 days"
            })

        # Check deletion protection (production only)
        if environment == 'production' and not db.get('DeletionProtection', False):
            findings.append({
                'severity': 'MEDIUM',
                'resource': f"RDS/{db_instance_id}",
                'issue': "Deletion protection not enabled in production",
                'recommendation': "Enable deletion protection"
            })

    except rds_client.exceptions.DBInstanceNotFoundFault:
        pass  # No RDS instance for this archetype
    except Exception as e:
        findings.append({
            'severity': 'ERROR',
            'resource': 'RDS',
            'issue': f"Failed to check RDS security: {str(e)}",
            'recommendation': "Investigate error"
        })

    return findings

def check_s3_security(s3_client, project_name: str, environment: str) -> List[Dict[str, Any]]:
    """Check S3 bucket security configurations"""
    findings = []

    try:
        bucket_name = f"{project_name}-{environment}-site"

        # Check if bucket exists
        try:
            s3_client.head_bucket(Bucket=bucket_name)
        except:
            return findings  # Bucket doesn't exist for this archetype

        # Check public access block
        try:
            public_access = s3_client.get_public_access_block(Bucket=bucket_name)
            config = public_access['PublicAccessBlockConfiguration']

            if not all([
                config.get('BlockPublicAcls', False),
                config.get('IgnorePublicAcls', False),
                config.get('BlockPublicPolicy', False),
                config.get('RestrictPublicBuckets', False)
            ]):
                findings.append({
                    'severity': 'HIGH',
                    'resource': f"S3/{bucket_name}",
                    'issue': "Public access block not fully enabled",
                    'recommendation': "Enable all public access block settings"
                })
        except s3_client.exceptions.NoSuchPublicAccessBlockConfiguration:
            findings.append({
                'severity': 'HIGH',
                'resource': f"S3/{bucket_name}",
                'issue': "Public access block not configured",
                'recommendation': "Configure public access block"
            })

        # Check encryption
        try:
            encryption = s3_client.get_bucket_encryption(Bucket=bucket_name)
        except s3_client.exceptions.ServerSideEncryptionConfigurationNotFoundError:
            findings.append({
                'severity': 'MEDIUM',
                'resource': f"S3/{bucket_name}",
                'issue': "Bucket encryption not enabled",
                'recommendation': "Enable default encryption"
            })

        # Check versioning (for state buckets)
        if 'terraform-state' in bucket_name:
            versioning = s3_client.get_bucket_versioning(Bucket=bucket_name)
            if versioning.get('Status') != 'Enabled':
                findings.append({
                    'severity': 'HIGH',
                    'resource': f"S3/{bucket_name}",
                    'issue': "Versioning not enabled for state bucket",
                    'recommendation': "Enable versioning"
                })

    except Exception as e:
        findings.append({
            'severity': 'ERROR',
            'resource': 'S3',
            'issue': f"Failed to check S3 security: {str(e)}",
            'recommendation': "Investigate error"
        })

    return findings

def check_iam_security(iam_client) -> List[Dict[str, Any]]:
    """Check IAM security configurations"""
    findings = []

    try:
        # Check for users with inline policies (should use managed policies)
        users = iam_client.list_users()
        for user in users['Users']:
            inline_policies = iam_client.list_user_policies(UserName=user['UserName'])
            if inline_policies['PolicyNames']:
                findings.append({
                    'severity': 'MEDIUM',
                    'resource': f"IAM User/{user['UserName']}",
                    'issue': "User has inline policies instead of managed policies",
                    'recommendation': "Use managed policies for better governance"
                })

        # Check for unused credentials (access keys older than 90 days)
        for user in users['Users']:
            access_keys = iam_client.list_access_keys(UserName=user['UserName'])
            for key in access_keys['AccessKeyMetadata']:
                if key['Status'] == 'Active':
                    age_days = (boto3.utils.datetime2timestamp(key['CreateDate']) - boto3.utils.datetime2timestamp(boto3.utils.parse_timestamp('now'))) / 86400
                    if age_days > 90:
                        findings.append({
                            'severity': 'MEDIUM',
                            'resource': f"IAM Access Key/{key['AccessKeyId']}",
                            'issue': f"Access key is {int(age_days)} days old",
                            'recommendation': "Rotate access keys regularly (every 90 days)"
                        })

    except Exception as e:
        findings.append({
            'severity': 'ERROR',
            'resource': 'IAM',
            'issue': f"Failed to check IAM security: {str(e)}",
            'recommendation': "Investigate error"
        })

    return findings

def main():
    if len(sys.argv) < 4:
        print("Usage: security_scan.py <project-name> <environment> <region>")
        sys.exit(1)

    project_name = sys.argv[1]
    environment = sys.argv[2]
    region = sys.argv[3]

    print(f"Running security scan for {project_name}/{environment} in {region}...")
    print()

    # Initialize clients
    ec2_client = boto3.client('ec2', region_name=region)
    rds_client = boto3.client('rds', region_name=region)
    s3_client = boto3.client('s3', region_name=region)
    iam_client = boto3.client('iam')

    # Run checks
    all_findings = []
    all_findings.extend(check_vpc_security(ec2_client, project_name, environment))
    all_findings.extend(check_rds_security(rds_client, project_name, environment))
    all_findings.extend(check_s3_security(s3_client, project_name, environment))
    all_findings.extend(check_iam_security(iam_client))

    # Sort by severity
    severity_order = {'CRITICAL': 0, 'HIGH': 1, 'MEDIUM': 2, 'LOW': 3, 'ERROR': 4}
    all_findings.sort(key=lambda x: severity_order.get(x['severity'], 99))

    # Print results
    if not all_findings:
        print("✓ No security issues found!")
        sys.exit(0)

    print(f"Found {len(all_findings)} security finding(s):\n")

    for i, finding in enumerate(all_findings, 1):
        print(f"{i}. [{finding['severity']}] {finding['resource']}")
        print(f"   Issue: {finding['issue']}")
        print(f"   Recommendation: {finding['recommendation']}")
        print()

    # Exit with error if critical or high severity findings
    critical_count = sum(1 for f in all_findings if f['severity'] in ['CRITICAL', 'HIGH'])
    if critical_count > 0:
        print(f"✗ {critical_count} critical/high severity finding(s) - FAILED")
        sys.exit(1)
    else:
        print("⚠ Medium/low severity findings only - PASSED WITH WARNINGS")
        sys.exit(0)

if __name__ == '__main__':
    main()
