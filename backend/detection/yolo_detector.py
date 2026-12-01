"""YOLO + OpenCV object detection module for drone and aerial flood imagery."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import cv2
import numpy as np

from config import MODEL_DIR, OUTPUT_DIR

# Map COCO classes to BhuvanRakshak disaster categories
COCO_TO_DISASTER_CLASS = {
    "person": "person",
    "car": "vehicle",
    "truck": "vehicle",
    "bus": "vehicle",
    "motorcycle": "vehicle",
    "bicycle": "vehicle",
    "boat": "boat",
    "house": "building",
    "building": "building",
}

CLASS_COLORS_BGR = {
    "person": (34, 211, 238),     # Cyan
    "vehicle": (56, 189, 248),    # Sky blue
    "building": (249, 115, 22),   # Orange
    "boat": (52, 211, 153),       # Emerald
    "debris": (239, 68, 68),      # Red
}

_YOLO_MODEL = None
_YOLO_STATUS = "uninitialized"


def _load_yolo_model():
    """Load local Ultralytics YOLOv8n model if weights exist or can be initialized cleanly."""
    global _YOLO_MODEL, _YOLO_STATUS
    if _YOLO_MODEL is not None:
        return _YOLO_MODEL, _YOLO_STATUS
    local_weights = MODEL_DIR / "yolov8n.pt"
    try:
        from ultralytics import YOLO

        if local_weights.exists():
            _YOLO_MODEL = YOLO(str(local_weights))
            _YOLO_STATUS = "ultralytics_yolov8n_local"
        else:
            # Try standard yolov8n.pt load; if offline without cached weights, fallback cleanly
            _YOLO_MODEL = YOLO("yolov8n.pt")
            _YOLO_STATUS = "ultralytics_yolov8n"
    except Exception as exc:
        _YOLO_MODEL = None
        _YOLO_STATUS = f"opencv_fallback ({type(exc).__name__})"
    return _YOLO_MODEL, _YOLO_STATUS


def _detect_buildings_and_cues_opencv(image_bgr: np.ndarray) -> List[Dict[str, Any]]:
    """Detect rectangular rooftop/building structures and stranded high-contrast objects via OpenCV.

    Used alongside YOLO (since COCO lacks a dedicated 'building' class) and as an offline
    deterministic fallback when YOLO weights are unavailable.
    """
    h, w = image_bgr.shape[:2]
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)

    detections: List[Dict[str, Any]] = []

    # 1. Detect rooftop / building footprints (rectangular structures above water mask)
    edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
    closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < (w * h) * 0.004 or area > (w * h) * 0.25:
            continue
        x, y, bw, bh = cv2.boundingRect(cnt)
        aspect = bw / max(1, bh)
        if 0.35 <= aspect <= 3.2:
            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, 0.04 * peri, True)
            if 4 <= len(approx) <= 8:
                conf = round(min(0.89, 0.62 + (area / (w * h)) * 1.4), 3)
                detections.append(
                    {
                        "object_class": "building",
                        "confidence": conf,
                        "bbox_xyxy": [int(x), int(y), int(x + bw), int(y + bh)],
                        "detector": "opencv_contour_building_cue",
                    }
                )
        if len([d for d in detections if d["object_class"] == "building"]) >= 8:
            break

    # 2. Detect bright safety-vest / rescue-raft / person-sized high-saturation clusters
    # High-visibility orange/red/yellow jackets or stranded markers on rooftops/water
    sat_mask = cv2.inRange(hsv, np.array([0, 130, 120]), np.array([32, 255, 255]))
    sat_mask = cv2.morphologyEx(sat_mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    p_contours, _ = cv2.findContours(sat_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for cnt in p_contours:
        area = cv2.contourArea(cnt)
        if 35 <= area <= 1800:
            x, y, bw, bh = cv2.boundingRect(cnt)
            detections.append(
                {
                    "object_class": "person",
                    "confidence": round(min(0.86, 0.68 + area / 3000.0), 3),
                    "bbox_xyxy": [int(x), int(y), int(x + bw), int(y + bh)],
                    "detector": "opencv_highvis_cue",
                }
            )
        if len([d for d in detections if d["object_class"] == "person"]) >= 12:
            break

    # 3. Detect vehicle-shaped rectangular regions (compact metallic/dark-roof blobs near roads)
    blue_mask = cv2.inRange(hsv, np.array([90, 90, 80]), np.array([130, 255, 255]))
    v_contours, _ = cv2.findContours(blue_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for cnt in v_contours:
        area = cv2.contourArea(cnt)
        if 350 <= area <= 6000:
            x, y, bw, bh = cv2.boundingRect(cnt)
            if 0.6 <= (bw / max(1, bh)) <= 3.0:
                detections.append(
                    {
                        "object_class": "vehicle",
                        "confidence": round(min(0.84, 0.64 + area / 12000.0), 3),
                        "bbox_xyxy": [int(x), int(y), int(x + bw), int(y + bh)],
                        "detector": "opencv_vehicle_cue",
                    }
                )
        if len([d for d in detections if d["object_class"] == "vehicle"]) >= 6:
            break

    return detections


def draw_detections(image_bgr: np.ndarray, detections: List[Dict[str, Any]]) -> np.ndarray:
    """Render bounding boxes, categories, and confidence labels onto a copy of the frame."""
    annotated = image_bgr.copy()
    for det in detections:
        x1, y1, x2, y2 = [int(v) for v in det["bbox_xyxy"]]
        cls = det["object_class"]
        conf = det["confidence"]
        color = CLASS_COLORS_BGR.get(cls, (200, 200, 200))
        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
        label = f"{cls.upper()} {conf:.2f}"
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.48, 1)
        ty1 = max(0, y1 - th - 8)
        cv2.rectangle(annotated, (x1, ty1), (x1 + tw + 8, ty1 + th + 6), color, -1)
        cv2.putText(annotated, label, (x1 + 4, ty1 + th + 2), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (10, 15, 28), 1, cv2.LINE_AA)
    return annotated


def detect_objects_in_frame(
    image_bgr: np.ndarray,
    conf_threshold: float = 0.25,
    use_yolo: bool = True,
) -> Tuple[List[Dict[str, Any]], str]:
    """Run YOLO object detection combined with OpenCV structural rooftop/rescue-cue detection."""
    detections: List[Dict[str, Any]] = []
    engine_used = "opencv_aerial_cv"

    if use_yolo:
        model, status = _load_yolo_model()
        if model is not None:
            engine_used = status
            results = model.predict(image_bgr, conf=conf_threshold, verbose=False)
            for res in results:
                names = res.names or {}
                if res.boxes is None:
                    continue
                for box in res.boxes:
                    cls_id = int(box.cls[0])
                    raw_name = str(names.get(cls_id, "")).lower()
                    mapped = COCO_TO_DISASTER_CLASS.get(raw_name)
                    if not mapped:
                        continue
                    x1, y1, x2, y2 = [int(round(v)) for v in box.xyxy[0].tolist()]
                    detections.append(
                        {
                            "object_class": mapped,
                            "raw_label": raw_name,
                            "confidence": round(float(box.conf[0]), 3),
                            "bbox_xyxy": [x1, y1, x2, y2],
                            "detector": f"yolo ({raw_name})",
                        }
                    )

    # Supplement with OpenCV building/rooftop & rescue-cue detection (COCO has no 'building' class)
    cv_dets = _detect_buildings_and_cues_opencv(image_bgr)
    existing_boxes = [d["bbox_xyxy"] for d in detections]
    for cd in cv_dets:
        # Avoid overlapping duplicate person/vehicle boxes
        cx = (cd["bbox_xyxy"][0] + cd["bbox_xyxy"][2]) / 2.0
        cy = (cd["bbox_xyxy"][1] + cd["bbox_xyxy"][3]) / 2.0
        duplicate = any(
            bx[0] <= cx <= bx[2] and bx[1] <= cy <= bx[3]
            for bx in existing_boxes
        )
        if not duplicate or cd["object_class"] == "building":
            detections.append(cd)

    return detections, engine_used


def run_image_detection(image_path: Path, output_name: str, use_yolo: bool = True) -> Dict[str, Any]:
    """Run detection on an image file and save the annotated output PNG."""
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError(f"Could not decode image file: {image_path}")
    h, w = img.shape[:2]
    detections, engine_used = detect_objects_in_frame(img, use_yolo=use_yolo)
    annotated = draw_detections(img, detections)
    out_path = OUTPUT_DIR / output_name
    cv2.imwrite(str(out_path), annotated)

    counts: Dict[str, int] = {}
    for d in detections:
        counts[d["object_class"]] = counts.get(d["object_class"], 0) + 1

    return {
        "image_width": w,
        "image_height": h,
        "detections": detections,
        "counts": counts,
        "engine_used": engine_used,
        "annotated_path": str(out_path),
        "annotated_url": f"/outputs/{out_path.name}",
    }
