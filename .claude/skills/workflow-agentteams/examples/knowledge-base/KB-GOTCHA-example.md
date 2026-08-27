---
entry_id: KB-GOTCHA-20260827111523
type: gotcha
tags: ["auth", "middleware", "rate-limiting", "security", "ddos"]
related_files: ["src/middleware/index.ts", "src/middleware/auth.ts", "src/middleware/rate_limit.ts"]
created: 2026-08-27T11:15:23Z
created_by: team-security-001
validated: true
upvotes: 8
version: 1
---

# Auth Middleware Runs BEFORE Rate Limiter - DDoS Risk

## The Trap

In Express/Fastify middleware chains, **order matters critically**. We had authentication middleware before rate limiting:

```typescript
// WRONG - DDoS vulnerability!
app.use(authMiddleware);      // Runs first
app.use(rateLimitMiddleware);  // Runs second
app.use(routes);
```

This means **unauthenticated requests bypass rate limiting entirely**.

## What Happened

Production incident on 2026-08-20:
- Attacker sent 50,000 req/s to `/api/auth/login`
- Auth middleware validated JWT on every request
- JWT validation hit database to check revocation status
- Database connection pool exhausted in 30 seconds
- Entire API went down for 12 minutes

**Root cause:** Unauthenticated requests weren't rate-limited before hitting expensive auth checks.

## The Fix

**Always put rate limiting BEFORE authentication:**

```typescript
// CORRECT - Rate limit first!
app.use(rateLimitMiddleware);  // Runs first - blocks bad actors
app.use(authMiddleware);       // Runs second - only for allowed requests
app.use(routes);
```

Even better - use tiered rate limiting:

```typescript
// Aggressive rate limit for unauthenticated requests
app.use(rateLimitMiddleware({
  windowMs: 1000,        // 1 second
  max: 10,               // 10 requests per second
  skipSuccessfulRequests: true,  // Only count failed auth
  keyGenerator: (req) => req.ip
}));

// Authentication
app.use(authMiddleware);

// Relaxed rate limit for authenticated requests
app.use(authenticatedRateLimitMiddleware({
  windowMs: 1000,
  max: 100,              // 100 requests per second
  keyGenerator: (req) => req.user.id
}));

// Routes
app.use(routes);
```

## Warning Signs

You have this vulnerability if:
1. Auth middleware is registered before rate limiting
2. Rate limiting only applies to authenticated routes
3. Auth checks hit database/cache on every request
4. No separate rate limit for auth endpoints

## Test It

```bash
# Simulate attack on auth endpoint
ab -n 10000 -c 100 https://api.example.com/auth/login

# Check if rate limiting triggers
# Should see 429 Too Many Requests after ~10 requests
# NOT 401 Unauthorized (that means auth ran first!)
```

## Related Patterns

- [KB-PATTERN-20260825141201] Circuit breaker pattern for auth service
- [KB-PATTERN-20260826093412] Redis-backed distributed rate limiting

## Validation History

Upvoted by: team-backend-alpha, team-backend-beta, team-platform-001, team-security-002, team-integrations-001, team-backend-gamma, team-backend-delta, team-platform-002
