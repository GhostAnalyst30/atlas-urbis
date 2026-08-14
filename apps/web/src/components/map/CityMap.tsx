import { lazy, Suspense } from "react";
import { MapLibreMap } from "@/components/map/MapLibreMap";
import { CongestionLegend } from "@/components/map/CongestionLegend";
import { useMapStore } from "@/stores/mapStore";

const CesiumMap = lazy(() => import("@/components/map/CesiumMap"));

export function CityMap() {
  const viewMode = useMapStore((s) => s.viewMode);

  return (
    <div className="map-container">
      {viewMode === "2d" ? (
        <MapLibreMap />
      ) : (
        <Suspense fallback={<div className="map-loading">Cargando vista 3D…</div>}>
          <CesiumMap />
        </Suspense>
      )}
      <CongestionLegend />
    </div>
  );
}
