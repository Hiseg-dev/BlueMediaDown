# Blue Media Down

Gerenciador de mídia para Windows com interface em PyQt6 (tema escuro/azul):
baixa músicas e vídeos com **yt-dlp** e converte vídeos em lote com **FFmpeg**.

![Aba Download](docs/screenshots/download.png)

## Recursos

- **Download** de músicas (MP3) e vídeos (360p/720p) com yt-dlp
- Detecta **playlist** na URL e pergunta se você quer **só o vídeo** ou a **playlist inteira**
- Vídeo único é salvo **direto na pasta** (sem subpasta de canal); playlists ficam organizadas em subpastas
- Suporte a **M3U** (carregar e salvar)
- **Recorte** opcional por tempo (início/fim)
- Controle de **FPS** e **bitrate** de áudio na compressão de vídeo
- **Conversão em lote** (aba separada) para 360p/480p/720p com FFmpeg, saindo numa pasta `convertidos`
- Perfil **H.264 baseline** opcional para máxima compatibilidade com autorrádios
- **Ícone na bandeja** (minimiza ao fechar) e **iniciar com o Windows**

## Capturas de tela

| Download | Conversão em lote |
| --- | --- |
| ![Download](docs/screenshots/download.png) | ![Conversão](docs/screenshots/convert.png) |

## Requisitos

- Windows 10/11
- Python 3.10 ou superior
- **FFmpeg** disponível no `PATH` (necessário para baixar áudio/vídeo e converter)

> Sem o FFmpeg no `PATH` a interface abre, mas downloads com áudio e a conversão falham.

### Instalar o FFmpeg (resumo)

1. Baixe `ffmpeg-release-essentials.zip` em https://www.gyan.dev/ffmpeg/builds/
2. Extraia para `C:\ffmpeg` de modo que `ffmpeg.exe` fique em `C:\ffmpeg\bin\ffmpeg.exe`
3. Adicione `C:\ffmpeg\bin` ao `PATH` (Variáveis de Ambiente → `Path` → Novo)
4. Feche/reabra o terminal e confirme com `ffmpeg -version`

## Como executar

### Sem terminal (recomendado)

A forma recomendada é o **executável instalado** (build PyInstaller): é uma janela
nativa, **sem console**, e independente de qualquer terminal. Depois de rodar
`install.bat`, use os atalhos da Área de Trabalho:

- **Blue Media Down** (janela) e **Blue Media Down (Bandeja)** (inicia no tray)

Ambos apontam para `C:\Local\apps\BlueMediaDown\BlueMediaDown.exe`.

> Um `.bat` **sempre** abre um terminal (cmd), e apps iniciados por um terminal podem
> ficar presos ao Job dele (fechar o terminal mata o tray). Por isso prefira o `.exe`.

### Desenvolvimento (sem build)

Rodando direto do código: `app.vbs` (janela) / `tray.vbs` (bandeja) iniciam o
`pythonw.exe` do `.venv` sem console. (Ainda sujeitos ao Job do terminal se abertos a
partir de um terminal.)

### Via `.bat` (setup / reparo)

```bat
bluemedia.bat
```

O launcher cria/valida o `.venv`, instala as dependências do `requirements.txt` apenas
quando necessário e inicia a aplicação. Use o `.bat` principalmente na primeira vez
(para criar o ambiente); no dia a dia prefira o atalho/`.vbs`.

### Forma manual

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python bluemedia.py
```

Para iniciar já minimizado na bandeja:

```bat
python bluemedia.py --tray
```

## Aba Download

- Cole a URL (ou **Carregar M3U**) e escolha o destino base (`musicas` por padrão)
- Se a URL tiver playlist, um diálogo pergunta **Só este vídeo** / **Playlist inteira** / **Cancelar**
- **Baixar Músicas (MP3)**, **Baixar Vídeos (360p)** ou **Baixar Vídeos (720p)**
- Opcional: recorte de tempo, FPS e áudio (usados na recompressão dos vídeos)

## Aba Conversão em lote

- **Pasta de entrada**: onde estão os vídeos baixados (subpastas podem ser incluídas)
- **Pasta de saída**: vazia = `<entrada>\convertidos`
- Resolução (360p/480p/720p), CRF, preset, áudio
- **Perfil compatível (H.264 baseline)** para autorrádios
- **Pular já convertidos** para retomar sem refazer
- Barra de progresso por arquivo e geral + log em tempo real + botão **Parar**

## Bandeja do sistema

- Fechar a janela **minimiza** para a bandeja
- Menu: Mostrar, Abrir Download, Abrir Conversão em lote, Iniciar com o Windows, Sair
- O início automático usa `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`

## Build e instalação

```bat
install.bat
```

Gera um executável com PyInstaller (`--windowed --onedir`), baixa o `yt-dlp.exe`,
instala em `C:\Local\apps\BlueMediaDown` e cria os atalhos na Área de Trabalho.
Requer **FFmpeg no `PATH`**.

## Mobile (Android)

O app Android é um **projeto novo** (Kotlin + Jetpack Compose + Material 3) — não é port
do PyQt6. Design em `docs/*.html` + `docs/android/DESIGN.md`, arquitetura em
`docs/android/ARCHITECTURE.md` e scaffold em [`android/`](android/README.md).

> Distribuição apenas por APK (sideload); download de YouTube não é permitido no Google Play.

## Estrutura do projeto

```
BlueMediaDown/
├── assets/                 # Ícones (png/ico)
├── docs/screenshots/       # Prints demonstrativos
├── bluemedia.py            # Interface PyQt6 (abas Download e Conversão) + tray
├── core.py                 # Lógica de download/compressão (yt-dlp + ffmpeg)
├── theme.py                # Tema escuro/azul (QSS)
├── autostart.py            # Início automático com o Windows
├── launcher.py             # Inicia o app sem console (DETACHED_PROCESS)
├── app.vbs                 # Inicia sem terminal (janela)
├── tray.vbs                # Inicia sem terminal (bandeja)
├── create_shortcuts.ps1    # (Re)cria atalhos na Área de Trabalho
├── bluemedia.bat           # Launcher (cria/valida .venv e roda)
└── requirements.txt
```

## Solução de problemas

- **Janela de terminal não fecha / tray cai ao fechar o console**: o app é iniciado
  pelo `launcher.py` com `DETACHED_PROCESS`, então roda **sem console** e continua
  vivo após fechar o terminal. Use sempre o `bluemedia.bat` (ou `python launcher.py`).
- **Erros sem console**: como não há terminal, exceções vão para `bluemedia.log`.
- **O app abre sem o `.venv`?** Se não existir `.venv`, o `bluemedia.bat` cria um. Se você
  rodou `python bluemedia.py` direto, usou o Python do sistema.
- **`.venv` corrompido/import errors**: o launcher valida e recria o ambiente automaticamente.
- **"ffmpeg não encontrado"**: instale o FFmpeg e adicione a pasta `bin` ao `PATH`.
- **Vídeo único dentro de uma pasta**: garanta que a opção do diálogo seja **Só este vídeo**
  (ou use uma URL sem `list=`).
