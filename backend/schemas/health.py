from backend.schemas.common import CamelModel


class HealthResponse(CamelModel):
    status: str
    database_ok: bool
    model_states: dict