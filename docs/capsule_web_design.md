# Capsule Web 接入开发方案（阶段二）

> 依据：《Capsule Web 接入现状审查报告》（docs/capsule_web_review.md）
> 已确认决策：① 实验阈值取注册表候选值 **0.5879999（P97, manual_calibration_selection）**；② 实验检测模式**仅允许 capsule**，bottle/metal_nut 在实验模式下拒绝。

## 1. 核心设计

### 检测模式（detection_mode）
- `official`（默认）：仅 AVAILABLE 类别（bottle、metal_nut）。不传该字段 = official，**完全向后兼容**。
- `experimental`：仅 capsule（EXPERIMENTAL_CATEGORIES）。要求注册表状态 = PENDING_CONFIRM。

### 校验矩阵（后端强制）
| 组合 | 结果 |
|---|---|
| official + bottle/metal_nut | 正常（现状不变） |
| official + capsule | 40008「该类别为实验模型，请切换到实验检测模式」 |
| experimental + capsule | 正常（受控实验检测） |
| experimental + bottle/metal_nut | 40009「实验检测模式当前仅支持 capsule」 |
| 非法 mode 值 | 40010 |

### 阈值与模型解析（后端权威，前端不可传）
- official：`category_thresholds` 表（现状不变）
- experimental：注册表 capsule 条目 `threshold`（0.5879999）+ `checkpointPath`（256 基线 v0）
- capsule 不写入 `category_thresholds`，不开放 `PUT /api/settings/threshold`（ensure_available 已拦截）

### 数据链路
- `detection_records` 新增列 `detectionMode TEXT NOT NULL DEFAULT 'official'`（存量 11 条自动归 official）
- 响应体新增字段：`detectionMode`、`modelVersion`（capsule → "v0-256"，bottle/metal_nut → 现有名称）、`experimental`
- 历史列表/详情透传 detectionMode；前端以「实验」标签区分

## 2. 后端修改清单

| 文件 | 修改 |
|---|---|
| `backend/core/config.py` | EXPERIMENTAL_CATEGORIES、DETECTION_MODES、EXPERIMENTAL_MODEL_META（capsule v0 元数据） |
| `backend/core/errors.py` | 40008 / 40009 / 40010 错误码 |
| `backend/services/registry_service.py` | `get_experimental_entry()`（要求 PENDING_CONFIRM）、`is_experimental_ready()` |
| `backend/services/inference_service.py` | `_load_category`/`predict` 增加 experimental 分支（复用 LRU、cpu_lock、states） |
| `backend/services/settings_service.py` | `get_threshold_for_mode()`；`get_settings()` 增加 capsule 实验信息 |
| `backend/api/detection.py` | `detect()` 增加 detection_mode Form 参数与校验矩阵；记录与响应增加新字段 |
| `backend/core/database.py` | 建表语句含 detectionMode；_RECORD_COLUMNS 同步 |
| `backend/core/migration.py` | ALTER TABLE 增量迁移（备份→加列→断言） |
| `backend/services/record_service.py` | insert 语句含 detectionMode |
| `backend/schemas/detection.py`/`records.py`/`models.py`/`metrics.py` | 响应字段扩展 |
| `backend/api/models.py` | capsule 条目填充实验模型信息（阈值、版本、分辨率、checkpoint） |
| `backend/services/metrics_service.py` | 返回 experimental 标识 |

## 3. 前端修改清单

| 文件 | 修改 |
|---|---|
| `types/api.d.ts` | 类型扩展（detectionMode/modelVersion/experimental 等） |
| `api/detection.ts` | detect(file, category, detectionMode) |
| `views/DetectView.vue` | 检测模式单选（正式/实验）；模式切换重置类别与结果；实验提示条；类别选项按模式过滤 |
| `components/CategorySelector.vue` | 显示实验标签 |
| `components/ModelScopeNotice.vue` | 实验模式专用提示文案 |
| `components/DetectResultPanel.vue` | 展示检测模式与模型版本 |
| `components/ModelManageCard.vue` | capsule 实验模型信息卡（状态/版本/分辨率/阈值/checkpoint/指标入口，无阈值编辑器） |
| `components/RecordTable.vue` | 类别列增加「实验」标签 |
| `views/PerformanceView.vue` | capsule 指标页实验标识与说明 |

## 4. 数据库迁移方案

复用 `migration.py` 既有框架：
1. 检测 `detectionMode` 列不存在 → 备份 app.db 到 `platform_data/db/backups/`
2. `ALTER TABLE detection_records ADD COLUMN detectionMode TEXT NOT NULL DEFAULT 'official'`
3. 断言：列存在、存量记录数不变、存量 detectionMode 全为 official

## 5. 保护措施

- 代码备份（非 Git 仓库）：修改前 `backend/`、`frontend/src/` 复制到 `platform_data/backups/web_integration_20261231/`
- `platform_data/model_registry.json` **只读不写**
- 不改 bottle/metal_nut 任何代码路径与阈值；不改训练脚本与模型文件
- 不修改 capsule 注册表状态（保持 PENDING_CONFIRM）

## 6. 测试计划（阶段五执行）

1. Capsule 真实图片：正常图（test/good/000.png）+ 异常图（test/scratch/001.png 等），校验分数、阈值 0.5880、热力图、掩码、记录保存
2. 安全隔离矩阵：上表 5 种组合 + 阈值篡改尝试（PUT threshold capsule → 拒绝）
3. Bottle/Metal_nut 回归：各测 1 正常 + 1 异常，比对分数与历史
4. 前端六页面走查（dev server + 浏览器）
