import csv
import json
from datetime import datetime
from pathlib import Path

import numpy as np

from training.pipeline_core import paths
from training.pipeline_core.constants import (
    BATCH_SIZE,
    PERCENTILES,
    SELECTED_RULE,
    TRAIN_SEED,
)


def _read_calibration_files(category, experiment=None):
    path = paths.split_dir(category, experiment) / "calibration_files.txt"
    with open(path, "r", encoding="utf-8") as f:
        return [Path(line.strip()) for line in f if line.strip()]


def _predict_score(engine, model, ckpt_path, image_path):
    predictions = engine.predict(
        model=model,
        ckpt_path=str(ckpt_path),
        data_path=str(image_path),
        return_predictions=True,
    )
    if not predictions:
        raise RuntimeError(f"模型没有返回预测结果：{image_path}")
    return float(predictions[0].pred_score[0].detach().cpu().item())


def calibrate_threshold(category, ckpt_path, image_size=256, experiment=None):
    from anomalib.engine import Engine
    from anomalib.models import Patchcore
    from training.pipeline_core.constants import (
        BACKBONE,
        CORESET_SAMPLING_RATIO,
        LAYERS,
        NUM_NEIGHBORS,
        PRE_TRAINED,
    )

    calibration_files = _read_calibration_files(category, experiment)

    model = Patchcore(
        backbone=BACKBONE,
        layers=LAYERS,
        pre_trained=PRE_TRAINED,
        coreset_sampling_ratio=CORESET_SAMPLING_RATIO,
        num_neighbors=NUM_NEIGHBORS,
        pre_processor=Patchcore.configure_pre_processor(
            image_size=(image_size, image_size)
        ),
    )
    engine = Engine(
        default_root_dir=str(paths.checkpoints_dir(category, experiment))
    )

    scores = []
    with open(
        paths.calibration_dir(category, experiment) / "calibration_scores.csv",
        "w",
        encoding="utf-8",
        newline="",
    ) as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["image_path", "score"])
        for image_path in calibration_files:
            score = _predict_score(engine, model, ckpt_path, image_path)
            scores.append(score)
            writer.writerow([str(image_path), repr(score)])
            print(f"[calibrate] {image_path.name}: {score:.6f}", flush=True)

    score_array = np.array(scores)
    percentile_values = np.percentile(score_array, list(PERCENTILES))
    thresholds = {
        f"P{p}": float(v) for p, v in zip(PERCENTILES, percentile_values)
    }
    selected_threshold = thresholds[f"P{PERCENTILES[-1]}"]

    result = {
        "checkpoint": str(ckpt_path),
        "calibration_image_count": len(scores),
        "score_min": float(score_array.min()),
        "score_max": float(score_array.max()),
        "score_mean": float(score_array.mean()),
        "score_std": float(score_array.std()),
        "thresholds": thresholds,
        "selected_threshold": selected_threshold,
        "selected_rule": SELECTED_RULE,
        "createdAt": datetime.now().isoformat(timespec="seconds"),
    }

    with open(
        paths.calibration_dir(category, experiment) / "thresholds.json",
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(result, f, ensure_ascii=False, indent=4)

    return result