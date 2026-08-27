---
entry_id: KB-ARCHITECTURAL-DECISION-20260827103045
type: architectural_decision
tags: ["postgres", "jsonb", "architecture", "scalability"]
related_files: ["src/models/user.py", "migrations/0042_user_attributes.sql"]
created: 2026-08-27T10:30:45Z
created_by: team-backend-alpha
validated: true
upvotes: 7
version: 1
---

# Use PostgreSQL JSONB for Dynamic User Attributes

## Context

We needed to support customer-specific user attributes that vary wildly across clients:
- Client A needs `employee_id`, `department`, `cost_center`
- Client B needs `badge_number`, `clearance_level`
- Client C needs `supervisor_email`, `project_codes[]`

Traditional approaches:
1. **EAV (Entity-Attribute-Value)**: Separate tables for attributes - very slow to query
2. **Wide table**: Add columns for every possible attribute - schema explosion
3. **Separate JSON blob**: Store in TEXT column - not queryable

## Decision

**Use PostgreSQL JSONB column for dynamic attributes**

```sql
ALTER TABLE users ADD COLUMN custom_attributes JSONB DEFAULT '{}';

CREATE INDEX idx_users_custom_attrs 
ON users USING GIN (custom_attributes);
```

## Rationale

**Pros:**
- **Flexible schema**: Add new attributes without migrations
- **Queryable**: GIN index enables fast lookups
- **Type-safe**: JSONB validates structure
- **Performance**: Benchmarked 10x faster than EAV model

**Cons:**
- **Less normalized**: Denormalized data structure
- **Complex queries**: JSON path syntax is less intuitive than SQL
- **Schema validation**: Must enforce in application layer

## Performance Results

Benchmark query: Find all users with `department = "Engineering"`

| Approach | Query Time | Storage Overhead |
|----------|------------|------------------|
| EAV model | 450ms | 3x base table |
| JSONB | 42ms | 1.2x base table |
| Wide table | 38ms | 2.5x base table |

JSONB wins on balance of flexibility + performance.

## Implementation Notes

```python
# Query JSONB attributes
User.objects.filter(
    custom_attributes__department='Engineering'
).extra(
    where=["custom_attributes->>'department' = %s"],
    params=['Engineering']
)

# Update JSONB attributes
user.custom_attributes = {
    **user.custom_attributes,
    'department': 'Engineering'
}
user.save()
```

## Validation History

Upvoted by: team-backend-beta, team-backend-gamma, team-integrations-001, team-security-001, team-backend-delta, team-platform-001, team-backend-epsilon
