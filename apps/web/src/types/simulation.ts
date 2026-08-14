export type Provenance = "observed" | "estimated" | "learned" | "admin_verified";
export type CalibrationStatus = "uncalibrated" | "partial" | "calibrated";
export type UiMode = "demo" | "institutional";

export interface MetricValue {
  value: number;
  unit: string;
  display: string;
  confidence: number;
  range: [number, number];
  provenance: Provenance;
  dimension: string;
  assumptions?: string[];
}

export interface TemporalScope {
  duration: { value: number; unit: string };
  frequency: string;
  start?: string | null;
}

export interface ImpactReport {
  scenario_instance_id: string;
  calibration_status: CalibrationStatus;
  temporal: TemporalScope;
  metrics: Record<string, MetricValue>;
  geojson_layers: GeoJsonLayer[];
  affected_zones: string[];
  warnings: string[];
  narrative_context?: Record<string, unknown>;
}

export interface GeoJsonLayer {
  type: string;
  name?: string;
  features: CongestionFeature[];
}

export interface CongestionFeature {
  type: "Feature";
  properties: {
    road_id: string;
    congestion_index: number;
    name?: string;
  };
  geometry: {
    type: string;
    coordinates: number[][];
  };
}

export interface ScenarioPlan {
  id: string;
  temporal: TemporalScope;
  modules: Array<{
    module: string;
    action: string;
    params: Record<string, unknown>;
  }>;
  active_dimensions: string[];
  calibration_status: CalibrationStatus;
}
