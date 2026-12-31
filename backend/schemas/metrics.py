from typing import Optional

from backend.schemas.common import CamelModel


class ModelMetricsResponse(CamelModel):
    accuracy: Optional[float] = None
    precision: Optional[float] = None
    recall: Optional[float] = None
    f1: Optional[float] = None
    image_auroc: Optional[float] = None
    pixel_auroc: Optional[float] = None
    iou: Optional[float] = None
    confusion_matrix: Optional[list[list[int]]] = None
    evaluated_image_count: Optional[int] = None
    dataset_scope: str
    pixel_auroc_scope: str
    missing_indicators: list[str]
    experimental: bool = False
    experimental_description: Optional[str] = None