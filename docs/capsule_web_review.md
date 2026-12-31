# Capsule Web 接入现状审查报告

> 审查时间：2026-12-31
> 审查范围：`backend/`、`frontend/src/`、`platform_data/`、`training_output/`、`tests/regression/`
> 审查方式：只读代码与数据，未修改任何文件

---

## 一、系统架构概览

```
前端 frontend/ (Vue3 + Vite + Element Plus + ECharts + Axios, 端口 5173)
  └─ 6 页面：Dashboard / Detect / Visualization / History / Performance / Settings
后端 backend/ (FastAPI + SQLite + PyTorch + Anomalib 2.9.1, 端口 8000)
  ├─ api/        detection, records, stats, metrics, models, settings, health
  ├─ services/   inference(模型管理), registry(注册表), settings(阈值), record,
  │              artifact(热力图/掩码), storage, metrics, stats
  └─ core/       config, database, migration, errors, logging
数据 platform_data/
  ├─ model_registry.json   模型注册表（正式资产）
  ├─ db/app.db             SQLite（detection_records / category_thresholds / system_settings）
  ├─ uploads/  artifacts/  检测图片与产物
```

## 二、重点问题逐项确认

### 1. Capsule 三组模型分别在哪里？

| 模型 | checkpoint 路径 | 大小 | 状态 |
|---|---|---|---|
| **256 基线（v0）** | `training_output/capsule/checkpoints/Patchcore/MVTecAD/capsule/v0/weights/lightning/model.ckpt` | 200.1 MB | 完整、可加载（此前已验证 memory bank 17,920×1536） |
| 384 实验 | `training_output/experiments/capsule__exp1_384/checkpoints/.../v1/.../model.ckpt` | 331.4 MB | 完整，但分辨率 384 与平台默认预处理不匹配 |
| 512 实验 | `training_output/experiments/capsule__EXP-2-512/checkpoints/.../v1/.../model.ckpt` | 515.1 MB | 完整，分辨率 512、推理 9.7s/图，按任务要求不作为默认版本 |

**正式注册表 `platform_data/model_registry.json` 中 capsule 条目已存在**（2026-12-30 00:33 更新）：
- status = `PENDING_CONFIRM`，checkpointPath = **256 基线 v0**
- threshold = **0.5879999**，thresholdSource = `manual_calibration_selection`
- metricsReportPath / pixelMetricsPath / pixelAurocCsvPath → `training_output/capsule/evaluation/*`（文件均存在）

### 2. 哪个 checkpoint 完整且能正常加载？

**256 基线 v0**。且其训练配置（wide_resnet50_2 / layer2+layer3 / coreset 0.1 / K=9 / batch 16 / **image 256**）与后端 `_build_model_and_engine()` 使用的 `anomalib.models.Patchcore()` 默认值**完全一致**（已实测默认 pre_processor 为 Resize(256,256) + ImageNet 归一化）。bottle、metal_nut 也按同一默认配置推理——即**平台现有推理代码无需任何修改即可正确推理 capsule 256 模型**。

384/512 需要显式传入 image_size 的 pre_processor，当前平台代码不支持按类别定制，本次不接入（符合"256 作为基础实验版本"的要求）。

### 3. 对应的训练配置、预处理参数和阈值？

- 256 模型配置：见 `training_output/capsule/reproducibility/run_config.json`（与平台默认一致，见上）
- 预处理：Resize 256×256 + Normalize(ImageNet mean/std)，与训练管线一致
- **阈值存在两个记录值（需决策）**：
  - 校准文件 `training_output/capsule/calibration/thresholds.json`：P95=0.5616 / P97=0.5880 / P98=0.6065 / **P99=0.6345（selected_threshold）**
  - 注册表候选值：**0.5880（= P97，manual_calibration_selection）**，由 `platform_data/update_capsule_candidate.py` 于 12-30 写入（该脚本带断言验证，未破坏校准原文件）
  - 两值均可追溯到同一份 44 张校准图的分位数，非测试集反推。**建议采用注册表候选值 0.5880**（平台自身机制以注册表为准），待用户确认。

### 4. 模型管理机制是否支持不同类别不同配置？

支持。注册表按类别独立记录 checkpointPath/threshold/metrics 路径；ModelManager 按 category 独立加载与缓存。**不支持多版本**（一个类别只有一个 checkpointPath），本次 capsule 仅接入 v0(256) 单版本，无需版本切换 UI。

### 5. 检测 API 是否已支持 category 参数？

支持。`POST /api/detection/detect`（Form: file + category），category ∈ SUPPORTED_CATEGORIES（含 capsule）。但 `registry_service.ensure_available(category)` 会拒绝非 AVAILABLE 类别 → **capsule 当前被拦截在 40007**。需要新增 `detection_mode=experimental` 参数放行 capsule。

### 6. Capsule 能否复用现有推理、热力图、保存逻辑？

可以，且应当复用：
- `inference_service.predict(category, image_path)`：LRU 缓存（上限 2）+ `_cpu_lock` 串行保护，按类别缓存 —— 直接可用
- `artifact_service.generate_images()`：热力图/掩码/叠加图生成 —— 与类别无关，直接可用
- `record_service.insert_record()`：记录含 category 字段 —— 直接可用
- `storage_service`：上传与产物目录按 recordId 隔离 —— 直接可用

## 三、现有机制关键细节（与接入相关）

1. **阈值读取链**：`settings_service.get_current_threshold(category)` 读 `category_thresholds` 表；表由启动时 `sync_category_thresholds()` 从注册表同步，但**仅同步 AVAILABLE 类别** → capsule 无行，直接查会报 40007。实验检测需从注册表 capsule 条目读取阈值（不写入 category_thresholds，避免污染正式阈值表；也不开放手动改阈值——`update_threshold` 已有 ensure_available 保护）。
2. **模型加载**：`_load_category` → `registry_service.get_checkpoint_path(category)`（内部 ensure_available）→ 同样拦截 capsule。需为实验模式提供"要求状态为 PENDING_CONFIRM"的受控放行。
3. **缓存键**：inference_service._cache 以 category 为键。bottle/metal_nut/capsule 三个模型互不干扰；LRU 上限 2，capsule 加载会淘汰最久未用模型（预期行为，无风险）。
4. **错误码**：已有 40006（类别非法）/ 40007（类别不可用）/ 50001（模型加载失败）等，均复用。
5. **前端 DETECT_TIMEOUT = 60s**：capsule 256 推理约 1s/图 + 首次加载约 1-2s，余量充足。
6. **检测记录表**：`detection_records` 无 detection_mode / model_version 列。历史记录需区分实验检测 → **需增量加列**（兼容迁移框架已存在：`migration.py` 有备份+ALTER TABLE 先例）。
7. **前端现状**：
   - DetectView：CategorySelector 只显示 `available=true` 的类别 → capsule 不可选；需增加检测模式切换
   - HistoryView/FilterBar：类别筛选已含 capsule
   - PerformanceView：已有 capsule 指标页签（读注册表 metricsReportPath，文件存在，应能显示）；需加"实验模型"标识
   - SettingsView(模型管理)：ModelManageCard 对非 AVAILABLE 类别只显示"该类别需先完成训练与校准，暂无可用模型"→ 需为 capsule 增加实验模型信息展示
   - Dashboard/Visualization：按 category 通用，无需改动（Visualization 需确认，见风险 6）

## 四、需要修改的文件清单

### 后端（均为增量修改）
| 文件 | 修改内容 |
|---|---|
| `backend/core/config.py` | 新增实验类别常量（EXPERIMENTAL_CATEGORIES = ("capsule",)）与实验提示文案 |
| `backend/core/errors.py` | 新增 40008 实验模式相关错误码（如"该类别仅支持实验检测模式"） |
| `backend/services/inference_service.py` | `_load_category` 支持实验类别受控加载（要求状态 PENDING_CONFIRM） |
| `backend/services/settings_service.py` | 新增实验类别阈值读取（从注册表条目，不经 category_thresholds） |
| `backend/api/detection.py` | `detect()` 增加 `detection_mode` Form 参数（默认 official）；实验模式校验；记录 detection_mode |
| `backend/core/database.py` + `migration.py` | `detection_records` 增加 `detectionMode` 列（兼容迁移+备份） |
| `backend/services/record_service.py` | insert/get 支持 detectionMode 字段 |
| `backend/schemas/detection.py` / `records.py` / `models.py` | 响应结构增加 detectionMode / experimental 标识 / 版本信息 |
| `backend/api/models.py` / `settings_service.get_settings` | 模型列表为 capsule 补充实验模型信息（分辨率、版本、阈值来源、实验指标可用性） |
| `backend/services/metrics_service.py` | （可能）为实验指标加 scope 标识，避免与正式统计混淆 |

### 前端（均为增量修改）
| 文件 | 修改内容 |
|---|---|
| `frontend/src/types/api.d.ts` | 类型增加 detectionMode、experimental 字段 |
| `frontend/src/api/detection.ts` | detect() 增加 detectionMode 参数 |
| `frontend/src/views/DetectView.vue` | 检测模式切换（正式/实验）、模式切换重置类别、实验提示条 |
| `frontend/src/components/CategorySelector.vue` | 支持实验模式下显示 capsule（带"实验"标签） |
| `frontend/src/components/ModelScopeNotice.vue` | 实验模式提示文案（或新增组件） |
| `frontend/src/components/DetectResultPanel.vue` | 展示检测模式/模型版本标识 |
| `frontend/src/components/ModelManageCard.vue` | capsule 实验模型信息卡（状态、版本、分辨率、阈值、checkpoint、指标链接） |
| `frontend/src/views/HistoryView.vue` / `RecordTable.vue` | 历史记录区分实验检测（标签列或筛选） |
| `frontend/src/views/PerformanceView.vue` | capsule 指标页加"实验模型指标"标识 |

### 不修改的文件
`src/`（训练脚本）、`training/`、`platform_data/model_registry.json`（**只读引用，不写入**）、bottle/metal_nut 相关一切代码路径。

## 五、数据库变化

1. `detection_records` 新增列 `detectionMode TEXT NOT NULL DEFAULT 'official'`（存量 11 条记录自动归为 official，不破坏）
2. 迁移走既有 `migration.py` 框架：迁移前自动备份到 `platform_data/db/backups/`，带断言验证
3. `category_thresholds` **不加 capsule 行**（该表语义 = 正式生效阈值；capsule 阈值从注册表候选条目直读）——保证"不把实验阈值写入正式配置"

## 六、接口变化

| 接口 | 变化 | 兼容性 |
|---|---|---|
| `POST /api/detection/detect` | 新增可选 Form 字段 `detection_mode`（official/experimental，默认 official）；响应增加 `detectionMode`、`modelVersion`、`experimental` | 旧调用（不传该字段）行为完全不变 |
| `GET /api/records`、`GET /api/records/{id}` | 响应增加 `detectionMode` | 纯增量字段，前端旧逻辑不受影响 |
| `GET /api/models`、`GET /api/settings` | capsule 条目增加实验模型信息字段 | 纯增量 |
| `GET /api/metrics/model?category=capsule` | 无需改结构（数据源已存在），仅前端加实验标识 | 不变 |

安全校验（后端强制）：
- official 模式 + capsule → 40007（维持现状）
- experimental 模式 → 仅允许 capsule；bottle/metal_nut 在实验模式下同样拒绝（防止语义混乱）或按现有 official 逻辑处理（设计中决定，倾向拒绝并提示）
- 前端不传 checkpoint 路径、不传阈值——两者均由后端从注册表解析
- 阈值不可通过 `PUT /api/settings/threshold` 修改 capsule（ensure_available 已拦截，无需改动）

## 七、风险与注意事项

1. **阈值双记录**（P99 0.6345 vs 注册表候选 P97 0.5880）——需用户决策，倾向注册表值（平台机制一致性）。
2. **非 Git 仓库**：项目未纳入版本控制，无法用 git 保护回滚。缓解：修改前对 `backend/`、`frontend/src/` 做文件级备份到 `platform_data/backups/web_integration_<日期>/`；数据库迁移自带备份。
3. **LRU 缓存上限 2**：capsule 加入后三类别竞争 2 个缓存位，会发生加载/淘汰交替（首次约 +30s 加载延迟已有 UI 提示机制）。属可接受行为，不在本次调整。
4. **PerformanceView 的 capsule 指标**数据源是 256 基线在 132 张测试集上的离线评估——页面需明确标注"实验模型离线评估指标"，且 Dashboard 总体统计基于 detection_records（capsule 实验记录会进入统计），需在页面上区分而不是剔除（保持记录真实性）。
5. **inference_service 全局 `_states`** 以 category 为键，实验/正式共用（capsule 只有一个入口，无冲突）。
6. **VisualizationView** 按 recordId 通用读取 artifacts，capsule 记录的 artifacts 结构与 bottle 相同 → 无需改动（实现后实测确认）。
7. 检测记录的 predLabel 判定逻辑 `predict_by_threshold`（score > threshold → 异常）与训练管线一致，无需改动。

## 八、审查结论

现有架构对 capsule 接入友好度高：注册表、模型管理、检测流程、产物生成、历史记录均按 category 参数化，且 capsule 256 模型配置与平台推理默认配置完全一致。**无需改动任何模型/推理核心代码**，主要工作是：
1. 实验检测模式的受控放行（后端校验）
2. detection_mode 的数据链路（DB 列 + API + 前端展示）
3. 前端实验模式 UI 与实验标识

唯一待决策项：capsule 实验阈值取注册表候选值 0.5880（P97）还是校准文件 selected P99 0.6345。
