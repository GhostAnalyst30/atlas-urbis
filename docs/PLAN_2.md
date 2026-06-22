# Atlas Urbis — Plan de Producto y Arquitectura v2

> **⚠️ Documento de historial.** Para implementación usar **[PLAN_3.md](PLAN_3.md)** — plan incremental con capas, gates, Calibration Lab y Cartagena-first. PLAN_2 conserva detalle de arquitectura composable, LLM providers y panel admin referenciado desde v3.

## Motor Conversacional de Simulación Urbana y Futuros Digitales

> **Estado del repositorio:** solo documentación. Este plan define la arquitectura de un **motor universal de escenarios urbanos**: miles de situaciones posibles, extensible por diseño, con aprendizaje continuo cuando algo no está en el registro.

---

## 1. Visión

Atlas Urbis es una plataforma de simulación urbana impulsada por IA que permite explorar **cualquier situación imaginable sobre la ciudad** mediante conversación natural.

No es un simulador común. Es un **organismo digital urbano** al que se le puede preguntar, proponer o proyectar casi cualquier cambio — infraestructura, construcción, eventos masivos, políticas, clima, turismo — y obtener consecuencias visualizadas, cuantificadas y explicadas.

**Diferenciador:** no responde solo con texto; modifica el gemelo digital, ejecuta modelos de impacto y **aprende de cada situación nueva** — con ayuda del **panel de administrador**, donde la IA consulta al experto cuando algo no está en registro.

**Ejemplos reales de preguntas (ilimitadas en principio):**

| Dominio | Ejemplo |
|---------|---------|
| Vías | ¿Qué pasa si cierro la Pedro de Heredia? ¿Y si abro un nuevo corredor hacia Mamonal? |
| Construcción | ¿Qué ocurre si construyo un edificio de 20 pisos aquí? ¿Un centro comercial en La Boquilla? |
| Eventos | ¿Si hago un concierto en La Boquilla / evento en la costa, qué pasa con la movilidad? |
| Transporte | ¿Qué pasa si pongo un Transcaribe express solo fines de semana? |
| Economía | ¿Qué barrios ganan empleo si abro una zona franca aquí? |
| Turismo | ¿Cómo cambia Bocagrande si el turismo sube 40% en diciembre? |
| Ambiente | ¿Qué pasa con ruido y tráfico si amplían el puerto? |
| Política | ¿Impacto de restringir motos en el Centro Histórico los sábados? |

**Ciudad piloto:** Cartagena de Indias (Colombia).  
**Horizonte de expansión:** ver [Sección 13 — Expansión geográfica](#13-expansión-geográfica-atlas-urbis-nacional).

---

## 2. Problemas detectados en el plan original

| # | Inconsistencia | Impacto | Corrección en v2 |
|---|----------------|---------|------------------|
| 1 | La arquitectura muestra **Chat IA como punto de entrada**, pero la IA conversacional está en **Fase 6** | El MVP promete explicación por IA sin definir cuándo existe el chat | Chat mínimo desde el MVP; IA evoluciona por capas |
| 2 | **Fase 1** ya entrega mapa 3D; **Fase 9** repite visualización avanzada sin delimitar roles | Solapamiento CesiumJS / Deck.gl / Plotly | Separar *mapa base* vs *capas analíticas* vs *paneles* |
| 3 | **CityState** (Fase 2) y **estado de agentes** (Fase 4) usan dimensiones distintas | Modelo de datos fragmentado | Un único esquema `TerritoryState` compartido |
| 4 | Solo **7 agentes nombrados** vs decenas de barrios en Cartagena | Cobertura incompleta, difícil calibrar | Jerarquía territorial configurable (barrio → zona → ciudad) |
| 5 | **Fase 10** usa "Fase 1–5" internamente | Colisión de nomenclatura | Renombrar a *Olas de expansión* (Ola 1–5) |
| 6 | MVP exige agentes + tráfico + mapa + IA + visualización pero **no define orden ni criterios de aceptación** | Riesgo de scope creep | MVP = *primer vertical slice*; arquitectura desde día 1 para miles de escenarios (Sección 9) |
| 11 | Plan original **no contempla aprendizaje** ni situaciones fuera del registro | El sistema no mejora con el uso | Registro de escenarios + bucle de aprendizaje (Sección 5.4) |
| 12 | Eventos, construcción y POI tratados como comandos sueltos | No escala a "miles de situaciones" | Ontología + módulos composables (Sección 5) |
| 7 | **Fase 5 (temporal)** no está en el MVP pero los agentes implican evolución | Expectativa ambigua | MVP = impacto estático + 1 paso temporal opcional |
| 8 | Stack lista OpenAI, Gemma y Llama sin criterio | Costo, latencia y gobernanza indefinidos | Provider Layer: OpenRouter/NVIDIA en dev, Azure Foundry en prod (Sección 6.1) |
| 9 | Sin **validación**, **calibración** ni fuentes concretas | Resultados no confiables para decisiones reales | Sección 10 dedicada a datos y calidad |
| 10 | Backend, API, tiempo real y jobs de simulación ausentes | Arquitectura incompleta | Sección 4 |
| 13 | Sin consola operativa para curar conocimiento desconocido | Drafts sin revisión experta | Panel admin + entrevista IA↔admin (Sección 5.7, F13) |

---

## 3. Principios de diseño

1. **Una sola fuente de verdad territorial:** geometría (PostGIS) + estado (`TerritoryState`) + grafo vial + registro de escenarios.
2. **Simulación desacoplada del chat:** el LLM traduce intención → `ScenarioPlan` validado; motores especializados ejecutan de forma determinista y auditable.
3. **Extensible por composición:** una situación nueva = combinar módulos existentes o registrar un módulo nuevo; no reescribir el core.
4. **Aprender es requisito, no feature tardía:** toda interacción no resuelta alimenta el registro; feedback del usuario y **curación del administrador** calibran reglas y embeddings.
5. **Calibrar antes de predecir:** modelos ML solo cuando hay datos; hasta entonces, reglas + casos históricos + estimación con intervalo de confianza.
6. **Explicabilidad obligatoria:** todo escenario produce `ImpactReport` con nivel de certeza explícito (`known` / `estimated` / `learned` / `admin_verified`).
7. **Entrega vertical:** el primer demo es acotado (cierre de vía), pero la arquitectura ya soporta construcción, eventos, panel admin y composición.
8. **Proveedores LLM intercambiables:** desarrollo con modelos gratuitos (OpenRouter, NVIDIA); producción enterprise vía Azure AI Foundry sin reescribir servicios.

---

## 4. Arquitectura de referencia

```
┌──────────────────────────────────────────────────────────────────────────┐
│  Cliente usuario (React + TS)          Panel Admin (React + TS)          │
│  CesiumJS │ Deck.gl │ Plotly           Cola drafts │ Q&A IA │ templates  │
└───────────────────────────────┬──────────────────────┬───────────────────┘
                                │ REST + WebSocket     │ /admin/*
┌───────────────────────────────▼──────────────────────▼───────────────────┐
│                      API Gateway (FastAPI)                                │
│  /chat  /simulate  /scenarios  /territories  /layers  /feedback           │
│  /admin/knowledge-queue  /admin/clarifications  /admin/templates          │
└───────┬─────────────────┬──────────────────┬─────────────────────────────┘
        │                 │                  │
        ▼                 ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────────────────────────────┐
│ Chat Service │  │ Intent       │  │ Scenario Orchestrator                │
│ (orquestador)│→ │ Translator   │→ │ (planifica, compone, ejecuta)        │
│              │  │ (LLM + schema)│  └──────────────┬───────────────────────┘
└──────────────┘  └──────┬───────┘                 │
        │                 │                        ▼
        │                 │              ┌───────────────────────────────────┐
        │                 ▼              │ Simulation Modules (plugins)      │
        │         ┌──────────────┐     │ mobility │ build │ event │ land  │
        └────────→│ Scenario     │     │ economy  │ env   │ security │ …   │
                  │ Registry +   │     └───────────────────────────────────┘
                  │ Knowledge    │                    │
                  │ Base (RAG)   │                    ▼
                  └──────┬───────┘     ┌─────────────────────────────┐
                         │             │ Agent Orchestrator + Predict│
                         │             └──────────────┬──────────────┘
                         ▼                            ▼
              ┌─────────────────────┐   ┌─────────────────────────────┐
              │ Admin Knowledge     │   │ PostgreSQL + PostGIS        │
              │ Service             │   │ pgvector (casos / embeddings)│
              │ (cola + Q&A IA↔admin)│  │ Redis (cache / cola jobs)   │
              └──────────┬──────────┘   └─────────────────────────────┘
                         ↑
              Learning Loop (usuario + admin → registro)
                         │
              ┌──────────▼──────────┐
              │ LLM Provider Layer  │  ← OpenRouter / NVIDIA (dev)
              │ (adapters)          │  ← Azure AI Foundry (prod futuro)
              └─────────────────────┘
```

**Flujo conversacional canónico (escenario compuesto):**

```
Usuario: "Voy a hacer un festival de 3 días en La Boquilla, ¿qué pasa con la movilidad
          hacia Bocagrande y el ruido en los barrios cercanos?"

    → Intent Translator
    → ScenarioMatcher (busca en Scenario Registry + casos similares en Knowledge Base)
    → ScenarioPlan {
          id: "event_festival_v1",
          modules: [
            { type: "create_event", venue: "la_boquilla", attendance: 15000, duration_days: 3 },
            { type: "demand_surge", mode: "private_vehicle", factor: 1.8 },
            { type: "road_capacity", zones: ["via_al_mar", "karl_parramos"], factor: 0.7 }
          ],
          confidence: "estimated"   // si no hay precedente exacto
      }
    → Cada módulo ejecuta → efectos parciales
    → AgentOrchestrator.propagate(cascade)
    → ImpactReport { metrics, geojson_layers, confidence, similar_cases[] }
    → LLM narra (solo cifras del reporte)
    → Si usuario corrige ("no, serán 30.000 personas") → feedback → Learning Loop
    → Cliente actualiza mapa, flujos, heatmaps de congestión y ruido
```

**Flujo cuando NO está en el registro:**

```
Usuario: "¿Qué pasa si instalo un teleférico turístico del Castillo a Bocagrande?"

    → ScenarioMatcher: sin match exacto (confidence < umbral)
    → ScenarioComposer (LLM + reglas): descompone en primitivas conocidas
         [ add_transit_link, tourism_demand_shift, visual_obstruction? ]
    → Ejecuta con confidence: "estimated" + supuestos explícitos en UI
    → Persiste como ScenarioDraft en Knowledge Base
    → Admin Knowledge Service: encola clarificación para el panel admin
    → IA formula preguntas al admin → admin responde → ScenarioTemplate promovido
    → Próxima pregunta similar: match directo, respuesta más precisa al usuario
```

---

## 5. Modelo de datos unificado

### 5.1 Jerarquía territorial

| Nivel | Ejemplo Cartagena | Agente | Uso |
|-------|-------------------|--------|-----|
| `city` | Cartagena | 1 agente coordinador | Agregados metropolitanos |
| `zone` | Turística, Industrial, Histórica | Agentes MVP de cada barrio | Balance cobertura / calidad |
| `neighborhood` | Bocagrande, Mamonal… | Expansión post-MVP | Granularidad fina |


### 5.2 `TerritoryState` (compartido por CityState y agentes)

```yaml
TerritoryState:
  demography:    { population, density, growth_rate }
  economy:       { employment_rate, avg_income, commercial_activity_index }
  mobility:      { avg_trip_time, modal_share, congestion_index }
  environment:   { noise_level, emissions_index, green_coverage }
  security:      { crime_index, incident_rate }
  services:      { hospital_access, school_access, transit_access }
  tourism:       { visitor_flow, hotel_occupancy }   # relevante en Cartagena
  infrastructure: { road_capacity_utilization }       # enlace con grafo vial
```

### 5.3 Ontología de escenarios (catálogo extensible)

El sistema no depende de una lista fija de comandos. Organiza el mundo urbano en **dominios → tipos → plantillas → instancias**.

```
UrbanScenario
├── INFRASTRUCTURE
│   ├── road.close | road.open | road.build | road.widen | road.direction
│   ├── bridge.build | tunnel.build | transit.line | transit.stop
│   └── parking.add | parking.remove | bike_lane.add
├── CONSTRUCTION
│   ├── building.residential | building.commercial | building.mixed
│   ├── mall.build | hospital.build | school.build | university.build
│   ├── industrial.park | port.expansion | airport.expansion
│   └── demolition | renovation | height_change
├── EVENTS
│   ├── event.concert | event.festival | event.sports | event.religious
│   ├── event.political | event.market | event.protest
│   └── event.{custom}   ← genérico: parámetros attendance, duration, modal_split
├── DEMAND & POLICY
│   ├── tourism.shift | population.shift | employment.shift
│   ├── restriction.vehicle | restriction.hours | toll.introduce
│   └── fare.change | subsidy.program
├── ENVIRONMENT
│   ├── flood.scenario | heatwave | sea_level.rise
│   ├── noise.source | emissions.source | green_space.add
│   └── tree_cover.change
└── TEMPORAL
    ├── forecast.run | scenario.compare | timeline.play
```

**Meta objetivo:** cientos de plantillas curadas al inicio; **miles de instancias** generadas por usuarios (ubicación + parámetros + composición).

Cada plantilla define:

- Parámetros requeridos (`location`, `capacity`, `duration`, `attendance`…)
- Módulos de simulación que invoca
- Dimensiones de impacto (`mobility`, `economy`, `environment`…)
- Fuentes de calibración y casos históricos similares

### 5.4 Registro de escenarios y aprendizaje continuo

**Scenario Registry** (PostgreSQL + pgvector):

| Entidad | Contenido |
|---------|-----------|
| `ScenarioTemplate` | Plantilla oficial versionada (ej. `event.festival`) |
| `ScenarioInstance` | Cada simulación ejecutada por un usuario |
| `ScenarioDraft` | Escenario inferido no validado (cola de revisión) |
| `CaseLibrary` | Eventos reales históricos (ej. conciertos pasados, cierres reales) |
| `FeedbackRecord` | Correcciones del usuario ("eran 30k, no 15k") |
| `PlaceAlias` | Nombres locales → geometría ("toroncal del mar" → polígono La Boquilla) |
| `AdminClarification` | Pregunta de la IA al admin + respuesta + estado (pending / resolved) |
| `KnowledgeQueueItem` | Draft escalado al panel admin con prioridad y contexto de la simulación |
| `ImpactObservation` | Datos post-evento para calibrar (si disponibles) |

**Bucle de aprendizaje (4 niveles):**

```
Nivel 1 — Memoria inmediata (sesión)
  Corrección del usuario → re-ejecuta simulación con parámetros actualizados

Nivel 2 — Registro estructurado (días)
  ScenarioDraft validado → ScenarioTemplate
  Feedback usuario + respuestas admin → ajuste de defaults (asistencia, modal split, reglas)
  AdminClarification resuelta → plantilla o PlaceAlias oficial

Nivel 2b — Curación humana (panel admin, paralelo a Nivel 2)
  Draft con confidence baja → cola en panel admin
  IA entrevista al admin con preguntas concretas (no texto libre caótico)
  Admin responde → sistema re-ejecuta simulación → promueve template si calidad OK

Nivel 3 — Recuperación semántica (semanas)
  Embeddings de preguntas + planes → RAG en ScenarioMatcher
  "Festival en la playa" ≈ event.festival + zone=norte_costero

Nivel 4 — Calibración de modelos (meses)
  CaseLibrary + ImpactObservation → refinamiento de reglas y ML
  Backtesting: predicción vs realidad en eventos pasados
```

**Comportamiento cuando no conoce algo:**

1. **Nunca inventar cifras.** Responder con estimación explícita + rango + supuestos.
2. **Mostrar casos similares:** "No tenemos teleférico, pero sí simulamos `transit.cable_car` en Medellín Ola 2, o `transit.line` local."
3. **Pedir lo mínimo:** asistencia, fechas, horario pico — solo parámetros que cambian el resultado.
4. **Resolver nombres coloquiales:** "la costa", "toroncal del mar", "el malecón" → geocodificación + aliases aprendidos (`PlaceAlias` en registro). Si el usuario confirma el pin en mapa, el alias queda guardado.
5. **Guardar y mejorar:** la interacción queda en `ScenarioDraft`; la próxima vez el match es más rápido y preciso.
6. **Opcional (Ola 2+):** revisión por experto urbano adicional vía rol `domain_expert` en el panel.

### 5.7 Panel de administrador (Knowledge Admin)

Aplicación separada (`apps/admin`) para operadores del servicio — urbanistas, equipo técnico o curadores de conocimiento. **No es el chat del usuario final.**

**Propósito:** cuando la IA no conoce una situación o tiene baja confianza, **entrevista al administrador**, incorpora sus respuestas al registro y mejora las respuestas futuras a todos los usuarios.

**Roles:**

| Rol | Permisos |
|-----|----------|
| `super_admin` | Usuarios, proveedores LLM, configuración global |
| `knowledge_curator` | Cola de drafts, clarificaciones, promover templates |
| `domain_expert` | Responder preguntas de su dominio (movilidad, eventos, POT…) |
| `viewer` | Solo lectura de métricas y cola |

**Flujo admin (human-in-the-loop):**

```
1. Usuario pregunta algo desconocido
2. Sistema responde al usuario con estimación + "Estamos calibrando este escenario"
3. ScenarioDraft → KnowledgeQueueItem (prioridad por frecuencia / impacto)
4. Admin Knowledge Service genera AdminClarification:
     IA → Admin: "Un usuario preguntó por teleférico Castillo→Bocagrande.
                  ¿Capacidad típica (pax/h)? ¿Estaciones intermedias?
                  ¿Restricción de altura en corredor aéreo?"
5. Admin responde en formulario estructurado (campos, no solo chat)
6. Sistema valida respuestas → actualiza ScenarioPlan / reglas / PlaceAlias
7. Re-simula escenario original → promueve a ScenarioTemplate si pasa QA
8. Próximo usuario con pregunta similar: respuesta con confidence: known / learned
```

**Pantallas del panel:**

| Vista | Función |
|-------|---------|
| **Cola de conocimiento** | Drafts pendientes, prioridad, pregunta original del usuario, mapa contextual |
| **Entrevista IA ↔ Admin** | Preguntas generadas por la IA; admin responde campo por campo |
| **Templates** | CRUD de `ScenarioTemplate`, versiones, defaults por ciudad |
| **Aliases geográficos** | Aprobar "toroncal del mar" → polígono; fusionar duplicados |
| **Case Library** | Importar eventos reales (cierres, conciertos) para calibración |
| **Proveedores LLM** | Ver provider activo, modelos por función, cuotas (solo super_admin) |
| **Métricas de aprendizaje** | Drafts resueltos, tiempo cola→template, accuracy post-admin |

**Notificaciones:** email o webhook cuando hay items urgentes en cola (ej. mismo draft preguntado 5+ veces).

**Entregables (F6b + F13):**

- [ ] `apps/admin` con auth (JWT + roles)
- [ ] `AdminKnowledgeService`: generación de preguntas estructuradas al admin
- [ ] API `/admin/knowledge-queue`, `/admin/clarifications/{id}/respond`
- [ ] Promoción automática draft → template tras respuesta admin + re-simulación OK
- [ ] Audit log: quién aprobó qué template y cuándo

**Criterio de done:** draft de escenario desconocido aparece en cola; admin responde 3 preguntas; siguiente usuario recibe simulación con `confidence: learned` y métricas actualizadas.

---

### 5.5 Módulos de simulación (plugins composables)

Cada módulo implementa la interfaz:

```python
class SimulationModule(Protocol):
    module_type: str
    def validate(params: dict) -> ValidationResult: ...
    def apply(city_state, geometry, params) -> ModuleEffect: ...
    def affected_dimensions() -> list[str]: ...  # mobility, economy, etc.
```

| Módulo | Escenarios que cubre | Fase |
|--------|----------------------|------|
| `MobilityModule` | cierres, nuevas vías, congestión, eventos con flujo vehicular | F3 |
| `ConstructionModule` | edificios, centros comerciales, cambio de uso, altura | F2+ |
| `EventModule` | conciertos, festivales, ferias; demanda temporal + capacidad vial | F4 |
| `LandUseModule` | zonificación, densificación, áreas verdes | F2 |
| `TransitModule` | rutas, frecuencias, teleférico, resticciones | F3+ |
| `EconomyModule` | empleo, actividad comercial, turismo | F2+ |
| `EnvironmentModule` | ruido, emisiones, isla de calor | F5+ |
| `TemporalModule` | evolución multi-periodo | F5 |
| `ForecastModule` | proyección basada en datos | F7 |

**Composición:** un escenario complejo = `ScenarioPlan.modules[]` ejecutados en orden con propagación entre agentes.

Ejemplo — **centro comercial en La Boquilla:**

```yaml
ScenarioPlan:
  modules:
    - type: construction.mall
      params: { floors: 2, parking_spots: 400, gfa_m2: 12000 }
    - type: demand.surroundings
      params: { trips_per_day: 3500, peak_hour_factor: 1.6 }
    - type: mobility.access
      params: { primary_roads: [via_al_mar], egress: karl_parramos }
  expected_impacts: [mobility, economy, environment.noise, tourism]
```

Ejemplo — **evento en la costa (La Boquilla / sector marítimo):**

```yaml
ScenarioPlan:
  modules:
    - type: event.festival
      params:
        location: la_boquilla_playa
        attendance: 20000
        duration_days: 2
        peak_hours: [18:00, 23:00]
        modal_split: { car: 0.55, moto: 0.25, transit: 0.15, walk: 0.05 }
    - type: mobility.temporary_closure
      params: { segments: [cierre_parcial_malecon], hours: peak_hours }
    - type: environment.noise
      params: { db_source: 95, radius_m: 800 }
  expected_impacts: [mobility, tourism, security, environment.noise]
```

### 5.6 Primitivas de simulación (taxonomía técnica)

Las primitivas son los "átomos" que el compositor combina. La tabla anterior es la vista de producto; esto es la vista de ingeniería:

| Primitiva | Dominio | Descripción |
|-----------|---------|-------------|
| `close_road` / `open_road` | Infra | Cierre o reapertura de arista(s) |
| `build_road` | Infra | Nueva arista + nodos en grafo |
| `change_direction` | Infra | Sentido vial |
| `add_building` | Construcción | Volumen 3D + uso + demanda inducida |
| `add_poi` | Construcción | Hospital, universidad, etc. |
| `add_mall` | Construcción | Comercial + estacionamiento + viajes inducidos |
| `modify_land_use` | Construcción | Cambio de uso del suelo |
| `create_event` | Eventos | Demanda temporal, horarios pico, cierres |
| `transit_scenario` | Transporte | Nueva ruta / frecuencia |
| `demand_shift` | Demanda | ±% turismo, empleo, población |
| `run_forecast` | Temporal | Proyección N años |
| `compare_scenarios` | Temporal | Optimista / base / pesimista |

---

## 6. Stack tecnológico (con roles claros)

| Capa | Tecnología | Rol |
|------|------------|-----|
| Frontend usuario | React, TypeScript | SPA mapa + chat + paneles de impacto |
| Frontend admin | React, TypeScript | Panel Knowledge Admin (`apps/admin`) |
| Mapa 3D | **CesiumJS** | Terreno, edificios 3D, navegación, selección espacial |
| Capas analíticas | **Deck.gl** | Heatmaps, flujos, congestión sobre el mapa Cesium |
| Gráficos | **Plotly** | Series temporales, comparación de escenarios |
| Backend | Python, **FastAPI** | API, validación, orquestación |
| BD espacial | **PostgreSQL + PostGIS** | Geometrías, estados, historial de simulaciones |
| Conocimiento | **pgvector** + embeddings | Scenario Registry, RAG, casos similares |
| Cache / jobs | **Redis** + worker (Celery o ARQ) | Simulaciones > 2 s en background |
| GIS offline | QGIS, GeoPandas | ETL, limpieza, reproyección MAGNA-SIRGAS / EPSG:9377 |
| Grafo vial | **NetworkX** (+ export OSMnx) | Routing, capacidad, cierres |
| Tráfico (evaluar) | OSRM self-hosted o SUMO | Asignación de flujos más realista en Fase 3+ |
| Agentes urbanos | Motor propio ligero (+ Mesa opcional) | Orquestador por zona territorial |
| **LLM — capa de abstracción** | **`packages/llm`** (Provider Layer) | Intercambiar proveedores sin tocar negocio |
| ML predictivo | XGBoost, LightGBM, Prophet | Fase 7+, con backtesting |
| Infra | Docker Compose (dev), K8s (producción futura) | |

### 6.1 Capa de proveedores LLM (Provider Layer)

Arquitectura **provider-agnostic**: el resto del sistema habla con una interfaz interna; el proveedor se elige por configuración.

```python
# packages/llm/contracts.py — contrato único
class LLMProvider(Protocol):
    provider_id: str
    async def chat_completion(messages, tools, model_role) -> LLMResponse: ...
    async def embed(texts: list[str]) -> list[vector]: ...

class LLMGateway:
    """Resuelve model_role → (provider, model_id) según config."""
    roles: intent_parser | scenario_composer | narrator | admin_interviewer | embeddings
```

**Fase de pruebas (default): proveedores gratuitos**

| Proveedor | Uso en dev | Modelos ejemplo (gratuitos / bajo costo) |
|-----------|------------|---------------------------------------------|
| **[OpenRouter](https://openrouter.ai)** | Default dev/staging | `meta-llama/llama-3.3-70b-instruct:free`, `google/gemma-2-9b-it:free`, `qwen/qwen-2.5-7b-instruct:free` |
| **[NVIDIA NIM / API](https://build.nvidia.com)** | Fallback dev | `meta/llama-3.1-8b-instruct`, `google/gemma-2-9b-it`, embeddings NIM |

Variables de entorno (ejemplo):

```env
LLM_DEFAULT_PROVIDER=openrouter          # openrouter | nvidia | azure_foundry | openai
LLM_INTENT_PROVIDER=openrouter
LLM_INTENT_MODEL=meta-llama/llama-3.3-70b-instruct:free
LLM_NARRATOR_PROVIDER=nvidia
LLM_NARRATOR_MODEL=meta/llama-3.1-8b-instruct
LLM_EMBEDDING_PROVIDER=openrouter
OPENROUTER_API_KEY=...
NVIDIA_API_KEY=...
```

**Producción futura: Azure AI Foundry (y otros enterprise)**

| Proveedor | Cuándo | Capacidades |
|-----------|--------|-------------|
| **Azure AI Foundry** | Producción institucional (alcaldía, enterprise) | Modelos Azure OpenAI, Mistral, Llama deployados; **Agentes** Foundry; contenido filtrado; VNet |
| **OpenAI directo** | Opcional | GPT-4 class para composición compleja |
| **Local (Ollama/vLLM)** | On-prem / air-gapped | Misma interfaz vía adapter |

Adapter Azure (sin acoplar el core):

```python
class AzureFoundryProvider(LLMProvider):
    """Azure AI Foundry: chat completions + agent threads opcionales."""
    # Usa AZURE_FOUNDRY_ENDPOINT, AZURE_FOUNDRY_API_KEY
    # Opcional: agent_id para AdminKnowledgeService (entrevista admin)
```

**Reglas de arquitectura:**

1. **Ningún servicio importa SDK de proveedor directamente** — solo `LLMGateway`.
2. **Un `model_role` por función** — cambiar modelo no requiere redeploy del chat.
3. **Fallback en cadena:** OpenRouter → NVIDIA → (prod) Azure Foundry.
4. **Admin panel** expone provider activo y health; super_admin puede cambiar roles en runtime (con audit log).
5. **Agentes Azure Foundry** reservados para flujos multi-paso (entrevista admin, composición compleja); el motor de simulación sigue siendo determinista en Python.

### 6.2 Política de modelos por función (fase de pruebas)

| Función | `model_role` | Proveedor dev | Modelo dev sugerido |
|---------|--------------|---------------|---------------------|
| Parseo de intención | `intent_parser` | OpenRouter | Llama 3.3 70B free (tool calling) |
| Composición escenarios nuevos | `scenario_composer` | OpenRouter | Qwen 2.5 7B o Llama 3.3 70B |
| Entrevista admin (preguntas) | `admin_interviewer` | NVIDIA / OpenRouter | Gemma 2 9B |
| Explicación al usuario | `narrator` | NVIDIA | Llama 3.1 8B |
| Embeddings / RAG | `embeddings` | OpenRouter / NVIDIA NIM | modelo embedding compatible |
| Escenarios multi-variable (post-MVP) | `reasoning` | Azure Foundry (prod) | GPT-4o / agente dedicado |

> En pruebas **no se paga API premium** salvo decisión explícita; la arquitectura ya contempla el salto a Azure Foundry cambiando config, no código de negocio.

---

## 7. Roadmap por fases (reordenado y con dependencias)

```mermaid
graph TD
    F1[F1 Gemelo digital] --> F2[F2 Estado urbano]
    F1 --> F3[F3 Movilidad]
    F2 --> F4[F4 Agentes]
    F3 --> F4
    F4 --> F5[F5 Temporal]
    F1 --> F6[F6 Chat + Registry]
    F3 --> F6
    F4 --> F6
    F6 --> F6b[F6b Aprendizaje]
    F5 --> F7[F7 Predicción]
    F7 --> F8[F8 Escenarios]
    F1 --> F9[F9 Viz avanzada]
    F3 --> F9
    F8 --> F10[F10 Expansión nacional]
    F2 --> F11[F11 Construcción]
    F4 --> F12[F12 Eventos]
    F11 --> F6
    F12 --> F6
    F6b --> F13[F13 Panel Admin]
    F13 --> F6b
```

---

### F1 — Gemelo digital (semanas 1–6)

**Objetivo:** mapa 3D navegable de Cartagena con capas estructuradas.

**Datos:**

| Capa | Fuente primaria | Fuente secundaria |
|------|-----------------|-------------------|
| Vías | OpenStreetMap | Secretaría de Tránsito (si disponible) |
| Edificios | OSM + Microsoft Building Footprints | — |
| Límites administrativos | DANE (shapefiles barrio/comuna) | GeoCartagena |
| POI | OSM | Datos Abiertos Colombia |

**Entregables:**

- [ ] Pipeline ETL reproducible (`/data/pipelines/`)
- [ ] BD PostGIS con capas: `roads`, `buildings`, `zones`, `pois`
- [ ] Visor Cesium con toggles de capa
- [ ] Documentación de CRS y resolución

**Criterio de done:** usuario navega Cartagena, selecciona una vía y ve metadatos (nombre, tipo, carriles).

---

### F2 — Estado urbano (semanas 5–8, overlap con F1)

**Objetivo:** `TerritoryState` inicial por zona.

**Fuentes cuantitativas:**

- DANE: CNPV, GEIH (empleo, ingreso)
- SDM / observatorio local: criminalidad (si disponible)
- MinCIT / ANM: turismo, portuario
- SIMUR: movilidad (validar disponibilidad Cartagena)

**Entregables:**

- [ ] Schema `TerritoryState` versionado
- [ ] Valores baseline + `confidence_score` por métrica
- [ ] API `GET /territories/{id}/state`

**Criterio de done:** panel lateral muestra radar/spider chart por zona con fuente citada.

---

### F3 — Modelo de movilidad (semanas 7–11)

**Objetivo:** grafo vial con simulación de cambios de red y demanda (no solo cierres).

**Construcción:**

- Nodos: intersecciones OSM
- Aristas: segmentos con `length`, `speed_limit`, `lanes`, `capacity`
- Métricas: tiempo libre de flujo, congestión relativa, rutas alternativas

**Simulaciones:**

- Cierre / reapertura de segmento
- **Nueva vía** (`build_road`): insertar aristas, recalcular accesibilidad
- Cambio de sentido y capacidad temporal (eventos)
- Demanda inducida por construcción o eventos (`EventModule` integrado)
- Estimación de aumento de tiempo de viaje por zona

**Entregables:**

- [ ] Grafo materializado en PostGIS o Parquet
- [ ] `MobilityModule.apply(...)` con primitivas `close_road`, `build_road`, `demand_surge`
- [ ] Capa Deck.gl: segmentos coloreados por congestión + flujos animados

**Criterio de done:** cierre de avenida y **evento con 10k asistentes** alteran tiempos de viaje de forma coherente en corredores conocidos.

---

### F4 — Sistema multiagente (semanas 10–14)

**Objetivo:** zonas como agentes que reaccionan a eventos de movilidad e infraestructura.

**Zonas MVP (7):**

| Zona | Barrios agregados (ejemplo) | Sensibilidad principal |
|------|----------------------------|------------------------|
| Centro Histórico | Centro, San Diego, Getsemaní | Comercio, turismo |
| Bocagrande | Bocagrande, Laguito | Turismo, tráfico |
| Manga | Manga, Crespo | Residencial, movilidad |
| Industrial | Mamonal, Zona Franca | Logística |
| Sur | Olaya Herrera, El Pozón | Empleo, servicios |
| Norte | La Boquilla, Marbella | Turismo residencial |
| Periferia | Turbaco connector zones | Commuting |

**Comportamiento agente:**

```
observe(event) → assess_impact(TerritoryState, event) → update(local_metrics) → emit(AgentReport)
```

**Entregables:**

- [ ] `AgentOrchestrator` con reglas deterministas (no LLM en el núcleo)
- [ ] Propagación cruzada (ej. cierre vial → turismo Bocagrande + logística Mamonal)
- [ ] Historial de eventos por zona

**Criterio de done:** evento `close_road` genera ≥3 `AgentReport` consistentes con la taxonomía de sensibilidad.

---

### F5 — Motor temporal (semanas 14–18)

**Objetivo:** evolución en discrete time steps.

**Escalas:** día → semana → mes → año (configurable).

**Ciclo:**

1. Aplicar exógenos (políticas, demanda)
2. Agentes observan y actualizan
3. Agregar métricas ciudad
4. Persistir snapshot

**Nota MVP+:** el MVP puede limitarse a **un paso** ("impacto inmediato"); F5 habilita proyección multi-periodo.

---

### F6 — IA conversacional + Registro de escenarios (transversal, desde semana 4)

**Objetivo:** control en lenguaje natural sobre **cualquier escenario**, con grounding estricto y memoria creciente.

> El chat no es una fase tardía: arranca pronto, pero crece en cobertura de escenarios con cada módulo nuevo.

**Capacidades por olas de madurez:**

| Ola chat | Escenarios | Semanas |
|----------|------------|---------|
| Chat α | `close_road`, `explain_impact`, `reset` | 8–10 |
| Chat β | + `build_road`, `add_building`, `create_event` | 12–16 |
| Chat γ | + composición libre, drafts, feedback | 16–20 |
| Chat δ | + RAG full, casos históricos, comparación | 20+ |

**Entregables:**

- [ ] JSON Schema de `ScenarioPlan` y `ImpactReport`
- [ ] `ScenarioRegistry` + `ScenarioMatcher` (exact + semantic)
- [ ] `ScenarioComposer` para escenarios no registrados
- [ ] Endpoint `/feedback` para correcciones del usuario
- [ ] Prompt system: anti-alucinación + declaración de `confidence`
- [ ] Endpoint `/chat` con streaming

---

### F6b — Bucle de aprendizaje (paralelo desde Chat β)

**Objetivo:** el sistema mejora cuando no tiene algo en registro — vía feedback del usuario **y curación en el panel admin**.

**Entregables:**

- [ ] Pipeline: `ScenarioDraft` → cola admin → `ScenarioTemplate`
- [ ] Embeddings de preguntas + planes en pgvector
- [ ] `CaseLibrary` inicial: 20–50 eventos/cierres reales de Cartagena
- [ ] Integración con `AdminKnowledgeService` (preguntas IA → admin)
- [ ] Job nocturno: agregar feedback + respuestas admin en defaults de plantillas

**Criterio de done:** misma pregunta formulada de 3 formas distintas resuelve al mismo `ScenarioPlan` (± tolerancia); draft resuelto por admin mejora respuesta al siguiente usuario.

---

### F13 — Panel de administrador (semanas 14–18, paralelo a F6b)

**Objetivo:** consola operativa donde la IA **pregunta al admin** sobre situaciones desconocidas; las respuestas enriquecen el registro y mejoran respuestas futuras.

**Entregables:** ver [Sección 5.7](#57-panel-de-administrador-knowledge-admin).

- [ ] `apps/admin` desplegado con roles y auth
- [ ] Cola de conocimiento con priorización
- [ ] Flujo entrevista IA ↔ admin end-to-end
- [ ] Vista de proveedores LLM (health, roles activos)

**Criterio de done:** admin resuelve un draft en cola; usuario posterior recibe `confidence: learned`.

---

### F11 — Construcción y uso del suelo (semanas 12–18)

**Objetivo:** simular edificios, centros comerciales, cambios de densidad.

**Entregables:**

- [ ] `ConstructionModule`: volumen 3D en Cesium, demanda inducida
- [ ] Plantillas: `building.residential`, `mall.build`, `hospital.build`
- [ ] Validación normativa básica (altura máxima, uso compatible) si hay datos POT
- [ ] Impacto en movilidad, economía local, ruido

**Criterio de done:** "Construye un centro comercial aquí" genera edificio 3D + delta de viajes + impacto en zonas adyacentes.

---

### F12 — Eventos y demanda temporal (semanas 14–20)

**Objetivo:** conciertos, festivales, ferias, eventos en costa — movilidad, seguridad, ruido.

**Entregables:**

- [ ] `EventModule` con parámetros: asistencia, duración, modal split, horario pico
- [ ] Integración con `MobilityModule` (cierres temporales, congestión)
- [ ] Plantillas: `event.festival`, `event.concert`, `event.sports`
- [ ] Seed: casos Cartagena (fiestas patronales, temporadas altas turismo)

**Criterio de done:** "Evento de 3 días en La Boquilla" muestra mapa de congestión, tiempos a Bocagrande y estimación de ruido, con supuestos editables.

---

### F7 — Predicción basada en datos (semanas 18–24)

**Prerequisito:** ≥12 meses de series almacenadas o datos históricos importados.

**Modelos:** XGBoost / LightGBM (tabulares), Prophet (series), NN temporales (solo si hay volumen).

**Entregables:**

- [ ] Pipeline de backtesting
- [ ] `forecast` en primitiva `run_forecast` del `ScenarioPlan`
- [ ] Intervalos de confianza mostrados en UI

---

### F8 — Generación de escenarios (semanas 22–28)

**Escenarios:**

| Escenario | Drivers |
|-----------|---------|
| Optimista | +inversión, +turismo, infraestructura |
| Base | tendencias actuales calibradas |
| Pesimista | congestión, déficit infra, clima |

**Entregables:**

- [ ] `compare_scenarios` side-by-side
- [ ] Export PDF / enlace compartible

---

### F9 — Visualización avanzada (continua desde F3)

**Corrección:** no es una fase final monolítica; es **madurez progresiva** de capas.

| Capa | Desde | Tecnología |
|------|-------|------------|
| Mapa base 3D | F1 | CesiumJS |
| Congestión / flujos | F3 | Deck.gl |
| Métricas territoriales | F2 | Panel React + Plotly |
| Ruido, emisiones, riesgo | F7+ | Deck.gl heatmaps |
| Animación temporal | F5 | Cesium timeline + interpolación |

---

### F10 — Expansión geográfica

Renombrado para evitar colisión con "Fase 1–10" del roadmap técnico.

| Ola | Ciudad | Condición de entrada |
|-----|--------|----------------------|
| Ola 1 | Cartagena | Primer vertical slice + ≥50 templates |
| Ola 2 | Medellín | Pipeline ETL parametrizado |
| Ola 3 | Bogotá | Infra escala (workers, sharding espacial) |
| Ola 4 | Colombia (ciudades tier-2) | Modelo federado |
| Ola 5 | Latinoamérica | i18n, CRS multi-país |

---

## 9. Estrategia de entrega: primer vertical slice vs visión completa

### Visión del producto (horizonte completo)

Atlas Urbis debe responder **miles de situaciones urbanas** — construcción, eventos, políticas, clima, turismo — componiendo módulos y **aprendiendo** de lo que aún no conoce.

### Primer vertical slice (demo inicial, ~12 semanas)

> **No confundir el primer demo con el límite del producto.** Es la primera prueba del motor, no el catálogo final.

**Pregunta demo:**

> "¿Qué pasa si cierro esta vía?"

**Por qué empezar aquí:** valida grafo vial, agentes, chat, visualización y el pipeline `ScenarioPlan → ImpactReport` con el escenario más simple.

### Segunda ola demo (~16–20 semanas)

Preguntas demo ampliadas:

- "¿Qué pasa si **construyo una vía** nueva hacia Mamonal?"
- "¿Qué ocurre si **construyo un centro comercial** en La Boquilla?"
- "¿Si hago un **evento en la costa** 3 días, qué pasa con la movilidad hacia Bocagrande?"

### Alcance del primer slice (in)

- Mapa 3D Cartagena (F1)
- `ScenarioRegistry` vacío + esquema listo para crecer (F6)
- Selección espacial en mapa (vía, polígono, punto)
- `MobilityModule`: cierre de vía (F3)
- 7 agentes-zona (F4)
- Chat α + explicación grounded (F6)
- Capas: vía cerrada, congestión, panel métricas (F9)

### Fuera del primer slice (pero arquitectura preparada)

- Construcción 3D completa (F11) — olas 2
- Eventos compuestos (F12) — olas 2
- Predicción ML (F7), escenarios optimista/pesimista (F8)
- Simulación multi-año (F5 completa)
- RAG maduro y calibración post-evento (F6b niveles 3–4)

### Criterios de aceptación — primer slice

1. Tiempo respuesta < 8 s (p95) para cierre de 1 segmento.
2. 100% respuestas citan métricas del `ImpactReport`.
3. ≥3 zonas muestran delta coherente ante cierre de vía principal.
4. `ScenarioInstance` persistida (base del aprendizaje futuro).
5. Demo reproducible con `docker compose up` + seed.

### Criterios de aceptación — visión (6 meses)

1. ≥50 `ScenarioTemplate` activas en Cartagena.
2. Composición libre funciona para ≥80% de preguntas en eval set de 200.
3. Escenarios desconocidos: 0 cifras inventadas; siempre `confidence` + supuestos.
4. Feedback del usuario mejora re-ejecución inmediata (Nivel 1) y match futuro (Nivel 2–3).
5. Evento costero + construcción + cierre vial demostrables en una sesión.
6. Panel admin operativo: ≥70% de drafts frecuentes resueltos vía entrevista IA↔admin en < 48 h.

### Hitos

| Hito | Semana | Demo |
|------|--------|------|
| M0 | 2 | Mapa Cesium + ScenarioRegistry schema |
| M1 | 6 | Cierre vial + congestión |
| M2 | 10 | Agentes + chat α end-to-end |
| M3 | 14 | `build_road` + edificio simple 3D |
| M4 | 18 | Evento costa + feedback loop |
| M5 | 22 | Panel admin + entrevista IA↔admin operativa |
| M6 | 24 | 50 plantillas + RAG semántico |

---

## 10. Datos, calidad y validación

### 10.1 Gobernanza de datos

- Catálogo de datasets con licencia, fecha, granularidad y `confidence_score`.
- Reproyección unificada: **EPSG:9377** (MAGNA-SIRGAS / Origen-Nacional) para Colombia.
- Versionado de snapshots (`city_snapshot_vYYYYMMDD`).

### 10.2 Validación

| Tipo | Método |
|------|--------|
| Movilidad | Comparar orden de magnitud con Google Maps / Waze en rutas muestreadas |
| Demografía | Totales ciudad vs CNPV DANE (±5%) |
| Agentes | Revisión con experto local (urbanismo / movilidad) |
| IA | Eval set de 50 preguntas; 0 comandos inválidos |

| IA / escenarios | Eval set 200 preguntas; 0 cifras fuera de `ImpactReport`; drafts trazables |
| Aprendizaje | Post-feedback: Δ error < 15% en re-ejecución del mismo escenario |
| Eventos | Backtest vs conciertos/ferias reales cuando hay datos de tráfico |

### 10.3 Limitaciones (comunicar al usuario)

- Datos OSM incompletos en barrios informales.
- Simulación de demanda sintética hasta integrar encuestas OD reales.
- Escenarios nunca vistos se estiman con supuestos explícitos hasta calibrarse.
- No sustituye estudios de tránsito, EIA o consultoría profesional.

---

## 11. Estructura de repositorio propuesta

```
atlas-urbis/
├── apps/
│   ├── web/                 # React + Cesium + Deck.gl (usuario)
│   ├── admin/               # Panel Knowledge Admin
│   └── api/                 # FastAPI
├── packages/
│   ├── llm/                 # LLMGateway + adapters (OpenRouter, NVIDIA, Azure Foundry)
│   ├── simulation/          # SimulationModules (mobility, build, event…)
│   ├── scenario-registry/   # Templates, Matcher, Composer, Learning
│   ├── admin-knowledge/     # Cola, AdminClarification, entrevista IA↔admin
│   ├── schemas/             # ScenarioPlan, TerritoryState, ImpactReport
│   └── geo/                 # Utilidades PostGIS / GeoPandas
├── data/
│   ├── raw/                 # .gitignore
│   ├── processed/
│   ├── pipelines/           # ETL reproducible
│   └── scenarios/           # YAML seed de ScenarioTemplates Cartagena
├── docs/
│   ├── PLAN.md
│   ├── PLAN_2.md
│   └── ADR/                 # Architecture Decision Records
├── infra/
│   └── docker-compose.yml
└── scripts/
    └── seed_cartagena.py
```

---

## 12. Riesgos y mitigaciones

| Riesgo | Probabilidad | Mitigación |
|--------|--------------|------------|
| Datos Cartagena incompletos | Alta | Priorizar corredores principales; UI indica incertidumbre |
| Explosión combinatoria de escenarios | Alta | Ontología + primitivas composables; no un handler por pregunta |
| Alucinación IA en cifras | Media | Grounding obligatorio; LLM compone y narra, no calcula |
| Escenarios nuevos imprecisos | Alta | `confidence: estimated` + panel admin + CaseLibrary |
| Cambio de proveedor LLM rompe parseo | Media | Eval por rol; contrato `LLMProvider` + tests de regresión |
| Cola admin sin atender | Media | Prioridad por frecuencia; notificaciones; SLA visible en panel |
| Performance Cesium + Deck.gl | Media | LOD por zoom; simulaciones pesadas en worker |
| Licencia datos con restricción | Media | Catálogo legal antes de ETL |

---

## 13. Expansión geográfica (Atlas Urbis nacional)

| Ola | Ciudad | Condición de entrada |
|-----|--------|----------------------|
| Ola 1 | Cartagena | Primer vertical slice validado |
| Ola 2 | Medellín | Pipeline ETL parametrizado + CaseLibrary reutilizable |
| Ola 3 | Bogotá | Infra escala (workers, sharding espacial) |
| Ola 4 | Colombia (ciudades tier-2) | Modelo federado de ScenarioTemplates |
| Ola 5 | Latinoamérica | i18n, CRS multi-país, CaseLibrary federada |

---

## 14. Métricas de producto

- Simulaciones ejecutadas / semana
- **Drafts resueltos por admin / semana** y tiempo medio cola → template
- % preguntas resueltas con match semántico vs composición nueva
- % feedback que mejora re-ejecución (Nivel 1)
- Tiempo medio de respuesta por complejidad de escenario
- Retención usuarios piloto (alcaldía, universidades, productores de eventos)

---

## 15. Resumen de cambios respecto a PLAN.md

1. **Motor universal de escenarios**, no simulador de cierre de vías.
2. **Ontología extensible** (infra, construcción, eventos, demanda, ambiente).
3. **Scenario Registry + aprendizaje continuo** cuando no está en registro.
4. **Módulos composables** (`MobilityModule`, `ConstructionModule`, `EventModule`…).
5. Chat transversal + RAG + feedback desde olas tempranas.
6. Modelo unificado `TerritoryState` + jerarquía territorial.
7. Primer vertical slice acotado; visión completa con hitos M0–M5.
8. Fases F11 (construcción) y F12 (eventos) explícitas.
9. Arquitectura backend con pgvector y bucle de aprendizaje.
10. Ejemplos concretos: centro comercial, evento en La Boquilla, nueva vía.
11. **Panel admin** con entrevista IA ↔ admin para situaciones desconocidas.
12. **LLM Provider Layer:** OpenRouter + NVIDIA en pruebas; Azure AI Foundry listo para producción.

---

## 16. Próximos pasos inmediatos

1. Crear `docker-compose.yml` con PostGIS (+ pgvector) + Redis.
2. Definir JSON Schema: `ScenarioPlan`, `ScenarioTemplate`, `ImpactReport`, `AdminClarification`.
3. Scaffold `packages/llm` con adapters **OpenRouter** y **NVIDIA** + config por `model_role`.
4. Seed inicial: 10 `ScenarioTemplate` Cartagena (cierre vía, festival, mall, hospital…).
5. Script ETL: OSM Cartagena → PostGIS.
6. Scaffold `apps/admin` (cola vacía + auth básico) y `packages/admin-knowledge`.
7. ADR-001: primitivas vs plantillas; ADR-002: embeddings/RAG; **ADR-003: LLM Provider Layer y path Azure Foundry**.

---

*Documento generado como revisión crítica de PLAN.md — Atlas Urbis*
