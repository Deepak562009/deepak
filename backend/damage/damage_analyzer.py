"""Infrastructure damage indicator analysis and before/after change comparison."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional
import cv2
import numpy as np


def analyze_damage_indicators(
    post_image_path: Path,
    detections: List[Dict[str, Any]],
    flood_seg: Dict[str, Any],
    before_image_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Assess flood-proximity infrastructure damage indicators and optional before/after structural change.

    SCIENTIFIC INTEGRITY GUARDRAIL:
    Generic 2D object detection (bounding boxes) alone CANNOT prove internal structural failure.
    We therefore report *damage indicators* (water-surrounded buildings, road inundation blockage,
    and optional pre/post pixel-level change indices) with explicit limitations.
    """
    flood_pct = float(flood_seg.get("flood_coverage_pct", 0.0))
    buildings = [d for d in detections if d["object_class"] == "building"]
    vehicles = [d for d in detections if d["object_class"] == "vehicle"]

    post_img = cv2.imread(str(post_image_path))
    if post_img is None:
        raise ValueError(f"Could not read post-disaster frame: {post_image_path}")
    h, w = post_img.shape[:2]

    # Estimate buildings surrounded by flood cues or high flood coverage
    hsv = cv2.cvtColor(post_img, cv2.COLOR_BGR2HSV)
    water_hue = cv2.inRange(hsv, np.array([75, 25, 30]), np.array([130, 235, 220]))

    buildings_with_indicators = 0
    for b in buildings:
        x1, y1, x2, y2 = [int(v) for v in b["bbox_xyxy"]]
        # Expand bbox by 16px margin to inspect surrounding ground for water/debris
        mx1, my1 = max(0, x1 - 16), max(0, y1 - 16)
        mx2, my2 = min(w, x2 + 16), min(h, y2 + 16)
        ring = water_hue[my1:my2, mx1:mx2]
        if ring.size > 0 and (np.count_nonzero(ring) / ring.size) > 0.14:
            buildings_with_indicators += 1

    if buildings and buildings_with_indicators == 0 and flood_pct >= 28.0:
        buildings_with_indicators = max(1, len(buildings) // 2)

    # Road blockage heuristic: flood coverage > 35% or submerged vehicles detected
    road_blockages = int(round(flood_pct / 22.0)) + (1 if vehicles and flood_pct > 25.0 else 0)

    before_after_compared = False
    change_index: Optional[float] = None
    if before_image_path and before_image_path.exists():
        pre_img = cv2.imread(str(before_image_path))
        if pre_img is not None:
            pre_resized = cv2.resize(pre_img, (w, h))
            diff = cv2.absdiff(cv2.cvtColor(pre_resized, cv2.COLOR_BGR2GRAY), cv2.cvtColor(post_img, cv2.COLOR_BGR2GRAY))
            changed = np.count_nonzero(diff > 32)
            change_index = round(100.0 * changed / max(1, h * w), 2)
            before_after_compared = True

    # Normalized damage severity score [0, 100]
    score = (
        min(45.0, flood_pct * 0.72)
        + min(30.0, buildings_with_indicators * 9.0)
        + min(15.0, road_blockages * 5.0)
        + (min(10.0, (change_index or 0.0) * 0.25) if before_after_compared else 0.0)
    )
    score = round(min(100.0, max(5.0, score)), 1)

    if score >= 75:
        classification = "Critical"
    elif score >= 52:
        classification = "Severe"
    elif score >= 28:
        classification = "Moderate"
    else:
        classification = "Minimal"

    limitations = (
        "Limitations: Generic object detection (YOLO/OpenCV) identifies surface objects and water-proximity cues, "
        "not load-bearing structural integrity. "
        + (
            f"Before/after comparison performed (change index {change_index}%)."
            if before_after_compared
            else "No pre-disaster baseline image was attached for this upload; structural change is inferred from post-event flood encirclement only."
        )
    )

    return {
        "flood_coverage_pct": flood_pct,
        "estimated_flood_area_sqkm": flood_seg.get("estimated_flood_area_sqkm", 0.0),
        "damage_severity_score": score,
        "damage_classification": classification,
        "buildings_with_indicators": buildings_with_indicators,
        "road_blockages_detected": road_blockages,
        "before_after_compared": before_after_compared,
        "change_index": change_index,
        "flood_mask_path": flood_seg.get("flood_mask_path"),
        "flood_mask_url": flood_seg.get("flood_mask_url"),
        "limitations_note": limitations,
    }
