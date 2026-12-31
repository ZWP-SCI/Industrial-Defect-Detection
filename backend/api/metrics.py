from fastapi import APIRouter, Query

from backend.core.config import SUPPORTED_CATEGORIES
from backend.core.errors import ERR_CATEGORY_INVALID, raise_biz
from backend.schemas import ApiResponse, ModelMetricsResponse
from backend.services import metrics_service

router = APIRouter(prefix="/api/metrics", tags=["metrics"])


@router.get("/model", response_model=ApiResponse[ModelMetricsResponse])
def get_model_metrics(category: str = Query(...)):
    if category not in SUPPORTED_CATEGORIES:
        raise_biz(ERR_CATEGORY_INVALID)
    data = metrics_service.get_model_metrics(category)
    return ApiResponse(
        code=0,
        message="成功",
        data=ModelMetricsResponse(**data),
    )