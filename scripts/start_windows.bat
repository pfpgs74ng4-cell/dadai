@echo off
setlocal

cd /d "%~dp0\.."

if not exist ".env" (
  copy ".env.example" ".env" >nul
  echo Created .env from .env.example
)

if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
)

".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\pip.exe" install -r requirements.txt

if "%DADAI_HOST%"=="" set DADAI_HOST=127.0.0.1
if "%DADAI_PORT%"=="" set DADAI_PORT=8787

findstr /C:"DADAI_API_KEY=your-api-key" ".env" >nul
if %errorlevel%==0 (
  echo.
  echo Warning: .env still contains DADAI_API_KEY=your-api-key
  echo Edit .env and set a real model API key before chatting.
  echo.
)

echo Starting Dadai at http://%DADAI_HOST%:%DADAI_PORT%
".venv\Scripts\uvicorn.exe" app.main:app --host %DADAI_HOST% --port %DADAI_PORT%

endlocal
