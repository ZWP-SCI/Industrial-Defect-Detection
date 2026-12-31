
import csv
import json
from pathlib import Path

import cv2
import numpy as np

from anomalib.engine import Engine
from anomalib.models import Patchcore

from sklearn.metrics import (
    roc_auc_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)


# =========================
# 1. 路径配置
# =========================

ROOT = Path(__file__).resolve().parents[1]

DATA_ROOT = ROOT / "datasets" / "MVTecAD" / "bottle" / "test"

CHECKPOINT = (
    ROOT / "result" / "bottle" / "Patchcore"
    / "MVTecAD" / "bottle" / "v3"
    / "weights" / "lightning" / "model.ckpt"
)

OUTPUT_DIR = ROOT / "batch_results"

# 每张图片的热力图、掩码等保存到这里
PREDICTION_OUTPUT_DIR = ROOT / "predict_results"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
PREDICTION_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CATEGORIES = {
    "good": 0,
    "broken_large": 1,
    "broken_small": 1,
    "contamination": 1,
}


# =========================
# 2. 保存单张图片的预测结果
# =========================

def save_prediction_files(
    image_path,
    category,
    anomaly_map,
    pred_mask,
):
    """
    保存单张图片的异常热力图、原始异常分数图和预测掩码。
    """

    image_path = Path(str(image_path))

    output_dir = (
        PREDICTION_OUTPUT_DIR
        / category
        / image_path.stem
    )

    output_dir.mkdir(parents=True, exist_ok=True)

    # 确保异常图为二维 float32 数组
    anomaly_map = np.asarray(
        anomaly_map,
        dtype=np.float32
    ).squeeze()

    if anomaly_map.ndim != 2:
        raise ValueError(
            f"异常图维度不正确：{anomaly_map.shape}"
        )

    # 保存原始异常分数图，不进行归一化
    np.save(
        output_dir / "anomaly_map.npy",
        anomaly_map
    )

    # 归一化仅用于生成可视化热力图
    min_value = float(anomaly_map.min())
    max_value = float(anomaly_map.max())

    if max_value > min_value:
        normalized = (
            (anomaly_map - min_value)
            / (max_value - min_value)
            * 255
        ).astype(np.uint8)
    else:
        normalized = np.zeros(
            anomaly_map.shape,
            dtype=np.uint8
        )

    heatmap = cv2.applyColorMap(
        normalized,
        cv2.COLORMAP_JET
    )

    cv2.imwrite(
        str(output_dir / "anomaly_heatmap.png"),
        heatmap
    )

    # 保存模型原始预测掩码
    if pred_mask is not None:

        pred_mask = np.asarray(pred_mask).squeeze()

        if pred_mask.ndim != 2:
            raise ValueError(
                f"预测掩码维度不正确：{pred_mask.shape}"
            )

        mask_image = (
            (pred_mask > 0).astype(np.uint8) * 255
        )

        cv2.imwrite(
            str(output_dir / "pred_mask.png"),
            mask_image
        )


# =========================
# 3. 提取并保存批量预测结果
# =========================

def collect_predictions(
    item,
    category,
    true_label,
    records,
):
    """
    递归处理 Engine.predict 返回的数据。
    同时保存每张图片的异常图和预测掩码。
    """

    if isinstance(item, (list, tuple)):
        for sub_item in item:
            collect_predictions(
                sub_item,
                category,
                true_label,
                records,
            )
        return

    if not hasattr(item, "pred_score"):
        raise TypeError(
            f"无法识别预测对象：{type(item)}"
        )

    scores = (
        item.pred_score.detach().cpu().reshape(-1)
    )

    labels = (
        item.pred_label.detach().cpu().reshape(-1)
    )

    paths = item.image_path

    if isinstance(paths, (str, Path)):
        paths = [str(paths)]

    paths = list(paths)

    if len(paths) != len(scores):
        raise ValueError(
            f"图片路径数量与预测数量不一致："
            f"{len(paths)} vs {len(scores)}"
        )

    # 读取异常图
    if not hasattr(item, "anomaly_map"):
        raise AttributeError("预测结果中没有 anomaly_map")

    anomaly_maps = (
        item.anomaly_map.detach().cpu().numpy()
    )

    # 读取预测掩码
    masks = None

    if hasattr(item, "pred_mask") and item.pred_mask is not None:
        masks = item.pred_mask.detach().cpu().numpy()

    if anomaly_maps.shape[0] != len(scores):
        raise ValueError(
            "异常图数量与预测分数数量不一致"
        )

    mask_ratios = None

    if masks is not None:
        mask_ratios = masks.reshape(
            masks.shape[0], -1
        ).astype(np.float32).mean(axis=1)

    for i in range(len(scores)):

        image_path = str(paths[i])

        score = float(scores[i].item())
        pred_label = bool(labels[i].item())

        anomaly_map = anomaly_maps[i]

        pred_mask = (
            masks[i]
            if masks is not None
            else None
        )

        # 保存异常图和掩码
        save_prediction_files(
            image_path=image_path,
            category=category,
            anomaly_map=anomaly_map,
            pred_mask=pred_mask,
        )

        records.append({
            "image_path": image_path,
            "category": category,
            "true_label": true_label,
            "pred_score": score,
            "pred_label": int(pred_label),
            "mask_area_ratio": (
                float(mask_ratios[i])
                if mask_ratios is not None
                else None
            ),
        })


# =========================
# 4. 执行批量预测
# =========================

def main():

    if not CHECKPOINT.exists():
        raise FileNotFoundError(
            f"模型文件不存在：{CHECKPOINT}"
        )

    if not DATA_ROOT.exists():
        raise FileNotFoundError(
            f"测试集不存在：{DATA_ROOT}"
        )

    print("=" * 60)
    print("PatchCore bottle 批量缺陷检测")
    print("=" * 60)

    model = Patchcore()

    engine = Engine(
        default_root_dir=str(
            ROOT / "batch_engine_results"
        )
    )

    records = []

    for category, true_label in CATEGORIES.items():

        category_dir = DATA_ROOT / category

        if not category_dir.exists():
            print(f"\n跳过不存在的目录：{category_dir}")
            continue

        image_files = [
            p for p in category_dir.iterdir()
            if p.is_file()
            and p.suffix.lower() in [
                ".png", ".jpg", ".jpeg", ".bmp"
            ]
        ]

        print(f"\n类别：{category}")
        print(f"图片数量：{len(image_files)}")
        print("开始批量预测...")

        if not image_files:
            continue

        predictions = engine.predict(
            model=model,
            ckpt_path=str(CHECKPOINT),
            data_path=str(category_dir),
            return_predictions=True,
        )

        if predictions is None:
            raise RuntimeError(
                f"{category} 没有返回预测结果"
            )

        before_count = len(records)

        collect_predictions(
            predictions,
            category,
            true_label,
            records,
        )

        current_count = len(records) - before_count

        print(
            f"完成预测：{current_count}/{len(image_files)}"
        )

        if current_count != len(image_files):
            raise RuntimeError(
                f"{category} 预测数量不匹配："
                f"实际图片 {len(image_files)} 张，"
                f"返回结果 {current_count} 张。"
            )

    if not records:
        raise RuntimeError("没有得到任何预测结果。")

    # =========================
    # 5. 保存图片级 CSV
    # =========================

    csv_path = OUTPUT_DIR / "image_results.csv"

    fieldnames = [
        "image_path",
        "category",
        "true_label",
        "pred_score",
        "pred_label",
        "mask_area_ratio",
    ]

    with open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(records)

    # =========================
    # 6. 计算图片级指标
    # =========================

    y_true = np.array([
        r["true_label"] for r in records
    ])

    y_pred = np.array([
        r["pred_label"] for r in records
    ])

    y_score = np.array([
        r["pred_score"] for r in records
    ])

    metrics = {
        "total_images": int(len(records)),
        "normal_images": int(np.sum(y_true == 0)),
        "anomaly_images": int(np.sum(y_true == 1)),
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
        "f1_score": float(
            f1_score(
                y_true, y_pred, zero_division=0
            )
        ),
        "image_auroc": (
            float(roc_auc_score(y_true, y_score))
            if len(np.unique(y_true)) == 2
            else None
        ),
        "confusion_matrix": confusion_matrix(
            y_true,
            y_pred,
            labels=[0, 1],
        ).tolist(),
    }

    metrics_path = OUTPUT_DIR / "metrics.json"

    with open(
        metrics_path,
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(
            metrics,
            f,
            ensure_ascii=False,
            indent=4,
        )

    # =========================
    # 7. 输出结果
    # =========================

    print("\n" + "=" * 60)
    print("批量检测完成")
    print("=" * 60)

    print("总图片数：", metrics["total_images"])
    print("正常图片数：", metrics["normal_images"])
    print("异常图片数：", metrics["anomaly_images"])

    print("\n图片级评估指标：")

    for key in [
        "accuracy",
        "precision",
        "recall",
        "f1_score",
        "image_auroc",
    ]:
        value = metrics[key]

        if value is not None:
            print(f"{key}: {value:.4f}")
        else:
            print(f"{key}: 无法计算")

    print("\n混淆矩阵：")
    print("[[TN, FP],")
    print(" [FN, TP]]")
    print(metrics["confusion_matrix"])

    print("\nCSV 文件：", csv_path)
    print("指标文件：", metrics_path)
    print("逐图片预测结果：", PREDICTION_OUTPUT_DIR)


if __name__ == "__main__":
    main()
