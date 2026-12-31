import json
import os
from datetime import datetime
from pathlib import Path

from training.pipeline_core import paths
from training.pipeline_core.constants import SELECTED_RULE


def _resolve_registry_path(registry_path):
    return Path(registry_path) if registry_path else paths.REGISTRY_PATH


def _load_registry(registry_path=None):
    path = _resolve_registry_path(registry_path)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_registry(registry, registry_path=None):
    path = _resolve_registry_path(registry_path)
    tmp = path.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(registry, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def register_pending_confirmation(
    category, ckpt_path, threshold_result,
    registry_path=None, experiment=None,
):
    registry = _load_registry(registry_path)

    if category not in registry["categories"]:
        raise RuntimeError(f"注册表缺少类别条目：{category}")

    now = datetime.now().isoformat(timespec="seconds")

    entry = registry["categories"][category]
    entry["status"] = "PENDING_CONFIRM"
    entry["checkpointPath"] = str(ckpt_path)
    entry["threshold"] = float(threshold_result["selected_threshold"])
    entry["thresholdSource"] = f"自适应校准（{SELECTED_RULE}）"
    entry["metricsReportPath"] = str(
        paths.evaluation_dir(category, experiment) / "image_metrics.json"
    )
    entry["pixelMetricsPath"] = str(
        paths.evaluation_dir(category, experiment) / "pixel_metrics.json"
    )
    entry["pixelAurocCsvPath"] = str(
        paths.evaluation_dir(category, experiment) / "pixel_image_results.csv"
    )
    entry["failureReason"] = None
    entry["updatedAt"] = now

    registry["updatedAt"] = now
    _save_registry(registry, registry_path)
    return entry


def update_status(category, status, failure_reason=None, registry_path=None):
    registry = _load_registry(registry_path)
    if category not in registry["categories"]:
        raise RuntimeError(f"注册表缺少类别条目：{category}")

    now = datetime.now().isoformat(timespec="seconds")
    registry["categories"][category]["status"] = status
    registry["categories"][category]["failureReason"] = failure_reason
    registry["categories"][category]["updatedAt"] = now
    registry["updatedAt"] = now
    _save_registry(registry, registry_path)


def confirm_available(category, registry_path=None):
    registry = _load_registry(registry_path)
    entry = registry["categories"].get(category)

    if entry is None:
        raise RuntimeError(f"注册表缺少类别条目：{category}")
    if entry["status"] != "PENDING_CONFIRM":
        raise RuntimeError(f"类别 {category} 当前状态为 {entry['status']}，仅待确认状态可确认")

    now = datetime.now().isoformat(timespec="seconds")
    entry["status"] = "AVAILABLE"
    entry["confirmedAt"] = now
    entry["updatedAt"] = now
    registry["updatedAt"] = now
    _save_registry(registry, registry_path)
    return entry