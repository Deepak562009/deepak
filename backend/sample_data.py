"""Realistic Indian Flood Demonstration Dataset & Synthetic Sample Drone Media Generator.

All seeded records are explicitly marked with `data_origin="sample_demonstration"` so real
uploads and live Bhuvan WMS responses remain strictly separated from demonstration data.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Any
import cv2
import numpy as np
from sqlalchemy.orm import Session

from auth import hash_password
from config import SAMPLE_DIR, OUTPUT_DIR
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
from satellite.bhuvan_service import SAMPLE_BHUVAN_CATALOG
from satellite.satellite_processor import generate_sample_pre_post_satellite_pair


def generate_sample_drone_assets() -> Dict[str, Path]:
    """Generate realistic sample aerial flood drone PNG pair (before/after) and MP4 video for demo testing."""
    pre_img_path = SAMPLE_DIR / "patna_kankarbagh_pre_flood_sample.png"
    post_img_path = SAMPLE_DIR / "patna_kankarbagh_post_flood_sample.png"
    sample_mp4_path = SAMPLE_DIR / "patna_flood_drone_sample.mp4"

    w, h = 960, 540

    def draw_scene(flooded: bool, frame_offset: int = 0) -> np.ndarray:
        canvas = np.zeros((h, w, 3), dtype=np.uint8)
        if flooded:
            # Turbid floodwater background (BGR)
            canvas[:, :] = (118, 92, 46)
            # Ripples
            for y in range(0, h, 18):
                shift = int(8 * np.sin((y + frame_offset * 4) / 22.0))
                cv2.line(canvas, (0, y), (w, y + shift), (132, 106, 58), 1)
        else:
            canvas[:, :] = (62, 92, 56)

        # Elevated arterial road (partially submerged if flooded)
        cv2.rectangle(canvas, (0, 220), (w, 290), (78, 82, 86), -1)
        if flooded:
            # Floodwater breach across mid-road
            cv2.ellipse(canvas, (480, 255), (170, 52), 0, 0, 360, (118, 92, 46), -1)

        # Rooftops / buildings
        rooftops = [
            (110, 80, 250, 185, (145, 148, 154)),
            (340, 65, 515, 175, (162, 152, 138)),
            (610, 95, 785, 200, (138, 142, 148)),
            (165, 340, 340, 460, (152, 144, 136)),
            (545, 330, 740, 465, (148, 152, 160)),
        ]
        for x1, y1, x2, y2, col in rooftops:
            cv2.rectangle(canvas, (x1, y1), (x2, y2), col, -1)
            cv2.rectangle(canvas, (x1, y1), (x2, y2), (48, 52, 58), 3)
            # Rooftop parapet inner line
            cv2.rectangle(canvas, (x1 + 10, y1 + 10), (x2 - 10, y2 - 10), (110, 115, 120), 2)

        # Vehicles on road
        vehicles = [(120, 232, 190, 265), (760, 238, 835, 272)]
        for vx1, vy1, vx2, vy2 in vehicles:
            cv2.rectangle(canvas, (vx1, vy1), (vx2, vy2), (210, 110, 45), -1)
            cv2.rectangle(canvas, (vx1 + 12, vy1 + 5), (vx2 - 14, vy2 - 5), (40, 50, 65), -1)

        # Stranded people (high-visibility orange/yellow lifejackets/clothing on rooftops)
        if flooded:
            people_pts = [
                (165 + (frame_offset % 3), 120),
                (190, 134),
                (412, 112),
                (445 - (frame_offset % 2), 118),
                (635, 395),
                (662, 405),
            ]
            for px, py in people_pts:
                cv2.circle(canvas, (px, py), 9, (0, 140, 255), -1)
                cv2.circle(canvas, (px, py - 9), 5, (45, 195, 255), -1)

            # Rescue boat moving horizontally in water
            bx = 330 + (frame_offset * 4) % 180
            by = 385
            pts = np.array([[bx, by], [bx + 75, by - 12], [bx + 92, by + 4], [bx + 75, by + 20], [bx, by + 10]])
            cv2.fillPoly(canvas, [pts], (40, 190, 120))

        # Subtle watermark clarifying sample media
        cv2.rectangle(canvas, (0, h - 26), (w, h), (10, 16, 28), -1)
        tag = "SAMPLE DEMONSTRATION DRONE MEDIA | PATNA KANKARBAGH FLOOD SCENARIO"
        cv2.putText(canvas, tag, (12, h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (125, 211, 252), 1, cv2.LINE_AA)
        return canvas

    if not pre_img_path.exists():
        cv2.imwrite(str(pre_img_path), draw_scene(flooded=False))
    if not post_img_path.exists():
        cv2.imwrite(str(post_img_path), draw_scene(flooded=True))

    if not sample_mp4_path.exists():
        writer = None
        for fourcc_str in ("avc1", "mp4v"):
            cand = cv2.VideoWriter(str(sample_mp4_path), cv2.VideoWriter_fourcc(*fourcc_str), 12.0, (w, h))
            if cand.isOpened():
                writer = cand
                break
        if writer is not None:
            for idx in range(36):
                writer.write(draw_scene(flooded=True, frame_offset=idx))
            writer.release()

    return {
        "pre_image": pre_img_path,
        "post_image": post_img_path,
        "video": sample_mp4_path,
    }


def seed_initial_data(db: Session) -> None:
    """Populate initial users, India flood event, Bhuvan metadata, facilities, resources, and demo scenario."""
    generate_sample_pre_post_satellite_pair()
    sample_assets = generate_sample_drone_assets()

    if not db.query(User).filter(User.username == "admin").first():
        db.add_all(
            [
                User(
                    username="admin",
                    full_name="Dr. A. Deshmukh (NDMA Command)",
                    role="admin",
                    organization="NDMA Emergency Operations Centre",
                    password_hash=hash_password("BhuvanAdmin#2026"),
                ),
                User(
                    username="operator",
                    full_name="R. Verma (GIS Drone Operator)",
                    role="operator",
                    organization="Bihar SDMA Tactical Cell",
                    password_hash=hash_password("Operator#2026"),
                ),
            ]
        )
        db.commit()

    if db.query(DisasterEvent).first():
        return

    event = DisasterEvent(
        event_code="IND-FLD-2024-PATNA",
        title="Ganga–Punpun Basin Monsoon Flood Response (Patna Demonstration)",
        disaster_type="flood",
        state_name="Bihar",
        district_name="Patna",
        center_lat=25.5965,
        center_lon=85.1545,
        bbox_geojson={
            "type": "Polygon",
            "coordinates": [[[85.03, 25.55], [85.23, 25.55], [85.23, 25.64], [85.03, 25.64], [85.03, 25.55]]],
        },
        status="active",
        data_origin="sample_demonstration",
    )
    db.add(event)
    db.flush()

    # Seed satellite dataset records
    for cat in SAMPLE_BHUVAN_CATALOG:
        db.add(
            SatelliteDataset(
                event_id=event.id,
                source_name=cat["source_name"],
                layer_name=cat["layer_name"],
                service_url=cat["service_url"],
                dataset_kind=cat["dataset_kind"],
                acquisition_date=cat["acquisition_date"],
                bbox=cat["bbox"],
                crs=cat["crs"],
                requires_auth=cat["requires_auth"],
                auth_note=cat["auth_note"],
                data_origin=cat["data_origin"],
                flood_area_sqkm=cat["flood_area_sqkm"],
                metadata_json={"region": cat["region"], "summary": cat["summary"]},
            )
        )

    # Seed Patna Hospitals & Emergency Shelters
    facilities_seed = [
        Facility(
            name="Patna Medical College & Hospital (PMCH)",
            facility_type="hospital",
            district="Patna",
            latitude=25.6208,
            longitude=85.1592,
            capacity=1200,
            available_beds=145,
            accessible_by_road=True,
            source_attribution="OSM / Bihar Health Dept Registry (Demo)",
        ),
        Facility(
            name="AIIMS Patna Trauma & Emergency Wing",
            facility_type="hospital",
            district="Patna",
            latitude=25.5625,
            longitude=85.0410,
            capacity=960,
            available_beds=210,
            accessible_by_road=True,
            source_attribution="OSM / MoHFW Registry (Demo)",
        ),
        Facility(
            name="Nalanda Medical College Hospital (NMCH)",
            facility_type="hospital",
            district="Patna",
            latitude=25.5968,
            longitude=85.1972,
            capacity=750,
            available_beds=62,
            accessible_by_road=False,
            source_attribution="OSM / Bihar Health Dept Registry (Demo)",
        ),
        Facility(
            name="Gandhi Maidan High-Ground Relief Camp",
            facility_type="shelter",
            district="Patna",
            latitude=25.6190,
            longitude=85.1415,
            capacity=1500,
            available_beds=840,
            accessible_by_road=True,
            source_attribution="SDMA Shelter Inventory (Demo)",
        ),
        Facility(
            name="Patliputra Sports Complex Flood Shelter",
            facility_type="shelter",
            district="Patna",
            latitude=25.6038,
            longitude=85.1578,
            capacity=800,
            available_beds=420,
            accessible_by_road=True,
            source_attribution="SDMA Shelter Inventory (Demo)",
        ),
        Facility(
            name="Zero Mile NDRF Forward Staging Hub",
            facility_type="staging_hub",
            district="Patna",
            latitude=25.5820,
            longitude=85.1920,
            capacity=400,
            available_beds=300,
            accessible_by_road=True,
            source_attribution="NDRF 9th Bn Staging Registry (Demo)",
        ),
    ]
    db.add_all(facilities_seed)

    # Seed Rescue Resources
    resources_seed = [
        RescueResource(
            resource_type="rescue_boat",
            unit_name="NDRF 9th Bn Inflatable OBM Boats (Alpha)",
            quantity_available=8,
            capacity_per_unit=10,
            base_location="Zero Mile NDRF Hub, Patna",
            latitude=25.5820,
            longitude=85.1920,
            status="available",
        ),
        RescueResource(
            resource_type="rescue_team",
            unit_name="SDRF Flood Swift-Water Team 01",
            quantity_available=6,
            capacity_per_unit=12,
            base_location="Gandhi Maidan Relief Camp",
            latitude=25.6190,
            longitude=85.1415,
            status="available",
        ),
        RescueResource(
            resource_type="ambulance",
            unit_name="108 ALS Emergency Ambulances (Patna Central)",
            quantity_available=5,
            capacity_per_unit=2,
            base_location="PMCH Emergency Bay",
            latitude=25.6208,
            longitude=85.1592,
            status="available",
        ),
        RescueResource(
            resource_type="medical_team",
            unit_name="AIIMS Mobile Flood Triage Unit",
            quantity_available=4,
            capacity_per_unit=25,
            base_location="AIIMS Phulwari Campus",
            latitude=25.5625,
            longitude=85.0410,
            status="available",
        ),
        RescueResource(
            resource_type="emergency_supplies",
            unit_name="NDMA Dry Ration & Water Purification Kits",
            quantity_available=25,
            capacity_per_unit=50,
            base_location="Patliputra Sports Complex",
            latitude=25.6038,
            longitude=85.1578,
            status="available",
        ),
    ]
    db.add_all(resources_seed)
    db.flush()

    # Run our real 6-agent pipeline once on the sample post-flood drone image so the dashboard starts populated
    # with real AI detections, flood segmentation, NavIC telemetry, and LangGraph agent execution logs!
    demo_nmea = "$GIGGA,055000.00,2535.6700,N,08509.1800,E,1,09,1.1,68.4,M,-52.0,M,,*6D"
    demo_upload = DroneUpload(
        event_id=event.id,
        filename=sample_assets["post_image"].name,
        stored_path=str(sample_assets["post_image"]),
        before_path=str(sample_assets["pre_image"]),
        media_type="image",
        disaster_type="flood",
        region_name="Kankarbagh Pump House Sector, Patna",
        latitude=25.5945,
        longitude=85.1530,
        altitude_m=88.0,
        gimbal_pitch_deg=-75.0,
        heading_deg=18.0,
        telemetry_json={
            "receiver_model": "Accord NavIC+GNSS Dual-Band L5+S Rover",
            "constellation": "NavIC+Multi-GNSS",
            "hdop": 1.1,
            "reported_accuracy_m": 3.2,
            "raw_nmea": demo_nmea,
        },
        positioning_source="NavIC+Multi-GNSS",
        navic_verified=True,
        positional_accuracy_m=3.2,
        status="completed",
        data_origin="sample_demonstration",
        uploaded_by="system_demo",
    )
    db.add(demo_upload)
    db.flush()

    db.add(
        GeoCoordinate(
            upload_id=demo_upload.id,
            latitude=25.5945,
            longitude=85.1530,
            altitude_m=88.0,
            constellation="NavIC+Multi-GNSS",
            navic_verified=True,
            receiver_model="Accord NavIC+GNSS Dual-Band L5+S Rover",
            hdop=1.1,
            reported_accuracy_m=3.2,
            raw_nmea=demo_nmea,
            wkt_point="POINT(85.153 25.5945)",
        )
    )

    from agents.orchestrator import run_agent_pipeline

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

    flood_poly = {
        "type": "Polygon",
        "coordinates": [[[85.148, 25.590], [85.161, 25.590], [85.161, 25.600], [85.148, 25.600], [85.148, 25.590]]],
    }

    final_state = run_agent_pipeline(
        {
            "run_id": "RUN-DEMO-PATNA-01",
            "upload_id": demo_upload.id,
            "event_id": event.id,
            "disaster_type": "flood",
            "region_name": demo_upload.region_name,
            "media_type": "image",
            "media_path": demo_upload.stored_path,
            "before_path": demo_upload.before_path,
            "telemetry": {
                "latitude": demo_upload.latitude,
                "longitude": demo_upload.longitude,
                "altitude_m": demo_upload.altitude_m,
                "gimbal_pitch_deg": demo_upload.gimbal_pitch_deg,
                "heading_deg": demo_upload.heading_deg,
                **(demo_upload.telemetry_json or {}),
            },
            "facilities": facilities_dicts,
            "resources": resources_dicts,
            "blocked_polygons": [flood_poly],
        }
    )

    demo_upload.annotated_path = final_state["vision_result"].get("annotated_path")

    for det in final_state["georef_result"]["georeferenced_detections"]:
        db.add(
            ObjectDetection(
                upload_id=demo_upload.id,
                event_id=event.id,
                object_class=det["object_class"],
                confidence=det["confidence"],
                bbox_xyxy=det["bbox_xyxy"],
                frame_index=det.get("frame_index", 0),
                latitude=det.get("latitude"),
                longitude=det.get("longitude"),
                positional_uncertainty_m=det.get("positional_uncertainty_m"),
                georef_method=det.get("georef_method", "unavailable"),
                source_attribution=f"Drone Demo ({det.get('detector', 'cv')})",
                data_origin="sample_demonstration",
            )
        )

    dmg = final_state["damage_result"]
    db.add(
        DamageAssessment(
            upload_id=demo_upload.id,
            event_id=event.id,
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
            source_attribution="BhuvanRakshak Flood Segmentation + Before/After Demo",
        )
    )

    risk = final_state["risk_result"]
    counts = final_state["vision_result"].get("counts", {})
    zone1 = RiskZone(
        event_id=event.id,
        upload_id=demo_upload.id,
        zone_code="PATNA-ZONE-01",
        zone_name="Kankarbagh Pump House & Colony (Demo)",
        center_lat=25.5945,
        center_lon=85.1530,
        polygon_geojson=flood_poly,
        people_impact=risk["people_impact"],
        damage_severity=risk["damage_severity"],
        flood_severity=risk["flood_severity"],
        access_difficulty=risk["access_difficulty"],
        risk_score=risk["risk_score"],
        risk_category=risk["risk_category"],
        detected_people_count=counts.get("person", 0),
        detected_vehicles_count=counts.get("vehicle", 0),
        affected_buildings_count=dmg["buildings_with_indicators"],
        explanation=risk["explanation"],
        response_priority=risk["response_priority"],
        data_origin="sample_demonstration",
    )
    # Add two additional contextual regional sectors for multi-zone triage comparison
    zone2 = RiskZone(
        event_id=event.id,
        zone_code="PATNA-ZONE-02",
        zone_name="Raghopur Diara Riverine Belt (Sample)",
        center_lat=25.5885,
        center_lon=85.2060,
        polygon_geojson={
            "type": "Polygon",
            "coordinates": [[[85.195, 25.581], [85.218, 25.581], [85.218, 25.596], [85.195, 25.596], [85.195, 25.581]]],
        },
        people_impact=75.0,
        damage_severity=68.0,
        flood_severity=82.0,
        access_difficulty=85.0,
        risk_score=75.8,
        risk_category="High",
        detected_people_count=6,
        detected_vehicles_count=1,
        affected_buildings_count=9,
        explanation="Zone scored 75.8/100 (High — demo threshold) due to high riverine flood severity (82) and road severance (85).",
        response_priority=2,
        data_origin="sample_demonstration",
    )
    zone3 = RiskZone(
        event_id=event.id,
        zone_code="PATNA-ZONE-03",
        zone_name="Danapur Cantt Fringe Sector (Sample)",
        center_lat=25.6310,
        center_lon=85.0520,
        polygon_geojson={
            "type": "Polygon",
            "coordinates": [[[85.044, 25.625], [85.060, 25.625], [85.060, 25.637], [85.044, 25.637], [85.044, 25.625]]],
        },
        people_impact=25.0,
        damage_severity=22.0,
        flood_severity=30.0,
        access_difficulty=20.0,
        risk_score=24.35,
        risk_category="Low",
        detected_people_count=2,
        detected_vehicles_count=3,
        affected_buildings_count=1,
        explanation="Zone scored 24.35/100 (Low — demo threshold); elevated Bailey Road remains passable.",
        response_priority=4,
        data_origin="sample_demonstration",
    )
    db.add_all([zone1, zone2, zone3])
    db.flush()

    for rec in final_state["agent_records"]:
        db.add(
            AgentExecution(
                run_id=final_state["run_id"],
                upload_id=demo_upload.id,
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
            zone_id=zone1.id,
            priority_rank=1,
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
