import json
import os
import threading

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")
QUEUE_FILE = os.path.join(BASE_DIR, "queue.json")

DEFAULTS = {
    "fps": "30",
    "audio": "128k",
    "preset": "ultrafast",
    "base_dir": "musicas",
    "video_dir": "videos",
    "cookies_path": "",
}

_lock = threading.Lock()


def load_settings():
    data = DEFAULTS.copy()
    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    data.update({k: loaded.get(k, v) for k, v in DEFAULTS.items()})
    except Exception:
        pass
    for key in ("fps", "audio", "preset", "base_dir", "video_dir", "cookies_path"):
        if data.get(key) is not None:
            data[key] = str(data[key])
    return data


def save_settings(settings):
    try:
        with _lock:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=2)
    except Exception:
        pass


def load_queue():
    try:
        if os.path.exists(QUEUE_FILE):
            with open(QUEUE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
    except Exception:
        pass
    return []


def save_queue(tasks):
    try:
        with _lock:
            with open(QUEUE_FILE, "w", encoding="utf-8") as f:
                json.dump(tasks, f, indent=2)
    except Exception:
        pass
