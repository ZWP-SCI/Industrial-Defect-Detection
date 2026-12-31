
from pathlib import Path
import torch

from anomalib.engine import Engine
from anomalib.models import Patchcore


# 1. 获取项目根目录
ROOT = Path(__file__).resolve().parents[1]

# 2. 已训练好的 PatchCore 模型
CHECKPOINT = (
    ROOT
    / "result"
    / "bottle"
    / "Patchcore"
    / "MVTecAD"
    / "bottle"
    / "v3"
    / "weights"
    / "lightning"
    / "model.ckpt"
)

# 3. 选择一张原始测试图片
IMAGE_DIR = (
    ROOT
    / "datasets"
    / "MVTecAD"
    / "bottle"
    / "test"
    / "broken_large"
)

image_files = [
    p for p in IMAGE_DIR.iterdir()
    if p.is_file() and p.suffix.lower() in [".png", ".jpg", ".jpeg"]
]

if not image_files:
    raise FileNotFoundError(f"没有找到测试图片：{IMAGE_DIR}")

IMAGE_PATH = image_files[0]

print("测试图片：", IMAGE_PATH)
print("模型文件：", CHECKPOINT)

if not CHECKPOINT.exists():
    raise FileNotFoundError(f"模型文件不存在：{CHECKPOINT}")


# 4. 创建 PatchCore 模型和推理引擎
model = Patchcore()
engine = Engine(
    default_root_dir=str(ROOT / "predict_results")
)

# 5. 执行预测
print("\n开始加载模型并预测...")

predictions = engine.predict(
    model=model,
    ckpt_path=str(CHECKPOINT),
    data_path=str(IMAGE_PATH),
    return_predictions=True,
)

print("\n预测完成！")
print("返回数据类型：", type(predictions))

# 6. 打印模型输出
def print_value(name, value):
    print(f"\n{name}:")

    if value is None:
        print("  None")
        return

    if isinstance(value, torch.Tensor):
        value = value.detach().cpu()
        print("  类型：Tensor")
        print("  形状：", tuple(value.shape))
        print("  数据类型：", value.dtype)

        if value.numel() > 0:
            print("  最小值：", value.min().item())
            print("  最大值：", value.max().item())
            print("  平均值：", value.float().mean().item())

    else:
        print("  类型：", type(value))
        print("  内容：", str(value)[:500])


def inspect_prediction(item):
    if isinstance(item, (list, tuple)):
        for sub_item in item:
            inspect_prediction(sub_item)
        return

    if isinstance(item, dict):
        for name, value in item.items():
            print_value(name, value)
        return

    print("\n预测对象类型：", type(item))

    fields = [
        "pred_score",
        "pred_label",
        "anomaly_map",
        "pred_mask",
        "image",
        "image_path",
        "mask",
    ]

    for name in fields:
        if hasattr(item, name):
            print_value(name, getattr(item, name))


if predictions is None:
    print("没有返回预测数据，请检查预测配置。")
else:
    inspect_prediction(predictions)

print("\n预测接口测试结束。")
