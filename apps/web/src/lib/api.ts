import type { CitiesResponse, CityConfig } from "@/types/city";
import type { BBox, FeatureCollection, GraphStats, HealthResponse, LayersResponse } from "@/types/geo";
import type { ChatResponse, SiraCapabilities, SiraPulse } from "@/types/sira";
import type { ImpactReport, ScenarioPlan } from "@/types/simulation";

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
  city: () => fetchJson<CityConfig>("/api/city"),
  cities: () => fetchJson<CitiesResponse>("/api/cities"),
  layers: () => fetchJson<LayersResponse>("/api/layers"),
  graphStats: () => fetchJson<GraphStats>("/api/graph/stats"),
  roads: (bbox?: BBox, z?: number) =>
    fetchJson<FeatureCollection>(`/api/roads${bboxQuery(bbox, z)}`),
  zones: () => fetchJson<FeatureCollection>("/api/zones"),
  buildings: (bbox?: BBox, z?: number) =>
    fetchJson<FeatureCollection>(`/api/buildings${bboxQuery(bbox, z)}`),
  pois: (bbox?: BBox) => fetchJson<FeatureCollection>(`/api/pois${bboxQuery(bbox)}`),
  intersections: () => fetchJson<FeatureCollection>("/api/intersections"),
  signals: () => fetchJson<FeatureCollection>("/api/signals"),
  cameras: () => fetchJson<FeatureCollection>("/api/cameras"),
  road: (id: string) =>
    fetchJson<import("@/types/geo").GeoFeature<import("@/types/geo").RoadProperties>>(
      `/api/roads/${id}`,
    ),
  siraPulse: (t?: string) =>
    fetchJson<SiraPulse>(`/api/sira/pulse${t ? `?t=${encodeURIComponent(t)}` : ""}`),
  siraSeries: (hours = 12, roadId?: string) =>
    fetchJson<{ points: Array<Record<string, number | string | null>> }>(
      `/api/sira/series?hours=${hours}${roadId ? `&road_id=${roadId}` : ""}`,
    ),
  siraCapabilities: () => fetchJson<SiraCapabilities>("/api/sira/capabilities"),
  siraCsv: async (file: File) => {
    const body = new FormData();
    body.append("file", file);
    return fetchJson<{ ingested: number; pulse: SiraPulse }>("/api/sira/csv", {
      method: "POST",
      body,
    });
  },
  siraVideo: async (file: File, cameraId?: string, roadId?: string) => {
    const body = new FormData();
    body.append("file", file);
    if (cameraId) body.append("camera_id", cameraId);
    if (roadId) body.append("road_id", roadId);
    return fetchJson<{ observation: unknown; frames: unknown[]; pulse: SiraPulse; warning?: string }>(
      "/api/sira/video",
      { method: "POST", body },
    );
  },
  simulate: (plan: ScenarioPlan, at?: string) =>
    fetchJson<ImpactReport>(`/api/simulate${at ? `?at=${encodeURIComponent(at)}` : ""}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(plan),
    }),
  getSimulation: (id: string) => fetchJson<ImpactReport>(`/api/simulate/${id}`),
  chat: (message: string, roadId?: string) =>
    fetchJson<ChatResponse>("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, road_id: roadId }),
    }),
};

export function tileUrl(): string {
  const base = API_BASE || "";
  return `${base}/api/tiles/{z}/{x}/{y}.pbf`;
}
