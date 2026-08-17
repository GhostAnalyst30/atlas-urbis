import { create } from "zustand";
import type { BBox, LayerId, Selection, ViewMode } from "@/types/geo";

const DEFAULT_LAYERS: Record<LayerId, boolean> = {
  buildings: true,
  roads: true,
  signals: true,
  vehicles: true,
  traffic: true,
  transit: false,
  cameras: true,
  drones: false,
  sensors: false,
  risk: false,
  zones: false,
  pois: false,
};

interface MapStore {
  viewMode: ViewMode;
  visibleLayers: Record<LayerId, boolean>;
  selection: Selection | null;
  bbox: BBox;
  setViewMode: (mode: ViewMode) => void;
  toggleLayer: (id: LayerId) => void;
  setSelection: (sel: Selection | null) => void;
  setBbox: (bbox: BBox) => void;
}

export const useMapStore = create<MapStore>((set) => ({
  viewMode: "3d",
  visibleLayers: DEFAULT_LAYERS,
  selection: null,
  bbox: { minLon: -75.57, minLat: 10.38, maxLon: -75.5, maxLat: 10.44 },
  setViewMode: (viewMode) => set({ viewMode }),
  toggleLayer: (id) =>
    set((s) => ({
      visibleLayers: { ...s.visibleLayers, [id]: !s.visibleLayers[id] },
    })),
  setSelection: (selection) => set({ selection }),
  setBbox: (bbox) => set({ bbox }),
}));

/** @deprecated use selection */
export const selectedRoadAlias = {
  get: () => useMapStore.getState().selection,
};
