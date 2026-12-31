from torch.utils.data import DataLoader
import os
import random
from pathlib import Path

import numpy as np
import torch

from anomalib.data import MVTecAD
from anomalib.models import Patchcore
from anomalib.engine import Engine


# ==============================
# 1. 基础配置
# ==============================

ROOT = Path(r"D:\Industrial-Defect-Detection")

DATASET_ROOT = ROOT / "datasets" / "MVTecAD"

CATEGORY = "bottle"

# 新模型独立保存目录，不覆盖原模型
OUTPUT_DIR = ROOT / "result" / "bottle" / "Patchcore_adaptive"

# 实验数据划分记录
EXPERIMENT_DIR = ROOT / "adaptive_experiment"

SEED = 42

TRAIN_SIZE = 167
CALIBRATION_SIZE = 42

BATCH_SIZE = 16


# ==============================
# 2. 固定随机种子
# ==============================

def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)

    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


# ==============================
# 3. 保存数据划分记录
# ==============================

def save_file_list(dataset, indices, file_path):
    samples = dataset.samples.iloc[indices]

    with open(file_path, "w", encoding="utf-8") as f:
        for image_path in samples["image_path"]:
            f.write(str(image_path) + "\n")


# ==============================
# 4. 划分训练集和校准集
# ==============================

def prepare_datasets():

    print("\n正在加载 MVTec AD 数据集...")

    datamodule = MVTecAD(
        root=DATASET_ROOT,
        category=CATEGORY,
        train_batch_size=BATCH_SIZE,
        eval_batch_size=BATCH_SIZE,
        num_workers=0,
        seed=SEED
    )

    datamodule.setup()

    original_dataset = datamodule.train_data

    total_size = len(original_dataset)

    print(f"原始训练图片数量：{total_size}")

    if total_size != TRAIN_SIZE + CALIBRATION_SIZE:
        raise ValueError(
            f"数据集数量不符合预期：{total_size}"
        )

    # 固定随机种子，随机打乱索引
    rng = np.random.default_rng(SEED)

    indices = rng.permutation(total_size)

    train_indices = indices[:TRAIN_SIZE]
    calibration_indices = indices[TRAIN_SIZE:]

    # 创建两个相互独立的数据集
    train_dataset = original_dataset.subsample(
        train_indices.tolist()
    )

    calibration_dataset = original_dataset.subsample(
        calibration_indices.tolist()
    )

    # 检查数据是否重合
    train_paths = set(train_dataset.samples["image_path"])
    calibration_paths = set(
        calibration_dataset.samples["image_path"]
    )

    if train_paths & calibration_paths:
        raise RuntimeError("训练集和校准集存在重复图片！")

    # 保存数据划分记录
    EXPERIMENT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    save_file_list(
        original_dataset,
        train_indices,
        EXPERIMENT_DIR / "train_files.txt"
    )

    save_file_list(
        original_dataset,
        calibration_indices,
        EXPERIMENT_DIR / "calibration_files.txt"
    )

    print(f"训练集数量：{len(train_dataset)}")
    print(f"校准集数量：{len(calibration_dataset)}")
    print("训练集与校准集没有重复图片。")

    return train_dataset, calibration_dataset


# ==============================
# 5. 训练 PatchCore
# ==============================

def train():

    set_seed(SEED)

    print("=" * 50)
    print("开始 PatchCore 自适应阈值实验")
    print("=" * 50)

    train_dataset, calibration_dataset = prepare_datasets()

    # 创建只包含167张训练图片的数据模块
    from torch.utils.data import DataLoader

    # 创建自定义 DataModule
    custom_datamodule = MVTecAD(
        root=DATASET_ROOT,
        category=CATEGORY,
        train_batch_size=BATCH_SIZE,
        eval_batch_size=BATCH_SIZE,
        num_workers=0,
        seed=SEED
    )

    # 使用 Anomalib 数据集自带的 collate_fn
    custom_datamodule.train_dataloader = lambda: DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0,
        pin_memory=False,
        collate_fn=train_dataset.collate_fn
    )

    print("\n正在初始化 PatchCore...")

    model = Patchcore(
        backbone="wide_resnet50_2",
        layers=["layer2", "layer3"],
        pre_trained=True,
        coreset_sampling_ratio=0.1,
        num_neighbors=9
    )

    print("\n正在初始化训练引擎...")

    engine = Engine(
        max_epochs=1,
        accelerator="auto",
        devices=1,
        default_root_dir=str(OUTPUT_DIR)
    )

    # 正式训练
    print("\n开始训练模型...")

    engine.fit(
        model=model,
        datamodule=custom_datamodule
    )

    print("\n模型训练结束！")

    # 查看训练生成的模型文件
    checkpoint_files = list(
        OUTPUT_DIR.rglob("*.ckpt")
    )

    if checkpoint_files:
        print("\n找到以下模型检查点：")

        for checkpoint in checkpoint_files:
            print(checkpoint)

    else:
        print("\n警告：没有在指定目录中找到 .ckpt 文件。")
        print("请检查 Anomalib 的实际模型保存位置。")

    print("\n训练阶段完成。")
    print("训练图片：167张")
    print("独立校准图片：42张")
    print("校准图片尚未参与训练。")


if __name__ == "__main__":
    train()
