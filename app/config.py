import os

# Hosted and self-hosted are just two env profiles of the same OpenAI-compatible interface.
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:8000/v1")
LLM_API_KEY = os.getenv("LLM_API_KEY", "EMPTY")
LLM_MODEL = os.getenv("LLM_MODEL", "Qwen/Qwen2.5-7B-Instruct-AWQ")
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "60"))
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "256"))

# Optional: if the primary errors or times out, retry here (e.g. a hosted API).
FALLBACK_BASE_URL = os.getenv("FALLBACK_BASE_URL", "")
FALLBACK_API_KEY = os.getenv("FALLBACK_API_KEY", "EMPTY")
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "")

TOP_K = int(os.getenv("TOP_K", "3"))
DATA_DIR = os.getenv("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data", "policies"))
