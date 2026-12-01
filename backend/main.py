"""BhuvanRakshak AI – FastAPI Application & REST API Endpoints."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
import re
import shutil
import uuid
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Response, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from agents.orchestrator import run_agent_pipeline
from auth import (
    create_access_token,
    get_current_user,
    get_optional_user,
    verify_password,
)
from config import (
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_VIDEO_EXTENSIONS,
    MAX_UPLOAD_MB,
    OUTPUT_DIR,
    RISK_THRESHOLDS,
    RISK_WEIGHTS,
    SAMPLE_DIR,
    UPLOAD_DIR,
)
from database import get_db, init_db, session_scope
from exports.report_generator import (
    export_detections_csv,
    export_disaster_geojson,
    generate_pdf_report,
)
from geospatial.georeferencing import evaluate_georeferencing_accuracy, offset_lat_lon
from geospatial.navic_receiver import validate_navic_telemetry
from models import (
    AgentExecution,
    DamageAssessment,
    DisasterEvent,
    DroneUpload,
    EmergencyRecommendation,
    Facility,
    GeoCoordinate,
    ObjectDetection,
    RescueResource,
    RiskZone,
    SatelliteDataset,
    User,
)
from sample_data import generate_sample_drone_assets, seed_initial_data
from satellite.bhuvan_service import fetch_bhuvan_layers
from satellite.satellite_processor import (
    compare_pre_post_satellite,
    generate_sample_pre_post_satellite_pair,
)
from schemas import (
    AnalyzeRequest,
    GeorefEvaluationRequest,
    LoginRequest,
    NavICTelemetryIn,
    RecommendationApprovalRequest,
    ResourceCreateRequest,
    TokenResponse,
)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with session_scope() as db:
        seed_initial_data(db)
    yield


app = FastAPI(
    title="BhuvanRakshak AI API",
    description="Agentic AI-Powered Satellite Disaster Assessment & Emergency Response System",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/outputs", StaticFiles(directory=str(OUTPUT_DIR)), name="outputs")
app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")


def _sanitize_filename(name: str) -> str:
    stem = Path(name).stem
    ext = Path(name).suffix.lower()
    clean_stem = re.sub(r"[^A-Za-z0-9._-]", "_", stem)[:64] or "upload"
    return f"{clean_stem}_{uuid.uuid4().hex[:8]}{ext}"


def _save_validated_upload(file: UploadFile, allowed_exts: set[str]) -> Path:
    ext = Path(file.filename or "").suffix.lower()
    if ext not in allowed_exts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed: {sorted(allowed_exts)}",
        )
    dest = UPLOAD_DIR / _sanitize_filename(file.filename or f"media{ext}")
    size_bytes = 0
    max_bytes = MAX_UPLOAD_MB * 1024 * 1024
    with dest.open("wb") as out:
        while True:
            chunk = file.file.read(1024 * 1024)
            if not chunk:
                break
            size_bytes += len(chunk)
            if size_bytes > max_bytes:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File exceeds maximum allowed size of {MAX_UPLOAD_MB} MB.",
                )
            out.write(chunk)
    return dest


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {
        "status": "operational",
        "service": "BhuvanRakshak AI",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username, User.is_active.is_(True)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password.")
    token = create_access_token(user.username, user.role, user.full_name)
    return TokenResponse(
        access_token=token,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        organization=user.organization,
    )


@app.post("/api/auth/demo-token", response_model=TokenResponse)
def demo_operator_token(db: Session = Depends(get_db)):
    """Issue a scoped demonstration operator token for evaluating the command dashboard."""
    user = db.query(User).filter(User.username == "operator").first()
    if not user:
        raise HTTPException(status_code=404, detail="Demo operator account unavailable.")
    token = create_access_token(user.username, user.role, user.full_name)
    return TokenResponse(
        access_token=token,
        username=user.username,
        full_name=user.full_name,
        role=user.role,
        organization=user.organization,
    )


@app.get("/api/overview")
def get_overview(db: Session = Depends(get_db)) -> Dict[str, Any]:
    detections = db.query(ObjectDetection).all()
    zones = db.query(RiskZone).order_by(RiskZone.risk_score.desc()).all()
    uploads = db.query(DroneUpload).order_by(DroneUpload.created_at.desc()).all()
    damages = db.query(DamageAssessment).order_by(DamageAssessment.assessed_at.desc()).all()
    sat_datasets = db.query(SatelliteDataset).order_by(SatelliteDataset.created_at.desc()).all()

    latest_run = db.query(AgentExecution).order_by(AgentExecution.executed_at.desc()).first()
    active_agents = []
    if latest_run:
        active_agents = [
            {
                "agent_number": a.agent_number,
                "agent_name": a.agent_name,
                "status": a.status,
                "progress_pct": a.progress_pct,
                "duration_ms": a.duration_ms,
                "executed_at": a.executed_at.isoformat(),
            }
            for a in db.query(AgentExecution)
            .filter(AgentExecution.run_id == latest_run.run_id)
            .order_by(AgentExecution.agent_number.asc())
            .all()
        ]

    counts_by_class: Dict[str, int] = {}
    for d in detections:
        counts_by_class[d.object_class] = counts_by_class.get(d.object_class, 0) + 1

    severity_dist = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    for z in zones:
        severity_dist[z.risk_category] = severity_dist.get(z.risk_category, 0) + 1

    return {
        "kpis": {
            "detected_people": counts_by_class.get("person", 0),
            "detected_vehicles": counts_by_class.get("vehicle", 0),
            "buildings_with_damage_indicators": sum(d.buildings_with_indicators for d in damages),
            "flood_affected_zones": len(zones),
            "critical_risk_locations": sum(1 for z in zones if z.risk_category in ("Critical", "High")),
            "total_detections": len(detections),
        },
        "counts_by_class": counts_by_class,
        "severity_distribution": [
            {"category": k, "count": v} for k, v in severity_dist.items()
        ],
        "recent_analyses": [
            {
                "upload_id": u.id,
                "filename": u.filename,
                "media_type": u.media_type,
                "region_name": u.region_name,
                "disaster_type": u.disaster_type,
                "status": u.status,
                "navic_verified": u.navic_verified,
                "positioning_source": u.positioning_source,
                "data_origin": u.data_origin,
                "created_at": u.created_at.isoformat(),
            }
            for u in uploads[:6]
        ],
        "active_agents": active_agents,
        "latest_satellite": [
            {
                "id": s.id,
                "source_name": s.source_name,
                "layer_name": s.layer_name,
                "acquisition_date": s.acquisition_date,
                "data_origin": s.data_origin,
                "flood_area_sqkm": s.flood_area_sqkm,
            }
            for s in sat_datasets[:4]
        ],
    }


@app.post("/api/upload")
def upload_drone_media(
    file: UploadFile = File(...),
    before_file: Optional[UploadFile] = File(default=None),
    disaster_type: str = Form(default="flood"),
    region_name: str = Form(default="Patna Flood Sector, Bihar"),
    latitude: Optional[float] = Form(default=None),
    longitude: Optional[float] = Form(default=None),
    altitude_m: Optional[float] = Form(default=85.0),
    gimbal_pitch_deg: Optional[float] = Form(default=-75.0),
    heading_deg: Optional[float] = Form(default=0.0),
    constellation: Optional[str] = Form(default=None),
    receiver_model: Optional[str] = Form(default=None),
    reported_accuracy_m: Optional[float] = Form(default=None),
    raw_nmea: Optional[str] = Form(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Securely upload drone JPG/PNG image or MP4 video with optional pre-disaster pair and GNSS/NavIC metadata."""
    ext = Path(file.filename or "").suffix.lower()
    if ext in ALLOWED_IMAGE_EXTENSIONS:
        media_type = "image"
    elif ext in ALLOWED_VIDEO_EXTENSIONS:
        media_type = "video"
    else:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG images and MP4 drone videos are accepted.",
        )

    stored_path = _save_validated_upload(file, ALLOWED_IMAGE_EXTENSIONS | ALLOWED_VIDEO_EXTENSIONS)
    before_path: Optional[Path] = None
    if before_file is not None and before_file.filename:
        before_path = _save_validated_upload(before_file, ALLOWED_IMAGE_EXTENSIONS)

    navic_info = validate_navic_telemetry(
        latitude=latitude,
        longitude=longitude,
        altitude_m=altitude_m,
        constellation=constellation,
        receiver_model=receiver_model,
        reported_accuracy_m=reported_accuracy_m,
        raw_nmea=raw_nmea,
    )

    event = db.query(DisasterEvent).first()
    upload = DroneUpload(
        event_id=event.id if event else None,
        filename=file.filename or stored_path.name,
        stored_path=str(stored_path),
        before_path=str(before_path) if before_path else None,
        media_type=media_type,
        disaster_type=disaster_type,
        region_name=region_name,
        latitude=navic_info["latitude"],
        longitude=navic_info["longitude"],
        altitude_m=altitude_m,
        gimbal_pitch_deg=gimbal_pitch_deg,
        heading_deg=heading_deg,
        telemetry_json={
            "constellation": navic_info["constellation"],
            "receiver_model": navic_info["receiver_model"],
            "reported_accuracy_m": navic_info["reported_accuracy_m"],
            "raw_nmea": raw_nmea,
            "provenance_note": navic_info["provenance_note"],
        },
        positioning_source=navic_info["constellation"],
        navic_verified=navic_info["navic_verified"],
        positional_accuracy_m=navic_info["reported_accuracy_m"],
        status="uploaded",
        data_origin="uploaded_user_data",
        uploaded_by=user.username,
    )
    db.add(upload)
    db.flush()

    if navic_info["valid"]:
        db.add(
            GeoCoordinate(
                upload_id=upload.id,
                latitude=navic_info["latitude"],
                longitude=navic_info["longitude"],
                altitude_m=altitude_m,
                constellation=navic_info["constellation"],
                navic_verified=navic_info["navic_verified"],
                receiver_model=navic_info["receiver_model"],
                hdop=navic_info["hdop"],
                reported_accuracy_m=navic_info["reported_accuracy_m"],
                raw_nmea=raw_nmea,
                wkt_point=f"POINT({navic_info['longitude']} {navic_info['latitude']})",
            )
        )
    db.commit()
    db.refresh(upload)

    return {
        "upload_id": upload.id,
        "filename": upload.filename,
        "media_type": upload.media_type,
        "region_name": upload.region_name,
        "status": upload.status,
        "positioning": navic_info,
        "preview_url": f"/uploads/{stored_path.name}",
    }


@app.post("/api/upload/sample")
def load_sample_drone_upload(
    media_kind: str = Query(default="video", pattern="^(video|image)$"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Load the built-in Patna Flood sample drone MP4 or before/after PNG pair for immediate testing."""
    assets = generate_sample_drone_assets()
    src_path = assets["video"] if media_kind == "video" else assets["post_image"]
    dest = UPLOAD_DIR / _sanitize_filename(src_path.name)
    shutil.copy2(src_path, dest)

    before_dest = None
    if media_kind == "image":
        before_dest = UPLOAD_DIR / _sanitize_filename(assets["pre_image"].name)
        shutil.copy2(assets["pre_image"], before_dest)

    demo_nmea = "$GIGGA,061200.00,2535.6700,N,08509.1800,E,1,09,1.1,72.0,M,-52.0,M,,*6B"
    navic_info = validate_navic_telemetry(
        latitude=25.5945,
        longitude=85.1530,
        altitude_m=85.0,
        constellation="NavIC+Multi-GNSS",
        receiver_model="Accord NavIC+GNSS L5+S Rover (Sample)",
        reported_accuracy_m=3.4,
        raw_nmea=demo_nmea,
    )
    event = db.query(DisasterEvent).first()
    upload = DroneUpload(
        event_id=event.id if event else None,
        filename=src_path.name,
        stored_path=str(dest),
        before_path=str(before_dest) if before_dest else None,
        media_type=media_kind,
        disaster_type="flood",
        region_name="Kankarbagh Sector, Patna (Sample Drone Mission)",
        latitude=25.5945,
        longitude=85.1530,
        altitude_m=85.0,
        gimbal_pitch_deg=-75.0,
        heading_deg=15.0,
        telemetry_json={"constellation": navic_info["constellation"], "receiver_model": navic_info["receiver_model"], "raw_nmea": demo_nmea},
        positioning_source=navic_info["constellation"],
        navic_verified=True,
        positional_accuracy_m=3.4,
        status="uploaded",
        data_origin="sample_demonstration",
        uploaded_by=user.username,
    )
    db.add(upload)
    db.commit()
    db.refresh(upload)
    return {
        "upload_id": upload.id,
        "filename": upload.filename,
        "media_type": upload.media_type,
        "region_name": upload.region_name,
        "status": upload.status,
        "positioning": navic_info,
        "preview_url": f"/uploads/{dest.name}",
    }


@app.post("/api/analyze")
def analyze_upload(
    payload: AnalyzeRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Execute the 6-agent LangGraph AI workflow on an uploaded drone image or video."""
    upload = db.query(DroneUpload).filter(DroneUpload.id == payload.upload_id).first()
    if not upload:
        raise HTTPException(status_code=404, detail=f"Upload ID {payload.upload_id} not found.")

    upload.status = "processing"
    db.commit()

    facilities_dicts = [
        {
            "id": f.id,
            "name": f.name,
            "facility_type": f.facility_type,
            "district": f.district,
            "latitude": f.latitude,
            "longitude": f.longitude,
            "capacity": f.capacity,
            "available_beds": f.available_beds,
            "accessible_by_road": f.accessible_by_road,
        }
        for f in db.query(Facility).all()
    ]
    resources_dicts = [
        {
            "id": r.id,
            "resource_type": r.resource_type,
            "unit_name": r.unit_name,
            "quantity_available": r.quantity_available,
            "capacity_per_unit": r.capacity_per_unit,
            "base_location": r.base_location,
            "latitude": r.latitude,
            "longitude": r.longitude,
            "status": r.status,
        }
        for r in db.query(RescueResource).all()
    ]
    blocked_polys = [z.polygon_geojson for z in db.query(RiskZone).filter(RiskZone.flood_severity >= 55.0).all()]

    try:
        final_state = run_agent_pipeline(
            {
                "upload_id": upload.id,
                "event_id": payload.event_id or upload.event_id,
                "disaster_type": payload.disaster_type,
                "region_name": payload.region_name or upload.region_name,
                "media_type": upload.media_type,
                "media_path": upload.stored_path,
                "before_path": upload.before_path,
                "telemetry": {
                    "latitude": upload.latitude,
                    "longitude": upload.longitude,
                    "altitude_m": upload.altitude_m,
                    "gimbal_pitch_deg": upload.gimbal_pitch_deg,
                    "heading_deg": upload.heading_deg,
                    **(upload.telemetry_json or {}),
                },
                "facilities": facilities_dicts,
                "resources": resources_dicts,
                "blocked_polygons": blocked_polys,
            }
        )
    except Exception as exc:
        upload.status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail=f"Agentic analysis failed: {exc}") from exc

    upload.annotated_path = final_state["vision_result"].get("annotated_path")
    upload.status = "completed"

    # Persist georeferenced detections (clear prior detections for same upload if re-run)
    db.query(ObjectDetection).filter(ObjectDetection.upload_id == upload.id).delete()
    for det in final_state["georef_result"]["georeferenced_detections"][:120]:
        db.add(
            ObjectDetection(
                upload_id=upload.id,
                event_id=upload.event_id,
                object_class=det["object_class"],
                confidence=det["confidence"],
                bbox_xyxy=det["bbox_xyxy"],
                frame_index=det.get("frame_index", 0),
                latitude=det.get("latitude"),
                longitude=det.get("longitude"),
                positional_uncertainty_m=det.get("positional_uncertainty_m"),
                georef_method=det.get("georef_method", "unavailable"),
                source_attribution=f"{upload.filename} ({det.get('detector', 'cv')})",
                data_origin=upload.data_origin,
            )
        )

    dmg = final_state["damage_result"]
    db.add(
        DamageAssessment(
            upload_id=upload.id,
            event_id=upload.event_id,
            flood_coverage_pct=dmg["flood_coverage_pct"],
            estimated_flood_area_sqkm=dmg["estimated_flood_area_sqkm"],
            damage_severity_score=dmg["damage_severity_score"],
            damage_classification=dmg["damage_classification"],
            buildings_with_indicators=dmg["buildings_with_indicators"],
            road_blockages_detected=dmg["road_blockages_detected"],
            before_after_compared=dmg["before_after_compared"],
            change_index=dmg["change_index"],
            flood_mask_path=dmg.get("flood_mask_path"),
            limitations_note=dmg["limitations_note"],
            source_attribution=f"Upload #{upload.id} Flood Segmentation",
        )
    )

    # Create/Update risk zone for this upload
    spatial = final_state["spatial_result"]
    risk = final_state["risk_result"]
    counts = final_state["vision_result"].get("counts", {})
    zlat, zlon = float(spatial["zone_lat"]), float(spatial["zone_lon"])
    p_sw = offset_lat_lon(zlat, zlon, -380, -450)
    p_ne = offset_lat_lon(zlat, zlon, 380, 450)
    zone_poly = {
        "type": "Polygon",
        "coordinates": [[[p_sw[1], p_sw[0]], [p_ne[1], p_sw[0]], [p_ne[1], p_ne[0]], [p_sw[1], p_ne[0]], [p_sw[1], p_sw[0]]]],
    }
    zone_code = f"ZONE-UPL-{upload.id}"
    zone = db.query(RiskZone).filter(RiskZone.zone_code == zone_code).first()
    if not zone:
        zone = RiskZone(zone_code=zone_code, zone_name=upload.region_name, center_lat=zlat, center_lon=zlon, polygon_geojson=zone_poly,
                        people_impact=0, damage_severity=0, flood_severity=0, access_difficulty=0, risk_score=0, risk_category="Low", explanation="")
        db.add(zone)
    zone.event_id = upload.event_id
    zone.upload_id = upload.id
    zone.zone_name = upload.region_name
    zone.center_lat = zlat
    zone.center_lon = zlon
    zone.polygon_geojson = zone_poly
    zone.people_impact = risk["people_impact"]
    zone.damage_severity = risk["damage_severity"]
    zone.flood_severity = risk["flood_severity"]
    zone.access_difficulty = risk["access_difficulty"]
    zone.risk_score = risk["risk_score"]
    zone.risk_category = risk["risk_category"]
    zone.detected_people_count = counts.get("person", 0)
    zone.detected_vehicles_count = counts.get("vehicle", 0)
    zone.affected_buildings_count = dmg["buildings_with_indicators"]
    zone.explanation = risk["explanation"]
    zone.response_priority = risk["response_priority"]
    zone.data_origin = upload.data_origin
    db.flush()

    for rec in final_state["agent_records"]:
        db.add(
            AgentExecution(
                run_id=final_state["run_id"],
                upload_id=upload.id,
                agent_number=rec["agent_number"],
                agent_name=rec["agent_name"],
                status=rec["status"],
                progress_pct=rec["progress_pct"],
                input_summary=rec["input_summary"],
                output_summary=rec["output_summary"],
                logs_json=rec["logs"],
                duration_ms=rec["duration_ms"],
            )
        )

    rescue = final_state["rescue_result"]
    db.add(
        EmergencyRecommendation(
            run_id=final_state["run_id"],
            zone_id=zone.id,
            priority_rank=risk["response_priority"],
            recommended_resources=rescue["recommended_resources"],
            nearest_hospital=rescue["nearest_hospital"],
            nearest_shelter=rescue["nearest_shelter"],
            route_geojson=rescue["route_geojson"],
            route_status=rescue["route_status"],
            explanation=rescue["explanation"],
            human_approval_status="pending_human_review",
        )
    )
    db.commit()

    return {
        "run_id": final_state["run_id"],
        "upload_id": upload.id,
        "status": "completed",
        "annotated_url": final_state["vision_result"].get("annotated_url"),
        "flood_mask_url": dmg.get("flood_mask_url"),
        "counts": counts,
        "damage": dmg,
        "risk": risk,
        "georeferencing": {
            "navic_verified": final_state["georef_result"]["navic_info"]["navic_verified"],
            "constellation": final_state["georef_result"]["navic_info"]["constellation"],
            "mean_uncertainty_m": final_state["georef_result"]["mean_uncertainty_m"],
        },
        "agents": final_state["agent_records"],
        "recommendation": rescue,
    }


@app.get("/api/detections")
def get_detections(
    upload_id: Optional[int] = None,
    object_class: Optional[str] = None,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    q = db.query(ObjectDetection).order_by(ObjectDetection.detected_at.desc())
    if upload_id is not None:
        q = q.filter(ObjectDetection.upload_id == upload_id)
    if object_class:
        q = q.filter(ObjectDetection.object_class == object_class)
    rows = q.limit(250).all()

    uploads = db.query(DroneUpload).order_by(DroneUpload.created_at.desc()).all()
    damages = db.query(DamageAssessment).order_by(DamageAssessment.assessed_at.desc()).all()

    return {
        "total": len(rows),
        "detections": [
            {
                "id": d.id,
                "upload_id": d.upload_id,
                "object_class": d.object_class,
                "confidence": d.confidence,
                "bbox_xyxy": d.bbox_xyxy,
                "frame_index": d.frame_index,
                "latitude": d.latitude,
                "longitude": d.longitude,
                "positional_uncertainty_m": d.positional_uncertainty_m,
                "georef_method": d.georef_method,
                "source_attribution": d.source_attribution,
                "data_origin": d.data_origin,
                "detected_at": d.detected_at.isoformat(),
            }
            for d in rows
        ],
        "uploads": [
            {
                "id": u.id,
                "filename": u.filename,
                "media_type": u.media_type,
                "region_name": u.region_name,
                "status": u.status,
                "annotated_url": f"/outputs/{Path(u.annotated_path).name}" if u.annotated_path else None,
                "preview_url": f"/uploads/{Path(u.stored_path).name}" if Path(u.stored_path).parent == UPLOAD_DIR else None,
                "data_origin": u.data_origin,
                "created_at": u.created_at.isoformat(),
            }
            for u in uploads
        ],
        "damage_assessments": [
            {
                "id": dm.id,
                "upload_id": dm.upload_id,
                "flood_coverage_pct": dm.flood_coverage_pct,
                "estimated_flood_area_sqkm": dm.estimated_flood_area_sqkm,
                "damage_severity_score": dm.damage_severity_score,
                "damage_classification": dm.damage_classification,
                "buildings_with_indicators": dm.buildings_with_indicators,
                "road_blockages_detected": dm.road_blockages_detected,
                "before_after_compared": dm.before_after_compared,
                "change_index": dm.change_index,
                "flood_mask_url": f"/outputs/{Path(dm.flood_mask_path).name}" if dm.flood_mask_path else None,
                "limitations_note": dm.limitations_note,
                "assessed_at": dm.assessed_at.isoformat(),
            }
            for dm in damages
        ],
    }


@app.get("/api/zones")
def get_risk_zones(db: Session = Depends(get_db)) -> Dict[str, Any]:
    zones = db.query(RiskZone).order_by(RiskZone.risk_score.desc()).all()
    return {
        "formula": "Risk Score = (0.35 * People Impact) + (0.30 * Damage Severity) + (0.20 * Flood Severity) + (0.15 * Access Difficulty)",
        "weights": RISK_WEIGHTS,
        "thresholds_note": "Configurable demonstration thresholds (80-100 Critical, 60-79 High, 30-59 Medium, 0-29 Low), not official NDMA classification.",
        "thresholds": RISK_THRESHOLDS,
        "zones": [
            {
                "id": z.id,
                "zone_code": z.zone_code,
                "zone_name": z.zone_name,
                "center_lat": z.center_lat,
                "center_lon": z.center_lon,
                "polygon_geojson": z.polygon_geojson,
                "people_impact": z.people_impact,
                "damage_severity": z.damage_severity,
                "flood_severity": z.flood_severity,
                "access_difficulty": z.access_difficulty,
                "risk_score": z.risk_score,
                "risk_category": z.risk_category,
                "detected_people_count": z.detected_people_count,
                "detected_vehicles_count": z.detected_vehicles_count,
                "affected_buildings_count": z.affected_buildings_count,
                "explanation": z.explanation,
                "response_priority": z.response_priority,
                "data_origin": z.data_origin,
                "updated_at": z.updated_at.isoformat(),
            }
            for z in zones
        ],
    }


@app.get("/api/satellite/layers")
def get_satellite_layers(
    region: Optional[str] = None,
    include_live: bool = True,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Retrieve live ISRO Bhuvan OGC WMS capabilities + clearly labeled sample/restricted datasets."""
    result = fetch_bhuvan_layers(region=region, include_live=include_live)
    pre_path, post_path = generate_sample_pre_post_satellite_pair()
    comparison = compare_pre_post_satellite(pre_path, post_path)
    result["pre_post_comparison"] = comparison
    return result


@app.get("/api/agents/status")
def get_agents_status(
    run_id: Optional[str] = None,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    if not run_id:
        latest = db.query(AgentExecution).order_by(AgentExecution.executed_at.desc()).first()
        run_id = latest.run_id if latest else None

    if not run_id:
        return {"run_id": None, "agents": [], "recent_runs": []}

    rows = (
        db.query(AgentExecution)
        .filter(AgentExecution.run_id == run_id)
        .order_by(AgentExecution.agent_number.asc())
        .all()
    )
    all_runs = (
        db.query(AgentExecution.run_id, AgentExecution.executed_at)
        .distinct()
        .order_by(AgentExecution.executed_at.desc())
        .limit(10)
        .all()
    )
    seen = []
    for rid, ts in all_runs:
        if rid not in [x["run_id"] for x in seen]:
            seen.append({"run_id": rid, "executed_at": ts.isoformat()})

    return {
        "run_id": run_id,
        "framework": "LangGraph StateGraph (6 Specialized Agents)",
        "agents": [
            {
                "agent_number": r.agent_number,
                "agent_name": r.agent_name,
                "status": r.status,
                "progress_pct": r.progress_pct,
                "input_summary": r.input_summary,
                "output_summary": r.output_summary,
                "logs": r.logs_json or [],
                "duration_ms": r.duration_ms,
                "executed_at": r.executed_at.isoformat(),
            }
            for r in rows
        ],
        "recent_runs": seen,
    }


@app.get("/api/recommendations")
def get_recommendations(db: Session = Depends(get_db)) -> Dict[str, Any]:
    recs = db.query(EmergencyRecommendation).order_by(EmergencyRecommendation.created_at.desc()).all()
    zones_by_id = {z.id: z for z in db.query(RiskZone).all()}
    return {
        "recommendations": [
            {
                "id": r.id,
                "run_id": r.run_id,
                "zone_id": r.zone_id,
                "zone_name": zones_by_id[r.zone_id].zone_name if r.zone_id in zones_by_id else f"Zone {r.zone_id}",
                "risk_score": zones_by_id[r.zone_id].risk_score if r.zone_id in zones_by_id else None,
                "risk_category": zones_by_id[r.zone_id].risk_category if r.zone_id in zones_by_id else None,
                "priority_rank": r.priority_rank,
                "recommended_resources": r.recommended_resources,
                "nearest_hospital": r.nearest_hospital,
                "nearest_shelter": r.nearest_shelter,
                "route_geojson": r.route_geojson,
                "route_status": r.route_status,
                "explanation": r.explanation,
                "human_approval_status": r.human_approval_status,
                "approved_by": r.approved_by,
                "approval_notes": r.approval_notes,
                "approved_at": r.approved_at.isoformat() if r.approved_at else None,
                "created_at": r.created_at.isoformat(),
            }
            for r in recs
        ]
    }


@app.post("/api/recommendations/{rec_id}/approve")
def approve_recommendation(
    rec_id: int,
    payload: RecommendationApprovalRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    rec = db.query(EmergencyRecommendation).filter(EmergencyRecommendation.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recommendation not found.")
    rec.human_approval_status = payload.decision
    rec.approved_by = user.username
    rec.approval_notes = payload.approval_notes
    rec.approved_at = datetime.now(timezone.utc)
    db.commit()
    return {
        "id": rec.id,
        "human_approval_status": rec.human_approval_status,
        "approved_by": rec.approved_by,
        "approved_at": rec.approved_at.isoformat(),
    }


@app.get("/api/resources")
def list_resources(db: Session = Depends(get_db)) -> Dict[str, Any]:
    rows = db.query(RescueResource).order_by(RescueResource.id.desc()).all()
    return {
        "resources": [
            {
                "id": r.id,
                "resource_type": r.resource_type,
                "unit_name": r.unit_name,
                "quantity_available": r.quantity_available,
                "capacity_per_unit": r.capacity_per_unit,
                "base_location": r.base_location,
                "latitude": r.latitude,
                "longitude": r.longitude,
                "status": r.status,
                "updated_by": r.updated_by,
                "updated_at": r.updated_at.isoformat(),
            }
            for r in rows
        ]
    }


@app.post("/api/resources")
def add_resource(
    payload: ResourceCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    res = RescueResource(
        resource_type=payload.resource_type,
        unit_name=payload.unit_name,
        quantity_available=payload.quantity_available,
        capacity_per_unit=payload.capacity_per_unit,
        base_location=payload.base_location,
        latitude=payload.latitude,
        longitude=payload.longitude,
        status=payload.status,
        updated_by=user.username,
    )
    db.add(res)
    db.commit()
    db.refresh(res)
    return {"id": res.id, "unit_name": res.unit_name, "status": res.status}


@app.get("/api/geospatial/map-data")
def get_geospatial_map_data(db: Session = Depends(get_db)) -> Dict[str, Any]:
    facilities = db.query(Facility).all()
    coords = db.query(GeoCoordinate).order_by(GeoCoordinate.recorded_at.desc()).limit(100).all()
    detections = db.query(ObjectDetection).filter(ObjectDetection.latitude.isnot(None)).limit(200).all()
    zones = db.query(RiskZone).all()
    resources = db.query(RescueResource).all()
    recs = db.query(EmergencyRecommendation).order_by(EmergencyRecommendation.created_at.desc()).limit(5).all()

    return {
        "facilities": [
            {
                "id": f.id,
                "name": f.name,
                "facility_type": f.facility_type,
                "district": f.district,
                "latitude": f.latitude,
                "longitude": f.longitude,
                "capacity": f.capacity,
                "available_beds": f.available_beds,
                "accessible_by_road": f.accessible_by_road,
                "source_attribution": f.source_attribution,
            }
            for f in facilities
        ],
        "gnss_records": [
            {
                "id": c.id,
                "upload_id": c.upload_id,
                "latitude": c.latitude,
                "longitude": c.longitude,
                "altitude_m": c.altitude_m,
                "constellation": c.constellation,
                "navic_verified": c.navic_verified,
                "receiver_model": c.receiver_model,
                "hdop": c.hdop,
                "reported_accuracy_m": c.reported_accuracy_m,
                "recorded_at": c.recorded_at.isoformat(),
            }
            for c in coords
        ],
        "detections": [
            {
                "id": d.id,
                "object_class": d.object_class,
                "confidence": d.confidence,
                "latitude": d.latitude,
                "longitude": d.longitude,
                "positional_uncertainty_m": d.positional_uncertainty_m,
                "georef_method": d.georef_method,
            }
            for d in detections
        ],
        "risk_zones": [
            {
                "id": z.id,
                "zone_code": z.zone_code,
                "zone_name": z.zone_name,
                "center_lat": z.center_lat,
                "center_lon": z.center_lon,
                "polygon_geojson": z.polygon_geojson,
                "risk_score": z.risk_score,
                "risk_category": z.risk_category,
            }
            for z in zones
        ],
        "rescue_resources": [
            {
                "id": r.id,
                "unit_name": r.unit_name,
                "resource_type": r.resource_type,
                "latitude": r.latitude,
                "longitude": r.longitude,
                "quantity_available": r.quantity_available,
            }
            for r in resources
        ],
        "routes": [
            {"id": rec.id, "route_status": rec.route_status, "geojson": rec.route_geojson}
            for rec in recs
            if rec.route_geojson
        ],
    }


@app.post("/api/geospatial/navic")
def ingest_navic_telemetry(
    payload: NavICTelemetryIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    validated = validate_navic_telemetry(
        latitude=payload.latitude,
        longitude=payload.longitude,
        altitude_m=payload.altitude_m,
        constellation=payload.constellation,
        receiver_model=payload.receiver_model,
        hdop=payload.hdop,
        reported_accuracy_m=payload.reported_accuracy_m,
        raw_nmea=payload.raw_nmea,
    )
    if not validated["valid"]:
        raise HTTPException(status_code=400, detail=validated["provenance_note"])

    rec = GeoCoordinate(
        upload_id=payload.upload_id,
        latitude=validated["latitude"],
        longitude=validated["longitude"],
        altitude_m=validated["altitude_m"],
        constellation=validated["constellation"],
        navic_verified=validated["navic_verified"],
        receiver_model=validated["receiver_model"],
        hdop=validated["hdop"],
        reported_accuracy_m=validated["reported_accuracy_m"],
        raw_nmea=payload.raw_nmea,
        wkt_point=f"POINT({validated['longitude']} {validated['latitude']})",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, **validated}


@app.post("/api/geospatial/evaluate-accuracy")
def evaluate_georef(payload: GeorefEvaluationRequest) -> Dict[str, Any]:
    """Measure drone georeferencing positional error against known reference coordinates (10m target)."""
    return evaluate_georeferencing_accuracy(
        drone_lat=payload.drone_lat,
        drone_lon=payload.drone_lon,
        altitude_m=payload.altitude_m,
        gimbal_pitch_deg=payload.gimbal_pitch_deg,
        heading_deg=payload.heading_deg,
        image_width=payload.image_width,
        image_height=payload.image_height,
        gcp_pairs=payload.gcp_pairs,
    )


@app.get("/api/export/csv")
def api_export_csv(db: Session = Depends(get_db)) -> Response:
    detections = [
        {
            "id": d.id,
            "upload_id": d.upload_id,
            "object_class": d.object_class,
            "confidence": d.confidence,
            "bbox_xyxy": d.bbox_xyxy,
            "frame_index": d.frame_index,
            "latitude": d.latitude,
            "longitude": d.longitude,
            "positional_uncertainty_m": d.positional_uncertainty_m,
            "georef_method": d.georef_method,
            "source_attribution": d.source_attribution,
            "data_origin": d.data_origin,
            "detected_at": d.detected_at.isoformat(),
        }
        for d in db.query(ObjectDetection).all()
    ]
    csv_text = export_detections_csv(detections)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="bhuvanrakshak_detections.csv"'},
    )


@app.get("/api/export/geojson")
def api_export_geojson(db: Session = Depends(get_db)) -> Response:
    detections = [
        {
            "id": d.id,
            "object_class": d.object_class,
            "confidence": d.confidence,
            "latitude": d.latitude,
            "longitude": d.longitude,
            "positional_uncertainty_m": d.positional_uncertainty_m,
            "georef_method": d.georef_method,
            "source_attribution": d.source_attribution,
            "detected_at": d.detected_at.isoformat(),
        }
        for d in db.query(ObjectDetection).all()
    ]
    zones = [
        {
            "zone_code": z.zone_code,
            "zone_name": z.zone_name,
            "polygon_geojson": z.polygon_geojson,
            "risk_score": z.risk_score,
            "risk_category": z.risk_category,
            "people_impact": z.people_impact,
            "damage_severity": z.damage_severity,
            "flood_severity": z.flood_severity,
            "access_difficulty": z.access_difficulty,
            "data_origin": z.data_origin,
        }
        for z in db.query(RiskZone).all()
    ]
    facilities = [
        {
            "name": f.name,
            "facility_type": f.facility_type,
            "district": f.district,
            "latitude": f.latitude,
            "longitude": f.longitude,
            "available_beds": f.available_beds,
            "accessible_by_road": f.accessible_by_road,
        }
        for f in db.query(Facility).all()
    ]
    import json

    geojson_obj = export_disaster_geojson(detections, zones, facilities)
    return Response(
        content=json.dumps(geojson_obj, indent=2),
        media_type="application/geo+json",
        headers={"Content-Disposition": 'attachment; filename="bhuvanrakshak_disaster_layers.geojson"'},
    )


@app.get("/api/reports")
def api_reports(
    report_type: str = Query(default="disaster", pattern="^(disaster|risk|response)$"),
    format: str = Query(default="json", pattern="^(json|pdf)$"),
    db: Session = Depends(get_db),
):
    zones = [
        {
            "zone_code": z.zone_code,
            "zone_name": z.zone_name,
            "risk_score": z.risk_score,
            "risk_category": z.risk_category,
            "people_impact": z.people_impact,
            "damage_severity": z.damage_severity,
            "flood_severity": z.flood_severity,
            "access_difficulty": z.access_difficulty,
            "explanation": z.explanation,
        }
        for z in db.query(RiskZone).order_by(RiskZone.risk_score.desc()).all()
    ]
    recs = [
        {
            "id": r.id,
            "priority_rank": r.priority_rank,
            "route_status": r.route_status,
            "explanation": r.explanation,
            "human_approval_status": r.human_approval_status,
            "approved_by": r.approved_by,
        }
        for r in db.query(EmergencyRecommendation).order_by(EmergencyRecommendation.priority_rank.asc()).all()
    ]
    det_summary: Dict[str, int] = {}
    for d in db.query(ObjectDetection).all():
        det_summary[d.object_class] = det_summary.get(d.object_class, 0) + 1
    sats = [
        {
            "source_name": s.source_name,
            "layer_name": s.layer_name,
            "acquisition_date": s.acquisition_date,
            "data_origin": s.data_origin,
        }
        for s in db.query(SatelliteDataset).all()
    ]
    annotated_videos = [
        {
            "upload_id": u.id,
            "filename": u.filename,
            "annotated_url": f"/outputs/{Path(u.annotated_path).name}",
        }
        for u in db.query(DroneUpload).filter(DroneUpload.media_type == "video", DroneUpload.annotated_path.isnot(None)).all()
    ]

    if format == "pdf":
        pdf_bytes = generate_pdf_report(report_type, zones, recs, det_summary, sats)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="bhuvanrakshak_{report_type}_report.pdf"'},
        )

    return {
        "report_type": report_type,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "detections_summary": det_summary,
        "zones": zones,
        "recommendations": recs,
        "satellite_sources": sats,
        "annotated_videos": annotated_videos,
    }
