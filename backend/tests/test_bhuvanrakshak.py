"""Automated test suite for BhuvanRakshak AI backend, agents, NavIC, georeferencing & APIs."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from agents.risk_agent import calculate_transparent_risk
from geospatial.georeferencing import evaluate_georeferencing_accuracy
from geospatial.navic_receiver import validate_navic_telemetry
from main import app


def test_risk_formula_exact_and_thresholds():
    res = calculate_transparent_risk(
        people_count=6,          # 6 * 12.5 = 75.0
        damage_severity=70.0,    # 70.0
        flood_coverage_pct=50.0, # min(100, 50*1.45) = 72.5
        access_difficulty=60.0,  # 60.0
    )
    expected = round(0.35 * 75.0 + 0.30 * 70.0 + 0.20 * 72.5 + 0.15 * 60.0, 2)
    assert res["risk_score"] == expected
    assert res["risk_category"] == "High"

    crit = calculate_transparent_risk(people_count=8, damage_severity=90.0, flood_coverage_pct=70.0, access_difficulty=85.0)
    assert crit["risk_score"] >= 80.0
    assert crit["risk_category"] == "Critical"


def test_navic_integrity_never_falsely_labels_standard_gps():
    # Standard GPS NMEA must NOT be marked NavIC verified
    gps_res = validate_navic_telemetry(
        constellation="NavIC",  # Claimed NavIC without GI or receiver evidence!
        receiver_model="Generic GPS Module",
        raw_nmea="$GPGGA,061200.00,2535.6700,N,08509.1800,E,1,08,1.2,65.0,M,-52.0,M,,*76",
    )
    assert gps_res["valid"] is True
    assert gps_res["navic_verified"] is False
    assert "Unverified NavIC Claim" in gps_res["constellation"]

    # Verified GI NMEA + NavIC receiver MUST pass
    navic_res = validate_navic_telemetry(
        constellation="NavIC+Multi-GNSS",
        receiver_model="Accord NavIC+GNSS L5+S Rover",
        raw_nmea="$GIGGA,061200.00,2535.6700,N,08509.1800,E,1,09,1.1,68.4,M,-52.0,M,,*64",
    )
    assert navic_res["valid"] is True
    assert navic_res["navic_verified"] is True


def test_georeferencing_meets_10m_target():
    eval_res = evaluate_georeferencing_accuracy(
        drone_lat=25.5945,
        drone_lon=85.1530,
        altitude_m=85.0,
        gimbal_pitch_deg=-75.0,
        heading_deg=0.0,
        image_width=1280,
        image_height=720,
        gcp_pairs=[],
    )
    assert eval_res["gcp_count"] >= 3
    assert eval_res["meets_10m_target"] is True
    assert eval_res["mean_positional_error_m"] <= 10.0


def test_full_api_workflow_and_exports():
    with TestClient(app) as client:
        # 1. Health & Overview
        assert client.get("/api/health").status_code == 200
        ov = client.get("/api/overview")
        assert ov.status_code == 200
        assert ov.json()["kpis"]["flood_affected_zones"] >= 1

        # 2. Protected upload requires auth
        unauth = client.post("/api/upload/sample?media_kind=image")
        assert unauth.status_code == 401

        # 3. Demo operator token
        tok = client.post("/api/auth/demo-token")
        assert tok.status_code == 200
        headers = {"Authorization": f"Bearer {tok.json()['access_token']}"}

        # 4. Sample MP4 drone upload + full 6-agent LangGraph analysis
        up = client.post("/api/upload/sample?media_kind=video", headers=headers)
        assert up.status_code == 200
        upload_id = up.json()["upload_id"]

        an = client.post("/api/analyze", json={"upload_id": upload_id, "disaster_type": "flood"}, headers=headers)
        assert an.status_code == 200
        body = an.json()
        assert body["status"] == "completed"
        assert len(body["agents"]) == 6
        assert body["annotated_url"].endswith(".mp4")

        # 5. Agents, Zones, Satellite, Recommendations & Human Approval
        agents_resp = client.get(f"/api/agents/status?run_id={body['run_id']}")
        assert agents_resp.status_code == 200
        assert len(agents_resp.json()["agents"]) == 6

        sat_resp = client.get("/api/satellite/layers?include_live=false")
        assert sat_resp.status_code == 200
        assert len(sat_resp.json()["layers"]) >= 3

        recs = client.get("/api/recommendations").json()["recommendations"]
        assert len(recs) >= 1
        rec_id = recs[0]["id"]
        app_resp = client.post(
            f"/api/recommendations/{rec_id}/approve",
            json={"decision": "approved", "approval_notes": "Verified in pytest"},
            headers=headers,
        )
        assert app_resp.status_code == 200
        assert app_resp.json()["human_approval_status"] == "approved"

        # 6. CSV, GeoJSON & PDF exports
        csv_resp = client.get("/api/export/csv")
        assert csv_resp.status_code == 200
        assert "object_class,confidence" in csv_resp.text

        gj_resp = client.get("/api/export/geojson")
        assert gj_resp.status_code == 200
        assert gj_resp.json()["type"] == "FeatureCollection"

        pdf_resp = client.get("/api/reports?report_type=disaster&format=pdf")
        assert pdf_resp.status_code == 200
        assert pdf_resp.content[:4] == b"%PDF"
