# Atlas Urbis — ROADMAP

> **Plan de ejecución basado en [PLAN_3.md](PLAN_3.md).**  
> MVP Atlas + SIRA: [ADR-007](adr/ADR-007-atlas-sira-mvp.md). Marca `[x]` cada tarea completada. **El orden importa.**

---

## Cómo leer este documento

| Etiqueta | Significado |
|----------|-------------|
| **🔴 Crítico** | Bloquea el hito; hacer primero |
| **🟡 Hito** | Parte del entregable M0–M6 |
| **⚪ Opcional** | Polish o nice-to-have; posponer si hay presión |
| **🚧 Gated** | No empezar hasta cumplir gate explícito |
| **📎 Referencia** | Documentación; no bloquea desarrollo local |

**Regla:** *Primero utilidad, luego sofisticación.* No marques deployment ni design polish antes de M1.

---

## Hitos y calibración (referencia rápida)

| Hito | Semana | Entregable | Estado |
|------|--------|------------|--------|
| **M0** | 2 | Gemelo 3D + grafo vial + schemas | [x] |
| **M1** | 6 | Cierre vial + `MetricValue` + congestión en mapa | [x] |
| **M2** | 10 | Calibration Lab: **5** casos replay + error documentado | [ ] |
| **M3** | 12 | Chat α + criterios §11 primer slice | [ ] |
| **M4** | 16 | Evento costa + construcción simple (sin agentes) | [ ] |
| **M5** | 20 | Panel admin — **🚧 solo si** ≥5 drafts/semana | [ ] |
| **M6** | 24+ | Agentes — **🚧 solo si** gate Capa 3 | [ ] |

### Escalera Calibration Lab

| Etapa | Casos | Umbral error movilidad | Desbloquea |
|-------|-------|------------------------|------------|
| **M2** | 5 casos replay | Documentar error (sin gate duro) | Confianza interna en demo |
| **Gate Capa 3** | ≥10 casos | Error medio < 25% | Agentes (M6) |
| **Expansión geo** | 15/15 seed | Error medio < 20% | Ola 2 Medellín (§10) |
| **Capa 5 predicción** | ≥20 casos + 6 meses series | Backtest OK | ForecastModule |

> **M2 ≠ gate Capa 3.** Completar M2 no autoriza agentes; hacen falta 10 casos calibrados.

---

## 1. Fundación — 🔴 M0

### 1.1 Infraestructura base

- [x] 🔴 `docker-compose.yml` con PostGIS (+ pgvector) + Redis
- [x] 🔴 Makefile (`make dev`, `make seed`, `make lint`)
- [x] 🔴 `.env.example` con variables requeridas
- [x] 🔴 `docker compose up` reproduce el stack desde cero *(opcional; ver ADR-006 local sin Docker)*
- [x] ⚪ README.md con setup rápido

### 1.2 Schemas compartidos (`packages/schemas`)

- [x] 🔴 JSON Schema: `ScenarioPlan`, `TemporalScope`, `MetricValue`, `ImpactReport`
- [x] 🔴 Modelos Pydantic correspondientes
- [x] 🔴 `TemporalScope` obligatorio en todo `ScenarioPlan` (validación en schema)
- [x] 🟡 Tests: validación de schemas contra casos borde

### 1.3 Estructura del repositorio

```
atlas-urbis/
├── apps/
│   ├── web/              # Usuario
│   ├── admin/            # Capa 4+ — 🚧 gated
│   └── api/
├── packages/
│   ├── llm/              # Capa 2 (M3); stub en M0 OK
│   ├── simulation/
│   ├── calibration/
│   ├── scenario-registry/# Capa 4+
│   ├── admin-knowledge/  # Capa 4+
│   ├── schemas/
│   └── geo/
├── data/
│   ├── pipelines/
│   ├── calibration/      # Casos seed YAML
│   └── scenarios/
└── infra/
    └── docker-compose.yml
```

- [x] 🔴 Scaffold mínima: `apps/api`, `apps/web`, `packages/schemas`, `packages/geo`

---

## 2. Capa 1 — Gemelo Digital (semanas 1–4) — 🟡 M0

**Gate → Capa 2:** usuario selecciona vía y ve metadatos; grafo vial materializado.

> **Fuera de alcance Capa 1:** `TerritoryState` completo, simulación, chat, design polish.

### 2.1 Datos espaciales — 🔴

- [x] ETL OSM Cartagena → PostGIS (`roads`, `buildings`, `zones`, `pois`) *(GeoJSON seed sigue siendo CI / demo — ADR-006)*
- [x] Pipeline reproducible en `data/pipelines/`
- [x] CRS EPSG:9377 documentado
- [x] Grafo vial NetworkX/OSMnx materializado (nodos + aristas)

### 2.2 Visor 3D (`apps/web`) — 🔴

- [x] React + TypeScript + Vite scaffold
- [x] MapLibre 2D (Carto/OSM) + CesiumJS 3D opcional
- [x] Capas: vías, edificios, zonas, POIs (toggle)
- [x] Selección de vía → metadatos (nombre, tipo, carriles)
- [x] Cámara inicial: Centro Histórico 10.423° N, 75.548° W
- [x] ⚪ UI mínima legible (paneles flotantes post-M1)

### 2.3 API base (`apps/api`) — 🔴

- [x] FastAPI + `GET /health`
- [x] `GET /roads` — listado / bbox
- [x] `GET /roads/{id}` — metadatos de segmento vial
- [x] `GET /zones` — límites administrativos
- [x] `GET /layers` — capas disponibles
- [x] Conexión PostGIS (+ Redis conectado, aunque sin jobs aún) *(GeoJSON fallback M0; PostGIS vía Supabase/local)*

> **`GET /territories/{id}/state` → Capa 2** (§3.10), con `active_dimensions` acotadas.

---

## 3. Capa 2 — Motor de Simulación (semanas 4–16)

**Flujo Capa 2 (sin agentes):**

```
ScenarioPlan → SimulationModules → ImpactReport
```

**Gate → Capa 3 (M6):** ≥10 casos CaseLibrary + error movilidad < 25% + ≥2 escenarios multi-zona + usuarios piden comparación barrio.

---

### 3.A M1 — Cierre vial + incertidumbre (semanas 4–6) — 🔴

#### MobilityModule (solo cierre primero)

- [x] `close_road`: cierre arista(s), recalcular congestión y rutas alternativas
- [x] `open_road`: reapertura
- [x] Propagación **determinista** por corredores del grafo (zonas afectadas, sin agentes)
- [x] Tests: cierre vía principal → congestión en alternativas conocidas

#### ScenarioOrchestrator (mínimo)

- [x] `ScenarioPlan` → validación → `MobilityModule` → `ImpactReport`
- [x] `TemporalScope` aplicado: pico instantáneo para duración ≤ 2 h
- [x] Rechazo API: `duration.unit: years` si `calibration_status != calibrated`

#### ImpactReport + API

- [x] Métricas con `MetricValue` completo (value, confidence, range, provenance, assumptions)
- [x] `geojson_layers` para congestión
- [x] `warnings` si no calibrado
- [x] `POST /simulate` + `GET /simulate/{id}`

#### Frontend impacto (M1 mínimo) — 🔴

- [x] Panel lateral: tarjetas con valor + barra confianza + badge provenance
- [x] Rango visible ("Entre +12% y +24%")
- [x] Banner calibración si `calibration_status != calibrated`
- [x] Capa MapLibre/Cesium: segmentos coloreados por congestión
- [x] Toggle **modo demo / modo institucional** en UI store
- [x] Modo institucional: ocultar métricas con `confidence < 0.6` o `estimated` sin rango
- [ ] ⚪ Heatmap por zona, animaciones, timeline slider → post-M1 (§12)

---

### 3.B M2 — Calibration Lab v1 (semanas 8–10) — 🟡

- [ ] `packages/calibration`: replay + compare
- [ ] Seed `data/calibration/`: **5 casos** movilidad (cierres, obras)
- [ ] Replay: `ScenarioPlan` histórico → `ImpactReport`
- [ ] `compare(pred, obs)`: error por métrica
- [ ] Reporte por caso (error medio documentado — no exige < 25% aún)
- [ ] Persistir resultados en BD
- [ ] ⚪ Dashboard calibración interno → §9

---

### 3.C M3 — Chat α + LLM (semanas 10–12) — 🟡

#### LLM Gateway (`packages/llm`)

- [ ] `LLMProvider` protocol
- [ ] Adapter OpenRouter (default)
- [ ] Adapter NVIDIA NIM (fallback)
- [ ] `LLMGateway`: `model_role` → provider + model

#### Chat básico

- [ ] `POST /chat` streaming
- [ ] Intents: `close_road`, explain, reset
- [ ] LLM solo narra `ImpactReport` — nunca calcula
- [ ] Prompt anti-alucinación
- [ ] Chat UI funcional (burbujas + input); ⚪ animaciones §12
- [ ] Test: 50 preguntas eval, 0 cifras fuera del reporte

#### MobilityModule ampliado (si M1 estable)

- [ ] `demand_surge`: incremento demanda temporal
- [ ] ⚪ `build_road` → preferir M4 salvo necesidad demo

---

### 3.D M4 — Evento + construcción (semanas 14–16) — 🟡

#### EventModule

- [ ] `create_event`: attendance, duration, modal_split, peak_hours
- [ ] Integración MobilityModule (congestión por evento)
- [ ] `TemporalScope` 3 días: acumulación diaria simple

#### ConstructionModule

- [ ] `add_building`: volumen + demanda inducida
- [ ] `add_mall`: comercial + estacionamiento + viajes
- [ ] Integración MobilityModule

#### Orchestrator compuesto

- [ ] Composición multi-módulo en orden
- [ ] Chat β: + `build_road`, `create_event`, construction

#### Frontend (M4)

- [ ] ⚪ Timeline slider si `TemporalScope > instant`
- [ ] ⚪ Heatmap impacto por zona

---

### 3.10 TerritoryState — núcleo (Capa 2, post-M1) — 🟡

Solo dimensiones activas iniciales: `mobility`, `infrastructure`, `tourism` (demanda estacional).

- [ ] Schema `TerritoryState` con `active_dimensions[]`
- [ ] `GET /territories/{id}/state` — solo dimensiones activas
- [ ] Config ciudad: `config/cartagena_dimensions.yaml`
- [ ] UI: métrica invisible si dimensión no activa

#### Rollout dimensiones (🚧 no activar sin gate)

| Etapa | Dimensiones | Gate | Tareas |
|-------|-------------|------|--------|
| Núcleo | mobility, infrastructure, tourism | ≥5 casos M2 | §3.10 arriba |
| Etapa 2 | economy, land_use | Dataset + backtest ±20% en 3 escenarios | [ ] ETL economía [ ] 3 casos backtest |
| Etapa 3 | environment | Validado vs 2 eventos reales | [ ] EnvironmentModule stub → build |
| Etapa 4 | security, services | Fuente institucional + experto | [ ] ADR dimensión |

---

## 4. Capa 3 — Agentes Urbanos — 🚧 M6 (semanas 24+)

**No iniciar hasta gate Capa 2 completo** (10 casos, error < 25%, multi-zona, demanda usuarios).

### 5.1 AgentOrchestrator

- [ ] Interface stub desde M0; implementación solo aquí
- [ ] 5–8 zonas Cartagena con sensibilidad (PLAN_3)
- [ ] Reglas deterministas (sin LLM en núcleo)
- [ ] Propagación cruzada vs Capa 2 pura — medir mejora error multi-zona

### 5.2 Integración

- [ ] SimulationModules → AgentOrchestrator → ImpactReport agregado
- [ ] `AgentReport` con `MetricValue`; min confidence en agregados

---

## 5. Capa 4 — Aprendizaje — 🚧 M5+ (semanas 20+)

**Gate entrada:** ≥20 casos calibrados **o** ≥5 drafts/semana sin resolver (para panel admin).

### 6.1 ScenarioRegistry

- [ ] Templates, instances, drafts, feedback, PlaceAlias

### 6.2 Panel Admin (`apps/admin`) — 🚧 M5 condicional

> Construir **solo si** la cola de drafts lo justifica (≥5/semana).

- [ ] Auth JWT + roles
- [ ] Cola drafts + entrevista IA ↔ admin estructurada
- [ ] Promoción draft → template + re-simulación
- [ ] CaseLibrary: importar eventos reales
- [ ] Audit log

### 6.3 RAG (pgvector) — 🚧 ≥50 templates

- [ ] Embeddings + ScenarioMatcher semántico

---

## 6. Capa 5 — Predicción — 🚧

**Prerequisito:** ≥20 casos + 6 meses series.

- [ ] ForecastModule (optimista / base / pesimista)
- [ ] Rechazo proyecciones multi-año sin calibración temporal
- [ ] ⚪ UI comparación Plotly + export PDF

---

## 7. Capa 6 — Atlas Conversacional (madurez)

| Madurez | Semana | Capacidades |
|---------|--------|-------------|
| Chat α | 12 | close, explain, reset — §3.C |
| Chat β | 16 | + build, event, construction — §3.D |
| Chat γ | Capa 4 | Composición libre + drafts |
| Chat δ | Capa 4–5 | RAG + casos históricos |

- [ ] ⚪ Composición libre multi-escenario
- [ ] ⚪ Chips sugerencias, historial sesión

---

## 8. Calibration Lab — Full (post-M2, pre-expansión)

- [ ] Ampliar a **15 casos** seed con `ImpactObservation`:
  - [ ] 5 cierres/obras
  - [ ] 5 eventos masivos
  - [ ] 3 temporadas turísticas
  - [ ] 2 obras before/after
- [ ] Error medio movilidad < 20% (gate expansión)
- [ ] Dashboard: escenarios calibrados vs pendientes
- [ ] Banner UI automático por tipo de escenario

---

## 9. Expansión Geográfica — 🚧 Anexo (no activo)

**Checklist obligatorio (todas ✅ antes de Medellín):**

- [ ] Calibration Lab 15/15 ejecutados
- [ ] Error medio movilidad < 20%
- [ ] `make seed-cartagena` reproducible
- [ ] ≥3 usuarios piloto, 4 semanas consecutivas
- [ ] Documentación de limitaciones publicada
- [ ] ADR expansión aprobado

| Ola | Ciudad | Estado |
|-----|--------|--------|
| 1 | Cartagena | **Activa** |
| 2 | Medellín | Bloqueada hasta checklist |
| 3+ | Bogotá, LATAM | Visión sin fecha |

---

## 10. Criterios de Aceptación

### M3 — primer vertical slice (semana 12)

- [ ] p95 < 8 s cierre 1 segmento (local Docker; ver nota Render §15)
- [ ] 100% métricas con `MetricValue` completo
- [ ] 100% simulaciones con `TemporalScope`
- [ ] Calibration Lab 5/5 ejecutados + error documentado
- [ ] `docker compose up` + seed reproducible

### Visión Capa 6 (~6 meses)

- [ ] 15/15 casos; error movilidad < 20%
- [ ] ≥50 ScenarioTemplate
- [ ] 0 cifras fuera de `ImpactReport` (eval 200)
- [ ] Modo institucional operativo alcaldía piloto

---

## 11. Frontend — Design System — ⚪ Post-M1

> Posponer hasta M1 demo funcional. No bloquea gates.

### Identidad (referencia)

- Paleta: `#0a0a0a` / `#141414` / acento `#3b82f6`
- Tipografía: Inter + JetBrains Mono
- Iconos: Lucide React

### Tareas polish (opcionales)

- [ ] ⚪ Glassmorphism paneles, glow, Framer Motion
- [ ] ⚪ Sistema animaciones unificado (300ms ease-out)
- [ ] ⚪ Layout: header blur, paneles 240px / 380px
- [ ] ⚪ `prefers-reduced-motion`

### Reglas UI (implementar en M1 lo crítico)

| Regla | Prioridad | Hito |
|-------|-----------|------|
| Métrica invisible si dimensión inactiva | 🔴 | M1 / §3.10 |
| Banner escenario no calibrado | 🔴 | M1 |
| Toggle demo / institucional | 🔴 | M1 |
| Animaciones y polish | ⚪ | Post-M1 |

### Stack frontend (referencia)

React 18, Vite, MapLibre GL, CesiumJS, Zustand, TanStack Query.  
⚪ Framer Motion — solo post-M1.

```
apps/web/src/
├── components/map|panels|chat|ui|layout
├── hooks/ stores/ types/ lib/
```

---

## 12. Hitos ↔ Secciones (mapa)

| Hito | Secciones roadmap |
|------|-------------------|
| M0 | §1, §2 |
| M1 | §3.A |
| M2 | §3.B |
| M3 | §3.C, §10 criterios M3 |
| M4 | §3.D |
| M5 | §5.2 (condicional) |
| M6 | §4 |
| Expansión | §8, §9 |

---

## 13. Deployment — 📎 Referencia POST-M3

> **No bloquea M0–M3.** Desarrollo local = Docker Compose + PostGIS local.  
> Producción cloud = después de demo M3 estable.

### Cuándo empezar §13

- [ ] M3 criterios cumplidos en local
- [ ] Demo reproducible para usuarios piloto

### Arquitectura objetivo

```
Vercel (web/admin) → Render (api + worker) → Supabase (PostGIS + pgvector)
                      ↓
              OpenRouter / NVIDIA (LLM dev)
```

### 13.1 Supabase

- [ ] Proyecto + PostGIS + pgvector *(cuenta usuario)*
- [x] Migraciones local → Supabase (`supabase/migrations/001_init.sql`)
- [ ] PgBouncer / pooler para FastAPI
- [ ] Redis: Upstash o Render Redis

### 13.2 Vercel (`apps/web`)

- [x] `vercel.json`:

```json
{
  "buildCommand": "vite build",
  "outputDirectory": "dist",
  "framework": "vite",
  "rewrites": [
    { "source": "/api/(.*)", "destination": "https://api.atlas-urbis.onrender.com/api/$1" }
  ],
  "headers": [
    {
      "source": "/assets/(.*)",
      "headers": [
        { "key": "Cache-Control", "value": "public, max-age=31536000, immutable" }
      ]
    }
  ]
}
```

- [ ] Cesium Ion token o self-hosted assets
- [ ] Preview deployments por PR

### 13.3 Render (`apps/api`)

- [x] Dockerfile + `GET /health`
- [x] `render.yaml` (web + worker + redis)
- [x] CORS para origen Vercel
- [ ] **Nota cold start:** plan free duerme 15 min → puede violar p95 < 8 s; usar Starter ($7/mes) o ping cron para demos

### 13.4 CI/CD

- [x] GitHub Actions: lint + test en PR
- [ ] Deploy main → Render + Vercel (post-M3)
- [ ] ⚪ Sentry, backups PITR — pre-piloto institucional

### 13.5 Costos dev

| Servicio | Costo |
|----------|-------|
| Supabase + Vercel + Render free + OpenRouter free | $0 |
| Render Starter (demo sin cold start) | ~$7/mes |

### 13.6 ADRs pendientes

- [x] ADR-004: dimensiones activables
- [x] ADR-005: gate agentes
- [x] ADR-006: local Docker vs Supabase prod

---

## 14. Primero utilidad — tabla gated

| Componente | Cuándo | Problema observado |
|------------|--------|-------------------|
| Gemelo + grafo | M0 | — |
| Cierre vial + MetricValue | M1 | Demo core |
| Calibration 5 casos | M2 | Validar realismo |
| Chat α | M3 | Formular escenario en lenguaje natural |
| Event + construction | M4 | Escenarios compuestos |
| Panel admin | M5 | ≥5 drafts/semana |
| Agentes | M6 | Gate 10 casos + multi-zona |
| RAG | Capa 4 | ≥50 templates |
| Predicción ML | Capa 5 | 20 casos + series |
| Azure Foundry | Prod | Compliance cliente |
| Deploy cloud | Post-M3 | Piloto externo |

---

*Basado en PLAN_3.md — Cartagena-first, incremental, validado por datos. v2 roadmap.*
