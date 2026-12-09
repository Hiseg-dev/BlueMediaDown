<div align="center">

<img src="assets/icon.png" width="96" alt="Blue Media Down" />

# Blue Media Down

**Baixador e conversor de mídia multiplataforma** com **yt-dlp + FFmpeg**.
Desktop em **PyQt6** (tema escuro/azul) e Android nativo em **Kotlin / Jetpack Compose** (Material 3).

[![Release](https://img.shields.io/github/v/release/Hiseg-dev/BlueMediaDown?label=release&color=2196F3)](https://github.com/Hiseg-dev/BlueMediaDown/releases)
[![Windows](https://img.shields.io/badge/Windows-desktop-0078D6?logo=windows&logoColor=white)](#windows-desktop)
[![Android](https://img.shields.io/badge/Android-APK-3DDC84?logo=android&logoColor=white)](#android)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](#stack)
[![Kotlin](https://img.shields.io/badge/Kotlin-1.9-7F52FF?logo=kotlin&logoColor=white)](#stack)
[![License](https://img.shields.io/github/license/Hiseg-dev/BlueMediaDown?color=10B981)](LICENSE)
[![Stars](https://img.shields.io/github/stars/Hiseg-dev/BlueMediaDown?style=social)](https://github.com/Hiseg-dev/BlueMediaDown)

[Downloads](https://github.com/Hiseg-dev/BlueMediaDown/releases) ·
[Instalação](INSTALL.md) ·
[Arquitetura Android](docs/android/ARCHITECTURE.md)

</div>

---

## Destaques

- **Download** de músicas (MP3) e vídeos (MP4) com **yt-dlp**
- **Conversão em lote** com **FFmpeg** (360p/480p/720p) e perfil **H.264 baseline** para **autorrádio**
- **Preset autorrádio**: 360p · 23fps · 96k em um toque (Android)
- Detecta **playlist** e pergunta se você quer **só o vídeo** ou a **playlist inteira**
- **Recorte** por tempo, controle de **FPS** e **bitrate**
- **Fila** com progresso, pausar/cancelar e log em tempo real
- **Bandeja do sistema** e **iniciar com o Windows** (desktop)

## Downloads

| Plataforma | Arquivo | Observações |
| --- | --- | --- |
| **Windows** | `BlueMediaDown-*-windows.zip` | Extraia e rode `BlueMediaDown.exe`. Requer **FFmpeg no PATH**. |
| **Android** | `BlueMediaDowns-*-android.apk` | Sideload (fora do Google Play). Veja [INSTALL.md](INSTALL.md). |

> Baixe a versão mais recente em **[Releases](https://github.com/Hiseg-dev/BlueMediaDown/releases)**.

## Capturas de tela (desktop)

| Download | Conversão em lote |
| --- | --- |
| ![Download](docs/screenshots/download.png) | ![Conversão](docs/screenshots/convert.png) |

---

## Windows (desktop)

Interface **PyQt6** com tema escuro/azul, múltiplas abas e bandeja do sistema.

- **Download**: URL/M3U, playlist (vídeo único vs completa), **seleção de vídeos da playlist**, recorte, FPS/bitrate, MP3/360p/720p
- **Fila**: downloads enfileirados com **progresso**, **persistência** (sobrevive a reinício), abrir arquivo/pasta e remover
- **Conversão em lote**: converte uma pasta para 360p/480p/720p em `convertidos`, com **H.264 baseline**
- **Configurações**: **cookies.txt** (login p/ Instagram, Facebook, X, TikTok), diretórios padrão, FPS/áudio/preset e **preset autorrádio**
- **Tray**: fechar minimiza; menu com **Iniciar com o Windows** e **Sair**

> Vários sites/redes sociais usam o **yt-dlp**; para os que exigem login, importe um `cookies.txt` em **Configurações**.

**Instalar**: rode `install.bat` (gera o `.exe` com PyInstaller, baixa o `yt-dlp.exe` e instala em
`C:\Local\apps\BlueMediaDown`). Requer **FFmpeg no `PATH`**
([como instalar](https://www.gyan.dev/ffmpeg/builds/)).

```bat
install.bat
```

## Android

App **nativo** (não é port do desktop): **Kotlin + Jetpack Compose + Material 3**, com 3 abas
(**Início / Fila / Ajustes**). O engine usa **youtubedl-android** (yt-dlp + FFmpeg empacotados).

- **Início**: buscar URL, thumbnail, recorte com duração real, resolução/FPS/bitrate e **preset autorrádio**
- **Fila**: progresso, cancelar e **converter 360p**
- **Ajustes**: pasta de destino, tema, Wi‑Fi‑only, concorrência

**Instalar**: baixe o APK em **Releases** e siga o [INSTALL.md](INSTALL.md)
(Play Protect avisa — é normal fora da loja: *Mais detalhes → Instalar mesmo assim*).

Código: [`android/`](android/README.md) · Arquitetura: [`docs/android/ARCHITECTURE.md`](docs/android/ARCHITECTURE.md) ·
Design: [`docs/android/DESIGN.md`](docs/android/DESIGN.md).

## Stack

| Camada | Tecnologias |
| --- | --- |
| Desktop | Python 3.10+, **PyQt6**, PyInstaller, yt-dlp, FFmpeg |
| Android | Kotlin, **Jetpack Compose**, **Material 3**, youtubedl-android (yt-dlp + FFmpeg), Coil |
| Mídia | **yt-dlp** (download) e **FFmpeg** (mux/convert) |

## Estrutura do projeto

```
BlueMediaDown/
├── android/                 # App Android (Kotlin + Compose)
├── assets/                  # Ícones
├── docs/
│   ├── android/             # DESIGN.md + ARCHITECTURE.md
│   └── screenshots/         # Prints do desktop
├── bluemedia.py             # UI PyQt6 (Download + Conversão) + tray
├── core.py                  # Engine de download/compressão (yt-dlp + ffmpeg)
├── theme.py                 # Tema escuro/azul (QSS)
├── autostart.py             # Início com o Windows
├── install.bat              # Build (PyInstaller) + instalação no Windows
├── bluemedia.bat            # Launcher (cria/valida .venv)
├── app.vbs / tray.vbs       # Launch sem console
└── requirements.txt
```

## Build a partir do código

```bat
:: Desktop
install.bat

:: Android (JDK 17 + Android SDK 34)
set "JAVA_HOME=C:\Program Files\Eclipse Adoptium\jdk-17.0.20.101-hotspot"
android\gradlew.bat :app:assembleRelease
```

## Aviso

Este projeto baixa conteúdo de plataformas de terceiros. **Use apenas para conteúdo próprio,
de domínio público ou que você tenha permissão para baixar.** Não está no **Google Play**
(download de YouTube viola as políticas da loja). Distribuição por **APK sideload**,
**Obtainium** ou ADB.

## Licença

[MIT](LICENSE).
