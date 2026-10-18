@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv311\Scripts\python.exe" (
  echo Python 3.11 environment is missing. See README.md.
  pause
  exit /b 1
)
echo Downloading and checking the pinned public models. Completed ranges are resumable.
".venv311\Scripts\python.exe" -u scripts\model_download.py
if errorlevel 1 goto failed
".venv311\Scripts\python.exe" -u -m src.index
if errorlevel 1 goto failed
echo Models and semantic index are ready. Refresh the app and choose Semantic search + explanations.
pause
exit /b 0
:failed
echo Preparation did not finish. Check the error above; completed downloads are preserved.
pause
exit /b 1
