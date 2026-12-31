import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import argparse
import json
import sys
import time as time_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from training.pipeline_core import (
    calibrator,
    evaluator,
    paths,
    registrar,
    splitter,
    state_store,
    trainer,
    validator,
)
from training.pipeline_core.constants import STAGE_ORDER, TRAINABLE_CATEGORIES
from training.pipeline_core.run_logger import RunLogger

STAGE_PRECONDITIONS = {
    "split": [],
    "train": ["split"],
    "calibrate": ["split", "train"],
    "evaluate": ["split", "train", "calibrate"],
    "register": ["split", "train", "calibrate", "evaluate"],
}


def parse_args():
    parser = argparse.ArgumentParser(description="智检 Vision 统一训练管线")
    parser.add_argument("--category", required=True, help="训练类别")
    parser.add_argument(
        "--stage",
        default="auto",
        choices=["auto", "split", "train", "calibrate", "evaluate", "register"],
    )
    parser.add_argument("--rerun-failed", action="store_true")
    parser.add_argument(
        "--experiment",
        default=None,
        help="实验名称（可选）。提供时产物写入 training_output/experiments/，"
        "注册表写入实验副本，不影响正式注册表",
    )
    parser.add_argument(
        "--image-size",
        type=int,
        default=256,
        help="输入分辨率（默认 256）",
    )
    parser.add_argument(
        "--coreset-ratio",
        type=float,
        default=None,
        help="coreset 采样率（默认 0.1）",
    )
    return parser.parse_args()


def _registry_path(experiment, category):
    if not experiment:
        return None
    return paths.category_output_dir(category, experiment) / "registry_candidate.json"


def _read_registry_status(category, experiment=None):
    with open(
        _registry_path(experiment, category) or paths.REGISTRY_PATH,
        "r",
        encoding="utf-8",
    ) as f:
        registry = json.load(f)
    return registry["categories"][category]["status"]


def _warn_parallel(category, logger, experiment=None):
    for other in TRAINABLE_CATEGORIES:
        if other == category:
            continue
        state_file = paths.state_path(other)
        if not state_file.is_file():
            continue
        other_state = state_store.load_state(other)
        if state_store.has_running_stage(other_state):
            logger.info(
                f"警告：检测到 {other} 存在'进行中'阶段标记，请确认未在并行训练"
            )


def _load_threshold_result(category, experiment=None):
    with open(
        paths.calibration_dir(category, experiment) / "thresholds.json",
        "r",
        encoding="utf-8",
    ) as f:
        return json.load(f)


def _resolve_ckpt_path(state):
    ckpt = state["stages"]["train"].get("artifactsPath")
    if not ckpt:
        raise RuntimeError("训练阶段未记录 checkpoint 路径")
    return Path(ckpt)


def run_stage(
    category, stage, state, logger,
    experiment=None, image_size=256, coreset_ratio=None, registry_path=None,
):
    state_store.mark_started(state, stage)
    state_store.save_state(category, state, experiment)
    logger.stage_start(stage)
    start = time_module.perf_counter()

    try:
        if stage == "split":
            summary = splitter.split_dataset(category, experiment)
            splitter.write_run_config(
                category, summary, image_size, coreset_ratio, experiment
            )
            logger.info(
                f"划分完成：训练 {summary['trainCount']} 张 / 校准 "
                f"{summary['calibrationCount']} 张（共 {summary['total']} 张），"
                f"image_size={image_size}"
            )
            state_store.mark_success(
                state, stage, paths.split_dir(category, experiment)
            )

        elif stage == "train":
            ckpt_path = trainer.train_model(
                category, image_size, experiment, coreset_ratio
            )
            logger.info(f"checkpoint：{ckpt_path}")
            state_store.mark_success(state, stage, str(ckpt_path))

        elif stage == "calibrate":
            ckpt_path = _resolve_ckpt_path(state)
            threshold_result = calibrator.calibrate_threshold(
                category, ckpt_path, image_size, experiment
            )
            logger.info(
                f"P99 阈值：{threshold_result['selected_threshold']:.6f}"
            )
            state_store.mark_success(
                state, stage, paths.calibration_dir(category, experiment)
            )
            if _read_registry_status(category, experiment) == "TRAINING":
                registrar.update_status(
                    category, "PENDING_EVALUATION", registry_path=registry_path
                )
                logger.info("注册表状态 → PENDING_EVALUATION")

        elif stage == "evaluate":
            ckpt_path = _resolve_ckpt_path(state)
            threshold_result = _load_threshold_result(category, experiment)
            summary = evaluator.evaluate_model(
                category,
                ckpt_path,
                threshold_result["selected_threshold"],
                image_size,
                experiment,
            )
            logger.info(
                f"图片级 adaptive Accuracy："
                f"{summary['imageMetrics']['metrics']['adaptive']['accuracy']:.6f}"
            )
            state_store.mark_success(
                state, stage, paths.evaluation_dir(category, experiment)
            )

        elif stage == "register":
            ckpt_path = _resolve_ckpt_path(state)
            threshold_result = _load_threshold_result(category, experiment)
            entry = registrar.register_pending_confirmation(
                category,
                ckpt_path,
                threshold_result,
                registry_path=registry_path,
                experiment=experiment,
            )
            logger.info(
                f"注册条目已生成（状态 PENDING_CONFIRM），阈值 "
                f"{entry['threshold']:.6f}"
            )
            state_store.mark_success(
                state, stage, str(_registry_path(experiment, category) or paths.REGISTRY_PATH)
            )

    except Exception as exc:
        reason = f"{type(exc).__name__}: {exc}"
        state_store.mark_failed(state, stage, reason)
        state_store.save_state(category, state, experiment)
        logger.stage_fail(stage, reason)
        registrar.update_status(
            category, "TRAINING_FAILED", reason, registry_path=registry_path
        )
        logger.info("注册表状态 → TRAINING_FAILED")
        return False

    elapsed = time_module.perf_counter() - start
    state_store.save_state(category, state, experiment)
    logger.stage_end(stage, elapsed)
    return True


def main():
    args = parse_args()
    category = args.category

    if category not in TRAINABLE_CATEGORIES:
        print(
            f"非法类别：{category}。合法取值：{', '.join(TRAINABLE_CATEGORIES)}"
        )
        sys.exit(2)

    if args.image_size not in (256, 320, 384, 448, 512, 768, 1024):
        print(f"非法 image_size：{args.image_size}。合法取值：256 / 512 / 768 / 1024")
        sys.exit(2)
    if args.coreset_ratio is not None and not (0 < args.coreset_ratio <= 1):
        print(f"非法 coreset_ratio：{args.coreset_ratio}。取值范围 (0, 1]")
        sys.exit(2)

    experiment = args.experiment
    registry_path = _registry_path(experiment, category)

    paths.ensure_category_dirs(category, experiment)
    logger = RunLogger(category, experiment)
    state = state_store.load_state(category, experiment)

    if experiment:
        logger.info(
            f"【实验模式】experiment={experiment}，image_size={args.image_size}，"
            f"coreset_ratio={args.coreset_ratio or '默认 0.1'}；"
            f"注册表操作写入实验副本，不影响正式注册表"
        )

    _warn_parallel(category, logger, experiment)

    problems = validator.validate_category(category)
    if problems:
        for problem in problems:
            logger.error(f"[数据校验] {problem}")
        sys.exit(3)
    logger.info("数据完整性校验通过")

    if experiment and not registry_path.is_file():
        import shutil

        shutil.copy2(paths.REGISTRY_PATH, registry_path)
        logger.info(
            f"实验注册表副本初始化：{registry_path}（基线 = 正式注册表）"
        )

    current_status = _read_registry_status(category, experiment)
    if current_status in ("NOT_TRAINED", "TRAINING_FAILED"):
        registrar.update_status(
            category, "TRAINING", registry_path=registry_path
        )
        logger.info("注册表状态 → TRAINING")

    if args.stage == "auto":
        stages_to_run = [
            s for s in STAGE_ORDER if not state_store.should_skip(state, s)
        ]
    else:
        for pre in STAGE_PRECONDITIONS[args.stage]:
            if not state_store.should_skip(state, pre):
                logger.error(
                    f"阶段 {args.stage} 的前置阶段 {pre} 未成功完成，拒绝执行"
                )
                sys.exit(1)
        stages_to_run = [args.stage]

    logger.info(f"待执行阶段：{', '.join(stages_to_run) or '无（全部已完成）'}")

    for stage in stages_to_run:
        if not run_stage(
            category, stage, state, logger,
            experiment=experiment,
            image_size=args.image_size,
            coreset_ratio=args.coreset_ratio,
            registry_path=registry_path,
        ):
            sys.exit(1)

    logger.info("=" * 50)
    logger.info(f"类别 {category} 管线执行完成")
    logger.info(f"产物目录：{paths.category_output_dir(category, experiment)}")
    if experiment:
        logger.info(
            f"实验注册候选：{registry_path}；"
            "请人工审阅评估报告后决定是否替换正式模型（走人工确认流程）"
        )
    else:
        logger.info(
            "请人工审阅评估报告后执行："
            f"python training/confirm_registration.py --category {category}"
        )
    sys.exit(0)


if __name__ == "__main__":
    main()