"""Agent 1: Vision Detection Agent (YOLO + OpenCV detection on drone images/videos)."""

from __future__ import annotations

from pathlib import Path
import time
from typing import Any, Dict

from agents.state import DisasterGraphState
from detection.yolo_detector import run_image_detection
from detection.video_processor import process_drone_video


def run_vision_agent(state: DisasterGraphState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    media_path = Path(state["media_path"])
    media_type = state.get("media_type", "image")
    upload_id = state["upload_id"]
    logs = [
        f"Loaded {media_type} asset `{media_path.name}` for computer vision inference.",
        "Running Ultralytics YOLO + OpenCV aerial rooftop/rescue-cue detector.",
    ]

    if media_type == "video":
        res = process_drone_video(
            video_path=media_path,
            output_name=f"annotated_upload_{upload_id}.mp4",
            sample_every_n_frames=5,
            max_frames=90,
        )
        counts = res.get("peak_counts", {})
        inspection_image_path = res.get("keyframe_path")
    else:
        res = run_image_detection(
            image_path=media_path,
            output_name=f"annotated_upload_{upload_id}.png",
        )
        counts = res.get("counts", {})
        inspection_image_path = str(media_path)

    logs.append(
        f"Detection engine `{res['engine_used']}` completed: "
        f"{counts.get('person', 0)} people, {counts.get('vehicle', 0)} vehicles, "
        f"{counts.get('building', 0)} buildings, {counts.get('boat', 0)} boats."
    )
    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))

    record = {
        "agent_number": 1,
        "agent_name": "Vision Detection Agent",
        "status": "completed",
        "progress_pct": 100,
        "input_summary": {
            "media_file": media_path.name,
            "media_type": media_type,
            "disaster_type": state.get("disaster_type", "flood"),
        },
        "output_summary": {
            "engine_used": res["engine_used"],
            "counts": counts,
            "total_detections": len(res.get("detections", [])),
            "annotated_url": res.get("annotated_url"),
        },
        "logs": logs,
        "duration_ms": duration_ms,
    }

    return {
        "vision_result": {**res, "counts": counts, "inspection_image_path": inspection_image_path},
        "agent_records": [*(state.get("agent_records") or []), record],
    }
