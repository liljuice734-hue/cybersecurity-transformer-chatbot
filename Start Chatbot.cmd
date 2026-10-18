@echo off
setlocal
cd /d "%~dp0"
set "PYTHON="
if exist "%USERPROFILE%\Documents\Codex\runtimes\cybersecurity-chatbot-py311\Scripts\python.exe" set "PYTHON=%USERPROFILE%\Documents\Codex\runtimes\cybersecurity-chatbot-py311\Scripts\python.exe"
if not defined PYTHON if exist ".venv311\Scripts\python.exe" set "PYTHON=.venv311\Scripts\python.exe"
if not defined PYTHON if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
if not defined PYTHON (
  echo Python environment is missing. See README.md for Python 3.11 setup.
  pause
  exit /b 1
)
"%PYTHON%" -u -m src.launch
if errorlevel 1 (
  echo.
  echo Startup failed. The error above explains what needs attention.
  pause
)
