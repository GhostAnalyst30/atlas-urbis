import { useEffect, useRef } from "react";
import {
  Cartesian3,
  Color,
  ConstantProperty,
  Ion,
  Viewer,
  ScreenSpaceEventHandler,
  ScreenSpaceEventType,
  GeoJsonDataSource,
  HeightReference,
  Math as CesiumMath,
} from "cesium";
import "cesium/Build/Cesium/Widgets/widgets.css";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useMapStore } from "@/stores/mapStore";
import type { GeoFeature, RoadProperties } from "@/types/geo";

const CARTAGENA = { lon: -75.5144, lat: 10.391, height: 12000 };

const ROAD_COLOR = Color.fromCssColorString("#E61919").withAlpha(0.85);
const ROAD_SELECTED = Color.fromCssColorString("#4AF626").withAlpha(1);
const ZONE_FILL = Color.fromCssColorString("#EAEAEA").withAlpha(0.08);
const ZONE_OUTLINE = Color.fromCssColorString("#2A2A2A");
const BUILDING_COLOR = Color.fromCssColorString("#8A8A8A").withAlpha(0.7);
const POI_COLOR = Color.fromCssColorString("#E61919");

export function CesiumMap() {
  const containerRef = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<Viewer | null>(null);
  const sourcesRef = useRef<Record<string, GeoJsonDataSource>>({});
  const { visibleLayers, selectedRoad, setSelectedRoad } = useMapStore();

  const { data: roads } = useQuery({ queryKey: ["roads"], queryFn: api.roads });
  const { data: zones } = useQuery({ queryKey: ["zones"], queryFn: api.zones });
  const { data: buildings } = useQuery({ queryKey: ["buildings"], queryFn: api.buildings });
  const { data: pois } = useQuery({ queryKey: ["pois"], queryFn: api.pois });

  useEffect(() => {
    const token = import.meta.env.VITE_CESIUM_ION_TOKEN;
    if (token) Ion.defaultAccessToken = token;

    if (!containerRef.current || viewerRef.current) return;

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
    });

    viewer.scene.backgroundColor = Color.fromCssColorString("#0A0A0A");
    viewer.camera.setView({
      destination: Cartesian3.fromDegrees(CARTAGENA.lon, CARTAGENA.lat, CARTAGENA.height),
      orientation: {
        heading: CesiumMath.toRadians(0),
        pitch: CesiumMath.toRadians(-45),
        roll: 0,
      },
    });

    const handler = new ScreenSpaceEventHandler(viewer.scene.canvas);
    handler.setInputAction(async (movement: { position: { x: number; y: number } }) => {
      const picked = viewer.scene.pick(movement.position);
      if (!picked?.id?.properties) return;
      const props = picked.id.properties;
      const roadId = props.id?.getValue?.() ?? props.id;
      if (roadId) {
        try {
          const road = await api.road(String(roadId));
          setSelectedRoad(road as GeoFeature<RoadProperties>);
        } catch {
          /* vía no encontrada */
        }
      }
    }, ScreenSpaceEventType.LEFT_CLICK);

    viewerRef.current = viewer;

    return () => {
      handler.destroy();
      viewer.destroy();
      viewerRef.current = null;
      sourcesRef.current = {};
    };
  }, [setSelectedRoad]);

  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer) return;

    const removeLayer = (key: string) => {
      const existing = sourcesRef.current[key];
      if (existing) {
        viewer.dataSources.remove(existing, true);
        delete sourcesRef.current[key];
      }
    };

    const addGeoJson = async (
      key: string,
      fc: { features: GeoFeature[] } | undefined,
      visible: boolean,
      styler: (ds: GeoJsonDataSource) => void,
    ) => {
      removeLayer(key);
      if (!visible || !fc?.features?.length) return;
      const ds = await GeoJsonDataSource.load(fc, { clampToGround: true });
      styler(ds);
      viewer.dataSources.add(ds);
      sourcesRef.current[key] = ds;
    };

    void addGeoJson("roads", roads, visibleLayers.roads, (ds) => {
      ds.entities.values.forEach((entity) => {
        if (entity.polyline) {
          entity.polyline.width = new ConstantProperty(4);
          entity.polyline.material = ROAD_COLOR;
        }
      });
    });

    void addGeoJson("zones", zones, visibleLayers.zones, (ds) => {
      ds.entities.values.forEach((entity) => {
        if (entity.polygon) {
          entity.polygon.material = ZONE_FILL;
          entity.polygon.outline = new ConstantProperty(true);
          entity.polygon.outlineColor = ZONE_OUTLINE;
        }
      });
    });

    void addGeoJson("buildings", buildings, visibleLayers.buildings, (ds) => {
      ds.entities.values.forEach((entity) => {
        if (entity.point) {
          entity.point.pixelSize = new ConstantProperty(12);
          entity.point.color = BUILDING_COLOR;
          entity.point.heightReference = new ConstantProperty(
            HeightReference.RELATIVE_TO_GROUND,
          );
        }
      });
    });

    void addGeoJson("pois", pois, visibleLayers.pois, (ds) => {
      ds.entities.values.forEach((entity) => {
        if (entity.point) {
          entity.point.pixelSize = new ConstantProperty(10);
          entity.point.color = POI_COLOR;
          entity.point.outlineWidth = new ConstantProperty(1);
          entity.point.outlineColor = Color.WHITE;
        }
      });
    });
  }, [roads, zones, buildings, pois, visibleLayers]);

  useEffect(() => {
    const ds = sourcesRef.current["roads"];
    if (!ds) return;
    const selId = selectedRoad?.properties?.id;
    ds.entities.values.forEach((entity) => {
      const id = entity.properties?.id?.getValue?.() ?? entity.properties?.id;
      if (entity.polyline) {
        entity.polyline.material = id === selId ? ROAD_SELECTED : ROAD_COLOR;
        entity.polyline.width = new ConstantProperty(id === selId ? 6 : 4);
      }
    });
  }, [selectedRoad]);

  return <div ref={containerRef} className="map-container" />;
}
