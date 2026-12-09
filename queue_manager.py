import os
import re
import sys
import uuid

from PyQt6.QtCore import QObject, QThread, pyqtSignal, QTimer

import core
import dstore


class _Writer:
    def __init__(self, emit):
        self._emit = emit

    def write(self, text):
        if text:
            self._emit(text)

    def flush(self):
        pass


_PERCENT_RE = re.compile(r"(\d{1,3}(?:\.\d+)?)%")


class TaskWorker(QThread):
    logLine = pyqtSignal(str, str)
    progress = pyqtSignal(str, float, str)
    finishedTask = pyqtSignal(str, bool, str)

    def __init__(self, task):
        super().__init__()
        self.task = task

    def run(self):
        tid = self.task["id"]
        spec = self.task["spec"]
        old_out, old_err = sys.stdout, sys.stderr
        sys.stdout = _Writer(lambda s: self._on_output(tid, s))
        sys.stderr = sys.stdout
        ok = False
        output = ""
        try:
            files = []
            ok = core.baixar_conteudo(
                spec["url"],
                spec.get("base_dir", "musicas"),
                spec.get("start", ""),
                spec.get("end", ""),
                modo=spec.get("modo", "mp3"),
                fps=spec.get("fps"),
                audio_bitrate=spec.get("audio"),
                pasta_saida_video=spec.get("video_dir", "videos"),
                single_video=spec.get("single_video", True),
                cookies_path=spec.get("cookies_path") or None,
                on_file=files.append,
            )
            output = files[-1] if files else ""
        except Exception as exc:
            self.logLine.emit(tid, f"\nErro inesperado: {exc}\n")
            ok = False
        finally:
            sys.stdout = old_out
            sys.stderr = old_err
        self.finishedTask.emit(tid, bool(ok), output)

    def _on_output(self, tid, text):
        self.logLine.emit(tid, text)
        for match in _PERCENT_RE.finditer(text):
            try:
                value = float(match.group(1)) / 100.0
                self.progress.emit(tid, max(0.0, min(1.0, value)), text.strip()[-90:])
                break
            except ValueError:
                pass


class QueueManager(QObject):
    taskAdded = pyqtSignal(str)
    taskUpdated = pyqtSignal(str)
    finishedTask = pyqtSignal(str, bool, str)
    logLine = pyqtSignal(str, str)
    changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.tasks = dstore.load_queue()
        for task in self.tasks:
            if task.get("status") in ("running", "queued"):
                task["status"] = "error"
                task["detail"] = "Interrompido"
        dstore.save_queue(self.tasks)
        self.worker = None

    def add(self, spec, title=None, modo=None):
        tid = uuid.uuid4().hex[:12]
        task = {
            "id": tid,
            "title": title or spec.get("title") or spec.get("url", ""),
            "modo": modo or spec.get("modo", ""),
            "status": "queued",
            "progress": 0.0,
            "detail": "Na fila",
            "output": "",
            "spec": spec,
        }
        self.tasks.append(task)
        dstore.save_queue(self.tasks)
        self.taskAdded.emit(tid)
        self.changed.emit()
        self._pump()
        return tid

    def _pump(self):
        if self.worker is not None and self.worker.isRunning():
            return
        nxt = next((t for t in self.tasks if t.get("status") == "queued"), None)
        if nxt is None:
            return
        nxt["status"] = "running"
        nxt["detail"] = "Iniciando..."
        dstore.save_queue(self.tasks)
        self.taskUpdated.emit(nxt["id"])
        self.changed.emit()

        self.worker = TaskWorker(nxt)
        self.worker.logLine.connect(self._on_log)
        self.worker.progress.connect(self._on_progress)
        self.worker.finishedTask.connect(self._on_finished)
        self.worker.start()

    def _on_log(self, tid, text):
        self.logLine.emit(tid, text)

    def _on_progress(self, tid, fraction, detail):
        task = self._get(tid)
        if task is None:
            return
        task["progress"] = fraction
        task["detail"] = (detail or "").strip()[:120]
        self.taskUpdated.emit(tid)

    def _on_finished(self, tid, ok, output):
        task = self._get(tid)
        if task is not None:
            task["status"] = "done" if ok else "error"
            task["progress"] = 1.0 if ok else task.get("progress", 0.0)
            if ok:
                name = os.path.basename(output) if output else ""
                task["detail"] = "Concluído" + (f" • {name}" if name else "")
            else:
                task["detail"] = "Falha"
            task["output"] = output or ""
            dstore.save_queue(self.tasks)
            self.taskUpdated.emit(tid)
            self.changed.emit()
            self.finishedTask.emit(tid, bool(ok), output or "")

        self.worker = None
        QTimer.singleShot(0, self._pump)

    def remove(self, tid):
        task = self._get(tid)
        if task is not None and task.get("status") == "running":
            return
        self.tasks = [t for t in self.tasks if t.get("id") != tid]
        dstore.save_queue(self.tasks)
        self.changed.emit()

    def clear_finished(self):
        self.tasks = [t for t in self.tasks if t.get("status") in ("running", "queued")]
        dstore.save_queue(self.tasks)
        self.changed.emit()

    def pending_count(self):
        return sum(1 for t in self.tasks if t.get("status") in ("running", "queued"))

    def busy(self):
        return self.worker is not None and self.worker.isRunning()

    def _get(self, tid):
        return next((t for t in self.tasks if t.get("id") == tid), None)
