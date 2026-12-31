from fastapi import APIRouter

from backend.core.errors import SUCCESS
from backend.schemas import ApiResponse, HealthResponse
from backend.services import inference_service, settings_service

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=ApiResponse[HealthResponse])
def health():
    database_ok = True
    try:
        settings_service.get_max_upload_size_mb()
    except Exception:
        database_ok = False

    model_states = inference_service.get_model_states()
    all_ready = any(state == "READY" for state in model_states.values())
    status = "ok" if (all_ready and database_ok) else "degraded"

    return ApiResponse(
        code=SUCCESS,
        message="成功",
        data=HealthResponse(
            status=status,
            databaseOk=database_ok,
            modelStates=model_states,
        ),
    )