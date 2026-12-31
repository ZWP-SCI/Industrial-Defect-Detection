
import csv
import json
from pathlib import Path

import numpy as np
import torch

from anomalib.engine import Engine
from anomalib.models import Patchcore


# ==============================
# 1. 路径配置
# ==============================

ROOT = Path(__file__).resolve().parents[1]

CHECKPOINT = (
    ROOT / "result" / "bottle" / "Patchcore_adaptive"
    / "Patchcore" / "MVTecAD" / "bottle" / "v1"
    / "weights" / "lightning" / "model.ckpt"
)

CALIBRATION_LIST = (
    ROOT / "adaptive_experiment" / "calibration_files.txt"
)

OUTPUT_DIR = ROOT / "adaptive_experiment" / "calibration_results"

# 预先设定的候选百分位数
PERCENTILES = [95, 97, 98, 99]


# ==============================
# 2. 读取校准图片
# ==============================

def load_image_paths():

    if not CALIBRATION_LIST.exists():
        raise FileNotFoundError(
            f"校准图片清单不存在：{CALIBRATION_LIST}"
        )

    image_paths = []

    with open(
        CALIBRATION_LIST,
        "r",
        encoding="utf-8"
    ) as f:

        for line in f:
            path = Path(line.strip())

            if path.is_file():
                image_paths.append(path)
            else:
                raise FileNotFoundError(
                    f"校准图片不存在：{path}"
                )

    if len(image_paths) != 42:
        raise ValueError(
            f"校准图片数量应为42，实际为{len(image_paths)}"
        )

    return image_paths


# ==============================
# 3. 初始化模型
# ==============================

def load_model():

    if not CHECKPOINT.is_file():
        raise FileNotFoundError(
            f"模型检查点不存在：{CHECKPOINT}"
        )

    model = Patchcore()

    engine = Engine(
        default_root_dir=str(OUTPUT_DIR)
    )

    return model, engine


# ==============================
# 4. 批量预测校准图片
# ==============================

def predict_calibration_images(image_paths):

    print("\n正在加载 PatchCore 模型...")

    model, engine = load_model()

    all_scores = []

    print("\n开始预测42张校准图片...")

    for index, image_path in enumerate(image_paths, start=1):

        predictions = engine.predict(
            model=model,
            ckpt_path=str(CHECKPOINT),
            data_path=str(image_path),
            return_predictions=True
        )

        if not predictions:
            raise RuntimeError(
                f"预测没有返回结果：{image_path}"
            )

        batch = predictions[0]

        score = float(
            batch.pred_score[0].detach().cpu().item()
        )

        all_scores.append({
            "image": str(image_path),
            "pred_score": score
        })

        print(
            f"[{index:02d}/42] "
            f"{image_path.name} "
            f"异常分数：{score:.6f}"
        )

    return all_scores


# ==============================
# 5. 计算自适应阈值
# ==============================

def calculate_thresholds(all_scores):

    scores = np.array(
        [item["pred_score"] for item in all_scores],
        dtype=np.float64
    )

    if not np.all(np.isfinite(scores)):
        raise ValueError("异常分数中存在 NaN 或无穷大。")

    thresholds = {}

    for percentile in PERCENTILES:

        threshold = float(
            np.percentile(scores, percentile)
        )

        thresholds[f"P{percentile}"] = threshold

    return scores, thresholds


# ==============================
# 6. 保存实验结果
# ==============================

def save_results(all_scores, scores, thresholds):

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # 保存42张图片的异常分数
    csv_path = OUTPUT_DIR / "calibration_scores.csv"

    with open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=["image", "pred_score"]
        )

        writer.writeheader()
        writer.writerows(all_scores)

    # 保存阈值及实验信息
    result = {
        "checkpoint": str(CHECKPOINT),
        "calibration_image_count": len(all_scores),
        "score_min": float(scores.min()),
        "score_max": float(scores.max()),
        "score_mean": float(scores.mean()),
        "score_std": float(scores.std()),
        "thresholds": thresholds,
        "selected_threshold": thresholds["P99"],
        "selected_rule": "P99"
    }

    json_path = OUTPUT_DIR / "thresholds.json"

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            result,
            f,
            ensure_ascii=False,
            indent=4
        )

    return csv_path, json_path


# ==============================
# 7. 主程序
# ==============================

def main():

    print("=" * 55)
    print("PatchCore 自适应阈值校准")
    print("=" * 55)

    image_paths = load_image_paths()

    print(f"\n成功读取校准图片：{len(image_paths)}张")
    print("模型检查点：", CHECKPOINT)

    all_scores = predict_calibration_images(
        image_paths
    )

    scores, thresholds = calculate_thresholds(
        all_scores
    )

    csv_path, json_path = save_results(
        all_scores,
        scores,
        thresholds
    )

    print("\n" + "=" * 55)
    print("阈值计算完成")
    print("=" * 55)

    print(f"异常分数最小值：{scores.min():.6f}")
    print(f"异常分数最大值：{scores.max():.6f}")
    print(f"异常分数平均值：{scores.mean():.6f}")

    print("\n候选异常阈值：")

    for name, value in thresholds.items():
        print(f"{name}: {value:.6f}")

    print("\n当前预先指定的 P99 阈值：")
    print(f"{thresholds['P99']:.6f}")

    print("\n结果保存位置：")
    print(csv_path)
    print(json_path)


if __name__ == "__main__":
    main()
