import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.pipeline_core import paths, registrar
from training.pipeline_core.constants import TRAINABLE_CATEGORIES


def parse_args():
    parser = argparse.ArgumentParser(description="人工确认注册（待确认 → 可用）")
    parser.add_argument("--category", required=True, choices=TRAINABLE_CATEGORIES)
    parser.add_argument("--yes", action="store_true")
    return parser.parse_args()


def _fail(reason):
    print(f"[拒绝确认] {reason}")
    sys.exit(1)


def _load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def print_summary(category, entry):
    image_report = _load_json(entry["metricsReportPath"])
    pixel_report = _load_json(entry["pixelMetricsPath"])

    adaptive = image_report["metrics"]["adaptive"]
    print("\n" + "=" * 56)
    print(f"类别 {category} 评估结果摘要")
    print("=" * 56)
    print(f"评估范围：{image_report['datasetScope']}")
    print(f"checkpoint：{entry['checkpointPath']}")
    print(f"判定阈值：{entry['threshold']:.6f}（{entry['thresholdSource']}）")
    print("\n图片级指标（自适应阈值判定）：")
    print(f"  Accuracy : {adaptive['accuracy']:.6f}")
    print(f"  Precision: {adaptive['precision']:.6f}")
    print(f"  Recall   : {adaptive['recall']:.6f}")
    print(f"  F1       : {adaptive['f1']:.6f}")
    print(f"  混淆矩阵 : {adaptive['confusion_matrix']}")
    print(f"  Image AUROC: {image_report['metrics']['image_AUROC']:.6f}")

    print("\n像素级指标：")
    print(f"  IoU: {pixel_report['overall']['IoU']:.6f}")
    if pixel_report.get("pixelAurocMean") is not None:
        print(
            f"  Pixel AUROC 均值: {pixel_report['pixelAurocMean']:.6f}"
            f"（{pixel_report['pixelAurocImageCount']} 张异常图逐图平均）"
        )

    print("\n报告文件：")
    print(f"  {entry['metricsReportPath']}")
    print(f"  {entry['pixelMetricsPath']}")
    print(f"  {entry['pixelAurocCsvPath']}")
    print("=" * 56)


def main():
    args = parse_args()
    category = args.category

    with open(paths.REGISTRY_PATH, "r", encoding="utf-8") as f:
        registry = json.load(f)

    entry = registry["categories"].get(category)
    if entry is None:
        _fail(f"注册表缺少类别条目：{category}")
    if entry["status"] != "PENDING_CONFIRM":
        _fail(f"当前状态为 {entry['status']}，仅「待确认」状态可执行确认")

    report_path = Path(entry["metricsReportPath"])
    pixel_path = Path(entry["pixelMetricsPath"])
    ckpt_path = Path(entry["checkpointPath"])

    if not report_path.is_file() or not pixel_path.is_file():
        registrar.update_status(
            category, "TRAINING_FAILED", "评估报告文件缺失，确认被拒"
        )
        _fail("评估报告文件缺失，状态已回退为 TRAINING_FAILED，请重新评估")

    try:
        image_report = _load_json(report_path)
        pixel_report = _load_json(pixel_path)
        assert "metrics" in image_report and "overall" in pixel_report
    except Exception as exc:
        registrar.update_status(
            category, "TRAINING_FAILED", f"评估报告解析失败：{exc}"
        )
        _fail(f"评估报告解析失败（{exc}），状态已回退为 TRAINING_FAILED")

    if not ckpt_path.is_file():
        registrar.update_status(
            category, "TRAINING_FAILED", "checkpoint 文件缺失，确认被拒"
        )
        _fail("checkpoint 文件缺失，状态已回退为 TRAINING_FAILED")

    print_summary(category, entry)

    if not args.yes:
        answer = input("\n确认将该类别注册为可用模型吗？(y/n)：").strip().lower()
        if answer != "y":
            print("已取消确认，状态保持 PENDING_CONFIRM")
            sys.exit(0)

    entry = registrar.confirm_available(category)
    print(f"\n[确认成功] {category} 已注册为可用模型")
    print(f"confirmedAt：{entry['confirmedAt']}")
    print("平台重启或下次请求校验时自动生效")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()