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
echo Downloading and checking the pinned public models. Completed ranges are resumable.
"%TASK_PYTHON%" -u scripts\model_download.py
if errorlevel 1 goto failed
"%TASK_PYTHON%" -u -m src.index
if errorlevel 1 goto failed
echo Models and semantic index are ready. Refresh the app and choose Semantic search + explanations.
pause
exit /b 0
:failed
echo Preparation did not finish. Check the error above; completed downloads are preserved.
pause
exit /b 1
