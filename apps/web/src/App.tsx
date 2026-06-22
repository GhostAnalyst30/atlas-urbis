import { AppHeader } from "@/components/layout/AppHeader";
import { CesiumMap } from "@/components/map/CesiumMap";
import { LayerPanel } from "@/components/panels/LayerPanel";
import { RoadDetailPanel } from "@/components/panels/RoadDetailPanel";

export default function App() {
  return (
    <div className="app-shell">
      <AppHeader />
      <div className="app-body">
        <LayerPanel />
        <CesiumMap />
        <RoadDetailPanel />
      </div>
    </div>
  );
}
