from typing import Optional

from backend.schemas.common import CamelModel
from backend.schemas.detection import ArtifactUrls


class RecordItem(CamelModel):
    record_id: str
    category: str
    image_name: str
    pred_label: str
    pred_score: float
    threshold: float
    inference_time: int
    detected_at: str
    detection_mode: str = "official"


class RecordPageResponse(CamelModel):
    total: int
    page: int
    page_size: int
    records: list[RecordItem]


class AnomalyMapStats(CamelModel):
    min_value: float
    max_value: float
    mean_value: float


class RecordDetailResponse(CamelModel):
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
    anomaly_map_stats: Optional[AnomalyMapStats] = None
    detection_mode: str = "official"