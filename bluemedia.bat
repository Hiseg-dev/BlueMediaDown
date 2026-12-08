@echo off
setlocal
cd /d "%~dp0"

set "APP=bluemedia.py"
set "VENV=.venv"
set "PY=%VENV%\Scripts\python.exe"

where python >nul 2>&1
if errorlevel 1 (
    echo [ERRO] Python nao encontrado no PATH. Instale o Python 3.10+.
    pause
    exit /b 1
)

:: Cria o ambiente virtual se nao existir
if not exist "%VENV%" (
    echo [INFO] Criando ambiente virtual .venv...
    python -m venv "%VENV%"
    set "NEED_INSTALL=1"
)

:: Valida o interpretador do venv (pode estar quebrado/obsoleto)
"%PY%" --version >nul 2>&1
if errorlevel 1 (
    echo [AVISO] Ambiente virtual invalido. Recriando...
    rmdir /s /q "%VENV%"
    python -m venv "%VENV%"
    set "NEED_INSTALL=1"
)

if not exist "%PY%" (
    echo [ERRO] Falha ao criar o ambiente virtual.
    pause
    exit /b 1
)

:: Instala dependencias apenas quando necessario
if defined NEED_INSTALL (
    echo [INFO] Instalando dependencias...
    "%PY%" -m pip install --upgrade pip --quiet
    "%PY%" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [ERRO] Falha ao instalar as dependencias.
        pause
        exit /b 1
    )
) else (
    "%PY%" -c "import PyQt6, yt_dlp" >nul 2>&1
    if errorlevel 1 (
        echo [INFO] Instalando dependencias ausentes...
        "%PY%" -m pip install -r requirements.txt
        if errorlevel 1 (
            echo [ERRO] Falha ao instalar as dependencias.
            pause
            exit /b 1
        )
    )
)

:: Inicia SEM console e DESACOPLADO do terminal: o launcher sobe o pythonw com
:: DETACHED_PROCESS, o .bat fecha e o app (tray) sobrevive ao fechamento do console.
:: Erros inesperados vao para bluemedia.log (sem console para mostrar traceback).
"%PY%" launcher.py %*

exit /b 0
