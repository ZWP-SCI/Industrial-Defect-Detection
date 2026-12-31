from typing import Optional

from backend.schemas.common import CamelModel


class ArtifactUrls(CamelModel):
    original_image: str
    anomaly_heatmap: str
    pred_mask: str
    mask_overlay: str


class DetectionResultResponse(CamelModel):
    record_id: str
    category: str
    image_name: str
    pred_label: str
    pred_score: float
    threshold: float
    inference_time: int
    detected_at: str
    mask_area_ratio: Optional[float] = None
    artifacts: ArtifactUrls
    detection_mode: str = "official"
    model_version: Optional[str] = None
    experimental: bool = False