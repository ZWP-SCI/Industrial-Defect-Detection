# 管线机制验证试点报告

## 演练设计
迷你数据集（capsule 只读复制 8 train / 2 good / 2 poke + GT）+ 隔离产物目录 + 注册表副本。

## 演练结果
- **RUN1（模拟中断：仅执行 split+train 后停止）**：OK；执行阶段 ['split', 'train']；跳过阶段 无
- **RUN2（断点续跑：应跳过 split/train）**：OK；执行阶段 ['calibrate', 'evaluate', 'register']；跳过阶段 ['split', 'train']
- **RUN3（失败重试：应跳过 split/train/calibrate，重做 evaluate/register）**：OK；执行阶段 ['evaluate']；跳过阶段 ['split', 'train', 'calibrate', 'register']

## 状态轨迹
- RUN1 后：{"split": "成功", "train": "成功", "calibrate": "未开始", "evaluate": "未开始", "register": "未开始"}
- RUN2 后：{"split": "成功", "train": "成功", "calibrate": "成功", "evaluate": "成功", "register": "成功"}
- 失败注入后：{"split": "成功", "train": "成功", "calibrate": "成功", "evaluate": "失败", "register": "成功"}
- RUN3 后：{"split": "成功", "train": "成功", "calibrate": "成功", "evaluate": "成功", "register": "成功"}

## 产物核查
- checkpoint 数量：1
- checkpoint 路径：D:\Industrial-Defect-Detection\training_output\_mechanism_pilot\checkpoints\Patchcore\MVTecAD\capsule\v0\weights\lightning\model.ckpt
- split/train_files.txt：存在
- split/calibration_files.txt：存在
- reproducibility/run_config.json：存在
- calibration/thresholds.json：存在
- calibration/calibration_scores.csv：存在
- evaluation/image_metrics.json：存在
- evaluation/pixel_metrics.json：存在
- evaluation/image_level_results.csv：存在
- evaluation/pixel_image_results.csv：存在
