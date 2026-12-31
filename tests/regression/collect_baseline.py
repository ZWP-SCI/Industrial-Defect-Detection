import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from backend.core.config import load_default_threshold
from backend.core.database import get_connection, init_database
from backend.core.logging_setup import setup_logging
from backend.services import (
    artifact_service,
    inference_service,
    metrics_service,
    record_service,
    settings_service,
)

from fixtures import FIXTURE_IMAGES, MANUAL_THRESHOLD_FOR_BASELINE, get_fixture_paths

BASELINE_DIR = Path(__file__).resolve().parent / "baseline"
MAPS_DIR = BASELINE_DIR / "maps"
TMP_ARTIFACTS = Path(__file__).resolve().parent / "tmp_artifacts"


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(name, payload):
    with open(BASELINE_DIR / name, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def collect_b1_b2_b3(threshold):
    scores = []
    for path in get_fixture_paths():
        output = inference_service.predict(path)
        label = inference_service.judge(output.score, threshold)
        scores.append(
            {
                "subDir": path.parent.name,
                "fileName": path.name,
                "score": output.score,
                "predLabel": label,
            }
        )
        stem = f"{path.parent.name}_{path.stem}"
        import numpy as np

        np.save(MAPS_DIR / f"{stem}_anomaly_map.npy", output.anomaly_map)
        np.save(MAPS_DIR / f"{stem}_pred_mask.npy", output.pred_mask)
        print(f"[B1-B3] {stem}: score={output.score:.6f} label={label}", flush=True)
    return scores


def collect_b4():
    stats = []
    original_artifacts_dir = artifact_service.ARTIFACTS_DIR
    artifact_service.ARTIFACTS_DIR = TMP_ARTIFACTS
    try:
        for path in get_fixture_paths():
            record_id = f"baseline_{path.parent.name}_{path.stem}"
            output = inference_service.predict(path)
            stat = artifact_service.generate_images(record_id, path, output)
            files = sorted(p.name for p in (TMP_ARTIFACTS / record_id).iterdir())
            stats.append(
                {
                    "subDir": path.parent.name,
                    "fileName": path.name,
                    "maskAreaRatio": stat.mask_area_ratio,
                    "anomalyMapMin": stat.anomaly_map_min,
                    "anomalyMapMax": stat.anomaly_map_max,
                    "anomalyMapMean": stat.anomaly_map_mean,
                    "artifactFiles": files,
                }
            )
            print(f"[B4] {record_id}: 7 文件 {len(files)}", flush=True)
    finally:
        artifact_service.ARTIFACTS_DIR = original_artifacts_dir
        shutil.rmtree(TMP_ARTIFACTS, ignore_errors=True)
    return stats


def collect_b5():
    records = []
    page = 1
    while True:
        result = record_service.get_records(page, 100)
        records.extend(result["records"])
        if len(records) >= result["total"]:
            break
        page += 1
    return records


def collect_b8():
    conn = get_connection()
    conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    conn.commit()
    count = conn.execute("SELECT COUNT(*) FROM detection_records").fetchone()[0]
    return {
        "dbPath": str(ROOT / "platform_data" / "db" / "app.db"),
        "sha256": sha256(ROOT / "platform_data" / "db" / "app.db"),
        "recordCount": count,
    }


def main():
    setup_logging()
    BASELINE_DIR.mkdir(parents=True, exist_ok=True)
    MAPS_DIR.mkdir(parents=True, exist_ok=True)

    init_database(load_default_threshold())

    settings_service.update_threshold(MANUAL_THRESHOLD_FOR_BASELINE)
    threshold = settings_service.get_current_threshold()
    print(f"[B6 前置] 阈值已置为手动值 {threshold}", flush=True)

    inference_service.load()
    assert inference_service.get_state() == "READY", "模型加载失败，中止基线采集"

    now = datetime.now().isoformat(timespec="seconds")

    scores = collect_b1_b2_b3(threshold)
    write_json(
        "inference_scores.json",
        {"collectedAt": now, "threshold": threshold, "images": scores},
    )

    artifact_stats = collect_b4()
    write_json("artifact_stats.json", {"collectedAt": now, "images": artifact_stats})

    records = collect_b5()
    write_json(
        "records_snapshot.json",
        {"collectedAt": now, "total": len(records), "records": records},
    )

    settings_snapshot = settings_service.get_settings()
    write_json("settings_snapshot.json", {"collectedAt": now, "settings": settings_snapshot})

    metrics_snapshot = metrics_service.get_model_metrics()
    write_json("metrics_snapshot.json", {"collectedAt": now, "metrics": metrics_snapshot})

    db_manifest = collect_b8()
    write_json("db_manifest.json", {"collectedAt": now, **db_manifest})

    write_json(
        "LOCKED.json",
        {
            "lockedAt": now,
            "note": "基线一经采集即锁定只读，禁止重采迁就新代码",
            "fixtureImages": [
                {"subDir": sub, "fileName": name} for sub, name in FIXTURE_IMAGES
            ],
        },
    )

    print(f"[DONE] B1~B8 基线采集完成，共 {len(scores)} 图，历史记录 {len(records)} 条", flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()