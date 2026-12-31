# -*- coding: utf-8 -*-
"""EXP-2-512 阶段四/五分析脚本。

用法：训练管线完成后运行
    .venv/Scripts/python training_output/experiments/capsule__EXP-2-512/analyze.py

产出（均写入本实验目录）：
1. calibration/threshold_analysis.json —— P95/P97/P98/P99 各阈值在44张校准图上的
   误报数量、误报率、分数分布、阈值间隔（稳定性）
2. evaluation/per_category_image_metrics.json —— 五种缺陷类别各自的图像级指标
   （检出数、漏检数、漏检率、分数统计）与正常图误报
3. comparison_256_384_512.json —— 三个分辨率的对比汇总
只读取管线产物，不修改任何正式资产。
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

EXP_DIR = Path(__file__).resolve().parent
ROOT = EXP_DIR.parents[2]
BASE256 = ROOT / "training_output" / "capsule"
EXP384 = ROOT / "training_output" / "experiments" / "capsule__exp1_384"


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_csv(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def threshold_analysis():
    thresholds = load_json(EXP_DIR / "calibration" / "thresholds.json")
    rows = load_csv(EXP_DIR / "calibration" / "calibration_scores.csv")
    scores = np.array([float(r["score"]) for r in rows])
    n = len(scores)
    result = {
        "calibration_image_count": n,
        "all_normal": True,  # 校准集44张全部来自 train/good，无异常图
        "note": "校准集全部为正常图片（来自训练集 train/good 划分），因此任何超阈值图片均计为误报",
        "score_distribution": {
            "min": float(scores.min()),
            "p50": float(np.percentile(scores, 50)),
            "p90": float(np.percentile(scores, 90)),
            "p95": float(np.percentile(scores, 95)),
            "p97": float(np.percentile(scores, 97)),
            "p98": float(np.percentile(scores, 98)),
            "p99": float(np.percentile(scores, 99)),
            "max": float(scores.max()),
            "mean": float(scores.mean()),
            "std": float(scores.std()),
        },
        "thresholds": {},
        "stability": {},
    }
    order = ["P95", "P97", "P98", "P99"]
    vals = [thresholds["thresholds"][p] for p in order]
    for p, v in zip(order, vals):
        fp = int((scores > v).sum())
        result["thresholds"][p] = {
            "value": v,
            "false_positives": fp,
            "false_positive_rate": fp / n,
        }
    for i in range(1, len(order)):
        gap = vals[i] - vals[i - 1]
        result["stability"][f"{order[i]}_minus_{order[i-1]}"] = gap
    result["stability"]["p99_minus_max"] = vals[-1] - float(scores.max())
    result["stability"]["note"] = (
        "相邻分位阈值间隔越大、P99 与最大值差距越大，阈值对采样波动越不敏感，越稳定"
    )
    with open(EXP_DIR / "calibration" / "threshold_analysis.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return result


def per_category_image_metrics():
    rows = load_csv(EXP_DIR / "evaluation" / "image_level_results.csv")
    image_metrics = load_json(EXP_DIR / "evaluation" / "image_metrics.json")
    threshold = image_metrics["adaptive_threshold"]
    out = {"threshold": threshold, "categories": {}}
    for cat in ["good", "crack", "faulty_imprint", "poke", "scratch", "squeeze"]:
        sub = [r for r in rows if r["category"] == cat]
        if not sub:
            continue
        scores = np.array([float(r["pred_score"]) for r in sub])
        adaptive = [int(r["adaptive_label"]) for r in sub]
        if cat == "good":
            fp = sum(adaptive)
            out["categories"][cat] = {
                "image_count": len(sub),
                "false_positives": fp,
                "false_positive_rate": fp / len(sub),
                "score_max": float(scores.max()),
            }
        else:
            detected = sum(adaptive)
            out["categories"][cat] = {
                "image_count": len(sub),
                "detected": detected,
                "missed": len(sub) - detected,
                "miss_rate": (len(sub) - detected) / len(sub),
                "score_min": float(scores.min()),
                "score_mean": float(scores.mean()),
                "score_max": float(scores.max()),
            }
    with open(EXP_DIR / "evaluation" / "per_category_image_metrics.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    return out


def build_comparison():
    def extract(base):
        img = load_json(base / "evaluation" / "image_metrics.json")
        pix = load_json(base / "evaluation" / "pixel_metrics.json")
        cal = load_json(base / "calibration" / "thresholds.json")
        a = img["metrics"]["adaptive"]
        return {
            "threshold_p99": cal["selected_threshold"],
            "accuracy": a["accuracy"],
            "precision": a["precision"],
            "recall": a["recall"],
            "f1": a["f1"],
            "confusion_matrix": a["confusion_matrix"],
            "image_auroc": img["metrics"]["image_AUROC"],
            "original_recall": img["metrics"]["original"]["recall"],
            "pixel_iou": pix["overall"]["IoU"],
            "pixel_f1": pix["overall"]["F1"],
            "pixel_accuracy": pix["overall"]["Pixel_Accuracy"],
            "pixel_auroc": pix.get("pixelAurocMean"),
            "per_category_iou": {
                k: v["IoU"] for k, v in pix["categories"].items() if k != "good"
            },
        }

    comp = {
        "256_baseline": extract(BASE256),
        "384_exp1": extract(EXP384),
        "512_exp2": extract(EXP_DIR),
    }
    with open(EXP_DIR / "comparison_256_384_512.json", "w", encoding="utf-8") as f:
        json.dump(comp, f, ensure_ascii=False, indent=2)
    return comp


def main():
    ta = threshold_analysis()
    print("=== 阈值分析 ===")
    for p, info in ta["thresholds"].items():
        print(f"{p}: {info['value']:.6f}  误报 {info['false_positives']}/{ta['calibration_image_count']}"
              f"  误报率 {info['false_positive_rate']:.2%}")
    pc = per_category_image_metrics()
    print("\n=== 各缺陷类别图像级 ===")
    for cat, info in pc["categories"].items():
        if cat == "good":
            print(f"good: 误报 {info['false_positives']}/{info['image_count']}")
        else:
            print(f"{cat}: 检出 {info['detected']}/{info['image_count']}，漏检 {info['missed']}")
    comp = build_comparison()
    print("\n=== 三分辨率对比（关键指标） ===")
    for name, c in comp.items():
        print(f"{name}: P99={c['threshold_p99']:.4f} Acc={c['accuracy']:.4f} "
              f"Recall={c['recall']:.4f} F1={c['f1']:.4f} AUROC={c['image_auroc']:.4f} "
              f"IoU={c['pixel_iou']:.4f} pixelAUROC={c['pixel_auroc']:.4f} "
              f"scratchIoU={c['per_category_iou'].get('scratch'):.4f}")


if __name__ == "__main__":
    sys.exit(main())
