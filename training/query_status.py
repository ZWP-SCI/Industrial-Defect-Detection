import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.pipeline_core import paths
from training.pipeline_core.constants import (
    STAGE_ORDER,
    SUPPORTED_CATEGORIES,
    TRAINABLE_CATEGORIES,
)

STATUS_LABELS = {
    "NOT_TRAINED": "未训练",
    "TRAINING": "训练中",
    "PENDING_EVALUATION": "待评估",
    "PENDING_CONFIRM": "待确认",
    "AVAILABLE": "可用",
    "TRAINING_FAILED": "训练失败",
}


def parse_args():
    parser = argparse.ArgumentParser(description="训练状态查询")
    parser.add_argument("--category", choices=TRAINABLE_CATEGORIES)
    return parser.parse_args()


def load_registry():
    with open(paths.REGISTRY_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_state_safe(category):
    state_file = paths.state_path(category)
    if not state_file.is_file():
        return None
    with open(state_file, "r", encoding="utf-8") as f:
        return json.load(f)


def print_category(category, registry):
    entry = registry["categories"][category]
    status = entry["status"]
    label = STATUS_LABELS.get(status, status)
    print(f"\n===== {category} =====")
    print(f"注册状态：{label}")

    if entry.get("failureReason"):
        print(f"失败原因：{entry['failureReason']}")
    if entry.get("threshold") is not None:
        print(f"阈值：{entry['threshold']:.6f}（{entry['thresholdSource']}）")
    if entry.get("confirmedAt"):
        print(f"确认时间：{entry['confirmedAt']}")

    state = load_state_safe(category)
    if state is None:
        print("训练状态文件：不存在（未发起过训练）")
        return

    print("阶段状态：")
    for stage in STAGE_ORDER:
        info = state["stages"][stage]
        line = f"  {stage:10s} {info['status']}"
        if info.get("startedAt"):
            line += f"（开始 {info['startedAt']}）"
        if info.get("finishedAt") and info["status"] == "成功":
            line += f"（完成 {info['finishedAt']}）"
        if info.get("failureReason"):
            line += f"（失败原因：{info['failureReason']}）"
        print(line)


def main():
    args = parse_args()
    registry = load_registry()

    categories = [args.category] if args.category else list(SUPPORTED_CATEGORIES)
    for category in categories:
        print_category(category, registry)
    print()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()