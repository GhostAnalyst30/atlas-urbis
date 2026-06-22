# ADR-004: Dimensiones activables

## Contexto
PLAN_3 §4.5 — no cargar 8 dimensiones desde el inicio.

## Decisión
- `active_dimensions` en `ScenarioPlan` y `TerritoryState`
- Config por ciudad: `config/cartagena_dimensions.yaml`
- UI oculta métricas de dimensiones inactivas

## Núcleo Cartagena
`mobility`, `infrastructure`, `tourism` (demanda estacional)

## Consecuencias
Economía, ambiente, seguridad requieren gate + backtest antes de activarse.
