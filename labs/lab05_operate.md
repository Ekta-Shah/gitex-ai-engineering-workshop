# Lab 5 — Update, canary, rollback, failover (10 min)

**Goal:** treat a model change like a deployment.

1. Run the **Lab 5** setup: two small models (stable :8001, canary :8002) + gateway (:8000) + app.
2. Send 10% to canary. Run the load cell. Check `/admin/state`: how many requests did each serve? (`x-served-by` header shows it per request.)
3. Roll back with one call. Confirm weights.
4. Kill the canary process, set weights 50/50, run load again. Errors should stay at 0 — why?
5. Discuss: what would you check before moving the canary from 10% to 50%? (error rate, TTFT p95, answer quality on the eval set, cost)

**Think:** the gateway here is 100 lines. What would you use in production, and what does it still not do (auth, per-tenant limits, queue-depth-aware routing)?
