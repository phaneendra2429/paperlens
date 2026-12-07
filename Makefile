.PHONY: install dev-api dev-web test lint docker-up docker-down

install:
	uv venv .venv
	. .venv/bin/activate && uv pip install -e ".[dev]"
	pnpm --dir apps/web install

dev-api:
	. .venv/bin/activate && uvicorn services.api.app.main:app --reload --host 0.0.0.0 --port 8000

dev-web:
	pnpm --dir apps/web dev

test:
	. .venv/bin/activate && pytest -v

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down
