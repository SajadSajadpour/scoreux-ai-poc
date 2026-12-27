from pathlib import Path

from . import __version__
from .errors import AnalysisError
from .model import sha256, metadata, DEFAULT_MODEL
from .pipeline import analyze, load_result
from .schema import Config
from .video import inspect


def analyze_entire_clip(path: Path, output_root: Path, progress=None):
    """The viewer's only analysis entry point: full input, no operator segments."""
    path = Path(path).expanduser().resolve()
    output_root = Path(output_root).expanduser().resolve()
    digest = sha256(path)
    model_hash = metadata(DEFAULT_MODEL)["sha256"]
    if output_root.exists():
        for folder in sorted(output_root.iterdir(), reverse=True):
            if not folder.is_dir() or folder.name.startswith("."):
                continue
            try:
                result = load_result(folder)
            except AnalysisError:
                continue
            if (
                result.input_sha256 == digest
                and result.app_version == __version__
                and result.config.segment_selection == "automatic_full_clip"
                and result.config.start_s == 0
                and result.config.end_s == result.video.duration_s
                and result.model.get("sha256") == model_hash
            ):
                return folder
    info = inspect(path)
    config = Config(start_s=0, end_s=info.duration_s, segment_selection="automatic_full_clip")
    return analyze(path, config, output_root, progress=progress)
