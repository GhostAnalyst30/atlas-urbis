import { useEffect, useRef } from "react";
import maplibregl, { type GeoJSONSource, type Map as MlMap } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { useQuery } from "@tanstack/react-query";
import { api, tileUrl } from "@/lib/api";
import { BUILDING_COLORS, CARTO_ATTRIBUTION, CARTO_DARK_URL, MAPLIBRE_GLYPHS, VEHICLE_COLORS } from "@/lib/basemap";
import { useSimulationStore } from "@/stores/simulationStore";
import { useMapStore } from "@/stores/mapStore";
import { useSiraStore } from "@/stores/siraStore";
import type { FeatureCollection, LayerId } from "@/types/geo";

const EMPTY: GeoJSON.FeatureCollection = { type: "FeatureCollection", features: [] };

function asGeoJSON(data: FeatureCollection | GeoJSON.FeatureCollection | undefined): GeoJSON.GeoJSON {
  return (data ?? EMPTY) as GeoJSON.GeoJSON;
}

export function MapLibreMap() {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MlMap | null>(null);
  const viewMode = useMapStore((s) => s.viewMode);
  const { visibleLayers, setSelection } = useMapStore();
  const impactReport = useSimulationStore((s) => s.impactReport);
  const showScenario = useSimulationStore((s) => s.showScenario);
  const pulse = useSiraStore((s) => s.pulse);

  const { data: city } = useQuery({ queryKey: ["city"], queryFn: api.city });
  const { data: layersMeta, isFetched } = useQuery({ queryKey: ["layers"], queryFn: api.layers });
  const useTiles = layersMeta?.meta.tiles === true;

  const { data: roads } = useQuery({
    queryKey: ["roads"],
    queryFn: () => api.roads(),
    enabled: isFetched && !useTiles,
  });
  const { data: zones } = useQuery({ queryKey: ["zones"], queryFn: api.zones, enabled: isFetched && !useTiles });
  const { data: buildings } = useQuery({
    queryKey: ["buildings"],
    queryFn: () => api.buildings(),
    enabled: isFetched && !useTiles,
  });
  const { data: pois } = useQuery({ queryKey: ["pois"], queryFn: api.pois, enabled: isFetched && !useTiles });
  const { data: cameras } = useQuery({ queryKey: ["cameras"], queryFn: api.cameras, enabled: isFetched });

  useEffect(() => {
    if (!containerRef.current || mapRef.current || !isFetched || !city) return;

    const tiles = layersMeta?.meta.tiles === true;
    const pitch = viewMode === "2d" ? 0 : city.pitch;
    const map = new maplibregl.Map({
      container: containerRef.current,
      style: {
        version: 8,
        glyphs: MAPLIBRE_GLYPHS,
        sources: {
          carto: {
            type: "raster",
            tiles: [CARTO_DARK_URL],
            tileSize: 256,
            attribution: CARTO_ATTRIBUTION,
          },
        },
        layers: [{ id: "carto", type: "raster", source: "carto" }],
      },
      center: [city.center.lon, city.center.lat],
      zoom: city.zoom,
      pitch,
      bearing: -18,
      maxPitch: 72,
      minZoom: 10,
      maxZoom: 18,
      attributionControl: { compact: true },
    });
    map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), "bottom-right");
    mapRef.current = map;

    map.on("load", () => {
      if (tiles) {
        map.addSource("atlas", { type: "vector", tiles: [tileUrl()], minzoom: 10, maxzoom: 16 });
      } else {
        map.addSource("geo-roads", { type: "geojson", data: EMPTY });
        map.addSource("geo-zones", { type: "geojson", data: EMPTY });
        map.addSource("geo-buildings", { type: "geojson", data: EMPTY });
        map.addSource("geo-pois", { type: "geojson", data: EMPTY });
      }
      map.addSource("traffic", { type: "geojson", data: EMPTY });
      map.addSource("vehicles", { type: "geojson", data: EMPTY });
      map.addSource("signals", { type: "geojson", data: EMPTY });
      map.addSource("cameras", { type: "geojson", data: EMPTY });
      map.addSource("selected-road-src", { type: "geojson", data: EMPTY });

      const roadSource = tiles ? { source: "atlas", "source-layer": "roads" } : { source: "geo-roads" };
      const zoneSource = tiles ? { source: "atlas", "source-layer": "zones" } : { source: "geo-zones" };
      const bldSource = tiles ? { source: "atlas", "source-layer": "buildings" } : { source: "geo-buildings" };
      const poiSource = tiles ? { source: "atlas", "source-layer": "pois" } : { source: "geo-pois" };

      map.addLayer({
        id: "atlas-zones-fill",
        type: "fill",
        ...zoneSource,
        paint: { "fill-color": "#c9a66b", "fill-opacity": 0.08 },
      });
      map.addLayer({
        id: "atlas-zones-line",
        type: "line",
        ...zoneSource,
        paint: { "line-color": "#c9a66b", "line-width": 1, "line-opacity": 0.45 },
      });
      map.addLayer({
        id: "atlas-buildings-fill",
        type: "fill",
        ...bldSource,
        paint: { "fill-color": "#475569", "fill-opacity": 0.4 },
        maxzoom: 14,
      });
      map.addLayer({
        id: "atlas-buildings-extrusion",
        type: "fill-extrusion",
        ...bldSource,
        minzoom: 13,
        paint: {
          "fill-extrusion-color": [
            "match",
            ["coalesce", ["get", "building_type"], "residencial"],
            "comercial",
            BUILDING_COLORS.comercial,
            "industrial",
            BUILDING_COLORS.industrial,
            "institucional",
            BUILDING_COLORS.institucional,
            "educativo",
            BUILDING_COLORS.educativo,
            "hospital",
            BUILDING_COLORS.hospital,
            "turístico",
            BUILDING_COLORS.turístico,
            BUILDING_COLORS.residencial,
          ],
          "fill-extrusion-height": ["coalesce", ["get", "height_m"], 10],
          "fill-extrusion-base": 0,
          "fill-extrusion-opacity": 0.88,
        },
      });
      map.addLayer({
        id: "atlas-roads",
        type: "line",
        ...roadSource,
        layout: { "line-cap": "round", "line-join": "round" },
        paint: {
          "line-color": [
            "match",
            ["get", "highway"],
            "primary",
            "#c9a66b",
            "secondary",
            "#8b9aa6",
            "#5c6b75",
          ],
          "line-width": ["interpolate", ["linear"], ["zoom"], 11, 1.1, 16, 4],
        },
      });
      map.addLayer({
        id: "atlas-roads-labels",
        type: "symbol",
        ...roadSource,
        minzoom: 15,
        layout: {
          "symbol-placement": "line",
          "text-field": ["get", "name"],
          "text-size": 11,
          "text-font": ["Open Sans Regular", "Arial Unicode MS Regular"],
        },
        paint: { "text-color": "#e8e4d9", "text-halo-color": "#071218", "text-halo-width": 1.2 },
      });
      map.addLayer({
        id: "traffic-line",
        type: "line",
        source: "traffic",
        layout: { "line-cap": "round", "line-join": "round" },
        paint: {
          "line-color": [
            "interpolate",
            ["linear"],
            ["get", "congestion_index"],
            0.3,
            "#3ecfb2",
            0.5,
            "#c9a66b",
            0.7,
            "#e3b341",
            0.85,
            "#e85d4c",
          ],
          "line-width": 5.5,
          "line-opacity": 0.92,
        },
      });
      map.addLayer({
        id: "vehicles-dots",
        type: "circle",
        source: "vehicles",
        paint: {
          "circle-radius": ["match", ["get", "cls"], "bus", 5, "truck", 5, "motorcycle", 2.4, 3.4],
          "circle-color": [
            "match",
            ["get", "cls"],
            "motorcycle",
            VEHICLE_COLORS.motorcycle,
            "bus",
            VEHICLE_COLORS.bus,
            "truck",
            VEHICLE_COLORS.truck,
            VEHICLE_COLORS.car,
          ],
          "circle-stroke-width": 0.6,
          "circle-stroke-color": "#071218",
        },
      });
      map.addLayer({
        id: "signals-dots",
        type: "circle",
        source: "signals",
        paint: {
          "circle-radius": 4.5,
          "circle-color": [
            "match",
            ["get", "state"],
            "red",
            "#e85d4c",
            "yellow",
            "#e3b341",
            "#3ecfb2",
          ],
          "circle-stroke-width": 1,
          "circle-stroke-color": "#e8e4d9",
        },
      });
      map.addLayer({
        id: "cameras-dots",
        type: "circle",
        source: "cameras",
        paint: {
          "circle-radius": 5,
          "circle-color": "#c9a66b",
          "circle-stroke-width": 1,
          "circle-stroke-color": "#071218",
        },
      });
      map.addLayer({
        id: "atlas-pois",
        type: "circle",
        ...poiSource,
        paint: {
          "circle-radius": 4,
          "circle-color": "#8b9aa6",
          "circle-stroke-width": 1,
          "circle-stroke-color": "#e8e4d9",
        },
      });

      const pick = async (e: maplibregl.MapMouseEvent) => {
        const layers = ["atlas-roads", "traffic-line", "vehicles-dots", "signals-dots", "cameras-dots", "atlas-buildings-extrusion"].filter(
          (id) => map.getLayer(id),
        );
        const hit = map.queryRenderedFeatures(e.point, { layers });
        const f = hit[0];
        if (!f) {
          setSelection(null);
          return;
        }
        const props = (f.properties ?? {}) as Record<string, unknown>;
        if (f.layer.id === "vehicles-dots") {
          setSelection({
            kind: "vehicle",
            id: String(props.id),
            name: String(props.cls ?? "vehículo"),
            properties: props,
          });
          return;
        }
        if (f.layer.id === "signals-dots") {
          setSelection({
            kind: "intersection",
            id: String(props.id),
            name: `Intersección ${props.id}`,
            properties: props,
          });
          return;
        }
        if (f.layer.id === "cameras-dots") {
          setSelection({
            kind: "camera",
            id: String(props.id),
            name: String(props.name ?? props.id),
            properties: props,
          });
          return;
        }
        if (f.layer.id.includes("building")) {
          setSelection({
            kind: "building",
            id: String(props.id),
            name: String(props.name ?? "Edificio"),
            properties: props,
          });
          return;
        }
        const roadId = String(props.id ?? props.road_id ?? "");
        if (!roadId) return;
        try {
          const road = await api.road(roadId);
          setSelection({
            kind: "road",
            id: road.properties.id,
            name: road.properties.name,
            properties: { ...road.properties },
            geometry: road.geometry,
          });
        } catch {
          setSelection({
            kind: "road",
            id: roadId,
            name: String(props.name ?? roadId),
            properties: props,
          });
        }
      };
      map.on("click", pick);
    });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [isFetched, city, setSelection, layersMeta?.meta.tiles]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !city) return;
    map.easeTo({ pitch: viewMode === "2d" ? 0 : city.pitch, duration: 500 });
  }, [viewMode, city]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map?.isStyleLoaded()) return;
    const vis = (on: boolean) => (on ? "visible" : "none");
    const apply = (ids: string[], layer: LayerId) => {
      ids.forEach((id) => {
        if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", vis(visibleLayers[layer]));
      });
    };
    apply(["atlas-roads", "atlas-roads-labels"], "roads");
    apply(["atlas-buildings-extrusion", "atlas-buildings-fill"], "buildings");
    apply(["atlas-zones-fill", "atlas-zones-line"], "zones");
    apply(["atlas-pois"], "pois");
    apply(["traffic-line"], "traffic");
    apply(["vehicles-dots"], "vehicles");
    apply(["signals-dots"], "signals");
    apply(["cameras-dots"], "cameras");
  }, [visibleLayers, isFetched, pulse]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map?.isStyleLoaded() || useTiles) return;
    const set = (id: string, data: FeatureCollection | undefined) => {
      (map.getSource(id) as GeoJSONSource | undefined)?.setData(asGeoJSON(data));
    };
    set("geo-roads", roads);
    set("geo-zones", zones);
    set("geo-buildings", buildings);
    set("geo-pois", pois);
  }, [roads, zones, buildings, pois, useTiles, isFetched]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map?.isStyleLoaded()) return;
    const trafficSrc = map.getSource("traffic") as GeoJSONSource | undefined;
    const scenario = impactReport?.geojson_layers?.[0];
    if (showScenario && scenario?.features?.length) {
      trafficSrc?.setData({
        type: "FeatureCollection",
        features: scenario.features.map((f) => ({
          type: "Feature" as const,
          properties: f.properties,
          geometry: f.geometry,
        })),
      });
    } else if (pulse?.traffic_layer?.features) {
      trafficSrc?.setData(pulse.traffic_layer as GeoJSON.FeatureCollection);
    } else {
      trafficSrc?.setData(EMPTY);
    }

    const vSrc = map.getSource("vehicles") as GeoJSONSource | undefined;
    vSrc?.setData({
      type: "FeatureCollection",
      features: (pulse?.vehicles ?? []).map((v) => ({
        type: "Feature" as const,
        properties: { id: v.id, cls: v.cls, road_id: v.road_id, speed_kmh: v.speed_kmh },
        geometry: { type: "Point" as const, coordinates: [v.lon, v.lat] },
      })),
    });

    const sSrc = map.getSource("signals") as GeoJSONSource | undefined;
    sSrc?.setData({
      type: "FeatureCollection",
      features: (pulse?.signals ?? []).map((s) => ({
        type: "Feature" as const,
        properties: { id: s.id, state: s.state, intersection_id: s.intersection_id },
        geometry: { type: "Point" as const, coordinates: [s.lon, s.lat] },
      })),
    });

    const cSrc = map.getSource("cameras") as GeoJSONSource | undefined;
    cSrc?.setData(asGeoJSON(cameras));
  }, [pulse, impactReport, showScenario, cameras, isFetched]);

  return <div ref={containerRef} className="map-container-inner" />;
}
