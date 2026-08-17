import { lazy, Suspense } from "react";
import { MapLibreMap } from "@/components/map/MapLibreMap";
import { CongestionLegend } from "@/components/map/CongestionLegend";
import { useMapStore } from "@/stores/mapStore";
import { useSiraStore } from "@/stores/siraStore";

const CesiumMap = lazy(() => import("@/components/map/CesiumMap"));

export function CityMap() {
  const viewMode = useMapStore((s) => s.viewMode);
  const pulse = useSiraStore((s) => s.pulse);

  return (
    <div className="map-container">
      {viewMode === "orbit" ? (
        <Suspense fallback={<div className="map-loading">Cargando órbita 3D…</div>}>
          <CesiumMap />
        </Suspense>
      ) : (
        <MapLibreMap />
      )}
      {pulse ? <CongestionLegend always /> : <CongestionLegend />}
    </div>
  );
}
