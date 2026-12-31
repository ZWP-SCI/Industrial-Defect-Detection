import csv
import json
from datetime import datetime

import cv2
import numpy as np

from training.pipeline_core import paths
from training.pipeline_core.constants import (
    BACKBONE,
    CORESET_SAMPLING_RATIO,
    LAYERS,
    NUM_NEIGHBORS,
    PRE_TRAINED,
)

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp")


def _load_test_items(category):
    test_dir = paths.dataset_category_dir(category) / "test"
    items = []
    for sub in sorted(test_dir.iterdir()):
        if not sub.is_dir():
            continue
        image_paths = sorted(
            p for p in sub.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS
        )
        true_label = 0 if sub.name == "good" else 1
        for image_path in image_paths:
            items.append(
                {
                    "image": image_path,
                    "category": sub.name,
                    "true_label": true_label,
                }
            )
    return items


def _get_metrics(y_true, y_pred):
    from sklearn.metrics import (
        accuracy_score,
        confusion_matrix,
        f1_score,
        precision_score,
        recall_score,
    )

    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist(),
    }


def _pixel_counts(gt_binary, pred_binary):
    tp = int(np.sum((gt_binary == 1) & (pred_binary == 1)))
    fp = int(np.sum((gt_binary == 0) & (pred_binary == 1)))
    fn = int(np.sum((gt_binary == 1) & (pred_binary == 0)))
    tn = int(np.sum((gt_binary == 0) & (pred_binary == 0)))
    return tp, fp, fn, tn


def _pixel_metrics_from_counts(tp, fp, fn, tn, image_count):
    precision = tp / (tp + fp) if tp + fp > 0 else 0
    recall = tp / (tp + fn) if tp + fn > 0 else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall > 0 else 0
    iou = tp / (tp + fp + fn) if tp + fp + fn > 0 else 0
    accuracy = (tp + tn) / (tp + tn + fp + fn) if tp + tn + fp + fn > 0 else 0
    return {
        "image_count": image_count,
        "Precision": float(precision),
        "Recall": float(recall),
        "F1": float(f1),
        "IoU": float(iou),
        "Pixel_Accuracy": float(accuracy),
    }


def evaluate_model(
    category, ckpt_path, selected_threshold, image_size=256, experiment=None
):
    from anomalib.engine import Engine
    from anomalib.models import Patchcore
    from sklearn.metrics import roc_auc_score

    test_items = _load_test_items(category)
    gt_root = paths.dataset_category_dir(category) / "ground_truth"
    maps_dir = paths.anomaly_maps_dir(category, experiment)

    model = Patchcore(
        backbone=BACKBONE,
        layers=LAYERS,
        pre_trained=PRE_TRAINED,
        coreset_sampling_ratio=CORESET_SAMPLING_RATIO,
        num_neighbors=NUM_NEIGHBORS,
        pre_processor=Patchcore.configure_pre_processor(
            image_size=(image_size, image_size)
        ),
    )
    engine = Engine(
        default_root_dir=str(paths.checkpoints_dir(category, experiment))
    )

    results = []
    pixel_records = []

    total_counts = [0, 0, 0, 0]
    category_counts = {}

    for index, item in enumerate(test_items, start=1):
        image_path = item["image"]
        predictions = engine.predict(
            model=model,
            ckpt_path=str(ckpt_path),
            data_path=str(image_path),
            return_predictions=True,
        )
        if not predictions:
            raise RuntimeError(f"预测失败：{image_path}")

        batch = predictions[0]
        score = float(batch.pred_score[0].detach().cpu().item())
        original_label = int(batch.pred_label[0].detach().cpu().item())
        adaptive_label = int(score > selected_threshold)
        anomaly_map = batch.anomaly_map[0].detach().cpu().numpy().astype(np.float32)
        pred_mask = batch.pred_mask[0].detach().cpu().numpy().astype(bool)

        sub_dir = maps_dir / item["category"]
        sub_dir.mkdir(parents=True, exist_ok=True)
        np.save(sub_dir / f"{image_path.stem}.npy", anomaly_map)
        np.save(sub_dir / f"{image_path.stem}_mask.npy", pred_mask)

        results.append(
            {
                "image": str(image_path),
                "category": item["category"],
                "true_label": item["true_label"],
                "pred_score": score,
                "original_label": original_label,
                "adaptive_label": adaptive_label,
            }
        )
        print(
            f"[evaluate {index:03d}/{len(test_items)}] "
            f"{item['category']}/{image_path.name} score={score:.6f} "
            f"adaptive={adaptive_label}",
            flush=True,
        )

        height, width = anomaly_map.shape
        if item["category"] == "good":
            gt_binary = np.zeros((height, width), dtype=np.uint8)
        else:
            gt_path = gt_root / item["category"] / f"{image_path.stem}_mask.png"
            gt_mask = cv2.imread(str(gt_path), cv2.IMREAD_GRAYSCALE)
            if gt_mask is None:
                raise RuntimeError(f"无法读取真实掩码：{gt_path}")
            gt_mask = cv2.resize(
                gt_mask, (width, height), interpolation=cv2.INTER_NEAREST
            )
            gt_binary = (gt_mask > 0).astype(np.uint8)

        pred_binary = pred_mask.astype(np.uint8)
        tp, fp, fn, tn = _pixel_counts(gt_binary, pred_binary)
        for i, value in enumerate((tp, fp, fn, tn)):
            total_counts[i] += value
        bucket = category_counts.setdefault(item["category"], [0, 0, 0, 0])
        for i, value in enumerate((tp, fp, fn, tn)):
            bucket[i] += value

        if item["category"] != "good" and len(np.unique(gt_binary)) >= 2:
            pixel_auroc = roc_auc_score(
                gt_binary.reshape(-1), anomaly_map.reshape(-1)
            )
            pixel_records.append(
                {
                    "category": item["category"],
                    "image": image_path.name,
                    "pixel_auroc": float(pixel_auroc),
                    "anomaly_pixels": int(gt_binary.sum()),
                    "total_pixels": int(gt_binary.size),
                }
            )

    y_true = [r["true_label"] for r in results]
    y_original = [r["original_label"] for r in results]
    y_adaptive = [r["adaptive_label"] for r in results]
    scores = [r["pred_score"] for r in results]

    metrics = {
        "original": _get_metrics(y_true, y_original),
        "adaptive": _get_metrics(y_true, y_adaptive),
        "image_AUROC": float(roc_auc_score(y_true, scores)),
    }

    eval_dir = paths.evaluation_dir(category, experiment)

    with open(
        eval_dir / "image_level_results.csv", "w", newline="", encoding="utf-8-sig"
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "image",
                "category",
                "true_label",
                "pred_score",
                "original_label",
                "adaptive_label",
            ],
        )
        writer.writeheader()
        writer.writerows(results)

    image_report = {
        "category": category,
        "checkpoint": str(ckpt_path),
        "test_image_count": len(results),
        "adaptive_threshold": selected_threshold,
        "metrics": metrics,
        "datasetScope": (
            f"基于 MVTec AD {category} 测试集（{len(results)} 张图片）的离线评估结论"
        ),
        "createdAt": datetime.now().isoformat(timespec="seconds"),
    }
    with open(eval_dir / "image_metrics.json", "w", encoding="utf-8") as f:
        json.dump(image_report, f, ensure_ascii=False, indent=4)

    with open(
        eval_dir / "pixel_image_results.csv", "w", newline="", encoding="utf-8-sig"
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "category",
                "image",
                "pixel_auroc",
                "anomaly_pixels",
                "total_pixels",
            ],
        )
        writer.writeheader()
        writer.writerows(pixel_records)

    pixel_auroc_mean = None
    if pixel_records:
        pixel_auroc_mean = float(
            sum(r["pixel_auroc"] for r in pixel_records) / len(pixel_records)
        )

    pixel_report = {
        "overall": _pixel_metrics_from_counts(*total_counts, len(results)),
        "categories": {
            name: _pixel_metrics_from_counts(*counts, None)
            for name, counts in sorted(category_counts.items())
        },
        "pixelAurocMean": pixel_auroc_mean,
        "pixelAurocImageCount": len(pixel_records),
        "createdAt": datetime.now().isoformat(timespec="seconds"),
    }
    for name, counts in category_counts.items():
        pixel_report["categories"][name]["image_count"] = int(
            sum(1 for r in results if r["category"] == name)
        )

    with open(eval_dir / "pixel_metrics.json", "w", encoding="utf-8") as f:
        json.dump(pixel_report, f, ensure_ascii=False, indent=4)

    return {
        "imageMetrics": image_report,
        "pixelMetrics": pixel_report,
        "pixelAurocMean": pixel_auroc_mean,
    }