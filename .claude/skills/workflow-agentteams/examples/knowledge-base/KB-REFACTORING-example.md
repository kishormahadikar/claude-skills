---
entry_id: KB-REFACTORING-20260827131245
type: refactoring
tags: ["refactoring", "circuit-breaker", "payments", "resilience", "technical-debt"]
related_files: ["src/payment/stripe_client.py", "src/payment/webhook_handler.py"]
created: 2026-08-27T13:12:45Z
created_by: team-payments-gamma
validated: false
upvotes: 2
version: 1
---

# Payment Module Needs Circuit Breaker

## Current State

Payment service has direct integration with Stripe API with no circuit breaker or fallback mechanism.

```python
# Current implementation - no resilience
class StripeClient:
    def charge_customer(self, amount: int, customer_id: str):
        # Direct API call, no protection
        return stripe.Charge.create(
            amount=amount,
            currency='usd',
            customer=customer_id
        )
```

## Problem

When Stripe has an outage (happens 2-3 times per year):
1. Payment requests start timing out (30s default timeout)
2. Request threads pile up waiting for Stripe
3. Database connection pool exhausts (threads holding connections)
4. Cascade failure - entire API becomes unresponsive
5. Takes 15-20 minutes to recover even after Stripe comes back

**Last incident:** 2026-08-15, Stripe down for 8 minutes, our API down for 23 minutes.

## Proposed Solution

Implement circuit breaker pattern with Polly (or similar library):

```python
from polly import CircuitBreaker, CircuitBreakerOpenError
import logging

# Circuit breaker configuration
stripe_circuit_breaker = CircuitBreaker(
    failure_threshold=5,           # Open after 5 failures
    recovery_timeout=60,           # Try again after 60 seconds
    expected_exception=stripe.error.StripeError,
    on_open=lambda: logging.error("Stripe circuit breaker OPEN"),
    on_close=lambda: logging.info("Stripe circuit breaker CLOSED"),
)

class ResilientStripeClient:
    def charge_customer(self, amount: int, customer_id: str):
        try:
            # Wrap Stripe call in circuit breaker
            with stripe_circuit_breaker:
                return stripe.Charge.create(
                    amount=amount,
                    currency='usd',
                    customer=customer_id,
                    timeout=5  # Fail fast, don't hang
                )
        except CircuitBreakerOpenError:
            # Circuit is open - don't even try
            logging.warning("Stripe circuit breaker open, queueing payment")
            self._queue_payment_for_retry(amount, customer_id)
            raise PaymentServiceUnavailableError(
                "Payment service temporarily unavailable, payment queued for retry"
            )
        except stripe.error.StripeError as e:
            # Stripe error - will count toward circuit breaker
            logging.error(f"Stripe error: {e}")
            raise

    def _queue_payment_for_retry(self, amount: int, customer_id: str):
        """Queue payment in SQS for retry when Stripe recovers."""
        sqs.send_message(
            QueueUrl=PAYMENT_RETRY_QUEUE,
            MessageBody=json.dumps({
                'amount': amount,
                'customer_id': customer_id,
                'queued_at': utc_now().isoformat()
            })
        )
```

## Benefits

1. **Fail fast**: Don't wait 30s for timeout when Stripe is down
2. **Prevent cascade**: Stop sending requests after 5 failures
3. **Auto-recovery**: Test Stripe every 60s, close circuit when healthy
4. **Graceful degradation**: Queue payments for retry instead of hard failure
5. **Monitoring**: Circuit state changes are logged/alerted

## Estimated Effort

- **Research/design**: 2 hours (choose circuit breaker library)
- **Implementation**: 4 hours (integrate, test)
- **Testing**: 3 hours (chaos engineering - simulate Stripe outage)
- **Deployment**: 1 hour (gradual rollout with monitoring)

**Total:** ~10 hours (~1.5 days)

## Risks

- **Library dependency**: Need to evaluate Polly vs alternatives
- **Queue scaling**: SQS retry queue needs capacity planning
- **State management**: Circuit breaker state needs to be shared across instances (use Redis)

## Related Issues

- [JIRA-1234] "API unresponsive during Stripe outage"
- [JIRA-1567] "Payment processing delays"
- [KB-PATTERN-20260825141201] Circuit breaker pattern examples

## Metrics to Track

After implementation:
- `stripe_circuit_breaker_state` (closed/open/half-open)
- `stripe_payment_retry_queue_depth`
- `stripe_api_response_time_p99`
- `payment_success_rate`

## Priority

**Medium-High**. Not critical, but next Stripe outage will cause another cascade failure. Should be implemented before Q4 holiday traffic.

## Validation History

Upvoted by: team-platform-001, team-backend-alpha
