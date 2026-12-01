"""Deterministic constrained emergency resource allocation planner with human-in-the-loop gate."""

from __future__ import annotations

from typing import Any, Dict, List


def plan_zone_resources(
    risk_score: float,
    risk_category: str,
    people_count: int,
    flood_coverage_pct: float,
    spatial_analysis: Dict[str, Any],
    available_resources: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Allocate available rescue boats, teams, ambulances, medical teams, and supplies deterministically.

    Never invents non-existent units beyond what administrators registered; if inventory is
    insufficient, explicitly logs the shortfall so command staff can request mutual aid.
    """
    hosp = spatial_analysis.get("nearest_hospital")
    shelt = spatial_analysis.get("nearest_shelter")
    route = (hosp or {}).get("route") or (shelt or {}).get("route") or {}
    route_status = route.get("route_status", "accessible")
    needs_boats = flood_coverage_pct >= 25.0 or "boat_required" in route_status

    # Deterministic demand targets constrained by safety thresholds
    desired = {
        "rescue_boat": max(1, (people_count + 4) // 5) if needs_boats else 0,
        "rescue_team": 2 if risk_score >= 60.0 else 1,
        "medical_team": 1 if (people_count >= 2 or risk_score >= 55.0) else 0,
        "ambulance": 0 if "boat_required" in route_status else (2 if risk_score >= 70.0 else 1),
        "emergency_supplies": max(1, (people_count + 9) // 10),
    }

    allocated: List[Dict[str, Any]] = []
    shortfalls: List[str] = []

    by_type: Dict[str, List[Dict[str, Any]]] = {}
    for res in available_resources:
        if res.get("status", "available") != "deployed" and int(res.get("quantity_available", 0)) > 0:
            by_type.setdefault(res["resource_type"], []).append(res)

    for rtype, req_qty in desired.items():
        if req_qty <= 0:
            continue
        remaining = req_qty
        for unit in by_type.get(rtype, []):
            avail = int(unit["quantity_available"])
            take = min(avail, remaining)
            if take > 0:
                allocated.append(
                    {
                        "resource_id": unit.get("id"),
                        "resource_type": rtype,
                        "unit_name": unit["unit_name"],
                        "base_location": unit["base_location"],
                        "allocated_quantity": take,
                    }
                )
                remaining -= take
            if remaining == 0:
                break
        if remaining > 0:
            shortfalls.append(f"{rtype}: short by {remaining} unit(s)")

    hosp_summary = (
        {
            "name": hosp["name"],
            "distance_km": hosp["route"]["distance_km"],
            "eta_min": hosp["route"]["estimated_eta_min"],
            "available_beds": hosp.get("available_beds"),
            "route_status": hosp["route"]["route_status"],
            "road_segments": hosp["route"]["road_segments"],
        }
        if hosp
        else None
    )
    shelt_summary = (
        {
            "name": shelt["name"],
            "distance_km": shelt["route"]["distance_km"],
            "eta_min": shelt["route"]["estimated_eta_min"],
            "available_beds": shelt.get("available_beds"),
            "route_status": shelt["route"]["route_status"],
        }
        if shelt
        else None
    )

    detour_note = ""
    if route.get("blocked_segments_avoided"):
        detour_note = f" Avoiding flooded segments: {', '.join(route['blocked_segments_avoided'])}."
    shortfall_note = f" Resource shortfalls requiring NDRF/SDRF reinforcement: {'; '.join(shortfalls)}." if shortfalls else ""

    explanation = (
        f"Priority {risk_category} ({risk_score}/100): Recommended {len(allocated)} resource assignment(s) "
        f"for ~{people_count} detected person(s) with {flood_coverage_pct}% flood inundation. "
        f"Access mode: {route_status}.{detour_note}{shortfall_note}"
    )

    return {
        "recommended_resources": allocated,
        "shortfalls": shortfalls,
        "nearest_hospital": hosp_summary,
        "nearest_shelter": shelt_summary,
        "route_status": route_status,
        "route_geojson": route.get("geojson"),
        "explanation": explanation,
        "human_approval_status": "pending_human_review",
    }
