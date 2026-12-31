import json
from datetime import datetime

from training.pipeline_core import paths
from training.pipeline_core.constants import STAGE_ORDER

STATUS_NOT_STARTED = "未开始"
STATUS_RUNNING = "进行中"
STATUS_SUCCESS = "成功"
STATUS_FAILED = "失败"


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _empty_stage():
    return {
        "status": STATUS_NOT_STARTED,
        "startedAt": None,
        "finishedAt": None,
        "failureReason": None,
        "artifactsPath": None,
    }


def load_state(category, experiment=None):
    state_file = paths.state_path(category, experiment)
    if state_file.is_file():
        with open(state_file, "r", encoding="utf-8") as f:
            return json.load(f)

    return {
        "category": category,
        "artifactsPath": str(paths.category_output_dir(category, experiment)),
        "stages": {stage: _empty_stage() for stage in STAGE_ORDER},
        "lastRunAt": None,
    }


def save_state(category, state, experiment=None):
    state["lastRunAt"] = _now()
    state_file = paths.state_path(category, experiment)
    state_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_file.with_suffix(".json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    import os

    os.replace(tmp, state_file)


def stage_status(state, stage):
    return state["stages"][stage]["status"]


def should_skip(state, stage):
    return stage_status(state, stage) == STATUS_SUCCESS


def mark_started(state, stage):
    state["stages"][stage]["status"] = STATUS_RUNNING
    state["stages"][stage]["startedAt"] = _now()
    state["stages"][stage]["finishedAt"] = None
    state["stages"][stage]["failureReason"] = None


def mark_success(state, stage, artifacts_path=None):
    state["stages"][stage]["status"] = STATUS_SUCCESS
    state["stages"][stage]["finishedAt"] = _now()
    state["stages"][stage]["failureReason"] = None
    if artifacts_path is not None:
        state["stages"][stage]["artifactsPath"] = str(artifacts_path)


def mark_failed(state, stage, reason):
    state["stages"][stage]["status"] = STATUS_FAILED
    state["stages"][stage]["finishedAt"] = _now()
    state["stages"][stage]["failureReason"] = reason


def has_running_stage(state):
    return any(
        state["stages"][stage]["status"] == STATUS_RUNNING for stage in STAGE_ORDER
    )


def get_failure_reason(state, stage):
    return state["stages"][stage]["failureReason"]