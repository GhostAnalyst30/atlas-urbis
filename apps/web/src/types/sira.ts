export type VehicleClass = "car" | "motorcycle" | "bus" | "truck";

export interface TrafficObservation {
  city_slug: string;
  camera_id?: string | null;
  road_id?: string | null;
  t: string;
  counts: Record<string, number>;
  vehicles_per_minute: number;
  mean_speed_kmh?: number | null;
  density: "low" | "medium" | "high";
  congestion: number;
  dominant_heading?: string | null;
  provenance: string;
}

export interface RoadPulse {
  road_id: string;
  name?: string | null;
  congestion: number;
  density: "low" | "medium" | "high";
  mean_speed_kmh: number;
  counts: Record<string, number>;
  vehicles_per_minute: number;
}

export interface VehicleAgent {
  id: string;
  cls: VehicleClass;
  road_id: string;
  lon: number;
  lat: number;
  heading: number;
  speed_kmh: number;
}

export interface SignalState {
  id: string;
  intersection_id: string;
  lon: number;
  lat: number;
  state: "red" | "yellow" | "green";
}

export interface SiraPulse {
  city_slug: string;
  t: string;
  source: string;
  observations: TrafficObservation[];
  roads: RoadPulse[];
  vehicles: VehicleAgent[];
  signals: SignalState[];
  totals: Record<string, number | string>;
  hotspots: Array<{
    road_id: string;
    name?: string;
    congestion: number;
    density: string;
    mean_speed_kmh: number;
  }>;
  traffic_layer: {
    type: string;
    name?: string;
    features: Array<{
      type: "Feature";
      properties: { road_id: string; congestion_index: number; name?: string };
      geometry: { type: string; coordinates: number[][] };
    }>;
  };
  provenance: string;
}

export interface SiraCapabilities {
  synthetic: boolean;
  csv: boolean;
  video: boolean;
  live_cameras: boolean;
  drones: boolean;
}

export interface ChatResponse {
  reply: string;
  tool?: string | null;
  data?: Record<string, unknown>;
  grounded: boolean;
  llm: boolean;
}
