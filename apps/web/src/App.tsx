import { useQuery } from "@tanstack/react-query";
import { AppHeader } from "@/components/layout/AppHeader";
import { Dashboard } from "@/components/layout/Dashboard";
import { CityMap } from "@/components/map/CityMap";
import { AtlasAI } from "@/components/panels/AtlasAI";
import { LayerPanel } from "@/components/panels/LayerPanel";
import { SelectionPanel } from "@/components/panels/SelectionPanel";
import { SiraPanel } from "@/components/panels/SiraPanel";
import { WhatIfPanel } from "@/components/panels/WhatIfPanel";
import { api } from "@/lib/api";
import { useSiraStore } from "@/stores/siraStore";

export default function App() {
  const setPulse = useSiraStore((s) => s.setPulse);
  useQuery({
    queryKey: ["sira-pulse"],
    queryFn: async () => {
      const pulse = await api.siraPulse();
      setPulse(pulse);
      return pulse;
    },
    refetchInterval: 2000,
  });

  return (
    <div className="app-shell">
      <AppHeader />
      <Dashboard />
      <div className="app-body">
        <CityMap />
        <LayerPanel />
        <div className="panel-column-right">
          <SelectionPanel />
          <WhatIfPanel />
        </div>
        <SiraPanel />
        <AtlasAI />
      </div>
    </div>
  );
}
