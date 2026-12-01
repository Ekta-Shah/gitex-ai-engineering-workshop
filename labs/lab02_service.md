# Lab 2 — The service layer (10 min)

**Goal:** see what makes a model call a service: streaming, health vs readiness, fallback, request IDs.

1. Run **Lab 2** cells (app starts on :9000). Ask the English and Arabic questions.
2. Read `app/main.py` for 2 minutes: find `/health`, `/ready`, `generate()`, the `x-request-id` header.
3. Call `/ready` and `/stats`. Then stop the model server and call `/ready` again.
4. *(optional)* set `FALLBACK_BASE_URL` to the hosted profile, kill the model server, ask again. Check `/stats` → `fallbacks`.

**Check:** `/health` stays 200 while `/ready` goes 503 when the model is down. Why must a load balancer use `/ready`?

**Think:** retrieval answered Arabic questions from Arabic documents only. What would break if a user asked in English about an Arabic-only policy?
