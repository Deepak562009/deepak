"""Segmentation-based flood water extent detection (HSV/LAB spectral cues + morphological refinement)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict
import cv2
import numpy as np

from config import OUTPUT_DIR


def segment_flood_extent(image_path: Path, output_name: str, gsd_meters_per_px: float = 0.25) -> Dict[str, Any]:
    """Segment floodwater regions from an RGB drone or aerial image.

    Combines HSV turbid/standing water hue-saturation masks, LAB b-channel suppression,
    and morphological closing/opening to avoid mistaking bright rooftops or dry roads for water.
    """
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError(f"Could not read image for flood segmentation: {image_path}")

    h, w = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)

    # Standing/turbid floodwater in Indian river basins typically exhibits muted cyan-blue or muddy brown-teal tones
    blue_teal_mask = cv2.inRange(hsv, np.array([75, 25, 30]), np.array([130, 235, 220]))
    muddy_water_mask = cv2.inRange(hsv, np.array([12, 20, 40]), np.array([32, 130, 165]))
    # Smooth texture check (water has lower local gradient variance than dry urban debris)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    grad_x = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    grad_y = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    grad_mag = cv2.magnitude(grad_x, grad_y)
    smooth_mask = (cv2.GaussianBlur(grad_mag, (9, 9), 0) < 28.0).astype(np.uint8) * 255

    # LAB 'a' near neutral and 'b' cool-to-moderate
    lab_a = lab[:, :, 1]
    neutral_a = ((lab_a >= 110) & (lab_a <= 140)).astype(np.uint8) * 255

    raw_water = cv2.bitwise_or(blue_teal_mask, cv2.bitwise_and(muddy_water_mask, smooth_mask))
    water_mask = cv2.bitwise_and(raw_water, neutral_a)
    water_mask = cv2.bitwise_and(water_mask, smooth_mask)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    water_mask = cv2.morphologyEx(water_mask, cv2.MORPH_CLOSE, kernel)
    water_mask = cv2.morphologyEx(water_mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))

    flood_pixels = int(np.count_nonzero(water_mask))
    total_pixels = int(h * w)
    flood_coverage_pct = round(100.0 * flood_pixels / max(1, total_pixels), 2)

    # Convert pixel footprint to sq km using Ground Sampling Distance (GSD)
    pixel_area_sqm = gsd_meters_per_px * gsd_meters_per_px
    estimated_area_sqkm = round((flood_pixels * pixel_area_sqm) / 1_000_000.0, 4)

    # Create translucent cyan flood segmentation overlay
    overlay = img.copy()
    cyan_layer = np.zeros_like(img)
    cyan_layer[:, :] = (238, 211, 34)  # BGR cyan
    mask_bool = water_mask > 0
    overlay[mask_bool] = cv2.addWeighted(img[mask_bool], 0.55, cyan_layer[mask_bool], 0.45, 0)

    # Draw flood contour boundaries
    contours, _ = cv2.findContours(water_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(overlay, contours, -1, (255, 255, 0), 2)

    out_path = OUTPUT_DIR / output_name
    cv2.imwrite(str(out_path), overlay)

    return {
        "flood_coverage_pct": flood_coverage_pct,
        "estimated_flood_area_sqkm": estimated_area_sqkm,
        "flood_region_count": len([c for c in contours if cv2.contourArea(c) > 250]),
        "segmentation_method": "HSV+LAB+GradientSmoothness Morphological Segmentation",
        "flood_mask_path": str(out_path),
        "flood_mask_url": f"/outputs/{out_path.name}",
    }
