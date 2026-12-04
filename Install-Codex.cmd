@echo off
setlocal
if not defined UNITYTOOLS_PYTHON goto bundled
set "udt_python=%UNITYTOOLS_PYTHON%"
goto run

:bundled
set "udt_python=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
if exist "%udt_python%" goto run
where py.exe >nul 2>&1
if not errorlevel 1 goto launcher
set "udt_python=python.exe"

:run
"%udt_python%" -X utf8 -B "%~dp0Install-Codex.py" %*
exit /b %errorlevel%

:launcher
py -3 -X utf8 -B "%~dp0Install-Codex.py" %*
exit /b %errorlevel%
