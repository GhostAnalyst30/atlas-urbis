import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";

export function AppHeader() {
  const { data: health, isError } = useQuery({
    queryKey: ["health"],
    queryFn: api.health,
    refetchInterval: 30_000,
  });

  const online = !isError && health?.status === "ok";

  return (
    <header className="app-header">
      <div>
        <h1>ATLAS URBIS</h1>
        <p className="meta">GEMELO DIGITAL — CARTAGENA DE INDIAS</p>
      </div>
      <div className="meta">
        <span className={`status-dot ${online ? "" : "offline"}`} />
        {online ? (
          <>
            API {health?.data_mode} · {health?.crs}
          </>
        ) : (
          <>API OFFLINE — ejecuta make dev-api</>
        )}
      </div>
    </header>
  );
}
