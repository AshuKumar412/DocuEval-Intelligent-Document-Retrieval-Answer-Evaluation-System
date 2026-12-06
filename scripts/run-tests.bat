@echo off
setlocal
cd /d "%~dp0.."

echo ============================================
echo   Running DocuEval Automated Tests
echo ============================================

echo [1/2] Backend Pytest Suite...
pushd backend
.venv\Scripts\pytest.exe -v
set BACKEND_ERR=%errorlevel%
popd

echo [2/2] Frontend Vitest Suite...
pushd frontend
call npm test
set FRONTEND_ERR=%errorlevel%
popd

if not "%BACKEND_ERR%"=="0" exit /b %BACKEND_ERR%
if not "%FRONTEND_ERR%"=="0" exit /b %FRONTEND_ERR%

echo ============================================
echo   All test suites passed!
echo ============================================
endlocal
