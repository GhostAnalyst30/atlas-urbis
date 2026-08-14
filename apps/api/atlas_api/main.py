"""FastAPI — Atlas Urbis API."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from atlas_api.config import settings
from atlas_api.geo_repository import data_source_info
from atlas_api.routes.geo import router as geo_router
from atlas_api.routes.simulate import router as simulate_router
from atlas_geo.graph import graph_stats

app = FastAPI(
    title="Atlas Urbis API",
    description="Motor de simulación urbana — Cartagena-first",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(geo_router)
app.include_router(simulate_router)


@app.get("/health")
def health():
    meta = data_source_info()
    graph = graph_stats()
    return {
        "status": "ok",
        "service": "atlas-urbis-api",
        "city": meta["city"],
        "data_mode": meta["mode"],
        "crs": meta["crs"],
        "graph": graph,
        "postgis": "skipped" if settings.use_geojson_fallback else "configured",
        "redis": "optional_m0",
    }
