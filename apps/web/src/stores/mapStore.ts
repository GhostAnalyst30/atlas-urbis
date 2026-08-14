import { create } from "zustand";
import { CARTAGENA_BOUNDS } from "@/lib/cartagena";
import type { BBox, GeoFeature, LayerId, RoadProperties, ViewMode } from "@/types/geo";

interface MapStore {
  viewMode: ViewMode;
  visibleLayers: Record<LayerId, boolean>;
  selectedRoad: GeoFeature<RoadProperties> | null;
  bbox: BBox;
  setViewMode: (mode: ViewMode) => void;
  toggleLayer: (id: LayerId) => void;
  setSelectedRoad: (road: GeoFeature<RoadProperties> | null) => void;
  setBbox: (bbox: BBox) => void;
}

export const useMapStore = create<MapStore>((set) => ({
  viewMode: "2d",
  visibleLayers: {
    roads: true,
    buildings: true,
    zones: true,
    pois: false,
  },
  selectedRoad: null,
  bbox: CARTAGENA_BOUNDS,
  setViewMode: (viewMode) => set({ viewMode }),
  toggleLayer: (id) =>
    set((s) => ({
      visibleLayers: { ...s.visibleLayers, [id]: !s.visibleLayers[id] },
    })),
  setSelectedRoad: (road) => set({ selectedRoad: road }),
  setBbox: (bbox) => set({ bbox }),
}));
