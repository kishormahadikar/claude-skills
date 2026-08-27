---
entry_id: KB-PATTERN-20260827104532
type: pattern
tags: ["redis", "connection-pool", "lambda", "cleanup"]
related_files: ["src/cache/redis_client.py", "src/utils/context_manager.py"]
created: 2026-08-27T10:45:32Z
created_by: team-backend-beta
validated: true
upvotes: 5
version: 1
---

# Redis Connection Pooling with Explicit Cleanup

## Problem

Redis connection pool doesn't auto-cleanup on AWS Lambda timeout. When Lambda times out, connections remain open and accumulate, eventually exhausting Redis connection limit (10,000 connections).

**Symptom:** `ConnectionError: Too many clients already` after running for several hours under load.

## Pattern

Always wrap Redis operations in try/finally with explicit pool cleanup.

```python
import redis
from contextlib import contextmanager

# Connection pool configuration
redis_pool = redis.ConnectionPool(
    host=REDIS_HOST,
    port=6379,
    max_connections=50,
    socket_connect_timeout=5,
    socket_keepalive=True,
    socket_keepalive_options={
        socket.TCP_KEEPIDLE: 60,
        socket.TCP_KEEPINTVL: 10,
        socket.TCP_KEEPCNT: 3
    }
)

@contextmanager
def redis_client():
    """Context manager for Redis client with guaranteed cleanup."""
    client = redis.Redis(connection_pool=redis_pool)
    try:
        yield client
    finally:
        # Explicitly close connection back to pool
        client.close()

# Usage
def cache_user_session(user_id: str, session_data: dict):
    """Cache user session with automatic cleanup."""
    with redis_client() as client:
        client.setex(
            f"session:{user_id}",
            3600,  # 1 hour TTL
            json.dumps(session_data)
        )

def get_user_session(user_id: str) -> dict:
    """Get user session with automatic cleanup."""
    with redis_client() as client:
        data = client.get(f"session:{user_id}")
        return json.loads(data) if data else None
```

## Why This Works

1. **Context manager ensures cleanup**: Even on exceptions or timeouts, `finally` block runs
2. **Pool reuse**: Closed connections return to pool instead of dying
3. **Socket keepalive**: Prevents stale connections from accumulating
4. **Connection timeout**: Fast-fails on connection issues instead of hanging

## Monitoring

Add these CloudWatch metrics:

```python
def monitor_redis_pool():
    """Log Redis pool health metrics."""
    pool_stats = {
        'created_connections': redis_pool._created_connections,
        'available_connections': len(redis_pool._available_connections),
        'in_use_connections': len(redis_pool._in_use_connections)
    }
    logger.info(f"Redis pool stats: {pool_stats}")
```

Alert if `in_use_connections` stays high for >5 minutes.

## Related Issues

- Initially tried `atexit` handlers - doesn't work on Lambda timeout
- Tried connection-per-request - too slow, 50ms overhead per request
- This pattern reduces connection overhead to <1ms

## Validation History

Upvoted by: team-backend-gamma, team-platform-001, team-backend-delta, team-integrations-002, team-backend-epsilon
