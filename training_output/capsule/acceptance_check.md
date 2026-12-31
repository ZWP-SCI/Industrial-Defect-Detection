# capsule 产出物核查与红线核查记录

> **核查时间**：2026-12-30 00:10
> **核查依据**：tasks.md 3.2、spec 7.1.2 / 7.1.7、design 2.1.3.5

## 一、11 项产出物就绪判定

| # | 产出物 | 状态 | 说明 |
| --- | --- | --- | --- |
| 1 | 数据完整性校验记录 | ✅ | run 日志：capsule 219/132/109 校验通过（启动时执行） |
| 2 | 训练/校准划分清单 | ✅ | `split/train_files.txt`（175 张）+ `split/calibration_files.txt`（44 张），seed 42 |
| 3 | 可复现性配置 | ✅ | `reproducibility/run_config.json`（种子/超参/环境快照） |
| 4 | checkpoint | ✅ | `checkpoints/Patchcore/MVTecAD/capsule/v0/weights/lightning/model.ckpt` |
| 5 | ckpt 可加载并完成真实推理 | ✅ | **证明**：evaluate 阶段用该 ckpt 完成了 132 张逐图真实推理（image_level_results.csv 132 行，含真实分数） |
| 6 | 校准结果 | ✅ | `calibration/thresholds.json`（P99=0.6345181262493134，44 张校准）+ `calibration_scores.csv` |
| 7 | 图片级报告 | ✅ | `evaluation/image_metrics.json`（132 张，original+adaptive 双套指标，契约对齐 bottle） |
| 8 | 像素级报告 | ✅ | `evaluation/pixel_metrics.json` + `pixel_image_results.csv`（109 张异常图逐图 AUROC）+ `evaluation/anomaly_maps/`（132 张逐图异常图与掩码） |
| 9 | 注册条目 | ✅ | `platform_data/model_registry.json` capsule=PENDING_CONFIRM，阈值/路径/报告路径齐备 |
| 10 | 训练日志 | ✅ | `logs/pipeline_20261229_234555.log`（五阶段起止/耗时/产物路径） |
| 11 | state.json 全阶段成功 | ✅ | 五阶段 status 全部"成功"（2026-12-30 00:05:44） |

**人工确认记录**：待任务 3.3 用户确认后补充（confirmedAt）。

## 二、红线核查（对照 backup/protection_manifest.json 基线）

| 核查项 | 结果 |
| --- | --- |
| 四大受保护目录零写入（src/result/datasets/adaptive_experiment） | ✅ PASS（mtime 快照比对：14960 文件无新修改） |
| model.ckpt 未被移动/覆盖 | ✅ PASS（存在，204784871 字节） |
| capsule 训练产物目录隔离 | ✅ 全部位于 `training_output/capsule/` |
| 平台写区 | ✅ 注册表写入位于 `platform_data/`（设计规定写区） |

**结论**：spec 7.1.7（隔离与保护）判定达成，核查通过，可进入人工确认节点。
---

## 三、人工决策审计记录（2026-12-30）

### 决策记录 #1：候选阈值调整（P99 → P97）
- 用户选择方案 B：P97 = 0.5879999005794525 作为 capsule 候选阈值（来源 manual_calibration_selection），P99 原值保留于 `calibration/thresholds.json`；
- 变更审计：见 `threshold_change_log.md`（变更记录 #1）；
- 冻结阈值最终独立评估：见 `final_evaluation/final_evaluation_report.md`（Accuracy 0.8030 / Precision 1.0 / Recall 0.7615 / F1 0.8646 / 混淆矩阵 [[23,0],[26,83]] / Image AUROC 0.9912，误报 0、漏检 26，判定翻转 0）。

### 决策记录 #2：暂不批准注册（2026-12-30，最终决策）
- **决定**：capsule 暂不批准注册为 AVAILABLE，注册状态保持 **PENDING_CONFIRM**；
- **阈值冻结**：P97 = 0.5879999005794525 冻结不再修改；
- **保留产物**：最终评估报告及全部逐图结果保留；
- **红线确认**：不再使用 132 张测试集进行阈值选择或多阈值比较；不重训 capsule、不修改 checkpoint；
- **原因（用户审阅后作出）**：结合冻结 P97 阈值最终独立评估结果（零误报、漏检 26/109 集中于 scratch 类细小缺陷）与业务审慎考虑，暂缓将该类别纳入平台可用模型，等待进一步观察与决策；
- **后续约束**：capsule 在未获用户再次明确确认前，不得由任何自动化流程转为 AVAILABLE。