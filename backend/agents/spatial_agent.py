"""Agent 5: Spatial Analysis Agent (Hospitals, shelters, flooded road detours via OSM graph)."""

from __future__ import annotations

import time
from typing import Any, Dict

from agents.state import DisasterGraphState
from geospatial.map_service import analyze_zone_accessibility


def run_spatial_agent(state: DisasterGraphState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    navic_info = state["georef_result"]["navic_info"]
    # Fallback to Patna sector reference center only for spatial routing lookup if upload lacked GNSS
    zone_lat = navic_info.get("latitude") or 25.5965
    zone_lon = navic_info.get("longitude") or 85.1545
    coord_inferred = navic_info.get("latitude") is None

    facilities = state.get("facilities") or []
    blocked_polygons = state.get("blocked_polygons") or []

    spatial = analyze_zone_accessibility(
        zone_lat=float(zone_lat),
        zone_lon=float(zone_lon),
        facilities=facilities,
        blocked_polygons=blocked_polygons,
    )

    hosp = spatial.get("nearest_hospital")
    shelt = spatial.get("nearest_shelter")
    logs = [
        f"Evaluated {len(facilities)} registered hospitals/shelters around ({zone_lat:.4f}, {zone_lon:.4f})"
        + (" [using regional center fallback due to missing upload GNSS]." if coord_inferred else "."),
    ]
    if hosp:
        logs.append(
            f"Nearest accessible hospital: {hosp['name']} ({hosp['route']['distance_km']} km, "
            f"status={hosp['route']['route_status']}, ETA={hosp['route']['estimated_eta_min']} min)."
        )
    if shelt:
        logs.append(
            f"Nearest shelter: {shelt['name']} ({shelt['route']['distance_km']} km, "
            f"capacity={shelt['available_beds']}/{shelt['capacity']})."
        )

    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))
    record = {
        "agent_number": 5,
        "agent_name": "Spatial Analysis Agent",
        "status": "completed",
        "progress_pct": 100,
        "input_summary": {
            "query_lat": zone_lat,
            "query_lon": zone_lon,
            "facilities_checked": len(facilities),
            "flood_polygons_checked": len(blocked_polygons),
        },
        "output_summary": {
            "nearest_hospital_name": hosp["name"] if hosp else None,
            "hospital_route_status": hosp["route"]["route_status"] if hosp else None,
            "nearest_shelter_name": shelt["name"] if shelt else None,
            "access_difficulty_score": spatial["access_difficulty_score"],
        },
        "logs": logs,
        "duration_ms": duration_ms,
    }

    return {
        "spatial_result": {**spatial, "zone_lat": zone_lat, "zone_lon": zone_lon},
        "agent_records": [*(state.get("agent_records") or []), record],
    }
