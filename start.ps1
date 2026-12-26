# Atlas Knowledge - Enterprise RAG Start Script (PowerShell)
$ProjectRoot = $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "========================================================" -ForegroundColor Cyan
Write-Host "      Starting Atlas Knowledge Enterprise RAG" -ForegroundColor Cyan
Write-Host "========================================================" -ForegroundColor Cyan

$PythonExec = "python"
if (Test-Path "$ProjectRoot\backend\.venv\Scripts\python.exe") {
    $PythonExec = "$ProjectRoot\backend\.venv\Scripts\python.exe"
    Write-Host "Detected backend virtual environment: backend\.venv" -ForegroundColor Green
} else {
    Write-Host "Using system Python. Checking dependencies..." -ForegroundColor Yellow
    & $PythonExec -m pip install -r "$ProjectRoot\backend\requirements.txt"
}

Write-Host "`n1. Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Yellow
Start-Process -FilePath "cmd.exe" -ArgumentList "/k", "`"$PythonExec`" run_backend.py" -WorkingDirectory $ProjectRoot

Write-Host "`n2. Checking and starting Vite frontend on http://localhost:5173 ..." -ForegroundColor Yellow
if (-not (Test-Path "$ProjectRoot\frontend\node_modules")) {
    Write-Host "Installing npm dependencies in frontend..." -ForegroundColor Yellow
    Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "npm install" -WorkingDirectory "$ProjectRoot\frontend" -Wait
}

Start-Process -FilePath "cmd.exe" -ArgumentList "/k", "npm run dev" -WorkingDirectory "$ProjectRoot\frontend"

Write-Host "`n========================================================" -ForegroundColor Green
Write-Host "Atlas Knowledge is now running!" -ForegroundColor Green
Write-Host "Frontend UI:      http://localhost:5173" -ForegroundColor Cyan
Write-Host "Backend API Docs: http://127.0.0.1:8000/docs" -ForegroundColor Cyan
Write-Host "Default Login:    admin / AdminPass123!" -ForegroundColor White
Write-Host "========================================================" -ForegroundColor Green
