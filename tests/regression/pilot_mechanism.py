import json
import shutil
import sys
import time as time_module
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

PILOT_OUT = ROOT / "training_output" / "_mechanism_pilot"
PILOT_ROOT = ROOT / "tests" / "regression" / "pilot_root"
PILOT_DATASET = PILOT_ROOT / "capsule"
PILOT_REGISTRY = PILOT_OUT / "registry_copy.json"

CAPSULE = ROOT / "datasets" / "MVTecAD" / "capsule"

from training.pipeline_core import paths, state_store
from training.pipeline_core.run_logger import RunLogger
from training.run_pipeline import run_stage

CATEGORY = "capsule"


def setup_pilot():
    shutil.rmtree(PILOT_OUT, ignore_errors=True)
    shutil.rmtree(PILOT_ROOT, ignore_errors=True)

    paths.category_output_dir = lambda category, experiment=None: PILOT_OUT
    paths.dataset_category_dir = lambda category: PILOT_DATASET
    paths.DATASETS_DIR = PILOT_ROOT
    paths.REGISTRY_PATH = PILOT_REGISTRY

    PILOT_OUT.mkdir(parents=True, exist_ok=True)
    paths.ensure_category_dirs(CATEGORY)

    for name, count in (
        ("train/good", 8),
        ("test/good", 2),
        ("test/poke", 2),
    ):
        src_dir = CAPSULE / name
        dst_dir = PILOT_DATASET / name
        dst_dir.mkdir(parents=True, exist_ok=True)
        for image in sorted(src_dir.iterdir())[:count]:
            (dst_dir / image.name).write_bytes(image.read_bytes())

    gt_src = CAPSULE / "ground_truth" / "poke"
    gt_dst = PILOT_DATASET / "ground_truth" / "poke"
    gt_dst.mkdir(parents=True, exist_ok=True)
    for mask in sorted(gt_src.iterdir())[:2]:
        (gt_dst / mask.name).write_bytes(mask.read_bytes())

    with open(ROOT / "platform_data" / "model_registry.json", "r", encoding="utf-8") as f:
        registry = json.load(f)
    with open(PILOT_REGISTRY, "w", encoding="utf-8") as f:
        json.dump(registry, f, ensure_ascii=False, indent=2)

    print(f"[setup] 迷你数据集就绪：{PILOT_DATASET}")
    print(f"[setup] 试点产物目录：{PILOT_OUT}")
    print(f"[setup] 注册表副本：{PILOT_REGISTRY}")


def run_phases(phases, label):
    state = state_store.load_state(CATEGORY)
    logger = RunLogger(CATEGORY)

    executed = []
    skipped = []
    for stage in phases:
        if state_store.should_skip(state, stage):
            skipped.append(stage)
            continue
        ok = run_stage(CATEGORY, stage, state, logger)
        executed.append(stage)
        if not ok:
            return label, executed, skipped, "FAILED"

    return label, executed, skipped, "OK"


def inject_failure(stage, reason="机制演练注入的失败"):
    state = state_store.load_state(CATEGORY)
    state_store.mark_failed(state, stage, reason)
    state_store.save_state(CATEGORY, state)
    print(f"[inject] 阶段 {stage} 已置为失败状态")


def snapshot(label):
    state = state_store.load_state(CATEGORY)
    return {
        "label": label,
        "stages": {
            s: state["stages"][s]["status"] for s in state["stages"]
        },
    }


def write_report(runs, snapshots):
    report_dir = PILOT_OUT
    lines = [
        "# 管线机制验证试点报告",
        "",
        "## 演练设计",
        "迷你数据集（capsule 只读复制 8 train / 2 good / 2 poke + GT）+ 隔离产物目录 + 注册表副本。",
        "",
        "## 演练结果",
    ]
    for label, executed, skipped, result in runs:
        lines.append(
            f"- **{label}**：{result}；执行阶段 {executed or '无'}；"
            f"跳过阶段 {skipped or '无'}"
        )
    lines += ["", "## 状态轨迹"]
    for snap in snapshots:
        lines.append(f"- {snap['label']}：{json.dumps(snap['stages'], ensure_ascii=False)}")

    ckpt_files = list((PILOT_OUT / "checkpoints").rglob("*.ckpt")) if (PILOT_OUT / "checkpoints").exists() else []
    lines += ["", f"## 产物核查", f"- checkpoint 数量：{len(ckpt_files)}"]
    if ckpt_files:
        lines.append(f"- checkpoint 路径：{ckpt_files[0]}")
    for name in (
        "split/train_files.txt",
        "split/calibration_files.txt",
        "reproducibility/run_config.json",
        "calibration/thresholds.json",
        "calibration/calibration_scores.csv",
        "evaluation/image_metrics.json",
        "evaluation/pixel_metrics.json",
        "evaluation/image_level_results.csv",
        "evaluation/pixel_image_results.csv",
    ):
        exists = (PILOT_OUT / name).is_file()
        lines.append(f"- {name}：{'存在' if exists else '缺失'}")

    with open(report_dir / "verification_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[report] 已写入 {report_dir / 'verification_report.md'}")


def main():
    setup_pilot()
    snapshots = []

    label, executed, skipped, result = run_phases(
        ["split", "train"], "RUN1（模拟中断：仅执行 split+train 后停止）"
    )
    runs = [(label, executed, skipped, result)]
    snapshots.append(snapshot("RUN1 后"))

    label, executed, skipped, result = run_phases(
        ["split", "train", "calibrate", "evaluate", "register"],
        "RUN2（断点续跑：应跳过 split/train）",
    )
    runs.append((label, executed, skipped, result))
    snapshots.append(snapshot("RUN2 后"))

    inject_failure("evaluate", "机制演练注入的评估失败")
    snapshots.append(snapshot("失败注入后"))

    label, executed, skipped, result = run_phases(
        ["split", "train", "calibrate", "evaluate", "register"],
        "RUN3（失败重试：应跳过 split/train/calibrate，重做 evaluate/register）",
    )
    runs.append((label, executed, skipped, result))
    snapshots.append(snapshot("RUN3 后"))

    write_report(runs, snapshots)

    print("\n===== 演练摘要 =====")
    for label, executed, skipped, result in runs:
        print(f"{label}：{result} | 执行 {executed} | 跳过 {skipped}")

    run2 = runs[1]
    assert run2[3] == "OK" and "split" in run2[2] and "train" in run2[2], "RUN2 断点续跑未跳过已完成阶段"
    run3 = runs[3 - 1]
    assert run3[3] == "OK" and "calibrate" in run3[2], "RUN3 未复用已成功阶段"
    print("\n[PASS] 断点续跑与失败重试机制验证通过（spec 7.1.8）")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()