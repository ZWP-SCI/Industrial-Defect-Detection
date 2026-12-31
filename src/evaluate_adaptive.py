
import csv
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    roc_auc_score,
)

from anomalib.engine import Engine
from anomalib.models import Patchcore


ROOT = Path(__file__).resolve().parents[1]

# 新模型检查点
CHECKPOINT = (
    ROOT / "result" / "bottle" / "Patchcore_adaptive"
    / "Patchcore" / "MVTecAD" / "bottle" / "v1"
    / "weights" / "lightning" / "model.ckpt"
)

# 测试集目录
TEST_ROOT = ROOT / "datasets" / "MVTecAD" / "bottle" / "test"

# 校准得到的阈值
THRESHOLD_FILE = (
    ROOT / "adaptive_experiment" / "calibration_results"
    / "thresholds.json"
)

# 输出目录
OUTPUT_DIR = ROOT / "adaptive_experiment" / "test_results"

CATEGORIES = [
    "good",
    "broken_large",
    "broken_small",
    "contamination",
]


def load_test_images():
    """读取83张测试图片及其真实标签。"""
    image_items = []

    for category in CATEGORIES:
        category_dir = TEST_ROOT / category

        if not category_dir.is_dir():
            raise FileNotFoundError(
                f"测试类别目录不存在：{category_dir}"
            )

        image_paths = sorted(
            p for p in category_dir.iterdir()
            if p.suffix.lower() in [".png", ".jpg", ".jpeg", ".bmp"]
        )

        true_label = 0 if category == "good" else 1

        for image_path in image_paths:
            image_items.append({
                "image": image_path,
                "category": category,
                "true_label": true_label,
            })

    if len(image_items) != 83:
        raise ValueError(
            f"预期读取83张图片，实际读取{len(image_items)}张。"
        )

    return image_items


def load_threshold():
    """读取校准阶段计算出的P99阈值。"""
    if not THRESHOLD_FILE.is_file():
        raise FileNotFoundError(
            f"阈值文件不存在：{THRESHOLD_FILE}"
        )

    with open(THRESHOLD_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    threshold = float(data["selected_threshold"])
    return threshold


def evaluate_images(image_items, threshold):
    """使用新模型逐张预测测试图片。"""
    if not CHECKPOINT.is_file():
        raise FileNotFoundError(
            f"模型检查点不存在：{CHECKPOINT}"
        )

    print("\n正在加载PatchCore模型...")
    model = Patchcore()
    engine = Engine(default_root_dir=str(OUTPUT_DIR))

    results = []

    print("\n开始评估83张测试图片...")

    for index, item in enumerate(image_items, start=1):
        image_path = item["image"]

        predictions = engine.predict(
            model=model,
            ckpt_path=str(CHECKPOINT),
            data_path=str(image_path),
            return_predictions=True,
        )

        if not predictions:
            raise RuntimeError(
                f"预测失败：{image_path}"
            )

        batch = predictions[0]

        score = float(
            batch.pred_score[0].detach().cpu().item()
        )

        # Anomalib原有的图片级预测标签
        original_label = int(
            batch.pred_label[0].detach().cpu().item()
        )

        # 使用校准得到的P99阈值重新判定
        adaptive_label = int(score > threshold)

        results.append({
            "image": str(image_path),
            "category": item["category"],
            "true_label": item["true_label"],
            "pred_score": score,
            "original_label": original_label,
            "adaptive_label": adaptive_label,
        })

        print(
            f"[{index:02d}/83] "
            f"{image_path.name} | "
            f"真实标签：{item['true_label']} | "
            f"异常分数：{score:.6f} | "
            f"新阈值判定：{adaptive_label}"
        )

    return results


def calculate_metrics(y_true, y_original, y_adaptive, scores):
    """计算原始判定和P99阈值判定的指标。"""

    def get_metrics(y_pred):
        return {
            "accuracy": float(
                accuracy_score(y_true, y_pred)
            ),
            "precision": float(
                precision_score(
                    y_true, y_pred, zero_division=0
                )
            ),
            "recall": float(
                recall_score(
                    y_true, y_pred, zero_division=0
                )
            ),
            "f1": float(
                f1_score(
                    y_true, y_pred, zero_division=0
                )
            ),
            "confusion_matrix": confusion_matrix(
                y_true, y_pred, labels=[0, 1]
            ).tolist(),
        }

    return {
        "original": get_metrics(y_original),
        "adaptive": get_metrics(y_adaptive),
        "image_AUROC": float(
            roc_auc_score(y_true, scores)
        ),
    }


def save_results(results, metrics, threshold):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    csv_path = OUTPUT_DIR / "adaptive_test_results.csv"

    with open(
        csv_path, "w", newline="", encoding="utf-8-sig"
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

    report = {
        "checkpoint": str(CHECKPOINT),
        "test_image_count": len(results),
        "adaptive_threshold": threshold,
        "metrics": metrics,
    }

    json_path = OUTPUT_DIR / "adaptive_metrics.json"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(
            report, f, ensure_ascii=False, indent=4
        )

    return csv_path, json_path


def main():
    print("=" * 60)
    print("PatchCore 自适应阈值测试评估")
    print("=" * 60)

    threshold = load_threshold()
    image_items = load_test_images()

    print(f"\n读取测试图片：{len(image_items)}张")
    print(f"P99自适应阈值：{threshold:.6f}")

    results = evaluate_images(image_items, threshold)

    y_true = [r["true_label"] for r in results]
    y_original = [r["original_label"] for r in results]
    y_adaptive = [r["adaptive_label"] for r in results]
    scores = [r["pred_score"] for r in results]

    metrics = calculate_metrics(
        y_true, y_original, y_adaptive, scores
    )

    csv_path, json_path = save_results(
        results, metrics, threshold
    )

    print("\n" + "=" * 60)
    print("测试评估完成")
    print("=" * 60)

    print("\n一、Anomalib原有判定方式")
    for key, value in metrics["original"].items():
        print(f"{key}: {value}")

    print("\n二、P99自适应阈值判定方式")
    for key, value in metrics["adaptive"].items():
        print(f"{key}: {value}")

    print(
        f"\n三、Image AUROC: "
        f"{metrics['image_AUROC']:.6f}"
    )

    print("\n结果保存位置：")
    print(csv_path)
    print(json_path)


if __name__ == "__main__":
    main()
