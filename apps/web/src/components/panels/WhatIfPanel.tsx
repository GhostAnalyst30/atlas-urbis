import { useCallback } from "react";
import { api } from "@/lib/api";
import { useMapStore } from "@/stores/mapStore";
import { metricVisible, useSimulationStore } from "@/stores/simulationStore";
import { useSiraStore } from "@/stores/siraStore";
import type { MetricValue } from "@/types/simulation";

function MetricCard({ name, metric }: { name: string; metric: MetricValue }) {
  const uiMode = useSimulationStore((s) => s.uiMode);
  if (!metricVisible(metric, uiMode)) return null;
  const pct = Math.round(metric.confidence * 100);
  return (
    <article className="metric-card">
      <header className="metric-card-header">
        <span className="metric-key">{name.replace(/_/g, " ")}</span>
        <span className={`badge provenance-${metric.provenance}`}>{metric.provenance}</span>
      </header>
      <p className="metric-value">{metric.display}</p>
      <div className="confidence-bar">
        <div className="confidence-fill" style={{ width: `${pct}%` }} />
      </div>
      <p className="metric-meta">Confianza {pct}%</p>
    </article>
  );
}

export function WhatIfPanel() {
  const selection = useMapStore((s) => s.selection);
  const { impactReport, simulating, error, showScenario, setImpactReport, setSimulating, setError, setShowScenario, clearScenario } =
    useSimulationStore();
  const clock = useSiraStore((s) => s.clock);
  const roadId = selection?.kind === "road" ? selection.id : undefined;

  const run = useCallback(
    async (action: string, params: Record<string, unknown>) => {
      setSimulating(true);
      setError(null);
      try {
        const report = await api.simulate(
          {
            id: `whatif-${action}-${Date.now()}`,
            temporal: { duration: { value: 2, unit: "hours" }, frequency: "once" },
            modules: [{ module: "mobility", action, params }],
            active_dimensions: ["mobility", "infrastructure"],
            calibration_status: "partial",
          },
          clock ?? undefined,
        );
        setImpactReport(report);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Error de simulación");
      } finally {
        setSimulating(false);
      }
    },
    [clock, setError, setImpactReport, setSimulating],
  );

  return (
    <aside className="panel impact-panel">
      <div className="panel-header">What-if</div>
      <div className="panel-body">
        <div className="compare-toggle">
          <button type="button" className={!showScenario ? "active" : ""} onClick={() => setShowScenario(false)}>
            Actual
          </button>
          <button type="button" className={showScenario ? "active" : ""} onClick={() => setShowScenario(true)}>
            Escenario
          </button>
        </div>
        <div className="chip-row">
          <button type="button" disabled={!roadId || simulating} onClick={() => run("close_road", { road_id: roadId })}>
            Cerrar vía
          </button>
          <button type="button" disabled={simulating} onClick={() => run("scale_demand", { factor: 1.2 })}>
            +20% tráfico
          </button>
          <button
            type="button"
            disabled={!roadId || simulating}
            onClick={() => run("change_capacity", { road_id: roadId, lanes: 1 })}
          >
            Capacidad −
          </button>
          <button
            type="button"
            disabled={!roadId || simulating}
            onClick={() => run("add_signal", { road_id: roadId })}
          >
            Semáforo
          </button>
        </div>
        {simulating && <p className="empty-state">Calculando escenario…</p>}
        {error && <p className="error-banner">{error}</p>}
        {impactReport?.calibration_status !== "calibrated" && impactReport ? (
          <div className="calibration-banner">Simulación no calibrada</div>
        ) : null}
        {impactReport ? (
          <p className="empty-state">{String(impactReport.narrative_context?.summary ?? "")}</p>
        ) : (
          <p className="empty-state">Seleccione una vía o aumente el tráfico para comparar.</p>
        )}
        {impactReport &&
          Object.entries(impactReport.metrics).map(([key, metric]) => (
            <MetricCard key={key} name={key} metric={metric} />
          ))}
        {impactReport ? (
          <button type="button" onClick={() => clearScenario()}>
            Reset
          </button>
        ) : null}
      </div>
    </aside>
  );
}
