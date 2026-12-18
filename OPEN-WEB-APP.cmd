@echo off
setlocal
cd /d "%~dp0"
echo ============================================================
echo   VietTrust - Local Web Application (M4 + I2 Release Bundle)
echo ============================================================
if not exist ".venv\Scripts\python.exe" (
  echo [ERROR] Missing .venv\Scripts\python.exe. Create the Python 3.11 virtual environment first.
  pause
  exit /b 1
)
set "BUNDLE_DIR=%~dp0models\bundles\release-2-final-20261211"
if not exist "%BUNDLE_DIR%\manifest.json" (
  echo [ERROR] Missing local model bundle at: %BUNDLE_DIR%
  pause
  exit /b 1
)
set "PYTHONPATH=%~dp0src"
set "VIETTRUST_BUNDLE_MODE=release"
set "VIETTRUST_BUNDLE=%BUNDLE_DIR%"
set "HF_HUB_OFFLINE=1"
set "TRANSFORMERS_OFFLINE=1"
if "%PORT%"=="" set "PORT=8000"
echo Starting VietTrust FastAPI server on http://127.0.0.1:%PORT%/
echo Model bundle: release-2-final-20261211 (M4 + I2, CPU fp32)
echo Wait ~15-20s for /readyz warm-up, then open http://127.0.0.1:%PORT%/
echo Press Ctrl+C in this window to stop the server.
echo ============================================================
".venv\Scripts\python.exe" -X utf8 -m uvicorn reviewtrust.serving.app:create_app --factory --host 127.0.0.1 --port %PORT% --no-access-log --no-proxy-headers --log-config configs/serving/logging_v1.yaml
