# Lab 1 — Hosted vs self-hosted (7 min)

**Goal:** run the same request against two OpenAI-compatible endpoints and see that only three env vars differ.

1. Open `notebooks/lab_colab.ipynb`, runtime = T4 GPU. Run the setup cell first (install takes a few minutes; we talk while it runs).
2. Run **Lab 1** cells: vLLM starts on your own GPU, then one chat request.
3. Instructor shares a hosted-API profile (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`). Run the same prompt against it.
4. Fill the first three rows of the **Decision Scorecard**: latency felt, where the data went, who operates it.

**Check:** you got an answer from both. Note: time to first response, and the model name each returned.

**Think:** which of your real workloads could *never* use the hosted profile? Why?
