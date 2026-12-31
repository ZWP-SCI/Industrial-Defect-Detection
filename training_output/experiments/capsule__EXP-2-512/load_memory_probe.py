# -*- coding: utf-8 -*-
"""独立进程单模型加载内存实测。

用法：python load_memory_probe.py <256|384|512>
输出 JSON 行到 stdout。每模型一个全新进程，避免相互干扰。
"""
import ctypes
import ctypes.wintypes as wt
import json
import os
import sys
import time

for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[var] = "1"


class PMC(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD), ("PageFaultCount", wt.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def mem():
    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    h = ctypes.c_void_p(-1)
    ctypes.windll.kernel32.K32GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb)
    return {
        "ws": pmc.WorkingSetSize / 2**20,
        "peak_ws": pmc.PeakWorkingSetSize / 2**20,
        "private_commit": pmc.PagefileUsage / 2**20,
        "peak_commit": pmc.PeakPagefileUsage / 2**20,
    }


def main():
    which = sys.argv[1]
    from pathlib import Path

    exp_dir = Path(__file__).resolve().parent
    root = exp_dir.parents[2]
    ckpts = {
        "256": (root / "training_output" / "capsule" / "checkpoints" / "Patchcore" / "MVTecAD" / "capsule" / "v0" / "weights" / "lightning" / "model.ckpt", 256),
        "384": (root / "training_output" / "experiments" / "capsule__exp1_384" / "checkpoints" / "Patchcore" / "MVTecAD" / "capsule" / "v1" / "weights" / "lightning" / "model.ckpt", 384),
        "512": (exp_dir / "checkpoints" / "Patchcore" / "MVTecAD" / "capsule" / "v1" / "weights" / "lightning" / "model.ckpt", 512),
    }
    ckpt, size = ckpts[which]
    img = root / "datasets" / "MVTecAD" / "capsule" / "test" / "good" / "000.png"

    from anomalib.engine import Engine
    from anomalib.models import Patchcore

    m0 = mem()  # 导入 torch/anomalib 后的基线
    model = Patchcore(
        backbone="wide_resnet50_2",
        layers=["layer2", "layer3"],
        pre_trained=True,
        coreset_sampling_ratio=0.1,
        num_neighbors=9,
        pre_processor=Patchcore.configure_pre_processor(image_size=(size, size)),
    )
    m1 = mem()  # 模型构建（未加载权重）
    engine = Engine(default_root_dir=str(ckpt.parent))
    t0 = time.perf_counter()
    _ = engine.predict(model=model, ckpt_path=str(ckpt), data_path=str(img), return_predictions=True)
    t_load = time.perf_counter() - t0
    m2 = mem()  # 权重加载 + 一次推理后

    out = {
        "model": f"capsule_{which}",
        "image_size": size,
        "ckpt_file_mb": round(os.path.getsize(ckpt) / 2**20, 1),
        "baseline_after_import_mb": round(m0["ws"], 0),
        "after_model_init_mb": round(m1["ws"], 0),
        "after_load_and_1_predict_mb": round(m2["ws"], 0),
        "load_delta_mb": round(m2["ws"] - m0["ws"], 0),
        "private_commit_mb": round(m2["private_commit"], 0),
        "peak_ws_mb": round(m2["peak_ws"], 0),
        "load_time_s": round(t_load, 2),
    }
    print("RESULT:" + json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
