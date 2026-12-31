from training.pipeline_core import paths
from training.pipeline_core.constants import EXPECTED_COUNTS


def _list_images(directory):
    if not directory.is_dir():
        return []
    return sorted([p for p in directory.iterdir() if p.is_file()])


def validate_category(category):
    cat_dir = paths.dataset_category_dir(category)
    problems = []

    if not cat_dir.is_dir():
        return [f"数据集目录不存在：{cat_dir}"]

    train_dir = cat_dir / "train"
    if not train_dir.is_dir():
        problems.append(f"缺少 train 目录：{train_dir}")
    else:
        sub_dirs = sorted([d.name for d in train_dir.iterdir() if d.is_dir()])
        if sub_dirs != ["good"]:
            problems.append(
                f"train 目录应仅含 good 子目录，实际为：{sub_dirs}"
            )
        good_count = len(_list_images(train_dir / "good"))
        expected_train = EXPECTED_COUNTS[category]["train_good"]
        if good_count != expected_train:
            problems.append(
                f"train/good 数量 {good_count} 与预期 {expected_train} 不符"
            )

    test_dir = cat_dir / "test"
    if not test_dir.is_dir():
        problems.append(f"缺少 test 目录：{test_dir}")
    else:
        good_count = 0
        defect_total = 0
        for sub in sorted(test_dir.iterdir()):
            if not sub.is_dir():
                continue
            count = len(_list_images(sub))
            if sub.name == "good":
                good_count = count
            else:
                defect_total += count
        expected_good = EXPECTED_COUNTS[category]["test_good"]
        expected_defects = EXPECTED_COUNTS[category]["test_defects"]
        if good_count != expected_good:
            problems.append(
                f"test/good 数量 {good_count} 与预期 {expected_good} 不符"
            )
        if defect_total != expected_defects:
            problems.append(
                f"test 缺陷图总数 {defect_total} 与预期 {expected_defects} 不符"
            )

    gt_dir = cat_dir / "ground_truth"
    if not gt_dir.is_dir():
        problems.append(f"缺少 ground_truth 目录：{gt_dir}")
    else:
        gt_total = 0
        for sub in sorted(gt_dir.iterdir()):
            if sub.is_dir():
                gt_total += len(_list_images(sub))
        expected_gt = EXPECTED_COUNTS[category]["ground_truth"]
        if gt_total != expected_gt:
            problems.append(
                f"ground_truth 掩码总数 {gt_total} 与预期 {expected_gt} 不符"
            )

        if test_dir.is_dir():
            for sub in sorted(test_dir.iterdir()):
                if not sub.is_dir() or sub.name == "good":
                    continue
                test_count = len(_list_images(sub))
                gt_count = len(_list_images(gt_dir / sub.name))
                if test_count != gt_count:
                    problems.append(
                        f"缺陷类型 {sub.name}：测试图 {test_count} 张与 "
                        f"GT 掩码 {gt_count} 张不一一对应"
                    )

    return problems