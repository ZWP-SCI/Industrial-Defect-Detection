from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Query

from backend.core.errors import ERR_PARAMS_INVALID, raise_biz
from backend.schemas import (
    AnomalyMapStats,
    ApiResponse,
    RecordDetailResponse,
    RecordItem,
    RecordPageResponse,
)
from backend.services import record_service, storage_service

router = APIRouter(prefix="/api/records", tags=["records"])

_ITEM_FIELDS = (
    "recordId", "category", "imageName", "predLabel", "predScore",
    "threshold", "inferenceTime", "detectedAt", "detectionMode",
)


def _to_item(row):
    return RecordItem(**{key: row[key] for key in _ITEM_FIELDS})


def _parse_time(value, is_end):
    if not value:
        return None
    normalized = value
    if len(normalized) == 10:
        normalized += "T23:59:59" if is_end else "T00:00:00"
    try:
        datetime.fromisoformat(normalized)
    except ValueError:
        raise_biz(ERR_PARAMS_INVALID)
    return normalized


@router.get("", response_model=ApiResponse[RecordPageResponse])
def list_records(
    page: int = Query(1),
    pageSize: int = Query(10),
    label: str = Query("all"),
    category: str = Query("all"),
    startTime: Optional[str] = Query(None),
    endTime: Optional[str] = Query(None),
):
    if page < 1 or pageSize < 1 or pageSize > 100:
        raise_biz(ERR_PARAMS_INVALID)
    if label not in ("all", "normal", "anomaly"):
        raise_biz(ERR_PARAMS_INVALID)
    record_service.validate_category_filter(category)

    start = _parse_time(startTime, is_end=False)
    end = _parse_time(endTime, is_end=True)
    if start and end and start > end:
        raise_biz(ERR_PARAMS_INVALID)

    result = record_service.get_records(
        page, pageSize, label, category, start, end
    )

    return ApiResponse(
        code=0,
        message="成功",
        data=RecordPageResponse(
            total=result["total"],
            page=result["page"],
            pageSize=result["pageSize"],
            records=[_to_item(row) for row in result["records"]],
        ),
    )


@router.get("/{recordId}", response_model=ApiResponse[RecordDetailResponse])
def get_record_detail(recordId: str):
    row = record_service.get_record_by_id(recordId)

    anomaly_map_stats = None
    if row["anomalyMapMin"] is not None:
        anomaly_map_stats = AnomalyMapStats(
            minValue=row["anomalyMapMin"],
            maxValue=row["anomalyMapMax"],
            meanValue=row["anomalyMapMean"],
        )

    return ApiResponse(
        code=0,
        message="成功",
        data=RecordDetailResponse(
            recordId=row["recordId"],
            category=row["category"],
            imageName=row["imageName"],
            predLabel=row["predLabel"],
            predScore=row["predScore"],
            threshold=row["threshold"],
            inferenceTime=row["inferenceTime"],
            detectedAt=row["detectedAt"],
            maskAreaRatio=row["maskAreaRatio"],
            artifacts=storage_service.get_artifact_urls(row["recordId"]),
            anomalyMapStats=anomaly_map_stats,
            detectionMode=row["detectionMode"],
        ),
    )