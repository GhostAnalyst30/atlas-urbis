# ADR-007: Atlas Urbis + SIRA (MVP)

## Contexto

El producto se presenta como plataforma de inteligencia urbana (Atlas Urbis) alimentada por un módulo de adquisición y analítica de movilidad (SIRA). Cartagena es el primer plugin de ciudad, no una constante del motor.

## Decisión

- Una sola app. SIRA no es un segundo producto.
- Toda fuente (sintético, CSV, YOLO, cámara futura) termina en `TrafficObservation`.
- Ciudades como YAML en `config/cities/{slug}.yaml` + seed en `data/cities/{slug}/`.
- Visor default: MapLibre 3D (extrusión). Cesium es modo órbita opcional, sin Ion de pago.
- What-if sobre el pulso SIRA en `t` (reglas/grafo, no SUMO).
- Atlas AI solo habla con pulso e `ImpactReport`. Sin API key: reglas. Con OpenRouter: el mismo payload.
- Visión por video es extra `sira-cv`, no dependencia del path feliz.

## Consecuencias

Añadir Barranquilla o Bogotá = yaml + seed. No tocar simulación ni SIRA. Colombia es un catálogo de ciudades, no un gemelo nacional.
