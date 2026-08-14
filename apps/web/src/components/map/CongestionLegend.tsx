import { useSimulationStore } from "@/stores/simulationStore";

const STOPS = [
  { label: "Fluido", color: "#3b82f6" },
  { label: "Moderado", color: "#eab308" },
  { label: "Congestión", color: "#ef4444" },
];

export function CongestionLegend() {
  const hasLayer = useSimulationStore((s) => Boolean(s.impactReport?.geojson_layers?.[0]?.features?.length));
  if (!hasLayer) return null;

  return (
    <div className="congestion-legend" aria-label="Leyenda de congestión">
      <span className="legend-title">Congestión</span>
      <div className="legend-scale">
        {STOPS.map((stop) => (
          <span key={stop.label} className="legend-stop">
            <i style={{ background: stop.color }} />
            {stop.label}
          </span>
        ))}
      </div>
    </div>
  );
}
