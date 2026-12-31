"""只读诊断：抓取 metal_nut 模型归一化前的原始分数/异常图，并与归一化后结果对比。
不写入任何正式目录；引擎输出目录指向本诊断目录。"""
import json, sys, time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUT = Path(__file__).resolve().parent

from anomalib.engine import Engine
from anomalib.models import Patchcore

CKPT = ROOT / "training_output/metal_nut/checkpoints/Patchcore/MVTecAD/metal_nut/v0/weights/lightning/model.ckpt"
IMAGES = [
    ("good/000.png", "正常"),
    ("scratch/000.png", "异常(划痕)"),
    ("bent/000.png", "异常(弯曲)"),
]
THR = 0.5728275841474534

model = Patchcore()
engine = Engine(default_root_dir=str(OUT / "engine_runs"))

captured = {}
_orig_post = model.post_processor.post_process_batch


def _spy(batch):
    """归一化之前截取原始 image score 与原始 anomaly map。"""
    if getattr(batch, "pred_score", None) is not None:
        captured["raw_score"] = float(batch.pred_score[0].item())
    am = getattr(batch, "anomaly_map", None)
    if am is not None:
        captured["raw_map_max"] = float(am[0].amax().item())
        captured["raw_map_shape"] = tuple(am.shape)
    return _orig_post(batch)


model.post_processor.post_process_batch = _spy

first = True
rows = []
for rel, truth in IMAGES:
    p = ROOT / "datasets/MVTecAD/metal_nut/test" / rel
    t0 = time.perf_counter()
    preds = engine.predict(model=model, ckpt_path=str(CKPT), data_path=str(p), return_predictions=True)
    t_pred = time.perf_counter() - t0
    b = preds[0]
    score = float(b.pred_score[0].item())
    amap = b.anomaly_map[0].detach().cpu().numpy().astype(np.float32)
    mask = b.pred_mask[0].detach().cpu().numpy().astype(bool)
    label_builtin = bool(b.pred_label[0].item()) if b.pred_label is not None else None
    pp = model.post_processor
    raw = captured.get("raw_score")
    imin, imax, ithr = float(pp.image_min), float(pp.image_max), float(pp._image_threshold)
    recomputed = min(1.0, max(0.0, (raw - ithr) / (imax - imin) + 0.5))
    rows.append(dict(
        image=rel, truth=truth, raw_score=raw, raw_map_max=captured.get("raw_map_max"),
        normalized_score=score, recomputed_from_formula=recomputed,
        builtin_label=label_builtin, builtin_image_threshold=ithr,
        map_min=float(amap.min()), map_max=float(amap.max()),
        mask_pixels=int(mask.sum()), mask_ratio=float(mask.mean()),
        platform_label="异常" if score > THR else "正常",
        predict_seconds=round(t_pred, 3), first_call=first,
    ))
    first = False

pp = model.post_processor
info = dict(
    image_min=float(pp.image_min), image_max=float(pp.image_max),
    image_threshold=float(pp._image_threshold), pixel_threshold=float(pp._pixel_threshold),
    pixel_min=float(pp.pixel_min), pixel_max=float(pp.pixel_max),
    normalized_pixel_threshold=float(pp.normalized_pixel_threshold) if hasattr(pp, "normalized_pixel_threshold") else None,
    pre_processor=str(model.pre_processor.transform),
    image_size=getattr(model.pre_processor, "image_size", None),
    pre_processor_class=type(model.pre_processor).__name__,
)
report = dict(post_processor=info, results=rows)
(OUT / "diag_result.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
