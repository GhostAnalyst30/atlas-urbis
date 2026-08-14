-- Atlas Urbis — OSM Cartagena (dual CRS, polígonos, grafo, MVT)
-- Aplicar después de 001_init.sql

-- EPSG:9377 MAGNA-SIRGAS 2018 / Colombia Bogotá zone (si PROJ no lo trae)
INSERT INTO spatial_ref_sys (srid, auth_name, auth_srid, srtext, proj4text)
SELECT
    9377,
    'EPSG',
    9377,
    'PROJCS["MAGNA-SIRGAS 2018 / Colombia Bogota zone",GEOGCS["MAGNA-SIRGAS 2018",DATUM["Marco_Geocentrico_Nacional_de_Referencia_2018",SPHEROID["GRS 1980",6378137,298.257222101]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433,AUTHORITY["EPSG","9122"]],AUTHORITY["EPSG","20046"]],PROJECTION["Transverse_Mercator"],PARAMETER["latitude_of_origin",4],PARAMETER["central_meridian",-74.077507917],PARAMETER["scale_factor",1],PARAMETER["false_easting",5000000],PARAMETER["false_northing",2000000],UNIT["metre",1],AXIS["Northing",NORTH],AXIS["Easting",EAST],AUTHORITY["EPSG","9377"]]',
    '+proj=tmerc +lat_0=4 +lon_0=-74.077507917 +k=1 +x_0=5000000 +y_0=2000000 +ellps=GRS80 +units=m +no_defs'
WHERE NOT EXISTS (SELECT 1 FROM spatial_ref_sys WHERE srid = 9377);

ALTER TABLE roads ALTER COLUMN geom TYPE geometry(Geometry, 4326) USING geom;
ALTER TABLE roads ADD COLUMN IF NOT EXISTS osm_id BIGINT;
ALTER TABLE roads ADD COLUMN IF NOT EXISTS maxspeed INT;
ALTER TABLE roads ADD COLUMN IF NOT EXISTS oneway BOOLEAN DEFAULT FALSE;
ALTER TABLE roads ADD COLUMN IF NOT EXISTS length_m DOUBLE PRECISION;
ALTER TABLE roads ADD COLUMN IF NOT EXISTS u TEXT;
ALTER TABLE roads ADD COLUMN IF NOT EXISTS v TEXT;
ALTER TABLE roads ADD COLUMN IF NOT EXISTS geom_9377 geometry(Geometry, 9377);

ALTER TABLE buildings ALTER COLUMN geom TYPE geometry(Geometry, 4326) USING geom;
ALTER TABLE buildings ADD COLUMN IF NOT EXISTS levels INT;
ALTER TABLE buildings ADD COLUMN IF NOT EXISTS osm_id BIGINT;
ALTER TABLE buildings ADD COLUMN IF NOT EXISTS geom_9377 geometry(Geometry, 9377);

ALTER TABLE zones ALTER COLUMN geom TYPE geometry(Geometry, 4326) USING geom;
ALTER TABLE zones ADD COLUMN IF NOT EXISTS source TEXT;
ALTER TABLE zones ADD COLUMN IF NOT EXISTS geom_9377 geometry(Geometry, 9377);

ALTER TABLE pois ALTER COLUMN geom TYPE geometry(Geometry, 4326) USING geom;
ALTER TABLE pois ADD COLUMN IF NOT EXISTS osm_id BIGINT;
ALTER TABLE pois ADD COLUMN IF NOT EXISTS geom_9377 geometry(Geometry, 9377);

CREATE TABLE IF NOT EXISTS road_nodes (
    id TEXT PRIMARY KEY,
    osm_id BIGINT,
    geom geometry(Point, 4326),
    geom_9377 geometry(Point, 9377)
);

CREATE TABLE IF NOT EXISTS road_edges (
    id TEXT PRIMARY KEY,
    road_id TEXT NOT NULL,
    u TEXT,
    v TEXT,
    key INT DEFAULT 0,
    name TEXT,
    highway TEXT,
    lanes INT,
    maxspeed INT,
    oneway BOOLEAN DEFAULT FALSE,
    length_m DOUBLE PRECISION,
    geom geometry(Geometry, 4326),
    geom_9377 geometry(Geometry, 9377)
);

CREATE INDEX IF NOT EXISTS idx_roads_geom ON roads USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_roads_geom_9377 ON roads USING GIST (geom_9377);
CREATE INDEX IF NOT EXISTS idx_roads_highway ON roads (highway);
CREATE INDEX IF NOT EXISTS idx_buildings_geom ON buildings USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_zones_geom ON zones USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_pois_geom ON pois USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_road_nodes_geom ON road_nodes USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_road_edges_geom ON road_edges USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_road_edges_road_id ON road_edges (road_id);
