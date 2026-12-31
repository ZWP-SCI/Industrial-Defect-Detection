import secrets
import shutil
from datetime import datetime
from pathlib import Path

from backend.core.config import ARTIFACTS_DIR, UPLOADS_DIR


def generate_record_id():
    now = datetime.now()
    return f"{now.strftime('%Y%m%d%H%M%S')}_{secrets.token_hex(3)}"


def save_original_image(record_id, extension, data):
    record_dir = UPLOADS_DIR / record_id
    record_dir.mkdir(parents=True, exist_ok=True)
    target = record_dir / f"original.{extension}"
    target.write_bytes(data)
    return target


def cleanup(record_id):
    for base in (UPLOADS_DIR, ARTIFACTS_DIR):
        target = Path(base) / record_id
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)


def get_artifact_urls(record_id):
    prefix = f"/files/artifacts/{record_id}"
    return {
        "originalImage": f"{prefix}/original.png",
        "anomalyHeatmap": f"{prefix}/anomaly_heatmap.png",
        "predMask": f"{prefix}/pred_mask.png",
        "maskOverlay": f"{prefix}/mask_overlay.png",
    }