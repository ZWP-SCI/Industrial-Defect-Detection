# Capsule Web 接入最终验收报告

> 日期：2026-12-31
> 任务：将 Capsule 实验模型接入智检 Vision Web 平台（受控实验性检测）
> 相关文档：《现状审查报告》（docs/capsule_web_review.md）、《开发方案》（docs/capsule_web_design.md）

---

## 1. 实际接入的 Capsule 模型版本

**v0-256（256×256 基线 PatchCore 模型）**，注册表状态 `PENDING_CONFIRM`。
未接入 384/512 实验模型（其预处理分辨率与平台默认 256 不匹配，且按任务要求不作为默认版本）。

## 2. Checkpoint 完整路径

```
D:\Industrial-Defect-Detection\training_output\capsule\checkpoints\Patchcore\MVTecAD\capsule\v0\weights\lightning\model.ckpt
```

200.1 MB，memory bank (17,920 × 1536) = 175 图 × 1024 patch × 10%，与训练配置完全一致。

## 3. 模型配置与图像预处理配置

| 项 | 值 | 与平台推理配置一致性 |
|---|---|---|
| 算法 | PatchCore（Anomalib 2.9.1） | 一致 |
| Backbone | wide_resnet50_2（ImageNet 预训练） | 一致（平台默认） |
| Layers | layer2, layer3 | 一致（平台默认） |
| coreset_sampling_ratio | 0.1 | 一致（平台默认） |
| num_neighbors | 9 | 一致（平台默认） |
| 输入分辨率 | 256×256 | 一致（平台 pre_processor 默认 Resize(256,256)） |
| 归一化 | ImageNet mean/std | 一致（平台默认） |

**结论：capsule 256 模型与平台现有推理代码（`Patchcore()` 默认构造）完全兼容，未修改任何推理核心代码。**

## 4. Capsule 实际使用的阈值及来源

- **阈值 = 0.5879999005794525**（经用户确认采用）
- 来源：平台注册表 capsule 候选条目（`manual_calibration_selection`），其值 = 该模型 44 张校准图的 **P97 分位数**（`training_output/capsule/calibration/thresholds.json` 中 P97 = 0.5879999005794525，完全一致）
- 阈值由后端从注册表解析，前端不可传入；`PUT /api/settings/threshold` 对 capsule 被拦截（返回 40007，实测验证）
- bottle（0.3783）/ metal_nut（0.5728）正式阈值零改动；`category_thresholds` 表未新增 capsule 行（实验阈值不写入正式阈值表）

## 5. 新增或修改的后端文件

| 文件 | 变更类型 | 内容 |
|---|---|---|
| `backend/core/config.py` | 修改 | EXPERIMENTAL_CATEGORIES / DETECTION_MODES / EXPERIMENTAL_MODEL_META |
| `backend/core/errors.py` | 修改 | 新增 40008 / 40009 / 40010 错误码 |
| `backend/services/registry_service.py` | 修改 | ensure_experimental_ready / get_experimental_checkpoint_path / get_experimental_threshold / is_experimental_category |
| `backend/services/inference_service.py` | 修改 | predict / _load_category 增加 experimental 分支（复用 LRU 缓存与 CPU 串行锁） |
| `backend/services/settings_service.py` | 修改 | get_threshold_for_mode；get_settings 增加 capsule 实验信息 |
| `backend/services/record_service.py` | 修改 | insert_record 写入 detectionMode |
| `backend/services/artifact_service.py` | 修改 | result.json 增加 detectionMode |
| `backend/services/metrics_service.py` | 修改 | 返回 experimental 标识与实验描述 |
| `backend/api/detection.py` | 修改 | detect() 增加 detection_mode 参数与模式-类别准入矩阵 |
| `backend/api/models.py` | 修改 | capsule 条目填充实验模型信息 |
| `backend/api/records.py` / `stats.py` | 修改 | 响应透传 detectionMode |
| `backend/core/database.py` | 修改 | 建表语句与列清单含 detectionMode |
| `backend/core/migration.py` | 修改 | detectionMode 列增量迁移（备份+断言） |
| `backend/schemas/detection.py` / `records.py` / `settings.py` / `models.py` / `metrics.py` | 修改 | 响应字段扩展 |

## 6. 新增或修改的前端文件

| 文件 | 内容 |
|---|---|
| `frontend/src/types/api.d.ts` | DetectionMode 类型；各响应接口扩展 detectionMode / modelVersion / experimental 等字段 |
| `frontend/src/api/detection.ts` | detect() 增加 detectionMode 参数（默认 official） |
| `frontend/src/views/DetectView.vue` | 检测模式单选（正式/实验）、模式切换重置、实验提示条、错误码 40008/40009 处理 |
| `frontend/src/components/CategorySelector.vue` | 按模式过滤类别；实验模型标签 |
| `frontend/src/components/DetectResultPanel.vue` | 显示检测模式 / 模型版本 / 实验标签 |
| `frontend/src/components/ModelManageCard.vue` | capsule 实验模型信息卡（算法/状态/版本/分辨率/阈值/checkpoint/说明，无阈值编辑器） |
| `frontend/src/components/RecordTable.vue` | 类别列「实验」标签区分实验检测记录 |
| `frontend/src/views/PerformanceView.vue` | capsule 页签实验标识 + 实验指标声明条 |

## 7. 数据库迁移情况

- `detection_records` 新增列 `detectionMode TEXT NOT NULL DEFAULT 'official'`
- 迁移前自动备份：`platform_data/db/backups/app_db_pre_migration_20261231_120232.db`
- 迁移后断言通过：存量 11 条记录完整、全部标注 official；`category_thresholds` 保持 2 行（bottle、metal_nut）
- 建表语句同步更新（新库直接含该列），向后兼容

## 8. 新增或修改的 API

| API | 变更 | 兼容性 |
|---|---|---|
| `POST /api/detection/detect` | 新增可选 Form 字段 `detection_mode`（official/experimental，默认 official）；响应新增 `detectionMode` / `modelVersion` / `experimental` | 旧调用完全兼容（实测不传字段 bottle 检测正常） |
| `GET /api/settings` | categories 新增 experimental / experimentalReady / modelVersion / imageSize；capsule 显示注册表候选阈值 | 纯增量 |
| `GET /api/models` | capsule 条目新增实验字段与 checkpoint/阈值 | 纯增量 |
| `GET /api/records`、`GET /api/records/{id}` | 响应新增 detectionMode | 纯增量 |
| `GET /api/metrics/model?category=capsule` | 新增 experimental / experimentalDescription；datasetScope 前缀「实验模型指标」 | 纯增量 |

## 9. 六大页面测试结果

自动化验证级别说明：前端通过 vue-tsc 严格类型检查与 vite 生产构建（均零错误）；页面依赖的全部 API 经真实数据实测（见第 10-13 节）；浏览器自动化插件本环境不可用，页面视觉走查请通过第 15 节方式启动后人工确认。

| 页面 | 验证方式 | 结果 |
|---|---|---|
| 系统首页 Dashboard | API（/api/stats/overview，capsule 过滤与全部） | ✅ 通过 |
| 智能检测 Detect | API 全流程 + 类型检查 + 构建 | ✅ 通过（模式切换逻辑经代码审查） |
| 缺陷可视化 Visualization | API（记录详情含 capsule 实验记录 + 产物图片 200） | ✅ 通过 |
| 检测历史 History | API（capsule 记录可查、detectionMode 区分） | ✅ 通过 |
| 模型性能分析 Performance | API（capsule 指标 + experimental 标识） | ✅ 通过 |
| 模型管理 Settings | API（capsule 实验模型信息卡数据源） | ✅ 通过 |

## 10. Capsule 真实图片检测结果（真实模型推理，非模拟）

| 测试 | 图片路径 | 阈值 | 分数 | 判定 | 耗时 | 记录 ID |
|---|---|---|---|---|---|---|
| 正常图 | `datasets/MVTecAD/capsule/test/good/000.png` | 0.5880 | 0.4313 | 正常 | 11719ms（含首次模型加载） | 20261231120412_fc0342 |
| 细划痕（256 模型已知漏检项） | `datasets/MVTecAD/capsule/test/scratch/001.png` | 0.5880 | 0.5386 | 正常（漏检，256 模型已知特性） | 558ms | 20261231120423_8a6807 |
| 裂纹异常图 | `datasets/MVTecAD/capsule/test/crack/001.png` | 0.5880 | 1.0000 | **异常** | 571ms | 20261231120435_589a4e |

分数与此前独立基准测试完全一致（good/000=0.4313、scratch/001=0.5386、crack/001=1.0），证明是同一 256 模型的真实推理输出。热力图、掩码、叠加图均实际生成（文件已核验，静态访问 200）。三条记录均以 `detectionMode=experimental` 入库。

## 11. Bottle 回归测试结果

| 测试 | 图片 | 阈值 | 分数 | 判定 | 结果 |
|---|---|---|---|---|---|
| 正常图 | `bottle/test/good/000.png`（不传 detection_mode） | 0.3783 | 0.2058 | 正常 | ✅ |
| 异常图 | `bottle/test/broken_large/000.png` | 0.3783 | 0.9261 | 异常（maskAreaRatio 0.169） | ✅ |

原有调用方式（不传 detection_mode）行为不变，正式阈值未变。

## 12. Metal Nut 回归测试结果

| 测试 | 图片 | 阈值 | 分数 | 判定 | 结果 |
|---|---|---|---|---|---|
| 正常图 | `metal_nut/test/good/000.png` | 0.5728 | 0.3801 | 正常 | ✅ |
| 异常图 | `metal_nut/test/bent/000.png` | 0.5728 | 0.9684 | 异常（maskAreaRatio 0.091） | ✅ |

## 13. 正式模型与实验模型隔离测试结果

| 用例 | 期望 | 实测 |
|---|---|---|
| official + capsule | 拒绝 | ✅ 40008「该类别为实验模型，请在实验检测模式下使用」 |
| experimental + bottle | 拒绝 | ✅ 40009「实验检测模式当前仅支持 capsule 类别」 |
| experimental + metal_nut | 拒绝 | ✅ 40009 |
| 非法 detection_mode | 拒绝 | ✅ 40010 |
| PUT threshold capsule（阈值篡改） | 拒绝 | ✅ 40007 |
| capsule 使用 bottle/metal_nut 阈值 | 禁止 | ✅ 实验阈值 0.5880 由注册表条目解析，与 0.3783/0.5728 无关（实测三条记录阈值均为 0.5880） |
| bottle/metal_nut 加载 capsule checkpoint | 不可能 | ✅ checkpoint 路径由后端按 category 从注册表解析，前端无路径参数 |
| capsule 被标记为 AVAILABLE | 禁止 | ✅ 注册表文件全程只读未写（md5 未变），状态保持 PENDING_CONFIRM |
| 实验指标污染正式统计 | 禁止 | ✅ /api/metrics 对 capsule 返回 experimental=true 且 scope 标注「实验模型指标」；正式模型指标无变化 |
| 检测历史混淆 | 禁止 | ✅ capsule 记录带 detectionMode=experimental，bottle/metal_nut 记录为 official |

## 14. 当前已知问题

1. **浏览器视觉走查待人工确认**：本环境无浏览器自动化插件，页面视觉与交互（模式切换动画、上传交互等）建议按下节方式启动后走查一遍。
2. **scratch 细划痕漏检**：capsule 256 模型在 P97=0.588 阈值下对细划痕类缺陷存在漏检（评估 Recall 0.6055），属模型本身能力限制，非本次接入引入。
3. **LRU 缓存竞争**：三个类别共享 2 个缓存位，多类别交替检测时会发生模型重载（首次约 +11s），为既有设计，未改动。
4. **首次实验检测耗时较长**：capsule 模型首次加载约 11.7s（含 HF 预训练权重检查），之后单图约 0.6s，前端已有「模型加载中」提示。
5. **非 Git 仓库**：修改前已做文件级备份（`platform_data/backups/web_integration_20261231/`，backend 34 个 py + frontend 49 个 vue/ts），建议后续将项目纳入版本控制。

## 15. 如何启动前端和后端

```
后端：双击 start_backend.bat（或 .venv\Scripts\python -m uvicorn backend.main:app --port 8000）
前端：双击 start_frontend.bat（或 cd frontend && npm run dev，端口 5173）
访问：http://localhost:5173
```

当前会话中两个服务已在运行（后端 8000 / 前端 5173），可直接访问。

## 16. 如何在 Web 页面中使用 Capsule 实验检测

1. 打开「智能检测」页面
2. 在「检测模式」中选择 **实验检测**（默认为正式检测，仅显示 bottle / metal_nut）
3. 页面显示橙色实验提示条：「当前使用 Capsule 实验模型，检测结果仅供实验研究和系统功能验证，不代表正式生产检测能力」
4. 产品类别选择 **capsule**（带「实验模型」标签）
5. 上传 capsule 图片（png/jpg/jpeg/bmp，≤20MB）→ 点击「开始检测」
6. 结果面板显示：判定结果、异常分数、阈值 0.5880、耗时、检测模式（实验检测）、模型版本（v0-256）、缺陷叠加图，可跳转可视化分析
7. 检测记录可在「检测历史」中按 capsule 筛选，记录带「实验」标签
8. 「模型管理」页查看 capsule 实验模型卡（状态/版本/分辨率/阈值/checkpoint/实验说明）
9. 「模型性能分析」页选择 capsule 查看实验指标（带实验标识与声明）

## 最终状态确认

| 类别 | 状态 | 说明 |
|---|---|---|
| bottle | **AVAILABLE** | 正式模型，回归测试通过，阈值/注册表/数据库零改动 |
| metal_nut | **AVAILABLE** | 正式模型，回归测试通过，阈值/注册表/数据库零改动 |
| capsule | **PENDING_CONFIRM** | 实验模型，仅可经实验检测模式调用，待人工验收确认 |

受保护资产核查：正式注册表 `platform_data/model_registry.json` 全程只读；bottle/metal_nut checkpoint、阈值、历史记录（11 条存量）完整无损；原始训练数据与训练代码零改动；未使用任何模拟数据。

---

# 附：Capsule 转正记录（2026-12-31 12:15）

人工审核决定将 capsule 转为正式模型，按项目既定审批流程执行。

## 执行方式

- 确认入口：`python training/confirm_registration.py --category capsule --yes`（脚本先校验评估报告与 checkpoint，再将状态由 PENDING_CONFIRM 改为 AVAILABLE）
- 转正对象：注册表候选条目指向的 **capsule 256 基线模型（v0-256）**，即此前接入实验检测的同一模型；384 / 512 实验模型未转正
- `confirmedAt`：2026-12-31T12:15:49
- 转正前备份：`platform_data/backups/capsule_promote_20261231/`（model_registry.json + app.db）

## 联动变更

| 项目 | 内容 |
|---|---|
| 注册表 | capsule 状态 → AVAILABLE；bottle / metal_nut 条目指纹转正前后一致 |
| 正式阈值表 | 后端启动时自动写入 capsule = 0.5880（来源 manual_calibration_selection，即 44 张校准图的 P97） |
| 后端 | `is_experimental_category` 改为同时依据注册表状态：类别一旦 AVAILABLE 即转入正式通道；实验通道访问已转正类别返回新错误码 40011；`/api/models` 增加 confirmedAt；正式检测结果带 modelVersion |
| 前端 | 正式检测模式类别列表与提示文案改为按接口状态动态生成；实验模式无待确认模型时给出提示；正式模型卡片展示版本 / 分辨率 / 确认时间 |

## 转正后验证（真实推理）

| 用例 | 结果 |
|---|---|
| 正式模式 capsule good/000 | 正常，score 0.4313，阈值 0.5880 |
| 正式模式 capsule crack/001 | 异常，score 1.0000 |
| 正式模式 capsule squeeze/000 | 异常，score 1.0000 |
| 正式模式 capsule poke/000 | 异常，score 1.0000 |
| 实验模式 + capsule | 拒绝，40011 |
| 实验模式 + bottle | 拒绝，40009（行为不变） |
| bottle 正常 / 异常 | 0.2058 正常 / 0.9261 异常，阈值 0.3783（行为不变） |
| metal_nut 正常 / 异常 | 0.3801 正常 / 0.9684 异常，阈值 0.5728（行为不变） |

历史记录：capsule 共 9 条，其中 4 条为此前的实验检测（保留「实验」标签），5 条为转正后的正式检测。

## 最终状态

| 类别 | 状态 |
|---|---|
| bottle | AVAILABLE |
| metal_nut | AVAILABLE |
| capsule | **AVAILABLE** |

## 说明

「模型性能分析」页展示的 capsule 指标（Accuracy 0.6742 / Recall 0.6055 / F1 0.7543）来自离线评估报告，其判定阈值为校准 P99（0.6345）；平台实际判定阈值为 P97（0.5880）。两者同源于 44 张校准图，但分位不同，页面指标与线上判定并非同一阈值下的结果。
