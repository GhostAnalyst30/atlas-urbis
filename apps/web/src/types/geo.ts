export interface RoadProperties {
  id: string;
  name: string;
  highway: string;
  lanes: number;
  maxspeed?: number | null;
  oneway?: boolean;
  length_m?: number | null;
}

export interface GeoFeature<P = Record<string, unknown>> {
  type: "Feature";
  properties: P;
  geometry: {
    type: string;
    coordinates: number[] | number[][] | number[][][];
  };
}

export interface FeatureCollection<P = Record<string, unknown>> {
  type: "FeatureCollection";
  features: GeoFeature<P>[];
}

export interface LayerInfo {
  id: string;
  name: string;
  type: string;
  source: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  city: string;
  data_mode: string;
  crs: string;
}

export interface LayersResponse {
  layers: LayerInfo[];
  meta: {
    mode: string;
    crs: string;
    city: string;
    center: { lat: number; lon: number };
    tiles?: boolean;
  };
}

export type LayerId = "roads" | "buildings" | "zones" | "pois";

export type ViewMode = "2d" | "3d";

export interface BBox {
  minLon: number;
  minLat: number;
  maxLon: number;
  maxLat: number;
}

export interface GraphStats {
  nodes: number;
  edges: number;
  directed?: boolean;
  multigraph?: boolean;
}
