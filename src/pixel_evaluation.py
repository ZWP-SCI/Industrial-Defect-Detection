
from pathlib import Path
import numpy as np
import cv2
import pandas as pd

from sklearn.metrics import (
    roc_auc_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)


# ==============================
# 1. 路径配置
# ==============================

ROOT = Path(__file__).resolve().parents[1]

DATA_ROOT = ROOT / "datasets" / "MVTecAD" / "bottle"
PREDICT_ROOT = ROOT / "predict_results"
OUTPUT_DIR = ROOT / "pixel_results"

CATEGORIES = [
    "broken_large",
    "broken_small",
    "contamination",
]


# ==============================
# 2. 单张图片的像素级评估
# ==============================

def evaluate_single_image(category, image_name):
    """
    将模型预测结果与真实缺陷掩码进行比较。
    """

    image_stem = Path(image_name).stem

    # 模型输出
    result_dir = (
        PREDICT_ROOT
        / category
        / image_stem
    )

    anomaly_map_path = result_dir / "anomaly_map.npy"

    # 真实掩码
    gt_mask_path = (
        DATA_ROOT
        / "ground_truth"
        / category
        / f"{image_stem}_mask.png"
    )

    if not anomaly_map_path.exists():
        raise FileNotFoundError(anomaly_map_path)

    if not gt_mask_path.exists():
        raise FileNotFoundError(gt_mask_path)

    # 读取异常热力图
    anomaly_map = np.load(anomaly_map_path).astype(
        np.float32
    )

    # 读取真实缺陷掩码
    gt_mask = cv2.imread(
        str(gt_mask_path),
        cv2.IMREAD_GRAYSCALE
    )

    if gt_mask is None:
        raise ValueError(f"无法读取真实掩码：{gt_mask_path}")

    # 最近邻插值，将真实掩码调整到模型输出尺寸
    height, width = anomaly_map.shape

    gt_mask = cv2.resize(
        gt_mask,
        (width, height),
        interpolation=cv2.INTER_NEAREST
    )

    # 转换为二值标签
    gt_binary = (gt_mask > 0).astype(np.uint8)

    # 检查真实掩码是否包含缺陷
    if len(np.unique(gt_binary)) < 2:
        return None

    # 展平为一维数组
    y_true = gt_binary.reshape(-1)
    y_score = anomaly_map.reshape(-1)

    # 计算像素级 AUROC
    pixel_auroc = roc_auc_score(
        y_true,
        y_score
    )

    return {
        "category": category,
        "image": image_name,
        "pixel_auroc": pixel_auroc,
        "anomaly_pixels": int(y_true.sum()),
        "total_pixels": int(y_true.size),
    }


# ==============================
# 3. 主程序
# ==============================

def main():

    print("=" * 60)
    print("PatchCore 像素级缺陷定位评估")
    print("=" * 60)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    records = []

    for category in CATEGORIES:

        print(f"\n正在评估类别：{category}")

        test_dir = DATA_ROOT / "test" / category

        image_paths = sorted(
            test_dir.glob("*.png")
        )

        success_count = 0

        for image_path in image_paths:

            result = evaluate_single_image(
                category,
                image_path.name
            )

            if result is None:
                print(
                    f"跳过：{image_path.name} "
                    "真实掩码没有缺陷像素"
                )
                continue

            records.append(result)
            success_count += 1

        print(
            f"完成：{success_count}/{len(image_paths)}"
        )

    # 保存每张图片的 AUROC
    df = pd.DataFrame(records)

    csv_path = OUTPUT_DIR / "pixel_image_results.csv"

    df.to_csv(
        csv_path,
        index=False,
        encoding="utf-8-sig"
    )

    # 计算各类别平均 AUROC
    print("\n" + "=" * 60)
    print("各类别 Pixel AUROC")
    print("=" * 60)

    for category in CATEGORIES:

        category_df = df[
            df["category"] == category
        ]

        if len(category_df) > 0:

            mean_auc = category_df[
                "pixel_auroc"
            ].mean()

            print(
                f"{category}: {mean_auc:.4f}"
            )

    # 所有图片的平均 AUROC
    if len(df) > 0:

        print("\n整体图片平均 Pixel AUROC：")

        print(
            f"{df['pixel_auroc'].mean():.4f}"
        )

    print("\n评估完成！")
    print("结果保存位置：", csv_path)


if __name__ == "__main__":
    main()
