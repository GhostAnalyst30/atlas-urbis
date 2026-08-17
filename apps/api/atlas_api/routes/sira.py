"""SIRA — pulso, series, CSV y video opcional."""

from __future__ import annotations

from atlas_city.registry import active_city
from atlas_sira.cv import cv_available, process_video
from atlas_sira.pulse import build_pulse, series
from atlas_sira.sources.csv_source import parse_csv
from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile

router = APIRouter(prefix="/api/sira", tags=["sira"])

_last_csv_obs: list = []


@router.get("/capabilities")
def capabilities():
    return {
        "synthetic": True,
        "csv": True,
        "video": cv_available(),
        "live_cameras": False,
        "drones": False,
    }


@router.get("/pulse")
def pulse(t: str | None = Query(default=None)):
    extra = _last_csv_obs or None
    return build_pulse(t, extra).model_dump(mode="json")


@router.get("/series")
def get_series(
    hours: int = Query(default=12, ge=1, le=72),
    road_id: str | None = None,
):
    return series(hours=hours, road_id=road_id)


@router.post("/csv")
async def ingest_csv(file: UploadFile = File(...)):  # noqa: B008
    raw = (await file.read()).decode("utf-8", errors="replace")
    city = active_city()
    rows = parse_csv(raw, city.slug)
    if not rows:
        raise HTTPException(status_code=422, detail="CSV vacío o sin columnas reconocidas")
    global _last_csv_obs
    _last_csv_obs = rows
    return {"ingested": len(rows), "pulse": build_pulse(observations=rows).model_dump(mode="json")}


@router.post("/video")
async def ingest_video(
    file: UploadFile = File(...),  # noqa: B008
    camera_id: str | None = Form(default=None),
    road_id: str | None = Form(default=None),
):
    if not cv_available():
        raise HTTPException(
            status_code=501,
            detail="Instala el extra sira-cv: pip install -e \".[sira-cv]\"",
        )
    import tempfile
    from pathlib import Path

    suffix = Path(file.filename or "clip.mp4").suffix or ".mp4"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    try:
        observation, frames = process_video(
            tmp_path,
            city_slug=active_city().slug,
            camera_id=camera_id,
            road_id=road_id,
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    global _last_csv_obs
    _last_csv_obs = [observation]
    pulse = build_pulse(observations=_last_csv_obs)
    return {
        "observation": observation.model_dump(mode="json"),
        "frames": frames[:8],
        "pulse": pulse.model_dump(mode="json"),
        "warning": "Clip procesado localmente; no es una cámara en vivo.",
    }
