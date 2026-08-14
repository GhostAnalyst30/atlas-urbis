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
  const { data: graph } = useQuery({ queryKey: ["graph-stats"], queryFn: api.graphStats });

  return (
    <aside className="panel panel-left">
      <div className="panel-header">Capas</div>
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
          CRS {layersMeta?.meta.crs ?? "EPSG:9377"}
          <br />
          {layersMeta?.meta.tiles ? "Tiles vectoriales PostGIS" : "Seed GeoJSON"}
          <br />
          {layersMeta?.meta.city ?? "cartagena"}
        </p>
        <hr className="divider" />
        <p className="empty-state">
          Grafo {graph ? `${graph.nodes} nodos · ${graph.edges} aristas` : "—"}
        </p>
      </div>
    </aside>
  );
}
