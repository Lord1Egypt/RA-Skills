@echo off
rem 虚拟酵母细胞 Web 版 · 一键启动（Windows）
cd /d %~dp0

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] 未找到 python，请先安装 Python 3.9+
    pause
    exit /b 1
)

set PORT=7860
start "virtual-yeast-server" /min python server.py

timeout /t 3 /nobreak >nul
echo [OK] 服务启动中: http://localhost:%PORT%/
start "" http://localhost:%PORT%/
