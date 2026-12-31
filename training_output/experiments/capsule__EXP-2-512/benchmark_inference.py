# -*- coding: utf-8 -*-
"""EXP-2-512 推理性能与内存基准。

独立进程实测：
1. 模型从 checkpoint 加载一次的耗时与 RSS 增量（模型加载内存）
2. 逐图纯推理耗时（不含 checkpoint 重载，与管线逐图重载的口径区分开）
3. 同时复测 256 基线与 384 实验模型的加载内存与推理耗时，用于对比

运行条件与训练管线一致：单线程限制（OMP/MKL/OPENBLAS/NUMEXPR=1）。
产物：inference_benchmark.json（写入本实验目录）
"""
import ctypes
import json
import os
import time

# 线程限制与训练/评估管线保持一致（constants.py 中定义）
for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[var] = "1"

import ctypes.wintypes as wt
import torch


class PMC(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD), ("PageFaultCount", wt.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def rss_mb():
    """当前进程工作集（MB）。GetCurrentProcess 伪句柄是 64 位 -1，
    必须以 c_void_p 传递，否则截断为 32 位导致 ERROR_INVALID_HANDLE。"""
    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    h = ctypes.c_void_p(-1)
    ok = ctypes.windll.kernel32.K32GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb)
    if ok == 0:
        ok2 = ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb)
        if ok2 == 0:
            return None
    return pmc.WorkingSetSize / 2**20


def bench_model(name, ckpt_path, image_size, sample_images):
    """加载一次模型后逐图推理，返回计时与内存数据。"""
    from anomalib.engine import Engine
    from anomalib.models import Patchcore

    result = {"name": name, "image_size": image_size, "checkpoint": ckpt_path}

    rss0 = rss_mb()
    torch.cuda.empty_cache() if torch.cuda.is_available() else None

    model = Patchcore(
        backbone="wide_resnet50_2",
        layers=["layer2", "layer3"],
        pre_trained=True,
        coreset_sampling_ratio=0.1,
        num_neighbors=9,
        pre_processor=Patchcore.configure_pre_processor(image_size=(image_size, image_size)),
    )

    t0 = time.perf_counter()
    # 首次 predict 完成模型构建 + checkpoint 权重加载
    engine = Engine(default_root_dir=os.path.dirname(ckpt_path))
    first = sample_images[0]
    _ = engine.predict(model=model, ckpt_path=ckpt_path, data_path=str(first), return_predictions=True)
    t_load = time.perf_counter() - t0
    rss1 = rss_mb()

    result["load_time_s"] = round(t_load, 2)
    result["rss_before_load_mb"] = round(rss0, 0) if rss0 else None
    result["rss_after_load_mb"] = round(rss1, 0) if rss1 else None
    result["rss_load_delta_mb"] = round(rss1 - rss0, 0) if (rss0 and rss1) else None

    # 纯推理计时：模型已加载，不再传 ckpt_path
    times = []
    scores = []
    for img in sample_images:
        t0 = time.perf_counter()
        preds = engine.predict(model=model, data_path=str(img), return_predictions=True)
        dt = time.perf_counter() - t0
        times.append(dt)
        scores.append(float(preds[0].pred_score[0].detach().cpu().item()))

    result["inference_images"] = len(sample_images)
    result["per_image_times_s"] = [round(t, 2) for t in times]
    result["mean_inference_s"] = round(sum(times) / len(times), 2)
    result["min_inference_s"] = round(min(times), 2)
    result["max_inference_s"] = round(max(times), 2)
    rss2 = rss_mb()
    result["rss_after_inference_mb"] = round(rss2, 0) if rss2 else None
    result["scores"] = [round(s, 4) for s in scores]
    return result


def main():
    from pathlib import Path

    exp_dir = Path(__file__).resolve().parent
    root = exp_dir.parents[2]
    test_dir = root / "datasets" / "MVTecAD" / "capsule" / "test"

    # 抽样：每类各取前2张，共12张（good/crack/faulty_imprint/poke/scratch/squeeze）
    samples = []
    for cat in ["good", "crack", "faulty_imprint", "poke", "scratch", "squeeze"]:
        imgs = sorted((test_dir / cat).glob("*.png"))[:2]
        samples.extend(imgs)
    print("抽样图片数:", len(samples))

    models = [
        ("256_baseline", root / "training_output" / "capsule" / "checkpoints" / "Patchcore" / "MVTecAD" / "capsule" / "v0" / "weights" / "lightning" / "model.ckpt", 256),
        ("384_exp1", root / "training_output" / "experiments" / "capsule__exp1_384" / "checkpoints" / "Patchcore" / "MVTecAD" / "capsule" / "v1" / "weights" / "lightning" / "model.ckpt", 384),
        ("512_exp2", exp_dir / "checkpoints" / "Patchcore" / "MVTecAD" / "capsule" / "v1" / "weights" / "lightning" / "model.ckpt", 512),
    ]

    results = []
    for name, ckpt, size in models:
        print(f"\n>>> 基准测试 {name} ({size}x{size}) ...")
        r = bench_model(name, str(ckpt), size, samples)
        results.append(r)
        print(f"    加载耗时 {r['load_time_s']}s | RSS增量 {r['rss_load_delta_mb']} MB | "
              f"平均推理 {r['mean_inference_s']}s/图 (min {r['min_inference_s']} / max {r['max_inference_s']})")

    out = exp_dir / "inference_benchmark.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print("\n已写入:", out)


if __name__ == "__main__":
    main()
