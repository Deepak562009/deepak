"""OpenCV MP4 drone video processor: frame sampling, YOLO detection, and annotated MP4 export."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
import cv2

from config import OUTPUT_DIR
from detection.yolo_detector import detect_objects_in_frame, draw_detections


def process_drone_video(
    video_path: Path,
    output_name: str,
    sample_every_n_frames: int = 5,
    max_frames: int = 90,
    use_yolo: bool = True,
) -> Dict[str, Any]:
    """Process an uploaded MP4 drone video, run object detection, and write an annotated MP4."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"Could not open MP4 video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 15.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 960)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 540)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

    out_path = OUTPUT_DIR / output_name
    # Try avc1/H264 first for broad HTML5 <video> support, fallback to mp4v
    writer = None
    for fourcc_str in ("avc1", "mp4v"):
        fourcc = cv2.VideoWriter_fourcc(*fourcc_str)
        candidate = cv2.VideoWriter(str(out_path), fourcc, float(fps), (width, height))
        if candidate.isOpened():
            writer = candidate
            break
    if writer is None:
        cap.release()
        raise RuntimeError("Failed to initialize OpenCV MP4 VideoWriter.")

    frame_idx = 0
    last_detections: List[Dict[str, Any]] = []
    all_sampled_detections: List[Dict[str, Any]] = []
    peak_counts: Dict[str, int] = {}
    engine_used = "opencv_aerial_cv"
    keyframe_path = OUTPUT_DIR / f"{out_path.stem}_keyframe.png"
    keyframe_saved = False

    while frame_idx < max_frames:
        ok, frame = cap.read()
        if not ok:
            break
        if frame.shape[1] != width or frame.shape[0] != height:
            frame = cv2.resize(frame, (width, height))

        if frame_idx % sample_every_n_frames == 0:
            dets, engine_used = detect_objects_in_frame(frame, use_yolo=use_yolo)
            last_detections = dets
            frame_counts: Dict[str, int] = {}
            for d in dets:
                cls = d["object_class"]
                frame_counts[cls] = frame_counts.get(cls, 0) + 1
                all_sampled_detections.append({**d, "frame_index": frame_idx})
            for cls, cnt in frame_counts.items():
                peak_counts[cls] = max(peak_counts.get(cls, 0), cnt)

        annotated = draw_detections(frame, last_detections)
        # Overlay telemetry HUD bar on annotated video frame
        cv2.rectangle(annotated, (0, 0), (width, 28), (10, 17, 30), -1)
        hud = f"BHUVANRAKSHAK AI | FRAME {frame_idx + 1} | ENGINE: {engine_used}"
        cv2.putText(annotated, hud, (10, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (56, 189, 248), 1, cv2.LINE_AA)

        if not keyframe_saved and frame_idx >= min(10, max(0, total_frames // 3)):
            cv2.imwrite(str(keyframe_path), annotated)
            keyframe_saved = True

        writer.write(annotated)
        frame_idx += 1

    if not keyframe_saved and frame_idx > 0:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ok, f0 = cap.read()
        if ok:
            cv2.imwrite(str(keyframe_path), draw_detections(f0, last_detections))

    cap.release()
    writer.release()

    return {
        "frames_processed": frame_idx,
        "total_frames_source": total_frames,
        "fps": round(float(fps), 2),
        "image_width": width,
        "image_height": height,
        "detections": all_sampled_detections,
        "peak_counts": peak_counts,
        "engine_used": engine_used,
        "annotated_path": str(out_path),
        "annotated_url": f"/outputs/{out_path.name}",
        "keyframe_path": str(keyframe_path),
        "keyframe_url": f"/outputs/{keyframe_path.name}",
    }
