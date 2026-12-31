import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.api import detection, health, metrics, models, records, settings, stats
from backend.core.config import (
    PLATFORM_DATA_DIR,
    ensure_platform_dirs,
    load_default_threshold,
)
from backend.core.database import get_connection, init_database
from backend.core.errors import (
    ERROR_DEFINITIONS,
    ERR_INTERNAL,
    ERR_PARAMS_INVALID,
    BizException,
)
from backend.core.logging_setup import setup_logging
from backend.core.migration import migrate_database
from backend.services import inference_service, registry_service

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    ensure_platform_dirs()
    init_database(load_default_threshold())
    logger.info("数据库初始化完成")

    result = migrate_database()
    if result["backupPath"]:
        logger.info("数据库迁移完成，备份：%s", result["backupPath"])

    conn = get_connection()
    registry_service.sync_category_thresholds(conn)
    logger.info("类别阈值同步完成")

    inference_service.preload("bottle")
    logger.info("智检 Vision 后端服务启动完成")
    yield


app = FastAPI(title="智检 Vision", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(BizException)
async def biz_exception_handler(request: Request, exc: BizException):
    return JSONResponse(
        status_code=exc.http_status,
        content={"code": exc.code, "message": exc.message, "data": None},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    _, message = ERROR_DEFINITIONS[ERR_PARAMS_INVALID]
    return JSONResponse(
        status_code=400,
        content={"code": ERR_PARAMS_INVALID, "message": message, "data": None},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("未捕获异常：%s", exc)
    _, message = ERROR_DEFINITIONS[ERR_INTERNAL]
    return JSONResponse(
        status_code=500,
        content={"code": ERR_INTERNAL, "message": message, "data": None},
    )


app.include_router(health.router)
app.include_router(detection.router)
app.include_router(records.router)
app.include_router(stats.router)
app.include_router(metrics.router)
app.include_router(models.router)
app.include_router(settings.router)

ensure_platform_dirs()
app.mount("/files", StaticFiles(directory=str(PLATFORM_DATA_DIR)), name="files")