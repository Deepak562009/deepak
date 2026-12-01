"""Agent 6: Emergency Response Agent (Deterministic constrained resource recommendation)."""

from __future__ import annotations

import time
from typing import Any, Dict

from agents.state import DisasterGraphState
from planning.resource_planner import plan_zone_resources


def run_rescue_agent(state: DisasterGraphState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    counts = state["vision_result"].get("counts", {})
    dmg = state["damage_result"]
    risk = state["risk_result"]
    spatial = state["spatial_result"]
    resources = state.get("resources") or []

    plan = plan_zone_resources(
        risk_score=risk["risk_score"],
        risk_category=risk["risk_category"],
        people_count=int(counts.get("person", 0)),
        flood_coverage_pct=float(dmg["flood_coverage_pct"]),
        spatial_analysis=spatial,
        available_resources=resources,
    )

    logs = [
        f"Synthesized outputs from Vision, Damage, Georef, Risk ({risk['risk_score']}/100), and Spatial agents.",
        plan["explanation"],
        "Safety gate: Recommendation set to `pending_human_review` — operator confirmation required prior to dispatch.",
    ]
    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))

    record = {
        "agent_number": 6,
        "agent_name": "Emergency Response Agent",
        "status": "completed",
        "progress_pct": 100,
        "input_summary": {
            "risk_score": risk["risk_score"],
            "risk_category": risk["risk_category"],
            "available_resource_units": len(resources),
        },
        "output_summary": {
            "recommended_resources": plan["recommended_resources"],
            "route_status": plan["route_status"],
            "human_approval_status": "pending_human_review",
        },
        "logs": logs,
        "duration_ms": duration_ms,
    }

    return {
        "rescue_result": plan,
        "agent_records": sorted([*(state.get("agent_records") or []), record], key=lambda r: r["agent_number"]),
    }
