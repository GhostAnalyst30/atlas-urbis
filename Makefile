.PHONY: dev dev-api dev-web install lint test seed seed-cartagena health

PYTHON ?= python
VENV ?= .venv

# ── Instalación (local sin Docker) ────────────────────────────────
install:
	$(PYTHON) -m venv $(VENV)
	$(VENV)/Scripts/pip install -e ".[dev]" 2>/dev/null || $(VENV)/bin/pip install -e ".[dev]"
	cd apps/web && npm install

# ── Desarrollo ────────────────────────────────────────────────────
dev-api:
	$(VENV)/Scripts/uvicorn atlas_api.main:app --reload --host 0.0.0.0 --port 8000 2>/dev/null || \
	$(VENV)/bin/uvicorn atlas_api.main:app --reload --host 0.0.0.0 --port 8000

dev-web:
	cd apps/web && npm run dev

dev:
	@echo "Ejecuta en dos terminales: make dev-api && make dev-web"

# ── Calidad ───────────────────────────────────────────────────────
lint:
	$(VENV)/Scripts/ruff check packages apps/api 2>/dev/null || $(VENV)/bin/ruff check packages apps/api
	cd apps/web && npm run lint

test:
	$(VENV)/Scripts/pytest -q 2>/dev/null || $(VENV)/bin/pytest -q

health:
	curl -s http://localhost:8000/health | $(PYTHON) -m json.tool

# ── Datos ─────────────────────────────────────────────────────────
seed:
	$(VENV)/Scripts/python data/pipelines/seed_geojson.py 2>/dev/null || \
	$(VENV)/bin/python data/pipelines/seed_geojson.py

seed-cartagena:
	$(VENV)/Scripts/python data/pipelines/etl_osm_cartagena.py 2>/dev/null || \
	$(VENV)/bin/python data/pipelines/etl_osm_cartagena.py

# ── Docker opcional ───────────────────────────────────────────────
docker-up:
	docker compose -f infra/docker-compose.yml up -d

docker-down:
	docker compose -f infra/docker-compose.yml down
