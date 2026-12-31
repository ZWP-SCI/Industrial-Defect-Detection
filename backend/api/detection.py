import logging
import time
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, File, Form, UploadFile

from backend.core.config import (
    ALLOWED_EXTENSIONS,
    DETECTION_MODES,
    EXPERIMENTAL_MODEL_META,
    SUPPORTED_CATEGORIES,
)
from backend.core.errors import (
    ERR_CATEGORY_INVALID,
    ERR_DETECTION_MODE_INVALID,
    ERR_EXPERIMENTAL_CATEGORY_INVALID,
    ERR_EXPERIMENTAL_REQUIRED,
    ERR_FORMAT_UNSUPPORTED,
    ERR_IMAGE_CORRUPTED,
    ERR_SIZE_EXCEEDED,
    raise_biz,
)
from backend.schemas import ApiResponse, DetectionResultResponse
from backend.services import (
    artifact_service,
    inference_service,
    record_service,
    registry_service,
    settings_service,
    storage_service,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/detection", tags=["detection"])


def _verify_image(image_path):
    from PIL import Image

    try:
        with Image.open(image_path) as img:
            img.verify()
    except Exception:
        raise_biz(ERR_IMAGE_CORRUPTED)


def _validate_mode_and_category(detection_mode, category):
    """检测模式与类别的准入矩阵（后端强制）：
    - official：仅 AVAILABLE 类别（现状不变）
    - experimental：仅实验类别（capsule），且注册表状态为 PENDING_CONFIRM
    """
    if detection_mode not in DETECTION_MODES:
        raise_biz(ERR_DETECTION_MODE_INVALID)
    if category not in SUPPORTED_CATEGORIES:
        raise_biz(ERR_CATEGORY_INVALID)

    if detection_mode == "experimental":
        registry_service.ensure_experimental_ready(category)
    else:
        if registry_service.is_experimental_category(category):
            raise_biz(ERR_EXPERIMENTAL_REQUIRED)
        registry_service.ensure_available(category)


@router.post("/detect", response_model=ApiResponse[DetectionResultResponse])
def detect(
    file: UploadFile = File(...),
    category: str = Form(...),
    detection_mode: str = Form("official"),
):
    _validate_mode_and_category(detection_mode, category)
    experimental = detection_mode == "experimental"

    filename = file.filename or ""
    extension = Path(filename).suffix.lower().lstrip(".")
    if extension not in ALLOWED_EXTENSIONS:
        raise_biz(ERR_FORMAT_UNSUPPORTED)

    max_upload_mb = settings_service.get_max_upload_size_mb()
    data = file.file.read()
    if len(data) > max_upload_mb * 1024 * 1024:
        raise_biz(ERR_SIZE_EXCEEDED, maxUploadSizeMb=max_upload_mb)

    threshold = settings_service.get_threshold_for_mode(category, detection_mode)
    record_id = storage_service.generate_record_id()
    image_path = storage_service.save_original_image(record_id, extension, data)

    try:
        _verify_image(image_path)

        logger.info(
            "检测请求开始，recordId=%s，category=%s，mode=%s，图片=%s",
            record_id, category, detection_mode, filename,
        )
        start = time.perf_counter()

        output = inference_service.predict(
            category, image_path, experimental=experimental
        )
        pred_label = inference_service.judge(output.score, threshold)

        stats = artifact_service.generate_images(record_id, image_path, output)

        inference_time = int((time.perf_counter() - start) * 1000)
        detected_at = datetime.now().isoformat(timespec="seconds")

        artifact_service.write_result_json(
            record_id, image_path, output, pred_label,
            threshold, inference_time, detected_at, stats,
            detection_mode=detection_mode,
        )

        record_service.insert_record(
            {
                "recordId": record_id,
                "category": category,
                "imageName": filename,
                "detectedAt": detected_at,
                "predLabel": pred_label,
                "predScore": output.score,
                "threshold": threshold,
                "inferenceTime": inference_time,
                "imagePath": str(image_path),
                "artifactsPath": str(storage_service.ARTIFACTS_DIR / record_id),
                "maskAreaRatio": stats.mask_area_ratio,
                "anomalyMapMin": stats.anomaly_map_min,
                "anomalyMapMax": stats.anomaly_map_max,
                "anomalyMapMean": stats.anomaly_map_mean,
                "detectionMode": detection_mode,
            }
        )

        meta = EXPERIMENTAL_MODEL_META.get(category)
        model_version = meta["modelVersion"] if meta else None

        logger.info(
            "检测完成，recordId=%s，category=%s，mode=%s，判定=%s，分数=%.6f，耗时=%dms",
            record_id, category, detection_mode, pred_label, output.score,
            inference_time,
        )

        return ApiResponse(
            code=0,
            message="成功",
            data=DetectionResultResponse(
                recordId=record_id,
                category=category,
                imageName=filename,
                predLabel=pred_label,
                predScore=output.score,
                threshold=threshold,
                inferenceTime=inference_time,
                detectedAt=detected_at,
                maskAreaRatio=stats.mask_area_ratio,
                artifacts=storage_service.get_artifact_urls(record_id),
                detectionMode=detection_mode,
                modelVersion=model_version,
                experimental=experimental,
            ),
        )
    except Exception:
        storage_service.cleanup(record_id)
        raise