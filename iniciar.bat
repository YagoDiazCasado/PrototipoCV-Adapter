@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ============================================================
echo   Iniciando ATS Optimizer
echo ============================================================

REM --- Activar entorno virtual ---
if not exist "venv\Scripts\activate.bat" (
    echo [ERROR] No se encuentra el entorno virtual 'venv'.
    echo         Crealo con:  python -m venv venv
    pause
    exit /b 1
)
call "venv\Scripts\activate.bat"

REM --- Comprobar que Ollama responde ---
ollama list >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Ollama no esta en ejecucion. Abre Ollama y reintenta.
    pause
    exit /b 1
)

REM --- Asegurar el modelo de embeddings ---
ollama list | findstr /i "nomic-embed-text" >nul
if errorlevel 1 (
    echo [INFO] Descargando modelo de embeddings 'nomic-embed-text'...
    ollama pull nomic-embed-text
)

REM --- Ejecutar el pipeline completo ---
python "app.py"

echo.
pause
