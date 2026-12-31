# capsule 最终评估报告（冻结 P97 阈值 · 独立测试评估）

> **评估时间**：2026-12-30 00:52
> **评估性质**：**阈值冻结后的独立测试评估，不参与阈值选择**。本次结果不得用于重新调整阈值，不得用于多阈值比较挑选。
> **冻结阈值**：0.5879999005794525（P97，来源 manual_calibration_selection，评估前后注册表值一致，未修改）
> **注册状态**：PENDING_CONFIRM（未执行注册）
> **checkpoint**：`training_output/capsule/checkpoints/Patchcore/MVTecAD/capsule/v0/weights/lightning/model.ckpt`（未修改）

---

## 一、图片级指标（132 张测试集，逐图真实推理）

| 指标 | 数值 |
| --- | --- |
| **Accuracy** | 0.8030（106/132） |
| **Precision** | 1.0000 |
| **Recall** | 0.7615（83/109） |
| **F1** | 0.8646 |
| **Image AUROC** | 0.9912245712006382 |

**混淆矩阵**（行=真实，列=预测，labels=[0,1]）：

| | 预测正常 | 预测异常 |
| --- | --- | --- |
| **实际正常**（23） | TN = 23 | FP = 0 |
| **实际异常**（109） | FN = 26 | TP = 83 |

- **正常样本误报数量：0**（23 张 good 全部判对，零误杀）
- **异常样本漏检数量：26**（109 张异常图中 26 张分数低于冻结阈值）

## 二、各异常子类别漏检情况（补充）

| 子类别 | 异常图数 | 漏检数 | 漏检率 |
| --- | --- | --- | --- |
| crack（裂纹） | 23 | 3 | 13.0% |
| faulty_imprint（瑕疵印痕） | 22 | 6 | 27.3% |
| poke（刺孔） | 21 | 6 | 28.6% |
| scratch（划痕） | 23 | 11 | 47.8% |
| squeeze（挤压） | 20 | 0 | 0.0% |

漏检集中在 **scratch（划痕）** 类细小缺陷——与 pixel_metrics 中 scratch 子类 IoU 最低（0.172）相互印证，属细小缺陷特征响应弱的固有问题。漏检明细图片清单见 `final_evaluation_report.json` 的 `missedDetectionImages`。

## 三、评估一致性与可复现性核查

- 本次为**独立重新推理**（132 张逐图），并与原评估落盘分数逐图比对：最大分数漂移 **1.311e-06**（原始分数域归一化域，CPU 推理底层库非确定性所致，处于 design R1 判定标准 1e-6 上限的边界略超处，如实记录）。
- **判定翻转验证：0**——以原评估分数按同一冻结阈值重判，与本次判定完全一致（含阈值附近 ±0.01 的 7 张图逐张核对），漂移不影响任何判定结果。
- Image AUROC 与原评估完全一致（0.9912245712006382，仅依赖分数排序）。

## 四、约束遵守声明

- 阈值评估期间冻结（0.5879999005794525），评估前后注册表值一致；
- 本次结果**不参与阈值选择**：不得据此调整阈值，不得进行多阈值比较；
- 未重新训练、未修改 checkpoint、未触碰 bottle 任何资产；
- 未执行注册（状态保持 PENDING_CONFIRM）。

## 五、产物路径（独立归档，未覆盖任何原始产物）

| 产物 | 路径 |
| --- | --- |
| 本报告（人类可读） | `training_output/capsule/final_evaluation/final_evaluation_report.md` |
| 机器可读指标报告 | `training_output/capsule/final_evaluation/final_evaluation_report.json` |
| 逐图分数与判定 | `training_output/capsule/final_evaluation/final_image_level_results.csv` |
| 评估脚本 | `platform_data/final_eval_capsule.py` |
| 原评估报告（P99 域产物，未覆盖） | `training_output/capsule/evaluation/`（image_metrics.json 等） |
| 阈值变更审计记录 | `training_output/capsule/threshold_change_log.md` |

---

**等待人工确认后续决策（如确认注册 / 其他指示）。**