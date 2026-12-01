.PHONY: install mock app bench test up down
install:
	pip install -r requirements.txt
mock:        ## offline model server on :8000 (not real vLLM numbers)
	uvicorn infra.mock_llm:app --port 8000
app:         ## knowledge assistant on :9000, pointing at LLM_BASE_URL
	uvicorn app.main:app --port 9000
bench:
	python -m bench.loadgen --mode app --url http://localhost:9000 -c 1 4 16 32 -n 64 --out results.json
test:
	python -m pytest -q tests
up:
	docker compose -f docker/docker-compose.yml up --build -d
down:
	docker compose -f docker/docker-compose.yml down
