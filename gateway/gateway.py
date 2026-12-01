"""Tiny model gateway for Lab 5: weighted canary routing, health-based failover, one-call rollback.
Sits between the app and N OpenAI-compatible model servers. In production use nginx/Envoy/LiteLLM/a service mesh;
this exists so the *behaviour* is visible in 100 lines.

  BACKENDS='stable=http://localhost:8001,canary=http://localhost:8002' uvicorn gateway.gateway:app --port 8000
  curl -XPOST localhost:8000/admin/weights -d '{"stable":90,"canary":10}'
  curl -XPOST localhost:8000/admin/rollback
"""
import asyncio
import os
import random
from typing import Dict

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

BACKENDS: Dict[str, str] = dict(p.split("=", 1) for p in os.getenv("BACKENDS", "").split(",") if p)
weights = {n: (100 if i == 0 else 0) for i, n in enumerate(BACKENDS)}
healthy = {n: True for n in BACKENDS}
counts = {n: 0 for n in BACKENDS}
client = httpx.AsyncClient(timeout=httpx.Timeout(120, connect=3))
app = FastAPI()


async def _probe():
    while True:
        for n, u in BACKENDS.items():
            try:
                r = await client.get(f"{u}/v1/models", timeout=2)
                healthy[n] = r.status_code == 200
            except httpx.HTTPError:
                healthy[n] = False
        await asyncio.sleep(2)


@app.on_event("startup")
async def _start():
    asyncio.create_task(_probe())


def pick(exclude=()):
    live = {n: w for n, w in weights.items() if healthy[n] and n not in exclude and w > 0}
    if not live:  # weights say nobody, but something healthy exists: better degraded than down
        live = {n: 1 for n in BACKENDS if healthy[n] and n not in exclude}
    if not live:
        return None
    return random.choices(list(live), weights=list(live.values()))[0]


@app.get("/admin/state")
async def state():
    return {"weights": weights, "healthy": healthy, "served": counts}


@app.post("/admin/weights")
async def set_weights(w: Dict[str, int]):
    for n in w:
        if n not in BACKENDS:
            return JSONResponse({"error": f"unknown backend {n}"}, status_code=400)
    weights.update(w)
    return weights


@app.post("/admin/rollback")
async def rollback():
    first = next(iter(BACKENDS))
    for n in weights:
        weights[n] = 100 if n == first else 0
    return weights


@app.api_route("/v1/{path:path}", methods=["GET", "POST"])
async def proxy(path: str, request: Request):
    body = await request.body()
    headers = {k: v for k, v in request.headers.items() if k.lower() in ("authorization", "content-type")}
    tried = []
    while True:
        name = pick(tried)
        if name is None:
            return JSONResponse({"error": "no healthy backend"}, status_code=503)
        tried.append(name)
        try:
            req = client.build_request(request.method, f"{BACKENDS[name]}/v1/{path}", content=body, headers=headers)
            r = await client.send(req, stream=True)
        except httpx.HTTPError:
            healthy[name] = False
            continue
        if r.status_code >= 500 and len(tried) < len(BACKENDS):
            await r.aclose()
            continue
        counts[name] += 1

        async def body_iter(r=r):
            try:
                async for chunk in r.aiter_raw():
                    yield chunk
            finally:
                await r.aclose()
        return StreamingResponse(body_iter(), status_code=r.status_code,
                                 media_type=r.headers.get("content-type"),
                                 headers={"x-served-by": name})
