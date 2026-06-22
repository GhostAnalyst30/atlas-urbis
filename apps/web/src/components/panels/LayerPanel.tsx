import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useMapStore } from "@/stores/mapStore";
import type { LayerId } from "@/types/geo";

const LAYER_LABELS: Record<LayerId, string> = {
  roads: "Vías",
  buildings: "Edificios",
  zones: "Zonas",
  pois: "POIs",
};

export function LayerPanel() {
  const { visibleLayers, toggleLayer } = useMapStore();
  const { data: layersMeta } = useQuery({ queryKey: ["layers"], queryFn: api.layers });

  return (
    <aside className="panel">
      <div className="panel-header crosshair-label">[ CAPAS ]</div>
      <div className="panel-body">
        <div className="layer-toggle">
          {(Object.keys(LAYER_LABELS) as LayerId[]).map((id) => (
            <label key={id}>
              <input
                type="checkbox"
                checked={visibleLayers[id]}
                onChange={() => toggleLayer(id)}
              />
              {LAYER_LABELS[id]}
            </label>
          ))}
        </div>
        <hr className="divider" />
        <p className="empty-state">
          CRS: {layersMeta?.meta.crs ?? "EPSG:9377"}
          <br />
          Modo: {layersMeta?.meta.mode ?? "—"}
          <br />
          Ciudad: {layersMeta?.meta.city ?? "cartagena"}
        </p>
        <hr className="divider" />
        <p className="empty-state">
          Grafo: {layersMeta?.meta.mode ?? "—"}
          <br />
          Nodos/aristas: consulta /api/graph/stats
        </p>
      </div>
    </aside>
  );
}
