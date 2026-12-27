"""Local worker isolates MediaPipe/OpenCV native libraries from PyAV."""

import json
import select
import subprocess
import sys
import tempfile
from pathlib import Path

from .errors import AnalysisError
from .schema import Landmark


class PoseEngine:
    def __init__(self, path: Path):
        self.log = tempfile.TemporaryFile()
        self.process = subprocess.Popen(
            [sys.executable, "-m", "scoreux.worker", str(path)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self.log,
        )
        try:
            self._receive()
        except Exception:
            self.close()
            raise

    def _receive(self):
        ready, _, _ = select.select([self.process.stdout], [], [], 120)
        if not ready:
            raise AnalysisError(
                "inference_timeout", "Local pose worker did not respond within 120 seconds."
            )
        line = self.process.stdout.readline()
        if not line:
            self.log.seek(0)
            detail = self.log.read()[-3000:].decode(errors="replace")
            raise AnalysisError("inference_worker", "Local pose worker stopped: " + detail)
        message = json.loads(line)
        if "error" in message:
            raise AnalysisError("inference_worker", message["error"])
        return message

    def detect(self, rgb, timestamp_ms):
        h, w = rgb.shape[:2]
        try:
            self.process.stdin.write((json.dumps([h, w, timestamp_ms]) + "\n").encode())
            self.process.stdin.write(rgb.tobytes())
            self.process.stdin.flush()
            result = self._receive()
        except (BrokenPipeError, OSError) as exc:
            raise AnalysisError(
                "inference_worker", f"Local pose worker communication failed: {exc}"
            ) from exc
        return result["count"], [Landmark(**p) for p in result["landmarks"]]

    def close(self):
        if self.process.stdin and not self.process.stdin.closed:
            try:
                self.process.stdin.close()
            except BrokenPipeError:
                pass
        try:
            self.process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        self.process.stdout.close()
        self.log.close()
