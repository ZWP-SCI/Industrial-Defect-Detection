from fastapi import APIRouter, Query

from backend.core.errors import ERR_PARAMS_INVALID, raise_biz
from backend.schemas import (
    ApiResponse,
    DailyTrendItem,
    RecordItem,
    StatsOverviewResponse,
)
from backend.services import record_service, stats_service

router = APIRouter(prefix="/api/stats", tags=["stats"])

_ITEM_FIELDS = (
    "recordId", "category", "imageName", "predLabel", "predScore",
    "threshold", "inferenceTime", "detectedAt", "detectionMode",
)


@router.get("/overview", response_model=ApiResponse[StatsOverviewResponse])
def get_overview(category: str = Query("all")):
    record_service.validate_category_filter(category)
    data = stats_service.get_overview(category)

    return ApiResponse(
        code=0,
        message="成功",
        data=StatsOverviewResponse(
            totalCount=data["totalCount"],
            normalCount=data["normalCount"],
            anomalyCount=data["anomalyCount"],
            dailyTrend=[
                DailyTrendItem(
                    date=item["date"],
                    total=item["total"],
                    normal=item["normal"],
                    anomaly=item["anomaly"],
                )
                for item in data["dailyTrend"]
            ],
            recentRecords=[
                RecordItem(**{key: row[key] for key in _ITEM_FIELDS})
                for row in data["recentRecords"]
            ],
        ),
    )