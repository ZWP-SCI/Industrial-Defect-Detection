import random
import shutil
import sys

import numpy as np

from training.pipeline_core import paths
from training.pipeline_core.constants import (
    BACKBONE,
    BATCH_SIZE,
    CORESET_SAMPLING_RATIO,
    LAYERS,
    MAX_EPOCHS,
    MIN_FREE_DISK_BYTES,
    NUM_NEIGHBORS,
    PRE_TRAINED,
    TRAIN_SEED,
)


def set_seed(seed):
    import torch

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def install_windows_latest_workaround():
    import os

    if not sys.platform.startswith("win"):
        return

    from anomalib.utils import path as al_path

    if getattr(al_path._make_latest_windows, "_zhijian_patched", False):
        return

    def make_latest_dir(latest, target):
        if os.path.lexists(str(latest)):
            al_path._safe_remove_path(latest)
        latest.mkdir(exist_ok=True)
        (latest / ".version_pointer").write_text(
            str(target.resolve()), encoding="utf-8"
        )

    make_latest_dir._zhijian_patched = True
    al_path._make_latest_windows = make_latest_dir


def check_disk_space():
    usage = shutil.disk_usage(paths.ROOT)
    if usage.free < MIN_FREE_DISK_BYTES:
        raise RuntimeError(
            f"磁盘剩余空间不足：{usage.free / 1024 ** 3:.2f} GB "
            f"低于下限 {MIN_FREE_DISK_BYTES / 1024 ** 3:.2f} GB，中止训练"
        )


def _read_split_file(category, name, experiment=None):
    path = paths.split_dir(category, experiment) / name
    with open(path, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]


def _load_train_dataset(category, experiment=None):
    from anomalib.data import MVTecAD

    datamodule = MVTecAD(
        root=str(paths.DATASETS_DIR),
        category=category,
        train_batch_size=BATCH_SIZE,
        eval_batch_size=BATCH_SIZE,
        num_workers=0,
        seed=TRAIN_SEED,
    )
    datamodule.setup()
    original_dataset = datamodule.train_data

    train_files = set(_read_split_file(category, "train_files.txt", experiment))
    samples = original_dataset.samples
    matched = samples[samples["image_path"].apply(lambda p: str(p) in train_files)]

    if len(matched) != len(train_files):
        raise RuntimeError(
            f"训练清单 {len(train_files)} 张与数据集匹配 {len(matched)} 张不一致"
        )

    indices = matched.index.tolist()
    return original_dataset.subsample(indices)


def train_model(category, image_size=256, experiment=None, coreset_ratio=None):
    from anomalib.data import MVTecAD
    from anomalib.engine import Engine
    from anomalib.models import Patchcore
    from torch.utils.data import DataLoader

    install_windows_latest_workaround()
    set_seed(TRAIN_SEED)
    check_disk_space()

    train_dataset = _load_train_dataset(category, experiment)

    custom_datamodule = MVTecAD(
        root=str(paths.DATASETS_DIR),
        category=category,
        train_batch_size=BATCH_SIZE,
        eval_batch_size=BATCH_SIZE,
        num_workers=0,
        seed=TRAIN_SEED,
    )

    custom_datamodule.train_dataloader = lambda: DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0,
        pin_memory=False,
        collate_fn=train_dataset.collate_fn,
    )

    effective_coreset = coreset_ratio if coreset_ratio is not None else CORESET_SAMPLING_RATIO

    model = Patchcore(
        backbone=BACKBONE,
        layers=LAYERS,
        pre_trained=PRE_TRAINED,
        coreset_sampling_ratio=effective_coreset,
        num_neighbors=NUM_NEIGHBORS,
        pre_processor=Patchcore.configure_pre_processor(
            image_size=(image_size, image_size)
        ),
    )

    engine = Engine(
        max_epochs=MAX_EPOCHS,
        accelerator="auto",
        devices=1,
        default_root_dir=str(paths.checkpoints_dir(category, experiment)),
    )

    engine.fit(model=model, datamodule=custom_datamodule)

    ckpt_files = sorted(
        paths.checkpoints_dir(category, experiment).rglob("*.ckpt"),
        key=lambda p: p.stat().st_mtime,
    )
    if not ckpt_files:
        raise RuntimeError("训练完成但未在产物目录中找到 .ckpt 文件")

    return ckpt_files[-1]