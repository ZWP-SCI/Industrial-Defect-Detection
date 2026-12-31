import csv
import json
import logging
from pathlib import Path

from backend.core.config import EXPERIMENTAL_MODEL_META
from backend.core.errors import ERR_METRICS_PARSE_FAILED, raise_biz
from backend.services import registry_service

logger = logging.getLogger(__name__)


def _parse_image_report(report_path, missing):
    if not report_path or not Path(report_path).is_file():
        missing.extend(
            ["accuracy", "precision", "recall", "f1", "imageAuroc",
             "confusionMatrix", "evaluatedImageCount"]
        )
        return None
    try:
        with open(report_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        adaptive = data["metrics"]["adaptive"]
        result = {
            "accuracy": float(adaptive["accuracy"]),
            "precision": float(adaptive["precision"]),
            "recall": float(adaptive["recall"]),
            "f1": float(adaptive["f1"]),
            "imageAuroc": float(data["metrics"]["image_AUROC"]),
            "confusionMatrix": [
                [int(v) for v in row] for row in adaptive["confusion_matrix"]
            ],
            "evaluatedImageCount": int(data["test_image_count"]),
        }
        return result
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
        logger.exception("图片级指标解析失败：%s", report_path)
        raise_biz(ERR_METRICS_PARSE_FAILED)


def _parse_pixel_metrics(report_path, missing):
    if not report_path or not Path(report_path).is_file():
        missing.append("iou")
        return None
    try:
        with open(report_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return float(data["overall"]["IoU"])
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
        logger.exception("像素级指标解析失败：%s", report_path)
        missing.append("iou")
        return None


def _parse_pixel_auroc(csv_path, missing):
    if not csv_path or not Path(csv_path).is_file():
        missing.append("pixelAuroc")
        return None, None
    try:
        values = []
        with open(csv_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                values.append(float(row["pixel_auroc"]))
        if not values:
            missing.append("pixelAuroc")
            return None, None
        return sum(values) / len(values), len(values)
    except (OSError, csv.Error, KeyError, TypeError, ValueError):
        logger.exception("Pixel AUROC 解析失败：%s", csv_path)
        missing.append("pixelAuroc")
        return None, None


def get_model_metrics(category):
    entry = registry_service.get_entry(category)
    missing = []

    image = _parse_image_report(entry["metricsReportPath"], missing)
    iou = _parse_pixel_metrics(entry["pixelMetricsPath"], missing)
    pixel_auroc, pixel_auroc_count = _parse_pixel_auroc(
        entry["pixelAurocCsvPath"], missing
    )

    evaluated_count = image["evaluatedImageCount"] if image else None
    scope = (
        f"基于 MVTec AD {category} 测试集（{evaluated_count} 张图片）的离线评估结论"
        if evaluated_count
        else "暂无离线评估数据"
    )
    pixel_scope = (
        f"{pixel_auroc_count} 张异常图片逐图 Pixel AUROC 的平均值"
        if pixel_auroc_count
        else "暂无 Pixel AUROC 数据"
    )

    experimental = registry_service.is_experimental_category(category)
    if experimental:
        scope = f"实验模型指标｜{scope}"

    return {
        "accuracy": image["accuracy"] if image else None,
        "precision": image["precision"] if image else None,
        "recall": image["recall"] if image else None,
        "f1": image["f1"] if image else None,
        "imageAuroc": image["imageAuroc"] if image else None,
        "pixelAuroc": pixel_auroc,
        "iou": iou,
        "confusionMatrix": image["confusionMatrix"] if image else None,
        "evaluatedImageCount": evaluated_count,
        "datasetScope": scope,
        "pixelAurocScope": pixel_scope,
        "missingIndicators": missing,
        "experimental": experimental,
        "experimentalDescription": (
            EXPERIMENTAL_MODEL_META[category]["experimentDescription"]
            if experimental and category in EXPERIMENTAL_MODEL_META
            else None
        ),
    }