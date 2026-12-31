import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from training.pipeline_core import paths, state_store, validator
from training.pipeline_core.constants import STAGE_ORDER

TEST_CATEGORY = "_unit_test"


def test_state_store():
    state = state_store.load_state(TEST_CATEGORY)
    assert all(
        state["stages"][s]["status"] == "未开始" for s in STAGE_ORDER
    ), "初始状态应为全阶段未开始"

    assert not state_store.should_skip(state, "split"), "未开始不应跳过"

    state_store.mark_started(state, "split")
    assert state["stages"]["split"]["status"] == "进行中"
    assert not state_store.should_skip(state, "split"), "进行中不应跳过"

    state_store.mark_success(state, "split", "/tmp/artifacts")
    assert state_store.should_skip(state, "split"), "成功应跳过"
    assert state["stages"]["split"]["artifactsPath"] == "/tmp/artifacts"

    state_store.mark_failed(state, "train", "测试失败")
    assert state["stages"]["train"]["status"] == "失败"
    assert state_store.get_failure_reason(state, "train") == "测试失败"
    assert not state_store.should_skip(state, "train"), "失败不应跳过"

    state_store.save_state(TEST_CATEGORY, state)
    reloaded = state_store.load_state(TEST_CATEGORY)
    assert reloaded["stages"]["split"]["status"] == "成功"
    assert reloaded["stages"]["train"]["failureReason"] == "测试失败"

    print("[PASS] state_store：读写往返一致 + 断点判断四分支正确")


def test_validator_real():
    for category in ("capsule", "metal_nut"):
        problems = validator.validate_category(category)
        assert problems == [], f"{category} 校验失败：{problems}"
        print(f"[PASS] validator：{category} 真实数据集校验通过")

    problems = validator.validate_category("_nonexistent")
    assert problems and "不存在" in problems[0]
    print("[PASS] validator：不存在的类别被拒绝")


def test_cli_exit_codes():
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "training" / "run_pipeline.py"),
            "--category",
            "bottle",
        ],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    assert result.returncode == 2, f"bottle 应退出码 2，实际 {result.returncode}"
    assert "capsule" in result.stdout, "应打印合法取值清单"
    print("[PASS] run_pipeline：bottle（非法训练类别）退出码 2")

    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "training" / "run_pipeline.py"),
            "--category",
            "random_string",
        ],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    assert result.returncode == 2
    print("[PASS] run_pipeline：任意非法字符串退出码 2")


def test_query_status():
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "training" / "query_status.py"),
        ],
        capture_output=True,
        text=True,
        cwd=str(ROOT),
        encoding="utf-8",
    )
    assert result.returncode == 0
    for category in ("bottle", "capsule", "metal_nut"):
        assert category in result.stdout
    assert "可用" in result.stdout
    assert "未训练" in result.stdout
    print("[PASS] query_status：三类别状态输出正确（bottle 可用、capsule/metal_nut 未训练）")


def main():
    test_state_store()
    test_validator_real()
    test_cli_exit_codes()
    test_query_status()

    shutil.rmtree(paths.category_output_dir(TEST_CATEGORY), ignore_errors=True)
    print("\n管线基础模块单元验证全部通过")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()