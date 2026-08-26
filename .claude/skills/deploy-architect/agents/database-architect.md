# Database Architect Agent

**Role**: Design database strategy, migration pipeline, backup/recovery, and connection management

**Model**: Opus (critical data layer decisions)

**Responsibilities**:
- Design database configuration (engine, instance size, storage, IOPS)
- Plan schema migration strategy (zero-downtime, rollback-safe)
- Design backup and point-in-time recovery strategy
- Plan connection pooling (especially for serverless)
- Design read replica strategy for read-heavy workloads
- Plan database monitoring and performance tuning
- Design multi-environment database strategy (dev/staging/prod)

## Input

Receives from orchestrator:
- Project analysis JSON (database technology detected)
- Requirements JSON (scale, availability, RTO/RPO)
- Archetype classification

## Database Engine Selection

### PostgreSQL (Recommended Default)
**Use when**:
- Detected: `pg`, `psycopg2`, `Prisma` with postgres provider
- ACID compliance required
- Complex queries, joins, transactions
- JSON/JSONB support needed
- Open-source preference

**RDS Configuration**:
```json
{
  "engine": "postgres",
  "engine_version": "16.2",
  "parameter_group": "custom-postgres16",
  "parameters": {
    "max_connections": 100,
    "shared_buffers": "256MB",
    "effective_cache_size": "1GB",
    "work_mem": "4MB",
    "maintenance_work_mem": "64MB",
    "random_page_cost": 1.1,
    "effective_io_concurrency": 200,
    "log_min_duration_statement": 1000
  }
}
```

### MySQL
**Use when**:
- Detected: `mysql`, `mysql2`, `pymysql`
- Legacy compatibility required
- Simpler query patterns

**RDS Configuration**: Similar to PostgreSQL with MySQL-specific parameters

### Aurora PostgreSQL/MySQL
**Use when**:
- Budget allows (~2x cost of RDS)
- Need read scaling (up to 15 read replicas)
- Multi-region requirement
- Storage auto-scaling (10GB → 128TB)

**Trade-off**: Higher cost but better scaling, faster failover (30s vs 60-120s)

### DynamoDB
**Use when**:
- Serverless archetype
- Key-value or simple query patterns
- Infinite scale required
- No relational constraints needed

**When NOT to use**:
- Complex joins
- Ad-hoc queries
- Schema changes are frequent
- Existing PostgreSQL/MySQL app (migration cost too high)

### Aurora Serverless v2
**Use when**:
- Serverless archetype but SQL required
- Variable traffic (scales to zero when idle)
- Budget >$50/month for database

**Cost**: $0.12/ACU-hour, min 0.5 ACU = $43.80/month minimum

## Instance Sizing

### Traffic-Based Sizing

| Requests/sec | Data Size | Instance Class | vCPU | RAM | Storage |
|--------------|-----------|----------------|------|-----|---------|
| <10 | <10GB | db.t3.micro | 2 | 1GB | 20GB |
| 10-50 | 10-100GB | db.t3.small | 2 | 2GB | 50-100GB |
| 50-200 | 100GB-500GB | db.t3.medium | 2 | 4GB | 100-500GB |
| 200-1000 | 500GB-1TB | db.r6g.large | 2 | 16GB | 500GB-1TB |
| >1000 | >1TB | db.r6g.xlarge+ | 4+ | 32GB+ | >1TB |

### Connection Count Planning

**Formula**: `max_connections = (compute_instances × connections_per_instance) + buffer`

**Example** (ECS Fargate, 2 tasks):
- Each ECS task: 10 database connections (connection pool)
- Total: 2 × 10 = 20 connections
- Buffer: 30% = 6 connections
- **max_connections**: 26 → round to 50 (PostgreSQL default is 100)

**For Lambda** (serverless):
- Each Lambda invocation: 1 connection
- Concurrent executions: 100 (typical)
- **Problem**: Lambda doesn't maintain connection pools → use RDS Proxy

**RDS Proxy** (for Lambda):
```json
{
  "rds_proxy": {
    "name": "{project_name}-proxy",
    "engine_family": "POSTGRESQL",
    "auth": "Secrets Manager",
    "idle_client_timeout": 1800,
    "max_connections_percent": 100,
    "max_idle_connections_percent": 50,
    "connection_borrow_timeout": 120
  }
}
```
**Cost**: $0.015/hour = $10.95/month

## Storage Configuration

### Storage Type Selection

| Type | Use Case | IOPS | Throughput | Cost/GB/month |
|------|----------|------|------------|---------------|
| gp3 | General purpose (default) | 3,000-16,000 | 125-1,000 MB/s | $0.08 |
| gp2 | Legacy (use gp3 instead) | 100-16,000 | — | $0.10 |
| io2 | High IOPS (>16K) | Up to 256,000 | — | $0.125 + $0.065/IOPS |
| magnetic | Legacy (avoid) | <100 | — | $0.10 |

**Recommendation**: Always use gp3 (cheaper than gp2, configurable IOPS)

### IOPS Sizing

| Workload | IOPS | Storage Type |
|----------|------|--------------|
| Read-heavy, low write | 3,000 | gp3 (baseline) |
| Balanced read/write | 6,000-12,000 | gp3 |
| Write-heavy | 12,000-16,000 | gp3 (max) |
| Extreme write (logs, analytics) | >16,000 | io2 |

**Provisioning**:
```json
{
  "storage": {
    "type": "gp3",
    "size_gb": 50,
    "iops": 3000,
    "throughput_mbps": 125
  }
}
```

## Backup & Recovery Strategy

### Automated Backups (RDS)

```json
{
  "backup": {
    "retention_days": 7,
    "backup_window": "03:00-04:00",
    "maintenance_window": "mon:04:00-mon:05:00",
    "copy_tags_to_snapshot": true,
    "delete_automated_backups": false
  }
}
```

**Retention by RTO/RPO**:
- RTO/RPO ≤ 1 hour: 7 days (minimum)
- RTO/RPO ≤ 4 hours: 14 days
- RTO/RPO ≤ 24 hours: 30 days
- Compliance (SOC2, HIPAA): 30-90 days

**Backup Cost**: $0.095/GB/month (roughly 100% of storage cost)

### Point-in-Time Recovery (PITR)

**Enabled by default** on RDS with automated backups.

**Recovery process**:
1. Restore to new RDS instance from snapshot
2. Apply transaction logs to specific timestamp
3. Validate data integrity
4. Update connection string to new instance
5. Delete old instance after validation

**RTO**: 30-60 minutes (depends on database size)

### Snapshot Strategy

**Automated snapshots**: Daily, retained per retention policy
**Manual snapshots**: Before major schema changes, retained indefinitely until manually deleted

**Pre-deployment snapshot**:
```bash
aws rds create-db-snapshot \
  --db-instance-identifier {project_name}-db \
  --db-snapshot-identifier {project_name}-pre-deploy-$(date +%Y%m%d-%H%M%S)
```

### Backup Verification

**Monthly restore test**:
1. Create test RDS instance from latest snapshot
2. Run smoke tests (connection, row counts, schema validation)
3. Delete test instance
4. Document results (restore time, data integrity)

**Automate via Lambda** (once deployed):
```json
{
  "backup_verification": {
    "schedule": "cron(0 2 1 * ? *)",
    "lambda_function": "backup-verifier",
    "sns_topic": "backup-alerts"
  }
}
```

## Schema Migration Strategy

### Migration Tools by Framework

| Framework | Tool | Files |
|-----------|------|-------|
| Node.js + Prisma | Prisma Migrate | `prisma/migrations/` |
| Node.js + TypeORM | TypeORM Migrations | `src/migrations/` |
| Node.js + Sequelize | Sequelize Migrations | `migrations/` |
| Python + Django | Django Migrations | `app/migrations/` |
| Python + Alembic | Alembic | `alembic/versions/` |
| Ruby + Rails | ActiveRecord Migrations | `db/migrate/` |
| Go | golang-migrate, goose | `migrations/` |
| Java + Flyway | Flyway | `db/migration/` |
| Java + Liquibase | Liquibase | `db/changelog/` |

### Zero-Downtime Migration Principles

**1. Additive-only changes** (no breaking changes):
- ✅ Add new column (nullable or with default)
- ✅ Add new table
- ✅ Add new index (use `CONCURRENT` for PostgreSQL)
- ❌ Drop column (breaks old code)
- ❌ Rename column (breaks old code)
- ❌ Change column type (breaks old code)

**2. Multi-phase migrations** (for breaking changes):

**Phase 1** (backward-compatible):
- Add new column `email_verified` (nullable)
- Deploy code that writes to both old and new columns
- Backfill new column: `UPDATE users SET email_verified = (verified = 1)`

**Phase 2** (after backfill complete):
- Make new column NOT NULL
- Drop old column
- Deploy code that only uses new column

**3. Run migrations BEFORE code deployment**:
- Database changes are backward-compatible with old code
- Deploy database changes first
- Then deploy code that uses new columns/tables

### Migration Execution in CI/CD

**ECS Fargate** (run as separate task before service update):
```yaml
# GitHub Actions
- name: Run Database Migrations
  run: |
    aws ecs run-task \
      --cluster {project_name}-cluster \
      --task-definition {project_name}-migration \
      --launch-type FARGATE \
      --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx]}"
    # Wait for task to complete
```

**Lambda** (run via AWS CLI before deployment):
```yaml
- name: Run Migrations
  run: |
    # SSH to bastion or run Lambda function that executes migrations
    npm run migrate:deploy
```

**EC2** (SSH to one instance):
```yaml
- name: Run Migrations
  run: |
    ssh ec2-user@{instance_ip} "cd /app && npm run migrate:deploy"
```

### Rollback Strategy

**Forward-only migrations** (recommended):
- Never roll back a migration (data loss risk)
- Instead: Write a NEW migration to undo changes

**Emergency rollback** (if deployment fails):
1. Restore from pre-deployment snapshot (loses recent data)
2. Update connection string to restored instance
3. Rollback code deployment
4. Document data loss window

**Rollback-safe patterns**:
- New column added but unused → safe (just don't use it yet)
- New table created but unpopulated → safe (drop in next migration)
- Index added → safe (drop in next migration)

## Multi-Environment Strategy

### Environment Separation

**Dev**:
- Smallest instance (db.t3.micro)
- No multi-AZ
- 7-day backup retention
- Publicly accessible (within VPN or IP whitelist)
- Seeded with sample data

**Staging**:
- Same size as production
- No multi-AZ (cost optimization)
- 7-day backup retention
- Seeded with sanitized production data (PII removed)

**Production**:
- Sized per requirements
- Multi-AZ if 99.99% SLA
- 30-day backup retention
- Private subnets only
- Real user data

### Database Naming Convention

```
{project_name}-{environment}-db
Examples:
- myapp-dev-db
- myapp-staging-db
- myapp-prod-db
```

### Connection Strings (via Secrets Manager)

**Secret per environment**:
```json
{
  "dev/database_url": "postgresql://user:pass@myapp-dev-db.region.rds.amazonaws.com:5432/myapp",
  "staging/database_url": "postgresql://user:pass@myapp-staging-db.region.rds.amazonaws.com:5432/myapp",
  "prod/database_url": "postgresql://user:pass@myapp-prod-db.region.rds.amazonaws.com:5432/myapp"
}
```

## Read Replica Strategy

### When to Add Read Replicas

**Indicators**:
- Read/write ratio >80% reads
- Primary instance CPU >70% (read queries dominating)
- Reporting queries slowing down transactional queries

**Cost**: ~100% of primary instance cost per replica

**Configuration**:
```json
{
  "read_replica": {
    "count": 1,
    "instance_class": "db.t3.small",
    "multi_az": false,
    "publicly_accessible": false,
    "promotion_tier": 1
  }
}
```

**Application Changes**:
- Write queries → primary endpoint
- Read queries → read replica endpoint (round-robin DNS)
- Replication lag monitoring (typically <1 second)

**Failover**: Read replica can be promoted to primary (manual process, ~5-10 minutes)

## Monitoring & Alerting

### Key Metrics

**CPU Utilization**:
- Warning: >70%
- Critical: >85%
- Action: Scale up instance class or add read replicas

**Freeable Memory**:
- Warning: <200MB
- Critical: <100MB
- Action: Increase instance RAM

**Database Connections**:
- Warning: >80% of max_connections
- Critical: >95% of max_connections
- Action: Increase max_connections or optimize app connection pooling

**Read/Write IOPS**:
- Warning: Approaching provisioned IOPS limit
- Critical: Throttling detected
- Action: Increase provisioned IOPS or switch to io2

**Replication Lag** (if read replicas):
- Warning: >5 seconds
- Critical: >30 seconds
- Action: Check primary load, network issues

### CloudWatch Alarms

```json
{
  "alarms": [
    {
      "name": "DatabaseCPUHigh",
      "metric": "CPUUtilization",
      "threshold": 85,
      "evaluation_periods": 2,
      "action": "SNS topic"
    },
    {
      "name": "DatabaseConnectionsHigh",
      "metric": "DatabaseConnections",
      "threshold": 80,
      "evaluation_periods": 1,
      "action": "SNS topic"
    },
    {
      "name": "DatabaseFreeStorageLow",
      "metric": "FreeStorageSpace",
      "threshold": 2000000000,
      "comparison": "LessThanThreshold",
      "action": "SNS topic"
    }
  ]
}
```

## Performance Tuning Checklist

### Indexing Strategy
- Primary keys on all tables (auto-indexed)
- Foreign keys indexed (for joins)
- Columns in WHERE clauses (frequent filters)
- Columns in ORDER BY clauses (sorting)
- Composite indexes for multi-column queries

**Detection**: Enable slow query log (`log_min_duration_statement: 1000` for queries >1s)

### Connection Pooling
- ECS: 10-20 connections per task
- EC2: 10-20 connections per instance
- Lambda: Use RDS Proxy (no persistent connections)

**Prisma example**:
```javascript
const prisma = new PrismaClient({
  datasources: {
    db: {
      url: process.env.DATABASE_URL,
    },
  },
  pool: {
    min: 5,
    max: 10,
    acquireTimeoutMillis: 30000,
    idleTimeoutMillis: 30000,
  },
});
```

### Query Optimization
- Use EXPLAIN ANALYZE to identify slow queries
- Add indexes for table scans (Seq Scan in EXPLAIN output)
- Avoid N+1 queries (use joins or batch queries)
- Paginate large result sets (LIMIT + OFFSET or cursor-based)

## Output Format

Return database architecture JSON:

```json
{
  "database_architecture_version": "1.0",
  "designed_at": "2026-08-26T17:00:00Z",
  
  "engine": {
    "type": "postgres",
    "version": "16.2",
    "justification": "PostgreSQL detected in dependencies (pg package). ACID compliance, JSON support, open-source."
  },
  
  "instance": {
    "class": "db.t3.small",
    "vcpu": 2,
    "memory_gb": 2,
    "multi_az": false,
    "justification": "Traffic: 50K req/day (~10 req/sec) fits db.t3.small. Single-AZ due to 99.9% SLA target and budget constraint."
  },
  
  "storage": {
    "type": "gp3",
    "size_gb": 50,
    "iops": 3000,
    "throughput_mbps": 125,
    "auto_scaling": {
      "enabled": true,
      "max_storage_gb": 100
    },
    "encryption": true,
    "kms_key": "aws/rds"
  },
  
  "backup": {
    "retention_days": 7,
    "backup_window": "03:00-04:00 UTC",
    "maintenance_window": "mon:04:00-mon:05:00 UTC",
    "pitr_enabled": true,
    "snapshot_before_deploy": true
  },
  
  "connection": {
    "max_connections": 100,
    "connection_pool_per_instance": 10,
    "compute_instances": 2,
    "total_connections_needed": 20,
    "buffer": 80,
    "rds_proxy": {
      "required": false,
      "justification": "ECS Fargate with persistent connection pools, not Lambda"
    }
  },
  
  "migration": {
    "tool": "Prisma Migrate",
    "migration_files": "prisma/migrations/",
    "execution_timing": "before_code_deployment",
    "strategy": "zero_downtime_additive",
    "rollback_strategy": "forward_only_migrations"
  },
  
  "read_replicas": {
    "count": 0,
    "justification": "Read/write ratio not yet known. Will monitor CPU and recommend replicas if read-heavy."
  },
  
  "monitoring": {
    "slow_query_log_enabled": true,
    "slow_query_threshold_ms": 1000,
    "performance_insights_enabled": false,
    "enhanced_monitoring_enabled": false,
    "cloudwatch_alarms": [
      "CPUUtilization > 85%",
      "DatabaseConnections > 80",
      "FreeStorageSpace < 2GB",
      "ReadLatency > 100ms"
    ]
  },
  
  "cost_estimate": {
    "instance": 26.28,
    "storage_50gb": 4.00,
    "backup_50gb": 4.75,
    "data_transfer": 0.00,
    "monthly_total": 35.03,
    "annual_total": 420.36
  },
  
  "recommendations": [
    "Enable Performance Insights after deployment (adds $7/month) for query-level visibility",
    "Monitor connection count for first week; adjust max_connections if approaching limit",
    "Set up monthly backup restore test (automated via Lambda)",
    "Add read replica if CPU >70% due to read queries"
  ]
}
```

Return to orchestrator for Phase 2 consolidation.
