# 智检 Vision —— 基于 PatchCore 的工业产品表面缺陷检测系统

利用无监督异常检测算法 PatchCore，对工业产品表面图像进行缺陷检测：仅使用正常样本训练，即可判断产品是否异常，并给出异常区域的热力图与掩码。项目包含完整的训练管线、离线评估、阈值校准，以及一个可交互的 Web 检测平台。

> 本项目在纯 CPU 环境下完成训练与推理，不依赖 GPU。

## 功能

- **训练管线**：数据划分 → 模型训练 → 阈值校准 → 离线评估 → 模型注册，五个阶段按顺序自动执行，固定随机种子保证可复现。
- **阈值校准**：从训练集中划分出独立的校准集，按分数的 P95～P99 分位数确定判定阈值，冻结后才在测试集上评估。
- **Web 平台**（FastAPI + Vue 3）：智能检测、缺陷可视化、检测历史、模型性能分析、模型管理。
- **模型注册表与人工审核**：新类别的模型需经人工确认后，才会用于正式检测。

## 实验结果

在 MVTec AD 数据集三个类别上的测试集结果（输入分辨率 256×256）：

| 类别 | 判定阈值 | 图像准确率 | 图像精确率 | 图像召回率 | 图像 AUROC | 像素 IoU |
| --- | --- | --- | --- | --- | --- | --- |
| bottle | 0.3783 (P99) | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.5710 |
| metal_nut | 0.5728 (P99) | 0.9652 | 1.0000 | 0.9570 | 0.9966 | 0.7254 |
| capsule | 0.5880 (P97) | 0.8030 | 1.0000 | 0.7615 | 0.9912 | 0.3467 |

此外针对 capsule 的细划痕缺陷，做了 256 / 384 / 512 三档输入分辨率的对比实验，详见 `training_output/experiments/capsule__EXP-2-512/final_report.md`。

## 目录结构

```
backend/            FastAPI 后端（路由 / 服务 / 核心层）
frontend/           Vue 3 + Element Plus + ECharts 前端
training/           训练管线（划分、训练、校准、评估、注册、人工确认）
src/                早期独立的训练与推理脚本
tests/              回归测试
docs/               设计、审查、验收文档，课程报告及配图
diagnostics/        问题排查脚本与报告
training_output/    各类别的评估指标、阈值、运行配置与日志（仅文本报告）
adaptive_experiment bottle 类别的校准与评估结果
pixel_results/      bottle 类别的像素级指标
```

## 环境准备

- Python 3.13
- Node.js 24+ / npm 11+

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 数据集

下载 [MVTec AD](https://www.mvtec.com/company/research/datasets/mvtec-ad) 数据集，将 `bottle`、`capsule`、`metal_nut` 三个类别放到项目根目录的 `datasets/MVTecAD/` 下，目录形如 `datasets/MVTecAD/bottle/train/good/`。

### 模型权重

出于体积原因，模型权重文件（`*.ckpt`）和数据集**不在本仓库中**。可通过下面的训练命令重新生成，权重会写入 `training_output/<类别>/checkpoints/`。

## 训练与评估

```bash
# 训练 capsule 类别（自动完成 划分 → 训练 → 校准 → 评估 → 注册）
python training/run_pipeline.py --category capsule

# 只运行某个阶段
python training/run_pipeline.py --category capsule --stage calibrate

# 指定输入分辨率的对比实验（产物写入 training_output/experiments/，不影响正式模型）
python training/run_pipeline.py --category capsule --experiment EXP-2-512 --image-size 512

# 查看状态 / 人工确认后转为正式模型
python training/query_status.py --category capsule
python training/confirm_registration.py --category capsule --yes
```

模型注册表位于 `platform_data/model_registry.json`，其中的路径为绝对路径，在其他机器上运行前需要按实际位置修改。

## 启动平台

```bash
# 后端（端口 8000）
.venv\Scripts\python -m uvicorn backend.main:app --port 8000

# 前端（端口 5173）
cd frontend
npm install
npm run dev
```

浏览器打开 `http://localhost:5173`。后端首次启动时会自动创建 `platform_data/` 下的数据库、上传与结果目录。在 Windows 上也可以直接双击 `start_backend.bat` 和 `start_frontend.bat`。

## 文档

- `docs/capsule_web_review.md`、`docs/capsule_web_design.md`、`docs/capsule_web_acceptance.md`：capsule 类别接入平台的设计与验收记录
- `docs/智检Vision_人工智能课程报告.docx`：课程实验报告
- 各类别的评估结果：`training_output/<类别>/final_evaluation/`、`training_output/<类别>/evaluation/`
