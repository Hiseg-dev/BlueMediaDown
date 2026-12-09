"""Blue Media Down - interface PyQt6 (tema escuro/azul).

Organizada em abas para manter as ferramentas separadas:
  - Download: usa a lógica de download de core.py (yt-dlp).
  - Conversão em lote: converte vídeos para 360p (ou outra altura) via FFmpeg,
    salvando em uma pasta "convertidos".
"""

import os
import sys
import shutil
import subprocess
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QUrl
from PyQt6.QtGui import QIcon, QFont, QTextCursor, QAction, QDesktopServices
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QPlainTextEdit, QFileDialog,
    QGroupBox, QMessageBox, QCheckBox, QTabWidget, QProgressBar,
    QScrollArea, QFrame, QSystemTrayIcon, QMenu,
    QListWidget, QListWidgetItem, QAbstractItemView, QDialog, QDialogButtonBox,
)

import theme
import core
import autostart
import dstore
import queue_manager

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

VIDEO_EXTS = {
    ".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".wmv",
    ".m4v", ".mpg", ".mpeg", ".ts", ".m2ts", ".3gp", ".ogv",
}

_PROGRESS_PREFIXES = (
    "frame=", "fps=", "stream_", "bitrate=", "total_size=",
    "out_time_us=", "out_time_ms=", "out_time=", "dup_frames=",
    "drop_frames=", "speed=", "progress=",
)


def _resource_dir():
    return getattr(sys, "_MEIPASS", BASE_DIR)


def _log_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return BASE_DIR


def load_icon():
    base = _resource_dir()
    for name in ("icon.ico", "icon.png"):
        path = os.path.join(base, "assets", name)
        if os.path.exists(path):
            return QIcon(path)
    return QIcon()


def _setup_streams():
    """Garante saída de log quando não há console confiável.

    Sob pythonw ou executável PyInstaller (--windowed) não há console; o handle
    pode fechar e esconder tracebacks. Redirecionamos stdout/stderr para
    bluemedia.log. Também cobre o caso em que os streams são None.
    """
    is_windowed = (os.path.basename(sys.executable).lower().startswith("pythonw")
                   or getattr(sys, "frozen", False))
    if not is_windowed and sys.stdout is not None and sys.stderr is not None:
        return

    log_path = os.path.join(_log_dir(), "bluemedia.log")
    try:
        stream = open(log_path, "a", encoding="utf-8", buffering=1)
    except OSError:
        stream = open(os.devnull, "w", encoding="utf-8")

    sys.stdout = stream
    sys.stderr = stream

    def _hook(exc_type, exc, tb):
        import traceback
        traceback.print_exception(exc_type, exc, tb, file=sys.stderr)
        try:
            sys.stderr.flush()
        except Exception:
            pass

    sys.excepthook = _hook


class _StdWriter:
    """Redireciona print() para um sinal Qt, permitindo log em tempo real."""

    def __init__(self, emit):
        self._emit = emit

    def write(self, text):
        if text:
            self._emit(text)

    def flush(self):
        pass


class DownloadWorker(QThread):
    log = pyqtSignal(str)
    done = pyqtSignal(bool, str)

    def __init__(self, url, base_dir, start, end, modo,
                 fps=None, audio=None, video_dir=None, single_video=False, parent=None):
        super().__init__(parent)
        self.url = url
        self.base_dir = base_dir
        self.start_time = start
        self.end_time = end
        self.modo = modo
        self.fps = fps
        self.audio = audio
        self.video_dir = video_dir
        self.single_video = single_video

    def run(self):
        old_out, old_err = sys.stdout, sys.stderr
        writer = _StdWriter(self.log.emit)
        sys.stdout = writer
        sys.stderr = writer
        success = False
        try:
            success = core.baixar_conteudo(
                self.url, self.base_dir, self.start_time, self.end_time,
                modo=self.modo, fps=self.fps, audio_bitrate=self.audio,
                pasta_saida_video=self.video_dir, single_video=self.single_video,
            )
        except Exception as exc:
            self.log.emit(f"\nErro inesperado: {exc}\n")
            success = False
        finally:
            sys.stdout = old_out
            sys.stderr = old_err
        self.done.emit(bool(success), self.modo)


class SaveM3uWorker(QThread):
    log = pyqtSignal(str)
    done = pyqtSignal(bool)

    def __init__(self, url, path, parent=None):
        super().__init__(parent)
        self.url = url
        self.path = path

    def run(self):
        ok = False
        try:
            ok = self._save()
        except Exception as exc:
            self.log.emit(f"Erro ao salvar M3U: {exc}\n")
            ok = False
        self.done.emit(ok)

    def _save(self):
        url = self.url.strip()
        if url.startswith("bf:"):
            self.log.emit("Nada a salvar: a entrada já é um arquivo M3U local.\n")
            return False

        env = os.environ.copy()
        if sys.platform == "win32":
            env["PYTHONIOENCODING"] = "utf-8"
            env["PYTHONUTF8"] = "1"

        items = []
        low = url.lower()
        is_playlist = "youtube.com/" in low and "list=" in low

        if is_playlist:
            self.log.emit("Obtendo lista de vídeos da playlist...\n")
            if not core.yt_dlp_disponivel():
                self.log.emit("yt-dlp indisponível; salvando a URL da playlist.\n")
                items.append((f"Playlist: {url}", url))
            else:
                cmd = core.yt_dlp_base_command() + [
                    "--flat-playlist",
                    "--print", "%(title)s\n%(original_url)s",
                    url,
                ]
                res = subprocess.run(
                    cmd, capture_output=True, text=True, encoding="utf-8",
                    errors="replace", creationflags=core.SUBPROCESS_CREATION_FLAGS,
                    env=env,
                )
                lines = [ln.strip() for ln in (res.stdout or "").splitlines() if ln.strip()]
                if res.returncode == 0 and lines and len(lines) % 2 == 0:
                    for i in range(0, len(lines), 2):
                        items.append((lines[i], lines[i + 1]))
                else:
                    self.log.emit("Não foi possível listar os vídeos; salvando a URL.\n")
                    items.append((f"Playlist: {url}", url))
        else:
            title = url
            if "youtube.com/" in low and "watch?v=" in low and core.yt_dlp_disponivel():
                try:
                    cmd = core.yt_dlp_base_command() + ["--get-title", url]
                    res = subprocess.run(
                        cmd, capture_output=True, text=True, check=False,
                        encoding="utf-8", errors="replace",
                        creationflags=core.SUBPROCESS_CREATION_FLAGS, env=env,
                    )
                    if res.returncode == 0 and res.stdout.strip():
                        title = res.stdout.strip()
                except Exception:
                    pass
            items.append((title, url))

        with open(self.path, "w", encoding="utf-8") as fp:
            fp.write("#EXTM3U\n")
            for title, item_url in items:
                fp.write(f"#EXTINF:-1,{title}\n{item_url}\n")

        self.log.emit(f"Playlist salva em: {self.path}\n")
        return True


def _parse_ff_time(text):
    """Converte 'HH:MM:SS.ffffff' em segundos."""
    try:
        parts = text.strip().split(":")
        seconds = 0.0
        for part in parts:
            seconds = seconds * 60 + float(part)
        return seconds
    except (ValueError, AttributeError):
        return None


def is_playlist_url(url):
    """Indica se a URL é do YouTube e carrega o parâmetro de playlist (list=)."""
    if not url or url.startswith("bf:") or url.startswith("file:"):
        return False
    low = url.lower()
    if "youtube.com" not in low and "youtu.be" not in low:
        return False
    if "list=" not in low:
        return False
    return True


def strip_playlist(url):
    """Remove os parâmetros de playlist mantendo apenas o vídeo atual.

    Retorna None se não for possível identificar um vídeo único (ex.: URL que é
    somente de playlist).
    """
    parsed = urlparse(url)

    if "youtu.be" in parsed.netloc:
        video_id = parsed.path.strip("/")
        if video_id:
            return urlunparse((parsed.scheme, parsed.netloc, "/" + video_id, "", "", ""))
        return None

    query = parse_qs(parsed.query)
    if "v" not in query:
        return None

    keep = {"v": query["v"][0]}
    if "t" in query:
        keep["t"] = query["t"][0]
    return urlunparse(parsed._replace(query=urlencode(keep)))


class ConvertWorker(QThread):
    log = pyqtSignal(str)
    overall = pyqtSignal(int)
    current = pyqtSignal(str, int)
    done = pyqtSignal(bool, int, int)

    def __init__(self, files, out_dir, height, crf, preset, audio,
                 baseline, skip_existing, parent=None):
        super().__init__(parent)
        self.files = files
        self.out_dir = out_dir
        self.height = height
        self.crf = crf
        self.preset = preset
        self.audio = audio
        self.baseline = baseline
        self.skip_existing = skip_existing
        self._cancel = False
        self.was_canceled = False
        self._proc = None

    def cancel(self):
        self._cancel = True
        if self._proc is not None and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except OSError:
                pass

    def run(self):
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            self.log.emit("Erro: ffmpeg não encontrado no PATH.\n")
            self.done.emit(False, 0, len(self.files))
            return

        os.makedirs(self.out_dir, exist_ok=True)
        total = len(self.files)
        converted = 0
        all_ok = True

        for idx, src in enumerate(self.files):
            if self._cancel:
                break
            name = os.path.basename(src)
            out_path = os.path.join(self.out_dir, os.path.splitext(name)[0] + ".mp4")

            if self.skip_existing and os.path.exists(out_path) and os.path.getsize(out_path) > 0:
                self.log.emit(f"[{idx + 1}/{total}] Já existe, pulando: {name}\n")
                converted += 1
                self.overall.emit(int((idx + 1) / total * 100))
                continue

            self.log.emit(f"[{idx + 1}/{total}] Convertendo: {name}\n")
            self.current.emit(name, 0)
            ok = self._convert_one(ffmpeg, src, out_path)
            if self._cancel:
                break
            if ok:
                converted += 1
            else:
                all_ok = False
                self.log.emit(f"    Falha ao converter: {name}\n")
            self.overall.emit(int((idx + 1) / total * 100))

        self.was_canceled = self._cancel
        if self._cancel:
            self.log.emit("Conversão cancelada.\n")
        self.done.emit(all_ok and not self._cancel, converted, total)

    def _scale_filter(self, height):
        return (
            f"scale='if(gt(iw,ih),-2,min(iw,{height}))':'if(gt(iw,ih),min(ih,{height}),-2)'"
        )

    def _probe_duration(self, src):
        ffprobe = shutil.which("ffprobe")
        if not ffprobe:
            return None
        try:
            res = subprocess.run(
                [ffprobe, "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", src],
                capture_output=True, text=True, timeout=30,
                creationflags=core.SUBPROCESS_CREATION_FLAGS,
            )
            return float(res.stdout.strip())
        except (ValueError, OSError, subprocess.SubprocessError):
            return None

    def _convert_one(self, ffmpeg, src, out_path):
        duration = self._probe_duration(src)
        name = os.path.basename(src)

        cmd = [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-nostats", "-y",
            "-i", src,
            "-vf", self._scale_filter(self.height),
            "-c:v", "libx264", "-preset", self.preset, "-crf", str(self.crf),
            "-pix_fmt", "yuv420p",
        ]
        if self.baseline:
            cmd += ["-profile:v", "baseline", "-level", "3.1"]
        cmd += [
            "-c:a", "aac", "-b:a", self.audio,
            "-movflags", "+faststart",
            "-progress", "pipe:1",
            out_path,
        ]

        try:
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                creationflags=core.SUBPROCESS_CREATION_FLAGS,
            )
        except OSError as exc:
            self.log.emit(f"    Erro ao executar ffmpeg: {exc}\n")
            return False

        self._proc = proc
        last_pct = -1
        for line in proc.stdout:
            if self._cancel:
                break
            line = line.strip()
            if not line:
                continue
            if line.startswith("out_time="):
                if duration:
                    seconds = _parse_ff_time(line.split("=", 1)[1])
                    if seconds is not None:
                        pct = max(0, min(99, int(seconds / duration * 100)))
                        if pct != last_pct:
                            last_pct = pct
                            self.current.emit(name, pct)
            elif line.startswith("progress=") and line.endswith("end"):
                self.current.emit(name, 100)
            elif not line.startswith(_PROGRESS_PREFIXES):
                self.log.emit(line + "\n")

        proc.wait()
        self._proc = None
        return (not self._cancel) and proc.returncode == 0


def scan_videos(input_dir, recursive, out_dir):
    out_abs = os.path.abspath(out_dir) + os.sep if out_dir else None
    found = []

    def add(path):
        if out_abs and os.path.abspath(path).startswith(out_abs):
            return
        if os.path.splitext(path)[1].lower() in VIDEO_EXTS:
            found.append(path)

    if recursive:
        for root, dirs, files in os.walk(input_dir):
            if out_abs:
                dirs[:] = [d for d in dirs
                           if not (os.path.abspath(os.path.join(root, d)) + os.sep).startswith(out_abs)]
            for name in files:
                add(os.path.join(root, name))
    else:
        for name in os.listdir(input_dir):
            path = os.path.join(input_dir, name)
            if os.path.isfile(path):
                add(path)

    found.sort()
    return found


class DownloadTab(QWidget):
    def __init__(self, queue_manager=None, settings=None, parent=None):
        super().__init__(parent)
        self.queue_manager = queue_manager
        self.settings = settings or dstore.load_settings()
        self.worker = None
        self.m3u_worker = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(12)

        outer.addWidget(self._build_source())
        outer.addWidget(self._build_output())
        outer.addWidget(self._build_actions())

        self.status = QLabel("Pronto")
        self.status.setObjectName("Status")
        outer.addWidget(self.status)

        outer.addWidget(self._build_log(), 1)
        self.apply_settings(self.settings)

    def apply_settings(self, settings):
        self.settings = settings or {}
        try:
            if self.base_edit.text().strip() in ("", "musicas"):
                self.base_edit.setText(self.settings.get("base_dir", "musicas"))
            if self.video_edit.text().strip() in ("", "videos"):
                self.video_edit.setText(self.settings.get("video_dir", "videos"))
            self.fps_combo.setCurrentText(self.settings.get("fps", "30"))
            self.audio_combo.setCurrentText(self.settings.get("audio", "128k"))
        except Exception:
            pass

    def _build_source(self):
        box = QGroupBox("Fonte")
        layout = QVBoxLayout(box)
        layout.setSpacing(10)

        row = QHBoxLayout()
        row.addWidget(QLabel("URL ou arquivo M3U:"))
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("Cole a URL do vídeo/playlist do YouTube...")
        row.addWidget(self.url_edit, 1)
        layout.addLayout(row)

        buttons = QHBoxLayout()
        self.btn_select = QPushButton("Selecionar vídeos da playlist")
        self.btn_select.clicked.connect(self.select_playlist)
        buttons.addWidget(self.btn_select)
        buttons.addStretch(1)
        self.btn_load_m3u = QPushButton("Carregar M3U")
        self.btn_load_m3u.clicked.connect(self.load_m3u)
        self.btn_save_m3u = QPushButton("Salvar M3U")
        self.btn_save_m3u.clicked.connect(self.save_m3u)
        buttons.addWidget(self.btn_load_m3u)
        buttons.addWidget(self.btn_save_m3u)
        layout.addLayout(buttons)
        return box

    def _build_output(self):
        box = QGroupBox("Saída e recorte")
        grid = QGridLayout(box)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)

        grid.addWidget(QLabel("Diretório base:"), 0, 0)
        self.base_edit = QLineEdit("musicas")
        grid.addWidget(self.base_edit, 0, 1)
        self.btn_base = QPushButton("...")
        self.btn_base.setObjectName("Browse")
        self.btn_base.setFixedWidth(40)
        self.btn_base.clicked.connect(lambda: self.browse_dir(self.base_edit))
        grid.addWidget(self.btn_base, 0, 2)

        grid.addWidget(QLabel("Recorte (opcional):"), 1, 0)
        rec = QHBoxLayout()
        self.start_edit = QLineEdit()
        self.start_edit.setPlaceholderText("Início HH:MM:SS")
        self.end_edit = QLineEdit()
        self.end_edit.setPlaceholderText("Fim HH:MM:SS")
        rec.addWidget(self.start_edit, 1)
        rec.addWidget(QLabel("→"))
        rec.addWidget(self.end_edit, 1)
        grid.addLayout(rec, 1, 1, 1, 2)

        grid.addWidget(QLabel("Pasta dos vídeos:"), 2, 0)
        self.video_edit = QLineEdit("videos")
        grid.addWidget(self.video_edit, 2, 1)
        self.btn_video = QPushButton("...")
        self.btn_video.setObjectName("Browse")
        self.btn_video.setFixedWidth(40)
        self.btn_video.clicked.connect(lambda: self.browse_dir(self.video_edit))
        grid.addWidget(self.btn_video, 2, 2)

        grid.addWidget(QLabel("Compressão de vídeo:"), 3, 0)
        comp = QHBoxLayout()
        comp.addWidget(QLabel("FPS"))
        self.fps_combo = QComboBox()
        self.fps_combo.addItems(list(core.OPCOES_FPS))
        self.fps_combo.setCurrentText("30")
        self.fps_combo.setFixedWidth(80)
        comp.addWidget(self.fps_combo)
        comp.addSpacing(18)
        comp.addWidget(QLabel("Áudio"))
        self.audio_combo = QComboBox()
        self.audio_combo.addItems(list(core.OPCOES_AUDIO))
        self.audio_combo.setCurrentText("128k")
        self.audio_combo.setFixedWidth(90)
        comp.addWidget(self.audio_combo)
        comp.addStretch(1)
        grid.addLayout(comp, 3, 1, 1, 2)

        grid.setColumnStretch(1, 1)
        return box

    def _build_actions(self):
        box = QGroupBox("Download")
        layout = QHBoxLayout(box)
        layout.setSpacing(10)

        self.btn_mp3 = QPushButton("Baixar Músicas (MP3)")
        self.btn_360 = QPushButton("Baixar Vídeos (360p)")
        self.btn_720 = QPushButton("Baixar Vídeos (720p)")

        for button, modo in (
            (self.btn_mp3, "mp3"),
            (self.btn_360, "360p"),
            (self.btn_720, "720p"),
        ):
            button.setObjectName("Primary")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, m=modo: self.start_download(m))
            layout.addWidget(button)

        self.download_buttons = (self.btn_mp3, self.btn_360, self.btn_720)
        return box

    def _build_log(self):
        box = QGroupBox("Log")
        layout = QVBoxLayout(box)

        self.log = QPlainTextEdit()
        self.log.setObjectName("Log")
        self.log.setReadOnly(True)
        self.log.setFont(QFont("Consolas", 9))
        self.log.setMinimumHeight(150)
        layout.addWidget(self.log, 1)

        row = QHBoxLayout()
        row.addStretch(1)
        self.btn_clear = QPushButton("Limpar log")
        self.btn_clear.clicked.connect(self.log.clear)
        row.addWidget(self.btn_clear)
        layout.addLayout(row)
        return box

    def append_log(self, text):
        self.log.moveCursor(QTextCursor.MoveOperation.End)
        self.log.insertPlainText(text)
        self.log.moveCursor(QTextCursor.MoveOperation.End)

    def update_status(self, text, kind="info"):
        colors = {"info": theme.MUTED, "ok": theme.OK, "error": theme.ERROR}
        self.status.setText(text)
        self.status.setStyleSheet(f"color: {colors.get(kind, theme.MUTED)}; font-weight: 600;")

    def browse_dir(self, edit):
        start_dir = edit.text().strip() or BASE_DIR
        path = QFileDialog.getExistingDirectory(self, "Selecionar pasta", start_dir)
        if path:
            edit.setText(path)

    def load_m3u(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Carregar M3U", BASE_DIR,
            "Playlists M3U (*.m3u *.m3u8);;Todos os arquivos (*)",
        )
        if path:
            self.url_edit.setText(f"bf:{path}")
            self.append_log(f"Arquivo M3U carregado: {path}\n")
            self.update_status(f"M3U carregado: {os.path.basename(path)}", "info")

    def save_m3u(self):
        url = self.url_edit.text().strip()
        if not url:
            self.append_log("Erro: informe uma URL para salvar como M3U.\n")
            self.update_status("Informe uma URL.", "error")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Salvar M3U", "playlist.m3u",
            "Playlists M3U (*.m3u);;Todos os arquivos (*)",
        )
        if not path:
            return

        self.btn_save_m3u.setEnabled(False)
        self.update_status("Salvando M3U...", "info")
        self.m3u_worker = SaveM3uWorker(url, path)
        self.m3u_worker.log.connect(self.append_log)
        self.m3u_worker.done.connect(self.on_m3u_done)
        self.m3u_worker.start()

    def on_m3u_done(self, ok):
        self.btn_save_m3u.setEnabled(True)
        self.update_status("M3U salvo." if ok else "Falha ao salvar M3U.", "ok" if ok else "error")

    def _confirm_playlist(self, url):
        """Pergunta se baixa só o vídeo ou a playlist inteira; retorna a URL escolhida."""
        single = strip_playlist(url)

        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Question)
        box.setWindowTitle("Playlist detectada")
        box.setText("A URL contém uma playlist do YouTube.")

        if single:
            box.setInformativeText("Você quer baixar apenas este vídeo ou a playlist inteira?")
            btn_video = box.addButton("Só este vídeo", QMessageBox.ButtonRole.AcceptRole)
        else:
            box.setInformativeText("Esta URL é uma playlist. Deseja baixar todos os vídeos?")
            btn_video = None

        btn_playlist = box.addButton("Playlist inteira", QMessageBox.ButtonRole.ActionRole)
        btn_cancel = box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
        box.setDefaultButton(btn_video if btn_video is not None else btn_playlist)
        box.exec()

        clicked = box.clickedButton()
        if clicked is None or clicked is btn_cancel:
            return None
        if btn_video is not None and clicked is btn_video:
            self.url_edit.setText(single)
            self.append_log(f"Playlist ignorada; baixando apenas o vídeo:\n{single}\n")
            return single
        return url

    def start_download(self, modo):
        url = self.url_edit.text().strip()
        if not url:
            self.append_log("Erro: informe a URL do vídeo/playlist (ou carregue um M3U).\n")
            self.update_status("Informe uma URL.", "error")
            return

        if is_playlist_url(url):
            chosen = self._confirm_playlist(url)
            if chosen is None:
                self.update_status("Download cancelado.", "info")
                return
            single_video = chosen != url
            url = chosen
        elif url.startswith("bf:"):
            single_video = False
        else:
            single_video = True

        base = self.base_edit.text().strip() or "musicas"
        start = self.start_edit.text().strip()
        end = self.end_edit.text().strip()
        video_dir = self.video_edit.text().strip() or "videos"
        fps = self.fps_combo.currentText() if modo != "mp3" else None
        audio = self.audio_combo.currentText() if modo != "mp3" else None

        spec = {
            "url": url,
            "base_dir": base,
            "video_dir": video_dir,
            "start": start,
            "end": end,
            "modo": modo,
            "fps": fps,
            "audio": audio,
            "single_video": single_video,
            "cookies_path": (self.settings or {}).get("cookies_path", ""),
        }

        if self.queue_manager is not None:
            self.queue_manager.add(spec, modo=modo)
            self.append_log(f"Adicionado à fila ({modo.upper()}):\n{url}\n\n")
            self.update_status(f"Adicionado à fila ({modo.upper()}).", "ok")
        else:
            self.append_log("Fila indisponível.\n")
            self.update_status("Fila indisponível.", "error")

    def select_playlist(self):
        url = self.url_edit.text().strip()
        if not url or url.startswith("bf:"):
            self.append_log("Informe a URL de uma playlist para selecionar vídeos.\n")
            self.update_status("Informe a URL de uma playlist.", "error")
            return
        self.btn_select.setEnabled(False)
        self.update_status("Carregando playlist...", "info")
        cookies = (self.settings or {}).get("cookies_path", "")
        self.fetch_worker = FetchPlaylistWorker(url, cookies)
        self.fetch_worker.done.connect(self.on_playlist_loaded)
        self.fetch_worker.start()

    def on_playlist_loaded(self, entries):
        self.btn_select.setEnabled(True)
        if not entries:
            self.append_log("Não foi possível listar vídeos dessa playlist.\n")
            self.update_status("Playlist vazia/indisponível.", "error")
            return
        dialog = PlaylistDialog(entries, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        modo = dialog.mode()
        urls = dialog.selected_urls()
        titles = dialog.selected_titles()
        if not urls:
            return
        base = self.base_edit.text().strip() or "musicas"
        video_dir = self.video_edit.text().strip() or "videos"
        fps = self.fps_combo.currentText() if modo != "mp3" else None
        audio = self.audio_combo.currentText() if modo != "mp3" else None
        cookies_path = (self.settings or {}).get("cookies_path", "")
        if self.queue_manager is not None:
            for title, u in zip(titles, urls):
                spec = {
                    "url": u, "base_dir": base, "video_dir": video_dir,
                    "start": "", "end": "", "modo": modo, "fps": fps, "audio": audio,
                    "single_video": True, "cookies_path": cookies_path, "title": title,
                }
                self.queue_manager.add(spec, title=title, modo=modo)
        self.append_log(f"{len(urls)} vídeo(s) adicionados à fila ({modo.upper()}).\n")
        self.update_status(f"{len(urls)} vídeo(s) na fila.", "ok")

    def on_download_done(self, ok, modo):
        self._set_busy(False)
        if ok:
            self.update_status(f"Download ({modo.upper()}) concluído.", "ok")
            self.append_log(f"\n--- Download ({modo.upper()}) concluído ---\n")
        else:
            self.update_status(f"Falha no download ({modo.upper()}).", "error")
            self.append_log(f"\n--- Falha no download ({modo.upper()}) ---\n")

    def _set_busy(self, busy):
        for button in self.download_buttons:
            button.setEnabled(not busy)
        self.btn_save_m3u.setEnabled(not busy)

    def is_busy(self):
        return (self.worker is not None and self.worker.isRunning()) or \
               (self.m3u_worker is not None and self.m3u_worker.isRunning())


class ConvertTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.worker = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(12)

        outer.addWidget(self._build_source())
        outer.addWidget(self._build_options())
        outer.addWidget(self._build_actions())

        self.status = QLabel("Pronto")
        self.status.setObjectName("Status")
        outer.addWidget(self.status)

        outer.addWidget(self._build_progress())
        outer.addWidget(self._build_log(), 1)

    def _build_source(self):
        box = QGroupBox("Origem e destino")
        grid = QGridLayout(box)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)

        grid.addWidget(QLabel("Pasta de entrada:"), 0, 0)
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("Pasta com os vídeos baixados...")
        grid.addWidget(self.input_edit, 0, 1)
        self.btn_input = QPushButton("...")
        self.btn_input.setObjectName("Browse")
        self.btn_input.setFixedWidth(40)
        self.btn_input.clicked.connect(self.browse_input)
        grid.addWidget(self.btn_input, 0, 2)

        grid.addWidget(QLabel("Pasta de saída:"), 1, 0)
        self.output_edit = QLineEdit()
        self.output_edit.setPlaceholderText("Deixe vazio para usar <entrada>\\convertidos")
        grid.addWidget(self.output_edit, 1, 1)
        self.btn_output = QPushButton("...")
        self.btn_output.setObjectName("Browse")
        self.btn_output.setFixedWidth(40)
        self.btn_output.clicked.connect(lambda: self.browse_output())
        grid.addWidget(self.btn_output, 1, 2)

        self.chk_recursive = QCheckBox("Incluir subpastas")
        self.chk_recursive.setChecked(True)
        grid.addWidget(self.chk_recursive, 2, 1, 1, 2)

        grid.setColumnStretch(1, 1)
        return box

    def _build_options(self):
        box = QGroupBox("Conversão (FFmpeg)")
        grid = QGridLayout(box)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)

        grid.addWidget(QLabel("Resolução:"), 0, 0)
        self.res_combo = QComboBox()
        self.res_combo.addItem("360p", 360)
        self.res_combo.addItem("480p", 480)
        self.res_combo.addItem("720p", 720)
        grid.addWidget(self.res_combo, 0, 1)

        grid.addWidget(QLabel("Qualidade (CRF):"), 0, 2)
        self.crf_combo = QComboBox()
        self.crf_combo.addItems(["20", "23", "26", "28", "32"])
        self.crf_combo.setCurrentText("26")
        grid.addWidget(self.crf_combo, 0, 3)

        grid.addWidget(QLabel("Preset:"), 1, 0)
        self.preset_combo = QComboBox()
        self.preset_combo.addItems(["ultrafast", "superfast", "veryfast", "faster", "fast", "medium"])
        self.preset_combo.setCurrentText("veryfast")
        grid.addWidget(self.preset_combo, 1, 1)

        grid.addWidget(QLabel("Áudio:"), 1, 2)
        self.audio_combo = QComboBox()
        self.audio_combo.addItems(["96k", "128k", "192k", "256k"])
        self.audio_combo.setCurrentText("128k")
        grid.addWidget(self.audio_combo, 1, 3)

        self.chk_baseline = QCheckBox("Perfil compatível (H.264 baseline) para autorádio")
        self.chk_baseline.setChecked(True)
        grid.addWidget(self.chk_baseline, 2, 0, 1, 4)

        self.chk_skip = QCheckBox("Pular arquivos já convertidos")
        self.chk_skip.setChecked(True)
        grid.addWidget(self.chk_skip, 3, 0, 1, 4)

        hint = QLabel(
            "Dica: para arquivos menores, use CRF maior (ex.: 28) e preset 'medium'. "
            "Resolução acima da fonte não faz upscale (só reduz)."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        grid.addWidget(hint, 4, 0, 1, 4)

        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        return box

    def _build_actions(self):
        box = QGroupBox("Executar")
        layout = QHBoxLayout(box)
        layout.setSpacing(10)

        self.btn_convert = QPushButton("Converter em lote")
        self.btn_convert.setObjectName("Primary")
        self.btn_convert.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_convert.clicked.connect(self.start_conversion)
        layout.addWidget(self.btn_convert, 1)

        self.btn_cancel = QPushButton("Parar")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self.cancel_conversion)
        layout.addWidget(self.btn_cancel)
        return box

    def _build_progress(self):
        box = QGroupBox("Progresso")
        layout = QVBoxLayout(box)

        self.current_label = QLabel("Aguardando...")
        self.current_label.setObjectName("Subtitle")
        layout.addWidget(self.current_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        layout.addWidget(self.progress)
        return box

    def _build_log(self):
        box = QGroupBox("Log")
        layout = QVBoxLayout(box)

        self.log = QPlainTextEdit()
        self.log.setObjectName("Log")
        self.log.setReadOnly(True)
        self.log.setFont(QFont("Consolas", 9))
        self.log.setMinimumHeight(150)
        layout.addWidget(self.log, 1)

        row = QHBoxLayout()
        row.addStretch(1)
        self.btn_clear = QPushButton("Limpar log")
        self.btn_clear.clicked.connect(self.log.clear)
        row.addWidget(self.btn_clear)
        layout.addLayout(row)
        return box

    def append_log(self, text):
        self.log.moveCursor(QTextCursor.MoveOperation.End)
        self.log.insertPlainText(text)
        self.log.moveCursor(QTextCursor.MoveOperation.End)

    def update_status(self, text, kind="info"):
        colors = {"info": theme.MUTED, "ok": theme.OK, "error": theme.ERROR}
        self.status.setText(text)
        self.status.setStyleSheet(f"color: {colors.get(kind, theme.MUTED)}; font-weight: 600;")

    def browse_input(self):
        start_dir = self.input_edit.text().strip() or BASE_DIR
        path = QFileDialog.getExistingDirectory(self, "Selecionar pasta de entrada", start_dir)
        if path:
            self.input_edit.setText(path)
            if not self.output_edit.text().strip():
                self.output_edit.setText(os.path.join(path, "convertidos"))

    def browse_output(self):
        start_dir = self.output_edit.text().strip() or self.input_edit.text().strip() or BASE_DIR
        path = QFileDialog.getExistingDirectory(self, "Selecionar pasta de saída", start_dir)
        if path:
            self.output_edit.setText(path)

    def start_conversion(self):
        input_dir = self.input_edit.text().strip()
        if not input_dir or not os.path.isdir(input_dir):
            self.append_log("Erro: selecione uma pasta de entrada válida.\n")
            self.update_status("Pasta de entrada inválida.", "error")
            return

        out_dir = self.output_edit.text().strip() or os.path.join(input_dir, "convertidos")
        self.output_edit.setText(out_dir)

        height = self.res_combo.currentData()
        crf = int(self.crf_combo.currentText())
        preset = self.preset_combo.currentText()
        audio = self.audio_combo.currentText()
        baseline = self.chk_baseline.isChecked()
        skip = self.chk_skip.isChecked()
        recursive = self.chk_recursive.isChecked()

        files = scan_videos(input_dir, recursive, out_dir)
        if not files:
            self.append_log("Nenhum vídeo encontrado na pasta selecionada.\n")
            self.update_status("Nenhum vídeo encontrado.", "error")
            return

        self.log.clear()
        self.append_log(f"{len(files)} vídeo(s) encontrados. Saída: {out_dir}\n\n")
        self.progress.setValue(0)
        self.current_label.setText("Preparando...")

        self._set_busy(True)
        self.update_status(f"Convertendo {len(files)} arquivo(s)...", "info")

        self.worker = ConvertWorker(
            files, out_dir, height, crf, preset, audio, baseline, skip,
        )
        self.worker.log.connect(self.append_log)
        self.worker.overall.connect(self.progress.setValue)
        self.worker.current.connect(self.on_current)
        self.worker.done.connect(self.on_done)
        self.worker.start()

    def on_current(self, name, pct):
        self.current_label.setText(f"{name} — {pct}%")

    def on_done(self, ok, converted, total):
        self._set_busy(False)
        canceled = bool(self.worker and self.worker.was_canceled)
        if canceled:
            self.update_status("Conversão cancelada.", "error")
            self.current_label.setText("Cancelado.")
        elif ok:
            self.progress.setValue(100)
            self.current_label.setText(f"Concluído: {converted}/{total} arquivo(s).")
            self.update_status(f"Conversão concluída ({converted}/{total}).", "ok")
        else:
            self.current_label.setText(f"Finalizado com falhas: {converted}/{total} OK.")
            self.update_status(f"Conversão terminou com falhas ({converted}/{total} OK).", "error")

    def cancel_conversion(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.update_status("Cancelando...", "info")

    def _set_busy(self, busy):
        self.btn_convert.setEnabled(not busy)
        self.btn_cancel.setEnabled(busy)
        for w in (self.input_edit, self.output_edit, self.res_combo, self.crf_combo,
                  self.preset_combo, self.audio_combo, self.chk_baseline,
                  self.chk_skip, self.chk_recursive, self.btn_input, self.btn_output):
            w.setEnabled(not busy)

    def is_busy(self):
        return self.worker is not None and self.worker.isRunning()


class FetchPlaylistWorker(QThread):
    done = pyqtSignal(list)

    def __init__(self, url, cookies_path=""):
        super().__init__()
        self.url = url
        self.cookies_path = cookies_path

    def run(self):
        entries = []
        try:
            entries = core.fetch_playlist_entries(self.url, self.cookies_path or None)
        except Exception:
            entries = []
        self.done.emit(entries)


class PlaylistDialog(QDialog):
    def __init__(self, entries, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Selecionar vídeos da playlist")
        self.resize(560, 580)
        self.setStyleSheet(theme.MAIN_STYLE)
        self.entries = entries

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Marque os vídeos e escolha o formato:"))

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        for entry in entries:
            item = QListWidgetItem(entry.get("title") or entry.get("url") or "")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            item.setData(Qt.ItemDataRole.UserRole, entry)
            self.list_widget.addItem(item)
        layout.addWidget(self.list_widget, 1)

        controls = QHBoxLayout()
        btn_all = QPushButton("Marcar todos")
        btn_all.clicked.connect(lambda: self._set_all(True))
        btn_none = QPushButton("Desmarcar")
        btn_none.clicked.connect(lambda: self._set_all(False))
        controls.addWidget(btn_all)
        controls.addWidget(btn_none)
        controls.addStretch(1)
        controls.addWidget(QLabel("Formato:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["MP3", "360p", "720p"])
        controls.addWidget(self.mode_combo)
        layout.addLayout(controls)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Adicionar à fila")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancelar")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _set_all(self, checked):
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for i in range(self.list_widget.count()):
            self.list_widget.item(i).setCheckState(state)

    def mode(self):
        return {"MP3": "mp3", "360p": "360p", "720p": "720p"}[self.mode_combo.currentText()]

    def _selected(self):
        result = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                result.append(item.data(Qt.ItemDataRole.UserRole))
        return result

    def selected_urls(self):
        return [e.get("url") for e in self._selected() if e.get("url")]

    def selected_titles(self):
        return [e.get("title") or e.get("url") for e in self._selected() if e.get("url")]


class QueueTab(QWidget):
    def __init__(self, manager, parent=None):
        super().__init__(parent)
        self.manager = manager
        self._rows = {}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("Fila de downloads")
        title.setObjectName("Title")
        header.addWidget(title)
        header.addStretch(1)
        self.btn_clear = QPushButton("Limpar concluídos")
        self.btn_clear.clicked.connect(self.manager.clear_finished)
        header.addWidget(self.btn_clear)
        outer.addLayout(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setStyleSheet(
            "QScrollArea{background:#1e1e24;border:none;}"
            "QScrollArea > QWidget > QWidget{background:transparent;}"
        )
        self.container = QWidget()
        self.rows_layout = QVBoxLayout(self.container)
        self.rows_layout.setSpacing(10)
        self.rows_layout.addStretch(1)
        self.scroll.setWidget(self.container)
        outer.addWidget(self.scroll, 1)

        self.empty = QLabel("Nenhum download na fila.")
        self.empty.setStyleSheet(f"color: {theme.MUTED};")
        outer.addWidget(self.empty)

        self.manager.changed.connect(self.rebuild)
        self.manager.taskUpdated.connect(self.update_row)
        self.rebuild()

    def rebuild(self):
        while self.rows_layout.count() > 1:
            item = self.rows_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self._rows = {}
        order = {"running": 0, "queued": 1}
        tasks = sorted(self.manager.tasks, key=lambda t: order.get(t.get("status"), 2))
        for task in tasks:
            self._add_row(task)
        self.empty.setVisible(len(tasks) == 0)

    def _add_row(self, task):
        box = QGroupBox(task.get("title") or task.get("spec", {}).get("url", ""))
        layout = QVBoxLayout(box)
        layout.setSpacing(6)

        meta = QLabel(self._meta_text(task))
        meta.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        layout.addWidget(meta)

        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(int((task.get("progress") or 0) * 100))
        layout.addWidget(bar)

        detail = QLabel(task.get("detail", ""))
        detail.setWordWrap(True)
        detail.setStyleSheet(f"color: {theme.MUTED}; font-size: 11px;")
        layout.addWidget(detail)

        row = QHBoxLayout()
        row.addStretch(1)
        output = task.get("output", "")
        if output and os.path.exists(output):
            btn_open = QPushButton("Abrir arquivo")
            btn_open.clicked.connect(lambda _=False, p=output: QDesktopServices.openUrl(QUrl.fromLocalFile(p)))
            row.addWidget(btn_open)
            btn_folder = QPushButton("Abrir pasta")
            btn_folder.clicked.connect(lambda _=False, p=output: QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(p))))
            row.addWidget(btn_folder)
        if task.get("status") != "running":
            btn_remove = QPushButton("Remover")
            btn_remove.clicked.connect(lambda _=False, i=task.get("id"): self.manager.remove(i))
            row.addWidget(btn_remove)
        layout.addLayout(row)

        self.rows_layout.insertWidget(self.rows_layout.count() - 1, box)
        self._rows[task.get("id")] = (meta, bar, detail, box)

    def update_row(self, tid):
        existing = self._rows.get(tid)
        task = next((t for t in self.manager.tasks if t.get("id") == tid), None)
        if existing is None or task is None:
            self.rebuild()
            return
        meta, bar, detail, box = existing
        bar.setValue(int((task.get("progress") or 0) * 100))
        detail.setText(task.get("detail", ""))
        meta.setText(self._meta_text(task))
        if task.get("status") in ("done", "error"):
            self.rebuild()

    def _meta_text(self, task):
        status = {"queued": "Na fila", "running": "Baixando...", "done": "Concluído", "error": "Erro"}
        return f"{(task.get('modo') or '').upper()} • {status.get(task.get('status'), task.get('status') or '')}"


class SettingsTab(QWidget):
    def __init__(self, settings=None, on_saved=None, parent=None):
        super().__init__(parent)
        self.settings = settings or dstore.load_settings()
        self.on_saved = on_saved
        self.cookies_path = self.settings.get("cookies_path", "")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 16, 20, 16)
        outer.setSpacing(12)

        header = QLabel("Configurações")
        header.setObjectName("Title")
        outer.addWidget(header)

        cookies_box = QGroupBox("Cookies (login p/ Instagram, Facebook, X, TikTok)")
        cl = QVBoxLayout(cookies_box)
        intro = QLabel("Importe um cookies.txt (formato Netscape) para sites que exigem login.")
        intro.setWordWrap(True)
        intro.setStyleSheet(f"color: {theme.MUTED};")
        cl.addWidget(intro)
        crow = QHBoxLayout()
        self.cookies_edit = QLineEdit(self.cookies_path)
        self.cookies_edit.setReadOnly(True)
        self.cookies_edit.setPlaceholderText("Nenhum arquivo importado")
        crow.addWidget(self.cookies_edit, 1)
        btn_import = QPushButton("Importar cookies.txt")
        btn_import.clicked.connect(self.import_cookies)
        crow.addWidget(btn_import)
        btn_remove = QPushButton("Remover")
        btn_remove.clicked.connect(self.clear_cookies)
        crow.addWidget(btn_remove)
        cl.addLayout(crow)
        outer.addWidget(cookies_box)

        defaults_box = QGroupBox("Padrões de download")
        grid = QGridLayout(defaults_box)
        grid.addWidget(QLabel("Diretório base:"), 0, 0)
        self.base_edit = QLineEdit(self.settings.get("base_dir", "musicas"))
        grid.addWidget(self.base_edit, 0, 1)
        self.btn_base = QPushButton("...")
        self.btn_base.setObjectName("Browse")
        self.btn_base.setFixedWidth(40)
        self.btn_base.clicked.connect(lambda: self.browse_dir(self.base_edit))
        grid.addWidget(self.btn_base, 0, 2)
        grid.addWidget(QLabel("Pasta dos vídeos:"), 1, 0)
        self.video_edit = QLineEdit(self.settings.get("video_dir", "videos"))
        grid.addWidget(self.video_edit, 1, 1)
        self.btn_video = QPushButton("...")
        self.btn_video.setObjectName("Browse")
        self.btn_video.setFixedWidth(40)
        self.btn_video.clicked.connect(lambda: self.browse_dir(self.video_edit))
        grid.addWidget(self.btn_video, 1, 2)
        grid.addWidget(QLabel("FPS:"), 2, 0)
        self.fps_combo = QComboBox()
        self.fps_combo.addItems(list(core.OPCOES_FPS))
        self.fps_combo.setCurrentText(self.settings.get("fps", "30"))
        grid.addWidget(self.fps_combo, 2, 1)
        grid.addWidget(QLabel("Áudio:"), 3, 0)
        self.audio_combo = QComboBox()
        self.audio_combo.addItems(list(core.OPCOES_AUDIO))
        self.audio_combo.setCurrentText(self.settings.get("audio", "128k"))
        grid.addWidget(self.audio_combo, 3, 1)
        grid.addWidget(QLabel("Preset de vídeo:"), 4, 0)
        self.preset_combo = QComboBox()
        self.preset_combo.addItems(["ultrafast", "superfast", "veryfast", "faster", "fast", "medium"])
        self.preset_combo.setCurrentText(self.settings.get("preset", "ultrafast"))
        grid.addWidget(self.preset_combo, 4, 1)
        grid.setColumnStretch(1, 1)
        outer.addWidget(defaults_box)

        autorow = QHBoxLayout()
        btn_auto = QPushButton("Preset Autorrádio (23fps · 96k)")
        btn_auto.clicked.connect(self.apply_autoradio)
        autorow.addWidget(btn_auto)
        autorow.addStretch(1)
        outer.addLayout(autorow)

        save_row = QHBoxLayout()
        save_row.addStretch(1)
        self.status = QLabel("")
        self.status.setStyleSheet(f"color: {theme.MUTED};")
        save_row.addWidget(self.status)
        btn_save = QPushButton("Salvar configurações")
        btn_save.setObjectName("Primary")
        btn_save.clicked.connect(self.save)
        save_row.addWidget(btn_save)
        outer.addLayout(save_row)
        outer.addStretch(1)

    def browse_dir(self, edit):
        start = edit.text().strip() or BASE_DIR
        path = QFileDialog.getExistingDirectory(self, "Selecionar pasta", start)
        if path:
            edit.setText(path)

    def import_cookies(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Selecionar cookies.txt", BASE_DIR, "Cookies (*.txt);;Todos os arquivos (*)"
        )
        if not path:
            return
        dest = os.path.join(BASE_DIR, "cookies.txt")
        try:
            shutil.copyfile(path, dest)
            self.cookies_path = dest
            self.cookies_edit.setText(dest)
            self.settings["cookies_path"] = dest
            dstore.save_settings(self.settings)
            if self.on_saved:
                self.on_saved(self.settings)
            self._ok("Cookies importados.")
        except Exception as exc:
            self._err(f"Falha ao importar: {exc}")

    def clear_cookies(self):
        path = self.settings.get("cookies_path") or os.path.join(BASE_DIR, "cookies.txt")
        try:
            if path and os.path.exists(path):
                os.remove(path)
        except Exception:
            pass
        self.cookies_path = ""
        self.cookies_edit.clear()
        self.settings["cookies_path"] = ""
        dstore.save_settings(self.settings)
        if self.on_saved:
            self.on_saved(self.settings)
        self._ok("Cookies removidos.")

    def apply_autoradio(self):
        if self.fps_combo.findText("23") >= 0:
            self.fps_combo.setCurrentText("23")
        if self.audio_combo.findText("96k") >= 0:
            self.audio_combo.setCurrentText("96k")
        self._ok("Preset autorrádio aplicado. Use 'Baixar Vídeos (360p)'.")

    def save(self):
        self.settings.update({
            "base_dir": self.base_edit.text().strip() or "musicas",
            "video_dir": self.video_edit.text().strip() or "videos",
            "fps": self.fps_combo.currentText(),
            "audio": self.audio_combo.currentText(),
            "preset": self.preset_combo.currentText(),
            "cookies_path": self.cookies_path,
        })
        dstore.save_settings(self.settings)
        if self.on_saved:
            self.on_saved(self.settings)
        self._ok("Configurações salvas.")

    def _ok(self, message):
        self.status.setText(message)
        self.status.setStyleSheet(f"color: {theme.OK};")

    def _err(self, message):
        self.status.setText(message)
        self.status.setStyleSheet(f"color: {theme.ERROR};")


class BlueMediaDown(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Blue Media Down")
        self.resize(900, 880)
        self.setMinimumSize(760, 640)
        self.setWindowIcon(load_icon())
        self._force_quit = False
        self._tray_notice_shown = False
        self.tray_icon = None

        self.setStyleSheet(theme.MAIN_STYLE)

        root = QWidget()
        root.setObjectName("Root")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(12)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        title = QLabel("Blue Media Down")
        title.setObjectName("Title")
        subtitle = QLabel("Downloader e conversor de mídia")
        subtitle.setObjectName("Subtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch(1)
        outer.addLayout(header)

        self.settings = dstore.load_settings()
        self.queue_manager = queue_manager.QueueManager()

        self.download_tab = DownloadTab(self.queue_manager, self.settings)
        self.queue_tab = QueueTab(self.queue_manager)
        self.convert_tab = ConvertTab()
        self.settings_tab = SettingsTab(self.settings, on_saved=self._on_settings_saved)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._wrap_scroll(self.download_tab), "Download")
        self.tabs.addTab(self.queue_tab, "Fila")
        self.tabs.addTab(self._wrap_scroll(self.convert_tab), "Conversão em lote")
        self.tabs.addTab(self._wrap_scroll(self.settings_tab), "Configurações")
        outer.addWidget(self.tabs, 1)

        self.setCentralWidget(root)
        self.init_tray()

    def init_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon = None
            return

        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(load_icon() or self.windowIcon())
        self.tray_icon.setToolTip("Blue Media Down")

        menu = QMenu()

        act_show = QAction("Mostrar Janela", self)
        act_show.triggered.connect(self.show_window)
        menu.addAction(act_show)

        act_download = QAction("Abrir Download", self)
        act_download.triggered.connect(lambda: self.show_tab(0))
        menu.addAction(act_download)

        act_queue = QAction("Abrir Fila", self)
        act_queue.triggered.connect(lambda: self.show_tab(1))
        menu.addAction(act_queue)

        act_convert = QAction("Abrir Conversão em lote", self)
        act_convert.triggered.connect(lambda: self.show_tab(2))
        menu.addAction(act_convert)

        menu.addSeparator()

        self.act_autostart = QAction("Iniciar com o Windows", self)
        self.act_autostart.setCheckable(True)
        self.act_autostart.setChecked(autostart.is_enabled())
        self.act_autostart.toggled.connect(self.toggle_autostart)
        menu.addAction(self.act_autostart)

        menu.addSeparator()

        act_quit = QAction("Sair", self)
        act_quit.triggered.connect(self.quit_app)
        menu.addAction(act_quit)

        self.tray_menu = menu
        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self.on_tray_activated)
        self.tray_icon.show()

    def show_tab(self, index):
        self.tabs.setCurrentIndex(index)
        self.show_window()

    def show_window(self):
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def on_tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger,
                      QSystemTrayIcon.ActivationReason.DoubleClick):
            if self.isVisible() and not self.isMinimized():
                self.hide()
            else:
                self.show_window()

    def toggle_autostart(self, checked):
        ok = autostart.set_enabled(checked)
        if not ok:
            self.act_autostart.blockSignals(True)
            self.act_autostart.setChecked(not checked)
            self.act_autostart.blockSignals(False)
            QMessageBox.warning(self, "Autostart",
                                "Não foi possível alterar o início automático.")

    def has_busy_work(self):
        return (self.queue_manager.busy() or self.download_tab.is_busy()
                or self.convert_tab.is_busy())

    def _on_settings_saved(self, settings):
        self.settings = settings
        self.download_tab.apply_settings(settings)

    def quit_app(self):
        if self.has_busy_work():
            QMessageBox.warning(
                self, "Operação em andamento",
                "Aguarde (ou cancele) a operação atual antes de sair.",
            )
            self.show_window()
            return
        self._force_quit = True
        self.close()
        QApplication.instance().quit()

    @staticmethod
    def _wrap_scroll(widget):
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setStyleSheet(
            "QScrollArea { background-color: #1e1e24; border: none; }"
            "QScrollArea > QWidget > QWidget { background-color: transparent; }"
        )
        area.setWidget(widget)
        return area

    def closeEvent(self, event):
        if self.has_busy_work():
            QMessageBox.warning(
                self, "Operação em andamento",
                "Aguarde (ou cancele) a operação atual antes de fechar.",
            )
            event.ignore()
            return
        if (not self._force_quit and self.tray_icon is not None
                and self.tray_icon.isVisible()):
            event.ignore()
            self.hide()
            if not self._tray_notice_shown:
                self._tray_notice_shown = True
                self.tray_icon.showMessage(
                    "Blue Media Down",
                    "Minimizado para a bandeja. Clique no ícone para reabrir.",
                    QSystemTrayIcon.MessageIcon.Information,
                    2500,
                )
            return
        event.accept()


def main():
    _setup_streams()

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setWindowIcon(load_icon())

    start_hidden = any(arg in ("--tray", "--minimized", "--hidden")
                       for arg in sys.argv[1:])

    window = BlueMediaDown()

    if window.tray_icon is not None:
        app.setQuitOnLastWindowClosed(False)

    if start_hidden and window.tray_icon is not None:
        window.hide()
    else:
        window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
