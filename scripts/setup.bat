@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0.."

echo ============================================
echo   DocuEval - Initial Environment Setup
echo ============================================

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python not found in PATH. Please install Python 3.11+ and retry.
    exit /b 1
)

where node >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Node.js not found in PATH. Please install Node.js 18+ and retry.
    exit /b 1
)

echo [1/5] Ensuring storage directories...
for %%d in (data data\uploads data\processed data\chroma_db data\reports data\evaluation .pids) do (
    if not exist "%%d" mkdir "%%d"
)

if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo [INFO] Created .env from .env.example
    )
)

echo [2/5] Checking Python virtual environment...
if not exist "backend\.venv\Scripts\python.exe" (
    echo Creating backend\.venv...
    python -m venv backend\.venv
    if errorlevel 1 (
        echo [ERROR] Failed to create Python virtual environment.
        exit /b 1
    )
)

echo [3/5] Checking backend dependencies...
backend\.venv\Scripts\python.exe -c "import fastapi, chromadb, sentence_transformers, fitz, docx, rank_bm25" >nul 2>nul
if errorlevel 1 (
    echo Installing backend requirements...
    backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install backend dependencies.
        exit /b 1
    )
) else (
    echo Backend dependencies already installed.
)

echo [4/5] Checking frontend dependencies...
if not exist "frontend\node_modules" (
    pushd frontend
    call npm install
    if errorlevel 1 (
        popd
        echo [ERROR] Failed to install frontend dependencies.
        exit /b 1
    )
    popd
) else (
    echo Frontend dependencies already installed.
)

echo [5/5] Initializing SQLite database...
pushd backend
.venv\Scripts\python.exe -c "from app.database.session import init_db; init_db()"
if errorlevel 1 (
    popd
    echo [ERROR] Database initialization failed.
    exit /b 1
)
popd

where ollama >nul 2>nul
if errorlevel 1 (
    echo [WARN] Ollama CLI not found in PATH. Install Ollama from https://ollama.com for local LLM inference.
) else (
    echo [OK] Ollama CLI detected. Make sure Ollama is running and pull your model ^(e.g. ollama pull llama3.2:3b^).
)

echo ============================================
echo   DocuEval setup complete!
echo   Run scripts\start.bat to launch.
echo ============================================
endlocal
