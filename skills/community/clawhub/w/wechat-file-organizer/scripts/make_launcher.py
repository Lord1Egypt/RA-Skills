# -*- coding: utf-8 -*-
"""生成 Windows 双击启动脚本（GBK + CRLF，符合项目 bat 规范）。

技能市场不接受 .bat 扩展名随包分发，所以启动脚本改为本地生成：

    py -3 scripts/make_launcher.py     # 技能包内（wechat_manager.py 在 scripts/）
    py -3 make_launcher.py             # 仓库/桌面（wechat_manager.py 在同级）

脚本会自动找到 `wechat_manager.py` 所在目录并生成 `启动微信文档管理器.bat`。
生成物可随时重新生成，请勿手工编辑。
"""
import os
import sys

BAT = """@echo off
rem 由 make_launcher.py 生成，可随时重新生成；请勿手工编辑
chcp 936 >nul 2>nul
title 微信文档管理器
color 0A
echo ====================================
echo    微信文档管理器
echo ====================================
echo.

netstat -ano | findstr ":8765" | findstr "LISTENING" >nul 2>nul
if not errorlevel 1 (
    echo 服务已在运行，正在打开浏览器...
    start "" "http://127.0.0.1:8765/"
    exit /b 0
)

echo 正在启动本地服务，浏览器会自动打开...
echo 若未自动打开，请访问 http://127.0.0.1:8765/
echo 关闭此窗口即停止服务
echo.

rem 优先用 py 启动器，绕过 Microsoft Store 的 python 别名占位符
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 goto :run_py

python -c "import sys" >nul 2>nul
if not errorlevel 1 goto :run_python

echo.
echo 启动失败：未找到可用的 Python 3.x
echo 请安装 Python 3 并勾选 Add Python to PATH，或修复 py 启动器
pause
exit /b 1

:run_py
py -3 "%~dp0wechat_manager.py"
goto :check

:run_python
python "%~dp0wechat_manager.py"
goto :check

:check
if errorlevel 1 (
    echo.
    echo 服务启动失败，请查看上方错误信息
    pause
)
"""

NAME = "启动微信文档管理器.bat"


def target_dir():
    """定位 wechat_manager.py 所在目录：脚本同级优先，其次上一级。"""
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.isfile(os.path.join(here, "wechat_manager.py")):
        return here
    parent = os.path.dirname(here)
    if os.path.isfile(os.path.join(parent, "wechat_manager.py")):
        return parent
    return here


def main():
    out_dir = target_dir()
    out = os.path.join(out_dir, NAME)
    data = BAT.replace("\r\n", "\n").replace("\n", "\r\n").encode("gbk")
    with open(out, "wb") as f:
        f.write(data)
    print("已生成：%s（%d 字节，GBK/CRLF）" % (out, len(data)))
    print("双击该文件即可启动；同目录下需有 wechat_manager.py。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
