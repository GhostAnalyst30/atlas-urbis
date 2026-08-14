import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useMapStore } from "@/stores/mapStore";
import { useSimulationStore } from "@/stores/simulationStore";

export function AppHeader() {
  const { data: health, isError } = useQuery({
    queryKey: ["health"],
    queryFn: api.health,
    refetchInterval: 30_000,
  });
  const uiMode = useSimulationStore((s) => s.uiMode);
  const setUiMode = useSimulationStore((s) => s.setUiMode);
  const viewMode = useMapStore((s) => s.viewMode);
  const setViewMode = useMapStore((s) => s.setViewMode);

  const online = !isError && health?.status === "ok";

  return (
    <header className="app-header">
      <div>
        <h1>Atlas Urbis</h1>
        <p className="meta">Gemelo digital — Cartagena de Indias</p>
      </div>
      <div className="header-actions">
        <div className="mode-toggle" role="group" aria-label="Proyección del mapa">
          <button
            type="button"
            className={viewMode === "2d" ? "active" : ""}
            onClick={() => setViewMode("2d")}
          >
            2D
          </button>
          <button
            type="button"
            className={viewMode === "3d" ? "active" : ""}
            onClick={() => setViewMode("3d")}
          >
            3D
          </button>
        </div>
        <div className="mode-toggle" role="group" aria-label="Modo de visualización">
          <button
            type="button"
            className={uiMode === "demo" ? "active" : ""}
            onClick={() => setUiMode("demo")}
          >
            Demo
          </button>
          <button
            type="button"
            className={uiMode === "institutional" ? "active" : ""}
            onClick={() => setUiMode("institutional")}
          >
            Institucional
          </button>
        </div>
        <div className="meta">
          <span className={`status-dot ${online ? "" : "offline"}`} />
          {online ? <>API {health?.data_mode}</> : <>API offline</>}
        </div>
      </div>
    </header>
  );
}
