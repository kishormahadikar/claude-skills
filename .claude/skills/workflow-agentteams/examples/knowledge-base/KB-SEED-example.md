# Knowledge Base Seed
**Team**: team-payments-delta
**Generated**: 2026-08-27T14:30:00+00:00
**Total Relevant Entries**: 8

This document contains relevant knowledge from previous teams working in this codebase.

## Architectural Decisions
- **[KB-ARCHITECTURAL-DECISION-20260825120534](KB-ARCHITECTURAL-DECISION-20260825120534.md)**: Use Stripe webhooks for async payment confirmation ✓ VALIDATED
  _Synchronous payment confirmation can timeout during high load. Stripe webhooks provide reliable async confirmation with automatic retries. Implemented idempotency keys to handle duplicate webhooks._

- **[KB-ARCHITECTURAL-DECISION-20260823154221](KB-ARCHITECTURAL-DECISION-20260823154221.md)**: Store payment audit logs in append-only table (3 upvotes)
  _Compliance requirement: all payment state changes must be auditable. Using append-only audit_logs table with JSON payload. Never update/delete, only insert. Retention: 7 years._

## Patterns
- **[KB-PATTERN-20260826093412](KB-PATTERN-20260826093412.md)**: Idempotency keys for payment operations ✓ VALIDATED
  _Stripe payments must use idempotency keys to prevent duplicate charges. Pattern: Generate UUID from (customer_id + amount + timestamp_rounded_to_minute). Store in Redis with 24h TTL. Check before every charge attempt._

- **[KB-PATTERN-20260824171033](KB-PATTERN-20260824171033.md)**: Webhook signature verification pattern ✓ VALIDATED
  _Always verify Stripe webhook signatures before processing. Use stripe.Webhook.construct_event() with webhook secret. Reject unverified webhooks with 401. Prevents webhook spoofing attacks._

- **[KB-PATTERN-20260827104532](KB-PATTERN-20260827104532.md)**: Redis connection pooling with manual cleanup ✓ VALIDATED
  _Redis connections MUST be explicitly closed. Connection pool doesn't auto-cleanup on Lambda timeout. Pattern: wrap all Redis calls in try/finally with explicit pool.close()._

## Gotchas (Watch Out!)
- **[KB-GOTCHA-20260826142156](KB-GOTCHA-20260826142156.md)**: Stripe webhook retries can arrive out of order ✓ VALIDATED
  _Critical: Webhooks can arrive out of order! payment_intent.succeeded may arrive BEFORE charge.succeeded due to retry delays. Always check event.created timestamp and process in order. Store last_processed_event_time in DB._

- **[KB-GOTCHA-20260825093721](KB-GOTCHA-20260825093721.md)**: Stripe API has strict rate limits per API key (2 upvotes)
  _Stripe API rate limit: 100 req/s per API key. During high load, we hit rate limits and get 429 errors. Solution: Implement exponential backoff OR use multiple API keys with load balancing. Monitor stripe_api_rate_limit_remaining metric._

- **[KB-GOTCHA-20260823110845](KB-GOTCHA-20260823110845.md)**: Currency amounts must be in cents, not dollars ✓ VALIDATED
  _Stripe amounts are in cents (smallest currency unit). $10.00 = 1000 cents. Common bug: passing 10.00 instead of 1000 results in $0.10 charge. Always multiply by 100 and convert to int._

## Best Practices
- **[KB-BEST-PRACTICE-20260826154409](KB-BEST-PRACTICE-20260826154409.md)**: Always use UTC for database timestamps ✓ VALIDATED
  _Store all timestamps in UTC, convert to local timezone only in presentation layer. Prevents DST bugs and multi-timezone confusion. Use timestamptz type in Postgres._

## Refactoring Opportunities
- **[KB-REFACTORING-20260827131245](KB-REFACTORING-20260827131245.md)**: Payment module needs circuit breaker (2 upvotes)
  _Payment service has no circuit breaker. When Stripe is down, requests pile up and cascade to database connection exhaustion. Future work: add Polly circuit breaker with exponential backoff._

---
*Full knowledge base: .wf-agentteams/knowledge-base/*
*Search: `kb search "<query>"`*
*Contribute: `kb add --type=<type> --title="<title>"`*
