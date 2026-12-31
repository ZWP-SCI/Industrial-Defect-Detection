import json
from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image

from backend.core.config import ARTIFACTS_DIR
from backend.services.inference_service import InferenceOutput


@dataclass
class ArtifactStats:
    mask_area_ratio: float
    anomaly_map_min: float
    anomaly_map_max: float
    anomaly_map_mean: float


def generate_images(record_id, original_image_path, inference_output):
    anomaly_map = inference_output.anomaly_map
    pred_mask = inference_output.pred_mask

    original = np.array(Image.open(original_image_path).convert("RGB"))
    height, width = anomaly_map.shape
    original = cv2.resize(original, (width, height))

    min_value = float(anomaly_map.min())
    max_value = float(anomaly_map.max())

    if max_value > min_value:
        normalized_map = (
            (anomaly_map - min_value) / (max_value - min_value) * 255
        ).astype(np.uint8)
    else:
        normalized_map = np.zeros(anomaly_map.shape, dtype=np.uint8)

    heatmap = cv2.applyColorMap(normalized_map, cv2.COLORMAP_JET)
    original_bgr = cv2.cvtColor(original, cv2.COLOR_RGB2BGR)
    overlay = cv2.addWeighted(original_bgr, 0.5, heatmap, 0.5, 0)

    mask_image = pred_mask.astype(np.uint8) * 255

    mask_overlay = original_bgr.copy()
    mask_overlay[pred_mask] = (0, 0, 255)
    mask_overlay = cv2.addWeighted(original_bgr, 0.6, mask_overlay, 0.4, 0)

    output_dir = ARTIFACTS_DIR / record_id
    output_dir.mkdir(parents=True, exist_ok=True)

    cv2.imwrite(str(output_dir / "original.png"), original_bgr)
    cv2.imwrite(str(output_dir / "anomaly_heatmap.png"), heatmap)
    cv2.imwrite(str(output_dir / "anomaly_overlay.png"), overlay)
    cv2.imwrite(str(output_dir / "pred_mask.png"), mask_image)
    cv2.imwrite(str(output_dir / "mask_overlay.png"), mask_overlay)

    np.save(output_dir / "anomaly_map.npy", anomaly_map)

    return ArtifactStats(
        mask_area_ratio=float(pred_mask.mean()),
        anomaly_map_min=min_value,
        anomaly_map_max=max_value,
        anomaly_map_mean=float(anomaly_map.mean()),
    )


def write_result_json(
    record_id,
    original_image_path,
    inference_output,
    pred_label,
    threshold,
    inference_time,
    detected_at,
    stats,
    detection_mode="official",
):
    output_dir = ARTIFACTS_DIR / record_id
    result = {
        "image": str(original_image_path),
        "pred_score": inference_output.score,
        "pred_label": pred_label,
        "anomaly_map_min": stats.anomaly_map_min,
        "anomaly_map_max": stats.anomaly_map_max,
        "anomaly_map_mean": stats.anomaly_map_mean,
        "mask_area_ratio": stats.mask_area_ratio,
        "recordId": record_id,
        "threshold": threshold,
        "inferenceTime": inference_time,
        "detectedAt": detected_at,
        "detectionMode": detection_mode,
    }

    with open(output_dir / "result.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=4)