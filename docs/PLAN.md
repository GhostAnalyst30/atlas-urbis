# Atlas Urbis

## Motor Conversacional de Simulación Urbana y Futuros Digitales

### Visión

Atlas Urbis es una plataforma de simulación urbana impulsada por inteligencia artificial que permite explorar escenarios futuros de una ciudad mediante conversación natural.

El sistema combina:

* Gemelos digitales urbanos
* Simulación multiagente
* Modelos predictivos
* Visualización geoespacial 3D
* Inteligencia artificial conversacional

Su objetivo es responder preguntas como:

* ¿Qué ocurre si cierro esta avenida?
* ¿Qué pasa si construyo una universidad aquí?
* ¿Cómo afectaría un nuevo sistema de transporte?
* ¿Qué barrios crecerán más en los próximos 15 años?
* ¿Cómo cambiaría la ciudad si aumenta el turismo un 30%?

En lugar de generar únicamente texto, Atlas Urbis modifica una representación digital de la ciudad y proyecta posibles consecuencias visualmente.

---

# Arquitectura General

Usuario
↓
Chat IA
↓
Traductor de Intenciones
↓
Motor de Simulación
↓
Agentes Urbanos
↓
Modelo de Ciudad
↓
Visualización 3D

---

# FASE 1 — Construcción del Gemelo Digital

## Objetivo

Crear una representación navegable de Cartagena.

### Datos necesarios

#### Infraestructura vial

* Calles
* Avenidas
* Intersecciones
* Sentidos de circulación
* Carriles

#### Edificaciones

* Altura
* Tipo de construcción
* Uso principal

#### División territorial

* Barrios
* Comunas
* Corregimientos

#### Puntos de interés

* Hospitales
* Colegios
* Universidades
* Centros comerciales
* Aeropuerto
* Puerto
* Zonas industriales

### Herramientas

Frontend:

* React
* TypeScript

Mapa:

* CesiumJS

Procesamiento GIS:

* QGIS
* GeoPandas

Fuentes:

* OpenStreetMap
* DANE
* Datos Abiertos Colombia
* Alcaldía de Cartagena

### Resultado

Mapa 3D navegable con información estructurada.

---

# FASE 2 — Construcción del Estado Urbano

## Objetivo

Crear una representación matemática de la ciudad.

Cada barrio tendrá un estado interno.

Ejemplo:

Barrio:
población
densidad
empleo
ingreso
vehículos
contaminación
turismo
seguridad

### Estructura

CityState

* Infraestructura
* Demografía
* Economía
* Movilidad
* Medio Ambiente
* Servicios Públicos

### Resultado

Una ciudad representada como datos vivos.

---

# FASE 3 — Modelo de Movilidad

## Objetivo

Simular tráfico y desplazamientos.

### Construcción

Representar la ciudad como un grafo.

Nodos:

* Intersecciones

Aristas:

* Calles

Atributos:

* Velocidad
* Capacidad
* Congestión

### Simulaciones

* Cierre de vías
* Nuevas vías
* Cambios de sentido
* Restricciones de tránsito

### Resultado

Motor básico de movilidad.

---

# FASE 4 — Sistema Multiagente

## Objetivo

Convertir barrios en agentes autónomos.

### Agentes territoriales

* Centro Histórico
* Bocagrande
* Manga
* El Pozón
* Olaya Herrera
* La Boquilla
* Mamonal

Cada agente tendrá:

Estado:

* Economía
* Movilidad
* Seguridad
* Ambiente

Memoria:

* Historial de eventos

Objetivos:

* Prosperidad
* Accesibilidad
* Calidad de vida

### Ejemplo

Evento:

"Cerrar Avenida Pedro de Heredia"

↓

Agente Bocagrande:

* Analiza impacto turístico

Agente Centro:

* Analiza impacto comercial

Agente Mamonal:

* Analiza impacto logístico

### Resultado

Comportamiento emergente de la ciudad.

---

# FASE 5 — Motor de Simulación Temporal

## Objetivo

Permitir que la ciudad evolucione.

Escalas:

* Día
* Semana
* Mes
* Año

Cada ciclo:

1. Los agentes observan cambios.
2. Reaccionan.
3. Modifican el entorno.
4. Actualizan métricas.

### Resultado

Ciudad dinámica.

---

# FASE 6 — IA Conversacional

## Objetivo

Controlar toda la plataforma mediante lenguaje natural.

### Flujo

Usuario:

"Construye un hospital aquí"

↓

LLM

↓

Acción estructurada

{
acción: construir_hospital,
ubicación: coordenadas
}

↓

Motor de simulación

↓

Visualización

↓

Respuesta explicativa

### Resultado

Interacción completamente conversacional.

---

# FASE 7 — Predicción Basada en Datos

## Objetivo

Agregar capacidad de anticipar tendencias.

### Datos históricos

* Crecimiento poblacional
* Turismo
* Tráfico
* Economía
* Criminalidad
* Clima

### Modelos

* XGBoost
* LightGBM
* Prophet
* Redes neuronales temporales

### Resultado

Predicciones basadas en evidencia.

---

# FASE 8 — Generación de Escenarios

## Objetivo

Crear futuros alternativos.

### Escenario Optimista

* Inversión alta
* Turismo creciente
* Infraestructura eficiente

### Escenario Base

* Tendencias actuales

### Escenario Pesimista

* Congestión
* Déficit de infraestructura
* Problemas ambientales

### Resultado

Comparación de futuros posibles.

---

# FASE 9 — Visualización Avanzada

## Objetivo

Mostrar consecuencias de forma intuitiva.

### Capas

Movilidad:

* Flujo vehicular
* Congestión

Economía:

* Actividad comercial
* Empleo

Ambiente:

* Ruido
* Emisiones

Seguridad:

* Riesgo
* Incidentes

### Visualizaciones

* Heatmaps
* Gráficos
* Líneas temporales
* Animaciones urbanas

### Resultado

Interpretación visual inmediata.

---

# FASE 10 — Atlas Urbis 2.0

## Objetivo

Transformar la plataforma en un simulador urbano nacional.

### Expansión

Fase 1:

* Cartagena

Fase 2:

* Medellín

Fase 3:

* Bogotá

Fase 4:

* Colombia

Fase 5:

* Latinoamérica

---

# Stack Tecnológico

Frontend:

* React
* TypeScript
* CesiumJS

Backend:

* Python
* FastAPI

Datos:

* PostgreSQL
* PostGIS

IA:

* OpenAI
* Gemma
* Llama

GIS:

* GeoPandas
* QGIS

Modelado:

* NetworkX
* Mesa (Multi-Agent Simulation)

Visualización:

* Deck.gl
* Plotly

Infraestructura:

* Docker
* Kubernetes (futuro)

---

# MVP

Pregunta soportada:

"¿Qué pasa si cierro una vía?"

Capacidades:

* Mapa 3D
* Grafo vial
* Simulación de tráfico
* Agentes por barrio
* Explicación mediante IA
* Visualización de impacto

Meta:

Demostrar que una ciudad puede ser consultada como si fuera un organismo vivo y que sus posibles futuros pueden explorarse mediante conversación.
cierre