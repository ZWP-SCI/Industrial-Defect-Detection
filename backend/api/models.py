from fastapi import APIRouter

from backend.core.config import EXPERIMENTAL_MODEL_META
from backend.schemas import (
    ApiResponse,
    ModelListResponse,
    ModelRegistryEntryResponse,
)
from backend.services import registry_service

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("", response_model=ApiResponse[ModelListResponse])
def list_models():
    registry = registry_service.load_registry()
    conn_thresholds = {}

    from backend.core.database import get_connection

    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT category, threshold, thresholdSource FROM category_thresholds"
        ).fetchall()
        conn_thresholds = {row["category"]: row for row in rows}
    except Exception:
        pass

    categories = []
    for name in ("bottle", "capsule", "metal_nut"):
        entry = registry["categories"][name]
        available = entry["status"] == "AVAILABLE"
        db_row = conn_thresholds.get(name)

        is_experimental = registry_service.is_experimental_category(name)
        experimental_ready = (
            is_experimental and entry["status"] == "PENDING_CONFIRM"
        )
        meta = EXPERIMENTAL_MODEL_META.get(name)

        threshold = float(db_row["threshold"]) if db_row is not None else None
        threshold_source = (
            db_row["thresholdSource"] if db_row is not None else None
        )
        if not available and experimental_ready:
            # 实验模型：阈值与检查点来自注册表候选条目（不写入正式阈值表）
            threshold = float(entry["threshold"])
            threshold_source = entry["thresholdSource"]

        categories.append(
            ModelRegistryEntryResponse(
                name=name,
                status=entry["status"],
                statusText=registry_service.status_text(entry["status"]),
                available=available,
                checkpointPath=(
                    entry["checkpointPath"]
                    if (available or experimental_ready)
                    else None
                ),
                threshold=threshold,
                thresholdSource=threshold_source,
                hasMetricsReport=bool(
                    entry["metricsReportPath"]
                    and __import__("pathlib").Path(entry["metricsReportPath"]).is_file()
                ),
                updatedAt=entry["updatedAt"],
                confirmedAt=entry.get("confirmedAt"),
                failureReason=entry["failureReason"],
                experimental=is_experimental,
                experimentalReady=experimental_ready,
                modelVersion=meta["modelVersion"] if meta else None,
                imageSize=meta["imageSize"] if meta else None,
                experimentDescription=(
                    meta["experimentDescription"]
                    if (experimental_ready and meta)
                    else None
                ),
            )
        )

    return ApiResponse(
        code=0,
        message="成功",
        data=ModelListResponse(categories=categories),
    )