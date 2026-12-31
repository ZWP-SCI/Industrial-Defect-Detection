from backend.schemas.common import CamelModel
from backend.schemas.records import RecordItem


class DailyTrendItem(CamelModel):
    date: str
    total: int
    normal: int
    anomaly: int


class StatsOverviewResponse(CamelModel):
    total_count: int
    normal_count: int
    anomaly_count: int
    daily_trend: list[DailyTrendItem]
    recent_records: list[RecordItem]