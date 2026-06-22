import { useMapStore } from "@/stores/mapStore";

export function RoadDetailPanel() {
  const selectedRoad = useMapStore((s) => s.selectedRoad);
  const setSelectedRoad = useMapStore((s) => s.setSelectedRoad);

  return (
    <aside className="panel">
      <div className="panel-header crosshair-label">[ SEGMENTO VIAL ]</div>
      <div className="panel-body">
        {!selectedRoad ? (
          <p className="empty-state">
            Sin selección.
            <br />
            <br />
            Seleccione una vía en el gemelo 3D para ver nombre, tipo y carriles.
            <br />
            <br />
            <span className="badge">CAPA 1 — M0</span>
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
            <p className="empty-state">
              Gate Capa 2: simular cierre con duración explícita (M1)
            </p>
            <button type="button" onClick={() => setSelectedRoad(null)}>
              Limpiar selección
            </button>
          </div>
        )}
      </div>
    </aside>
  );
}
