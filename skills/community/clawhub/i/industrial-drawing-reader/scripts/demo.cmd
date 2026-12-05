@echo off
chcp 65001 >nul 2>nul
rem industrial-drawing-reader / Windows launcher (demo)
rem same as scripts/demo.sh: make sample if missing -> run pipeline -> validate
setlocal
set "SCRIPT_DIR=%~dp0"
set "SKILL_DIR=%SCRIPT_DIR%.."
if "%~1"=="" (set "OUT=%SKILL_DIR%\examples\demo_output") else (set "OUT=%~1")
set "SAMPLE=%SKILL_DIR%\examples\sample_pid.dxf"

if exist "%SAMPLE%" goto run

if not exist "%SKILL_DIR%\examples" mkdir "%SKILL_DIR%\examples"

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
  exit /b 3
)

if defined PYTHONPATH (set "PYTHONPATH=%SCRIPT_DIR%;%PYTHONPATH%") else (set "PYTHONPATH=%SCRIPT_DIR%")
%PYEXE% "%SCRIPT_DIR%make_sample_pid.py" "%SAMPLE%"
if errorlevel 1 exit /b 1

:run
call "%SCRIPT_DIR%run_pid.cmd" "%SAMPLE%" -o "%OUT%"
if errorlevel 1 exit /b %ERRORLEVEL%
call "%SCRIPT_DIR%pid_validate.cmd" "%SKILL_DIR%\schemas\pid-v0.schema.json" "%OUT%\industrial-drawing-reader-v0.json"
exit /b %ERRORLEVEL%
