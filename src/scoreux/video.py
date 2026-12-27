from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import av
import numpy as np

from .errors import AnalysisError
from .schema import VideoInfo

MAX_FRAMES = 14400
MAX_DURATION = 120
MAX_PIXELS = 3840 * 2160


def local_file(path: str | Path) -> Path:
    if "://" in str(path):
        raise AnalysisError("local_only", "Choose a local file, not a URL.")
    p = Path(path).expanduser().resolve()
    if not p.is_file():
        raise AnalysisError("file_missing", f"Local file does not exist: {p}")
    if p.stat().st_size == 0 or p.stat().st_size > 500 * 1024**2:
        raise AnalysisError("file_size", "Video must be nonempty and no larger than 500 MB.")
    return p


@dataclass
class Decoded:
    index: int
    pts: int
    time_base: Fraction
    timestamp: float
    duration: float
    rgb: np.ndarray


def frames(path: Path):
    """Sequential decoding, one-frame lookahead, normalized to first video PTS.

    Missing/nonmonotonic timestamps are rejected, never synthesized. Last frame
    duration must be present in the decoder. Non-square pixels and rotation are
    explicitly rejected in v0.1 rather than measuring the wrong display geometry.
    """
    try:
        with av.open(str(local_file(path)), options={"protocol_whitelist": "file"}) as container:
            if len(container.streams.video) != 1:
                raise AnalysisError("video_streams", "Choose a file with exactly one video stream.")
            stream = container.streams.video[0]
            if stream.sample_aspect_ratio not in (None, Fraction(1, 1)):
                raise AnalysisError("pixel_aspect", "Export a square-pixel copy before analysis.")
            if stream.width * stream.height > MAX_PIXELS:
                raise AnalysisError("resolution_limit", "Export a copy at 4K resolution or lower.")
            first = previous = pending = None
            shape = None
            for i, frame in enumerate(container.decode(stream)):
                if frame.width * frame.height > MAX_PIXELS:
                    raise AnalysisError(
                        "resolution_limit", "Export a copy at 4K resolution or lower."
                    )
                if i >= MAX_FRAMES:
                    raise AnalysisError("frame_limit", "Clip exceeds 14,400 frames; trim locally.")
                rotation = int(getattr(frame, "rotation", 0) or stream.metadata.get("rotate", 0))
                if rotation % 360:
                    raise AnalysisError(
                        "rotation",
                        "Export a physically upright copy with rotation metadata removed.",
                    )
                if frame.pts is None or frame.time_base is None:
                    raise AnalysisError(
                        "missing_timestamp", "A video frame has no presentation timestamp."
                    )
                absolute = frame.pts * frame.time_base
                if first is None:
                    first = absolute
                if previous is not None and absolute <= previous:
                    raise AnalysisError(
                        "timestamp_order", "Video timestamps must be strictly increasing."
                    )
                t = float(absolute - first)
                if t > MAX_DURATION:
                    raise AnalysisError("duration_limit", "Clip exceeds 120 seconds; trim locally.")
                if shape is not None and shape != (frame.width, frame.height):
                    raise AnalysisError("resolution_change", "Video changes resolution midstream.")
                shape = (frame.width, frame.height)
                duration = float(frame.duration * frame.time_base) if frame.duration else 0
                item = Decoded(
                    i, frame.pts, frame.time_base, t, duration, frame.to_ndarray(format="rgb24")
                )
                if pending is not None:
                    pending.duration = t - pending.timestamp
                    yield pending
                pending, previous = item, absolute
            if pending is None:
                raise AnalysisError("empty_video", "No decodable video frames were found.")
            if pending.duration <= 0:
                raise AnalysisError(
                    "missing_duration", "Final frame duration is missing; re-export the clip."
                )
            yield pending
    except AnalysisError:
        raise
    except (av.error.FFmpegError, OSError, ValueError) as exc:
        raise AnalysisError("video_decode", f"Cannot decode video: {exc}") from exc


def inspect(path: str | Path) -> VideoInfo:
    p = local_file(path)
    first = last = None
    for f in frames(p):
        if first is None:
            first = f
        last = f
    duration = last.timestamp + last.duration
    if duration > MAX_DURATION:
        raise AnalysisError("duration_limit", "Clip exceeds 120 seconds; trim locally.")
    return VideoInfo(
        path=str(p),
        width=first.rgb.shape[1],
        height=first.rgb.shape[0],
        duration_s=duration,
        frame_count=last.index + 1,
        first_pts=first.pts,
        time_base=str(first.time_base),
        average_fps=(last.index + 1) / duration,
        rotation=0,
    )


class VideoWriter:
    """H.264/yuv420p MP4, variable PTS, no audio, explicit frame durations."""

    def __init__(self, path: Path, width: int, height: int):
        self.container = av.open(str(path), "w", options={"movflags": "+faststart"})
        self.stream = self.container.add_stream("libx264", rate=30)
        self.stream.width = width + width % 2
        self.stream.height = height + height % 2
        self.stream.pix_fmt = "yuv420p"
        self.stream.codec_context.time_base = Fraction(1, 1_000_000)
        self.stream.time_base = Fraction(1, 1_000_000)
        self.stream.options = {"crf": "20", "preset": "fast", "tune": "zerolatency", "bf": "0"}
        self.durations = {}

    def _mux(self, packets):
        for packet in packets:
            key = round(float(packet.pts * packet.time_base) * 1_000_000)
            packet.duration = round(self.durations.pop(key) / float(packet.time_base))
            self.container.mux(packet)

    def write(self, rgb: np.ndarray, timestamp: float, duration: float):
        h, w = rgb.shape[:2]
        padded = np.pad(rgb, ((0, h % 2), (0, w % 2), (0, 0)), mode="edge")
        frame = av.VideoFrame.from_ndarray(padded, format="rgb24")
        frame.pts = round(timestamp * 1_000_000)
        frame.time_base = Fraction(1, 1_000_000)
        self.durations[frame.pts] = duration
        self._mux(self.stream.encode(frame))

    def close(self):
        try:
            self._mux(self.stream.encode())
        finally:
            self.container.close()
