import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

CHECKPOINT_PATH = (
    ROOT / "result" / "bottle" / "Patchcore_adaptive"
    / "Patchcore" / "MVTecAD" / "bottle" / "v1"
    / "weights" / "lightning" / "model.ckpt"
)

MODEL_NAME = "PatchCore"
MODEL_VERSION = "Patchcore_adaptive v1"
INFERENCE_DEVICE = "CPU"

THRESHOLDS_JSON_PATH = (
    ROOT / "adaptive_experiment" / "calibration_results" / "thresholds.json"
)

ADAPTIVE_METRICS_PATH = (
    ROOT / "adaptive_experiment" / "test_results" / "adaptive_metrics.json"
)

PIXEL_METRICS_JSON_PATH = (
    ROOT / "pixel_results" / "pixel_segmentation_metrics.json"
)

PIXEL_AUROC_CSV_PATH = (
    ROOT / "pixel_results" / "pixel_image_results.csv"
)

DATA_ROOT = ROOT / "datasets" / "MVTecAD"

PLATFORM_DATA_DIR = ROOT / "platform_data"
DB_DIR = PLATFORM_DATA_DIR / "db"
UPLOADS_DIR = PLATFORM_DATA_DIR / "uploads"
ARTIFACTS_DIR = PLATFORM_DATA_DIR / "artifacts"
LOGS_DIR = PLATFORM_DATA_DIR / "logs"
DB_PATH = DB_DIR / "app.db"
LOG_FILE_PATH = LOGS_DIR / "app.log"
REGISTRY_PATH = PLATFORM_DATA_DIR / "model_registry.json"

SUPPORTED_CATEGORIES = ("bottle", "capsule", "metal_nut")

# 实验检测模式：仅这些类别可通过 detection_mode=experimental 调用
EXPERIMENTAL_CATEGORIES = ("capsule",)

DETECTION_MODES = ("official", "experimental")

# 实验模型元数据（接入版本与配置，供模型管理页与检测响应使用）
EXPERIMENTAL_MODEL_META = {
    "capsule": {
        "modelVersion": "v0-256",
        "imageSize": 256,
        "backbone": "wide_resnet50_2",
        "layers": ["layer2", "layer3"],
        "coresetSamplingRatio": 0.1,
        "numNeighbors": 9,
        "experimentDescription": (
            "Capsule 256×256 PatchCore 基线实验模型（PENDING_CONFIRM）。"
            "检测结果仅供实验研究和系统功能验证，不代表正式生产检测能力。"
        ),
    },
}

DEFAULT_MAX_UPLOAD_MB = 20
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "bmp"}


def ensure_platform_dirs():
    for directory in (DB_DIR, UPLOADS_DIR, ARTIFACTS_DIR, LOGS_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def load_default_threshold():
    with open(THRESHOLDS_JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return float(data["selected_threshold"])