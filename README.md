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

Por defecto `USE_GEOJSON_FALLBACK=true` — no necesitas PostGIS para M0.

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

## Con PostGIS local (Windows)

1. Instala [PostgreSQL + PostGIS](https://postgis.net/install/)
2. Crea BD `atlas_urbis` y ejecuta `infra/init-db.sql`
3. En `.env`: `DATABASE_URL=postgresql://...` y `USE_GEOJSON_FALLBACK=false`
4. `pip install -e ".[etl]"` y `make seed-cartagena` *(ETL completo en progreso)*

## Con Supabase

1. Crea proyecto en [supabase.com](https://supabase.com)
2. SQL Editor → ejecuta `supabase/migrations/001_init.sql`
3. `.env`: `DATABASE_URL` con connection string del pooler (puerto 6543)
4. `USE_GEOJSON_FALLBACK=false` cuando el ETL esté cargado

## Docker (opcional)

```bash
make docker-up
# PostGIS :5432, Redis :6379
```

## Despliegue cloud (post-M3)

| Servicio | App | Config |
|----------|-----|--------|
| Vercel | `apps/web` | `vercel.json` |
| Render | `apps/api` | `render.yaml` |
| Supabase | PostGIS + pgvector | `supabase/migrations/` |

## Estructura

```
apps/web/          # React + CesiumJS (usuario)
apps/api/          # FastAPI
packages/schemas/  # ScenarioPlan, MetricValue, ImpactReport
packages/geo/      # Grafo NetworkX
data/seed/         # GeoJSON Cartagena (M0)
```

## Hitos

| Hito | Estado |
|------|--------|
| **M0** | Gemelo 3D + schemas | **Completo** |
| M1 Cierre vial + MetricValue | Pendiente |
| M2 Calibration Lab 5 casos | Pendiente |

## CRS

Cartagena usa **EPSG:9377** (MAGNA-SIRGAS / Colombia). Seed M0 en WGS84 para Cesium; reproyección completa en ETL PostGIS.
