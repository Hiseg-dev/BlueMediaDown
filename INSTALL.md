# Instalação

## Android (APK sideload)

Baixe `BlueMediaDowns-0.1.1-android.apk` em **Releases** e instale.

1. Se você instalou a versão **debug** (0.1.0), **desinstale antes** — a assinatura mudou,
   então o Android não deixa substituir por cima.
2. O Android/Play Protect vai avisar que o app é de fonte desconhecida. Isso é **normal**
   para apps fora do Google Play:
   - Toque em **Mais detalhes** → **Instalar mesmo assim** (ou **Instalar sem analisar**).
   - Se aparecer "Play Protect não reconhece este app", escolha **Instalar mesmo assim**.
3. Ao abrir, conceda **"Acesso a todos os arquivos"** (Acesso especial) para salvar em
   `Download/BlueMediaDowns` e `Music/BlueMediaDowns`.
4. Atualizações futuras: basta instalar o APK mais novo (mesmo keystore, `versionCode` maior)
   por cima — não precisa desinstalar.

> O aviso do Play Protect **não dá para remover por código** — é uma proteção do Android
> para apps fora da loja. Para quem instala com frequência, use o **Obtainium**
> (aponte para a página de Releases) ou instale por `adb install -r`.

### Via ADB (sem os diálogos do Play Protect)
```bat
adb install -r BlueMediaDowns-0.1.1-android.apk
```

## Windows (desktop)

Baixe `BlueMediaDown-0.1.1-windows.zip`, extraia e execute `BlueMediaDown.exe`.
Requer **FFmpeg no PATH** (https://www.gyan.dev/ffmpeg/builds/). O `yt-dlp.exe` já vem junto.

## Distribuição
- Não está no **Google Play** (download de YouTube viola as políticas).
- Canais possíveis: GitHub Releases, **Obtainium**, **F-Droid**/IZZY, ou ADB.
