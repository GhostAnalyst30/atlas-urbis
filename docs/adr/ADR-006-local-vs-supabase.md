# ADR-006: Local sin Docker vs Supabase prod

## Contexto
Desarrollo en Windows sin Docker; producción en Vercel + Render + Supabase.

## Decisión
- **M0 local:** GeoJSON seed (`USE_GEOJSON_FALLBACK=true`) — cero dependencia PostGIS
- **Dev avanzado:** PostGIS local o Supabase free tier
- **Prod:** Supabase PostGIS + pgvector; API en Render; web en Vercel
- Docker Compose opcional en `infra/` — no requerido

## Consecuencias
ETL OSM completo escribe a PostGIS; fallback GeoJSON para demo y CI rápido.
