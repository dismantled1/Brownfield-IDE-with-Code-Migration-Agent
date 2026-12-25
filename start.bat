@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=.venv-ui\Scripts\python.exe"
if not exist "%PYTHON%" (
  where py >nul 2>&1
  if errorlevel 1 (
    python -m venv .venv-ui
  ) else (
    py -3 -m venv .venv-ui
  )
  if errorlevel 1 goto :failed
)
"%PYTHON%" --version >nul 2>&1
if errorlevel 1 (
  echo Existing .venv-ui is invalid. Rename it and run this script again.
  exit /b 1
)
"%PYTHON%" -c "import fastapi, uvicorn, dotenv, winpty, pytest" >nul 2>&1
if errorlevel 1 (
  echo Installing Python dependencies...
  "%PYTHON%" -m pip install -r requirements.txt
  if errorlevel 1 goto :failed
)
echo Starting Brownfield IDE at http://127.0.0.1:8766
"%PYTHON%" -m uvicorn backend.main:app --host 127.0.0.1 --port 8766
exit /b %errorlevel%
:failed
echo Failed to prepare Python dependencies. Check your Python installation and network connection.
exit /b 1
