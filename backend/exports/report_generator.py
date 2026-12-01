"""Export generators: CSV detections, GeoJSON spatial features, and PDF/Markdown disaster reports."""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone
from typing import Any, Dict, List

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib import colors


def export_detections_csv(detections: List[Dict[str, Any]]) -> str:
    """Serialize detection records to CSV including coordinates, uncertainty, and attribution."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "upload_id",
            "object_class",
            "confidence",
            "bbox_xyxy",
            "frame_index",
            "latitude",
            "longitude",
            "positional_uncertainty_m",
            "georef_method",
            "source_attribution",
            "data_origin",
            "detected_at",
        ]
    )
    for d in detections:
        writer.writerow(
            [
                d.get("id"),
                d.get("upload_id"),
                d.get("object_class"),
                d.get("confidence"),
                json.dumps(d.get("bbox_xyxy")),
                d.get("frame_index"),
                d.get("latitude"),
                d.get("longitude"),
                d.get("positional_uncertainty_m"),
                d.get("georef_method"),
                d.get("source_attribution"),
                d.get("data_origin"),
                d.get("detected_at"),
            ]
        )
    return buf.getvalue()


def export_disaster_geojson(
    detections: List[Dict[str, Any]],
    risk_zones: List[Dict[str, Any]],
    facilities: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Build an RFC-7946 GeoJSON FeatureCollection covering detections, risk zones, and facilities."""
    features: List[Dict[str, Any]] = []

    for z in risk_zones:
        features.append(
            {
                "type": "Feature",
                "geometry": z["polygon_geojson"],
                "properties": {
                    "feature_type": "risk_zone",
                    "zone_code": z["zone_code"],
                    "zone_name": z["zone_name"],
                    "risk_score": z["risk_score"],
                    "risk_category": z["risk_category"],
                    "people_impact": z["people_impact"],
                    "damage_severity": z["damage_severity"],
                    "flood_severity": z["flood_severity"],
                    "access_difficulty": z["access_difficulty"],
                    "data_origin": z.get("data_origin"),
                },
            }
        )

    for d in detections:
        if d.get("latitude") is None or d.get("longitude") is None:
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(d["longitude"]), float(d["latitude"])],
                },
                "properties": {
                    "feature_type": "object_detection",
                    "id": d.get("id"),
                    "object_class": d.get("object_class"),
                    "confidence": d.get("confidence"),
                    "positional_uncertainty_m": d.get("positional_uncertainty_m"),
                    "georef_method": d.get("georef_method"),
                    "source_attribution": d.get("source_attribution"),
                    "detected_at": d.get("detected_at"),
                },
            }
        )

    for f in facilities:
        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(f["longitude"]), float(f["latitude"])],
                },
                "properties": {
                    "feature_type": f["facility_type"],
                    "name": f["name"],
                    "district": f["district"],
                    "available_beds": f["available_beds"],
                    "accessible_by_road": f["accessible_by_road"],
                },
            }
        )

    return {
        "type": "FeatureCollection",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "crs_note": "WGS84 (EPSG:4326)",
        "features": features,
    }


def generate_pdf_report(
    report_type: str,
    zones: List[Dict[str, Any]],
    recommendations: List[Dict[str, Any]],
    detections_summary: Dict[str, int],
    satellite_summary: List[Dict[str, Any]],
) -> bytes:
    """Render a clean, structured PDF report for Disaster Assessment, Risk, or Emergency Response."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=f"BhuvanRakshak AI - {report_type}")
    styles = getSampleStyleSheet()
    elements = []

    title_map = {
        "disaster": "BhuvanRakshak AI - Disaster Assessment Report",
        "risk": "BhuvanRakshak AI - Risk Prioritisation Report",
        "response": "BhuvanRakshak AI - Emergency Response & Resource Plan",
    }
    elements.append(Paragraph(title_map.get(report_type, "BhuvanRakshak AI Report"), styles["Title"]))
    elements.append(
        Paragraph(
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | "
            "Tagline: From Space Intelligence to Ground-Level Rescue",
            styles["Normal"],
        )
    )
    elements.append(Spacer(1, 12))
    elements.append(
        Paragraph(
            "Data Integrity Notice: Risk thresholds (80+ Critical, 60-79 High, 30-59 Medium, 0-29 Low) are "
            "configurable demonstration parameters. All emergency resource deployments require human verification.",
            styles["Italic"],
        )
    )
    elements.append(Spacer(1, 14))

    # Detection Summary
    elements.append(Paragraph("1. Computer Vision Detection Summary", styles["Heading2"]))
    det_rows = [["Object Class", "Count"]] + [[k.title(), str(v)] for k, v in detections_summary.items()]
    t_det = Table(det_rows, colWidths=[220, 120])
    t_det.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ]
        )
    )
    elements.append(t_det)
    elements.append(Spacer(1, 14))

    # Risk Zones
    elements.append(Paragraph("2. Risk Prioritisation Matrix", styles["Heading2"]))
    z_rows = [["Zone", "Score", "Category", "People", "Damage", "Flood", "Access"]]
    for z in zones[:15]:
        z_rows.append(
            [
                z["zone_name"][:28],
                f"{z['risk_score']}",
                z["risk_category"],
                f"{z['people_impact']}",
                f"{z['damage_severity']}",
                f"{z['flood_severity']}",
                f"{z['access_difficulty']}",
            ]
        )
    t_z = Table(z_rows, colWidths=[150, 48, 58, 48, 52, 48, 48])
    t_z.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]
        )
    )
    elements.append(t_z)
    elements.append(Spacer(1, 14))

    # Recommendations
    elements.append(Paragraph("3. Emergency Response Recommendations (Human Verification Status)", styles["Heading2"]))
    for rec in recommendations[:10]:
        elements.append(
            Paragraph(
                f"<b>Priority #{rec['priority_rank']} (Status: {rec['human_approval_status']})</b>: {rec['explanation']}",
                styles["Normal"],
            )
        )
        elements.append(Spacer(1, 6))

    # Satellite Attribution
    elements.append(Spacer(1, 10))
    elements.append(Paragraph("4. Satellite Data Attribution (ISRO Bhuvan & Supplementary)", styles["Heading2"]))
    for s in satellite_summary[:6]:
        elements.append(
            Paragraph(
                f"- {s['source_name']} | Layer: {s['layer_name']} | Date: {s['acquisition_date']} | Origin: {s['data_origin']}",
                styles["Normal"],
            )
        )

    doc.build(elements)
    return buf.getvalue()
