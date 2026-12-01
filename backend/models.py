"""PostgreSQL + PostGIS (and SQLite-compatible) ORM models for BhuvanRakshak AI."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Users and emergency command administrators."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    full_name = Column(String(128), nullable=False)
    role = Column(String(32), nullable=False, default="operator")  # admin | operator | viewer
    organization = Column(String(128), nullable=False, default="NDMA Command Cell")
    password_hash = Column(String(256), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class DisasterEvent(Base):
    """Top-level disaster event (extensible across flood, cyclone, earthquake, landslide)."""

    __tablename__ = "disaster_events"

    id = Column(Integer, primary_key=True, index=True)
    event_code = Column(String(64), unique=True, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    disaster_type = Column(String(32), nullable=False, default="flood")
    state_name = Column(String(64), nullable=False)
    district_name = Column(String(64), nullable=False)
    center_lat = Column(Float, nullable=False)
    center_lon = Column(Float, nullable=False)
    bbox_geojson = Column(JSON, nullable=True)
    status = Column(String(32), nullable=False, default="active")
    data_origin = Column(String(48), nullable=False, default="sample_demonstration")
    started_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class SatelliteDataset(Base):
    """Satellite imagery and Bhuvan OGC WMS/hazard dataset metadata."""

    __tablename__ = "satellite_datasets"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("disaster_events.id"), nullable=True)
    source_name = Column(String(128), nullable=False)  # e.g. ISRO Bhuvan Flood WMS / Copernicus Sentinel-1
    layer_name = Column(String(128), nullable=False)
    service_url = Column(String(512), nullable=False)
    dataset_kind = Column(String(48), nullable=False)  # flood_annual | hazard_zonation | sar_extent | pre_post
    acquisition_date = Column(String(32), nullable=False)
    bbox = Column(JSON, nullable=False)  # [min_lon, min_lat, max_lon, max_lat]
    crs = Column(String(32), nullable=False, default="EPSG:4326")
    requires_auth = Column(Boolean, default=False, nullable=False)
    auth_note = Column(String(256), nullable=True)
    data_origin = Column(String(48), nullable=False, default="live_bhuvan_wms")
    flood_area_sqkm = Column(Float, nullable=True)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class DroneUpload(Base):
    """Uploaded drone imagery, videos, before/after pairs, and positioning metadata."""

    __tablename__ = "drone_uploads"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("disaster_events.id"), nullable=True)
    filename = Column(String(256), nullable=False)
    stored_path = Column(String(512), nullable=False)
    before_path = Column(String(512), nullable=True)
    annotated_path = Column(String(512), nullable=True)
    media_type = Column(String(16), nullable=False)  # image | video
    disaster_type = Column(String(32), nullable=False, default="flood")
    region_name = Column(String(128), nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    altitude_m = Column(Float, nullable=True)
    gimbal_pitch_deg = Column(Float, nullable=True)
    heading_deg = Column(Float, nullable=True)
    telemetry_json = Column(JSON, nullable=True)
    positioning_source = Column(String(64), nullable=False, default="unverified_or_absent")
    navic_verified = Column(Boolean, default=False, nullable=False)
    positional_accuracy_m = Column(Float, nullable=True)
    status = Column(String(32), nullable=False, default="uploaded")  # uploaded | processing | completed | failed
    data_origin = Column(String(48), nullable=False, default="uploaded_user_data")
    uploaded_by = Column(String(64), nullable=False, default="operator")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class GeoCoordinate(Base):
    """Receiver-attributed geographical coordinate records (NavIC/GNSS/GPS/Estimated)."""

    __tablename__ = "geographical_coordinates"

    id = Column(Integer, primary_key=True, index=True)
    upload_id = Column(Integer, ForeignKey("drone_uploads.id"), nullable=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    altitude_m = Column(Float, nullable=True)
    constellation = Column(String(64), nullable=False)  # NavIC+GNSS | GPS | Estimated_From_Camera | Unverified
    navic_verified = Column(Boolean, default=False, nullable=False)
    receiver_model = Column(String(128), nullable=True)
    hdop = Column(Float, nullable=True)
    reported_accuracy_m = Column(Float, nullable=True)
    raw_nmea = Column(Text, nullable=True)
    wkt_point = Column(String(128), nullable=False)
    recorded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ObjectDetection(Base):
    """Computer-vision object detections with georeferenced coordinates and uncertainty."""

    __tablename__ = "object_detections"

    id = Column(Integer, primary_key=True, index=True)
    upload_id = Column(Integer, ForeignKey("drone_uploads.id"), nullable=False, index=True)
    event_id = Column(Integer, ForeignKey("disaster_events.id"), nullable=True)
    object_class = Column(String(48), nullable=False, index=True)  # person | vehicle | building | boat | debris
    confidence = Column(Float, nullable=False)
    bbox_xyxy = Column(JSON, nullable=False)  # [x1, y1, x2, y2]
    frame_index = Column(Integer, nullable=False, default=0)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    positional_uncertainty_m = Column(Float, nullable=True)
    georef_method = Column(String(64), nullable=False, default="unavailable_missing_telemetry")
    source_attribution = Column(String(128), nullable=False)
    data_origin = Column(String(48), nullable=False, default="ai_inference")
    detected_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class DamageAssessment(Base):
    """Flood segmentation and infrastructure damage indicator assessments."""

    __tablename__ = "damage_assessments"

    id = Column(Integer, primary_key=True, index=True)
    upload_id = Column(Integer, ForeignKey("drone_uploads.id"), nullable=False, index=True)
    event_id = Column(Integer, ForeignKey("disaster_events.id"), nullable=True)
    flood_coverage_pct = Column(Float, nullable=False)
    estimated_flood_area_sqkm = Column(Float, nullable=False)
    damage_severity_score = Column(Float, nullable=False)  # 0-100
    damage_classification = Column(String(32), nullable=False)  # Minimal | Moderate | Severe | Critical
    buildings_with_indicators = Column(Integer, nullable=False, default=0)
    road_blockages_detected = Column(Integer, nullable=False, default=0)
    before_after_compared = Column(Boolean, default=False, nullable=False)
    change_index = Column(Float, nullable=True)
    flood_mask_path = Column(String(512), nullable=True)
    limitations_note = Column(Text, nullable=False)
    source_attribution = Column(String(128), nullable=False)
    assessed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class RiskZone(Base):
    """Transparent multi-factor disaster risk zones."""

    __tablename__ = "risk_zones"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(Integer, ForeignKey("disaster_events.id"), nullable=True)
    upload_id = Column(Integer, ForeignKey("drone_uploads.id"), nullable=True)
    zone_code = Column(String(64), unique=True, nullable=False, index=True)
    zone_name = Column(String(128), nullable=False)
    center_lat = Column(Float, nullable=False)
    center_lon = Column(Float, nullable=False)
    polygon_geojson = Column(JSON, nullable=False)
    people_impact = Column(Float, nullable=False)       # 0-100
    damage_severity = Column(Float, nullable=False)     # 0-100
    flood_severity = Column(Float, nullable=False)      # 0-100
    access_difficulty = Column(Float, nullable=False)   # 0-100
    risk_score = Column(Float, nullable=False)          # weighted 0-100
    risk_category = Column(String(24), nullable=False)  # Critical | High | Medium | Low
    detected_people_count = Column(Integer, nullable=False, default=0)
    detected_vehicles_count = Column(Integer, nullable=False, default=0)
    affected_buildings_count = Column(Integer, nullable=False, default=0)
    explanation = Column(Text, nullable=False)
    response_priority = Column(Integer, nullable=False, default=1)
    data_origin = Column(String(48), nullable=False, default="agentic_assessment")
    updated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AgentExecution(Base):
    """Execution records for each of the 6 specialized LangGraph AI agents."""

    __tablename__ = "agent_executions"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(64), nullable=False, index=True)
    upload_id = Column(Integer, ForeignKey("drone_uploads.id"), nullable=True)
    agent_number = Column(Integer, nullable=False)
    agent_name = Column(String(64), nullable=False)
    status = Column(String(24), nullable=False)  # pending | running | completed | failed
    progress_pct = Column(Integer, nullable=False, default=0)
    input_summary = Column(JSON, nullable=True)
    output_summary = Column(JSON, nullable=True)
    logs_json = Column(JSON, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    executed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Facility(Base):
    """Hospitals, emergency shelters, and relief staging hubs."""

    __tablename__ = "facilities"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False)
    facility_type = Column(String(32), nullable=False)  # hospital | shelter | staging_hub
    district = Column(String(64), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    capacity = Column(Integer, nullable=False, default=100)
    available_beds = Column(Integer, nullable=False, default=50)
    accessible_by_road = Column(Boolean, default=True, nullable=False)
    source_attribution = Column(String(128), nullable=False, default="OSM / District Disaster Registry")
    updated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class RescueResource(Base):
    """Available emergency response assets entered by administrators."""

    __tablename__ = "rescue_resources"

    id = Column(Integer, primary_key=True, index=True)
    resource_type = Column(String(48), nullable=False)  # rescue_team | ambulance | rescue_boat | medical_team | emergency_supplies
    unit_name = Column(String(128), nullable=False)
    quantity_available = Column(Integer, nullable=False, default=1)
    capacity_per_unit = Column(Integer, nullable=False, default=10)
    base_location = Column(String(128), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    status = Column(String(32), nullable=False, default="available")  # available | staged | deployed
    updated_by = Column(String(64), nullable=False, default="admin")
    updated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class EmergencyRecommendation(Base):
    """Explainable emergency resource allocation plans with mandatory human approval."""

    __tablename__ = "emergency_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(64), nullable=False, index=True)
    zone_id = Column(Integer, ForeignKey("risk_zones.id"), nullable=False)
    priority_rank = Column(Integer, nullable=False)
    recommended_resources = Column(JSON, nullable=False)
    nearest_hospital = Column(JSON, nullable=True)
    nearest_shelter = Column(JSON, nullable=True)
    route_geojson = Column(JSON, nullable=True)
    route_status = Column(String(64), nullable=False)  # accessible | partially_blocked | boat_required
    explanation = Column(Text, nullable=False)
    human_approval_status = Column(String(32), nullable=False, default="pending_human_review")
    approved_by = Column(String(64), nullable=True)
    approval_notes = Column(Text, nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
