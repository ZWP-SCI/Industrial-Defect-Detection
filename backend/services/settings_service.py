import logging
import sqlite3
from datetime import datetime

from backend.core.config import (
    EXPERIMENTAL_MODEL_META,
    MODEL_NAME,
    SUPPORTED_CATEGORIES,
)
from backend.core.database import get_connection
from backend.core.errors import ERR_CATEGORY_UNAVAILABLE, ERR_DATABASE, ERR_THRESHOLD_INVALID, raise_biz
from backend.core.config import SUPPORTED_CATEGORIES
from backend.services import registry_service

logger = logging.getLogger(__name__)


def _get_settings_row():
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM system_settings WHERE id = 1"
        ).fetchone()
    except sqlite3.Error:
        raise_biz(ERR_DATABASE)
    return row


def get_max_upload_size_mb():
    row = _get_settings_row()
    return int(row["maxUploadSizeMb"])


def get_current_threshold(category):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT threshold FROM category_thresholds WHERE category = ?",
            (category,),
        ).fetchone()
    except sqlite3.Error:
        raise_biz(ERR_DATABASE)

    if row is None:
        raise_biz(ERR_CATEGORY_UNAVAILABLE)
    return float(row["threshold"])


def get_threshold_for_mode(category, detection_mode):
    """按检测模式解析判定阈值：
    - official：正式阈值（category_thresholds 表，仅 AVAILABLE 类别）
    - experimental：实验类别注册表候选条目（与正式阈值完全隔离）
    前端不允许传入阈值，判定阈值始终由后端解析。"""
    if detection_mode == "experimental":
        return registry_service.get_experimental_threshold(category)
    return get_current_threshold(category)


def update_threshold(category, value):
    registry_service.ensure_available(category)

    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise_biz(ERR_THRESHOLD_INVALID)
    value = float(value)
    if value < 0 or value > 1:
        raise_biz(ERR_THRESHOLD_INVALID)

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT category FROM category_thresholds WHERE category = ?",
            (category,),
        ).fetchone()
        if row is None:
            raise_biz(ERR_CATEGORY_UNAVAILABLE)

        conn.execute(
            "UPDATE category_thresholds SET threshold = ?, "
            "thresholdSource = '手动设置', updatedAt = ? WHERE category = ?",
            (value, datetime.now().isoformat(timespec="seconds"), category),
        )
        conn.commit()
        logger.info("阈值手动更新：%s = %s", category, value)
    except sqlite3.Error:
        raise_biz(ERR_DATABASE)

    return get_settings()


def get_settings():
    registry = registry_service.load_registry()
    conn = get_connection()

    categories = []
    for name in SUPPORTED_CATEGORIES:
        entry = registry["categories"][name]
        available = entry["status"] == "AVAILABLE"
        experimental_ready = (
            registry_service.is_experimental_category(name)
            and entry["status"] == "PENDING_CONFIRM"
        )

        threshold = None
        threshold_source = None
        checkpoint_path = None
        if available:
            try:
                row = conn.execute(
                    "SELECT threshold, thresholdSource FROM category_thresholds "
                    "WHERE category = ?",
                    (name,),
                ).fetchone()
            except sqlite3.Error:
                raise_biz(ERR_DATABASE)
            if row is not None:
                threshold = float(row["threshold"])
                threshold_source = row["thresholdSource"]
            checkpoint_path = entry["checkpointPath"]
        elif experimental_ready:
            # 实验模型信息来自注册表候选条目（不写入正式阈值表）
            threshold = float(entry["threshold"])
            threshold_source = entry["thresholdSource"]
            checkpoint_path = entry["checkpointPath"]

        meta = EXPERIMENTAL_MODEL_META.get(name)
        categories.append(
            {
                "name": name,
                "status": registry_service.status_text(entry["status"]),
                "available": available,
                "experimental": registry_service.is_experimental_category(name),
                "experimentalReady": experimental_ready,
                "modelVersion": meta["modelVersion"] if meta else None,
                "imageSize": meta["imageSize"] if meta else None,
                "threshold": threshold,
                "thresholdSource": threshold_source,
                "checkpointPath": checkpoint_path,
            }
        )

    row = _get_settings_row()
    return {
        "modelName": MODEL_NAME,
        "inferenceDevice": "CPU",
        "maxUploadSizeMb": int(row["maxUploadSizeMb"]),
        "categories": categories,
    }