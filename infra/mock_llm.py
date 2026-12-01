"""Offline stand-in for vLLM (OpenAI-compatible + vllm-style /metrics). Fallback B and for developing without a GPU.
Models continuous batching crudely: up to MAX_SEQS requests decode together; each step slows with batch size.
Numbers are NOT real vLLM numbers and must never go on a slide.

  python -m uvicorn infra.mock_llm:app --port 8000
"""
import asyncio
import json
import os
import time

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

MAX_SEQS = int(os.getenv("MOCK_MAX_SEQS", "16"))
STEP_MS = float(os.getenv("MOCK_STEP_MS", "25"))
MODEL = os.getenv("MOCK_MODEL", "mock-7b")
VERSION = os.getenv("MOCK_VERSION", "v1")
FAIL = os.getenv("MOCK_FAIL", "") == "1"

app = FastAPI()
slots = asyncio.Semaphore(MAX_SEQS)
running = waiting = 0
done = 0


@app.get("/v1/models")
async def models():
    if FAIL:
        return JSONResponse({"error": "down"}, status_code=503)
    return {"data": [{"id": MODEL, "version": VERSION}]}


@app.get("/metrics")
async def metrics():
    return (f"vllm:num_requests_running {running}\nvllm:num_requests_waiting {waiting}\n"
            f"vllm:request_success_total {done}\nvllm:gpu_cache_usage_perc {running / MAX_SEQS:.3f}\n")


@app.post("/v1/chat/completions")
async def chat(req: Request):
    global running, waiting, done
    if FAIL:
        return JSONResponse({"error": "down"}, status_code=503)
    body = await req.json()
    max_tokens = min(int(body.get("max_tokens", 64)), 80)
    prompt = " ".join(m["content"] for m in body["messages"])
    prompt_tokens = len(prompt) // 4
    words = f"[{VERSION}] Based on the policy context provided, the answer is stated in the cited source.".split()

    async def gen():
        global running, waiting, done
        waiting += 1
        await slots.acquire()
        waiting -= 1
        running += 1
        try:
            await asyncio.sleep(prompt_tokens * 0.0002)  # prefill grows with prompt length
            for i in range(max_tokens):
                await asyncio.sleep(STEP_MS * (1 + 0.04 * running) / 1000)
                w = words[i % len(words)] + " "
                chunk = {"choices": [{"delta": {"content": w}}]}
                yield f"data: {json.dumps(chunk)}\n\n"
            yield "data: [DONE]\n\n"
        finally:
            running -= 1
            done += 1
            slots.release()

    return StreamingResponse(gen(), media_type="text/event-stream")
