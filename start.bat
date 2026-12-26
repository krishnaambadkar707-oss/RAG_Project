@echo off
cd /d "%~dp0"
title Atlas Knowledge - Enterprise RAG Knowledge Assistant
echo ========================================================
echo       Starting Atlas Knowledge Enterprise RAG
echo ========================================================
echo.

set PYTHON_EXEC=python
if exist "backend\.venv\Scripts\python.exe" (
    set PYTHON_EXEC=backend\.venv\Scripts\python.exe
    echo Detected backend virtual environment: backend\.venv
) else (
    echo Using system Python: %PYTHON_EXEC%
    echo 1. Checking Python dependencies...
    %PYTHON_EXEC% -m pip install -r backend\requirements.txt
)

echo.
echo 2. Starting FastAPI backend on http://127.0.0.1:8000 ...
start "Atlas Backend" cmd /k "%PYTHON_EXEC% run_backend.py"

echo.
echo 3. Checking frontend dependencies...
cd frontend
if not exist "node_modules" (
    echo Installing npm dependencies...
    call npm install
)

echo Starting Vite frontend on http://localhost:5173 ...
start "Atlas Frontend" cmd /k "npm run dev"
cd ..

echo.
echo ========================================================
echo Atlas Knowledge is now running!
echo Frontend: http://localhost:5173
echo Backend API Docs: http://127.0.0.1:8000/docs
echo ========================================================
pause
