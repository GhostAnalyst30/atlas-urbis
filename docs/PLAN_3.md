# Atlas Urbis — Plan de Producto v3

> **MVP vigente:** Atlas Urbis (gemelo + what-if + Atlas AI) + SIRA (pulso de movilidad).  
> Ciudad como plugin: [ADR-007](adr/ADR-007-atlas-sira-mvp.md). Cartagena es el primer `config/cities/*.yaml`.

## Motor Conversacional de Simulación Urbana — Incremental y Validado por Datos

> **Documento maestro para implementación.**  
> Evoluciona [PLAN_2.md](PLAN_2.md) (arquitectura composable, LLM providers, panel admin) corrigiendo **orden de entrega**, **gates de activación** y **calibración como puerta de confianza**.  
> [PLAN.md](PLAN.md) conserva la visión original.

**Ciudad única activa:** Cartagena de Indias.  
**Meta inicial:** movilidad confiable sobre gemelo digital 3D. Todo lo demás se activa solo cuando tiene datos, validación y un problema real observado.

---

## 1. Visión y veredicto

Atlas Urbis permite explorar escenarios urbanos — cierres viales, construcción, eventos, políticas — mediante conversación natural, con simulación visual, métricas cuantificadas y **nivel de confianza explícito**.

**Veredicto sobre PLAN_2:** la arquitectura conceptual es sólida (`ScenarioPlan → Simulation → ImpactReport`, ontología composable, Provider Layer LLM, panel admin). No requiere rediseño desde cero. El error fue **llegar demasiado rápido** a agentes, dimensiones completas, RAG, predicción y expansión geográfica en paralelo.

**Corrección v3:** construir por **6 capas** con **gates** entre cada una. Primero utilidad demostrable; luego sofisticación.

**Horizonte final (6 capas):**

| Capa | Nombre | Qué entrega |
|------|--------|-------------|
| 1 | Gemelo Digital | Mapa 3D: calles, edificios, barrios, infraestructura |
| 2 | Motor de Simulación | Cierres, vías, edificios, eventos, políticas (determinista) |
| 3 | Agentes Urbanos | Barrios/zonas que propagan efectos secundarios |
| 4 | Sistema de Aprendizaje | Feedback, panel admin, escenarios nuevos, eventos reales |
| 5 | Predicción | Escenarios optimista / base / pesimista con intervalos |
| 6 | Atlas Conversacional | Preguntas libres → simulación + métricas + confianza + explicación |

```mermaid
graph TD
    subgraph capas [Capas de producto]
        L1[Capa1_GemeloDigital]
        L2[Capa2_MotorSimulacion]
        L3[Capa3_AgentesUrbanos]
        L4[Capa4_Aprendizaje]
        L5[Capa5_Prediccion]
        L6[Capa6_AtlasConversacional]
    end
    L1 --> L2
    L2 --> L3
    L3 --> L4
    L4 --> L5
    L5 --> L6
    Cal[CalibrationLab] --> L2
    Cal --> L3
    Cal --> L5
```

**Calibration Lab** atraviesa Capas 2–5: ningún escenario futuro se presenta como confiable hasta pasar replay de casos históricos.

---

## 2. Principios incrementales

1. **Una dimensión a la vez** — activar movilidad, economía, ambiente, etc. solo con dataset + backtest, no por diseño aspiracional.
2. **Determinismo antes que agentes** — Capa 2: `ScenarioPlan → módulos → ImpactReport`. Agentes solo cuando la propagación cruzada no se explica con grafo + reglas.
3. **Incertidumbre siempre visible** — toda métrica lleva valor, confianza (0–1), rango y provenance. Sin excepción en modo institucional.
4. **Temporalidad en el núcleo** — todo escenario define inicio, duración y frecuencia desde el día 1. Cerrar una vía 2 h ≠ cerrarla 2 años.
5. **Calibrar antes de predecir** — CaseLibrary + replay histórico antes de escenarios futuros o ML.
6. **Cartagena-first** — expansión geográfica bloqueada hasta checklist binario completo.
7. **Primero utilidad, luego sofisticación** — cada componente (RAG, admin, agentes, Azure Foundry) se construye cuando un problema real lo exige (Sección 8).

**Arquitectura preparada vs construida:** interfaces stub (`AgentOrchestrator`, `ForecastModule`) sí; implementación completa solo tras gate.

---

## 3. Arquitectura por capas

### Flujo Capa 2 (núcleo — sin agentes)

```
Usuario / UI
    → ScenarioPlan (+ TemporalScope)
    → ScenarioOrchestrator
    → SimulationModules (Mobility, Event, Construction…)
    → ImpactReport (MetricValue + geojson_layers)
    → UI + Chat narrator (grounded en reporte)
```

### Flujo Capa 3+ (con agentes, tras gate)

```
ScenarioPlan
    → SimulationModules (efectos primarios)
    → AgentOrchestrator (propagación entre zonas)
    → ImpactReport agregado
```

### Diagrama de componentes

```
┌─────────────────────────────────────────────────────────────────┐
│  apps/web (usuario)              apps/admin (Capa 4+, gated)     │
│  CesiumJS │ Deck.gl │ Plotly     Cola │ Entrevista IA↔Admin      │
└────────────────────────────┬────────────────────────────────────┘
                             │ REST + WebSocket
┌────────────────────────────▼────────────────────────────────────┐
│  apps/api — FastAPI                                              │
│  /simulate  /chat  /calibration  /territories  /admin/*          │
└──────┬─────────────────┬──────────────────┬─────────────────────┘
       │                 │                  │
       ▼                 ▼                  ▼
┌─────────────┐  ┌──────────────┐  ┌─────────────────────────────┐
│ LLMGateway  │  │ Scenario     │  │ SimulationEngine            │
│ (Capa 6)    │  │ Registry     │  │ Mobility │ Event │ Build    │
└─────────────┘  └──────────────┘  └──────────────┬──────────────┘
       │                 │                         │
       │                 │              ┌──────────▼──────────┐
       │                 │              │ AgentOrchestrator   │
       │                 │              │ (Capa 3, gated)     │
       │                 │              └──────────┬──────────┘
       │                 ▼                         ▼
       │         ┌───────────────┐    ┌─────────────────────────┐
       └────────→│ CalibrationLab│    │ PostgreSQL + PostGIS    │
                 │ CaseLibrary   │    │ pgvector (Capa 4+)     │
                 └───────────────┘    └─────────────────────────┘
```

---

## 4. Modelo de datos

### 4.1 `ScenarioPlan`

```yaml
ScenarioPlan:
  id: string
  template_id: string | null
  temporal: TemporalScope          # obligatorio desde M0
  modules: ModuleSpec[]
  active_dimensions: string[]        # subset calibrado
  calibration_status: uncalibrated | partial | calibrated
```

### 4.2 `TemporalScope` (núcleo — desde día 1)

```yaml
TemporalScope:
  start: "2026-07-15T18:00"        # opcional; default = now
  duration:
    value: 2
    unit: hours                      # hours | days | months | years
  frequency: once                    # once | daily | weekly | seasonal
  recurrence: null                   # cron o regla estacional si aplica
```

**Comportamiento por duración:**

| Duración | Capa 2 | Capa 3+ | Capa 5 |
|----------|--------|---------|--------|
| 2 horas | Pico instantáneo | Igual | — |
| 3 días | Acumulación diaria simple | EventModule + congestión acumulada | — |
| 2–12 meses | Rechazado si no calibrado | Agentes + demanda evolutiva | Forecast |
| 2+ años | Rechazado hasta Capa 5 | Migración demanda | Escenarios comparados |

Regla: el motor **rechaza** proyecciones largas si `calibration_status != calibrated` para ese tipo de escenario.

### 4.3 `MetricValue` (incertidumbre obligatoria)

Toda métrica en `ImpactReport` usa este schema — nunca un número suelto:

```yaml
MetricValue:
  value: 0.18                        # +18% congestión
  unit: ratio                        # ratio | minutes | count | db | index
  display: "+18%"
  confidence: 0.72                   # 0.0 – 1.0
  range: [0.12, 0.24]                # intervalo plausible
  provenance: estimated              # observed | estimated | learned | admin_verified
  assumptions:
    - "demanda base hora pico"
    - "sin cierres alternativos adicionales"
  dimension: mobility                # mobility | economy | tourism | …
```

**Provenance:**

| Valor | Significado |
|-------|-------------|
| `observed` | Dato medido o fuente oficial (DANE, tránsito) |
| `estimated` | Modelo determinista con supuestos declarados |
| `learned` | Ajustado por feedback usuario o CaseLibrary |
| `admin_verified` | Validado por curador en panel admin |

### 4.4 `TerritoryState` — dimensiones activables

No cargar las 8 dimensiones desde el inicio. Solo las listadas en `active_dimensions`:

```yaml
TerritoryState:
  territory_id: zone_bocagrande
  active_dimensions: [mobility, infrastructure, tourism]

  mobility:
    metrics:
      congestion_index:
        value: 0.62
        confidence: 0.81
        range: [0.55, 0.69]
        provenance: observed
    # avg_trip_time, modal_share… mismo patrón MetricValue

  infrastructure:
    metrics:
      road_capacity_utilization: { ... }

  tourism:
    metrics:
      visitor_flow: { ... }          # solo demanda estacional en núcleo

  # economy, environment, security, services, demography → ausentes hasta gate
```

### 4.5 Rollout de dimensiones

| Etapa | Dimensiones activas | Gate de activación | Regla UI |
|-------|---------------------|-------------------|----------|
| **Núcleo** (Capa 2) | movilidad, infraestructura, turismo (demanda estacional) | ≥5 casos históricos calibrados en movilidad | Solo estas en panel |
| **Etapa 2** | economía, uso del suelo | Dataset + backtest ±20% en 3 escenarios | Badge "en calibración" hasta gate |
| **Etapa 3** | ambiente (ruido, emisiones) | Modelo validado vs 2 eventos reales | Heatmaps solo si gate OK |
| **Etapa 4** | seguridad, servicios públicos | Fuente institucional + revisión experta | Modo institucional obligatorio |

**Regla UI:** métrica **invisible** si su dimensión no está en `active_dimensions`. Evita dashboards con 20 números superficiales.

**Definition of Done por dimensión nueva:** ETL + 3 casos backtest en Calibration Lab + documentación de limitaciones.

### 4.6 `ImpactReport`

```yaml
ImpactReport:
  scenario_instance_id: uuid
  calibration_status: partial
  temporal: TemporalScope
  metrics:
    congestion_delta: MetricValue
    avg_trip_time_delta: MetricValue
  geojson_layers: [...]
  affected_zones: [zone_id, ...]     # Capa 2: por grafo; Capa 3: por agentes
  narrative_context: object          # solo facts del reporte; LLM narra
  warnings:
    - "Simulación no calibrada para eventos > 3 días"
```

---

## 5. Capas 1–6 — objetivos, entregables y gates

### Capa 1 — Gemelo Digital (semanas 1–4)

**Objetivo:** representación 3D navegable de Cartagena.

**Entregables:**

- [ ] ETL OSM → PostGIS (`roads`, `buildings`, `zones`, `pois`) *(GeoJSON seed M0; ETL completo M1+)*
- [x] Visor CesiumJS con selección espacial (vía, polígono, punto)
- [x] CRS EPSG:9377 documentado

**Gate → Capa 2:** usuario selecciona vía y ve metadatos; grafo vial materializado.

**Fuera de alcance:** estado urbano completo, simulación, chat.

---

### Capa 2 — Motor de Simulación (semanas 4–16)

**Objetivo:** procesar escenarios de forma **determinista** — sin agentes.

**Escenarios soportados (incremental):**

| Orden | Escenario | Módulo |
|-------|-----------|--------|
| 1 | Cierre / reapertura vía | `MobilityModule` |
| 2 | Nueva vía | `MobilityModule` |
| 3 | Evento temporal (festival, concierto) | `EventModule` + Mobility |
| 4 | Edificio / centro comercial | `ConstructionModule` + Mobility |
| 5 | Cambio de política (restricción horaria) | `MobilityModule` + demand |

**Flujo:**

```
ScenarioPlan → SimulationModules → ImpactReport
```

**Propagación pre-agentes:** zonas afectadas por **corredores del grafo** (determinista), no agentes autónomos.

**Entregables:**

- [ ] JSON Schema: `ScenarioPlan`, `TemporalScope`, `MetricValue`, `ImpactReport`
- [ ] `MobilityModule`: close_road, build_road, demand_surge
- [ ] Capa Deck.gl: congestión con `MetricValue` en tooltip
- [ ] Calibration Lab v1: replay de 5 casos históricos

**Gate → Capa 3 (agentes):** las 3 condiciones simultáneas:

1. ≥10 casos en CaseLibrary con error medio movilidad < 25%
2. ≥2 escenarios donde impacto cruza ≥3 zonas (propagación no trivial)
3. Usuarios piloto piden explícitamente comparación "barrio X vs Y"

**Fuera de alcance Capa 2:** agentes, RAG, panel admin, predicción ML, dimensiones economía/ambiente/seguridad.

---

### Capa 3 — Agentes Urbanos (gated — semanas 20+)

**Objetivo:** barrios y zonas económicas/turísticas analizan impactos y propagan efectos secundarios.

**Entregables:**

- [ ] `AgentOrchestrator` con reglas deterministas (LLM fuera del núcleo)
- [ ] 5–8 zonas Cartagena con sensibilidad configurada
- [ ] `AgentReport` por zona con `MetricValue`

**Gate → Capa 4:** propagación mejora error en casos multi-zona vs Capa 2 pura; revisión experto local OK.

---

### Capa 4 — Sistema de Aprendizaje (gated)

**Objetivo:** mejorar respuestas vía feedback, panel admin, escenarios nuevos y eventos reales.

**Componentes (adopción gated — Sección 8):**

- `ScenarioRegistry` + drafts
- Panel admin (`apps/admin`) — entrevista IA ↔ admin
- RAG semántico (pgvector) — solo si ≥50 templates
- `PlaceAlias`, `CaseLibrary` ampliada

**Gate → Capa 5:** ≥20 casos calibrados + ≥5 drafts/semana resueltos vía admin o feedback.

---

### Capa 5 — Predicción (gated)

**Objetivo:** escenarios optimista / base / pesimista con intervalos de confianza.

**Prerequisitos:** Calibration Lab ≥20 casos + 6 meses series o históricos importados.

**Entregables:** `ForecastModule`, `compare_scenarios`, backtesting documentado.

---

### Capa 6 — Atlas Conversacional (madurez progresiva)

**Objetivo:** preguntas en lenguaje natural → simulación + métricas + mapas + explicación + confianza.

| Madurez | Capacidad | Cuándo |
|---------|-----------|--------|
| Chat α | Parseo `close_road`, explain, reset | Capa 2, semana 12 |
| Chat β | + build, event, construction | Capa 2, semana 16 |
| Chat γ | Composición libre + drafts | Capa 4 |
| Chat δ | RAG + casos históricos + comparación | Capa 4–5 |

La Capa 6 **crece sobre** Capas 2–5; no las reemplaza.

---

## 6. Calibration Lab

Puerta de confianza central. Pregunta que responde: *¿Cómo sabemos que Atlas Urbis está cerca de la realidad?*

### CaseLibrary seed Cartagena (15 casos mínimos)

| Categoría | Cantidad | Ejemplos |
|-----------|----------|----------|
| Cierres / obras viales | 5 | Obras Pedro de Heredia, desvíos temporales |
| Eventos masivos | 5 | Conciertos, fiestas patronales, ferias |
| Temporadas turísticas | 3 | Semana Santa, fin de año, vacaciones |
| Obras públicas before/after | 2 | Infraestructura portuaria, corredores |

Cada caso incluye: `ScenarioPlan` histórico, `TemporalScope`, `ImpactObservation` (datos reales post-evento), fuente.

### Workflow

```mermaid
sequenceDiagram
    participant CL as CalibrationLab
    participant Sim as SimulationEngine
    participant Obs as ImpactObservation
    CL->>Sim: Replay escenario histórico
    Sim->>CL: ImpactReport predicho
    Obs->>CL: Datos reales post-evento
    CL->>CL: error = compare(pred, obs)
    Note over CL: Gate error_medio menor umbral
    CL->>Sim: Autoriza tipo de escenario futuro
```

### Métricas de calibración

| Métrica | Umbral Capa 2→3 | Umbral expansión geo |
|---------|-----------------|----------------------|
| Error medio movilidad | < 25% | < 20% |
| Casos ejecutados | ≥ 10 | 15/15 seed |
| Casos por categoría | ≥ 2 | ≥ 3 |

### Comportamiento UI

- Escenario no calibrado: banner *"Simulación no calibrada para este tipo de evento"*
- Modo institucional: oculta métricas con `confidence < 0.6` o `provenance: estimated` sin rango
- Modo demo: muestra todo con badges de provenance

---

## 7. Sistema de incertidumbre

### Reglas de negocio

1. **Nunca** mostrar `+18%` sin `confidence` y `range`.
2. LLM **narra**; no **calcula**. Cifras solo de `ImpactReport`.
3. `provenance: estimated` → mostrar supuestos expandibles.
4. Agregación multi-zona: usar peor confianza del conjunto (min confidence).

### UI obligatoria (modo institucional)

| Elemento | Requisito |
|----------|-----------|
| Valor principal | Con unidad y signo |
| Barra confianza | 0–100% visual |
| Rango | "Entre +12% y +24%" |
| Badge provenance | observed / estimated / learned / admin_verified |
| Supuestos | Lista colapsable |
| Banner calibración | Si `calibration_status != calibrated` |

---

## 8. Primero utilidad, luego sofisticación

| Componente | Cuándo construir | Problema que debe existir |
|------------|------------------|---------------------------|
| Gemelo 3D + grafo | Capa 1 | Base espacial |
| MobilityModule | Capa 2, semana 4 | Demo cierre vía |
| MetricValue + TemporalScope | Capa 2, semana 4 | Evitar falsa precisión |
| Calibration Lab | Capa 2, semana 10 | Sin validación no hay confianza |
| Chat parseo básico | Capa 2, semana 12 | UI no basta para escenarios |
| EventModule + ConstructionModule | Capa 2, semana 16 | Demanda de escenarios compuestos |
| Panel admin | Capa 4 | ≥5 drafts/semana sin resolver |
| RAG semántico | Capa 4 | ≥50 templates; match exacto insuficiente |
| Agentes territoriales | Capa 3 | Propagación no explicable con grafo |
| Predicción ML | Capa 5 | Calibration Lab + series temporales |
| Azure AI Foundry | Prod institucional | Requisito compliance cliente |
| Expansión Medellín | Post-checklist | Cartagena validada (Anexo A) |

---

## 9. Stack tecnológico

Heredado de PLAN_2 §6 — sin cambios en contratos.

| Capa | Tecnología |
|------|------------|
| Frontend | React, TypeScript (`apps/web`, `apps/admin`) |
| Mapa 3D | CesiumJS |
| Capas analíticas | Deck.gl |
| Gráficos | Plotly |
| Backend | Python, FastAPI |
| BD | PostgreSQL + PostGIS + pgvector (Capa 4+) |
| Cache / jobs | Redis + ARQ o Celery |
| Grafo vial | NetworkX, OSMnx |
| LLM dev | **OpenRouter** + **NVIDIA NIM** (gratuitos) |
| LLM prod | **Azure AI Foundry** (config, no rewrite) |
| ML | XGBoost, Prophet (Capa 5+) |

### LLM Provider Layer (`packages/llm`)

```python
class LLMProvider(Protocol):
    provider_id: str
    async def chat_completion(messages, tools, model_role) -> LLMResponse: ...
    async def embed(texts: list[str]) -> list[vector]: ...
```

**Dev default:** OpenRouter (`llama-3.3-70b-instruct:free`, `gemma-2-9b-it:free`).  
**Fallback:** NVIDIA NIM.  
**Prod:** `AzureFoundryProvider` — agent threads opcionales para entrevista admin (Capa 4).

Ningún servicio importa SDK de proveedor directamente.

---

## 10. Roadmap Cartagena-only

### Primer vertical slice (12 semanas, sin agentes)

**Pregunta demo:** *"¿Qué pasa si cierro esta vía?"* (con duración explícita)

| Hito | Semana | Entregable |
|------|--------|------------|
| **M0** | 2 | Gemelo 3D + grafo vial + schemas (`TemporalScope`, `MetricValue`) |
| **M1** | 6 | Cierre vial + congestión + incertidumbre en UI |
| **M2** | 10 | **Calibration Lab: 5 casos históricos replay** |
| **M3** | 12 | Chat α + explicación grounded (OpenRouter) |
| **M4** | 16 | Evento costa + construcción simple (sin agentes) |
| **M5** | 20 | Panel admin — **solo si** cola drafts lo justifica |
| **M6** | 24+ | Agentes — **solo si** gate Capa 3 cumplido |

### Criterios de aceptación — primer slice (M3)

1. Tiempo respuesta < 8 s (p95) cierre 1 segmento.
2. 100% métricas con `MetricValue` completo (value, confidence, range, provenance).
3. `TemporalScope` presente en 100% de simulaciones.
4. Calibration Lab: 5/5 casos ejecutados con error documentado.
5. `docker compose up` + seed reproducible.

### Criterios — visión Capa 6 (~6 meses)

1. 15/15 casos seed calibrados; error movilidad < 20%.
2. ≥50 `ScenarioTemplate` activas.
3. 0 cifras fuera de `ImpactReport` en eval set 200 preguntas.
4. Modo institucional operativo para alcaldía piloto.

### Estructura de repositorio

```
atlas-urbis/
├── apps/
│   ├── web/
│   ├── admin/              # Capa 4+, gated
│   └── api/
├── packages/
│   ├── llm/
│   ├── simulation/
│   ├── calibration/        # Calibration Lab, CaseLibrary, replay
│   ├── scenario-registry/  # Capa 4+
│   ├── admin-knowledge/    # Capa 4+
│   ├── schemas/
│   └── geo/
├── data/
│   ├── pipelines/
│   ├── scenarios/
│   └── calibration/        # 15 casos seed YAML
└── infra/
    └── docker-compose.yml
```

---

## Anexo A — Expansión geográfica (condicional, no activa)

**No es roadmap activo.** Solo se evalúa cuando **todas** las condiciones:

- [ ] Calibration Lab: 15/15 casos seed ejecutados
- [ ] Error medio movilidad < 20% vs observaciones
- [ ] Pipeline ETL reproducible (`make seed-cartagena`)
- [ ] ≥3 usuarios piloto, 4 semanas consecutivas de uso
- [ ] Documentación de limitaciones publicada

**Entonces:** Ola 2 Medellín (ETL parametrizado + CaseLibrary reutilizable).

| Ola | Ciudad | Condición |
|-----|--------|-----------|
| 1 | Cartagena | En curso — única meta activa |
| 2 | Medellín | Checklist Anexo A completo |
| 3+ | Bogotá, Colombia, LATAM | Visión; sin fechas |

---

## Anexo B — Ontología de escenarios (referencia)

Catálogo extensible heredado de PLAN_2. Dominios → tipos → plantillas → instancias.

```
UrbanScenario
├── INFRASTRUCTURE
│   road.close | road.open | road.build | road.widen | transit.line | …
├── CONSTRUCTION
│   building.* | mall.build | hospital.build | port.expansion | …
├── EVENTS
│   event.concert | event.festival | event.sports | event.{custom}
├── DEMAND & POLICY
│   tourism.shift | restriction.vehicle | toll.introduce | …
├── ENVIRONMENT
│   noise.source | emissions.source | flood.scenario | …
└── TEMPORAL
    forecast.run | scenario.compare | timeline.play
```

**Primitivas técnicas:** `close_road`, `build_road`, `add_building`, `add_mall`, `create_event`, `transit_scenario`, `demand_shift`, `run_forecast`, `compare_scenarios`.

Meta: cientos de plantillas; miles de instancias usuario. **Pero** cada tipo de escenario requiere calibración en CaseLibrary antes de badge "confiable".

---

## Anexo C — Panel administrador (Capa 4)

Detalle completo en PLAN_2 §5.7. Resumen:

- Cola de `ScenarioDraft` con prioridad
- Entrevista IA ↔ admin (formulario estructurado)
- Promoción draft → `ScenarioTemplate` tras re-simulación OK
- Roles: `super_admin`, `knowledge_curator`, `domain_expert`, `viewer`

**No construir antes de M5** salvo que ≥5 drafts/semana queden sin resolver.

---

## 11. Relación entre documentos

| Documento | Rol |
|-----------|-----|
| [PLAN.md](PLAN.md) | Visión original y fases conceptuales |
| [PLAN_2.md](PLAN_2.md) | Arquitectura composable, LLM, admin — **historial** |
| **PLAN_3.md** | **Implementación:** capas, gates, calibración, Cartagena-first |

---

## 12. Próximos pasos inmediatos

1. `docker-compose.yml`: PostGIS + Redis.
2. Schemas JSON: `ScenarioPlan`, `TemporalScope`, `MetricValue`, `ImpactReport`.
3. Seed `data/calibration/`: 5 casos piloto (mobilidad) para M2.
4. ETL OSM Cartagena → PostGIS.
5. Scaffold `packages/simulation/mobility` + `packages/calibration`.
6. Scaffold `packages/llm` con adapter OpenRouter.
7. ADR-004: dimensiones activables. ADR-005: gate agentes.

---

*Atlas Urbis PLAN v3 — incremental, validado por datos, Cartagena-first. Junio 2025.*
