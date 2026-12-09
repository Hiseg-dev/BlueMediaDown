# InstalaÃ§Ã£o

## Android (APK sideload)

Baixe `BlueMediaDowns-0.1.5-android.apk` em **Releases** e instale.

1. Se vocÃª instalou a versÃ£o **debug** (0.1.0), **desinstale antes** â€” a assinatura mudou,
   entÃ£o o Android nÃ£o deixa substituir por cima.
2. O Android/Play Protect vai avisar que o app Ã© de fonte desconhecida. Isso Ã© **normal**
   para apps fora do Google Play:
   - Toque em **Mais detalhes** â†’ **Instalar mesmo assim** (ou **Instalar sem analisar**).
   - Se aparecer "Play Protect nÃ£o reconhece este app", escolha **Instalar mesmo assim**.
3. Ao abrir, conceda **"Acesso a todos os arquivos"** (Acesso especial) para salvar em
   `Download/BlueMediaDowns` e `Music/BlueMediaDowns`.
4. AtualizaÃ§Ãµes futuras: basta instalar o APK mais novo (mesmo keystore, `versionCode` maior)
   por cima â€” nÃ£o precisa desinstalar.

> O aviso do Play Protect **nÃ£o dÃ¡ para remover por cÃ³digo** â€” Ã© uma proteÃ§Ã£o do Android
> para apps fora da loja. Para quem instala com frequÃªncia, use o **Obtainium**
> (aponte para a pÃ¡gina de Releases) ou instale por `adb install -r`.

### Via ADB (sem os diÃ¡logos do Play Protect)
```bat
adb install -r BlueMediaDowns-0.1.5-android.apk
```

## Windows (desktop)

Baixe `BlueMediaDown-0.1.5-windows.zip`, extraia e execute `BlueMediaDown.exe`.
Requer **FFmpeg no PATH** (https://www.gyan.dev/ffmpeg/builds/). O `yt-dlp.exe` jÃ¡ vem junto.

## DistribuiÃ§Ã£o
- NÃ£o estÃ¡ no **Google Play** (download de YouTube viola as polÃ­ticas).
- Canais possÃ­veis: GitHub Releases, **Obtainium**, **F-Droid**/IZZY, ou ADB.
