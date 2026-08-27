#!/usr/bin/env python3
"""
Hierarchy Emergence System for Workflow-AgentTeams

Dynamic hierarchy where managers and team leads emerge based on team size,
complexity, and workload patterns. Hierarchy is NOT predetermined - it evolves
as needed.

Triggers:
- Team size: 8+ agents → consider team leads
- Team size: 15+ agents → consider managers
- Coordination overhead: high message volume between clusters
- Specialization: distinct workstreams emerging

Real service companies don't start with 10 managers for 10 people.
Teams start flat, hierarchy emerges when needed.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
import uuid

# Import existing teamforge modules
try:
    from cluster_tasks import cluster_tasks
    from analyze_contention import analyze_contention
    from learn_pattern import load_learning_state
except ImportError:
    print("WARNING: Some teamforge modules not found. Using mock functions.", file=sys.stderr)

    def cluster_tasks(*args, **kwargs):
        return {"clusters": []}

    def analyze_contention(*args, **kwargs):
        return {"coordination_overhead": 0}

    def load_learning_state(*args, **kwargs):
        return {}


def utc_now() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def load_manifest(team_id: str) -> Dict[str, Any]:
    """Load team manifest from disk."""
    manifest_path = Path(f".wf-agentteams/teams/{team_id}/team-manifest.json")

    if not manifest_path.exists():
        raise FileNotFoundError(f"Team manifest not found: {manifest_path}")

    with open(manifest_path) as f:
        return json.load(f)


def save_manifest(team_id: str, manifest: Dict[str, Any]) -> None:
    """Save team manifest to disk."""
    manifest_path = Path(f".wf-agentteams/teams/{team_id}/team-manifest.json")
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)


def find_agent(manifest: Dict[str, Any], agent_id: str) -> Optional[Dict[str, Any]]:
    """Find agent in manifest hierarchy."""
    # Check team members
    for agent in manifest['hierarchy'].get('team_members', []):
        if agent['agent_id'] == agent_id:
            return agent

    # Check team leads
    for agent in manifest['hierarchy'].get('team_leads', []):
        if agent['agent_id'] == agent_id:
            return agent

    # Check managers
    for agent in manifest['hierarchy'].get('managers', []):
        if agent['agent_id'] == agent_id:
            return agent

    return None


def generate_cluster_id() -> str:
    """Generate unique cluster ID."""
    return f"cluster-{uuid.uuid4().hex[:8]}"


def analyze_hierarchy_needs(team_id: str) -> Dict[str, Any]:
    """
    Analyze if hierarchy change is needed.

    Triggers:
    - Team size: 8+ agents → consider team leads
    - Team size: 15+ agents → consider managers
    - Coordination overhead: high message volume between clusters
    - Specialization: distinct workstreams emerging

    Returns: hierarchy_recommendation dict with:
        - action: "none" | "promote_team_lead" | "promote_manager"
        - reason: explanation
        - metrics: data that drove decision
        - candidates: list of promotion candidates (if action != "none")
    """
    try:
        manifest = load_manifest(team_id)
    except FileNotFoundError:
        return {
            "action": "none",
            "reason": "Team not found",
            "metrics": {}
        }

    # Get all active agents
    agents = manifest['hierarchy'].get('team_members', [])
    active_agents = [a for a in agents if a.get('status') == 'active']
    team_size = len(active_agents)

    # Check minimum size trigger
    if team_size < 8:
        return {
            "action": "none",
            "reason": "Team too small for hierarchy (need 8+ agents)",
            "metrics": {
                "team_size": team_size,
                "threshold": 8
            }
        }

    # Analyze coordination overhead
    try:
        contention_data = analyze_contention(team_id)
        coordination_overhead = contention_data.get('coordination_overhead', 0)
    except Exception as e:
        print(f"WARNING: Could not analyze contention: {e}", file=sys.stderr)
        coordination_overhead = 0

    # Detect clusters using existing Louvain clustering
    clusters = detect_clusters(team_id)
    num_clusters = len(clusters)

    # Calculate specialization score
    specialization_score = calculate_specialization(clusters) if clusters else 0

    # Build metrics
    metrics = {
        "team_size": team_size,
        "clusters_detected": num_clusters,
        "coordination_overhead": coordination_overhead,
        "specialization_score": specialization_score,
        "team_leads_count": len(manifest['hierarchy'].get('team_leads', [])),
        "managers_count": len(manifest['hierarchy'].get('managers', []))
    }

    # Decision logic
    if team_size >= 15 and num_clusters >= 3:
        # Large team with distinct workstreams → promote manager
        candidates = identify_manager_candidates(team_id, clusters, manifest)
        return {
            "action": "promote_manager",
            "reason": "Large team (15+ agents) with distinct workstreams (3+ clusters)",
            "metrics": metrics,
            "candidates": candidates
        }

    elif team_size >= 8 and num_clusters >= 2:
        # Medium team with specialization → promote team lead
        candidates = identify_team_lead_candidates(team_id, clusters, manifest)
        return {
            "action": "promote_team_lead",
            "reason": "Medium team (8+ agents) with specialization (2+ clusters)",
            "metrics": metrics,
            "candidates": candidates
        }

    elif coordination_overhead > 0.7:
        # High coordination overhead → promote team lead
        candidates = identify_team_lead_candidates(team_id, clusters, manifest)
        return {
            "action": "promote_team_lead",
            "reason": f"High coordination overhead ({coordination_overhead:.2f})",
            "metrics": metrics,
            "candidates": candidates
        }

    else:
        return {
            "action": "none",
            "reason": "Hierarchy not yet needed (flat structure sufficient)",
            "metrics": metrics
        }


def detect_clusters(team_id: str) -> List[Dict[str, Any]]:
    """
    Detect agent clusters using task dependency analysis.

    Returns list of clusters, each with:
        - id: cluster identifier
        - members: list of agent_ids
        - domain: inferred domain (backend, frontend, etc.)
    """
    # Check if task graph exists
    graph_path = Path(f".wf-agentteams/teams/{team_id}/task-graph.json")

    if not graph_path.exists():
        # No graph yet, return empty clusters
        return []

    # Use existing cluster_tasks function
    try:
        output_path = Path(f".wf-agentteams/teams/{team_id}/clusters.json")
        cluster_result = cluster_tasks(str(graph_path), str(output_path))

        # Convert to our format
        clusters = []
        for i, cluster_nodes in enumerate(cluster_result.get('clusters', [])):
            clusters.append({
                "id": f"cluster-{i+1}",
                "members": cluster_nodes,
                "domain": infer_domain(cluster_nodes)
            })

        return clusters

    except Exception as e:
        print(f"WARNING: Could not cluster agents: {e}", file=sys.stderr)
        return []


def infer_domain(agent_ids: List[str]) -> str:
    """Infer domain from agent IDs/roles."""
    # Simple heuristic based on agent names
    names_lower = ' '.join(agent_ids).lower()

    if any(kw in names_lower for kw in ['backend', 'api', 'database', 'server']):
        return 'backend'
    elif any(kw in names_lower for kw in ['frontend', 'ui', 'web', 'react', 'vue']):
        return 'frontend'
    elif any(kw in names_lower for kw in ['business', 'strategy', 'market', 'financial']):
        return 'business'
    elif any(kw in names_lower for kw in ['ops', 'operations', 'devops', 'deploy']):
        return 'operations'
    elif any(kw in names_lower for kw in ['qa', 'test', 'quality']):
        return 'qa'
    else:
        return 'general'


def calculate_specialization(clusters: List[Dict[str, Any]]) -> float:
    """
    Calculate specialization score (0-100).

    High specialization = distinct clusters with little overlap.
    """
    if not clusters or len(clusters) < 2:
        return 0.0

    # Calculate cluster size variance (higher = more specialized)
    cluster_sizes = [len(c['members']) for c in clusters]
    mean_size = sum(cluster_sizes) / len(cluster_sizes)
    variance = sum((size - mean_size) ** 2 for size in cluster_sizes) / len(cluster_sizes)

    # Normalize to 0-100 scale
    specialization = min(variance * 10, 100)

    return specialization


def calculate_coordination_overhead(message_patterns: Dict[str, Any]) -> float:
    """
    Calculate coordination overhead score (0-1).

    High overhead = lots of cross-agent messages, blocked tickets, etc.
    """
    # Simplified calculation - in real implementation would analyze message logs
    total_messages = message_patterns.get('total_messages', 0)
    cross_cluster_messages = message_patterns.get('cross_cluster_messages', 0)

    if total_messages == 0:
        return 0.0

    overhead = cross_cluster_messages / total_messages
    return min(overhead, 1.0)


def calculate_candidate_score(agent_metrics: Dict[str, Any], role_type: str = 'team_lead') -> float:
    """
    Calculate promotion candidate score (0-1).

    Factors:
    - Task completion rate
    - Code quality contributions
    - Low contention
    - Communication quality
    - Experience (time active)
    """
    # Extract metrics (with defaults)
    completion_rate = agent_metrics.get('completion_rate', 0.5)
    quality_score = agent_metrics.get('quality_score', 0.5)
    contention_score = agent_metrics.get('contention_score', 0.5)
    message_quality = agent_metrics.get('message_quality', 0.5)
    experience_days = agent_metrics.get('experience_days', 1)

    # Weight factors differently for team_lead vs manager
    if role_type == 'manager':
        # Managers need higher quality and experience
        weights = {
            'completion': 0.25,
            'quality': 0.30,
            'low_contention': 0.15,
            'communication': 0.20,
            'experience': 0.10
        }
        experience_threshold = 3  # days
    else:  # team_lead
        # Team leads need good completion and communication
        weights = {
            'completion': 0.30,
            'quality': 0.25,
            'low_contention': 0.15,
            'communication': 0.25,
            'experience': 0.05
        }
        experience_threshold = 1  # day

    # Calculate weighted score
    score = (
        weights['completion'] * completion_rate +
        weights['quality'] * quality_score +
        weights['low_contention'] * (1 - contention_score) +  # Low contention is good
        weights['communication'] * message_quality +
        weights['experience'] * min(experience_days / experience_threshold, 1.0)
    )

    return score


def identify_team_lead_candidates(
    team_id: str,
    clusters: List[Dict[str, Any]],
    manifest: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Identify candidates for team lead promotion.

    Criteria:
    - Active contributor
    - Good completion rate
    - Low contention
    - Located in cohesive cluster

    Returns list of candidates with scores.
    """
    try:
        learning_state = load_learning_state(team_id)
    except Exception:
        learning_state = {}

    candidates = []

    # Only consider clusters with 3+ members (need team to lead)
    viable_clusters = [c for c in clusters if len(c['members']) >= 3]

    for cluster in viable_clusters:
        for agent_id in cluster['members']:
            agent = find_agent(manifest, agent_id)

            if not agent or agent.get('status') != 'active':
                continue

            # Don't promote agents who are already leads/managers
            if agent.get('role') in ['team_lead', 'manager']:
                continue

            # Get agent metrics
            agent_metrics = learning_state.get(agent_id, {})

            # Calculate candidate score
            score = calculate_candidate_score(agent_metrics, role_type='team_lead')

            # Only consider if score > 0.5 (threshold for team lead)
            if score > 0.5:
                candidates.append({
                    "agent_id": agent_id,
                    "agent_role": agent.get('role', 'unknown'),
                    "score": round(score, 3),
                    "metrics": agent_metrics,
                    "cluster_id": cluster['id'],
                    "cluster_size": len(cluster['members']),
                    "cluster_domain": cluster.get('domain', 'general')
                })

    # Sort by score (descending)
    candidates.sort(key=lambda x: x['score'], reverse=True)

    # Return top candidates (one per cluster, max 5 total)
    selected = []
    seen_clusters = set()

    for candidate in candidates:
        if candidate['cluster_id'] not in seen_clusters:
            selected.append(candidate)
            seen_clusters.add(candidate['cluster_id'])

            if len(selected) >= 5:
                break

    return selected


def identify_manager_candidates(
    team_id: str,
    clusters: List[Dict[str, Any]],
    manifest: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Identify candidates for manager promotion.

    Criteria:
    - Currently team lead or high-performing member
    - High contribution score
    - Low contention score
    - Strategic thinking (measured by decision quality)

    Returns list of candidates with scores.
    """
    try:
        learning_state = load_learning_state(team_id)
    except Exception:
        learning_state = {}

    candidates = []

    # Consider both team_leads and high-performing members
    potential_agents = []

    # Add all team leads (prioritize them)
    for agent in manifest['hierarchy'].get('team_leads', []):
        if agent.get('status') == 'active':
            potential_agents.append((agent['agent_id'], True))  # True = is_lead

    # Add high-performing members from clusters
    for cluster in clusters:
        for agent_id in cluster['members']:
            agent = find_agent(manifest, agent_id)
            if agent and agent.get('status') == 'active':
                potential_agents.append((agent_id, False))  # False = not_lead

    for agent_id, is_current_lead in potential_agents:
        agent = find_agent(manifest, agent_id)

        if not agent:
            continue

        # Don't promote agents who are already managers
        if agent.get('role') == 'manager':
            continue

        # Get agent metrics
        agent_metrics = learning_state.get(agent_id, {})

        # Calculate candidate score
        score = calculate_candidate_score(agent_metrics, role_type='manager')

        # Boost score if already team lead
        if is_current_lead:
            score = min(score * 1.2, 1.0)

        # Only consider if score > 0.7 (high threshold for manager)
        if score > 0.7:
            candidates.append({
                "agent_id": agent_id,
                "agent_role": agent.get('role', 'unknown'),
                "score": round(score, 3),
                "metrics": agent_metrics,
                "is_current_lead": is_current_lead
            })

    # Sort by score (descending)
    candidates.sort(key=lambda x: x['score'], reverse=True)

    # Return top 3 candidates
    return candidates[:3]


def promote_to_team_lead(
    team_id: str,
    agent_id: str,
    cluster_agents: List[str]
) -> Dict[str, Any]:
    """
    Promote agent to Team Lead role.

    Team Lead responsibilities:
    - Coordinates their cluster (3-7 agents)
    - Reports to Delivery Head or Manager
    - Receives cluster-wide MoMs
    - Makes tactical decisions for cluster

    Args:
        team_id: Team identifier
        agent_id: Agent to promote
        cluster_agents: List of agent_ids in this cluster

    Returns:
        Result dict with promotion details
    """
    manifest = load_manifest(team_id)

    # Find agent in manifest
    agent = find_agent(manifest, agent_id)

    if not agent:
        return {
            "promoted": False,
            "error": f"Agent {agent_id} not found in team"
        }

    # Validate cluster
    if len(cluster_agents) < 3:
        return {
            "promoted": False,
            "error": f"Cluster too small ({len(cluster_agents)} agents, need 3+)"
        }

    # Store old role
    old_role = agent.get('role', 'team_member')

    # Update agent
    agent['role'] = 'team_lead'
    agent['cluster_id'] = generate_cluster_id()
    agent['reports_to'] = 'delivery_head'
    agent['manages'] = cluster_agents
    agent['promoted_at'] = utc_now()

    # Move from team_members to team_leads
    manifest['hierarchy']['team_members'] = [
        a for a in manifest['hierarchy'].get('team_members', [])
        if a['agent_id'] != agent_id
    ]

    if 'team_leads' not in manifest['hierarchy']:
        manifest['hierarchy']['team_leads'] = []

    manifest['hierarchy']['team_leads'].append(agent)

    # Update cluster members to report to this lead
    for member_id in cluster_agents:
        if member_id == agent_id:  # Don't update self
            continue

        member = find_agent(manifest, member_id)
        if member:
            member['reports_to'] = agent_id
            member['cluster_id'] = agent['cluster_id']

    # Save manifest
    save_manifest(team_id, manifest)

    # Log promotion
    log_hierarchy_change(
        team_id=team_id,
        change_type="promotion",
        agent_id=agent_id,
        old_role=old_role,
        new_role="team_lead",
        reason="emergence_analysis",
        details={"cluster_size": len(cluster_agents)}
    )

    return {
        "promoted": True,
        "agent_id": agent_id,
        "old_role": old_role,
        "new_role": "team_lead",
        "cluster_id": agent['cluster_id'],
        "cluster_size": len(cluster_agents),
        "reports_to": "delivery_head"
    }


def promote_to_manager(
    team_id: str,
    agent_id: str,
    team_leads: List[str],
    domain: Optional[str] = None
) -> Dict[str, Any]:
    """
    Promote agent to Manager role.

    Manager responsibilities:
    - Coordinates multiple team leads (2-4 leads)
    - Reports to Delivery Head
    - Strategic decisions for domain
    - Resource allocation within domain

    Args:
        team_id: Team identifier
        agent_id: Agent to promote
        team_leads: List of team_lead agent_ids to manage
        domain: Domain name (backend, frontend, etc.) - auto-inferred if None

    Returns:
        Result dict with promotion details
    """
    manifest = load_manifest(team_id)

    # Find agent in manifest
    agent = find_agent(manifest, agent_id)

    if not agent:
        return {
            "promoted": False,
            "error": f"Agent {agent_id} not found in team"
        }

    # Validate team leads
    if len(team_leads) < 2:
        return {
            "promoted": False,
            "error": f"Need 2+ team leads to manage (got {len(team_leads)})"
        }

    # Store old role
    old_role = agent.get('role', 'team_member')

    # Infer domain if not provided
    if domain is None:
        domain = identify_domain(team_id, team_leads)

    # Update agent
    agent['role'] = 'manager'
    agent['domain'] = domain
    agent['reports_to'] = 'delivery_head'
    agent['manages'] = team_leads
    agent['promoted_at'] = utc_now()

    # Move from current location to managers
    if old_role == 'team_lead':
        manifest['hierarchy']['team_leads'] = [
            a for a in manifest['hierarchy'].get('team_leads', [])
            if a['agent_id'] != agent_id
        ]
    else:
        manifest['hierarchy']['team_members'] = [
            a for a in manifest['hierarchy'].get('team_members', [])
            if a['agent_id'] != agent_id
        ]

    if 'managers' not in manifest['hierarchy']:
        manifest['hierarchy']['managers'] = []

    manifest['hierarchy']['managers'].append(agent)

    # Update team leads to report to this manager
    for lead_id in team_leads:
        lead = find_agent(manifest, lead_id)
        if lead:
            lead['reports_to'] = agent_id

    # Save manifest
    save_manifest(team_id, manifest)

    # Log promotion
    log_hierarchy_change(
        team_id=team_id,
        change_type="promotion",
        agent_id=agent_id,
        old_role=old_role,
        new_role="manager",
        reason="emergence_analysis",
        details={"team_leads_count": len(team_leads), "domain": domain}
    )

    return {
        "promoted": True,
        "agent_id": agent_id,
        "old_role": old_role,
        "new_role": "manager",
        "domain": domain,
        "team_leads_count": len(team_leads),
        "reports_to": "delivery_head"
    }


def identify_domain(team_id: str, team_leads: List[str]) -> str:
    """Identify domain from team leads."""
    manifest = load_manifest(team_id)

    # Collect all agents under these team leads
    all_agent_ids = []
    for lead_id in team_leads:
        lead = find_agent(manifest, lead_id)
        if lead and 'manages' in lead:
            all_agent_ids.extend(lead['manages'])

    # Infer domain from agent names
    return infer_domain(all_agent_ids)


def log_hierarchy_change(
    team_id: str,
    change_type: str,
    agent_id: str,
    old_role: str,
    new_role: str,
    reason: str,
    details: Optional[Dict[str, Any]] = None
) -> None:
    """Log hierarchy changes for audit trail."""
    log_entry = {
        "timestamp": utc_now(),
        "change_type": change_type,
        "agent_id": agent_id,
        "old_role": old_role,
        "new_role": new_role,
        "reason": reason,
        "details": details or {}
    }

    log_path = Path(f".wf-agentteams/teams/{team_id}/hierarchy-log.jsonl")
    log_path.parent.mkdir(parents=True, exist_ok=True)

    # Append to JSONL file
    with open(log_path, 'a') as f:
        f.write(json.dumps(log_entry) + '\n')


def get_hierarchy_visualization(team_id: str) -> str:
    """
    Generate ASCII hierarchy visualization.

    Example:
    ```
    Delivery Head
    ├── Manager (Backend)
    │   ├── Team Lead (API)
    │   │   ├── agent-api-dev
    │   │   ├── agent-auth-service
    │   │   └── agent-database-optimizer
    │   └── Team Lead (Database)
    │       ├── agent-db-schema
    │       └── agent-query-optimizer
    └── Manager (Frontend)
        └── Team Lead (UI)
            ├── agent-react-components
            └── agent-css-specialist
    ```
    """
    manifest = load_manifest(team_id)

    # Build tree structure
    tree = build_hierarchy_tree(manifest)

    # Render as ASCII
    ascii_tree = render_ascii_tree(tree)

    return ascii_tree


def build_hierarchy_tree(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Build tree structure from manifest."""
    tree = {
        "node": "Delivery Head",
        "children": []
    }

    # Add managers
    for manager in manifest['hierarchy'].get('managers', []):
        manager_node = {
            "node": f"Manager: {manager.get('domain', 'General')} ({manager['agent_id']})",
            "children": []
        }

        # Find team leads reporting to this manager
        for lead in manifest['hierarchy'].get('team_leads', []):
            if lead.get('reports_to') == manager['agent_id']:
                lead_node = {
                    "node": f"Team Lead ({lead['agent_id']})",
                    "children": []
                }

                # Find members reporting to this lead
                for member in manifest['hierarchy'].get('team_members', []):
                    if member.get('reports_to') == lead['agent_id']:
                        lead_node["children"].append({
                            "node": f"{member['agent_id']} [{member.get('role', 'member')}]",
                            "children": []
                        })

                manager_node["children"].append(lead_node)

        tree["children"].append(manager_node)

    # Add team leads reporting directly to delivery head
    for lead in manifest['hierarchy'].get('team_leads', []):
        if lead.get('reports_to') == 'delivery_head':
            lead_node = {
                "node": f"Team Lead ({lead['agent_id']})",
                "children": []
            }

            # Find members reporting to this lead
            for member in manifest['hierarchy'].get('team_members', []):
                if member.get('reports_to') == lead['agent_id']:
                    lead_node["children"].append({
                        "node": f"{member['agent_id']} [{member.get('role', 'member')}]",
                        "children": []
                    })

            tree["children"].append(lead_node)

    # Add members reporting directly to delivery head (flat structure)
    for member in manifest['hierarchy'].get('team_members', []):
        if member.get('reports_to') == 'delivery_head':
            tree["children"].append({
                "node": f"{member['agent_id']} [{member.get('role', 'member')}]",
                "children": []
            })

    return tree


def render_ascii_tree(tree: Dict[str, Any], prefix: str = "", is_last: bool = True) -> str:
    """Render tree as ASCII art."""
    lines = []

    # Current node
    if prefix == "":
        # Root node
        lines.append(tree["node"])
    else:
        connector = "└── " if is_last else "├── "
        lines.append(prefix + connector + tree["node"])

    # Children
    children = tree.get("children", [])
    for i, child in enumerate(children):
        is_last_child = (i == len(children) - 1)

        if prefix == "":
            child_prefix = ""
        else:
            child_prefix = prefix + ("    " if is_last else "│   ")

        child_lines = render_ascii_tree(child, child_prefix, is_last_child)
        lines.append(child_lines)

    return '\n'.join(lines)


def main():
    """CLI for hierarchy emergence analysis."""
    import argparse

    parser = argparse.ArgumentParser(description='Analyze and evolve team hierarchy')
    parser.add_argument('team_id', help='Team identifier')
    parser.add_argument('--action', choices=['analyze', 'promote-lead', 'promote-manager', 'visualize'],
                        default='analyze', help='Action to perform')
    parser.add_argument('--agent-id', help='Agent to promote')
    parser.add_argument('--cluster-agents', nargs='+', help='Cluster agents for team lead')
    parser.add_argument('--team-leads', nargs='+', help='Team leads for manager')
    parser.add_argument('--domain', help='Domain for manager')

    args = parser.parse_args()

    if args.action == 'analyze':
        result = analyze_hierarchy_needs(args.team_id)
        print(json.dumps(result, indent=2))

    elif args.action == 'promote-lead':
        if not args.agent_id or not args.cluster_agents:
            print("ERROR: --agent-id and --cluster-agents required", file=sys.stderr)
            sys.exit(1)

        result = promote_to_team_lead(args.team_id, args.agent_id, args.cluster_agents)
        print(json.dumps(result, indent=2))

    elif args.action == 'promote-manager':
        if not args.agent_id or not args.team_leads:
            print("ERROR: --agent-id and --team-leads required", file=sys.stderr)
            sys.exit(1)

        result = promote_to_manager(args.team_id, args.agent_id, args.team_leads, args.domain)
        print(json.dumps(result, indent=2))

    elif args.action == 'visualize':
        visualization = get_hierarchy_visualization(args.team_id)
        print(visualization)


if __name__ == '__main__':
    main()
