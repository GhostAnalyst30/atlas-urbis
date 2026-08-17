"""Reloj de ciudad — el pulso SIRA se evalúa en un instante t."""

from __future__ import annotations

from datetime import UTC, datetime


def parse_clock(raw: str | datetime | None) -> datetime:
    if raw is None:
        return datetime.now(UTC)
    if isinstance(raw, datetime):
        return raw if raw.tzinfo else raw.replace(tzinfo=UTC)
    text = raw.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
