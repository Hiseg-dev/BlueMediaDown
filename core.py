"""Lógica de download/compressão do Blue Media Down (sem interface).

Extraído do antigo app Tkinter para manter apenas o necessário. Usa yt-dlp
(módulo ou executável) e ffmpeg do PATH.
"""

import subprocess
import os
import shutil
import sys
import importlib.util

# Sinalizador para subprocess, especialmente útil no Windows com GUIs
SUBPROCESS_CREATION_FLAGS = 0
if sys.platform == "win32":
    SUBPROCESS_CREATION_FLAGS = subprocess.CREATE_NO_WINDOW

# Formatos de FPS e bitrate de áudio oferecidos na interface
OPCOES_FPS = ("20", "23", "30", "60")
OPCOES_AUDIO = ("96k", "112k", "128k", "256k")


def parse_time_seconds(time_str):
    """Converte string de tempo (HH:MM:SS ou MM:SS ou SS) para segundos."""
    if not time_str:
        return 0.0
    try:
        parts = time_str.split(':')
        seconds = 0.0
        for part in parts:
            seconds = seconds * 60 + float(part)
        return seconds
    except ValueError:
        return 0.0


def formatos_para_modo(modo, usar_recorte):
    """Monta a string de seleção de formato (-f) do yt-dlp.

    Quando há recorte, priorizamos os formatos HLS (m3u8). O motivo é que o
    ffmpeg trava ao tentar buscar um trecho (-ss) por HTTP nos formatos DASH
    de arquivos grandes, enquanto os segmentos HLS permitem o corte sem travar.
    """
    if modo == '360p':
        if usar_recorte:
            return ("bv*[height<=360][protocol*=m3u8]+ba[protocol*=m3u8]/"
                    "bv*[height<=360]+ba/b[height<=360]/b")
        return ("bestvideo[height<=360]+bestaudio/bestvideo[width<=360]+bestaudio/"
                "best[height<=360]/best[width<=360]/bestvideo+bestaudio/best")
    if modo == '720p':
        if usar_recorte:
            return ("bv*[height<=720][protocol*=m3u8]+ba[protocol*=m3u8]/"
                    "bv*[height<=720]+ba/b[height<=720]/b")
        return ("bestvideo[height<=720]+bestaudio/bestvideo[width<=720]+bestaudio/"
                "best[height<=720]/best[width<=720]/bestvideo+bestaudio/best")
    return "bestaudio/best"


def _app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def bundled_yt_dlp():
    """yt-dlp.exe ao lado do executável (build) ou do script (dev)."""
    for name in ("yt-dlp.exe", "yt-dlp"):
        path = os.path.join(_app_dir(), name)
        if os.path.exists(path):
            return path
    return None


def yt_dlp_base_command():
    """Monta o comando base do yt-dlp.

    Prioriza um yt-dlp.exe empacotado ao lado do app. Em modo frozen não há
    interpretador Python para 'python -m yt_dlp', então usa o exe do PATH.
    """
    bundled = bundled_yt_dlp()
    if bundled:
        return [bundled]

    if getattr(sys, "frozen", False):
        executavel = shutil.which("yt-dlp")
        return [executavel] if executavel else ["yt-dlp"]

    if importlib.util.find_spec("yt_dlp") is not None:
        return [sys.executable, "-m", "yt_dlp"]
    executavel = shutil.which("yt-dlp")
    return [executavel] if executavel else ["yt-dlp"]


def yt_dlp_disponivel():
    """Informa se o yt-dlp pode ser executado."""
    return (bundled_yt_dlp() is not None
            or importlib.util.find_spec("yt_dlp") is not None
            or shutil.which("yt-dlp") is not None)


def run_streaming(command, env):
    """Executa um comando mostrando a saída em tempo real (print linha a linha).

    Retorna (codigo_retorno, lista_de_linhas).
    """
    linhas = []
    processo = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding='utf-8',
        errors='replace',
        creationflags=SUBPROCESS_CREATION_FLAGS,
        env=env,
    )
    for linha in processo.stdout:
        linha = linha.rstrip('\n')
        linhas.append(linha)
        print(linha)
    processo.wait()
    return processo.returncode, linhas


def comprimir_video(caminho_entrada, pasta_saida, fps=None, audio_bitrate=None):
    """Recomprime um vídeo com o FPS e o bitrate de áudio escolhidos.

    Retorna o caminho do arquivo comprimido em caso de sucesso, ou None.
    """
    ffmpeg_executable = shutil.which("ffmpeg")
    if not ffmpeg_executable:
        print("Aviso: ffmpeg não encontrado; a compressão do vídeo foi ignorada.")
        return None

    os.makedirs(pasta_saida, exist_ok=True)
    nome_base = os.path.splitext(os.path.basename(caminho_entrada))[0]
    caminho_saida = os.path.join(pasta_saida, nome_base + ".mp4")

    # Quando a saída fica no mesmo caminho da entrada, comprimimos para um
    # arquivo temporário e substituímos no final (o ffmpeg não pode ler e
    # escrever o mesmo arquivo ao mesmo tempo).
    mesmo_arquivo = os.path.abspath(caminho_saida) == os.path.abspath(caminho_entrada)
    destino_ffmpeg = caminho_saida + ".tmp.mp4" if mesmo_arquivo else caminho_saida

    comando = [ffmpeg_executable, "-hide_banner", "-loglevel", "warning",
               "-stats", "-stats_period", "1", "-y",
               "-i", caminho_entrada,
               "-r", str(fps) if fps else "source",
               "-c:v", "libx264", "-preset", "medium", "-crf", "26",
               "-c:a", "aac", "-b:a", audio_bitrate if audio_bitrate else "128k",
               "-movflags", "+faststart",
               destino_ffmpeg]

    print(f"\nComprimindo '{os.path.basename(caminho_entrada)}' "
          f"(FPS={fps or 'original'}, áudio={audio_bitrate or 'original'})...")
    print(f"Executando comando: {' '.join(comando)}")

    try:
        codigo, _ = run_streaming(comando, os.environ.copy())
    except FileNotFoundError:
        print("Erro: ffmpeg não encontrado. Compressão ignorada.")
        return None

    if codigo == 0 and os.path.exists(destino_ffmpeg):
        if mesmo_arquivo:
            os.replace(destino_ffmpeg, caminho_saida)
        else:
            try:
                os.remove(caminho_entrada)
                print(f"Arquivo intermediário removido: {caminho_entrada}")
            except OSError as erro:
                print(f"Aviso: não foi possível remover o arquivo intermediário: {erro}")
        print(f"Vídeo comprimido salvo em: {caminho_saida}")
        return caminho_saida

    if os.path.exists(destino_ffmpeg):
        try:
            os.remove(destino_ffmpeg)
        except OSError:
            pass
    print("Falha ao comprimir o vídeo.")
    return None


def baixar_conteudo(url_conteudo, output_dir_base=".", start_time=None, end_time=None,
                    modo='mp3', fps=None, audio_bitrate=None, pasta_saida_video=None,
                    single_video=False, cookies_path=None, on_file=None):
    """Baixa o conteúdo de uma URL (playlist ou vídeo) usando yt-dlp.

    Args:
        url_conteudo (str): URL da playlist/vídeo ou 'bf:<arquivo m3u>'.
        output_dir_base (str): Diretório base de saída.
        start_time / end_time (str): Recorte opcional (HH:MM:SS).
        modo (str): 'mp3', '360p' ou '720p'.
        fps / audio_bitrate (str): Recompreensão de vídeo.
        pasta_saida_video (str): Pasta final dos vídeos comprimidos.
        single_video (bool): Se True, não cria subpasta (vídeo único).
    """
    print(f"Tentando baixar de: {url_conteudo} no modo: {modo.upper()}")

    output_dir_base = os.path.abspath(output_dir_base)

    if modo in ['360p', '720p'] and os.path.basename(output_dir_base) == 'musicas':
        diretorio_alvo_final = os.path.join(os.path.dirname(output_dir_base), 'videos')
    else:
        diretorio_alvo_final = output_dir_base

    os.makedirs(diretorio_alvo_final, exist_ok=True)
    print(f"Conteúdo será salvo em: '{diretorio_alvo_final}'")

    # Pasta: título da playlist -> álbum -> canal -> uploader -> hashtag -> "Videos"
    # Arquivo: número (quando playlist_index existe via &) + track/episode/title.
    if single_video:
        output_template_filename = "%(track,episode,title).70S.%(ext)s"
    else:
        output_template_filename = os.path.join(
            "%(playlist_title,album,channel,uploader,hashtag|Videos).50S",
            "%(playlist_index&{:02d} - |)s%(track,episode,title).70S.%(ext)s")
    output_template_arg = os.path.normpath(os.path.join(diretorio_alvo_final, output_template_filename))

    ffmpeg_executable = shutil.which("ffmpeg")
    usar_recorte = bool(start_time or end_time)

    command = yt_dlp_base_command() + [
        "--no-warnings",
        "--ignore-config",
        "--progress",
        "--newline",
        "--print", "after_move:filepath",
        "--output-na-placeholder", "",
        "--parse-metadata", r"description:(?P<hashtag>#[0-9A-Za-z_]+)",
    ]

    if cookies_path and os.path.exists(cookies_path):
        command.extend(["--cookies", cookies_path])

    if ffmpeg_executable:
        print(f"ffmpeg encontrado em: {ffmpeg_executable}")
        command.extend(["--ffmpeg-location", ffmpeg_executable])
    else:
        print("Aviso: ffmpeg não encontrado no PATH. A mesclagem de vídeo e áudio pode falhar.")

    if modo == 'mp3':
        formato_audio = "ba[protocol*=m3u8]/bestaudio/best" if usar_recorte else "bestaudio/best"
        command.extend(["-f", formato_audio,
                        "-x",
                        "--audio-format", "mp3",
                        "--audio-quality", "0"])
    elif modo in ('360p', '720p'):
        command.extend(["-f", formatos_para_modo(modo, usar_recorte),
                        "--merge-output-format", "mp4"])
    else:
        print(f"Erro: Modo '{modo}' desconhecido.")
        return False

    command.extend(["-o", output_template_arg])

    if usar_recorte:
        if start_time and end_time:
            if parse_time_seconds(start_time) > parse_time_seconds(end_time):
                print(f"Aviso: Início ({start_time}) > Fim ({end_time}). Invertendo.")
                start_time, end_time = end_time, start_time

        s = start_time if start_time else ""
        e = end_time if end_time else "inf"
        command.extend(["--download-sections", f"*{s}-{e}"])
        # NÃO usamos "--force-keyframes-at-cuts": trava o ffmpeg no modo MP3.

    if url_conteudo.startswith("bf:"):
        command.extend(["--batch-file", url_conteudo[3:]])
    else:
        command.append(url_conteudo)

    proc_env = os.environ.copy()
    if sys.platform == "win32":
        proc_env["PYTHONIOENCODING"] = "utf-8"
        proc_env["PYTHONUTF8"] = "1"

    try:
        print(f"Executando comando: {' '.join(command)}")
        codigo, linhas = run_streaming(command, proc_env)

        if codigo != 0:
            print(f"Erro durante o download (código de retorno: {codigo}).")
            return False

        print(f"Download(s) no modo {modo.upper()} concluído(s) com sucesso!")

        arquivos_baixados = [linha.strip() for linha in linhas
                             if linha.strip() and os.path.exists(linha.strip())]

        finais = []
        if modo in ('360p', '720p') and (fps or audio_bitrate):
            if not arquivos_baixados:
                print("Aviso: não foi possível identificar os arquivos baixados para comprimir.")
            destino_video = pasta_saida_video or diretorio_alvo_final
            for caminho in arquivos_baixados:
                resultado = comprimir_video(caminho, destino_video, fps, audio_bitrate) or caminho
                finais.append(resultado)
            print(f"\nVerifique o diretório: {os.path.abspath(destino_video)}")
        else:
            finais = list(arquivos_baixados)
            print(f"Verifique o diretório: {diretorio_alvo_final}")

        if on_file:
            for caminho in finais:
                try:
                    on_file(caminho)
                except Exception:
                    pass
        return True
    except FileNotFoundError:
        print("Erro: yt-dlp não encontrado. Certifique-se de que está instalado e no PATH do sistema.")
        return False
    except Exception as e:
        print(f"Ocorreu um erro inesperado: {e}")
        return False


def fetch_playlist_entries(url, cookies_path=None):
    """Retorna [{title, url}] de uma playlist usando yt-dlp (--flat-playlist)."""
    cmd = yt_dlp_base_command() + [
        "--no-warnings",
        "--ignore-config",
        "--flat-playlist",
        "--print", "%(title)s\n%(original_url)s",
    ]
    if cookies_path and os.path.exists(cookies_path):
        cmd.extend(["--cookies", cookies_path])
    cmd.append(url)

    env = os.environ.copy()
    if sys.platform == "win32":
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"

    try:
        res = subprocess.run(
            cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
            creationflags=SUBPROCESS_CREATION_FLAGS, env=env,
        )
    except FileNotFoundError:
        return []

    entries = []
    if res.returncode == 0 and res.stdout:
        lines = [ln.strip() for ln in res.stdout.splitlines() if ln.strip()]
        for i in range(0, len(lines) - 1, 2):
            entries.append({"title": lines[i], "url": lines[i + 1]})
    return entries
