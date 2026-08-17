"""FastAPI — Atlas Urbis + SIRA."""

from atlas_geo.graph import graph_stats
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from atlas_api.config import settings
from atlas_api.geo_repository import data_source_info
from atlas_api.routes.chat import router as chat_router
from atlas_api.routes.city import router as city_router
from atlas_api.routes.geo import router as geo_router
from atlas_api.routes.simulate import router as simulate_router
from atlas_api.routes.sira import router as sira_router

app = FastAPI(
    title="Atlas Urbis API",
    description="Gemelo digital urbano + SIRA (movilidad)",
    version="0.2.0",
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
app.include_router(city_router)
app.include_router(sira_router)
app.include_router(chat_router)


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
