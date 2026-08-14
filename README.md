# Atlas Urbis

Motor conversacional de simulación urbana — **Cartagena-first**.  
Plan maestro: [docs/PLAN_3.md](docs/PLAN_3.md) · Roadmap: [docs/ROADMAP.md](docs/ROADMAP.md)

## Requisitos

- Python 3.11+
- Node.js 20+
- *(Opcional)* PostgreSQL 16 + PostGIS — o Supabase cloud
- *(Opcional)* Docker — solo si prefieres contenedores

## Desarrollo local

### 1. Clonar y configurar

```powershell
cd atlas-urbis
copy .env.example .env
```

Por defecto `USE_GEOJSON_FALLBACK=true` — ves Cartagena en MapLibre (Carto) con el seed. Para el gemelo OSM completo usa PostGIS (abajo).

### 2. Backend

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"
python data/pipelines/seed_geojson.py
make dev-api
# o: uvicorn atlas_api.main:app --reload --port 8000
```

Verifica: http://localhost:8000/health

### 3. Frontend

```powershell
cd apps/web
npm install
npm run dev
```

Abre: http://localhost:5173

### Script Windows (todo en uno)

```powershell
.\scripts\setup-local.ps1
```

## Con PostGIS (gemelo OSM de Cartagena)

1. `make docker-up` (PostGIS en :5432) **o** PostgreSQL+PostGIS / Supabase
2. Aplica migraciones `supabase/migrations/001_init.sql` y `002_osm_cartagena.sql` (Docker las monta al crear el volumen)
3. `.env`: `DATABASE_URL=postgresql://postgres:postgres@localhost:5432/atlas_urbis` y `USE_GEOJSON_FALLBACK=false`
4. `pip install -e ".[etl]"` y `make seed-cartagena` (varios minutos la primera vez; cache OSM en `data/pipelines/cache/`)
5. Reinicia la API — el visor usa tiles vectoriales (`/api/tiles/{z}/{x}/{y}.pbf`) y GraphML en `data/cache/`

El ETL debe usar la URL directa de Postgres (puerto 5432), no el pooler de transacción de Supabase (6543).

## Con Supabase

1. Crea proyecto en [supabase.com](https://supabase.com)
2. SQL Editor → ejecuta `001_init.sql` y `002_osm_cartagena.sql`
3. `.env`: `DATABASE_URL` con connection string **directa** (5432) para el ETL; el pooler (6543) vale para la API
4. `USE_GEOJSON_FALLBACK=false` cuando el ETL esté cargado

## Docker (opcional)

```bash
make docker-up
# PostGIS :5432, Redis :6379
# Si el volumen ya existía, recrea para aplicar migraciones:
# docker compose -f infra/docker-compose.yml down -v && make docker-up
```

## Despliegue cloud (post-M3)

| Servicio | App | Config |
|----------|-----|--------|
| Vercel | `apps/web` | `vercel.json` |
| Render | `apps/api` | `render.yaml` |
| Supabase | PostGIS + pgvector | `supabase/migrations/` |

## Estructura

```
apps/web/          # React + MapLibre 2D (default) + Cesium 3D opcional
apps/api/          # FastAPI + tiles MVT
packages/schemas/  # ScenarioPlan, MetricValue, ImpactReport
packages/geo/      # Grafo NetworkX / GraphML / PostGIS
data/seed/         # GeoJSON Cartagena (CI / demo sin PostGIS)
```

## Hitos

| Hito | Entregable | Estado |
|------|------------|--------|
| **M0** | Gemelo 3D + schemas | Completo |
| **M1** | Cierre vial + MetricValue + simulación | Completo |
| **M2** | Calibration Lab 5 casos | Pendiente |

## CRS

Cartagena usa **EPSG:9377** (MAGNA-SIRGAS / Colombia). El visor y las tiles van en WGS84 (EPSG:4326); el ETL escribe también `geom_9377` para análisis.
