import { AppHeader } from "@/components/layout/AppHeader";
import { CityMap } from "@/components/map/CityMap";
import { ImpactPanel } from "@/components/panels/ImpactPanel";
import { LayerPanel } from "@/components/panels/LayerPanel";
import { RoadDetailPanel } from "@/components/panels/RoadDetailPanel";

export default function App() {
  return (
    <div className="app-shell">
      <AppHeader />
      <div className="app-body">
        <CityMap />
        <LayerPanel />
        <div className="panel-column-right">
          <RoadDetailPanel />
          <ImpactPanel />
        </div>
      </div>
    </div>
  );
}
