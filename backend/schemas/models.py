from typing import Optional

from backend.schemas.common import CamelModel


class ModelRegistryEntryResponse(CamelModel):
    name: str
    status: str
    status_text: str
    available: bool
    checkpoint_path: Optional[str] = None
    threshold: Optional[float] = None
    threshold_source: Optional[str] = None
    has_metrics_report: bool
    updated_at: str
    failure_reason: Optional[str] = None
    experimental: bool = False
    experimental_ready: bool = False
    model_version: Optional[str] = None
    image_size: Optional[int] = None
    experiment_description: Optional[str] = None
    confirmed_at: Optional[str] = None


class ModelListResponse(CamelModel):
    categories: list[ModelRegistryEntryResponse]