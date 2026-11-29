#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 WorkBuddy 缓存迁移批处理脚本（GBK 编码，双击即可运行）。

生成的 .bat 会在运行时询问目标盘符，把 C 盘上的大体积缓存/组件复制到
<盘符>:\\WorkBuddyCache，并在原位置建立目录联接(Junction)。
备份统一放在 %USERPROFILE%\\.workbuddy_old。
"""

import argparse
from pathlib import Path

BAT_TEMPLATE = r'''@echo off
setlocal EnableExtensions EnableDelayedExpansion
title WorkBuddy 缓存迁移工具 (C盘 -^> 目标盘)
color 0B

REM ============================================================
REM 目标盘符在运行时询问，数据根目录为 <盘符>:\WorkBuddyCache
REM 备份根目录: %USERPROFILE%\.workbuddy_old
REM 备份路径清单（源目录 -> 备份目录）：
REM   %USERPROFILE%\.workbuddy\binaries                       -> %USERPROFILE%\.workbuddy_old\binaries
REM   %USERPROFILE%\.workbuddy\plugins                        -> %USERPROFILE%\.workbuddy_old\plugins
REM   %USERPROFILE%\.workbuddy\connectors-marketplace-sources  -> %USERPROFILE%\.workbuddy_old\connectors-marketplace-sources
REM   %USERPROFILE%\.workbuddy\app                            -> %USERPROFILE%\.workbuddy_old\app
REM   %USERPROFILE%\.workbuddy\external-packages              -> %USERPROFILE%\.workbuddy_old\external-packages
REM   %USERPROFILE%\.workbuddy\cache                          -> %USERPROFILE%\.workbuddy_old\cache
REM   %USERPROFILE%\.workbuddy\logs                           -> %USERPROFILE%\.workbuddy_old\logs
REM   %USERPROFILE%\.workbuddy\traces                         -> %USERPROFILE%\.workbuddy_old\traces
REM   %USERPROFILE%\.cache\babeldoc                           -> %USERPROFILE%\.workbuddy_old\cache_babeldoc
REM   旧版 *_wb_bak_* 备份                                    -> %USERPROFILE%\.workbuddy_old\legacy
REM ============================================================

echo.
echo  ============================================================
echo   WorkBuddy 缓存迁移工具
echo.
echo   原理：把 C 盘上的大体积缓存/组件复制到你选择的磁盘，
echo         然后在原位置建立目录联接(Junction)。
echo         WorkBuddy 仍按原路径访问，功能与设置均不受影响。
echo.
echo   备份统一存放: %USERPROFILE%\.workbuddy_old
echo   普通权限即可运行，无需管理员。
echo  ============================================================
echo.

set "WB_ROOT=%USERPROFILE%\.workbuddy"
set "CA_ROOT=%USERPROFILE%\.cache"
set "BAK_ROOT=%USERPROFILE%\.workbuddy_old"

set "INPUT_DRIVE="
set "DRIVE="
set /p "INPUT_DRIVE=请输入要迁移到的盘符（例如 D）: "
for /f "tokens=1 delims=:\ " %%D in ("!INPUT_DRIVE!") do set "DRIVE=%%D"
if not defined DRIVE (
  echo  [错误] 未输入盘符，操作已取消。
  goto :END
)
if /I "!DRIVE!"=="C" (
  echo  [错误] 目标盘不能是 C 盘，操作已取消。
  goto :END
)
if not exist "!DRIVE!:\" (
  echo  [错误] 盘符 !DRIVE!: 不存在，操作已取消。
  goto :END
)
set "DST_ROOT=!DRIVE!:\WorkBuddyCache"

for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"`) do set "STAMP=%%T"

echo.
echo  [信息] 开始时间: !STAMP!
echo  [信息] 目标根目录: !DST_ROOT!
echo  [信息] 备份根目录: !BAK_ROOT!

tasklist /FI "IMAGENAME eq WorkBuddy.exe" /NH 2>nul | findstr /I /C:"WorkBuddy.exe" >nul
if errorlevel 1 goto :NOT_RUNNING

echo.
echo  [注意] 检测到 WorkBuddy 正在运行。
echo         迁移时若文件被占用会失败，建议先完全退出 WorkBuddy。
echo.
choice /C 123 /N /M "  请选择: 1=我已退出,继续   2=自动关闭 WorkBuddy 后继续   3=取消  "
if errorlevel 3 goto :USER_CANCEL
if errorlevel 2 goto :AUTO_CLOSE
goto :NOT_RUNNING

:AUTO_CLOSE
echo.
echo  [操作] 正在关闭 WorkBuddy ...
taskkill /IM WorkBuddy.exe >nul 2>&1
timeout /t 4 /nobreak >nul
tasklist /FI "IMAGENAME eq WorkBuddy.exe" /NH 2>nul | findstr /I /C:"WorkBuddy.exe" >nul
if errorlevel 1 goto :NOT_RUNNING
echo  [操作] 仍在运行，执行强制结束 ...
taskkill /F /IM WorkBuddy.exe >nul 2>&1
timeout /t 2 /nobreak >nul

:NOT_RUNNING
echo.
echo  [信息] 准备就绪，开始处理。
echo.

if not exist "!DST_ROOT!" (
  mkdir "!DST_ROOT!" 2>nul
  if errorlevel 1 (
    echo  [错误] 无法创建 !DST_ROOT!，请检查目标盘权限。
    goto :END
  )
)
if not exist "!BAK_ROOT!" (
  mkdir "!BAK_ROOT!" 2>nul
  if errorlevel 1 (
    echo  [错误] 无法创建备份目录 !BAK_ROOT!，请检查 C 盘权限。
    goto :END
  )
)

call :CollectLegacy

set /a OKCOUNT=0
set /a SKIPCOUNT=0
set /a FAILCOUNT=0

call :MoveOne "!WB_ROOT!\binaries"                       "!DST_ROOT!\wb\binaries"                       "运行时组件 binaries"        "binaries"
call :MoveOne "!WB_ROOT!\plugins"                        "!DST_ROOT!\wb\plugins"                        "已安装插件 plugins"         "plugins"
call :MoveOne "!WB_ROOT!\connectors-marketplace-sources"  "!DST_ROOT!\wb\connectors-marketplace-sources"  "连接器市场缓存"             "connectors-marketplace-sources"
call :MoveOne "!WB_ROOT!\app"                            "!DST_ROOT!\wb\app"                            "应用资源 app"               "app"
call :MoveOne "!WB_ROOT!\external-packages"              "!DST_ROOT!\wb\external-packages"              "外部依赖包"                 "external-packages"
call :MoveOne "!WB_ROOT!\cache"                          "!DST_ROOT!\wb\cache"                          "缓存 cache"                 "cache"
call :MoveOne "!WB_ROOT!\logs"                           "!DST_ROOT!\wb\logs"                           "日志 logs"                  "logs"
call :MoveOne "!WB_ROOT!\traces"                         "!DST_ROOT!\wb\traces"                         "追踪 traces"                "traces"
call :MoveOne "!CA_ROOT!\babeldoc"                       "!DST_ROOT!\cache\babeldoc"                    "PDF 翻译缓存 babeldoc"      "cache_babeldoc"

echo.
echo  ============================================================
echo   处理汇总
echo  ============================================================
echo   目标根目录: !DST_ROOT!
echo   成功迁移: !OKCOUNT! 项
echo   跳过     : !SKIPCOUNT! 项
echo   失败     : !FAILCOUNT! 项
echo.
echo   统一备份目录: !BAK_ROOT!
if exist "!BAK_ROOT!" (
  for /d %%B in ("!BAK_ROOT!\*") do echo     %%B
)
echo.
echo   提示：备份仍占用 C 盘空间。建议先启动 WorkBuddy 确认一切正常，
echo         再删除备份。删除操作不可撤销。
choice /C YN /N /M "  是否现在删除整个备份目录以释放 C 盘空间？[Y=删除 / N=保留] "
if errorlevel 2 goto :KEEP_BAK
if errorlevel 1 goto :DEL_BAK
goto :KEEP_BAK

:DEL_BAK
echo.
echo  [操作] 正在删除备份目录 !BAK_ROOT! ...
if exist "!BAK_ROOT!" (
  rd /s /q "!BAK_ROOT!" 2>nul
  if exist "!BAK_ROOT!" (
    echo  [警告] 未能全部删除，请手动删除: !BAK_ROOT!
  ) else (
    echo  [操作] 备份目录已删除，C 盘空间已释放。
  )
) else (
  echo  [信息] 备份目录不存在，无需删除。
)
goto :END

:KEEP_BAK
echo.
echo  [信息] 已保留备份: !BAK_ROOT!
goto :END

:USER_CANCEL
echo.
echo  [取消] 用户取消操作，未做任何更改。

:END
echo.
echo  ============================================================
echo   全部操作已结束，可以关闭此窗口。
echo  ============================================================
echo.
pause
endlocal
exit /b 0


:CollectLegacy
echo  [信息] 整理旧版备份 ...
set /a LEGACY_COUNT=0
if exist "!WB_ROOT!" (
  for /d %%D in ("!WB_ROOT!\*_wb_bak_*") do call :MoveLegacy "%%D"
)
if exist "!CA_ROOT!" (
  for /d %%D in ("!CA_ROOT!\*_wb_bak_*") do call :MoveLegacy "%%D"
)
echo  [信息] 旧版备份整理完成，共 !LEGACY_COUNT! 个。
exit /b 0


:MoveLegacy
set "OLD=%~1"
if not exist "!OLD!" exit /b 0
if not exist "!BAK_ROOT!\legacy" mkdir "!BAK_ROOT!\legacy" 2>nul
echo    移动: !OLD!
echo      到: !BAK_ROOT!\legacy
move "!OLD!" "!BAK_ROOT!\legacy" >nul
if errorlevel 1 (
  echo    [警告] 移动失败: !OLD!
) else (
  set /a LEGACY_COUNT+=1
)
exit /b 0


:MoveOne
set "SRC=%~1"
set "DST=%~2"
set "LABEL=%~3"
set "BAKNAME=%~4"
echo.
echo  ------------------------------------------------------------
echo  [处理] !LABEL!
echo    源目录: !SRC!
echo    目标目录: !DST!
echo    备份目录: !BAK_ROOT!\!BAKNAME!
echo  ------------------------------------------------------------

if not exist "!SRC!" (
  echo  [跳过] 源目录不存在。
  set /a SKIPCOUNT+=1
  exit /b 0
)

fsutil reparsepoint query "!SRC!" >nul 2>&1
if not errorlevel 1 (
  echo  [跳过] 源位置已是目录联接，此前已迁移过。
  set /a SKIPCOUNT+=1
  exit /b 0
)

echo  步骤 1/3 : 复制文件到目标盘 ...
robocopy "!SRC!" "!DST!" /E /COPY:DAT /DCOPY:DAT /R:1 /W:1 /MT:16 /NFL /NDL /NP
set "RC=!ERRORLEVEL!"
if !RC! GEQ 8 (
  echo  [失败] 复制出错，robocopy=!RC!，本次跳过，C 盘原目录保持不变。
  set /a FAILCOUNT+=1
  exit /b 0
)
echo  步骤 1/3 : 完成。

set "BAK=!BAK_ROOT!\!BAKNAME!"
if exist "!BAK!" set "BAK=!BAK_ROOT!\!BAKNAME!_!STAMP!"
echo  步骤 2/3 : 移动原目录到统一备份目录 ...
move "!SRC!" "!BAK!" >nul
if errorlevel 1 (
  echo  [失败] 无法移动原目录（可能被程序占用），本次跳过。
  set /a FAILCOUNT+=1
  exit /b 0
)
echo  备份位置: !BAK!

echo  步骤 3/3 : 在原位置创建目录联接 ...
mklink /J "!SRC!" "!DST!" >nul
if errorlevel 1 (
  echo  [严重] 创建目录联接失败，正在回滚 ...
  move "!BAK!" "!SRC!" >nul
  echo  [回滚] 原目录已恢复，目标盘副本保留在: !DST!
  set /a FAILCOUNT+=1
  exit /b 0
)

fsutil reparsepoint query "!SRC!" >nul 2>&1
if errorlevel 1 (
  echo  [严重] 联接验证失败，正在回滚 ...
  rmdir "!SRC!" 2>nul
  move "!BAK!" "!SRC!" >nul
  echo  [回滚] 原目录已恢复。
  set /a FAILCOUNT+=1
  exit /b 0
)

echo  [完成] !LABEL! 已迁移，原路径自动指向目标盘新位置。
set /a OKCOUNT+=1
exit /b 0
'''


def main() -> None:
    parser = argparse.ArgumentParser(
        description="生成 WorkBuddy 缓存迁移 .bat（GBK 编码，运行时询问目标盘符）"
    )
    parser.add_argument(
        "-o", "--output",
        default="WorkBuddy缓存迁移.bat",
        help="输出 .bat 路径，默认：当前目录下的 WorkBuddy缓存迁移.bat",
    )
    args = parser.parse_args()
    out = Path(args.output).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(BAT_TEMPLATE, encoding="gbk")
    print(f"已生成: {out.resolve()}")
    print("编码: GBK（中文 Windows 可直接双击运行，请勿另存为 UTF-8）")


if __name__ == "__main__":
    main()
