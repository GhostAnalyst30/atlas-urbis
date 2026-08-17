import { create } from "zustand";
import type { SiraPulse } from "@/types/sira";

interface SiraStore {
  pulse: SiraPulse | null;
  clock: string | null;
  selectedCameraId: string | null;
  aiOpen: boolean;
  setPulse: (pulse: SiraPulse | null) => void;
  setClock: (clock: string | null) => void;
  setSelectedCameraId: (id: string | null) => void;
  setAiOpen: (open: boolean) => void;
}

export const useSiraStore = create<SiraStore>((set) => ({
  pulse: null,
  clock: null,
  selectedCameraId: null,
  aiOpen: false,
  setPulse: (pulse) => set({ pulse }),
  setClock: (clock) => set({ clock }),
  setSelectedCameraId: (selectedCameraId) => set({ selectedCameraId }),
  setAiOpen: (aiOpen) => set({ aiOpen }),
}));
