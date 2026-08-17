"""Ciudad activa y catálogo de plugins."""

from atlas_city.registry import active_city, city_public_dict, list_cities, load_city
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/api", tags=["city"])


@router.get("/city")
def get_city():
    return city_public_dict(active_city())


@router.get("/cities")
def get_cities():
    return {"cities": [city_public_dict(c) for c in list_cities()], "active": active_city().slug}


@router.get("/cities/{slug}")
def get_city_by_slug(slug: str):
    try:
        return city_public_dict(load_city(slug))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
