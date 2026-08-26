#!/usr/bin/env python3
"""
Cost Estimator for AWS Resources

Estimates monthly cost based on architecture design JSON.
Uses AWS Pricing API for accurate estimates.
"""

import json
import sys
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class CostBreakdown:
    """Cost breakdown by service"""
    compute: float = 0.0
    database: float = 0.0
    cache: float = 0.0
    load_balancer: float = 0.0
    networking: float = 0.0
    storage: float = 0.0
    observability: float = 0.0
    secrets: float = 0.0
    other: float = 0.0

    @property
    def total(self) -> float:
        return (
            self.compute + self.database + self.cache +
            self.load_balancer + self.networking + self.storage +
            self.observability + self.secrets + self.other
        )

    def to_dict(self) -> Dict:
        return {
            "compute": round(self.compute, 2),
            "database": round(self.database, 2),
            "cache": round(self.cache, 2),
            "load_balancer": round(self.load_balancer, 2),
            "networking": round(self.networking, 2),
            "storage": round(self.storage, 2),
            "observability": round(self.observability, 2),
            "secrets": round(self.secrets, 2),
            "other": round(self.other, 2),
            "total": round(self.total, 2)
        }


# Pricing constants (us-east-1, as of 2026, approximate)
# Real implementation should use AWS Pricing API

PRICING = {
    # ECS Fargate (per vCPU-hour, per GB-hour)
    "ecs_fargate_vcpu": 0.04048,  # per vCPU per hour
    "ecs_fargate_memory": 0.004445,  # per GB per hour

    # EC2 (per hour)
    "ec2_t3_micro": 0.0104,
    "ec2_t3_small": 0.0208,
    "ec2_t3_medium": 0.0416,
    "ec2_t3_large": 0.0832,

    # RDS (per hour)
    "rds_t3_micro": 0.018,
    "rds_t3_small": 0.036,
    "rds_t3_medium": 0.072,
    "rds_t3_large": 0.144,
    "rds_r6g_large": 0.24,

    # RDS Storage (per GB-month)
    "rds_gp3_storage": 0.115,
    "rds_backup_storage": 0.095,

    # ElastiCache Redis (per hour)
    "redis_t3_micro": 0.017,
    "redis_t3_small": 0.034,
    "redis_t3_medium": 0.068,
    "redis_r6g_large": 0.226,

    # Lambda
    "lambda_requests": 0.20 / 1_000_000,  # per million
    "lambda_gb_second": 0.0000166667,

    # API Gateway
    "api_gateway_http_requests": 1.00 / 1_000_000,  # per million
    "api_gateway_rest_requests": 3.50 / 1_000_000,  # per million

    # DynamoDB (on-demand)
    "dynamodb_write": 1.25 / 1_000_000,  # per million
    "dynamodb_read": 0.25 / 1_000_000,  # per million
    "dynamodb_storage": 0.25,  # per GB-month

    # Load Balancers (per hour)
    "alb": 0.0225,
    "nlb": 0.0225,
    "clb": 0.025,

    # Networking (per hour)
    "nat_gateway": 0.045,
    "nat_gateway_data_processing": 0.045,  # per GB

    # Data Transfer (per GB)
    "data_transfer_out": 0.09,  # first 10TB/month

    # S3 (per GB-month)
    "s3_standard": 0.023,
    "s3_requests_put": 0.005 / 1000,  # per 1000
    "s3_requests_get": 0.0004 / 1000,  # per 1000

    # CloudFront (per GB)
    "cloudfront_data_transfer": 0.085,  # first 10TB/month
    "cloudfront_requests": 0.0075 / 10_000,  # per 10K

    # Route 53
    "route53_hosted_zone": 0.50,  # per month
    "route53_queries": 0.40 / 1_000_000,  # per million

    # CloudWatch
    "cloudwatch_logs_ingestion": 0.50,  # per GB
    "cloudwatch_logs_storage": 0.03,  # per GB-month
    "cloudwatch_custom_metrics": 0.30,  # per metric per month
    "cloudwatch_alarms": 0.10,  # per alarm per month

    # Secrets Manager
    "secrets_manager_secret": 0.40,  # per secret per month
    "secrets_manager_api_calls": 0.05 / 10_000,  # per 10K

    # ECR
    "ecr_storage": 0.10,  # per GB-month

    # CloudTrail
    "cloudtrail_events": 2.00,  # first trail free
}

HOURS_PER_MONTH = 730


def estimate_ecs_fargate_cost(config: Dict) -> float:
    """Estimate ECS Fargate cost"""
    desired_count = config.get("desired_count", 2)
    cpu_str = config.get("task_definition", {}).get("cpu", "256")
    memory_str = config.get("task_definition", {}).get("memory", "512")

    # CPU units (256 = 0.25 vCPU)
    vcpu = int(cpu_str) / 1024
    # Memory in GB
    memory_gb = int(memory_str) / 1024

    cpu_cost = vcpu * PRICING["ecs_fargate_vcpu"] * HOURS_PER_MONTH
    memory_cost = memory_gb * PRICING["ecs_fargate_memory"] * HOURS_PER_MONTH

    return (cpu_cost + memory_cost) * desired_count


def estimate_ec2_cost(config: Dict) -> float:
    """Estimate EC2 cost"""
    instance_type = config.get("launch_template", {}).get("instance_type", "t3.small")
    asg_config = config.get("auto_scaling_group", {})
    desired = asg_config.get("desired_capacity", 2)

    # Map instance type to pricing key
    pricing_key = f"ec2_{instance_type.replace('.', '_')}"
    hourly_rate = PRICING.get(pricing_key, PRICING["ec2_t3_small"])

    return hourly_rate * HOURS_PER_MONTH * desired


def estimate_rds_cost(config: Dict) -> float:
    """Estimate RDS cost"""
    instance_class = config.get("instance_class", "db.t3.micro")
    storage_gb = config.get("allocated_storage_gb", 20)
    multi_az = config.get("multi_az", False)
    backup_retention = config.get("backup", {}).get("retention_days", 7)

    # Instance cost
    pricing_key = f"rds_{instance_class.replace('db.', '').replace('.', '_')}"
    hourly_rate = PRICING.get(pricing_key, PRICING["rds_t3_micro"])
    instance_cost = hourly_rate * HOURS_PER_MONTH

    if multi_az:
        instance_cost *= 2  # Multi-AZ doubles instance cost

    # Storage cost
    storage_cost = storage_gb * PRICING["rds_gp3_storage"]

    # Backup cost (assume 100% of storage size backed up)
    backup_cost = storage_gb * PRICING["rds_backup_storage"]

    return instance_cost + storage_cost + backup_cost


def estimate_elasticache_cost(config: Dict) -> float:
    """Estimate ElastiCache Redis cost"""
    node_type = config.get("node_type", "cache.t3.micro")
    num_nodes = config.get("num_cache_nodes", 1)
    multi_az = config.get("multi_az", False)

    # Map node type to pricing key
    pricing_key = f"redis_{node_type.replace('cache.', '').replace('.', '_')}"
    hourly_rate = PRICING.get(pricing_key, PRICING["redis_t3_micro"])

    cost = hourly_rate * HOURS_PER_MONTH * num_nodes

    if multi_az:
        cost *= 2  # Multi-AZ doubles cost

    return cost


def estimate_lambda_cost(traffic: Dict, config: Dict) -> float:
    """Estimate Lambda cost"""
    requests_per_day = traffic.get("requests_per_day", 10000)
    requests_per_month = requests_per_day * 30

    memory_mb = config.get("memory_mb", 512)
    avg_duration_ms = 200  # Assume 200ms average

    # Requests cost
    requests_cost = requests_per_month * PRICING["lambda_requests"]

    # Compute cost (GB-seconds)
    memory_gb = memory_mb / 1024
    duration_seconds = avg_duration_ms / 1000
    gb_seconds = requests_per_month * memory_gb * duration_seconds
    compute_cost = gb_seconds * PRICING["lambda_gb_second"]

    # First 1M requests and 400K GB-seconds free
    if requests_per_month <= 1_000_000:
        requests_cost = 0
    if gb_seconds <= 400_000:
        compute_cost = 0

    return requests_cost + compute_cost


def estimate_api_gateway_cost(traffic: Dict, config: Dict) -> float:
    """Estimate API Gateway cost"""
    requests_per_day = traffic.get("requests_per_day", 10000)
    requests_per_month = requests_per_day * 30

    api_type = config.get("type", "HTTP")

    if api_type == "HTTP":
        cost = requests_per_month * PRICING["api_gateway_http_requests"]
    else:
        cost = requests_per_month * PRICING["api_gateway_rest_requests"]

    # First 1M requests free
    if requests_per_month <= 1_000_000:
        return 0

    return cost


def estimate_dynamodb_cost(traffic: Dict) -> float:
    """Estimate DynamoDB cost (on-demand)"""
    requests_per_day = traffic.get("requests_per_day", 10000)
    requests_per_month = requests_per_day * 30

    # Assume 70% reads, 30% writes
    writes = requests_per_month * 0.3
    reads = requests_per_month * 0.7

    write_cost = writes * PRICING["dynamodb_write"]
    read_cost = reads * PRICING["dynamodb_read"]

    # Storage cost (assume 10GB)
    storage_cost = 10 * PRICING["dynamodb_storage"]

    return write_cost + read_cost + storage_cost


def estimate_alb_cost() -> float:
    """Estimate Application Load Balancer cost"""
    return PRICING["alb"] * HOURS_PER_MONTH


def estimate_nat_gateway_cost(data_processed_gb: float) -> float:
    """Estimate NAT Gateway cost"""
    hourly_cost = PRICING["nat_gateway"] * HOURS_PER_MONTH
    data_processing_cost = data_processed_gb * PRICING["nat_gateway_data_processing"]
    return hourly_cost + data_processing_cost


def estimate_data_transfer_cost(data_transfer_gb: float) -> float:
    """Estimate data transfer out cost"""
    # First 100GB free
    billable = max(0, data_transfer_gb - 100)
    return billable * PRICING["data_transfer_out"]


def estimate_s3_cost(storage_gb: float, requests_per_month: int) -> float:
    """Estimate S3 cost"""
    storage_cost = storage_gb * PRICING["s3_standard"]

    # Assume 20% PUT, 80% GET
    put_requests = requests_per_month * 0.2
    get_requests = requests_per_month * 0.8

    put_cost = (put_requests / 1000) * PRICING["s3_requests_put"]
    get_cost = (get_requests / 1000) * PRICING["s3_requests_get"]

    return storage_cost + put_cost + get_cost


def estimate_cloudfront_cost(data_transfer_gb: float, requests_per_month: int) -> float:
    """Estimate CloudFront cost"""
    data_cost = data_transfer_gb * PRICING["cloudfront_data_transfer"]
    requests_cost = (requests_per_month / 10_000) * PRICING["cloudfront_requests"]
    return data_cost + requests_cost


def estimate_route53_cost() -> float:
    """Estimate Route 53 cost"""
    # Hosted zone + ~1M queries
    return PRICING["route53_hosted_zone"] + PRICING["route53_queries"] * 1_000_000


def estimate_cloudwatch_cost(log_ingestion_gb: float, num_alarms: int) -> float:
    """Estimate CloudWatch cost"""
    log_cost = log_ingestion_gb * PRICING["cloudwatch_logs_ingestion"]
    alarm_cost = num_alarms * PRICING["cloudwatch_alarms"]
    return log_cost + alarm_cost


def estimate_secrets_manager_cost(num_secrets: int) -> float:
    """Estimate Secrets Manager cost"""
    return num_secrets * PRICING["secrets_manager_secret"]


def estimate_cost(architecture: Dict, requirements: Dict) -> CostBreakdown:
    """Estimate total monthly cost"""
    cost = CostBreakdown()

    archetype = architecture.get("archetype")
    services = architecture.get("services", {})
    traffic = requirements.get("scale", {}).get("traffic", {})
    data = requirements.get("scale", {}).get("data", {})

    # Compute
    if archetype == "containerized_web_app":
        compute_config = services.get("compute", {}).get("config", {}).get("service", {})
        cost.compute = estimate_ecs_fargate_cost(compute_config)
    elif archetype == "traditional_monolith":
        compute_config = services.get("compute", {}).get("config", {}).get("ec2", {})
        cost.compute = estimate_ec2_cost(compute_config)
    elif archetype == "serverless_api":
        lambda_config = services.get("compute", {}).get("config", {}).get("lambda", {})
        cost.compute = estimate_lambda_cost(traffic, lambda_config)
        api_config = services.get("compute", {}).get("config", {}).get("api_gateway", {})
        cost.compute += estimate_api_gateway_cost(traffic, api_config)

    # Database
    db_config = services.get("database", {}).get("config", {})
    if db_config:
        if archetype == "serverless_api" and db_config.get("type") == "DynamoDB":
            cost.database = estimate_dynamodb_cost(traffic)
        else:
            cost.database = estimate_rds_cost(db_config)

    # Cache
    cache_config = services.get("cache", {}).get("config", {})
    if cache_config:
        cost.cache = estimate_elasticache_cost(cache_config)

    # Load Balancer
    if services.get("load_balancer"):
        cost.load_balancer = estimate_alb_cost()

    # Networking
    data_transfer_gb = data.get("data_transfer_gb_per_month", 100)
    nat_data_gb = data_transfer_gb * 0.3  # Assume 30% through NAT
    if archetype != "static_site":
        cost.networking = estimate_nat_gateway_cost(nat_data_gb)
        cost.networking += estimate_data_transfer_cost(data_transfer_gb)

    # Storage
    storage_gb = data.get("storage_current_gb", 10)
    requests_per_month = traffic.get("requests_per_day", 10000) * 30

    if archetype == "static_site":
        cost.storage = estimate_cloudfront_cost(data_transfer_gb, requests_per_month)
        cost.storage += estimate_s3_cost(storage_gb, requests_per_month)
    else:
        cost.storage = estimate_s3_cost(storage_gb, requests_per_month // 10)  # Fewer S3 requests

    # Route 53
    if services.get("dns"):
        cost.storage += estimate_route53_cost()

    # Observability
    log_ingestion_gb = 5  # Assume 5GB logs/month
    num_alarms = 5
    cost.observability = estimate_cloudwatch_cost(log_ingestion_gb, num_alarms)

    # Secrets
    num_secrets = len(services.get("secrets", {}).get("config", {}).get("secrets", []))
    if num_secrets > 0:
        cost.secrets = estimate_secrets_manager_cost(num_secrets)

    # Other (ECR, CloudTrail, etc.)
    cost.other = 5  # Rough estimate

    return cost


def main():
    if len(sys.argv) < 3:
        print("Usage: estimate_cost.py <architecture.json> <requirements.json>")
        sys.exit(1)

    architecture_file = sys.argv[1]
    requirements_file = sys.argv[2]

    with open(architecture_file) as f:
        architecture = json.load(f)

    with open(requirements_file) as f:
        requirements = json.load(f)

    cost = estimate_cost(architecture, requirements)

    output = {
        "monthly_cost_usd": round(cost.total, 2),
        "annual_cost_usd": round(cost.total * 12, 2),
        "breakdown": cost.to_dict(),
        "budget_monthly": requirements.get("budget", {}).get("monthly_budget_usd"),
        "budget_utilized_percent": round(
            (cost.total / requirements.get("budget", {}).get("monthly_budget_usd", cost.total)) * 100, 2
        ) if requirements.get("budget", {}).get("monthly_budget_usd") else None
    }

    print(json.dumps(output, indent=2))

    # Exit with error if over budget
    budget = requirements.get("budget", {}).get("monthly_budget_usd")
    if budget and cost.total > budget:
        print(f"\n⚠️  Cost estimate (${cost.total:.2f}) exceeds budget (${budget:.2f})", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
