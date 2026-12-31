# 智检 Vision 启动说明

## 环境前提

- Windows
- 项目根目录下已有 `.venv` Python 虚拟环境（含 Anomalib 2.9.1、PyTorch 2.16.0+cpu、FastAPI 等依赖）
- Node.js 24+ / npm 11+
- 模型检查点位于 `result/bottle/Patchcore_adaptive/Patchcore/MVTecAD/bottle/v1/weights/lightning/model.ckpt`（只读，请勿移动）

## 一、启动后端（端口 8000）

在项目根目录执行：

```bash
.venv\Scripts\python -m uvicorn backend.main:app --port 8000
```

或双击 `start_backend.bat`。

后端启动时会自动：
- 创建 `platform_data/`（db / uploads / artifacts / logs）目录
- 初始化 SQLite 数据库（首次启动写入默认阈值 P99 ≈ 0.3783）
- 预加载 PatchCore 模型（CPU 推理，加载需数秒到数十秒）

健康检查：浏览器访问 `http://localhost:8000/api/health`，`modelState` 为 `READY` 表示模型就绪。

## 二、启动前端（端口 5173）

首次使用需先安装依赖（在 `frontend/` 目录）：

```bash
npm install
```

启动开发服务器：

```bash
npm run dev
```

或双击 `start_frontend.bat`（首次会自动安装依赖）。

## 三、访问平台

浏览器打开 `http://localhost:5173`，即可使用智检 Vision 平台。

## 注意事项

1. 检测使用 CPU 推理，单张图片检测耗时可能为数十秒，请在检测中耐心等待。
2. 平台所有运行数据（数据库、上传图片、检测结果产物、日志）均写入 `platform_data/` 目录，与现有实验目录完全隔离。
3. 请勿删除或移动 `src/`、`result/`、`datasets/`、`adaptive_experiment/` 目录及 `model.ckpt` 检查点。