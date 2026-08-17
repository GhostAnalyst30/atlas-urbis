import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useSiraStore } from "@/stores/siraStore";

export function SiraPanel() {
  const pulse = useSiraStore((s) => s.pulse);
  const setPulse = useSiraStore((s) => s.setPulse);
  const selectedCameraId = useSiraStore((s) => s.selectedCameraId);
  const setSelectedCameraId = useSiraStore((s) => s.setSelectedCameraId);
  const { data: caps } = useQuery({ queryKey: ["sira-caps"], queryFn: api.siraCapabilities });
  const { data: city } = useQuery({ queryKey: ["city"], queryFn: api.city });
  const { data: series } = useQuery({
    queryKey: ["sira-series"],
    queryFn: () => api.siraSeries(12),
  });

  const totals = pulse?.totals ?? {};
  const cam = pulse?.observations.find((o) => o.camera_id === selectedCameraId) ?? pulse?.observations[0];

  return (
    <aside className="panel sira-rail">
      <div className="panel-header">SIRA — Mobility Intelligence</div>
      <div className="panel-body">
        <div className="stat-grid">
          <div className="stat-box">
            <span className="dash-label">Vehículos</span>
            <b>{Number(totals.vehicles ?? 0)}</b>
          </div>
          <div className="stat-box">
            <span className="dash-label">Motos</span>
            <b>{Number(totals.motorcycle ?? 0)}</b>
          </div>
          <div className="stat-box">
            <span className="dash-label">Buses</span>
            <b>{Number(totals.bus ?? 0)}</b>
          </div>
          <div className="stat-box">
            <span className="dash-label">Camiones</span>
            <b>{Number(totals.truck ?? 0)}</b>
          </div>
        </div>
        <p className="empty-state" style={{ marginTop: 10 }}>
          Velocidad media {Number(totals.mean_speed_kmh ?? 0)} km/h · densidad {String(totals.density ?? "—")} ·
          congestión {Math.round(Number(totals.congestion ?? 0) * 100)}% · fuente {pulse?.source ?? "—"}
        </p>
        <hr className="divider" />
        <p className="dash-label">Cámaras</p>
        <div className="chip-row">
          {(city?.sira.cameras ?? []).map((c) => (
            <button
              key={c.id}
              type="button"
              className={selectedCameraId === c.id ? "active" : ""}
              onClick={() => setSelectedCameraId(c.id)}
            >
              {c.name}
            </button>
          ))}
        </div>
        {cam ? (
          <p className="empty-state">
            {cam.camera_id}: {cam.vehicles_per_minute} veh/min · {cam.mean_speed_kmh ?? "—"} km/h · heading{" "}
            {cam.dominant_heading ?? "—"}
          </p>
        ) : null}
        {series?.points ? (
          <p className="empty-state">
            Serie 12 h · último punto congestión{" "}
            {Math.round(Number(series.points.at(-1)?.congestion ?? 0) * 100)}%
          </p>
        ) : null}
        <hr className="divider" />
        <label className="empty-state">
          CSV
          <input
            type="file"
            accept=".csv,text/csv"
            style={{ display: "block", marginTop: 6 }}
            onChange={async (e) => {
              const file = e.target.files?.[0];
              if (!file) return;
              const res = await api.siraCsv(file);
              setPulse(res.pulse);
            }}
          />
        </label>
        <label className="empty-state" style={{ marginTop: 8, display: "block" }}>
          Video {caps?.video ? "" : "(requiere extra sira-cv)"}
          <input
            type="file"
            accept="video/*"
            disabled={!caps?.video}
            style={{ display: "block", marginTop: 6 }}
            onChange={async (e) => {
              const file = e.target.files?.[0];
              if (!file) return;
              try {
                const res = await api.siraVideo(file, selectedCameraId ?? undefined);
                setPulse(res.pulse);
              } catch (err) {
                alert(err instanceof Error ? err.message : "Video no procesado");
              }
            }}
          />
        </label>
      </div>
    </aside>
  );
}
