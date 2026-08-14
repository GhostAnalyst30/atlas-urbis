import { useCallback } from "react";
import { api } from "@/lib/api";
import { useMapStore } from "@/stores/mapStore";
import { useSimulationStore } from "@/stores/simulationStore";

export function RoadDetailPanel() {
  const selectedRoad = useMapStore((s) => s.selectedRoad);
  const setSelectedRoad = useMapStore((s) => s.setSelectedRoad);
  const { setImpactReport, setSimulating, setError } = useSimulationStore();

  const simulateClose = useCallback(async () => {
    if (!selectedRoad) return;
    setSimulating(true);
    setError(null);
    try {
      const report = await api.simulate({
        id: `close-${selectedRoad.properties.id}`,
        temporal: { duration: { value: 2, unit: "hours" }, frequency: "once" },
        modules: [
          {
            module: "mobility",
            action: "close_road",
            params: { road_id: selectedRoad.properties.id },
          },
        ],
        active_dimensions: ["mobility", "infrastructure"],
        calibration_status: "partial",
      });
      setImpactReport(report);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Error de simulación");
    } finally {
      setSimulating(false);
    }
  }, [selectedRoad, setError, setImpactReport, setSimulating]);

  return (
    <aside className="panel">
      <div className="panel-header">Segmento vial</div>
      <div className="panel-body">
        {!selectedRoad ? (
          <p className="empty-state">
            Sin selección.
            <br />
            <br />
            Pulse una vía en el mapa para ver metadatos o simular un cierre.
          </p>
        ) : (
          <div className="road-detail">
            <p className="name">{selectedRoad.properties.name}</p>
            <span className="badge live">ACTIVO</span>
            <dl>
              <dt>ID</dt>
              <dd>{selectedRoad.properties.id}</dd>
              <dt>Tipo</dt>
              <dd>{selectedRoad.properties.highway}</dd>
              <dt>Carriles</dt>
              <dd>{selectedRoad.properties.lanes}</dd>
            </dl>
            <hr className="divider" />
            <button type="button" onClick={simulateClose}>
              Simular cierre — 2 horas
            </button>
            <button type="button" onClick={() => setSelectedRoad(null)}>
              Limpiar selección
            </button>
          </div>
        )}
      </div>
    </aside>
  );
}
