@echo off
rem Local launcher for the BTC Analyst dashboard.
rem Starts a local static server on 127.0.0.1:8137 (if not already running)
rem and opens the dashboard in the default browser.
cd /d "%~dp0"

set PORT=8137

curl -fsS "http://127.0.0.1:%PORT%/index.html" >nul 2>&1
if %ERRORLEVEL%==0 (
  echo Server already running on port %PORT%.
) else (
  python3 -m http.server %PORT% >nul 2>&1
  IF ERRORLEVEL 1 (
    python -m http.server %PORT% >nul 2>&1
  )
  IF ERRORLEVEL 1 (
    py -m http.server %PORT% >nul 2>&1
  )
  timeout /t 2 /nobreak >nul
)

start "" "http://127.0.0.1:%PORT%/index.html"
