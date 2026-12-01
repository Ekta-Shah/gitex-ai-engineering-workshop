# Lab 3 — Containerise (8 min) — laptop or GitHub Codespaces

Colab has no Docker daemon, so this lab runs on your laptop (or Codespaces) against the **mock model servers** — it is about packaging and behaviour, not model quality.

1. `make up` (= `docker compose -f docker/docker-compose.yml up --build -d`). Four containers: app, gateway, llm-stable, llm-canary.
2. `curl localhost:9000/ready`, then `docker compose -f docker/docker-compose.yml ps` — note the app's health status.
3. Read `docker/Dockerfile`: why `python:3.11-slim`, why the requirements layer is copied first, why a non-root user, what HEALTHCHECK does.
4. Break it: `docker compose -f docker/docker-compose.yml stop llm-stable llm-canary`. Hit `/ask`. What does the user see? What does `/ready` say?
5. `make down`.

**Check:** you can explain which env vars switch the same image between mock, self-hosted and hosted.

**Think:** the `vllm` service sits behind `--profile gpu`. What would you pin before shipping it (image tag, model revision, weights location)?
