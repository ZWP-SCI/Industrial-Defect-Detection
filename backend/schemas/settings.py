from typing import Optional

from backend.schemas.common import CamelModel


class CategorySettingsItem(CamelModel):
    name: str
    status: str
    available: bool
    threshold: Optional[float] = None
    threshold_source: Optional[str] = None
    checkpoint_path: Optional[str] = None
    experimental: bool = False
    experimental_ready: bool = False
    model_version: Optional[str] = None
    image_size: Optional[int] = None


class SystemSettingsResponse(CamelModel):
    model_name: str
    inference_device: str
    max_upload_size_mb: int
    categories: list[CategorySettingsItem]


class ThresholdUpdateRequest(CamelModel):
    category: str
    anomaly_threshold: float