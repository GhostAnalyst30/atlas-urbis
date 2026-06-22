# CRS Cartagena — EPSG:9377

Atlas Urbis usa **MAGNA-SIRGAS / Colombia Bogotá zone** (EPSG:9377) como CRS de referencia institucional.

## M0 (actual)
- Seed GeoJSON en **WGS84 (EPSG:4326)** para compatibilidad directa con CesiumJS
- Metadatos API reportan `EPSG:9377` como CRS objetivo del proyecto

## ETL PostGIS (M1+)
1. Descarga OSM en WGS84
2. Reproyección a EPSG:9377 con GeoPandas (`to_crs("EPSG:9377")`)
3. Almacenamiento dual: geom 4326 para web, geom_9377 para análisis

## Validación
```bash
# Tras ETL completo
psql $DATABASE_URL -c "SELECT ST_SRID(geom) FROM roads LIMIT 1;"
```
