import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { congestionLabel } from "@/stores/simulationStore";
import { useSiraStore } from "@/stores/siraStore";
import { useSimulationStore } from "@/stores/simulationStore";

export function Dashboard() {
  const pulse = useSiraStore((s) => s.pulse);
  const report = useSimulationStore((s) => s.impactReport);
  const { data: graph } = useQuery({ queryKey: ["graph-stats"], queryFn: api.graphStats });
  const { data: cameras } = useQuery({ queryKey: ["cameras"], queryFn: api.cameras });

  const totals = pulse?.totals ?? {};
  const cong = Number(totals.congestion ?? 0);
  const delta = report?.metrics.congestion_delta?.display ?? "—";

  return (
    <section className="dashboard" aria-label="Indicadores urbanos">
      <div className="dash-cell">
        <div className="dash-label">Movilidad</div>
        <div className="dash-value">{Number(totals.vehicles ?? 0)}</div>
        <div className="dash-sub">
          {Number(totals.mean_speed_kmh ?? 0)} km/h · {congestionLabel(cong)} {Math.round(cong * 100)}%
        </div>
      </div>
      <div className="dash-cell">
        <div className="dash-label">Infraestructura</div>
        <div className="dash-value">{graph?.edges ?? "—"}</div>
        <div className="dash-sub">
          {graph?.nodes ?? "—"} nodos · {(cameras?.features.length ?? 0)} cámaras
        </div>
      </div>
      <div className="dash-cell">
        <div className="dash-label">SIRA</div>
        <div className="dash-value">{Number(totals.motorcycle ?? 0)}</div>
        <div className="dash-sub">
          motos · {Number(totals.bus ?? 0)} buses · {pulse?.source ?? "—"}
        </div>
      </div>
      <div className="dash-cell">
        <div className="dash-label">Simulación</div>
        <div className="dash-value">{delta}</div>
        <div className="dash-sub">
          {report ? String(report.narrative_context?.summary ?? "Escenario activo") : "Escenario actual"}
        </div>
      </div>
    </section>
  );
}
