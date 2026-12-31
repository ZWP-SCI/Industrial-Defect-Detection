import os

# 限制 OpenBLAS 线程数
os.environ["OPENBLAS_NUM_THREADS"] = "1"

# 限制 MKL 线程数
os.environ["MKL_NUM_THREADS"] = "1"

# 限制 OpenMP 线程数
os.environ["OMP_NUM_THREADS"] = "1"

# 限制 NumExpr 线程数
os.environ["NUMEXPR_NUM_THREADS"] = "1"
from anomalib.data import MVTecAD
from anomalib.models import Patchcore
from anomalib.engine import Engine
import numpy as np   
import torch


def train(category="bottle"):

    print("正在加载数据集...")

    datamodule = MVTecAD(
        root=r"D:\Industrial-Defect-Detection\datasets\MVTecAD",
        category=category,
        train_batch_size=16,
        eval_batch_size=16
    )

    print("正在初始化 PatchCore...")

    model = Patchcore(
        backbone="wide_resnet50_2",
        layers=["layer2", "layer3"],
        pre_trained=True,
        coreset_sampling_ratio=0.1,
        num_neighbors=9
    )

    print("正在初始化训练引擎...")

    engine = Engine(
        max_epochs=1,
        accelerator="auto",
        devices=1,
        default_root_dir=fr"D:\Industrial-Defect-Detection\result/{category}"
    )

    print("开始训练...")

    engine.fit(
        model=model,
        datamodule=datamodule
    )

    print("开始测试...")

    results = engine.test(
        model=model,
        datamodule=datamodule
    )

    print("测试结果：")
    print(results)


if __name__ == "__main__":

    train("bottle")
