# EXP-2-512 阶段一项目审查报告

审查时间：2026-12-30 17:00 前后
审查人：自动化管线审查（EXP-2-512 实验前置检查）

## 1. 项目结构与训练入口

- 统一训练管线：`training/run_pipeline.py`，核心逻辑位于 `training/pipeline_core/`（splitter / trainer / calibrator / evaluator / registrar / state_store / validator / run_logger）。
- 管线已原生支持 `--experiment` 实验隔离模式：产物写入 `training_output/experiments/<category>__<experiment>/`，注册表操作仅写入实验副本 `registry_candidate.json`，不影响正式注册表 `platform_data/model_registry.json`。**无需改造训练入口**（不传 `--experiment` 时行为与原有流程完全一致）。

## 2. 现有模型核验

| 项目 | 256 基线（正式） | 384 实验（exp1_384） |
|---|---|---|
| 训练时间 | 2026-12-29 23:46 → 12-30 00:05（train 987.7s） | 2026-12-30 14:59 → 16:28（train 5332.1s） |
| 配置 | wide_resnet50_2, layer2+layer3, coreset 0.1, K=9, seed 42, batch 16 | 同左 + image_size=384 |
| 划分 | 175/44（共219） | 175/44（共219，与正式清单 md5 一致） |
| memory bank 实测 | 17,920 = 175×1024×0.1 | 40,320 = 175×2304×0.1 |
| P99 阈值 | 0.634518 | 0.848139 |

## 3. 数据划分完整性核验（以真实文件清单为依据）

- 原始 capsule 训练集：`datasets/MVTecAD/capsule/train/good/` 共 **219** 张（与 EXPECTED_COUNTS 一致）。
- 训练清单 175 张 + 校准清单 44 张 = 219 张；正式 / exp1_384 / exp1_512 三处清单 **md5 完全一致**。
- 清单内每个文件均在磁盘上存在（Python 逐一核验，0 缺失）。
- 训练集 ∩ 校准集 = **0**（无交集）。
- 测试集：`test/` 目录共 **132** 张（good 23 + crack 23 + faulty_imprint 22 + poke 21 + scratch 23 + squeeze 20），ground_truth 掩码 109 张与缺陷图一一对应。
- 训练/校准全部来自 `train/good/`（219 张），测试集来自 `test/` 目录，**完全隔离**；清单中无任何 test 路径引用。

## 4. 175/44 与 176/44 历史矛盾：定论

- 真实数据划分（正式与全部实验）均为 **175/44**：219 × 0.8 = 175.2 → `int()` = 175，代码逻辑上不可能产生 176。
- `training_output/capsule/final_evaluation/capsule_optimization_plan.md` 中"176/44 张"与"实测 18021 coreset 向量（176 图×1024×10%）"的说法为**文档错误**：176/44 是 metal_nut（220 张总量）的划分；capsule 256 基线 checkpoint 实测 memory_bank = **17,920**（= 175×1024×0.1），256 基线训练日志亦明确记录"训练 175 张 / 校准 44 张（共 219 张）"。
- 结论：**数据清单本身自洽、无交集、无缺失，无需也不允许重新划分**；矛盾仅存在于文档表述层面。

## 5. 隔离性保证（EXP-2-512）

- 新实验目录：`training_output/experiments/capsule__EXP-2-512/`（沿用项目既有实验目录命名约定，与 exp1_384 / exp1_512 并列）。
- 不覆盖 256 基线（`training_output/capsule/`）、不覆盖 384 实验（`capsule__exp1_384/`）、不覆盖历史失败尝试（`capsule__exp1_512/`）。
- 注册表操作仅写入实验副本 `registry_candidate.json`；正式注册表、正式数据库、category_thresholds、capsule PENDING_CONFIRM 状态、bottle / metal_nut 均不受影响。

## 6. 风险提示（已知历史失败）

- 今日 12:34 曾有一次 512 尝试（exp1_512），训练阶段开始 3.5 分钟后 OOM：
  `RuntimeError: DefaultCPUAllocator: not enough memory: you tried to allocate 4404019200 bytes`
- 失败点定位：训练循环结束后的 `torch.vstack(embedding_store)`。512 分辨率下 175 图 × 4096 patch × 1536 维 × 4 字节 ≈ 4.4GB 特征存储 + vstack 再分配 4.4GB，瞬时峰值约 8.8GB（已核对：4,404,019,200 = 175×4096×1536×4，精确吻合）。
- 机器总内存 23.2GB；审查时物理空闲约 10.7GB，commit 上限 24.7GB（页面文件自动管理，C 盘余 45GB 可扩展）。384 实验首次运行亦曾失败，干净重跑成功，故 EXP-2-512 按相同参数重试具备可行性。
- 若再次 OOM：按约定停止、保留日志、不修改任何实验参数。

## 7. 审查结论

**全部检查项通过，允许开始 EXP-2-512 训练。**
