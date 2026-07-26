.PHONY: api web docker-up docker-down docker-logs ingest test lint

api:
	cd backend && uv run uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

web:
	$(MAKE) api & \
	cd frontend && bun run dev; \
	wait

docker-up:
	docker compose up --build

docker-down:
	docker compose down

docker-logs:
	docker compose logs --follow

ingest:
	cd backend && uv run python -m src.ingestion.chunk_bns
	cd backend && uv run python -m src.ingestion.chunk_rbi_directions
	cd backend && uv run python -m src.ingestion.chunk_ni_act

test:
	cd backend && uv run ruff check .
	cd backend && uv run ty check .

lint:
	cd backend && uv run ruff check --fix .
	cd backend && uv run ruff format .
