#!/usr/bin/env python3
"""
Validate deployment requirements for internal consistency.

Checks:
- Budget vs estimated cost
- Availability requirements vs budget
- Compliance vs service selection
- Team size vs operational complexity
"""

import json
import sys
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class ValidationWarning:
    """A validation warning"""
    level: str  # "warning" or "error"
    dimension: str  # "budget", "availability", "compliance", "team"
    message: str
    suggestion: str


def validate_budget_vs_cost(requirements: Dict, cost_estimate: Dict) -> List[ValidationWarning]:
    """Validate budget constraints against estimated cost"""
    warnings = []

    budget = requirements.get("budget", {}).get("monthly_budget_usd")
    if not budget:
        return warnings

    estimated_cost = cost_estimate.get("monthly_cost_usd", 0)

    if estimated_cost > budget:
        warnings.append(ValidationWarning(
            level="error",
            dimension="budget",
            message=f"Estimated cost (${estimated_cost:.2f}/month) exceeds budget (${budget:.2f}/month)",
            suggestion="Reduce instance sizes, switch to single-AZ, remove ElastiCache, or increase budget"
        ))
    elif estimated_cost > budget * 0.9:
        warnings.append(ValidationWarning(
            level="warning",
            dimension="budget",
            message=f"Estimated cost (${estimated_cost:.2f}/month) is {(estimated_cost/budget)*100:.1f}% of budget (${budget:.2f}/month)",
            suggestion="Consider leaving 10-20% buffer for unexpected traffic or data growth"
        ))

    return warnings


def validate_availability_vs_budget(requirements: Dict, cost_estimate: Dict) -> List[ValidationWarning]:
    """Validate availability requirements against budget"""
    warnings = []

    sla_target = requirements.get("availability", {}).get("sla_target")
    budget = requirements.get("budget", {}).get("monthly_budget_usd")

    if not sla_target or not budget:
        return warnings

    # 99.99% requires multi-AZ, which typically costs $400+/month
    if sla_target == "99.99%" and budget < 400:
        warnings.append(ValidationWarning(
            level="error",
            dimension="availability",
            message=f"99.99% SLA requires multi-AZ infrastructure (~$400+/month), budget is ${budget}",
            suggestion="Reduce SLA to 99.9% or increase budget to $400+"
        ))

    return warnings


def validate_compliance_vs_services(requirements: Dict, architecture: Dict) -> List[ValidationWarning]:
    """Validate compliance requirements against selected services"""
    warnings = []

    frameworks = requirements.get("compliance", {}).get("frameworks", [])
    if not frameworks:
        return warnings

    services = architecture.get("services", {})

    # HIPAA validation
    if "HIPAA" in frameworks:
        # Check for non-HIPAA-eligible services
        cache_type = services.get("cache", {}).get("type")
        if cache_type == "ElastiCache Redis":
            # ElastiCache Redis standard is NOT HIPAA-eligible
            # Need to verify if encryption in-transit is enabled
            cache_config = services.get("cache", {}).get("config", {})
            if not cache_config.get("transit_encryption_enabled"):
                warnings.append(ValidationWarning(
                    level="error",
                    dimension="compliance",
                    message="HIPAA requires encryption in-transit for ElastiCache Redis (or use DynamoDB DAX)",
                    suggestion="Enable transit_encryption_enabled or switch to DynamoDB DAX"
                ))

        # Check encryption
        db_config = services.get("database", {}).get("config", {})
        if not db_config.get("encryption"):
            warnings.append(ValidationWarning(
                level="error",
                dimension="compliance",
                message="HIPAA requires database encryption at rest",
                suggestion="Enable storage_encrypted: true for RDS"
            ))

    # GDPR validation
    if "GDPR" in frameworks:
        # Check data residency
        primary_region = requirements.get("geography", {}).get("regions", {}).get("primary")
        if primary_region and not primary_region.startswith("eu-"):
            warnings.append(ValidationWarning(
                level="error",
                dimension="compliance",
                message=f"GDPR requires EU data residency, primary region is {primary_region}",
                suggestion="Change primary region to eu-west-1 or eu-central-1"
            ))

    return warnings


def validate_team_vs_complexity(requirements: Dict, architecture: Dict) -> List[ValidationWarning]:
    """Validate team size/expertise against operational complexity"""
    warnings = []

    team = requirements.get("team", {})
    team_size = team.get("size", 1)
    devops_expertise = team.get("devops_expertise", "beginner")

    geography = requirements.get("geography", {})
    multi_region = geography.get("regions", {}).get("secondary") is not None

    # Solo dev with multi-region
    if team_size == 1 and multi_region:
        warnings.append(ValidationWarning(
            level="warning",
            dimension="team",
            message="Multi-region deployment adds significant operational complexity for solo developer",
            suggestion="Consider single-region with good backups unless multi-region is critical"
        ))

    # Beginner DevOps with complex architecture
    if devops_expertise == "beginner":
        services = architecture.get("services", {})
        service_count = len([s for s in services.values() if s])

        if service_count > 8:
            warnings.append(ValidationWarning(
                level="warning",
                dimension="team",
                message=f"Architecture has {service_count} services, may be complex for beginner DevOps",
                suggestion="Consider managed services (RDS, ElastiCache) over self-hosted to reduce ops burden"
            ))

    return warnings


def validate_scale_vs_archetype(requirements: Dict, architecture: Dict) -> List[ValidationWarning]:
    """Validate scale requirements against archetype selection"""
    warnings = []

    traffic = requirements.get("scale", {}).get("traffic", {})
    requests_per_day = traffic.get("requests_per_day", 0)

    archetype = architecture.get("archetype")

    # Serverless for high traffic (cold start issues)
    if archetype == "serverless_api" and requests_per_day > 1_000_000:
        warnings.append(ValidationWarning(
            level="warning",
            dimension="scale",
            message=f"Serverless API with {requests_per_day:,} req/day may have cold start issues",
            suggestion="Consider containerized architecture (ECS) for more predictable latency"
        ))

    # Traditional monolith for very high traffic
    if archetype == "traditional_monolith" and requests_per_day > 5_000_000:
        warnings.append(ValidationWarning(
            level="warning",
            dimension="scale",
            message=f"Traditional monolith may struggle at {requests_per_day:,} req/day scale",
            suggestion="Consider containerized architecture (ECS) for better horizontal scaling"
        ))

    return warnings


def validate_requirements(requirements: Dict, architecture: Dict, cost_estimate: Dict) -> Dict:
    """Run all validation checks"""
    warnings = []

    warnings.extend(validate_budget_vs_cost(requirements, cost_estimate))
    warnings.extend(validate_availability_vs_budget(requirements, cost_estimate))
    warnings.extend(validate_compliance_vs_services(requirements, architecture))
    warnings.extend(validate_team_vs_complexity(requirements, architecture))
    warnings.extend(validate_scale_vs_archetype(requirements, architecture))

    # Group by level
    errors = [w for w in warnings if w.level == "error"]
    warnings_only = [w for w in warnings if w.level == "warning"]

    return {
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings_only),
        "errors": [
            {
                "dimension": e.dimension,
                "message": e.message,
                "suggestion": e.suggestion
            }
            for e in errors
        ],
        "warnings": [
            {
                "dimension": w.dimension,
                "message": w.message,
                "suggestion": w.suggestion
            }
            for w in warnings_only
        ]
    }


def main():
    if len(sys.argv) < 4:
        print("Usage: validate_requirements.py <requirements.json> <architecture.json> <cost_estimate.json>")
        sys.exit(1)

    requirements_file = sys.argv[1]
    architecture_file = sys.argv[2]
    cost_estimate_file = sys.argv[3]

    with open(requirements_file) as f:
        requirements = json.load(f)

    with open(architecture_file) as f:
        architecture = json.load(f)

    with open(cost_estimate_file) as f:
        cost_estimate = json.load(f)

    result = validate_requirements(requirements, architecture, cost_estimate)

    print(json.dumps(result, indent=2))

    # Exit with error if validation fails
    if not result["valid"]:
        print(f"\n❌ Validation failed with {result['error_count']} error(s)", file=sys.stderr)
        sys.exit(1)
    elif result["warning_count"] > 0:
        print(f"\n⚠️  Validation passed with {result['warning_count']} warning(s)", file=sys.stderr)


if __name__ == "__main__":
    main()
