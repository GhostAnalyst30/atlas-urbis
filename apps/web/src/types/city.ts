export interface CityCamera {
  id: string;
  name: string;
  road_id?: string | null;
  lon: number;
  lat: number;
}

export interface CityConfig {
  slug: string;
  name: string;
  country: string;
  status: "active" | "coming_soon";
  crs: string;
  center: { lat: number; lon: number };
  zoom: number;
  pitch: number;
  height: number;
  bbox: { min_lon: number; min_lat: number; max_lon: number; max_lat: number };
  locale: string;
  active_dimensions: string[];
  sira: { synthetic_profile: string; cameras: CityCamera[] };
}

export interface CitiesResponse {
  cities: CityConfig[];
  active: string;
}
