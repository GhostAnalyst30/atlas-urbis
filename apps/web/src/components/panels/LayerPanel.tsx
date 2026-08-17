import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useMapStore } from "@/stores/mapStore";
import type { LayerId } from "@/types/geo";

const LAYER_LABELS: Array<{ id: LayerId; label: string }> = [
  { id: "buildings", label: "Edificios" },
  { id: "roads", label: "Carreteras" },
  { id: "signals", label: "Semáforos" },
  { id: "vehicles", label: "Vehículos" },
  { id: "traffic", label: "Tráfico" },
  { id: "transit", label: "Transporte público" },
  { id: "cameras", label: "Cámaras" },
  { id: "drones", label: "Drones" },
  { id: "sensors", label: "Sensores" },
  { id: "risk", label: "Zonas de riesgo" },
  { id: "zones", label: "Barrios" },
  { id: "pois", label: "POIs" },
];

export function LayerPanel() {
  const { visibleLayers, toggleLayer } = useMapStore();
  const { data: cities } = useQuery({ queryKey: ["cities"], queryFn: api.cities });
  const { data: city } = useQuery({ queryKey: ["city"], queryFn: api.city });

  return (
    <aside className="panel panel-left">
      <div className="panel-header">Capas · ciudad</div>
      <div className="panel-body">
        <select className="city-select" value={city?.slug ?? "cartagena"} disabled>
          {(cities?.cities ?? [{ slug: "cartagena", name: "Cartagena de Indias", status: "active" }]).map((c) => (
            <option key={c.slug} value={c.slug} disabled={c.status !== "active"}>
              {c.name}
              {c.status !== "active" ? " — próximamente" : ""}
            </option>
          ))}
        </select>
        <div className="layer-toggle">
          {LAYER_LABELS.map((layer) => (
            <label key={layer.id}>
              <input
                type="checkbox"
                checked={visibleLayers[layer.id]}
                onChange={() => toggleLayer(layer.id)}
              />
              {layer.label}
            </label>
          ))}
        </div>
      </div>
    </aside>
  );
}
