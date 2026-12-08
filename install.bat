@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul

set "APP_NAME=BlueMediaDown"
set "INSTALL_DIR=C:\Local\apps\%APP_NAME%"
set "VENV=.venv"
set "PY=%VENV%\Scripts\python.exe"

echo ==========================================
echo   Build e instalacao - %APP_NAME%
echo ==========================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [ERRO] Python nao encontrado no PATH. Instale o Python 3.10+.
    pause
    exit /b 1
)

:: 1. Ambiente virtual
if not exist "%PY%" (
    echo [INFO] Criando ambiente virtual .venv...
    python -m venv "%VENV%"
)
"%PY%" --version >nul 2>&1
if errorlevel 1 (
    echo [AVISO] Ambiente virtual invalido. Recriando...
    rmdir /s /q "%VENV%"
    python -m venv "%VENV%"
)
if not exist "%PY%" (
    echo [ERRO] Falha ao criar o ambiente virtual.
    pause
    exit /b 1
)

:: 2. Dependencias de build
echo [INFO] Instalando dependencias e PyInstaller...
"%PY%" -m pip install --upgrade pip --quiet
"%PY%" -m pip install -r requirements.txt --quiet
"%PY%" -m pip install pyinstaller --quiet
if errorlevel 1 (
    echo [ERRO] Falha ao instalar as dependencias.
    pause
    exit /b 1
)

:: 3. yt-dlp.exe (usado pelo app empacotado)
if not exist "yt-dlp.exe" (
    echo [INFO] Baixando yt-dlp.exe...
    curl -L -s -o "yt-dlp.exe" "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe"
)
if not exist "yt-dlp.exe" (
    echo [AVISO] Nao foi possivel baixar yt-dlp.exe.
    echo        O app usara o yt-dlp do PATH, se existir.
)

:: 4. Build
echo [INFO] Limpando build anterior...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [INFO] Gerando build com PyInstaller...
"%PY%" -m PyInstaller --noconfirm --clean --windowed --onedir ^
    --name "%APP_NAME%" ^
    --icon "assets\icon.ico" ^
    --add-data "assets;assets" ^
    bluemedia.py
if errorlevel 1 (
    echo [ERRO] Falha no PyInstaller.
    pause
    exit /b 1
)

:: 5. Instala em C:\Local\apps\%APP_NAME%
echo [INFO] Instalando em "%INSTALL_DIR%"...
if not exist "C:\Local\apps" mkdir "C:\Local\apps"
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
robocopy "dist\%APP_NAME%" "%INSTALL_DIR%" /MIR /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 (
    echo [ERRO] Falha ao copiar os arquivos.
    pause
    exit /b 1
)

if exist "yt-dlp.exe" copy /y "yt-dlp.exe" "%INSTALL_DIR%\yt-dlp.exe" >nul

:: 6. Atalhos na Area de Trabalho
echo [INFO] Criando atalhos na Area de Trabalho...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$d=[Environment]::GetFolderPath('Desktop'); $n=Join-Path $d 'Blue Media Down.lnk'; $t=Join-Path $d 'Blue Media Down (Bandeja).lnk'; Remove-Item -LiteralPath $n,$t -ErrorAction SilentlyContinue; $ws=New-Object -ComObject WScript.Shell; $s=$ws.CreateShortcut($n); $s.TargetPath='%INSTALL_DIR%\%APP_NAME%.exe'; $s.Arguments=''; $s.WorkingDirectory='%INSTALL_DIR%'; $s.IconLocation='%INSTALL_DIR%\%APP_NAME%.exe'; $s.Save(); $b=$ws.CreateShortcut($t); $b.TargetPath='%INSTALL_DIR%\%APP_NAME%.exe'; $b.Arguments='--tray'; $b.WorkingDirectory='%INSTALL_DIR%'; $b.IconLocation='%INSTALL_DIR%\%APP_NAME%.exe'; $b.Save()" >nul 2>&1

echo.
echo [OK] Instalado em: %INSTALL_DIR%
echo      Executavel:   %INSTALL_DIR%\%APP_NAME%.exe
echo      Atalhos criados na Area de Trabalho.
echo.
pause
