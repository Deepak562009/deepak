"""Agent 2: Damage Assessment Agent (Flood segmentation + infrastructure indicator analysis)."""

from __future__ import annotations

from pathlib import Path
import time
from typing import Any, Dict

from agents.state import DisasterGraphState
from damage.flood_detection import segment_flood_extent
from damage.damage_analyzer import analyze_damage_indicators


def run_damage_agent(state: DisasterGraphState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    vision_res = state["vision_result"]
    upload_id = state["upload_id"]
    inspect_path = Path(vision_res["inspection_image_path"])
    before_raw = state.get("before_path")
    before_path = Path(before_raw) if before_raw else None

    logs = [
        f"Segmenting floodwater footprint on `{inspect_path.name}` via HSV+LAB+GradientSmoothness model.",
    ]
    flood_seg = segment_flood_extent(
        image_path=inspect_path,
        output_name=f"flood_mask_upload_{upload_id}.png",
    )
    logs.append(
        f"Flood segmentation complete: {flood_seg['flood_coverage_pct']}% frame inundation "
        f"(~{flood_seg['estimated_flood_area_sqkm']} sq km at nominal GSD)."
    )

    dmg = analyze_damage_indicators(
        post_image_path=inspect_path,
        detections=vision_res.get("detections", []),
        flood_seg=flood_seg,
        before_image_path=before_path,
    )
    logs.append(
        f"Damage indicator score: {dmg['damage_severity_score']}/100 ({dmg['damage_classification']}); "
        f"{dmg['buildings_with_indicators']} buildings with flood-encirclement indicators, "
        f"{dmg['road_blockages_detected']} potential road blockages."
    )
    logs.append(dmg["limitations_note"])

    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))
    record = {
        "agent_number": 2,
        "agent_name": "Damage Assessment Agent",
        "status": "completed",
        "progress_pct": 100,
        "input_summary": {
            "inspection_frame": inspect_path.name,
            "before_baseline_provided": before_path is not None,
            "detected_buildings": vision_res.get("counts", {}).get("building", 0),
        },
        "output_summary": {
            "flood_coverage_pct": dmg["flood_coverage_pct"],
            "damage_severity_score": dmg["damage_severity_score"],
            "damage_classification": dmg["damage_classification"],
            "buildings_with_indicators": dmg["buildings_with_indicators"],
            "road_blockages_detected": dmg["road_blockages_detected"],
            "flood_mask_url": dmg.get("flood_mask_url"),
        },
        "logs": logs,
        "duration_ms": duration_ms,
    }

    return {
        "damage_result": dmg,
        "agent_records": [*(state.get("agent_records") or []), record],
    }
