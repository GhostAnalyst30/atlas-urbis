import { useEffect, useRef, useState } from "react";
import {
  Cartesian3,
  Color,
  ColorMaterialProperty,
  ConstantProperty,
  GeoJsonDataSource,
  HeightReference,
  Math as CesiumMath,
  ScreenSpaceEventHandler,
  ScreenSpaceEventType,
  UrlTemplateImageryProvider,
  Viewer,
} from "cesium";
import "cesium/Build/Cesium/Widgets/widgets.css";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { CARTO_DARK_URL } from "@/lib/basemap";
import { congestionColor, useSimulationStore } from "@/stores/simulationStore";
import { useMapStore } from "@/stores/mapStore";
import { useSiraStore } from "@/stores/siraStore";
import type { GeoFeature } from "@/types/geo";
import type { CongestionFeature } from "@/types/simulation";

const ROAD_COLOR = Color.fromCssColorString("#c9a66b").withAlpha(0.9);
const ZONE_FILL = Color.fromCssColorString("#c9a66b").withAlpha(0.08);
const ZONE_OUTLINE = Color.fromCssColorString("#c9a66b").withAlpha(0.45);
const BUILDING_COLOR = Color.fromCssColorString("#8a7358").withAlpha(0.85);
const POI_COLOR = Color.fromCssColorString("#3ecfb2");

function hexToColor(hex: string, alpha = 0.95): Color {
  return Color.fromCssColorString(hex).withAlpha(alpha);
}

export default function CesiumMap() {
  const containerRef = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<Viewer | null>(null);
  const sourcesRef = useRef<Record<string, GeoJsonDataSource>>({});
  const moveTimer = useRef<number | null>(null);
  const { visibleLayers, setSelection, bbox, setBbox } = useMapStore();
  const impactReport = useSimulationStore((s) => s.impactReport);
  const pulse = useSiraStore((s) => s.pulse);
  const [ready, setReady] = useState(false);
  const { data: city } = useQuery({ queryKey: ["city"], queryFn: api.city });

  const { data: layersMeta } = useQuery({ queryKey: ["layers"], queryFn: api.layers });
  const useTiles = layersMeta?.meta.tiles === true;

  const { data: roads } = useQuery({
    queryKey: ["roads-3d", useTiles ? bbox : "all"],
    queryFn: () => api.roads(useTiles ? bbox : undefined, 16),
    enabled: ready && layersMeta != null,
  });
  const { data: zones } = useQuery({ queryKey: ["zones"], queryFn: api.zones, enabled: ready });
  const { data: buildings } = useQuery({
    queryKey: ["buildings-3d", useTiles ? bbox : "all"],
    queryFn: () => api.buildings(useTiles ? bbox : undefined, 16),
    enabled: ready && layersMeta != null,
  });
  const { data: pois } = useQuery({
    queryKey: ["pois"],
    queryFn: () => api.pois(useTiles ? bbox : undefined),
    enabled: ready && layersMeta != null,
  });

  useEffect(() => {
    if (!containerRef.current || viewerRef.current || !city) return;

    const viewer = new Viewer(containerRef.current, {
      animation: false,
      timeline: false,
      baseLayerPicker: false,
      geocoder: false,
      homeButton: false,
      sceneModePicker: false,
      navigationHelpButton: false,
      fullscreenButton: false,
      infoBox: false,
      selectionIndicator: false,
      baseLayer: false,
    });

    viewer.imageryLayers.addImageryProvider(
      new UrlTemplateImageryProvider({
        url: CARTO_DARK_URL,
        credit: "© OSM © CARTO",
        maximumLevel: 19,
      }),
    );
    viewer.scene.backgroundColor = Color.fromCssColorString("#071218");
    viewer.scene.requestRenderMode = true;
    viewer.scene.maximumRenderTimeChange = Infinity;
    viewer.scene.globe.baseColor = Color.fromCssColorString("#071218");
    viewer.scene.fog.enabled = false;

    viewer.camera.setView({
      destination: Cartesian3.fromDegrees(city.center.lon, city.center.lat, city.height),
      orientation: {
        heading: CesiumMath.toRadians(20),
        pitch: CesiumMath.toRadians(-45),
        roll: 0,
      },
    });

    const handler = new ScreenSpaceEventHandler(viewer.scene.canvas);
    handler.setInputAction((movement: ScreenSpaceEventHandler.PositionedEvent) => {
      void (async () => {
        const picked = viewer.scene.pick(movement.position);
        if (!picked?.id?.properties) return;
        const props = picked.id.properties;
        const roadId = props.id?.getValue?.() ?? props.road_id?.getValue?.() ?? props.id;
        if (!roadId) return;
        try {
          const road = await api.road(String(roadId));
          setSelection({
            kind: "road",
            id: road.properties.id,
            name: road.properties.name,
            properties: { ...road.properties },
            geometry: road.geometry,
          });
          viewer.scene.requestRender();
        } catch {
          /* vía no encontrada */
        }
      })();
    }, ScreenSpaceEventType.LEFT_CLICK);

    const syncBbox = () => {
      const rect = viewer.camera.computeViewRectangle();
      if (!rect) return;
      setBbox({
        minLon: CesiumMath.toDegrees(rect.west),
        minLat: CesiumMath.toDegrees(rect.south),
        maxLon: CesiumMath.toDegrees(rect.east),
        maxLat: CesiumMath.toDegrees(rect.north),
      });
    };
    const onMove = () => {
      viewer.scene.requestRender();
      if (moveTimer.current) window.clearTimeout(moveTimer.current);
      moveTimer.current = window.setTimeout(syncBbox, 280);
    };
    viewer.camera.moveEnd.addEventListener(onMove);

    viewerRef.current = viewer;
    setReady(true);
    syncBbox();
    viewer.scene.requestRender();

    return () => {
      if (moveTimer.current) window.clearTimeout(moveTimer.current);
      handler.destroy();
      viewer.destroy();
      viewerRef.current = null;
      sourcesRef.current = {};
      setReady(false);
    };
  }, [setSelection, setBbox, city]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;

    const upsert = async (
      key: string,
      fc: { features: GeoFeature[] } | undefined,
      visible: boolean,
      styler: (ds: GeoJsonDataSource) => void,
    ) => {
      const existing = sourcesRef.current[key];
      const sig = fc?.features?.length
        ? `${key}:${fc.features.length}:${String(fc.features[0]?.properties?.id ?? "")}`
        : `${key}:empty`;
      if (existing) {
        existing.show = visible;
        if (existing.name === sig || !fc?.features?.length) {
          viewer.scene.requestRender();
          return;
        }
        viewer.dataSources.remove(existing, true);
        delete sourcesRef.current[key];
      }
      if (!visible || !fc?.features?.length) {
        viewer.scene.requestRender();
        return;
      }
      const ds = await GeoJsonDataSource.load(fc, { clampToGround: true });
      ds.name = sig;
      styler(ds);
      ds.show = visible;
      viewer.dataSources.add(ds);
      sourcesRef.current[key] = ds;
      viewer.scene.requestRender();
    };

    void upsert("roads", roads, visibleLayers.roads, (ds) => {
      ds.entities.values.forEach((entity) => {
        if (entity.polyline) {
          entity.polyline.width = new ConstantProperty(3);
          entity.polyline.material = new ColorMaterialProperty(ROAD_COLOR);
        }
      });
    });

    void upsert("zones", zones, visibleLayers.zones, (ds) => {
      ds.entities.values.forEach((entity) => {
        if (entity.polygon) {
          entity.polygon.material = new ColorMaterialProperty(ZONE_FILL);
          entity.polygon.outline = new ConstantProperty(true);
          entity.polygon.outlineColor = new ConstantProperty(ZONE_OUTLINE);
        }
      });
    });

    void upsert("buildings", buildings, visibleLayers.buildings, (ds) => {
      ds.entities.values.forEach((entity) => {
        const height =
          entity.properties?.height_m?.getValue?.() ?? entity.properties?.height_m ?? 10;
        if (entity.polygon) {
          entity.polygon.material = new ColorMaterialProperty(BUILDING_COLOR);
          entity.polygon.extrudedHeight = new ConstantProperty(Number(height) || 10);
          entity.polygon.height = new ConstantProperty(0);
          entity.polygon.outline = new ConstantProperty(true);
          entity.polygon.outlineColor = new ConstantProperty(Color.fromCssColorString("#c9a66b"));
        } else if (entity.point) {
          entity.point.pixelSize = new ConstantProperty(12);
          entity.point.color = new ConstantProperty(BUILDING_COLOR);
          entity.point.heightReference = new ConstantProperty(HeightReference.RELATIVE_TO_GROUND);
        }
      });
    });

    void upsert("pois", pois, visibleLayers.pois, (ds) => {
      ds.entities.values.forEach((entity) => {
        if (entity.point) {
          entity.point.pixelSize = new ConstantProperty(10);
          entity.point.color = new ConstantProperty(POI_COLOR);
        }
      });
    });
  }, [roads, zones, buildings, pois, visibleLayers]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;
    const existing = sourcesRef.current["congestion"];
    if (existing) {
      viewer.dataSources.remove(existing, true);
      delete sourcesRef.current["congestion"];
    }
    const scenario = impactReport?.geojson_layers?.[0]?.features as CongestionFeature[] | undefined;
    const features =
      scenario?.length
        ? scenario
        : (pulse?.traffic_layer.features as CongestionFeature[] | undefined);
    if (!features?.length) {
      viewer.scene.requestRender();
      return;
    }
    void GeoJsonDataSource.load({ type: "FeatureCollection", features }, { clampToGround: true }).then((ds) => {
      ds.entities.values.forEach((entity) => {
        const idx =
          entity.properties?.congestion_index?.getValue?.() ?? entity.properties?.congestion_index ?? 0.4;
        if (entity.polyline) {
          entity.polyline.width = new ConstantProperty(Number(idx) >= 0.85 ? 8 : 5);
          entity.polyline.material = new ColorMaterialProperty(hexToColor(congestionColor(Number(idx))));
        }
      });
      viewer.dataSources.add(ds);
      sourcesRef.current["congestion"] = ds;
      viewer.scene.requestRender();
    });
  }, [impactReport, pulse]);

  return (
    <div className="map-container-inner">
      <div ref={containerRef} className="map-container-inner" />
    </div>
  );
}
