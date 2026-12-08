# BlueMediaDowns — Android (scaffold)

Esqueleto nativo em **Kotlin + Jetpack Compose + Material 3**, baseado no
`docs/android/DESIGN.md` e nos HTML do Stitch. É **UI‑first**: as 3 telas já existem
com o tema do design; a integração de download (yt-dlp/FFmpeg) é o próximo passo.

## Pré-requisitos
- **JDK 17** (ex.: Eclipse Adoptium) ou Android Studio
- **Android SDK** com **Platform android-34** e **Build-Tools 34**
- `android/local.properties` com `sdk.dir=C\:\\Users\\<voce>\\AppData\\Local\\Android\\Sdk`
  (o Android Studio gera automaticamente)

## Abrir/rodar
1. Android Studio → *Open* → selecione a pasta `android/`.
2. Aguarde o *Gradle Sync*.
3. Rode no emulador ou device (`Run ▶`).

## Build por linha de comando
```bat
set "JAVA_HOME=C:\Program Files\Eclipse Adoptium\jdk-17.0.20.101-hotspot"
android\gradlew.bat :app:assembleRelease
```
APK assinado em `android/app/build/outputs/apk/release/app-release.apk`.

> Assinatura: `android/keystore/bluemedia.jks` + `android/key.properties` (ambos no
> `.gitignore`). **Faça backup** — é preciso o mesmo keystore para atualizar o app.

## Estrutura
```
android/app/src/main/java/com/bluemedia/down/
├── MainActivity.kt
├── model/Models.kt
├── ui/MainScreen.kt                 (NavigationBar + NavHost)
├── ui/components/Components.kt      (MonoPill, SpecSelector, SettingSwitchRow)
├── ui/theme/{Color,Type,Theme}.kt   (tokens do DESIGN.md)
└── feature/{home,queue,settings}/   (as 3 telas)
```

## Status (engine integrada)
- **yt-dlp + FFmpeg** integrados via `io.github.junkfood02.youtubedl-android` (init no `App`).
- `core/DownloadEngine.kt`:
  - `resolve(url)` → metadados (`getInfo`).
  - `download(spec)` → `YoutubeDL.execute` com progresso, resolução/áudio/recorte/playlist.
  - `convertToHeight(...)` → executa o `libffmpeg.so` empacotado (360p/H.264 baseline) usando as
    libs extraídas em `noBackupFilesDir/youtubedl-android/packages/ffmpeg/usr/lib`.
  - `cancel(processId)`.
- `data/DownloadViewModel.kt`: fila em memória (`StateFlow`), resolve, download, convert, cancel.
- Telas ligadas: **Buscar** (metadados), **Baixar** (enfileira), **Colar** (clipboard), e na Fila
  **Cancelar** + **Converter 360p (autorrádio)**.

Downloads/convertidos vão para `getExternalFilesDir()/BlueMediaDowns`
(`Android/data/com.bluemedia.down/files/BlueMediaDowns`). Mover para `Download/` público
(MediaStore/SAF) é o próximo passo.

## Testar no device/emulador
```bat
adb install -r android\app\build\outputs\apk\debug\app-debug.apk
```
Cole uma URL → **Buscar** → **Adicionar à Fila / Baixar** → aba **Fila**. Em um item concluído,
**Converter 360p (autorrádio)** gera `*_360p.mp4`.

## Próximos passos
- Persistência da fila (**Room**) + **ForegroundService** (`dataSync`) e notificações.
- Storage público (**MediaStore/SAF**) e escolha de pasta.
- Conversão em lote (selecionar/pasta) e **atualizar yt-dlp** nos Ajustes.
- Tema AMOLED/destaque + assinatura de release.

Ver `docs/android/ARCHITECTURE.md` para o desenho completo (módulos, dados, fluxo).
