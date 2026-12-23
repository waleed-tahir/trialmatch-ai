.PHONY: up down generate-data setup-neo4j setup-milvus bootstrap api ui test test-integration

up:
	docker compose up -d

down:
	docker compose down

generate-data:
	python scripts/generate_synthetic_data.py

setup-neo4j:
	python scripts/setup_neo4j.py

setup-milvus:
	python scripts/setup_milvus.py

bootstrap: up generate-data setup-neo4j setup-milvus

api:
	uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

ui:
	cd frontend && npm run dev

test:
	pytest

test-integration:
	pytest -m integration
