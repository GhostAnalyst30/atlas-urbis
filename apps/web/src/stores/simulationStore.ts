import { create } from "zustand";
import type { ImpactReport, UiMode } from "@/types/simulation";

interface SimulationStore {
  uiMode: UiMode;
  impactReport: ImpactReport | null;
  showScenario: boolean;
  simulating: boolean;
  error: string | null;
  setUiMode: (mode: UiMode) => void;
  setImpactReport: (report: ImpactReport | null) => void;
  setShowScenario: (v: boolean) => void;
  setSimulating: (v: boolean) => void;
  setError: (msg: string | null) => void;
  clearScenario: () => void;
}

export const useSimulationStore = create<SimulationStore>((set) => ({
  uiMode: "demo",
  impactReport: null,
  showScenario: true,
  simulating: false,
  error: null,
  setUiMode: (mode) => set({ uiMode: mode }),
  setImpactReport: (report) => set({ impactReport: report, error: null, showScenario: true }),
  setShowScenario: (showScenario) => set({ showScenario }),
  setSimulating: (simulating) => set({ simulating }),
  setError: (error) => set({ error }),
  clearScenario: () => set({ impactReport: null, error: null }),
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
  if (index >= 0.75) return "#e85d4c";
  if (index >= 0.55) return "#e3b341";
  if (index >= 0.35) return "#c9a66b";
  return "#3ecfb2";
}

export function congestionLabel(index: number): string {
  if (index >= 0.75) return "crítico";
  if (index >= 0.55) return "alto";
  if (index >= 0.35) return "medio";
  return "bajo";
}
