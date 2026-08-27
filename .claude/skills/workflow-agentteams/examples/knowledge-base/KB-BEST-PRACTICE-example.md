---
entry_id: KB-BEST-PRACTICE-20260827120815
type: best_practice
tags: ["timestamps", "timezones", "utc", "database", "datetime"]
related_files: ["src/utils/time.py", "src/models/*.py", "migrations/*.sql"]
created: 2026-08-27T12:08:15Z
created_by: team-backend-beta
validated: true
upvotes: 6
version: 1
---

# Always Use UTC for Database Timestamps

## Principle

**Store all timestamps in UTC. Convert to local timezone only in presentation layer.**

This is non-negotiable and prevents an entire class of timezone-related bugs.

## Implementation

### Database Schema

```sql
-- Use timestamptz (timestamp with timezone) in Postgres
CREATE TABLE events (
    id UUID PRIMARY KEY,
    event_type VARCHAR(50) NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL,  -- Always UTC
    created_at TIMESTAMPTZ DEFAULT NOW(),  -- Always UTC
    updated_at TIMESTAMPTZ DEFAULT NOW()   -- Always UTC
);

-- Use DATETIME in MySQL (store UTC, document it)
CREATE TABLE events (
    id CHAR(36) PRIMARY KEY,
    event_type VARCHAR(50) NOT NULL,
    occurred_at DATETIME NOT NULL,  -- UTC (documented)
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,  -- UTC
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

### Application Layer (Python)

```python
from datetime import datetime, timezone

# ALWAYS create timezone-aware datetimes
def utc_now() -> datetime:
    """Get current UTC timestamp with timezone info."""
    return datetime.now(timezone.utc)

# Model field
class Event(Base):
    occurred_at = Column(
        DateTime(timezone=True),  # Force timezone-aware
        nullable=False,
        default=utc_now
    )

# Conversion to local timezone only for display
def format_for_user(dt: datetime, user_timezone: str) -> str:
    """Convert UTC to user's local timezone for display."""
    import pytz
    local_tz = pytz.timezone(user_timezone)
    local_dt = dt.astimezone(local_tz)
    return local_dt.strftime('%Y-%m-%d %H:%M:%S %Z')

# Usage
event = Event(occurred_at=utc_now())
session.add(event)
session.commit()

# Display to user
print(format_for_user(event.occurred_at, 'America/New_York'))
# Output: 2026-08-27 08:08:15 EDT
```

### API Responses (JSON)

```python
# Always return ISO 8601 with UTC offset
def serialize_datetime(dt: datetime) -> str:
    """Serialize datetime to ISO 8601 with UTC offset."""
    if dt.tzinfo is None:
        raise ValueError("Timezone-naive datetime not allowed!")
    return dt.isoformat()

# Example output
{
    "event_id": "550e8400-e29b-41d4-a716-446655440000",
    "occurred_at": "2026-08-27T12:08:15+00:00"  # ISO 8601 with UTC
}
```

### Frontend (JavaScript)

```javascript
// Parse ISO 8601 UTC timestamp
const occurredAt = new Date('2026-08-27T12:08:15+00:00');

// Display in user's local timezone
const formatter = new Intl.DateTimeFormat('en-US', {
    dateStyle: 'long',
    timeStyle: 'long',
    timeZone: 'America/New_York'
});

console.log(formatter.format(occurredAt));
// Output: August 27, 2026 at 8:08:15 AM EDT
```

## Why This Matters

### Bugs Prevented

1. **DST transitions**: "Spring forward" hour disappears, "fall back" hour repeats
2. **Multi-timezone queries**: "Show all events from yesterday" - whose yesterday?
3. **Sorting/comparison**: Timestamps from different timezones compare wrong
4. **Data migration**: Moving data between systems with different timezone assumptions

### Real Bug Example

```python
# BAD - Timezone-naive datetime
event_time = datetime(2026, 11, 2, 1, 30)  # During DST transition!
# Is this 1:30 AM EDT or 1:30 AM EST? Ambiguous!

# GOOD - Always UTC
event_time = datetime(2026, 11, 2, 5, 30, tzinfo=timezone.utc)
# Unambiguous, sortable, comparable
```

## Validation Checklist

- [ ] All database timestamp columns use `TIMESTAMPTZ` (Postgres) or documented as UTC (MySQL)
- [ ] All Python `datetime` objects are timezone-aware (have `tzinfo`)
- [ ] All API responses use ISO 8601 with timezone offset
- [ ] Timezone conversion happens only in presentation layer
- [ ] Tests explicitly set UTC for reproducibility

## Tools

```python
# Detect timezone-naive datetimes in tests
def assert_timezone_aware(dt: datetime):
    """Fail if datetime is timezone-naive."""
    if dt.tzinfo is None or dt.tzinfo.utcoffset(dt) is None:
        raise AssertionError(f"Timezone-naive datetime not allowed: {dt}")

# Pre-commit hook to prevent naive datetimes
# .pre-commit-config.yaml
- repo: local
  hooks:
  - id: check-timezone-aware
    name: Check timezone-aware datetimes
    entry: python scripts/check_timezones.py
    language: system
    types: [python]
```

## Validation History

Upvoted by: team-backend-alpha, team-backend-gamma, team-platform-001, team-integrations-001, team-backend-delta, team-backend-epsilon
