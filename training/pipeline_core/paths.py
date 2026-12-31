from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

TRAINING_OUTPUT = ROOT / "training_output"
REGISTRY_PATH = ROOT / "platform_data" / "model_registry.json"
DATASETS_DIR = ROOT / "datasets" / "MVTecAD"


def category_output_dir(category, experiment=None):
    if experiment:
        return TRAINING_OUTPUT / "experiments" / f"{category}__{experiment}"
    return TRAINING_OUTPUT / category


def state_path(category, experiment=None):
    return category_output_dir(category, experiment) / "state.json"


def logs_dir(category, experiment=None):
    return category_output_dir(category, experiment) / "logs"


def split_dir(category, experiment=None):
    return category_output_dir(category, experiment) / "split"


def checkpoints_dir(category, experiment=None):
    return category_output_dir(category, experiment) / "checkpoints"


def calibration_dir(category, experiment=None):
    return category_output_dir(category, experiment) / "calibration"


def evaluation_dir(category, experiment=None):
    return category_output_dir(category, experiment) / "evaluation"


def anomaly_maps_dir(category, experiment=None):
    return evaluation_dir(category, experiment) / "anomaly_maps"


def reproducibility_dir(category, experiment=None):
    return category_output_dir(category, experiment) / "reproducibility"


def dataset_category_dir(category):
    return DATASETS_DIR / category


def ensure_category_dirs(category, experiment=None):
    for directory in (
        category_output_dir(category, experiment),
        logs_dir(category, experiment),
        split_dir(category, experiment),
        checkpoints_dir(category, experiment),
        calibration_dir(category, experiment),
        evaluation_dir(category, experiment),
        reproducibility_dir(category, experiment),
    ):
        directory.mkdir(parents=True, exist_ok=True)