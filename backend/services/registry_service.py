import json
import logging
from pathlib import Path

from backend.core.config import (
    REGISTRY_PATH,
    SUPPORTED_CATEGORIES,
    EXPERIMENTAL_CATEGORIES,
)
from backend.core.errors import (
    ERR_CATEGORY_UNAVAILABLE,
    ERR_EXPERIMENTAL_CATEGORY_INVALID,
    ERR_EXPERIMENTAL_CLOSED,
    ERR_REGISTRY_UNAVAILABLE,
    raise_biz,
)

logger = logging.getLogger(__name__)

STATUS_TEXT = {
    "NOT_TRAINED": "未训练",
    "TRAINING": "训练中",
    "PENDING_EVALUATION": "待评估",
    "PENDING_CONFIRM": "待确认",
    "AVAILABLE": "可用",
    "TRAINING_FAILED": "训练失败",
}


def load_registry():
    if not REGISTRY_PATH.is_file():
        logger.error("模型注册表不存在：%s", REGISTRY_PATH)
        raise_biz(ERR_REGISTRY_UNAVAILABLE, path=str(REGISTRY_PATH))

    try:
        with open(REGISTRY_PATH, "r", encoding="utf-8") as f:
            registry = json.load(f)

        categories = registry.get("categories")
        if not isinstance(categories, dict):
            raise KeyError("categories")
        for name in SUPPORTED_CATEGORIES:
            if name not in categories:
                raise KeyError(name)

        return registry
    except (json.JSONDecodeError, KeyError, TypeError):
        logger.exception("模型注册表不可读：%s", REGISTRY_PATH)
        raise_biz(ERR_REGISTRY_UNAVAILABLE, path=str(REGISTRY_PATH))


def get_entry(category):
    return load_registry()["categories"][category]


def ensure_available(category):
    entry = get_entry(category)
    if entry["status"] != "AVAILABLE":
        raise_biz(ERR_CATEGORY_UNAVAILABLE)


def is_available(category):
    return get_entry(category)["status"] == "AVAILABLE"


def get_checkpoint_path(category):
    ensure_available(category)
    return Path(get_entry(category)["checkpointPath"])


def is_experimental_category(category):
    """实验类别 = 名单内且尚未通过人工确认（状态非 AVAILABLE）。
    一旦经 confirm_registration 确认为 AVAILABLE，即自动转入正式检测通道。"""
    if category not in EXPERIMENTAL_CATEGORIES:
        return False
    return get_entry(category)["status"] != "AVAILABLE"


def ensure_experimental_ready(category):
    """实验检测模式准入校验：类别必须属于实验类别，且注册表状态为
    PENDING_CONFIRM（保持实验模型与正式模型的边界，不越过审批机制）。"""
    if category not in EXPERIMENTAL_CATEGORIES:
        raise_biz(ERR_EXPERIMENTAL_CATEGORY_INVALID)
    entry = get_entry(category)
    if entry["status"] == "AVAILABLE":
        # 实验类别经人工确认（confirm_registration）后关闭实验通道，转正式检测
        raise_biz(ERR_EXPERIMENTAL_CLOSED)
    if entry["status"] != "PENDING_CONFIRM":
        raise_biz(ERR_CATEGORY_UNAVAILABLE)
    return entry


def get_experimental_checkpoint_path(category):
    entry = ensure_experimental_ready(category)
    return Path(entry["checkpointPath"])


def get_experimental_threshold(category):
    """实验检测阈值来自注册表候选条目（其值可追溯到该模型版本的校准分位数），
    与 bottle / metal_nut 的正式阈值完全隔离。"""
    entry = ensure_experimental_ready(category)
    return float(entry["threshold"])


def status_text(status):
    return STATUS_TEXT.get(status, status)


def sync_category_thresholds(conn):
    registry = load_registry()

    for category in SUPPORTED_CATEGORIES:
        entry = registry["categories"][category]
        if entry["status"] != "AVAILABLE":
            continue

        row = conn.execute(
            "SELECT category FROM category_thresholds WHERE category = ?",
            (category,),
        ).fetchone()
        if row is not None:
            continue

        conn.execute(
            "INSERT INTO category_thresholds "
            "(category, threshold, thresholdSource, updatedAt) VALUES (?, ?, ?, ?)",
            (
                category,
                float(entry["threshold"]),
                "校准（百分位）",
                entry["confirmedAt"] or entry["updatedAt"],
            ),
        )
        logger.info(
            "category_thresholds 初始化：%s = %s（校准百分位）",
            category, entry["threshold"],
        )
    conn.commit()