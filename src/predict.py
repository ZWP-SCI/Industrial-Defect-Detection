
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image

from anomalib.engine import Engine
from anomalib.models import Patchcore


ROOT = Path(__file__).resolve().parents[1]

DEFAULT_CHECKPOINT = (
    ROOT / "result" / "bottle" / "Patchcore"
    / "MVTecAD" / "bottle" / "v3"
    / "weights" / "lightning" / "model.ckpt"
)


def load_model(checkpoint):
    """加载已经训练好的 PatchCore 模型。"""

    if not checkpoint.exists():
        raise FileNotFoundError(f"模型文件不存在：{checkpoint}")

    model = Patchcore()

    engine = Engine(
        default_root_dir=str(ROOT / "predict_results")
    )

    return model, engine


def get_prediction(image_path, checkpoint):
    """执行单张图片预测。"""

    model, engine = load_model(checkpoint)

    predictions = engine.predict(
        model=model,
        ckpt_path=str(checkpoint),
        data_path=str(image_path),
        return_predictions=True,
    )

    if not predictions:
        raise RuntimeError("模型没有返回预测结果。")

    # 当前测试已经确认：返回列表中的元素为 ImageBatch
    batch = predictions[0]

    score = float(batch.pred_score[0].detach().cpu().item())
    label = bool(batch.pred_label[0].detach().cpu().item())

    anomaly_map = (
        batch.anomaly_map[0]
        .detach()
        .cpu()
        .numpy()
        .astype(np.float32)
    )

    pred_mask = (
        batch.pred_mask[0]
        .detach()
        .cpu()
        .numpy()
        .astype(bool)
    )

    return score, label, anomaly_map, pred_mask


def save_results(image_path, score, label, anomaly_map, pred_mask):
    """生成并保存检测结果。"""

    output_dir = (
            ROOT / "predict_results"
            / image_path.parent.name
            / image_path.stem
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    # 读取原始图片
    original = np.array(
        Image.open(image_path).convert("RGB")
    )

    height, width = anomaly_map.shape

    # 将原图调整到热力图尺寸
    original = cv2.resize(
        original,
        (width, height)
    )

    # 归一化仅用于热力图显示，不改变模型分数
    min_value = float(anomaly_map.min())
    max_value = float(anomaly_map.max())

    if max_value > min_value:
        normalized_map = (
            (anomaly_map - min_value)
            / (max_value - min_value)
            * 255
        ).astype(np.uint8)
    else:
        normalized_map = np.zeros(
            anomaly_map.shape,
            dtype=np.uint8
        )

    # 生成异常热力图
    heatmap = cv2.applyColorMap(
        normalized_map,
        cv2.COLORMAP_JET
    )

    # 原图转为 OpenCV 的 BGR 格式
    original_bgr = cv2.cvtColor(
        original,
        cv2.COLOR_RGB2BGR
    )

    # 生成热力图叠加图
    overlay = cv2.addWeighted(
        original_bgr,
        0.5,
        heatmap,
        0.5,
        0
    )

    # 生成二值缺陷掩码
    mask_image = pred_mask.astype(np.uint8) * 255

    # 将掩码标记为红色并叠加到原图
    mask_overlay = original_bgr.copy()
    mask_overlay[pred_mask] = (0, 0, 255)

    mask_overlay = cv2.addWeighted(
        original_bgr,
        0.6,
        mask_overlay,
        0.4,
        0
    )

    # 保存结果
    cv2.imwrite(
        str(output_dir / "original.png"),
        original_bgr
    )

    cv2.imwrite(
        str(output_dir / "anomaly_heatmap.png"),
        heatmap
    )

    cv2.imwrite(
        str(output_dir / "anomaly_overlay.png"),
        overlay
    )

    cv2.imwrite(
        str(output_dir / "pred_mask.png"),
        mask_image
    )

    cv2.imwrite(
        str(output_dir / "mask_overlay.png"),
        mask_overlay
    )

    # 保存原始异常分数矩阵
    np.save(
        output_dir / "anomaly_map.npy",
        anomaly_map
    )

    # 保存检测信息
    result = {
        "image": str(image_path),
        "pred_score": score,
        "pred_label": "异常" if label else "正常",
        "anomaly_map_min": min_value,
        "anomaly_map_max": max_value,
        "anomaly_map_mean": float(anomaly_map.mean()),
        "mask_area_ratio": float(pred_mask.mean()),
        "output_dir": str(output_dir),
    }

    with open(
        output_dir / "result.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(
            result,
            f,
            ensure_ascii=False,
            indent=4
        )

    return result


def main():
    parser = argparse.ArgumentParser(
        description="PatchCore 工业产品缺陷检测"
    )

    parser.add_argument(
        "--image",
        type=str,
        required=True,
        help="待检测图片路径"
    )

    parser.add_argument(
        "--checkpoint",
        type=str,
        default=str(DEFAULT_CHECKPOINT),
        help="PatchCore 模型文件路径"
    )

    args = parser.parse_args()

    image_path = Path(args.image).resolve()
    checkpoint = Path(args.checkpoint).resolve()

    if not image_path.is_file():
        raise FileNotFoundError(
            f"图片不存在：{image_path}"
        )

    print("=" * 50)
    print("PatchCore 工业缺陷检测系统")
    print("=" * 50)

    print("待检测图片：", image_path)
    print("模型文件：", checkpoint)

    print("\n正在执行预测...")

    score, label, anomaly_map, pred_mask = get_prediction(
        image_path,
        checkpoint
    )

    result = save_results(
        image_path,
        score,
        label,
        anomaly_map,
        pred_mask
    )

    print("\n预测完成！")
    print("-" * 40)
    print("异常分数：", round(score, 6))
    print("预测结果：", result["pred_label"])
    print("热力图尺寸：", anomaly_map.shape)
    print("掩码尺寸：", pred_mask.shape)
    print("掩码面积比例：", round(result["mask_area_ratio"] * 100, 2), "%")
    print("结果保存位置：", result["output_dir"])
    print("-" * 40)


if __name__ == "__main__":
    main()
