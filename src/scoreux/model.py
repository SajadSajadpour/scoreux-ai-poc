import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

from .errors import AnalysisError

MODEL_URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/1/pose_landmarker_full.task"
MODEL_CARD = (
    "https://storage.googleapis.com/mediapipe-assets/Model%20Card%20BlazePose%20GHUM%203D.pdf"
)
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL = ROOT / "models/pose_landmarker_full.task"


def sha256(path: Path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def metadata(path: Path):
    manifest = json.loads((ROOT / "models/manifest.json").read_text())
    if not path.is_file():
        raise AnalysisError("model_missing", "Run scoreux download-model once while online.")
    actual = sha256(path)
    expected = manifest.get("sha256")
    if not expected or expected != actual:
        raise AnalysisError("model_checksum", "Model checksum differs from the verified manifest.")
    return {**manifest, "sha256": actual}


def download():
    DEFAULT_MODEL.parent.mkdir(parents=True, exist_ok=True)
    temporary = DEFAULT_MODEL.with_suffix(".download")
    try:
        with urlopen(MODEL_URL, timeout=60) as response, temporary.open("wb") as out:
            total = 0
            while block := response.read(1024 * 1024):
                total += len(block)
                if total > 50 * 1024**2:
                    raise AnalysisError("model_size", "Unexpected model download size.")
                out.write(block)
        metadata(temporary)
        temporary.replace(DEFAULT_MODEL)
    finally:
        temporary.unlink(missing_ok=True)
    return DEFAULT_MODEL
