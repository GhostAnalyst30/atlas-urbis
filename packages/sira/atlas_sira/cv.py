"""Visión por computador SIRA — extra opcional (OpenCV + YOLO)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from atlas_schemas.models import Provenance

from atlas_sira.models import TrafficObservation

COCO_VEHICLES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}


def cv_available() -> bool:
    try:
        import cv2  # noqa: F401
        from ultralytics import YOLO  # noqa: F401

        return True
    except ImportError:
        return False


def process_video(
    path: str | Path,
    *,
    city_slug: str,
    camera_id: str | None = None,
    road_id: str | None = None,
    max_frames: int = 90,
) -> tuple[TrafficObservation, list[dict]]:
    """Detecta vehículos y devuelve observación + frames de overlay.

    Requiere `pip install -e ".[sira-cv]"`.
    """
    if not cv_available():
        raise RuntimeError("Extra sira-cv no instalado (opencv-python-headless + ultralytics)")

    import cv2
    from ultralytics import YOLO

    model = YOLO("yolov8n.pt")
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise ValueError("No se pudo abrir el video")

    counts = {"car": 0, "motorcycle": 0, "bus": 0, "truck": 0}
    frames_meta: list[dict] = []
    displacements: list[float] = []
    prev_centers: dict[int, tuple[float, float]] = {}
    idx = 0
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0

    while idx < max_frames:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % 3 != 0:
            idx += 1
            continue
        result = model.track(frame, persist=True, verbose=False, classes=list(COCO_VEHICLES))[0]
        boxes = []
        snapshot = {"car": 0, "motorcycle": 0, "bus": 0, "truck": 0}
        if result.boxes is not None:
            ids = result.boxes.id
            for i, box in enumerate(result.boxes):
                cls_id = int(box.cls[0])
                label = COCO_VEHICLES.get(cls_id)
                if not label:
                    continue
                snapshot[label] += 1
                xyxy = box.xyxy[0].tolist()
                cx = (xyxy[0] + xyxy[2]) / 2
                cy = (xyxy[1] + xyxy[3]) / 2
                track_id = int(ids[i]) if ids is not None else i
                if track_id in prev_centers:
                    px, py = prev_centers[track_id]
                    displacements.append(((cx - px) ** 2 + (cy - py) ** 2) ** 0.5)
                prev_centers[track_id] = (cx, cy)
                boxes.append(
                    {
                        "x1": xyxy[0],
                        "y1": xyxy[1],
                        "x2": xyxy[2],
                        "y2": xyxy[3],
                        "label": label,
                        "track_id": track_id,
                    }
                )
        for k, v in snapshot.items():
            counts[k] = max(counts[k], v)
        frames_meta.append({"frame": idx, "boxes": boxes})
        idx += 1

    cap.release()
    total = sum(counts.values())
    mean_disp = sum(displacements) / len(displacements) if displacements else 0.0
    # Heurística: px/frame → km/h aproximados a 720p de intersección.
    speed = min(70.0, max(8.0, mean_disp * fps * 0.12))
    cong = min(0.95, total / 28)
    density = "high" if cong >= 0.62 else "medium" if cong >= 0.4 else "low"
    observation = TrafficObservation(
        city_slug=city_slug,
        camera_id=camera_id,
        road_id=road_id,
        t=datetime.now(UTC),
        counts=counts,
        vehicles_per_minute=float(total * 4),
        mean_speed_kmh=round(speed, 1),
        density=density,  # type: ignore[arg-type]
        congestion=round(cong, 3),
        provenance=Provenance.OBSERVED,
    )
    return observation, frames_meta
