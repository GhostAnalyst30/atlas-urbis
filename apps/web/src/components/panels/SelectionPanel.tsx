import { useMapStore } from "@/stores/mapStore";
import { useSiraStore } from "@/stores/siraStore";

export function SelectionPanel() {
  const selection = useMapStore((s) => s.selection);
  const setSelection = useMapStore((s) => s.setSelection);
  const pulse = useSiraStore((s) => s.pulse);

  const roadPulse =
    selection?.kind === "road"
      ? pulse?.roads.find((r) => r.road_id === selection.id)
      : undefined;

  return (
    <aside className="panel">
      <div className="panel-header">Selección</div>
      <div className="panel-body">
        {!selection ? (
          <p className="empty-state">
            Pulse una vía, edificio, intersección, vehículo o cámara.
          </p>
        ) : (
          <div className="road-detail">
            <p className="name">{selection.name}</p>
            <span className="badge live">{selection.kind}</span>
            <dl>
              {Object.entries(selection.properties)
                .filter(([k]) => !["coordinates"].includes(k))
                .slice(0, 8)
                .map(([k, v]) => (
                  <div key={k} style={{ display: "contents" }}>
                    <dt>{k}</dt>
                    <dd>{String(v ?? "—")}</dd>
                  </div>
                ))}
            </dl>
            {roadPulse ? (
              <>
                <hr className="divider" />
                <p className="empty-state">
                  Congestión {Math.round(roadPulse.congestion * 100)}% · {roadPulse.mean_speed_kmh} km/h ·{" "}
                  {roadPulse.density}
                </p>
              </>
            ) : null}
            <button type="button" onClick={() => setSelection(null)}>
              Limpiar
            </button>
          </div>
        )}
      </div>
    </aside>
  );
}
