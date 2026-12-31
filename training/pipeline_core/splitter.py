import json
from datetime import datetime

import numpy as np

from training.pipeline_core import paths
from training.pipeline_core.constants import (
    BACKBONE,
    BATCH_SIZE,
    CORESET_SAMPLING_RATIO,
    LAYERS,
    MAX_EPOCHS,
    NUM_NEIGHBORS,
    PERCENTILES,
    PRE_TRAINED,
    SELECTED_RULE,
    TRAIN_RATIO,
    TRAIN_SEED,
)
from training.pipeline_core.constants import EXPECTED_COUNTS


def _build_datamodule(category):
    from anomalib.data import MVTecAD

    return MVTecAD(
        root=str(paths.DATASETS_DIR),
        category=category,
        train_batch_size=BATCH_SIZE,
        eval_batch_size=BATCH_SIZE,
        num_workers=0,
        seed=TRAIN_SEED,
    )


def _write_lines(path, lines):
    with open(path, "w", encoding="utf-8") as f:
        for line in lines:
            f.write(f"{line}\n")


def split_dataset(category, experiment=None):
    datamodule = _build_datamodule(category)
    datamodule.setup()

    original_dataset = datamodule.train_data
    total_size = len(original_dataset)

    rng = np.random.default_rng(TRAIN_SEED)
    indices = rng.permutation(total_size)
    train_size = int(total_size * TRAIN_RATIO)

    train_indices = indices[:train_size]
    calibration_indices = indices[train_size:]

    train_dataset = original_dataset.subsample(train_indices.tolist())
    calibration_dataset = original_dataset.subsample(calibration_indices.tolist())

    train_paths = set(str(p) for p in train_dataset.samples["image_path"])
    calibration_paths = set(str(p) for p in calibration_dataset.samples["image_path"])

    if train_paths & calibration_paths:
        raise RuntimeError("训练集和校准集存在重复图片")
    if len(train_paths) + len(calibration_paths) != total_size:
        raise RuntimeError("子集数量之和与总数不符")

    _write_lines(
        paths.split_dir(category, experiment) / "train_files.txt",
        sorted(train_paths),
    )
    _write_lines(
        paths.split_dir(category, experiment) / "calibration_files.txt",
        sorted(calibration_paths),
    )

    return {
        "trainCount": len(train_paths),
        "calibrationCount": len(calibration_paths),
        "total": total_size,
    }


def write_run_config(
    category, split_summary, image_size=256, coreset_ratio=None, experiment=None
):
    config_path = (
        paths.reproducibility_dir(category, experiment) / "run_config.json"
    )
    if config_path.exists():
        return config_path

    config = {
        "category": category,
        "experiment": experiment,
        "seed": TRAIN_SEED,
        "hyperparameters": {
            "backbone": BACKBONE,
            "layers": LAYERS,
            "pre_trained": PRE_TRAINED,
            "coreset_sampling_ratio": (
                coreset_ratio if coreset_ratio is not None else CORESET_SAMPLING_RATIO
            ),
            "num_neighbors": NUM_NEIGHBORS,
            "max_epochs": MAX_EPOCHS,
            "batch_size": BATCH_SIZE,
            "image_size": image_size,
        },
        "split": {
            "trainRatio": TRAIN_RATIO,
            "trainCount": split_summary["trainCount"],
            "calibrationCount": split_summary["calibrationCount"],
            "total": split_summary["total"],
        },
        "percentiles": list(PERCENTILES),
        "selectedRule": SELECTED_RULE,
        "datasetCounts": EXPECTED_COUNTS[category],
        "environment": _environment_snapshot(),
        "createdAt": datetime.now().isoformat(timespec="seconds"),
    }

    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    return config_path


def _environment_snapshot():
    import platform
    import sys

    import anomalib
    import torch

    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "anomalib": anomalib.__version__,
        "torch": torch.__version__,
        "threadLimits": {
            "OPENBLAS_NUM_THREADS": 1,
            "MKL_NUM_THREADS": 1,
            "OMP_NUM_THREADS": 1,
            "NUMEXPR_NUM_THREADS": 1,
        },
    }