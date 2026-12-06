@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0.."

echo ============================================
echo   Starting DocuEval
echo ============================================

if not exist "backend\.venv\Scripts\python.exe" (
    echo [INFO] Virtual environment missing. Running setup...
    call scripts\setup.bat
    if errorlevel 1 exit /b 1
)

if not exist ".pids" mkdir ".pids"

REM Check if backend is already running
if exist ".pids\backend.pid" (
    set /p OLD_BPID=<.pids\backend.pid
    tasklist /FI "PID eq !OLD_BPID!" 2>nul | find "!OLD_BPID!" >nul
    if not errorlevel 1 (
        echo [INFO] Backend is already running ^(PID !OLD_BPID!^).
        goto :check_frontend
    )
)

echo [1/3] Starting FastAPI Backend on http://localhost:8000 ...
powershell -Command "$p = Start-Process -FilePath 'backend\.venv\Scripts\python.exe' -ArgumentList '-m','uvicorn','app.main:app','--host','0.0.0.0','--port','8000' -WorkingDirectory 'backend' -PassThru -WindowStyle Minimized; Set-Content -Path '.pids\backend.pid' -Value $p.Id"

echo [2/3] Waiting for backend health check...
powershell -Command "$ok = $false; for ($i=0; $i -lt 30; $i++) { try { $r = Invoke-RestMethod -Uri 'http://localhost:8000/api/v1/health' -TimeoutSec 2; if ($r.status -eq 'healthy') { $ok = $true; break } } catch {}; Start-Sleep -Seconds 1 }; if ($ok) { Write-Host '[OK] Backend is healthy' } else { Write-Host '[WARN] Backend health check timed out' }"

:check_frontend
if exist ".pids\frontend.pid" (
    set /p OLD_FPID=<.pids\frontend.pid
    tasklist /FI "PID eq !OLD_FPID!" 2>nul | find "!OLD_FPID!" >nul
    if not errorlevel 1 (
        echo [INFO] Frontend is already running ^(PID !OLD_FPID!^).
        goto :done
    )
)

echo [3/3] Starting React Frontend on http://localhost:5173 ...
powershell -Command "$p = Start-Process -FilePath 'cmd.exe' -ArgumentList '/c','npm run dev' -WorkingDirectory 'frontend' -PassThru -WindowStyle Minimized; Set-Content -Path '.pids\frontend.pid' -Value $p.Id"

:done
echo.
echo ============================================
echo   DocuEval is running!
echo   Frontend : http://localhost:5173
echo   Backend  : http://localhost:8000
echo   API Docs : http://localhost:8000/docs
echo   Run scripts\stop.bat to stop services.
echo ============================================
endlocal
