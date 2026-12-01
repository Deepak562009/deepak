-- BhuvanRakshak AI - Production PostgreSQL + PostGIS Schema
-- Enables spatial geometry columns and GIST indexing for flood boundaries,
-- NavIC/GNSS coordinates, risk zones, and emergency facilities.

CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(64) UNIQUE NOT NULL,
    full_name VARCHAR(128) NOT NULL,
    role VARCHAR(32) NOT NULL DEFAULT 'operator',
    organization VARCHAR(128) NOT NULL DEFAULT 'NDMA Command Cell',
    password_hash VARCHAR(256) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS disaster_events (
    id SERIAL PRIMARY KEY,
    event_code VARCHAR(64) UNIQUE NOT NULL,
    title VARCHAR(200) NOT NULL,
    disaster_type VARCHAR(32) NOT NULL DEFAULT 'flood',
    state_name VARCHAR(64) NOT NULL,
    district_name VARCHAR(64) NOT NULL,
    center_point GEOMETRY(Point, 4326) NOT NULL,
    extent_geom GEOMETRY(Polygon, 4326),
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    data_origin VARCHAR(48) NOT NULL DEFAULT 'sample_demonstration',
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_disaster_events_geom ON disaster_events USING GIST (extent_geom);

CREATE TABLE IF NOT EXISTS satellite_datasets (
    id SERIAL PRIMARY KEY,
    event_id INTEGER REFERENCES disaster_events(id),
    source_name VARCHAR(128) NOT NULL,
    layer_name VARCHAR(128) NOT NULL,
    service_url VARCHAR(512) NOT NULL,
    dataset_kind VARCHAR(48) NOT NULL,
    acquisition_date VARCHAR(32) NOT NULL,
    extent_geom GEOMETRY(Polygon, 4326) NOT NULL,
    crs VARCHAR(32) NOT NULL DEFAULT 'EPSG:4326',
    requires_auth BOOLEAN NOT NULL DEFAULT FALSE,
    auth_note VARCHAR(256),
    data_origin VARCHAR(48) NOT NULL DEFAULT 'live_bhuvan_wms',
    flood_area_sqkm DOUBLE PRECISION,
    metadata_json JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_satellite_datasets_geom ON satellite_datasets USING GIST (extent_geom);

CREATE TABLE IF NOT EXISTS drone_uploads (
    id SERIAL PRIMARY KEY,
    event_id INTEGER REFERENCES disaster_events(id),
    filename VARCHAR(256) NOT NULL,
    stored_path VARCHAR(512) NOT NULL,
    before_path VARCHAR(512),
    annotated_path VARCHAR(512),
    media_type VARCHAR(16) NOT NULL,
    disaster_type VARCHAR(32) NOT NULL DEFAULT 'flood',
    region_name VARCHAR(128) NOT NULL,
    location_point GEOMETRY(Point, 4326),
    altitude_m DOUBLE PRECISION,
    gimbal_pitch_deg DOUBLE PRECISION,
    heading_deg DOUBLE PRECISION,
    telemetry_json JSONB,
    positioning_source VARCHAR(64) NOT NULL DEFAULT 'unverified_or_absent',
    navic_verified BOOLEAN NOT NULL DEFAULT FALSE,
    positional_accuracy_m DOUBLE PRECISION,
    status VARCHAR(32) NOT NULL DEFAULT 'uploaded',
    data_origin VARCHAR(48) NOT NULL DEFAULT 'uploaded_user_data',
    uploaded_by VARCHAR(64) NOT NULL DEFAULT 'operator',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS geographical_coordinates (
    id SERIAL PRIMARY KEY,
    upload_id INTEGER REFERENCES drone_uploads(id),
    geom GEOMETRY(Point, 4326) NOT NULL,
    altitude_m DOUBLE PRECISION,
    constellation VARCHAR(64) NOT NULL,
    navic_verified BOOLEAN NOT NULL DEFAULT FALSE,
    receiver_model VARCHAR(128),
    hdop DOUBLE PRECISION,
    reported_accuracy_m DOUBLE PRECISION,
    raw_nmea TEXT,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_geocoord_geom ON geographical_coordinates USING GIST (geom);

CREATE TABLE IF NOT EXISTS object_detections (
    id SERIAL PRIMARY KEY,
    upload_id INTEGER NOT NULL REFERENCES drone_uploads(id),
    event_id INTEGER REFERENCES disaster_events(id),
    object_class VARCHAR(48) NOT NULL,
    confidence DOUBLE PRECISION NOT NULL,
    bbox_xyxy JSONB NOT NULL,
    frame_index INTEGER NOT NULL DEFAULT 0,
    geom GEOMETRY(Point, 4326),
    positional_uncertainty_m DOUBLE PRECISION,
    georef_method VARCHAR(64) NOT NULL,
    source_attribution VARCHAR(128) NOT NULL,
    data_origin VARCHAR(48) NOT NULL DEFAULT 'ai_inference',
    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_detections_geom ON object_detections USING GIST (geom);

CREATE TABLE IF NOT EXISTS damage_assessments (
    id SERIAL PRIMARY KEY,
    upload_id INTEGER NOT NULL REFERENCES drone_uploads(id),
    event_id INTEGER REFERENCES disaster_events(id),
    flood_coverage_pct DOUBLE PRECISION NOT NULL,
    estimated_flood_area_sqkm DOUBLE PRECISION NOT NULL,
    damage_severity_score DOUBLE PRECISION NOT NULL,
    damage_classification VARCHAR(32) NOT NULL,
    buildings_with_indicators INTEGER NOT NULL DEFAULT 0,
    road_blockages_detected INTEGER NOT NULL DEFAULT 0,
    before_after_compared BOOLEAN NOT NULL DEFAULT FALSE,
    change_index DOUBLE PRECISION,
    flood_mask_path VARCHAR(512),
    limitations_note TEXT NOT NULL,
    source_attribution VARCHAR(128) NOT NULL,
    assessed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS risk_zones (
    id SERIAL PRIMARY KEY,
    event_id INTEGER REFERENCES disaster_events(id),
    upload_id INTEGER REFERENCES drone_uploads(id),
    zone_code VARCHAR(64) UNIQUE NOT NULL,
    zone_name VARCHAR(128) NOT NULL,
    center_geom GEOMETRY(Point, 4326) NOT NULL,
    zone_geom GEOMETRY(Polygon, 4326) NOT NULL,
    people_impact DOUBLE PRECISION NOT NULL,
    damage_severity DOUBLE PRECISION NOT NULL,
    flood_severity DOUBLE PRECISION NOT NULL,
    access_difficulty DOUBLE PRECISION NOT NULL,
    risk_score DOUBLE PRECISION NOT NULL,
    risk_category VARCHAR(24) NOT NULL,
    detected_people_count INTEGER NOT NULL DEFAULT 0,
    detected_vehicles_count INTEGER NOT NULL DEFAULT 0,
    affected_buildings_count INTEGER NOT NULL DEFAULT 0,
    explanation TEXT NOT NULL,
    response_priority INTEGER NOT NULL DEFAULT 1,
    data_origin VARCHAR(48) NOT NULL DEFAULT 'agentic_assessment',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_risk_zones_geom ON risk_zones USING GIST (zone_geom);

CREATE TABLE IF NOT EXISTS agent_executions (
    id SERIAL PRIMARY KEY,
    run_id VARCHAR(64) NOT NULL,
    upload_id INTEGER REFERENCES drone_uploads(id),
    agent_number INTEGER NOT NULL,
    agent_name VARCHAR(64) NOT NULL,
    status VARCHAR(24) NOT NULL,
    progress_pct INTEGER NOT NULL DEFAULT 0,
    input_summary JSONB,
    output_summary JSONB,
    logs_json JSONB,
    duration_ms INTEGER,
    executed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS facilities (
    id SERIAL PRIMARY KEY,
    name VARCHAR(160) NOT NULL,
    facility_type VARCHAR(32) NOT NULL,
    district VARCHAR(64) NOT NULL,
    geom GEOMETRY(Point, 4326) NOT NULL,
    capacity INTEGER NOT NULL DEFAULT 100,
    available_beds INTEGER NOT NULL DEFAULT 50,
    accessible_by_road BOOLEAN NOT NULL DEFAULT TRUE,
    source_attribution VARCHAR(128) NOT NULL DEFAULT 'OSM / District Disaster Registry',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_facilities_geom ON facilities USING GIST (geom);

CREATE TABLE IF NOT EXISTS rescue_resources (
    id SERIAL PRIMARY KEY,
    resource_type VARCHAR(48) NOT NULL,
    unit_name VARCHAR(128) NOT NULL,
    quantity_available INTEGER NOT NULL DEFAULT 1,
    capacity_per_unit INTEGER NOT NULL DEFAULT 10,
    base_location VARCHAR(128) NOT NULL,
    geom GEOMETRY(Point, 4326) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'available',
    updated_by VARCHAR(64) NOT NULL DEFAULT 'admin',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS emergency_recommendations (
    id SERIAL PRIMARY KEY,
    run_id VARCHAR(64) NOT NULL,
    zone_id INTEGER NOT NULL REFERENCES risk_zones(id),
    priority_rank INTEGER NOT NULL,
    recommended_resources JSONB NOT NULL,
    nearest_hospital JSONB,
    nearest_shelter JSONB,
    route_geom GEOMETRY(LineString, 4326),
    route_status VARCHAR(64) NOT NULL,
    explanation TEXT NOT NULL,
    human_approval_status VARCHAR(32) NOT NULL DEFAULT 'pending_human_review',
    approved_by VARCHAR(64),
    approval_notes TEXT,
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
