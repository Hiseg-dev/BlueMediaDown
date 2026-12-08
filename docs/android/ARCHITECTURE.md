# Arquitetura Android — BlueMediaDowns

App Android **nativo (Material 3)** baseado no `DESIGN.md` e nos HTML do Stitch
(`docs/*.html`). Não é port do app PyQt6: o `core.py` do desktop vira **especificação**
(formats do yt-dlp, recorte, parâmetros FFmpeg).

## Stack
- Kotlin + **Jetpack Compose** + **Material 3**
- **youtubedl-android** (embute yt-dlp + FFmpeg; roda Python via Chaquopy)
  - ⚠️ `ffmpeg-kit` foi arquivado (2025) — usar o FFmpeg do youtubedl-android ou um fork mantido
- **Foreground Service `dataSync`** + **WorkManager** (Wi‑Fi/retry)
- **Room** (fila) + **DataStore** (ajustes)
- **MediaStore** + **SAF (ACTION_OPEN_DOCUMENT_TREE)** para armazenamento
- Coil (thumbnails), Navigation‑Compose, Coroutines/Flow

## Módulos (Gradle)
```
:app                 Compose, Navigation, Scaffold + NavigationBar
:core:model          DownloadTask, MediaType, Format, TaskStatus, Settings
:core:download       wrapper youtubedl-android: resolve, download, convert, updateYtDlp
:core:data           Room DAO, DataStore, MediaStoreSaver, SAF
:core:ui             Theme M3 (tokens do Stitch), componentes
:feature:home        Início
:feature:queue       Fila / Conversão
:feature:settings    Ajustes
:service             DownloadForegroundService, QueueCoordinator
```

O scaffold atual (`android/`) já traz `:app` com tema, navegação e as 3 telas em UI‑first.

## Telas → Compose
| Stitch | Compose | Estado |
|---|---|---|
| Início | `Scaffold`, `OutlinedTextField`, `TabRow` (Vídeo/Áudio), `SpecSelector`, `RangeSlider`, `Switch` | `HomeUiState` |
| Preview + toggle vídeo/playlist | `Card` + `Switch` | `--no-playlist` vs playlist |
| Recorte | `RangeSlider` + campos mm:ss | `--download-sections *in-fim` |
| Fila | `TabRow` (Ativos/Conversão/Concluídos), `LazyColumn`, `LinearProgressIndicator` | `Flow<List<DownloadTask>>` |
| Ajustes | `Card`, `Switch`, `FilterChip`, select | `SettingsRepository` |

## Tokens (DESIGN.md → colorScheme)
`primary #3B82F6`, `background/surface #0F172A`, `surfaceContainer #1E293B`,
`surfaceVariant #334155`, `secondary #94A3B8`, `success #10B981`, `warning #F59E0B`,
`error #EF4444`, texto `#F8FAFC`/`#94A3B8`. 3 modos: Escuro M3, AMOLED (`#000`), Sistema.

## Modelo de dados (Room)
`DownloadTask(id, url, title, thumb, mediaType, format, resolution, fps, bitrate,
trimStart, trimEnd, isPlaylist, status(QUEUED/RUNNING/PAUSED/CONVERTING/DONE/ERROR),
progress, speed, outputPath, error, createdAt)`.

## Fluxo
1. Início → *Buscar* → `resolve` (yt-dlp) → preview.
2. *Adicionar à Fila* → insere `DownloadTask(QUEUED)`.
3. `QueueCoordinator` respeita **concorrência** e **Wi‑Fi‑only**; executa youtubedl-android
   com `-f`, `-o`, `--download-sections`, `--merge-output-format`.
4. Progresso → Room + notificação (`NotificationCompat`).
5. Pós‑processo FFmpeg (mux/convert/limpar originais) → grava via MediaStore/SAF → `DONE`.
6. Conversão em lote = mesmo pipeline, tipo `CONVERT` (360p/H.264 baseline para autorrádio).

## Especificações herdadas do `core.py`
- Format strings: `bestvideo[height<=720]+bestaudio/...`, `ba[protocol*=m3u8]` em recorte.
- Recorte: `--download-sections *start-end`.
- Baselines p/ autorrádio: `-profile:v baseline -level 3.1 -pix_fmt yuv420p -c:a aac`.
- Vídeo único sem subpasta: `--no-playlist` + template só com nome do arquivo.

## Android — pontos de atenção
- `FOREGROUND_SERVICE_DATA_SYNC` + `POST_NOTIFICATIONS` (13+) + permissões de mídia.
- Storage: MediaStore (Downloads/Músicas) por padrão; SAF para pasta custom.
- yt-dlp atualiza rápido → incluir "Atualizar yt-dlp" nos Ajustes.
- ABI: `arm64-v8a` (dispositivos) + `x86_64` (emulador).

## Distribuição
- **Não** vai para o Google Play (download de YouTube viola as políticas).
- Distribuição por **APK sideload** (build assinado).

## Roadmap
1. PoC: Início → resolve → baixa 1 vídeo (youtubedl-android).
2. Fila + Foreground Service + notificações.
3. Conversão em lote (FFmpeg) + 360p/autorradio.
4. Ajustes (DataStore) + MediaStore/SAF.
5. Tema AMOLED/destaque + polimento M3 → APK assinado.
