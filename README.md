# Atlas Urbis + SIRA

Plataforma de inteligencia urbana y gemelo digital. **SIRA** es el módulo de adquisición y analítica de movilidad.

Plan: [docs/PLAN_3.md](docs/PLAN_3.md) · Roadmap: [docs/ROADMAP.md](docs/ROADMAP.md) · Arquitectura MVP: [docs/adr/ADR-007-atlas-sira-mvp.md](docs/adr/ADR-007-atlas-sira-mvp.md)

Ciudad activa por defecto: **Cartagena**. Otras ciudades se añaden como plugin (`config/cities/{slug}.yaml` + `data/cities/{slug}/`) sin tocar el motor.

## Requisitos

- Python 3.11+
- Node.js 20+
- *(Opcional)* PostgreSQL 16 + PostGIS — o Supabase cloud
- *(Opcional)* `pip install -e ".[sira-cv]"` para procesar video con YOLO
- *(Opcional)* Docker

## Desarrollo local

### 1. Clonar y configurar

```powershell
cd atlas-urbis
copy .env.example .env
```

Por defecto `USE_GEOJSON_FALLBACK=true` — distrito piloto de Cartagena en MapLibre 3D con seed. `CITY_SLUG=cartagena`.

### 2. Backend

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -e ".[dev]"
python data/pipelines/seed_geojson.py
make dev-api
```

Verifica: http://localhost:8000/health · http://localhost:8000/api/city · http://localhost:8000/api/sira/pulse

### 3. Frontend

```powershell
cd apps/web
npm install
npm run dev
```

Abre: http://localhost:5173

Vista 3D (MapLibre, extrusión) por defecto. 2D = planta. Órbita = Cesium opcional.

## Añadir otra ciudad

1. Copia [config/cities/_template.yaml](config/cities/_template.yaml) a `config/cities/{slug}.yaml`
2. Añade GeoJSON en `data/cities/{slug}/`
3. `CITY_SLUG={slug}`

Barranquilla y Bogotá están como `coming_soon`.

## Visión por video (opcional)

```powershell
pip install -e ".[sira-cv]"
```

CSV de ejemplo: `data/cities/cartagena/sira/sample.csv`

## Con PostGIS (gemelo OSM de Cartagena)

1. `make docker-up` (PostGIS en :5432) **o** PostgreSQL+PostGIS / Supabase
2. Aplica migraciones `supabase/migrations/001_init.sql` y `002_osm_cartagena.sql`
3. `.env`: `DATABASE_URL=postgresql://postgres:postgres@localhost:5432/atlas_urbis` y `USE_GEOJSON_FALLBACK=false`
4. `pip install -e ".[etl]"` y `make seed-cartagena`
5. Reinicia la API — tiles vectoriales (`/api/tiles/{z}/{x}/{y}.pbf`) y GraphML en `data/cache/`

El ETL debe usar la URL directa de Postgres (puerto 5432), no el pooler de transacción de Supabase (6543).

## Estructura

```
apps/web/              # React + MapLibre 3D (default) + Cesium órbita
apps/api/              # FastAPI: geo, SIRA, simulate, chat, city
packages/city/         # CityConfig + registry
packages/sira/         # TrafficObservation, pulso sintético/CSV, extra CV
packages/schemas/      # ScenarioPlan, MetricValue, ImpactReport
packages/geo/          # Grafo NetworkX / GraphML / PostGIS
packages/simulation/   # What-if sobre el pulso
config/cities/         # Plugins de ciudad
data/cities/cartagena/ # Seed del distrito piloto
```

## CRS

Cartagena usa **EPSG:9377** (MAGNA-SIRGAS / Colombia). El visor y las tiles van en WGS84 (EPSG:4326); el ETL escribe también `geom_9377` para análisis.
