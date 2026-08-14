"""Los tests de CI siempre usan el seed GeoJSON, nunca PostGIS."""

import os

os.environ["USE_GEOJSON_FALLBACK"] = "true"
