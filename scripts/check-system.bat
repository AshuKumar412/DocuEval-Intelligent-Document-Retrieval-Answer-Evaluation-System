@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0.."

echo ============================================
echo   DocuEval - System Diagnostics Check
echo ============================================

echo [Python]
python --version 2>nul || echo [FAIL] Python not found

echo [Node.js]
node --version 2>nul || echo [FAIL] Node.js not found

echo [Virtual Environment]
if exist "backend\.venv\Scripts\python.exe" (
    echo [OK] backend\.venv exists
) else (
    echo [FAIL] backend\.venv missing. Run scripts\setup.bat
)

echo [Backend Packages]
if exist "backend\.venv\Scripts\python.exe" (
    backend\.venv\Scripts\python.exe -c "import fastapi, uvicorn, sqlalchemy, chromadb, sentence_transformers, fitz, docx, rank_bm25; print('[OK] Core backend packages importable')" 2>nul || echo [FAIL] Missing backend packages. Run scripts\setup.bat
)

echo [Frontend Packages]
if exist "frontend\node_modules" (
    echo [OK] frontend\node_modules exists
) else (
    echo [FAIL] frontend\node_modules missing. Run scripts\setup.bat
)

echo [Storage Directories]
for %%d in (data data\uploads data\processed data\chroma_db data\reports data\evaluation) do (
    if exist "%%d" (
        echo [OK] %%d
    ) else (
        echo [WARN] %%d missing ^(will be created on startup^)
    )
)

echo [Ollama Server]
powershell -Command "try { $r = Invoke-RestMethod -Uri 'http://localhost:11434/api/tags' -TimeoutSec 2; Write-Host '[OK] Ollama server reachable. Installed models:'; $r.models | ForEach-Object { Write-Host ('  - ' + $_.name) } } catch { Write-Host '[WARN] Ollama server not reachable at http://localhost:11434. Start Ollama if you need local LLM inference.' }"

echo [Disk Space]
powershell -Command "$d = Get-PSDrive -Name ($pwd.Path.Substring(0,1)); Write-Host ('[OK] Free space on ' + $d.Name + ': ' + [math]::Round($d.Free/1GB, 2) + ' GB')"

echo ============================================
endlocal
