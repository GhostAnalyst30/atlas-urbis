import type { BBox, FeatureCollection, GraphStats, HealthResponse, LayersResponse } from "@/types/geo";

const API_BASE = import.meta.env.VITE_API_URL ?? "";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const url = API_BASE ? `${API_BASE}${path}` : path;
  const res = await fetch(url, init);
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(detail || `API ${path}: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

function bboxQuery(bbox?: BBox, z?: number): string {
  const q = new URLSearchParams();
  if (bbox) {
    q.set("min_lon", String(bbox.minLon));
    q.set("min_lat", String(bbox.minLat));
    q.set("max_lon", String(bbox.maxLon));
    q.set("max_lat", String(bbox.maxLat));
  }
  if (z != null) q.set("z", String(z));
  const qs = q.toString();
  return qs ? `?${qs}` : "";
}

export const api = {
  health: () => fetchJson<HealthResponse>("/health"),
  layers: () => fetchJson<LayersResponse>("/api/layers"),
  graphStats: () => fetchJson<GraphStats>("/api/graph/stats"),
  roads: (bbox?: BBox, z?: number) =>
    fetchJson<FeatureCollection>(`/api/roads${bboxQuery(bbox, z)}`),
  zones: () => fetchJson<FeatureCollection>("/api/zones"),
  buildings: (bbox?: BBox, z?: number) =>
    fetchJson<FeatureCollection>(`/api/buildings${bboxQuery(bbox, z)}`),
  pois: (bbox?: BBox) => fetchJson<FeatureCollection>(`/api/pois${bboxQuery(bbox)}`),
  road: (id: string) =>
    fetchJson<import("@/types/geo").GeoFeature<import("@/types/geo").RoadProperties>>(
      `/api/roads/${id}`,
    ),
  simulate: (plan: import("@/types/simulation").ScenarioPlan) =>
    fetchJson<import("@/types/simulation").ImpactReport>("/api/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(plan),
    }),
  getSimulation: (id: string) =>
    fetchJson<import("@/types/simulation").ImpactReport>(`/api/simulate/${id}`),
};

export function tileUrl(): string {
  const base = API_BASE || "";
  return `${base}/api/tiles/{z}/{x}/{y}.pbf`;
}
