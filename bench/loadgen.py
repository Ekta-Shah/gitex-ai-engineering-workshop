"""Closed-loop load generator. Measures TTFT, tokens/s and latency percentiles at several concurrency levels.

  python -m bench.loadgen --mode app --url http://localhost:9000 -c 1 4 16 32 -n 64
  python -m bench.loadgen --mode llm --url http://localhost:8000/v1 --model <name> --pad-chars 8000 -c 16
"""
import argparse
import asyncio
import json
import os
import random
import statistics as st
import time

import httpx

QS = os.path.join(os.path.dirname(__file__), "..", "data", "eval_questions.jsonl")


def questions():
    with open(QS, encoding="utf-8") as f:
        return [json.loads(l)["q"] for l in f if l.strip()]


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(len(xs) * p))] if xs else float("nan")


async def one_app(client, url, q, pad, max_tokens):
    t0 = time.perf_counter()
    ttft, n = None, 0
    body = {"question": q, "stream": True, "max_tokens": max_tokens, "pad_chars": pad}
    async with client.stream("POST", f"{url}/ask", json=body) as r:
        if r.status_code != 200:
            return None
        async for line in r.aiter_lines():
            if line.startswith("data:") and '"t"' in line:
                if ttft is None:
                    ttft = time.perf_counter() - t0
                n += 1
            elif line.startswith("data:") and "error" in line:
                return None
    return ttft, n, time.perf_counter() - t0


async def one_llm(client, url, model, key, q, pad, max_tokens):
    t0 = time.perf_counter()
    ttft, n = None, 0
    content = q + ("\n" + "Additional background. " * (pad // 23 + 1))[:pad] if pad else q
    body = {"model": model, "stream": True, "max_tokens": max_tokens, "temperature": 0.1,
            "messages": [{"role": "user", "content": content}]}
    async with client.stream("POST", f"{url}/chat/completions", json=body,
                             headers={"Authorization": f"Bearer {key}"}) as r:
        if r.status_code != 200:
            return None
        async for line in r.aiter_lines():
            if line.startswith("data:") and "[DONE]" not in line:
                try:
                    if json.loads(line[5:])["choices"][0]["delta"].get("content"):
                        if ttft is None:
                            ttft = time.perf_counter() - t0
                        n += 1
                except (KeyError, IndexError, json.JSONDecodeError):
                    pass
    return ttft, n, time.perf_counter() - t0


async def run_level(args, c, qs):
    sem = asyncio.Semaphore(c)
    results = []
    async with httpx.AsyncClient(timeout=120, limits=httpx.Limits(max_connections=c + 10)) as client:
        async def worker(q):
            async with sem:
                try:
                    if args.mode == "app":
                        r = await one_app(client, args.url, q, args.pad_chars, args.max_tokens)
                    else:
                        r = await one_llm(client, args.url, args.model, args.key, q, args.pad_chars, args.max_tokens)
                except httpx.HTTPError:
                    r = None
                results.append(r)
        t0 = time.perf_counter()
        await asyncio.gather(*(worker(random.choice(qs)) for _ in range(args.n)))
        wall = time.perf_counter() - t0
    ok = [r for r in results if r and r[0] is not None]
    ttft = [r[0] * 1000 for r in ok]
    lat = [r[2] * 1000 for r in ok]
    toks = sum(r[1] for r in ok)
    return {"concurrency": c, "requests": args.n, "errors": args.n - len(ok),
            "ttft_p50_ms": round(pct(ttft, .5)), "ttft_p95_ms": round(pct(ttft, .95)),
            "lat_p50_ms": round(pct(lat, .5)), "lat_p95_ms": round(pct(lat, .95)),
            "tokens_per_s": round(toks / wall, 1), "req_per_s": round(len(ok) / wall, 2)}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["app", "llm"], default="app")
    ap.add_argument("--url", default="http://localhost:9000")
    ap.add_argument("--model", default="")
    ap.add_argument("--key", default="EMPTY")
    ap.add_argument("-c", type=int, nargs="+", default=[1, 4, 16, 32])
    ap.add_argument("-n", type=int, default=64)
    ap.add_argument("--max-tokens", type=int, default=128)
    ap.add_argument("--pad-chars", type=int, default=0)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    qs = questions()
    rows = []
    hdr = f"{'conc':>4} {'err':>3} {'ttft p50':>9} {'ttft p95':>9} {'lat p50':>8} {'lat p95':>8} {'tok/s':>7} {'req/s':>6}"
    print(hdr)
    for c in args.c:
        r = await run_level(args, c, qs)
        rows.append(r)
        print(f"{r['concurrency']:>4} {r['errors']:>3} {r['ttft_p50_ms']:>9} {r['ttft_p95_ms']:>9} "
              f"{r['lat_p50_ms']:>8} {r['lat_p95_ms']:>8} {r['tokens_per_s']:>7} {r['req_per_s']:>6}")
    if args.out:
        with open(args.out, "w") as f:
            json.dump({"args": vars(args), "rows": rows}, f, indent=2)


if __name__ == "__main__":
    asyncio.run(main())
