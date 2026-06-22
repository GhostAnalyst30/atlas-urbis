const API_BASE = import.meta.env.VITE_API_URL ?? "";

async function fetchJson<T>(path: string): Promise<T> {
  const url = API_BASE ? `${API_BASE}${path}` : path;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`API ${path}: ${res.status}`);
  return res.json() as Promise<T>;
}

export const api = {
  health: () => fetchJson<import("@/types/geo").HealthResponse>("/health"),
  layers: () => fetchJson<import("@/types/geo").LayersResponse>("/api/layers"),
  roads: () => fetchJson<import("@/types/geo").FeatureCollection>("/api/roads"),
  zones: () => fetchJson<import("@/types/geo").FeatureCollection>("/api/zones"),
  buildings: () => fetchJson<import("@/types/geo").FeatureCollection>("/api/buildings"),
  pois: () => fetchJson<import("@/types/geo").FeatureCollection>("/api/pois"),
  road: (id: string) =>
    fetchJson<import("@/types/geo").GeoFeature<import("@/types/geo").RoadProperties>>(
      `/api/roads/${id}`,
    ),
};
