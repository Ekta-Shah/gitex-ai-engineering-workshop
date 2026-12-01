# Lab 4 — Benchmark and find the bottleneck (12 min) — the core lab

**Goal:** measure, then break it on purpose.

1. Run the **Lab 4** short-prompt benchmark (concurrency 1, 4, 16, 32). Write down for each level: TTFT p95, tokens/s.
2. Run the long-prompt benchmark (≈3k tokens of context). What moved first?
3. Print the `/metrics` cell. Find: requests running, requests waiting, KV-cache usage.
4. Plot cell → compare the curves.
5. Experiment (pick one): restart with `MAX_SEQS=8`, or `MAX_LEN=8192`. Rerun concurrency 16/32.

**Expected shape (don't expect identical numbers):** tokens/s climbs with concurrency then flattens; TTFT p95 stays low then jumps once requests queue; long prompts hit the wall earlier.

**Write down your answers:**
- Concurrency where TTFT p95 exceeded 2 s: ____
- Tokens/s at saturation: ____
- What `waiting` showed there: ____
- Your cost per 1M tokens = (instance $/hr) / (tokens/s × 3600) × 1,000,000 — at *your* utilisation, not 100%.
