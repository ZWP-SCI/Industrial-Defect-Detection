import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

BASELINE = ROOT / "tests" / "regression" / "baseline"
MAPS_DIR = BASELINE / "maps"

from backend.core.logging_setup import setup_logging
from backend.core.database import get_connection
from backend.services import (
    inference_service,
    metrics_service,
    record_service,
    settings_service,
)
from backend.core.migration import migrate_database
from backend.services.registry_service import sync_category_thresholds

sys.path.insert(0, str(ROOT / "tests" / "regression"))

from fixtures import get_fixture_paths

THRESHOLD_FROM_BASELINE = 0.5
SCORE_TOLERANCE = 1e-6

results = []


def record(name, passed, detail=""):
    results.append((name, passed, detail))
    print(f"[{'PASS' if passed else 'FAIL'}] {name} {detail}", flush=True)


def load_json(name):
    with open(BASELINE / name, "r", encoding="utf-8") as f:
        return json.load(f)


def replay_r1_r3_r4():
    baseline_scores = load_json("inference_scores.json")
    baseline_by_name = {
        f"{img['subDir']}_{Path(img['fileName']).stem}": img
        for img in baseline_scores["images"]
    }
    baseline_stats = {
        f"{img['subDir']}_{Path(img['fileName']).stem}": img
        for img in load_json("artifact_stats.json")["images"]
    }

    inference_service.preload("bottle")

    max_drift = 0.0
    for path in get_fixture_paths():
        stem = f"{path.parent.name}_{path.stem}"
        output = inference_service.predict("bottle", path)

        base = baseline_by_name[stem]
        drift = abs(output.score - base["score"])
        max_drift = max(max_drift, drift)
        record(f"R1 分数一致性 {stem}", drift <= SCORE_TOLERANCE, f"drift={drift:.3e}")

        label = inference_service.judge(output.score, THRESHOLD_FROM_BASELINE)
        record(f"R2 判定一致性 {stem}", label == base["predLabel"], f"label={label}")

        base_map = np.load(MAPS_DIR / f"{stem}_anomaly_map.npy")
        base_mask = np.load(MAPS_DIR / f"{stem}_pred_mask.npy")
        map_close = np.allclose(output.anomaly_map, base_map, atol=1e-6, rtol=0)
        mask_equal = np.array_equal(output.pred_mask, base_mask)
        record(f"R3a 热力图数值 {stem}", map_close, f"allclose@1e-6={map_close}")
        record(f"R3b 掩码逐像素 {stem}", mask_equal)

    record("R1 总体分数漂移上限", max_drift <= SCORE_TOLERANCE, f"max={max_drift:.3e}")


def replay_r5():
    inference_service.preload("bottle")
    path = get_fixture_paths()[0]
    output = inference_service.predict("bottle", path)

    from backend.services import artifact_service

    import tempfile

    original_dir = artifact_service.ARTIFACTS_DIR
    with tempfile.TemporaryDirectory() as tmp:
        artifact_service.ARTIFACTS_DIR = Path(tmp)
        try:
            stats = artifact_service.generate_images("r5_replay", path, output)
            files = sorted(p.name for p in (Path(tmp) / "r5_replay").iterdir())
            expected_files = sorted(
                load_json("artifact_stats.json")["images"][0]["artifactFiles"]
            )
            record("R5 产物文件集合", files == expected_files, f"{len(files)} 文件")

            base = load_json("artifact_stats.json")["images"][0]
            record(
                "R4 产物统计四值",
                abs(stats.mask_area_ratio - base["maskAreaRatio"]) <= 1e-9
                and abs(stats.anomaly_map_min - base["anomalyMapMin"]) <= 1e-9
                and abs(stats.anomaly_map_max - base["anomalyMapMax"]) <= 1e-9
                and abs(stats.anomaly_map_mean - base["anomalyMapMean"]) <= 1e-9,
            )
        finally:
            artifact_service.ARTIFACTS_DIR = original_dir


def replay_r6():
    baseline = load_json("records_snapshot.json")
    current_records = []
    page = 1
    while True:
        result = record_service.get_records(page, 100)
        current_records.extend(result["records"])
        if len(current_records) >= result["total"]:
            break
        page += 1

    base_by_id = {r["recordId"]: r for r in baseline["records"]}
    record("R6a 存量记录条数", len(current_records) >= baseline["total"],
           f"基线 {baseline['total']}，当前 {len(current_records)}")

    missing = [rid for rid in base_by_id if rid not in {r["recordId"] for r in current_records}]
    record("R6b 基线记录逐条保留", not missing, f"缺失 {len(missing)} 条")

    field_mismatch = 0
    for current in current_records:
        base = base_by_id.get(current["recordId"])
        if not base:
            continue
        for key in ("imageName", "predLabel", "predScore", "detectedAt"):
            if current.get(key) != base.get(key):
                field_mismatch += 1
    record("R6c 记录字段一致", field_mismatch == 0, f"不一致字段 {field_mismatch} 个")

    label_match = all(r.get("category") == "bottle" for r in current_records)
    record("R6d 存量记录 category 标注", label_match)


def replay_r7_r9():
    conn = get_connection()
    row = conn.execute(
        "SELECT threshold, thresholdSource FROM category_thresholds WHERE category = 'bottle'"
    ).fetchone()
    record(
        "R7 手动阈值设置保留",
        row is not None
        and abs(float(row["threshold"]) - THRESHOLD_FROM_BASELINE) < 1e-9
        and row["thresholdSource"] == "手动设置",
        f"bottle={row['threshold'] if row else None} ({row['thresholdSource'] if row else None})",
    )

    baseline_db = load_json("db_manifest.json")
    count = conn.execute("SELECT COUNT(*) FROM detection_records").fetchone()[0]
    record("R9a 记录条数不低于基线", count >= baseline_db["recordCount"],
           f"基线 {baseline_db['recordCount']}，当前 {count}")

    settings = conn.execute(
        "SELECT anomalyThreshold FROM system_settings WHERE id = 1"
    ).fetchone()
    record("R9b system_settings 保留", settings is not None,
           f"冻结列值={settings['anomalyThreshold'] if settings else None}")


def replay_r8():
    baseline = load_json("metrics_snapshot.json")["metrics"]
    current = metrics_service.get_model_metrics("bottle")
    for key in ("accuracy", "precision", "recall", "f1", "imageAuroc",
                "pixelAuroc", "iou", "confusionMatrix", "evaluatedImageCount"):
        record(f"R8 指标一致 {key}", current.get(key) == baseline.get(key),
               f"{current.get(key)}")


def main():
    setup_logging()
    migrate_database()
    conn = get_connection()
    sync_category_thresholds(conn)

    replay_r1_r3_r4()
    replay_r5()
    replay_r6()
    replay_r7_r9()
    replay_r8()

    passed = sum(1 for _, ok, _ in results if ok)
    failed = sum(1 for _, ok, _ in results if not ok)
    print(f"\n===== bottle 回归重放（R1~R9 沙箱）：{passed} 通过 / {failed} 失败 =====")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()