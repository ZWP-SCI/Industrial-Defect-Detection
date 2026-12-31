
import cv2
import json
import numpy as np
import pandas as pd

from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent

PREDICT_DIR = ROOT / "predict_results"
DATASET_DIR = ROOT / "datasets" / "MVTecAD" / "bottle"
GROUND_TRUTH_DIR = DATASET_DIR / "ground_truth"

OUTPUT_DIR = ROOT / "pixel_results"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CATEGORIES = [
    "good",
    "broken_large",
    "broken_small",
    "contamination"
]


def calculate_metrics(y_true, y_pred):
    """计算像素级 Precision、Recall、F1、IoU 和 Accuracy"""

    tp = np.sum((y_true == 1) & (y_pred == 1))
    fp = np.sum((y_true == 0) & (y_pred == 1))
    fn = np.sum((y_true == 1) & (y_pred == 0))
    tn = np.sum((y_true == 0) & (y_pred == 0))

    precision = tp / (tp + fp) if tp + fp > 0 else 0
    recall = tp / (tp + fn) if tp + fn > 0 else 0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall > 0 else 0
    )
    iou = tp / (tp + fp + fn) if tp + fp + fn > 0 else 0
    accuracy = (tp + tn) / (tp + tn + fp + fn)

    return {
        "Precision": float(precision),
        "Recall": float(recall),
        "F1": float(f1),
        "IoU": float(iou),
        "Pixel_Accuracy": float(accuracy),
        "TP": int(tp),
        "FP": int(fp),
        "FN": int(fn),
        "TN": int(tn)
    }


def main():

    all_rows = []
    category_counts = {}

    total_tp = 0
    total_fp = 0
    total_fn = 0
    total_tn = 0

    for category in CATEGORIES:

        category_dir = PREDICT_DIR / category

        if not category_dir.exists():
            print(f"跳过 {category}：预测目录不存在")
            continue

        category_tp = 0
        category_fp = 0
        category_fn = 0
        category_tn = 0
        image_count = 0

        for image_dir in sorted(category_dir.iterdir()):

            if not image_dir.is_dir():
                continue

            pred_path = image_dir / "pred_mask.png"

            if not pred_path.exists():
                continue

            pred_mask = cv2.imread(
                str(pred_path), cv2.IMREAD_GRAYSCALE
            )

            if pred_mask is None:
                continue

            if category == "good":
                gt_mask = np.zeros_like(pred_mask)

            else:
                gt_path = (
                    GROUND_TRUTH_DIR
                    / category
                    / f"{image_dir.name}_mask.png"
                )

                if not gt_path.exists():
                    print(f"缺少真实掩码：{gt_path}")
                    continue

                gt_mask = cv2.imread(
                    str(gt_path), cv2.IMREAD_GRAYSCALE
                )

                if gt_mask is None:
                    continue

                gt_mask = cv2.resize(
                    gt_mask,
                    (pred_mask.shape[1], pred_mask.shape[0]),
                    interpolation=cv2.INTER_NEAREST
                )

            y_true = (gt_mask > 0).astype(np.uint8)
            y_pred = (pred_mask > 0).astype(np.uint8)

            metrics = calculate_metrics(y_true, y_pred)

            category_tp += metrics["TP"]
            category_fp += metrics["FP"]
            category_fn += metrics["FN"]
            category_tn += metrics["TN"]

            image_count += 1

            all_rows.append({
                "category": category,
                "image": image_dir.name,
                **metrics
            })

        if image_count == 0:
            print(f"{category}：没有有效图片")
            continue

        category_metrics = calculate_metrics_from_counts(
            category_tp, category_fp,
            category_fn, category_tn
        )

        category_counts[category] = {
            "image_count": image_count,
            **category_metrics
        }

        total_tp += category_tp
        total_fp += category_fp
        total_fn += category_fn
        total_tn += category_tn

        print(f"\n类别：{category}")
        print(f"有效图片数：{image_count}")
        for key, value in category_metrics.items():
            print(f"{key}: {value}")

    if not all_rows:
        print("没有找到有效预测结果，请检查预测目录。")
        return

    overall = calculate_metrics_from_counts(
        total_tp, total_fp, total_fn, total_tn
    )

    print("\n========== 整体像素级评估 ==========")
    for key, value in overall.items():
        print(f"{key}: {value}")

    print("\n========== 类别评估 ==========")
    for category, metrics in category_counts.items():
        print(category, metrics)

    with open(
        OUTPUT_DIR / "pixel_segmentation_metrics.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(
            {
                "overall": overall,
                "categories": category_counts
            },
            f,
            ensure_ascii=False,
            indent=4
        )

    pd.DataFrame(all_rows).to_csv(
        OUTPUT_DIR / "pixel_segmentation_metrics.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print("\n评估完成！")
    print("结果目录：", OUTPUT_DIR)


def calculate_metrics_from_counts(tp, fp, fn, tn):

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    iou = tp / (tp + fp + fn) if tp + fp + fn else 0
    accuracy = (tp + tn) / (tp + tn + fp + fn)

    return {
        "Precision": float(precision),
        "Recall": float(recall),
        "F1": float(f1),
        "IoU": float(iou),
        "Pixel_Accuracy": float(accuracy)
    }


if __name__ == "__main__":
    main()
