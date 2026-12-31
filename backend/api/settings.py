from fastapi import APIRouter

from backend.schemas import ApiResponse, SystemSettingsResponse, ThresholdUpdateRequest
from backend.services import settings_service

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=ApiResponse[SystemSettingsResponse])
def get_settings():
    return ApiResponse(
        code=0,
        message="成功",
        data=SystemSettingsResponse(**settings_service.get_settings()),
    )


@router.put("/threshold", response_model=ApiResponse[SystemSettingsResponse])
def update_threshold(body: ThresholdUpdateRequest):
    data = settings_service.update_threshold(
        body.category, body.anomaly_threshold
    )
    return ApiResponse(
        code=0,
        message="成功",
        data=SystemSettingsResponse(**data),
    )