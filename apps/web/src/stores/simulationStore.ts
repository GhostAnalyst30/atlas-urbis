import { create } from "zustand";
import type { ImpactReport, UiMode } from "@/types/simulation";

interface SimulationStore {
  uiMode: UiMode;
  impactReport: ImpactReport | null;
  simulating: boolean;
  error: string | null;
  setUiMode: (mode: UiMode) => void;
  setImpactReport: (report: ImpactReport | null) => void;
  setSimulating: (v: boolean) => void;
  setError: (msg: string | null) => void;
}

export const useSimulationStore = create<SimulationStore>((set) => ({
  uiMode: "demo",
  impactReport: null,
  simulating: false,
  error: null,
  setUiMode: (mode) => set({ uiMode: mode }),
  setImpactReport: (report) => set({ impactReport: report, error: null }),
  setSimulating: (simulating) => set({ simulating }),
  setError: (error) => set({ error }),
}));

export function metricVisible(
  metric: { confidence: number; provenance: string; range?: [number, number] },
  mode: UiMode,
): boolean {
  if (mode === "demo") return true;
  if (metric.confidence < 0.6) return false;
  if (metric.provenance === "estimated" && !metric.range) return false;
  return true;
}

export function congestionColor(index: number): string {
  if (index >= 0.85) return "#E61919";
  if (index >= 0.6) return "#FF8C00";
  if (index >= 0.4) return "#FFD700";
  return "#4AF626";
}
