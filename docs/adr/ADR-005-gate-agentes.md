# ADR-005: Gate agentes (Capa 3)

## Contexto
PLAN_3 prohíbe agentes hasta validación del motor determinista.

## Decisión
`AgentOrchestrator` permanece como stub hasta cumplir simultáneamente:
1. ≥10 casos CaseLibrary, error movilidad < 25%
2. ≥2 escenarios multi-zona (≥3 zonas)
3. Demanda explícita de usuarios piloto

## Consecuencias
Capa 2 usa propagación por grafo vial (NetworkX). Sin LLM en núcleo de simulación.
