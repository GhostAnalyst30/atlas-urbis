import { congestionColor } from "@/stores/simulationStore";
import { useSiraStore } from "@/stores/siraStore";
import { useSimulationStore } from "@/stores/simulationStore";

const STOPS = [
  { label: "Bajo", color: congestionColor(0.2) },
  { label: "Medio", color: congestionColor(0.45) },
  { label: "Alto", color: congestionColor(0.65) },
  { label: "Crítico", color: congestionColor(0.9) },
];

export function CongestionLegend({ always = false }: { always?: boolean }) {
  const pulse = useSiraStore((s) => s.pulse);
  const hasScenario = useSimulationStore((s) => Boolean(s.impactReport?.geojson_layers?.[0]?.features?.length));
  if (!always && !pulse && !hasScenario) return null;

  return (
    <div className="congestion-legend" aria-label="Leyenda de congestión">
      <span className="legend-title">Congestión SIRA</span>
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
