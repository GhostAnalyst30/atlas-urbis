#!/usr/bin/env python3
"""
ETL OSM Cartagena → PostGIS (requiere osmnx + geopandas + PostGIS).
Ejecutar cuando tengas PostgreSQL local o Supabase configurado.
"""

from __future__ import annotations

import os
import sys

print("ETL OSM Cartagena — requiere dependencias etl: pip install -e '.[etl]'")
print("CRS destino: EPSG:9377 (MAGNA-SIRGAS / Colombia)")
print("")
print("Pasos:")
print("  1. Configura DATABASE_URL en .env")
print("  2. USE_GEOJSON_FALLBACK=false")
print("  3. pip install -e '.[etl]'")
print("  4. make seed-cartagena")
print("")
print("M0: usa 'make seed' para GeoJSON seed sin PostGIS.")

try:
    import osmnx as ox
except ImportError:
    sys.exit(0)

# Placeholder para implementación completa en M1+
PLACE_NAME = "Cartagena, Bolívar, Colombia"
DATABASE_URL = os.getenv("DATABASE_URL", "")

if not DATABASE_URL:
    print("ERROR: DATABASE_URL no configurado")
    sys.exit(1)

print(f"Descargando OSM para {PLACE_NAME}...")
# ox.settings.use_cache = True
# G = ox.graph_from_place(PLACE_NAME, network_type="drive")
print("ETL completo pendiente — usa seed GeoJSON para M0")
