#!/usr/bin/env bash
# Launch vLLM with an OpenAI-compatible API (+ Prometheus /metrics on the same port).
# Colab/Kaggle T4 (16 GB, no bf16): defaults below.  L4/A10 24 GB: raise MAX_LEN, drop --dtype.
set -euo pipefail
MODEL=${MODEL:-Qwen/Qwen2.5-7B-Instruct-AWQ}
PORT=${PORT:-8000}
MAX_LEN=${MAX_LEN:-4096}
MAX_SEQS=${MAX_SEQS:-64}
GPU_UTIL=${GPU_UTIL:-0.90}
exec python -m vllm.entrypoints.openai.api_server \
  --model "$MODEL" --port "$PORT" --dtype half \
  --max-model-len "$MAX_LEN" --max-num-seqs "$MAX_SEQS" \
  --gpu-memory-utilization "$GPU_UTIL" --enable-prefix-caching "$@"
