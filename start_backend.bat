@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在启动智检 Vision 后端服务（端口 8000）...
.venv\Scripts\python -m uvicorn backend.main:app --port 8000
pause