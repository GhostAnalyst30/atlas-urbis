import { create } from "zustand";
import type { LayerId } from "@/types/geo";
import type { GeoFeature, RoadProperties } from "@/types/geo";

interface MapStore {
  visibleLayers: Record<LayerId, boolean>;
  selectedRoad: GeoFeature<RoadProperties> | null;
  toggleLayer: (id: LayerId) => void;
  setSelectedRoad: (road: GeoFeature<RoadProperties> | null) => void;
}

export const useMapStore = create<MapStore>((set) => ({
  visibleLayers: {
    roads: true,
    buildings: true,
    zones: true,
    pois: false,
  },
  selectedRoad: null,
  toggleLayer: (id) =>
    set((s) => ({
      visibleLayers: { ...s.visibleLayers, [id]: !s.visibleLayers[id] },
    })),
  setSelectedRoad: (road) => set({ selectedRoad: road }),
}));
