@echo off
setlocal
cd /d "%~dp0"
echo ============================================================
echo   VietTrust - Web Presentation (Final Defense Edition)
echo ============================================================
if exist "dist\index.html" (
  where node >nul 2>nul
  if %ERRORLEVEL% EQU 0 (
    echo Starting local HTTP server for full 2-window Presenter Console sync...
    start "" "http://127.0.0.1:4173/"
    node "tools\serve-offline.mjs"
    goto :eof
  )
)
if exist "deliverables\VietTrust-Presentation-Offline.html" (
  echo Opening standalone offline HTML package...
  start "" "deliverables\VietTrust-Presentation-Offline.html"
) else (
  echo Build files not found. Run "npm run build" inside presentation\ first.
  pause
)
