"""Tiny thread-safe JSON file store. Writes are atomic (temp file + os.replace)."""
import json
import os
import tempfile
import threading
from pathlib import Path


class JsonStore:
    def __init__(self, data_dir):
        self.dir = Path(data_dir)
        self._lock = threading.Lock()

    def read(self, name):
        with self._lock:
            with open(self.dir / name, encoding="utf-8") as fh:
                return json.load(fh)

    def write(self, name, data):
        with self._lock:
            self.dir.mkdir(parents=True, exist_ok=True)
            fd, tmp_path = tempfile.mkstemp(dir=self.dir, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
            os.replace(tmp_path, self.dir / name)
