@echo off
chcp 65001 >nul 2>nul
rem industrial-drawing-reader / Windows launcher (run_pid)
rem macOS/Linux: scripts/run_pid.sh ; both end at scripts/pid_pipeline.py
setlocal
set "SCRIPT_DIR=%~dp0"

set "PYEXE="
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 set "PYEXE=py -3"
if not defined PYEXE (
  python -c "import sys" >nul 2>nul
  if not errorlevel 1 set "PYEXE=python"
)
if not defined PYEXE (
  python3 -c "import sys" >nul 2>nul
  if not errorlevel 1 set "PYEXE=python3"
)
if not defined PYEXE (
  echo [industrial-drawing-reader] Python 3 not found in PATH. 1^>^&2
  echo [industrial-drawing-reader] Install Python 3.9+ from https://www.python.org/downloads/windows/ 1^>^&2
  echo [industrial-drawing-reader] and tick "Add python.exe to PATH", then re-run this .cmd. 1^>^&2
  exit /b 3
)

rem skill root = scripts\.. ; override with CAD_SKILLS_DIR / CAD_SKILL_DIR
if not defined PYTHONPYCACHEPREFIX set "PYTHONPYCACHEPREFIX=%TEMP%\cad-pycache"
if defined PYTHONPATH (set "PYTHONPATH=%SCRIPT_DIR%;%PYTHONPATH%") else (set "PYTHONPATH=%SCRIPT_DIR%")

%PYEXE% "%SCRIPT_DIR%pid_pipeline.py" %*
exit /b %ERRORLEVEL%
