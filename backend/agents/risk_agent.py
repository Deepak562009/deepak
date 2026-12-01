"""Agent 4: Risk Prioritisation Agent (Transparent deterministic 0-100 risk formula)."""

from __future__ import annotations

import time
from typing import Any, Dict

from agents.state import DisasterGraphState
from config import RISK_THRESHOLDS, RISK_WEIGHTS


def calculate_transparent_risk(
    people_count: int,
    damage_severity: float,
    flood_coverage_pct: float,
    access_difficulty: float,
) -> Dict[str, Any]:
    """Calculate transparent risk score:
    Risk Score = (0.35 * People Impact) + (0.30 * Damage Severity) + (0.20 * Flood Severity) + (0.15 * Access Difficulty)
    """
    people_impact = round(min(100.0, people_count * 12.5), 1)
    dmg_norm = round(min(100.0, max(0.0, float(damage_severity))), 1)
    flood_sev = round(min(100.0, max(0.0, float(flood_coverage_pct) * 1.45)), 1)
    access_diff = round(min(100.0, max(0.0, float(access_difficulty))), 1)

    risk_score = round(
        RISK_WEIGHTS["people_impact"] * people_impact
        + RISK_WEIGHTS["damage_severity"] * dmg_norm
        + RISK_WEIGHTS["flood_severity"] * flood_sev
        + RISK_WEIGHTS["access_difficulty"] * access_diff,
        2,
    )

    if risk_score >= RISK_THRESHOLDS["critical"]:
        category = "Critical"
        priority = 1
    elif risk_score >= RISK_THRESHOLDS["high"]:
        category = "High"
        priority = 2
    elif risk_score >= RISK_THRESHOLDS["medium"]:
        category = "Medium"
        priority = 3
    else:
        category = "Low"
        priority = 4

    explanation = (
        f"Zone scored {risk_score}/100 ({category} — demo threshold) from: "
        f"People Impact {people_impact} (35%, {people_count} detected), "
        f"Damage Severity {dmg_norm} (30%), Flood Severity {flood_sev} (20%, {flood_coverage_pct}% coverage), "
        f"and Access Difficulty {access_diff} (15%)."
    )
    return {
        "people_impact": people_impact,
        "damage_severity": dmg_norm,
        "flood_severity": flood_sev,
        "access_difficulty": access_diff,
        "risk_score": risk_score,
        "risk_category": category,
        "response_priority": priority,
        "explanation": explanation,
    }


def run_risk_agent(state: DisasterGraphState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    counts = state["vision_result"].get("counts", {})
    dmg = state["damage_result"]
    spatial = state["spatial_result"]

    people_count = int(counts.get("person", 0))
    risk = calculate_transparent_risk(
        people_count=people_count,
        damage_severity=dmg["damage_severity_score"],
        flood_coverage_pct=dmg["flood_coverage_pct"],
        access_difficulty=spatial["access_difficulty_score"],
    )

    logs = [
        "Evaluated transparent deterministic risk formula with weights (0.35, 0.30, 0.20, 0.15).",
        risk["explanation"],
        "Note: Thresholds (80+ Critical, 60-79 High, 30-59 Medium, 0-29 Low) are configurable demonstration settings.",
    ]
    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))

    record = {
        "agent_number": 4,
        "agent_name": "Risk Prioritisation Agent",
        "status": "completed",
        "progress_pct": 100,
        "input_summary": {
            "detected_people": people_count,
            "damage_severity_score": dmg["damage_severity_score"],
            "flood_coverage_pct": dmg["flood_coverage_pct"],
            "access_difficulty_score": spatial["access_difficulty_score"],
        },
        "output_summary": risk,
        "logs": logs,
        "duration_ms": duration_ms,
    }

    return {
        "risk_result": risk,
        "agent_records": [*(state.get("agent_records") or []), record],
    }
