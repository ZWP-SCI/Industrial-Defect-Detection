import logging
import sys
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass

import numpy as np

from backend.core.config import PLATFORM_DATA_DIR, ROOT, SUPPORTED_CATEGORIES
from backend.core.errors import ERR_INFERENCE_FAILED, raise_biz
from backend.services import registry_service

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_previous_flag = sys.dont_write_bytecode
sys.dont_write_bytecode = True
try:
    from src.adaptive_threshold import predict_by_threshold
finally:
    sys.dont_write_bytecode = _previous_flag

logger = logging.getLogger(__name__)

_ENGINE_RUNS_DIR = PLATFORM_DATA_DIR / "anomalib_runs"

MAX_CACHED_MODELS = 2


class ModelState:
    NOT_LOADED = "NOT_LOADED"
    LOADING = "LOADING"
    READY = "READY"
    INFERRING = "INFERRING"
    FAILED = "FAILED"


@dataclass
class InferenceOutput:
    score: float
    anomaly_map: np.ndarray
    pred_mask: np.ndarray


_cache: "OrderedDict[str, tuple]" = OrderedDict()
_states: dict = {}
_manager_lock = threading.Lock()
_cpu_lock = threading.Lock()


def _set_state(category, state):
    with _manager_lock:
        _states[category] = state


def get_state(category):
    with _manager_lock:
        return _states.get(category, ModelState.NOT_LOADED)


def get_model_states():
    return {category: get_state(category) for category in SUPPORTED_CATEGORIES}


def _build_model_and_engine():
    from anomalib.engine import Engine
    from anomalib.models import Patchcore

    model = Patchcore()
    engine = Engine(default_root_dir=str(_ENGINE_RUNS_DIR))
    return model, engine


def _resolve_checkpoint(category, experimental):
    if experimental:
        return str(registry_service.get_experimental_checkpoint_path(category))
    return str(registry_service.get_checkpoint_path(category))


def _load_category(category, experimental=False):
    with _cpu_lock:
        with _manager_lock:
            if category in _cache:
                _cache.move_to_end(category)
                _set_state(category, ModelState.READY)
                return
            ckpt_path = _resolve_checkpoint(category, experimental)

        _set_state(category, ModelState.LOADING)
        start = time.perf_counter()
        try:
            model, engine = _build_model_and_engine()
            with _manager_lock:
                _cache[category] = (model, engine, ckpt_path)
                while len(_cache) > MAX_CACHED_MODELS:
                    evicted, _ = _cache.popitem(last=False)
                    logger.info(
                        "LRU 淘汰类别模型：%s（缓存上限 %d）",
                        evicted, MAX_CACHED_MODELS,
                    )
            _set_state(category, ModelState.READY)
            logger.info(
                "模型加载完成：%s，耗时 %.2f 秒，检查点：%s",
                category, time.perf_counter() - start, ckpt_path,
            )
        except Exception as exc:
            _set_state(category, ModelState.FAILED)
            logger.exception("模型加载失败：%s", category)
            raise_biz(50001)


def preload(category="bottle"):
    with _manager_lock:
        if category in _cache:
            _cache.move_to_end(category)
            return
    _load_category(category)


def predict(category, image_path, experimental=False):
    if experimental:
        registry_service.ensure_experimental_ready(category)

    with _manager_lock:
        cached = category in _cache
    if not cached:
        _load_category(category, experimental=experimental)

    with _manager_lock:
        model, engine, ckpt_path = _cache[category]
        _cache.move_to_end(category)

    with _cpu_lock:
        _set_state(category, ModelState.INFERRING)
        try:
            predictions = engine.predict(
                model=model,
                ckpt_path=ckpt_path,
                data_path=str(image_path),
                return_predictions=True,
            )
            if not predictions:
                raise RuntimeError("模型没有返回预测结果")

            batch = predictions[0]
            score = float(batch.pred_score[0].detach().cpu().item())
            anomaly_map = (
                batch.anomaly_map[0].detach().cpu().numpy().astype(np.float32)
            )
            pred_mask = (
                batch.pred_mask[0].detach().cpu().numpy().astype(bool)
            )
            return InferenceOutput(
                score=score, anomaly_map=anomaly_map, pred_mask=pred_mask
            )
        except Exception as exc:
            logger.exception("推理失败：%s / %s", category, image_path)
            raise_biz(ERR_INFERENCE_FAILED, reason=str(exc) or type(exc).__name__)
        finally:
            _set_state(category, ModelState.READY)


def judge(score, threshold):
    return predict_by_threshold(score, threshold)