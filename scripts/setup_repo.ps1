# Configura o "About" do repositorio: descricao, homepage e TOPICS (hashtags de busca).
#
# Requer a conta DONA do repo (Hiseg-dev) autenticada no gh E com permissao de admin:
#   gh auth login        # entre como Hiseg-dev
#   gh auth status       # confirme a conta
#   pwsh -File .\scripts\setup_repo.ps1
#
# (Editar descricao/topics exige admin; um colaborador com apenas Write recebe 404.)

$repo = "Hiseg-dev/BlueMediaDown"

$description = "Baixador de midia multiplataforma (yt-dlp + FFmpeg): Windows (PyQt6) e Android (Kotlin/Compose). Download, fila, conversao em lote 360p/autorradio e tray."

$homepage = "https://github.com/Hiseg-dev/BlueMediaDown/releases"

$topics = @(
    "media-downloader",
    "video-downloader",
    "youtube-downloader",
    "yt-dlp",
    "ffmpeg",
    "android",
    "kotlin",
    "jetpack-compose",
    "material3",
    "pyqt6",
    "python",
    "windows",
    "desktop-app",
    "android-app",
    "audio-converter",
    "autorradio",
    "batch-conversion",
    "downloader"
)

$ghArgs = @("repo", "edit", $repo, "--description", $description, "--homepage", $homepage)
foreach ($t in $topics) {
    $ghArgs += "--add-topic"
    $ghArgs += $t
}

& gh @ghArgs
if ($LASTEXITCODE -ne 0) {
    Write-Host "Falhou. Verifique se voce esta logado como o dono (Hiseg-dev) com admin." -ForegroundColor Yellow
}
