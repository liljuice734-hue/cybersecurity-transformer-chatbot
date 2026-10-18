@echo off
setlocal
cd /d "%~dp0"
set "TASK_PYTHON=.venv311\Scripts\python.exe"
if exist "%USERPROFILE%\Documents\Codex\runtimes\cybersecurity-chatbot-py311\Scripts\python.exe" set "TASK_PYTHON=%USERPROFILE%\Documents\Codex\runtimes\cybersecurity-chatbot-py311\Scripts\python.exe"
if not exist "%TASK_PYTHON%" (
  echo Python 3.11 environment is missing. See README.md.
  pause
  exit /b 1
)
echo Preparing the local explanation model. Download is about 1 GB and resumes if interrupted.
"%TASK_PYTHON%" -u scripts\model_download.py --generation-only
if errorlevel 1 (
  echo Download did not finish. Run this file again to resume completed parts.
  pause
  exit /b 1
)
echo Explanation model is ready. Refresh the app and choose Explain ^& combine notes.
pause
