# metal_nut 产出物核查与红线核查记录

> **核查时间**：2026-12-30 01:30
> **核查依据**：tasks.md 4.2、spec 7.1.2 / 7.1.7、design 2.1.3.5

## 一、11 项产出物就绪判定

| # | 产出物 | 状态 | 说明 |
| --- | --- | --- | --- |
| 1 | 数据完整性校验记录 | ✅ | run 日志：metal_nut 220/115/93 校验通过（启动时执行，仅使用 metal_nut 自身数据） |
| 2 | 训练/校准划分清单 | ✅ | `split/train_files.txt`（176 张）+ `split/calibration_files.txt`（44 张），seed 42 |
| 3 | 可复现性配置 | ✅ | `reproducibility/run_config.json`（种子/超参/环境快照，与 capsule 同一套已验证配置） |
| 4 | checkpoint | ✅ | `checkpoints/Patchcore/MVTecAD/metal_nut/v0/weights/lightning/model.ckpt` |
| 5 | ckpt 可加载并完成真实推理 | ✅ | **证明**：evaluate 阶段用该 ckpt 完成了 115 张逐图真实推理（image_level_results.csv 115 行） |
| 6 | 校准结果 | ✅ | `calibration/thresholds.json`（P99=0.5728275841474534，44 张校准）+ `calibration_scores.csv` |
| 7 | 图片级报告 | ✅ | `evaluation/image_metrics.json`（115 张，original+adaptive 双套指标，契约对齐 bottle/capsule） |
| 8 | 像素级报告 | ✅ | `evaluation/pixel_metrics.json` + `pixel_image_results.csv`（93 张异常图逐图 AUROC）+ `evaluation/anomaly_maps/` |
| 9 | 注册条目 | ✅ | `platform_data/model_registry.json` metal_nut=PENDING_CONFIRM |
| 10 | 训练日志 | ✅ | `logs/pipeline_*.log`（五阶段起止/耗时/产物路径） |
| 11 | state.json 全阶段成功 | ✅ | 五阶段 status 全部"成功"（2026-12-30 01:23:12） |

## 二、红线核查（对照 backup/protection_manifest.json 基线）

| 核查项 | 结果 |
| --- | --- |
| 四大受保护目录零写入 | ✅ PASS（mtime 快照比对：14960 文件无新修改） |
| bottle model.ckpt 未被移动/覆盖 | ✅ PASS（存在，204784871 字节） |
| capsule 产物未覆盖 | ✅ 训练串行执行（01:03 启动，capsule 流程 00:05 已结束），产物独立于 `training_output/capsule/` |
| metal_nut 产物目录隔离 | ✅ 全部位于 `training_output/metal_nut/` |
| 注册表 | ✅ metal_nut=PENDING_CONFIRM，bottle/capsule 条目未受影响 |

**结论**：spec 7.1.7（隔离与保护）判定达成，核查通过，metal_nut 进入人工确认节点（PENDING_CONFIRM）。

---

## 三、人工确认注册审计记录

| 项目 | 内容 |
| --- | --- |
| **确认时间** | 2026-12-30T01:33:39（confirmedAt） |
| **操作** | 正式人工确认注册：PENDING_CONFIRM → AVAILABLE |
| **决策人** | 用户（审阅完整真实评估结果后批准） |
| **操作原因** | 用户批准 metal_nut 使用独立校准集 P99 阈值注册为可用模型；注册前五项检查全部通过（checkpoint 完整 210449703 字节 + 单图真实加载推理成功 good/000.png score=0.380112、候选阈值与 P99 一致、状态 PENDING_CONFIRM、10 项产物完整、评估报告与注册配置一致） |
| **阈值来源** | 自适应校准（P99）——44 张独立校准集（seed 42 划分，与测试集零重叠），阈值 0.5728275841474534 |
| **模型版本** | Patchcore_adaptive 模式（wide_resnet50_2 / layer2+layer3 / coreset 0.1 / neighbors 9 / seed 42），checkpoint：`training_output/metal_nut/checkpoints/Patchcore/MVTecAD/metal_nut/v0/weights/lightning/model.ckpt` |
| **评估口径** | 基于 MVTec AD metal_nut 测试集（115 张）的离线评估：P99 判定 Accuracy 0.9652 / Precision 1.0 / Recall 0.9570 / F1 0.9780 / Image AUROC 0.9966；像素级 IoU 0.7254 / Pixel AUROC 均值 0.9803 |
| **不变更声明** | checkpoint、评估报告、bottle/capsule 注册信息均未修改 |