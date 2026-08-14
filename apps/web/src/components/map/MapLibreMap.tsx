import { useEffect, useRef } from "react";
import maplibregl, { type GeoJSONSource, type Map as MlMap } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { useQuery } from "@tanstack/react-query";
import { api, tileUrl } from "@/lib/api";
import {
  CARTO_ATTRIBUTION,
  CARTO_DARK_URL,
  CARTAGENA,
  MAPLIBRE_GLYPHS,
} from "@/lib/cartagena";
import { useSimulationStore } from "@/stores/simulationStore";
import { useMapStore } from "@/stores/mapStore";
import type { FeatureCollection, GeoFeature, LayerId, RoadProperties } from "@/types/geo";
import type { CongestionFeature } from "@/types/simulation";

const LAYER_IDS: Record<LayerId, string[]> = {
  roads: ["atlas-roads", "atlas-roads-labels", "selected-road"],
  buildings: ["atlas-buildings-extrusion", "atlas-buildings-fill"],
  zones: ["atlas-zones-fill", "atlas-zones-line"],
  pois: ["atlas-pois"],
};

const EMPTY: GeoJSON.FeatureCollection = { type: "FeatureCollection", features: [] };

function asGeoJSON(data: FeatureCollection | GeoJSON.FeatureCollection | undefined): GeoJSON.GeoJSON {
  return (data ?? EMPTY) as GeoJSON.GeoJSON;
}

function congestionCollection(features: CongestionFeature[]): GeoJSON.FeatureCollection {
  return {
    type: "FeatureCollection",
    features: features.map((f) => ({
      type: "Feature",
      properties: f.properties,
      geometry: { type: "LineString", coordinates: f.geometry.coordinates },
    })),
  };
}

export function MapLibreMap() {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MlMap | null>(null);
  const { visibleLayers, selectedRoad, setSelectedRoad } = useMapStore();
  const impactReport = useSimulationStore((s) => s.impactReport);

  const { data: layersMeta, isFetched } = useQuery({ queryKey: ["layers"], queryFn: api.layers });
  const useTiles = layersMeta?.meta.tiles === true;

  const { data: roads } = useQuery({
    queryKey: ["roads"],
    queryFn: () => api.roads(),
    enabled: isFetched && !useTiles,
  });
  const { data: zones } = useQuery({
    queryKey: ["zones"],
    queryFn: () => api.zones(),
    enabled: isFetched && !useTiles,
  });
  const { data: buildings } = useQuery({
    queryKey: ["buildings"],
    queryFn: () => api.buildings(),
    enabled: isFetched && !useTiles,
  });
  const { data: pois } = useQuery({
    queryKey: ["pois"],
    queryFn: () => api.pois(),
    enabled: isFetched && !useTiles,
  });

  useEffect(() => {
    if (!containerRef.current || mapRef.current || !isFetched) return;

    const tiles = layersMeta?.meta.tiles === true;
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
      center: [CARTAGENA.lon, CARTAGENA.lat],
      zoom: CARTAGENA.zoom,
      pitch: 45,
      maxPitch: 60,
      minZoom: 10,
      maxZoom: 18,
      attributionControl: { compact: true },
    });
    map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), "bottom-right");
    mapRef.current = map;

    const onClick = async (e: maplibregl.MapMouseEvent) => {
      const hit = map.queryRenderedFeatures(e.point, {
        layers: ["atlas-roads", "congestion-line", "selected-road"].filter((id) =>
          map.getLayer(id),
        ),
      });
      const props = hit[0]?.properties;
      const roadId = props?.id ?? props?.road_id;
      if (!roadId) {
        setSelectedRoad(null);
        return;
      }
      try {
        const road = await api.road(String(roadId));
        setSelectedRoad(road as GeoFeature<RoadProperties>);
        const geom = road.geometry;
        if (geom?.type === "LineString" && Array.isArray(geom.coordinates[0])) {
          const coords = geom.coordinates as number[][];
          const mid = coords[Math.floor(coords.length / 2)];
          map.flyTo({ center: [mid[0], mid[1]], zoom: Math.max(map.getZoom(), 16), duration: 600 });
        }
      } catch {
        /* vía no encontrada */
      }
    };

    map.on("load", () => {
      if (tiles) {
        map.addSource("atlas", {
          type: "vector",
          tiles: [tileUrl()],
          minzoom: 10,
          maxzoom: 16,
        });
      } else {
        map.addSource("geo-roads", { type: "geojson", data: EMPTY });
        map.addSource("geo-zones", { type: "geojson", data: EMPTY });
        map.addSource("geo-buildings", { type: "geojson", data: EMPTY });
        map.addSource("geo-pois", { type: "geojson", data: EMPTY });
      }

      map.addSource("congestion", { type: "geojson", data: EMPTY });
      map.addSource("selected-road-src", { type: "geojson", data: EMPTY });

      const roadSource = tiles
        ? { source: "atlas", "source-layer": "roads" }
        : { source: "geo-roads" };
      const zoneSource = tiles
        ? { source: "atlas", "source-layer": "zones" }
        : { source: "geo-zones" };
      const bldSource = tiles
        ? { source: "atlas", "source-layer": "buildings" }
        : { source: "geo-buildings" };
      const poiSource = tiles
        ? { source: "atlas", "source-layer": "pois" }
        : { source: "geo-pois" };

      map.addLayer({
        id: "atlas-zones-fill",
        type: "fill",
        ...zoneSource,
        paint: { "fill-color": "#3b82f6", "fill-opacity": 0.1 },
      });
      map.addLayer({
        id: "atlas-zones-line",
        type: "line",
        ...zoneSource,
        paint: { "line-color": "#3b82f6", "line-width": 1.2, "line-opacity": 0.5 },
      });
      map.addLayer({
        id: "atlas-buildings-fill",
        type: "fill",
        ...bldSource,
        paint: { "fill-color": "#475569", "fill-opacity": 0.45 },
        maxzoom: 15,
      });
      map.addLayer({
        id: "atlas-buildings-extrusion",
        type: "fill-extrusion",
        ...bldSource,
        minzoom: 15,
        paint: {
          "fill-extrusion-color": "#64748b",
          "fill-extrusion-height": ["coalesce", ["get", "height_m"], 10],
          "fill-extrusion-base": 0,
          "fill-extrusion-opacity": 0.82,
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
            "motorway",
            "#93c5fd",
            "trunk",
            "#93c5fd",
            "primary",
            "#60a5fa",
            "secondary",
            "#38bdf8",
            "#94a3b8",
          ],
          "line-width": [
            "interpolate",
            ["linear"],
            ["zoom"],
            11,
            ["match", ["get", "highway"], "motorway", 1.6, "primary", 1.4, 0.7],
            16,
            ["match", ["get", "highway"], "motorway", 5, "primary", 4, 1.8],
          ],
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
        paint: {
          "text-color": "#e2e8f0",
          "text-halo-color": "#0a0a0a",
          "text-halo-width": 1.2,
        },
      });
      map.addLayer({
        id: "congestion-line",
        type: "line",
        source: "congestion",
        layout: { "line-cap": "round", "line-join": "round" },
        paint: {
          "line-color": [
            "interpolate",
            ["linear"],
            ["get", "congestion_index"],
            0.4,
            "#3b82f6",
            0.6,
            "#eab308",
            0.85,
            "#ef4444",
          ],
          "line-width": 5,
          "line-opacity": 0.92,
        },
      });
      map.addLayer({
        id: "selected-road",
        type: "line",
        source: "selected-road-src",
        paint: { "line-color": "#22c55e", "line-width": 6 },
      });
      map.addLayer({
        id: "atlas-pois",
        type: "circle",
        ...poiSource,
        paint: {
          "circle-radius": 5,
          "circle-color": "#3b82f6",
          "circle-stroke-width": 1,
          "circle-stroke-color": "#f8fafc",
        },
      });

      map.on("click", onClick);
      map.on("mouseenter", "atlas-roads", () => {
        map.getCanvas().style.cursor = "pointer";
      });
      map.on("mouseleave", "atlas-roads", () => {
        map.getCanvas().style.cursor = "";
      });
    });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [isFetched, setSelectedRoad, useTiles]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map?.isStyleLoaded()) return;
    (Object.keys(LAYER_IDS) as LayerId[]).forEach((id) => {
      const vis = visibleLayers[id] ? "visible" : "none";
      LAYER_IDS[id].forEach((layerId) => {
        if (map.getLayer(layerId)) {
          map.setLayoutProperty(layerId, "visibility", vis);
        }
      });
    });
  }, [visibleLayers, isFetched]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map?.isStyleLoaded() || useTiles) return;
    const set = (id: string, data: FeatureCollection | undefined) => {
      const src = map.getSource(id) as GeoJSONSource | undefined;
      src?.setData(asGeoJSON(data));
    };
    set("geo-roads", roads);
    set("geo-zones", zones);
    set("geo-buildings", buildings);
    set("geo-pois", pois);
  }, [roads, zones, buildings, pois, useTiles, isFetched]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map?.isStyleLoaded()) return;
    const src = map.getSource("congestion") as GeoJSONSource | undefined;
    const features = (impactReport?.geojson_layers?.[0]?.features ?? []) as CongestionFeature[];
    src?.setData(congestionCollection(features));
  }, [impactReport, isFetched]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map?.isStyleLoaded()) return;
    const src = map.getSource("selected-road-src") as GeoJSONSource | undefined;
    if (!selectedRoad) {
      src?.setData(EMPTY);
      return;
    }
    src?.setData({ type: "FeatureCollection", features: [selectedRoad as GeoJSON.Feature] });
  }, [selectedRoad, isFetched]);

  return <div ref={containerRef} className="map-container-inner" />;
}
