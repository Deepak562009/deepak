"""Satellite pre/post disaster imagery comparison and raster extent extraction."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Tuple
import numpy as np
from PIL import Image, ImageDraw

from config import OUTPUT_DIR


def generate_sample_pre_post_satellite_pair(region_name: str = "Patna – Kankarbagh & Diara Sector") -> Tuple[Path, Path]:
    """Generate realistic pre-disaster & post-disaster synthetic satellite RGB comparison tiles
    explicitly tagged as Sample Demonstration Imagery (not real live ISRO optical captures)."""
    w, h = 640, 420
    pre_path = OUTPUT_DIR / "sample_sat_pre_flood.png"
    post_path = OUTPUT_DIR / "sample_sat_post_flood.png"

    rng = np.random.default_rng(42)
    # Pre-disaster: agricultural greens, urban grid, narrow Ganga/Punpun river channel
    pre = np.zeros((h, w, 3), dtype=np.uint8)
    pre[:, :] = [52, 86, 48]  # green vegetation base
    # Urban blocks
    pre[140:310, 180:460] = [108, 106, 102]
    # Road grid
    for r in range(150, 310, 35):
        pre[r : r + 5, 160:480] = [165, 162, 152]
    for c in range(195, 460, 48):
        pre[130:320, c : c + 5] = [165, 162, 152]
    # Normal river channel at top
    for x in range(w):
        y0 = int(55 + 14 * np.sin(x / 65.0))
        pre[y0 : y0 + 28, x] = [32, 74, 118]
    noise = rng.integers(-8, 9, size=(h, w, 3), dtype=np.int16)
    pre = np.clip(pre.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    # Post-disaster: river overflow inundating low-lying agricultural & southern/eastern urban blocks
    post = pre.copy()
    yy, xx = np.mgrid[0:h, 0:w]
    flood_zone = (
        (yy < (165 + 32 * np.sin(xx / 55.0)))
        | ((xx > 310) & (yy > 130) & (yy < 340) & (np.sin(xx / 28.0) + np.cos(yy / 32.0) > -0.65))
        | ((xx > 95) & (xx < 260) & (yy > 220) & (yy < 370))
    )
    # Muddy floodwater RGB
    post[flood_zone] = [44, 88, 112]
    # Add turbidity variation
    turb = rng.integers(-10, 12, size=(h, w, 3), dtype=np.int16)
    post = np.clip(post.astype(np.int16) + turb, 0, 255).astype(np.uint8)

    pre_img = Image.fromarray(pre)
    post_img = Image.fromarray(post)

    # Stamp explicit integrity watermark on sample images
    for img, label in (
        (pre_img, f"SAMPLE DEMO PRE-FLOOD | {region_name} | 2024-08-10"),
        (post_img, f"SAMPLE DEMO POST-FLOOD | {region_name} | 2024-09-22"),
    ):
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, h - 24, w, h], fill=(10, 18, 32))
        draw.text((10, h - 19), label, fill=(140, 220, 255))

    pre_img.save(pre_path)
    post_img.save(post_path)
    return pre_path, post_path


def compare_pre_post_satellite(pre_path: Path, post_path: Path) -> Dict[str, Any]:
    """Compare pre-disaster and post-disaster satellite tiles to quantify new inundation extent."""
    pre_arr = np.asarray(Image.open(pre_path).convert("RGB"), dtype=np.float32)
    post_arr = np.asarray(Image.open(post_path).convert("RGB"), dtype=np.float32)

    if pre_arr.shape != post_arr.shape:
        post_img = Image.open(post_path).convert("RGB").resize((pre_arr.shape[1], pre_arr.shape[0]))
        post_arr = np.asarray(post_img, dtype=np.float32)

    # Pseudo-NDWI proxy on RGB: (G - R) and (B - R) water spectral cue + temporal darkening
    def water_score(arr: np.ndarray) -> np.ndarray:
        r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
        return (b - r) * 0.65 + (g - r) * 0.35

    pre_water = water_score(pre_arr) > 12.0
    post_water = water_score(post_arr) > 10.0
    newly_inundated = post_water & (~pre_water)

    # Create visual overlay highlighting newly inundated pixels in cyan/amber
    diff_vis = post_arr.astype(np.uint8).copy()
    diff_vis[newly_inundated] = [34, 211, 238]  # Cyan inundation highlight
    diff_path = OUTPUT_DIR / "sample_sat_change_mask.png"
    Image.fromarray(diff_vis).save(diff_path)

    total_px = float(pre_arr.shape[0] * pre_arr.shape[1])
    pre_pct = round(100.0 * float(pre_water.sum()) / total_px, 2)
    post_pct = round(100.0 * float(post_water.sum()) / total_px, 2)
    new_pct = round(100.0 * float(newly_inundated.sum()) / total_px, 2)

    return {
        "pre_water_pct": pre_pct,
        "post_water_pct": post_pct,
        "newly_inundated_pct": new_pct,
        "diff_overlay_url": f"/outputs/{diff_path.name}",
        "pre_image_url": f"/outputs/{pre_path.name}",
        "post_image_url": f"/outputs/{post_path.name}",
        "method": "spectral_rgb_proxy_change_detection",
        "limitation": "Sample demonstration tiles; real operational multi-band NDWI requires LISS-III/Sentinel-2 NIR+Green bands.",
    }
