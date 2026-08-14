import { useState } from "react";
import {
  metricVisible,
  useSimulationStore,
} from "@/stores/simulationStore";
import type { MetricValue } from "@/types/simulation";

function MetricCard({ name, metric }: { name: string; metric: MetricValue }) {
  const uiMode = useSimulationStore((s) => s.uiMode);
  const [showAssumptions, setShowAssumptions] = useState(false);

  if (!metricVisible(metric, uiMode)) return null;

  const pct = Math.round(metric.confidence * 100);
  const rangePct = metric.unit === "ratio"
    ? `Entre +${Math.round(metric.range[0] * 100)}% y +${Math.round(metric.range[1] * 100)}%`
    : `Entre +${metric.range[0]} y +${metric.range[1]} ${metric.unit}`;

  return (
    <article className="metric-card">
      <header className="metric-card-header">
        <span className="metric-key">{name.replace(/_/g, " ")}</span>
        <span className={`badge provenance-${metric.provenance}`}>{metric.provenance}</span>
      </header>
      <p className="metric-value">{metric.display}</p>
      <div className="confidence-bar" aria-label={`Confianza ${pct}%`}>
        <div className="confidence-fill" style={{ width: `${pct}%` }} />
      </div>
      <p className="metric-meta">Confianza {pct}%</p>
      <p className="metric-range">{rangePct}</p>
      {metric.assumptions?.length ? (
        <>
          <button
            type="button"
            className="link-btn"
            onClick={() => setShowAssumptions((v) => !v)}
          >
            {showAssumptions ? "Ocultar" : "Ver"} supuestos
          </button>
          {showAssumptions && (
            <ul className="assumptions">
              {metric.assumptions.map((a) => (
                <li key={a}>{a}</li>
              ))}
            </ul>
          )}
        </>
      ) : null}
    </article>
  );
}

export function ImpactPanel() {
  const report = useSimulationStore((s) => s.impactReport);
  const simulating = useSimulationStore((s) => s.simulating);
  const error = useSimulationStore((s) => s.error);

  return (
    <aside className="panel impact-panel">
      <div className="panel-header">Impacto</div>
      <div className="panel-body">
        {simulating && <p className="empty-state">Calculando escenario…</p>}
        {error && <p className="error-banner">{error}</p>}
        {!report && !simulating && (
          <p className="empty-state">
            Seleccione una vía y pulse simular cierre (2 h).
          </p>
        )}
        {report && report.calibration_status !== "calibrated" && (
          <div className="calibration-banner" role="alert">
            Simulación no calibrada para este tipo de evento
          </div>
        )}
        {report?.warnings.map((w) => (
          <p key={w} className="warning-line">
            {w}
          </p>
        ))}
        {report &&
          Object.entries(report.metrics).map(([key, metric]) => (
            <MetricCard key={key} name={key} metric={metric} />
          ))}
        {report && (
          <>
            <hr className="divider" />
            <p className="empty-state">
              Zonas: {report.affected_zones.join(", ") || "—"}
              <br />
              ID: {report.scenario_instance_id.slice(0, 8)}…
            </p>
          </>
        )}
      </div>
    </aside>
  );
}
