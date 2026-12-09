import json
import time
import uuid
from typing import List, Optional

import httpx
from fastapi import FastAPI, Request
import os
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel

from . import config, llm
from .retriever import BM25

app = FastAPI(title="Knowledge Assistant")
index = BM25(config.DATA_DIR)
client = httpx.AsyncClient(limits=httpx.Limits(max_connections=500, max_keepalive_connections=100))

SYSTEM = ("You are an internal policy assistant. Answer ONLY from the context. "
          "Reply in the language of the question. If the context does not contain the answer, say you don't know. "
          "Cite the source ids in square brackets.")
stats = {"requests": 0, "errors": 0, "fallbacks": 0}


class Ask(BaseModel):
    question: str
    stream: bool = False
    max_tokens: Optional[int] = None
    pad_chars: int = 0  # lab 4: inflate the prompt to stress the KV cache


def build_messages(q: Ask, hits: List[dict]):
    ctx = "\n\n".join(f"[{h['id']}] {h['text']}" for h in hits)
    if q.pad_chars:
        ctx += "\n\n" + ("Additional background. " * (q.pad_chars // 23 + 1))[: q.pad_chars]
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Context:\n{ctx}\n\nQuestion: {q.question}"}]


async def generate(messages, max_tokens, rid):
    """Yield tokens from primary; on failure before the first token, retry once on the fallback."""
    backends = [llm.primary] + ([llm.fallback] if llm.fallback else [])
    for n, be in enumerate(backends):
        started = False
        try:
            async for tok in be.stream(client, messages, max_tokens):
                started = True
                yield tok
            return
        except (httpx.HTTPError, OSError):
            if started or n == len(backends) - 1:
                stats["errors"] += 1
                raise
            stats["fallbacks"] += 1


@app.get("/", include_in_schema=False)
async def ui():
    return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/ready")
async def ready():
    """Ready = the model server answers. Orchestrators should gate traffic on this, not /health."""
    try:
        r = await client.get(f"{config.LLM_BASE_URL}/models", timeout=3.0,
                             headers={"Authorization": f"Bearer {config.LLM_API_KEY}"})
        r.raise_for_status()
        return {"status": "ready", "model": config.LLM_MODEL}
    except httpx.HTTPError as e:
        return JSONResponse({"status": "llm_unreachable", "detail": str(e)[:200]}, status_code=503)


@app.get("/stats")
async def get_stats():
    return {**stats, "chunks": len(index.chunks), "model": config.LLM_MODEL, "backend": config.LLM_BASE_URL}


@app.post("/ask")
async def ask(q: Ask, request: Request):
    rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:8]
    stats["requests"] += 1
    t0 = time.perf_counter()
    hits = index.search(q.question, config.TOP_K)
    t_ret = (time.perf_counter() - t0) * 1000
    messages = build_messages(q, hits)
    max_tokens = q.max_tokens or config.LLM_MAX_TOKENS
    sources = [{"id": h["id"], "score": h["score"]} for h in hits]

    if not q.stream:
        toks, ttft = [], None
        try:
            async for t in generate(messages, max_tokens, rid):
                if ttft is None:
                    ttft = (time.perf_counter() - t0) * 1000
                toks.append(t)
        except (httpx.HTTPError, OSError):
            return JSONResponse({"request_id": rid, "error": "llm_unavailable"}, status_code=502)
        return {"request_id": rid, "answer": "".join(toks), "sources": sources,
                "timings_ms": {"retrieval": round(t_ret, 1), "ttft": round(ttft or 0, 1),
                               "total": round((time.perf_counter() - t0) * 1000, 1)},
                "chunks_out": len(toks)}

    async def sse():
        n, ttft = 0, None
        try:
            async for t in generate(messages, max_tokens, rid):
                if ttft is None:
                    ttft = (time.perf_counter() - t0) * 1000
                n += 1
                yield f"data: {json.dumps({'t': t}, ensure_ascii=False)}\n\n"
        except (httpx.HTTPError, OSError):
            yield f"data: {json.dumps({'error': 'llm_unavailable'})}\n\n"
        meta = {"request_id": rid, "sources": sources, "chunks_out": n,
                "timings_ms": {"retrieval": round(t_ret, 1), "ttft": round(ttft or 0, 1),
                               "total": round((time.perf_counter() - t0) * 1000, 1)}}
        yield f"event: done\ndata: {json.dumps(meta)}\n\n"

    return StreamingResponse(sse(), media_type="text/event-stream", headers={"x-request-id": rid})
