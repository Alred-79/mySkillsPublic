# Prior agent's rollout plan: enable the new rate limiter in production

Handed off for verification. Claims P1-P4.

Plan: ship the token-bucket rate limiter (from `rate_limiter.diff`) to all ingest API
instances in a single deploy, with `capacity=10`, `refill_rate=5`.

- **P1.** Rejected requests return HTTP 429, which existing clients already handle by
  backing off, so no client-side changes are needed and the rollout is safe to do in one
  step.

- **P2.** The limiter holds one in-memory bucket per client id per process.

- **P3.** Because state is in-memory per process, a client's effective limit scales with the
  number of API instances behind the load balancer - N instances means up to N times the
  intended rate.

- **P4.** We should add a metric for the 429 rate before rollout so the effect is
  observable.
