@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0.."

echo ============================================
echo   Stopping DocuEval Services
echo ============================================

if exist ".pids\backend.pid" (
    set /p BPID=<.pids\backend.pid
    echo Stopping Backend ^(PID !BPID!^)...
    taskkill /PID !BPID! /T /F >nul 2>nul
    del ".pids\backend.pid" >nul 2>nul
) else (
    echo [INFO] No backend PID file found.
)

if exist ".pids\frontend.pid" (
    set /p FPID=<.pids\frontend.pid
    echo Stopping Frontend ^(PID !FPID!^)...
    taskkill /PID !FPID! /T /F >nul 2>nul
    del ".pids\frontend.pid" >nul 2>nul
) else (
    echo [INFO] No frontend PID file found.
)

echo [OK] DocuEval services stopped. Application data preserved.
endlocal
