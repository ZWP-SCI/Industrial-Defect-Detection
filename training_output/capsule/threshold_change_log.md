# capsule 阈值变更审计记录

## 变更记录 #1：候选阈值由 P99 调整为 P97（人工业务选择）

| 项目 | 内容 |
| --- | --- |
| 变更时间 | 2026-12-30T00:33:38 |
| 决策人 | 用户（人工确认节点，方案 B） |
| 变更类别 | 候选阈值调整（未执行注册，状态保持 PENDING_CONFIRM） |

### 变更前后

| 字段 | 变更前 | 变更后 |
| --- | --- | --- |
| threshold | 0.6345181262493134 | 0.5879999005794525 |
| thresholdSource | 自适应校准（P99） | manual_calibration_selection |
| updatedAt | 2026-12-30T00:05:44 | 2026-12-30T00:33:38 |
| status | PENDING_CONFIRM | PENDING_CONFIRM（不变） |

### 选择依据（合规声明）

1. **数据来源**：P97 = 0.5879999005794525 来自 capsule 独立校准集（44 张训练子集，seed 42 划分，与测试集零重叠）逐图分数分布的第 97 百分位，记录于 `training_output/capsule/calibration/thresholds.json`。
2. **业务依据**：工业缺陷检测场景对漏检（漏报）风险的容忍度低于误检（误报），因此在保留误报可控的前提下选择较 P99 更宽松的 P97 档位，属于预定义候选集中的一次性业务决策。
3. **合规红线确认**：
   - 本次选择**未参考测试集指标反向挑选阈值**；测试集数据仅用于此前如实呈报 P99 的保守性现象（漏报来源为分数分布重叠区），不构成选择依据；
   - 原生模型阈值（27.7546，测试集调参产物）已被排除，不作为候选；
   - **无独立验证数据说明**：capsule 仅存在 train（175 张已参与训练）与校准集（44 张）之外的测试集，无独立于两者的第三数据源，故本次**不提供基于测试集的补充验证**；P97 的实际泛化表现应在部署后通过生产环境观察评估，不得以测试集结果包装为阈值选择依据。

### 产物保留声明（无覆盖、无删除）

| 产物 | 状态 |
| --- | --- |
| `training_output/capsule/calibration/thresholds.json`（P95~P99 全部候选，selected_threshold=P99） | ✅ 原样保留（脚本校验通过） |
| `training_output/capsule/calibration/calibration_scores.csv`（44 张校准逐图分数） | ✅ 原样保留 |
| 全部训练、评估产物（checkpoint/划分清单/run_config/评估报告/日志/state.json） | ✅ 原样保留 |
| bottle 模型及阈值（0.3783） | ✅ 未触碰 |
| capsule checkpoint | ✅ 未修改 |

### 后续注册语义

- 若用户后续确认注册，`confirm_registration.py` 将以当前候选配置（P97 = 0.5879999005794525，thresholdSource = manual_calibration_selection）注册为 AVAILABLE；
- P99 原始校准结论永远可通过 `calibration/thresholds.json` 追溯。

---

## 当前候选注册配置快照（2026-12-30T00:33:38）

```json
{
  "status": "PENDING_CONFIRM",
  "checkpointPath": "D:\\Industrial-Defect-Detection\\training_output\\capsule\\checkpoints\\Patchcore\\MVTecAD\\capsule\\v0\\weights\\lightning\\model.ckpt",
  "threshold": 0.5879999005794525,
  "thresholdSource": "manual_calibration_selection",
  "metricsReportPath": "D:\\Industrial-Defect-Detection\\training_output\\capsule\\evaluation\\image_metrics.json",
  "pixelMetricsPath": "D:\\Industrial-Defect-Detection\\training_output\\capsule\\evaluation\\pixel_metrics.json",
  "pixelAurocCsvPath": "D:\\Industrial-Defect-Detection\\training_output\\capsule\\evaluation\\pixel_image_results.csv",
  "confirmedAt": null,
  "failureReason": null
}
```

**等待人工确认后方可注册为 AVAILABLE。**