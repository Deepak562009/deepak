"""Agent 3: Georeferencing Agent (NavIC/GNSS metadata + pinhole camera ground projection)."""

from __future__ import annotations

import time
from typing import Any, Dict, List

from agents.state import DisasterGraphState
from geospatial.georeferencing import project_pixel_to_ground
from geospatial.navic_receiver import validate_navic_telemetry


def run_geo_agent(state: DisasterGraphState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    telemetry = state.get("telemetry") or {}
    vision_res = state["vision_result"]
    detections = vision_res.get("detections", [])
    img_w = int(vision_res.get("image_width", 1280))
    img_h = int(vision_res.get("image_height", 720))

    navic_info = validate_navic_telemetry(
        latitude=telemetry.get("latitude"),
        longitude=telemetry.get("longitude"),
        altitude_m=telemetry.get("altitude_m"),
        constellation=telemetry.get("constellation"),
        receiver_model=telemetry.get("receiver_model"),
        hdop=telemetry.get("hdop"),
        reported_accuracy_m=telemetry.get("reported_accuracy_m"),
        raw_nmea=telemetry.get("raw_nmea"),
    )

    logs = [
        f"Positioning provenance check: {navic_info['constellation']} (NavIC verified: {navic_info['navic_verified']}).",
        navic_info["provenance_note"],
    ]

    georeferenced_detections: List[Dict[str, Any]] = []
    uncertainties: List[float] = []

    if navic_info["valid"]:
        alt = float(telemetry.get("altitude_m") or navic_info.get("altitude_m") or 85.0)
        pitch = float(telemetry.get("gimbal_pitch_deg") or -75.0)
        heading = float(telemetry.get("heading_deg") or 0.0)
        rx_acc = float(navic_info.get("reported_accuracy_m") or 6.0)

        for det in detections:
            x1, y1, x2, y2 = det["bbox_xyxy"]
            cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            proj = project_pixel_to_ground(
                pixel_x=cx,
                pixel_y=cy,
                image_width=img_w,
                image_height=img_h,
                drone_lat=float(navic_info["latitude"]),
                drone_lon=float(navic_info["longitude"]),
                altitude_agl_m=alt,
                gimbal_pitch_deg=pitch,
                heading_deg=heading,
                receiver_accuracy_m=rx_acc,
            )
            if proj["uncertainty_m"] is not None:
                uncertainties.append(proj["uncertainty_m"])
            georeferenced_detections.append(
                {
                    **det,
                    "latitude": proj["latitude"],
                    "longitude": proj["longitude"],
                    "positional_uncertainty_m": proj["uncertainty_m"],
                    "georef_method": f"{proj['method']} ({navic_info['constellation']})",
                }
            )
        mean_unc = round(sum(uncertainties) / len(uncertainties), 2) if uncertainties else rx_acc
        logs.append(
            f"Projected {len(georeferenced_detections)} detections using altitude={alt}m, "
            f"pitch={pitch}deg, heading={heading}deg; mean uncertainty={mean_unc}m."
        )
    else:
        mean_unc = None
        for det in detections:
            georeferenced_detections.append(
                {
                    **det,
                    "latitude": None,
                    "longitude": None,
                    "positional_uncertainty_m": None,
                    "georef_method": "unavailable_missing_gnss_metadata",
                }
            )
        logs.append("WARNING: No GNSS/NavIC coordinates provided; detections retained in pixel coordinates only.")

    duration_ms = max(1, int((time.perf_counter() - t0) * 1000))
    record = {
        "agent_number": 3,
        "agent_name": "Georeferencing Agent",
        "status": "completed",
        "progress_pct": 100,
        "input_summary": {
            "detections_in": len(detections),
            "receiver_model": navic_info["receiver_model"],
            "altitude_m": telemetry.get("altitude_m"),
        },
        "output_summary": {
            "constellation": navic_info["constellation"],
            "navic_verified": navic_info["navic_verified"],
            "georeferenced_count": len([d for d in georeferenced_detections if d["latitude"] is not None]),
            "mean_uncertainty_m": mean_unc,
            "drone_lat": navic_info["latitude"],
            "drone_lon": navic_info["longitude"],
        },
        "logs": logs,
        "duration_ms": duration_ms,
    }

    return {
        "georef_result": {
            "navic_info": navic_info,
            "georeferenced_detections": georeferenced_detections,
            "mean_uncertainty_m": mean_unc,
        },
        "agent_records": [*(state.get("agent_records") or []), record],
    }
