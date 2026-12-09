# From Prototype to Production — workshop repo

Enterprise knowledge assistant (bilingual EN/AR policy Q&A) taken from prototype toward production: model serving with vLLM, containers, load benchmarking, canary/rollback.

```
app/        FastAPI service: BM25 retrieval, streaming, fallback backend, /health /ready /stats
gateway/    Tiny model gateway: weighted canary, failover, one-call rollback
bench/      Closed-loop load generator (TTFT, tokens/s, p50/p95)
infra/      serve_vllm.sh, mock_llm.py (offline stand-in, NOT real numbers)
docker/     Dockerfile + compose (mock models by default, vLLM under --profile gpu)
notebooks/  lab_api_colab.ipynb — the participant path (any OpenAI or Anthropic key, no GPU)
            lab_colab.ipynb     — optional: self-hosted vLLM on a free Colab T4
data/       Synthetic policies (EN+AR) + eval questions
```

## Run on a laptop (no GPU)
```
pip install -r requirements.txt
make mock            # terminal 1: fake model server :8000
LLM_MODEL=mock-7b make app   # terminal 2
make bench           # terminal 3
```
or `make up` for the full containerised stack (app, gateway, stable + canary mock models).

## Run with an API key (no GPU)
Open `notebooks/lab_api_colab.ipynb` in Colab, pick a provider, paste a key. Part B (optional, T4 runtime) serves a small model with vLLM, deploys the assistant on it with a chat UI (`app/static`), and shows batching, `/metrics`, tuning knobs and GPU-failure fallback.

## Run on a GPU (Colab/Kaggle T4, L4, ...)
Open `notebooks/lab_colab.ipynb`. Or: `bash infra/serve_vllm.sh` then `make app`.

## Point at any provider
`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` — any OpenAI-compatible endpoint. `FALLBACK_BASE_URL` adds a retry target.
